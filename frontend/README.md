# CourseFlow frontend

AI Preview / Review / Practice quiz: see [AI study setup](../docs/AI_STUDY.md).

## Sign-in preview

Open `CourseFlow_Sign_In_Preview.html` in a browser to try sign-in, incorrect
password feedback, and **Profile → Sign out**. The standalone HTML uses mock
courses and a mock backend. Its public sample credentials are
`demo@courseflow.test` and `DemoPass123`.

## Demo account with Canvas data

Backend integration is pending. For the live demo, the backend owner provisions
one CourseFlow test account and maps its session to the database user whose Canvas
courses are already synced. Share that test account's credentials privately with
the presenters. Keep the Canvas token in the backend environment.
See [Canvas Sync](../docs/CANVAS_SYNC.md) for the existing synchronization flow.

The frontend currently expects the following interface:

| Endpoint | Frontend expectation |
| --- | --- |
| `POST /api/v1/auth/login` | Accepts `email` and `password` as JSON. Invalid credentials return `401`. Web receives a session cookie. Expo Go receives JSON with an `access_token` used as a bearer token. |
| `GET /api/v1/me` | Returns the signed-in user's profile through the existing endpoint. |
| `POST /api/v1/auth/logout` | Ends the current session and clears the web cookie when applicable. |

## Run the frontend

From the repository root, install the frontend dependencies and start the Expo web preview.

```sh
cd frontend
npm ci
npm run web
```

For Expo Go, run `npx expo start --lan` from the same directory and scan the QR
code. The API address is detected from Expo. Account sign-in requires the
interface above. The [local mobile setup](../docs/MOBILE_EXPO_GO.md) documents
the earlier LAN development session.
Run `npm test` from this directory to check the frontend logic.

The original Courses / To-do / Study / Profile screens now read synced Canvas
courses, assignments, modules and personal study tasks from the backend. The
additional Canvas-only page and sample-mode switch have been removed. For the local browser session, run on port 8082:

```sh
npm run web -- --localhost --port 8082
```

See [Local Canvas Web](../docs/LOCAL_CANVAS_WEB.md) for PostgreSQL and Canvas
setup. Its local browser session instructions describe the earlier development
session. This frontend's sign-in screen uses the account interface above.
Use Sync Canvas now in Profile to refresh metadata, with progress, the last
success time and warnings. See [Sync behavior](../docs/CANVAS_SYNC.md).
While the app is active it also syncs automatically when the last successful
snapshot is at least 10 minutes old, including on opening or returning to the
foreground. Failures use delayed retry; closed/backgrounded apps do not schedule
new syncs. The manual button remains available.
`src/liveData.mjs` maps API records to the original UI's data shape. `src/data.js`
remains only as the original test fixture; neither App nor CourseDetail imports it.
No grades, submission status, syllabus previews or AI study content are invented
when those features are not yet provided by the backend.
Canvas tokens and the backend API secret are never bundled into the frontend.
The optional EXPO_PUBLIC_API_URL is only an API base URL, not a credential.
