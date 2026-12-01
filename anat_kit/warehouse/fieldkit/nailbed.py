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
PT = .6                                             # mm: the plate's thickness over its middle (thinner toward the sides and the free edge)


def nail_top_f(x, z):
    """Upper surface of the fingertip's plate: convex across (it follows the bed) and along (thickest in the middle), thinning where it sinks into the lateral folds."""
    x = np.asarray(x, float); z = np.asarray(z, float)
    u = 2 * (z - .5 * (F.Z_ROOT + F.Z_FREE)) / (F.Z_FREE - F.Z_ROOT)
    arch = np.clip(1 - u ** 2, 0, 1); side = sstep(F.NAIL_W - 1.9, F.NAIL_W - .1, np.abs(x))
    return F.bed_y(x, z) + PT * (.58 + .42 * arch) * (1 - .92 * side)


PLATE_TOP = float(nail_top_f(HX, HZ))
PLATE_BOT = float(F.bed_y(HX, HZ))
HOLE = np.array([HX, PLATE_TOP, HZ])
NORMAL = np.array([0., 1., 0.])


def unit(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v)

AXIS = unit((.70, .62, -.36))                       # the pen leans in from the radial side, handle up and back toward the knuckle


def tip(dist):
    """Needle tip position: dist mm from the hole along the pen's axis (0 touches the plate's upper surface; the plate is .5 mm thick)."""
    return HOLE + AXIS * dist


Z0, ZF = F.Z_ROOT + 3.0, 1.8        # the blood lies from just beyond the lunula (Z0) to its far edge (ZF) when the nail is full
LENS = 1.6                          # mm: the trapped blood's thickness at its middle, which lifts the plate off the bed into a dome
HEAD = 2.9                          # mm of head-room the sagittal face has above the nail bed (the shader makes what is above the plate transparent)
AXIS_S = unit((0., .80, -.60))      # the pen's axis in the sagittal plane
HOLE_S = np.array([.45, float(F.bed_y(0, HZ)) + LENS + PT, HZ])      # where the needle meets the lifted plate in the section (in front of the face, which lies at x = 0)


def _wob(x):
    x = np.asarray(x, float); return .50 * np.sin(1.3 * x + .7) + .35 * np.sin(2.7 * x + 1.9)


def bruise(x, z):
    """0-1 density of the blood under the plate: a rounded pool from just beyond the lunula, densest proximally, thinning without an edge toward the sides and the front."""
    x = np.asarray(x, float); z = np.asarray(z, float)
    zm = .5 * (Z0 + ZF) - .6; zr = .5 * (ZF - Z0) + 2.3
    r = np.sqrt((x / 5.3) ** 2 + ((z - zm) / zr) ** 2) + .035 * np.sin(1.1 * x + .5 * z + .4)
    prox = 1 - .30 * np.clip((np.asarray(z, float) - Z0) / (ZF - Z0), 0, 1)
    return (1 - sstep(.10, 1.30, r)) ** .8 * prox


def bdepth(x, z):
    """0 at the blood's proximal edge, 1 at its far edge: the shader fills the patch from 0 up to the 'bfront' value."""
    return np.clip((np.asarray(z, float) - Z0) / (ZF - Z0), 0, 1)


def lens_profile(z):
    z = np.asarray(z, float); return sstep(Z0 - .9, Z0 + 1.1, z) * (1 - sstep(ZF - 2.2, ZF + .9, z))


def plate_top(lens):
    """Height of the plate's upper surface over the hole in the lengthwise section: the bed, the blood lens (value `lens`, 0-1) under the plate, the plate's thickness."""
    return float(F.bed_y(0, HZ)) + LENS * float(lens_profile(HZ)) * lens + PT


def tip_s(dist, lens):
    """Wire point in the section: `dist` mm from where it meets the (lifted) plate along AXIS_S."""
    p = HOLE_S.copy(); p[1] = plate_top(lens); return p + AXIS_S * dist


def profile():
    """Closed (z, y) outline of the finger in the sagittal plane x = 0, with head-room above the nail bed, and the distal phalanx under it. Modelled, not scanned."""
    zs = np.linspace(-28., F.Z_TIP - 1e-3, 420)
    head = HEAD * sstep(F.Z_ROOT - .2, F.Z_ROOT + 1.3, zs) * (1 - sstep(F.Z_FREE + .2, F.Z_FREE + 1.2, zs))
    top = F.dorsal_b(zs) + F.relief(0 * zs, zs) + head
    bot = -F.plantar_b(zs)
    outline = np.vstack([np.stack([zs, top], 1), np.stack([zs[::-1], bot[::-1]], 1)])
    bz = np.linspace(-18., 6.9, 160)
    btop = np.array([float(F.bed_y(0, z)) for z in bz]) - 1.9 - .5 * sstep(-12, -18, bz)
    thick = (2.8 + 2.4 * sstep(-11, -17, bz)) * np.sqrt(np.clip(1 - sstep(2.0, 6.9, bz) ** 3, 0, 1))
    thick = np.maximum(thick, .05)
    bone = np.vstack([np.stack([bz, btop], 1), np.stack([bz[::-1], (btop - thick)[::-1]], 1)])
    return outline, bone


def scorch(x, z):
    return np.exp(-(((np.asarray(x, float) - HX) / 1.25) ** 2 + ((np.asarray(z, float) - HZ) / 1.25) ** 2) ** 1.2)


def specks(x, z):
    """Where dried specks of blood may lie: a few millimetres round the hole, thinning out."""
    return np.exp(-((((np.asarray(x, float) - HX) / 3.2) ** 2 + ((np.asarray(z, float) - HZ) / 3.0) ** 2)) ** 1.3)


def bleeds(x, z):
    """Skin weights of two tiny bleeds in the lateral nail folds (a crush injury): small red beads, 0-1."""
    x = np.asarray(x, float); z = np.asarray(z, float)
    return np.clip(sum(np.exp(-(((x - bx) / .55) ** 2 + ((z - bz) / .6) ** 2) ** 1.2) for bx, bz in ((-(F.NAIL_W + .85), -4.2), (F.NAIL_W + .8, 1.6))), 0, 1)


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
    if name == 'bruise': x, z = -2.6, -3.4
    elif name == 'hole': x, z = HX + .2, HZ
    elif name == 'edge': x, z = F.NAIL_W - .4, 3.0
    elif name == 'lens': return np.array([0., float(F.bed_y(0, -3.2)) + .25, -3.2])
    else: raise KeyError(name)
    return np.array([x, float(F.nail_top(x, z)) + .15, z])
