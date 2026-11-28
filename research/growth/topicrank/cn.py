#!/usr/bin/env python3
"""Chinese short-video evidence for the Body Inside topic ranker: likes on medical / surgical 3D-animation videos.

  cn.py collect [--max N]   fetch the seed pages in cn_seeds.json (cached in data/cn_cache), then rebuild cn_items.json
  cn.py build               rebuild cn_items.json from the cache only (no network)

Signals only: topic, likes, length, a hook-pattern label and the public URL. No footage, audio, transcript or full
caption is stored (titles are cut to 40 characters for attribution).

Access rules (same as factory/discover: robots first, one request per host every 2.5 s, no login, no captcha, no
redirect to another host, public pages only). What that leaves reachable on 2026-11-29:
  douyin.com       /shipin/<id> and /zhuanti/<id> keyword pages are server-rendered with like counts -> used.
                   /search, /video/<id>, so.douyin.com and the iesdouyin share page answer with a script challenge or
                   an empty shell -> not used (no challenge solving). m.douyin.com is disallowed by robots.
  xiaohongshu.com  robots.txt: "User-agent: * / Disallow: /" -> not fetched at all.
  bilibili.com     www.bilibili.com/video/<bv> is allowed and carries likes for the video and its related list -> used.
                   search.bilibili.com and api.bilibili.com are disallowed by robots -> not used.
Douyin has no reachable search, so seeds come from a web search engine (cn_seeds.json); coverage follows the seeds.
"""
import json
import re
import statistics
import sys
import time
import urllib.parse
import urllib.robotparser
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE = HERE / 'data' / 'cn_cache'
GAP = 2.5
ALLOWED_HOSTS = {'www.douyin.com', 'www.bilibili.com'}

# our topic key -> Chinese terms (topics.json keys; keys after the blank line are CN-only leads, not in topics.json)
CN = {
    '제왕절개': '剖腹产|剖宫产', '역류성식도염': '反流|胃酸倒流|烧心', '위소매절제': '切胃|袖状胃|缩胃|减重手术', '지방흡입': '吸脂|抽脂',
    '인공관절': '关节置换|人工关节|换膝盖|换髋', '허리디스크': '椎间盘|腰突|椎间孔镜|腰椎(微创)?手术|脊柱内镜', '편도결석': '扁桃体结石',
    '요로결석': '肾结石|输尿管结石|尿结石|尿路结石|碎石|取石', '대상포진': '带状疱疹', '백내장': '白内障', '치질': '痔疮|痔切除|内痔|外痔|混合痔',
    '내성발톱': '甲沟炎|嵌甲|拔甲|指甲内生', '대장내시경': '肠镜|肠息肉|息肉切除', '하지정맥류': '静脉曲张', '족저근막염': '足底筋膜',
    '이석증': '耳石症|耳石复位', '축농증': '鼻窦炎|鼻窦手术|鼻息肉', '통풍': '痛风|尿酸结晶|痛风石', '기관절개술': '气管切开|气切',
    '임플란트': '种植牙|种牙|植牙|种植体', '사랑니': '智齿', '신경치료': '根管治疗|抽神经|杀神经|牙神经', '스케일링': '洗牙|牙结石|洁牙|龈下刮治',
    '라미네이트': '牙贴面|贴面|瓷贴面', '충치': '蛀牙|龋齿|补牙|虫牙|牙洞', '모발이식 수술': '植发|毛发移植', '혈관성형술(스텐트)': '支架|球囊扩张|冠脉介入|PCI',
    '맹장수술': '阑尾', '혈전제거술': '取栓|血栓', '십자인대 수술': '交叉韧带|前叉', '뇌수술(개두술)': '开颅|脑瘤|颅脑手术|脑部手术|颅骨',
    '자궁적출술': '子宫切除|切除子宫', '자궁경부 검사': '阴道镜|宫颈检查|宫颈筛查', '심장 수술': '搭桥|心脏手术|心脏移植|开胸',
    '기관지내시경': '气管镜|支气管镜', '코성형': '隆鼻|鼻综合|鼻整形', '상악동거상술': '上颌窦提升|上颌窦', '심장판막 수술': '瓣膜',
    '전립선 수술': '前列腺(切除|手术|电切|剜除|增生)', '회음부 절개': '侧切|会阴', '결절종 제거': '腱鞘囊肿', '귀지 제거': '耳屎|耵聍|掏耳',
    '관절경 수술': '关节镜', '절골술': '截骨', '발치': '拔牙', '갑상선 수술': '甲状腺(切除|手术|结节消融)', '엄지 관절 수술': '拇指关节',
    '손목터널증후군 수술': '腕管', '회전근개 수술': '肩袖', '유양돌기 절제술': '乳突|胆脂瘤', '신장 절제술': '肾切除|切肾',
    '담낭절제술': '胆囊|胆结石', '신장 이식': '肾移植|换肾', '간이식': '肝移植|换肝', '탈장 수술': '疝气|疝修补|腹股沟疝|脐疝',
    '복수천자': '腹腔穿刺|抽腹水', '교정 수술': '正颌', 'septoplasty': '鼻中隔', '유리체 절제술': '玻璃体切', '양악 수술': '双颌',
    'adenoidectomy': '腺样体',

    '정관수술': '结扎|绝育', '쌍꺼풀 수술': '双眼皮', '시력교정(라식)': '近视手术|全飞秒|半飞秒|激光近视|ICL|晶体植入', '티눈 제거': '鸡眼',
    '골절 수술': '骨折', '무지외반증': '拇外翻|大脚骨', '편도 절제술': '扁桃体', '시험관 시술': '试管婴儿|取卵|胚胎移植', '위내시경': '胃镜',
    '치아 교정': '牙齿矫正|正畸|牙套|矫正全过程', '자연분만': '顺产|分娩|生孩子|自然产', '가슴 성형': '隆胸|假体', '인공와우': '人工耳蜗',
    '치루 수술': '肛瘘|肛周脓肿', '하비갑개 수술': '鼻甲', '뇌출혈 수술': '脑出血|钻孔引流', '눈밑지방 제거': '眼袋', '폐 이식': '肺移植',
    '절단 수술': '截肢', '피지낭종 제거': '皮脂腺囊肿|粉瘤', '중이염 수술': '中耳炎|鼓膜',
}
CN_ONLY_FROM = '정관수술'
BLOCKED = re.compile('包皮|环切|性别重置|变性|阴茎|私密')
FMT = re.compile('3d|三维|动画|演示|模拟|还原|动漫', re.I)
PET = re.compile('狗|猫|犬|宠物|兽医')
HOOKS = (('question', re.compile('为什么|怎么|如何|吗[？?！!，,]|[？?]|你知道|是什么|到底')),
         ('process-promise', re.compile('全过程|全流程|的过程|过程[！!，,#\\s]|是怎么做|怎样做|步骤|一步步')),
         ('shock', re.compile('疼|痛|可怕|头皮发麻|胆小|慎入|恐怖|酸爽|吓|不适|受不了|太狠|遭罪')),
         ('time-promise', re.compile('\\d+ ?秒|[一二三两1-9] ?分钟|一个视频|一条视频|一次看懂|秒懂')),
         ('you-stake', re.compile('你的|你还|千万别|一定要|别再|小心|警惕|看完你|你敢|你会')),
         ('consequence', re.compile('如果不|不治|不拔|不补|拖着|会怎样|会怎么样|后果|下场|越来越')),
         ('format-label', re.compile('^\\W*(3d|三维|动画)', re.I)))


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


def topic_of(text):
    hit = [(m.start(), k) for k, pat in RX.items() if (m := pat.search(text))]
    return min(hit)[1] if hit else None


RX = {k: re.compile(v, re.I) for k, v in CN.items()}


def hook_of(text):
    head = re.sub(r'#\S+|@\S+', ' ', text).strip()[:45] or text[:45]
    return '+'.join(n for n, rx in HOOKS if rx.search(head)) or 'plain-statement'


# ---------- fetch ----------
_robots, _last = {}, {}


def fetch(url):
    """Public page as text, or raises. robots.txt is read once per host and obeyed for an unnamed agent ("*")."""
    from curl_cffi import requests
    host = urllib.parse.urlsplit(url).netloc
    if host not in ALLOWED_HOSTS:
        raise RuntimeError('host not on the allow list')

    def get(u):
        wait = GAP - (time.time() - _last.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        _last[host] = time.time()
        return requests.get(u, impersonate='chrome', timeout=25, allow_redirects=False)

    if host not in _robots:
        r = get(f'https://{host}/robots.txt')
        rp = urllib.robotparser.RobotFileParser()
        if r.status_code == 200 and 'user-agent' in r.text.lower():
            rp.parse(r.text.splitlines())
        elif r.status_code in (404, 410):
            rp.parse([])
        else:
            raise RuntimeError(f'robots.txt unreadable ({r.status_code})')
        _robots[host] = rp
    if not _robots[host].can_fetch('*', url):
        raise RuntimeError('disallowed by robots.txt')
    r = get(url)
    loc = urllib.parse.urljoin(url, r.headers.get('location') or '')
    if r.status_code in (301, 302) and urllib.parse.urlsplit(loc).netloc == host and _robots[host].can_fetch('*', loc):
        r = get(loc)                                                         # one same-host hop (trailing slash); never to another host
    if r.status_code != 200:
        raise RuntimeError(f'http {r.status_code}')
    return r.text


def objects(s, key):
    """Every JSON object in s that starts with {"key": ..."""
    dec, out, i = json.JSONDecoder(), [], 0
    while (i := s.find('{"' + key + '"', i)) >= 0:
        try:
            o, i = dec.raw_decode(s, i)
            out.append(o)
        except ValueError:
            i += 1
    return out


def parse_douyin(html):
    chunks = re.findall(r'self\.__pace_f\.push\(\[1,"(.*?)"\]\)</script>', html, re.S)
    if not chunks:
        raise RuntimeError('no server-rendered data (script challenge or layout change)')
    s = ''.join(json.loads('"' + c + '"') for c in chunks)
    rows = []
    for o in objects(s, 'awemeId') + objects(s, 'itemId'):
        try:
            likes, dur = int(o['diggCount']), float(o['duration'])
        except (KeyError, TypeError, ValueError):
            continue
        rows.append({'p': 'douyin', 'id': str(o.get('itemId') or o.get('awemeId')), 't': str(o.get('text') or ''), 'likes': likes,
                     'dur': round(dur / 1000 if dur > 1000 else dur, 1), 'ts': int(o.get('updateTS') or o.get('updateTs') or 0),
                     'spoken': str(o.get('asrText') or '')[:45]})
    return rows


def parse_bilibili(html):
    m = re.search(r'window\.__INITIAL_STATE__=(\{.*?\});\(function', html, re.S)
    if not m:
        raise RuntimeError('no __INITIAL_STATE__')
    d = json.loads(m.group(1))
    rows = []
    for v in [d.get('videoData') or {}] + list(d.get('related') or []):
        st = v.get('stat') or {}
        if v.get('bvid') and st.get('like') is not None:
            rows.append({'p': 'bilibili', 'id': v['bvid'], 't': str(v.get('title') or ''), 'likes': int(st['like']), 'views': int(st.get('view') or 0),
                         'dur': float(v.get('duration') or 0), 'ts': int(v.get('pubdate') or 0), 'spoken': ''})
    return rows


def collect(limit):
    CACHE.mkdir(parents=True, exist_ok=True)
    seeds = json.loads((HERE / 'cn_seeds.json').read_text())
    logp, done = CACHE / '_fetch_log.json', 0
    flog = json.loads(logp.read_text()) if logp.exists() else {}
    for s in seeds:
        url = s['url']
        name = re.sub(r'\W+', '_', url.split('://')[1]) + '.json'
        if (CACHE / name).exists() or flog.get(url, {}).get('tries', 0) >= 2 or done >= limit:
            continue
        done += 1
        try:
            html = fetch(url)
            rows = parse_bilibili(html) if 'bilibili' in url else parse_douyin(html)
            (CACHE / name).write_text(json.dumps({'url': url, 'date': time.strftime('%Y-%m-%d'), 'rows': rows}, ensure_ascii=False))
            flog[url] = {'ok': len(rows)}
            log('ok', len(rows), url)
        except Exception as e:                                               # recorded, never retried more than twice
            flog[url] = {'err': f'{type(e).__name__}: {e}'[:120], 'tries': flog.get(url, {}).get('tries', 0) + 1}
            log('fail', url, flog[url]['err'])
        logp.write_text(json.dumps(flog, ensure_ascii=False, indent=0))
    return flog


def build():
    best = {}
    for f in sorted(CACHE.glob('*.json')):
        if f.name.startswith('_'):
            continue
        page = json.loads(f.read_text())
        for r in page['rows']:
            t = r['t']
            if BLOCKED.search(t) or PET.search(t):
                continue
            k = topic_of(t)
            if not k or not (0 < r['dur'] <= 600):
                continue
            key = (r['p'], r['id'])
            if key in best and best[key]['likes'] >= r['likes']:
                continue
            url = f'https://www.douyin.com/video/{r["id"]}' if r['p'] == 'douyin' else f'https://www.bilibili.com/video/{r["id"]}'
            best[key] = {'platform': r['p'], 'topic': k, 'cn_only_topic': list(CN).index(k) >= list(CN).index(CN_ONLY_FROM), 'likes': r['likes'],
                         'length_s': r['dur'], 'animation': bool(FMT.search(t)), 'hook': hook_of(t),
                         'spoken_hook': hook_of(r['spoken']) if r.get('spoken') else None, 'title': t[:40], 'url': url,
                         'published': time.strftime('%Y-%m-%d', time.gmtime(r['ts'])) if r['ts'] else None, 'seen': page['date']}
    items = sorted(best.values(), key=lambda x: -x['likes'])
    anim = [x for x in items if x['animation']]

    def med(xs):
        return round(statistics.median(xs), 1) if xs else None

    def by_hook(rows):
        out = {}
        for x in rows:
            for h in x['hook'].split('+'):
                out.setdefault(h, []).append(x['likes'])
        return {h: {'n': len(v), 'median_likes': med(v)} for h, v in sorted(out.items(), key=lambda kv: -statistics.median(kv[1])) if len(v) >= 5}

    top = [x for x in anim if x['platform'] == 'douyin' and x['likes'] >= 10000]
    flog = json.loads((CACHE / '_fetch_log.json').read_text()) if (CACHE / '_fetch_log.json').exists() else {}
    meta = {'built': time.strftime('%Y-%m-%d'), 'items': len(items), 'animation_items': len(anim),
            'by_platform': {p: sum(1 for x in items if x['platform'] == p) for p in ('douyin', 'bilibili')},
            'pages_ok': sum(1 for v in flog.values() if 'ok' in v), 'pages_failed': sum(1 for v in flog.values() if 'err' in v),
            'access': {'douyin': 'keyword pages /shipin and /zhuanti only; search, single-video and share pages need a script challenge (not solved)',
                       'xiaohongshu': 'not fetched: robots.txt disallows every path for unnamed agents',
                       'bilibili': 'video pages (with related list); search and API hosts are disallowed by robots.txt'},
            'limits': 'seed pages come from a web search, so a topic with no seed page reads as "no CN data", not as "no CN demand"; '
                      'likes are lifetime counts on the day seen; hook = caption wording class, the first second of video was not measured',
            'length_s': {'douyin_animation_10k+_likes': {'n': len(top), 'median': med([x['length_s'] for x in top]),
                                                        'share_<=30s': round(sum(x['length_s'] <= 30 for x in top) / len(top), 2) if top else None,
                                                        'share_31-60s': round(sum(30 < x['length_s'] <= 60 for x in top) / len(top), 2) if top else None,
                                                        'share_>60s': round(sum(x['length_s'] > 60 for x in top) / len(top), 2) if top else None},
                         'douyin_animation_all': {'n': sum(1 for x in anim if x['platform'] == 'douyin'),
                                                  'median': med([x['length_s'] for x in anim if x['platform'] == 'douyin'])}},
            'hooks_douyin_animation': by_hook([x for x in anim if x['platform'] == 'douyin'])}
    (HERE / 'cn_items.json').write_text(json.dumps({'meta': meta, 'items': items}, ensure_ascii=False, indent=0) + '\n')
    log(f'cn_items.json: {len(items)} items ({len(anim)} animation), pages ok {meta["pages_ok"]} failed {meta["pages_failed"]}')
    return meta


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] in ('collect', 'build'):
        if sys.argv[1] == 'collect':
            collect(int(sys.argv[sys.argv.index('--max') + 1]) if '--max' in sys.argv else 200)
        print(json.dumps(build(), ensure_ascii=False, indent=1))
    else:
        print(__doc__)
