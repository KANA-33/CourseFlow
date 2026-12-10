"""Enrollment-scoped APIs for account or explicit development sessions."""
from datetime import datetime
from secrets import compare_digest
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import AccountCredential, Assignment, Course, Enrollment, Module, StudyTask, User
from app.db.session import get_db
from app.api.local_session import COOKIE, valid_session
from app.api.mobile_session import valid_mobile_session, lan_client
from app.canvas.visibility import resource_available, resource_ids, snapshot_for, visible_courses
from app.core.account_sessions import authenticated_account

router = APIRouter(prefix="/api/v1", tags=["coursework"])
bearer = HTTPBearer(auto_error=False)


def development_user(request: Request, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)], db: Annotated[Session,Depends(get_db)]):
    settings = get_settings()
    account=authenticated_account(request,db,settings,credentials.credentials if credentials else None)
    if account is not None:return account.user_id
    if credentials is None and not request.cookies.get(COOKIE):
        raise HTTPException(401, "Authentication required", headers={"WWW-Authenticate": "Bearer"})
    settings = get_settings()
    expected = settings.development_api_token
    if settings.app_env != "development" or expected is None or len(expected.get_secret_value()) < 32 or not settings.development_user_id:
        raise HTTPException(503, "Development identity is not configured; production login is pending")
    if credentials is None and valid_session(request.cookies.get(COOKIE), settings):
        if request.method not in ('GET','HEAD','OPTIONS') and request.headers.get('origin') not in settings.cors_origins:
            raise HTTPException(403,'Browser origin is not allowed')
        return settings.development_user_id
    if credentials is not None and valid_mobile_session(credentials.credentials,settings):
        if request.client is None or not lan_client(request.client.host) or request.headers.get('origin'):
            raise HTTPException(403,'Mobile session requires a native local-network client')
        return settings.development_user_id
    if credentials is None or not compare_digest(credentials.credentials.encode(), expected.get_secret_value().encode()):
        raise HTTPException(401, "Authentication required", headers={"WWW-Authenticate": "Bearer"})
    return settings.development_user_id


DB = Annotated[Session, Depends(get_db)]
Identity = Annotated[int, Depends(development_user)]


def require_course(db, user_id, course_id):
    allowed=visible_courses(db,user_id)
    if db.get(Enrollment, (user_id, course_id)) is None or (allowed is not None and course_id not in allowed):
        raise HTTPException(404, "Course unavailable")


class Record(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class CourseResponse(Record):
    id: int
    name: str
    course_code: str | None
    term_name: str | None
    assignments_available: bool = True
    modules_available: bool = True


class ProfileResponse(Record):
    id: int
    display_name: str
    email: str | None = None


@router.get('/me', response_model=ProfileResponse,response_model_exclude_none=True)
def profile(db: DB, user_id: Identity):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(401, 'Account unavailable')
    if get_settings().account_auth_enabled:
        credential=db.get(AccountCredential,user_id)
        return {'id':user.id,'display_name':user.display_name,'email':credential.email}
    return user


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
    query=select(Course).join(Enrollment).where(Enrollment.user_id==user_id).order_by(Course.id)
    allowed=visible_courses(db,user_id)
    if allowed is not None:query=query.where(Course.id.in_(allowed))
    return [CourseResponse.model_validate(course).model_dump() | {
        'assignments_available':resource_available(db,user_id,course.id,'assignments'),
        'modules_available':resource_available(db,user_id,course.id,'modules')} for course in db.scalars(query)]


@router.get("/courses/{course_id}/assignments", response_model=list[AssignmentResponse])
def assignments(course_id: int, db: DB, user_id: Identity):
    require_course(db, user_id, course_id)
    if not resource_available(db,user_id,course_id,'assignments'):raise HTTPException(403,'Canvas assignment access unavailable')
    query=select(Assignment).where(Assignment.course_id==course_id).order_by(Assignment.due_at.asc().nulls_last(),Assignment.id)
    ids=resource_ids(db,user_id,course_id,'assignments')
    if ids is not None:query=query.where(Assignment.id.in_(ids))
    return list(db.scalars(query))


@router.get("/courses/{course_id}/modules", response_model=list[ModuleResponse])
def modules(course_id: int, db: DB, user_id: Identity):
    require_course(db, user_id, course_id)
    if not resource_available(db,user_id,course_id,'modules'):raise HTTPException(403,'Canvas module access unavailable')
    query=select(Module).where(Module.course_id==course_id).order_by(Module.position.asc().nulls_last(),Module.id)
    ids=resource_ids(db,user_id,course_id,'modules')
    if ids is not None:query=query.where(Module.id.in_(ids))
    return list(db.scalars(query))


@router.get("/tasks", response_model=list[TaskResponse])
def tasks(db: DB, user_id: Identity, include_done: bool = False):
    query = select(StudyTask).join(Enrollment, (Enrollment.user_id == StudyTask.user_id) & (Enrollment.course_id == StudyTask.course_id)).where(StudyTask.user_id == user_id)
    if not include_done:
        query = query.where(StudyTask.status != "done")
    snapshot=snapshot_for(db,user_id)
    if snapshot is not None:
        assignments=[id for entry in snapshot.values() for id in entry.get('assignments',[])]
        query=query.where(StudyTask.course_id.in_([int(id) for id in snapshot]),
                          StudyTask.assignment_id.is_(None) | StudyTask.assignment_id.in_(assignments))
    # Earliest deadlines first, undated tasks last, stable tie-breaking by ID.
    return list(db.scalars(query.order_by(StudyTask.due_at.asc().nulls_last(), StudyTask.id)))


@router.post("/tasks", response_model=TaskResponse, status_code=201)
def create_task(request: TaskCreate, db: DB, user_id: Identity):
    require_course(db, user_id, request.course_id)
    if request.assignment_id is not None:
        assignment = db.get(Assignment, request.assignment_id)
        if assignment is None or assignment.course_id != request.course_id:
            raise HTTPException(404, "Assignment unavailable")
        ids=resource_ids(db,user_id,request.course_id,'assignments')
        if ids is not None and assignment.id not in ids:raise HTTPException(404,'Assignment unavailable')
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
    ids=resource_ids(db,user_id,task.course_id,'assignments')
    if task.assignment_id is not None and ids is not None and task.assignment_id not in ids:raise HTTPException(404,'Task unavailable')
    task.status = request.status
    db.commit()
    db.refresh(task)
    return task
