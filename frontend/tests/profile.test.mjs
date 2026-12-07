import test from 'node:test';
import assert from 'node:assert/strict';
import { canvasSyncDisplay } from '../src/profile.mjs';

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
