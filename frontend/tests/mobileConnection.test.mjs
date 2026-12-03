import test from 'node:test';
import assert from 'node:assert/strict';
import {resolveApiBase,createMobileSession} from '../src/mobileConnection.mjs';
import {makeCanvasApi} from '../src/canvasApi.mjs';

test('physical phone uses Metro LAN address',()=>{
  assert.equal(resolveApiBase({platform:'ios',hostUri:'192.168.1.5:8081'}),'http://192.168.1.5:8000');
  assert.equal(resolveApiBase({platform:'web',hostname:'localhost'}),'http://localhost:8000');
  assert.equal(resolveApiBase({platform:'android'}),'http://10.0.2.2:8000');
});
test('mobile session requires pairing, shares the request, and renews before expiry',async()=>{
  const calls=[];let time=100;
  const fetcher=async(url,options)=>{
    calls.push({url,options});
    return {ok:true,status:200,json:async()=>url.endsWith('/session')?{access_token:'temporary-session',expires_at:time+3600}:[]};
  };
  const session=createMobileSession('http://192.168.1.5:8000',fetcher,()=>time);
  const api=makeCanvasApi('http://192.168.1.5:8000',fetcher,session);
  await assert.rejects(api.connect(), /Enter the pairing code/);
  await Promise.all([session.pair(' example-code '), api.connect()]);
  assert.equal(calls.length,1);assert.deepEqual(JSON.parse(calls[0].options.body), {pairing_code: 'example-code'});
  await api.courses();await api.grades(1);
  assert.equal(calls[1].options.headers.Authorization,'Bearer temporary-session');
  assert.equal(calls[1].options.credentials,'omit');
  time+=3580;await api.connect();assert.equal(calls.length,4);
  assert.equal(calls[3].options.headers.Authorization, 'Bearer temporary-session');
  time+=3601;await assert.rejects(api.connect(), /Enter the pairing code/);
});
test('disabled LAN access is reported',async()=>{
  const session=createMobileSession('http://192.168.1.5:8000',async()=>({ok:false,status:403}));
  await assert.rejects(session.pair('test-code'),/Mobile access is disabled/);
});
