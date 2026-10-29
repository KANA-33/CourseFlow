import pytest
from app.ai.document_parser import ExtractedPage, extract_pages
from app.ai.chunking import chunk_pages


def test_extract_txt(tmp_path):
    file = tmp_path / "notes.txt"
    file.write_text("Week 1: Introduction to Python", encoding="utf-8")
    assert extract_pages(file) == [ExtractedPage(1, "Week 1: Introduction to Python")]


def test_unsupported(tmp_path):
    file = tmp_path / "notes.doc"
    file.write_text("old format")
    with pytest.raises(ValueError, match="Unsupported"):
        extract_pages(file)


def test_chunks_preserve_page_and_overlap():
    chunks = chunk_pages([ExtractedPage(4, "abcdefghij")], size=6, overlap=2)
    assert [c.text for c in chunks] == ["abcdef", "efghij"]
    assert [c.source_page for c in chunks] == [4, 4]
    assert [c.chunk_index for c in chunks] == [0, 1]


def test_bad_chunk_config():
    with pytest.raises(ValueError):
        chunk_pages([ExtractedPage(1, "sample")], size=10, overlap=10)


def test_extract_pdf_text_layer(tmp_path):
    import fitz
    file = tmp_path / "lecture.pdf"
    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_text((72, 72), "Machine learning overview")
    pdf.save(file)
    pdf.close()
    pages = extract_pages(file)
    assert len(pages) == 1
    assert pages[0].page_number == 1
    assert "Machine learning overview" in pages[0].text


def test_extract_pptx_slide_text(tmp_path):
    from pptx import Presentation
    from pptx.util import Inches
    pres = Presentation()
    slide = pres.slides.add_slide(pres.slide_layouts[6])
    box = slide.shapes.add_textbox(Inches(1), Inches(1), Inches(5), Inches(1))
    box.text = "RAG lecture - retrieval"
    file = tmp_path / "deck.pptx"
    pres.save(file)
    assert extract_pages(file) == [ExtractedPage(1, "RAG lecture - retrieval")]
