"""Deterministic page-aware chunking: each chunk retains a source page."""
from dataclasses import dataclass
from app.ai.document_parser import ExtractedPage


@dataclass(frozen=True)
class TextChunk:
    chunk_index: int
    source_page: int
    text: str


def chunk_pages(pages: list[ExtractedPage], size: int = 1000, overlap: int = 150) -> list[TextChunk]:
    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError("Require size > 0 and 0 <= overlap < size")
    chunks: list[TextChunk] = []
    stride = size - overlap
    for page in pages:
        text = " ".join(page.text.split())
        for start in range(0, len(text), stride):
            piece = text[start:start + size]
            if piece:
                chunks.append(TextChunk(len(chunks), page.page_number, piece))
            if start + size >= len(text):
                break
    return chunks
