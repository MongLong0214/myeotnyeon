#!/usr/bin/env python3
"""Analysis -> production loop. Runs after the daily analytics pull (channel/analytics/api_pull.py calls `run`).

  learn.py score   one scores.json row per video that has passed 48 h (+ Analytics lag) and is not scored yet
  learn.py build   rewrite learned.json from scores.json (per channel: top/bottom 3 by engaged share, separating
                   features when n >= 3 per side, verdict from queue.judge)
  learn.py run     score, then build

scores.json rows: video_id, channel, qid, publish_at, analytics ('ok'|'missing'), views_48h, engaged_views_48h,
engaged_share, avg_view_pct, likes_per_1k, retention{25,50,75}, views_public, length_s, features{hook, first_frame,
category, hook_has_number}. Nothing is invented: a value the API did not return is null. A channel without its own
OAuth token (or a failed Analytics call) gets analytics='missing' and only public views, and is retried on the next run.
The 48 h window is the same day-granular approximation as queue.views_48h (publish day + next day, US Pacific).
"""
import datetime as dt
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get('FACTORY_ROOT', HERE.parents[1]))
SCORES = Path(os.environ.get('FACTORY_SCORES', HERE / 'scores.json'))
LEARNED = Path(os.environ.get('FACTORY_LEARNED', HERE / 'learned.json'))
KST = dt.timezone(dt.timedelta(hours=9))
PACIFIC = dt.timezone(dt.timedelta(hours=-8))
LAG_H = 48  # YouTube Analytics lags 1-2 days: score a video only 48 h + LAG_H after publishing
FEATURES = ('first_frame', 'category', 'hook_has_number', 'motion_2s', 'format_version', 'length_bucket')
MIN_SIDE = 3
SEPARATION = 0.6  # a value counts when its share on one side exceeds the other side's by at least this
MIN_VIEWS = 100  # below this the engaged share is noise (a 1-view video reads 100%): not ranked
INSUFFICIENT = 'insufficient data'


def queue_mod():
    spec = importlib.util.spec_from_file_location('factory_ops_queue', HERE / 'queue.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def read_json(p, default=None):
    try:
        return json.loads(Path(p).read_text())
    except FileNotFoundError:
        return default


def write_json(p, data):
    p = Path(p)
    tmp = p.with_name(p.name + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n')
    os.replace(tmp, p)


# ------------------------------------------------------------------ features

def find_spec(qid):
    for p in [ROOT / 'episodes/specs' / f'{qid}.json', *sorted((ROOT / 'episodes/quiz').glob(f'*/*/specs/{qid}.json'))]:
        if p.exists():
            return read_json(p)
    return None


def analytics_features(qid):
    """Hand-measured features of the first 15 videos (channel/analytics/features.json; spec files do not exist for them)."""
    for v in (read_json(ROOT / 'channel/analytics/features.json') or {}).get('videos', []):
        if v.get('qid') == qid:
            return v
    return None


def spec_features(spec, old=None):
    """hook (first caption), first_frame (type), first_frame_desc, motion_2s, category, format_version, hook_has_number.
    Sources, first hit wins: the episode spec (new schema: hook, case.category, first shot scene; old schema: lines[0].shown,
    kind, variant), then features.json (`old`). None where no source has it."""
    spec, old = spec or {}, old or {}
    h2 = old.get('hook_first_2s') or {}
    hook = spec.get('hook')
    hook = ' / '.join(hook) if isinstance(hook, list) else hook
    lines = spec.get('lines') or []
    hook = hook or (lines[0].get('shown') if lines else None) or h2.get('headline')
    shots = next((ln.get('shots') for ln in lines if ln.get('shots')), None) or []
    first_frame = (shots[0].get('scene') if shots else None) or h2.get('format') or spec.get('kind')
    motion = h2.get('motion')
    build = re.match(r'v\d+', Path(old.get('local_video') or '').name)
    topics = old.get('topics') or []
    return dict(hook=hook, first_frame=first_frame, first_frame_desc=h2.get('picture'),
                motion_2s=None if motion is None else ('no' if re.search(r'static|none', motion, re.I) else 'yes'),
                category=(spec.get('case') or {}).get('category') or (topics[0] if topics else None),
                format_version=spec.get('variant') or (build[0] if build else None),
                hook_has_number=bool(re.search(r'\d', hook)) if hook else None)


def length_bucket(length_s):
    return None if length_s is None else ('<25s' if length_s < 25 else '25-35s' if length_s <= 35 else '>35s')


def episode_features(qid, length_s=None):
    return dict(spec_features(find_spec(qid), analytics_features(qid)), length_s=length_s, length_bucket=length_bucket(length_s))


def duration_s(iso):
    m = re.fullmatch(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', iso or '')
    return None if not m else int(m[1] or 0) * 3600 + int(m[2] or 0) * 60 + int(m[3] or 0)


# ------------------------------------------------------------------ scoring (pure)

def retention_at(rows, marks=(0.25, 0.5, 0.75)):
    """rows: [elapsedVideoTimeRatio, audienceWatchRatio]; value at the row closest to each mark."""
    if not rows:
        return {str(int(m * 100)): None for m in marks}
    return {str(int(m * 100)): round(min(rows, key=lambda r: abs(r[0] - m))[1], 4) for m in marks}


def score_row(entry, stats, retention_rows, public, features, now):
    """stats: [views, engagedViews, averageViewPercentage, likes] or None when Analytics gave nothing."""
    row = dict(video_id=entry['video_id'], channel=entry.get('channel', 'myeotnyeon'), qid=entry.get('qid'),
               publish_at=entry.get('publish_at') or entry.get('date'), scored_at=now.isoformat(timespec='seconds'),
               views_public=(public or {}).get('views'), length_s=(public or {}).get('length_s'), features=features)
    if not stats or not stats[0]:
        return dict(row, analytics='missing', views_48h=None, engaged_views_48h=None, engaged_share=None,
                    avg_view_pct=None, likes_per_1k=None, retention=None)
    views, engaged, avg_pct, likes = stats
    return dict(row, analytics='ok', views_48h=int(views), engaged_views_48h=int(engaged),
                engaged_share=round(engaged / views, 4), avg_view_pct=round(avg_pct, 2),
                likes_per_1k=round(likes / views * 1000, 2), retention=retention_at(retention_rows))


def due(entries, scores, now):
    done = {r['video_id'] for r in scores if r.get('analytics') == 'ok'}
    q = queue_mod()
    out = []
    for e in entries:
        at = e.get('publish_at') or e.get('date')
        if (e.get('state') in q.LIVE and e.get('video_id') and at and e['video_id'] not in done
                and q.parse_at(at) + dt.timedelta(hours=48 + LAG_H) <= now):
            out.append(e)
    return out


def merge(scores, new_rows):
    ids = {r['video_id'] for r in new_rows}
    return [r for r in scores if r['video_id'] not in ids] + new_rows


# ------------------------------------------------------------------ learned (pure)

def _sep(top, bottom):
    win, lose, testable = {}, {}, 0
    for f in FEATURES:
        t = [r['features'].get(f) for r in top if r['features'].get(f) is not None]
        b = [r['features'].get(f) for r in bottom if r['features'].get(f) is not None]
        if len(t) < MIN_SIDE or len(b) < MIN_SIDE:
            continue
        testable += 1
        for v in sorted(set(t) | set(b), key=str):
            d = t.count(v) / len(t) - b.count(v) / len(b)
            if d >= SEPARATION:
                win.setdefault(f, []).append(v)
            elif d <= -SEPARATION:
                lose.setdefault(f, []).append(v)
    return win, lose, testable


def _brief(r):
    return dict(video_id=r['video_id'], qid=r['qid'], engaged_share=r['engaged_share'], views_48h=r['views_48h'],
                features=r['features'])


def thirds_diff(ok, top_n=3):
    """Top third vs bottom third by engaged share (ok sorted best first): the top_n feature values whose share differs most.
    Needs >= MIN_SIDE videos with the feature known on each side."""
    k = len(ok) // 3
    top, bot = ok[:k], ok[-k:] if k else []
    out = []
    for f in FEATURES:
        t = [r['features'].get(f) for r in top if r['features'].get(f) is not None]
        b = [r['features'].get(f) for r in bot if r['features'].get(f) is not None]
        if len(t) < MIN_SIDE or len(b) < MIN_SIDE:
            continue
        for v in sorted(set(t) | set(b), key=str):
            d = t.count(v) / len(t) - b.count(v) / len(b)
            out.append(dict(feature=f, value=v, top_share=round(t.count(v) / len(t), 2), bottom_share=round(b.count(v) / len(b), 2),
                            diff=round(d, 2), n_top=len(t), n_bottom=len(b)))
    best = {}
    for x in out:  # one entry per feature: its most separating value
        if x['feature'] not in best or abs(x['diff']) > abs(best[x['feature']]['diff']):
            best[x['feature']] = x
    return sorted(best.values(), key=lambda x: -abs(x['diff']))[:top_n] or INSUFFICIENT


def experiment_report(ok):
    """Per (variable, value != baseline): mean engaged share of the uploads that tried it minus the channel's median engaged
    share at 48 h. With >= MIN_SIDE uploads in the arm and >= MIN_SIDE others, adds verdict keep (delta > 0) or drop."""
    import statistics
    if not ok:
        return []
    med = statistics.median(r['engaged_share'] for r in ok)
    arms = {}
    for r in ok:
        x = r.get('experiment')
        if x and x['value'] != x['baseline']:
            arms.setdefault((x['variable'], x['value']), []).append(r)
    out = []
    for (var, val), rs in sorted(arms.items()):
        d = round(sum(r['engaged_share'] for r in rs) / len(rs) - med, 4)
        e = dict(variable=var, value=val, n=len(rs), delta_vs_channel_median=d)
        if len(rs) >= MIN_SIDE and len(ok) - len(rs) >= MIN_SIDE:
            e['verdict'] = 'keep' if d > 0 else 'drop'
            e['line'] = f"{e['verdict']}: {var}={val} {d * 100:+.1f} pts vs channel median (n={len(rs)})"
        out.append(e)
    return out


def channel_block(rows, verdict):
    ok = sorted((r for r in rows if r.get('analytics') == 'ok' and r['views_48h'] >= MIN_VIEWS),
                key=lambda r: (-r['engaged_share'], -r['views_48h']))
    blk = dict(verdict=verdict, scored=len(ok), analytics_missing=sum(r.get('analytics') != 'ok' for r in rows))
    blk['thirds'] = thirds_diff(ok)
    blk['experiments'] = experiment_report(ok)
    blk['reach_alerts'] = sum(bool(r.get('reach_alert')) for r in rows)
    if len(ok) < 2 * MIN_SIDE:
        return dict(blk, videos=[_brief(r) for r in ok], features=INSUFFICIENT)
    top, bottom = ok[:MIN_SIDE], ok[-MIN_SIDE:]
    win, lose, testable = _sep(top, bottom)
    if not testable:  # fewer than 3 per side carry any spec feature (older episodes have no spec)
        return dict(blk, top3=[_brief(r) for r in top], bottom3=[_brief(r) for r in bottom], features=INSUFFICIENT)
    return dict(blk, top3=[_brief(r) for r in top], bottom3=[_brief(r) for r in bottom],
                features=dict(win=win, lose=lose) if win or lose else 'no separating feature')


def channel_verdict(key, rows, rule, baseline_rows):
    """keep | concentrate | stop new production | pending, from queue.judge on this channel's scored uploads."""
    q = queue_mod()

    def stats(rs):
        return [dict(video_id=r['video_id'], views_48h=r['views_48h'], engaged_views_48h=r['engaged_views_48h'])
                for r in sorted((r for r in rs if r.get('analytics') == 'ok'), key=lambda r: q.parse_at(r['publish_at']))]
    if key == rule['baseline_channel']:
        return 'keep (baseline channel; the kill rule applies to experiments)'
    j = q.judge(rule, stats(rows), stats(baseline_rows))
    if j['verdict'] == 'stop':
        return 'stop new production'
    if j['verdict'] == 'pending':
        return 'pending: ' + j['reason']
    return 'concentrate' if (j.get('ratio_to_baseline') or 0) >= 1 else 'keep'


def build_learned(scores, reg, rule, now):
    out = dict(generated_at=now.isoformat(timespec='seconds'), channels={})
    by = {k: [r for r in scores if r['channel'] == k] for k in reg}
    for k in reg:
        out['channels'][k] = channel_block(by[k], channel_verdict(k, by[k], rule, by.get(rule['baseline_channel'], [])))
    return out


# ------------------------------------------------------------------ the spec step reads this

def load_learned(channel, path=None):
    return ((read_json(path or LEARNED) or {}).get('channels') or {}).get(channel)


def flags(features, block):
    """features: {first_frame, category, hook_has_number} of a candidate or spec. Returns {prefer, repeats_bottom3}
    as 'feature=value' strings. Advisory only: nothing is blocked."""
    f = (block or {}).get('features')
    if not isinstance(f, dict):
        return dict(prefer=[], repeats_bottom3=[])
    hit = lambda side: [f'{k}={v}' for k, vals in f[side].items() for v in vals if features.get(k) == v]
    return dict(prefer=hit('win'), repeats_bottom3=hit('lose'))


# ------------------------------------------------------------------ live fetch

def _fetch_channel(q, key, entries, now):
    """-> [row] for one channel. Uses the channel's own token; without one, public views only."""
    from googleapiclient.discovery import build
    yt, mode = q.youtube(key)
    pub = {}
    ids = [e['video_id'] for e in entries]
    for k in range(0, len(ids), 50):
        for i in yt.videos().list(part='statistics,contentDetails', id=','.join(ids[k:k + 50])).execute().get('items', []):
            pub[i['id']] = dict(views=int(i['statistics'].get('viewCount', 0)),
                                length_s=duration_s(i['contentDetails'].get('duration')))
    ya = None
    if mode == 'oauth':
        ya = build('youtubeAnalytics', 'v2', credentials=q.credentials(key), cache_discovery=False)
    rows = []
    for e in entries:
        stats = ret = None
        if ya:
            d0 = q.parse_at(e.get('publish_at') or e['date']).astimezone(PACIFIC).date()
            kw = dict(ids='channel==MINE', startDate=d0.isoformat(), endDate=(d0 + dt.timedelta(days=1)).isoformat(),
                      filters=f"video=={e['video_id']}")
            try:
                r = (ya.reports().query(metrics='views,engagedViews,averageViewPercentage,likes', **kw).execute().get('rows') or [None])[0]
                stats = r
                if r:
                    ret = ya.reports().query(metrics='audienceWatchRatio', dimensions='elapsedVideoTimeRatio', **kw).execute().get('rows')
            except Exception as ex:  # expired token, quota: leave analytics missing, retry next run
                print(f"{key} {e['video_id']}: analytics failed ({type(ex).__name__})")
        rows.append(score_row(e, stats, ret, pub.get(e['video_id']), episode_features(e.get('qid') or '', (pub.get(e['video_id']) or {}).get('length_s')), now))
    return rows


def score(now=None):
    now = now or dt.datetime.now(KST)
    q = queue_mod()
    led = q.ledger()
    scores = (read_json(SCORES) or {}).get('rows', [])
    todo = due(led['entries'], scores, now)
    new = []
    for key in sorted({e.get('channel', 'myeotnyeon') for e in todo}):
        try:
            new += _fetch_channel(q, key, [e for e in todo if e.get('channel', 'myeotnyeon') == key], now)
        except Exception as ex:
            print(f'{key}: scoring skipped ({type(ex).__name__})')
    if new:
        write_json(SCORES, dict(rows=merge(scores, new)))
    print(f"scored {sum(r['analytics'] == 'ok' for r in new)} ok, {sum(r['analytics'] != 'ok' for r in new)} analytics missing")


def build(now=None):
    now = now or dt.datetime.now(KST)
    q = queue_mod()
    rows = (read_json(SCORES) or {}).get('rows', [])
    for r in rows:  # specs and features.json may appear after a video was scored: refresh from them on every build
        r['features'] = episode_features(r.get('qid') or '', r.get('length_s'))
    exp = {e['video_id']: e['experiment'] for e in q.ledger()['entries'] if e.get('experiment')}
    reach = read_json(HERE / 'reach.json') or {}
    for r in rows:
        r['experiment'] = exp.get(r['video_id'])
        r['reach_alert'] = (reach.get(r['video_id']) or {}).get('alert')
    write_json(SCORES, dict(rows=rows))
    data = build_learned(rows, q.registry(), q.load_json(q.REGISTRY)['experiment_kill_rule'], now)
    write_json(LEARNED, data)
    for k, b in data['channels'].items():
        for x in b['experiments']:
            print(f"{k}: " + x.get('line', f"{x['variable']}={x['value']} n={x['n']} delta {x['delta_vs_channel_median'] * 100:+.1f} pts (n < 3 per arm: no verdict)"))
        print(f"{k}: scored={b['scored']} verdict={b['verdict']} features={b['features'] if isinstance(b['features'], str) else 'found'}")


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'run'
    if cmd not in ('score', 'build', 'run'):
        sys.exit(__doc__)
    if cmd in ('score', 'run'):
        score()
    if cmd in ('build', 'run'):
        build()
