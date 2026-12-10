"""Explicitly enabled loopback-only browser sessions for a single-user demo."""
import hashlib
import hmac
from ipaddress import ip_address
import time

from fastapi import APIRouter, HTTPException, Request, Response
from app.core.config import get_settings

router = APIRouter()
COOKIE = "courseflow_local_session"


def signature(payload, secret):
    return hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()


def valid_session(value, settings):
    if not settings.local_browser_session or not value or not settings.development_api_token:
        return False
    try:
        user, expiry, digest = value.split(".")
        payload = f"{user}.{expiry}"
        return (int(user) == settings.development_user_id and int(expiry) > time.time()
                and hmac.compare_digest(digest, signature(payload, settings.development_api_token.get_secret_value())))
    except (ValueError, TypeError):
        return False


@router.post("/api/v1/development/session", status_code=204)
def local_session(request: Request, response: Response):
    settings = get_settings()
    if settings.account_auth_enabled:raise HTTPException(403,'Use account sign-in')
    try:
        loopback = request.client is not None and ip_address(request.client.host).is_loopback
    except ValueError:
        loopback = False
    origin = request.headers.get("origin")
    if (settings.app_env != "development" or not settings.local_browser_session or not loopback
            or request.url.hostname not in ("localhost", "127.0.0.1", "::1")
            or origin not in settings.cors_origins or origin is None
            or not origin.startswith(("http://localhost:", "http://127.0.0.1:"))):
        raise HTTPException(403, "Local browser session unavailable")
    if not settings.development_user_id or not settings.development_api_token or len(settings.development_api_token.get_secret_value()) < 32:
        raise HTTPException(503, "Local identity is not configured")
    payload = f"{settings.development_user_id}.{int(time.time()) + 3600}"
    response.set_cookie(COOKIE, payload + "." + signature(payload, settings.development_api_token.get_secret_value()),
                        httponly=True, samesite="strict", max_age=3600, path="/api/v1")
    response.headers["Cache-Control"] = "no-store"
