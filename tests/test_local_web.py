import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.local_session import COOKIE, valid_session
from app.canvas.client import CanvasClient
from app.canvas.sync import synchronize
from app.core.config import Settings, get_settings
from app.main import app


@pytest.fixture
def local_settings(monkeypatch):
    monkeypatch.setenv('APP_ENV', 'development')
    monkeypatch.setenv('LOCAL_BROWSER_SESSION', 'true')
    monkeypatch.setenv('DEVELOPMENT_API_TOKEN', 'x' * 40)
    monkeypatch.setenv('DEVELOPMENT_USER_ID', '1')
    monkeypatch.setenv('CORS_ORIGINS', '["http://localhost:8082"]')
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_cookie_is_scoped_and_not_api_token(local_settings):
    with TestClient(app, base_url='http://localhost:8000', client=('127.0.0.1', 12345)) as client:
        response = client.post('/api/v1/development/session', headers={'Origin': 'http://localhost:8082'})
        assert response.status_code == 204
        assert 'HttpOnly' in response.headers['set-cookie']
        assert 'SameSite=strict' in response.headers['set-cookie']
        value = response.cookies[COOKIE]
        assert 'x' * 40 not in value
        assert valid_session(value, get_settings())
        assert not valid_session(value + 'tampered', get_settings())


@pytest.mark.parametrize('origin', ['http://evil.example', 'null', 'http://localhost:9999', None])
def test_session_rejects_other_origins(local_settings, origin):
    with TestClient(app, base_url='http://localhost:8000', client=('127.0.0.1', 12345)) as client:
        response = client.post('/api/v1/development/session', headers={'Origin': origin} if origin else {})
        assert response.status_code == 403


def test_session_rejects_network_clients(local_settings):
    with TestClient(app, base_url='http://localhost:8000', client=('192.168.1.20', 12345)) as client:
        assert client.post('/api/v1/development/session', headers={'Origin': 'http://localhost:8082'}).status_code == 403


def test_session_disabled_in_production(local_settings, monkeypatch):
    monkeypatch.setenv('APP_ENV', 'production')
    get_settings.cache_clear()
    with TestClient(app, base_url='http://localhost:8000', client=('127.0.0.1', 12345)) as client:
        assert client.post('/api/v1/development/session', headers={'Origin': 'http://localhost:8082'}).status_code == 403


def test_expired_cookie(local_settings):
    assert not valid_session('1.1.invalid', get_settings())
    assert not valid_session('not-a-cookie', get_settings())
