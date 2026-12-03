import httpx
import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.canvas.client import CanvasClient
from app.canvas.sync import synchronize
from app.core.config import get_settings
from app.db.base import Base
from app.db.models import Assignment, Course, Enrollment, StudyTask, User
from app.db.session import get_db
from app.main import app


@pytest.fixture(params=["sqlite", "postgres"])
def db(request):
    if request.param == "postgres":
        url = os.getenv("COURSEFLOW_TEST_DATABASE_URL")
        if not url:
            pytest.skip("PostgreSQL test URL is not configured")
        engine = create_engine(url)
        with engine.connect() as connection:
            with connection.begin() as outer:
                with Session(bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False) as session:
                    yield session
                outer.rollback()
        engine.dispose()
        return
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    @event.listens_for(engine, "connect")
    def enable_fk(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")
    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as session:
        yield session
    engine.dispose()


def transport(fail=False):
    def handle(request):
        assert request.headers["authorization"] == "Bearer secret"
        path = request.url.path
        if path.endswith("/profile"):
            return httpx.Response(200, json={"id": 7, "name": "Test student"})
        if path == "/api/v1/courses":
            return httpx.Response(200, json=[{"id": 42, "name": "Physics"}])
        if path.endswith("/assignments"):
            if fail:
                return httpx.Response(403)
            return httpx.Response(200, json=[{"id": 99, "name": "Homework", "due_at": "2026-12-12T12:00:00Z"}])
        return httpx.Response(200, json=[])
    return httpx.MockTransport(handle)


def test_sync_repeatable_preserves_tasks(db):
    with CanvasClient("https://canvas.example", "secret", transport()) as client:
        first = synchronize(db, client)
        course_id = db.scalar(select(Course.id))
        db.add(StudyTask(user_id=first["user_id"], course_id=course_id, title="Keep me"))
        db.commit()
        second = synchronize(db, client)
    assert second == first
    assert len(db.scalars(select(Course)).all()) == 1
    assert len(db.scalars(select(Assignment)).all()) == 1
    assert len(db.scalars(select(StudyTask)).all()) == 1


def test_sync_failure_writes_nothing(db):
    with CanvasClient("https://canvas.example", "secret", transport(fail=True)) as client:
        with pytest.raises(httpx.HTTPStatusError):
            synchronize(db, client)
    assert db.scalar(select(User)) is None


@pytest.mark.parametrize('skip_files', [False, True])
def test_files_403_requires_explicit_opt_in(db, skip_files):
    original = transport()
    def handle(request):
        if request.url.path.endswith('/files'):
            return httpx.Response(403)
        return original.handle_request(request)
    with CanvasClient('https://canvas.example', 'secret', httpx.MockTransport(handle)) as client:
        if skip_files:
            result = synchronize(db, client, skip_unavailable_files=True)
            assert result['unavailable_file_lists'] == 1
            assert db.scalar(select(Assignment)) is not None
        else:
            with pytest.raises(httpx.HTTPStatusError):
                synchronize(db, client)
            assert db.scalar(select(User)) is None


def test_pagination_and_token_origin():
    calls = []
    def handle(request):
        calls.append(request)
        if request.url.params.get("page") == "2":
            return httpx.Response(200, json=[{"id": 2}])
        return httpx.Response(200, json=[{"id": 1}], headers={"Link": '<https://canvas.example/api/v1/courses?page=2>; rel="next"'})
    with CanvasClient("https://canvas.example", "secret", httpx.MockTransport(handle)) as client:
        assert [row["id"] for row in client.pages("courses")] == [1, 2]
    assert len(calls) == 2


@pytest.mark.parametrize("next_url", ["https://evil.example/api/v1/courses", "http://canvas.example/api/v1/courses", "https://canvas.example/not-api"])
def test_rejects_unsafe_next_page(next_url):
    calls = []
    def handle(request):
        calls.append(request)
        return httpx.Response(200, json=[], headers={"Link": f'<{next_url}>; rel="next"'})
    with CanvasClient("https://canvas.example", "secret", httpx.MockTransport(handle)) as client:
        with pytest.raises(ValueError):
            list(client.pages("courses"))
    assert len(calls) == 1


@pytest.mark.parametrize("origin", ["http://canvas.example", "https://canvas.example/path", "https://user:pass@canvas.example"])
def test_rejects_invalid_base(origin):
    with pytest.raises(ValueError):
        CanvasClient(origin, "secret")


@pytest.fixture
def api(db, monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("DEVELOPMENT_API_TOKEN", "x" * 40)
    monkeypatch.setenv("DEVELOPMENT_USER_ID", "1")
    get_settings.cache_clear()
    with db.begin():
        db.add_all([User(id=1, display_name="One"), User(id=2, display_name="Two")])
        db.add_all([Course(id=1, canvas_base_url="https://canvas.example", canvas_course_id="1", name="Mine"),
                    Course(id=2, canvas_base_url="https://canvas.example", canvas_course_id="2", name="Other")])
        db.flush()
        db.add_all([Enrollment(user_id=1, course_id=1), Enrollment(user_id=2, course_id=2)])
        db.flush()
        db.add(StudyTask(id=99, user_id=2, course_id=2, title="Private"))
    def session():
        yield db
    app.dependency_overrides[get_db] = session
    with TestClient(app) as client:
        client.headers["Authorization"] = "Bearer " + "x" * 40
        yield client
    app.dependency_overrides.clear()
    get_settings.cache_clear()


def test_course_access_and_task_ownership(api):
    assert api.get('/api/v1/me').json() == {'id':1,'display_name':'One'}
    assert [item["id"] for item in api.get("/api/v1/courses").json()] == [1]
    assert api.get("/api/v1/courses/2/assignments").status_code == 404
    assert api.patch("/api/v1/tasks/99", json={"status": "done"}).status_code == 404
    assert api.post("/api/v1/tasks", json={"course_id": 2, "title": "No"}).status_code == 404
    assert api.get('/api/v1/calendar',params={'course_ids':2,'start':'2026-12-01T00:00:00Z','end':'2026-12-07T00:00:00Z'}).status_code==404
    assert api.get('/api/v1/calendar',params={'course_ids':1,'start':'2026-12-01T00:00:00','end':'2026-12-07T00:00:00'}).status_code==422


def test_tasks_priority_and_completion(api):
    for title, due in [("Undated", None), ("Later", "2026-12-15T12:00:00Z"), ("Soon", "2026-12-05T12:00:00Z")]:
        response = api.post("/api/v1/tasks", json={"course_id": 1, "title": title, "due_at": due})
        assert response.status_code == 201, response.text
    tasks = api.get("/api/v1/tasks").json()
    assert [task["title"] for task in tasks] == ["Soon", "Later", "Undated"]
    assert api.patch(f"/api/v1/tasks/{tasks[0]['id']}", json={"status": "done"}).status_code == 200
    assert len(api.get("/api/v1/tasks").json()) == 2
    assert len(api.get("/api/v1/tasks?include_done=true").json()) == 3


def test_auth_and_validation(api, monkeypatch):
    assert api.get("/api/v1/courses", headers={"Authorization": "Bearer wrong"}).status_code == 401
    assert api.post("/api/v1/tasks", json={"course_id": 1, "title": " ", "user_id": 2}).status_code == 422
    assert api.post("/api/v1/tasks", json={"course_id": 1, "title": "Test", "due_at": "2026-12-01T12:00:00"}).status_code == 422
    monkeypatch.setenv("APP_ENV", "production")
    get_settings.cache_clear()
    assert api.get("/api/v1/courses").status_code == 503


def test_cookie_identity_still_enforces_course_scope(api, monkeypatch):
    import time
    from app.api.local_session import COOKIE, signature
    monkeypatch.setenv('LOCAL_BROWSER_SESSION', 'true')
    get_settings.cache_clear()
    payload = f"1.{int(time.time()) + 60}"
    api.headers.pop('Authorization')
    api.cookies.set(COOKIE, payload + '.' + signature(payload, 'x' * 40))
    assert api.get('/api/v1/courses').status_code == 200
    assert api.get('/api/v1/courses/2/assignments').status_code == 404
    api.cookies.set(COOKIE, '1.1.invalid')
    assert api.get('/api/v1/courses').status_code == 401
