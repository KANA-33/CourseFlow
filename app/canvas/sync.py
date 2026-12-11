"""Fetch a complete snapshot, then atomically reconcile visible Canvas records."""
from datetime import datetime, timezone
import httpx
from sqlalchemy import select

from app.db.models import CanvasSyncState, Enrollment, Module, StudyTask, User
from app.db.repository import upsert_assignment, upsert_course, upsert_file
from app.schemas.canvas import CanvasAssignment, CanvasCourse, CanvasFile
from app.canvas.study_sources import module_files


class IdentityMismatch(ValueError):
    pass


class SupersededSync(ValueError):
    pass


def synchronize(db,client,*,skip_unavailable_files=False,allow_permission_changes=False,
                expected_identity=None,run_id=None,progress=None):
    report=progress or (lambda *args:None)
    identity=client.get('users/self/profile')
    if expected_identity is not None and str(identity['id'])!=expected_identity:
        raise IdentityMismatch('Token identity differs from the configured student')
    courses=list(client.pages('courses?enrollment_type=student&enrollment_state=active&include[]=term'))
    snapshot=[];skipped_files=0;warnings=[]
    for index,course in enumerate(courses):
        if 'name' not in course:
            warnings.append('A restricted course was omitted from the current view.')
            continue
        resources={};available={};file_notice=None
        label=course.get('course_code') or course['name']
        for number,kind in enumerate(('assignments','modules','files')):
            report(min(89,int((index+number/3)/max(1,len(courses))*90)),f'Reading course {index+1} of {len(courses)}: {kind}')
            try:
                resources[kind]=list(client.pages(client.course_path(course['id'],kind)))
                available[kind]=True
            except httpx.HTTPStatusError as exc:
                permitted=(kind=='files' and skip_unavailable_files and exc.response.status_code==403)
                permitted=permitted or (allow_permission_changes and exc.response.status_code in (403,404))
                if not permitted:raise
                resources[kind]=[];available[kind]=False
                if kind=='files':
                    skipped_files+=1
                    if exc.response.status_code==403 and available.get('modules'):
                        denied_codes=[]
                        resources[kind]=module_files(client,course['id'],resources['modules'],on_unavailable=denied_codes.append)
                        available[kind]=True
                        file_notice=(f'{label}: Canvas restricts the full Files list. Available materials are read through Modules and class pages.')
                        if denied_codes:
                            warnings.append(f'{label}: Some module materials could not be read (HTTP {", ".join(map(str,sorted(set(denied_codes))))}). Open them in Canvas or ask your instructor to check access.')
                        continue
                warnings.append(f'{label}: {kind} access unavailable (HTTP {exc.response.status_code}). Open Canvas or ask your instructor to check access.')
        snapshot.append((course,resources,available,file_notice))
    report(92,'Applying complete snapshot')
    with db.begin():
        user=db.scalar(select(User).where(User.canvas_base_url==client.origin,User.canvas_user_id==str(identity['id'])))
        if user is None:
            if expected_identity is not None:raise IdentityMismatch('Local Canvas account missing')
            user=User(canvas_base_url=client.origin,canvas_user_id=str(identity['id']),display_name=identity['name']);db.add(user)
        user.display_name=identity['name'];user.email=identity.get('primary_email');db.flush()
        state=None
        if run_id is not None:
            state=db.scalar(select(CanvasSyncState).where(CanvasSyncState.user_id==user.id).with_for_update())
            if state is None or state.run_id!=run_id:raise SupersededSync('Sync lease replaced')
        visible={};counts={'courses':len(snapshot),'assignments':0,'modules':0,'files':0}
        for raw,resources,available,file_notice in snapshot:
            course=upsert_course(db,CanvasCourse(canvas_base_url=client.origin,canvas_course_id=str(raw['id']),name=raw['name'],
                course_code=raw.get('course_code'),term_name=(raw.get('term') or {}).get('name')))
            if db.get(Enrollment,(user.id,course.id)) is None:db.add(Enrollment(user_id=user.id,course_id=course.id,role='student'))
            entry={kind:[] for kind in ('assignments','modules','files')}
            entry.update({kind+'_available':value for kind,value in available.items()})
            if file_notice:entry['file_access_notice']=file_notice
            for item in resources['assignments']:
                if item.get('workflow_state')=='deleted' or item.get('published') is False:continue
                row=upsert_assignment(db,course.id,CanvasAssignment(canvas_assignment_id=str(item['id']),title=item['name'],
                    due_at=item.get('due_at'),points_possible=item.get('points_possible'),html_url=item.get('html_url')))
                for task in db.scalars(select(StudyTask).where(StudyTask.user_id==user.id,StudyTask.assignment_id==row.id)):
                    task.title=row.title;task.due_at=row.due_at
                entry['assignments'].append(row.id)
            for item in resources['files']:
                if item.get('locked_for_user') or item.get('hidden_for_user'):continue
                row=upsert_file(db,course.id,CanvasFile(canvas_file_id=str(item['id']),filename=item['filename'],mime_type=item.get('content-type')))
                entry['files'].append(row.id)
            for item in resources['modules']:
                if item.get('published') is False:continue
                row=db.scalar(select(Module).where(Module.course_id==course.id,Module.canvas_module_id==str(item['id'])))
                if row is None:row=Module(course_id=course.id,canvas_module_id=str(item['id']),name=item['name']);db.add(row)
                row.name=item['name'];row.position=item.get('position');db.flush();entry['modules'].append(row.id)
            visible[str(course.id)]=entry
            for kind in ('assignments','modules','files'):counts[kind]+=len(entry[kind])
        if state is not None:
            state.snapshot=visible;state.counts=counts;state.warnings=warnings
            state.status='succeeded_with_warnings' if warnings else 'succeeded';state.progress=100;state.message='Sync complete'
            state.last_success_at=datetime.now(timezone.utc);state.finished_at=state.last_success_at;state.heartbeat_at=state.last_success_at
        user_id=user.id
    return {'user_id':user_id,'courses':len(snapshot),'unavailable_file_lists':skipped_files,
            'warnings':warnings,'snapshot':visible,'counts':counts}
