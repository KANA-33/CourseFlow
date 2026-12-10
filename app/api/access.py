"""Dependencies for the application's future identity and file access providers."""

from typing import Annotated

from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.coursework import development_user
from app.api.course_content import authorized_canvas
from app.canvas.study_sources import accessible_files, accessible_pages
from app.db.models import CourseFile
from app.db.session import get_db


def get_authenticated_user_id(user_id: Annotated[int, Depends(development_user)]) -> int:
    """Return the database user ID after the application's login check."""
    return user_id


def get_authorized_file_ids(
    course_id: int,
    user_id: Annotated[int, Depends(get_authenticated_user_id)],
    db: Annotated[Session, Depends(get_db)],
) -> frozenset[int]:
    """Resolve files the authenticated user may access in this course."""
    with authorized_canvas(db,user_id,course_id) as (client,course):
        ids=[str(file['id']) for file in accessible_files(client,course)+accessible_pages(client,course)]
    return frozenset(db.scalars(select(CourseFile.id).where(CourseFile.course_id==course_id,CourseFile.canvas_file_id.in_(ids))))
