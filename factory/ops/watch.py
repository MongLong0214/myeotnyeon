#!/usr/bin/env python3
"""Watchers that run from launchd, so nobody has to remember them.

  watch.py reach [--dry]   hourly (ai.myeotnyeon.watch): a public video 24-72 h after publish with Data API views < 100
                           -> one Buzz alert mentioning the CEO, recorded in reach.json (learn.py reads it). Once per video.
  watch.py digest [--dry]  09:30 KST (ai.myeotnyeon.digest): yesterday's uploads with their views, alerts, gaps, experiments.
  watch.py test-alert      one Buzz message marked TEST (checks the CLI, identity, room and CEO mention).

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
ROOM = 'be82cbde-f6b5-48f9-9386-1de7cf995e40'
CEO_PUBKEY = '2adaf98f7619e39d9640faf2557040e75b6de6024b26847ac9dcc94b1961284d'  # public key of the Buzz identity "ceo"
MIN_VIEWS_24H = 100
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
    cmd = ['buzz', 'messages', 'send', '--channel', ROOM, '--content', ('@ceo ' if mention_ceo else '') + text]
    if mention_ceo:
        cmd += ['--mention', CEO_PUBKEY]
    r = subprocess.run(cmd, capture_output=True, text=True, env=dict(os.environ, BUZZ_IDENTITY='cto-myeotnyeon'))
    if r.returncode:
        print('buzz send failed', r.stderr[:200])
    return r.returncode == 0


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


def reach_check(cands, items_by_id, state, now, send):
    """items_by_id: videos.list items (status, statistics). Public videos are checked once; below MIN_VIEWS_24H -> alert."""
    alerts = []
    for e in cands:
        it = items_by_id.get(e['video_id'])
        if not it or it.get('status', {}).get('privacyStatus') != 'public':
            continue  # not public (yet): look again next hour
        views = int(it.get('statistics', {}).get('viewCount', 0))
        alert = views < MIN_VIEWS_24H
        state[e['video_id']] = dict(channel=e.get('channel', 'myeotnyeon'), qid=e.get('qid'), checked_at=now.isoformat(timespec='minutes'),
                                    views=views, alert=alert)
        if alert:
            alerts.append(e)
            send(f"REACH ALERT {e.get('channel', 'myeotnyeon')} {e.get('qid')} video {e['video_id']}: {views} views "
                 f"{int((now - queue_mod().parse_at(e.get('publish_at') or e['date'])).total_seconds() // 3600)} h after publish "
                 f"(< {MIN_VIEWS_24H}).")
    return alerts


def fetch_items(q, entries):
    items = {}
    for key in sorted({e.get('channel', 'myeotnyeon') for e in entries}):
        ids = [e['video_id'] for e in entries if e.get('channel', 'myeotnyeon') == key]
        yt, _ = q.youtube(key)
        for k in range(0, len(ids), 50):
            for i in yt.videos().list(part='status,statistics', id=','.join(ids[k:k + 50])).execute().get('items', []):
                items[i['id']] = i
    return items


def cmd_reach(dry=False):
    q = queue_mod()
    now = dt.datetime.now(KST)
    state = read_json(REACH, {})
    cands = reach_candidates(q.ledger()['entries'], state, now)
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
            v = items.get(e['video_id'], {}).get('statistics', {}).get('viewCount', 'n/a')
            lines.append(f"- {e.get('channel', 'myeotnyeon')} {e.get('qid')} {e['video_id']}: {v} views")
    if len(lines) == 1:
        lines.append('- no uploads yesterday')
    al = [f"{r['channel']} {r['qid']} ({r['views']} views)" for r in reach.values()
          if r.get('alert') and r['checked_at'][:10] >= str(y)]
    lines.append('Reach alerts: ' + ('; '.join(al) if al else 'none'))
    lines.append('Empty slots (72 h): ' + (f'{len(gaps_lines)}: ' + '; '.join(gaps_lines[:4]) if gaps_lines else 'none'))
    ex = [x for b in (learned or {}).get('channels', {}).values() for x in b.get('experiments', []) if isinstance(x, dict) and x.get('verdict')]
    lines.append('Experiments: ' + ('; '.join(x['line'] for x in ex) if ex else 'no arm has n >= 3 yet'))
    return '\n'.join(lines)


def cmd_digest(dry=False):
    q = queue_mod()
    now = dt.datetime.now(KST)
    led, reg = q.ledger(), q.registry()
    y = (now - dt.timedelta(days=1)).date()
    ents = [e for e in led['entries'] if e.get('video_id') and (e.get('publish_at') or e.get('date'))
            and q.parse_at(e.get('publish_at') or e['date']).astimezone(KST).date() == y]
    items = fetch_items(q, ents) if ents else {}
    gl = q.gap_lines(q.find_gaps(reg, led, now, 72), reg)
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
        print('sent' if buzz('TEST alert from factory/ops/watch.py (reach/slot/digest watcher check). Ignore.', mention_ceo=True) else 'failed')
    else:
        sys.exit(__doc__)
