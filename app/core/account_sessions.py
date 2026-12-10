"""Opaque account sessions, transport checks and shared-database login limits."""
from datetime import datetime, timedelta, timezone
import hashlib
from ipaddress import ip_address
import re
import secrets

from fastapi import HTTPException
from sqlalchemy import delete
from app.db.models import AccountCredential, AccountSession, AuthRateBucket, User

COOKIE='courseflow_account_session'


def utcnow():
    return datetime.now(timezone.utc)


def aware(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def require_transport(request,settings):
    if request.url.scheme=='https':return
    try:local=request.client is not None and ip_address(request.client.host).is_loopback
    except ValueError:local=False
    if settings.app_env=='development' and settings.auth_allow_loopback_http and local and request.url.hostname in ('localhost','127.0.0.1','::1'):
        return
    raise HTTPException(403,'Account sign-in requires HTTPS')


def require_origin(request,settings):
    if request.headers.get('origin') not in settings.cors_origins:
        raise HTTPException(403,'Browser origin is not allowed')


def lookup_session(db,token):
    if not token or not re.fullmatch(r'acct_[A-Za-z0-9_-]{43}',token):return None
    row=db.get(AccountSession,hashlib.sha256(token.encode()).hexdigest())
    if row is None or row.revoked_at is not None or aware(row.expires_at)<=utcnow():return None
    credential=db.get(AccountCredential,row.user_id)
    if credential is None or not credential.active or db.get(User,row.user_id) is None:return None
    return row


def authenticated_account(request,db,settings,bearer_token=None):
    if not settings.account_auth_enabled:return None
    require_transport(request,settings)
    token=bearer_token or request.cookies.get(COOKIE)
    if bearer_token is None and request.method not in ('GET','HEAD','OPTIONS'):
        require_origin(request,settings)
    row=lookup_session(db,token)
    if row is None:raise HTTPException(401,'Your session has expired. Please sign in again',headers={'WWW-Authenticate':'Bearer'})
    return row


def issue_session(db,user_id,seconds):
    token='acct_'+secrets.token_urlsafe(32)
    now=utcnow()
    row=AccountSession(token_hash=hashlib.sha256(token.encode()).hexdigest(),user_id=user_id,
                       created_at=now,expires_at=now+timedelta(seconds=seconds))
    db.add(row)
    return token,row


def throttle_login(db,email,host,*,action='login',email_limit=10,ip_limit=30):
    """Atomic counters shared by workers; include successes to bound password work."""
    now=utcnow();window=int(now.timestamp())//900
    db.execute(delete(AuthRateBucket).where(AuthRateBucket.expires_at<now))
    dialect=db.get_bind().dialect.name
    if dialect=='postgresql':from sqlalchemy.dialects.postgresql import insert
    elif dialect=='sqlite':from sqlalchemy.dialects.sqlite import insert
    else:raise HTTPException(503,'Login storage is not supported')
    blocked=False
    for scope,limit in [(f'{action}:ip:{host}',ip_limit),(f'{action}:email:{email}',email_limit)]:
        key=hashlib.sha256(f'{scope}:{window}'.encode()).hexdigest()
        statement=insert(AuthRateBucket).values(bucket_key=key,count=1,expires_at=now+timedelta(minutes=30))
        statement=statement.on_conflict_do_update(index_elements=['bucket_key'],set_={'count':AuthRateBucket.count+1}).returning(AuthRateBucket.count)
        blocked=db.scalar(statement)>limit or blocked
    db.commit()
    if blocked:raise HTTPException(429,'Too many account attempts. Please try again later',headers={'Retry-After':str(900-int(now.timestamp())%900)})
