"""Shots, dissolves, captions and per-frame state of the cavity episode. No Blender import: compose.py and audio.py read it too."""
import math
import numpy as np

N = 900
# (first frame of the dissolve, first frame fully on the incoming shot)
DISSOLVES = [(68, 84), (384, 400), (584, 600), (814, 830), (880, 898)]
# Pacing (coordinator, 29 Nov): no added cuts or fast transitions; 31-34 replacements a minute is what the owner accepted, not a floor.
# Draft 4 was rejected as too static: the camera now works in macro and pushes in with the action, and the motion target is the
# approved masters (13.8-19.2), not the floor.
# Each shot: camera keys (frame, field height mm, aim x, aim z, azimuth rad, elevation rad). Linear in between, eased by `pose`.
SHOTS = {
    'hook':     [(-24, 10.8, -.30, 6.15, -.36, .52), (0, 10.4, -.30, 6.15, -.29, .48), (84, 15.5, -.30, 5.6, -.05, .30)],
    'lesion':   [(60, 21.0, -.30, 4.3, .14, .16), (130, 18.5, -.30, 4.8, .05, .20), (200, 15.0, -.30, 5.4, -.04, .26), (250, 12.6, -.30, 5.9, -.12, .34),
                 (300, 12.0, -.45, 5.6, -.02, .30), (350, 12.6, -.20, 5.3, .10, .36), (400, 16.0, -.30, 5.3, .22, .28)],
    'occlusal': [(380, 19.0, -.30, 5.6, .34, .56), (440, 14.0, -.30, 6.0, .18, .72), (500, 13.5, -.30, 5.9, .02, .66), (560, 14.5, -.30, 5.8, -.10, .62), (600, 17.0, -.30, 5.5, -.20, .54)],
    'layers':   [(580, 18.0, -.30, 5.0, -.24, .18), (640, 13.5, -.30, 5.5, -.10, .26), (700, 14.5, -.30, 5.4, .04, .22), (760, 13.5, -.30, 5.9, .16, .32), (830, 17.0, -.30, 5.4, .28, .24)],
    'restored': [(810, 20.0, -.30, 6.6, -.34, 1.15), (900, 25.0, -.25, 6.2, -.04, 1.0)],
}
ORDER = ['hook', 'lesion', 'occlusal', 'layers', 'restored', 'hook']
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
    return .68 + .32 * ease(f / 170.), .93 + .07 * ease(f / 70.)


def films(f):
    """(etchant level mm, etchant amount, adhesive level mm, adhesive amount)."""
    gel_level = 4.1 + 3.4 * ease((f - 412) / 46.); gel_amount = .93 * (1 - ease((f - 478) / 20.))
    bond_level = 4.1 + 3.4 * ease((f - 521) / 33.)
    return gel_level, gel_amount, bond_level, .55


def project(point, f):
    """Design-pixel position (540 x 960) of a world point on frame f, by the same camera render.py sets (63 mm away, vertical field = height)."""
    name, t = shot_of(f)
    height, x, z, ang, el = pose(name, t)
    aim = np.array([x, -.32, z]); d = np.array([math.sin(ang) * math.cos(el), -math.cos(ang) * math.cos(el), math.sin(el)])
    forward = -d; right = np.cross(forward, [0, 0, 1.]); right /= np.linalg.norm(right); up = np.cross(right, forward)
    v = np.asarray(point, float) - (aim + 63. * d); depth = float(v @ forward)
    return 270 + 960 * float(v @ right) / (depth * height / 63.), 480 - 960 * float(v @ up) / (depth * height / 63.)


# (first frame, last frame, label, world point mm, side). Owner, 29 Nov: a label is shown once and holds 1.5 s at full opacity;
# with 5 fading frames at each end that is at least 55 frames. compose.py refuses a label that leaves the safe field or comes back.
CALLOUTS = [(134, 194, '상아질', (1.6, -.99, 4.45), 'right'), (418, 476, '산성 젤', (.9, -1.0, 5.6), 'right'), (606, 666, '레진', (.55, -1.0, 4.95), 'right')]
