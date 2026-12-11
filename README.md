<picture>
  <source media="(prefers-color-scheme: dark)" srcset="frontend/assets/brand/courseflow-icon.svg">
  <img src="frontend/assets/brand/courseflow-logo.svg" alt="CourseFlow logo" height="80">
</picture>

# CourseFlow

CourseFlow helps students plan for their next class, track Canvas assignments and study from course materials. The Expo app runs on Web and Expo Go. FastAPI serves coursework and study tools, with PostgreSQL and pgvector for storage and retrieval.

**Current scope:** Multiple CourseFlow users can register and sign in. Only one configured Canvas student can supply live course data per backend. New accounts open an empty workspace. **Connect Canvas** checks the existing link. Per-user Canvas OAuth is still planned.

## Choose a setup

Start with [local development setup](docs/START_HERE.md) to install dependencies, migrate the database and start the API. Then choose the path that matches your goal.

| Goal | Instructions | What you need |
| --- | --- | --- |
| Test the API without Canvas | [Synthetic smoke check](docs/START_HERE.md#synthetic-backend-smoke-check) | Local database and demo records |
| Test registration and login | [Account mode](docs/ACCOUNT_AUTH.md#local-web-setup) | Local database and matching frontend/backend flags |
| See real coursework on Web or a phone | [Canvas demo](docs/LOCAL_CANVAS.md) | Authorized Canvas student token on the backend |
| Sign in with existing demo data | [Bind the synced student](docs/ACCOUNT_AUTH.md#first-account) | Synced student ID and a CourseFlow password |
| Generate study guides and quizzes | [AI study](docs/AI_STUDY.md) | Accessible course sources and a backend OpenAI key |

With the API running, check [service health](http://127.0.0.1:8000/api/v1/health), [database health](http://127.0.0.1:8000/api/v1/health/db) and the [interactive API reference](http://127.0.0.1:8000/docs).

## What students can do

- **To-do** shows a weekly Canvas calendar and personal tasks. **Study next** suggests previews for the next class day when the syllabus provides a usable timetable. Task completion stays in CourseFlow.
- **Courses** shows the Fall 2026 demo term, syllabus details, materials, schedules and visible grades. Canvas access is read-only.
- **Study** checks class pages, linked readings and files before generation. Preview one source or review up to eight together, inspect citations, try a quiz from a review and request related videos.
- **Profile** shows Canvas connection and sync status, including warnings and the last successful refresh. Unlinked accounts skip automatic sync.

## Repository structure

| Path | What lives there |
| --- | --- |
| [`frontend/`](frontend/) | Expo and React Native app, API client, and frontend tests |
| [`app/api/`](app/api/) and [`app/canvas/`](app/canvas/) | FastAPI routes, development access, Canvas sync, and scoped Canvas reads |
| [`app/db/`](app/db/) and [`migrations/`](migrations/) | SQLAlchemy models and Alembic migrations for PostgreSQL 16 and pgvector |
| [`app/ai/`](app/ai/) | Document parsing, chunking, vector retrieval, and OpenAI generation |
| [`scripts/`](scripts/) and [`tests/`](tests/) | Development utilities and backend tests |

Keep credentials in the backend environment and use local development sessions only on loopback or a trusted private network. The mobile development session grants access to the configured student's account to native clients that can reach the API on that network.

See [Team workflow](docs/TEAM_WORKFLOW.md) for ownership and pull request conventions, [Canvas synchronization](docs/CANVAS_SYNC.md) for sync behavior, and the [development roadmap](docs/NEXT_STEPS.md) for remaining work.
