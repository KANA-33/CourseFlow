"""Enable the local mobile demo and issue a one-time device pairing code."""
import secrets
import time
from pathlib import Path

from dotenv import set_key

from app.api.mobile_session import PAIRING_DIRECTORY, pairing_path
from app.core.config import get_settings


def main():
    settings = get_settings()
    token = settings.development_api_token
    if (settings.app_env != "development" or not settings.development_user_id
            or token is None or len(token.get_secret_value()) < 32):
        raise SystemExit("Configure the local Canvas account first: python -m scripts.configure_local_web")

    set_key(str(Path(".env").resolve()), "MOBILE_ACCESS_ENABLED", "true")
    PAIRING_DIRECTORY.mkdir(exist_ok=True)
    for path in PAIRING_DIRECTORY.iterdir():
        if path.is_file() and time.time() - path.stat().st_mtime > 600:
            path.unlink(missing_ok=True)
    code = secrets.token_hex(16)
    pairing_path(code).write_text(str(int(time.time()) + 600), encoding="ascii")
    print(f"One-time mobile pairing code (10 minutes): {code}")
    print("If mobile access was disabled, restart the API with --host 0.0.0.0.")


if __name__ == "__main__":
    main()
