"""What happens in the fingertip scene on one frame of the hematoma clock: the blood under the nail throbbing and filling (outside, and as a lens under the plate in the lengthwise section), the heated wire coming down with its glowing
tip, the scorched ring, the hole, the spurt and the pool, the bruise draining, the cotton. Poses and contact come from nailbed.py (the numbers a test checks);
helpers are the toe field's (operate.pose, hide, set_coll, nodeval). Needs bpy.

    apply(frame, mode)   mode is 'ext', 'sect', 'surg' or 'sect2'; returns the timeline dict
"""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector as V
from . import finger as F
from . import nailbed as B
from .nail_timeline import tl, pen_in, cotton_in, visible, T_PIERCE, D_CAUT
from .timeline import ramp
from .operate import MM, pose, hide, set_coll, nodeval

O = bpy.data.objects
_B = {}


def base():
    if not _B:
        me = O['Finger'].data; a = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', a)
        P = a.reshape(-1, 3).astype(float) / MM; _B['P'] = P
        _B['ring'] = B.fold_ring(P[:, 0], P[:, 2]) * (P[:, 1] > -1.5)
    return _B['P'], _B['ring']

def setattr_(ob, name, arr): ob.data.attributes[name].data.foreach_set('value', np.asarray(arr, 'f'))


def skin(t):
    """The skin round the nail: red where the pressure is, no other change (the fingertip does not move)."""
    P, ring = base(); n = len(P)
    infl = np.clip(ring * t['red'] * 1.1 + B.bleeds(P[:, 0], P[:, 2]) * (P[:, 1] > 0) * .55, 0, 1)      # the faint smears of the two small bleeds in the lateral folds: soft red, no edge
    setattr_(O['Finger'], 'oozem', np.zeros(n)); setattr_(O['Finger'], 'crust', np.zeros(n))
    setattr_(O['Finger'], 'inflam', infl)


def apply(f, mode):
    t = tl(f)
    field = mode in ('ext', 'surg')
    # a lengthwise cut keeps the far half of the finger in place on the drape (the skin, clipped at x = 0 by the materials) and shows the face of the cut; the plate is on the face
    set_coll('FIELD', False); set_coll('SECT', field); set_coll('TOOLS', True)
    O['Finger nail'].hide_render = not field
    for mat in ('Prepared toe skin', 'Nail plate', 'Finger nail wall'): nodeval(mat, 'clipx', 1000. if field else 0.)
    nodeval('Transverse section of the toe', 'throb', .72 + .28 * t['pulse'])
    nodeval('Transverse section of the toe', 'lens', t['lens']); nodeval('Transverse section of the toe', 'burnd', t['burnd'])
    nodeval('Prepared toe skin', 'ooze', 1.); nodeval('Prepared toe skin', 'blood', 0.); nodeval('Prepared toe skin', 'phenol', 0.)
    nodeval('Nail plate', 'bruise_amt', t['bruise']); nodeval('Nail plate', 'bfront', t['bfront']); nodeval('Nail plate', 'scorch', t['scorch']); nodeval('Nail plate', 'holeopen', t['hole']); nodeval('Nail plate', 'specks', t['specks'])
    nodeval('Heated needle tip', 'heat', t['heat'])
    if field: skin(t)
    sect = not field
    hole = B.HOLE_S.copy() if sect else B.HOLE.copy()
    if sect: hole[1] = B.plate_top(t['lens'])
    axis = B.AXIS_S if sect else B.AXIS
    # the heated wire: point on the plate along its axis; a faint tremor of the hand
    if pen_in(f):
        tremor = np.array([t['tremor'] * (0 if sect else 1), t['tremor'] * .5, -t['tremor'] * .7]) * (1 - ramp(f, T_PIERCE - 30, T_PIERCE))
        pen = O['Cautery']; pen.matrix_world = pose(hole + axis * t['pen'] + tremor, axis, hint=(0, 1, 0) if not sect else (1, 0, 0)); hide(pen, False)
    # the blood that wells out of the hole
    if t['pool_rx'] > .02:
        bp = O['Blood pool']; rx = t['pool_rx'] * (.55 if sect else 1)
        sp = 0. if sect else t['spill']      # outside the pool spills toward the fingertip; in the section it is only a bead on the plate
        bp.matrix_world = pose(hole + np.array([0, -.12, .5 * rx * sp]), B.NORMAL, xdir=(1, 0, 0)) @ Matrix.Diagonal((rx, rx * (1.15 + .7 * sp), max(t['pool_h'], .05), 1)); hide(bp, False)
    # cotton
    if visible('cotton', f, mode):
        d = D_CAUT; x, z = t['ap_x'], t['ap_z']
        tip = np.array([x, float(F.nail_top(max(-4.8, min(4.8, x)), z)) + .55, z]) + d * 95 * t['ap_in']
        ap = O['Applicator']; ap.matrix_world = pose(tip, d, spin=math.radians(4.5 * max(0, f - 640))); hide(ap, False)
    return t
