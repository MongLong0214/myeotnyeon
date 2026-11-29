"""Find one-frame jumps in a film's per-frame meshes before anything is rendered.

    COMPOSER_WORK=DIR python meshcheck.py            # exit 1 and one line per jump

Every animated mesh family in cache (the surge column, the contents, the sphincter, each action's body) is read frame by frame
in film order, pre-roll first. A frame is a jump when its change in volume or in bounding box stands alone: several times the
change on the frames around it and above a floor. A mesh that arrives or leaves whole counts the same way (absent = volume 0).
The meshes are remeshed every frame, so vertices are not matched; volume and extent carry the same information. Seconds, no
plates. Three reflux drafts each lost a 25-minute render to one such frame (f95, f241, f277) before this existed.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

ISOLATION, WINDOW = 3.5, 4          # times the median change of the frames around it, taken over this many frames each side
FLOOR_VOLUME, FLOOR_BOX = .012, 2.5  # of the family's largest volume; millimetres of bounding-box travel


def volume_box(path):
    d = np.load(path); v, f = d['v'].astype(float), d['f']
    if not len(f): return 0., None
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    return abs(float(np.einsum('ij,ij->i', a, np.cross(b, c)).sum()) / 6), np.concatenate([v.min(0), v.max(0)])


def jumps(volumes, boxes):
    """Indices where the series changes in one step and not around it. volumes: floats (0 = absent); boxes: 6 numbers or None."""
    volumes = np.asarray(volumes, float); top = float(volumes.max()) or 1.
    dv = np.abs(np.diff(volumes))
    db = np.array([0. if a is None and b is None else float(np.ptp(b[:3] - b[3:]) if a is None else np.ptp(a[:3] - a[3:])) if (a is None or b is None) else float(np.abs(np.asarray(b) - np.asarray(a)).max())
                   for a, b in zip(boxes, boxes[1:])])
    found = []
    for series, floor, name in ((dv, FLOOR_VOLUME * top, 'volume'), (db, FLOOR_BOX, 'extent')):
        for i, step in enumerate(series):
            around = np.concatenate([series[max(0, i - WINDOW):i], series[i + 1:i + 1 + WINDOW]])
            if step > floor and step > ISOLATION * max(float(np.median(around)) if len(around) else 0., floor / ISOLATION):
                found.append((i + 1, name, round(float(step), 1), round(float(np.median(around)), 1)))
    return found


def check(cache):
    families = {}
    for path in Path(cache).glob('*[0-9][0-9][0-9][0-9].npz'):
        m = re.fullmatch(r'(.+?)_?(\d{4})', path.stem)
        families.setdefault(m[1], {})[int(m[2])] = path
    out = []
    for name, frames in sorted(families.items()):
        if len(frames) < 8: continue
        order = [s for s in list(range(900, 930)) + list(range(900))]          # the film's clock: pre-roll, then 0..899
        measured = [volume_box(frames[s]) if s in frames else (0., None) for s in order]
        for i, kind, step, around in jumps([m[0] for m in measured], [m[1] for m in measured]):
            t = order[i] - 930 if order[i] >= 900 else order[i]
            if t == 0 and order[i - 1] >= 900: pass
            out.append(dict(mesh=name, frame=t, what=kind, step=step, around=around))
    return out


if __name__ == '__main__':
    import paths
    found = check(paths.CACHE)
    for row in found: print(json.dumps(row))
    print(f'{len(found)} jumps')
    sys.exit(1 if found else 0)
