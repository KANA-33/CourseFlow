"""Safe text/link extraction and bounded, credential-isolated PDF previews."""
import base64
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

import httpx


def safe_link(value,origin):
    if not value:return None
    url=urljoin(origin,value)
    parts=urlsplit(url)
    if parts.scheme!='https' or not parts.hostname or parts.username or parts.password:return None
    return url


class CanvasText(HTMLParser):
    def __init__(self,origin):
        super().__init__(convert_charrefs=True)
        self.origin=origin;self.parts=[];self.links=[];self.skip=0;self.anchor=None

    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag in ('script','style'):self.skip+=1
        if self.skip:return
        if tag in ('p','div','li','br','h1','h2','h3','tr'):self.parts.append('\n')
        if tag=='a':self.anchor={'url':safe_link(attrs.get('href'),self.origin),'title':''}

    def handle_endtag(self,tag):
        if tag in ('script','style'):
            self.skip=max(0,self.skip-1);return
        if self.skip:return
        if tag in ('p','div','li','h1','h2','h3','tr'):self.parts.append('\n')
        if tag=='a' and self.anchor:
            if self.anchor['url']:self.links.append({'url':self.anchor['url'],'title':self.anchor['title'].strip() or 'Open resource'})
            self.anchor=None

    def handle_data(self,text):
        if self.skip:return
        self.parts.append(text)
        if self.anchor is not None:self.anchor['title']+=text


def readable_html(body,origin):
    parser=CanvasText(origin);parser.feed(body or '')
    lines=[' '.join(line.split()) for line in ''.join(parser.parts).splitlines()]
    text='\n'.join(line for line in lines if line)
    links=list({(item['url'],item['title']):item for item in parser.links}.values())
    return {'text':text,'links':links}


def download_file(client,file):
    """Only Canvas-supplied same-origin URLs; credentials never follow CDN redirects."""
    url=safe_link(file.get('url'),client.origin)
    origin=urlsplit(client.origin)
    if not url or urlsplit(url).netloc!=origin.netloc:raise ValueError('Unexpected initial download origin')
    maximum=25*1024*1024
    if file.get('size',0)>maximum:raise ValueError('Preview size limit')
    with httpx.Client(timeout=30,follow_redirects=False) as download:
        for _ in range(6):
            parts=urlsplit(url)
            trusted=parts.hostname==origin.hostname or parts.hostname.endswith(('.instructure.com','.canvas-user-content.com','.inscloudgate.net','.amazonaws.com'))
            if not trusted or parts.port not in (None,443):raise ValueError('Unexpected file redirect host')
            headers={}
            if parts.netloc==origin.netloc:
                headers['Authorization']=client.client.headers['Authorization']
            with download.stream('GET',url,headers=headers) as response:
                if response.is_redirect:
                    url=safe_link(response.headers.get('location'),url)
                    if not url:raise ValueError('Invalid redirect')
                    continue
                response.raise_for_status()
                data=bytearray()
                for chunk in response.iter_bytes():
                    data.extend(chunk)
                    if len(data)>maximum:raise ValueError('Preview size limit')
                break
        else:raise ValueError('Too many file redirects')
    return bytes(data)


def pdf_preview(client,file):
    import pymupdf
    with pymupdf.open(stream=download_file(client,file),filetype='pdf') as pdf:
        if pdf.is_encrypted or not pdf.page_count:raise ValueError('PDF unavailable')
        page=pdf[0]
        scale=min(1.25,1200/max(page.rect.width,page.rect.height))
        pix=page.get_pixmap(matrix=pymupdf.Matrix(scale,scale),alpha=False)
        return {'preview_image':'data:image/png;base64,'+base64.b64encode(pix.tobytes('png')).decode(),
                'page_count':pdf.page_count,'aspect_ratio':page.rect.width/page.rect.height}
