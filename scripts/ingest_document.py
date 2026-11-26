"""Ingest a trusted local document into an existing CourseFile record."""
import argparse

from sqlalchemy import select

from app.ai.chunking import chunk_pages
from app.ai.document_parser import extract_pages
from app.db.models import CourseFile, DocumentChunk
from app.db.session import get_session_factory


def ingest_document(file_id: int, path: str, size: int = 1000, overlap: int = 150) -> int:
    chunks = chunk_pages(extract_pages(path), size=size, overlap=overlap)
    if not chunks:
        raise ValueError("No extractable text found in the document.")

    with get_session_factory().begin() as db:
        course_file = db.get(CourseFile, file_id, with_for_update=True)
        if course_file is None:
            raise ValueError(f"Course file {file_id} does not exist.")

        existing = {
            row.chunk_index: row
            for row in db.scalars(select(DocumentChunk).where(DocumentChunk.file_id == file_id))
        }
        for chunk in chunks:
            row = existing.pop(chunk.chunk_index, None)
            if row is None:
                db.add(DocumentChunk(
                    file_id=file_id,
                    chunk_index=chunk.chunk_index,
                    chunk_text=chunk.text,
                    source_page=chunk.source_page,
                ))
            elif (row.chunk_text, row.source_page) != (chunk.text, chunk.source_page):
                row.chunk_text = chunk.text
                row.source_page = chunk.source_page
                row.vector_ref = None
                row.embedding = None

        for stale_chunk in existing.values():
            db.delete(stale_chunk)
        course_file.parse_status = "ready"

    return len(chunks)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file_id", type=int, help="Existing course_files.id")
    parser.add_argument("path", help="Path to the local document for this record")
    parser.add_argument("--size", type=int, default=1000)
    parser.add_argument("--overlap", type=int, default=150)
    args = parser.parse_args()

    try:
        count = ingest_document(args.file_id, args.path, size=args.size, overlap=args.overlap)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Ingestion failed: {exc}\n")
    print(f"Course file {args.file_id}: saved {count} chunks.")


if __name__ == "__main__":
    main()
