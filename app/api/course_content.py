"""Fresh, permission-checked content reads; no arbitrary upstream URLs."""
from contextlib import contextmanager
from urllib.parse import quote

import httpx
from fastapi import APIRouter, HTTPException

from app.api.coursework import DB, Identity, require_course
from app.canvas.client import CanvasClient
from app.canvas.content import pdf_preview, readable_html, safe_link
from app.canvas.visibility import resource_ids
from app.canvas.grades import read_grades
from app.canvas.syllabus_reader import read_syllabus
from app.canvas.timetable import class_schedule
from sqlalchemy import select
from app.core.config import get_settings
from app.db.models import Assignment, Course, Module, User

router=APIRouter(prefix='/api/v1/courses/{course_id}',tags=['course content'])


@router.get('/grades')
def grades(course_id:int,db:DB,user_id:Identity):
    with authorized_canvas(db,user_id,course_id) as (client,course):
        user=db.get(User,user_id)
        ids={a.canvas_assignment_id:a.id for a in db.scalars(select(Assignment).where(Assignment.course_id==course_id))}
        return read_grades(client,course.canvas_course_id,user.canvas_user_id,ids)


@contextmanager
def authorized_canvas(db,user_id,course_id):
    require_course(db,user_id,course_id)
    course=db.get(Course,course_id);user=db.get(User,user_id);settings=get_settings()
    if not settings.canvas_base_url or not settings.canvas_access_token or user is None:
        raise HTTPException(503,'Canvas content is not configured')
    origin=settings.canvas_base_url.rstrip('/')
    if user.canvas_base_url!=origin or course.canvas_base_url!=origin:
        raise HTTPException(403,'Canvas account mismatch')
    try:
        with CanvasClient(origin,settings.canvas_access_token.get_secret_value()) as client:
            profile=client.get('users/self/profile')
            if str(profile.get('id'))!=user.canvas_user_id:raise HTTPException(403,'Canvas account mismatch')
            yield client,course
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code in (401,403,404):
            raise HTTPException(403,'This Canvas content is not available to your account') from None
        raise HTTPException(502,'Canvas content request failed') from None
    except (httpx.RequestError,ValueError,KeyError,TypeError):
        raise HTTPException(502,'Canvas content is temporarily unavailable') from None


def module_path(db,user_id,course,module_id):
    module=db.get(Module,module_id)
    ids=resource_ids(db,user_id,course.id,'modules')
    if module is None or module.course_id!=course.id or (ids is not None and module.id not in ids):
        raise HTTPException(404,'Module unavailable')
    return CanvasClient.course_path(course.canvas_course_id,f'modules/{quote(module.canvas_module_id,safe="")}')


def read_module(client,path):
    module=client.get(path)
    if module.get('state')=='locked' or module.get('published') is False:
        raise HTTPException(403,'This Canvas module is locked')


def require_unlocked(raw):
    if raw.get('locked_for_user') or raw.get('hidden_for_user') or raw.get('published') is False:
        raise HTTPException(403,'This Canvas item is locked or unpublished')


def file_content(client,course,file_id):
    file=client.get(client.course_path(course.canvas_course_id,f'files/{quote(str(file_id),safe="")}'))
    require_unlocked(file)
    result={'kind':'File','title':file.get('display_name') or file['filename'],'text':'','links':[],
            'open_url':f'{client.origin}/courses/{quote(course.canvas_course_id,safe="")}/files/{file["id"]}'}
    if file.get('content-type')=='application/pdf':
        try:result.update(pdf_preview(client,file))
        except Exception:result['preview_unavailable']=True
    return result


@router.get('/syllabus')
def syllabus(course_id:int,db:DB,user_id:Identity):
    with authorized_canvas(db,user_id,course_id) as (client,course):
        raw=client.get(f'courses/{quote(course.canvas_course_id,safe="")}?include[]=syllabus_body&include[]=term')
        result=read_syllabus(client,course.canvas_course_id,raw,raw.get('name') or course.name)
        term=raw.get('term') or {}
        result['class_schedule']=class_schedule(result['summary']['class_time'],raw.get('time_zone'),
            raw.get('start_at') or term.get('start_at'),raw.get('end_at') or term.get('end_at'))
        return result


@router.get('/modules/{module_id}/items')
def module_items(course_id:int,module_id:int,db:DB,user_id:Identity):
    with authorized_canvas(db,user_id,course_id) as (client,course):
        path=module_path(db,user_id,course,module_id);read_module(client,path)
        return [{'id':item['id'],'title':item['title'],'kind':item['type'],'position':item.get('position'),
                 'locked':bool((item.get('content_details') or {}).get('locked_for_user') or item.get('locked_for_user'))}
                for item in client.pages(path+'/items?include[]=content_details') if item.get('published') is not False]


@router.get('/modules/{module_id}/items/{item_id}/content')
def module_content(course_id:int,module_id:int,item_id:int,db:DB,user_id:Identity):
    with authorized_canvas(db,user_id,course_id) as (client,course):
        path=module_path(db,user_id,course,module_id);read_module(client,path)
        item=client.get(path+f'/items/{item_id}');require_unlocked(item)
        if (item.get('content_details') or {}).get('locked_for_user'):raise HTTPException(403,'This Canvas item is locked')
        kind=item['type'];url=safe_link(item.get('html_url'),client.origin)
        if kind=='Page':
            page=client.get(client.course_path(course.canvas_course_id,'pages/'+quote(item['page_url'],safe='')))
            require_unlocked(page)
            return {'kind':kind,'title':page['title'],**readable_html(page.get('body'),client.origin),'open_url':url}
        if kind=='File':return file_content(client,course,item['content_id'])
        if kind=='ExternalUrl':url=safe_link(item.get('external_url'),client.origin)
        return {'kind':kind,'title':item['title'],'text':'','links':[],'open_url':url}


@router.get('/files')
def course_files(course_id:int,db:DB,user_id:Identity):
    with authorized_canvas(db,user_id,course_id) as (client,course):
        try:files=list(client.pages(client.course_path(course.canvas_course_id,'files')))
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code==403:return {'available':False,'files':[]}
            raise
        return {'available':True,'files':[{'id':file['id'],'title':file.get('display_name') or file['filename'],'kind':'File'}
                for file in files if not file.get('locked_for_user') and not file.get('hidden_for_user')]}


@router.get('/files/{file_id}/content')
def listed_file_content(course_id:int,file_id:int,db:DB,user_id:Identity):
    with authorized_canvas(db,user_id,course_id) as (client,course):
        # Prove course membership through an authorized live listing before reading.
        files=client.pages(client.course_path(course.canvas_course_id,'files'))
        if not any(str(file['id'])==str(file_id) for file in files):raise HTTPException(404,'File unavailable in this course')
        return file_content(client,course,file_id)
