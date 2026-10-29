# Development Roadmap

This roadmap breaks CourseFlow into deliverable development phases with concrete acceptance criteria. The current repository contains starter infrastructure and selected foundational features; unchecked items are **planned**, not already deployed or integrated.

[Back to project overview](../README.md) · [Local development setup](START_HERE.md) · [Team workflow](TEAM_WORKFLOW.md)

## Implementation Strategy

Build the shortest working end-to-end path first:

**Canvas course metadata -> PostgreSQL -> backend API -> dashboard**

Then extend that path to:

**Authorized course document -> parsing -> chunking -> RAG retrieval -> AI study content -> dashboard**

A phase is complete when the expected behavior can be reproduced through commands, tests, or the user interface—not merely when an architecture diagram or empty folder exists.

## Phase 0 — Shared Starter Codebase

**Owners:** All team members; Chenqian maintains the database and initial AI utilities.

- [x] FastAPI entry point and health-check endpoints
- [x] Docker Compose PostgreSQL development configuration
- [x] SQLAlchemy models for 10 initial application tables
- [x] Initial Alembic migration file
- [x] Normalized Canvas input schemas and metadata upsert helpers
- [x] PDF/PPTX/TXT/MD text extraction and chunking tools
- [x] Basic tests, GitHub Actions workflow, synthetic demo-data script
- [ ] Validate `alembic upgrade head` against each developer's running PostgreSQL instance

**Acceptance criteria:** The API starts; the health endpoint responds; migrations succeed against a real database; and `seed_demo` inserts synthetic records.

## Phase 1 — Canvas Data Integration and Basic Dashboard

**Primary owners:** Zipeng (Canvas/backend), Peiang (frontend), Chenqian (database integration).

- [ ] Retrieve authorized courses, assignments, and file metadata using Canvas REST API.
- [ ] Map API responses to normalized models in `app/schemas/canvas.py`.
- [ ] Insert or update courses and assignments correctly in PostgreSQL.
- [ ] Implement authorized backend APIs for reading course and assignment data.
- [ ] Build a basic dashboard using real data or explicitly labeled mock data.
- [ ] Define how Canvas instance URLs and student identities are represented.

**Acceptance criteria:** A controlled test account can view at least one course and its assignments. Repeated synchronization must not create duplicate records.

## Phase 2 — Document Processing and Vector Indexing

**Primary owner:** Chenqian (database and AI), with Zipeng supporting authorized file retrieval.

- [ ] Retrieve and store permitted course PDF/PPTX files in private file storage.
- [ ] Parse documents and associate the extracted data with database file records.
- [ ] Persist text chunks and their actual source pages in `document_chunks`.
- [ ] Select and document the embedding model and its output dimensions.
- [ ] Add pgvector storage/indexing through a new Alembic migration.
- [ ] Generate embeddings and make ingestion safe to repeat.
- [ ] Apply course/file authorization filters to retrieval queries.

**Acceptance criteria:** A test document can be parsed, chunked, persisted, embedded, and retrieved by similarity. Results reference actual source chunks and do not expose unauthorized materials.

## Phase 3 — AI Study Content Generation

**Primary owner:** Chenqian, with Peiang implementing the frontend presentation.

- [ ] Define content types: `preview`, `review`, and `quiz`.
- [ ] Implement retrieval-augmented generation with a controlled source context.
- [ ] Produce structured JSON and validate it server-side.
- [ ] Persist generation results in `study_contents`.
- [ ] Attach real file, page, and/or chunk references; do not fabricate citations.
- [ ] Record practice-quiz outcomes in `quiz_attempts`.
- [ ] Add generation status and error handling; add an `ai_jobs` table if needed.
- [ ] Expose results to the dashboard through authorized backend endpoints.

**Acceptance criteria:** A student selects an authorized course document, generates a review summary or practice quiz, views the result, and can retrieve the saved output later with traceable citations.

## Phase 4 — Security, Integration, and Deployment

**Owners:** The full team.

- [ ] Implement sign-in and map authenticated users to Canvas identities/instances.
- [ ] Enforce user, course, and file access control in database and vector-retrieval flows.
- [ ] Securely manage Canvas OAuth credentials and all other secrets.
- [ ] Test forbidden access, invalid files, and external API failures.
- [ ] Establish backup, development/production separation, and logging practices.
- [ ] Complete end-to-end integration tests and a reproducible demo scenario.
- [ ] Prepare a deployment environment; prioritize YouTube recommendations based on remaining time.

**Acceptance criteria:** The system supports a complete authorized flow from login and course retrieval through document processing, AI generation, presentation, and quiz-result persistence. Unauthorized requests are rejected.

## Immediate Team Priorities

| Member | Next deliverable | Dependency or blocker |
| --- | --- | --- |
| **Chenqian** | Validate PostgreSQL migrations, review models, test PDF/PPTX processing | Local Docker; later, authorized course-file samples |
| **Zipeng** | Retrieve representative Canvas course/assignment API data and clarify authentication | Access to a controlled Canvas test account |
| **Peiang** | Select a frontend framework, initialize `frontend/`, and render a course list with mock data | Agreement on backend JSON fields |

## Key Risks and Prioritization

1. **Authorization and privacy:** Never make private Canvas materials available to another student's retrieval request.
2. **Canvas data differences:** Schools and courses may expose different API fields and file permissions; retain representative test fixtures.
3. **AI result quality:** Ground citations in retrieved documents; validate generated structure, correctness, and failure handling.
4. **Project scope:** Complete one working end-to-end demo before expanding into advanced planning, YouTube recommendations, or multi-agent orchestration.

Track practical progress in GitHub issues and pull requests. Update this file and the root README whenever a feature moves from planned to implemented and tested.
