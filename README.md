# CourseFlow

**AI-Powered Course Management and Study Assistant**  
**Project:** Capstone Project · **Status:** Early Development (MVP)

## Overview

**Backend integration branch:** see [Backend Integration](docs/BACKEND_INTEGRATION.md)
for the implemented Canvas synchronization, coursework/task APIs, development
authentication, run commands and remaining integration boundaries. The starter
status tables below describe the original baseline, not this branch's full progress.

For frontend startup, the offline sign-in preview, and the planned demo-account
integration, see the [frontend README](frontend/README.md).

CourseFlow is a web application designed to help university students organize coursework and turn existing course materials into actionable study support. It brings information from Canvas LMS—such as courses, assignments, due dates, and learning resources—into a centralized dashboard.

Canvas helps instructors distribute and manage course materials, but students may still need to review multiple course pages, prioritize competing deadlines, and prepare their own study guides. CourseFlow aims to build an **actionable study layer on top of Canvas data**: a unified view of coursework, personalized study planning, and AI-generated learning materials grounded in authorized course documents.

Our primary goals are to:

1. **Integrate Canvas LMS:** Retrieve course, assignment, module, and file metadata through the Canvas REST API with appropriate authorization.
2. **Simplify study planning:** Consolidate deadlines and learning tasks, with future support for priority-based planning.
3. **Support learning with AI:** Use document processing and retrieval-augmented generation (RAG) to produce course-specific preview guides, review summaries, and practice quizzes.

> **Current scope:** This repository is a shared starter codebase, not a completed product. It contains the initial FastAPI service, PostgreSQL models and migration, Canvas data schemas and persistence helpers, and local document extraction/chunking utilities. Live Canvas synchronization, the interactive frontend, embeddings, vector retrieval, and LLM generation have not yet been implemented.

## Planned Features

| Feature | Intended capability | Current status |
| --- | --- | --- |
| Canvas LMS integration | Retrieve authorized courses, assignments, modules, and file metadata | Input schemas and database upsert helpers available; live API integration pending |
| Centralized dashboard | View courses, due dates, and study tasks in one place | Frontend directory reserved; UI pending |
| Study planning | Organize tasks by deadline, progress, and priority | Database structure available; planning logic pending |
| AI study materials | Generate preview guides, review summaries, and practice quizzes from course content | Text extraction and chunking available; RAG/generation pending |
| Progress tracking | Record task status and quiz attempts | Initial tables available; application workflows pending |
| Learning resources | Suggest relevant educational videos through the YouTube Data API | Planned |

## Architecture

```text
                            Canvas LMS
                                |
                     Authorized Canvas API
                                |
                                v
                   Canvas Integration (planned)
                                |
                                v
  Web Dashboard <-------- FastAPI Backend --------> PostgreSQL
     (planned)          APIs and services        SQLAlchemy + Alembic
                                |
                                v
                          AI Pipeline
                Parsing --> Chunking --> Embeddings
                                           (planned)
                                               |
                                               v
                                Permission-filtered RAG
                                   + LLM generation
                                       (planned)
```

**Data storage:** PostgreSQL stores structured application records. Original PDF/PPTX documents will be kept in access-controlled file storage. Semantic retrieval is planned using pgvector. A shared database does **not** imply shared access to students' private data; production use requires authentication and course/file-level authorization.

## Technology Stack

| Layer | Technology | Status |
| --- | --- | --- |
| Backend | Python 3.11/3.12, FastAPI, Uvicorn | Starter service implemented |
| Database | PostgreSQL 16 via Docker Compose | Local configuration and schema defined |
| ORM and migrations | SQLAlchemy 2, Alembic, Psycopg 3 | Models and initial migration included |
| Document processing | PyMuPDF, python-pptx | Local PDF/PPTX/TXT/MD extraction and chunking implemented |
| Testing and CI | pytest, GitHub Actions | Basic tests and workflow configured |
| Vector retrieval | pgvector | Planned; no embedding column/search yet |
| AI generation | Embedding API, LLM API, RAG | Planned; provider not selected |
| Frontend | To be selected by the frontend developer | Placeholder only |

## Repository Structure

The project follows a **monorepo** approach: backend, frontend, shared interfaces, and project documentation live in one GitHub repository. The tree below reflects the initial starter code; `app/canvas/` will be added when Canvas integration begins.

```text
courseflow/
├── .github/workflows/
│   └── tests.yml                 # GitHub Actions tests
├── app/
│   ├── ai/
│   │   ├── document_parser.py    # PDF/PPTX/TXT/MD text extraction
│   │   └── chunking.py           # Text chunking
│   ├── api/
│   │   └── health.py             # Service/database health checks
│   ├── core/
│   │   └── config.py             # Environment configuration
│   ├── db/
│   │   ├── base.py               # SQLAlchemy declarative base
│   │   ├── models.py             # Database models
│   │   ├── repository.py         # Canvas metadata persistence helpers
│   │   └── session.py            # Database engine/session
│   ├── schemas/
│   │   └── canvas.py             # Normalized Canvas input schemas
│   └── main.py                   # FastAPI application entry point
├── frontend/
│   └── README.md                 # Frontend placeholder
├── migrations/
│   ├── versions/
│   │   └── 0001_initial_schema.py
│   └── env.py                    # Alembic migration environment
├── scripts/
│   ├── seed_demo.py              # Synthetic demo data
│   └── preview_chunks.py         # Document extraction/chunk preview
├── tests/                         # Automated tests
├── docs/
│   ├── START_HERE.md              # Detailed local development guide
│   ├── TEAM_WORKFLOW.md           # Collaboration and integration rules
│   └── NEXT_STEPS.md              # Milestones and acceptance criteria
├── .env.example                   # Local environment template
├── docker-compose.yml            # Development PostgreSQL service
├── alembic.ini                    # Migration configuration
├── requirements.txt              # Python dependencies
└── README.md                      # Project overview
```

## Prerequisites

- **Python 3.11 or 3.12** with `pip`
- **Docker** and **Docker Compose v2** (Docker Desktop or equivalent)
- **Git** and a terminal (Windows PowerShell, macOS, or Linux)

The starter application does not require a Canvas access token or AI API key. Credentials will be configured securely on the backend when those integrations are implemented.

## Quick Start

Run these commands from the repository root. The commands below use a macOS/Linux shell; the [development setup guide](docs/START_HERE.md) includes Windows PowerShell equivalents and troubleshooting.

```bash
# Clone the repository (replace the placeholder URL)
git clone <repository-url>
cd <repository-directory>

# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate

# Install dependencies
python -m pip install -r requirements.txt

# Copy local configuration
cp .env.example .env

# Start PostgreSQL and apply the initial migration
docker compose up -d db
alembic upgrade head

# Start the development API
uvicorn app.main:app --reload
```

Once running:

- API documentation: <http://127.0.0.1:8000/docs>
- API health check: <http://127.0.0.1:8000/api/v1/health>
- Database health check: <http://127.0.0.1:8000/api/v1/health/db>

For platform-specific setup, database checks, running tests, document parsing, and common issues, see **[Local Development Setup](docs/START_HERE.md)**.

## Team and Responsibilities

| Team member | Primary responsibilities | Main code areas |
| --- | --- | --- |
| **Chenqian Liao** | Database design/implementation, migrations, document processing, RAG, AI study-content generation | `app/db/`, `app/ai/`, `migrations/` |
| **Zipeng Deng** | Canvas REST API integration, authorized data synchronization, backend integration | Planned `app/canvas/`, shared API/schema areas |
| **Peiang Yu** | Frontend development, course dashboard, task views, AI-content presentation | `frontend/` |

We work in feature branches and integrate changes through pull requests. See **[Team Workflow](docs/TEAM_WORKFLOW.md)** for branch conventions, shared interfaces, and review requirements.

## Development Status

**Included in the starter:**

- [x] FastAPI application with service/database health checks
- [x] SQLAlchemy models for 10 initial business tables and an Alembic migration
- [x] Normalized Canvas input schemas and metadata upsert helpers
- [x] Local extraction and chunking for text-based PDF, PPTX, TXT, and MD files
- [x] Basic automated tests and a GitHub Actions workflow

**Planned next:**

- [ ] Validate migrations against a running team PostgreSQL instance
- [ ] Implement Canvas REST API integration, authentication, and authorization
- [ ] Build the dashboard and its backend data APIs
- [ ] Add secure course-file ingestion and storage
- [ ] Implement embeddings and permission-filtered pgvector retrieval
- [ ] Generate cited preview guides, review summaries, and practice quizzes
- [ ] Record learning progress and integrate the complete user flow

See **[Development Roadmap](docs/NEXT_STEPS.md)** for implementation phases and acceptance criteria.

## Security and Development Guidelines

- Never commit `.env`, Canvas OAuth tokens, database passwords, API keys, private student data, or course documents.
- Store secrets server-side; the browser should call authorized backend APIs rather than connect directly to PostgreSQL.
- Keep original documents in private, access-controlled storage; use the database for metadata and processing results.
- Manage schema changes with Alembic migrations, and review changes through pull requests.
- **Authentication and authorization have not yet been implemented. The starter must not be deployed publicly to process real students' private course data.**

---

**CourseFlow — Making course management smarter and studying more effective.**
