# Development roadmap

[Project overview](../README.md) · [Local development setup](START_HERE.md) · [Team workflow](TEAM_WORKFLOW.md)

## Implemented baseline

- CourseFlow registration, login, logout and revocable sessions are implemented. The [account guide](ACCOUNT_AUTH.md) explains how to preserve an existing demo student's data.
- Canvas sync and live syllabus reads support a timetable-based preview on the next class day.
- [Study](AI_STUDY.md) supports material checks, dated class pages, linked readings, multi-source reviews, review-based quizzes and optional video search.

These features still need end-to-end checks in the target demo environment.

## Reproduce the live local demo

- [ ] Verify database migrations on each teammate's development setup and run the PostgreSQL integration suite against a disposable database with pgvector.
- [ ] Use an authorized Canvas test account to check the full flow on Web and a physical phone, from initial import and manual sync through the calendar, course materials, and grades.
- [ ] Generate a preview, review, and quiz with an approved source and configured OpenAI project. Verify the citations, saved review history, answer feedback, and behavior when access to the source changes.
- [ ] Compare a parsed meeting time with the actual syllabus. Verify the manual Study path for a course without a schedule.
- [ ] Register an unlinked account and verify it cannot see the demo student's courses or history. Sign out, then sign in with the linked login.
- [ ] Check that optional video search can fail without losing a guide and that changing the selected materials prompts a recheck.

The demo is ready when another teammate can reproduce it using the [local Canvas guide](LOCAL_CANVAS.md) and [AI study guide](AI_STUDY.md).

## Connect each account to Canvas

- [ ] Replace the single configured student bridge with a connection owned by each signed-in user. Keep the empty workspace available before linking.
- [ ] Implement per-user Canvas OAuth, including callback verification, token storage and refresh, connection status, reconnection, and unlinking.
- [ ] Scope Canvas sync, coursework, personal tasks, and AI study history to the current user's connection. Validate isolation with two authorized users and verify access revocation after unlinking.

The milestone is complete when a user can sign in on Web or Expo Go, link their Canvas account, and see only their own coursework and study data. See the [frontend account contract](../frontend/README.md#account-api-contract).

## Prepare for hosted use

- [ ] Separate development and production configuration and verify that hosted services cannot issue development sessions.
- [ ] Agree on data retention for course content, embeddings, and study records. Configure access controls, backups, and logging for the chosen deployment environment.
- [ ] Validate failures involving expired credentials, restricted course files, Canvas outages, and provider quota before any deployment with real student data.

Track owners and delivery progress in GitHub issues and pull requests.
