"""Send the chunks of an approved local test document to the embedding provider."""

import argparse
from functools import partial

import httpx

from app.ai.embeddings import embed_texts
from app.ai.retrieval import index_document
from app.core.config import get_settings
from app.db.session import get_session_factory


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file_id", type=int, help="Existing imported course_files.id")
    args = parser.parse_args()
    key = get_settings().openai_api_key
    if key is None or not key.get_secret_value():
        parser.exit(1, "Set OPENAI_API_KEY to index a document.\n")

    try:
        with httpx.Client(
            base_url="https://api.openai.com",
            headers={"Authorization": f"Bearer {key.get_secret_value()}"},
            timeout=30.0,
        ) as client, get_session_factory().begin() as db:
            count = index_document(db, args.file_id, partial(embed_texts, client))
    except (httpx.HTTPError, ValueError) as exc:
        parser.exit(1, f"Indexing failed: {exc}\n")
    print(f"Course file {args.file_id}: indexed {count} chunks.")


if __name__ == "__main__":
    main()
