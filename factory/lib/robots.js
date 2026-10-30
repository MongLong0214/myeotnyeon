import { SourceError } from './http.js';

export function allowed(text, url) {
  const groups = [];
  let group = null;
  for (const line of text.split(/\r?\n/)) {
    const match = line.replace(/#.*$/, '').match(/^\s*([\w-]+)\s*:\s*(.*?)\s*$/);
    if (!match) continue;
    const [, key, value] = match;
    if (key.toLowerCase() === 'user-agent') {
      if (!group || group.rules.length) { group = { agents: [], rules: [] }; groups.push(group); }
      group.agents.push(value.toLowerCase());
    } else if (group && /^(allow|disallow)$/i.test(key) && value) group.rules.push({ allow: key.toLowerCase() === 'allow', path: value });
  }
  const selected = selectGroups(groups, 'myeotnyeon-discovery');
  const parsed = new URL(url);
  return pathAllowed(selected.flatMap(g => g.rules), parsed.pathname + parsed.search);
}

export function selectGroups(groups, productToken) {
  const token = productToken.toLowerCase();
  const specificity = groups.map(group => Math.max(0, ...group.agents.map(agent => {
    const value = agent.toLowerCase();
    return value !== '*' && token.includes(value) ? value.length : 0;
  })));
  const longest = Math.max(0, ...specificity);
  return groups.filter((group, index) => longest
    ? specificity[index] === longest
    : group.agents.includes('*'));
}

export function pathAllowed(rules, target) {
  let winner;
  for (const rule of rules) {
    const pattern = rule.path.replace(/[.+?^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*').replace(/\\\$$/, '$');
    if (new RegExp(`^${pattern}`).test(target) && (!winner || rule.path.length > winner.path.length || rule.path.length === winner.path.length && rule.allow)) winner = rule;
  }
  return !winner || winner.allow;
}

export function createRobots({ http, now = Date.now, ttl = 3600000 }) {
  const cache = new Map();
  return async function check(url) {
    const origin = new URL(url).origin;
    let entry = cache.get(origin);
    if (!entry || now() - entry.time >= ttl) {
      const pending = http(`${origin}/robots.txt`).catch(error => {
        if (error.status === 404 || error.status === 410) return '';
        throw new SourceError('robots', 'Unable to establish robots permission');
      });
      entry = { time: now(), pending }; cache.set(origin, entry);
    }
    if (!allowed(await entry.pending, url)) throw new SourceError('robots', 'Path disallowed by robots.txt');
  };
}
