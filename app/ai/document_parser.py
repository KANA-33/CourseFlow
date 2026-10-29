"""Local-only text extraction. No external network, no OCR.

Scanned/image PDFs are not supported yet. User upload/permissions/storage will
be added in a later sprint rather than exposing an unauthenticated upload API.
"""
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ExtractedPage:
    page_number: int
    text: str


def extract_pages(path: str | Path) -> list[ExtractedPage]:
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(file_path)
    suffix = file_path.suffix.lower()
    pages: list[ExtractedPage] = []

    if suffix in {".txt", ".md"}:
        text = file_path.read_text(encoding="utf-8").strip()
        return [ExtractedPage(1, text)] if text else []

    if suffix == ".pdf":
        import fitz  # PyMuPDF
        with fitz.open(file_path) as document:
            for idx, page in enumerate(document, start=1):
                text = page.get_text("text").strip()
                if text:
                    pages.append(ExtractedPage(idx, text))
        return pages

    if suffix == ".pptx":
        from pptx import Presentation
        pres = Presentation(str(file_path))
        for idx, slide in enumerate(pres.slides, start=1):
            text = "\n".join(shape.text.strip() for shape in slide.shapes if shape.has_text_frame and shape.text.strip())
            if text:
                pages.append(ExtractedPage(idx, text))
        return pages

    raise ValueError(f"Unsupported file type: {suffix}. Use PDF, PPTX, TXT or MD.")
