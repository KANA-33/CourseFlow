# CourseFlow frontend

From the repository root, install the frontend dependencies and start the Expo web preview.

```sh
cd frontend
npm ci
npm run web
```

For Expo Go, run `npm start` from the same directory and scan the QR code.
Run `npm test` from this directory to check the frontend logic.

The prototype uses sample data in `src/data.js` and syllabus preview images in
`assets/syllabi/`. Frontend integration should use the
[CourseFlow API](../docs/BACKEND_INTEGRATION.md). Keep Canvas credentials on the backend.
