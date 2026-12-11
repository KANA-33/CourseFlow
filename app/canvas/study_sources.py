"""Resolve current Canvas file permissions, including module-only files."""
from pathlib import Path
import httpx

SUPPORTED={'.pdf','.pptx','.txt','.md'}


def supported(file):
    return Path(file.get('filename') or file.get('display_name') or '').suffix.lower() in SUPPORTED


def unlocked(file):
    return not file.get('locked_for_user') and not file.get('hidden_for_user') and file.get('published') is not False


def accessible_files(client,course):
    path=client.course_path(course.canvas_course_id,'')
    try:
        return [file for file in client.pages(path+'files') if unlocked(file) and supported(file)]
    except httpx.HTTPStatusError as error:
        if error.response.status_code!=403:raise
    return [file for file in module_files(client,course.canvas_course_id) if supported(file)]


def module_files(client,course_id,modules=None,*,on_unavailable=None):
    """Read only files linked by accessible module items, checking each file."""
    path=client.course_path(course_id,'')
    def denied(error):
        if error.response.status_code not in (403,404):raise error
        if on_unavailable is not None:on_unavailable(error.response.status_code)
    if modules is None:
        try:modules=list(client.pages(path+'modules'))
        except httpx.HTTPStatusError as error:
            denied(error);return []
    ids=set()
    for module in modules:
        if module.get('state')=='locked' or not unlocked(module):continue
        try:items=list(client.pages(path+f'modules/{int(module["id"])}/items?include[]=content_details'))
        except httpx.HTTPStatusError as error:
            denied(error);continue
        for item in items:
            details=item.get('content_details') or {}
            if item.get('type')=='File' and unlocked(item) and not details.get('locked_for_user') and not details.get('hidden_for_user'):
                ids.add(int(item['content_id']))
    files=[]
    for file_id in sorted(ids):
        try:file=client.get(path+f'files/{file_id}')
        except httpx.HTTPStatusError as error:
            denied(error);continue
        if unlocked(file):files.append(file)
    return files


def accessible_pages(client,course):
    """Module membership and lock state gate study pages; never enumerate hidden pages."""
    from hashlib import sha256
    from urllib.parse import quote
    path=client.course_path(course.canvas_course_id,'')
    result={}
    try:modules=list(client.pages(path+'modules'))
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code in (403,404):return []
        raise
    for module in modules:
        if module.get('state')=='locked' or module.get('published') is False:continue
        for item in client.pages(path+f'modules/{int(module["id"])}/items?include[]=content_details'):
            if item.get('type')!='Page' or not unlocked(item) or (item.get('content_details') or {}).get('locked_for_user'):continue
            slug=item.get('page_url')
            if not slug:continue
            key='page:'+sha256(slug.encode()).hexdigest()[:40]
            result[key]={'id':key,'filename':item['title']+'.html','display_name':item['title'],
                'page_url':slug,'kind':'Page','open_url':f'{client.origin}/courses/{course.canvas_course_id}/pages/{quote(slug,safe="")}',
                'module_title':module.get('name'),'position':item.get('position',0)}
    return list(result.values())
