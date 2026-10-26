import { createHttp, SourceError } from '../lib/http.js';
import { createRobots } from '../lib/robots.js';
import { naverKeys } from '../lib/secrets.js';
import { readFileSync } from 'node:fs';
import { createAccessPolicy } from '../lib/access-policy.js';

const defaultQueries = JSON.parse(readFileSync(new URL('./queries.json', import.meta.url), 'utf8'));
const searchSources = new Set(['naver-news-api', 'google-news-rss', 'youtube-search', 'naver-datalab']);

const decode = value => value.replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, '$1').replace(/<[^>]*>/g, '').replace(/&#(x[\da-f]+|\d+);/gi, (_, n) => String.fromCodePoint(parseInt(n.startsWith('x') ? n.slice(1) : n, n.startsWith('x') ? 16 : 10))).replace(/&(amp|lt|gt|quot|apos|nbsp);/g, (_, n) => ({ amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ' })[n]).trim();
const iso = value => value && Number.isFinite(Date.parse(value)) ? new Date(value).toISOString() : null;
const count = value => value !== undefined && value !== null && /^[\d,]+$/.test(String(value).trim()) ? Number(String(value).replaceAll(',', '')) : null;
function row(source, item, rank, fetched, base) {
  if (!item.url) return null;
  let url;
  try { url = new URL(item.url, base); } catch { return null; }
  if (!['http:', 'https:'].includes(url.protocol) || !item.title) return null;
  return { source, url: url.href, title: decode(item.title), published: iso(item.published), counts: { comments: count(item.comments), reactions: count(item.reactions), views: count(item.views) }, rank, fetched, ...(item.query !== undefined ? { query: item.query } : {}) };
}
const tag = (text, name) => text.match(new RegExp(`<${name}(?:\\s[^>]*)?>([\\s\\S]*?)<\\/${name}>`, 'i'))?.[1];
export function parseRss(text, { trends = false } = {}) {
  if (!/<(?:rss|feed)\b/i.test(text) || !/<\/(?:rss|feed)>/i.test(text)) throw new SourceError('parse', 'Invalid RSS document');
  return [...text.matchAll(/<(item|entry)\b[^>]*>([\s\S]*?)<\/\1>/gi)].map(([, , item]) => ({ title: tag(item, 'title'), url: decode(tag(item, 'link') || item.match(/<link[^>]*href=["']([^"']+)/i)?.[1] || (trends ? `https://trends.google.com/trends/explore?geo=KR&q=${encodeURIComponent(decode(tag(item, 'title') || ''))}` : '')), published: tag(item, 'pubDate') || tag(item, 'published') }));
}

// Only list links and adjacent counters are inspected; article/post bodies are never fetched.
export function parseHtml(text, pattern) {
  if (!/<(?:html|body|ol|ul|div|table|a)\b/i.test(text)) throw new SourceError('parse', 'Expected HTML list');
  const result = [];
  for (const match of text.matchAll(/<a\b([^>]*?)href\s*=\s*["']([^"']+)["']([^>]*)>([\s\S]*?)<\/a>/gi)) {
    const href = decode(match[2]);
    if (!pattern.test(href)) continue;
    const title = decode(match[4]) || decode((match[1] + match[3]).match(/title=["']([^"']+)/i)?.[1] || '');
    if (!title) continue;
    const adjacent = text.slice(match.index + match[0].length, match.index + match[0].length + 300).split(/<a\b/i)[0];
    const metric = kind => adjacent.match(new RegExp(`(?:data-${kind}=["']|class=["'][^"']*${kind}[^"']*["'][^>]*>\\s*)([\\d,]+)`, 'i'))?.[1];
    result.push({ url: href, title, comments: metric('comments'), reactions: metric('reactions'), views: metric('views') });
  }
  return result;
}

const definitions = [
  ['naver-news-api', 'https://openapi.naver.com/v1/search/news.json?display=100&sort=date', 'naver'],
  ['naver-news-ranking', 'https://news.naver.com/main/ranking/popularDay.naver', 'html', /\/article\/|read\.naver/],
  ['google-news-rss', 'https://news.google.com/rss/search?hl=ko&gl=KR&ceid=KR:ko', 'rss'],
  ['google-trends', 'https://trends.google.com/trending/rss?geo=KR', 'rss'],
  ['naver-datalab', 'https://openapi.naver.com/v1/datalab/search', 'datalab'],
  ['daum-news-ranking', 'https://news.daum.net/ranking/popular', 'html', /v\.daum\.net\/v\//],
  ['theqoo', 'https://theqoo.net/hot', 'html', /(?:theqoo\.net)?\/hot\/\d+/],
  ['fmkorea', 'https://www.fmkorea.com/best', 'html', /(?:document_srl=\d+|\/\d{4,})/],
  ['dcinside', 'https://gall.dcinside.com/board/lists/?id=dcbest', 'html', /\/board\/view\//],
  ['nate-pann', 'https://pann.nate.com/talk/ranking', 'html', /\/talk\/\d+/],
  ['bobaedream', 'https://www.bobaedream.co.kr/list?code=best', 'html', /(?:view\?code=|No=\d+)/],
  ['clien', 'https://www.clien.net/service/recommend', 'html', /\/service\/board\/\w+\/\d+/],
  ['instiz', 'https://www.instiz.net/pt', 'html', /(?:\/pt\/\d+|no=\d+)/],
  ['ruliweb', 'https://bbs.ruliweb.com/best', 'html', /\/read\/\d+/],
  ['ppomppu', 'https://www.ppomppu.co.kr/hot.php', 'html', /view\.php\?.*no=\d+/],
  ['blind-public', 'https://www.teamblind.com/kr/topics', 'html', /\/kr\/post\//],
  ['youtube-search', 'https://www.youtube.com/results', 'youtube'],
];

function youtube(text) {
  const start = text.search(/(?:var\s+)?ytInitialData\s*=/);
  if (start < 0) throw new SourceError('parse', 'YouTube search data missing');
  const tail = text.slice(start).replace(/^[^{]*/, '');
  let data;
  // JSON can contain semicolons and braces in strings; find the closing object safely.
  let depth = 0, quoted = false, escaped = false;
  for (let i = 0; i < tail.length; i++) {
    const ch = tail[i];
    if (quoted) { if (escaped) escaped = false; else if (ch === '\\') escaped = true; else if (ch === '"') quoted = false; }
    else if (ch === '"') quoted = true;
    else if (ch === '{') depth++;
    else if (ch === '}' && --depth === 0) { data = JSON.parse(tail.slice(0, i + 1)); break; }
  }
  if (!data) throw new SourceError('parse', 'Invalid YouTube search data');
  const items = [];
  function visit(value) {
    if (!value || typeof value !== 'object') return;
    if (value.videoRenderer) {
      const v = value.videoRenderer;
      items.push({ url: `https://www.youtube.com/watch?v=${v.videoId}`, title: v.title?.runs?.map(r => r.text).join(''), views: v.viewCountText?.simpleText?.match(/^[\d,]+/)?.[0] });
    } else for (const child of Object.values(value)) visit(child);
  }
  visit(data); return items;
}

export function createAdapters(options = {}) {
  const http = options.http || createHttp(options);
  const robots = options.robots || createRobots({ http, now: options.now });
  const access = createAccessPolicy({ robots });
  const queries = options.queries ?? defaultQueries;
  if (!Array.isArray(queries) || !queries.length || queries.some(q => typeof q !== 'string' || !q.trim())) throw new TypeError('queries must be a nonempty array of search strings');
  const env = options.env || process.env;
  return definitions.map(([source, base, format, pattern]) => ({
    source,
    async run({ date = new Date().toISOString().slice(0, 10) } = {}) {
      let pages = 0;
      try {
        const items = [];
        for (const query of searchSources.has(source) ? queries : [undefined]) {
          let url = base, request = {}, apiYoutube = false;
          if (query !== undefined && format !== 'datalab') {
            const target = new URL(url);
            target.searchParams.set(format === 'naver' ? 'query' : format === 'youtube' ? 'search_query' : 'q', query);
            url = target.href;
          }
          if (format === 'naver' || format === 'datalab') request.headers = await (options.keys || (() => naverKeys({ env })))();
          if (format === 'datalab') {
            request = { ...request, method: 'POST', headers: { ...request.headers, 'Content-Type': 'application/json' }, body: JSON.stringify({ startDate: date, endDate: date, timeUnit: 'date', keywordGroups: [{ groupName: query, keywords: [query] }] }) };
          }
          if (source === 'youtube-search' && env.YOUTUBE_API_KEY) {
            url = `https://www.googleapis.com/youtube/v3/search?part=snippet&type=video&maxResults=50&q=${encodeURIComponent(query)}`;
            request.headers = { 'X-Goog-Api-Key': env.YOUTUBE_API_KEY }; apiYoutube = true;
          }
          const urls = source === 'naver-news-ranking' ? [url, 'https://news.naver.com/main/ranking/popularMemo.naver'] : [url];
          const firstItem = items.length;
          for (const pageUrl of urls) {
            await access(pageUrl, request);
            const text = await http(pageUrl, request); pages++;
            if (format === 'rss') items.push(...parseRss(text, { trends: source === 'google-trends' }));
            else if (format === 'html') items.push(...parseHtml(text, pattern));
            else if (format === 'youtube' && !apiYoutube) items.push(...youtube(text));
            else {
              const data = JSON.parse(text);
              if (format === 'datalab') {
                if (!Array.isArray(data.results)) throw new SourceError('parse', 'Missing DataLab results');
                // DataLab ratios are not views, comments, or reactions. Leave counts unknown.
                for (const result of data.results) if (result.data?.length) items.push({ url: `https://search.naver.com/search.naver?query=${encodeURIComponent(result.title)}`, title: result.title });
              } else {
                if (!Array.isArray(data.items)) throw new SourceError('parse', 'Missing API items');
                items.push(...data.items.map(item => apiYoutube ? { url: `https://www.youtube.com/watch?v=${item.id.videoId}`, title: item.snippet?.title, published: item.snippet?.publishedAt } : { url: item.originallink || item.link, title: item.title, published: item.pubDate }));
              }
            }
          }
          if (query !== undefined) for (let i = firstItem; i < items.length; i++) items[i].query = query;
        }
        const fetched = new Date(options.now ? options.now() : Date.now()).toISOString();
        const seen = new Set();
        const rows = items.map((item, i) => row(source, item, i + 1, fetched, base)).filter(item => item && !seen.has(item.url) && seen.add(item.url));
        return { source, ok: true, rows, pages, error: null };
      } catch (error) {
        return { source, ok: false, rows: [], pages, error: { kind: error.kind || 'parse', ...(error.status !== undefined ? { status: error.status } : {}), message: error.kind ? error.message : 'Invalid source response' } };
      }
    },
  }));
}
export const sourceNames = definitions.map(([name]) => name);
