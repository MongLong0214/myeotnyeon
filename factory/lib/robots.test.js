import test from 'node:test';
import assert from 'node:assert/strict';
import { allowed, selectGroups, pathAllowed } from './robots.js';

test('a broader agent allow cannot override the product-specific disallow', () => {
  const text = 'User-agent: myeotnyeon\nAllow: /\nUser-agent: myeotnyeon-discovery\nDisallow: /';
  assert.equal(allowed(text, 'https://example.org/'), false);
});

test('group selection chooses the most specific token case-insensitively', () => {
  const broad = { agents: ['myeotnyeon'], rules: [] };
  const exact = { agents: ['OtherBot', 'MYEOTNYEON-DISCOVERY'], rules: [] };
  const fallback = { agents: ['*'], rules: [] };
  assert.deepEqual(selectGroups([broad, exact, fallback], 'myeotnyeon-discovery'), [exact]);
  assert.deepEqual(selectGroups([broad, fallback], 'myeotnyeon-discovery'), [broad]);
});

test('equally specific groups combine their rules', () => {
  const first = { agents: ['myeotnyeon-discovery'], rules: [{ allow: false, path: '/' }] };
  const second = { agents: ['myeotnyeon-discovery'], rules: [{ allow: true, path: '/public' }] };
  const selected = selectGroups([first, second], 'myeotnyeon-discovery');
  assert.deepEqual(selected, [first, second]);
  assert.equal(pathAllowed(selected.flatMap(group => group.rules), '/private'), false);
  assert.equal(pathAllowed(selected.flatMap(group => group.rules), '/public'), true);
  assert.equal(allowed('User-agent: myeotnyeon-discovery\nDisallow: /\nUser-agent: myeotnyeon-discovery\nAllow: /public', 'https://example.org/public'), true);
});

test('wildcard groups are only a fallback, including when a matching group has no rules', () => {
  const fallback = { agents: ['*'], rules: [{ allow: false, path: '/' }] };
  const unrelated = { agents: ['otherbot'], rules: [] };
  const exact = { agents: ['myeotnyeon-discovery'], rules: [] };
  assert.deepEqual(selectGroups([unrelated, fallback], 'myeotnyeon-discovery'), [fallback]);
  assert.deepEqual(selectGroups([exact, fallback], 'myeotnyeon-discovery'), [exact]);
  assert.deepEqual(selectGroups([unrelated], 'myeotnyeon-discovery'), []);
  assert.equal(allowed('User-agent: *\nDisallow: /\nUser-agent: myeotnyeon-discovery', 'https://example.org/'), true);
});

test('path precedence uses the longest matching rule', () => {
  const rules = [{ allow: false, path: '/private' }, { allow: true, path: '/private/public' }];
  assert.equal(pathAllowed(rules, '/private/a'), false);
  assert.equal(pathAllowed(rules, '/private/public/a'), true);
  assert.equal(pathAllowed(rules.map(rule => ({ ...rule, allow: !rule.allow })), '/private/public/a'), false);
  assert.equal(pathAllowed(rules, '/elsewhere'), true);
});

test('allow wins equal-length path ties regardless of order', () => {
  const rules = [{ allow: true, path: '/same' }, { allow: false, path: '/same' }];
  assert.equal(pathAllowed(rules, '/same'), true);
  assert.equal(pathAllowed([...rules].reverse(), '/same'), true);
});

test('path patterns support wildcards and terminal anchors and escape regex syntax', () => {
  const rules = [{ allow: false, path: '/*.pdf$' }];
  assert.equal(pathAllowed(rules, '/folder/a.pdf'), false);
  assert.equal(pathAllowed(rules, '/folder/a.pdf?download=1'), true);
  assert.equal(pathAllowed(rules, '/folder/aXpdf'), true);
  assert.equal(pathAllowed([{ allow: false, path: '/a*b' }], '/ax/by'), false);
  assert.equal(pathAllowed([{ allow: false, path: '/a?b' }], '/a?b'), false);
  assert.equal(pathAllowed([{ allow: false, path: '/a?b' }], '/ab'), true);
});
