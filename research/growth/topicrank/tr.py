#!/usr/bin/env python3
"""Body Inside topic ranker: predict -> measure -> update -> discover. Stdlib only, zero cost.

  tr.py run [--kr N] [--disc N] [--full] [--offline]   one scheduled cycle (launchd: kr.verdict.topicrank, daily)

Cycle: pull own + reference channels (Data API, key from Keychain) -> discover new topics from reference titles and
generic discovery searches -> KR Shorts search for the N stalest topics (ad/tip filtered on title+tags+description)
-> refit ridge weights on market rows + own measured rows -> leave-one-channel-out back-test -> score earlier logged
predictions against own results -> log new predictions -> write ranking + accuracy.

Target: lift = log(views / median of the channel's 30 uploads nearest in time); breakout = lift >= log 3.
Model: ridge over every reference Short. Features: title-token lift score, "names a known procedure", the topic's
lift in other channels, cleaned KR search demand, dental. Every feature of a row excludes that row's own channel.
CN likes (cn_items.json, built by cn.py) are topic evidence, not a model feature: they count toward the evidence floor
and are shown next to each topic. Tried as ridge features (cn, cn_missing) on 2026-11-29: only 5 topics had 3+ CN
videos, back-test Spearman went 0.182 -> 0.180 and the fit pushed CN-backed topics down, so they stay out of the fit.
Own prediction: views = exp(a + s*m), m = w.x; (a, s) is a Bayesian update on own measured videos.
Files: config.json (refs, budgets), topics.json (lexicon, grows by itself), data/ (cache), predictions.jsonl
(append-only), accuracy.json, ranking_latest.json, RANKING.md, data/runs.jsonl (weights per run).
"""
import datetime as dt
import hashlib
import importlib.util
import json
import math
import re
import statistics
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
D = HERE / 'data'
NOW = dt.datetime.now(dt.timezone.utc)
TODAY = dt.datetime.now().date().isoformat()
BREAK = 3.0          # breakout = views >= BREAK x channel median
MIN_AGE = 14         # reference videos younger than this are not used (views still accumulating)
OWN_AGE = 3          # own video counts as measured from this age (days); refreshed every run afterwards
W_OWN = 10.0         # one own measured video weighs as much as this many market rows in the weight refit
LAMBDA = 5.0
FEATS = ('tok', 'named', 'lift', 'kr', 'kr_missing', 'dental', 'ldur', 'tlen', 'nhash', 'num', 'question', 'proc', 'emoji')
FORM = FEATS[6:]
CN_MIN_LIKES = 1000   # a CN video counts as topic evidence from this many likes
CNF = {}              # topic -> CN evidence, loaded once per run by cn_load()
TOK = re.compile(r"[a-z][a-z'-]{2,}|[가-힣]{2,}")

AD = re.compile(r'광고|협찬|이벤트|할인|가격|비용|보험|백신|접종|후기|꿀팁|하는 ?법|방법|음식|예방|운동|스트레칭|마사지|추천|리뷰|브이로그|vlog|먹방|썰|'
                r'#ad\b|sponsor|\btips?\b|foods?\b|exercise|home remed|stretch|diet|supplement|toy|장난감', re.I)
FMT = re.compile(r'과정|수술|시술|제거|발치|절제|이식|3d|애니|animation|animated|procedure|surgery|removal|how .*(work|done)|asmr', re.I)
DENTAL = re.compile(r'치아|치과|이빨|임플란트|사랑니|신경치료|스케일링|치석|라미네이트|충치|발치|잇몸|tooth|teeth|dental|braces|root canal|veneer|cavit|gum', re.I)
EN_HEAD = r'surgery|removal|replacement|extraction|transplant|repair|bypass|implant'
EN_ONE = re.compile(r'\b[a-z]{4,}(?:ectomy|plasty|otomy|ostomy|oscopy|centesis|tripsy)\b')
EN_PHR = re.compile(r'((?:[a-z][a-z\'-]+ ){1,3})(' + EN_HEAD + r')\b')
EN_STOP = set('the a an of for and in on during after before how what is are does do this that your my real full complete 3d '
              'animation animated explained surgical medical new best done performed works work to with by get getting painful '
              'most robotic laser open minimally invasive total actually really happens when why you need needs his her their '
              'it its be was like from at or vs not no have has had will can about into than then so if just without procedure treatment '
              'explaining human tissue surgery removal replacement asmr amsr doctors surgeons doctor surgeon orthopedic plastic cosmetic'.split())
KO_ONE = re.compile(r'[가-힣]{2,7}(?:절제술|성형술|절개술|이식술|쇄석술|봉합술|적출술|교정술|치환술|고정술|삽입술|제거술|확장술|결찰술|내시경)')
KO_NAME = re.compile(r'(술|수술|절제|이식|내시경|검사|발치|제거|성형|치료)$')
KO_PHR = re.compile(r'([가-힣]{2,6}) ?(수술|시술|제거|이식|발치)')
KO_STOP = set('이런 그런 무슨 어떤 모든 실제 진짜 로봇 레이저 치과 병원 전신 부분 응급 성형 대학 의사 환자 오늘 이번 우리 직접 완전 간단 최신 무료 '
              '해외 한국 미국 중국 일본 동물 강아지 고양이 자동차 휴대폰 아이폰 나무 가장 정말 너무 이것 그것 저것 큰 작은 첫 마취 없이 받은 하는 받고 하고 위한 살리는 벌집 말벌 귀지'.split())


def log(*a):
    print(dt.datetime.now().strftime('%m-%d %H:%M:%S'), *a, flush=True)


def jload(p, default=None):
    try:
        return json.loads(Path(p).read_text())
    except (OSError, ValueError):
        return default


def jdump(p, o):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(str(p) + '.tmp')
    tmp.write_text(json.dumps(o, ensure_ascii=False, indent=1))
    tmp.replace(p)


# ---------- YouTube Data API (quota counted; the key is read from the Keychain and never logged) ----------
class Quota(Exception):
    pass


_KEY = None
UNITS = {'search': 100}
used = 0
BUDGET = 3000


def api(ep, **p):
    global _KEY, used
    cost = UNITS.get(ep, 1)
    if used + cost > BUDGET:
        raise Quota('run budget reached')
    if _KEY is None:
        _KEY = subprocess.check_output(['security', 'find-generic-password', '-s', 'myeotnyeon.youtube.api_key', '-w']).decode().strip()
    url = 'https://www.googleapis.com/youtube/v3/' + ep + '?' + urllib.parse.urlencode(dict(p, key=_KEY))
    for attempt in range(3):
        try:
            used += cost
            return json.load(urllib.request.urlopen(url, timeout=30))
        except urllib.error.HTTPError as e:
            body = e.read().decode('utf-8', 'replace')[:300]
            if e.code == 403 and 'quota' in body.lower():
                raise Quota('API daily quota exhausted') from None
            if e.code < 500:
                raise RuntimeError(f'{ep} HTTP {e.code}') from None
        except (urllib.error.URLError, TimeoutError):
            pass
        subprocess.run(['sleep', str(2 + 3 * attempt)])
    raise RuntimeError(f'{ep} failed after retries')


def secs(iso):
    m = re.match(r'P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', iso or '')
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def video_rows(ids):
    out = {}
    for i in range(0, len(ids), 50):
        for x in api('videos', part='snippet,statistics,contentDetails', id=','.join(ids[i:i + 50])).get('items', []):
            sn = x['snippet']
            out[x['id']] = {'t': sn['title'], 'tags': sn.get('tags', [])[:15], 'desc': sn.get('description', '')[:300],
                            'p': sn['publishedAt'], 'ch': sn['channelId'], 'v': int(x['statistics'].get('viewCount', 0) or 0),
                            'd': secs(x.get('contentDetails', {}).get('duration'))}
    return out


def pull_channel(cid, full):
    """Uploads of one channel -> data/ch_<cid>.json. Incremental: new ids only; full: also refresh every view count."""
    path = D / f'ch_{cid}.json'
    have = jload(path, {})
    ids, tok = [], None
    while True:
        r = api('playlistItems', part='contentDetails', playlistId='UU' + cid[2:], maxResults=50, **({'pageToken': tok} if tok else {}))
        page = [i['contentDetails']['videoId'] for i in r.get('items', [])]
        ids += page
        tok = r.get('nextPageToken')
        if not tok or (not full and page and all(i in have for i in page)):
            break
    fresh = video_rows(ids if full else [i for i in ids if i not in have])
    for k, v in fresh.items():
        v.pop('desc', None)
        have[k] = v
    jdump(path, have)
    return have


def age_days(v):
    return (NOW - dt.datetime.fromisoformat(v['p'].replace('Z', '+00:00'))).total_seconds() / 86400


# ---------- topics ----------
def text_of(v):
    return (v['t'] + ' ' + ' '.join(v.get('tags', []))).lower()


def compile_topics(topics):
    return {k: re.compile(t['re'], re.I) for k, t in topics.items()}


def phrases(title):
    """Candidate procedure phrases in a title: [(key, regex)]."""
    t, out = title.lower(), []
    for m in EN_ONE.finditer(t):
        out.append((m.group(0), re.escape(m.group(0)[:-1])))
    for m in EN_PHR.finditer(t):
        words = [w for w in m.group(1).split() if w not in EN_STOP and len(w) > 2][-2:]
        if words:
            out.append((' '.join(words + [m.group(2)]), re.escape(' '.join(words)) + ' ' + m.group(2)))
    for m in KO_ONE.finditer(title):
        out.append((m.group(0), re.escape(m.group(0))))
    for m in KO_PHR.finditer(title):
        if m.group(1) not in KO_STOP and not KO_ONE.search(m.group(1)):
            out.append((m.group(1) + ' ' + m.group(2), re.escape(m.group(1)) + ' ?' + m.group(2)))
    return out


def wiki(phrase, src, dst):
    """Title of the `dst`-language Wikipedia article whose title (or redirect) is exactly this phrase, or None. Free, no key."""
    q = urllib.parse.urlencode({'action': 'query', 'format': 'json', 'titles': phrase, 'prop': 'langlinks', 'lllang': dst, 'redirects': 1})
    try:
        req = urllib.request.Request(f'https://{src}.wikipedia.org/w/api.php?{q}', headers={'User-Agent': 'topic-ranker/1.0'})
        pages = json.load(urllib.request.urlopen(req, timeout=15)).get('query', {}).get('pages', {})
        for p in pages.values():
            for ll in p.get('langlinks', []):
                return re.sub(r'\s*\(.*?\)', '', ll['*']).strip()
    except Exception:
        return None
    return None


def discover(topics, cfg, cand, limit):
    """cand: {key: {'re', 'score', 'n', 'ex'}} mined from titles. Adds up to `limit` new topics with a cross-language alias."""
    rx = compile_topics(topics)
    blocked = re.compile(cfg['blocked'], re.I)
    added = []
    for key, c in sorted(cand.items(), key=lambda kv: -kv[1]['score']):
        if len(added) >= limit:
            break
        crx = re.compile(c['re'], re.I)
        if blocked.search(key) or key in topics or any(r.search(key) for r in rx.values()) or any(crx.search(t['re']) for t in topics.values()):
            continue
        if c['n'] < 2 and (' ' in key or c['score'] < math.log(BREAK)):
            continue                                                    # a phrase needs 2 videos; a one-word -ectomy/-plasty term 1 breakout
        ko = bool(re.search('[가-힣]', key))
        other = wiki(key, 'ko' if ko else 'en', 'en' if ko else 'ko')
        name, pattern = key, c['re']
        if other and not ko and not KO_NAME.search(other):
            other = None                                                # 'knee surgery' -> '무릎' is a body part, not a procedure name
        if other and not blocked.search(other):
            if any(r.search(other) for r in rx.values()):
                continue  # the same topic already exists under its other-language name
            pattern += '|' + re.escape(other.lower())
            if not ko:
                name = other
        if name in topics:
            continue
        topics[name] = {'re': pattern, 'q': name if re.search('[가-힣]', name) else key, 'src': 'discovered', 'added': TODAY, 'from': c['ex'][:60]}
        rx[name] = re.compile(pattern, re.I)
        added.append(name)
    return added


# ---------- KR Shorts search (cleaned) ----------
def kr_path(key):
    return D / ('kr_' + hashlib.sha1(key.encode()).hexdigest()[:12] + '.json')


def kr_search(key, topic):
    s = api('search', part='id', q=topic['q'], type='video', videoDuration='short', regionCode='KR', relevanceLanguage='ko',
            order='viewCount', publishedAfter='2024-01-01T00:00:00Z', maxResults=50)
    vids = video_rows([i['id']['videoId'] for i in s.get('items', [])])
    rx = re.compile(topic['re'], re.I)
    rows = []
    for vid, v in vids.items():
        blob = text_of(v) + ' ' + v.get('desc', '').lower()
        on_topic = bool(rx.search(text_of(v)))
        rows.append({'id': vid, 't': v['t'][:60], 'v': v['v'], 'ch': v['ch'], 'on': on_topic,
                     'ad': bool(AD.search(blob)), 'fmt': bool(FMT.search(text_of(v))), 'd': v['d']})
    jdump(kr_path(key), {'date': TODAY, 'q': topic['q'], 'rows': rows})


def kr_feat(key):
    r = jload(kr_path(key))
    if not r:
        return None
    clean = sorted([x for x in r['rows'] if x['on'] and not x['ad'] and x['fmt'] and x['d'] <= 180], key=lambda x: -x['v'])
    on = [x for x in r['rows'] if x['on']]
    top = clean[:10]
    return {'date': r['date'], 'n_clean': len(clean), 'n_on': len(on), 'dropped_ad': sum(1 for x in on if x['ad']),
            'med': statistics.median([x['v'] for x in top]) if len(top) >= 3 else 0,
            'top': top[0] if top else None, 'chs': [x['ch'] for x in clean]}


def cn_load():
    """Topic -> evidence from Chinese short-video platforms. Likes are the only public count; animation videos only."""
    CNF.clear()
    data = jload(HERE / 'cn_items.json') or {}
    by = {}
    for x in data.get('items', []):
        if x['animation'] and x['likes'] >= CN_MIN_LIKES:
            by.setdefault(x['topic'], []).append(x)
    for k, xs in by.items():
        xs.sort(key=lambda x: -x['likes'])
        top = [x['likes'] for x in xs[:5]]
        CNF[k] = {'n': len(xs), 'med': statistics.median(top) if len(top) >= 3 else 0, 'top': xs[0], 'n_100k': sum(x['likes'] >= 100000 for x in xs),
                  'platforms': sorted({x['platform'] for x in xs}), 'median_length_s': statistics.median(x['length_s'] for x in xs[:5])}
    return data.get('meta') or {}


# ---------- model ----------
def form(title, dur):
    """Form of a video that is known before publishing: length, title shape. Same order as FORM."""
    bare = re.sub(r'#\S+', '', title).strip()
    return [max(-1.5, min(1.5, math.log(max(dur or 30, 5) / 30))), min(len(bare), 80) / 40, float(min(title.count('#'), 5)),
            1.0 if re.search(r'\d', bare) else 0.0, 1.0 if '?' in bare else 0.0, 1.0 if FMT.search(bare) else 0.0,
            1.0 if re.search('[\U0001F000-\U0001FAFF\u2600-\u27BF]', title) else 0.0]


def lifts(vids):
    """[(video, lift)] for a channel's Shorts; lift = log(views / median of the 30 uploads nearest in time).
    A rolling baseline removes channel growth: an old video from when the channel was small is not a flop."""
    pool = sorted((dict(v, id=i) for i, v in vids.items() if v['d'] and v['d'] <= 180 and age_days(v) >= MIN_AGE and v['v'] > 0), key=lambda v: v['p'])
    if len(pool) < 40:
        return []
    out = []
    for i, v in enumerate(pool):
        lo = max(0, min(i - 15, len(pool) - 31))
        near = [x['v'] for j, x in enumerate(pool[lo:lo + 31], lo) if j != i]
        v['tok'] = set(TOK.findall(v['t'].lower()))
        out.append((v, math.log(v['v'] / statistics.median(near))))
    return out


def market_rows(refs, rx):
    """One row per reference Short: (channel, first matching topic or None, lift, video)."""
    rows = []
    for cid, vids in refs.items():
        mine = []
        for v, lift in lifts(vids):
            txt = text_of(v)
            mine.append((cid, next((k for k, r in rx.items() if r.search(txt)), None), lift, v))
        named = [r[1] for r in mine if r[1]]
        if len(named) >= 30 and max(named.count(k) for k in set(named)) > 0.5 * len(named):
            continue                                                    # single-topic channel: no topic contrast to learn from
        rows += mine
    return rows


class Fold:
    """Everything a feature needs, computed without the channels in `exclude`."""

    def __init__(self, rows, topics, krf, exclude=()):
        self.krf, self.tok, self.top = krf, {}, {}
        acc = {}
        for cid, k, lift, v in rows:
            if cid in exclude:
                continue
            for t in v['tok']:
                e = self.tok.setdefault(t, [0.0, 0, set()])
                e[0] += lift
                e[1] += 1
                e[2].add(cid)
            if k:
                s = self.top.setdefault(k, {'sum': 0.0, 'n': 0, 'brk': 0, 'chs': set()})
                s['sum'] += lift
                s['n'] += 1
                s['brk'] += lift >= math.log(BREAK)
                s['chs'].add(cid)
                acc.setdefault(k, []).append(v['tok'])
        # a topic's token score: mean over its reference titles; its own name and aliases when it has none
        self.ttok = {k: statistics.mean(self.score(x) for x in acc[k]) if k in acc
                     else self.score(set(TOK.findall((k + ' ' + t['q'] + ' ' + t['re']).lower()))) for k, t in topics.items()}

    def score(self, tokens):
        xs = [self.tok[t][0] / (self.tok[t][1] + 5) for t in tokens if t in self.tok and self.tok[t][1] >= 4 and len(self.tok[t][2]) >= 2]
        return sum(xs) / math.sqrt(len(xs)) if xs else 0.0

    def x(self, key, tokens=None, fm=None):
        """Feature vector of a video (tokens given) or of a topic (tokens None)."""
        s = self.top.get(key)
        k = self.krf.get(key)
        has = bool(k and k['med'] > 0)
        return [self.score(tokens) if tokens is not None else self.ttok.get(key, 0.0), 1.0 if key else 0.0,
                s['sum'] / (s['n'] + 2) if s else 0.0, math.log10(k['med']) - 5.5 if has else 0.0,
                1.0 if key and not has else 0.0, 1.0 if key and DENTAL.search(key) else 0.0] + (fm or form((key or '') + ' 과정 #a #b', 30))


def ridge(X, y, w, names=None):
    """Weighted ridge with an unpenalised intercept; features standardised. Returns predict(x)."""
    n, p = len(X), len(X[0])
    sw = sum(w)
    mu = [sum(w[i] * X[i][j] for i in range(n)) / sw for j in range(p)]
    sd = [math.sqrt(sum(w[i] * (X[i][j] - mu[j]) ** 2 for i in range(n)) / sw) or 1.0 for j in range(p)]
    Z = [[(X[i][j] - mu[j]) / sd[j] for j in range(p)] for i in range(n)]
    ym = sum(w[i] * y[i] for i in range(n)) / sw
    A = [[sum(w[i] * Z[i][a] * Z[i][b] for i in range(n)) + (LAMBDA if a == b else 0) for b in range(p)] for a in range(p)]
    b = [sum(w[i] * Z[i][a] * (y[i] - ym) for i in range(n)) for a in range(p)]
    for c in range(p):                                                  # Gaussian elimination
        piv = max(range(c, p), key=lambda r: abs(A[r][c]))
        A[c], A[piv], b[c], b[piv] = A[piv], A[c], b[piv], b[c]
        for r in range(c + 1, p):
            f = A[r][c] / A[c][c]
            b[r] -= f * b[c]
            for k in range(c, p):
                A[r][k] -= f * A[c][k]
    beta = [0.0] * p
    for c in reversed(range(p)):
        beta[c] = (b[c] - sum(A[c][k] * beta[k] for k in range(c + 1, p))) / A[c][c]
    return (lambda x: ym + sum(beta[j] * (x[j] - mu[j]) / sd[j] for j in range(p))), dict(zip(names or FEATS, (round(v, 3) for v in beta)))


def spearman(a, b):
    def rank(x):
        o = sorted(range(len(x)), key=lambda i: x[i])
        r = [0.0] * len(x)
        i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and x[o[j + 1]] == x[o[i]]:
                j += 1
            for k in range(i, j + 1):
                r[o[k]] = (i + j) / 2
            i = j + 1
        return r
    if len(a) < 3:
        return None
    ra, rb = rank(a), rank(b)
    ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
    den = math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((x - mb) ** 2 for x in rb))
    return round(sum((x - ma) * (y - mb) for x, y in zip(ra, rb)) / den, 3) if den else None


def train_set(rows, topics, krf, hold=None):
    """Features of each training row exclude its own channel (and the held-out channel)."""
    X, y = [], []
    for c2 in sorted({r[0] for r in rows}):
        if c2 == hold:
            continue
        fold = Fold(rows, topics, krf, exclude=(c2, hold))
        for r in rows:
            if r[0] == c2:
                X.append(fold.x(r[1], r[3]['tok'], form(r[3]['t'], r[3]['d'])))
                y.append(r[2])
    return X, y


def topic_signal(rows):
    """Does topic identity explain variance among named-procedure videos? One-way variance component + permutation p."""
    import random
    ks, ys = [r[1] for r in rows if r[1]], [r[2] for r in rows if r[1]]

    def comp(ys):
        g = {}
        for k, v in zip(ks, ys):
            g.setdefault(k, []).append(v)
        g = {k: v for k, v in g.items() if len(v) >= 2}
        n, a = sum(map(len, g.values())), len(g)
        if a < 3 or n <= a:
            return None
        gm = sum(map(sum, g.values())) / n
        msb = sum(len(v) * (statistics.mean(v) - gm) ** 2 for v in g.values()) / (a - 1)
        msw = sum(sum((x - statistics.mean(v)) ** 2 for x in v) for v in g.values()) / (n - a)
        return (msb - msw) / ((n - sum(len(v) ** 2 for v in g.values()) / n) / (a - 1))
    obs = comp(ys)
    if obs is None:
        return {'note': 'too few named videos'}
    rnd, ge = random.Random(1), 0
    for _ in range(200):
        rnd.shuffle(ys)
        ge += comp(ys) >= obs
    return {'named_videos': len(ks), 'topics': len(set(ks)), 'between_topic_sd_log': round(math.sqrt(max(obs, 0)), 3),
            'permutation_p': round(ge / 200, 3), 'reading': 'p > 0.05: topic identity explains no measurable share of views'}


def backtest(rows, topics, krf):
    """Leave-one-channel-out: the held-out channel's videos are predicted from the other channels only."""
    chans = sorted({r[0] for r in rows})
    pred, act, named, per = [], [], [], {}
    for c in chans:
        Xtr, ytr = train_set(rows, topics, krf, hold=c)
        if len(Xtr) < 100:
            continue
        f, _ = ridge(Xtr, ytr, [1.0] * len(Xtr))
        fold = Fold(rows, topics, krf, exclude=(c,))
        mine = [r for r in rows if r[0] == c]
        p = [f(fold.x(r[1], r[3]['tok'], form(r[3]['t'], r[3]['d']))) for r in mine]
        pred += p
        act += [r[2] for r in mine]
        named += [bool(r[1]) for r in mine]
        per[c] = {'n': len(mine), 'spearman': spearman(p, [r[2] for r in mine])}
    if len(pred) < 200:
        return {'n_videos': len(pred), 'note': 'not enough market rows'}, 2.0
    lb = math.log(BREAK)
    order = sorted(range(len(pred)), key=lambda i: -pred[i])
    k = len(order) // 5
    rate = lambda idx: round(sum(act[i] >= lb for i in idx) / max(len(idx), 1), 3)
    nm = [i for i in range(len(pred)) if named[i]]
    resid = [a - p for a, p in zip(act, pred)]
    sig_named = statistics.pstdev([resid[i] for i in nm]) if len(nm) > 30 else statistics.pstdev(resid)
    return {'method': 'leave-one-channel-out over reference Shorts; target = log(views / rolling channel median)',
            'n_videos': len(pred), 'n_channels': len(per), 'spearman_all': spearman(pred, act),
            'breakout_base_rate': rate(range(len(pred))), 'breakout_rate_top_quintile': rate(order[:k]),
            'breakout_rate_bottom_quintile': rate(order[-k:]),
            'named_procedure_videos': {'n': len(nm), 'breakout_rate': rate(nm), 'breakout_rate_other_videos': rate([i for i in range(len(pred)) if not named[i]]),
                                       'spearman_within': spearman([pred[i] for i in nm], [act[i] for i in nm])},
            'topic_signal': topic_signal(rows), 'mae_log': round(statistics.mean(abs(x) for x in resid), 3),
            'sigma_log_named': round(sig_named, 3), 'per_channel': per}, sig_named


# ---------- first second (hook) ----------
FS = ('bright', 'sat', 'red', 'detail', 'motion05', 'motion1', 'motion2', 'loud1')
FS_DOC = {'bright': 'mean brightness of frame 0 (0-1)', 'sat': 'mean colour saturation of frame 0', 'red': 'share of red/flesh pixels in frame 0',
          'detail': 'edge density of frame 0', 'motion05': 'pixel change 0.0->0.5 s', 'motion1': 'pixel change 0.0->1.0 s',
          'motion2': 'pixel change 0.0->2.0 s', 'loud1': 'mean audio level of the first second (0 = silent, 1 = 0 dB)'}


def fs_extract(path):
    """First-second features of a local video file: 5 frames at 2 fps scaled to 36x64, plus first-second loudness."""
    try:
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-vf', 'fps=2,scale=36:64', '-frames:v', '5', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                             capture_output=True, timeout=90).stdout
        au = subprocess.run(['ffmpeg', '-hide_banner', '-t', '1', '-i', str(path), '-vn', '-af', 'volumedetect', '-f', 'null', '-'], capture_output=True, timeout=90).stderr.decode('utf-8', 'replace')
    except (OSError, subprocess.SubprocessError):
        return None
    n = 36 * 64 * 3
    fr = [raw[i * n:(i + 1) * n] for i in range(len(raw) // n)]
    if len(fr) < 3:
        return None
    f0 = fr[0]
    px = [(f0[i], f0[i + 1], f0[i + 2]) for i in range(0, n, 3)]
    luma = [(r * 3 + g * 6 + b) / 10 for r, g, b in px]
    diff = lambda a, b: sum(abs(x - y) for x, y in zip(a, b)) / n / 255
    m = re.search(r'mean_volume: (-?[\d.]+) dB', au)
    return {'bright': round(sum(luma) / len(luma) / 255, 4), 'sat': round(sum(max(p) - min(p) for p in px) / len(px) / 255, 4),
            'red': round(sum(1 for r, g, b in px if r > 60 and r > 1.3 * g and r > 1.3 * b) / len(px), 4),
            'detail': round(sum(abs(luma[i] - luma[i - 1]) for i in range(1, len(luma)) if i % 36) / len(luma) / 255, 4),
            'motion05': round(diff(f0, fr[1]), 4), 'motion1': round(diff(f0, fr[2]), 4), 'motion2': round(diff(f0, fr[min(4, len(fr) - 1)]), 4),
            'loud1': round(max(0.0, 1 + max(float(m.group(1)), -60) / 60), 4) if m else 0.0}


def fs_fetch(vid):
    """Download the first 3 s of a public Short at the lowest resolution, measure it, delete it. Nothing is kept or redistributed."""
    tmp = D / 'fs_tmp'
    tmp.mkdir(parents=True, exist_ok=True)
    out = tmp / f'{vid}.mp4'
    try:
        subprocess.run(['nice', '-n', '19', 'yt-dlp', '-q', '--no-warnings', '-f', 'worstvideo[height>=240][vcodec^=avc1]+worstaudio/worstvideo[height>=240]+worstaudio/worst',
                        '--download-sections', '*0-3', '--merge-output-format', 'mp4', '-o', str(out), f'https://www.youtube.com/shorts/{vid}'],
                       capture_output=True, timeout=120)
        return fs_extract(out) if out.exists() else None
    except (OSError, subprocess.SubprocessError):
        return None
    finally:
        for f in tmp.glob(f'{vid}*'):
            f.unlink()


def fs_collect(refs, own, limit):
    """Measure up to `limit` more reference Shorts, the same number from every channel, in a fixed pseudo-random order; own videos always."""
    fs = jload(D / 'fs.json', {})
    order = {c: sorted((v['id'] for v, _ in lifts(vids)), key=lambda i: hashlib.sha1(i.encode()).hexdigest()) for c, vids in refs.items()}
    todo = [i for i in own if i not in fs]
    depth = 0
    while len(todo) < limit + len([i for i in own if i not in fs]) and any(depth < len(o) for o in order.values()):
        todo += [o[depth] for o in order.values() if depth < len(o) and o[depth] not in fs]
        depth += 1
    done = 0
    for vid in todo[:limit + 5]:
        got = fs_fetch(vid)
        fs[vid] = got or {'err': TODAY}
        done += bool(got)
        if done % 10 == 0:
            jdump(D / 'fs.json', fs)
    jdump(D / 'fs.json', fs)
    return done


def fs_model(rows):
    """What the first second says about lift, from the reference Shorts measured so far."""
    fs = jload(D / 'fs.json', {})
    data = [(r[0], r[2], [fs[r[3]['id']][k] for k in FS]) for r in rows if fs.get(r[3]['id'], {}).get('bright') is not None]
    out = {'n_videos': len(data), 'n_channels': len({d[0] for d in data}), 'features': FS_DOC, 'applied_to_predictions': False}
    if len(data) < 60:
        out['note'] = 'fewer than 60 measured reference videos'
        return out, (lambda x: 0.0)
    pred, act = [], []
    for c in sorted({d[0] for d in data}):
        tr_ = [d for d in data if d[0] != c]
        g, _ = ridge([d[2] for d in tr_], [d[1] for d in tr_], [1.0] * len(tr_), FS)
        pred += [g(d[2]) for d in data if d[0] == c]
        act += [d[1] for d in data if d[0] == c]
    g, beta = ridge([d[2] for d in data], [d[1] for d in data], [1.0] * len(data), FS)
    centre = statistics.mean(g(d[2]) for d in data)
    out.update(spearman_loco=spearman(pred, act), weights_standardised=beta)
    lev = {}
    for j, k in enumerate(FS):
        diffs = []
        for c in sorted({d[0] for d in data}):
            mine = [d for d in data if d[0] == c]
            if len(mine) < 16:
                continue
            med = statistics.median(d[2][j] for d in mine)
            hi, lo = [d[1] for d in mine if d[2][j] > med], [d[1] for d in mine if d[2][j] <= med]
            if len(hi) >= 6 and len(lo) >= 6:
                diffs.append(statistics.mean(hi) - statistics.mean(lo))
        if diffs:
            m = statistics.mean(diffs)
            agree = sum((d > 0) == (m > 0) for d in diffs) / len(diffs)
            lev[k] = {'channels': len(diffs), 'lift_x_high_vs_low': round(math.exp(m), 2), 'sign_agreement': round(agree, 2),
                      'verdict': ('higher is better' if m > 0 else 'lower is better') if len(diffs) >= 6 and agree >= 0.7 else 'no reliable effect'}
    cut = sorted(d[1] for d in data)
    top, bot = [d for d in data if d[1] >= cut[len(cut) * 3 // 4]], [d for d in data if d[1] <= cut[len(cut) // 4]]
    out.update(levers=lev, median_top_quartile={k: round(statistics.median(d[2][j] for d in top), 4) for j, k in enumerate(FS)},
               median_bottom_quartile={k: round(statistics.median(d[2][j] for d in bot), 4) for j, k in enumerate(FS)})
    ok = len(data) >= 200 and (out['spearman_loco'] or 0) > 0.05
    out['applied_to_predictions'] = ok
    out['rule'] = 'the first-second term is added to predictions only with 200+ measured videos and leave-one-channel-out Spearman above 0.05'
    return out, ((lambda x: g(x) - centre) if ok else (lambda x: 0.0))


def episode_media(d, up):
    """(duration_s, source, video file or None). Order: master/final file, production audio metadata, stated override, newest draft, episode.json."""
    vids = sorted((f for f in list(d.glob('*.mp4')) + list(d.glob('production/*.mp4')) if '_small' not in f.name), key=lambda f: f.stat().st_mtime)
    master = [f for f in vids if re.search('master|final', f.name, re.I)]
    probe = lambda f: float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)], capture_output=True, timeout=30).stdout.decode().strip() or 0)
    newest = vids[-1] if vids else None
    try:
        if master:
            return round(probe(master[-1]), 2), f'file {master[-1].name}', master[-1]
        am = jload(d / 'production' / 'audio_metrics.json')
        if am and am.get('samples') and am.get('sample_rate'):
            return round(am['samples'] / am['sample_rate'], 2), 'production/audio_metrics.json (master audio)', newest
        if up.get('duration_s'):
            return up['duration_s'], 'config upcoming.duration_s', newest
        if newest:
            return round(probe(newest), 2), f'file {newest.name} (draft)', newest
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return (jload(d / 'episode.json', {}) or {}).get('duration') or 30, 'episode.json', newest


def levers(rows):
    """Market evidence per form choice: mean lift difference inside each channel, then across channels.
    A lever is 'reliable' only when >= 70% of channels agree on the sign and >= 6 channels have both sides."""
    tests = {'duration <= 25 s (vs longer)': lambda v: v['d'] <= 25, 'duration 26-40 s (vs other)': lambda v: 25 < v['d'] <= 40,
             'duration > 60 s (vs shorter)': lambda v: v['d'] > 60, 'title has a number': lambda v: bool(form(v['t'], v['d'])[3]),
             'title is a question': lambda v: '?' in v['t'], 'title has a process word (과정/수술/removal/how..works)': lambda v: bool(form(v['t'], v['d'])[5]),
             'title has emoji': lambda v: bool(form(v['t'], v['d'])[6]), 'no hashtags in title': lambda v: '#' not in v['t'],
             '3+ hashtags in title': lambda v: v['t'].count('#') >= 3, 'bare title <= 25 chars': lambda v: form(v['t'], v['d'])[1] * 40 <= 25,
             'title names a known procedure': None}
    out = {}
    for name, fn in tests.items():
        diffs, n_yes = [], 0
        for c in sorted({r[0] for r in rows}):
            yes = [r[2] for r in rows if r[0] == c and (bool(r[1]) if fn is None else fn(r[3]))]
            no = [r[2] for r in rows if r[0] == c and not (bool(r[1]) if fn is None else fn(r[3]))]
            if len(yes) >= 8 and len(no) >= 8:
                diffs.append(statistics.mean(yes) - statistics.mean(no))
                n_yes += len(yes)
        if not diffs:
            out[name] = {'channels': 0, 'verdict': 'no data'}
            continue
        m = statistics.mean(diffs)
        agree = sum((d > 0) == (m > 0) for d in diffs) / len(diffs)
        ok = len(diffs) >= 6 and agree >= 0.7
        out[name] = {'channels': len(diffs), 'videos_with': n_yes, 'lift_x': round(math.exp(m), 2), 'sign_agreement': round(agree, 2),
                     'verdict': ('do' if m > 0 else 'avoid') if ok else 'no reliable effect'}
    return out


def own_outcomes(cfg, own_rows):
    """Attach engaged share (1 - swipe-away), average view %, subscribers and retention from the channel's own analytics.
    Raises (anatomy_perf.Unusable is a RuntimeError) when the newest pull is missing, old, failed or lacks a video it should cover."""
    sc = jload(cfg['scores_json'], [])
    sc = {x['video_id']: x for x in (sc if isinstance(sc, list) else sc.get('rows', [])) if isinstance(x, dict) and x.get('video_id')}
    kst = dt.timezone(dt.timedelta(hours=9))
    for o in own_rows:
        o['slot_kst'] = dt.datetime.fromisoformat(o['published'].replace('Z', '+00:00')).astimezone(kst).hour
        o['slot_kst'] = 'noon' if o['slot_kst'] < 15 else 'evening'
        if o['id'] in sc:
            o['views_48h'], o['retention'] = sc[o['id']].get('views_48h'), sc[o['id']].get('retention')
    spec = importlib.util.spec_from_file_location('anatomy_perf', cfg['perf_module'])
    perf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(perf)
    data = perf.load(cfg['analytics_dir'])
    by = {v['id']: v for v in data['videos'] if v['measured']}
    for o in own_rows:
        v = by.get(o['id'])
        if v:
            o.update(engaged_share=round(v['engaged_share'], 4), avg_view_pct=v['avg_view_pct'], analytics_views=v['views'],
                     subs_gained=v['subs_gained'], subs_lost=v['subs_lost'], subs_per_1k=round(v['subs_per_1k'], 3))
    return data


def own_levers(meas):
    """What our own uploads say about each choice. Reported only with >= 3 videos on each side; otherwise it says how many are missing."""
    tests = {'noon slot (vs evening)': lambda o: o['slot_kst'] == 'noon', 'duration <= 25 s': lambda o: (o.get('dur') or 99) <= 25,
             'title has a process word': lambda o: bool(FMT.search(re.sub(r'#\S+', '', o['title']))), 'dental topic': lambda o: bool(DENTAL.search(o['topic'])),
             'hashtags in title': lambda o: '#' in o['title']}
    out = {}
    for name, fn in tests.items():
        yes, no = [o for o in meas if fn(o)], [o for o in meas if not fn(o)]
        if len(yes) < 3 or len(no) < 3:
            out[name] = {'n_with': len(yes), 'n_without': len(no), 'verdict': f'insufficient: need 3 per side, have {len(yes)}/{len(no)}'}
            continue
        e = lambda g, x='engaged_share': [o[x] for o in g if o.get(x) is not None]
        diff = lambda x, nd: round(statistics.mean(e(yes, x)) - statistics.mean(e(no, x)), nd) if e(yes, x) and e(no, x) else None
        out[name] = {'n_with': len(yes), 'n_without': len(no),
                     'views_x': round(statistics.median(o['views'] for o in yes) / statistics.median(o['views'] for o in no), 2),
                     'engaged_share_diff': diff('engaged_share', 3), 'avg_view_pct_diff': diff('avg_view_pct', 1),
                     'subs_per_1k_diff': diff('subs_per_1k', 2),
                     'verdict': 'measured on own uploads; small n'}
    return out


def own_posterior(obs, sigma):
    """obs: [(m, log_views)]. Prior a ~ N(median(log views - m), 0.7^2), s ~ N(1, 0.5^2). Returns (a, s).
    The prior centre makes own videos right on average: the lift every named procedure gets is already in own views."""
    a0 = statistics.median(y - m for m, y in obs) if obs else math.log(1500)
    p = [[1 / 0.49, 0.0], [0.0, 1 / 0.25]]
    h = [a0 / 0.49, 1.0 / 0.25]
    for m, y in obs:
        p[0][0] += 1 / sigma ** 2
        p[0][1] += m / sigma ** 2
        p[1][0] += m / sigma ** 2
        p[1][1] += m * m / sigma ** 2
        h[0] += y / sigma ** 2
        h[1] += m * y / sigma ** 2
    det = p[0][0] * p[1][1] - p[0][1] * p[1][0]
    return (p[1][1] * h[0] - p[0][1] * h[1]) / det, (p[0][0] * h[1] - p[1][0] * h[0]) / det


def phi(z):
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


# ---------- cycle ----------
def run(argv):
    global BUDGET
    opt = lambda name, d: int(argv[argv.index(name) + 1]) if name in argv else d
    cfg = jload(HERE / 'config.json')
    topics = jload(HERE / 'topics.json')
    last = [x for x in ((D / 'runs.jsonl').read_text().splitlines() if (D / 'runs.jsonl').exists() else []) if '"offline": true' not in x][-1:]
    if not argv and last and (NOW - dt.datetime.fromisoformat(json.loads(last[0])['ts'].replace('Z', '+00:00'))).total_seconds() < 12 * 3600:
        return log('skip: a cycle already ran in the last 12 h (pass any flag to force)')
    BUDGET = cfg['quota_budget_per_run']
    n_kr, n_disc = opt('--kr', cfg['kr_searches_per_run']), opt('--disc', cfg['discovery_searches_per_run'])
    offline = '--offline' in argv
    full = '--full' in argv or dt.date.today().weekday() == 0 or not list(D.glob('ch_*.json'))
    notes = []
    D.mkdir(exist_ok=True)

    # 1. pull own + reference channels
    refs = {}
    for cid in [cfg['own']] + list(cfg['refs']):
        try:
            if not offline:
                pull_channel(cid, full or cid == cfg['own'])
        except Quota as e:
            notes.append(f'pull stopped: {e}')
            offline = True
        except Exception as e:
            notes.append(f'pull {cid} failed: {e}')
        got = jload(D / f'ch_{cid}.json', {})
        if cid != cfg['own']:
            refs[cid] = got
    own = jload(D / f'ch_{cfg["own"]}.json', {})
    with open(D / 'own_snap.jsonl', 'a') as fh:
        for vid, v in own.items():
            fh.write(json.dumps({'date': TODAY, 'id': vid, 'views': v['v']}) + '\n')

    # 2. discover topics: reference titles (lift known) + generic discovery searches (recent high-view Shorts)
    rx = compile_topics(topics)
    cand = {}

    def add(title, score):
        for key, pat in phrases(title):
            c = cand.setdefault(key, {'re': pat, 'score': 0.0, 'n': 0, 'ex': title})
            c['score'] += max(score, 0)
            c['n'] += 1

    for vids in refs.values():
        for v, lift in lifts(vids):
            add(v['t'], lift)
    seen_ch = {}
    if not offline:
        qs = cfg['discovery_queries']
        start = dt.date.today().toordinal() * n_disc
        for i in range(n_disc):
            q = qs[(start + i) % len(qs)]
            try:
                after = (NOW - dt.timedelta(days=180)).strftime('%Y-%m-%dT00:00:00Z')
                s = api('search', part='id', q=q, type='video', videoDuration='short', order='viewCount', publishedAfter=after, maxResults=50)
                for v in video_rows([x['id']['videoId'] for x in s.get('items', [])]).values():
                    if AD.search(v['t']):
                        continue
                    hit = phrases(v['t'])
                    if hit:
                        add(v['t'], math.log10(max(v['v'], 1)) - 5)       # >= 1M views scores 1+, 100k scores 0
                        seen_ch[v['ch']] = seen_ch.get(v['ch'], 0) + 1
            except Quota as e:
                notes.append(f'discovery stopped: {e}')
                break
            except Exception as e:
                notes.append(f'discovery "{q}" failed: {e}')
    added = discover(topics, cfg, cand, opt('--new', cfg['new_topics_per_run'])) if not offline else []
    new_refs = [c for c, n in sorted(seen_ch.items(), key=lambda kv: -kv[1]) if n >= 3 and c not in cfg['refs'] and c != cfg['own']][:1]
    if new_refs and len(cfg['refs']) < cfg['max_refs']:
        cfg['refs'][new_refs[0]] = f'auto {TODAY}'
        jdump(HERE / 'config.json', cfg)
        notes.append(f'new reference channel {new_refs[0]} (pulled next run)')
    jdump(HERE / 'topics.json', topics)
    rx = compile_topics(topics)
    blocked = re.compile(cfg['blocked'], re.I)

    # 3. KR search for the stalest topics, strongest market evidence first
    rows = market_rows(refs, rx)
    st = Fold(rows, topics, {}).top
    if not offline:
        def stale(k):
            f = jload(kr_path(k))
            return (dt.date.today() - dt.date.fromisoformat(f['date'])).days if f else 999
        todo = sorted([k for k in topics if not blocked.search(k + topics[k]['re']) and stale(k) > cfg['kr_ttl_days']],
                      key=lambda k: (-bool(re.search('[가-힣]', topics[k]['q'])), -(stale(k) == 999), -(st[k]['n'] if k in st else 0)))[:n_kr]
        for k in todo:
            try:
                kr_search(k, topics[k])
            except Quota as e:
                notes.append(f'kr search stopped: {e}')
                break
            except Exception as e:
                notes.append(f'kr search {k} failed: {e}')
    krf = {k: f for k in topics if (f := kr_feat(k))}
    cn_meta = cn_load()

    # 4. back-test, then fit on all market rows + own measured rows
    bt, sigma = backtest(rows, topics, krf)
    X, y = train_set(rows, topics, krf)
    f, beta = ridge(X, y, [1.0] * len(X))
    fold = Fold(rows, topics, krf)
    own_rows = []
    for vid, v in own.items():
        ks = [k for k, r in rx.items() if r.search(text_of(v))]
        if ks:
            own_rows.append({'id': vid, 'topic': ks[0], 'title': v['t'], 'published': v['p'], 'views': v['v'], 'age_d': round(age_days(v), 1), 'dur': v['d']})
    try:
        perf, failure = own_outcomes(cfg, own_rows), None
    except (RuntimeError, OSError, KeyError) as e:                         # written into every output, and the run exits non-zero
        perf, failure = None, f'ANALYTICS FAILURE: {type(e).__name__}: {e}'
        notes.append(failure)
    meas = [o for o in own_rows if o['age_d'] >= OWN_AGE and o['views'] > 0]
    a, s = own_posterior([(f(fold.x(o['topic'], None, form(o['title'], o['dur']))), math.log(o['views'])) for o in meas], sigma)
    if meas:                                                             # second pass: own errors move the weights too
        f, beta = ridge(X + [fold.x(o['topic'], None, form(o['title'], o['dur'])) for o in meas], y + [math.log(o['views']) - a for o in meas],
                        [1.0] * len(X) + [W_OWN] * len(meas))
        a, s = own_posterior([(f(fold.x(o['topic'], None, form(o['title'], o['dur']))), math.log(o['views'])) for o in meas], sigma)
    own_med = statistics.median(o['views'] for o in meas) if meas else math.exp(a)

    # 5. predictions for every topic; ranking excludes blocked topics, topics already made, and topics without evidence
    made = {o['topic'] for o in own_rows} | set(cfg.get('in_production', []))
    best = {}
    for cid, k, lift, v in rows:
        if k and (k not in best or v['v'] > best[k][1]['v']):
            best[k] = (cid, v)
    preds = {}
    for k in topics:
        if blocked.search(k + topics[k]['re']):
            continue
        m = f(fold.x(k))
        mu = a + s * m
        e = st.get(k)
        kf = krf.get(k)
        preds[k] = {'m': round(m, 3), 'pred_views': round(math.exp(mu)), 'lo': round(math.exp(mu - sigma)), 'hi': round(math.exp(mu + sigma)),
                    'p_breakout': round(1 - phi((math.log(BREAK * own_med) - mu) / sigma), 3),
                    'ref_n': e['n'] if e else 0, 'ref_channels': len(e['chs']) if e else 0,
                    'ref_geomean_lift_x': round(math.exp(e['sum'] / e['n']), 2) if e else None,
                    'ref_breakouts': e['brk'] if e else 0,
                    'ref_best': {'title': best[k][1]['t'][:50], 'views': best[k][1]['v'], 'id': best[k][1]['id']} if k in best else None,
                    'kr_clean_n': kf['n_clean'] if kf else None, 'kr_median_views': kf['med'] if kf else None,
                    'kr_ads_dropped': kf['dropped_ad'] if kf else None,
                    'kr_top': {'title': kf['top']['t'], 'views': kf['top']['v'], 'id': kf['top']['id']} if kf and kf['top'] else None,
                    'cn_n': CNF[k]['n'] if k in CNF else None, 'cn_median_likes': CNF[k]['med'] if k in CNF else None,
                    'cn_100k': CNF[k]['n_100k'] if k in CNF else None, 'cn_median_length_s': CNF[k]['median_length_s'] if k in CNF else None,
                    'cn_top': {x: CNF[k]['top'][x] for x in ('title', 'likes', 'length_s', 'hook', 'url', 'platform')} if k in CNF else None,
                    'src': topics[k]['src']}
    # evidence floor, not a model claim: 3+ reference videos in 2+ channels, or 3+ clean KR Shorts, or 3+ CN animation videos
    rankable = [k for k, p in preds.items() if k not in made and ((p['ref_n'] >= 3 and p['ref_channels'] >= 2) or (p['kr_clean_n'] or 0) >= 3
                                                                  or (p['cn_n'] or 0) >= 3)]
    ranking = sorted(rankable, key=lambda k: -preds[k]['m'])

    if not offline and cfg.get('fs_per_run'):
        try:
            notes.append(f'first-second: measured {fs_collect(refs, own, opt("--fs", cfg["fs_per_run"]))} more videos')
        except Exception as e:
            notes.append(f'first-second collection failed: {e}')
    fsm, fsg = fs_model(rows)
    fsc = jload(D / 'fs.json', {})
    for o in own_rows:
        if fsc.get(o['id'], {}).get('bright') is not None:
            o['first_second'] = fsc[o['id']]

    # 5b. upcoming episodes: a scored prediction for the planned title/length/slot, and a brief of concrete choices
    lev, es = levers(rows), [o['engaged_share'] for o in meas if o.get('engaged_share') is not None]
    olev = own_levers(meas)
    eng_mu, eng_sd = (statistics.mean(es) if es else 0.41), (max(statistics.pstdev(es), 0.05) if len(es) >= 3 else 0.08)
    slots = [o['slot_kst'] for o in own_rows] + [('noon' if u.get('slot', '')[11:13] < '15' else 'evening') for u in cfg.get('upcoming', [])]
    eps = {}
    for d in sorted(Path(cfg['episodes_dir']).glob(cfg['episodes_glob'])):
        try:
            title = (d / 'description.txt').read_text().splitlines()[0].strip()
        except (OSError, IndexError):
            t = (jload(d / 'episode.json', {}) or {}).get('title') or ''      # a new episode has no description yet
            title = ' '.join(x if isinstance(x, str) else str(x.get('text', '')) for x in t) if isinstance(t, list) else str(t)
        k = next((k for k, r in rx.items() if r.search(title.lower())), None)
        if not title or not k or k in {o['topic'] for o in own_rows} or blocked.search(k + topics[k]['re']):
            continue
        up = next((u for u in cfg.get('upcoming', []) if u['topic'] == k), {})
        dur, dur_src, media = episode_media(d, up)
        efs = fs_extract(media) if media else None
        fs_term = fsg([efs[x] for x in FS]) if efs else 0.0
        pv = lambda t, du: math.exp(a + s * (f(fold.x(k, None, form(t, du))) + fs_term))
        base_v = pv(title, dur)
        mu = math.log(base_v)
        tags = ' ' + ' '.join(re.findall(r'#\S+', title))
        variants = {t: round(pv(t, dur) / base_v, 2) for t in [f'{k} 과정' + tags, f'{k} 과정', f'{k} 수술 과정' + tags, f'{k}, 몸속에서 생기는 일' + tags,
                                                               f'{k} 과정 {dur}초' + tags, f'{k}은 어떻게 할까?' + tags] if t != title}
        best_t = max(variants, key=variants.get)
        durs = {du: round(pv(title, du) / base_v, 2) for du in (15, 20, 30, 45) if du != dur}
        eps[d.name] = {'topic': k, 'title': title, 'duration_s': dur, 'duration_source': dur_src, 'slot': up.get('slot'), 'pred_views': round(base_v),
                       'lo': round(math.exp(mu - sigma)), 'hi': round(math.exp(mu + sigma)),
                       'p_breakout': round(1 - phi((math.log(BREAK * own_med) - mu) / sigma), 3),
                       'pred_engaged_share': round(eng_mu, 3), 'engaged_sd': round(eng_sd, 3),
                       'choices': {
                           'title': {'planned': title, 'best_variant': best_t, 'model_gain_x': variants[best_t], 'all': variants,
                                     'act': 'switch' if variants[best_t] >= 1.1 else 'keep planned (gain under 10%)'},
                           'duration': {'planned_s': dur, 'model_gain_x_by_length': durs,
                                        'market_levers': {n: v for n, v in lev.items() if n.startswith('duration')}},
                           'slot': {'planned': up.get('slot'), 'act': 'own data cannot rank slots yet; keep noon and evening balanced so they can be compared',
                                    'own_count_incl_planned': {h: slots.count(h) for h in ('noon', 'evening')}},
                           'market_levers': {n: v for n, v in lev.items() if v['verdict'] in ('do', 'avoid')},
                           'own_levers': olev,
                           'first_second': {'measured_on': media.name if media else None, 'yours': efs, 'reference_top_quartile_median': fsm.get('median_top_quartile'),
                                            'reference_bottom_quartile_median': fsm.get('median_bottom_quartile'),
                                            'reliable_levers': {x: v for x, v in fsm.get('levers', {}).items() if v['verdict'] != 'no reliable effect'},
                                            'in_prediction': fsm['applied_to_predictions'], 'model_term_x': round(math.exp(s * fs_term), 2)}}}
        try:
            jdump(d / 'BRIEF.json', eps[d.name])                           # the read path for production: the episode's own folder
        except OSError as e:
            notes.append(f'brief not written to {d.name}: {e}')
        jdump(HERE / 'briefs' / f'{d.name}.json', eps[d.name])

    # 6. score earlier logged predictions against own measured videos (forward accuracy)
    logp = HERE / 'predictions.jsonl'
    hist = [json.loads(line) for line in logp.read_text().splitlines()] if logp.exists() else []
    fwd = []
    for o in meas:
        prior = [h for h in hist if h['ts'] < o['published'] and o['topic'] in h['preds']]
        if not prior:
            o['forward'] = None
            continue
        p = prior[-1]['preds'][o['topic']]
        p = next((e for e in prior[-1].get('episodes', {}).values() if e['topic'] == o['topic']), p)   # title-specific when logged
        others = [x['views'] for x in meas if x['id'] != o['id']]
        o['forward'] = {'predicted_at': prior[-1]['ts'], 'pred_views': p['pred_views'], 'p_breakout': p['p_breakout'],
                        'log_error': round(math.log(o['views'] / p['pred_views']), 3),
                        'broke_out': bool(others and o['views'] >= BREAK * statistics.median(others)),
                        'engaged_error': round(o['engaged_share'] - p['pred_engaged_share'], 3) if o.get('engaged_share') is not None and p.get('pred_engaged_share') else None}
        fwd.append(o)
    forward = {'n': len(fwd), 'note': 'only videos published after a logged prediction count'}
    if fwd:
        forward.update({'mae_log': round(statistics.mean(abs(o['forward']['log_error']) for o in fwd), 3),
                        'breakouts': sum(o['forward']['broke_out'] for o in fwd),
                        'expected_breakouts': round(sum(o['forward']['p_breakout'] for o in fwd), 2),
                        'spearman': spearman([o['forward']['pred_views'] for o in fwd], [o['views'] for o in fwd]),
                        'engaged_mae': (lambda e: round(statistics.mean(e), 3) if e else None)([abs(o['forward']['engaged_error']) for o in fwd if o['forward']['engaged_error'] is not None])})
    with open(logp, 'a') as fh:
        fh.write(json.dumps({'ts': NOW.strftime('%Y-%m-%dT%H:%M:%SZ'), 'sigma': round(sigma, 3), 'a': round(a, 3), 's': round(s, 3),
                             'episodes': {n: {x: e[x] for x in ('topic', 'title', 'duration_s', 'duration_source', 'slot', 'pred_views', 'p_breakout', 'pred_engaged_share')} for n, e in eps.items()},
                             'preds': {k: {'pred_views': p['pred_views'], 'p_breakout': p['p_breakout'], 'm': p['m']} for k, p in preds.items()}},
                            ensure_ascii=False) + '\n')

    # 7. outputs
    model = {'weights_standardised': beta, 'own_intercept_views': round(math.exp(a)), 'own_slope': round(s, 3), 'sigma_log': round(sigma, 3),
             'own_median_views': round(own_med), 'own_measured': len(meas), 'market_videos': len(rows), 'named_videos': sum(1 for r in rows if r[1]), 'topics': len(topics),
             'cn_topics': len(CNF), 'cn_items': cn_meta.get('animation_items', 0)}
    jdump(HERE / 'accuracy.json', {'date': TODAY, 'backtest_market': bt, 'forward_own': forward, 'own_videos': own_rows, 'model': model,
                                   'levers_market': lev, 'levers_own': olev, 'first_second': fsm, 'cn': cn_meta})
    subbed = [o for o in meas if o.get('subs_gained') is not None]
    net, seen = sum(o['subs_gained'] - o['subs_lost'] for o in subbed), sum(o['analytics_views'] for o in subbed)
    model.update(own_subs_net=net, own_subs_views=seen, own_subs_per_1k=round(1000 * net / seen, 3) if seen else None, own_subs_videos=len(subbed))
    jdump(HERE / 'ranking_latest.json', {'date': TODAY, 'analytics': failure or {'file': perf['file'], 'through': perf['through']}, 'model': model, 'top': [dict(topic=k, **preds[k]) for k in ranking[:40]],
                                         'made_or_in_production': {k: preds[k] for k in made if k in preds}, 'new_topics': added, 'notes': notes})
    md = [f'# Body Inside topic ranking {TODAY}', '',
          f'own median {model["own_median_views"]} views, breakout = {BREAK:g}x. sigma(log) {model["sigma_log"]}. '
          f'back-test Spearman {bt.get("spearman_all")}, breakout rate top quintile {bt.get("breakout_rate_top_quintile")} vs base {bt.get("breakout_base_rate")}.', '',
          '| # | topic | pred views (68% band) | P(breakout) | ref videos/channels, geo-mean lift, breakouts | best ref video | KR clean n / median | CN n / median likes / top |',
          '|---|---|---|---|---|---|---|---|']
    for i, k in enumerate(ranking[:15], 1):
        p = preds[k]
        rb = p['ref_best']
        md.append(f'| {i} | {k} | {p["pred_views"]} ({p["lo"]}-{p["hi"]}) | {p["p_breakout"]:.0%} | {p["ref_n"]}/{p["ref_channels"]}, '
                  f'{p["ref_geomean_lift_x"]}x, {p["ref_breakouts"]} | {(rb["title"] + " " + format(rb["views"], ",")) if rb else "-"} | '
                  f'{p["kr_clean_n"] if p["kr_clean_n"] is not None else "-"} / {format(int(p["kr_median_views"]), ",") if p["kr_median_views"] else "-"} | '
                  + (f'{p["cn_n"]} / {format(int(p["cn_median_likes"]), ",") if p["cn_median_likes"] else "-"} / {format(p["cn_top"]["likes"], ",")} |' if p['cn_n'] else '- |'))
    if failure:
        md[1:1] = ['', f'**{failure}** Own engaged share, view % and subscribers are missing below.']
    else:
        md[2] += (f' Subscribers: {net:+d} net on {seen} measured views in {len(subbed)} videos'
                  + (f' ({model["own_subs_per_1k"]} per 1k; 1,000 subscribers at that rate = {round(1e6 / model["own_subs_per_1k"]):,} views).' if net > 0 else '.'))
        md += ['', f'## Own results (analytics through {perf["through"]}, {perf["file"]}; views now from the Data API)', '',
               '| video | topic | s | slot | views now | analytics views | engaged | viewed % | subs net | subs / 1k |', '|---|---|---|---|---|---|---|---|---|---|']
        for o in sorted(own_rows, key=lambda o: o['published']):
            g = lambda x, fmt='{}': fmt.format(o[x]) if o.get(x) is not None else 'pending'
            md.append(f'| {o["id"]} | {o["topic"]} | {o["dur"]} | {o["slot_kst"]} | {o["views"]} | {g("analytics_views")} | {g("engaged_share", "{:.1%}")} | '
                      f'{g("avg_view_pct")} | {o["subs_gained"] - o["subs_lost"] if o.get("subs_gained") is not None else "pending"} | {g("subs_per_1k")} |')
        md += ['', f'Own levers need 3 videos on each side; {len(meas)} measured so far, so none of this reorders topics yet: '
               + '; '.join(f'{n} {v.get("n_with")}/{v.get("n_without")}' for n, v in olev.items()) + '.']
    md += ['', '## Upcoming episodes (scored predictions; full choices in briefs/<episode>.json)', '']
    for n, e in eps.items():
        c = e['choices']
        md.append(f'- {n} "{e["title"]}" {e["duration_s"]}s slot {e["slot"] or "-"}: {e["pred_views"]} views ({e["lo"]}-{e["hi"]}), P(breakout) {e["p_breakout"]:.0%}, '
                  f'engaged share {e["pred_engaged_share"]:.0%}. Title: {c["title"]["act"]}' + (f' -> "{c["title"]["best_variant"]}" x{c["title"]["model_gain_x"]}' if c['title']['act'] == 'switch' else '') + '.')
    if cn_meta:
        ln, hk = cn_meta['length_s']['douyin_animation_10k+_likes'], cn_meta['hooks_douyin_animation']
        md += ['', f'## CN evidence (Douyin + Bilibili likes, cn_items.json built {cn_meta["built"]}; signals only, nothing is copied)', '',
               f'- {cn_meta["animation_items"]} animation videos on {len(CNF)} topics from {cn_meta["pages_ok"]} public pages. '
               'Evidence only: not a model feature (too few topics to fit; see tr.py header).',
               f'- Length of Douyin animation videos with 10k+ likes: median {ln["median"]} s over {ln["n"]}; <=30 s {ln["share_<=30s"]}, 31-60 s {ln["share_31-60s"]}, >60 s {ln["share_>60s"]}.',
               '- Caption hook class, median likes (n): ' + '; '.join(f'{h} {int(v["median_likes"]):,} ({v["n"]})' for h, v in hk.items()) + '.',
               '- Access: ' + ' '.join(f'{k}: {v}.' for k, v in cn_meta['access'].items()), f'- Limits: {cn_meta["limits"]}.', '',
               '| CN top video (animation) | topic | likes | s | hook | url |', '|---|---|---|---|---|---|']
        for x in sorted((x for x in (jload(HERE / 'cn_items.json') or {}).get('items', []) if x['animation']), key=lambda x: -x['likes'])[:20]:
            md.append(f'| {x["title"][:28].replace("|", " ")} | {x["topic"]} | {x["likes"]:,} | {x["length_s"]:g} | {x["hook"]} | {x["url"]} |')
    md += ['', '## Market levers (mean lift inside each channel; reliable = 6+ channels, 70%+ same sign)', '']
    md += [f'- {n}: x{v.get("lift_x")} over {v["channels"]} channels, agreement {v.get("sign_agreement")} -> {v["verdict"]}' for n, v in lev.items() if v['channels']]
    (HERE / 'RANKING.md').write_text('\n'.join(md) + '\n')
    with open(D / 'runs.jsonl', 'a') as fh:
        fh.write(json.dumps({'ts': NOW.strftime('%Y-%m-%dT%H:%M:%SZ'), 'offline': '--offline' in argv, 'model': model, 'spearman_all': bt.get('spearman_all'), 'topic_signal': bt.get('topic_signal'), 'forward': forward,
                             'quota_units': used, 'added': added, 'notes': notes, 'top5': ranking[:5]}, ensure_ascii=False) + '\n')
    log(f'ok topics={len(topics)} (+{len(added)}) market_videos={len(rows)} own_measured={len(meas)} units={used} '
        f'spearman_all={bt.get("spearman_all")} notes={len(notes)}')
    for n in notes:
        log('note:', n)
    if failure:
        sys.exit(failure)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'run':
        run(sys.argv[2:])
    elif len(sys.argv) > 2 and sys.argv[1] == 'fs':                       # tr.py fs N: measure N more reference first seconds, nothing else
        _c = jload(HERE / 'config.json')
        log('first-second: measured', fs_collect({c: jload(D / f'ch_{c}.json', {}) for c in _c['refs']}, jload(D / f'ch_{_c["own"]}.json', {}), int(sys.argv[2])))
    else:
        print(__doc__)
