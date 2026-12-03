"""Read the token owner's actual Canvas calendar for enrolled course contexts."""
from datetime import datetime, timedelta
from typing import Annotated
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select

from app.api.coursework import DB, Identity
from app.canvas.client import CanvasClient
from app.core.config import get_settings
from app.db.models import Assignment, Course, Enrollment, User
from app.canvas.visibility import visible_courses

router = APIRouter(prefix='/api/v1', tags=['calendar'])


class CalendarItem(BaseModel):
    id: str
    course_id: int
    title: str
    start_at: datetime | None
    end_at: datetime | None = None
    all_day: bool = False
    all_day_date: str | None = None
    html_url: str | None = None
    assignment_id: int | None = None
    item_type: str


def read_calendar(client, courses, assignment_ids, start, end):
    by_context={f'course_{course.canvas_course_id}':course.id for course in courses}
    items={}
    contexts=list(by_context)
    for offset in range(0,len(contexts),10):
        for kind in ('assignment','event'):
            params=[('type',kind),('start_date',start.isoformat()),('end_date',end.isoformat()),('undated','false')]
            params.extend(('context_codes[]',context) for context in contexts[offset:offset+10])
            for raw in client.pages('calendar_events?' + urlencode(params)):
                if raw.get('hidden') or raw.get('workflow_state')=='deleted':
                    continue
                context=raw.get('effective_context_code') or raw.get('context_code')
                course_id=by_context.get(context)
                if course_id is None or not raw.get('start_at'):
                    continue
                canvas_assignment=(raw.get('assignment') or {}).get('id')
                if canvas_assignment is None and str(raw['id']).startswith('assignment_'):
                    canvas_assignment=str(raw['id']).removeprefix('assignment_')
                key=f"{course_id}:{raw['id']}:{raw['start_at']}"
                items[key]=CalendarItem(id=key,course_id=course_id,title=raw['title'],start_at=raw['start_at'],end_at=raw.get('end_at'),
                    all_day=bool(raw.get('all_day')),all_day_date=raw.get('all_day_date'),html_url=raw.get('html_url'),
                    assignment_id=assignment_ids.get((course_id,str(canvas_assignment))),item_type=kind)
    return sorted(items.values(),key=lambda item:item.start_at)


@router.get('/calendar',response_model=list[CalendarItem])
def calendar(db: DB,user_id: Identity,start: datetime,end: datetime,
             course_ids: Annotated[list[int],Query()]):
    if start.utcoffset() is None or end.utcoffset() is None or not timedelta(0)<end-start<=timedelta(days=32):
        raise HTTPException(422,'Use a timezone-aware calendar range of at most 32 days')
    ids=set(course_ids)
    allowed=visible_courses(db,user_id)
    if allowed is not None and not ids.issubset(set(allowed)):raise HTTPException(404,'Course unavailable')
    if not ids or len(ids)>50:
        raise HTTPException(422,'Choose 1 to 50 enrolled courses')
    courses=list(db.scalars(select(Course).join(Enrollment).where(Enrollment.user_id==user_id,Course.id.in_(ids))))
    if len(courses)!=len(ids):
        raise HTTPException(404,'Course unavailable')
    settings=get_settings()
    user=db.get(User,user_id)
    if not settings.canvas_base_url or not settings.canvas_access_token or user is None:
        raise HTTPException(503,'Canvas calendar is not configured')
    origin=settings.canvas_base_url.rstrip('/')
    if user.canvas_base_url!=origin or any(course.canvas_base_url!=origin for course in courses):
        raise HTTPException(403,'Canvas identity does not match the requested calendar')
    assignments=db.scalars(select(Assignment).where(Assignment.course_id.in_(ids)))
    assignment_ids={(item.course_id,item.canvas_assignment_id):item.id for item in assignments}
    try:
        with CanvasClient(origin,settings.canvas_access_token.get_secret_value()) as client:
            profile=client.get('users/self/profile')
            if str(profile.get('id'))!=user.canvas_user_id:
                raise HTTPException(403,'Canvas token belongs to a different account')
            return read_calendar(client,courses,assignment_ids,start,end)
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code in (401,403):
            raise HTTPException(503,'Canvas calendar authorization unavailable') from None
        raise HTTPException(502,'Canvas calendar request failed') from None
    except (httpx.RequestError,ValueError,KeyError,TypeError):
        raise HTTPException(502,'Canvas calendar response unavailable') from None
