# AI study

## From a class page to a quiz

1. Open **Study** and choose a course, or use **To-do → Study next → Start preview**. The dashboard uses the syllabus timetable. The material picker uses dates in page titles, so confirm the selected reading before continuing.
2. Choose **Preview** for one source or **Review** for up to eight sources in the same course. Leave the topic blank to use the source title.
3. Select **Check materials**. Review readable text coverage, linked readings and warnings. This can fetch documents and public articles without calling OpenAI.
4. Select **Generate preview** or **Generate review**. The app prepares each source, indexes missing embeddings and requests a cited guide. These provider calls may incur charges.
5. To practice, open a review from history. Select **Check quiz materials** if prompted, then **Take practice quiz**. Submit one answer per question to reveal correct choices and explanations.
6. Use **Recheck materials for updates** when readings change. A warning indicates that the current source text or selected range differs from the saved guide.

## Configure generation

Set `OPENAI_API_KEY` in the ignored repository-root `.env` or the backend process environment. Restart the API and follow [Canvas development on Web and Expo Go](LOCAL_CANVAS.md) to connect the app. Keep the key out of Expo public variables.

The backend uses OpenAI's `text-embedding-3-small` for 1536-dimensional vectors and `gpt-4.1-mini` for structured generation with `store: false`. File preparation and generation return HTTP 503 when they need a missing key. Opening Study loads source metadata and history. Provider calls begin when the user requests generation.

## Source access and API flow

| Endpoint | Behavior |
| --- | --- |
| `GET /api/v1/courses/{course_id}/study-sources` | Lists accessible module pages and supported files and records their metadata locally. When the file list returns 403, the backend checks accessible files referenced by published, unlocked modules. |
| `GET /api/v1/courses/{course_id}/study-sources/{file_id}/content` | Reads a class page's instructions and original links. |
| `GET /api/v1/courses/{course_id}/study-sources/{file_id}/scope` | Returns readability, chunk count, fingerprint, readings and warnings before indexing. |
| `POST /api/v1/courses/{course_id}/study-sources/{file_id}/prepare` | Rechecks current file access, downloads up to 25 MiB, extracts text with page or slide references, and indexes chunks. Unchanged chunks reuse existing embeddings. The temporary source file is removed after parsing. |
| `POST /api/v1/courses/{course_id}/study-content` | Accepts a database `file_id`, a nonempty `topic`, and optionally `content_type` (`preview`, `review`, or `quiz`). The default is `review`. Retrieves authorized chunks, validates citations, and returns the saved result with HTTP 201. |
| `GET /api/v1/courses/{course_id}/study-content` | Returns up to 30 recent records owned by the current student whose sources are still accessible. Add `/{content_id}` to read one saved result. |
| `POST /api/v1/courses/{course_id}/study-content/{content_id}/attempts` | Accepts one zero-based choice per question as `{"answers": [...]}`. Saves the score and returns HTTP 201 with per-question correctness and the correct choices. |

The backend checks enrollment and live Canvas file permissions on generation, history reads, and quiz submission. Canvas bearer credentials stay on the Canvas origin during file downloads. Embedding sends extracted text to OpenAI, and generation sends the topic and retrieved excerpts. Use synthetic or approved material for provider testing. Study results and attempts stay in CourseFlow.

Supported files are PDF with readable text, PPTX, TXT, and MD. Image-only scans require OCR, which the current parser does not provide. The Canvas indexing endpoint rejects documents over 1,500 chunks. [Related video search](#related-youtube-videos) is optional and separate from guide generation.

### Example requests

Use CourseFlow IDs from `study-sources`, including for Canvas pages. Prepare every selected source first. For example, if the returned IDs are 12 and 18, send this JSON to `POST /api/v1/courses/{course_id}/study-content`.

```json
{
  "content_type": "review",
  "file_id": 12,
  "additional_file_ids": [18],
  "topic": "How do loops work?"
}
```

If the saved review has ID 42, request its quiz at the same endpoint. Keep the same source set. A preview cannot include additional sources, and only a quiz can reference a review.

```json
{
  "content_type": "quiz",
  "file_id": 12,
  "additional_file_ids": [18],
  "review_id": 42,
  "topic": "How do loops work?"
}
```

Use the returned **quiz** ID in the attempts URL. A choice index of 0 selects the first option. If a saved item disappears from history, check current enrollment and access to every source before regenerating.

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

## Dated class pages and linked readings

Study also lists Page items in published, unlocked Canvas modules. These use a
stable `page:` source identifier in the existing course_files table; no schema
change is needed. Authorization rechecks current module access for listing,
preparation, generation and history. The selected page is read live and rejects
locked or unpublished content.

`GET /api/v1/courses/{course_id}/study-sources/{file_id}/content` returns the class
instructions and original reading links. Preparation indexes the page plus up to
six directly linked readings or course files. Public HTTPS retrieval uses bounded
downloads and redirects, excludes private-network targets, and never forwards
Canvas credentials externally. Unavailable articles are reported, not invented.
For class-page citations, section 1 is the class page and later sections identify
linked readings. The existing preview/review/quiz pipeline uses these chunks.

The material picker orders dated pages chronologically. Preview starts with the
nearest upcoming date; Review starts with the most recent past date. Users can
select any accessible class or file manually.

## Structured learning workflow

Preview uses one selected class/document. Review may include up to eight authorized,
indexed sources from the same course. Each structured concept, reading-guide item,
checklist item, comparison, example, misconception, model answer and next step
references validated source chunk IDs. New provider schemas require all sections;
unsupported comparisons/examples can be empty. Legacy saved content remains readable.

Before generation the UI calls `GET .../study-sources/{id}/scope`. This reads the
selected material and bounded linked readings without calling OpenAI. It displays
coverage and warnings; a second explicit click generates content. The scope includes
a content fingerprint. Rechecking materials flags saved content with changed source
text or a different selected range. New results retain per-source fingerprints and
material titles in the existing JSON payload, without a schema migration.

Preview presents overview, objectives, 3–5 introductory concepts, required/optional
reading guidance, preparation questions and an interactive before-class checklist.
Review presents summary, concepts, comparisons, applications, misconceptions,
recall questions with answers hidden until requested, and specific next steps.
The generator must not invent instructor statements or exam priorities.

A practice quiz started from a Review sends `review_id` and the exact source range.
The backend verifies the Review owner, course and current source permissions and
passes its content as data to the quiz generator. Correct choices and explanations
are withheld from the question response. Submission returns explanations, topic,
citations and targeted re-study guidance. This does not claim overall mastery.

## Related YouTube videos

Preview and Review offer **Find related videos** after a guide has been generated. The backend searches using the guide's academic concepts, preferring English explanations and lectures, and returns up to two complementary videos. Search runs only when requested, using the configured backend OpenAI key (`gpt-5-mini` with web search); it does not require a YouTube API key.

Only video IDs present in the search sources are eligible. YouTube oEmbed verifies availability and supplies the title. The UI shows only two title links that open the original videos, including when older cached results contain three videos. Matching uses search information and metadata, not full video transcripts. Weak, duplicate, unavailable, and unverified candidates are omitted; the result may contain fewer than two videos.

`POST /api/v1/courses/{course_id}/study-content/{content_id}/videos` enforces the saved guide's ownership and current source access. Nonempty results are cached with the guide for 24 hours. Search failures show a retry option without replacing the guide.
