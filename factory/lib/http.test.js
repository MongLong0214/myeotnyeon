import test from 'node:test';
import assert from 'node:assert/strict';
import { createHttp, USER_AGENT } from './http.js';
import { allowed, createRobots } from './robots.js';
import { naverKeys } from './secrets.js';

test('429 honors Retry-After and sends fixed user agent', async () => {
  const waits = []; let calls = 0;
  const http = createHttp({ minInterval: 0, sleep: async ms => waits.push(ms), fetch: async (_, options) => {
    assert.equal(options.headers['User-Agent'], USER_AGENT);
    return ++calls === 1 ? new Response('', { status: 429, headers: { 'Retry-After': '3' } }) : new Response('ok');
  } });
  assert.equal(await http('https://example.org'), 'ok'); assert.deepEqual(waits, [3000]);
});
test('bounded 5xx, rate limit, auth and network errors', async () => {
  for (const [status, kind] of [[503, 'http'], [429, 'rate_limit'], [401, 'auth'], [403, 'auth']]) {
    let calls = 0;
    const http = createHttp({ minInterval: 0, sleep: async () => {}, fetch: async () => { calls++; return new Response('', { status }); } });
    await assert.rejects(http('https://example.org'), e => e.kind === kind && e.status === status);
    assert.equal(calls, status === 503 || status === 429 ? 3 : 1);
  }
  await assert.rejects(createHttp({ fetch: async () => { throw new Error('private'); } })('https://example.org'), e => e.kind === 'network' && !e.message.includes('private'));
});
test('per-host interval serializes requests', async () => {
  let time = 0; const times = [];
  const http = createHttp({ now: () => time, sleep: async ms => { time += ms; }, fetch: async () => { times.push(time); return new Response(''); } });
  await Promise.all([http('https://example.org/a'), http('https://example.org/b')]);
  assert.deepEqual(times, [0, 1000]);
});
test('robots groups, longest match, wildcards, allow tie and caching', async () => {
  const rules = 'User-agent: *\nDisallow: /\nUser-agent: myeotnyeon-discovery\nDisallow: /private\nAllow: /private/public\nDisallow: /*.pdf$\n';
  assert.equal(allowed(rules, 'https://example.org/private/a'), false);
  assert.equal(allowed(rules, 'https://example.org/private/public'), true);
  assert.equal(allowed(rules, 'https://example.org/a.pdf'), false);
  assert.equal(allowed(rules, 'https://example.org/'), true);
  let calls = 0;
  const check = createRobots({ http: async () => { calls++; return rules; } });
  await assert.rejects(check('https://example.org/private'), e => e.kind === 'robots');
  await check('https://example.org/'); assert.equal(calls, 1);
});
test('secrets ignore environment credentials and read only the named Keychain entries', async t => {
  const env = { NAVER_CLIENT_ID: 'env-id', NAVER_CLIENT_SECRET: 'env-secret' };
  const previous = Object.fromEntries(Object.keys(env).map(name => [name, process.env[name]]));
  t.after(() => {
    for (const [name, value] of Object.entries(previous)) {
      if (value === undefined) delete process.env[name];
      else process.env[name] = value;
    }
  });
  Object.assign(process.env, env);
  const calls = [];
  const headers = await naverKeys({ env, platform: 'darwin', run: async (command, args) => {
    calls.push([command, args]);
    return { stdout: args[2].endsWith('client_id') ? 'keychain-id\n' : 'keychain-secret\n' };
  } });
  assert.deepEqual(headers, { 'X-Naver-Client-Id': 'keychain-id', 'X-Naver-Client-Secret': 'keychain-secret' });
  assert.deepEqual(calls, ['client_id', 'client_secret'].map(name => [
    'security', ['find-generic-password', '-s', `myeotnyeon.naver.${name}`, '-a', 'myeotnyeon', '-w'],
  ]));
  await assert.rejects(naverKeys({ platform: 'linux' }), e => e.kind === 'config');
});
test('missing Keychain entries give config errors without exposing key values or command output', async () => {
  for (const missing of ['client_id', 'client_secret']) {
    for (const fails of [false, true]) {
      await assert.rejects(naverKeys({ platform: 'darwin', run: async (_, args) => {
        if (args[2].endsWith(missing)) {
          if (fails) throw Object.assign(new Error('private-command-output'), { stdout: 'private-key', stderr: 'private-error' });
          return { stdout: '' };
        }
        return { stdout: 'private-key\n' };
      } }), e => {
        assert.equal(e.kind, 'config');
        assert.equal(e.message, 'Naver credentials are unavailable');
        assert.equal(e.cause, undefined);
        assert.doesNotMatch(JSON.stringify(e), /private-/);
        return true;
      });
    }
  }
});
