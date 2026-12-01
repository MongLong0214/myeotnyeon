"""Geometry of the carpal-tunnel operative field, in numbers. No Blender import.

The hand lies on its back on the drape, palm up. Millimetres; origin on the palm's skin over the middle of the incision; +X toward the thumb (radial, to the right in the
picture), +Y up (palmar), +Z toward the wrist (toward the camera), so the fingers and the distal end of the ligament lie toward -Z. All depths are measured down from the skin.

  skin_top(x, z)       the palm's skin surface (a dome with the thenar and hypothenar bulges and a cupped middle), before any incision
  depth(x, z, st)      mm the wound's surface lies under the skin line: the skin edges held apart by two retractors, the fat and fascia taken down to the transverse carpal ligament
                       (its top at LIG_TOP), the ligament divided along x = XL as far as the blade has gone, its two edges parted
  nerve_profile(z, st) the median nerve's half-width and half-thickness along its length (pinched where the ligament pressed, swollen above it)
  section(...)         the wrist cut across the carpal tunnel at z = ZC: signed distances of every structure on the face (bones, the ligament as a roof, nine tendons, the nerve,
                       thenar and hypothenar muscle, the ulnar vessels, skin), for the shader to cut crisp edges with
Everything the instrument touches is here as numbers, so a test can check contact without a renderer. The numbers are modelled after the usual anatomy plate (ligament about
1.5-2 mm thick and 30-35 mm long, canal 20 x 12 mm, median nerve 4-5 mm wide and 1.5-2 mm thick directly under the roof); not from a scan.
"""
import math
import numpy as np
from .geo import sstep

HX0 = 3.                     # x of the hand's midline: the incision lies ulnar of it, so the little-finger edge of the hand is near the picture's edge
HS = 32.                     # thickness of the hand under the origin, so the drape lies at y = -HS
LIG_TOP, LIG_T = 5.2, 1.8    # depth of the ligament's upper surface, and its thickness
CANAL_FLOOR = 12.4           # depth of the synovial floor of the canal under the parted ligament
XL = -1.0                    # x of the line the blade divides the ligament on (ulnar to the nerve)
Z_LIG = (-20., 18.)          # distal and proximal ends of the ligament
Z_INC = 15.6                 # half-length of the skin incision
Z_START, Z_END = 13.4, -16.8 # the blade enters at the proximal end and runs distally
NERVE_X, NERVE_Y = 1.9, -8.3 # centre of the nerve's section (x, y) under the roof
ZC = 5.0                     # the plane the wrist is cut at in the section views


def se(u, n=2.6):
    return (1 - np.clip(np.abs(u), 0, 1) ** n) ** (1 / n)


def half_width(z):
    z = np.asarray(z, float); return 22.5 + 5.0 * sstep(0, -50, z) - .5 * sstep(10, 40, z)

def thickness(z):
    z = np.asarray(z, float); return HS - 2. * sstep(-20, -60, z) + 3.5 * sstep(20, 50, z)

def yc(z): return -HS + thickness(z) / 2


def skin_top(x, z):
    x = np.asarray(x, float); z = np.asarray(z, float)
    T = thickness(z); y = yc(z) + T / 2 * se((x - HX0) / half_width(z))
    y = y + 3.4 * np.exp(-(((x - 16.5) / 7.5) ** 2 + ((z + 23) / 19) ** 2)) + 2.1 * np.exp(-(((x + 17) / 6.5) ** 2 + ((z + 17) / 17) ** 2))     # thenar and hypothenar bulges
    y = y - 1.5 * np.exp(-((x + 1) ** 2 / 110 + (z + 34) ** 2 / 420))                                                                          # the cupped palm
    y = y - .55 * np.exp(-((z - 21.5 + .018 * x * x) / .7) ** 2) * (1 - sstep(16, 24, np.abs(x)))                                              # distal wrist crease
    y = y - .38 * np.exp(-((z - 27.5 + .012 * x * x) / .6) ** 2) * (1 - sstep(16, 24, np.abs(x)))                                              # proximal wrist crease
    thenar = np.abs(x - 9.5 + .00035 * (z + 8) ** 2 * 10 - (z + 8) * .22) * .8 + .0 * z
    y = y - .55 * np.exp(-(((x - (6 + .5 * (z + 40) * .45 + .006 * (z + 40) ** 2)) / .6)) ** 2) * sstep(30, 5, z) * sstep(-62, -34, z)             # thenar crease
    return y


def crease(x, z):
    """0-1 density of the palm's skin lines (for the shader to darken and pool wash in)."""
    x = np.asarray(x, float); z = np.asarray(z, float)
    c = np.exp(-((z - 21.5 + .018 * x * x) / .5) ** 2) * (1 - sstep(16, 24, np.abs(x))) + .7 * np.exp(-((z - 27.5 + .012 * x * x) / .45) ** 2) * (1 - sstep(16, 24, np.abs(x)))
    c = c + .8 * np.exp(-(((x - (6 + .5 * (z + 40) * .45 + .006 * (z + 40) ** 2)) / .5)) ** 2) * sstep(30, 5, z) * sstep(-62, -34, z)
    return np.clip(c, 0, 1)


# --------------------------------------------------------------------------------------------- the wound
W_SKIN = 10.0                 # half-width of the skin opening at its middle when the retractors hold it
WALL = 4.4                   # mm over which the wound's wall runs from the skin edge down to the ligament's level


def skin_half(z, open_=1.):
    z = np.asarray(z, float)
    return W_SKIN * open_ * (np.clip(1 - np.abs(z / Z_INC) ** 3.2, 0, 1)) ** (1 / 3.2)


def xl_of(z):
    z = np.asarray(z, float); return XL + .22 * np.sin(z / 5.3 + 1.1) + .10 * np.sin(z / 2.1)


def gap_of(z, st):
    """Half-width of the parted ligament along z: zero where the blade has not been, a thin cut at the blade, and opening with the time since the blade passed."""
    z = np.asarray(z, float); zt = st['tip_z']
    since = np.clip((z - zt) / 6.0, 0, 1)                     # how far behind the blade this point is, in units of the 6 mm the edges take to spring apart
    g = st['gap'] * sstep(0, 1, since) ** .85
    g = np.where(z > zt, np.maximum(g, .10 + .2 * st['gap'] * sstep(0, 1, since)), 0.)
    return g * (z < Z_LIG[1] + .5)


def depth(X, Z, st):
    """Depth under the skin line of the wound's surface at (X, Z)."""
    ws = skin_half(Z, st.get('open', 1.)) * (1 + .03 * np.sin(Z * .85 + .5) + .012 * np.sin(Z * 2.4 + 2.))      # the cut skin edge is not a ruled line
    t_ = np.clip((ws - np.abs(X)) / WALL, 0, 1); a = .4 * sstep(0, 1, t_) + .6 * t_
    a = np.where(ws > .05, a, 0.)
    D = LIG_TOP * a
    D = D + .06 * np.sin(X * 2.3 + Z * .7) * a * (1 - a) * 4     # the cut skin edge and fat shoulder are not a clean line
    g = gap_of(Z, st); xl = xl_of(Z)
    gf = g * (1 + .09 * np.sin(Z * 2.1 + 1.3) + .025 * np.sin(Z * 3.4 + .4) + .012 * np.sin(Z * 7.7 + 3.))       # the cut edges of the ligament are frayed, not ruled
    cut = (CANAL_FLOOR - LIG_TOP) * sstep(0, 1, (gf - np.abs(X - xl)) / .30) * (g > .05)
    D = D + cut * a
    # fibres still holding across the gap: thin bridges at fixed places along the cut that let go, one after another, as the edges part
    for zk, thr in ((11.9, 1.0), (7.1, 1.9), (3.3, 2.6), (-1.6, 1.4), (-5.4, 3.0), (-10.2, 2.2)):
        b = np.exp(-((Z - zk) / .075) ** 2) * (np.abs(X - xl) < gf) * np.clip((thr - g) / .45, 0, 1) * (g > .3)
        D = D * (1 - b) + (LIG_TOP + .55 + .25 * np.sin(X * 4.1)) * b
    return D


def nerve_profile(z, st):
    """(half-width, half-thickness) of the nerve along z. `squeeze` 0 = relaxed, 1 = held by the ligament: pinched flat under the ligament (z within +-8), swollen on its proximal side."""
    z = np.asarray(z, float); q = st['squeeze']
    pinch = np.exp(-((z + 1.5) / 6.2) ** 2); bulge = np.exp(-((z - 11.5) / 5.5) ** 2)
    a = 2.45 * (1 + .52 * q * pinch + .10 * q * bulge)
    b = 1.28 * (1 - .52 * q * pinch + .55 * q * bulge)
    return a, b


# --------------------------------------------------------------------------------------------- the wrist cut across the canal
# the nine tendons in the canal: (x, y, radius) in the relaxed state; then the nerve and the bones. Section coordinates are the scene's (x, y at z = ZC).
TENDONS = [(-8.9, -11.7, 1.78), (-5.6, -10.9, 2.12), (-1.3, -11.6, 2.28), (3.0, -11.2, 1.92), (7.3, -11.7, 2.05),
           (-7.2, -15.4, 1.82), (-3.1, -15.7, 2.08), (1.2, -15.3, 1.78), (5.2, -15.7, 2.02)]
FLAT = (.92, .86, .90, .84, .93, .88, .94, .85, .91)      # each tendon's height against its width: not nine identical discs
BONES = [(0., -23.4, 7.8, 4.9), (-10.6, -18.9, 5.6, 5.2), (7.4, -21.2, 5.0, 4.5), (13.0, -17.6, 5.2, 5.4), (-5.5, -22.5, 4.5, 4.0), (-15.0, -21.0, 4.0, 4.6), (-10.9, -12.6, 2.1, 3.3), (11.6, -11.4, 2.4, 3.2)]
VESSELS = [(11.2, -6.4, .85, .75), (-13.2, -8.5, .65, .6), (13.9, -3.8, .6, .6), (-18.2, -5.2, .65, .6)]      # small arteries and veins in the fat and at the muscle edges
EXTENSORS = [(-14.0, -29.4, 1.4, .8), (-9.0, -29.8, 1.5, .8), (-3.0, -30.0, 1.6, .85), (3.0, -29.9, 1.5, .8), (9.5, -29.5, 1.4, .8), (15.0, -28.4, 1.5, .8)]


def _ell(x, y, cx, cy, a, b, ang=0.):
    c, s = math.cos(ang), math.sin(ang); u = (x - cx) * c + (y - cy) * s; v = -(x - cx) * s + (y - cy) * c
    return np.sqrt((u / a) ** 2 + (v / b) ** 2) - 1.


def _dist(f, x, y, e=.02):
    """Distance estimate of an implicit function: f / |grad f|."""
    gx = (f(x + e, y) - f(x - e, y)) / (2 * e); gy = (f(x, y + e) - f(x, y - e)) / (2 * e)
    return f(x, y) / np.maximum(np.hypot(gx, gy), 1e-6)


def tcl_y(x, lift=0.):
    """The ligament's upper surface across the canal: a shallow arch, in mm of y."""
    x = np.asarray(x, float); return -LIG_TOP - .55 * (x / 11.) ** 2 + lift


def nerve_oval(st):
    """(half-width, half-thickness, centre y) of the median nerve's section. Relaxed it is a plump oval; squeeze 1 holds it flat and wide against the roof's underside;
    `round` (0-1) is the roof letting go, the nerve filling out again and rising into the gap with the contents (`rise`)."""
    q = st['squeeze']; r = st['round']
    a = 2.95 * (1 + .60 * q) * (1 - .10 * r)
    b = 1.45 * (1 - .60 * q) + .56 * r
    roof_bottom = float(tcl_y(NERVE_X)) - LIG_T
    return a, b, roof_bottom - b - .10 + st['rise'] * .95


def section(X, Y, st, want=None):
    """Signed distances (negative inside, mm) of every structure on the cut face at the points (X, Y) for the state `st`:
    squeeze 0-1 (swollen contents, flattened nerve), gap (half-width of the parted roof), rise (how far the contents have come up into the roof, mm), flat (0-1: the roof's tension)."""
    out = {}; w = lambda *k: want is None or any(n in want for n in k)
    q = st['squeeze']; rise = st['rise']
    hw = float(half_width(ZC)); hh = float(thickness(ZC)) / 2; cy = float(yc(ZC))
    fo = lambda x, y: (np.abs((x - HX0) / hw) ** 2.6 + np.abs((y - cy) / hh) ** 2.6) ** (1 / 2.6) - 1.
    if w('out'): out['out'] = np.ma.getdata(_dist(fo, X, Y)) * min(hw, hh) * .62          # a scaled estimate is enough for the band widths
    # roof: a band between two arcs, spanning from the hook of the hamate/pisiform to the trapezium ridge, parted at XL
    top = tcl_y(X, 0.); bot = top - LIG_T
    xr = (X + .3) / 12.0
    roof = np.maximum(np.maximum(Y - top, bot - Y), (np.abs(xr) - 1.0) * 4.0)
    g = st['gap']; xl = XL + .3 * math.sin(.7)
    gapd = g - np.abs(X - xl)
    out['tcl'] = np.maximum(roof, gapd)       # the roof minus the parted gap
    out['gapd'] = gapd
    if w('canal'): out['canal'] = np.maximum(np.maximum(Y - (tcl_y(X) - LIG_T), np.abs(X + .3) - 11.6), -20.3 - Y)
    # contents
    sw = 1 + .15 * q
    d = np.full(X.shape, 9.)
    ids = np.zeros(X.shape); lx = np.zeros(X.shape); ly = np.zeros(X.shape)
    for k, (x, y, r) in enumerate(TENDONS):
        if not w('ten', 'tid', 'tlx', 'tly'): break
        yy = y + rise * (.7 + .3 * (y > -14)) + .85 * q + st.get('glide', 0.) * (.75 if k % 2 else -.55) * (1 + .3 * (k % 3))
        cx = x * (1 + .02 * q)
        # the swollen contents press up against the roof: those at the top lose height rather than pass through it
        dk = _dist(lambda a, b: _ell(a, b, cx, yy, r * sw, r * sw * FLAT[k] * (1 - .06 * q)), X, Y)
        sel = dk < d; d = np.where(sel, dk, d); ids = np.where(sel, k + 1, ids); lx = np.where(sel, X - cx, lx); ly = np.where(sel, Y - yy, ly)
    if w('ten', 'tid', 'tlx', 'tly'): out['ten'] = d; out['tid'] = ids; out['tlx'] = lx; out['tly'] = ly
    # nerve: an oval under the roof; held flat and wide by it when squeezed, round and fuller when the roof lets go
    nx = NERVE_X; a, b, ny = nerve_oval(st)
    if w('nrv', 'nlx', 'nly'):
        ang = math.radians(-5)
        out['nrv'] = _dist(lambda x_, y_: _ell(x_, y_, nx, ny, a, b, ang=ang), X, Y)
        c_, s_ = math.cos(ang), math.sin(ang)
        out['nlx'] = ((X - nx) * c_ + (Y - ny) * s_) / a; out['nly'] = (-(X - nx) * s_ + (Y - ny) * c_) / b      # position in the nerve's own unit oval, so its fascicles stay put as it changes shape
    # bones
    if w('bone'):
        bd = np.full(X.shape, 9.)
        for (x, y, a_, b_) in BONES: bd = np.minimum(bd, _dist(lambda x_, y_: _ell(x_, y_, x, y, a_, b_), X, Y))
        out['bone'] = bd
    # muscles (thenar on the thumb side, hypothenar on the little-finger side) and the vessels beside the hook
    if w('musc'): out['musc'] = np.minimum(_dist(lambda x, y: _ell(x, y, 17.8, -9.0, 7.2, 4.4, math.radians(-12)), X, Y), _dist(lambda x, y: _ell(x, y, -17.6, -9.0, 6.0, 3.8, math.radians(10)), X, Y))
    if w('ves'):
        out['ves'] = np.minimum(_dist(lambda x, y: _ell(x, y, -13.8, -4.3, 1.5, 1.4), X, Y), _dist(lambda x, y: _ell(x, y, -16.1, -4.6, .9, .8), X, Y))
        for (vx, vy, va, vb) in VESSELS: out['ves'] = np.minimum(out['ves'], _dist(lambda x, y: _ell(x, y, vx, vy, va, vb), X, Y))
    if w('ext'):
        ext = np.full(X.shape, 9.)
        for (x, y, a_, b_) in EXTENSORS: ext = np.minimum(ext, _dist(lambda x_, y_: _ell(x_, y_, x, y, a_, b_), X, Y))
        out['ext'] = ext
    return out
