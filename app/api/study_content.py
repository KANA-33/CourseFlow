"""Expose study content and quiz scoring within a verified file scope."""

from collections.abc import Iterator
from typing import Annotated, Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException, Path
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.ai.embeddings import embed_texts
from app.ai.review import ContentType, ReviewSourceUnavailable, create_review, get_review, submit_quiz
from app.ai.review_provider import generate_review
from app.api.access import get_authenticated_user_id, get_authorized_file_ids
from app.core.config import get_settings
from app.db.models import QuizAttempt, StudyContent
from app.db.session import get_db

router = APIRouter(prefix="/api/v1/courses/{course_id}/study-content", tags=["study content"])

PositivePathId = Annotated[int, Path(gt=0)]
AuthenticatedUser = Annotated[int, Depends(get_authenticated_user_id)]
AuthorizedFiles = Annotated[frozenset[int], Depends(get_authorized_file_ids)]
Database = Annotated[Session, Depends(get_db)]


class StudyContentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    file_id: int = Field(gt=0)
    topic: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    content_type: ContentType = "review"
    additional_file_ids: list[int] = Field(default_factory=list,max_length=7)
    review_id: int | None = Field(default=None,gt=0)


class StudyCitation(BaseModel):
    chunk_id: int
    file_id: int
    source_page: int | None


class StudyContentResponseBase(BaseModel):
    id: int
    course_id: int
    file_id: int
    title: str
    citations: list[StudyCitation]
    plan: dict = Field(default_factory=dict)


class ReviewResponse(StudyContentResponseBase):
    content_type: Literal["review"] = "review"
    summary: str
    topic: str | None = None


class PreviewResponse(StudyContentResponseBase):
    content_type: Literal["preview"] = "preview"
    overview: str
    learning_objectives: list[str]
    preparation_questions: list[str]


class QuizQuestionResponse(BaseModel):
    prompt: str
    choices: list[str]


class QuizResponse(StudyContentResponseBase):
    content_type: Literal["quiz"] = "quiz"
    questions: list[QuizQuestionResponse]


StudyContentResponse = Annotated[
    ReviewResponse | PreviewResponse | QuizResponse,
    Field(discriminator="content_type"),
]


def content_response(record: StudyContent) -> StudyContentResponse:
    payload = record.content_json
    common = {
        "id": record.id,
        "course_id": record.course_id,
        "file_id": record.source_file_id,
        "title": record.title,
        "citations": payload["citations"],
        "plan":{key:value for key,value in payload.items() if key in (
            'structure_version','key_concepts','reading_guide','checklist','core_concepts','comparisons',
            'examples','misconceptions','self_checks','next_steps','source_file_ids','source_fingerprint','source_fingerprints','material_scope','source_details','video_recommendations')},
    }
    if record.content_type == "review":
        return ReviewResponse(**common, summary=payload["summary"], topic=payload.get("topic"))
    if record.content_type == "preview":
        return PreviewResponse(
            **common,
            overview=payload["overview"],
            learning_objectives=payload["learning_objectives"],
            preparation_questions=payload["preparation_questions"],
        )
    return QuizResponse(
        **common,
        questions=[
            QuizQuestionResponse(prompt=question["prompt"], choices=question["choices"])
            for question in payload["questions"]
        ],
    )


class QuizAttemptRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    answers: list[Annotated[int, Field(ge=0, le=3)]] = Field(min_length=1, max_length=5)


class QuizFeedback(BaseModel):
    correct: bool
    correct_choice: int
    explanation: str | None = None
    topic: str | None = None
    next_step: str | None = None
    citations: list[StudyCitation] | None = None


class QuizAttemptResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    study_content_id: int
    score: float
    max_score: float
    feedback: list[QuizFeedback] = []


def get_openai_client() -> Iterator[httpx.Client | None]:
    key = get_settings().openai_api_key
    if key is None or not key.get_secret_value():
        yield None
        return

    with httpx.Client(
        base_url="https://api.openai.com",
        headers={"Authorization": f"Bearer {key.get_secret_value()}"},
        timeout=90.0,
    ) as client:
        yield client


@router.post("", response_model=StudyContentResponse, status_code=201)
def generate_study_content(
    course_id: PositivePathId,
    request: StudyContentRequest,
    user_id: AuthenticatedUser,
    authorized_files: AuthorizedFiles,
    db: Database,
    client: Annotated[httpx.Client | None, Depends(get_openai_client)],
) -> StudyContentResponse:
    def require_client() -> httpx.Client:
        if client is None:
            raise HTTPException(status_code=503, detail="Study content generation unavailable")
        return client

    if request.file_id not in authorized_files:
        raise HTTPException(status_code=404, detail="Study content source unavailable")

    selected=set([request.file_id,*request.additional_file_ids])
    if not selected.issubset(authorized_files):raise HTTPException(404,'A selected study source is unavailable')
    if request.content_type=='preview' and request.additional_file_ids:
        raise HTTPException(422,'Choose one upcoming class for Preview')
    review_context=None
    if request.review_id is not None:
        if request.content_type!='quiz':raise HTTPException(422,'A review reference is only used for quizzes')
        reference=get_review(db,review_id=request.review_id,user_id=user_id,course_id=course_id,authorized_file_ids=authorized_files)
        if reference is None:raise HTTPException(404,'Review unavailable')
        expected=set(reference.content_json.get('source_file_ids',[reference.source_file_id]))
        if selected!=expected:raise HTTPException(422,'Quiz sources must match the selected Review')
        import json
        review_context=json.dumps({key:value for key,value in reference.content_json.items() if key not in ('source_details','source_fingerprint')},ensure_ascii=False)[:18000]
    try:
        with db.begin_nested():
            content = create_review(
                db,
                user_id=user_id,
                course_id=course_id,
                file_id=request.file_id,
                authorized_file_ids=authorized_files,
                topic=request.topic,
                embed=lambda texts: embed_texts(require_client(), texts),
                generate=lambda topic, sources: generate_review(
                    require_client(), topic, sources, content_type=request.content_type,review_context=review_context,
                ),
                content_type=request.content_type,
                additional_file_ids=request.additional_file_ids,
            )
            response = content_response(content)
        db.commit()
    except ReviewSourceUnavailable:
        raise HTTPException(status_code=404, detail="Study content source unavailable") from None
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        raise HTTPException(status_code=502, detail="Study content generation failed") from None
    return response


@router.get('',response_model=list[StudyContentResponse])
def list_study_content(course_id:PositivePathId,user_id:AuthenticatedUser,authorized_files:AuthorizedFiles,db:Database):
    records=db.scalars(select(StudyContent).where(StudyContent.course_id==course_id,StudyContent.user_id==user_id,
        StudyContent.source_file_id.in_(authorized_files)).order_by(StudyContent.id.desc()).limit(30))
    return [content_response(record) for record in records if set(record.content_json.get("source_file_ids",[record.source_file_id])).issubset(authorized_files)]


@router.get("/{content_id}", response_model=StudyContentResponse)
def read_study_content(
    course_id: PositivePathId,
    content_id: PositivePathId,
    user_id: AuthenticatedUser,
    authorized_files: AuthorizedFiles,
    db: Database,
) -> StudyContentResponse:
    content = get_review(
        db,
        review_id=content_id,
        user_id=user_id,
        course_id=course_id,
        authorized_file_ids=authorized_files,
        content_type=None,
    )
    if content is None:
        raise HTTPException(status_code=404, detail="Study content unavailable")
    return content_response(content)


@router.post("/{content_id}/attempts", response_model=QuizAttemptResponse, status_code=201,response_model_exclude_none=True)
def create_quiz_attempt(
    course_id: PositivePathId,
    content_id: PositivePathId,
    request: QuizAttemptRequest,
    user_id: AuthenticatedUser,
    authorized_files: AuthorizedFiles,
    db: Database,
) -> QuizAttemptResponse:
    try:
        with db.begin_nested():
            attempt: QuizAttempt = submit_quiz(
                db,
                quiz_id=content_id,
                user_id=user_id,
                course_id=course_id,
                authorized_file_ids=authorized_files,
                answers=request.answers,
            )
            response = QuizAttemptResponse.model_validate(attempt)
            quiz=db.get(StudyContent,content_id)
            response.feedback=[]
            for answer,question in zip(request.answers,quiz.content_json['questions'],strict=True):
                correct=answer==question['correct_choice']
                extras={}
                if question.get('explanation'):
                    extras={'explanation':question['explanation'],'topic':question.get('topic'),
                        'next_step':('Keep practising; one quiz does not establish mastery.' if correct else 'Revisit '+(question.get('topic') or 'this concept')+' in the cited materials, then try again.'),
                        'citations':[c for c in quiz.content_json['citations'] if c['chunk_id'] in question.get('chunk_ids',[])]}
                response.feedback.append(QuizFeedback(correct=correct,correct_choice=question['correct_choice'],**extras))
        db.commit()
    except LookupError:
        raise HTTPException(status_code=404, detail="Quiz unavailable") from None
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    return response


@router.post('/{content_id}/videos')
def related_videos(course_id:PositivePathId,content_id:PositivePathId,user_id:AuthenticatedUser,
                   authorized_files:AuthorizedFiles,db:Database,
                   client:Annotated[httpx.Client | None,Depends(get_openai_client)]):
    from datetime import datetime,timezone,timedelta
    from app.ai.video_recommendations import learning_topics,recommend_videos
    record=get_review(db,review_id=content_id,user_id=user_id,course_id=course_id,
                      authorized_file_ids=authorized_files,content_type=None)
    if record is None:raise HTTPException(404,'Learning content unavailable')
    cached=record.content_json.get('video_recommendations')
    if cached:
        try:
            if datetime.now(timezone.utc)-datetime.fromisoformat(cached['checked_at'])<timedelta(hours=24):return cached
        except (ValueError,KeyError,TypeError):pass
    if client is None:raise HTTPException(503,'Video recommendations require the configured OpenAI key')
    topics=learning_topics(record)
    if not topics:raise HTTPException(422,'Choose learning content with a clear academic topic')
    try:items=recommend_videos(client,topics)
    except (httpx.HTTPError,ValueError,KeyError,TypeError):
        raise HTTPException(502,'Could not search for videos. Please try again later.') from None
    result={'items':items,'topics':topics,'checked_at':datetime.now(timezone.utc).isoformat(),
            'note':'Matched using video titles and web search information; full video transcripts were not checked.'}
    if items:
        db.refresh(record)
        record.content_json={**record.content_json,'video_recommendations':result};db.commit()
    return result
