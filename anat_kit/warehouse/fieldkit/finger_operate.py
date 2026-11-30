"""What happens in the fingertip scene on one frame of the fishhook clock: the skin lifted over the point and barb, the wounds and their blood, the hook turned about
its bend, the cutters closing, the barb falling, the needle and the cotton, each instrument with its tip on the tissue. Poses and contact come from finger.py (the
same numbers a test checks); helpers are the toe field's (operate.pose, hide, set_coll, nodeval). Needs bpy.

    apply(frame, mode)   mode is 'ext', 'sect', 'surg' or 'sect2'; returns the timeline dict
"""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector as V
from . import finger as F
from .geo import sstep
from .finger_timeline import tl, slits, SITES, D_NEEDLE, T_CUT, T_PIERCE, syringe_in, cutter_in, hook_in, cotton_in
from .timeline import ramp, path, L, unit
from .operate import MM, pose, hide, set_coll, nodeval

O = bpy.data.objects
_B = {}


def base():
    if not _B:
        me = O['Finger'].data; a = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', a)
        P = a.reshape(-1, 3).astype(float) / MM; _B['P'] = P
        _B['lat'] = np.where((P[:, 0] > 1.5) & (P[:, 2] > -16) & (P[:, 2] < 11))[0]
    return _B['P'], _B['lat']

def setattr_(ob, name, arr): ob.data.attributes[name].data.foreach_set('value', np.asarray(arr, 'f'))

def skin(f, t):
    P, lat = base(); Q = P.copy(); Z = P[lat, 2]; Y = P[lat, 1]
    lift = F.tent(Z, Y, t['phi'], cut=bool(t['cut'])) * (1 - float(ramp(f, 640, 690))) if hook_in(f) else np.zeros(len(lat))
    for (z0, y0), k in zip(SITES, (t['wheal1'], t['wheal2'])):
        lift = lift + .55 * k * t['wheal_keep'] * np.exp(-(((Z - z0) / 2.1) ** 2 + ((Y - y0) / 2.4) ** 2))
    (j0, j1), jx = slits(f)
    sw = ramp(f, 330, 460) * (1 - .4 * ramp(f, 700, 790))      # the entry and exit swell as the tissue is worked
    lift = lift + .55 * sw * np.exp(-(((Z - .5 * (j0 + j1)) / 2.6) ** 2 + ((Y - F.Y_HOOK) / 2.4) ** 2))
    if jx: lift = lift + .6 * ramp(f, T_PIERCE, T_PIERCE + 40) * np.exp(-(((Z - jx[0]) / 2.2) ** 2 + ((Y - F.Y_HOOK) / 2.2) ** 2))
    Q[lat, 0] += lift
    Y = Y - F.Y_HOOK      # from here on, height above the hook's plane
    me = O['Finger'].data; me.vertices.foreach_set('co', (Q * MM).astype('f').ravel()); me.update()
    # wounds: blood (oozem), the punctures once the hook is out (crust), the red around them (inflam)
    (i0, i1), ex = slits(f); n = len(P)
    ooze = np.zeros(n); crust = np.zeros(n); infl = np.zeros(n)
    zc_in = .5 * (i0 + i1); ez = ex[0] if ex else None
    band = lambda lo, hi, w: np.exp(-(np.clip(np.abs(Z - .5 * (lo + hi)) - .5 * (hi - lo), 0, None) / w) ** 2)
    runs = lambda L_: sstep(.7, -.3, Y) * (1 - sstep(L_ - 2.5, L_, -Y))             # down the side of the finger, fading out at its end
    reach = 6.5 * t['drip'] + .5
    m = band(i0, i1, .55) * np.exp(-(Y / .75) ** 2) * t['bl_in']
    m = np.maximum(m, np.exp(-(((Z - zc_in) / .38) ** 2)) * runs(reach) * t['bl_in'] * .95)
    if ex:
        m = np.maximum(m, np.exp(-(((Z - ex[0]) / .8) ** 2 + (Y / .85) ** 2)) * t['bl_out'])
        m = np.maximum(m, np.exp(-(((Z - ex[0]) / .38) ** 2)) * runs(reach) * t['bl_out'] * .95)
    hole = float(ramp(f, 736, 748))
    ze = F.crossings(0.)[0]      # the puncture the point made going in; the slit the shank tore on the way is wiped away
    c = np.exp(-(((Z - ze) / .6) ** 2 + (Y / .55) ** 2))
    if ex: c = np.maximum(c, np.exp(-(((Z - ex[0]) / .65) ** 2 + (Y / .55) ** 2)))
    bead = np.exp(-(((Z - ze) / .36) ** 2 + (Y / .36) ** 2))
    if ex: bead = np.maximum(bead, np.exp(-(((Z - ex[0]) / .36) ** 2 + (Y / .36) ** 2)))
    ooze[lat] = np.clip(np.maximum(m * (1 - .97 * t['clean']), .9 * bead * hole), 0, 1)      # a bead stays in each puncture after the wipe
    crust[lat] = np.maximum(c * hole, (np.exp(-(((Z - ex[0]) / .5) ** 2 + (Y / .4) ** 2)) * ramp(f, T_PIERCE, T_PIERCE + 6) * .85) if ex else 0)
    h = .62 * band(i0, i1, 1.8) * np.exp(-(Y / 2.6) ** 2) * (.5 + .5 * ramp(f, 330, 700))
    if ex: h = np.maximum(h + 0, .7 * np.exp(-(((Z - ex[0]) / 1.9) ** 2 + (Y / 2.4) ** 2)) * ramp(f, 392, 420))
    infl[lat] = np.clip(h * 1.2, 0, 1)
    sk = O['Finger']
    setattr_(sk, 'oozem', ooze); setattr_(sk, 'crust', crust); setattr_(sk, 'inflam', infl)

def hook_matrix(ph, away=0.):
    c, s = math.cos(math.radians(ph)), math.sin(math.radians(ph))
    R3 = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]); B = np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]])
    return Matrix.Translation(V(tuple((F.C + away * np.array([.8, .6, 0])) * MM))) @ Matrix((R3 @ B).tolist()).to_4x4()

def apply(f, mode):
    t = tl(f)
    field = mode in ('ext', 'surg')
    set_coll('FIELD', not field); set_coll('SECT', field); set_coll('TOOLS', True)
    nodeval('Transverse section of the toe', 'throb', .72 + .28 * t['pulse'])
    nodeval('Prepared toe skin', 'ooze', 1.); nodeval('Prepared toe skin', 'blood', 0.); nodeval('Prepared toe skin', 'phenol', 0.)
    if field: skin(f, t)
    ph = t['phi']
    # hook and its point: one body until the cutters bite, then the point flies off
    if hook_in(f):
        m = hook_matrix(ph, t['away']); hk = O['Hook']; hk.matrix_world = m; hide(hk, False)
        tp = O['Hook tip']
        if f < T_CUT: tp.matrix_world = m; hide(tp, False)
        else:
            ph0 = tl(T_CUT)['phi']; p0 = F.HOOK.cut_point(ph0) * MM; s = t['fall']
            off = V((12 * s, 38 * s - 1250 * s * s, 5 * s)) * 1.0 * MM * 1.0
            spin = Matrix.Translation(V(tuple(p0))) @ Matrix.Rotation(26 * s, 4, 'Y') @ Matrix.Rotation(40 * s, 4, 'X') @ Matrix.Translation(V(tuple(-p0)))
            tp.matrix_world = Matrix.Translation(off) @ spin @ hook_matrix(ph0)
            if off.y * 1000 > -26: hide(tp, False)
    # spray: drops thrown from the exit when the point breaks the skin, flying under gravity
    ex = slits(f)[1]
    if ex and T_PIERCE <= f < T_PIERCE + 16 and mode in ('ext', 'surg'):
        rng = np.random.RandomState(7); s_ = (f - T_PIERCE) / 30.; p0 = np.array([float(F.skin_x(ex[0])), F.Y_HOOK, ex[0]])
        for k in range(12):
            v = np.array([60 + 70 * rng.rand(), 30 * rng.randn() + 25, 40 * rng.randn() - 25]); q = p0 + v * s_ + np.array([0, -4200., 0]) * s_ * s_
            dr = O['Drop %d' % k]; dr.matrix_world = Matrix.Translation(V(tuple(q * MM))) @ Matrix.Scale(.22 + .15 * rng.rand(), 4); hide(dr, False)
    # cutters
    if cutter_in(f):
        p = F.HOOK.cut_point(ph); tg = F.HOOK.cut_direction(ph)
        n = np.array([tg[1], 0., -tg[0]]); n = n if n[0] > 0 else -n
        zd = unit(n + np.array([0, .55, 0])); xd = np.array([tg[0], 0., tg[1]])
        tip = p + zd * (80 * (1 - t['cut_in']) + 95 * t['cut_out']) + np.array([0, .0, 0])
        ct = O['Cutter']; ct.matrix_world = pose(tip, zd, xdir=xd) @ Matrix.Scale(.62, 4); hide(ct, False)
        for nm, sg in (('a', -1), ('b', 1)):
            O['Cutter jaw ' + nm].matrix_local = Matrix.Translation((0, 0, 24 * MM)) @ Matrix.Rotation(sg * math.radians(t['cut_open'] / 2), 4, 'Y')
    # syringe: a stick at each wheal
    if syringe_in(f):
        pa = np.array([float(F.skin_x(SITES[0][0])), SITES[0][1], SITES[0][0]]); pb = np.array([float(F.skin_x(SITES[1][0])), SITES[1][1], SITES[1][0]])
        d = D_NEEDLE
        if f < 262:
            tip = pa - d * 6 * (ramp(f, 212, 224) - ramp(f, 250, 260)) + d * (60 * (1 - ramp(f, 180, 196)) + 10 * (1 - ramp(f, 196, 212)))
        else:
            u = ramp(f, 260, 274); tip = L(pa, pb, u) + np.array([8 * math.sin(math.pi * u), 3 * math.sin(math.pi * u), 0]) - d * 6 * (ramp(f, 274, 282) - ramp(f, 284, 290)) + d * 130 * ramp(f, 292, 310)
        sy = O['Syringe']; sy.matrix_world = pose(tip, d); hide(sy, False)
        O['Plunger'].matrix_local = Matrix.Translation((0, 0, (54 - t['plunger']) * MM))
    # cotton
    if cotton_in(f):
        z = t['ap_z']; d = unit((.9, .38, .12))
        tip = np.array([float(F.skin_x(z)) + .15, -.4, z]) + d * 95 * t['ap_in']
        ap = O['Applicator']; ap.matrix_world = pose(tip, d, spin=math.radians(4.5 * max(0, f - 722))); hide(ap, False)
    return t


def after_place(mode):
    """Called after rig.place: the section is lit from straight above, so the master's three lights are lowered to keep the fat orange rather than cream."""
    if mode in ('sect', 'sect2'):
        for n in ('Key', 'Rim', 'Fill'): O[n].data.energy *= .5
