"""Exercise document and study content persistence against migrated PostgreSQL."""

import os
import json
from uuid import uuid4

import pymupdf
import httpx
import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.ai.embeddings import DIMENSIONS
from app.ai.retrieval import index_document, retrieve_chunks
from app.ai.review import create_review, get_quiz_questions, get_review, submit_quiz
from app.api.access import get_authenticated_user_id, get_authorized_file_ids
from app.api.study_content import get_openai_client
from app.db.models import Course, CourseFile, DocumentChunk, Enrollment, QuizAttempt, StudyContent, User
from app.db.session import get_db
from app.main import app
from scripts import ingest_document


@pytest.fixture
def sessions(monkeypatch):
    url = os.getenv("COURSEFLOW_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set COURSEFLOW_TEST_DATABASE_URL to a migrated PostgreSQL test database.")
    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            with connection.begin() as transaction:
                factory = sessionmaker(
                    bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False,
                )
                monkeypatch.setattr(ingest_document, "get_session_factory", lambda: factory)
                yield factory
                transaction.rollback()
    finally:
        engine.dispose()


@pytest.fixture
def document(sessions, tmp_path):
    path = tmp_path / "synthetic.pdf"
    with pymupdf.open() as pdf:
        pdf.new_page().insert_text((72, 72), "Variables hold values.")
        pdf.new_page()
        pdf.new_page().insert_text((72, 72), "Loops repeat actions.")
        pdf.save(path)

    with sessions.begin() as db:
        user = User(display_name="Synthetic student")
        course = Course(canvas_base_url="https://example.invalid", canvas_course_id=uuid4().hex, name="Python")
        db.add_all([user, course])
        db.flush()
        file = CourseFile(course_id=course.id, canvas_file_id="lecture", filename="synthetic.pdf")
        db.add_all([file, Enrollment(user_id=user.id, course_id=course.id)])
        db.flush()
    return user.id, course.id, file.id, str(path)


def vector(axis):
    return [float(index == axis) for index in range(DIMENSIONS)]


def embed_chunks(texts):
    return [vector(1 if "Loops" in text else 0) for text in texts]


def chunks_for(db: Session, file_id: int):
    return list(db.scalars(
        select(DocumentChunk).where(DocumentChunk.file_id == file_id).order_by(DocumentChunk.chunk_index)
    ))


def test_document_import_is_repeatable_and_preserves_pages(sessions, document):
    _, _, file_id, path = document
    assert ingest_document.ingest_document(file_id, path) == 2
    with sessions() as db:
        first = [(chunk.id, chunk.source_page) for chunk in chunks_for(db, file_id)]
        assert [page for _, page in first] == [1, 3]

    assert ingest_document.ingest_document(file_id, path) == 2
    with pytest.raises(ValueError):
        ingest_document.ingest_document(file_id, path, size=0)
    with sessions() as db:
        assert [(chunk.id, chunk.source_page) for chunk in chunks_for(db, file_id)] == first
        assert db.get(CourseFile, file_id).parse_status == "ready"


def test_retrieval_filters_course_file_and_enrollment(sessions, document):
    user_id, course_id, file_id, path = document
    ingest_document.ingest_document(file_id, path)
    with sessions.begin() as db:
        assert index_document(db, file_id, embed_chunks) == 2
        db.flush()
        assert index_document(db, file_id, embed_chunks) == 0
        other_course = Course(
            canvas_base_url="https://example.invalid", canvas_course_id=uuid4().hex, name="Other course",
        )
        db.add(other_course)
        db.flush()
        other_file = CourseFile(course_id=other_course.id, canvas_file_id="other", filename="other.pdf")
        restricted = CourseFile(course_id=course_id, canvas_file_id="restricted", filename="restricted.pdf")
        db.add_all([other_file, restricted, Enrollment(user_id=user_id, course_id=other_course.id)])
        db.flush()

    for excluded in (other_file, restricted):
        ingest_document.ingest_document(excluded.id, path)
        with sessions.begin() as db:
            index_document(db, excluded.id, embed_chunks)

    with sessions() as db:
        scope = dict(course_id=course_id, authorized_file_ids=[file_id, other_file.id], query_embedding=vector(1))
        results = retrieve_chunks(db, user_id=user_id, **scope)
        assert [(chunk.file_id, chunk.source_page) for chunk in results] == [(file_id, 3), (file_id, 1)]
        assert retrieve_chunks(db, user_id=-1, **scope) == []


def test_generated_content_and_quiz_attempts(sessions, document):
    user_id, course_id, file_id, path = document
    ingest_document.ingest_document(file_id, path)
    with sessions.begin() as db:
        index_document(db, file_id, embed_chunks)

    scope = dict(user_id=user_id, course_id=course_id, authorized_file_ids=[file_id])
    quiz_question = {
        "prompt": "What do loops do?",
        "choices": ["Repeat actions", "Create a file", "Stop all code", "Delete variables"],
        "correct_choice": 0,
    }
    drafts = {
        "review": {"summary": "Loops repeat actions."},
        "preview": {"overview": "Loops repeat actions.", "learning_objectives": ["Trace a loop"],
                    "preparation_questions": ["When does a loop stop?"]},
        "quiz": {"questions": [quiz_question]},
    }
    saved_ids = {}
    with sessions.begin() as db:
        for content_type, fields in drafts.items():
            def generate(_topic, sources):
                return {"title": "Loops", "chunk_ids": [sources[0]["chunk_id"]], **fields}

            content = create_review(
                db, **scope, file_id=file_id, topic="Loops", content_type=content_type,
                embed=embed_chunks, generate=generate,
            )
            saved_ids[content_type] = content.id

        with pytest.raises(ValueError, match="Citations"):
            create_review(
                db, **scope, file_id=file_id, topic="Loops", embed=embed_chunks,
                generate=lambda *_: {"title": "Invalid", "summary": "Loops", "chunk_ids": [-1]},
            )
        assert db.scalar(select(StudyContent.id).where(StudyContent.title == "Invalid", StudyContent.user_id == user_id)) is None

    with sessions.begin() as db:
        for content_type, content_id in saved_ids.items():
            saved = get_review(db, review_id=content_id, content_type=content_type, **scope)
            assert saved.content_json["citations"][0]["source_page"] == 3
        quiz_id = saved_ids["quiz"]
        assert get_quiz_questions(db, quiz_id=quiz_id, **scope) == [
            {"prompt": quiz_question["prompt"], "choices": quiz_question["choices"]},
        ]
        with pytest.raises(ValueError):
            submit_quiz(db, quiz_id=quiz_id, answers=[4], **scope)
        with pytest.raises(LookupError):
            submit_quiz(db, quiz_id=quiz_id, answers=[0], **{**scope, "authorized_file_ids": []})
        attempt = submit_quiz(db, quiz_id=quiz_id, answers=[0], **scope)
        attempt_id = attempt.id

    with sessions() as db:
        saved_attempt = db.get(QuizAttempt, attempt_id)
        assert (saved_attempt.user_id, saved_attempt.score, saved_attempt.max_score) == (user_id, 1, 1)


def test_study_content_api_enforces_access_and_persists_attempts(sessions, document, monkeypatch):
    owner_id, course_id, file_id, path = document
    ingest_document.ingest_document(file_id, path)
    with sessions.begin() as db:
        index_document(db, file_id, embed_chunks)
        classmate = User(display_name="Another student")
        db.add(classmate)
        db.flush()
        db.add(Enrollment(user_id=classmate.id, course_id=course_id))
        classmate_id = classmate.id

    current_user_id = owner_id
    file_grants = {owner_id: {file_id}, classmate_id: set()}
    calls = []
    provider_failure = False

    def authorized_files(course_id: int, user_id: int = Depends(get_authenticated_user_id)):
        return frozenset(file_grants.get(user_id, ()))

    def database():
        with sessions() as db:
            yield db

    def provider(request):
        calls.append(request.url.path)
        if request.url.path == "/v1/embeddings":
            return httpx.Response(200, json={"data": [{"index": 0, "embedding": vector(1)}]})
        assert request.url.path == "/v1/responses"
        if provider_failure:
            return httpx.Response(503, json={"error": "Provider unavailable"})
        payload = json.loads(request.content)
        sources = json.loads(payload["input"])["sources"]
        content_type = payload["text"]["format"]["name"]
        fields = {
            "courseflow_review": {"summary": "Loops repeat actions."},
            "courseflow_preview": {
                "overview": "Loops repeat actions.",
                "learning_objectives": ["Trace a loop"],
                "preparation_questions": ["What changes on each iteration?"],
            },
            "courseflow_quiz": {"questions": [
                {"prompt": "What do loops do?", "choices": ["Stop", "Repeat", "Sort", "Delete"], "correct_choice": 1},
                {"prompt": "Does a loop always run?", "choices": ["Yes", "Twice", "No", "Four times"], "correct_choice": 2},
            ]},
        }
        draft = {"title": "Loops", "chunk_ids": [sources[0]["chunk_id"]], **fields[content_type]}
        return httpx.Response(200, json={"status": "completed", "output": [
            {"type": "message", "content": [{"type": "output_text", "text": json.dumps(draft)}]},
        ]})

    with httpx.Client(base_url="https://api.openai.com", transport=httpx.MockTransport(provider)) as openai:
        monkeypatch.setattr(app, "dependency_overrides", {
            get_authenticated_user_id: lambda: current_user_id,
            get_authorized_file_ids: authorized_files,
            get_db: database,
            get_openai_client: lambda: openai,
        })
        with TestClient(app) as client:
            base = f"/api/v1/courses/{course_id}/study-content"
            payload = {"file_id": file_id, "topic": "Loops"}

            assert client.post(base, json={**payload, "user_id": owner_id}).status_code == 422
            assert client.post(base, json={**payload, "authorized_file_ids": [file_id]}).status_code == 422
            assert client.post(f"/api/v1/courses/{course_id + 1}/study-content", json=payload).status_code == 404
            assert calls == []

            current_user_id = classmate_id
            assert client.post(base, json=payload).status_code == 404
            assert calls == []

            current_user_id = owner_id
            created = client.post(base, json=payload)
            assert created.status_code == 201
            review = created.json()
            assert review["summary"] == "Loops repeat actions."
            assert review["citations"][0]["source_page"] == 3
            review_url = f"{base}/{review['id']}"
            assert client.get(review_url).json() == review

            current_user_id = classmate_id
            file_grants[classmate_id].add(file_id)
            assert client.get(review_url).status_code == 404

            current_user_id = owner_id
            file_grants[owner_id].clear()
            assert client.get(review_url).status_code == 404
            file_grants[owner_id].add(file_id)

            provider_failure = True
            assert client.post(base, json=payload).status_code == 502
            provider_failure = False

            created = client.post(base, json={**payload, "content_type": "preview"})
            assert created.status_code == 201
            preview = created.json()
            assert preview["learning_objectives"] == ["Trace a loop"]
            assert client.get(f"{base}/{preview['id']}").json() == preview

            created = client.post(base, json={**payload, "content_type": "quiz"})
            assert created.status_code == 201
            quiz = created.json()
            assert quiz["content_type"] == "quiz"
            assert all(set(question) == {"prompt", "choices"} for question in quiz["questions"])
            quiz_url = f"{base}/{quiz['id']}"
            assert client.get(quiz_url).json() == quiz

            attempts_url = f"{quiz_url}/attempts"
            assert client.post(attempts_url, json={"answers": [1]}).status_code == 422
            assert client.post(attempts_url, json={"answers": [1, True]}).status_code == 422
            assert client.post(f"{review_url}/attempts", json={"answers": [1, 0]}).status_code == 404

            current_user_id = classmate_id
            assert client.post(attempts_url, json={"answers": [1, 0]}).status_code == 404
            current_user_id = owner_id
            file_grants[owner_id].clear()
            assert client.post(attempts_url, json={"answers": [1, 0]}).status_code == 404
            file_grants[owner_id].add(file_id)

            scored = client.post(attempts_url, json={"answers": [1, 0]})
            assert scored.status_code == 201
            attempt = scored.json()
            assert attempt == {"id": attempt["id"], "study_content_id": quiz["id"], "score": 1, "max_score": 2,
                               "feedback": [{"correct": True, "correct_choice": 1}, {"correct": False, "correct_choice": 2}]}

    with sessions() as db:
        saved = db.scalars(select(StudyContent.id).where(StudyContent.user_id == owner_id)).all()
        assert set(saved) == {review["id"], preview["id"], quiz["id"]}
        attempts = db.scalars(select(QuizAttempt).where(QuizAttempt.user_id == owner_id)).all()
        assert [(item.id, item.score, item.max_score) for item in attempts] == [(attempt["id"], 1, 2)]
