"""Durable sync status with a database lease shared by web and CLI runners."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.canvas.client import CanvasClient
from app.canvas.sync import IdentityMismatch, SupersededSync, synchronize
from app.db.models import CanvasSyncState, User

LEASE=timedelta(minutes=15)


class SyncBusy(Exception):
    pass


def utc(value):
    return value.replace(tzinfo=timezone.utc) if value is not None and value.tzinfo is None else value


def status_payload(state):
    if state is None:return {'status':'idle','progress':0,'message':None,'warnings':[],'notices':[],'counts':{},'last_success_at':None,'started_at':None,'finished_at':None,'run_id':None}
    return {key:(utc(getattr(state,key)).isoformat() if getattr(state,key) is not None else None)
            for key in ('started_at','finished_at','last_success_at')} | {
        key:getattr(state,key) for key in ('status','progress','message','warnings','counts','run_id')} | {
        'notices':[{'course_id':int(course_id),'message':entry['file_access_notice']}
                   for course_id,entry in (state.snapshot or {}).items() if entry.get('file_access_notice')]}


def read_status(factory,user_id):
    with factory.begin() as db:
        state=db.scalar(select(CanvasSyncState).where(CanvasSyncState.user_id==user_id).with_for_update())
        if state is not None and state.status=='running' and (state.heartbeat_at is None or utc(state.heartbeat_at)<datetime.now(timezone.utc)-LEASE):
            state.status='failed';state.message='The previous sync was interrupted. Retry to start again.';state.finished_at=datetime.now(timezone.utc)
        return status_payload(state)


def claim_sync(factory,user_id):
    run_id=str(uuid4());now=datetime.now(timezone.utc)
    try:
        with factory.begin() as db:
            state=db.scalar(select(CanvasSyncState).where(CanvasSyncState.user_id==user_id).with_for_update())
            if state is None:
                if db.get(User,user_id) is None:raise ValueError('Account missing')
                state=CanvasSyncState(user_id=user_id,warnings=[],counts={});db.add(state)
            elif state.status=='running' and state.heartbeat_at is not None and utc(state.heartbeat_at)>now-LEASE:
                raise SyncBusy()
            state.run_id=run_id;state.status='running';state.started_at=now;state.heartbeat_at=now
            state.finished_at=None;state.progress=0;state.message='Connecting to Canvas';state.warnings=[]
    except IntegrityError:
        raise SyncBusy() from None
    return run_id


def run_sync(factory,user_id,run_id,settings,*,transport=None,skip_unavailable_files=True):
    def progress(percent,message):
        with factory.begin() as db:
            state=db.scalar(select(CanvasSyncState).where(CanvasSyncState.user_id==user_id).with_for_update())
            if state is None or state.run_id!=run_id or state.status!='running':raise SupersededSync()
            state.progress=percent;state.message=message;state.heartbeat_at=datetime.now(timezone.utc)
    try:
        with factory() as db:
            user=db.get(User,user_id)
            if user is None or user.canvas_base_url!=settings.canvas_base_url.rstrip('/') or not user.canvas_user_id:
                raise IdentityMismatch()
            expected=user.canvas_user_id
        with CanvasClient(settings.canvas_base_url,settings.canvas_access_token.get_secret_value(),transport) as client:
            with factory() as db:
                synchronize(db,client,skip_unavailable_files=skip_unavailable_files,allow_permission_changes=True,
                            expected_identity=expected,run_id=run_id,progress=progress)
        return read_status(factory,user_id)
    except SupersededSync:
        return read_status(factory,user_id)
    except Exception as exc:
        revoke=False
        if isinstance(exc,IdentityMismatch):
            message='Canvas account mismatch. Check the configured account and token.';revoke=True
        elif isinstance(exc,httpx.HTTPStatusError):
            code=exc.response.status_code
            if code in (401,403):message='Canvas authorization expired or was denied. Update the token and retry.';revoke=True
            elif code==429:message='Canvas rate limit reached. Wait before retrying.'
            else:message=f'Canvas returned HTTP {code}. Retry later.'
        elif isinstance(exc,httpx.RequestError):message='Canvas network request failed. Check your connection and retry.'
        else:message='Sync failed during data validation or database update. No partial snapshot was committed.'
        with factory.begin() as db:
            state=db.scalar(select(CanvasSyncState).where(CanvasSyncState.user_id==user_id).with_for_update())
            if state is not None and state.run_id==run_id:
                state.status='failed';state.message=message;state.finished_at=datetime.now(timezone.utc);state.heartbeat_at=state.finished_at
                if revoke:state.snapshot={}
        return read_status(factory,user_id)
