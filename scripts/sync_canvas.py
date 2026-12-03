"""Read-only Canvas sync using the same status/lease mechanism as the web app."""
import argparse
from datetime import datetime, timezone
import httpx
from sqlalchemy import select

from app.canvas.client import CanvasClient
from app.canvas.jobs import SyncBusy, claim_sync, run_sync
from app.canvas.sync import synchronize
from app.core.config import get_settings
from app.db.models import CanvasSyncState, User
from app.db.session import get_session_factory


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skip-unavailable-files',action='store_true')
    args=parser.parse_args();settings=get_settings();factory=get_session_factory()
    if not settings.canvas_base_url or not settings.canvas_access_token:
        raise SystemExit('Configure CANVAS_BASE_URL and CANVAS_ACCESS_TOKEN server-side first.')
    user_id=settings.development_user_id
    if user_id is None:
        # Keep first-time setup possible before a local identity exists.
        with factory() as db:
            ids=list(db.scalars(select(User.id).where(User.canvas_base_url==settings.canvas_base_url.rstrip('/'))))
        if len(ids)==1:user_id=ids[0]
        elif ids:raise SystemExit('Select DEVELOPMENT_USER_ID before syncing multiple local accounts.')
    if user_id is None:
        try:
            with CanvasClient(settings.canvas_base_url,settings.canvas_access_token.get_secret_value()) as client:
                with factory() as db:result=synchronize(db,client,skip_unavailable_files=args.skip_unavailable_files)
        except (httpx.HTTPError,ValueError,KeyError):
            raise SystemExit('Initial Canvas sync failed; check credentials, permissions and network.') from None
        now=datetime.now(timezone.utc)
        with factory.begin() as db:
            db.add(CanvasSyncState(user_id=result['user_id'],status='succeeded_with_warnings' if result['warnings'] else 'succeeded',
                progress=100,last_success_at=now,finished_at=now,heartbeat_at=now,message='Initial sync complete',
                counts=result['counts'],warnings=result['warnings'],snapshot=result['snapshot']))
        print(f"Synced {result['courses']} courses. Development user ID: {result['user_id']}")
        return
    try:run_id=claim_sync(factory,user_id)
    except SyncBusy:raise SystemExit('A sync is already running. Check the web app status.') from None
    result=run_sync(factory,user_id,run_id,settings,skip_unavailable_files=args.skip_unavailable_files)
    print(result['message'])
    print('Counts:',result['counts'])
    for warning in result['warnings']:print(warning)
    if result['status']=='failed':raise SystemExit(1)


if __name__=='__main__':main()
