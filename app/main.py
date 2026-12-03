from fastapi import FastAPI
from app.api.health import router as health_router
from app.api.study_content import router as study_content_router

app = FastAPI(title="CourseFlow API", version="0.1.0")
app.include_router(health_router)
app.include_router(study_content_router)

# Canvas routes are pending.
