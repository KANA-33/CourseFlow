# Backend integration checkpoint

Branch: `codex/backend-integration`, based on `main` at `bc0e333`.
The existing `demo1` mobile prototype and draft study-content API branch are
intentionally not merged or overwritten here.

## Implemented

- Authorized Canvas profile, active student courses, assignments, modules and file metadata.
- Bounded Link-header pagination, HTTPS origin validation, no redirect following,
  and rejection of cross-origin pagination before sending credentials.
- Normalization into the team's existing schemas and SQLAlchemy models.
- Atomic synchronization and repeatable upserts; unchanged enrollments preserve tasks.
  Removed enrollments revoke course access. An upstream failure aborts the entire sync.
- Enrollment-scoped course, assignment and module queries.
- User-scoped task creation, status updates and deadline-first ordering (undated last).
- Optional explicit browser CORS origins; default is no cross-origin browser access.

## Run locally

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
docker compose up -d db
python -m alembic upgrade head
```

For a synthetic demo without school access:

```sh
python -m scripts.seed_demo
```

Find the synthetic user ID in `users` (do not assume 1 on an existing database).
Set `DEVELOPMENT_USER_ID` to that ID and set `DEVELOPMENT_API_TOKEN` to a new
random secret of at least 32 characters. Generate one with:

```sh
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

For real Canvas metadata, configure `CANVAS_BASE_URL` and `CANVAS_ACCESS_TOKEN`
in the backend `.env`, using an administrator-approved token. Run:

```sh
python -m scripts.sync_canvas
```

The command reports the local user ID for the token's actual Canvas identity.
Set `DEVELOPMENT_USER_ID` accordingly. No identity is accepted from request JSON.
If a course resource returns 403, synchronization stops rather than silently claiming
success. Resolve scope/permissions with the school. Never reuse a personal demo token
as a multi-user deployment credential.

```sh
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API docs: http://127.0.0.1:8000/docs. Authorize using the development API token,
not the Canvas token. Phone testing requires binding to a trusted LAN interface;
phone localhost is not the computer. Do not use real secrets over unencrypted LAN
HTTP. Use HTTPS for real student data.

## Frontend contract

All business requests require `Authorization: Bearer <development API token>`.
Use database IDs returned by these APIs, not the strings in `demo1/src/data.js`.

| Method | Path | Result |
| --- | --- | --- |
| GET | `/api/v1/courses` | Enrolled courses, code, term |
| GET | `/api/v1/courses/{id}/assignments` | Title, due date, points and Canvas link |
| GET | `/api/v1/courses/{id}/modules` | Course modules in position order |
| GET | `/api/v1/tasks` | Current user's incomplete tasks, earliest due first |
| GET | `/api/v1/tasks?include_done=true` | Includes completed tasks |
| POST | `/api/v1/tasks` | Create task in an enrolled course |
| PATCH | `/api/v1/tasks/{id}` | Change status: todo, in_progress, done |

Task creation example:

```json
{"course_id": 1, "title": "Review chapter 1", "due_at": "2026-12-05T18:00:00-05:00", "estimated_minutes": 30}
```

Task update: `{"status":"done"}`. Unknown/unauthorized resources return 404;
bad authentication returns 401; missing development identity configuration returns 503.
For Expo web, set `CORS_ORIGINS` to its actual browser origin as a JSON array and
restart the backend. Never include Canvas or AI keys in frontend environment files.

## Boundaries and handoff

- This is a **single-account development backend**, not production login or OAuth.
  Business APIs fail closed outside `APP_ENV=development`. Health endpoints remain public.
- Replace the development identity dependency with verified login before deployment.
  Do not bind the draft AI file authorization to all course files: per-user Canvas file
  permissions must be resolved independently, including access revocation.
- File metadata is imported, but no public file listing/download API is exposed because
  the current schema does not track per-user file permissions. Secure downloading and
  ingestion authorization remain an integration task with the database/AI owner.
- Canvas assignment metadata can contain student-specific overrides. Keep this prototype's
  database dedicated to one Canvas student; multi-user support needs per-user due-date models.
- Synchronization updates current metadata but does not delete historical assignments or files.
  Enrollment access is a snapshot refreshed by the CLI, not live session authorization.
- No automatic AI study plan or weighted priority algorithm: ordering is deadline-first.
- The frontend has not been changed to consume these APIs. Draft PR #2 remains separate.
- No live Canvas call is claimed without authorized credentials. Tests use synthetic fixtures.

## Verification

Verified on 2026-12-02: 29 tests passed against SQLite and a disposable PostgreSQL
16/pgvector instance. Both migrations applied successfully; `alembic check` found
no model drift. No live Canvas or AI credentials were used. Temporary test database
is removed after verification.

```sh
python -m pytest -q
# With a fresh, disposable pgvector PostgreSQL test database:
DATABASE_URL=<test-url> python -m alembic upgrade head
DATABASE_URL=<test-url> python -m alembic check
COURSEFLOW_TEST_DATABASE_URL=<test-url> python -m pytest -q
```

Canvas reference: https://developerdocs.instructure.com/services/canvas/basics/file.pagination
