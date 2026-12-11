# Local development setup

[Project overview](../README.md) · [Team workflow](TEAM_WORKFLOW.md) · [Roadmap](NEXT_STEPS.md)

## Prerequisites

| Tool | Version or purpose |
| --- | --- |
| Git | Clone the repository |
| Python | 3.12 matches backend CI. Python 3.11 is also suitable for local development. |
| Docker | Docker Desktop or Docker Engine with Docker Compose v2 |
| Node.js and npm | For the Expo frontend, use Node 22.13 or later in the 22.x line. |

Clone the repository if you do not have it locally.

```sh
git clone https://github.com/KANA-33/CourseFlow.git
cd CourseFlow
```

## Install and configure the backend

Run commands from the repository root. Copy the example environment file only when setting up a new checkout.

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

If Windows blocks script activation, use `.\.venv\Scripts\python.exe` in place of `python`.
For the frontend, use `npm.cmd` and `npx.cmd` if PowerShell blocks the corresponding scripts.

**macOS or Linux**

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
test -f .env || cp .env.example .env
```

The default `DATABASE_URL` uses `localhost:5432`, where the Compose database listens on loopback. Keep the repository-root `.env` private. Health checks and synthetic API checks run without Canvas or OpenAI credentials.

## Start PostgreSQL and FastAPI

```sh
docker compose up -d db
docker compose ps db
```

Wait for the PostgreSQL 16 service with pgvector to report healthy before applying the migrations.

```sh
python -m alembic upgrade head
python -m alembic current
```

This checkout expects `0004_account_auth` (credentials, sessions and rate limits). Run `python -m alembic heads` to see the revision in your checkout and compare it with `current` for the connected database. The earlier `0003_canvas_sync_state` revision stores sync progress and visibility.

### Updating an existing checkout

Keep your existing `.env`. Compare it with [the example](../.env.example) for new settings. After updating dependencies, run the migration commands above even if you use demo sessions. In `frontend/`, run `npm ci` with the updated lockfile before restarting Expo. This installs the haptics, Reanimated and Worklets dependencies used by the new UI.

### Start the API

Start the API on loopback.

```sh
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

| Check | Expected result |
| --- | --- |
| [FastAPI docs](http://127.0.0.1:8000/docs) | Interactive API reference for the running checkout |
| [Service health](http://127.0.0.1:8000/api/v1/health) | HTTP 200 when the API is running |
| [Database health](http://127.0.0.1:8000/api/v1/health/db) | HTTP 200 when PostgreSQL is reachable. If it returns 503, check `DATABASE_URL` and `docker compose logs db --tail=50`. |

## Choose an integration path

- **Registration without Canvas.** Follow [local account setup](ACCOUNT_AUTH.md#local-web-setup) to test registration and sign-out with an empty workspace.
- **Synthetic backend smoke check.** Follow the section below to exercise enrolled course and task APIs without a school account.
- **Canvas dashboard on a browser or phone.** Follow [Canvas development on Web and Expo Go](LOCAL_CANVAS.md) for the Canvas credentials, initial sync, and platform-specific startup commands.
- **AI study with Canvas or a trusted local file.** Follow [AI study](AI_STUDY.md) for provider configuration, generation, and offline document tooling.

### Synthetic backend smoke check

Use a local development database dedicated to the synthetic demo. After applying migrations, insert the repeatable sample records and look up the synthetic user's database ID.

```sh
python -m scripts.seed_demo
docker compose exec db psql -U courseflow -d courseflow -c "SELECT id FROM users WHERE canvas_base_url = 'https://canvas.example.invalid' AND canvas_user_id = 'demo-user';"
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

The SQL command assumes the default Compose database. If you configured another database, run the query against that database. In the root `.env` set `DEVELOPMENT_USER_ID` to the returned ID and `DEVELOPMENT_API_TOKEN` to the generated secret. Keep `APP_ENV=development` and `ACCOUNT_AUTH_ENABLED=false`. Restart the API after changing `.env`.

In the local [FastAPI docs](http://127.0.0.1:8000/docs), use **Authorize** with the development token. Try `GET /api/v1/courses` and the assignment endpoint for the returned course ID. You should see the synthetic Python course and homework. You can create and update a personal task with `POST /api/v1/tasks` and `PATCH /api/v1/tasks/{task_id}`. The synthetic data supports these API checks. The live dashboard and AI source picker need a configured Canvas account.

## Run tests

Run the backend tests from the repository root.

```sh
python -m pytest -q
```

Tests that need PostgreSQL skip when `COURSEFLOW_TEST_DATABASE_URL` is unset. To run them, use a separate disposable PostgreSQL database with pgvector. Set both `DATABASE_URL` and `COURSEFLOW_TEST_DATABASE_URL` to the disposable database's SQLAlchemy URL for this shell before running the migrations and tests.

```sh
python -m alembic upgrade head
python -m alembic check
python -m pytest -q
```

The tests use synthetic data and mocked providers. Keep the test database separate from any local Canvas account data. The [backend CI workflow](../.github/workflows/tests.yml) shows the automated database setup. See the [frontend test and build commands](../frontend/README.md#verification) for the Expo app.

## Stop local services

Stop the Uvicorn and Expo processes with `Ctrl+C`, then run `docker compose down`. The Compose database volume is preserved by this command.
