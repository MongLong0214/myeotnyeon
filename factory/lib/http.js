export const USER_AGENT = 'myeotnyeon-discovery/0.1 (+https://github.com/MongLong0214/myeotnyeon)';
export class SourceError extends Error {
  constructor(kind, message, status) { super(message); this.kind = kind; if (status !== undefined) this.status = status; }
}
export function createHttp({ fetch: fetcher = globalThis.fetch, sleep = ms => new Promise(resolve => setTimeout(resolve, ms)), now = Date.now, minInterval = 1000, timeout = 15000, maxRetries = 2 } = {}) {
  const last = new Map();
  const queues = new Map();
  return async function request(url, options = {}) {
    const host = new URL(url).host;
    const previous = queues.get(host) || Promise.resolve();
    let release;
    const current = new Promise(resolve => { release = resolve; });
    queues.set(host, current);
    await previous;
    try {
      for (let attempt = 0; ; attempt++) {
        const delay = minInterval - (now() - (last.get(host) ?? -Infinity));
        if (delay > 0) await sleep(delay);
        last.set(host, now());
        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), timeout);
        let response;
        try {
          response = await fetcher(url, { ...options, redirect: 'error', headers: { ...options.headers, 'User-Agent': USER_AGENT }, signal: controller.signal });
          // Consume under the timeout too; a server can stall after sending headers.
          const text = await response.text();
          if (response.ok) return text;
        } catch { throw new SourceError('network', 'Request failed or timed out'); }
        finally { clearTimeout(timer); }
        const status = response.status;
        if ((status === 429 || status >= 500) && attempt < maxRetries) {
          const retry = response.headers.get('retry-after');
          const retryMs = retry === null ? 0 : /^\d+(?:\.\d+)?$/.test(retry) ? Number(retry) * 1000 : Math.max(0, Date.parse(retry) - now()) || 0;
          await sleep(Math.max(1000 * 2 ** attempt, retryMs));
          continue;
        }
        throw new SourceError(status === 429 ? 'rate_limit' : status === 401 || status === 403 ? 'auth' : 'http', `HTTP ${status}`, status);
      }
    } finally { release(); if (queues.get(host) === current) queues.delete(host); }
  };
}
