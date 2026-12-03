from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.api.health import router as health_router
from app.api.coursework import router as coursework_router
from app.api.study_content import router as study_content_router

app = FastAPI(title="CourseFlow API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=get_settings().cors_origins,
                   allow_methods=["GET", "POST", "PATCH"], allow_headers=["Authorization", "Content-Type"])
app.include_router(health_router)
app.include_router(coursework_router)
app.include_router(study_content_router)