# Local Development Setup

This guide explains how to run the **current CourseFlow backend starter** on a local machine. It is intended for teammates cloning the repository for the first time. The live Canvas integration, interactive frontend, and RAG generation APIs are **not** part of the starter yet.

[Back to project overview](../README.md) · [Team workflow](TEAM_WORKFLOW.md) · [Development roadmap](NEXT_STEPS.md)

## 1. Prerequisites

| Tool | Recommended requirement | Purpose |
| --- | --- | --- |
| Python | 3.11 or 3.12, with `pip` | FastAPI, database tools, document processing |
| Docker | Docker Desktop or Docker Engine + Compose v2 | Local PostgreSQL service |
| Git | Available on your command line | Clone the repository and collaborate |
| Terminal | Windows PowerShell, macOS Terminal, or Linux shell | Run development commands |

Canvas tokens and LLM API keys are **not required** to run the current code. The credentials in `.env.example` and `docker-compose.yml` are for **local development only** and must never be used in production.

## 2. Clone the Repository

```bash
git clone <repository-url>
cd <repository-directory>
```

Replace the placeholders with your team's real repository URL and its directory name. If the remote repository is still empty, the team must commit the agreed starter code before following the remaining steps.

## 3. Create a Python Environment

From the repository root:

```bash
python -m venv .venv
```

Activate the environment:

**macOS / Linux**

```bash
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell prevents running the activation script, you may change the execution policy for the **current shell session only**:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Alternatively, run commands through `.venv\Scripts\python.exe` without activating the environment. Confirm the active Python and pip versions:

```bash
python --version
python -m pip --version
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## 4. Configure Environment Variables

Copy `.env.example` to `.env`:

**macOS / Linux**

```bash
cp .env.example .env
```

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

The starter's local development settings are:

```dotenv
APP_ENV=development
DATABASE_URL=postgresql+psycopg://courseflow:courseflow_local@localhost:5432/courseflow
```

The database URL matches the development credentials in `docker-compose.yml`. The repository's `.gitignore` excludes `.env`. **Never commit actual secrets or student data.**

## 5. Start PostgreSQL

Ensure Docker Desktop or the Docker daemon is running, then execute:

```bash
docker compose up -d db
```

Check the container and logs:

```bash
docker compose ps
docker compose logs db --tail=50
```

The Compose service is named `db` and uses the `pgvector/pgvector:pg16` image. This image reserves the option to add embeddings later; **the current app does not implement embedding generation or vector search**. PostgreSQL is bound to local address `127.0.0.1:5432` by default.

## 6. Apply Database Migrations

```bash
alembic upgrade head
```

Verify the installed revision:

```bash
alembic current
```

The initial migration defines 10 application tables:

`users`, `courses`, `enrollments`, `assignments`, `modules`, `course_files`, `study_tasks`, `study_contents`, `document_chunks`, and `quiz_attempts`.

Alembic also maintains its own `alembic_version` table. The migration files are included in the repository; **successful application to a running database still needs to be verified on your machine**.

### Optional: Seed Synthetic Demo Data

```bash
python -m scripts.seed_demo
```

This script creates fictional course/assignment records for development. It does **not** contact Canvas, and it is designed to be safe to rerun without duplicating its example records.

## 7. Run the FastAPI Server

```bash
uvicorn app.main:app --reload
```

Open the following local endpoints:

| Endpoint | Purpose |
| --- | --- |
| <http://127.0.0.1:8000/docs> | Interactive API documentation |
| <http://127.0.0.1:8000/api/v1/health> | Basic service health check |
| <http://127.0.0.1:8000/api/v1/health/db> | Database connectivity check |

If PostgreSQL is unavailable, `/health/db` may return HTTP 503. The basic `/health` endpoint does not require a database connection.

At this stage, the starter does **not** expose live Canvas synchronization, dashboard course queries, or AI generation APIs.

## 8. Run Automated Tests

```bash
python -m pytest -q
```

The current suite contains basic unit tests and lightweight API checks. It does not require a live Canvas account, an LLM service, or a running PostgreSQL instance. Passing these tests is **not** equivalent to passing full Canvas/RAG integration tests.

GitHub Actions also runs the document pipeline tests against a fresh PostgreSQL
database with pgvector. To reproduce this locally, create a separate test
database and set both `DATABASE_URL` and `COURSEFLOW_TEST_DATABASE_URL` to its
SQLAlchemy connection URL, then run:

```bash
python -m alembic upgrade head
python -m alembic check
python -m pytest -q tests/integration
```

The integration tests generate synthetic PDFs and use deterministic vectors and
study content. They roll back test data and require no API key.

## 9. Preview Document Extraction and Chunking

Use non-sensitive test documents:

```bash
python -m scripts.preview_chunks path/to/lecture.pdf
python -m scripts.preview_chunks path/to/slides.pptx --size 800 --overlap 100
```

Supported input types are `.pdf` (with extractable text), `.pptx`, `.txt`, and `.md`. Older `.ppt` files and scanned/image-only PDFs requiring OCR are not currently supported.

`--size` controls the target chunk length in characters; `--overlap` controls shared characters between adjacent chunks and must be smaller than `--size`. The tool prints extraction/chunk information and previews. It does **not** write chunks to the database, generate embeddings, or call an LLM.

## 10. Import a Local Document

Apply the migrations first. Use a trusted local document that belongs to an existing
`course_files` record, then pass that record's database ID and the document path:

```bash
python -m scripts.ingest_document <file_id> path/to/test-lecture.pdf
```

A successful import stores text and original page or slide numbers in
`document_chunks` and marks the file as `ready`. Reimporting the same document
with the same settings keeps the existing rows. If parsing or writing fails,
the previous saved chunks and status are preserved.

### Index Chunks for Similarity Search

Use a PostgreSQL server with pgvector installed, such as the Compose service. Apply
the migrations, set `OPENAI_API_KEY` in your local environment, then run:

```bash
python -m scripts.index_document <file_id>
```

The command sends chunk text to OpenAI's `text-embedding-3-small` model and
stores its 1536-dimensional vectors. Use a synthetic test file or material
approved for this provider. Re-running the command skips existing embeddings.
Retrieval checks enrollment and requires file IDs from the application's
authorization layer. The service uses exact cosine search within that scope.

### Generate a Review for an Indexed Test File

On a local test database, use an enrolled demo user and an indexed file that you
have approved for OpenAI processing:

```bash
python -m scripts.generate_review <user_id> <course_id> <file_id> "How do loops work?"
```

The command prints the saved `study_contents.id`. The stored JSON includes the
summary and citations with the retrieved chunk ID, file ID, and source page.
Application callers can read it with `app.ai.review.get_review` using a trusted
user identity and current file authorization. The command is for trusted local
operators. An application endpoint needs authenticated identity and server-side
file authorization before calling this service.

Pass `--type preview` for a pre-class guide or `--type quiz` for a multiple-choice
quiz. Application callers can use `get_quiz_questions` to show prompts and
choices without answer keys, then call `submit_quiz` with one zero-based choice
index per question. The service calculates and saves the score in
`quiz_attempts` within the caller's transaction.

### Study Content API

`POST /api/v1/courses/{course_id}/study-content` accepts `file_id` and
`topic` and returns saved content with HTTP 201. Specify `content_type` as
`preview`, `review`, or `quiz`. Requests without it generate a review.
Read a saved item with `GET /api/v1/courses/{course_id}/study-content/{content_id}`.
Each result includes its content type, title, file ID, and citations with the
original source pages. Quiz results include only the prompts and choices.

Submit one zero-based choice index per question as `{"answers": [...]}` to
`POST /api/v1/courses/{course_id}/study-content/{content_id}/attempts`. The
server grades and saves the attempt, then returns its ID, score, and maximum
score with HTTP 201.

Production callers need a login integration for
`app.api.access.get_authenticated_user_id` and a server-side file authorization
provider for `get_authorized_file_ids`. The default identity dependency returns
401 and the default file dependency grants no access. The PostgreSQL integration
test supplies both dependencies in-process and mocks OpenAI.

## 11. Troubleshooting

| Problem | Suggested fix |
| --- | --- |
| `python` command not found | Verify Python installation; on Windows try `py -3.12` |
| `docker compose` cannot connect | Start Docker Desktop or check that the Docker daemon is running |
| Port 5432 already in use | Stop another local PostgreSQL process or coordinate Compose and `.env` port changes |
| Database connection fails | Verify `.env`, container status, and `/api/v1/health/db` |
| `alembic` command not found | Activate your environment and install `requirements.txt` |
| `ModuleNotFoundError: app` | Run commands from the repository root |
| PowerShell blocks activation | Use the session-scoped command above, or run the environment's Python directly |
| No extracted PDF text | Confirm that the PDF contains a text layer; OCR is not implemented |

## 12. Stop Local Services

Stop Uvicorn with `Ctrl+C`, then stop the database container:

```bash
docker compose down
```

This normally preserves the PostgreSQL volume. **Avoid `docker compose down -v` unless you intentionally want to delete the database volume and all its data.**

## 13. Where to Contribute Next

- **Database and AI:** `app/db/`, `app/ai/`, `migrations/`
- **Canvas integration:** planned `app/canvas/`, using normalized types in `app/schemas/canvas.py`
- **Frontend:** `frontend/` (currently a placeholder)
- **Team collaboration:** [TEAM_WORKFLOW.md](TEAM_WORKFLOW.md)
- **Delivery milestones:** [NEXT_STEPS.md](NEXT_STEPS.md)
