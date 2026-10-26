import test from 'node:test';
import assert from 'node:assert/strict';
import { createAccessPolicy } from './access-policy.js';
import { createRobots } from './robots.js';

test('only documented API endpoints and methods bypass robots', async () => {
  const requests = [];
  const access = createAccessPolicy({ robots: createRobots({ http: async url => {
    requests.push(url);
    return 'User-agent: *\nDisallow: /';
  } }) });
  await access('https://openapi.naver.com/v1/search/news.json?query=test');
  await access('https://openapi.naver.com/v1/datalab/search', { method: 'POST' });
  await access('https://www.googleapis.com/youtube/v3/search?part=snippet');
  assert.deepEqual(requests, []);
  for (const [url, method] of [
    ['https://openapi.naver.com/v1/undocumented', 'GET'],
    ['https://openapi.naver.com/v1/search/unknown.json', 'GET'],
    ['https://openapi.naver.com/v1/datalab/search', 'GET'],
    ['https://www.googleapis.com/youtube/v3/unknown', 'GET'],
    ['https://www.googleapis.com/youtube/v3/search', 'POST'],
    ['https://www.youtube.com/results?search_query=test', 'GET'],
    ['https://news.google.com/rss/search?q=test', 'GET'],
    ['https://openapi.naver.com.example.org/v1/search/news.json', 'GET'],
  ]) {
    await assert.rejects(access(url, { method, headers: { Authorization: 'Bearer test' } }), e => e.kind === 'robots');
  }
});
