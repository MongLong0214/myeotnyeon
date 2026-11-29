"""Shared geometry constants for the tracheostomy scene. Units are millimetres in the local frame:
origin on the anterior tracheal wall between rings 2 and 3, +X patient right-to-left axis,
+Y anterior, +Z cranial along the tracheal axis."""
import numpy as np

D = 14.0            # skin above the anterior tracheal wall at the origin
Z0, Y0 = 4.47, 7.5  # flange hub centre (underside of the seated flange)
YL = -9.4           # tube axis at the tip, inside the lumen
R = Y0 - YL         # radius of the tube arc
RT, RI = 3.5, 2.75  # modelled tube: outer diameter 7.0 mm, sized so that it passes the one-ring window with no wall movement
LS = 9.0            # straight distal segment beyond the quarter arc
OBT = 2.5           # obturator protrusion
RC = 3.8            # clearance radius used for the soft-tissue tract
C = np.array([Y0, Z0 - R])               # centre of the arc: the tube is seated by rotating about it
PITCH = 7.6
WIN_LO, WIN_H, WIN_W = -3.57, 10.54, 5.6  # window: anterior second ring with the membranes above and below it
PHI_X = np.arcsin((Y0 + .75) / R)        # arc angle where the tube axis crosses the tracheal wall
PSI_A = np.pi / 2 - PHI_X                # rotation that brings the end of the arc to the wall
T_A = LS + OBT + 13.0                    # distance the straight tip is advanced along its own axis
ZC, LI = 2.0, 17.0  # skin incision centre and half-length
A_MAX = 11.0        # retracted half-width
TA, TB, YC = 10.5, 10.0, -10.0           # tracheal outer semi-axes and centre
POST = -18.5                             # posterior outer wall
WALL = 1.5
RINGS = [9.3 - PITCH * k for k in range(16)]   # ring centres; ring 1 at +9.3, ring 2 at +1.7, ring 3 at -5.9
SLIT_W = WIN_W


def sstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def G(z):
    """Anterior rise of the laryngeal framework above the tracheal line."""
    return 3.0 * sstep(10, 16, z) + 7.0 * sstep(20, 42, z)


LAY = {'skin_t': (14, .0045), 'skin_b': (12, .0045), 'fat_b': (8.3, .006), 'plat_b': (7.6, .006),
       'strap_t': (7.5, .007), 'strap_b': (4.0, .012)}


def field(k, dy=0.0):
    h, c = LAY[k]
    return lambda X, Z: G(Z) + h + dy - c * X * X


def tr_out(x):
    """Anterior outer surface of the trachea, continued tangentially beyond its width."""
    ax = np.minimum(np.abs(x), TA * .93)
    y = YC + TB * np.sqrt(1 - (ax / TA) ** 2)
    slope = TB * (.93) / (TA * np.sqrt(1 - .93 ** 2))
    return y - slope * np.maximum(np.abs(x) - TA * .93, 0)


def ring_mask(z):
    z = np.asarray(z, float)
    m = np.zeros_like(z)
    for c in RINGS:
        m = np.maximum(m, 1 - sstep(1.8, 2.6, np.abs(z - c)))
    return m * (z < 12.2)


def post_y(z):
    return POST + 7.0 * sstep(11.5, 15, z)


def arc(phi):
    """Point (y, z) on the seated tube axis at arc angle phi from the hub."""
    phi = np.asarray(phi, float)
    return np.stack([Y0 - R * np.sin(phi), (Z0 - R) + R * np.cos(phi)], -1)


def centerline(extra=0., step=.25):
    """Seated tube axis: a quarter arc from the hub, then the straight tip (plus extra for the obturator)."""
    a = arc(np.arange(0, np.pi / 2 + 1e-9, step / R))
    s = np.arange(step, LS + extra + 1e-6, step)
    return np.vstack([a, np.stack([np.full_like(s, YL), (Z0 - R) - s], 1)])


def pose2d(pts, psi, t):
    """Tube backed out by rotating psi about the arc centre, then withdrawn t along the axis of its straight tip."""
    a = -psi; q = np.asarray(pts, float) - C
    rot = np.stack([q[:, 0] * np.cos(a) - q[:, 1] * np.sin(a), q[:, 0] * np.sin(a) + q[:, 1] * np.cos(a)], 1) + C
    return rot - t * np.array([np.sin(a), -np.cos(a)])


def insert_pose(u):
    """u 0..0.45: the straight tip is advanced through the window; 0.45..1: the arc is rotated in."""
    if u < .45: return PSI_A, T_A * (1 - u / .45)
    q = (u - .45) / .55; q = q * q * (3 - 2 * q)
    return PSI_A * (1 - q), 0.


_FINAL = centerline(OBT)
_SWEEP = np.vstack([pose2d(_FINAL, *insert_pose(u)) for u in np.linspace(0, 1, 70)])


def _width(y, z, pts, rc):
    y = np.asarray(y, float).ravel(); z = np.asarray(z, float).ravel()
    out = np.empty(len(y))
    for a in range(0, len(y), 2000):
        d2 = (y[a:a + 2000, None] - pts[None, :, 0]) ** 2 + (z[a:a + 2000, None] - pts[None, :, 1]) ** 2
        out[a:a + 2000] = np.sqrt(np.maximum(rc * rc - d2.min(1), 0))
    return out


def tract_width(y, z, rc=RC):
    """Half-width of the seated tube's tract at (y, z) on the midline plane."""
    return _width(y, z, _FINAL, rc)


def need(x, rc=RT + .2):
    """z interval the tube needs in the tracheal wall at lateral offset x, over the whole insertion."""
    z = np.arange(-30, 20, .05); lo, hi = 99., -99.
    yo = float(tr_out(np.array(x)))
    for y in (yo + .4, yo - .4, yo - 1.1, yo - 1.9):
        w = _width(np.full_like(z, y), z, _SWEEP, rc); zz = z[w > abs(x)]
        if len(zz): lo, hi = min(lo, zz.min()), max(hi, zz.max())
    return (lo, hi) if hi > lo else None


def win_top(x):
    return WIN_LO + WIN_H * np.clip(1 - (np.abs(x) / WIN_W) ** 4, 0, 1) ** .25


def window(x, z):
    """Wall with the window removed: material above the lower cut is gathered onto the window edge."""
    return np.where((np.abs(x) < WIN_W) & (z >= WIN_LO), np.maximum(z, win_top(x)), z)


def slit(x, z, gap=2.0, w=None):
    """Incision along the lower window edge: the upper lip lifts by gap."""
    e = np.sqrt(np.clip(1 - (x / WIN_W) ** 2, 0, 1)) * (1 if w is None else w)
    u = gap * e
    return np.where((z >= WIN_LO) & (z <= WIN_LO + 6), WIN_LO + u + (z - WIN_LO) * (1 - u / 6), z)


_NEED = {}
def stretch(x, z):
    """Elastic give of the window margins while the tube is in place: the wall above the upper margin moves up and the
    wall below the lower margin moves down just far enough to clear the tube, fading out over 9 mm and 16 mm."""
    x = np.asarray(x, float); z = np.asarray(z, float); out = z.copy()
    return out   # master v2: the window margins do not move at all; the tube is sized to pass the window as cut
    for xv in np.unique(np.round(x, 3)):
        sel = np.abs(x - xv) < 1e-3
        if abs(xv) >= WIN_W: continue
        if xv not in _NEED: _NEED[xv] = need(abs(xv))
        nd = _NEED[xv]
        if nd is None: continue
        top = float(win_top(xv)); up = max(0., nd[1] - top); dn = max(0., WIN_LO - nd[0])
        zz = z[sel]
        zz = np.where(zz >= top - 2e-3, zz + up * np.clip(1 - (zz - top) / 9, 0, 1) ** 1.5, zz)
        zz = np.where(zz <= WIN_LO + 2e-3, zz - dn * np.clip(1 - (WIN_LO - zz) / 16, 0, 1) ** 1.5, zz)
        out[sel] = zz
    return out


def dimple(x, y, z):
    return np.where(y > 0, y * (1 - .479 * np.exp(-(x * x + (z - Z0) ** 2) / 13 ** 2)), y)




G0 = np.array([-10., 13., -59.])                 # pinch point between thumb and index tips in the hand frame
A_H = np.array([-.6, 0., .8])                    # direction a held handle runs through the hand, from the tips to the web


def grip(ph, u, hint):
    """4x4 (mm) placing the hand so its pinch is at ph, the handle runs along u and the back of the hand faces hint."""
    u = np.asarray(u, float); u /= np.linalg.norm(u)
    v = np.cross(u, np.asarray(hint, float)); v /= np.linalg.norm(v)
    W = np.stack([u, v, np.cross(u, v)], 1)
    ly = np.array([0., 1., 0.]); L = np.stack([A_H, ly, np.cross(A_H, ly)], 1)
    R = W @ L.T
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = np.asarray(ph, float) - R @ G0
    return M
