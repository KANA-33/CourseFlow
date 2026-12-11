from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
import os

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.canvas.jobs import SyncBusy, claim_sync, read_status, run_sync
from app.canvas.visibility import resource_available, resource_ids, visible_courses
from app.db.base import Base
from app.db.models import Assignment, CanvasSyncState, Course, CourseFile, StudyTask, User


@pytest.fixture(params=['sqlite','postgres'])
def factory(request):
    if request.param=='postgres':
        url=os.getenv('COURSEFLOW_TEST_DATABASE_URL')
        if not url:pytest.skip('PostgreSQL test URL is not configured')
        engine=create_engine(url)
        with engine.connect() as connection:
            with connection.begin() as outer:
                factory=sessionmaker(bind=connection,join_transaction_mode='create_savepoint',expire_on_commit=False)
                with factory.begin() as db:db.add(User(id=1,canvas_base_url='https://canvas.example',canvas_user_id='7',display_name='Synthetic'))
                yield factory
                outer.rollback()
        engine.dispose()
        return
    engine=create_engine('sqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
    @event.listens_for(engine,'connect')
    def fk(connection,_):connection.execute('PRAGMA foreign_keys=ON')
    Base.metadata.create_all(engine)
    factory=sessionmaker(engine,expire_on_commit=False)
    with factory.begin() as db:db.add(User(id=1,canvas_base_url='https://canvas.example',canvas_user_id='7',display_name='Synthetic'))
    yield factory
    engine.dispose()


@pytest.fixture
def source():
    state={'assignments':[{'id':99,'name':'Original','due_at':'2026-12-04T17:00:00Z'}],
           'courses':[{'id':42,'name':'Synthetic course'}],'profile_id':7,'denied':None,'fail':None}
    def handle(request):
        path=request.url.path
        if path.endswith('/profile'):
            if state['fail']=='auth':return httpx.Response(401)
            return httpx.Response(200,json={'id':state['profile_id'],'name':'Synthetic'})
        if state['fail']=='network':raise httpx.ConnectError('SENSITIVE must not be reported',request=request)
        if path=='/api/v1/courses':return httpx.Response(200,json=state['courses'])
        kind=path.rsplit('/',1)[-1]
        if kind==state['denied']:return httpx.Response(403)
        if kind=='assignments':return httpx.Response(200,json=state['assignments'])
        if kind=='modules':return httpx.Response(200,json=[{'id':3,'name':'Module'}])
        return httpx.Response(200,json=[])
    return state,httpx.MockTransport(handle)


def execute(factory,source):
    settings=SimpleNamespace(canvas_base_url='https://canvas.example',canvas_access_token=SecretStr('test-secret'))
    return run_sync(factory,1,claim_sync(factory,1),settings,transport=source[1])


def test_success_and_duplicate_start_are_durable(factory,source):
    first=claim_sync(factory,1)
    with pytest.raises(SyncBusy):claim_sync(factory,1)
    assert read_status(factory,1)['status']=='running'
    settings=SimpleNamespace(canvas_base_url='https://canvas.example',canvas_access_token=SecretStr('test-secret'))
    result=run_sync(factory,1,first,settings,transport=source[1])
    assert result['status']=='succeeded'
    assert result['progress']==100 and result['last_success_at']
    assert read_status(factory,1)['run_id']==first
    assert result['counts']=={'courses':1,'assignments':1,'modules':1,'files':0}


def test_reschedule_and_removal_preserve_history_and_completion(factory,source):
    execute(factory,source)
    with factory.begin() as db:
        item=db.scalar(select(Assignment))
        db.add(StudyTask(user_id=1,course_id=item.course_id,assignment_id=item.id,title=item.title,due_at=item.due_at,status='done'))
    source[0]['assignments']=[{'id':99,'name':'Rescheduled','due_at':'2026-12-09T17:00:00Z'}]
    execute(factory,source)
    with factory() as db:
        task=db.scalar(select(StudyTask))
        assert task.title=='Rescheduled' and task.due_at.day==9 and task.status=='done'
    source[0]['assignments']=[]
    execute(factory,source)
    with factory() as db:
        item=db.scalar(select(Assignment))
        assert item is not None and db.scalar(select(StudyTask)) is not None
        assert resource_ids(db,1,item.course_id,'assignments')==[]
    source[0]['courses']=[]
    execute(factory,source)
    with factory() as db:
        assert visible_courses(db,1)==[]
        assert db.scalar(select(Course)) is not None
        assert db.scalar(select(StudyTask)) is not None


def test_network_failure_retains_last_success_without_sensitive_errors(factory,source):
    previous=execute(factory,source)
    source[0]['fail']='network'
    failed=execute(factory,source)
    assert failed['status']=='failed' and failed['last_success_at']==previous['last_success_at']
    assert 'SENSITIVE' not in str(failed) and 'test-secret' not in str(failed)
    with factory() as db:assert visible_courses(db,1)


def test_late_validation_error_rolls_back_all_resource_updates(factory,source):
    execute(factory,source)
    source[0]['assignments']=[{'id':99,'name':'Should roll back'},{'id':100}]
    assert execute(factory,source)['status']=='failed'
    with factory() as db:
        assert db.scalar(select(Assignment)).title=='Original'


def test_resource_permission_revocation_hides_old_data(factory,source):
    execute(factory,source)
    source[0]['denied']='assignments'
    result=execute(factory,source)
    assert result['status']=='succeeded_with_warnings' and result['warnings']
    with factory() as db:
        course=db.scalar(select(Course))
        assert not resource_available(db,1,course.id,'assignments')
        assert resource_ids(db,1,course.id,'assignments')==[]
        assert db.scalar(select(Assignment)) is not None


def test_files_restriction_uses_modules_without_granting_locked_or_revoked_files(factory,source):
    source[0]['denied']='files'
    source[0]['courses'][0]['course_code']='SOCY-215'
    state={'linked':True,'file_status':200}
    requested=[]
    original=source[1]
    def handle(request):
        path=request.url.path;requested.append(path)
        if path.endswith('/modules'):
            return httpx.Response(200,json=[{'id':3,'name':'Open module'},{'id':4,'name':'Locked module','state':'locked'}])
        if path.endswith('/modules/3/items'):
            return httpx.Response(200,json=([
                {'type':'File','content_id':99},{'type':'File','content_id':99},
                {'type':'File','content_id':100,'content_details':{'locked_for_user':True}},
                {'type':'File','content_id':101,'hidden_for_user':True}] if state['linked'] else []))
        if path.endswith('/files/99'):
            return httpx.Response(state['file_status'],json={'id':99,'filename':'Lecture.pdf'})
        return original.handle_request(request)
    fallback=(source[0],httpx.MockTransport(handle))
    result=execute(factory,fallback)
    assert result['status']=='succeeded' and not result['warnings']
    assert result['counts']['files']==1
    assert 'SOCY-215' in result['notices'][0]['message']
    assert not any(path.endswith(('/files/100','/files/101','/modules/4/items')) for path in requested)
    with factory() as db:
        file=db.scalar(select(CourseFile));file_id=file.id;course_id=file.course_id
        assert resource_ids(db,1,course_id,'files')==[file_id]
    state['file_status']=403
    result=execute(factory,fallback)
    assert result['status']=='succeeded_with_warnings'
    assert 'SOCY-215' in result['warnings'][0] and 'module materials' in result['warnings'][0]
    with factory() as db:
        assert db.get(CourseFile,file_id) is not None
        assert resource_ids(db,1,course_id,'files')==[]
    state.update(linked=False,file_status=200)
    result=execute(factory,fallback)
    assert result['status']=='succeeded' and result['counts']['files']==0
    with factory() as db:
        assert db.get(CourseFile,file_id) is not None
        assert resource_ids(db,1,course_id,'files')==[]


@pytest.mark.parametrize('failure',['auth','identity'])
def test_invalid_identity_or_token_fails_closed(factory,source,failure):
    execute(factory,source)
    if failure=='auth':source[0]['fail']='auth'
    else:source[0]['profile_id']=999
    assert execute(factory,source)['status']=='failed'
    with factory() as db:assert visible_courses(db,1)==[]


def test_interrupted_status_can_be_retried(factory,source):
    old=claim_sync(factory,1)
    with factory.begin() as db:
        db.get(CanvasSyncState,1).heartbeat_at=datetime.now(timezone.utc)-timedelta(minutes=16)
    assert read_status(factory,1)['status']=='failed'
    assert claim_sync(factory,1)!=old


def test_read_endpoints_enforce_deleted_resource_snapshot(factory,source):
    from app.main import app
    from app.api.coursework import development_user
    from app.db.session import get_db
    execute(factory,source)
    source[0]['assignments']=[];execute(factory,source)
    with factory() as db:course_id=db.scalar(select(Course.id))
    def session():
        with factory() as db:yield db
    app.dependency_overrides[get_db]=session
    app.dependency_overrides[development_user]=lambda:1
    try:
        with TestClient(app) as client:
            assert client.get(f'/api/v1/courses/{course_id}/assignments').json()==[]
            source[0]['courses']=[];execute(factory,source)
            assert client.get('/api/v1/courses').json()==[]
            assert client.get(f'/api/v1/courses/{course_id}/modules').status_code==404
    finally:app.dependency_overrides.clear()
