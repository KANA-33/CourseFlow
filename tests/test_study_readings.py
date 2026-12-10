import pytest
from app.canvas.study_readings import lesson_content,reading_pages
from types import SimpleNamespace


def test_plain_http_urls_are_normalized_and_canvas_tokens_are_not_returned():
    class Client:
        origin='https://canvas.example'
        def course_path(self,id,path):return f'courses/{id}/{path}'
        def get(self,path):return {'title':'Class 2','body':'<p>Required: http://example.edu/article</p><a href="/courses/12/files/3?verifier=secret">Lecture.pdf</a>'}
    result=lesson_content(Client(),SimpleNamespace(canvas_course_id='12'),{'page_url':'class-2','display_name':'Class 2','open_url':'https://canvas.example/page'})
    assert any(link['url']=='https://example.edu/article' for link in result['links'])
    assert all('verifier' not in link['url'] for link in result['links'])


def test_failed_reading_preserves_class_text_and_reports_warning(monkeypatch):
    content={'title':'Class 2','text':'Required reading','open_url':'https://canvas.example/page',
        'links':[{'url':'https://example.edu/locked','title':'Reading'}]}
    monkeypatch.setattr('app.canvas.study_readings.lesson_content',lambda *args:content)
    monkeypatch.setattr('app.canvas.study_readings.public_document',lambda url:(b'<h1>Access denied</h1>','text/html'))
    pages,warnings,readings=reading_pages(SimpleNamespace(origin='https://canvas.example'),SimpleNamespace(canvas_course_id='12'),{})
    assert len(pages)==1 and 'Required reading' in pages[0].text
    assert warnings and readings[0]['status']=='unavailable'


def test_reading_priority_distinguishes_required_optional_and_slides():
    class Client:
        origin='https://canvas.example'
        def course_path(self,id,path):return f'courses/{id}/{path}'
        def get(self,path):return {'title':'Class 2','body':'<h2>Required Content:</h2><a href="https://example.edu/required">Required paper</a><h2>Optional</h2><a href="https://example.edu/optional">Extra paper</a><h2>During Class:</h2><a href="/courses/12/files/3">Slides.pdf</a>'}
    result=lesson_content(Client(),SimpleNamespace(canvas_course_id='12'),{'page_url':'class-2','display_name':'Class 2','open_url':'https://canvas.example/page'})
    assert [link['priority'] for link in result['links']]==['required','optional','supplementary']
