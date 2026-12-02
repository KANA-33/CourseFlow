"""Single-account development API. Production requires real identity providers."""
from datetime import datetime
from secrets import compare_digest
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import Assignment, Course, Enrollment, Module, StudyTask
from app.db.session import get_db

router = APIRouter(prefix="/api/v1", tags=["coursework"])
bearer = HTTPBearer(auto_error=False)


def development_user(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    settings = get_settings()
    expected = settings.development_api_token
    if settings.app_env != "development" or expected is None or len(expected.get_secret_value()) < 32 or not settings.development_user_id:
        raise HTTPException(503, "Development identity is not configured; production login is pending")
    if credentials is None or not compare_digest(credentials.credentials.encode(), expected.get_secret_value().encode()):
        raise HTTPException(401, "Authentication required", headers={"WWW-Authenticate": "Bearer"})
    return settings.development_user_id


DB = Annotated[Session, Depends(get_db)]
Identity = Annotated[int, Depends(development_user)]


def require_course(db, user_id, course_id):
    if db.get(Enrollment, (user_id, course_id)) is None:
        raise HTTPException(404, "Course unavailable")


class Record(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class CourseResponse(Record):
    id: int
    name: str
    course_code: str | None
    term_name: str | None


class AssignmentResponse(Record):
    id: int
    course_id: int
    title: str
    due_at: datetime | None
    points_possible: float | None
    html_url: str | None


class ModuleResponse(Record):
    id: int
    name: str
    position: int | None


class TaskCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    course_id: int = Field(gt=0)
    title: str = Field(min_length=1, max_length=255)
    due_at: datetime | None = None
    estimated_minutes: int | None = Field(default=None, ge=1, le=10080)
    assignment_id: int | None = Field(default=None, gt=0)

    @field_validator("due_at")
    @classmethod
    def aware_date(cls, value):
        if value is not None and value.utcoffset() is None:
            raise ValueError("Include a timezone offset in due_at")
        return value


class TaskResponse(Record):
    id: int
    course_id: int
    assignment_id: int | None
    title: str
    due_at: datetime | None
    estimated_minutes: int | None
    status: str


class TaskStatus(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["todo", "in_progress", "done"]


@router.get("/courses", response_model=list[CourseResponse])
def courses(db: DB, user_id: Identity):
    return list(db.scalars(select(Course).join(Enrollment).where(Enrollment.user_id == user_id).order_by(Course.id)))


@router.get("/courses/{course_id}/assignments", response_model=list[AssignmentResponse])
def assignments(course_id: int, db: DB, user_id: Identity):
    require_course(db, user_id, course_id)
    return list(db.scalars(select(Assignment).where(Assignment.course_id == course_id).order_by(Assignment.due_at.asc().nulls_last(), Assignment.id)))


@router.get("/courses/{course_id}/modules", response_model=list[ModuleResponse])
def modules(course_id: int, db: DB, user_id: Identity):
    require_course(db, user_id, course_id)
    return list(db.scalars(select(Module).where(Module.course_id == course_id).order_by(Module.position.asc().nulls_last(), Module.id)))


@router.get("/tasks", response_model=list[TaskResponse])
def tasks(db: DB, user_id: Identity, include_done: bool = False):
    query = select(StudyTask).join(Enrollment, (Enrollment.user_id == StudyTask.user_id) & (Enrollment.course_id == StudyTask.course_id)).where(StudyTask.user_id == user_id)
    if not include_done:
        query = query.where(StudyTask.status != "done")
    # Earliest deadlines first, undated tasks last, stable tie-breaking by ID.
    return list(db.scalars(query.order_by(StudyTask.due_at.asc().nulls_last(), StudyTask.id)))


@router.post("/tasks", response_model=TaskResponse, status_code=201)
def create_task(request: TaskCreate, db: DB, user_id: Identity):
    require_course(db, user_id, request.course_id)
    if request.assignment_id is not None:
        assignment = db.get(Assignment, request.assignment_id)
        if assignment is None or assignment.course_id != request.course_id:
            raise HTTPException(404, "Assignment unavailable")
    task = StudyTask(user_id=user_id, **request.model_dump(), status="todo")
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.patch("/tasks/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, request: TaskStatus, db: DB, user_id: Identity):
    task = db.get(StudyTask, task_id)
    if task is None or task.user_id != user_id:
        raise HTTPException(404, "Task unavailable")
    require_course(db, user_id, task.course_id)
    task.status = request.status
    db.commit()
    db.refresh(task)
    return task
