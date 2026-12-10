from app.canvas.syllabus_reader import read_syllabus


def test_home_syllabus_page_is_read_before_home_weekly_information():
    class Client:
        origin='https://canvas.example.edu'
        def course_path(self,id,path):return f'courses/{id}/{path}'
        def get(self,path):
            if path=='courses/12/front_page':
                return {'body':'<p>Prof. Daniel Lin</p><a title="Syllabus" href="/courses/12/pages/syllabus">Syllabus</a><p>TA Office Hour</p><p>Monday 2pm</p>'}
            assert path=='courses/12/pages/syllabus'
            return {'body':'<p>Prof. Daniel Lin</p><p>dlin@example.edu</p><p>Tuesdays &amp; Fridays 12:55 - 2:10 PM</p><p>Office Hours: Wednesday 5:30–6:45 PM</p>'}
    result=read_syllabus(Client(),12,{'syllabus_body':''},'Microeconomics')
    assert result['summary']['professor']=='Prof. Daniel Lin'
    assert result['summary']['email']=='dlin@example.edu'
    assert result['summary']['class_time']=='Tuesdays & Fridays 12:55 - 2:10 PM'
    assert result['summary']['office_hours']=='Wednesday 5:30–6:45 PM'
    assert len(result['sources'])==2


def test_locked_home_is_not_used():
    class Client:
        origin='https://canvas.example.edu'
        def course_path(self,id,path):return f'courses/{id}/{path}'
        def get(self,path):return {'locked_for_user':True,'body':'<p>Prof. Private Example</p>'}
    result=read_syllabus(Client(),12,{},'Math')
    assert result['summary']['professor'] is None
    assert not result['sources']
