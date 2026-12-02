"""Run only with an authorized Canvas token in the backend environment."""
import httpx
from app.canvas.client import CanvasClient
from app.canvas.sync import synchronize
from app.core.config import get_settings
from app.db.session import get_session_factory


def main():
    settings = get_settings()
    if not settings.canvas_base_url or not settings.canvas_access_token:
        raise SystemExit("Set CANVAS_BASE_URL and CANVAS_ACCESS_TOKEN server-side first.")
    try:
        with CanvasClient(settings.canvas_base_url, settings.canvas_access_token.get_secret_value()) as client:
            with get_session_factory()() as db:
                result = synchronize(db, client)
    except httpx.HTTPStatusError as exc:
        raise SystemExit(f"Canvas returned HTTP {exc.response.status_code}; no sync committed.") from None
    except (httpx.RequestError, ValueError, KeyError):
        raise SystemExit("Canvas request or data validation failed; no sync committed.") from None
    print(f"Synced {result['courses']} courses. Development user ID: {result['user_id']}")


if __name__ == "__main__":
    main()
