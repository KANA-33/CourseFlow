"""Combine syllabus, course home and their explicitly linked resources."""
import httpx
from app.canvas.syllabus import syllabus_summary
from app.canvas.syllabus_links import linked_syllabus


def read_syllabus(client,course_id,raw,name):
    summary=syllabus_summary(raw.get('syllabus_body'),client.origin,name)
    documents,warnings=linked_syllabus(client,course_id,raw.get('syllabus_body'))
    home=None
    if any(not summary[key] for key in ('professor','email','class_time','office_hours')):
        try:
            page=client.get(client.course_path(course_id,'front_page'))
            if not page.get('locked_for_user') and page.get('published') is not False and page.get('body'):
                home={'title':'Course Home','url':f'{client.origin}/courses/{course_id}/pages/front_page','body':page['body']}
                linked,issues=linked_syllabus(client,course_id,page['body'])
                documents.extend(linked);warnings.extend(issues)
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code not in (403,404):warnings.append('Course Home could not be read.')
        except (httpx.RequestError,ValueError,KeyError):
            warnings.append('Course Home could not be read.')
    # Explicit syllabus pages/files take priority over weekly Home announcements.
    if home:documents.append(home)
    documents=list({d['url']:d for d in documents}.values())
    for document in documents:
        extracted=syllabus_summary(document['body'],client.origin,name)
        for key in summary:
            if not summary[key] and extracted[key]:summary[key]=extracted[key]
    return {'title':'Syllabus','summary':summary,'warnings':list(dict.fromkeys(warnings)),
            'sources':[{'title':d['title'],'url':d['url']} for d in documents],
            'open_url':f'{client.origin}/courses/{course_id}/assignments/syllabus'}
