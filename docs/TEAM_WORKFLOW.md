# Team Workflow and Integration Guidelines

CourseFlow is developed as a **single GitHub monorepo** by three team members. This document defines ownership, branch conventions, pull-request expectations, and integration contracts to keep the frontend, Canvas integration, database, and AI pipeline compatible.

[Back to project overview](../README.md) · [Development roadmap](NEXT_STEPS.md) · [Local setup](START_HERE.md)

## 1. Responsibilities and Code Ownership

| Team member | Primary responsibilities | Main code areas |
| --- | --- | --- |
| **Chenqian Liao** | Database design, migrations, data access, document processing, embeddings, RAG, AI content generation | `app/db/`, `app/ai/`, `migrations/` |
| **Zipeng Deng** | Canvas REST API, authorization flow, data synchronization, backend integration | Planned `app/canvas/`, portions of `app/schemas/` |
| **Peiang Yu** | Web dashboard, frontend pages, course/task views, AI content presentation | `frontend/` |

Shared files—such as `app/main.py`, API routes, dependencies, `.env.example`, and the root README—should be changed through coordinated pull requests. Tests are a shared responsibility; each developer should add tests alongside their feature work.

## 2. Branch and Commit Conventions

- **`main`** is the stable integration and demo baseline. Do not push day-to-day development directly to `main`.
- Example feature branches: `feat/database-ai`, `feat/canvas-sync`, `feat/frontend-dashboard`.
- Use `fix/<short-description>` for bug fixes and `docs/<short-description>` for documentation updates.
- Never commit `.env`, access tokens, API keys, private student data, or course materials.

After the team agrees on the initial starter commit, a typical feature workflow is:

```bash
git checkout main
git pull origin main
git checkout -b feat/database-ai

# Edit code and run relevant checks.
git add .
git commit -m "feat(ai): add document ingestion"
git push -u origin feat/database-ai
```

Open a pull request targeting `main` rather than merging directly from your local branch.

## 3. Pull Request Checklist

Before merging:

- [ ] `python -m pytest -q` passes, or the PR clearly explains any failure.
- [ ] New behavior has tests or documented manual verification steps.
- [ ] Database schema changes include a new Alembic migration.
- [ ] No secrets, private course files, or personal student data are present.
- [ ] API request/response fields have been agreed upon with consumers.
- [ ] Related documentation and interface contracts have been updated.
- [ ] At least one other teammate has reviewed the PR (team recommendation).

A useful PR description covers **purpose**, **files changed**, **how to verify**, **effects on other modules**, and **remaining limitations**.

## 4. Canvas-to-Database Contract

The existing `app/schemas/canvas.py` defines normalized Canvas input models. The existing `app/db/repository.py` exposes persistence helpers:

```python
upsert_course(db, CanvasCourse(...))
upsert_assignment(db, course.id, CanvasAssignment(...))
upsert_file(db, course.id, CanvasFile(...))
```

Integration requirements:

1. Normalize Canvas identifiers to strings. Identify courses using `(canvas_base_url, canvas_course_id)` so IDs from separate Canvas instances do not collide.
2. The Canvas integration is responsible for API requests, credential handling, data normalization, and transaction commits. The `upsert_*` helpers **do not contact Canvas or call `commit`**.
3. The `course_files` table stores file **metadata**. Calling `upsert_file` does **not** download a document or verify that it was stored.
4. The backend must check user enrollment and document authorization. Never trust a browser-supplied `user_id` as proof of access.
5. Coordinate updates to the normalized schema and repository helpers before changing either side of this interface.

## 5. AI Pipeline and Persistence Contract

The intended pipeline is:

```text
Authorized file reference
    -> secure document access
    -> document parsing
    -> text chunking
    -> embedding generation (planned)
    -> permission-filtered retrieval (planned)
    -> LLM study-content generation (planned)
    -> study_contents / quiz_attempts (planned)
```

Only `document_parser.py` and `chunking.py` are implemented so far. The initial `document_chunks` table stores text, source-page information, and a `vector_ref` placeholder; it does **not** contain a pgvector embedding column. After selecting a model and output dimension, add that column through a **new Alembic migration**.

Before adding an AI generation endpoint, agree on these inputs and outputs:

- **Inputs:** authenticated course context, authorized file scope, study-content type (`preview`, `review`, or `quiz`), and optional study topic.
- **Outputs:** generation status, stored content identifier or result, validated structured content, and references to genuinely retrieved source chunks/pages.
- **Failure handling:** clear status/error responses, retries where appropriate, and asynchronous job handling for long-running generation requests.

Citation information must be derived from retrieved source records, **not invented by the language model**.

## 6. Frontend-to-Backend Contract

The frontend calls FastAPI application endpoints; it must **not** connect directly to PostgreSQL or retain Canvas tokens, database connection strings, or privileged service keys.

The following routes are **examples for future discussion, not implemented endpoints**:

```text
GET  /api/v1/courses
GET  /api/v1/courses/{course_id}/assignments
POST /api/v1/courses/{course_id}/study-content
GET  /api/v1/study-content/{content_id}
POST /api/v1/courses/{course_id}/quiz
```

Before implementing these endpoints, agree on authentication, course authorization, pagination, error responses, and JSON field names. If content generation takes time, favor a job identifier and status polling rather than holding an HTTP request open indefinitely.

## 7. Integration Cadence and Conflict Resolution

Hold at least one short integration check each week:

1. **Zipeng** shares reproducible Canvas response examples or synthetic test fixtures; **Chenqian** checks the database mapping.
2. **Chenqian** shares stable API schemas and validation results; **Peiang** can implement screens with mock data while backend endpoints are under development.
3. Merge small, reviewed changes regularly to keep feature branches close to `main`.

For merge conflicts, pull the latest `main` and coordinate with the main owner of the affected file. Avoid force-pushing changes that overwrite teammates' work.

## 8. Documentation Ownership

- **Project introduction and status:** root `README.md`
- **Detailed environment setup:** `docs/START_HERE.md`
- **Collaboration and interface contracts:** this file
- **Development phases and acceptance criteria:** `docs/NEXT_STEPS.md`

Keep documentation aligned with the code. Clearly distinguish between **implemented**, **locally tested**, and **planned** work.
