"""Account sign-in, server-side sign-out and session inspection."""
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.account_sessions import COOKIE, authenticated_account, issue_session, require_origin, require_transport, throttle_login, utcnow
from app.core.config import get_settings
from app.core.passwords import dummy_hash, hash_password, normalize_email, verify_password
from app.db.models import AccountCredential, User
from app.db.session import get_db

router=APIRouter(prefix='/api/v1/auth',tags=['account authentication'])
DB=Annotated[Session,Depends(get_db)]
bearer=HTTPBearer(auto_error=False)
Credentials=Annotated[HTTPAuthorizationCredentials | None,Depends(bearer)]


class Login(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    email:str=Field(min_length=3,max_length=254)
    password:str=Field(min_length=1,max_length=128,repr=False)
    session_type:Literal['cookie','bearer']='cookie'

    @field_validator('email')
    @classmethod
    def email_value(cls,value):return normalize_email(value)


def enabled(settings):
    if not settings.account_auth_enabled:raise HTTPException(503,'Account login is not enabled')


class Register(Login):
    display_name:str=Field(min_length=1,max_length=100)
    password:str=Field(min_length=12,max_length=128,repr=False)
    confirm_password:str=Field(min_length=12,max_length=128,repr=False)

    @field_validator('display_name')
    @classmethod
    def name_value(cls,value):
        value=value.strip()
        if not value or any(ord(char)<32 for char in value):raise ValueError('Enter a display name on one line')
        return value

    @model_validator(mode='after')
    def matching_passwords(self):
        if self.password!=self.confirm_password:raise ValueError('Passwords do not match')
        return self


def session_response(db,user_id,body,request,response,settings):
    from app.core.account_sessions import lookup_session
    previous=lookup_session(db,request.cookies.get(COOKIE))
    if previous:previous.revoked_at=utcnow()
    token,session=issue_session(db,user_id,settings.auth_session_seconds)
    db.commit()
    response.headers['Cache-Control']='no-store'
    response.headers['Pragma']='no-cache'
    if body.session_type=='cookie':
        response.set_cookie(COOKIE,token,max_age=settings.auth_session_seconds,httponly=True,
                            secure=request.url.scheme=='https',samesite='strict',path='/api/v1')
    result={'token_type':'bearer' if body.session_type=='bearer' else 'cookie','expires_at':session.expires_at}
    if body.session_type=='bearer':result['access_token']=token
    return result


@router.post('/register',status_code=201)
def register(body:Register,request:Request,response:Response,db:DB):
    settings=get_settings();enabled(settings);require_transport(request,settings)
    if body.session_type=='cookie':require_origin(request,settings)
    elif request.headers.get('origin'):raise HTTPException(403,'Native bearer registration must not have a browser Origin')
    throttle_login(db,body.email,request.client.host if request.client else 'unknown',action='register',email_limit=5,ip_limit=10)
    if db.scalar(select(AccountCredential.user_id).where(AccountCredential.email==body.email)) is not None:
        raise HTTPException(409,'This email is already registered. Please sign in')
    try:
        encoded=hash_password(body.password)
        # Always create an unlinked user. Matching an existing Canvas email must
        # never grant access to that student's courses without Canvas authorization.
        user=User(display_name=body.display_name,email=body.email)
        db.add(user);db.flush()
        db.add(AccountCredential(user_id=user.id,email=body.email,password_hash=encoded))
        db.flush()
        return session_response(db,user.id,body,request,response,settings)
    except IntegrityError:
        db.rollback();raise HTTPException(409,'This email is already registered. Please sign in') from None
    except ValueError:
        db.rollback();raise HTTPException(422,'Password cannot be processed. Use 12 to 128 valid characters') from None


@router.post('/login')
def login(body:Login,request:Request,response:Response,db:DB):
    settings=get_settings();enabled(settings);require_transport(request,settings)
    if body.session_type=='cookie':require_origin(request,settings)
    elif request.headers.get('origin'):raise HTTPException(403,'Native bearer login must not have a browser Origin')
    throttle_login(db,body.email,request.client.host if request.client else 'unknown')
    credential=db.scalar(select(AccountCredential).where(AccountCredential.email==body.email))
    valid=verify_password(body.password,credential.password_hash if credential else dummy_hash())
    if not valid or credential is None or not credential.active:
        raise HTTPException(401,'The email or password is incorrect',headers={'WWW-Authenticate':'Bearer'})
    return session_response(db,credential.user_id,body,request,response,settings)


@router.post('/logout',status_code=204)
def logout(request:Request,response:Response,db:DB,credentials:Credentials):
    settings=get_settings();enabled(settings)
    row=authenticated_account(request,db,settings,credentials.credentials if credentials else None)
    row.revoked_at=utcnow();db.commit()
    response.delete_cookie(COOKIE,path='/api/v1',httponly=True,secure=request.url.scheme=='https',samesite='strict')
    response.headers['Cache-Control']='no-store'


@router.get('/session')
def session(request:Request,response:Response,db:DB,credentials:Credentials):
    settings=get_settings();enabled(settings)
    row=authenticated_account(request,db,settings,credentials.credentials if credentials else None)
    user=db.get(User,row.user_id)
    response.headers['Cache-Control']='no-store'
    return {'user':{'id':user.id,'display_name':user.display_name,'email':db.get(AccountCredential,user.id).email},'expires_at':row.expires_at}
