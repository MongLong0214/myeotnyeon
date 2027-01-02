#!/usr/bin/env python3
"""Watchers that run from launchd, so nobody has to remember them.

  watch.py reach [--dry]   hourly (ai.myeotnyeon.watch): a public video 24-72 h after publish with Data API views < 100
                           -> one Buzz alert mentioning the CEO, recorded in reach.json (learn.py reads it). Once per video.
  watch.py digest [--dry]  09:30 KST (ai.myeotnyeon.digest): yesterday's uploads with their views, alerts, gaps, experiments.
  watch.py test-alert      one Buzz message prefixed [TEST - not a real alert]; never written to reach.json
  Roles (no overlap): watch -> reach alerts only; analytics-pull -> queue.py gaps alerts only; digest -> once-a-day summary (checks the CLI, identity, room and CEO mention).

Empty-slot alerts are queue.py gaps (run from the analytics pull every 6 h; re-sent once a day while a gap stays open).
"""
import datetime as dt
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REACH = Path(os.environ.get('FACTORY_REACH', HERE / 'reach.json'))
LEARNED = Path(os.environ.get('FACTORY_LEARNED', HERE / 'learned.json'))
BUZZ = os.environ.get('FACTORY_BUZZ', 'buzz')   # launchd's PATH has no buzz: give the full path there
ROOM = os.environ.get('FACTORY_BUZZ_ROOM', '')   # unset = print only
CEO_PUBKEY = os.environ.get('FACTORY_BUZZ_MENTION', '')
MIN_VIEWS_24H = 100
MAX_GAPS_LISTED = 12
KST = dt.timezone(dt.timedelta(hours=9))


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


def buzz(text, mention_ceo=False):
    if not ROOM:
        print('FACTORY_BUZZ_ROOM unset; not sent:', text)
        return False
    text = text.replace('?', '？')  # these are reports, never questions: ACP reads an ASCII ? in an untagged post to the CEO as one
    cmd = [BUZZ, 'messages', 'send', '--channel', ROOM, '--content', ('@ceo ' if mention_ceo else '') + text]
    if mention_ceo and CEO_PUBKEY:
        cmd += ['--mention', CEO_PUBKEY]
    r = subprocess.run(cmd, capture_output=True, text=True, env=dict(os.environ, BUZZ_IDENTITY=os.environ.get('FACTORY_BUZZ_IDENTITY', '')))
    if r.returncode:
        print('buzz send failed', r.stderr[:200])
    return r.returncode == 0


def short_qid(e):
    return Path(str(e.get('qid') or e.get('pkg') or '?')).name


def reach_candidates(entries, state, now):
    """Live ledger rows 24 h <= age < 72 h that have not been checked yet."""
    q = queue_mod()
    out = []
    for e in entries:
        at = e.get('publish_at') or e.get('date')
        if e.get('state') not in q.LIVE or not e.get('video_id') or not at or e['video_id'] in state:
            continue
        age = now - q.parse_at(at)
        if dt.timedelta(hours=24) <= age < dt.timedelta(hours=72):
            out.append(e)
    return out


def with_platform(q, reg, entries, read=None):
    """Ledger rows plus what YouTube shows and the ledger lacks (film.py publish does not write ledger.json, so
    those films were never checked). YouTube's own time and state replace the ledger's. Unreadable channels keep their ledger rows."""
    out = {e.get('video_id') or id(e): e for e in entries}
    for key, c in reg.items():
        if c.get('paused'):
            continue
        try:
            items = (read or q.recent_uploads)(key)
        except Exception as ex:
            print(f'{key}: could not read YouTube ({type(ex).__name__}); ledger rows only')
            continue
        titles = {i['id']: i.get('snippet', {}).get('title', '?')[:30] for i in items}
        for r in q.platform_rows(items, key):
            old = out.get(r['video_id'], dict(qid=titles[r['video_id']].replace('/', ' ')))
            out[r['video_id']] = dict(old, **r, date=r['publish_at'])
    return list(out.values())


def reach_check(cands, items_by_id, state, now, send):
    """items_by_id: videos.list items (status, statistics). Public videos are checked once; below MIN_VIEWS_24H -> alert."""
    alerts = []
    for e in cands:
        it = items_by_id.get(e['video_id'])
        if not it or it.get('status', {}).get('privacyStatus') != 'public':
            continue  # not public (yet): look again next hour
        raw = it.get('statistics', {}).get('viewCount')
        if raw is None:
            continue  # unknown is not 0: no number, no check recorded, look again next hour
        views = int(raw)
        alert = views < MIN_VIEWS_24H
        state[e['video_id']] = dict(channel=e.get('channel', 'myeotnyeon'), qid=short_qid(e), checked_at=now.isoformat(timespec='minutes'),
                                    views=views, source='Data API', alert=alert)
        if alert:  # observed facts only: one source, one time, no cause
            alerts.append(e)
            send(f"REACH ALERT {e.get('channel', 'myeotnyeon')} {short_qid(e)} video {e['video_id']}: observed views {views} at "
                 f"{now.strftime('%m-%d %H:%M')} KST, source Data API; "
                 f"{int((now - queue_mod().parse_at(e.get('publish_at') or e['date'])).total_seconds() // 3600)} h after publish; "
                 f"threshold {MIN_VIEWS_24H}.")
    return alerts


def fetch_items(q, entries):
    items = {}
    for key in sorted({e.get('channel', 'myeotnyeon') for e in entries}):
        ids = [e['video_id'] for e in entries if e.get('channel', 'myeotnyeon') == key]
        try:
            yt, _ = q.youtube(key)
            for k in range(0, len(ids), 50):
                for i in yt.videos().list(part='status,statistics', id=','.join(ids[k:k + 50])).execute().get('items', []):
                    items[i['id']] = i
        except Exception as ex:      # not read is not low: nothing is recorded, the next hour looks again
            print(f'{key}: could not read views ({type(ex).__name__}); not judged')
    return items


def cmd_reach(dry=False):
    q = queue_mod()
    now = dt.datetime.now(KST)
    state = read_json(REACH, {})
    cands = reach_candidates(with_platform(q, q.registry(), q.ledger()['entries']), state, now)
    if not cands:
        print('reach: nothing due')
        return
    sent = (lambda t: print('DRY', t)) if dry else (lambda t: buzz(t, mention_ceo=True))
    st = dict(state)
    alerts = reach_check(cands, fetch_items(q, cands), st, now, sent)
    print(f'reach: checked {len(st) - len(state)}, alerts {len(alerts)}')
    if not dry:
        REACH.write_text(json.dumps(st, ensure_ascii=False, indent=1) + '\n')


def digest_text(entries, items, reach, gaps_lines, learned, now):
    q = queue_mod()
    y = (now - dt.timedelta(days=1)).date()
    lines = [f'Daily digest {now.date()} (uploads of {y})']
    for e in entries:
        at = e.get('publish_at') or e.get('date')
        if e.get('state') in q.LIVE and e.get('video_id') and at and q.parse_at(at).astimezone(KST).date() == y:
            v = items.get(e['video_id'], {}).get('statistics', {}).get('viewCount')
            lines.append(f"- {e.get('channel', 'myeotnyeon')} {short_qid(e)} {e['video_id']}: "
                         + (f'observed views {v} (Data API)' if v is not None else 'views unknown'))
    if len(lines) == 1:
        lines.append('- no uploads yesterday')
    al = [f"{r['channel']} {r['qid']} (observed {r['views']} views at {r['checked_at'][5:16].replace('T', ' ')}, Data API)" for r in reach.values()
          if r.get('alert') and r['checked_at'][:10] >= str(y)]
    lines.append('Reach alerts: ' + ('; '.join(al) if al else 'none'))
    shown = gaps_lines[:MAX_GAPS_LISTED]  # the count is always len(gaps_lines); anything not listed is said so
    more = f'; +{len(gaps_lines) - len(shown)} more' if len(gaps_lines) > len(shown) else ''
    lines.append('Empty slots (72 h): ' + (f'{len(gaps_lines)}: ' + '; '.join(shown) + more if gaps_lines else 'none'))
    ex = [x for b in (learned or {}).get('channels', {}).values() for x in b.get('experiments', []) if isinstance(x, dict)]
    # below n >= 3 an arm gets no verdict word at all
    lines.append('Experiments: ' + ('; '.join(x['line'] if x.get('verdict') else f"{x['variable']}={x['value']}: insufficient sample (n={x['n']})"
                                          for x in ex) if ex else 'insufficient sample'))
    return '\n'.join(lines)


def cmd_digest(dry=False):
    q = queue_mod()
    now = dt.datetime.now(KST)
    reg = q.registry()
    led = {'entries': with_platform(q, reg, q.ledger()['entries'])}
    y = (now - dt.timedelta(days=1)).date()
    ents = [e for e in led['entries'] if e.get('video_id') and (e.get('publish_at') or e.get('date'))
            and q.parse_at(e.get('publish_at') or e['date']).astimezone(KST).date() == y]
    items = fetch_items(q, ents) if ents else {}
    gaps, unknown = q.platform_gaps(reg, now, 72)  # YouTube's own schedule
    gl = q.gap_lines(gaps, reg) + q.unknown_lines(unknown, reg)
    text = digest_text(led['entries'], items, read_json(REACH, {}), gl, read_json(LEARNED), now)
    print(text)
    if not dry:
        buzz(text)


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    dry = '--dry' in sys.argv
    if cmd == 'reach':
        cmd_reach(dry)
    elif cmd == 'digest':
        cmd_digest(dry)
    elif cmd == 'test-alert':
        # never touches reach.json and never goes through reach_check: a test cannot count as a real observation
        print('sent' if buzz('[TEST - not a real alert] watcher check from factory/ops/watch.py. Ignore.', mention_ceo=True) else 'failed')
    else:
        sys.exit(__doc__)
