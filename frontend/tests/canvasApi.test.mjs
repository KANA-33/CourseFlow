import test from 'node:test';
import assert from 'node:assert/strict';
import { makeCanvasApi, deadlineOrder } from '../src/canvasApi.mjs';

test('requests use cookies without embedding credentials', async () => {
  const requests = [];
  const api = makeCanvasApi('http://localhost:8000', async (url, options) => {
    requests.push({url, options});
    return {ok:true,status:url.endsWith('session') ? 204 : 200,json:async () => []};
  });
  await api.connect(); await api.courses(); await api.addTask({course_id:1,title:'Test'});
  assert.equal(requests[0].options.method,'POST');
  assert.equal(requests[1].options.credentials,'include');
  assert.equal(requests[1].options.headers.Authorization, undefined);
  assert.equal(JSON.parse(requests[2].options.body).title,'Test');
});
test('errors are not silently replaced with sample data', async () => {
  const api = makeCanvasApi('http://localhost:8000', async () => ({ok:false,status:401}));
  await assert.rejects(api.courses(), /Session expired/);
});
test('network errors explain backend connectivity instead of reporting empty courses', async () => {
  const api = makeCanvasApi('http://localhost:8000', async () => { throw new TypeError('Failed to fetch'); });
  await assert.rejects(api.courses(), /backend is running/);
});
test('deadlines sort chronologically with undated last', () => {
  assert.deepEqual(deadlineOrder([{id:1,due_at:null},{id:2,due_at:'2026-12-10T10:00:00Z'},
    {id:3,due_at:'2026-12-01T12:00:00Z'}]).map(row => row.id),[3,2,1]);
});

test('course content requests stay scoped to their course and module', async () => {
  const calls=[];
  const api=makeCanvasApi('http://localhost:8000',async url=>{calls.push(url);return {ok:true,status:200,json:async()=>({})};});
  await api.syllabus(1);await api.moduleItems(1,2);await api.moduleContent(1,2,3);await api.files(1);await api.fileContent(1,4);
  assert.deepEqual(calls.map(url=>url.replace('http://localhost:8000','')),['/api/v1/courses/1/syllabus','/api/v1/courses/1/modules/2/items','/api/v1/courses/1/modules/2/items/3/content','/api/v1/courses/1/files','/api/v1/courses/1/files/4/content']);
});

test('study requests prepare the selected document and submit answers without a client-supplied user',async()=>{
  const calls=[];
  const api=makeCanvasApi('http://localhost:8000',async(url,options)=>{calls.push({url,options});return {ok:true,status:200,json:async()=>({})};});
  await api.studySources(4);await api.prepareStudySource(4,8);await api.generateStudy(4,{file_id:8,topic:'MapReduce',content_type:'quiz'});await api.submitStudyQuiz(4,9,[1,0]);
  assert.ok(calls[1].url.endsWith('/courses/4/study-sources/8/prepare'));
  assert.deepEqual(JSON.parse(calls[2].options.body),{file_id:8,topic:'MapReduce',content_type:'quiz'});
  assert.deepEqual(JSON.parse(calls[3].options.body),{answers:[1,0]});
});
