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


def test_class_page_readings_index_generate_and_revoke(flow,monkeypatch):
    c=flow.client;base=f'/api/v1/courses/{flow.course}'
    source={'id':'page:synthetic','filename':'Class 2 - Sept 4.html','display_name':'Class 2 - Sept 4',
        'page_url':'class-2','kind':'Page','open_url':'https://canvas.example/courses/1/pages/class-2'}
    def pages(*args):return [source] if flow.state['visible'] else []
    monkeypatch.setattr('app.api.study_sources.accessible_pages',pages)
    monkeypatch.setattr('app.api.access.accessible_pages',pages)
    content={'title':'Class 2','text':'Topic: MapReduce. Required reading: Distributed computing.',
        'links':[{'url':'https://reading.example/article','title':'Assigned article'}],'open_url':source['open_url']}
    monkeypatch.setattr('app.canvas.study_readings.lesson_content',lambda *args:content)
    monkeypatch.setattr('app.api.study_sources.lesson_content',lambda *args:content)
    monkeypatch.setattr('app.canvas.study_readings.public_document',lambda url:(b'<p>'+b'MapReduce processes distributed data. '*20+b'</p>','text/html'))
    selected=next(item for item in c.get(base+'/study-sources').json() if item['kind']=='Page')
    assert c.get(base+f'/study-sources/{selected["id"]}/content').json()['links']==content['links']
    prepared=c.post(base+f'/study-sources/{selected["id"]}/prepare')
    assert prepared.status_code==200,prepared.text
    assert prepared.json()['readings'][0]['status']=='read'
    assert not prepared.json()['warnings']
    for kind in ['preview','review','quiz']:
        response=c.post(base+'/study-content',json={'file_id':selected['id'],'topic':'MapReduce','content_type':kind})
        assert response.status_code==201,response.text
    flow.state['visible']=False
    assert c.get(base+f'/study-sources/{selected["id"]}/content').status_code==404
    assert c.post(base+f'/study-sources/{selected["id"]}/prepare').status_code==404


def test_structured_plans_scope_fingerprints_and_review_quiz_feedback(flow,monkeypatch):
    base=f'/api/v1/courses/{flow.course}';c=flow.client
    source=c.get(base+'/study-sources').json()[0]['id']
    count=flow.state['provider_calls']
    scope=c.get(base+f'/study-sources/{source}/scope')
    assert scope.status_code==200 and scope.json()['readable']
    assert flow.state['provider_calls']==count  # Material checking is local, without AI calls.
    assert c.post(base+f'/study-sources/{source}/prepare').status_code==200
    captured=[]
    def structured(client,topic,sources,**kwargs):
        captured.append(kwargs)
        ids=[sources[0]['chunk_id']]
        item={'title':'Map and reduce','text':'Map transforms records; reduce aggregates.','chunk_ids':ids}
        common={'title':'Structured study','chunk_ids':ids}
        if kwargs['content_type']=='preview':
            return {**common,'overview':'Prepare to study MapReduce.','learning_objectives':['Explain aggregation.'],
                'preparation_questions':['What changes between map and reduce?'],'key_concepts':[item],
                'reading_guide':[{**item,'priority':'required'}],'checklist':[item]}
        if kwargs['content_type']=='review':
            return {**common,'summary':'Review MapReduce.','core_concepts':[item],'comparisons':[item],
                'examples':[item],'misconceptions':[item],
                'self_checks':[{'question':'What does reduce do?','answer':'Aggregates results.','chunk_ids':ids}],
                'next_steps':[item]}
        assert kwargs['review_context'] and 'Review MapReduce.' in kwargs['review_context']
        return {**common,'questions':[{'prompt':'Which step aggregates?','choices':['Map','Reduce','Load','Save'],
            'correct_choice':1,'explanation':'Reduce aggregates the values.','topic':'Aggregation','chunk_ids':ids}]}
    monkeypatch.setattr('app.api.study_content.generate_review',structured)
    preview=c.post(base+'/study-content',json={'file_id':source,'topic':'MapReduce','content_type':'preview'})
    assert preview.status_code==201,preview.text
    assert preview.json()['plan']['key_concepts'][0]['title']=='Map and reduce'
    assert preview.json()['plan']['source_fingerprints'][str(source)]==scope.json()['fingerprint']
    review=c.post(base+'/study-content',json={'file_id':source,'topic':'MapReduce','content_type':'review'})
    assert review.status_code==201 and review.json()['plan']['self_checks']
    quiz=c.post(base+'/study-content',json={'file_id':source,'topic':'MapReduce','content_type':'quiz','review_id':review.json()['id']})
    assert quiz.status_code==201,quiz.text
    assert set(quiz.json()['questions'][0])=={'prompt','choices'}  # No answer leakage.
    feedback=c.post(base+f'/study-content/{quiz.json()["id"]}/attempts',json={'answers':[0]}).json()['feedback'][0]
    assert not feedback['correct'] and feedback['explanation']=='Reduce aggregates the values.'
    assert 'Aggregation' in feedback['next_step'] and feedback['citations']


def test_nested_section_citations_are_validated(flow,monkeypatch):
    c=flow.client;base=f'/api/v1/courses/{flow.course}'
    source=c.get(base+'/study-sources').json()[0]['id'];c.post(base+f'/study-sources/{source}/prepare')
    def invalid(client,topic,sources,**kwargs):
        return {'title':'Invalid nested citation','chunk_ids':[sources[0]['chunk_id']],
            'summary':'Review','core_concepts':[{'title':'Concept','text':'Explanation','chunk_ids':[99999999]}]}
    monkeypatch.setattr('app.api.study_content.generate_review',invalid)
    assert c.post(base+'/study-content',json={'file_id':source,'topic':'MapReduce','content_type':'review'}).status_code==502
    assert c.get(base+'/study-content').json()==[]


def test_multi_source_review_access_cannot_survive_a_revoked_source(flow,monkeypatch):
    from app.db.models import CourseFile
    from app.api.access import get_authorized_file_ids
    c=flow.client;base=f'/api/v1/courses/{flow.course}'
    source=c.get(base+'/study-sources').json()[0]['id'];c.post(base+f'/study-sources/{source}/prepare')
    second=CourseFile(course_id=flow.course,canvas_file_id='synthetic-extra',filename='Lecture 2.txt',parse_status='ready')
    flow.db.add(second);flow.db.flush()
    flow.db.add(DocumentChunk(file_id=second.id,chunk_index=0,chunk_text='Reduce aggregates values.',source_page=1,embedding=[1.0]+[0.0]*1535));flow.db.commit()
    allowed={source,second.id}
    app.dependency_overrides[get_authorized_file_ids]=lambda:frozenset(allowed)
    result=c.post(base+'/study-content',json={'file_id':source,'additional_file_ids':[second.id],'topic':'MapReduce','content_type':'review'})
    assert result.status_code==201,result.text
    assert result.json()['plan']['source_file_ids']==[source,second.id]
    allowed.remove(second.id)
    assert c.get(base+f'/study-content/{result.json()["id"]}').status_code==404
    assert c.get(base+'/study-content').json()==[]


def test_video_recommendations_are_cached_and_require_content_access(flow,monkeypatch):
    c=flow.client;base=f'/api/v1/courses/{flow.course}'
    source=c.get(base+'/study-sources').json()[0]['id'];c.post(base+f'/study-sources/{source}/prepare')
    content=c.post(base+'/study-content',json={'file_id':source,'topic':'MapReduce','content_type':'preview'}).json()
    calls=[]
    def recommend(client,topics):
        calls.append(topics)
        return [{'url':'https://www.youtube.com/watch?v=abcdefghijk','title':'MapReduce lesson','channel':'University','reason':'Explains map and reduce.'}]
    monkeypatch.setattr('app.ai.video_recommendations.recommend_videos',recommend)
    path=base+f'/study-content/{content["id"]}/videos'
    assert c.post(path).status_code==200
    assert len(c.post(path).json()['items'])==1 and len(calls)==1
    saved=c.get(base+f'/study-content/{content["id"]}').json()
    assert saved['plan']['video_recommendations']['items'][0]['title']=='MapReduce lesson'
    flow.state['visible']=False
    assert c.post(path).status_code==404
