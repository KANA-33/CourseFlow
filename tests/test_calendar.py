from datetime import datetime, timezone
from types import SimpleNamespace
from urllib.parse import parse_qs
import httpx

from app.api.calendar import read_calendar
from app.canvas.client import CanvasClient


def test_calendar_uses_explicit_contexts_and_excludes_undated_hidden_and_other_courses():
    calls=[]
    def handle(request):
        params=parse_qs(request.url.query.decode())
        calls.append(params)
        assert params['context_codes[]']==['course_42']
        assert params['undated']==['false']
        if params['type']==['assignment']:
            item={'id':'assignment_99','context_code':'course_42','title':'Due assignment','start_at':'2026-12-03T17:00:00Z'}
            return httpx.Response(200,json=[item,item,{**item,'id':'no-date','start_at':None},
                {**item,'id':'hidden','hidden':True},{**item,'id':'other','context_code':'course_88'}])
        return httpx.Response(200,json=[{'id':8,'context_code':'section_3','effective_context_code':'course_42',
            'title':'Meeting','start_at':'2026-12-03T18:00:00Z','end_at':'2026-12-03T19:00:00Z'}])
    with CanvasClient('https://canvas.example','synthetic',httpx.MockTransport(handle)) as client:
        rows=read_calendar(client,[SimpleNamespace(id=1,canvas_course_id='42')],{(1,'99'):7},
            datetime(2026,12,1,tzinfo=timezone.utc),datetime(2026,12,7,tzinfo=timezone.utc))
    assert len(rows)==2
    assert rows[0].assignment_id==7
    assert rows[1].item_type=='event'
    assert len(calls)==2
