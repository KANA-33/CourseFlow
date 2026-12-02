"""Atomic metadata synchronization for the Canvas token's own student identity."""
from sqlalchemy import delete, select

from app.db.models import Enrollment, Module, User
from app.db.repository import upsert_assignment, upsert_course, upsert_file
from app.schemas.canvas import CanvasAssignment, CanvasCourse, CanvasFile


def synchronize(db, client):
    # Fetch every resource before writing: API errors cannot commit a partial snapshot.
    identity = client.get("users/self/profile")
    snapshot = []
    for course in client.pages("courses?enrollment_type=student&enrollment_state=active&include[]=term"):
        if "name" not in course:
            continue
        resources = {kind: list(client.pages(client.course_path(course["id"], kind)))
                     for kind in ("assignments", "modules", "files")}
        snapshot.append((course, resources))
    with db.begin():
        user = db.scalar(select(User).where(User.canvas_base_url == client.origin,
                                           User.canvas_user_id == str(identity["id"])))
        if user is None:
            user = User(canvas_base_url=client.origin, canvas_user_id=str(identity["id"]), display_name=identity["name"])
            db.add(user)
        user.display_name = identity["name"]
        user.email = identity.get("primary_email")
        db.flush()
        current_ids = []
        for raw, resources in snapshot:
            course = upsert_course(db, CanvasCourse(
                canvas_base_url=client.origin, canvas_course_id=str(raw["id"]), name=raw["name"],
                course_code=raw.get("course_code"), term_name=(raw.get("term") or {}).get("name")))
            current_ids.append(course.id)
            if db.get(Enrollment, (user.id, course.id)) is None:
                db.add(Enrollment(user_id=user.id, course_id=course.id, role="student"))
            for item in resources["assignments"]:
                upsert_assignment(db, course.id, CanvasAssignment(
                    canvas_assignment_id=str(item["id"]), title=item["name"], due_at=item.get("due_at"),
                    points_possible=item.get("points_possible"), html_url=item.get("html_url")))
            for item in resources["files"]:
                if not item.get("locked_for_user") and not item.get("hidden_for_user"):
                    upsert_file(db, course.id, CanvasFile(canvas_file_id=str(item["id"]),
                                filename=item["filename"], mime_type=item.get("content-type")))
            for item in resources["modules"]:
                row = db.scalar(select(Module).where(Module.course_id == course.id, Module.canvas_module_id == str(item["id"])))
                if row is None:
                    row = Module(course_id=course.id, canvas_module_id=str(item["id"]), name=item["name"])
                    db.add(row)
                row.name, row.position = item["name"], item.get("position")
        db.execute(delete(Enrollment).where(Enrollment.user_id == user.id, Enrollment.course_id.not_in(current_ids)))
        user_id = user.id
    return {"user_id": user_id, "courses": len(snapshot)}
