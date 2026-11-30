"""Geometry of the subungual-hematoma field: the fingertip's own nail (finger.py) with blood trapped under it and the place a heated needle goes through. No Blender import.

The blood is a mask on the nail plate (`bruise`, read by the nail shader as a dark red-purple patch that shows through the plate), the scorch ring and the hole are two
smaller masks (`scorchm`, `holem`); the clock (nail_timeline) says how much of each is on screen on a frame. Everything the instrument touches is here as numbers so a
test can check contact without a renderer:

  HOLE            the point on the nail's upper surface where the needle goes through (mm, finger frame)
  AXIS            unit vector from the needle's tip toward its handle
  tip(dist)       needle tip `dist` mm from the hole along AXIS (negative: inside the plate)
  PLATE_TOP/BOT   the nail plate's two surfaces at the hole
"""
import numpy as np
from . import finger as F
from .geo import sstep

HX, HZ = .3, -1.4                                   # where the hole goes: the middle of the blood, clear of the lunula and the free edge
PLATE_TOP = float(F.nail_top(HX, HZ))
PLATE_BOT = float(F.bed_y(HX, HZ))
HOLE = np.array([HX, PLATE_TOP, HZ])
NORMAL = np.array([0., 1., 0.])


def unit(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v)

AXIS = unit((.70, .62, -.36))                       # the pen leans in from the radial side, handle up and back toward the knuckle


def tip(dist):
    """Needle tip position: dist mm from the hole along the pen's axis (0 touches the plate's upper surface; the plate is .5 mm thick)."""
    return HOLE + AXIS * dist


def bruise(x, z):
    """0-1 share of blood under the plate at (x, z): an irregular patch over the middle and root of the plate, thinning to the sides and the free edge."""
    x = np.asarray(x, float); z = np.asarray(z, float)
    r = np.sqrt(((z + 1.4) / 6.2) ** 2 + (x / 4.6) ** 2)
    r = r + .07 * np.sin(1.5 * z + .8) + .06 * np.sin(1.8 * x + .9 * z) + .03 * np.sin(3.1 * x - 1.1)
    return 1 - sstep(.48, 1.06, r)


def scorch(x, z):
    return np.exp(-(((np.asarray(x, float) - HX) / 1.25) ** 2 + ((np.asarray(z, float) - HZ) / 1.25) ** 2) ** 1.2)


def hole(x, z):
    return np.exp(-(((np.asarray(x, float) - HX) / .48) ** 2 + ((np.asarray(z, float) - HZ) / .48) ** 2) ** 1.5)


def fold_ring(x, z):
    """Where the skin around the nail reddens when the nail bed is under pressure (per-vertex weight on the finger's skin)."""
    x = np.asarray(x, float); z = np.asarray(z, float)
    side = np.exp(-((np.abs(x) - (F.NAIL_W + .9)) / 1.5) ** 2) * F.fold_span(z)
    root = np.exp(-((z - (F.Z_ROOT - 1.1)) / 1.7) ** 2) * (1 - sstep(F.NAIL_W + .5, F.NAIL_W + 2.5, np.abs(x)))
    tipz = np.exp(-((z - (F.Z_FREE + 1.5)) / 3.2) ** 2) * (1 - sstep(F.NAIL_W, F.NAIL_W + 3., np.abs(x))) * .6
    return np.clip(side + root + tipz, 0, 1)


def landmark_point(name):
    if name == 'bruise': x, z = -2.6, -4.4
    elif name == 'hole': x, z = HX + .2, HZ
    elif name == 'edge': x, z = F.NAIL_W - .4, 3.0
    else: raise KeyError(name)
    return np.array([x, float(F.nail_top(x, z)) + .15, z])
