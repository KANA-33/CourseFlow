"""Idempotent small-demo synchronization helpers used by Canvas adapter.

Do NOT accept user_id from the browser here. Auth/authorization must be added
before exposing real Canvas records through an HTTP API.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.models import Assignment, Course, CourseFile
from app.schemas.canvas import CanvasAssignment, CanvasCourse, CanvasFile


def upsert_course(db: Session, item: CanvasCourse) -> Course:
    course = db.scalar(select(Course).where(
        Course.canvas_base_url == item.canvas_base_url,
        Course.canvas_course_id == item.canvas_course_id,
    ))
    if course is None:
        course = Course(canvas_base_url=item.canvas_base_url, canvas_course_id=item.canvas_course_id, name=item.name)
        db.add(course)
    course.name = item.name
    course.course_code = item.course_code
    course.term_name = item.term_name
    db.flush()
    return course


def upsert_assignment(db: Session, course_id: int, item: CanvasAssignment) -> Assignment:
    assignment = db.scalar(select(Assignment).where(
        Assignment.course_id == course_id,
        Assignment.canvas_assignment_id == item.canvas_assignment_id,
    ))
    if assignment is None:
        assignment = Assignment(course_id=course_id, canvas_assignment_id=item.canvas_assignment_id, title=item.title)
        db.add(assignment)
    assignment.title = item.title
    assignment.due_at = item.due_at
    assignment.points_possible = item.points_possible
    assignment.html_url = item.html_url
    db.flush()
    return assignment


def upsert_file(db: Session, course_id: int, item: CanvasFile) -> CourseFile:
    file = db.scalar(select(CourseFile).where(
        CourseFile.course_id == course_id,
        CourseFile.canvas_file_id == item.canvas_file_id,
    ))
    if file is None:
        file = CourseFile(course_id=course_id, canvas_file_id=item.canvas_file_id, filename=item.filename)
        db.add(file)
    file.filename = item.filename
    file.mime_type = item.mime_type
    # The file is NOT downloaded by this function; path only changes after storage is verified.
    db.flush()
    return file
