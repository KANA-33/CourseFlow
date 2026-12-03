"""Configure an opt-in loopback demo without printing or exposing credentials."""
import json
import secrets
from pathlib import Path

from dotenv import set_key
from sqlalchemy import select

from app.core.config import get_settings
from app.db.models import User
from app.db.session import get_session_factory


def main():
    settings = get_settings()
    if settings.app_env != "development" or not settings.canvas_base_url:
        raise SystemExit("Requires a development environment and a synced Canvas account.")
    with get_session_factory()() as db:
        users = list(db.scalars(select(User.id).where(User.canvas_base_url == settings.canvas_base_url.rstrip('/'))))
    if len(users) != 1:
        raise SystemExit("Expected exactly one synced Canvas account; choose identity manually.")
    env = str(Path('.env').resolve())
    if not settings.development_api_token or len(settings.development_api_token.get_secret_value()) < 32:
        set_key(env, 'DEVELOPMENT_API_TOKEN', secrets.token_urlsafe(48))
    set_key(env, 'DEVELOPMENT_USER_ID', str(users[0]))
    set_key(env, 'LOCAL_BROWSER_SESSION', 'true')
    set_key(env, 'CORS_ORIGINS', json.dumps([
        f'http://{host}:{port}' for port in (8081, 8082) for host in ('localhost', '127.0.0.1')
    ]))
    print('Local Canvas web identity configured. No credentials displayed. Restart API after changes.')


if __name__ == '__main__':
    main()
