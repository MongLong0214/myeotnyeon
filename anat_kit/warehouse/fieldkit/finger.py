"""Geometry and contact logic of the fingertip operative field. No Blender import.

The field is the second one on the shelf after the great-toe nail unit and follows its conventions: millimetres, origin on the digit's axis under the middle of
the nail, +X toward the working side (radial), +Y dorsal (nail up), +Z distal. The skin is built from the toe's own superellipse cross-section and sstep
(geo.sstep); the nail unit is smaller and the pulp rounder. Everything the instruments touch is here as numbers, so a test can check contact without a renderer:

  skin_x(z)           the radial wall of the finger at the height of the hook plane
  Hook(phi)           an embedded fishhook turned phi degrees about the centre of its own bend (push-through and back-out are that one rotation)
  Hook.depth(p)       how far a point of the wire lies under the skin (negative: outside it)
  PUSH_PHI, OUT_PHI   rotation at which the barb has cleared the skin, and at which the cut hook has left the tunnel
"""
import math
import numpy as np
from .geo import sstep

A0, BD, BP = 8.2, 5.6, 6.8          # half-width, dorsal and palmar half-heights of the distal phalanx's soft tissue (modelled, not from a cited source)
N_EXP = 2.4
Z_TAPER, Z_TIP = 2.0, 11.5
NAIL_W, NAIL_T, BED = 5.4, .5, .55
Z_ROOT, Z_FREE = -8.2, 7.2
Y_HOOK = 2.2                         # height of the hook's plane: on the shoulder of the finger, level with the distal phalanx, where the wall is seen from above
ZS = Y_HOOK - .3                     # section plane: just under the hook, so the wire lies on the cut face
Z_JOINT = -21.0                      # distal interphalangeal crease


def taper(z):
    u = np.clip((np.asarray(z, float) - Z_TAPER) / (Z_TIP - Z_TAPER), 0, 1)
    return (1 - u ** 2.3) ** (1 / 2.3)

def half_width(z):
    z = np.asarray(z, float)
    return A0 * (1 + .05 * np.exp(-((z - Z_JOINT) / 5) ** 2) - .04 * sstep(-30, -42, z)) * taper(z)

def dorsal_b(z): return BD * (1 + .06 * np.exp(-((np.asarray(z, float) - Z_JOINT) / 5) ** 2)) * taper(z)

def plantar_b(z): return BP * (1 - .10 * sstep(-14, -30, np.asarray(z, float))) * taper(z)

def base_y(x, z):
    q = np.clip(np.abs(x) / half_width(z), 0, 1)
    return dorsal_b(z) * (1 - q ** N_EXP) ** (1 / N_EXP)

def skin_x(z, y=Y_HOOK):
    """Radial wall at height y."""
    b = dorsal_b(z) if y >= 0 else plantar_b(z)
    return half_width(z) * (1 - np.clip(abs(y) / np.maximum(b, 1e-6), 0, 1) ** N_EXP) ** (1 / N_EXP)

def window(x, z):
    wx = 1 - sstep(NAIL_W - .3, NAIL_W + .2, np.abs(x))
    wz = sstep(Z_ROOT - .25, Z_ROOT + .25, z) * (1 - sstep(Z_FREE + .5, Z_FREE + 1.8, z))
    return wx * wz

def fold_span(z):
    return sstep(Z_ROOT - 1.5, Z_ROOT + .5, z) * (1 - sstep(Z_FREE - .5, Z_FREE + 1.5, z))

def relief(x, z):
    z = np.asarray(z, float); x = np.asarray(x, float)
    h = -BED * window(x, z)
    h = h + .45 * np.exp(-((np.abs(x) - (NAIL_W + .9)) / .85) ** 2) * fold_span(z)                  # lateral nail folds
    h = h + .55 * np.exp(-((z - (Z_ROOT - 1.1)) / 1.1) ** 2) * (1 - sstep(NAIL_W, NAIL_W + 1.2, np.abs(x)))   # proximal fold
    for zk in (Z_JOINT - 1.2, Z_JOINT + .4, Z_JOINT + 2.0):
        h = h - .32 * np.exp(-((z - zk + .5 * np.sin(x / 2.2 + zk)) / .32) ** 2) * (1 - np.clip(np.abs(x) / 8., 0, 1) ** 4)
    return h

def bed_y(x, z):
    z = np.asarray(z, float)
    zc = np.clip(z, Z_ROOT, Z_FREE - .6)
    y = base_y(x, zc) - BED
    y = y - .12 * np.clip(Z_ROOT - z, 0, None)
    return y - .05 * np.clip(z - (Z_FREE - .6), 0, None) ** 2

def nail_top(x, z): return bed_y(x, z) + NAIL_T * (1 - .3 * sstep(-5, Z_ROOT, z))

def outline(ys=ZS, zmin=-42., n=220):
    """Closed (x, z) outline of the finger in the horizontal plane at height ys; a section polygon."""
    zs = np.concatenate([np.linspace(zmin, 8.5, n), 8.5 + (Z_TIP - 8.5) * np.sin(np.linspace(0, math.pi / 2, 60)[1:-1]) ** 1.0, [Z_TIP - 1e-3]])
    tip = np.array([2.04])
    r = np.stack([skin_x(zs, ys) + .75 * np.exp(-((zs - 2.0) / 1.5) ** 2) + .45 * np.exp(-((zs - .5) / 2.2) ** 2), zs], 1)      # the skin tented over the lodged barb
    return np.vstack([r, (r[::-1] * [-1, 1])[1:]])

def bone():
    """Distal phalanx in the horizontal plane (x, z): flared base at the joint, a waisted shaft and the spade-shaped tuft that carries the pulp. Authored here after the usual anatomy plate; not from a scan."""
    zs = np.linspace(-17., 6.8, 120)
    w = 2.55 + 3.2 * sstep(-12., -16.5, zs) + .75 * np.exp(-((zs - 2.2) / 2.6) ** 2)
    w = w * np.sqrt(np.clip(1 - sstep(3.0, 6.9, zs) ** 3, 0, 1)) * (1 - .1 * sstep(-17, -17.2, zs))
    w = np.maximum(w, .05)
    return np.vstack([np.stack([w, zs], 1), np.stack([-w, zs], 1)[::-1]])


# --------------------------------------------------------------------------------------------- the hook
R, SHANK, WIRE = 4.2, 13.0, .5       # radius of the bend, shank length beyond the bend's tangent point, wire radius (mm)
ZC = -1.6                            # z of the bend's centre
SINK = -1.0                          # the bend's centre lies this far under the skin (negative: above it, so the shank stands clear and only the bend is buried)
ALPHA_TIP, ALPHA_CUT = 60., 22.      # degrees along the bend from its lowest point: the point, and where the cutters bite (behind the barb)
BARB_BACK, BARB_OUT = 1.75, 1.0      # the barb's apex lies this far back along the wire from the point and this far toward the bend's centre
C = np.array([float(skin_x(ZC)) - SINK, Y_HOOK, ZC])


def turn(v, phi):
    """Rotate the in-plane vector (x, z) by phi degrees about the bend's centre: the hook's own motion. Positive phi sends the point out and the shank toward the knuckle."""
    c, s = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    return np.array([v[0] * c + v[1] * s, -v[0] * s + v[1] * c])

def rim(alpha, radius=R):
    """In-plane position (x, z) of the wire at local angle alpha measured from the lowest point of the bend, relative to the centre."""
    a = math.radians(alpha)
    return np.array([-radius * math.cos(a), radius * math.sin(a)])


class Hook:
    """The embedded hook as points. phi=0 is the lodged position: shank straight out of the wound, bend and point in the pulp."""

    def at(self, local, phi):
        """Finger-frame point of an in-plane local offset (x, z) from the centre."""
        p = turn(local, phi)
        return np.array([C[0] + p[0], Y_HOOK, C[2] + p[1]])

    def tip(self, phi): return self.at(rim(ALPHA_TIP), phi)
    def barb_apex(self, phi):
        back = math.degrees(BARB_BACK / R)
        return self.at(rim(ALPHA_TIP - back, R - BARB_OUT), phi)
    def cut_point(self, phi): return self.at(rim(ALPHA_CUT), phi)
    def shank_end(self, phi): return self.at(np.array([SHANK, -R]), phi)
    def wire(self, phi, upto=ALPHA_TIP, n=24):
        return [self.at(rim(a), phi) for a in np.linspace(-90, upto, n)]
    def cut_direction(self, phi):
        """Unit (x, z) tangent of the wire at the cutters' bite, pointing toward the point."""
        a = math.radians(ALPHA_CUT); t = np.array([math.sin(a), math.cos(a)]); t = turn(t, phi)
        return t

    @staticmethod
    def depth(p):
        """Millimetres under the skin (negative: outside it)."""
        return float(skin_x(p[2]) - p[0])

    def sweep_to(self, which, target_depth, lo=0., hi=140.):
        """Smallest phi at which point `which` ('tip', 'barb_apex', 'cut_point') is target_depth under the skin, going outward."""
        f = getattr(self, which)
        for phi in np.arange(lo, hi, .25):
            if self.depth(f(phi)) <= target_depth: return float(phi)
        raise ValueError(which)


HOOK = Hook()
TIP_OUT = HOOK.sweep_to('tip', 0.)                           # the point breaks the skin
PUSH_PHI = HOOK.sweep_to('barb_apex', -.15) + 5.             # the barb stands clear of the skin
CUT_PHI = max(HOOK.sweep_to('cut_point', -.9), PUSH_PHI)     # the cutters' bite is outside too, clear of the skin by the jaw's thickness
def _out():
    for phi in np.arange(0, -200, -.5):
        if max(HOOK.depth(p) for p in HOOK.wire(phi, ALPHA_CUT, 40)) <= -.25: return float(phi)
OUT_PHI = _out()                                             # the cut end has slid back round the bend and out of the wound


def tent_samples(phi, cut=False):
    """Points of the wire that can lift the skin, with the thickness of tissue each must clear: the point and the barb (until they are cut off) and the shallow wire behind them."""
    pts = [] if cut else [(HOOK.tip(phi), WIRE + .3), (HOOK.barb_apex(phi), .35)]
    pts += [(HOOK.at(rim(a), phi), WIRE + .45) for a in np.linspace(ALPHA_TIP - 10 if not cut else ALPHA_CUT + 8, ALPHA_CUT, 5)]
    return pts

def tent(Z, Y, phi, cut=False):
    """Outward lift (mm) of the skin at points (Z, Y) over the hook: the tissue stays above the wire until the point is through, then relaxes around the hole."""
    lift = np.zeros_like(Z, float)
    for p, thick in tent_samples(phi, cut):
        out = -HOOK.depth(p)
        a = max(0., out + thick + .35) * (1 - float(sstep(.15, .75, out)))
        if a > 0: lift = np.maximum(lift, 1.5 * a * np.exp(-(((Z - p[2]) / 1.7) ** 2 + ((Y - p[1]) / 1.5) ** 2)))
    return lift

def crossings(phi, upto=ALPHA_TIP, n=90):
    """z of the places where the wire passes the skin: (entry, exit), None where it does not (the shank is outside, the point may not be through)."""
    pts = [HOOK.at(np.array([q, -R]), phi) for q in np.linspace(SHANK, 0, 40, endpoint=False)] + HOOK.wire(phi, upto, n); d = [HOOK.depth(p) for p in pts]; zin = zout = None
    for k in range(len(pts) - 1):
        if d[k] <= 0 < d[k + 1] and zin is None: zin = float(pts[k][2] + (pts[k + 1][2] - pts[k][2]) * (-d[k]) / (d[k + 1] - d[k]))
        if d[k] > 0 >= d[k + 1]: zout = float(pts[k][2] + (pts[k + 1][2] - pts[k][2]) * d[k] / (d[k] - d[k + 1]))
    return zin, zout
