# CourseFlow frontend handoff

The Expo app provides To-do, Courses, Study, and Profile on Web and Expo Go. By default it opens To-do using the backend's single-student development session. The CourseFlow sign-in and Connect Canvas screens have been exercised with simulated responses. The current backend provides development sessions and Canvas sync. Live account login, logout, and per-user OAuth integration are pending.

## Run the app

Use the Node version in [Local development setup](../docs/START_HERE.md#prerequisites). Follow [Canvas development on Web and Expo Go](../docs/LOCAL_CANVAS.md) for backend setup and the platform-specific Expo commands.

In the running app, open **Study next → Start review** when an upcoming assignment is available. Generate a review, reopen it from history, and try **Take practice quiz**. See [AI study](../docs/AI_STUDY.md) for source and provider requirements.

## Account integration

To test the account screens with a compatible backend, set `EXPO_PUBLIC_ACCOUNT_AUTH=true` and `EXPO_PUBLIC_API_URL` to its HTTPS origin before starting Expo. For Web, allow the frontend origin in the backend's CORS configuration. For Expo Go, use a certificate trusted by the phone.

1. **Sign in.** CourseFlow sends the email and password to the backend. A linked account opens To-do. An unlinked account opens **Connect Canvas**.
2. **Authorize in Canvas.** The app requests an authorization URL and opens Canvas. After the backend confirms the link, CourseFlow opens To-do and the existing sync flow can start the initial import.
3. **Manage the connection.** Open **Profile → Manage Canvas connection** to check or disconnect the link. An expired grant shows **Reconnect Canvas**. Canceling authorization keeps the account unlinked. **Sign out** ends the CourseFlow session.

### Account API contract

| Endpoint | Expected behavior |
| --- | --- |
| `POST /api/v1/auth/login` | Accept JSON `{"email": "...", "password": "..."}` and return `401` for invalid credentials. On Web, set a session cookie and return `204` or a JSON success response. For Expo Go, return JSON with `access_token`. |
| `GET /api/v1/me` | Return the current CourseFlow user's `display_name` and optional `email`. Web uses this endpoint to restore the session. Return `401` for a missing or expired session. The current repository implements `/me` for the development identity. |
| `POST /api/v1/auth/logout` | End the CourseFlow session, clear the Web cookie when applicable, and return `204`. The frontend clears its mobile bearer token after sign-out or if the session has already expired. |
| `GET /api/v1/canvas/connection` | Return a `status` of `connected`, `disconnected`, `expired`, or `unavailable`, with optional `canvas_name` and `message`. Reserve `401` for an invalid CourseFlow session. |
| `POST /api/v1/canvas/connection/authorize` | Return an HTTPS `authorization_url` for the school's Canvas installation and bind short-lived OAuth state to the current CourseFlow user. |
| `DELETE /api/v1/canvas/connection` | Unlink the current user's Canvas account, invalidate the grant, revoke access to its data, and return `204`. |

The backend owns the OAuth callback. Validate state, exchange the code, store and refresh Canvas tokens server-side, and bind the Canvas identity to the current CourseFlow user. Send Web users back to the configured frontend after authorization or cancellation. Expo Go checks the connection on foreground resume or when the user taps **Check connection**. [Canvas OAuth reference](https://developerdocs.instructure.com/services/canvas/oauth2/file.oauth)

Coursework, calendar, personal tasks, AI study, and the existing `GET` and `POST /api/v1/canvas/sync` paths must use the same account session and honor its Canvas link. The current sync API is described in [Canvas synchronization](../docs/CANVAS_SYNC.md).

## Verification

Run the frontend checks from `frontend/`.

```sh
npm ci
npm test
```

Export the Web build to a temporary folder on Windows PowerShell.

```powershell
npm run export -- --platform web --output-dir (Join-Path $env:TEMP 'courseflow-web-check')
```

On macOS or Linux, use the system temporary directory.

```sh
npm run export -- --platform web --output-dir /tmp/courseflow-web-check
```

For the **development session**, check **Profile → Sync now** and confirm that it displays progress, warnings or failures, and the last successful timestamp. Open a quiz, trigger a background sync, and check that the current study screen and answers survive a sync failure or a failed dashboard reload. With an authorized file and provider key, verify that a quiz from a saved review uses its topic and that submission shows the score and feedback.

With an **account backend**, verify rejected credentials, successful sign-in and sign-out, first link, cancellation, reconnection after expiry, and isolation between two authorized accounts. Confirm that a temporary connection status error preserves an open quiz and that a confirmed unlink or expired grant takes the user to the connection screen.
