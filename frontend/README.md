# CourseFlow frontend handoff

The Expo app provides To-do, Courses, Study, and Profile on Web and Expo Go. By default it uses the single-student development session. Account registration, login, logout, current-user lookup and session expiry are implemented; see [account setup](../docs/ACCOUNT_AUTH.md). Per-user Canvas OAuth is still pending. The existing configured Canvas student's login can use the current dashboard; unlinked accounts cannot access that student's data.

## Run the app

Use the Node version in [Local development setup](../docs/START_HERE.md#prerequisites). Follow [Canvas development on Web and Expo Go](../docs/LOCAL_CANVAS.md) for backend setup and the platform-specific Expo commands.

## Walk through the dashboard

1. In **To-do**, use **Study next → Start preview** for a course on the next class day. If no timetable is available, choose a course directly in **Study**.
2. Choose **Preview** for one source or **Review** for up to eight. Select **Check materials** and read the coverage warnings. Generation requires a separate click and a backend key.
3. Open a saved review. If prompted, select **Check quiz materials**, then **Take practice quiz**. Submit answers to see explanations. Use **Find related videos** on a preview or review to request optional links.

See [AI study](../docs/AI_STUDY.md) for source permissions, costs and request order.

## Frontend code map

| File | Responsibility |
| --- | --- |
| [App.js](App.js) | Sign-in, dashboard navigation, calendar and sync state |
| [api.js](src/api.js) and [canvasApi.mjs](src/canvasApi.mjs) | API origin, account mode and authenticated requests |
| [CourseDetail.js](src/CourseDetail.js) and [nextClass.mjs](src/nextClass.mjs) | Course details and timetable-based preview selection |
| [studySources.mjs](src/studySources.mjs) and [StudyWorkspace.js](src/StudyWorkspace.js) | Dated sources, material checks, generation, history and quizzes |
| [LearningPlan.js](src/LearningPlan.js) and [motion.js](src/motion.js) | Structured guide sections and interaction feedback |

## Account integration

For localhost, use [local Web setup](../docs/ACCOUNT_AUTH.md#local-web-setup). For a phone or hosted account backend, set `EXPO_PUBLIC_ACCOUNT_AUTH=true` and `EXPO_PUBLIC_API_URL` to its HTTPS origin before starting Expo. For Web, allow the frontend origin in the backend's CORS configuration. For Expo Go, use a certificate trusted by the phone.

1. **Sign in or create an account.** Both flows open the main workspace immediately. Canvas connection is optional and never blocks navigation.
2. **Check Canvas in Profile.** **Profile → Connect Canvas** checks the existing backend connection and displays its status. This demo button does not initiate OAuth or create a new grant.
3. **Use linked data.** The configured demo account reads its existing Canvas courses. Unlinked accounts show empty course/study states; automatic Canvas sync remains paused. **Sign out** ends the session.

### Account API contract

| Endpoint | Expected behavior |
| --- | --- |
| `POST /api/v1/auth/register` | Create an independent account with display name, email, password and matching confirmation; automatically sign in. |
| `POST /api/v1/auth/login` | Web receives an HttpOnly cookie. Native clients request `session_type: bearer` and receive an access token. Invalid credentials return `401`. |
| `GET /api/v1/auth/session` | Inspect the current user and session expiry. |
| `GET /api/v1/me` | Return the current session user's profile; missing or expired sessions return `401`. |
| `POST /api/v1/auth/logout` | Revoke the current session and clear its cookie. |
| `GET /api/v1/canvas/connection` | Read the configured demo connection status. OAuth authorization and disconnect capabilities are currently disabled. |

Coursework, calendar, personal tasks, AI study, and the existing `GET` and `POST /api/v1/canvas/sync` paths must use the same account session and honor its Canvas link. The current sync API is described in [Canvas synchronization](../docs/CANVAS_SYNC.md).

## Verification

Run the frontend checks from `frontend/`.

```sh
npm ci
npm test
```

If Windows passes the literal `tests/*.test.mjs` to Node, expand it in PowerShell first.

```powershell
$testFiles = (Get-ChildItem -Path tests -Filter '*.test.mjs').FullName
node --test $testFiles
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

With an **account backend**, verify registration, rejected credentials, sign-in, sign-out, session expiry and isolation. Both linked and unlinked accounts enter the main workspace. Confirm that **Profile → Connect Canvas** reports the existing status without opening an authorization page, and that unlinked accounts do not start Canvas sync.
