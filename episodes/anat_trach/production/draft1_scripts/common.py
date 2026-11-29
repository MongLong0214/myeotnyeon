"""Shared geometry constants for the tracheostomy scene. Units are millimetres in the local frame:
origin on the anterior tracheal wall between rings 2 and 3, +X patient right-to-left axis,
+Y anterior, +Z cranial along the tracheal axis."""
import numpy as np

D = 14.0            # skin above the anterior tracheal wall at the origin
Z0, Y0 = 1.6, 10.0  # flange hub centre (underside of the seated flange)
YL = -7.9           # tube axis inside the lumen
R = Y0 - YL         # tube arc radius
RT, RI = 4.5, 3.5   # tube outer and inner radius
TIP = 8.0           # straight distal segment
OBT = 3.0           # obturator protrusion
RC = 5.2            # clearance radius used for the tract
C = np.array([Y0, Z0 - R])
PHI_X = np.arcsin((Y0 + .75) / R)        # arc angle where the centreline crosses the wall
PSI_A = np.pi / 2 - PHI_X                # rotation that puts the arc end at the wall
T_A = 23.0
ZC, LI = 2.0, 15.0  # skin incision centre and half-length
A_MAX = 11.0        # retracted half-width
TA, TB, YC = 10.5, 8.5, -8.5             # tracheal outer semi-axes and centre
WALL = 1.5
RINGS = [9 - 6 * k for k in range(14)]   # ring centres; ring 1 at +9, ring 2 at +3, ring 3 at -3
ZF_UP, ZF_DN = 14.0, 34.0
SLIT_W = 5.6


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


def centerline(extra=OBT, step=.25):
    phi = np.linspace(0, np.pi / 2, int(R * np.pi / 2 / step))
    arc = np.stack([Y0 - R * np.sin(phi), (Z0 - R) + R * np.cos(phi)], 1)
    s = np.arange(step, TIP + extra + 1e-6, step)
    st = np.stack([np.full_like(s, YL), (Z0 - R) - s], 1)
    return np.vstack([arc, st])


def pose2d(pts, psi, t):
    a = -psi
    q = pts - C
    rot = np.stack([q[:, 0] * np.cos(a) - q[:, 1] * np.sin(a), q[:, 0] * np.sin(a) + q[:, 1] * np.cos(a)], 1) + C
    d = np.array([np.sin(a), -np.cos(a)])
    return rot - t * d


def insert_pose(u):
    """u in [-1, 1]: approach for u < 0, straight threading for 0..0.5, arc rotation for 0.5..1."""
    if u < 0:
        return PSI_A, T_A + 70 * (-u) ** 1.4
    if u < .5:
        q = u / .5
        return PSI_A, T_A * (1 - q)
    q = (u - .5) / .5
    q = q * q * (3 - 2 * q)
    return PSI_A * (1 - q), 0.0


_CL = centerline()
_POSES = [insert_pose(u) for u in np.linspace(0, 1, 60)]
_SWEEP = np.vstack([pose2d(_CL, p, t) for p, t in _POSES])
_FINAL = _CL


def _width(y, z, pts, rc):
    y = np.asarray(y, float).ravel(); z = np.asarray(z, float).ravel()
    out = np.empty(len(y))
    for a in range(0, len(y), 2000):
        d2 = (y[a:a + 2000, None] - pts[None, :, 0]) ** 2 + (z[a:a + 2000, None] - pts[None, :, 1]) ** 2
        out[a:a + 2000] = np.sqrt(np.maximum(rc * rc - d2.min(1), 0))
    return out


def tract_width(y, z, wide, rc=RC):
    """Half-width of the tube tract at (y, z) on the midline plane."""
    return _width(y, z, _SWEEP if wide else _FINAL, rc)


def aperture(y, wide=True):
    """Upper and lower z of the tract on the midline at depth y."""
    z = np.arange(-22, 16, .02)
    w = tract_width(np.full_like(z, y), z, wide)
    zz = z[w > 0]
    return zz.max(), zz.min()


def dimple(x, y, z):
    return np.where(y > 0, y * (1 - .30 * np.exp(-(x * x + (z - Z0) ** 2) / 13 ** 2)), y)


def lip_remap(x, z, zu, zl, upper):
    """Move the wall away from the opening. zu and zl are the midline lip positions."""
    e = np.sqrt(np.clip(1 - (x / SLIT_W) ** 2, 0, 1))
    if upper:
        u = zu * e
        return np.where((z >= 0) & (z <= ZF_UP), u + z * (1 - u / ZF_UP), z)
    l = zl * e
    return np.where((z <= 0) & (z >= -ZF_DN), l + z * (1 + l / ZF_DN), z)
