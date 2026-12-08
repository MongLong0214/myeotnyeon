"""Find one-frame jumps in a film's per-frame meshes before anything is rendered.

    COMPOSER_WORK=DIR python meshcheck.py            # exit 1 and one line per jump

Every animated mesh family in cache (the surge column, the contents, the sphincter, each action's body) is read frame by frame
in film order, pre-roll first, as a series of volumes (absent = 0). Two things are a jump:
  arrival   the mesh is there on one frame and not on the next (or the reverse) with more than ARRIVE of the family's largest
            volume: it arrived or left whole instead of growing or shrinking away. Bar: reflux f277, f264, f890 (pre-roll -10).
  lurch     one step of more than LURCH of the largest volume that is also ISOLATION times the median step around it. Bar: f95.
Calibrated on meshcheck_fixtures.json, the real series of the four refused drafts: each of those frames is found and no other
frame of their windows is. What it does not see: the bar's f241, where the column's volume changes by 5% in a frame like the
frames beside it (the change was in its shape); and anything that is not a mesh (materials, droplets, plates gone black).
Bounding boxes were tried and dropped: the rippled front of a column moves its box 4-9 mm on ordinary frames (64 false alarms).
The meshes are remeshed every frame, so vertices cannot be matched. Seconds, no plates.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

ARRIVE, LURCH, ISOLATION, WINDOW = .04, .12, 3.5, 4


def volume_box(path):
    d = np.load(path); v, f = d['v'].astype(float), d['f']
    if not len(f): return 0., None
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    return abs(float(np.einsum('ij,ij->i', a, np.cross(b, c)).sum()) / 6), np.concatenate([v.min(0), v.max(0)])


def jumps(volumes, boxes=None):
    """[(index, kind, step, median step around)] where the series jumps into index. volumes: floats, 0 = absent."""
    volumes = np.asarray(volumes, float); top = float(volumes.max()) or 1.
    steps = np.abs(np.diff(volumes)); found = []
    for i, step in enumerate(steps):
        around = np.concatenate([steps[max(0, i - WINDOW):i], steps[i + 1:i + 1 + WINDOW]]); middle = float(np.median(around)) if len(around) else 0.
        if (volumes[i] == 0) != (volumes[i + 1] == 0) and step > ARRIVE * top: found.append((i + 1, 'arrival', round(float(step), 1), round(middle, 1)))
        elif step > LURCH * top and step > ISOLATION * middle: found.append((i + 1, 'lurch', round(float(step), 1), round(middle, 1)))
    return found


def cracks(st):
    """Frames where a shatter's stone goes from whole to grains (progress .3-.42, pstate.progress): the plan's own change, not a jump."""
    return {f for a in getattr(st, 'actions', []) if a.get('family') == 'shatter'
            for f in range(int(a['start'] + .3 * (a['end'] - a['start'])), int(a['start'] + .42 * (a['end'] - a['start'])) + 2)}


def boundaries(cache):
    """Film frames where the plan itself changes the picture: step starts and ends and the frames of each dissolve."""
    try:
        from state import State
        st = State()
        return sorted(set(st.starts) | set(st.ends) | {f for a, b in st.dissolves for f in (a, b)} | cracks(st))
    except Exception:
        return []


def check(cache, declared=None, n=900):
    """Jumps in every animated mesh family of `cache`. A mesh that is born or ends on a declared boundary (within a frame of a step
    start or end or a dissolve) is the plan's own change, not a jump: an action's body begins with its step, and a reshaped part is
    swapped for its action mesh there. After its last numbered frame an action lives on as NAME_final.npz, which is read as its
    volume from then on, so the hand-over to the end state is not a departure. (요로결석, 29 Nov: seven such births and hand-overs
    were reported as arrivals and the day's run was thrown away.)"""
    declared = boundaries(cache) if declared is None else list(declared)
    families = {}
    for path in Path(cache).glob('*[0-9][0-9][0-9][0-9].npz'):
        m = re.fullmatch(r'(.+?)_?(\d{4})', path.stem)
        families.setdefault(m[1], {})[int(m[2])] = path
    out = []
    order = list(range(n, n + 30)) + list(range(n))               # the film's clock: pre-roll, then 0..n-1 (n = 900 for a 30 s film)
    clock = lambda s: s - (n + 30) if s >= n else s
    for name, frames in sorted(families.items()):
        if len(frames) < 8: continue
        volumes = [volume_box(frames[s])[0] if s in frames else 0. for s in order]
        final = Path(cache) / f'{name}_final.npz'
        if final.exists():
            last = max(i for i, s in enumerate(order) if s in frames); held = volume_box(final)[0]
            volumes[last + 1:] = [held] * (len(order) - last - 1)
        for i, kind, step, around in jumps(volumes):
            t = clock(order[i])
            if any(abs(t - b) <= 1 for b in declared): continue
            out.append(dict(mesh=name, frame=t, what=kind, step=step, around=around))
    return out


if __name__ == '__main__':
    import paths
    found = check(paths.CACHE)
    for row in found: print(json.dumps(row))
    print(f'{len(found)} jumps')
    sys.exit(1 if found else 0)
