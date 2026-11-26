"""Generate and read reviews using a verified identity and file scope."""

from collections.abc import Iterator
from typing import Annotated, Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException, Path
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy.orm import Session

from app.ai.embeddings import embed_texts
from app.ai.review import ReviewSourceUnavailable, create_review, get_review
from app.ai.review_provider import generate_review
from app.api.access import get_authenticated_user_id, get_authorized_file_ids
from app.core.config import get_settings
from app.db.models import StudyContent
from app.db.session import get_db

router = APIRouter(prefix="/api/v1/courses/{course_id}/study-content", tags=["study content"])

PositivePathId = Annotated[int, Path(gt=0)]
AuthenticatedUser = Annotated[int, Depends(get_authenticated_user_id)]
AuthorizedFiles = Annotated[frozenset[int], Depends(get_authorized_file_ids)]
Database = Annotated[Session, Depends(get_db)]


class ReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    file_id: int = Field(gt=0)
    topic: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    content_type: Literal["review"] = "review"


class ReviewCitation(BaseModel):
    chunk_id: int
    file_id: int
    source_page: int | None


class ReviewResponse(BaseModel):
    id: int
    course_id: int
    file_id: int
    content_type: Literal["review"] = "review"
    title: str
    summary: str
    citations: list[ReviewCitation]

    @classmethod
    def from_record(cls, review: StudyContent) -> "ReviewResponse":
        return cls(
            id=review.id,
            course_id=review.course_id,
            file_id=review.source_file_id,
            title=review.title,
            summary=review.content_json["summary"],
            citations=review.content_json["citations"],
        )


def get_openai_client() -> Iterator[httpx.Client | None]:
    key = get_settings().openai_api_key
    if key is None or not key.get_secret_value():
        yield None
        return

    with httpx.Client(
        base_url="https://api.openai.com",
        headers={"Authorization": f"Bearer {key.get_secret_value()}"},
        timeout=30.0,
    ) as client:
        yield client


@router.post("", response_model=ReviewResponse, status_code=201)
def generate_study_review(
    course_id: PositivePathId,
    request: ReviewRequest,
    user_id: AuthenticatedUser,
    authorized_files: AuthorizedFiles,
    db: Database,
    client: Annotated[httpx.Client | None, Depends(get_openai_client)],
) -> ReviewResponse:
    def require_client() -> httpx.Client:
        if client is None:
            raise HTTPException(status_code=503, detail="Review generation unavailable")
        return client

    if request.file_id not in authorized_files:
        raise HTTPException(status_code=404, detail="Review source unavailable")

    try:
        with db.begin():
            review = create_review(
                db,
                user_id=user_id,
                course_id=course_id,
                file_id=request.file_id,
                authorized_file_ids=authorized_files,
                topic=request.topic,
                embed=lambda texts: embed_texts(require_client(), texts),
                generate=lambda topic, sources: generate_review(require_client(), topic, sources),
            )
            response = ReviewResponse.from_record(review)
    except ReviewSourceUnavailable:
        raise HTTPException(status_code=404, detail="Review source unavailable") from None
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        raise HTTPException(status_code=502, detail="Review generation failed") from None
    return response


@router.get("/{content_id}", response_model=ReviewResponse)
def read_study_review(
    course_id: PositivePathId,
    content_id: PositivePathId,
    user_id: AuthenticatedUser,
    authorized_files: AuthorizedFiles,
    db: Database,
) -> ReviewResponse:
    review = get_review(
        db,
        review_id=content_id,
        user_id=user_id,
        course_id=course_id,
        authorized_file_ids=authorized_files,
    )
    if review is None:
        raise HTTPException(status_code=404, detail="Review unavailable")
    return ReviewResponse.from_record(review)
