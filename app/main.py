from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.api.health import router as health_router
from app.api.coursework import router as coursework_router
from app.api.study_content import router as study_content_router
from app.api.local_session import router as local_session_router
from app.api.calendar import router as calendar_router
from app.api.canvas_sync import router as canvas_sync_router
from app.api.course_content import router as course_content_router
from app.api.mobile_session import router as mobile_session_router
from app.api.study_sources import router as study_sources_router

app = FastAPI(title="CourseFlow API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=get_settings().cors_origins, allow_credentials=True,
                   allow_methods=["GET", "POST", "PATCH", "DELETE"], allow_headers=["Authorization", "Content-Type"])
app.include_router(health_router)
app.include_router(coursework_router)
app.include_router(study_content_router)
app.include_router(local_session_router)
app.include_router(calendar_router)
app.include_router(canvas_sync_router)
app.include_router(course_content_router)
app.include_router(mobile_session_router)
app.include_router(study_sources_router)
