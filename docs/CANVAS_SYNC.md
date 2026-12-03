# Canvas synchronization

## User workflow

Use **Sync Canvas now** in Profile or the small Sync button in the original
Courses/Profile header. Progress is displayed while running; duplicate starts are
rejected. Profile shows the last successful sync timestamp and any current error
or permission warnings. The frontend polls status, then reloads data and calendar
after completion, clearing stale views before applying a changed access snapshot.
The existing current-semester filter is unchanged.

The foreground app checks for stale data at opening, focus/visibility changes and
on a lightweight 30-second check timer. A successful snapshot is fresh for 10
minutes, so these checks do not trigger Canvas requests while it is fresh. At
10 minutes it starts one sync on the next check (up to 30 seconds later). A job
already running in any tab is joined rather than started again. The manual
button bypasses freshness/backoff but not the duplicate-job lock.

Failed jobs or connection errors retry after 1, 2, 4, 8, then at most 10 minutes.
Repeated focus events do not reset the cooldown. Hidden/backgrounded apps do not
start syncs; returning to the foreground checks again. Timers and listeners are
removed on unmount. An accepted backend job may finish after the tab is closed,
but closing the app does not schedule new work. There is no background scheduler
or guarantee during computer sleep. Calendar already reads Canvas directly for
the selected week; its refresh icon refreshes the calendar only. Nothing writes
to Canvas.

## API and persistence

- `POST /api/v1/canvas/sync`: authenticated start, returns 202 and initial status.
- `GET /api/v1/canvas/sync`: authenticated persisted status.
- `canvas_sync_states`: one row per user, including run ID, status, progress,
  heartbeat, started/finished/last-success timestamps, warnings, counts and the
  current authorized resource snapshot.
- Apply migration `0003_canvas_sync_state` using `python -m alembic upgrade head`.
- CLI: `python -m scripts.sync_canvas --skip-unavailable-files`. Existing accounts
  use the same database lease and status as the web route. First-time CLI import
  can bootstrap a local user before development identity configuration.

No Canvas or API tokens are returned in status, logs, warnings or frontend code.
Cookie-authenticated mutation requests require an approved Origin. The current
identity is still a single-user development setup, not production OAuth.

## Reconciliation rules

Fetch all paginated resources before applying database changes. Validate the token
against the configured local Canvas identity. Commit business data and the new
visibility snapshot together. A failed validation/database/network request does
not leave a partial metadata snapshot.

- Rescheduled/renamed assignments update the database and linked personal task
  title/deadline; completion status is preserved.
- Removed/unpublished assignments and modules disappear from the current API
  view. Historical rows and personal task records are retained, not deleted.
- Courses absent from the current active student list lose visibility in courses,
  tasks and Calendar API access. Enrollment/history rows are retained.
- A confirmed course-resource 403/404 records an access warning and removes that
  resource's grants from the new snapshot. Restricted files cannot be included in
  a new source grant. The AI API remains fail-closed until its authorization
  provider is implemented; this change does not grant it new access.
- Whole-account authentication denial or token/account mismatch hides the cached
  account snapshot until a valid sync succeeds.
- Timeout, rate limit, upstream 5xx, malformed data and database errors preserve
  the previous successful snapshot and timestamp, with a current failure message.

Before the first managed sync, pre-migration records remain readable under the
existing enrollment checks. After a successful sync, the per-account snapshot is
the authority for current resource visibility.

## Concurrency and recovery

A per-user database row lock and run ID prevent overlapping web/CLI jobs. Only
the holder of the current run ID can apply a snapshot or update progress. A job
whose heartbeat is older than 15 minutes is marked interrupted on status read and
can be retried. Progress and results survive page refreshes and backend restarts;
the backend does not automatically resume a killed job. Background execution is
in the current API process, not a production distributed task queue.

Permission changes are discovered on sync, not pushed instantly by Canvas. The
last-success timestamp shows when the cached snapshot was last verified. Calendar
data remains a live read of the authorized user's selected course contexts.

## Tests

Use a separate migrated PostgreSQL test database with both `DATABASE_URL` and
`COURSEFLOW_TEST_DATABASE_URL` set to that disposable database, then `python -m
pytest -q`. Never run fixture tests against your real synced Canvas database.
Tests cover idempotence, progress, duplicate starts, rescheduling, retained
completion/history, revoked courses/resources, malformed-data rollback, network
failures, invalid identity/token and interrupted job recovery.
