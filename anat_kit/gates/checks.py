#!/usr/bin/env python3
"""Automated defect checks (one function per class in defects.yaml). Pure python (numpy/PIL), no Blender.
usage: python checks.py all EPISODE_DIR TAG          -> runs every episode-level check, JSON on stdout, exit 1 on any failure
       python checks.py <check> <args...>             -> one check (used by the meta-gate on regression fixtures)
Each check returns (ok, detail). A fixture for a class is an input that MUST make its check fail (gates/fixtures/<id>/)."""
import sys, json, os, glob
import numpy as np
from PIL import Image

def _load(p): return json.load(open(p))

# ---- subject-size: share of the band covered by the subject's projected bbox (alpha > 40), sampled every `step` frames
def subject_size(frames_dir, step=15, min_area=0.40, min_h=0.62, allow=()):
    bad = []; fs = sorted(glob.glob(os.path.join(frames_dir, 'f_*.png')))
    for i in range(0, len(fs), step):
        if any(a <= i <= b for a, b in allow): continue
        a = np.asarray(Image.open(fs[i]).convert('RGBA'))[..., 3] > 40; ys, xs = np.nonzero(a)
        if not len(ys): bad.append((i, 'empty')); continue
        h, w = a.shape; bh = (ys.max() - ys.min()) / h; bw = (xs.max() - xs.min()) / w
        if bh * bw < min_area or bh < min_h: bad.append((i, round(bw * bh, 2), round(bh, 2)))
    return not bad, {'violations': bad[:12], 'n': len(bad)}

# ---- dead time: no declared event (label start/end, beat start) and no large motion for > max_s seconds
def dead_time(frames_dir, episode, fps=30, max_s=2.0, motion_min=0.9):
    fs = sorted(glob.glob(os.path.join(frames_dir, 'f_*.png'))); ev = set()
    for l in episode.get('labels', []): ev.update((l['f0'], l['f1']))
    for b in episode['beats']: ev.add(int(b['t0'] * fps))
    prev = None; mot = []
    for f in fs:
        im = Image.open(f).convert('RGBA'); bg = Image.new('RGBA', im.size, (20, 20, 20, 255)); bg.alpha_composite(im)
        g = np.asarray(bg.convert('L').resize((270, 200))).astype(float); mot.append(0.0 if prev is None else float(np.abs(g - prev).mean())); prev = g
    W = int(max_s * fps); bad = []
    for i in range(0, len(mot) - W, 10):
        if np.mean(mot[i:i + W]) < motion_min and not any(i <= e <= i + W for e in ev): bad.append(i)
    return not bad, {'dead_windows_start_frames': bad[:12], 'n': len(bad)}

# ---- text size: every overlay string at least min px (full-resolution font size)
def text_size(episode, min_px=None):
    min_px = min_px or {'load': 48, 'callout': 48, 'plumb': 48, 'note': 34, 'pill': 48}; bad = []
    for l in episode.get('labels', []):
        need = min_px.get(l['kind'], 48)
        if l.get('size', 54) < need: bad.append((l['id'], l.get('size', 54), need))
    return not bad, {'too_small': bad}

# ---- leaders: callout leader segments (anchor -> label centre) must not intersect each other, per frame
def _seg(a, b, c, d):
    def o(p, q, r): return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0
def leaders_cross(episode, label_pos, W=1080, H=800, auto=True):
    bad = []; cos_ = [l for l in episode.get('labels', []) if l['kind'] == 'callout']
    frames = sorted({int(f) for f in label_pos})
    for f in frames:
        act = [l for l in cos_ if l['f0'] <= f <= l['f1']]; segs = []
        for l in act:
            a = label_pos[str(f)][l['anchor']]; ax, ay = a[0] * W, a[1] * H
            dx, dy = l['dx'], l['dy']
            if auto and len(act) > 1:   # same auto-layout rule as labels2d
                xs = sorted(label_pos[str(f)][c['anchor']][0] for c in act); ys = sorted(label_pos[str(f)][c['anchor']][1] for c in act)
                dx = -260 if label_pos[str(f)][l['anchor']][0] <= xs[0] else 260; dy = -150 if label_pos[str(f)][l['anchor']][1] <= ys[0] else 150
            segs.append(((ax, ay), (ax + dx, ay + dy)))
        for i in range(len(segs)):
            for j in range(i + 1, len(segs)):
                if _seg(*segs[i], *segs[j]): bad.append(f); break
    return not bad, {'crossing_frames': sorted(set(bad))[:12], 'n': len(set(bad))}

# ---- rigid bend: declared chain must share the bend: max joint <= max_share of the chain's total rotation, on every held pose frame
def rigid_bend(pose_dump, chain, frames, max_share=0.45):
    bad = []
    for f in frames:
        a = [abs(pose_dump[str(f)][j]) for j in chain]; tot = sum(a)
        if tot > 6 and max(a) / tot > max_share: bad.append((f, round(max(a) / tot, 2)))
    return not bad, {'rigid_frames': bad[:10]}

# ---- caption truth: each beat's declared evidence must be measurable in the scene dumps
def caption_truth(episode, pose_dump, scene_dump, label_pos=None):
    bad = []
    for bi, b in enumerate(episode['beats']):
        for ev in b.get('evidence', []):
            if ev['type'] == 'pose_delta':   # sum of the listed joints' angles changes by >= min_deg between two frames
                s = lambda f: sum(pose_dump[str(f)][j] for j in ev['joints']); d = abs(s(ev['f1']) - s(ev['f0']))
                if d < ev['min_deg']: bad.append((bi, ev['type'], round(d, 1), ev['min_deg']))
            elif ev['type'] == 'object_scale':   # object visibly present (scale * radius_mm * 2 >= min_mm) at frame f
                v = scene_dump[ev['object']][str(ev['f'])] * ev['radius_mm'] * 2
                if v < ev['min_mm']: bad.append((bi, ev['type'], round(v, 2), ev['min_mm']))
            elif ev['type'] == 'anchors_visible':   # every named anchor projects inside the band on the listed frames (a caption about the ear/shoulder needs them in frame)
                for f in ev['frames']:
                    for a_ in ev['anchors']:
                        x, y = (label_pos or {}).get(str(f), {}).get(a_, (9, 9))
                        if not (0.03 <= x <= 0.97 and 0.03 <= y <= 0.97): bad.append((bi, 'anchor out of frame', a_, f))
            else: bad.append((bi, 'unknown evidence type', ev['type'], 0))
        if b.get('cap') and not b.get('evidence') and b.get('claims_visual', True): bad.append((bi, 'caption without declared evidence', 0, 0))
    return not bad, {'unproven': bad}

def run_all(E, tag):
    ep = _load(E + '/episode.json'); res = {}; frames = f'{E}/frames_{tag}_raw'
    res['subject_size'] = subject_size(frames, allow=tuple(tuple(a) for a in ep.get('subject_size_allow', [])))
    res['dead_time'] = dead_time(frames, ep)
    res['text_size'] = text_size(ep)
    lp = E + '/label_pos.json'; res['leaders_cross'] = leaders_cross(ep, _load(lp)) if os.path.exists(lp) else (False, {'error': 'no label_pos.json'})
    pd = _load(E + '/pose_dump.json'); sd = _load(E + '/scene_dump.json')
    rb = ep.get('rigid_bend_check', {'chain': [0, 1, 2, 3, 4, 5], 'frames': []}); res['rigid_bend'] = rigid_bend(pd, rb['chain'], rb['frames'])
    res['caption_truth'] = caption_truth(ep, pd, sd, _load(lp) if os.path.exists(lp) else None)
    return res

if __name__ == '__main__':
    if sys.argv[1] == 'all':
        r = run_all(sys.argv[2], sys.argv[3]); out = {k: {'ok': bool(v[0]), **v[1]} for k, v in r.items()}; out['pass'] = all(v['ok'] for v in out.values())
        print(json.dumps(out, ensure_ascii=False, indent=1, default=str)); sys.exit(0 if out['pass'] else 1)
