# AI study integration

The original Study tab now uses the existing teammate AI pipeline. Choose a
course, choose an accessible Canvas document, optionally enter a topic, and
click Generate preview, Generate review or Generate practice quiz. Generated
content is saved per student/course and includes source-page citations. Quiz
answers are scored on the backend; correct choices are returned only after
submission. Saved quizzes never include their answer key before submission.

## Configuration and startup

The backend reads `OPENAI_API_KEY` from the ignored repository-root `.env` or the
process environment. Obtain a project key at https://platform.openai.com/api-keys.
Do not commit it or put it in an Expo public variable. Restart the backend after
configuring it. The provider uses `text-embedding-3-small` (1536 dimensions) and
`gpt-4.1-mini` with structured Responses output and `store: false`.

```sh
source .venv/bin/activate
docker compose up -d db
python -m alembic upgrade head
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

In another terminal run `cd frontend` then `npx expo start --lan`. Use the existing
web local session or mobile automatic LAN session. Missing provider credentials
produce a clear 503 message; they never produce sample generated content.

## Flow and permissions

- `GET /api/v1/courses/{id}/study-sources` discovers supported Canvas files and
  syncs their metadata to existing CourseFile records. If the course file list
  is forbidden, only unlocked, published module file references are considered.
- `POST .../study-sources/{file_id}/prepare` rechecks live permissions, downloads
  the selected document (25 MB bound), extracts PDF/PPTX/TXT/MD text, upserts
  page-aware chunks and fills missing vectors. Unchanged chunks reuse embeddings.
  No document file is retained after parsing. Image-only scans require OCR and
  return an explicit unsupported-text error. Documents over 1500 chunks are refused.
- The existing `POST .../study-content` performs vector retrieval, source-backed
  generation and citation validation. `GET .../study-content` lists up to 30 recent
  records owned by the signed-in user and still authorized by Canvas.
- `POST .../study-content/{id}/attempts` validates choices, saves the score, and
  returns per-question correctness and correct choice. It does not submit work
  to Canvas or modify Canvas grades.

The identity adapter uses the existing app session. Course enrollment and live
Canvas file visibility are checked server-side on generation, history reads and
quiz submission; the frontend cannot grant itself file access. Canvas bearer
credentials never follow CDN redirects. The selected document text is sent to
OpenAI for embedding and retrieved excerpts for generation. No automatic paid
generation occurs on opening the app. YouTube links are labeled topic searches,
not verified video recommendations.

## Validation and limits

Full tests can use a migrated, disposable PostgreSQL/pgvector database through
`COURSEFLOW_TEST_DATABASE_URL`. Never point test fixtures at the real course DB.
The synthetic provider flow tests document preparation, all three output types,
history, answer-key isolation, quiz grading, revoked permissions and invalid
citations. Live provider quality, billing/quota and model access require a real
configured key and a separate real generation check.

No PostgreSQL schema migration is added by this integration. SQLite test storage
uses SQL NULL for absent vectors so missing-embedding queries match PostgreSQL.
