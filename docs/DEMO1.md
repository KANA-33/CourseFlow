# demo1 — team setup and collaboration

`demo1` is a working demo branch for the CSC 493 classroom presentation. It currently contains a React Native / Expo frontend built by Pearl761, using prepared sample data. Teammates can add a demo backend to this branch through pull requests. This is not the final architecture or a production release.

## Run the app

Install Node.js with npm and install Expo Go on your phone. Then:

```sh
git clone --branch demo1 https://github.com/KANA-33/CourseFlow.git
cd CourseFlow
npm ci
npx expo login
npm start
```

Sign in with **your own Expo account** in both the computer CLI and Expo Go. Use the same account on your own two devices; you do not need to share the frontend author's account. Keep the phone and computer on the same Wi-Fi. Scan the terminal's QR code using the iPhone Camera or Android Expo Go.

If you already have the repository, save or commit your current changes before switching branches:

```sh
git fetch origin
git switch demo1
git pull --ff-only origin demo1
npm ci
npm start
```

If `demo1` does not exist locally, use `git switch --track origin/demo1` instead of `git switch demo1`.

To preview on a computer, run `npm run web`. The browser preview is a fallback for the same React Native interface. For phone layout checks, use Expo Go. After a code change, Expo usually refreshes automatically; press `r` in the Expo terminal if needed. If no apps are connected, reopen the project in Expo Go and scan the active QR code again.

## What works in this demo

- Courses: grade summary, sample syllabus preview, weekly materials, and course schedule.
- Study: Preview and Review, course selection, links into course materials/schedule, and practice quizzes with scoring.
- To-do: a weekly date picker, tasks planned for the selected day, course filtering, category colors, and individual due times. Completed tasks disappear.
- Profile: local name and completed-task storage.

Dates are fixed around **October 29, 2026** for the presentation. Scores, materials, deadlines, resources, and questions are samples. Canvas, live AI, a backend, and real authentication inside the app are not connected. Expo login is only for the development preview. Syllabus pages are bundled previews of sample PDFs.

## Add a demo backend

Create a separate branch based on `demo1` so teammates can keep running the demo while you work:

```sh
git switch demo1
git pull --ff-only origin demo1
git switch -c feat/demo1-backend
```

Suggested locations (not yet implemented):

- `backend/`: backend code and its own dependency manifest, startup instructions, and `.env.example`.
- `src/api/`: the mobile app's API client and response adapters.
- `src/data.js`: current mock fixtures; keep them available for classroom fallback until backend integration works.

The current frontend imports the fixtures directly. Adding a backend folder alone does **not** connect it. Add an API client and loading/error behavior, then switch the relevant screens to consume the returned data. Prefer adapting API responses to the existing frontend shapes first, so backend integration does not require changing every screen at once.

The current shapes are defined in `src/data.js`:

| Collection | Key relationships |
| --- | --- |
| `courses` | Stable course `id`, code, name, grading categories |
| `lessons` | `course` refers to a course ID |
| `weeks` | Course, week number, start and end dates |
| `materials` | `week` refers to a week ID; optional `lesson` refers to a lesson ID |
| `schedule` | Course, grading category, deadline, submission status, score |
| `reviewAssessments` | Course, assessment deadline, lesson IDs, quiz lesson |
| `tasks` | Course, lesson, type, planned date, deadline and due time |

Dates use `YYYY-MM-DD`; due times currently use `HH:mm` without a timezone. Agree on timezone handling before integrating real deadlines. Do not replace stable IDs with display names. Keep an ungraded score as `null`, not zero. A task's `plannedDate` is the day it appears in To-do; `due` and `dueTime` are its deadline.

For a physical phone, an API URL such as `http://localhost:8000` points to the **phone itself**. Use the backend computer's reachable LAN address, bind the server to the LAN interface for local testing, and keep both devices on the same network. Document the actual chosen port and configuration in `backend/README.md`.

If using Expo environment variables, a possible client setting is `EXPO_PUBLIC_API_URL`. It is public app configuration, **not a place for secrets**. Keep Canvas credentials, AI API keys, and other secrets on the backend; commit only example variable names. An `.env` file or this variable alone does not connect the current frontend.

Before opening a PR, add your backend setup instructions and verify the phone can reach it. Then:

```sh
npm test
git add backend src/api
# Add any other frontend files you deliberately changed.
git commit -m "feat: add demo1 backend integration"
git push -u origin feat/demo1-backend
```

Use `git add backend src/api` only after those folders exist. On GitHub, open the PR with **base: `demo1`**, not `main`. Describe endpoints, setup steps, what now uses live data, and what remains mocked. Each contributor should use their own Git author identity and GitHub account.

## Preserve and replace this demo

`demo1` is the shared demo working branch and can receive backend changes. Once a classroom version is settled, save that exact commit with an annotated tag, for example `demo1-presentation`. A tag records the snapshot; keep further work on branches. Do not create the tag until the intended frontend/backend version has been agreed.

For larger redesigns, create a new branch and open a PR. Keep the demo history so the team can compare or restore the earlier presentation without maintaining copied folders or rewriting published history.
