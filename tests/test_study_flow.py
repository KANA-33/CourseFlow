"""Full app flow with synthetic documents/provider; optional real pgvector database."""
import json
import os
from uuid import uuid4
from types import SimpleNamespace

import httpx
import pymupdf
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.coursework import development_user
from app.api.study_content import get_openai_client
from app.canvas.client import CanvasClient
from app.core.config import get_settings
from app.db.base import Base
from app.db.models import Course, User, Enrollment, DocumentChunk, StudyContent
from app.db.session import get_db
from app.main import app


@pytest.fixture(params=['sqlite','postgres'])
def flow(request,monkeypatch):
    postgres=request.param=='postgres'
    if postgres:
        url=os.getenv('COURSEFLOW_TEST_DATABASE_URL')
        if not url:pytest.skip('Disposable PostgreSQL test URL not configured')
        engine=create_engine(url)
    else:
        engine=create_engine('sqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
        Base.metadata.create_all(engine)
    connection=engine.connect();outer=connection.begin()
    db=Session(bind=connection,join_transaction_mode='create_savepoint',expire_on_commit=False)
    user=User(display_name='Synthetic student',canvas_base_url='https://canvas.example',canvas_user_id='7')
    course=Course(name='Synthetic course',canvas_base_url='https://canvas.example',canvas_course_id=uuid4().hex)
    other=Course(name='Other course',canvas_base_url='https://canvas.example',canvas_course_id=uuid4().hex)
    db.add_all([user,course,other]);db.flush();db.add(Enrollment(user_id=user.id,course_id=course.id));db.commit()
    monkeypatch.setenv('CANVAS_BASE_URL','https://canvas.example');monkeypatch.setenv('CANVAS_ACCESS_TOKEN','synthetic-token');get_settings.cache_clear()
    state={'visible':True,'bad_citation':False,'provider_calls':0}
    def canvas_response(request):
        if request.url.path.endswith('/profile'):return httpx.Response(200,json={'id':7})
        file={'id':99,'filename':'synthetic.pdf','display_name':'Lecture.pdf','url':'https://canvas.example/files/99/download'}
        if request.url.path.endswith('/files'):return httpx.Response(200,json=[file] if state['visible'] else [])
        if request.url.path.endswith('/files/99'):return httpx.Response(200,json=file)
        return httpx.Response(404)
    monkeypatch.setattr('app.api.course_content.CanvasClient',lambda origin,token:CanvasClient(origin,token,httpx.MockTransport(canvas_response)))
    with pymupdf.open() as document:
        document.new_page().insert_text((72,72),'MapReduce processes datasets. The map step transforms records. The reduce step aggregates results.')
        raw=document.tobytes()
    monkeypatch.setattr('app.api.study_sources.download_file',lambda *args:raw)
    if not postgres:
        def retrieve(session,**kwargs):
            return list(session.scalars(select(DocumentChunk).where(DocumentChunk.file_id.in_(kwargs['authorized_file_ids']))))
        monkeypatch.setattr('app.ai.review.retrieve_chunks',retrieve)
    def provider_response(request):
        state['provider_calls']+=1
        body=json.loads(request.content)
        if request.url.path.endswith('/embeddings'):
            return httpx.Response(200,json={'data':[{'index':i,'embedding':[1.0]+[0.0]*1535} for i,_ in enumerate(body['input'])]})
        assert body['store'] is False
        source=json.loads(body['input'])['sources'][0]['chunk_id']
        kind=body['text']['format']['name'].removeprefix('courseflow_')
        draft={'title':'MapReduce study','chunk_ids':[999999 if state['bad_citation'] else source]}
        draft.update({'review':{'summary':'Map transforms; reduce aggregates.'},'preview':{'overview':'Learn MapReduce.','learning_objectives':['Explain map.'],'preparation_questions':['What is reduction?']},'quiz':{'questions':[{'prompt':'Which step aggregates?','choices':['Map','Reduce','Shuffle','Load'],'correct_choice':1}]}}[kind])
        return httpx.Response(200,json={'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':json.dumps(draft)}]}]})
    provider=httpx.Client(base_url='https://api.openai.com',transport=httpx.MockTransport(provider_response))
    app.dependency_overrides[get_db]=lambda:db
    app.dependency_overrides[development_user]=lambda:user.id
    app.dependency_overrides[get_openai_client]=lambda:provider
    with TestClient(app) as client:
        yield SimpleNamespace(client=client,course=course.id,other=other.id,state=state,db=db)
    app.dependency_overrides.clear();get_settings.cache_clear();provider.close();db.close();outer.rollback();connection.close();engine.dispose()


def test_generate_all_types_save_read_score_and_revoke(flow):
    c=flow.client;base=f'/api/v1/courses/{flow.course}'
    source=c.get(base+'/study-sources').json()[0]['id']
    r=c.post(base+f'/study-sources/{source}/prepare');assert r.status_code==200,r.text
    assert r.json()['new_embeddings']>0
    assert c.post(base+f'/study-sources/{source}/prepare').json()['new_embeddings']==0
    for kind in ['preview','review','quiz']:
        r=c.post(base+'/study-content',json={'file_id':source,'topic':'MapReduce','content_type':kind})
        assert r.status_code==201,r.text
        body=r.json();assert body['citations'][0]['source_page']==1
        saved = c.get(base + f'/study-content/{body["id"]}')
        assert saved.status_code == 200
        if kind == 'review':
            assert body['topic'] == saved.json()['topic'] == 'MapReduce'
        if kind=='quiz':
            assert 'correct_choice' not in r.text
            assert c.post(base+f'/study-content/{body["id"]}/attempts',json={'answers':[]}).status_code==422
            score=c.post(base+f'/study-content/{body["id"]}/attempts',json={'answers':[1]})
            assert score.status_code==201,score.text
            assert score.json()['score']==1 and score.json()['feedback'][0]['correct']
    history = c.get(base + '/study-content').json()
    assert len(history) == 3
    review = next(item for item in history if item['content_type'] == 'review')
    assert review['topic'] == 'MapReduce'

    record = flow.db.get(StudyContent, review['id'])
    record.content_json = {key: value for key, value in record.content_json.items() if key != 'topic'}
    flow.db.commit()
    legacy = c.get(base + f'/study-content/{record.id}')
    assert legacy.status_code == 200
    assert legacy.json()['topic'] is None

    flow.state['visible']=False
    assert c.get(base+'/study-content').json()==[]
    assert c.get(base+f'/study-content/{body["id"]}').status_code==404


def test_other_course_and_unknown_file_rejected_before_provider(flow):
    c=flow.client
    assert c.get(f'/api/v1/courses/{flow.other}/study-sources').status_code==404
    r=c.post(f'/api/v1/courses/{flow.course}/study-content',json={'file_id':999,'topic':'Test','content_type':'review'})
    assert r.status_code==404 and flow.state['provider_calls']==0


def test_missing_key_does_not_silently_generate_samples(flow):
    c=flow.client;base=f'/api/v1/courses/{flow.course}'
    source=c.get(base+'/study-sources').json()[0]['id']
    app.dependency_overrides[get_openai_client]=lambda:None
    r=c.post(base+f'/study-sources/{source}/prepare')
    assert r.status_code==503 and 'OPENAI_API_KEY' in r.json()['detail']
    assert flow.state['provider_calls']==0


def test_unretrieved_citations_are_not_saved(flow):
    c=flow.client;base=f'/api/v1/courses/{flow.course}'
    source=c.get(base+'/study-sources').json()[0]['id']
    assert c.post(base+f'/study-sources/{source}/prepare').status_code==200
    flow.state['bad_citation']=True
    r=c.post(base+'/study-content',json={'file_id':source,'topic':'MapReduce','content_type':'review'})
    assert r.status_code==502
    assert c.get(base+'/study-content').json()==[]
