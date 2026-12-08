# AI study

On the Study tab, choose a course and an accessible Canvas file. Use **Generate preview**, **Generate review**, or **Generate practice quiz**. If you leave the topic blank, the app uses the file title. **Take practice quiz** on a saved review uses that review's source and topic. Study history is saved per student and course. The backend returns correct choices only after quiz submission.

## Configure generation

Set `OPENAI_API_KEY` in the ignored repository-root `.env` or the backend process environment. Restart the API and follow [Canvas development on Web and Expo Go](LOCAL_CANVAS.md) to connect the app. Keep the key out of Expo public variables.

The backend uses OpenAI's `text-embedding-3-small` for 1536-dimensional vectors and `gpt-4.1-mini` for structured generation with `store: false`. File preparation and generation return HTTP 503 when they need a missing key. Opening Study loads source metadata and history. Provider calls begin when the user requests generation.

## Source access and API flow

| Endpoint | Behavior |
| --- | --- |
| `GET /api/v1/courses/{course_id}/study-sources` | Lists supported Canvas files and records their metadata locally. When the file list returns 403, the backend checks accessible files referenced by published, unlocked modules. |
| `POST /api/v1/courses/{course_id}/study-sources/{file_id}/prepare` | Rechecks current file access, downloads up to 25 MiB, extracts text with page or slide references, and indexes chunks. Unchanged chunks reuse existing embeddings. The temporary source file is removed after parsing. |
| `POST /api/v1/courses/{course_id}/study-content` | Accepts a database `file_id`, a nonempty `topic`, and optionally `content_type` (`preview`, `review`, or `quiz`). The default is `review`. Retrieves authorized chunks, validates citations, and returns the saved result with HTTP 201. |
| `GET /api/v1/courses/{course_id}/study-content` | Returns up to 30 recent records owned by the current student whose sources are still accessible. Add `/{content_id}` to read one saved result. |
| `POST /api/v1/courses/{course_id}/study-content/{content_id}/attempts` | Accepts one zero-based choice per question as `{"answers": [...]}`. Saves the score and returns HTTP 201 with per-question correctness and the correct choices. |

The backend checks enrollment and live Canvas file permissions on generation, history reads, and quiz submission. Canvas bearer credentials stay on the Canvas origin during file downloads. Embedding sends extracted text to OpenAI, and generation sends the topic and retrieved excerpts. Use synthetic or approved material for provider testing. Study results and attempts stay in CourseFlow.

Supported files are PDF with readable text, PPTX, TXT, and MD. Image-only scans require OCR, which the current parser does not provide. The Canvas indexing endpoint rejects documents over 1,500 chunks. YouTube links in Study are topic searches.

## Local document commands

For parser and chunking checks with a non-sensitive test file, run from the repository root.

```sh
python -m scripts.preview_chunks path/to/test-lecture.pdf
```

Use `--size` and `--overlap` to vary the chunk boundaries. This command only prints a preview.

For the full local pipeline, use a migrated disposable database and a trusted local document mapped to an existing `course_files` record. The [synthetic backend setup](START_HERE.md#synthetic-backend-smoke-check) creates a sample student, course, and file record. Substitute their actual database IDs in the commands below. Indexing and generation require `OPENAI_API_KEY`.

```sh
python -m scripts.ingest_document FILE_ID path/to/test-lecture.pdf
python -m scripts.index_document FILE_ID
python -m scripts.generate_review USER_ID COURSE_ID FILE_ID "How do loops work?"
```

The import saves chunks and page or slide numbers. Indexing fills missing embeddings. Generation prints the saved `study_contents.id`. Use `--type preview` or `--type quiz` for other outputs. These commands are for trusted local operators. The dashboard uses the Canvas-authorized API flow above.

## Verification

Follow the [database test setup](START_HERE.md#run-tests) for PostgreSQL and pgvector. The synthetic-provider tests cover document preparation, the three study content types, history, quiz scoring, access revocation, and citation validation. Test provider access and result quality separately with an approved file and a real key.
