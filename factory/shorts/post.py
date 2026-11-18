"""Post-render numeric checks for a B3 package (every frame decoded at 108x192, render-time actor boxes) and the
1 fps review sheet. Every check is a number with a fixed limit; nothing here needs taste.

  .venv/bin/python -m factory.shorts.post upload/pkg/<id>_B        -> shorts_checks.json, shorts_checks.md, sheet_1fps.jpg"""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import math

from factory.shorts.core import LIB, fit, em, card_shot_errors, CARD_SHOTS_MAX, PACE

FPS, W, H = 30, 1080, 1920
LIMITS = dict(motion_pct_min=95.0, static_hold_s_max=2.0, bg_changes_per_min_min=PACE['bg_min'], bg_changes_per_min_max=PACE['bg_max'], min_shot_s=PACE['min_shot_s'], flash_per_3s=PACE['flash_per_3s'],
              longest_same_bg_s_max=5.0, loop_seam_max=25.0, subject_height_min=0.40, hook_overlap_frames_max=0)
# gate.py items that PASS on >= 80% of the 15 hand-made reference packages (q038-q046, en001-003, ja001-003; 2026-11-13).
# They block. The rest fail or need review on references too and are listed for REVIEW.md, not blocking.
GATE_BLOCKING = ['static_holds', 'flash_black_frames', 'jump_cuts', 'hook_text_over_face_ocr', 'subtitle_over_face', 'small_characters',
                 'onscreen_text_clip_size', 'hook_title_overstatement', 'loudness_true_peak', 'thumbnail_reuses_frame']


def frames(video, w=108, h=192):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(video), '-vf', f'scale={w}:{h}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3).astype(np.float32)


def cadence(F):
    n = len(F)
    diff = np.abs(F[1:] - F[:-1]).mean((1, 2, 3))
    still = diff <= .25
    run = best = 0
    for s in still:
        run = run + 1 if s else 0
        best = max(best, run)

    def hist(f):
        return np.concatenate([np.histogram(f[..., k], 16, (0, 256))[0] for k in range(3)]) / (f.shape[0] * f.shape[1])
    Hs = np.array([hist(f) for f in F])
    jump = .5 * np.abs(Hs[1:] - Hs[:-1]).sum(1)
    cuts = [i + 1 for i in np.where(jump > .25)[0]]
    segs = np.diff([0] + cuts + [n])
    return dict(frames=n, motion_pct=round(100 * float((diff > .25).mean()), 1), static_hold_s=round((best + 1) / FPS, 2),
                bg_changes_per_min=round(len(cuts) / (n / FPS) * 60, 1), longest_same_bg_s=round(float(segs.max()) / FPS, 2),
                loop_seam=round(float(np.abs(F[-1] - F[0]).mean()), 1)), [int(x) for x in cuts]


def pace_errors(cuts, n, exempt=(), fps=FPS):
    """Shots are the runs between background cuts. None may be shorter than LIMITS min_shot_s, except `exempt` spans [(f0, f1), ...] (impact flashes and ECU
    punches), and those at most LIMITS flash_per_3s per 3 s. -> [error]"""
    edges = [0] + list(cuts) + [n]
    segs = list(zip(edges, edges[1:]))
    lo = LIMITS['min_shot_s'] * fps
    inside = lambda a, b: any(a < y + 1 and b > x - 1 for x, y in exempt)  # noqa: E731   # the short shot touches a flash / ECU span
    E, flash = [], []
    for a, b in segs:
        if b - a < lo - 1e-9:
            if inside(a, b):
                flash.append(a)
            else:
                E.append(f'shot {a / fps:.2f}-{b / fps:.2f} s is {(b - a) / fps:.2f} s, under the {LIMITS["min_shot_s"]} s minimum (not an impact flash or ECU punch)')
    events = []   # one impact flash = the short shots that follow each other within 12 frames (a stinger cuts in and out)
    for a in flash:
        if not events or a - events[-1] > 12:
            events.append(a)
    for a in events:
        if sum(1 for x in events if a <= x < a + 3 * fps) > LIMITS['flash_per_3s']:
            E.append(f'more than {LIMITS["flash_per_3s"]} flash/ECU shot per 3 s from {a / fps:.2f} s')
            break
    return E


def shot_spans(c):
    """[(line id, shot index, scene, f0, f1)] exactly as B3FilmIn splits a line's frames between its shots"""
    out = []
    for u in c['utterances']:
        sh = u.get('shots') or []
        if not sh or u['mode'] == 'loop':
            continue
        n, seg = len(sh), round(u['dur'] / len(sh))
        for k, s in enumerate(sh):
            f0 = u['from_frame'] + k * seg
            f1 = u['from_frame'] + (u['dur'] if k == n - 1 else (k + 1) * seg)
            out.append((u['id'], k, s['s'], f0, f1))
    return out


def subjects(c, boxes):
    """per shot that contains characters: tallest actor box (clipped to the frame) / frame height, max over the shot"""
    rows = []
    for lid, k, scene, f0, f1 in shot_spans(c):
        u = next((x for x in c['utterances'] if x['id'] == lid), None)
        shs = (u or {}).get('shots') or []
        if k < len(shs) and LIB['kit']['actions'].get(shs[k].get('action'), {}).get('establishing'):
            continue  # a deliberate distant / overhead establishing shot: small people are the point
        hs = []
        for f in range(f0, f1):
            bs = boxes.get(str(f)) or []
            hs.append(max([(min(H, b[3]) - max(0, b[1])) / H for b in bs] or [0]))
        if max(hs or [0]) > 0:
            rows.append(dict(line=lid, shot=k, scene=scene, frames=[f0, f1 - 1], subject_height=round(max(hs), 3)))
    return rows


def where(c, f0, f1):
    """(line id, shot index, scene, line mode) of the shot holding most of frames f0..f1"""
    best = None
    for lid, k, scene, a, b in shot_spans(c):
        ov = min(b, f1 + 1) - max(a, f0)
        if ov > 0 and (best is None or ov > best[0]):
            best = (ov, lid, k, scene)
    if best is None:
        return None
    mode = next((u['mode'] for u in c['utterances'] if u['id'] == best[1]), '')
    return best[1], best[2], best[3], mode


def fix_hint(c, lid, k, scene, mode, what):
    """the concrete operator action for a too-small character / subtitle over a face in one shot"""
    if lid == 'L01' or mode == c.get('stage'):
        return (f"the open line always shows the spec stage (its shots are ignored): `{scene}` stage layout bug in B3Kit.tsx -> "
                f"set spec \"stage\" to another stage with a character and report `{scene}` to the CTO; changing L01 shots does nothing")
    if scene == 'react':
        if what == 'face':
            return f"replace {lid} shot {k + 1} with a non-character shot (paper/stamp/money/bubble), or set its y to 1960 (head higher)"
        return f"{lid} shot {k + 1} react: remove sc (or sc >= 2.45) and use y 1960-2090"
    return f"replace {lid} shot {k + 1} `{scene}` with a react close-up shot, rerun --from compile"


def gate_face_detail(c, it):
    """gate subtitle_over_face per span: line, shot, scene, frames, fix"""
    out = []
    for fd in (it or {}).get('findings', [])[:4]:
        f0, f1 = fd['frames']
        w = where(c, f0, f1)
        if w:
            lid, k, scene, mode = w
            out.append(f"{lid} shot {k + 1} `{scene}` frames {f0}-{f1} ({fd['seconds'][0]}-{fd['seconds'][1]} s, see gate/{fd.get('evidence')}): "
                       f"subtitle covers >12% of the detected face -> " + fix_hint(c, lid, k, scene, mode, 'face'))
        else:
            out.append(f"frames {f0}-{f1}: subtitle covers >12% of the detected face (loop line: fix the stage)")
    return '; '.join(out)


def gate_hold_detail(c, it):
    """gate static_holds per span: the line and shot that sit still, and what to use instead"""
    out = []
    for fd in (it or {}).get('findings', [])[:4]:
        f0, f1 = fd['frames']
        w = where(c, f0, f1)
        if w:
            lid, k, scene, mode = w
            out.append(f"{lid} ({mode}) shot {k + 1} `{scene}` frames {f0}-{f1} ({fd.get('dur')} s still) -> replace that shot with a moving one "
                       f"(react with a \"move\", bubble, money) or add a 2nd shot to the line so it is on screen for less time; rerun --from compile")
        else:
            out.append(f"frames {f0}-{f1} ({fd.get('dur')} s still): open/loop line -> pick another stage")
    return '; '.join(out)


def bg_rate_hint(c, m, cuts):
    """which lines to cut shots from (or add to) so background changes/min lands inside the limit"""
    mins = m['frames'] / FPS / 60
    hi = m['bg_changes_per_min'] > LIMITS['bg_changes_per_min_max']
    need = (math.ceil(len(cuts) - LIMITS['bg_changes_per_min_max'] * mins + 1e-9) if hi
            else math.ceil(LIMITS['bg_changes_per_min_min'] * mins - len(cuts) - 1e-9))
    per = []
    for u in c['utterances']:
        n = sum(1 for f in cuts if u['from_frame'] <= f < u['from_frame'] + u['dur'])
        per.append((u['id'], u['mode'], len(u.get('shots') or []), n))
    if hi:
        top = sorted([p for p in per if p[3]], key=lambda p: -p[3])[:4]
        stagey = [a for a, b, k, n in top if n > k + 2]
        cut = [p for p in sorted(per, key=lambda p: -p[3]) if p[2] > 1 and p[0] != 'L01' and p[1] != 'loop']
        msg = f"; {len(cuts)} changes, remove >= {need}. Most changes: " + ', '.join(f"{a} ({b}, {k} shots, {n} changes)" for a, b, k, n in top)
        if stagey:
            msg += (f". {', '.join(stagey)} change far more often than their shots: the stage itself flickers (frames "
                    f"{[f for f in cuts if any(u['id'] in stagey and u['from_frame'] <= f < u['from_frame'] + u['dur'] for u in c['utterances'])][:6]}) -> "
                    f"stage layout bug in B3Kit.tsx: set spec \"stage\" to another stage and report it")
        if cut:
            msg += ". Otherwise drop 1 shot each from " + ', '.join(f"{a} ({b})" for a, b, k, n in cut[:need + 1]) + " (keep <= 2.6 s of speech per shot), rerun --from compile"
        return msg
    cand = [p for p in per if p[1] not in ('loop', 'choices', 'options', 'opinion', 'answer') and p[0] != 'L01' and p[2] < 2]  # a line takes 1-2 shots
    msg = f"; {len(cuts)} changes, add >= {need}"
    if cand:
        msg += ": give a 2nd shot to " + ', '.join(f"{a} ({b})" for a, b, k, _ in cand[:need])
    if len(cand) < need:
        n_fact = sum(1 for p in per if p[1].startswith('fact'))
        msg += (f"{' and' if cand else ':'} add {min(need - len(cand), 4 - n_fact)} fact line(s) with 2 shots each (spec allows 1-4 fact lines, now {n_fact})"
                if n_fact < 4 else "; every line already has 2 shots and 4 facts -> split a long line in two")
    return msg + ", rerun --from compile"


def layout_sig(boxes_mid):
    """foreground layout of one shot: the character boxes (x0, y0, x1, y1) at a mid frame, sorted left to right. The background is ignored on purpose."""
    return sorted([tuple(b[:4]) for b in boxes_mid or []], key=lambda b: (b[0] + b[2]) / 2)


def same_layout(a, b, tol_pos=70, tol_size=.15):
    """two layouts match when they have the same number of characters and every box has a counterpart with a close centre and a close size"""
    if not a or not b or len(a) != len(b):
        return False
    for p, q in zip(a, b):
        cx, cy = (p[0] + p[2]) / 2 - (q[0] + q[2]) / 2, (p[1] + p[3]) / 2 - (q[1] + q[3]) / 2
        pw, ph, qw, qh = p[2] - p[0], p[3] - p[1], q[2] - q[0], q[3] - q[1]
        if abs(cx) > tol_pos or abs(cy) > tol_pos or abs(pw - qw) > tol_size * max(pw, qw, 1) or abs(ph - qh) > tol_size * max(ph, qh, 1):
            return False
    return True


def layout_repeats(sigs, limit=2):
    """sigs: [(label, layout_sig)] in shot order. Groups shots whose foreground layouts match; returns the groups with more than `limit` shots."""
    groups = []
    for lab, sg in sigs:
        if not sg:
            continue
        for g in groups:
            if same_layout(g[0][1], sg):
                g.append((lab, sg)); break
        else:
            groups.append([(lab, sg)])
    return [[x[0] for x in g] for g in groups if len(g) > limit]


def foreground_layouts(c, boxes):
    """per shot: (label, layout) from the actor boxes at the middle frame of the shot (loop line excluded)"""
    out = []
    for lid, k, scene, f0, f1 in shot_spans(c):
        u = next((x for x in c['utterances'] if x['id'] == lid), None)
        if not u or u.get('mode') == 'loop':
            continue
        fm = (f0 + f1) // 2
        out.append((f'{lid}#{k + 1}@{fm}', layout_sig(boxes.get(str(fm)))))
    return out


def verdict_texts(c):
    """frames where two verdict texts are visible at once (q055/q056 11-16: the AnswerHeader of answer2 plus the kit `sentence` overlay doubled the verdict).
    Sources counted per frame: the hook overlay (hook_in .. end of line 1, and the last 24 frames), the answer2 AnswerHeader, and a shot's own `text` overlay
    (kit sentence / gavel: from 45% of its shot to the shot end). Returns the offending frames."""
    n, U = c['n'], c['utterances']
    cnt = [0] * n
    def add(a, b):
        for f in range(max(0, a), min(n, b)):
            cnt[f] += 1
    first, last = U[0], U[-1]
    if c.get('hook_text'):
        add(first['from_frame'] + round(c.get('hook_in_s', 0) * FPS) + 6, first['from_frame'] + first['dur'])
        add(last['from_frame'] + last['dur'] - 16, n)
    for u in U:
        if u['mode'] == 'answer2':
            add(u['from_frame'], u['from_frame'] + u['dur'])
        sh = u.get('shots') or []
        for k, x in enumerate(sh):
            if x.get('text') and u['mode'] != 'loop':
                seg = round(u['dur'] / len(sh)); a = u['from_frame'] + k * seg
                add(a + round(seg * .45), a + (u['dur'] - k * seg if k == len(sh) - 1 else seg))
    return [f for f in range(n) if cnt[f] > 1]


def verdict_ocr_frames(c, probe_rows, band=(1165, 1365)):
    """verdict_once on the rendered pixels (q028s 11-16: header + paper card both said the sentence and the schedule check missed it).
    probe_rows: [{"f": frame, "ocr": [[x0, y0, x1, y1, text, conf], ...]}] from gate/vision/probe.jsonl. A box counts when its text holds the verdict word
    (hook_text line 2, first word, e.g. 무기징역; OCR slips tolerated) and it is outside the subtitle band. Overlapping boxes merge; two or more distinct boxes fail the frame."""
    import difflib
    ht = c.get('hook_text') or []
    word = re.sub(r'[^가-힣0-9]', '', (ht[1].split() or [''])[0]) if len(ht) > 1 else ''
    if len(word) < 3:
        return word, []
    def has(t):
        t = re.sub(r'[^가-힣0-9]', '', t)
        if word in t:
            return True
        n = len(word)
        return any(difflib.SequenceMatcher(None, word, t[i:i + n]).ratio() >= .75 for i in range(max(1, len(t) - n + 1))) if len(t) >= n - 1 else False
    bad = []
    for r in probe_rows:
        boxes = []
        for x0, y0, x1, y1, txt, *_ in r.get('ocr') or []:
            if not has(txt) or band[0] <= (y0 + y1) / 2 <= band[1]:
                continue
            for b in boxes:
                ix = max(0, min(x1, b[2]) - max(x0, b[0])) * max(0, min(y1, b[3]) - max(y0, b[1]))
                if ix > .5 * min((x1 - x0) * (y1 - y0), (b[2] - b[0]) * (b[3] - b[1])):
                    break
            else:
                boxes.append((x0, y0, x1, y1))
        if len(boxes) > 1:
            bad.append(r['f'])
    return word, bad


def hook_overlap(c, boxes):
    """frames where the hook text is on screen and an actor box reaches into the hook band"""
    L = c.get('locale', 'ko')
    h0, h1 = c['hook_text']
    D = LIB['defaults']
    s0, s1 = fit(h0, D['fixed_size']['hook1'], D['fit_box_px']['hook'], L), fit(h1, D['fixed_size']['hook2'], D['fit_box_px']['hook'], L)
    bottom = 150 + 1.25 * s0 + 1.0 * s1
    U = c['utterances']
    first, last = U[0], U[-1]
    vis = list(range(first['from_frame'] + round(c.get('hook_in_s', 0) * FPS), first['from_frame'] + first['dur'])) + list(range(last['from_frame'] + last['dur'] - 16, c['n']))
    bad = [f for f in vis if any(b[1] < bottom - 10 and b[2] > 60 and b[0] < 1020 for b in boxes.get(str(f)) or [])]
    return round(bottom), bad


def hook_text_boxes(c):
    """{frame: [[x0,y0,x1,y1]]} canvas px: the hook text block on every frame it is on screen (same layout as hook_overlap: x 60-1020, y 150 down to the
    two fitted lines). gate.py hook_text_over_face judges head boxes against this, not against the glyph mask."""
    L = c.get('locale', 'ko')
    h0, h1 = c['hook_text']
    D = LIB['defaults']
    s0, s1 = fit(h0, D['fixed_size']['hook1'], D['fit_box_px']['hook'], L), fit(h1, D['fixed_size']['hook2'], D['fit_box_px']['hook'], L)
    box = [60, 150, 1020, round(150 + 1.25 * s0 + 1.0 * s1)]
    first = c['utterances'][0]
    return {str(f): [box] for f in range(first['from_frame'] + round(c.get('hook_in_s', 0) * FPS), first['from_frame'] + first['dur'])}


def caption_boxes(cue, L):
    """drawn subtitle box in canvas px (BStandard captionStyle: centre x540, band y1192-1342, 72 px ko / fitted en, ja)"""
    lines = cue['text'].split('\n')
    size = 72 if L == 'ko' else max(44, min(72, math.floor(860 / max(1e-6, max(em(x, L) for x in lines)))))
    w = max(em(x, L) for x in lines) * size + 20  # + 10 px outline each side
    h = len(lines) * size * 1.04 + 20
    cy = 1192 + 75
    return [540 - w / 2, cy - h / 2, 540 + w / 2, cy + h / 2]


def subtitle_over_head(c, heads, limit=0.12):
    """frames where a drawn subtitle covers more than `limit` of a character's head box (render-time boxes)"""
    L = c.get('locale', 'ko')
    bad = []
    for cue in c['subtitles']:
        sb = caption_boxes(cue, L)
        for f in range(int(cue['start_s'] * FPS), int(cue['end_s'] * FPS)):
            for hb in heads.get(str(f)) or []:
                ix = max(0, min(sb[2], hb[2]) - max(sb[0], hb[0]))
                iy = max(0, min(sb[3], hb[3]) - max(sb[1], hb[1]))
                area = max(1, (hb[2] - hb[0]) * (hb[3] - hb[1]))
                if ix * iy / area > limit:
                    bad.append((f, cue['parent'], round(ix * iy / area, 2)))
    return bad


# Limits from the 22 packages with head_boxes.json (2026-11-17): good shots show >= 13.5k skin px (dimmest, q034 forge 0.048 of its box);
# the en004 drive frame with the head behind the car shows 8.7k px = 0.037 of the head box.
FACE_SKIN_PX_MIN, FACE_SKIN_FRAC_MIN = 12000, 0.04   # visible skin px at 1080x1920; visible skin / head box area
FACE_SKIP_FLAGS = {'enter', 'exit', 'fg', 'loop', 'insert'}
PROP_SCENES = {'paper', 'stamp', 'bubble', 'tally', 'money', 'phone', 'calendar', 'poster'}   # prop shots: a head under them is not a shot with a character


def hangul_ocr(P, conf=.8, min_syllables=2):
    """Hangul the pipeline's own OCR probe (gate/vision/probe.jsonl, every 5th frame, Korean model) read in a video: [(frame, text, conf)].
    Low-confidence reads and single syllables are the Korean model misreading kana or Latin letters (ja001-003: <= 0.69), not signage."""
    from factory.shorts.core import HANGUL
    f = Path(P) / 'gate/vision/probe.jsonl'
    if not f.exists():
        return None
    out = []
    for l in f.read_text().splitlines():
        if l.strip():
            r = json.loads(l)
            out += [(r['f'], o[4], o[5]) for o in r.get('ocr', []) if o[5] >= conf and len(HANGUL.findall(o[4])) >= min_syllables]
    return out


def face_stats(frame540, box):
    """(skin share of the head box, skin px at 1080x1920) for one 540x960 RGB frame and a head box in 1080x1920 px"""
    from factory.qa.gate import skin_mask
    x0, y0, x1, y1 = max(0, box[0] // 2), max(0, box[1] // 2), min(540, box[2] // 2), min(960, box[3] // 2)
    if x1 - x0 < 5 or y1 - y0 < 5:
        return None
    sm = skin_mask(frame540[y0:y1, x0:x1])
    return float(sm.mean()), int(sm.sum()) * 4


def face_visibility(video, c, heads, step=3):
    """Per shot with a character: the best visible face over the shot. gate.py `subtitle_over_face` and `small_characters` only judge
    faces they detect, so a head painted behind the car body (en004 drive, 11-17) had no face to judge and passed. Here the head box
    comes from render-time head_boxes.json (the painted head, hidden parts included) and what is VISIBLE is the share of skin-tone
    pixels of the real video frame inside that box (gate.skin_mask, every `step`th frame, video decoded at 540x960).
    Returns [dict(line, shot, scene, frames, skin_frac, skin_px)] for judged shots (shots flagged enter/exit/fg/insert/loop and
    establishing actions are not judged)."""
    from factory.shorts import framing
    spans = framing.shot_spans(c)
    raw = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', str(video), '-vf', 'scale=540:960', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    best, n = {}, 0
    while True:
        b = raw.stdout.read(540 * 960 * 3)
        if len(b) < 540 * 960 * 3:
            break
        if n % step == 0 and heads.get(str(n)):
            fr = np.frombuffer(b, np.uint8).reshape(960, 540, 3)
            si = next((i for i, (a, e, s) in enumerate(spans) if a <= n < e), None)
            if si is not None and spans[si][2].get('s') not in PROP_SCENES and not (framing.flags(spans[si][2]) & FACE_SKIP_FLAGS) and not LIB['kit']['actions'].get(spans[si][2].get('action'), {}).get('establishing'):
                for bx in heads[str(n)]:
                    st = face_stats(fr, bx)
                    if st is None:
                        continue
                    frac, px = st
                    if frac > best.get(si, (0, 0, 0))[0] or si not in best:
                        best[si] = (frac, px, n)
        n += 1
    raw.wait()
    out = []
    for si, (frac, px, f) in sorted(best.items()):
        a, e, s = spans[si]
        out.append(dict(shot_index=si, scene=s.get('s'), action=s.get('action'), frames=[a, e - 1], best_frame=f, skin_frac=round(frac, 3), skin_px=px))
    return out


def face_visible_errors(rows):
    """shots whose best frame shows fewer than FACE_SKIN_PX_MIN skin pixels or less than FACE_SKIN_FRAC_MIN of the head box"""
    return [r for r in rows if r['skin_px'] < FACE_SKIN_PX_MIN or r['skin_frac'] < FACE_SKIN_FRAC_MIN]


def sheet_1fps(video, out, n):
    tmp = Path(out).with_suffix('')
    tmp.mkdir(exist_ok=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(video), '-vf', 'fps=1:start_time=0.5,scale=216:384', str(tmp / '%03d.png')], check=True)
    fs = sorted(tmp.glob('*.png'))
    cols = 6
    im = Image.new('RGB', (cols * 216, -(-len(fs) // cols) * 404), '#111')
    d = ImageDraw.Draw(im)
    for i, f in enumerate(fs):
        x, y = i % cols * 216, i // cols * 404
        im.paste(Image.open(f), (x, y + 20))
        t = i + .5
        d.text((x + 4, y + 3), f'{t:.1f}s  f{int(t * FPS)}', fill='white')
        f.unlink()
    tmp.rmdir()
    im.save(out, quality=88)
    return len(fs)


def face_crop_box(box, w, h, margin=.18):
    """head box [x0,y0,x1,y1] grown by margin of its size on each side, clamped to the frame; None if nothing is left"""
    x0, y0, x1, y1 = box
    mx, my = (x1 - x0) * margin, (y1 - y0) * margin
    a, b, c, d = max(0, int(x0 - mx)), max(0, int(y0 - my)), min(w, int(x1 + mx)), min(h, int(y1 + my))
    return (a, b, c, d) if c - a >= 8 and d - b >= 8 else None


def faces_1fps(video, boxes_path, out, height=220, cols=8):
    """every head box at the same 1 fps times as sheet_1fps (t+0.5 s), cropped and tiled, so R1 (anything over eyes,
    nose or mouth) is answered from close crops instead of 216 px tiles. Returns the number of crops."""
    hb = json.loads(Path(boxes_path).read_text())
    keys = sorted(int(k) for k in hb)
    if not keys:
        return 0
    tmp = Path(out).with_suffix('')
    tmp.mkdir(exist_ok=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(video), '-vf', 'fps=1:start_time=0.5', str(tmp / '%03d.png')], check=True)
    crops = []
    for i, f in enumerate(sorted(tmp.glob('*.png'))):
        t = i + .5
        fr = int(t * FPS)
        k = min(keys, key=lambda z: abs(z - fr))
        fim = Image.open(f).convert('RGB')
        for j, box in enumerate(hb[str(k)] if abs(k - fr) <= 3 else []):
            cb = face_crop_box(box, *fim.size)
            if cb:
                c = fim.crop(cb)
                crops.append((f'{t:.1f}s f{fr} #{j}', c.resize((max(1, round(c.width * height / c.height)), height))))
        f.unlink()
    tmp.rmdir()
    if not crops:
        return 0
    cw = max(c.width for _, c in crops)
    im = Image.new('RGB', (cols * cw, -(-len(crops) // cols) * (height + 20)), '#111')
    d = ImageDraw.Draw(im)
    for i, (lab, c) in enumerate(crops):
        x, y = i % cols * cw, i // cols * (height + 20)
        im.paste(c, (x, y + 20))
        d.text((x + 4, y + 3), lab, fill='white')
    im.save(out, quality=88)
    return len(crops)


def story_scene_cuts(c):
    """frames where a story shot cuts to another cut of the same story scene (look/v2/stories)"""
    seq = []
    for u in c['utterances']:
        sh = u.get('shots') or []
        if u['mode'] == 'loop' or not sh:
            continue
        seg = round(u['dur'] / len(sh))
        seq += [(u['from_frame'] + k * seg, s) for k, s in enumerate(sh)]
    return [at for (_, a), (at, b) in zip(seq, seq[1:]) if a.get('s') == b.get('s') == 'story' and a.get('scene') == b.get('scene') and a.get('cut') != b.get('cut')]


def run(pkg):
    P = Path(pkg)
    c = json.loads((P / 'case.json').read_text())
    boxes = json.loads((P / 'actor_boxes.json').read_text()) if (P / 'actor_boxes.json').exists() else {}
    F = frames(P / 'video.mp4')
    m, cuts = cadence(F)
    pace_exempt = []
    subj = subjects(c, boxes) if boxes else []
    small = [r for r in subj if r['subject_height'] < LIMITS['subject_height_min'] and r['scene'] not in ('react', 'cell')]
    small += [r for r in subj if r['subject_height'] < LIMITS['subject_height_min'] and r['scene'] in ('react', 'cell')]
    band, hook_bad = hook_overlap(c, boxes) if boxes else (None, [])
    twice = verdict_texts(c)
    pj = P / 'gate/vision/probe.jsonl'
    vword, vocr = verdict_ocr_frames(c, [json.loads(l) for l in pj.read_text().splitlines() if l.strip()]) if pj.exists() else (None, None)
    lay = layout_repeats(foreground_layouts(c, boxes)) if boxes else []
    heads = json.loads((P / 'head_boxes.json').read_text()) if (P / 'head_boxes.json').exists() else None
    sub_head = subtitle_over_head(c, heads) if heads is not None else None
    hg = hangul_ocr(P) if c.get('locale', 'ko') != 'ko' else []
    fv = face_visibility(P / 'video.mp4', c, heads) if heads is not None else None
    fv_bad = face_visible_errors(fv) if fv is not None else []
    g = json.loads((P / 'gate/gate.json').read_text()) if (P / 'gate/gate.json').exists() else {'items': []}
    gi = {i['check']: i for i in g['items']}
    rows = [
        ('motion', m['motion_pct'] >= LIMITS['motion_pct_min'], f"{m['motion_pct']}% of frame pairs move (min {LIMITS['motion_pct_min']})"),
        ('static_hold', m['static_hold_s'] <= LIMITS['static_hold_s_max'], f"longest still run {m['static_hold_s']} s (max {LIMITS['static_hold_s_max']})"),
        ('bg_change_rate', LIMITS['bg_changes_per_min_min'] <= m['bg_changes_per_min'] <= LIMITS['bg_changes_per_min_max'],
         f"{m['bg_changes_per_min']} background changes/min (allowed {LIMITS['bg_changes_per_min_min']}-{LIMITS['bg_changes_per_min_max']})"
         + ('' if LIMITS['bg_changes_per_min_min'] <= m['bg_changes_per_min'] <= LIMITS['bg_changes_per_min_max'] else bg_rate_hint(c, m, cuts))),
        ('min_shot_length', not pace_errors(cuts, m['frames'], pace_exempt), '; '.join(pace_errors(cuts, m['frames'], pace_exempt)[:4]) or f"no shot under {LIMITS['min_shot_s']} s"),
        ('longest_same_bg', m['longest_same_bg_s'] <= LIMITS['longest_same_bg_s_max'], f"longest same background {m['longest_same_bg_s']} s (max {LIMITS['longest_same_bg_s_max']})"),
        ('loop_seam', m['loop_seam'] <= LIMITS['loop_seam_max'], f"last vs first frame {m['loop_seam']}/255 (max {LIMITS['loop_seam_max']})"),
        ('subject_size', bool(boxes) and not small, (f"{len(subj)} character shots, smallest {min([r['subject_height'] for r in subj] or [0]):.2f} of frame height (min {LIMITS['subject_height_min']}); "
                                                     "under: " + '; '.join(f"{r['line']} shot {r['shot'] + 1} `{r['scene']}` frames {r['frames'][0]}-{r['frames'][1]}: character {r['subject_height']:.3f} < {LIMITS['subject_height_min']} of frame height -> " + fix_hint(c, r['line'], r['shot'], r['scene'], next((u['mode'] for u in c['utterances'] if u['id'] == r['line']), ''), 'size') for r in small)) if boxes else 'no actor_boxes.json (render with the current render.cjs)'),
        ('subtitle_over_head', sub_head is not None and not sub_head,
         (f"{len(sub_head)} frames where the subtitle covers >12% of a head; lines {sorted({x[1] for x in sub_head})}, frames {[x[0] for x in sub_head][:6]}"
          if sub_head is not None else 'no head_boxes.json (render with the current render.cjs)')),
        ('face_visible', fv is not None and not fv_bad,
         ((f"{len(fv)} character shots, each shows its face (min {min([r['skin_px'] for r in fv] or [0])} skin px, limit {FACE_SKIN_PX_MIN}; box share limit {FACE_SKIN_FRAC_MIN})" if not fv_bad else
           f"{len(fv_bad)} character shots with the face hidden or too small: " + '; '.join(f"frames {r['frames'][0]}-{r['frames'][1]} `{r['scene']}{'/' + r['action'] if r['action'] else ''}`: {r['skin_px']} skin px, {r['skin_frac']:.3f} of the head box "
                                                                                          f"(min {FACE_SKIN_PX_MIN} px and {FACE_SKIN_FRAC_MIN}) -> a prop or camera covers the head: move the character or the camera so the face is in the open" for r in fv_bad[:4]))
          if fv is not None else 'no head_boxes.json (render with the current render.cjs)')),
        ('card_cap', not card_shot_errors([x.get('s') for u in c['utterances'] if u['mode'] != 'loop' for x in u.get('shots') or []]),
         (card_shot_errors([x.get('s') for u in c['utterances'] if u['mode'] != 'loop' for x in u.get('shots') or []]) or [f'at most {CARD_SHOTS_MAX} stat/card shot per episode: ok'])[0]),
        ('locale_hangul', c.get('locale', 'ko') == 'ko' or (hg is not None and not hg),
         'ko channel: Hangul expected' if c.get('locale', 'ko') == 'ko' else ('no OCR probe (gate/vision/probe.jsonl) -> cannot clear the video of Hangul' if hg is None else
         (f"Hangul painted in a {c.get('locale')} video: " + '; '.join(f'{t} (frame {f}, conf {q:.2f})' for f, t, q in hg[:5]) + ' -> localise or replace the stage/act that paints it') if hg else f"no Hangul in {c.get('locale')} OCR probe")),
        ('verdict_once_ocr', vocr is None or not vocr, ('no OCR probe (gate/vision/probe.jsonl) -> not checked' if vocr is None else (f'verdict word {vword}: two separate texts in rendered frames {vocr[:8]}' if vocr else f'verdict word {vword}: one text per OCR frame'))),
        ('verdict_once', not twice, f"{len(twice)} frames show two verdict texts at once (frames {twice[:6]})" if twice else 'one verdict text per frame'),
        ('layout_repeat', not lay, (f"{len(lay)} foreground layouts repeat in more than 2 shots: " + '; '.join(', '.join(g) for g in lay)) if lay else 'no foreground layout repeats in more than 2 shots'),
        ('hook_over_actor', bool(boxes) and len(hook_bad) <= LIMITS['hook_overlap_frames_max'], f"{len(hook_bad)} hook frames with a character above y={band} (frames {hook_bad[:6]})" if boxes else 'no actor boxes'),
    ]
    # hook-first (11-15 analytics): non-acted share of the 25%-75% window, from the compiled shot timeline; blocking for hook-first specs only
    from factory.shorts.core import middle_nonacted
    share, bad_s, win_s = middle_nonacted([(u['dur'] / FPS, [x['s'] for x in u.get('shots') or []], u['mode'] == 'loop') for u in c['utterances']], c.get('stage'))
    mid_ok = share <= LIB['defaults']['middle_nonacted_max'] + 1e-9
    rows.append(('middle_nonacted', mid_ok or not c.get('hook_first'),
                 f"{share:.0%} of the 25%-75% window non-acted ({bad_s:.1f} of {win_s:.1f} s; max {LIB['defaults']['middle_nonacted_max']:.0%})"
                 + ('' if c.get('hook_first') else ' (legacy spec: reported, not enforced)')))
    # text fit (11-15): measured at render (render.cjs, data-fitgroup/data-fitbox/data-fittext): any label outside its box fails
    tov = json.loads((P / 'text_overflow.json').read_text()) if (P / 'text_overflow.json').exists() else None
    if tov is not None:
        bad = sorted(((int(f), x[0], x[1]) for f, xs in tov.items() for x in xs), key=lambda z: z[0])
        rows.append(('text_overflow', not bad, f'{len(bad)} label-frames outside their box' + (f': {sorted({b[1] for b in bad})[:4]} at frames {[b[0] for b in bad][:6]} (max {max(b[2] for b in bad)} px)' if bad else ' (measured every frame)')))
    # framing (11-15, owner: nothing cut off, stable): heads/bodies/cards inside the safe area, labels in their boxes, no head jumps
    if (P / 'actor_boxes.json').exists():
        from factory.shorts import framing
        fe = framing.check(P)
        rows.append(('framing', not fe, framing.summary(fe)))
    # listening QA (listen.py): what a person listening would catch; blocks like the rows above. ko only: other locales are not calibrated.
    if c.get('locale', 'ko') == 'ko':
        from factory.shorts import listen
        try:
            rows += [(f"listen:{x['check']}", x['ok'], x['detail'][:400]) for x in listen.ensure(P)['rows']]
        except Exception as e:  # stems or models missing: the audio cannot be judged, so the gate fails instead of passing blind
            rows.append(('listen:run', False, f'listen.py could not run: {type(e).__name__}: {str(e)[:200]}'))
    else:
        rows.append(('listen:locale', True, f"locale {c.get('locale')} is not calibrated for listen.py: audio not judged here"))
    for k in GATE_BLOCKING:
        it = gi.get(k)
        ok = bool(it) and it['status'].startswith('PASS')
        det = (it or {}).get('summary', 'gate item missing')[:140]
        if k == 'subtitle_over_face' and not ok and it:
            det += ' -- ' + gate_face_detail(c, it)
        if k == 'static_holds' and not ok and it:
            det += ' -- ' + gate_hold_detail(c, it)
        if k == 'jump_cuts' and not ok and it:  # 11-15 story reenactment: a scene cuts between camera set-ups on ONE set (wide ->
            # over-the-shoulder -> close), which the colour-histogram check reads as a jump cut. Those cuts are exempt; any other finding still blocks.
            sc = story_scene_cuts(c)
            rest = [x for x in it.get('findings', []) if not any(abs(x.get('frame', -99) - b) <= 2 for b in sc)]
            if it.get('findings') and not rest:
                ok, det = True, f'{len(it["findings"])} same-palette cuts, all inside a story scene (camera set-up change on one set): exempt'
            elif rest:
                det += f' -- not story-scene cuts: frames {[x.get("frame") for x in rest][:6]}'
        rows.append((f'gate:{k}', ok, det))
    nonblock = [dict(check=i['check'], id=i['id'], status=i['status'], summary=i['summary'][:160]) for i in g['items'] if i['check'] not in GATE_BLOCKING and not i['status'].startswith('PASS')]
    sheet_n = sheet_1fps(P / 'video.mp4', P / 'sheet_1fps.jpg', m['frames'])
    if (P / 'head_boxes.json').exists():
        faces_1fps(P / 'video.mp4', P / 'head_boxes.json', P / 'faces_1fps.jpg')
    res = dict(pkg=str(P), metrics=m, limits=LIMITS, checks=[dict(check=a, ok=bool(b), detail=d) for a, b, d in rows], subjects=subj,
               gate_pass=sum(1 for i in g['items'] if i['status'].startswith('PASS')), gate_items=len(g['items']), gate_review=nonblock, sheet_1fps=sheet_n,
               ok=all(b for _, b, _ in rows))
    (P / 'shorts_checks.json').write_text(json.dumps(res, ensure_ascii=False, indent=1))
    md = [f"# shorts checks — {P.name}: {'PASS' if res['ok'] else 'FAIL'}", '', '| check | ok | detail |', '|---|---|---|']
    md += [f"| {a} | {'PASS' if b else 'FAIL'} | {d} |" for a, b, d in rows]
    md += ['', f"gate.py: {res['gate_pass']}/{res['gate_items']} PASS. Non-blocking items for REVIEW.md:"] + [f"- {x['check']} ({x['id']}): {x['status']} — {x['summary']}" for x in nonblock]
    (P / 'shorts_checks.md').write_text('\n'.join(md) + '\n')
    return res


if __name__ == '__main__':
    r = run(sys.argv[1])
    print(Path(sys.argv[1], 'shorts_checks.md').read_text())
    sys.exit(0 if r['ok'] else 1)
