import test from 'node:test';
import assert from 'node:assert/strict';
import { canvasAuthorizationUrl } from '../src/canvasConnection.mjs';

test('accepts the server-provided HTTPS authorization URL', () => {
  const url = 'https://canvas.example.test/login/oauth2/auth?state=fixture';
  assert.equal(canvasAuthorizationUrl({ authorization_url: url }), url);
});

test('rejects missing, non-HTTPS, and credential-bearing authorization URLs', () => {
  for (const url of [undefined, '/authorize', 'http://canvas.example.test', 'https://user@canvas.example.test/']) {
    assert.throws(() => canvasAuthorizationUrl({ authorization_url: url }), /authorization link is invalid/);
  }
});
