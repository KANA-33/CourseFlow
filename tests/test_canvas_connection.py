import httpx
import pytest

from app.canvas.client import CanvasClient
from scripts.check_canvas import check_connection, main
from app.core.config import get_settings


def test_connection_readonly_and_paginated():
    methods = []
    def handle(request):
        methods.append(request.method)
        if request.url.path.endswith("profile"):
            return httpx.Response(200, json={"id": 1, "name": "Synthetic"})
        if request.url.params.get("page") == "2":
            return httpx.Response(200, json=[{"id": 2}])
        return httpx.Response(200, json=[{"id": 1}], headers={
            "Link": '<https://canvas.example/api/v1/courses?page=2>; rel="next"'})
    with CanvasClient("https://canvas.example", "synthetic", httpx.MockTransport(handle)) as client:
        assert check_connection(client) == 2
    assert methods == ["GET", "GET", "GET"]


def test_connection_invalid_profile():
    with CanvasClient("https://canvas.example", "synthetic", httpx.MockTransport(
        lambda request: httpx.Response(200, json={})
    )) as client:
        with pytest.raises(ValueError):
            check_connection(client)


def test_missing_token_safe_error(monkeypatch):
    monkeypatch.setenv("CANVAS_ACCESS_TOKEN", "")
    get_settings.cache_clear()
    try:
        with pytest.raises(SystemExit, match="repository-root .env"):
            main()
    finally:
        get_settings.cache_clear()
