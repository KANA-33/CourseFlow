"""Preview parsing without an AI key or database. Run with --help."""
import argparse
import json
from app.ai.document_parser import extract_pages
from app.ai.chunking import chunk_pages


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract and chunk a local PDF/PPTX/TXT/MD")
    parser.add_argument("path")
    parser.add_argument("--size", type=int, default=1000)
    parser.add_argument("--overlap", type=int, default=150)
    args = parser.parse_args()
    pages = extract_pages(args.path)
    chunks = chunk_pages(pages, size=args.size, overlap=args.overlap)
    print(json.dumps({"pages_with_text": len(pages), "chunks": [
        {"index": c.chunk_index, "source_page": c.source_page, "length": len(c.text), "preview": c.text[:120]}
        for c in chunks]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
