from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session
from app.db.base import Base
from app.db.models import Assignment, Course, CourseFile, Enrollment, User
from app.db.repository import upsert_assignment, upsert_course, upsert_file
from app.schemas.canvas import CanvasAssignment, CanvasCourse, CanvasFile


def test_upsert_course_and_assignment_idempotent():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        connection.execute("PRAGMA foreign_keys=ON")
    Base.metadata.create_all(engine)

    with Session(engine) as db:
        with db.begin():
            user = User(display_name="Synthetic User")
            db.add(user)
            db.flush()
            course_dto = CanvasCourse(canvas_base_url="https://canvas.example.invalid", canvas_course_id="large-id-123", name="CS101")
            course = upsert_course(db, course_dto)
            db.add(Enrollment(user_id=user.id, course_id=course.id))
            assignment_dto = CanvasAssignment(canvas_assignment_id="hw-1", title="Homework")
            upsert_assignment(db, course.id, assignment_dto)
            upsert_file(db, course.id, CanvasFile(canvas_file_id="f-1", filename="lec.pdf"))
        with db.begin():
            upsert_course(db, CanvasCourse(canvas_base_url="https://canvas.example.invalid", canvas_course_id="large-id-123", name="CS101 Updated"))
            upsert_assignment(db, course.id, CanvasAssignment(canvas_assignment_id="hw-1", title="Homework Updated"))
            upsert_file(db, course.id, CanvasFile(canvas_file_id="f-1", filename="lec_new.pdf"))
        assert db.scalar(select(Course).where(Course.id == course.id)).name == "CS101 Updated"
        assert db.scalar(select(Assignment)).title == "Homework Updated"
        assert db.scalar(select(CourseFile)).filename == "lec_new.pdf"
        assert len(db.scalars(select(Course)).all()) == 1
        assert len(db.scalars(select(Assignment)).all()) == 1


def test_study_content_rejects_unenrolled_user():
    from sqlalchemy.exc import IntegrityError
    from app.db.models import StudyContent
    engine = create_engine("sqlite+pysqlite:///:memory:")
    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        connection.execute("PRAGMA foreign_keys=ON")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        with db.begin():
            user = User(display_name="Not Enrolled")
            course = Course(canvas_base_url="https://canvas.example.invalid", canvas_course_id="1", name="CS101")
            db.add_all([user, course])
        db.add(StudyContent(user_id=user.id, course_id=course.id, content_type="review", title="Review", content_json={"summary": "..."}))
        import pytest
        with pytest.raises(IntegrityError):
            db.commit()
