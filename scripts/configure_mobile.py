"""Enable automatic local-network sessions for the single-account mobile demo."""
import argparse
from pathlib import Path
from dotenv import set_key, unset_key
from app.core.config import get_settings

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--quiet',action='store_true')
    parser.parse_args()
    settings=get_settings()
    if settings.app_env!='development' or not settings.development_user_id or not settings.development_api_token:
        raise SystemExit('Configure the local Canvas account first: python -m scripts.configure_local_web')
    env=str(Path('.env').resolve())
    set_key(env,'MOBILE_ACCESS_ENABLED','true')
    unset_key(env,'MOBILE_PAIRING_HASH')
    Path('.env.mobile-pairing').unlink(missing_ok=True)
    print('Automatic mobile LAN access enabled. No pairing code required. Restart API with --host 0.0.0.0.')

if __name__=='__main__':main()
