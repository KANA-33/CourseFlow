"""Index trusted local chunks and retrieve sources within an authorized file scope."""

from collections.abc import Callable, Collection, Sequence
from math import isfinite

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.embeddings import DIMENSIONS
from app.db.models import CourseFile, DocumentChunk, Enrollment

EmbedTexts = Callable[[list[str]], list[list[float]]]


def validate_embedding(vector: Sequence[float]) -> None:
    if len(vector) != DIMENSIONS or not all(isfinite(value) for value in vector) or not any(vector):
        raise ValueError(f"Expected a nonzero, finite {DIMENSIONS}-dimensional embedding.")


def index_document(db: Session, file_id: int, embed: EmbedTexts) -> int:
    """Fill missing embeddings in the caller's transaction."""
    course_file = db.get(CourseFile, file_id, with_for_update=True)
    if course_file is None or course_file.parse_status != "ready":
        raise ValueError("The course file must be imported before indexing.")

    chunks = list(db.scalars(select(DocumentChunk).where(
        DocumentChunk.file_id == file_id,
        DocumentChunk.embedding.is_(None),
    ).order_by(DocumentChunk.chunk_index)))
    for start in range(0, len(chunks), 32):
        batch = chunks[start:start + 32]
        vectors = embed([chunk.chunk_text for chunk in batch])
        if len(vectors) != len(batch):
            raise ValueError("Embedding count does not match the number of chunks.")
        for chunk, vector in zip(batch, vectors, strict=True):
            validate_embedding(vector)
            chunk.embedding = vector
    return len(chunks)


def retrieve_chunks(
    db: Session,
    *,
    user_id: int,
    course_id: int,
    authorized_file_ids: Collection[int],
    query_embedding: Sequence[float],
    limit: int = 5,
) -> list[DocumentChunk]:
    """Search files authorized by the caller for the authenticated user."""
    validate_embedding(query_embedding)
    if not 1 <= limit <= 50:
        raise ValueError("Retrieval limit must be between 1 and 50.")

    distance = DocumentChunk.embedding.cosine_distance(list(query_embedding))
    return list(db.scalars(
        select(DocumentChunk)
        .join(CourseFile, CourseFile.id == DocumentChunk.file_id)
        .where(
            CourseFile.course_id == course_id,
            CourseFile.id.in_(authorized_file_ids),
            CourseFile.parse_status == "ready",
            DocumentChunk.embedding.is_not(None),
            select(Enrollment.user_id).where(
                Enrollment.user_id == user_id,
                Enrollment.course_id == CourseFile.course_id,
            ).exists(),
        )
        .order_by(distance, DocumentChunk.id)
        .limit(limit)
    ))
