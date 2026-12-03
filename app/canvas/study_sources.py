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
    ids=set()
    for module in client.pages(path+'modules'):
        if module.get('state')=='locked' or module.get('published') is False:continue
        for item in client.pages(path+f'modules/{int(module["id"])}/items?include[]=content_details'):
            if item.get('type')=='File' and unlocked(item) and not (item.get('content_details') or {}).get('locked_for_user'):
                ids.add(int(item['content_id']))
    files=[]
    for file_id in sorted(ids):
        try:file=client.get(path+f'files/{file_id}')
        except httpx.HTTPStatusError as error:
            if error.response.status_code in (403,404):continue
            raise
        if unlocked(file) and supported(file):files.append(file)
    return files
