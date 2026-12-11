import test from 'node:test';
import assert from 'node:assert/strict';
import { canvasSyncDisplay, canvasMaterialNotices } from '../src/profile.mjs';

test('Profile distinguishes a fresh account, completed sync, and access warnings', () => {
  assert.equal(canvasSyncDisplay(null).label, 'Checking status…');
  assert.equal(canvasSyncDisplay({ status: 'idle' }).label, 'Not yet synced');
  assert.equal(canvasSyncDisplay({ status: 'succeeded' }).label, 'Synced');
  assert.equal(canvasSyncDisplay({ status: 'succeeded_with_warnings' }).tone, 'warning');
});

test('Profile shows progress and offers retry after sync or polling fails', () => {
  assert.equal(canvasSyncDisplay({ status: 'failed' }, { requesting: true }).label, 'Starting sync…');
  const running = { status: 'running', progress: 42 };
  assert.equal(canvasSyncDisplay(running).label, 'Syncing · 42%');
  assert.equal(canvasSyncDisplay({ status: 'failed' }).action, 'Retry sync');
  assert.equal(canvasSyncDisplay(running, { error: 'Network unavailable' }).action, 'Retry sync');
});

test('Materials access notices use only courses in the displayed term', () => {
  const current={course_id:1,message:'SOCY-215: Files are read through Modules.'};
  const old={course_id:2,message:'ELTA-070: Previous term.'};
  assert.deepEqual(canvasMaterialNotices({notices:[current,old]},[{id:1}]),[current]);
  assert.deepEqual(canvasMaterialNotices({warnings:['Legacy warning']},[{id:1}]),[]);
});
