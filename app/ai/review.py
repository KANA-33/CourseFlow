"""Generate and read source-backed reviews within a trusted file scope."""

from collections.abc import Callable, Collection
from typing import Literal, TypedDict

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.retrieval import EmbedTexts, retrieve_chunks
from app.db.models import CourseFile, DocumentChunk, Enrollment, QuizAttempt, StudyContent


class ReviewSource(TypedDict):
    chunk_id: int
    text: str
    document: str
    section: int | None


class StudyDraft(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    title: str
    chunk_ids: list[int]


class GroundedItem(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    title: str = Field(min_length=1)
    text: str = Field(min_length=1)
    chunk_ids: list[int] = Field(min_length=1, max_length=8)


class ReadingGuide(GroundedItem):
    priority: Literal["required", "optional", "supplementary", "unspecified"]


class SelfCheck(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    question: str = Field(min_length=1)
    answer: str = Field(min_length=1)
    chunk_ids: list[int] = Field(min_length=1,max_length=8)


class ReviewDraft(StudyDraft):
    summary: str
    core_concepts: list[GroundedItem] = Field(default_factory=list,max_length=8)
    comparisons: list[GroundedItem] = Field(default_factory=list,max_length=5)
    examples: list[GroundedItem] = Field(default_factory=list,max_length=5)
    misconceptions: list[GroundedItem] = Field(default_factory=list,max_length=5)
    self_checks: list[SelfCheck] = Field(default_factory=list,max_length=5)
    next_steps: list[GroundedItem] = Field(default_factory=list,max_length=5)

    @field_validator("summary")
    @classmethod
    def require_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Review text cannot be blank.")
        return value.strip()


class PreviewDraft(StudyDraft):
    overview: str
    learning_objectives: list[str]
    preparation_questions: list[str]
    key_concepts: list[GroundedItem] = Field(default_factory=list,max_length=5)
    reading_guide: list[ReadingGuide] = Field(default_factory=list,max_length=8)
    checklist: list[GroundedItem] = Field(default_factory=list,max_length=6)

    @model_validator(mode="after")
    def require_preparation_material(self):
        if not self.overview.strip() or any(
            not values or any(not item.strip() for item in values)
            for values in (self.learning_objectives, self.preparation_questions)
        ):
            raise ValueError("Preview requires an overview, objectives, and preparation questions.")
        return self


class QuizQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    prompt: str
    choices: list[str]
    correct_choice: int
    explanation: str | None = None
    topic: str | None = None
    chunk_ids: list[int] = Field(default_factory=list,max_length=8)

    @model_validator(mode="after")
    def require_valid_choices(self):
        choices = [choice.strip() for choice in self.choices]
        if (
            not self.prompt.strip()
            or len(choices) != 4
            or not all(choices)
            or len({choice.casefold() for choice in choices}) != 4
            or not 0 <= self.correct_choice < len(choices)
        ):
            raise ValueError("Each quiz question needs four distinct choices and a valid answer.")
        return self


class QuizDraft(StudyDraft):
    questions: list[QuizQuestion]

    @field_validator("questions")
    @classmethod
    def require_questions(cls, value: list[QuizQuestion]) -> list[QuizQuestion]:
        if not 1 <= len(value) <= 5:
            raise ValueError("A quiz needs one to five questions.")
        return value


# New provider responses require the full structure. Historical saved content and
# existing integrations still validate through the backward-compatible drafts.
class StructuredPreview(PreviewDraft):
    key_concepts: list[GroundedItem] = Field(min_length=1,max_length=5)
    reading_guide: list[ReadingGuide] = Field(max_length=8)
    checklist: list[GroundedItem] = Field(min_length=1,max_length=6)


class StructuredReview(ReviewDraft):
    core_concepts: list[GroundedItem] = Field(min_length=1,max_length=8)
    comparisons: list[GroundedItem] = Field(max_length=5)
    examples: list[GroundedItem] = Field(max_length=5)
    misconceptions: list[GroundedItem] = Field(max_length=5)
    self_checks: list[SelfCheck] = Field(min_length=1,max_length=5)
    next_steps: list[GroundedItem] = Field(min_length=1,max_length=5)


class StructuredQuestion(QuizQuestion):
    explanation: str = Field(min_length=1)
    topic: str = Field(min_length=1)
    chunk_ids: list[int] = Field(min_length=1,max_length=8)


class StructuredQuiz(QuizDraft):
    questions: list[StructuredQuestion] = Field(min_length=1,max_length=5)


PROVIDER_DRAFT_TYPES = {"preview":StructuredPreview,"review":StructuredReview,"quiz":StructuredQuiz}


ContentType = Literal["preview", "review", "quiz"]
DRAFT_TYPES = {"preview": PreviewDraft, "review": ReviewDraft, "quiz": QuizDraft}
GenerateReview = Callable[[str, list[ReviewSource]], object]


class ReviewSourceUnavailable(LookupError):
    """The file or its indexed text cannot be used in this scope."""


def create_review(
    db: Session,
    *,
    user_id: int,
    course_id: int,
    file_id: int,
    authorized_file_ids: Collection[int],
    topic: str,
    embed: EmbedTexts,
    generate: GenerateReview,
    content_type: ContentType = "review",
    additional_file_ids: Collection[int] = (),
) -> StudyContent:
    """Validate and flush study content in the caller's transaction."""
    draft_type = DRAFT_TYPES.get(content_type)
    if draft_type is None:
        raise ValueError("Unsupported study content type.")
    course_file = db.scalar(
        select(CourseFile)
        .join(Enrollment, Enrollment.course_id == CourseFile.course_id)
        .where(
            Enrollment.user_id == user_id,
            CourseFile.course_id == course_id,
            CourseFile.id == file_id,
            CourseFile.id.in_(authorized_file_ids),
            CourseFile.parse_status == "ready",
        )
    )
    if course_file is None:
        raise ReviewSourceUnavailable("No authorized, imported course file was found.")

    file_ids=list(dict.fromkeys([file_id,*additional_file_ids]))
    eligible=set(db.scalars(select(CourseFile.id).where(CourseFile.id.in_(file_ids),
        CourseFile.course_id==course_id,CourseFile.parse_status=='ready')))
    if not set(file_ids).issubset(set(authorized_file_ids)&eligible):
        raise ReviewSourceUnavailable("A selected course source is unavailable.")
    topic = topic.strip()
    if not topic:
        raise ValueError("A study topic is required.")
    vectors = embed([topic])
    if len(vectors) != 1:
        raise ValueError("Expected one embedding for the study topic.")
    chunks = retrieve_chunks(
        db,
        user_id=user_id,
        course_id=course_id,
        authorized_file_ids=file_ids,
        limit=20,
        query_embedding=vectors[0],
    )
    if not chunks:
        raise ReviewSourceUnavailable("No indexed source chunks were found.")

    # Include opening context from each selected document. Page 1 contains the
    # class topic/required-reading instructions, which semantic retrieval can miss.
    context=list(db.scalars(select(DocumentChunk).where(DocumentChunk.file_id.in_(file_ids))
        .order_by(DocumentChunk.file_id,DocumentChunk.chunk_index)))
    leaders=[];counts={}
    first=[]
    for fid in file_ids:first.extend([c for c in context if c.file_id==fid][:2])
    ordered=list({c.id:c for c in [*first,*context]}.values())
    for chunk in ordered:
        key=(chunk.file_id,chunk.source_page)
        maximum=2 if chunk.source_page==1 else 1
        if counts.get(key,0)<maximum:
            leaders.append(chunk);counts[key]=counts.get(key,0)+1
        if len(leaders)>=16:break
    # Reserve space for opening context, then present selected matches by relevance.
    selected = {chunk.id: chunk for chunk in leaders}
    for chunk in chunks:
        if len(selected) >= 32:
            break
        selected[chunk.id] = chunk
    ranked = [chunk for chunk in chunks if chunk.id in selected]
    ranked_ids = {chunk.id for chunk in ranked}
    chunks = ranked + [chunk for chunk in leaders if chunk.id not in ranked_ids]
    sources: list[ReviewSource] = [
        {"chunk_id": chunk.id, "text": chunk.chunk_text,"document":db.get(CourseFile,chunk.file_id).filename,"section":chunk.source_page} for chunk in chunks
    ]
    draft = draft_type.model_validate(generate(topic, sources))
    chunk_by_id = {chunk.id: chunk for chunk in chunks}
    def all_citations(value):
        if isinstance(value,dict):
            for key,item in value.items():
                if key=='chunk_ids':yield from item
                else:yield from all_citations(item)
        elif isinstance(value,list):
            for item in value:yield from all_citations(item)
    cited_ids = list(dict.fromkeys(all_citations(draft.model_dump())))
    title = draft.title.strip()
    if not title or len(title) > 255:
        raise ValueError("The title must contain 1 to 255 characters.")
    if not cited_ids or any(chunk_id not in chunk_by_id for chunk_id in cited_ids):
        raise ValueError("Citations must come from the retrieved chunks.")

    content = draft.model_dump(exclude={"title", "chunk_ids"})
    if content_type == "review":
        content["topic"] = topic

    from hashlib import sha256
    import json,re
    content['structure_version']=2 if any(key in content and content[key] for key in ('key_concepts','core_concepts')) else 1
    content['source_file_ids']=file_ids
    content['source_fingerprint']=sha256(json.dumps([(c.file_id,c.chunk_index,c.chunk_text) for c in context],ensure_ascii=False).encode()).hexdigest()
    content['source_fingerprints']={str(fid):sha256(json.dumps([(c.file_id,c.chunk_index,c.chunk_text) for c in context if c.file_id==fid],ensure_ascii=False).encode()).hexdigest() for fid in file_ids}
    content['material_scope']=[{'file_id':f.id,'title':f.filename} for f in db.scalars(select(CourseFile).where(CourseFile.id.in_(file_ids)))]
    headers={}
    for c in context:
        match=re.search(r'SOURCE:\s*(https://\S+)',c.chunk_text)
        if match:headers[(c.file_id,c.source_page)]=match.group(1)
    content['source_details']={str(c.id):{'title':db.get(CourseFile,c.file_id).filename,
        'url':headers.get((c.file_id,c.source_page))} for c in chunks}
    review = StudyContent(
        user_id=user_id,
        course_id=course_id,
        source_file_id=file_id,
        content_type=content_type,
        title=title,
        content_json={
            **content,
            "citations": [
                {"chunk_id": chunk_id, "file_id": chunk_by_id[chunk_id].file_id, "source_page": chunk_by_id[chunk_id].source_page}
                for chunk_id in cited_ids
            ],
        },
    )
    db.add(review)
    db.flush()
    return review


def get_review(
    db: Session,
    *,
    review_id: int,
    user_id: int,
    course_id: int,
    authorized_file_ids: Collection[int],
    content_type: ContentType | None = "review",
) -> StudyContent | None:
    """Read the user's saved content while the source file remains accessible."""
    query = (
        select(StudyContent)
        .join(CourseFile, CourseFile.id == StudyContent.source_file_id)
        .join(Enrollment, Enrollment.course_id == StudyContent.course_id)
        .where(
            StudyContent.id == review_id,
            StudyContent.user_id == user_id,
            StudyContent.course_id == course_id,
            Enrollment.user_id == user_id,
            CourseFile.course_id == course_id,
            CourseFile.id.in_(authorized_file_ids),
        )
    )
    if content_type is not None:
        query = query.where(StudyContent.content_type == content_type)
    record=db.scalar(query)
    if record and not set(record.content_json.get('source_file_ids',[record.source_file_id])).issubset(set(authorized_file_ids)):
        return None
    return record


def get_quiz_questions(
    db: Session, *, quiz_id: int, user_id: int, course_id: int,
    authorized_file_ids: Collection[int],
) -> list[dict]:
    quiz = get_review(
        db, review_id=quiz_id, user_id=user_id, course_id=course_id,
        authorized_file_ids=authorized_file_ids, content_type="quiz",
    )
    if quiz is None:
        raise LookupError("No authorized quiz was found.")
    return [
        {"prompt": question["prompt"], "choices": question["choices"]}
        for question in quiz.content_json["questions"]
    ]


def submit_quiz(
    db: Session, *, quiz_id: int, user_id: int, course_id: int,
    authorized_file_ids: Collection[int], answers: list[int],
) -> QuizAttempt:
    quiz = get_review(
        db, review_id=quiz_id, user_id=user_id, course_id=course_id,
        authorized_file_ids=authorized_file_ids, content_type="quiz",
    )
    if quiz is None:
        raise LookupError("No authorized quiz was found.")
    questions = quiz.content_json["questions"]
    if len(answers) != len(questions) or any(
        type(answer) is not int or not 0 <= answer < len(question["choices"])
        for answer, question in zip(answers, questions)
    ):
        raise ValueError("Submit one valid choice index per question.")
    attempt = QuizAttempt(
        user_id=user_id,
        study_content_id=quiz.id,
        score=sum(answer == question["correct_choice"] for answer, question in zip(answers, questions, strict=True)),
        max_score=len(questions),
    )
    db.add(attempt)
    db.flush()
    return attempt
