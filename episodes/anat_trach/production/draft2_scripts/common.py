"""Shared geometry constants for the tracheostomy scene. Units are millimetres in the local frame:
origin on the anterior tracheal wall between rings 2 and 3, +X patient right-to-left axis,
+Y anterior, +Z cranial along the tracheal axis."""
import numpy as np

D = 14.0            # skin above the anterior tracheal wall at the origin
Z0, Y0 = 3.0, 8.6   # flange hub centre: over the middle of ring 2
YL = -7.9           # tube axis inside the lumen
RB = 7.0            # elbow radius of the angled tube
YB = YL + RB        # depth where the elbow starts
R = RB
RT, RI = 3.75, 3.0  # tube outer and inner radius
TIP = 14.0          # straight distal segment
OBT = 2.5           # obturator protrusion
RC = 4.1            # clearance radius used for the soft-tissue tract
PROX = Y0 - YB
L_ARC = RB * np.pi / 2
L_TUBE = PROX + L_ARC + TIP
WIN_LO, WIN_H, WIN_W = -1.0, 8.0, 4.6    # window: anterior second ring with the membranes above and below it
ZC, LI = 2.0, 15.0  # skin incision centre and half-length
A_MAX = 11.0        # retracted half-width
TA, TB, YC = 10.5, 8.5, -8.5             # tracheal outer semi-axes and centre
WALL = 1.5
RINGS = [9 - 6 * k for k in range(14)]   # ring centres; ring 1 at +9, ring 2 at +3, ring 3 at -3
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
        m = np.maximum(m, 1 - sstep(1.5, 2.3, np.abs(z - c)))
    return m * (z < 11.5)


def post_y(z):
    return -15.5 + 4.3 * sstep(11, 15, z)


def gamma(sig):
    """Point (y, z) and unit tangent on the seated tube axis at arc length sig from the hub.
    Negative sig continues straight out of the neck, so a tube advanced along this path stays in its tract."""
    sig = np.asarray(sig, float)
    y = np.where(sig < PROX, Y0 - sig, YL); z = np.full_like(sig, Z0); ty = np.where(sig < PROX, -1., 0.); tz = np.where(sig < PROX, 0., -1.)
    a = np.clip((sig - PROX) / RB, 0, np.pi / 2); arc = (sig >= PROX) & (sig < PROX + L_ARC)
    y = np.where(arc, YB - RB * np.sin(a), y); z = np.where(arc, Z0 - RB + RB * np.cos(a), z)
    ty = np.where(arc, -np.cos(a), ty); tz = np.where(arc, -np.sin(a), tz)
    dist = sig >= PROX + L_ARC
    z = np.where(dist, Z0 - RB - (sig - PROX - L_ARC), z)
    return np.stack([y, z], -1), np.stack([ty, tz], -1)


def centerline(extra=0., step=.25):
    return gamma(np.arange(0, L_TUBE + extra + 1e-6, step))[0]


_FINAL = centerline(OBT)


def _width(y, z, pts, rc):
    y = np.asarray(y, float).ravel(); z = np.asarray(z, float).ravel()
    out = np.empty(len(y))
    for a in range(0, len(y), 2000):
        d2 = (y[a:a + 2000, None] - pts[None, :, 0]) ** 2 + (z[a:a + 2000, None] - pts[None, :, 1]) ** 2
        out[a:a + 2000] = np.sqrt(np.maximum(rc * rc - d2.min(1), 0))
    return out


def tract_width(y, z, rc=RC):
    """Half-width of the tube tract at (y, z) on the midline plane."""
    return _width(y, z, _FINAL, rc)


def win_top(x):
    return WIN_LO + WIN_H * np.clip(1 - (np.abs(x) / WIN_W) ** 4, 0, 1) ** .25


def window(x, z):
    """Wall with the window removed: material above the lower cut is gathered onto the window edge."""
    return np.where((np.abs(x) < WIN_W) & (z >= WIN_LO), np.maximum(z, win_top(x)), z)


def slit(x, z, gap=1.4, w=None):
    """Incision along the lower window edge: the upper lip lifts by gap."""
    e = np.sqrt(np.clip(1 - (x / WIN_W) ** 2, 0, 1)) * (1 if w is None else w)
    u = gap * e
    return np.where((z >= WIN_LO) & (z <= WIN_LO + 6), WIN_LO + u + (z - WIN_LO) * (1 - u / 6), z)


def dimple(x, y, z):
    return np.where(y > 0, y * (1 - .40 * np.exp(-(x * x + (z - Z0) ** 2) / 13 ** 2)), y)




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
