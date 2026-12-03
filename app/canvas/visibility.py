"""Current permissions are a snapshot; historical business records stay intact."""
from app.db.models import CanvasSyncState


def snapshot_for(db,user_id):
    state=db.get(CanvasSyncState,user_id)
    return state.snapshot if state is not None else None


def visible_courses(db,user_id):
    snapshot=snapshot_for(db,user_id)
    return None if snapshot is None else [int(key) for key in snapshot]


def resource_ids(db,user_id,course_id,kind):
    snapshot=snapshot_for(db,user_id)
    if snapshot is None:
        return None  # Existing pre-migration records, until their first managed sync.
    return snapshot.get(str(course_id),{}).get(kind,[])


def resource_available(db,user_id,course_id,kind):
    snapshot=snapshot_for(db,user_id)
    return snapshot is None or snapshot.get(str(course_id),{}).get(kind+'_available',False)
