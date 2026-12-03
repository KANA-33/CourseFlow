import test from 'node:test';
import assert from 'node:assert/strict';
import {createAutoSync,retryDelay,SYNC_INTERVAL_MS} from '../src/autoSync.mjs';

function fixture(overrides={}) {
  let now=Date.parse('2026-12-03T20:00:00Z'),active=true;
  let state={status:'succeeded',run_id:'old',last_success_at:new Date(now).toISOString()};
  const calls={reads:0,starts:0,errors:[],statuses:[]};
  const controller=createAutoSync({
    getStatus:async()=>{calls.reads++;return state;},
    startSync:async()=>{calls.starts++;return {status:'running',run_id:'next'};},
    onStatus:value=>calls.statuses.push(value),onError:error=>calls.errors.push(error.message),
    now:()=>now,isActive:()=>active,...overrides,
  });
  return {controller,calls,get state(){return state;},setState(value){state=value;},
    advance(ms){now+=ms;},setActive(value){active=value;},get now(){return now;}};
}

test('open and focus checks do not resync fresh data; a 10-minute-old snapshot does',async()=>{
  const f=fixture();f.controller.observe(f.state);
  await f.controller.check();assert.equal(f.calls.starts,0);assert.equal(f.calls.reads,0);
  f.advance(SYNC_INTERVAL_MS-1);await f.controller.check();assert.equal(f.calls.starts,0);
  f.advance(1);await f.controller.check();assert.equal(f.calls.starts,1);
  await f.controller.check();assert.equal(f.calls.starts,1);
});
test('initial never-synced account starts a sync',async()=>{
  const f=fixture();f.setState({status:'idle'});await f.controller.check();assert.equal(f.calls.starts,1);
});
test('hidden application does not make requests and checks when active again',async()=>{
  const f=fixture();f.controller.observe(f.state);f.advance(SYNC_INTERVAL_MS);
  f.setActive(false);await f.controller.check();assert.equal(f.calls.reads,0);
  f.setActive(true);await f.controller.check();assert.equal(f.calls.starts,1);
});
test('manual clicks bypass freshness but share the same in-flight guard',async()=>{
  let finish;
  const f=fixture({getStatus:()=>new Promise(resolve=>{finish=resolve;})});
  f.controller.observe(f.state);
  const pending=f.controller.check({force:true});
  await f.controller.check({force:true});await f.controller.check();
  finish(f.state);await pending;assert.equal(f.calls.starts,1);
});
test('failed jobs retry after a delay rather than on every focus event',async()=>{
  const f=fixture();
  const failed={status:'failed',run_id:'bad',finished_at:new Date(f.now).toISOString()};
  f.setState(failed);f.controller.observe(failed);
  await f.controller.check();assert.equal(f.calls.starts,0);
  f.advance(60000);await f.controller.check();assert.equal(f.calls.starts,1);
  f.controller.observe({...failed,run_id:'bad2',finished_at:new Date(f.now).toISOString()});
  f.setState({...failed,run_id:'bad2',finished_at:new Date(f.now).toISOString()});
  f.advance(60000);await f.controller.check();assert.equal(f.calls.starts,1);
  f.advance(60000);await f.controller.check();assert.equal(f.calls.starts,2);
});
test('network failure retries back off and manual retry is still available',async()=>{
  const f=fixture({getStatus:async()=>{throw Error('Offline');}});
  await f.controller.check();assert.equal(f.calls.errors.length,1);
  await f.controller.check();assert.equal(f.calls.errors.length,1);
  f.advance(60000);await f.controller.check();assert.equal(f.calls.errors.length,2);
  f.advance(60000);await f.controller.check();assert.equal(f.calls.errors.length,2);
  await f.controller.check({force:true});assert.equal(f.calls.errors.length,3);
  assert.equal(retryDelay(20),600000);
});
test('running job in another tab is observed, not started again',async()=>{
  const f=fixture();f.setState({status:'running',run_id:'other'});
  await f.controller.check();assert.equal(f.calls.starts,0);
  assert.equal(f.calls.statuses[0].run_id,'other');
});
test('lost polling connection does not leave the controller stuck running forever',async()=>{
  const f=fixture();f.controller.observe({status:'running',run_id:'other'});
  f.controller.failed(Error('Offline'));
  f.advance(60000);await f.controller.check();assert.equal(f.calls.reads,1);
});
test('disposing cancels the effect of an in-flight status request',async()=>{
  let finish;
  const f=fixture({getStatus:()=>new Promise(resolve=>{finish=resolve;})});
  const pending=f.controller.check();f.controller.dispose();finish(f.state);await pending;
  assert.equal(f.calls.starts,0);assert.deepEqual(f.calls.statuses,[]);
});
test('server conflict joins the existing job without a retry loop',async()=>{
  let reads=0;
  const f=fixture({getStatus:async()=>++reads===1?{status:'idle'}:{status:'running',run_id:'other'},
    startSync:async()=>{throw Object.assign(Error('Busy'),{status:409});}});
  await f.controller.check();assert.equal(f.calls.errors.length,0);
  assert.equal(f.calls.statuses.at(-1).run_id,'other');
});
