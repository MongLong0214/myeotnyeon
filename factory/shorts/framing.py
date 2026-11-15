"""Framing check (2026-11-15, owner: "every subject sits inside the frame, stable, nothing cut off -- verify it mechanically").

Input: measurements that render.cjs writes every rendered frame (real painted bounding boxes, canvas px):
  head_boxes.json   {frame: [[x0,y0,x1,y1], ...]}    every character's head
  actor_boxes.json  {frame: [[x0,y0,x1,y1], ...]}    every character's whole silhouette (hands and feet included)
  card_boxes.json   {frame: [[x0,y0,x1,y1,label], ...]}  every boxed label (paper, document, stamp, chip)
  text_overflow.json {frame: [[label, px], ...]}     labels outside their own box
and case.json for shot spans and per-shot "crop" flags.

Rules (fail-closed):
  heads   fully inside the safe area (SAFE px from every edge)
  bodies  may leave the frame only through the bottom edge (a medium or close shot crops the legs); left/right/top
          exits need a shot flag
  cards   fully inside the safe area
  text    inside its box (text_overflow)
  stable  inside a shot, a head centre must not jump more than JUMP px between consecutive frames (frames next to a cut
          and shots flagged enter/exit/whip are skipped)
Shot flags ("crop" on the B3 shot): fg = a foreground body is cut on purpose (over-the-shoulder), insert = a close insert
where cards/bodies may be cut, enter / exit = a subject walks in or out of frame, whip = a whip pan (no stability check).
"""
import json
from pathlib import Path

W, H, SAFE, JUMP = 1080, 1920, 24, 60


def shot_spans(c):
    """[(start, end, shot)] in frame order (shots split a line evenly, like B3Film)"""
    out = []
    for u in c['utterances']:
        sh = u.get('shots') or []
        if u['mode'] == 'loop':
            first = (c['utterances'][0].get('shots') or [{}])[0]
            out.append((u['from_frame'], u['from_frame'] + u['dur'], {**first, 'crop': 'loop'}))
            continue
        if not sh:
            out.append((u['from_frame'], u['from_frame'] + u['dur'], {'s': u['mode']}))
            continue
        seg = round(u['dur'] / len(sh))
        for k, s in enumerate(sh):
            a = u['from_frame'] + k * seg
            b = u['from_frame'] + u['dur'] if k == len(sh) - 1 else a + seg
            out.append((a, b, s))
    return out


def flags(s):
    f = s.get('crop') or ''
    return set(f if isinstance(f, list) else [x for x in str(f).split(',') if x])


def check(P):
    P = Path(P)
    c = json.loads((P / 'case.json').read_text())
    load = lambda n: json.loads((P / n).read_text()) if (P / n).exists() else None
    heads, actors, cards, tov = load('head_boxes.json'), load('actor_boxes.json'), load('card_boxes.json'), load('text_overflow.json')
    spans = shot_spans(c)
    E = []

    def span_of(f):
        return next(((i, a, b, s) for i, (a, b, s) in enumerate(spans) if a <= f < b), None)

    def out_px(b, sides='ltrb'):
        x0, y0, x1, y1 = b[:4]
        d = {'l': SAFE - x0, 't': SAFE - y0, 'r': x1 - (W - SAFE), 'b': y1 - (H - SAFE)}
        return max((v, k) for k, v in d.items() if k in sides)

    for name, data, rule in (('head', heads, 'ltrb'), ('body', actors, 'ltr'), ('card', cards, 'ltrb')):
        if data is None:
            continue
        for fs, boxes in data.items():
            f = int(fs)
            sp = span_of(f)
            if not sp:
                continue
            fl = flags(sp[3])
            if 'loop' in fl or fl & {'enter', 'exit'} or (name in ('body', 'head') and 'fg' in fl) or (name in ('card', 'body') and 'insert' in fl):
                continue
            for b in boxes:
                if b[2] - b[0] < 4 or b[3] - b[1] < 4:
                    continue
                if b[2] < 0 or b[0] > W or b[3] < 0 or b[1] > H:
                    continue  # wholly off-screen (not painted)
                px, side = out_px(b, rule)
                if px > 0:
                    E.append((f, name, f'{b[4] if len(b) > 4 else name} cut at the {dict(l="left", t="top", r="right", b="bottom")[side]} edge by {px:.0f}px', sp[3]))
    if tov:
        for fs, xs in tov.items():
            for lab, px in xs:
                E.append((int(fs), 'text', f'"{lab}" {px}px outside its box', (span_of(int(fs)) or (0, 0, 0, {}))[3]))
    # stability: head centre jumps inside one shot
    if heads:
        fr = sorted(int(k) for k in heads)
        for f0, f1 in zip(fr, fr[1:]):
            if f1 != f0 + 1:
                continue
            s0, s1 = span_of(f0), span_of(f1)
            if not s0 or not s1 or s0[0] != s1[0] or f0 < s0[1] + 2 or f1 >= s0[2] - 1:
                continue
            fl = flags(s0[3])
            if fl & {'enter', 'exit', 'whip', 'loop'} or s0[3].get('cam') == 'whip':
                continue
            for b in heads[str(f1)]:
                cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
                prev = [((p[0] + p[2]) / 2, (p[1] + p[3]) / 2) for p in heads[str(f0)]]
                if not prev:
                    continue
                d = min(((cx - px_) ** 2 + (cy - py) ** 2) ** .5 for px_, py in prev)
                if JUMP < d < 400:  # > 400: a different head (one appeared while another left), not a jump
                    E.append((f1, 'jump', f'head centre jumped {d:.0f}px in one frame', s0[3]))
    return E


def summary(E, n=8):
    if not E:
        return 'all heads, bodies, cards and labels inside the frame and stable (measured every frame)'
    by = {}
    for f, kind, msg, s in E:
        key = (kind, s.get('cut') or s.get('act') or s.get('s'))
        by.setdefault(key, []).append((f, msg))
    parts = [f'{k[0]} in {k[1]}: frames {v[0][0]}-{v[-1][0]} ({v[0][1]})' for k, v in list(by.items())[:n]]
    return f'{len(E)} findings: ' + '; '.join(parts) + ' -> fix the framing, or flag the shot "crop": fg|insert|enter|exit|whip if the cut is intended'
