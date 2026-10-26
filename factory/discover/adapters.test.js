import test from 'node:test';
import assert from 'node:assert/strict';
import { readdir, readFile } from 'node:fs/promises';
import { createAdapters, sourceNames } from './adapters.js';
import { main } from './cli.js';

const links = {
  'naver-news-ranking': 'https://n.news.naver.com/article/001/123',
  'daum-news-ranking': 'https://v.daum.net/v/123', theqoo: '/hot/123', fmkorea: '/123456', dcinside: '/board/view/?id=dcbest&no=123',
  'nate-pann': '/talk/123', bobaedream: '/view?code=best&No=123', clien: '/service/board/park/123', instiz: '/pt/123', ruliweb: '/community/board/1/read/123', ppomppu: '/zboard/view.php?id=freeboard&no=123', 'blind-public': '/kr/post/example',
};
function fixture(source, empty = false) {
  if (source === 'naver-news-api') return JSON.stringify({ items: empty ? [] : [{ title: '<b>News</b>', link: 'https://example.org/news', pubDate: 'Mon, 26 Oct 2026 10:00:00 +0900', description: 'never retain' }] });
  if (source === 'naver-datalab') return JSON.stringify({ results: empty ? [] : [{ title: '뉴스', data: [{ period: '2026-10-26', ratio: 100 }] }] });
  if (source === 'youtube-search') return `<script>var ytInitialData = ${JSON.stringify({ contents: empty ? [] : [{ videoRenderer: { videoId: 'abc', title: { runs: [{ text: 'News' }] }, viewCountText: { simpleText: '1,234 views' } } }] })};</script>`;
  if (source === 'google-news-rss' || source === 'google-trends') return `<rss><channel>${empty ? '' : `<item><title><![CDATA[News &amp; more]]></title>${source === 'google-trends' ? '<ht:approx_traffic>200+</ht:approx_traffic>' : '<link>https://example.org/news</link>'}<pubDate>Mon, 26 Oct 2026 10:00:00 +0900</pubDate><description>never retain</description></item>`}</channel></rss>`;
  return `<html><ul>${empty ? '' : `<li><a href="${links[source]}">News</a><span class="comments">12</span></li>`}</ul></html>`;
}
const keys = async () => ({ 'X-Naver-Client-Id': 'test', 'X-Naver-Client-Secret': 'test' });
function adapter(source, text, extra = {}) {
  return createAdapters({ env: {}, keys, minInterval: 0, fetch: async url => new Response(String(url).endsWith('/robots.txt') ? '' : text), ...extra }).find(a => a.source === source);
}
for (const source of sourceNames) {
  test(`${source}: synthetic real-format response produces metadata only`, async () => {
    const result = await adapter(source, fixture(source)).run();
    assert.equal(result.ok, true, JSON.stringify(result.error)); assert.equal(result.rows.length, 1);
    const row = result.rows[0];
    assert.deepEqual(Object.keys(row).sort(), ['source', 'url', 'title', 'published', 'counts', 'rank', 'fetched', ...(['naver-news-api', 'google-news-rss', 'youtube-search', 'naver-datalab'].includes(source) ? ['query'] : [])].sort());
    assert.equal(row.source, source); assert.equal(row.rank, 1); assert.ok(Number.isFinite(Date.parse(row.fetched)));
    assert.equal('body' in row || 'content' in row, false); assert.equal(JSON.stringify(result).includes('never retain'), false);
  });
  test(`${source}: empty results stay empty`, async () => {
    const result = await adapter(source, fixture(source, true)).run(); assert.equal(result.ok, true); assert.deepEqual(result.rows, []);
  });
  test(`${source}: optional recorded fixtures`, async t => {
    const dir = `local/fixtures/${source}`;
    let files;
    try { files = await readdir(dir); } catch (error) { if (error.code === 'ENOENT') return t.skip('No recorded fixtures'); throw error; }
    files = files.filter(file => /\.(json|html|xml|rss)$/.test(file));
    if (!files.length) return t.skip('No recorded fixtures');
    for (const file of files) {
      const result = await adapter(source, await readFile(`${dir}/${file}`, 'utf8')).run();
      assert.equal(result.ok, true, `${file}: ${JSON.stringify(result.error)}`);
      for (const row of result.rows) assert.equal('body' in row || 'content' in row, false);
    }
  });
}
test('robots disallow prevents page request', async () => {
  const requests = [];
  const result = await adapter('theqoo', '', { fetch: async url => { requests.push(url); return new Response('User-agent: *\nDisallow: /'); } }).run();
  assert.equal(result.error.kind, 'robots'); assert.equal(requests.length, 1); assert.ok(requests[0].endsWith('/robots.txt'));
});
test('Naver denied permissions and missing credentials are explicit', async () => {
  for (const status of [401, 403]) {
    for (const source of ['naver-news-api', 'naver-datalab']) {
      const result = await adapter(source, '', { fetch: async url => new Response('', { status: url.endsWith('/robots.txt') ? 200 : status }) }).run();
      assert.equal(result.error.kind, 'auth'); assert.equal(result.error.status, status);
    }
  }
  const result = await adapter('naver-news-api', '', { keys: async () => { const error = new Error('Missing credentials'); error.kind = 'config'; throw error; } }).run();
  assert.equal(result.error.kind, 'config');
});
test('YouTube API is used only with a key, without exposing it', async () => {
  const urls = [];
  const result = await adapter('youtube-search', '', { env: { YOUTUBE_API_KEY: 'secret' }, fetch: async (url, options) => {
    urls.push(url);
    if (url.endsWith('/robots.txt')) return new Response('');
    assert.equal(options.headers['X-Goog-Api-Key'], 'secret');
    return Response.json({ items: [{ id: { videoId: 'abc' }, snippet: { title: 'News' } }] });
  } }).run();
  assert.equal(result.ok, true); assert.ok(urls.every(url => url.startsWith('https://www.googleapis.com/youtube/v3/search?'))); assert.equal(JSON.stringify(result).includes('secret'), false);
});
test('every verdict query runs and duplicate URLs across queries collapse', async () => {
  const defaults = JSON.parse(await readFile(new URL('./queries.json', import.meta.url), 'utf8'));
  for (const queries of [defaults, ['맞춤 검색', '다른 판결']]) {
    for (const source of ['naver-news-api', 'google-news-rss', 'youtube-search', 'naver-datalab']) {
      // Exercise both YouTube paths without contacting either service.
      for (const api of source === 'youtube-search' ? [false, true] : [false]) {
        const sent = [];
        const result = await adapter(source, '', {
          queries, env: api ? { YOUTUBE_API_KEY: 'test' } : {},
          http: async (url, request) => {
            const target = new URL(url);
            if (target.pathname === '/robots.txt') return '';
            sent.push(source === 'naver-datalab'
              ? JSON.parse(request.body).keywordGroups[0].keywords[0]
              : target.searchParams.get(source === 'naver-news-api' ? 'query' : source === 'youtube-search' && !api ? 'search_query' : 'q'));
            return api ? JSON.stringify({ items: [{ id: { videoId: 'abc' }, snippet: { title: 'News' } }] }) : fixture(source);
          },
        }).run();
        assert.equal(result.ok, true, JSON.stringify(result.error));
        assert.deepEqual(sent, queries);
        assert.equal(result.pages, queries.length);
        assert.equal(result.rows.length, 1);
        assert.equal(result.rows[0].query, queries[0]);
      }
    }
  }
});
test('web sources retain robots checks including RSS and YouTube results', async () => {
  for (const source of ['naver-news-ranking', 'google-news-rss', 'youtube-search', 'theqoo']) {
    const requests = [];
    const result = await adapter(source, '', { http: async url => {
      requests.push(url);
      return 'User-agent: *\nDisallow: /';
    } }).run();
    assert.equal(result.error.kind, 'robots');
    assert.equal(requests.length, 1);
    assert.ok(requests[0].endsWith('/robots.txt'));
  }
});
test('CLI dry run isolates failures and succeeds if any source succeeds', async () => {
  const lines = [];
  const adapters = [{ source: 'bad', run: async () => { throw new Error(); } }, { source: 'good', run: async () => ({ source: 'good', ok: true, rows: [], pages: 1, error: null }) }];
  assert.equal(await main(['--date', '2026-10-26', '--dry-run'], { adapters, log: line => lines.push(line) }), 0);
  assert.equal(lines.length, 2);
  assert.equal(await main(['--date', '2026-10-26', '--dry-run', '--sources', 'bad'], { adapters, log: () => {} }), 1);
  await assert.rejects(main(['--date', '2026-02-30', '--dry-run'], { adapters }));
});
