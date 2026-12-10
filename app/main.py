from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.responses import JSONResponse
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
from app.api.auth import router as auth_router
from app.api.canvas_connection import router as canvas_connection_router

app = FastAPI(title="CourseFlow API", version="0.1.0")


@app.exception_handler(RequestValidationError)
async def validation_error(request,exc):
    if request.url.path in ('/api/v1/auth/login','/api/v1/auth/register'):
        return JSONResponse(status_code=422,content={'detail':[
            {'loc':list(error['loc']),'msg':error['msg'],'type':error['type']} for error in exc.errors()]})
    return await request_validation_exception_handler(request,exc)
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
app.include_router(auth_router)
app.include_router(canvas_connection_router)
