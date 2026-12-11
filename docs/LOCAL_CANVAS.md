# Canvas development on Web and Expo Go

Follow this guide to run the dashboard with one authorized Canvas student account. Web uses a localhost browser session. Expo Go can use an optional private-network development session.

This guide uses **development sessions**. Keep `ACCOUNT_AUTH_ENABLED=false` and `EXPO_PUBLIC_ACCOUNT_AUTH` unset or false. For a password-protected demo, complete the initial Canvas import and identity setup below, then switch to [account setup](ACCOUNT_AUTH.md#first-account). To test registration alone, go straight to [local Web setup](ACCOUNT_AUTH.md#local-web-setup).

## Prepare the backend

Follow [Local development setup](START_HERE.md) through the database migration. Use a development database dedicated to this Canvas account. In the repository-root `.env`, set `APP_ENV=development`, `CANVAS_BASE_URL` to the school's HTTPS Canvas origin, and `CANVAS_ACCESS_TOKEN` to an authorized token for the student account. Keep the token in the backend environment.

From the repository root, run the connection check, first sync, and local identity setup.

```sh
python -m scripts.check_canvas
python -m scripts.sync_canvas --skip-unavailable-files
python -m scripts.configure_local_web
```

The connection check reads the profile and counts active student courses. The initial sync writes the course snapshot to PostgreSQL. During that import, `--skip-unavailable-files` allows a course file-list HTTP 403 to be recorded as a warning. Assignment or module access errors, account authentication failures, rate limits, and network errors still stop the first import. See [Canvas synchronization](CANVAS_SYNC.md) for permission changes after setup.

The configuration helper expects one synced student at the configured Canvas origin. It selects that identity, creates a backend development secret if needed, and enables browser sessions for `localhost` and `127.0.0.1` on ports 8081 and 8082. If it reports multiple synced students, check that you are using the intended development database. Restart the API whenever you change `.env`.

## Run Expo Web

Start the backend from the repository root.

```sh
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal, from the repository root, install the frontend dependencies with the Node version in [Prerequisites](START_HERE.md#prerequisites) and start Expo.

```sh
cd frontend
npm ci
npm run web -- --localhost --port 8082
```

Open [http://localhost:8082](http://localhost:8082). The app connects to the API on port 8000 and opens To-do. The browser receives a signed HttpOnly session cookie with a one-hour lifetime. Keep the web origin and API hostname on loopback.

## Run Expo Go on a phone

After the shared backend setup, enable mobile access from the repository root and start the API on the network interface. If Uvicorn is already running, stop it first.

```sh
python -m scripts.configure_mobile
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

In a second terminal, start the Expo LAN server from `frontend/`.

```sh
cd frontend
npm ci
npx expo start --lan
```

Connect the computer and phone to the same trusted private network. Scan the Expo QR code and allow local-network access on the phone when prompted. The app gets the backend hostname from Expo and uses port 8000. It automatically obtains and renews an in-memory development session. The API and Expo must remain running.

If the phone cannot connect, check the computer's firewall and Wi-Fi client isolation. Expo's tunnel covers the frontend. The phone still needs a route to the API, either through LAN mode or through a reachable API address set in `EXPO_PUBLIC_API_URL`.

While LAN access is enabled, native clients that can reach the API from the private network can open a session for the configured student. Use a trusted network and avoid forwarding the API port. Set `MOBILE_ACCESS_ENABLED=false` and restart the API on `127.0.0.1` when returning to browser-only development.

## Check the dashboard

The frontend currently filters courses to Fall 2026. If the sync succeeds and the dashboard is empty, check the synced course terms in the API before troubleshooting Canvas access.

- Open **To-do** to see the selected week's Canvas calendar. **Study next → Start preview** opens a course on the next class day. When no timetable can be confirmed, choose a course manually in **Study**. Refreshing the calendar updates that week. Completing a personal task saves it in PostgreSQL. Canvas submission status is independent.
- Open **Courses** and check a course's Syllabus, Materials, and Schedule. The backend reads published material within the student's Canvas access and rejects locked items. Supported PDFs up to 25 MiB can show a first-page preview. The full files open in Canvas.
- Open the course overview to check posted grades. The course total comes directly from the student's Canvas enrollment. Category points summarize visible grades. Hidden and unavailable scores stay blank.
- Open **Profile → Sync now** to check progress, warnings, and the last successful sync timestamp. Check [Canvas synchronization](CANVAS_SYNC.md) for automatic refresh timing and [AI study](AI_STUDY.md) to enable generation.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Unexpected sign-in or account login disabled | Match the [account flags](ACCOUNT_AUTH.md#local-web-setup) across services and restart both. |
| Profile shows disconnected after registration | New registrations start empty. Only the configured student's login has the existing Canvas link. |
| Courses appear but there is no next class | Inspect the [syllabus response](CANVAS_SYNC.md#syllabus-and-next-class) for a usable schedule and term dates. |
| Expo cannot resolve a motion or haptics package | Run `npm ci` inside `frontend/` with registry access, then restart Expo. |

For the account-enabled frontend contract and verification commands, see the [frontend handoff](../frontend/README.md).
