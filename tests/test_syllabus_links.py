import pymupdf
from app.canvas.syllabus_links import linked_syllabus, document_html
from app.canvas.syllabus import syllabus_summary


def test_pdf_text_extraction():
    with pymupdf.open() as pdf:
        pdf.new_page().insert_text((30,40),'Instructor: Dr. Lee\nEmail: lee@example.edu\nOffice hours: By appointment')
        data=pdf.tobytes()
    summary=syllabus_summary(document_html(data,'application/pdf'),'https://canvas.example.edu','Math')
    assert summary['professor']=='Dr. Lee'
    assert summary['email']=='lee@example.edu'


def test_course_linked_file_hidden_from_listing_is_still_readable(monkeypatch):
    class Client:
        origin='https://canvas.example.edu'
        def course_path(self,id,path): return f'courses/{id}/{path}'
        def get(self,path):
            assert path=='courses/12/files/34'
            return {'hidden_for_user':True,'locked_for_user':False,'content-type':'text/plain'}
    monkeypatch.setattr('app.canvas.syllabus_links.download_file',lambda c,f:b'Instructor: Dr. Lee')
    docs,warnings=linked_syllabus(Client(),12,'<a title="Syllabus" href="/courses/12/files/34">Download</a>')
    assert len(docs)==1
    assert not warnings


def test_unrelated_links_and_locked_documents_are_not_downloaded(monkeypatch):
    class Client:
        origin='https://canvas.example.edu'
        def course_path(self,id,path):return f'courses/{id}/{path}'
        def get(self,path):return {'locked_for_user':True}
    monkeypatch.setattr('app.canvas.syllabus_links.download_file',lambda *args: (_ for _ in ()).throw(AssertionError()))
    docs,warnings=linked_syllabus(Client(),12,'<a title="Syllabus" href="/courses/12/files/34">PDF</a><a href="https://example.com/support">Support</a>')
    assert len(docs)==1 and docs[0]['body']==''
    assert warnings


def test_pdf_toc_and_contact_columns():
    body='<pre>Instructor: Dr. Lee ...........2\nInstructor: Dr. Lee Contact Information:\nEmail: lee@example.edu\nFall 2026 | Tue/Fri 11:20am-12:35pm | Building 401\nStudent Drop-In Hours:\nSchedule by appointment.</pre>'
    result=syllabus_summary(body,'https://canvas.example.edu','Math')
    assert result['professor']=='Dr. Lee'
    assert result['office_hours']=='Schedule by appointment.'
    assert result['class_time']=='Tue/Fri 11:20am-12:35pm'


def test_external_url_with_preceding_syllabus_label(monkeypatch):
    class Client:
        origin='https://canvas.example.edu'
    calls=[]
    def read(url):
        calls.append(url)
        return b'<p>Instructor:</p><p>Roberto Corizzo</p><p>[rcorizzo@example.edu]</p>','text/html'
    monkeypatch.setattr('app.canvas.syllabus_links.public_document',read)
    docs,warnings=linked_syllabus(Client(),12,
        '<ul><li><strong>Syllabus:</strong></li></ul><p><a href="https://example.edu/fall26/">https://example.edu/fall26/</a></p>'
        '<p><a href="https://example.edu/appointments">Book a slot</a></p>')
    assert calls==['https://example.edu/fall26/']
    assert len(docs)==1 and not warnings
    summary=syllabus_summary(docs[0]['body'],Client.origin,'Cloud Computing')
    assert summary['professor']=='Roberto Corizzo'
    assert summary['email']=='rcorizzo@example.edu'


def test_syllabus_anchor_text_without_title(monkeypatch):
    class Client:origin='https://canvas.example.edu'
    monkeypatch.setattr('app.canvas.syllabus_links.public_document',lambda url:(b'<p>Instructor: Dr. Lee</p>','text/html'))
    docs,warnings=linked_syllabus(Client(),12,'<a href="https://example.edu/course/">Course Syllabus</a>')
    assert len(docs)==1 and not warnings


def test_syllabus_context_does_not_leak_to_next_link(monkeypatch):
    class Client:origin='https://canvas.example.edu'
    calls=[]
    def read(url):
        calls.append(url);return b'<p>Instructor: Dr. Lee</p>','text/html'
    monkeypatch.setattr('app.canvas.syllabus_links.public_document',read)
    linked_syllabus(Client(),12,'<a href="https://example.edu/course">Syllabus</a><br><a href="https://example.edu/form">Extra Credit</a>')
    assert calls==['https://example.edu/course']
