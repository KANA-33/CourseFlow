# CourseFlow frontend handoff

## Current status

The frontend includes CourseFlow sign-in and sign-out, a **Connect Canvas** screen, and the To-do, Courses, Study, and Profile tabs. To-do recommends the next upcoming assignment. Study supports previews, reviews, and practice quizzes using course material. Profile shows Canvas sync progress and the last successful sync.

The app defaults to the single-user development session on web and Expo Go. It uses the Canvas account already configured in the backend and opens To-do automatically. The account sign-in and connection screens have been tested with simulated responses. Live account endpoints, per-user Canvas OAuth, and device integration testing are pending.

## Run or preview

From the repository root, start the Expo web frontend:

```sh
cd frontend
npm ci
npm run web -- --localhost --port 8082
```

Open [http://localhost:8082](http://localhost:8082). Follow the [local Canvas web setup](../docs/LOCAL_CANVAS_WEB.md) or the [Expo Go development setup](../docs/MOBILE_EXPO_GO.md) to configure the backend. For a phone, run `npx expo start --lan` from `frontend/` and scan the QR code. The development app defaults to port `8000` on the browser or Expo host.

Open the shared `CourseFlow_UI_Preview.html` file in a browser. Both accounts
use the sample password `DemoPass123`.

| Preview account | What to try |
| --- | --- |
| `demo@courseflow.test` | View **Study next** above the calendar. Click **Start review → Generate review → Take practice quiz**, then open **Profile** to see the Canvas connection and last sync time. |
| `unlinked@courseflow.test` | View the **Connect Canvas** screen for a first-time user, including the prompt to sign in on the school's Canvas page. |

The standalone preview uses sample data. Live Canvas authorization requires
the integrated backend. Share any live test-account credentials privately with
the team.

## Account sign-in preview

To test the flow with a backend that implements the contract below, set `EXPO_PUBLIC_ACCOUNT_AUTH=true` and set `EXPO_PUBLIC_API_URL` to its HTTPS origin before starting Expo. For browser testing, allow the web frontend origin in the backend's CORS configuration. For Expo Go, use an HTTPS certificate trusted by the phone.

1. **Sign in.** CourseFlow sends the email and password to the backend. The app waits for the result and shows an error if the credentials are rejected.
2. **Check the Canvas link.** A linked account opens To-do. An unlinked account sees **Connect Canvas**.
3. **Authorize in Canvas.** **Connect Canvas** requests an authorization URL and opens Canvas. CourseFlow opens To-do after the backend confirms the link. The existing sync flow can then start the initial import.
4. **Manage the connection.** **Profile → Manage Canvas connection** lets users check or disconnect their link. An expired grant shows **Reconnect Canvas**. Canceling authorization leaves the account unlinked. **Sign out** ends the CourseFlow session.
5. **Refresh Canvas data.** **Profile → Sync now** starts a job. The frontend polls for the result and reloads the dashboard and calendar after completion. Profile displays the progress, warnings, errors, and last successful sync time.

## Backend API contract

These paths and payloads are used when account sign-in is enabled. The existing backend supports the development session and sync endpoints.

| Endpoint | Expected behavior |
| --- | --- |
| `POST /api/v1/auth/login` | Accept JSON `{ "email": "...", "password": "..." }`. Return `401` for incorrect credentials. For web, set a session cookie and return `204` or a JSON success response. For Expo Go, return JSON with `access_token` for CourseFlow API requests. |
| `GET /api/v1/me` | Return the current CourseFlow user's profile, including `display_name` and optionally `email`. Web calls this on startup and after returning from Canvas to restore the cookie session. Return `401` for a missing or expired CourseFlow session. |
| `POST /api/v1/auth/logout` | End the current CourseFlow session and clear the web session cookie when applicable. Return `204`. The frontend clears the mobile bearer token on successful sign-out. |
| `GET /api/v1/canvas/connection` | Return JSON with `status` and optional `canvas_name` and `message`. Supported states are `connected`, `disconnected`, `expired`, and `unavailable`. Use `connected` only after the current user is linked. Use `message` for a user-facing explanation, including canceled authorization when available. Reserve `401` for an invalid CourseFlow session. |
| `POST /api/v1/canvas/connection/authorize` | Return JSON with an HTTPS `authorization_url` from the configured Canvas installation. Generate short-lived OAuth state bound to the current CourseFlow user. |
| `DELETE /api/v1/canvas/connection` | Unlink the current user's Canvas account, invalidate the grant, and stop serving that account's Canvas data to the former owner. Return `204` after unlinking succeeds. |
| `POST /api/v1/canvas/sync` | Start a sync for the current linked user and return `202` with the initial job status. A concurrent job returns `409`, which the frontend handles by reading the existing job status. |
| `GET /api/v1/canvas/sync` | Return current job details, including `run_id`, `status`, `progress`, `last_success_at`, `message`, and `warnings`. See [Canvas Sync](../docs/CANVAS_SYNC.md). |

The backend owns the OAuth callback. Configure the school's Canvas developer key and registered callback URL, validate OAuth state, exchange the authorization code, securely store and refresh Canvas tokens, and bind the Canvas identity to the current CourseFlow user. Keep Canvas credentials server-side. The Expo Go bearer token authenticates CourseFlow requests.

After authorization or cancellation, send web users back to the configured CourseFlow web URL. Expo Go users can return to the open app, which checks the connection on foreground or when they tap **Check connection**. [Canvas OAuth reference](https://developerdocs.instructure.com/services/canvas/oauth2/file.oauth)

Courses, assignments, calendar, personal tasks, and AI study endpoints must use the same CourseFlow session and enforce access for the current user's Canvas link. See [local backend and PostgreSQL setup](../docs/START_HERE.md), [Canvas Sync](../docs/CANVAS_SYNC.md), and [AI study setup](../docs/AI_STUDY.md).

## Verify before merging

From `frontend/`, run:

```sh
npm test
npm run export -- --platform web --output-dir /tmp/courseflow-web-check
```

- **Sign-in and sign-out.** On web and Expo Go, verify incorrect credentials are rejected, valid credentials enter the expected screen, and signing out ends the session.
- **First link and reconnection.** Authorize a new account, verify its own courses appear, and check that canceling authorization keeps the account unlinked. An expired Canvas grant should show **Reconnect Canvas** while the CourseFlow session remains valid.
- **Sync.** Verify **Sync now** shows progress and advances the last successful sync timestamp only after the backend reports success. A failure should show the error and allow a retry.
- **Connection refresh.** While answering a quiz, switch away and return while the connection status request times out. Verify the quiz stays open with the answers intact. Repeat with a background sync that fails and with a successful sync followed by a failed dashboard reload. A confirmed disconnect or expired Canvas grant should show the connection screen.
- **Account isolation.** After disconnecting, verify the app and direct API calls can no longer access the detached Canvas data. Use two authorized accounts to verify each can see only its own coursework and study data.
- **Study flow.** With a linked account, open the recommended assignment's course from **Study next**, generate a review with a specific topic, reopen it from history, and take the practice quiz. Verify that quiz generation uses the saved topic and that submission shows the score and feedback.
