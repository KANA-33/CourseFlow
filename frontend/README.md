# CourseFlow frontend

AI Preview / Review / Practice quiz: see [AI study setup](../docs/AI_STUDY.md).

Physical phone / Expo Go: see [mobile setup](../docs/MOBILE_EXPO_GO.md).
Use `npx expo start --lan`. Enter the one-time code printed by the backend setup command.
The API address is detected from Expo; Canvas credentials stay server-side.

From the repository root, install the frontend dependencies and start the Expo web preview.

```sh
cd frontend
npm ci
npm run web
```

For Expo Go, run `npm start` from the same directory and scan the QR code.
Run `npm test` from this directory to check the frontend logic.

The original Courses / To-do / Study / Profile screens now read synced Canvas
courses, assignments, modules and personal study tasks from the backend. The
additional Canvas-only page and sample-mode switch have been removed. For the local browser session, run on port 8082:

```sh
npm run web -- --localhost --port 8082
```

See [Local Canvas Web](../docs/LOCAL_CANVAS_WEB.md) for backend setup and limitations.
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
