# CourseFlow

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="frontend/assets/brand/courseflow-icon.svg">
  <img src="frontend/assets/brand/courseflow-logo.svg" alt="CourseFlow logo" height="80">
</picture>

CourseFlow is a capstone project that brings Canvas coursework into a single dashboard and turns authorized course materials into study guides and practice quizzes. The current MVP runs locally on Expo Web and Expo Go with one configured Canvas student account.

## What works today

| Area | Current behavior |
| --- | --- |
| Dashboard | To-do, Courses, Study, and Profile show the configured demo term. To-do shows a weekly Canvas calendar and recommends the next upcoming assignment to review. |
| Canvas | Sync imports active student courses, assignments, modules, and file metadata. Profile shows progress, access warnings, and the last successful sync. The app fetches calendar entries, course materials, and grades from Canvas as needed. |
| Personal tasks | CourseFlow stores task completion in PostgreSQL. CourseFlow reads Canvas without changing assignments, submissions, or grades. |
| AI study | Choose an accessible PDF, PPTX, TXT, or MD file to generate a cited preview, review, or practice quiz. Study history and quiz attempts are saved. Generation requires a backend OpenAI key. |
| Accounts | Account creation, email/password login, logout, current-user lookup and revocable sessions are implemented. See [account setup](docs/ACCOUNT_AUTH.md). Local demo sessions remain optional; per-user Canvas OAuth is pending. |

## Get started

1. Install Python and Docker, then follow [Local development setup](docs/START_HERE.md) to start PostgreSQL, apply migrations, and check the FastAPI service. You can run API smoke checks with synthetic data.
2. For the working dashboard on a browser or phone, follow [Canvas development on Web and Expo Go](docs/LOCAL_CANVAS.md).
3. To enable source-backed generation, follow [AI study](docs/AI_STUDY.md).

With the backend running locally, open the [interactive API docs](http://127.0.0.1:8000/docs). The [service check](http://127.0.0.1:8000/api/v1/health) and [database check](http://127.0.0.1:8000/api/v1/health/db) isolate startup and database issues.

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
