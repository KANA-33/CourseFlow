"""Bounded reads of syllabus-linked Canvas files/pages and public HTTPS documents."""
import ipaddress
import re
import socket
from html import escape
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, quote

import httpx
from app.canvas.content import download_file, readable_html


class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.links=[]; self.recent=''; self.anchor=None; self.skip=0

    def handle_starttag(self, tag, attrs):
        if tag in ('script','style'):self.skip+=1
        if self.skip:return
        if tag=='a':
            a=dict(attrs)
            if a.get('href'):
                # Canvas often labels a URL in the preceding list item rather
                # than in the anchor's title or its /fall26/ URL path.
                context='Syllabus' if re.search(r'syllabus\s*[:：]?\s*$',self.recent,re.I) else ''
                self.anchor=[a['href'],a.get('title',''),context,'']

    def handle_data(self, text):
        if self.skip:return
        if self.anchor is not None:self.anchor[3]+=text
        self.recent=(self.recent+text)[-250:]

    def handle_endtag(self, tag):
        if tag in ('script','style'):self.skip=max(0,self.skip-1)
        if tag=='a' and self.anchor is not None:
            href,title,context,text=self.anchor
            label=title or text.strip() or 'Linked syllabus'
            if context and not re.search('syllabus',label,re.I):label='Syllabus — '+label
            self.links.append((href,label));self.anchor=None;self.recent=''


def public_document(url):
    with httpx.Client(timeout=12, follow_redirects=False, trust_env=False) as reader:
        for _ in range(4):
            p=urlsplit(url)
            if p.scheme!='https' or not p.hostname or p.username or p.password or p.port not in (None,443):
                raise ValueError('Unsupported external syllabus address')
            addresses=socket.getaddrinfo(p.hostname,443,type=socket.SOCK_STREAM)
            if not addresses or any(not ipaddress.ip_address(a[4][0]).is_global for a in addresses):
                raise ValueError('External syllabus address is not public')
            with reader.stream('GET',url) as response:
                if response.is_redirect:
                    url=urljoin(url,response.headers['location']);continue
                response.raise_for_status()
                data=bytearray()
                for chunk in response.iter_bytes():
                    data.extend(chunk)
                    if len(data)>10*1024*1024:raise ValueError('Syllabus size limit')
                return bytes(data),response.headers.get('content-type','')
        raise ValueError('Too many syllabus redirects')


def document_html(data,content_type):
    if data.startswith(b'%PDF') or 'pdf' in content_type:
        import pymupdf
        with pymupdf.open(stream=data,filetype='pdf') as pdf:
            if pdf.is_encrypted:raise ValueError('Syllabus PDF is encrypted')
            text='\n'.join(pdf[i].get_text(sort=True) for i in range(min(len(pdf),40)))[:150000]
        if not text.strip():raise ValueError('Syllabus PDF needs OCR')
        return '<pre>'+escape(text)+'</pre>'
    if 'html' in content_type or 'text/plain' in content_type:
        return data.decode('utf-8',errors='replace')
    raise ValueError('Unsupported syllabus document format')


def linked_syllabus(client,course_id,body):
    parser=Links();parser.feed(body or '')
    documents=[];warnings=[];seen=set()
    for href,title in parser.links:
        url=urljoin(client.origin,href);p=urlsplit(url)
        path=p.path
        file_match=re.fullmatch(rf'/(?:api/v1/)?courses/{re.escape(str(course_id))}/files/(\d+)(?:/download)?',path)
        global_file=re.fullmatch(r'/(?:api/v1/)?files/(\d+)(?:/download)?',path)
        page_match=re.fullmatch(rf'/(?:api/v1/)?courses/{re.escape(str(course_id))}/pages/([^/]+)',path)
        relevant=bool(re.search(r'syllabus|at.a.glance|instructor|course.welcome|course.overview',title+' '+path,re.I))
        if not (relevant or (p.netloc==urlsplit(client.origin).netloc and (file_match or global_file))) or url in seen or len(seen)>=4:continue
        seen.add(url)
        entry={'url':url,'title':title or 'Linked syllabus','body':''}
        documents.append(entry)
        try:
            if p.netloc==urlsplit(client.origin).netloc:
                if file_match or global_file:
                    file_id=(file_match or global_file).group(1)
                    # Course-scoped metadata proves the file belongs to this course.
                    f=client.get(client.course_path(course_id,'files/'+file_id))
                    if f.get('locked_for_user') or f.get('locked'):
                        raise ValueError('Linked syllabus is not accessible')
                    html=document_html(download_file(client,f),f.get('content-type',''))
                elif page_match:
                    page=client.get(client.course_path(course_id,'pages/'+quote(page_match.group(1),safe='')))
                    if page.get('locked_for_user') or page.get('published') is False:raise ValueError('Linked syllabus page is unavailable')
                    html=page.get('body') or ''
                else:continue
            else:
                data,kind=public_document(url);html=document_html(data,kind)
            entry['body']=html
        except (httpx.HTTPError,ValueError,KeyError,OSError,RuntimeError):
            warnings.append('Could not read a linked syllabus document (access, format or download issue).')
    return documents,list(dict.fromkeys(warnings))
