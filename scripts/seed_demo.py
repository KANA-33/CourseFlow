"""Seed SYNTHETIC demo data; no Canvas login, no private student records."""
from sqlalchemy import select
from app.db.models import Enrollment, User
from app.db.repository import upsert_assignment, upsert_course, upsert_file
from app.db.session import get_session_factory
from app.schemas.canvas import CanvasAssignment, CanvasCourse, CanvasFile


def main() -> None:
    with get_session_factory()() as db:
        with db.begin():
            user = db.scalar(select(User).where(User.canvas_base_url == "https://canvas.example.invalid", User.canvas_user_id == "demo-user"))
            if user is None:
                user = User(canvas_base_url="https://canvas.example.invalid", canvas_user_id="demo-user", display_name="Demo Student")
                db.add(user)
                db.flush()
            course = upsert_course(db, CanvasCourse(
                canvas_base_url="https://canvas.example.invalid", canvas_course_id="demo-cs101",
                name="DEMO: Introduction to Python", course_code="DEMO-CS101"))
            enrollment = db.get(Enrollment, (user.id, course.id))
            if enrollment is None:
                db.add(Enrollment(user_id=user.id, course_id=course.id))
            upsert_assignment(db, course.id, CanvasAssignment(
                canvas_assignment_id="demo-hw1", title="DEMO: Homework 1", points_possible=100))
            upsert_file(db, course.id, CanvasFile(
                canvas_file_id="demo-file1", filename="demo_lecture.pdf", mime_type="application/pdf"))
    print("Synthetic demo records inserted/updated (idempotent).")


if __name__ == "__main__":
    main()
