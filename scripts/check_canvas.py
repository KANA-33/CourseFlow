"""Read-only Canvas connectivity check; no database or personal data output."""
import httpx

from app.canvas.client import CanvasClient
from app.core.config import get_settings


def check_connection(client):
    profile = client.get("users/self/profile")
    if not isinstance(profile, dict) or not profile.get("id"):
        raise ValueError("Expected a Canvas profile")
    return sum(1 for _ in client.pages(
        "courses?enrollment_type=student&enrollment_state=active"
    ))


def main():
    settings = get_settings()
    if not settings.canvas_base_url or not settings.canvas_access_token or not settings.canvas_access_token.get_secret_value().strip():
        raise SystemExit("Set CANVAS_BASE_URL and CANVAS_ACCESS_TOKEN in the repository-root .env first.")
    try:
        with CanvasClient(settings.canvas_base_url, settings.canvas_access_token.get_secret_value()) as client:
            count = check_connection(client)
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        hint = {401: "Token is invalid or expired.", 403: "Token lacks permission; contact your Canvas administrator.",
                429: "Canvas rate limit reached; retry later."}.get(status, "Check the Canvas URL, token scope and service availability.")
        raise SystemExit(f"Canvas HTTP {status}. {hint}") from None
    except httpx.RequestError:
        raise SystemExit("Canvas network/TLS connection failed. Check network, proxy and certificate settings.") from None
    except (ValueError, KeyError, TypeError):
        raise SystemExit("Canvas URL or response validation failed; no database changes were made.") from None
    print(f"Canvas connected: profile verified; {count} active student courses readable.")
    print("Read-only check complete. No database writes or credential output.")


if __name__ == "__main__":
    main()
