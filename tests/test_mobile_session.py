import time
import pytest
from fastapi.testclient import TestClient
from app.api import mobile_session
from app.api.mobile_session import valid_mobile_session
from app.core.config import get_settings
from app.main import app

@pytest.fixture
def settings(monkeypatch, tmp_path):
    monkeypatch.setattr(mobile_session, 'PAIRING_DIRECTORY', tmp_path)
    for key,value in {'APP_ENV':'development','MOBILE_ACCESS_ENABLED':'true','DEVELOPMENT_API_TOKEN':'x'*40,'DEVELOPMENT_USER_ID':'1'}.items():monkeypatch.setenv(key,value)
    get_settings.cache_clear()
    yield get_settings()
    get_settings.cache_clear()

def test_native_session_requires_one_time_pairing_and_supports_renewal(settings):
    code = 'test-pairing-code'
    mobile_session.pairing_path(code).write_text(str(int(time.time()) + 600), encoding='ascii')
    with TestClient(app,client=('192.168.1.2',4567)) as c:
        path = '/api/v1/development/mobile/session'
        assert c.post(path).status_code == 401
        assert c.post(path, json={'pairing_code': 'wrong-code'}).status_code == 401
        r = c.post(path, json={'pairing_code': code})
        assert r.status_code==200
        token=r.json()['access_token']
        assert 'x'*40 not in token
        assert valid_mobile_session(token,settings)
        assert not valid_mobile_session(token+'tamper',settings)
        assert r.headers['cache-control']=='no-store'
        assert c.post(path, json={'pairing_code': code}).status_code == 401
        assert c.post(path, headers={'Authorization': f'Bearer {token}'}).status_code == 200
        assert c.post(path, headers={'Authorization': 'Bearer invalid'}).status_code == 401

@pytest.mark.parametrize('host,origin',[('8.8.8.8',None),('192.168.1.2','http://evil.example')])
def test_session_rejects_public_clients_and_browser_origins(settings,host,origin):
    with TestClient(app,client=(host,4567)) as c:
        assert c.post('/api/v1/development/mobile/session',headers={'Origin':origin} if origin else {}).status_code==403

def test_disabled_and_production_sessions_rejected(settings,monkeypatch):
    for key,value in [('MOBILE_ACCESS_ENABLED','false'),('APP_ENV','production')]:
        monkeypatch.setenv(key,value);get_settings.cache_clear()
        with TestClient(app,client=('192.168.1.2',4567)) as c:
            assert c.post('/api/v1/development/mobile/session').status_code==403

def test_expired_session_rejected(settings):
    from app.api.local_session import signature
    payload=f'mobile3.1.{int(time.time())-1}'
    token=payload+'.'+signature(payload,settings.development_api_token.get_secret_value()+':lan-demo')
    assert not valid_mobile_session(token,settings)


def test_expired_pairing_code_is_rejected(settings):
    code = 'expired-pairing-code'
    mobile_session.pairing_path(code).write_text(str(int(time.time()) - 1), encoding='ascii')
    with TestClient(app, client=('192.168.1.2', 4567)) as client:
        assert client.post('/api/v1/development/mobile/session', json={'pairing_code': code}).status_code == 401
