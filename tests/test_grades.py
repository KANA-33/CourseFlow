import httpx
from app.canvas.client import CanvasClient
from app.canvas.grades import read_grades


def test_grades_use_canvas_total_and_hide_unposted_other_user_and_excused_scores():
    def handle(request):
        path=request.url.path
        if path.endswith('/enrollments'):
            return httpx.Response(200,json=[{'user_id':7,'type':'StudentEnrollment','grades':{'current_score':91.23,'current_grade':'A-','unposted_current_score':99}}])
        if path.endswith('/assignment_groups'):
            return httpx.Response(200,json=[{'id':1,'name':'Work','group_weight':100,'rules':{'drop_lowest':1}}])
        if path.endswith('/assignments'):
            assert 'include%5B%5D=submission' in str(request.url)
            rows=[]
            for id,overrides in enumerate([{}, {'posted_at':None}, {'excused':True}, {'user_id':8}],1):
                rows.append({'id':id,'assignment_group_id':1,'points_possible':10,'submission':{
                    'user_id':7,'score':0,'grade':'0','posted_at':'2026-12-01','workflow_state':'graded',**overrides}})
            return httpx.Response(200,json=rows)
        return httpx.Response(200,json={'apply_assignment_group_weights':True})
    with CanvasClient('https://canvas.example','synthetic',httpx.MockTransport(handle)) as client:
        result=read_grades(client,'42','7',{'1':11})
    assert result['current_score']==91.23
    assert [a['score'] for a in result['assignments']]==[0,None,None,None]
    assert result['assignments'][0]['assignment_id']==11
    assert result['assignments'][2]['status']=='excused'
    assert 'unposted_current_score' not in str(result)


def test_hidden_total_stays_unavailable():
    def handle(request):
        if request.url.path.endswith('/enrollments'):
            return httpx.Response(200,json=[{'user_id':7,'type':'StudentEnrollment','grades':{'current_score':100,'current_grade':'A'}}])
        if request.url.path.endswith(('/assignments','/assignment_groups')):return httpx.Response(200,json=[])
        return httpx.Response(200,json={'hide_final_grades':True})
    with CanvasClient('https://canvas.example','synthetic',httpx.MockTransport(handle)) as client:
        result=read_grades(client,'42','7',{})
    assert result['hidden'] and result['current_score'] is None and result['current_grade'] is None
