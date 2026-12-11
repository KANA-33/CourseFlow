# Team workflow and integration guidelines

[Project overview](../README.md) · [Local development setup](START_HERE.md) · [Development roadmap](NEXT_STEPS.md)

## Responsibilities and code ownership

| Team member | Primary responsibilities | Main code areas |
| --- | --- | --- |
| **Chenqian Liao** | Database design, migrations, document processing, embeddings, and AI study content | `app/db/`, `app/ai/`, `migrations/` |
| **Zipeng Deng** | Canvas REST API, authorization flow, synchronization, and backend integration | `app/canvas/`, Canvas routes in `app/api/`, `app/schemas/` |
| **Peiang Yu** | Web and Expo dashboard, course and task views, and AI content presentation | `frontend/` |

Coordinate updates to `app/main.py`, shared API routes, dependencies, `.env.example`, and the root README through pull requests. Tests are a shared responsibility.

## Branches and pull requests

Use `main` as the stable integration and demo baseline. Create feature branches from an up-to-date `main`, using `feat/<description>` for features, `fix/<description>` for bug fixes, and `docs/<description>` for documentation.

```sh
git switch main
git pull --ff-only origin main
git switch -c feat/short-description
```

Open a pull request targeting `main`. A useful description covers the purpose, how to verify the change, effects on other modules, and remaining limitations. Review in small batches and coordinate shared-file conflicts with the owner. Avoid force-pushing changes that overwrite teammates' work.

### Pull request checklist

- [ ] Run the relevant backend or [frontend tests](../frontend/README.md#verification) and explain any failures.
- [ ] Cover changed behavior with tests or reproducible manual checks.
- [ ] Include an Alembic migration when the database schema changes.
- [ ] Confirm API changes with consumers and update the corresponding documentation.
- [ ] Keep credentials, private course files, and student data out of commits and fixtures.
- [ ] Request a review from at least one teammate.

## Integration contracts

- Canvas integration normalizes upstream IDs as strings and identifies courses by `(canvas_base_url, canvas_course_id)`. The repository's `upsert_*` helpers persist normalized metadata in the caller's transaction. The Canvas layer owns requests and synchronization. See [Canvas synchronization](CANVAS_SYNC.md).
- The frontend uses FastAPI and the database IDs returned by its responses. Check the running checkout's [OpenAPI docs](http://127.0.0.1:8000/docs) for implemented routes and the [frontend account contract](../frontend/README.md#account-api-contract) for the implemented login, session and Canvas connection behavior. Keep privileged credentials and database access in the backend.
- Server-side enrollment and file visibility checks constrain the AI pipeline. Citation IDs and pages come from retrieved chunks. See [AI study](AI_STUDY.md) for the request flow, data handling, and test coverage.

## Verify changes across components

| Change | Checks to include in the PR |
| --- | --- |
| Account or session | Run `python -m pytest -q tests/test_account_auth.py`. Check a linked and an unlinked login using [account setup](ACCOUNT_AUTH.md). |
| Syllabus or timetable | Run `python -m pytest -q tests/test_syllabus_reader.py tests/test_syllabus_links.py tests/test_syllabus_summary.py tests/test_timetable.py` and the frontend suite. Verify a missing timetable still allows manual study. |
| Snapshot or permissions | Run `python -m pytest -q tests/test_sync_jobs.py tests/test_backend_integration.py`. Include a revoked-access case. |
| Study or video results | Run `python -m pytest -q tests/test_study_flow.py tests/test_study_readings.py tests/test_video_recommendations.py` and the frontend suite. Check citations and quiz feedback. |

Report skipped database cases separately from passing tests. See [disposable database setup](START_HERE.md#run-tests) and [frontend verification](../frontend/README.md#verification).

## Integration cadence

Hold a short integration check each week. Share reproducible Canvas response fixtures with private data removed, agree on the backend schemas that screens consume, and merge small reviewed changes into `main`. Update the setup guide when commands or environment variables change, and update the roadmap when a milestone ships or its acceptance criteria change.
