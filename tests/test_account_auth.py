"""Cookie/bearer account flows and access controls without external providers."""
from datetime import timedelta
import os
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings
from app.core.account_sessions import COOKIE, utcnow
from app.core.passwords import hash_password, verify_password
from app.db.base import Base
from app.db.models import AccountCredential,AccountSession,Course,Enrollment,User
from app.db.session import get_db
from app.main import app

PASSWORD='Synthetic password 123!'

@pytest.fixture(params=['sqlite','postgres'])
def auth(request,monkeypatch):
    if request.param=='postgres':
        url=os.getenv('COURSEFLOW_TEST_DATABASE_URL')
        if not url:pytest.skip('Disposable PostgreSQL test URL not configured')
        engine=create_engine(url)
    else:
        engine=create_engine('sqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
        @event.listens_for(engine,'connect')
        def foreign_keys(connection,_):connection.execute('PRAGMA foreign_keys=ON')
        Base.metadata.create_all(engine)
    connection=engine.connect();outer=connection.begin()
    db=Session(bind=connection,join_transaction_mode='create_savepoint',expire_on_commit=False)
    # Production password cost is tested separately; use smaller scrypt parameters
    # for repeated protocol/authorization tests, without changing app defaults.
    monkeypatch.setattr('app.core.passwords.N',2**10)
    user=User(display_name='Synthetic student',email=f'{uuid4().hex}@example.test')
    other=User(display_name='Other student',email=f'{uuid4().hex}@example.test')
    course=Course(canvas_base_url='https://canvas.example',canvas_course_id=uuid4().hex,name='Owner course')
    db.add_all([user,other,course]);db.flush()
    db.add_all([AccountCredential(user_id=user.id,email=user.email,password_hash=hash_password(PASSWORD)),
                AccountCredential(user_id=other.id,email=other.email,password_hash=hash_password(PASSWORD)),Enrollment(user_id=user.id,course_id=course.id)])
    db.commit()
    for key,value in {'ACCOUNT_AUTH_ENABLED':'true','APP_ENV':'development','AUTH_ALLOW_LOOPBACK_HTTP':'false','CORS_ORIGINS':'["https://app.example.test"]'}.items():monkeypatch.setenv(key,value)
    get_settings.cache_clear();app.dependency_overrides[get_db]=lambda:db
    with TestClient(app,base_url='https://api.example.test',client=('127.0.0.1',1234)) as client:
        yield SimpleNamespace(client=client,db=db,user=user,other=other,course=course.id,monkeypatch=monkeypatch)
    app.dependency_overrides.clear();get_settings.cache_clear();db.close();outer.rollback();connection.close();engine.dispose()


def login(auth,**kwargs):
    return auth.client.post('/api/v1/auth/login',json={'email':auth.user.email,'password':PASSWORD,**kwargs},headers={'Origin':'https://app.example.test'} if kwargs.get('session_type')!='bearer' else {})


def test_cookie_login_profile_logout_revocation(auth):
    c=auth.client
    assert c.get('/api/v1/me').status_code==401
    r=login(auth);assert r.status_code==200,r.text
    assert 'access_token' not in r.json()
    assert 'HttpOnly' in r.headers['set-cookie'] and 'Secure' in r.headers['set-cookie'] and 'SameSite=strict' in r.headers['set-cookie']
    token=c.cookies.get(COOKIE)
    assert PASSWORD not in r.text and token not in r.text
    assert c.get('/api/v1/me').json()=={'id':auth.user.id,'display_name':'Synthetic student','email':auth.user.email}
    assert c.get('/api/v1/auth/session').json()['user']['id']==auth.user.id
    assert len(c.get('/api/v1/courses').json())==1
    assert c.post('/api/v1/auth/logout',headers={'Origin':'https://app.example.test'}).status_code==204
    assert c.get('/api/v1/me').status_code==401
    assert c.get('/api/v1/me',headers={'Authorization':f'Bearer {token}'}).status_code==401


def test_mobile_bearer_and_user_isolation(auth):
    c=auth.client;r=login(auth,session_type='bearer');assert r.status_code==200
    assert 'set-cookie' not in r.headers
    token=r.json()['access_token'];headers={'Authorization':f'Bearer {token}'}
    assert c.get('/api/v1/me',headers=headers).json()['id']==auth.user.id
    other=c.post('/api/v1/auth/login',json={'email':auth.other.email,'password':PASSWORD,'session_type':'bearer'})
    assert other.status_code==200
    other_headers={'Authorization':f'Bearer {other.json()["access_token"]}'}
    assert c.get('/api/v1/courses',headers=other_headers).json()==[]
    assert c.get(f'/api/v1/courses/{auth.course}/assignments',headers=other_headers).status_code==404
    assert c.get('/api/v1/canvas/connection',headers=other_headers).json()['status']=='disconnected'
    assert c.post('/api/v1/auth/logout',headers=headers).status_code==204
    assert c.get('/api/v1/me',headers=headers).status_code==401
    assert c.get('/api/v1/me',headers=other_headers).status_code==200


def test_expiry_inactive_and_tampered_token(auth):
    c=auth.client;token=login(auth,session_type='bearer').json()['access_token']
    headers={'Authorization':f'Bearer {token}'}
    assert c.get('/api/v1/me',headers={'Authorization':f'Bearer {token[:-1]}X'}).status_code==401
    row=auth.db.scalar(select(AccountSession).where(AccountSession.user_id==auth.user.id));row.expires_at=utcnow()-timedelta(seconds=1);auth.db.commit()
    assert c.get('/api/v1/me',headers=headers).status_code==401
    token=login(auth,session_type='bearer').json()['access_token']
    auth.db.get(AccountCredential,auth.user.id).active=False;auth.db.commit()
    assert c.get('/api/v1/me',headers={'Authorization':f'Bearer {token}'}).status_code==401
    assert login(auth).status_code==401


def test_csrf_transport_and_no_legacy_bypass(auth):
    c=auth.client
    assert c.post('/api/v1/auth/login',json={'email':auth.user.email,'password':PASSWORD}).status_code==403
    assert c.post('/api/v1/auth/login',json={'email':auth.user.email,'password':PASSWORD},headers={'Origin':'https://evil.example'}).status_code==403
    assert login(auth).status_code==200
    assert c.post('/api/v1/auth/logout').status_code==403
    assert c.post('/api/v1/auth/logout',headers={'Origin':'https://evil.example'}).status_code==403
    assert c.get('/api/v1/me').status_code==200
    assert c.post('/api/v1/development/session',headers={'Origin':'https://app.example.test'}).status_code==403
    assert c.post('/api/v1/development/mobile/session').status_code==403
    r=c.post('http://localhost:8000/api/v1/auth/login',json={'email':auth.user.email,'password':PASSWORD},headers={'Origin':'https://app.example.test'})
    assert r.status_code==403


def test_login_errors_redacted_and_rate_limited(auth):
    c=auth.client;origin={'Origin':'https://app.example.test'}
    secret='sensitive-'+('x'*130)
    r=c.post('/api/v1/auth/login',json={'email':auth.user.email,'password':secret},headers=origin)
    assert r.status_code==422 and secret not in r.text
    wrong=c.post('/api/v1/auth/login',json={'email':auth.user.email,'password':'wrong'},headers=origin)
    missing=c.post('/api/v1/auth/login',json={'email':'missing@example.test','password':'wrong'},headers=origin)
    assert wrong.status_code==missing.status_code==401 and wrong.json()==missing.json()
    for _ in range(9):last=c.post('/api/v1/auth/login',json={'email':auth.user.email,'password':'wrong'},headers=origin)
    assert last.status_code==401
    blocked=login(auth);assert blocked.status_code==429 and int(blocked.headers['retry-after'])>0


def test_explicit_http_exception_is_loopback_development_only(auth):
    auth.monkeypatch.setenv('AUTH_ALLOW_LOOPBACK_HTTP','true');get_settings.cache_clear()
    r=auth.client.post('http://localhost:8000/api/v1/auth/login',json={'email':auth.user.email,'password':PASSWORD},headers={'Origin':'https://app.example.test'})
    assert r.status_code==200 and 'Secure;' not in r.headers['set-cookie']
    auth.monkeypatch.setenv('APP_ENV','production');get_settings.cache_clear()
    assert auth.client.post('http://localhost:8000/api/v1/auth/login',json={'email':auth.user.email,'password':PASSWORD},headers={'Origin':'https://app.example.test'}).status_code==403


def test_new_login_rotates_old_cookie_session(auth):
    first=login(auth);assert first.status_code==200
    token=auth.client.cookies.get(COOKIE)
    assert login(auth).status_code==200
    assert auth.client.get('/api/v1/me',headers={'Authorization':f'Bearer {token}'}).status_code==401
    assert auth.client.get('/api/v1/me').status_code==200


def test_production_password_hash_parameters_and_salt():
    first=hash_password(PASSWORD);second=hash_password(PASSWORD)
    assert first.startswith('scrypt$131072$8$1$') and first!=second
    assert verify_password(PASSWORD,first) and not verify_password('wrong',first)


def test_provisioning_existing_user_preserves_user_and_stores_only_hash(auth,monkeypatch):
    import sys
    from sqlalchemy.orm import sessionmaker
    from scripts import create_account
    user=User(display_name='Existing Canvas user',email=f'{uuid4().hex}@example.test',canvas_base_url='https://canvas.example',canvas_user_id=uuid4().hex)
    auth.db.add(user);auth.db.commit();user_id=user.id
    factory=sessionmaker(bind=auth.db.get_bind(),join_transaction_mode='create_savepoint',expire_on_commit=False)
    monkeypatch.setattr(create_account,'get_session_factory',lambda:factory)
    monkeypatch.setattr(create_account,'getpass',lambda _:PASSWORD)
    monkeypatch.setattr(sys,'argv',['create_account','--user-id',str(user_id)])
    create_account.main()
    credential=auth.db.get(AccountCredential,user_id)
    assert credential.email==user.email and credential.password_hash!=PASSWORD
    assert verify_password(PASSWORD,credential.password_hash)
    assert auth.db.get(User,user_id).canvas_user_id==user.canvas_user_id
    r=auth.client.post('/api/v1/auth/login',json={'email':user.email,'password':PASSWORD,'session_type':'bearer'})
    assert r.status_code==200
    token=r.json()['access_token']
    monkeypatch.setattr(sys,'argv',['create_account','--user-id',str(user_id),'--reset'])
    create_account.main();auth.db.expire_all()
    assert auth.client.get('/api/v1/me',headers={'Authorization':f'Bearer {token}'}).status_code==401


def registration(auth,**values):
    payload={'display_name':'New Student','email':f'{uuid4().hex}@example.test','password':PASSWORD,'confirm_password':PASSWORD,**values}
    return auth.client.post('/api/v1/auth/register',json=payload,headers={'Origin':'https://app.example.test'} if payload.get('session_type')!='bearer' else {})


def test_registration_creates_unlinked_account_and_auto_login(auth):
    email=f'{uuid4().hex}@example.test'
    r=registration(auth,email=f' {email.upper()} ',display_name=' New Student ')
    assert r.status_code==201,r.text
    assert 'access_token' not in r.json() and 'HttpOnly' in r.headers['set-cookie']
    profile=auth.client.get('/api/v1/me').json()
    assert profile['email']==email and profile['display_name']=='New Student'
    assert profile['id'] not in (auth.user.id,auth.other.id)
    credential=auth.db.get(AccountCredential,profile['id'])
    assert credential.password_hash!=PASSWORD and verify_password(PASSWORD,credential.password_hash)
    assert auth.client.get('/api/v1/courses').json()==[]
    assert auth.client.get('/api/v1/canvas/connection').json()['status']=='disconnected'
    assert registration(auth,email=email.upper()).status_code==409
    assert auth.client.post('/api/v1/auth/logout',headers={'Origin':'https://app.example.test'}).status_code==204
    logged=auth.client.post('/api/v1/auth/login',json={'email':email,'password':PASSWORD,'session_type':'bearer'})
    assert logged.status_code==200


def test_native_registration_and_email_cannot_claim_canvas_data(auth):
    canvas_user=User(display_name='Existing Canvas owner',email=f'{uuid4().hex}@example.test',canvas_base_url='https://canvas.example',canvas_user_id=uuid4().hex)
    auth.db.add(canvas_user);auth.db.flush();auth.db.add(Enrollment(user_id=canvas_user.id,course_id=auth.course));auth.db.commit()
    r=registration(auth,email=canvas_user.email,session_type='bearer')
    assert r.status_code==201 and 'set-cookie' not in r.headers
    headers={'Authorization':f'Bearer {r.json()["access_token"]}'}
    profile=auth.client.get('/api/v1/me',headers=headers).json()
    assert profile['id']!=canvas_user.id
    assert auth.client.get('/api/v1/courses',headers=headers).json()==[]
    assert auth.client.get(f'/api/v1/courses/{auth.course}/assignments',headers=headers).status_code==404
    assert auth.db.get(AccountCredential,canvas_user.id) is None


def test_registration_validation_csrf_and_password_redaction(auth):
    assert registration(auth,password='short',confirm_password='short').status_code==422
    r=registration(auth,confirm_password='Different password 123!')
    assert r.status_code==422 and PASSWORD not in r.text and 'Different password' not in r.text
    assert registration(auth,display_name='   ').status_code==422
    assert registration(auth,email='invalid').status_code==422
    assert registration(auth,user_id=auth.user.id).status_code==422
    body={'display_name':'Test','email':'test@example.test','password':PASSWORD,'confirm_password':PASSWORD}
    assert auth.client.post('/api/v1/auth/register',json=body).status_code==403
    assert auth.client.post('http://localhost:8000/api/v1/auth/register',json=body,headers={'Origin':'https://app.example.test'}).status_code==403


def test_registration_has_separate_ip_throttle(auth):
    for _ in range(10):
        r=registration(auth);assert r.status_code==201,r.text
    assert registration(auth).status_code==429
    # Registration abuse does not consume the separate sign-in bucket.
    assert login(auth).status_code==200


def test_trusted_demo_link_preserves_session_and_existing_canvas_records(auth,monkeypatch):
    from scripts import link_demo_account
    from types import SimpleNamespace
    target=User(display_name='Configured Canvas student',canvas_base_url='https://canvas.example',canvas_user_id=uuid4().hex)
    auth.db.add(target);auth.db.flush();auth.db.add(Enrollment(user_id=target.id,course_id=auth.course));auth.db.commit()
    r=auth.client.post('/api/v1/auth/login',json={'email':auth.other.email,'password':PASSWORD,'session_type':'bearer'})
    token=r.json()['access_token']
    monkeypatch.setattr(link_demo_account,'get_settings',lambda:SimpleNamespace(development_user_id=target.id))
    link_demo_account.link_login(auth.db,auth.other.id,target.id);auth.db.commit();auth.db.expire_all()
    headers={'Authorization':f'Bearer {token}'}
    assert auth.client.get('/api/v1/me',headers=headers).json()['id']==target.id
    assert auth.client.get('/api/v1/courses',headers=headers).json()[0]['id']==auth.course
    assert verify_password(PASSWORD,auth.db.get(AccountCredential,target.id).password_hash)
    assert auth.db.get(AccountCredential,auth.other.id) is None
    assert auth.db.get(User,auth.other.id) is not None


def test_trusted_demo_link_refuses_users_with_learning_records(auth,monkeypatch):
    from scripts import link_demo_account
    from types import SimpleNamespace
    target=User(display_name='Configured Canvas student',canvas_base_url='https://canvas.example',canvas_user_id=uuid4().hex)
    auth.db.add(target);auth.db.commit()
    monkeypatch.setattr(link_demo_account,'get_settings',lambda:SimpleNamespace(development_user_id=target.id))
    with pytest.raises(ValueError,match='learning records'):
        link_demo_account.link_login(auth.db,auth.user.id,target.id)
    assert auth.db.get(AccountCredential,auth.user.id) is not None
