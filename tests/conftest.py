"""Do not let a developer's enabled local account UI change demo test identities."""
import pytest
from app.core.config import get_settings

@pytest.fixture(autouse=True)
def default_account_mode(monkeypatch):
    monkeypatch.setenv('ACCOUNT_AUTH_ENABLED','false')
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
