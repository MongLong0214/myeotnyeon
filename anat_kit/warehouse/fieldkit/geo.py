"""Geometry of the great-toe nail unit, from the approved ingrown-toenail master (episodes/anat_ingrown/production/geo.py, unchanged).
Shared geometry of the ingrown-toenail scene. Units are millimetres in the local frame:
origin on the toe axis under the middle of the nail, +X toward the ingrown nail fold, +Y dorsal, +Z distal."""
import numpy as np

A0, BD, BPL = 13.5, 8.6, 11.5      # half-width, dorsal and plantar half-heights of the great toe (modelled, not from a cited source)
N_EXP = 2.2
Z_TAPER, Z_TIP = 0.0, 13.5
NAIL_W = 8.35                      # half-width of the exposed nail
SEAM = 4.3                         # the lateral strip is everything beyond this line: 5.0 of 17.9 mm, a little over a quarter of the plate
NAIL_EDGE = 9.3                    # buried lateral edge on the ingrown side
NAIL_T = .65
Z_FREE, Z_ROOT = 8.6, -12.5        # free edge and proximal end of the plate under the proximal fold
BED = .85                          # depth of the nail bed below the surrounding skin line
ZS = 2.0                           # plane of the transverse section


def sstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def taper(z):
    u = np.clip((np.asarray(z, float) - Z_TAPER) / (Z_TIP - Z_TAPER), 0, 1)
    return (1 - u ** 2.3) ** (1 / 2.3)


def half_width(z):
    z = np.asarray(z, float)
    return A0 * (1 - .05 * sstep(-6, -16, z) + .07 * np.exp(-((z + 25) / 6) ** 2)) * taper(z)


def dorsal_b(z):
    z = np.asarray(z, float)
    return BD * (1 + .07 * np.exp(-((z + 24) / 6) ** 2)) * taper(z)


def plantar_b(z):
    z = np.asarray(z, float)
    return BPL * (1 - .14 * sstep(-10, -30, z)) * taper(z)


def narrow(z):
    """The nail unit narrows a little toward the tip; features are laid out in x / narrow(z)."""
    return np.where(np.asarray(z, float) > 4, (taper(z) / taper(4.)) ** .7, 1.)


def base_y(x, z):
    """Dorsal skin line without the nail unit."""
    q = np.clip(np.abs(x) / half_width(z), 0, 1)
    return dorsal_b(z) * (1 - q ** N_EXP) ** (1 / N_EXP)


def z_prox(x):
    return -7.0 + 1.5 * (np.asarray(x, float) / NAIL_W) ** 2


def z_dist(x):
    return 7.3 - .8 * (np.asarray(x, float) / NAIL_W) ** 2


def curl(x):
    """Extra downward curve of the plate and bed toward the ingrown edge."""
    return 1.25 * sstep(5.2, NAIL_EDGE, x) ** 1.6


def window(x, z):
    wx = 1 - sstep(NAIL_W - .35, NAIL_W + .15, np.abs(x))
    wz = sstep(z_prox(x) - .25, z_prox(x) + .25, z) * (1 - sstep(9.6, 12.6, z))
    return wx * wz


def fold_span(z):
    return sstep(-9.5, -6, z) * (1 - sstep(7.6, 10.2, z))


def granulation(x, z):
    return np.exp(-(((x - 9.2) / 1.5) ** 2 + ((z - 3.0) / 2.7) ** 2))


def swelling(x, z):
    return np.exp(-((x - 10.5) / 2.5) ** 2) * fold_span(z)


def relief(x, z):
    """Height added to the dorsal skin line: nail bed, nail folds, the swollen fold and joint creases."""
    z = np.asarray(z, float); xr = np.asarray(x, float); x = xr / narrow(z)
    h = -(BED + curl(x)) * window(x, z)
    h = h + .5 * np.exp(-((x + 9.9) / 1.7) ** 2) * fold_span(z)
    h = h + 1.55 * swelling(x, z) + .85 * granulation(x, z)
    h = h + .8 * np.exp(-((z + 24) / 6) ** 2) * np.exp(-(x / 11) ** 4)
    for zk in (-20.6, -23.0, -25.4, -27.6):
        h = h - .38 * np.exp(-((z - zk + .7 * np.sin(x / 2.6 + zk)) / .34) ** 2) * (1 - np.clip(np.abs(x) / 12.5, 0, 1) ** 4)
    return h


def bed_y(x, z):
    """Surface the plate rests on: the nail bed, continued under the proximal fold and out past the fingertip."""
    z = np.asarray(z, float); xr = np.asarray(x, float); x = xr / narrow(z)
    zc = np.clip(z, -7.0, 6.4)
    y = base_y(xr, zc) - BED - curl(x)
    y = y - .13 * np.clip(-7.0 - z, 0, None) - .05 * np.clip(-7.0 - z, 0, None) ** 1.5 * .2      # dives under the proximal fold
    y = y - .06 * np.clip(z - 6.4, 0, None) ** 2                                               # free edge follows the tip a little
    return y


def nail_top(x, z):
    return bed_y(x, z) + NAIL_T * (1 - .25 * sstep(-8, Z_ROOT, z))
