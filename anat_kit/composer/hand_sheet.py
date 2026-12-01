"""Grade the plates render_hand_stills.py wrote with the fishhook master's grade, scale them to 540 x 960, and (optionally) lay them in a comparison sheet.

    python hand_sheet.py PLATES_DIR [--sheet OUT.png] [--photos DIR_OF_REAL_HAND_PHOTOS] [--master FISHHOOK_MASTER.mp4 FRAME ...]

Writes PLATES_DIR/<view>.png (graded, 540 x 960). The sheet has the stills in a row, a row of real photographs (read from disk, for comparison only; never copied into the repo) and a row of
frames of the fishhook master. A photo or frame that is missing is left out.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

VIEWS = ('whole', 'three_quarter', 'palm_base')
GRADE = dict(gain=1.0, gamma=0.8355, contrast=0.1187, sat=0.95)       # the fishhook master's cache/grade.json


def grade(a):
    a = np.clip(a * GRADE['gain'], 0, 1) ** GRADE['gamma']
    c = GRADE['contrast']; a = a + c * (a * a * (3 - 2 * a) - a)
    g = a.mean(-1, keepdims=True); return np.clip(g + (a - g) * GRADE['sat'], 0, 1)


def grade_plates(d, res=(540, 960)):
    outs = []
    for v in VIEWS:
        raw = d / (v + '_raw.png')
        if not raw.exists(): continue
        im = Image.open(raw).convert('RGB').resize(res, Image.LANCZOS)
        Image.fromarray(np.uint8(grade(np.asarray(im, np.float32) / 255.) * 255 + .5)).save(d / (v + '.png')); outs.append(d / (v + '.png'))
    return outs


def master_frames(mp4, frames, out):
    got = []
    for f in frames:
        p = out / ('master_%d.png' % f)
        if not p.exists():
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(mp4), '-vf', 'select=eq(n\\,%d)' % f, '-frames:v', '1', str(p)], check=False)
        if p.exists(): got.append(p)
    return got


def fit(im, h):
    w = int(round(im.width * h / im.height)); return im.resize((w, h), Image.LANCZOS)


def sheet(rows, out, h=640, labels=None):
    rr = []
    for r in rows:
        ims = [fit(Image.open(p).convert('RGB'), h) for p in r]
        if ims: rr.append(ims)
    W = max(sum(i.width for i in r) + 6 * (len(r) + 1) for r in rr)
    S = Image.new('RGB', (W, sum(h + 6 for _ in rr) + 6), (20, 20, 20)); y = 6
    for r in rr:
        x = 6
        for i in r: S.paste(i, (x, y)); x += i.width + 6
        y += h + 6
    S.save(out)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('plates'); ap.add_argument('--sheet'); ap.add_argument('--photos'); ap.add_argument('--master'); ap.add_argument('--frames', type=int, nargs='*', default=[40, 220, 626, 814])
    a = ap.parse_args(); d = Path(a.plates)
    stills = grade_plates(d); print('graded', [p.name for p in stills])
    if a.sheet:
        rows = [stills]
        if a.photos: rows.append(sorted(p for p in Path(a.photos).iterdir() if p.suffix.lower() in ('.jpg', '.jpeg', '.png'))[:4])
        if a.master: rows.append(master_frames(Path(a.master), a.frames, d))
        sheet(rows, Path(a.sheet))
