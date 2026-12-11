# Canvas synchronization

## Which data is refreshed?

| Data | How it reaches the app |
| --- | --- |
| Active courses, assignments, modules and file metadata | A sync job updates the PostgreSQL snapshot and visibility rules. |
| Calendar, syllabus, grades and module item content | The API reads Canvas on demand using the configured student identity. |
| Task completion, generated guides and quiz attempts | CourseFlow stores these locally in PostgreSQL. Sync does not submit work to Canvas. |

In account mode, `GET /api/v1/canvas/connection` reports whether the session matches the configured Canvas identity. A connected status alone does not validate the token. Unlinked accounts skip automatic sync. See [account limits](ACCOUNT_AUTH.md#compatibility-and-limits).

## Syllabus and next class

`GET /api/v1/courses/{course_id}/syllabus` returns a summary, sources, warnings, an original Canvas link and a nullable `class_schedule`. The reader starts with the Canvas syllabus, checks explicit syllabus links and consults Course Home when details such as instructor, email, class time or office hours are missing. It fills missing fields without replacing values already found.

A weekly rule needs recognizable weekdays, a time range with AM/PM information and a valid course time zone. For example, `MWF 9:00–9:50 AM` can provide a Monday/Wednesday/Friday rule. The app checks today through the next seven days, honors available date bounds and groups the earliest class day's courses by start time. This is a recurring schedule. Confirm cancellations and one-off changes in Canvas.

If `class_schedule` is null, inspect the source text and time zone. Students can still open **Study** directly. See [the parser](../app/canvas/timetable.py) and [the frontend selector](../frontend/src/nextClass.mjs).

## User workflow

Use **Profile → Sync now** or the **Sync** button in the Courses or Profile
header. Profile shows progress, the last successful sync, permission warnings,
and failures. After a successful job, the app refreshes the dashboard and
updates the calendar for the refreshed course list. An open study screen and
its quiz answers stay in place if the job fails or the dashboard cannot reload.

The foreground app checks for stale data at opening, focus/visibility changes and
on a lightweight 30-second check timer. A successful snapshot is fresh for 10
minutes. Once it expires, the next check starts a sync or joins the job already
running. The manual button bypasses freshness and retry delays. The same
duplicate-job lock applies to manual and automatic syncs.

Failed jobs or connection errors retry after 1, 2, 4, 8, then at most 10 minutes.
Repeated focus events preserve the cooldown. Automatic scheduling runs only
while the app is in the foreground. An accepted backend job can finish after the
app closes. The calendar reads Canvas directly for the selected week and has its
own refresh button. Sync and calendar refresh only read from Canvas.

## API and persistence

- `POST /api/v1/canvas/sync` starts an authenticated job and returns HTTP 202 with its initial status.
- `GET /api/v1/canvas/sync` returns the persisted status for the authenticated user.
- `canvas_sync_states` stores one row per user with the run ID, status, progress,
  heartbeat, started/finished/last-success timestamps, warnings, counts and the
  current authorized resource snapshot.
- Run `python -m alembic upgrade head` to include both the sync state introduced in `0003_canvas_sync_state` and the account tables in `0004_account_auth`.
- Run `python -m scripts.sync_canvas --skip-unavailable-files` from the
  repository root. Existing accounts use the same database lease and status as
  the web route. First-time CLI import can bootstrap a local user before
  development identity configuration.

Sync status and warnings omit credentials. Cookie-authenticated mutation
requests require an approved Origin. Setup uses the configured student account
described in [Canvas development on Web and Expo Go](LOCAL_CANVAS.md).

## Reconciliation rules

The backend fetches all paginated resources before applying changes. Managed
sync validates the token against the configured local Canvas identity. Course
metadata and the new visibility snapshot are committed together.

- Rescheduled/renamed assignments update the database and linked personal task
  title/deadline; completion status is preserved.
- Removed or unpublished assignments and modules disappear from the current API
  view. Historical rows and personal task records are retained.
- Courses absent from the current active student list lose visibility in courses,
  tasks and Calendar API access. Enrollment/history rows are retained.
- A confirmed course-resource 403/404 records an access warning and removes that
  resource's grants from the new snapshot. When only the full Files list returns
  403, sync instead imports files linked from accessible, published Modules and
  rechecks each file's permissions. It records a neutral materials-access notice;
  denied individual files or module items still produce warnings. File grants
  removed from Modules are removed from the new snapshot without deleting history.
  Profile shows these notices only for courses in its current-term view, using
  course codes or names. The [AI study APIs](AI_STUDY.md) also
  check course enrollment and live Canvas file access before serving results.
- Whole-account authentication denial or token/account mismatch hides the cached
  account snapshot until a valid sync succeeds.
- Timeout, rate limit, upstream 5xx, malformed data and database errors preserve
  the previous successful snapshot and timestamp, with a current failure message.

Before the first managed sync, pre-migration records remain readable under the
existing enrollment checks. After a successful sync, the per-account snapshot
governs the visibility of cached coursework. Live Canvas reads check current
permissions separately.

## Concurrency and recovery

A per-user database row lock and run ID prevent overlapping web/CLI jobs. Only
the holder of the current run ID can apply a snapshot or update progress. A job
whose heartbeat is older than 15 minutes is marked interrupted on status read and
can be retried. Progress and results survive page refreshes and backend
restarts. Jobs run in the API process. Start a new sync after an interrupted job.

The last-success timestamp shows when sync last checked permissions for the
cached snapshot. Calendar data remains a live read of the authorized user's
selected course contexts.

## Tests

Follow the [database test setup](START_HERE.md#run-tests).
Tests cover idempotence, progress, duplicate starts, rescheduling, retained
completion/history, revoked courses/resources, malformed-data rollback, network
failures, invalid identity/token and interrupted job recovery.
