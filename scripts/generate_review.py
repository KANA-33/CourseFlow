"""Generate study content for a trusted local demo identity and approved test file."""

import argparse
from functools import partial

import httpx
from pydantic import ValidationError

from app.ai.embeddings import embed_texts
from app.ai.review import create_review
from app.ai.review_provider import generate_review
from app.core.config import get_settings
from app.db.session import get_session_factory


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("user_id", type=int)
    parser.add_argument("course_id", type=int)
    parser.add_argument("file_id", type=int)
    parser.add_argument("topic")
    parser.add_argument("--type", choices=("preview", "review", "quiz"), default="review")
    args = parser.parse_args()

    key = get_settings().openai_api_key
    if key is None or not key.get_secret_value():
        parser.exit(1, "Set OPENAI_API_KEY to generate study content.\n")

    try:
        with httpx.Client(
            base_url="https://api.openai.com",
            headers={"Authorization": f"Bearer {key.get_secret_value()}"},
            timeout=60.0,
        ) as client, get_session_factory().begin() as db:
            review = create_review(
                db,
                user_id=args.user_id,
                course_id=args.course_id,
                file_id=args.file_id,
                authorized_file_ids=[args.file_id],
                topic=args.topic,
                embed=partial(embed_texts, client),
                generate=partial(generate_review, client, content_type=args.type),
                content_type=args.type,
            )
    except ValidationError:
        parser.exit(1, "Generation failed: invalid draft structure.\n")
    except (httpx.HTTPError, LookupError, ValueError) as exc:
        parser.exit(1, f"Generation failed: {exc}\n")
    print(f"Saved {args.type} {review.id}.")


if __name__ == "__main__":
    main()
