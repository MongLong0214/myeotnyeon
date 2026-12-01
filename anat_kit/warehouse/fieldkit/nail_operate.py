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
from .nail_timeline import tl, pen_in, cotton_in, T_PIERCE, D_SPRAY, D_CAUT
from .timeline import ramp
from .operate import MM, pose, hide, set_coll, nodeval

O = bpy.data.objects
SEED = 11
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
    infl = np.clip(ring * t['red'] * 1.1, 0, 1)
    for k in ('oozem', 'crust'): setattr_(O['Finger'], k, np.zeros(n))
    setattr_(O['Finger'], 'inflam', infl)


def spray(f, origin):
    """Drops thrown up from the hole when the wire goes through and on the next two beats of the pulse, flying under gravity (slowed, as the fishhook's)."""
    rng = np.random.RandomState(SEED); k0 = 0; p0 = origin + np.array([0, .05, 0])
    for after, count, strength in D_SPRAY:
        s_ = (f - T_PIERCE - after) / 30.
        for j in range(count):
            v = np.array([14 * rng.randn(), 40 + 26 * rng.rand(), 14 * rng.randn() - 4]) * strength
            if 0 <= s_ < 1.2 and k0 + j < 24:
                q = p0 + v * s_ + np.array([0, -250., 0]) * s_ * s_
                if q[1] > origin[1] - .2 or s_ < .05:
                    dr = O['Drop %d' % (k0 + j)]; dr.matrix_world = Matrix.Translation(V(tuple(q * MM))) @ Matrix.Scale((.17 + .11 * rng.rand()) * (.6 + .4 * strength), 4); hide(dr, False)
        k0 += count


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
    nodeval('Nail plate', 'bruise_amt', t['bruise']); nodeval('Nail plate', 'bfront', t['bfront']); nodeval('Nail plate', 'scorch', t['scorch']); nodeval('Nail plate', 'holeopen', t['hole'])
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
        bp.matrix_world = pose(hole - np.array([0, .12, 0]), B.NORMAL, xdir=(1, 0, 0)) @ Matrix.Diagonal((rx, rx * 1.15, max(t['pool_h'], .05), 1)); hide(bp, False)
    if t['spurt'] is not None: spray(f, hole)
    # cotton
    if cotton_in(f) and field:
        d = D_CAUT; x, z = t['ap_x'], t['ap_z']
        tip = np.array([x, float(F.nail_top(max(-4.8, min(4.8, x)), z)) + .55, z]) + d * 95 * t['ap_in']
        ap = O['Applicator']; ap.matrix_world = pose(tip, d, spin=math.radians(4.5 * max(0, f - 640))); hide(ap, False)
    return t
