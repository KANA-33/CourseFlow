from types import SimpleNamespace

import httpx
import pymupdf
import pytest
from fastapi import HTTPException

from app.api.course_content import module_path, require_unlocked
from app.canvas.client import CanvasClient
from app.canvas.content import pdf_preview, readable_html


def test_html_extracts_readable_text_and_safe_links():
    result = readable_html('<p>Hello<script>secret()</script><style>bad</style></p>'
                           '<a href="/courses/1">Course</a><a href="javascript:alert(1)">Unsafe</a>',
                           'https://canvas.example')
    assert 'secret' not in result['text'] and 'bad' not in result['text']
    assert result['links'] == [{'title': 'Course', 'url': 'https://canvas.example/courses/1'}]


@pytest.mark.parametrize('flags', [{'locked_for_user': True}, {'hidden_for_user': True}, {'published': False}])
def test_locked_items_cannot_be_read(flags):
    with pytest.raises(HTTPException) as error:
        require_unlocked(flags)
    assert error.value.status_code == 403


def test_module_from_another_course_is_rejected(monkeypatch):
    monkeypatch.setattr('app.api.course_content.resource_ids', lambda *args: None)
    db = SimpleNamespace(get=lambda *args: SimpleNamespace(id=3, course_id=99))
    with pytest.raises(HTTPException) as error:
        module_path(db, 1, SimpleNamespace(id=2), 3)
    assert error.value.status_code == 404


def test_pdf_redirect_never_forwards_canvas_bearer(monkeypatch):
    with pymupdf.open() as doc:
        doc.new_page()
        pdf = doc.tobytes()
    real_client = httpx.Client
    calls = []
    def handle(request):
        calls.append(request)
        if request.url.host == 'canvas.example':
            return httpx.Response(302, headers={'location': 'https://cdn.inst-fs-iad-prod.inscloudgate.net/test.pdf'})
        return httpx.Response(200, content=pdf)
    with CanvasClient('https://canvas.example', 'synthetic') as canvas:
        monkeypatch.setattr('app.canvas.content.httpx.Client', lambda **kwargs: real_client(**kwargs, transport=httpx.MockTransport(handle)))
        result = pdf_preview(canvas, {'url': 'https://canvas.example/files/1/download'})
    assert result['page_count'] == 1
    assert result['preview_image'].startswith('data:image/png;base64,')
    assert calls[0].headers['Authorization'] == 'Bearer synthetic'
    assert 'Authorization' not in calls[1].headers


def test_pdf_rejects_external_initial_url():
    with CanvasClient('https://canvas.example', 'synthetic') as canvas:
        with pytest.raises(ValueError, match='initial download origin'):
            pdf_preview(canvas, {'url': 'https://untrusted.example/file.pdf'})


def test_pdf_rejects_oversized_file_before_download():
    with CanvasClient('https://canvas.example', 'synthetic') as canvas:
        with pytest.raises(ValueError, match='size limit'):
            pdf_preview(canvas, {'url': 'https://canvas.example/file.pdf', 'size': 26*1024*1024})
