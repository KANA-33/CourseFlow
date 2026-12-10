import test from 'node:test';
import assert from 'node:assert/strict';
import { makeCanvasApi, deadlineOrder } from '../src/canvasApi.mjs';
import { createMobileSession } from '../src/mobileConnection.mjs';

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
test('native development requests keep using the LAN session', async () => {
  const base = 'http://192.168.0.42:8000';
  const requests = [];
  const fetcher = async (url, options) => {
    requests.push({ url, options });
    if (url.endsWith('/session')) {
      return Response.json({ access_token: 'synthetic-lan-token', expires_at: 3600 });
    }
    return Response.json([]);
  };
  const api = makeCanvasApi(base, fetcher, createMobileSession(base, fetcher, () => 0));

  await api.connect();
  await api.courses();

  assert.deepEqual(requests.map(({ url }) => new URL(url).pathname), [
    '/api/v1/development/mobile/session', '/api/v1/courses',
  ]);
  assert.equal(requests[1].options.credentials, 'omit');
  assert.equal(requests[1].options.headers.Authorization, 'Bearer synthetic-lan-token');
});
test('account sign-in and session requests reject HTTP before calling fetch', async () => {
  const fetcher = async () => assert.fail('credentials must not be sent over HTTP');
  const base = 'http://192.168.0.42:8000';

  for (const accountSession of ['cookie', 'bearer']) {
    const api = makeCanvasApi(base, fetcher, null, { accountSession });
    await assert.rejects(api.signIn('student@example.test', 'test password'), /requires an HTTPS API address/);
    await assert.rejects(api.profile(), /requires an HTTPS API address/);
  }
});
test('errors are not silently replaced with sample data', async () => {
  const api = makeCanvasApi('http://localhost:8000', async () => ({ok:false,status:401}));
  await assert.rejects(api.courses(), /session has expired/);
});
test('web sign-in uses a session cookie and shows a useful message for invalid credentials', async () => {
  const requests = [];
  const api = makeCanvasApi('https://courseflow.example.test', async (url, options) => {
    requests.push({ url, options });
    return new Response(null, { status: requests.length === 1 ? 401 : 204 });
  }, null, { accountSession: 'cookie' });

  await assert.rejects(api.signIn('student@example.test', 'wrong'), /email or password is incorrect/);
  await api.signIn('student@example.test', 'test password');
  await api.signOut();
  assert.deepEqual(requests.map(({ url, options }) => [new URL(url).pathname, options.method, options.credentials]), [
    ['/api/v1/auth/login', 'POST', 'include'],
    ['/api/v1/auth/login', 'POST', 'include'],
    ['/api/v1/auth/logout', 'POST', 'include'],
  ]);
  assert.deepEqual(JSON.parse(requests[1].options.body), { email: 'student@example.test', password: 'test password' });
});
test('mobile sends the account bearer token and clears it only after sign-out succeeds', async () => {
  const requests = [];
  let logoutStatus = 503;
  const api = makeCanvasApi('https://courseflow.example.test', async (url, options) => {
    requests.push({ url, options });
    if (url.endsWith('/login')) return Response.json({ access_token: 'synthetic-account-token' });
    if (url.endsWith('/logout')) return new Response(null, { status: logoutStatus });
    return Response.json([]);
  }, null, { accountSession: 'bearer' });

  await api.signIn('student@example.test', 'test password');
  assert.equal(JSON.parse(requests[0].options.body).session_type,'bearer');
  await assert.rejects(api.signOut(), /backend is not configured/);
  await api.courses();
  logoutStatus = 204;
  await api.signOut();
  await api.courses();
  assert.equal(requests[0].options.credentials, 'omit');
  assert.equal(requests[2].options.headers.Authorization, 'Bearer synthetic-account-token');
  assert.equal(requests[3].options.headers.Authorization, 'Bearer synthetic-account-token');
  assert.equal(requests[4].options.headers.Authorization, undefined);
});

test('account session expiry clears bearer state and notifies the login screen',async()=>{
  let expired=0,fail=false;const calls=[];
  const api=makeCanvasApi('https://courseflow.example.test',async(url,options)=>{
    calls.push(options);
    if(url.endsWith('/login'))return Response.json({access_token:'synthetic-account-token'});
    return fail?new Response(null,{status:401}):Response.json({id:1});
  },null,{accountSession:'bearer'});
  const unsubscribe=api.onSessionExpired(()=>expired++);
  await api.signIn('student@example.test','test password');fail=true;
  await assert.rejects(api.profile(),/session has expired/);assert.equal(expired,1);
  unsubscribe();fail=false;await api.profile();assert.equal(calls.at(-1).headers.Authorization,undefined);
});

test('local HTTP account preview must be explicitly enabled and never allows LAN HTTP',async()=>{
  const api=makeCanvasApi('http://localhost:8000',async()=>new Response(null,{status:204}),null,{accountSession:'cookie',allowLocalAccountHttp:true});
  await api.signIn('student@example.test','test password');
  const lan=makeCanvasApi('http://192.168.1.5:8000',()=>assert.fail('LAN HTTP is forbidden'),null,{accountSession:'bearer',allowLocalAccountHttp:true});
  await assert.rejects(lan.signIn('student@example.test','test password'),/HTTPS/);
});

test('registration sends confirmation and keeps the new native session',async()=>{
  const calls=[];
  const api=makeCanvasApi('https://courseflow.example.test',async(url,options)=>{
    calls.push({url,options});return Response.json(url.endsWith('/register')?{access_token:'synthetic-new-account'}:{id:5});
  },null,{accountSession:'bearer'});
  await api.register('New Student','new@example.test','synthetic password','synthetic password');await api.profile();
  assert.deepEqual(JSON.parse(calls[0].options.body),{display_name:'New Student',email:'new@example.test',password:'synthetic password',confirm_password:'synthetic password',session_type:'bearer'});
  assert.equal(calls[1].options.headers.Authorization,'Bearer synthetic-new-account');
});

test('registration shows duplicate-email errors and refuses LAN HTTP',async()=>{
  const api=makeCanvasApi('https://courseflow.example.test',async()=>Response.json({detail:'This email is already registered. Please sign in'},{status:409}),null,{accountSession:'cookie'});
  await assert.rejects(api.register('Student','new@example.test','password','password'),/already registered/);
  const unsafe=makeCanvasApi('http://192.168.0.5:8000',()=>assert.fail('Do not send passwords over LAN HTTP'));
  await assert.rejects(unsafe.register('Student','new@example.test','password','password'),/HTTPS/);
});
test('Canvas account connection uses the authenticated status, authorize, and disconnect endpoints', async () => {
  const requests = [];
  const api = makeCanvasApi('https://courseflow.example.test', async (url, options) => {
    requests.push([new URL(url).pathname, options.method || 'GET', options.credentials]);
    if (options.method === 'DELETE') return new Response(null, { status: 204 });
    if (options.method === 'POST') {
      return Response.json({ authorization_url: 'https://canvas.example.test/login/oauth2/auth?state=fixture' });
    }
    return Response.json({ status: 'disconnected' });
  }, null, { accountSession: 'cookie' });

  assert.equal((await api.canvasConnection()).status, 'disconnected');
  assert.match((await api.authorizeCanvas()).authorization_url, /^https:\/\/canvas\.example\.test/);
  assert.equal(await api.disconnectCanvas(), null);
  assert.deepEqual(requests, [
    ['/api/v1/canvas/connection', 'GET', 'include'],
    ['/api/v1/canvas/connection/authorize', 'POST', 'include'],
    ['/api/v1/canvas/connection', 'DELETE', 'include'],
  ]);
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
