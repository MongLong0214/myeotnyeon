"""Fast pre-render check (2026-11-17): the post-render gates that depend on the picture, run on a handful of half-size stills per shot
BEFORE the 4-10 minute full render, every failure listed at once.

Quiz episodes used to converge one post failure per full build (about 10 builds per episode). The same boxes the full render writes
(`render.cjs <id> pre <frames>`, one webpack bundle and three browsers, ~40 s for 75 frames) feed the same check functions:

  framing           framing.check          heads / bodies / cards inside the safe area, no head jumps (on the sampled frames)
  subtitle_over_head post.subtitle_over_head
  face_visible      post.face_stats        skin pixels of the still inside the head box, best frame per shot
  subject_size      post.subjects          tallest actor box per shot
  layout_repeat     post.layout_repeats    on the exact mid frame of every shot, like the post gate
  longest_same_bg   post.LIMITS            colour-histogram jumps between sampled frames (shot boundaries are sampled on both sides)
  jump_cuts         qa.gate                last frame of shot N against the first of N+1: PySceneDetect's content score > gate.SCENE_CONTENT_THRESHOLD
                                           and the gate's 8x8x8 palette intersection > gate.JUMP_HIST; story-scene cuts exempt like post

Every number is measured on real frames, so a failure here is a failure the full render would also report (framing, subtitle,
layout, face: the sampled frames are a subset of what post sees). subject_size is a max over fewer frames and longest_same_bg may miss
a cut that happens inside a shot, so those two can be pessimistic; a pessimistic failure names the shot, and the full post decides.
Thresholds are the post ones, imported, never copied."""
import json
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np
from PIL import Image

from factory.qa import gate
from factory.shorts import framing, post

FPS = post.FPS
CONC = 3
# the scene score is measured on half-size stills, not the decoded video: ja004 frame 153 scored 26.3 on the still and 27.8 on the video (threshold 27),
# so the precheck flags from 90 % of the gate threshold; the palette test uses the gate's own threshold unchanged
CONTENT_SLACK = .9


def sample_frames(c):
    """frames to render: start, 25 %, mid, 75 % and last frame of every shot (shot boundaries are covered on both sides), plus the exact
    mid frame post.foreground_layouts uses"""
    fr = set()
    n = int(c.get('n') or round(c.get('duration', 0) * FPS))
    for a, b, _ in framing.shot_spans(c):
        for q in (0, .25, .5, .75):
            fr.add(a + int((b - a) * q))
        fr.add(b - 1)
    for _lid, _k, _scene, f0, f1 in post.shot_spans(c):
        fr.add((f0 + f1) // 2)
    return sorted(f for f in fr if 0 <= f < max(n, 1))


def render_pre(bdir, case_id, frames, out, bundle, run=subprocess.run):
    """node render.cjs <id> pre <frames> -> out/f#####.png (540x960) + out/boxes.json"""
    r = run(['node', 'render.cjs', case_id, 'pre', ','.join(map(str, frames))], cwd=bdir, capture_output=True, text=True, timeout=600,
            env={**__import__('os').environ, 'B3_BUNDLE': bundle, 'B3_PRE_OUT': str(out), 'B3_PRE_CONC': str(CONC)})
    if r.returncode != 0:
        raise RuntimeError(f'render.cjs pre exited {r.returncode}: ' + ' | '.join((r.stdout + r.stderr).strip().splitlines()[-3:]))


def _png(out, f):
    return np.asarray(Image.open(Path(out) / f'f{f:05d}.png').convert('RGB'))


def _hist(f540):
    """same colour histogram as post.cadence, on the 108x192 block mean of a 540x960 still"""
    a = f540.reshape(192, 5, 108, 5, 3).mean((1, 3))
    return np.concatenate([np.histogram(a[..., k], 16, (0, 256))[0] for k in range(3)]) / (192 * 108)


def _content_val(a, b):
    """PySceneDetect ContentDetector score of two frames: mean over H, S, V of the mean absolute difference (OpenCV HSV), as scenedetect does"""
    import cv2
    ha, hb = (cv2.cvtColor(x, cv2.COLOR_RGB2HSV).astype(np.float32) for x in (a, b))
    return float(np.abs(ha - hb).mean((0, 1)).sum() / 3)


def _gate_hist(f540):
    """the gate's palette histogram (qa.gate frames(): 360x640 analysis decode, every 2nd pixel, 8 bins per channel)"""
    small = np.asarray(Image.fromarray(f540).resize((360, 640), Image.BILINEAR))[::2, ::2].astype(np.int16) // 32
    h = np.bincount((small[..., 0] * 64 + small[..., 1] * 8 + small[..., 2]).ravel(), minlength=512).astype(np.float32)
    return h / h.sum()


def evaluate(c, out):
    """-> list of (check, detail) failures from the stills and boxes in `out` (see module doc)"""
    out = Path(out)
    B = json.loads((out / 'boxes.json').read_text())
    heads, actors, cards, tov = B['heads'], B['actors'], B['cards'], B['textOv']
    frames = sorted(int(p.stem[1:]) for p in out.glob('f*.png'))
    E = []
    # the framing gate reads a package directory: a scratch copy with only the sampled frames
    fdir = out / 'framing'
    fdir.mkdir(exist_ok=True)
    (fdir / 'case.json').write_text(json.dumps(c))
    for name, d in (('head_boxes.json', heads), ('actor_boxes.json', actors), ('card_boxes.json', cards), ('text_overflow.json', tov)):
        (fdir / name).write_text(json.dumps(d))
    fe = framing.check(fdir)
    if fe:
        E.append(('framing', framing.summary(fe)))
    bad = post.subtitle_over_head(c, heads)
    if bad:
        E.append(('subtitle_over_head', f"subtitle covers a face on {sorted({x[1] for x in bad})} (frames {[x[0] for x in bad][:6]})"))
    # face visibility: best visible face per shot over the sampled frames
    spans = framing.shot_spans(c)
    best = {}
    for f in frames:
        si = next((i for i, (a, e, s) in enumerate(spans) if a <= f < e), None)
        s = spans[si][2] if si is not None else {}
        if si is None or s.get('s') in post.PROP_SCENES or framing.flags(s) & post.FACE_SKIP_FLAGS or post.LIB['kit']['actions'].get(s.get('action'), {}).get('establishing'):
            continue
        fr = None
        for bx in heads.get(str(f)) or []:
            fr = _png(out, f) if fr is None else fr
            st = post.face_stats(fr, bx)
            if st and (si not in best or st[0] > best[si][0]):
                best[si] = (st[0], st[1], f)
    fv = [dict(shot_index=si, scene=spans[si][2].get('s'), action=spans[si][2].get('action'), frames=[spans[si][0], spans[si][1] - 1], best_frame=f,
               skin_frac=round(fr_, 3), skin_px=px) for si, (fr_, px, f) in sorted(best.items())]
    fvb = post.face_visible_errors(fv)
    if fvb:
        E.append(('face_visible', '; '.join(f"{r['scene']}{'/' + r['action'] if r['action'] else ''} frames {r['frames'][0]}-{r['frames'][1]}: skin {r['skin_px']} px / {r['skin_frac']:.2f} of the head box (min {post.FACE_SKIN_PX_MIN} / {post.FACE_SKIN_FRAC_MIN})" for r in fvb)))
    subj = post.subjects(c, actors)
    small = [r for r in subj if r['subject_height'] < post.LIMITS['subject_height_min']]
    if small:
        E.append(('subject_size', '; '.join(f"{r['line']} shot {r['shot'] + 1} `{r['scene']}` frames {r['frames'][0]}-{r['frames'][1]}: character {r['subject_height']:.3f} < {post.LIMITS['subject_height_min']} of frame height" for r in small)))
    lay = post.layout_repeats(post.foreground_layouts(c, actors))
    if lay:
        E.append(('layout_repeat', f"{len(lay)} foreground layouts repeat in more than 2 shots: " + '; '.join(', '.join(g) for g in lay)))
    # same background: histogram jump > .25 between consecutive sampled frames counts as a cut (post.cadence); longest run between cuts
    cuts, prev = [], None
    for f in frames:
        h = _hist(_png(out, f))
        if prev is not None and .5 * np.abs(h - prev).sum() > .25:
            cuts.append(f)
        prev = h
    n = int(c.get('n') or round(c.get('duration', 0) * FPS))
    segs = np.diff([0] + cuts + [n])
    longest = round(float(segs.max()) / FPS, 2)
    if longest > post.LIMITS['longest_same_bg_s_max']:
        i = int(segs.argmax())
        a = ([0] + cuts)[i]
        E.append(('longest_same_bg', f"longest same background about {longest} s (max {post.LIMITS['longest_same_bg_s_max']}), frames {a}-{a + int(segs[i])}: change the set / camera / shot kind of a shot in that range"))
    # jump cuts: a shot boundary the scene detector sees as a cut whose two sides keep the same palette (same background, new camera/pose)
    story = post.story_scene_cuts(c)
    have = set(frames)
    jc = []
    for a, _b, _s in framing.shot_spans(c)[1:]:
        if a - 1 in have and a in have and not any(abs(a - x) <= 2 for x in story):
            fa, fb = _png(out, a - 1), _png(out, a)
            if _content_val(fa, fb) > gate.SCENE_CONTENT_THRESHOLD * CONTENT_SLACK:
                inter = float(np.minimum(_gate_hist(fa), _gate_hist(fb)).sum())
                if inter > gate.JUMP_HIST:
                    jc.append((a, round(inter, 2)))
    if jc:
        E.append(('jump_cuts', f"{len(jc)} cuts keep the same picture content (palette overlap > {gate.JUMP_HIST}): frames {[x[0] for x in jc]} -> give one of the two shots another set, stage or camera"))
    return E


def run(c, pkg, bdir, case_id, render=render_pre):
    """sample, render, evaluate; -> (failures, seconds, number of frames)"""
    t = time.time()
    out = Path(pkg) / 'pre'
    if out.exists():
        shutil.rmtree(out)
    fr = sample_frames(c)
    render(bdir, case_id, fr, out, f'bundle_{case_id}_pre')
    return evaluate(c, out), time.time() - t, len(fr)
