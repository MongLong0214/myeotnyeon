"""Shots, dissolves, captions and per-frame state of the cavity episode. No Blender import: compose.py and audio.py read it too."""
import math
import numpy as np

N = 900
# (first frame of the dissolve, first frame fully on the incoming shot)
DISSOLVES = [(68, 84), (384, 400), (584, 600), (814, 830), (880, 898)]
# Pacing (coordinator, 29 Nov): the owner's complaints were always "too fast"; 31-34 replacements a minute is what he accepted,
# not a floor. These are the calm moves of draft 2; the bar's motion floor is the only lower limit. Add travel only where it helps follow the procedure.
# Each shot: camera keys (frame, field height mm, aim x, aim z, azimuth rad, elevation rad). Linear in between, eased by `pose`.
SHOTS = {
    'whole':    [(-24, 32.0, -.18, 1.05, -.125, .105), (0, 31.0, -.20, 1.3, -.10, .12), (84, 25.0, -.25, 3.0, -.04, .16)],
    'lesion':   [(60, 23.0, -.10, 4.6, .16, .17), (130, 20.0, -.25, 4.95, .07, .21), (200, 17.6, -.30, 5.1, -.03, .24), (290, 16.6, -.35, 5.15, -.13, .29), (400, 19.6, -.45, 5.2, -.23, .23)],
    'occlusal': [(380, 21.0, -.30, 5.5, .32, .58), (470, 17.6, -.30, 5.65, .13, .70), (540, 17.4, -.30, 5.6, -.02, .64), (600, 19.8, -.30, 5.4, -.15, .55)],
    'layers':   [(580, 20.2, -.30, 4.9, -.21, .18), (660, 17.2, -.30, 5.1, -.07, .26), (740, 17.4, -.30, 5.2, .08, .30), (830, 20.2, -.30, 5.2, .21, .25)],
    'restored': [(810, 22.0, -.30, 6.6, -.30, 1.15), (900, 26.0, -.25, 6.2, -.08, 1.0)],
}
ORDER = ['whole', 'lesion', 'occlusal', 'layers', 'restored', 'whole']
MARKERS = [(0, '충치'), (84, '병소'), (200, '삭제'), (400, '산 처리'), (510, '접착'), (600, '충전'), (762, '다듬기'), (830, '수복 후')]


def shot_of(f, alt=False):
    """(shot name, frame on that shot's own clock). `alt` asks for the incoming shot during a dissolve."""
    k = sum(1 for a, b in DISSOLVES if f >= b)
    if alt:
        k = next(i for i, (a, b) in enumerate(DISSOLVES) if a <= f < b) + 1
    name = ORDER[k]
    return name, (f - N if k == len(ORDER) - 1 else f)


def pose(name, f):
    """Camera values on a Catmull-Rom curve through the shot's keys, so the move never stops or kinks at a key."""
    keys = np.array(SHOTS[name], float); t = keys[:, 0]
    f = float(min(max(f, t[0]), t[-1])); i = int(min(max(np.searchsorted(t, f, side='right') - 1, 0), len(t) - 2))
    u = (f - t[i]) / (t[i + 1] - t[i]); out = []
    for c in range(1, 6):
        v = keys[:, c]; p1, p2 = v[i], v[i + 1]; h = t[i + 1] - t[i]
        m1 = (p2 - v[i - 1]) / (t[i + 1] - t[i - 1]) * h if i > 0 else p2 - p1
        m2 = (v[i + 2] - p1) / (t[i + 2] - t[i]) * h if i + 2 < len(t) else p2 - p1
        out.append(float((2 * u ** 3 - 3 * u ** 2 + 1) * p1 + (u ** 3 - 2 * u ** 2 + u) * m1 + (-2 * u ** 3 + 3 * u ** 2) * p2 + (u ** 3 - u ** 2) * m2))
    return out


def ease(u): u = min(1., max(0., u)); return u * u * (3 - 2 * u)


def growth(f):
    """Reach of the dentin and enamel lesion (1 = final extent). Held before frame 0 so the loop joins."""
    f = max(0, f)
    return .55 + .45 * ease(f / 185.), .86 + .14 * ease(f / 60.)


def films(f):
    """(etchant level mm, etchant amount, adhesive level mm, adhesive amount)."""
    gel_level = 4.1 + 3.4 * ease((f - 412) / 46.); gel_amount = .93 * (1 - ease((f - 478) / 20.))
    bond_level = 4.1 + 3.4 * ease((f - 521) / 33.)
    return gel_level, gel_amount, bond_level, .55


# (frame, tracked label, world point mm, side) while the label is on screen
CALLOUTS = [(98, 132, '법랑질', (-3.9, -.99, 7.0), 'left'), (140, 184, '상아질', (2.3, -.99, 4.75), 'right'),
            (424, 462, '산성 젤', (1.25, -1.0, 5.6), 'right'), (614, 640, '레진', (.55, -1.0, 4.95), 'right')]
