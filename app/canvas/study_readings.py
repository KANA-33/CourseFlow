"""Read one authorized lesson page and bounded, directly linked reading material."""
import re
import json
from urllib.parse import urlsplit,quote
from html import escape
import httpx
from app.ai.document_parser import ExtractedPage
from app.canvas.content import readable_html,download_file,safe_link
from app.canvas.syllabus_links import public_document,document_html,Links


def lesson_content(client,course,source):
    page=client.get(client.course_path(course.canvas_course_id,'pages/'+quote(source['page_url'],safe='')))
    if page.get('locked_for_user') or page.get('published') is False:
        raise ValueError('Class page is locked or unpublished')
    content=readable_html(page.get('body'),client.origin)
    # Some assigned URLs are plain text rather than anchors.
    links=list(content['links'])
    parser=Links();parser.feed(page.get('body') or '')
    for href,title in parser.links:
        if href.startswith('http://'):href='https://'+href[7:]
        url=safe_link(href,client.origin)
        if url and not any(link['url']==url for link in links):links.append({'url':url,'title':title})
    for url in re.findall(r'https?://[^\s<>"\]]+',content['text']):
        url=url.rstrip('.,;)')
        if url.startswith('http://'):url='https://'+url[7:]
        url=safe_link(url,client.origin)
        if url and not any(link['url']==url for link in links):links.append({'url':url,'title':'Reading article'})
    result=[]
    for link in links:
        p=urlsplit(link['url'])
        if p.netloc==urlsplit(client.origin).netloc:
            match=re.fullmatch(rf'/(?:api/v1/)?courses/{re.escape(str(course.canvas_course_id))}/files/(\d+)(?:/download)?',p.path)
            if match:link={**link,'url':f'{client.origin}/courses/{course.canvas_course_id}/files/{match.group(1)}'}
        position=content['text'].find(link['title'])
        if position<0:position=content['text'].find(link['url'])
        if position<0:position=content['text'].find(link['url'].replace('https://','http://'))
        before=content['text'][:position] if position>=0 else ''
        headings=list(re.finditer(r'(?im)^\s*(Required Content|Required Readings?|Optional|During Class|Before Class)\s*:?\s*$',before))
        heading=headings[-1].group(1).lower() if headings else ''
        priority='optional' if heading=='optional' else 'supplementary' if heading=='during class' else 'required' if heading.startswith('required') else 'unspecified'
        link={**link,'priority':priority}
        if link['url'] not in {item['url'] for item in result}:result.append(link)
    return {'kind':'Page','title':page.get('title') or source['display_name'],'text':content['text'],
            'links':result,'open_url':source['open_url']}


def reading_pages(client,course,source):
    content=lesson_content(client,course,source)
    pages=[ExtractedPage(1,'CLASS PAGE: '+content['title']+'\nSOURCE: '+content['open_url']+'\n'+content['text'])]
    warnings=[];readings=[]
    links=sorted(content['links'],key=lambda link:{'required':0,'unspecified':1,'supplementary':2,'optional':3}.get(link.get('priority'),1))
    for link in links[:6]:
        url=link['url'];p=urlsplit(url);html=''
        try:
            if p.netloc==urlsplit(client.origin).netloc:
                match=re.fullmatch(rf'/courses/{re.escape(str(course.canvas_course_id))}/files/(\d+)',p.path)
                if not match:continue
                file=client.get(client.course_path(course.canvas_course_id,'files/'+match.group(1)))
                if file.get('locked_for_user') or file.get('locked'):raise ValueError('Locked reading')
                html=document_html(download_file(client,file),file.get('content-type',''))
            else:
                if p.scheme!='https':raise ValueError('Reading requires HTTPS')
                data,kind=public_document(url);html=document_html(data,kind)
            text=readable_html(html,url)['text'][:60000]
            if len(text)<200 or re.search(r'checking your browser|verify you are human|access denied|enable javascript and cookies|just a moment|log in to access|purchase access|sign in to access',text[:2000],re.I):
                raise ValueError('Reading text unavailable')
            number=len(pages)+1
            pages.append(ExtractedPage(number,'READING: '+link['title']+'\nPRIORITY: '+link.get('priority','unspecified')+'\nSOURCE: '+url+'\n'+text))
            readings.append({**link,'status':'read','source_page':number})
        except (httpx.HTTPError,ValueError,KeyError,RuntimeError,OSError):
            readings.append({**link,'status':'unavailable'})
            warnings.append('Some readings could not be read automatically. Open the original links; they may require university login or a PDF download.')
    if len(links)>6:
        readings.extend({**link,'status':'not_read'} for link in links[6:])
        warnings.append('Only six linked readings are inspected per class. Other links are listed but their text is not supplied to AI.')
    pages[0]=ExtractedPage(1,pages[0].text+'\nREADING ACCESS: '+json.dumps(readings,ensure_ascii=False))
    return pages,list(dict.fromkeys(warnings)),readings
