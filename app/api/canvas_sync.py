from fastapi import APIRouter, BackgroundTasks, HTTPException

from app.api.coursework import Identity
from app.canvas.jobs import SyncBusy, claim_sync, read_status, run_sync
from app.core.config import get_settings
from app.db.session import get_session_factory

router=APIRouter(prefix='/api/v1/canvas/sync',tags=['canvas sync'])


@router.get('')
def sync_status(user_id:Identity):
    return read_status(get_session_factory(),user_id)


@router.post('',status_code=202)
def start_sync(background:BackgroundTasks,user_id:Identity):
    settings=get_settings()
    if not settings.canvas_base_url or not settings.canvas_access_token or not settings.canvas_access_token.get_secret_value():
        raise HTTPException(503,'Canvas credentials are not configured')
    factory=get_session_factory()
    try:run_id=claim_sync(factory,user_id)
    except SyncBusy:raise HTTPException(409,'A sync is already running') from None
    except ValueError:raise HTTPException(401,'Account unavailable') from None
    background.add_task(run_sync,factory,user_id,run_id,settings)
    return read_status(factory,user_id)
