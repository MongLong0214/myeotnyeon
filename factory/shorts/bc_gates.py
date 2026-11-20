"""Beast Clash gates added after the CTO visual review of 2026-11-17 (bc002v2): defects that every earlier gate passed.

  subject_size     per-animal size per beat and in the first second (the old gate measured the PAIR's union box, so two small animals far
                   apart on a wide field passed: bc002v2 had 30-35% of the frame width each and 3 of 371 frames "below size")
  head_overlap     one animal's head disk sitting on the other's head for 4+ frames reads as impaling
  impact_text      an impact word (MISS!, WHAM!) must keep 24 px away from every subject box, stat card and the caption band
  asset_gaps       species face set / measured box / body / background missing -> one list at spec validation, before TTS and render

Inputs are measurements the pipeline already writes: mask.mp4 (animal a red, b blue, 270x480 -> boxes in 1080x1920 px) and, new, boxes.json from
`node render.cjs <id> boxes` (browser bounding boxes of [data-head] disks, [data-word] glyphs and [data-card] stat cards, camera included).

`partial` shots (engine, long-bodied species only): a line may declare `"partial": {"side": "a"|"b"}`. Its animal is judged on the visible
region (>= 45% of the frame width, head box fully in frame) instead of the whole-body rules; any other line is judged as before.
"""
import json
import re
import subprocess

import numpy as np

from factory.shorts.core import BC_DIR, LIB

S = 4                                   # mask px -> canvas px
W, H = 1080, 1920
CAPTION_BAND = (30, 1330, 1050, 1500)   # Film.tsx Caption: left 30, top 1330, width 1020, height 170
MARGIN = 24                             # impact text keeps this far from the caption band only (CTO 11-17: 24 px from subjects was miscalibrated:
TEXT_MIN_FRAMES = 3                     # a one- or two-frame touch from the shake is not a layout defect (bc006v2 BAM! f345)
CARD_SETTLE = 12                        # bc006v2 BAM! sits above the elephant without covering it). Subjects and stat cards: any overlap fails.
# stat card entry: frames after it appears before it must sit inside the frame (the spring overshoots the width for ~10 frames)
# Limits calibrated 11-17 on the known-good bc008 / bc009v2 (beat medians >= 0.076, opening per-animal 0.068) and the bad bc002v2 sheet
# (opening 0.032 / 0.057 per animal, beats 0.054): box area share of the 1080x1920 frame.
BEAT_BOX_MIN, OPEN_BOX_MIN, OPEN_FRAMES = 0.065, 0.060, 30
PARTIAL_WIDTH_MIN = 0.45
# head_overlap: bc009v2's dive lunge overlaps the disks up to 0.31 for 9 frames (0.3 s, the mover leaps onto the other: intended); the bc002v2 stack
# (anaconda head over the jaguar head, measured 0.28 on sheet tiles f165-f195) lasted over 1 s. So: > 0.20 of the smaller head, 15+ frames in a row.
HEAD_OVERLAP_MAX, HEAD_OVERLAP_FRAMES = 0.20, 15


def mask_cols(path):
    w, h = 270, 480
    data = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    F = np.frombuffer(data, np.uint8).reshape(-1, h, w, 3).astype(np.int16)
    R, G, B = F[..., 0], F[..., 1], F[..., 2]
    return {'a': (R > 140) & (G < 110) & (B < 110), 'b': (B > 140) & (R < 110) & (G < 130)}


def animal_boxes(col, min_px=150):
    """[{side: (x0, y0, x1, y1)}] per frame, canvas px; an animal with fewer than min_px mask pixels is absent"""
    out = []
    for f in range(len(col['a'])):
        r = {}
        for s in ('a', 'b'):
            m = col[s][f]
            if m.sum() >= min_px:
                ys, xs = np.where(m)
                r[s] = (int(xs.min()) * S, int(ys.min()) * S, (int(xs.max()) + 1) * S, (int(ys.max()) + 1) * S)
        out.append(r)
    return out


def _area(b):
    return max(0, b[2] - b[0]) * max(0, b[3] - b[1])


# box area under-reads long, flat bodies (11-20 measurement on bc005v3 / bc009v3: area / longest_axis^2 is 0.20 for the croc, 0.39-0.40
# for tiger and grizzly). Per-animal size = max(box area share, ASPECT_K x longest-axis share^2), ASPECT_K = the cat/bear ratio, so a
# compact animal reads the same and a long one is credited for its length (a flat box needs the same length a passing tiger needs:
# sqrt(bar / ASPECT_K) ~ 0.39-0.40). The bar (BEAT_BOX_MIN / OPEN_BOX_MIN) is unchanged. bc005v2 (rejected by eye) still fails at 0.058.
ASPECT_K = 0.40


def size_share(b, k=None):
    k = ASPECT_K if k is None else k
    w, h = max(0, b[2] - b[0]) / W, max(0, b[3] - b[1]) / H
    return max(w * h, k * max(w, h) ** 2)


def exempt_frames(c, n, inserts=()):
    """{(side, frame)} the framing gates do not judge (mirror of bc.mask_checks): the verdict exit, declared ECUs and the face inserts"""
    ex = set()
    for L in c['lines']:
        if L['mode'] == 'verdict' and L.get('k') in (0, None):
            lose = 'a' if c['winner'] == 'b' else 'b'
            ex |= {(lose, f) for f in range(L['from'] + 8, min(n, L['from'] + L['dur']))}
        if L.get('comp') == 'ecu':
            ex |= {(s, f) for s in 'ab' for f in range(L['from'], min(n, L['from'] + L['dur']))}
    for a, b, _v in inserts:
        ex |= {(s, f) for s in 'ab' for f in range(a - 1, min(n, b + 1))}
    return ex


def partial_sides(c):
    """{line index: side} for lines that declare a partial shot (long-bodied species only)"""
    out = {}
    for i, L in enumerate(c['lines']):
        p = L.get('partial')
        if p:
            out[i] = (p.get('side') if isinstance(p, dict) else None) or 'a'
    return out


def size_errors(boxes, c, exempt=frozenset()):
    """per-animal size. Opening (frames 0-29): the median over the frames of the SMALLEST visible animal's box share must reach OPEN_BOX_MIN.
    Every other beat (a case line; the loop replays the opening and is not judged): the median larger-animal box share must reach BEAT_BOX_MIN.
    A line declaring `partial` is judged on the visible width of its animal (>= PARTIAL_WIDTH_MIN) instead."""
    E, n = [], len(boxes)
    part = partial_sides(c)

    def shares(f, lo=False):
        v = [size_share(b) for s, b in boxes[f].items() if (s, f) not in exempt]
        return (min(v) if lo else max(v)) if v else None
    op = [x for x in (shares(f, True) for f in range(min(OPEN_FRAMES, n))) if x is not None]
    if op and float(np.median(op)) < OPEN_BOX_MIN:
        E.append(f'opening (frames 0-{OPEN_FRAMES - 1}): the smaller animal fills {np.median(op):.3f} of the frame (min {OPEN_BOX_MIN}) -> '
                 f'the first second must show both animals large: closer camera, or a shot where they stand nearer')
    for i, L in enumerate(c['lines']):
        if L['mode'] == 'loop':
            continue
        fr = range(L['from'], min(n, L['from'] + L['dur']))
        if i in part:
            ws = [(boxes[f][part[i]][2] - boxes[f][part[i]][0]) / W for f in fr if part[i] in boxes[f]]
            if ws and float(np.median(ws)) < PARTIAL_WIDTH_MIN:
                E.append(f'line {L.get("id", i)} (partial {part[i]}): visible part is {np.median(ws):.2f} of the frame width (min {PARTIAL_WIDTH_MIN})')
            continue
        v = [x for x in (shares(f) for f in fr) if x is not None]
        if len(v) >= 6 and float(np.median(v)) < BEAT_BOX_MIN:
            E.append(f'line {L.get("id", i)} ({L["mode"]}/{L.get("comp")}): the larger animal fills {np.median(v):.3f} of the frame over the beat (min {BEAT_BOX_MIN}) -> closer camera')
    return E


def head_overlap_errors(heads, exempt=frozenset(), limit=HEAD_OVERLAP_MAX, run=HEAD_OVERLAP_FRAMES):
    """heads: {frame(int): {'a': box, 'b': box}} head disks. Frames where the shared area exceeds `limit` of the smaller disk, `run`+ in a row."""
    bad = []
    for f in sorted(heads):
        h = heads[f]
        if 'a' not in h or 'b' not in h or any((s, f) in exempt for s in 'ab'):
            continue
        a, b = h['a'], h['b']
        ix, iy = max(0, min(a[2], b[2]) - max(a[0], b[0])), max(0, min(a[3], b[3]) - max(a[1], b[1]))
        if ix * iy / max(1, min(_area(a), _area(b))) > limit:
            bad.append(f)
    spans, cur = [], []
    for f in bad:
        if cur and f == cur[-1] + 1:
            cur.append(f)
        else:
            cur = [f]
            spans.append(cur)
    return [f'frames {s[0]}-{s[-1]}: the two heads share more than {limit:.0%} of the smaller head (reads as impaling) -> change the pose or camera so they do not stack'
            for s in spans if len(s) >= run]


def impact_text_errors(words, boxes, cards, margin=MARGIN, exempt=frozenset()):
    """words: {frame: [[x0,y0,x1,y1,text], ...]}; boxes: per-frame animal boxes; cards: {frame: [[x0,y0,x1,y1], ...]}.
    Fails when a word's glyph box overlaps a subject box or a stat card by more than 0 px, or comes within `margin` px of the caption band."""
    out = {}
    for f, ws in words.items():
        f = int(f)
        for w in ws:
            over = lambda r, m=0: min(w[2] + m, r[2]) > max(w[0] - m, r[0]) and min(w[3] + m, r[3]) > max(w[1] - m, r[1])  # noqa: E731
            hits = []
            if f < len(boxes):
                hits += [f'animal {s}' for s, b in boxes[f].items() if (s, f) not in exempt and over(b)]
            hits += ['stat card' for k in (cards.get(str(f)) or cards.get(f) or []) if over(k)]
            if over(CAPTION_BAND, margin):
                hits.append('caption band')
            if hits:
                out.setdefault((w[4], tuple(hits)), []).append(f)
    return [f'"{t}" frames {fs[0]}-{fs[-1]} ({len(fs)}): overlaps {", ".join(h)} (caption band: within {margin} px) -> move the word (Film.tsx wordY) or shorten it'
            for (t, h), fs in out.items() if len(fs) >= TEXT_MIN_FRAMES]


def card_in_frame_errors(cards, settle=CARD_SETTLE):
    """cards: {frame: [[x0,y0,x1,y1], ...]}. After a stat card has been on screen `settle` frames (entry spring done), its box must lie inside the
    1080x1920 frame; a card that stays cut off (header clipped at the top edge) fails. Frames before that are the entry animation."""
    fr = sorted(int(f) for f, v in cards.items() if v)
    start, prev, bad = None, None, []
    for f in fr:
        if prev is None or f != prev + 1:
            start = f
        if f - start >= settle:
            for b in cards.get(str(f)) or cards.get(f) or []:
                d = max(-b[0], -b[1], b[2] - W, b[3] - H)
                if d > 0:
                    bad.append((f, d))
        prev = f
    spans, cur = [], []
    for f, d in bad:
        if cur and f == cur[-1][0] + 1:
            cur.append((f, d))
        else:
            cur = [(f, d)]
            spans.append(cur)
    return [f'stat card cut off by the frame edge ({max(d for _, d in s)} px) on frames {s[0][0]}-{s[-1][0]}, after its {settle}-frame entry' for s in spans]


def load_boxes(path, video_muted=None):
    """-> (frames {str: {h,w,k,s}}, synced). synced = boxes.json was written by the `render.cjs video` pass that drew video_muted.mp4
    (`_meta.pass == "video"`, not older than the video). Anything else is pre-sync: measured by another pass, maybe another engine."""
    import os
    if not os.path.exists(path):
        return {}, False
    d = json.loads(open(path).read())
    meta = d.pop('_meta', {})
    return d, meta.get('pass') == 'video' and (video_muted is None or os.path.getmtime(path) >= os.path.getmtime(video_muted))


TITLE_BAND = (100, 100, 980, 230)   # Film.tsx title pill, shown in the first seconds


def hook_inputs(m, fps=30, seconds=3):
    """({frame: [head boxes]}, {frame: [text boxes]}) for gate.py --head-boxes / --text-boxes, from synced boxes.json: the [data-head] disks, and the text
    the viewer reads first (title pill, stat cards, impact words). gate.py hook_text_over_face judges these, not the vision detectors."""
    heads, text = {}, {}
    for f in range(fps * seconds):
        v = m.get(str(f))
        if not v:
            continue
        heads[str(f)] = list(v.get('h', {}).values())
        text[str(f)] = [list(TITLE_BAND)] + [list(k) for k in v.get('k', [])] + [list(w[:4]) for w in v.get('w', [])]
    return heads, text


def dom_subjects(m):
    """per-frame {side: box} of the animals as the browser painted them (boxes.json `s`, from [data-subject] in render.cjs boxes)"""
    n = max((int(f) for f in m if f.isdigit()), default=-1) + 1
    return [{k: tuple(v) for k, v in (m.get(str(f)) or {}).get('s', {}).items()} for f in range(n)]


def _iou(a, b):
    ix, iy = max(0, min(a[2], b[2]) - max(a[0], b[0])), max(0, min(a[3], b[3]) - max(a[1], b[1]))
    u = _area(a) + _area(b) - ix * iy
    return ix * iy / u if u else 0.0


def measurement_check(dom, mask, exempt=frozenset(), min_iou=0.6, max_bad=0.10):
    """Self-check of the box measurement, not of the video: every subject box of render.cjs `boxes` against the nonzero bbox of the SAME frame in
    mask.mp4. A frame below min_iou is a measurement miss (the boxes do not track the rendered subject: another engine than the one that
    built the video, a wrong transform); the measurement is invalid when more than max_bad of the compared frames miss. -> (ok, compared, bad, median IoU)"""
    ious = [(f, s, _iou(d[s], mask[f][s])) for f, d in enumerate(dom) if f < len(mask) for s in d if s in mask[f] and (s, f) not in exempt]
    bad = [x for x in ious if x[2] < min_iou]
    med = float(np.median([x[2] for x in ious])) if ious else 0.0
    return (bool(ious) and len(bad) <= max_bad * len(ious)), len(ious), len(bad), med


# ---------------------------------------------------------------- asset coverage at spec validation
def asset_gaps(spec):
    """species / background the BC spec names that the engine cannot draw, as ONE list. Engine v4 (the default) also needs the species' extreme
    face set (Film.tsx XK: the ECU and reaction overlays) and its measured box (artbox.json): jaguar and anaconda had neither, and the build
    only failed at render."""
    bc, G = spec['bc'], []
    film, rig = (BC_DIR / 'Film.tsx').read_text(), (BC_DIR / 'Rig.tsx').read_text()
    xk = set(re.findall(r"'(\w+)'", re.search(r'const XK=new Set\(\[(.*?)\]\)', film, re.S).group(1)))
    geo = set(re.findall(r'^ (\w+):\{sc:', rig, re.M))
    hab = set(re.findall(r'^ (\w+):\{sky:', film, re.M))
    box = set(json.loads((BC_DIR / 'artbox.json').read_text()))
    for side in ('a', 'b'):
        k = bc[side]
        if k not in LIB['bc']['animals']:
            G.append(f'bc.{side}: species `{k}` is not in library.json bc.animals')
            continue
        if k not in geo:
            G.append(f'bc.{side}: species `{k}` has no body (Rig.tsx GEO)')
        if spec.get('engine', 4) >= 4 and k not in xk:
            G.append(f'bc.{side}: species `{k}` has no extreme face set (Film.tsx XK / art/extreme.tsx)')
        if k not in box:
            G.append(f'bc.{side}: species `{k}` has no measured box (artbox.json)')
    if bc['bg'] not in hab:
        G.append(f'bc.bg: background `{bc["bg"]}` is not drawn (Film.tsx HAB)')
    return G
