# Local Canvas web integration

This web connection is a single-account, localhost-only development connection.
For optional native Expo Go LAN pairing, see [mobile setup](MOBILE_EXPO_GO.md).
Neither flow provides production login or hosted access.

## Start

From the repository root, with Canvas credentials already configured in the ignored
root `.env` (never commit or share it):

```sh
source .venv/bin/activate
docker compose up -d db
python -m alembic upgrade head
python -m scripts.check_canvas
python -m scripts.sync_canvas --skip-unavailable-files
python -m scripts.configure_local_web
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal:

```sh
cd frontend
npm ci
npm run web -- --localhost --port 8082
```

Open http://localhost:8082. The configuration helper creates a random backend API
secret if needed, selects the single synced Canvas user and opts into localhost
browser sessions. It does not print secrets. It sets CORS to the two loopback web
origins on ports 8081 and 8082; restart the API after configuration changes.

## Data flow

Canvas -> PostgreSQL via the sync command -> existing enrollment-scoped REST APIs
-> liveData adapter -> the teammate's original four-tab frontend. The browser uses a signed, expiring HttpOnly cookie; it does
not receive the Canvas token or the backend API secret. Non-loopback clients,
unapproved origins, missing identity and production environments cannot bootstrap
this demo session. SameSite is strict and cookies expire after one hour. Reconnect
renews the local session. Anyone with access to this computer and the allowed
local page can access this one configured account; do not expose the services,
forward their ports, or use this as a multi-user authentication system.

Courses and assignments use database IDs. Due dates are displayed in the browser's
local timezone. All assignments are included, including past or undated ones;
Canvas submission/grade status is fetched live in course Overview and Schedule,
not stored in the assignment snapshot. Personal study
task completion is independent of Canvas submission. A task's completion is saved
to PostgreSQL; no Canvas records are modified.

The Sync button now starts a fresh Canvas synchronization and shows progress;
Profile shows the last success and failures. See [Canvas Sync](CANVAS_SYNC.md).
The calendar refresh icon refreshes the selected week only. Network or
API failures show an error instead of substituting demo data.

## Permission limits

The optional `--skip-unavailable-files` skips only file-list HTTP 403 responses.
Without the flag synchronization remains strict. Assignment/module errors, 401,
429 and network failures abort synchronization before writing the snapshot.
Unavailable file lists are counted in command output and never bypassed.
Authorized module items can still be read
through their course-scoped Canvas endpoints even if the file list is unavailable.

The original four-tab UI is the only interface. The standalone Canvas view and
sample-mode switch were removed. Courses and course schedules use actual API
records. The week calendar reads actual Canvas Calendar assignment and event
endpoints for current-semester courses. Timed entries use local dates; all-day
entries use Canvas all-day dates. Undated assignments never appear on Today and
remain accessible in course Schedule. Calendar errors are shown, not replaced
with assignment-list fallbacks. Checkbox
completion creates/updates a personal backend task, never a Canvas submission.
The profile name comes from the synced user record and is read-only. Materials
shows actual module names and lazily loads their published items. Syllabus text,
page text and HTTPS resource links are fetched live with account and enrollment
checks. File lists and module-referenced files respect Canvas permissions. PDFs
up to 25 MB show a first-page preview and page count; full documents and other
file types open in Canvas. The backend limits download redirects to known Canvas
file hosts and never forwards the Canvas bearer token to a CDN. Locked content
is rejected. Grades load on entering Overview or Schedule, then every ten minutes
while that section remains mounted; Overview also offers Refresh grades. Course
totals come directly from the student's Canvas enrollment, without recomputing
Canvas drop rules or grading periods. Hidden or unavailable totals stay empty.
Only the configured student's posted assignment scores are returned; excused and
unposted scores stay empty. Category points summarize visible graded work and
are not represented as the authoritative Canvas category calculation. No grade
writes are made to Canvas. AI content uses the Study integration described in
[AI study setup](AI_STUDY.md); real generation requires a backend OpenAI key. The old
sample dataset remains as a test fixture only and is not loaded by runtime screens.

## Verify

```sh
python -m pytest -q
cd frontend
npm test
```

PostgreSQL tests require a separate migrated disposable test database in
`COURSEFLOW_TEST_DATABASE_URL`. Never point test fixtures at the real Canvas
database. No local `.env`, database contents, screenshots or credentials should
be committed.
