from fastapi.testclient import TestClient
from app.main import app


def test_health():
    response = TestClient(app).get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "courseflow-backend"}


def test_review_endpoints_require_authentication():
    with TestClient(app) as client:
        path = "/api/v1/courses/1/study-content"
        response = client.post(path, json={"file_id": 1, "topic": "Loops"}, headers={"X-User-ID": "1"})
        assert response.status_code == 401
        assert client.get(f"{path}/1", headers={"X-User-ID": "1"}).status_code == 401
        assert client.post(f"{path}/1/attempts", json={"answers": [0]}).status_code == 401
