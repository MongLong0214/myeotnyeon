"""Shots, dissolves, labels and per-frame state of the reflux episode. No Blender import: compose.py and audio.py read it too."""
import math
import numpy as np
import motion as M

N = 900
DIST = 700.
# (first frame of the dissolve, first frame fully on the incoming shot)
DISSOLVES = [(68, 84), (314, 330), (584, 600), (814, 830), (880, 898)]
# Camera keys: (frame, field height mm, aim x, aim y, aim z, azimuth rad, elevation rad); Catmull-Rom in between.
# Pacing (coordinator, 29 Nov): no added cuts; the camera works in macro and pushes in with the action; motion no less than the approved masters.
SHOTS = {
    'hook':   [(-24, 62., 12., -110., 1142., -.20, .10), (0, 58., 12., -110., 1143., -.16, .11), (84, 74., 11., -106., 1150., .02, .14)],
    'whole':  [(60, 300., 36., -118., 1170., .10, .04), (140, 250., 34., -120., 1150., .03, .06), (214, 150., 24., -118., 1135., -.04, .08),
               (270, 120., 18., -114., 1150., -.10, .10), (330, 135., 16., -112., 1160., -.16, .09)],
    'mucosa': [(310, 80., 10., -104., 1158., .18, .12), (392, 56., 9., -100., 1162., .08, .16), (470, 50., 8., -98., 1166., -.02, .14),
               (540, 44., 7., -96., 1170., -.10, .18), (600, 60., 8., -98., 1166., -.18, .14)],
    'relief': [(580, 170., 28., -118., 1128., -.14, .05), (668, 130., 22., -116., 1140., -.04, .08), (760, 90., 12., -106., 1156., .06, .12), (830, 110., 14., -108., 1150., .14, .10)],
    'closed': [(810, 120., 16., -114., 1140., .12, .08), (900, 200., 30., -118., 1150., -.02, .05)],
}
ORDER = ['hook', 'whole', 'mucosa', 'relief', 'closed', 'hook']


def shot_of(f, alt=False):
    """(shot name, frame on that shot's own clock). `alt` asks for the incoming shot during a dissolve."""
    k = sum(1 for a, b in DISSOLVES if f >= b)
    if alt: k = next(i for i, (a, b) in enumerate(DISSOLVES) if a <= f < b) + 1
    return ORDER[k], (f - N if k == len(ORDER) - 1 else f)


def pose(name, f):
    """Camera values on a Catmull-Rom curve through the shot's keys, so the move never stops or kinks at a key."""
    keys = np.array(SHOTS[name], float); t = keys[:, 0]
    f = float(min(max(f, t[0]), t[-1])); i = int(min(max(np.searchsorted(t, f, side='right') - 1, 0), len(t) - 2))
    u = (f - t[i]) / (t[i + 1] - t[i]); out = []
    for c in range(1, keys.shape[1]):
        v = keys[:, c]; p1, p2 = v[i], v[i + 1]; h = t[i + 1] - t[i]
        m1 = (p2 - v[i - 1]) / (t[i + 1] - t[i - 1]) * h if i > 0 else p2 - p1
        m2 = (v[i + 2] - p1) / (t[i + 2] - t[i]) * h if i + 2 < len(t) else p2 - p1
        out.append(float((2 * u ** 3 - 3 * u ** 2 + 1) * p1 + (u ** 3 - 2 * u ** 2 + u) * m1 + (-2 * u ** 3 + 3 * u ** 2) * p2 + (u ** 3 - u ** 2) * m2))
    return out


def camera(name, t):
    """Aim point, unit direction from the aim to the camera, field height."""
    height, x, y, z, ang, el = pose(name, t)
    return np.array([x, y, z]), np.array([math.sin(ang) * math.cos(el), -math.cos(ang) * math.cos(el), math.sin(el)]), height


def project(point, f):
    """Design-pixel position (540 x 960) of a world point on frame f, by the camera render.py sets."""
    aim, d, height = camera(*shot_of(f))
    forward = -d; right = np.cross(forward, [0, 0, 1.]); right /= np.linalg.norm(right); up = np.cross(right, forward)
    v = np.asarray(point, float) - (aim + DIST * d); depth = float(v @ forward)
    return 270 + 960 * float(v @ right) / (depth * height / DIST), 480 - 960 * float(v @ up) / (depth * height / DIST)


def state(f):
    """Scene frame that holds this moment's meshes (the loop pre-roll -30..-1 is stored on 900..929) and the motion clock."""
    return (N + 30 + f, f) if f < 0 else (f, f)


# (first frame, last frame, label, world point mm, side): one unbroken run each, 1.5 s at full opacity (55 frames with the fades).
CALLOUTS = [(104, 166, '하부식도괄약근', (14.4, -115.5, 1128.), 'right'), (236, 296, '위산', (58., -132., 1098.), 'right'), (404, 464, '식도 점막', (3.5, -99., 1166.), 'right')]
