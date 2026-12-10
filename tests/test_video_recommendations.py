import json
from types import SimpleNamespace
import httpx
import pytest
from app.ai.video_recommendations import learning_topics,recommend_videos,video_id


@pytest.mark.parametrize('other_id',['abcdefghijk','zzzzzzzzzzz'])
def test_only_search_grounded_available_unique_videos_are_returned(other_id):
    def search(request):
        body=json.loads(request.content)
        assert body['store'] is False and body['tools'][0]['type']=='web_search'
        assert body['tools'][0]['filters']['allowed_domains']==['youtube.com','youtu.be']
        assert 'English' in body['input']
        assert body['text']['format']['schema']['properties']['videos']['maxItems']==2
        return httpx.Response(200,json={'status':'completed','output':[
            {'type':'web_search_call','action':{'sources':[{'url':'https://www.youtube.com/watch?v=abcdefghijk'}]}},
            {'type':'message','content':[{'type':'output_text','text':json.dumps({'videos':[
                {'url':'https://youtu.be/abcdefghijk'},
                {'url':'https://www.youtube.com/watch?v='+other_id}]})}]}]})
    def metadata(request):return httpx.Response(200,json={'provider_name':'YouTube','title':'Marx and Alienation','author_name':'University lectures'})
    with httpx.Client(base_url='https://api.openai.com',transport=httpx.MockTransport(search)) as provider,httpx.Client(transport=httpx.MockTransport(metadata)) as reader:
        result=recommend_videos(provider,['Alienation'],reader)
    assert len(result)==1 and result[0]['title']=='Marx and Alienation'


def test_query_uses_academic_concepts_not_class_numbers_and_urls_are_restricted():
    record=SimpleNamespace(title='Class 5',content_json={'key_concepts':[{'title':'Alienated labor'},{'title':'Private property'}]})
    assert learning_topics(record)==['Alienated labor','Private property']
    assert video_id('https://youtube.com.evil.test/watch?v=abcdefghijk') is None
    assert video_id('https://www.youtube.com/playlist?list=abcdefghijk') is None
    assert video_id('https://user:password@www.youtube.com/watch?v=abcdefghijk') is None
    assert video_id('https://www.youtube.com:bad/watch?v=abcdefghijk') is None
    assert video_id('https://www.youtube.com/shorts/abcdefghijk') is None
