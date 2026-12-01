"""What happens in the carpal-tunnel scene on one frame of the palm clock: the wound's surface rewritten from the blade's progress and the parting of the ligament (palm.depth), the nerve
reshaped by its pinch, the retractors holding the skin, the scalpel on the ligament; or, in the section view, the wrist cut across the canal with its structures swollen, pressed and
parted (palm.section), the blade in front of its roof. Needs bpy.

    apply(frame, mode)   mode is 'surg' (the open wound) or 'sect' (the wrist cut across); returns the timeline dict
"""
import math
import bpy
import numpy as np
from . import palm as P
from . import palm_meshes as PM
from .palm_timeline import tl
from .geo import sstep
from mathutils import Matrix
from .operate import MM, pose, hide, set_coll, nodeval
from .timeline import ramp

O = bpy.data.objects
_G = {}
A_SCALPEL = np.array([-.40, .75, -.52]); A_SCALPEL = A_SCALPEL / np.linalg.norm(A_SCALPEL)      # held upright, the handle rising out of the wound toward the fingers and leaning to the little-finger side: ridged grip, blade and point all in the picture
E_SCALPEL = np.array([1., 0., 0.])                                                         # the blade's broad face toward the camera, its curved edge and point in profile
SC_SCALE = .65                                                                             # the instrument is drawn at 65 % of its size so that the ridged handle is in the picture beside the blade
DYN = ('tcl', 'gapd', 'ten', 'nrv', 'tid', 'tlx', 'tly', 'nlx', 'nly')      # what changes on the cut face from frame to frame
RETRACTORS = (('Retractor', 1., -9.5), ('Retractor 2', -1., 9.5))


def grid():
    if not _G:
        s = PM._cols(); z = PM._rows(); nc, nr = len(s), len(z); R = nc + 44
        hw = P.half_width(z)[None, :]; X = (P.HX0 + s[:, None] * hw).T.copy(); Z = np.broadcast_to(z[:, None], X.shape).copy()
        _G.update(X=X, Z=Z, Y0=P.skin_top(X, Z), idx=(np.arange(nr)[:, None] * R + np.arange(nc)[None, :]).ravel(), nr=nr, nc=nc)
        me = O['Palm'].data; a = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', a); _G['P'] = a.reshape(-1, 3).astype(float) / MM
        _G['nz'] = np.linspace(-26, 26, 261); _G['closed'] = None
    return _G


def setattr_(ob, name, arr, idx=None):
    at = ob.data.attributes[name].data
    if idx is None: at.foreach_set('value', np.asarray(arr, 'f')); return
    full = np.zeros(len(at), 'f'); full[idx] = np.asarray(arr, 'f').ravel(); at.foreach_set('value', full)


def wound(t, open_):
    G = grid(); X, Z = G['X'], G['Z']
    if open_ <= 0 and G['closed']: return
    st = dict(tip_z=t['tip_z'], gap=t['gap'], open=open_)
    D = P.depth(X, Z, st) if open_ > 0 else np.zeros_like(X)
    G['closed'] = open_ <= 0
    dxs = np.gradient(D, axis=1) / np.gradient(X, axis=1); dzs = np.gradient(D, axis=0) / np.gradient(Z, axis=0)
    slope = np.hypot(dxs, dzs)
    g = P.gap_of(Z, st) if open_ > 0 else 0 * Z; xl = P.xl_of(Z); behind = (Z > t['tip_z']) * (Z < P.Z_START + .4)
    slit = np.exp(-((X - xl) / .13) ** 2) * behind * (1 - sstep(.3, .9, g)) * (D < 6) * (open_ > 0)
    edge = np.abs(np.abs(X - xl) - g)
    blood = np.exp(-(edge / .8) ** 2) * (g > .15) * behind * (D > 5) * .5
    blood = np.maximum(blood, np.exp(-((D - .7) / .45) ** 2) * (D > .05) * (.35 + .65 * (np.sin(Z * 1.9 + X * .7) > .35)) * .9 * (open_ > 0))      # blood along the cut skin edge, running a little down the wall
    tension = np.exp(-(edge / 1.5) ** 2) * (g > .12) * behind * sstep(.1, 1.2, g)
    Pn = G['P'].copy(); top = G['idx']
    Pn[top, 0] = X.ravel(); Pn[top, 1] = (G['Y0'] - D).ravel(); Pn[top, 2] = Z.ravel()
    O['Palm'].data.vertices.foreach_set('co', (Pn * MM).astype('f').ravel()); O['Palm'].data.update()
    film = (D > 4.6) * (.11 + .45 * np.exp(-((X - xl) / 3.0) ** 2) * (1 + .25 * np.sin(Z * .31 + 1.))) * (open_ > 0) * (np.abs(X) < 7.5)      # a thin film of blood lying in the bed, gathering toward the cut (the shader turns it into a darkened, reddened layer, in patches)
    behind_z = np.clip(Z - t['tip_z'], 0, None)
    ooze = np.exp(-((X - xl) / (.75 + .22 * np.clip(behind_z, 0, 6))) ** 2) * np.exp(-behind_z / 4.5) * sstep(-.9, .2, Z - t['tip_z']) * sstep(4.0, 5.0, D) * (open_ > 0)      # fresh blood welling where the blade has just passed, thinning behind it
    pool = sstep(7.0, 8.0, D) * .95 * (open_ > 0)                                                                                 # dark blood pooled low in the parted cut
    blood = np.clip(np.maximum(np.maximum(blood, film), np.maximum(pool, ooze * .95)), 0, 1)
    for n, v in (('dz', D), ('slope', slope), ('slit', slit), ('blood', blood), ('tension', tension)): setattr_(O['Palm'], n, v, top)


def nerve(t):
    G = grid(); z = G['nz']; n = 28
    a, b = P.nerve_profile(z, dict(squeeze=t['squeeze']))
    b = b * (1 + .05 * t['pulse'] * (1 - t['squeeze']))
    cx = P.NERVE_X + .25 * np.sin(z / 6.) + .1 * np.sin(z / 2.3); cy = -7.0 - b
    Pv = PM.tube_arrays(z, cx, cy, a, b, n)
    Pv = np.vstack([Pv, [cx[0], cy[0], z[0]], [cx[-1], cy[-1], z[-1]]])
    O['Median nerve'].data.vertices.foreach_set('co', (Pv * MM).astype('f').ravel()); O['Median nerve'].data.update()
    cong = np.repeat(t['squeeze'] * np.exp(-((z - 11.5) / 5.5) ** 2) * .75, n); setattr_(O['Median nerve'], 'cong', np.append(cong, [0, 0]))
    nodeval('Median nerve', 'pallor', t['pallor'])


def retractors(t):
    for name, sgn, z0 in RETRACTORS:
        r = O[name]; foot = float(P.skin_half(z0)) - P.WALL * .85
        tip = np.array([sgn * (foot + .15), -P.LIG_TOP + .2, z0])
        r.matrix_world = pose(tip, np.array([sgn * .40, .92, 0.]), xdir=(0, 0, sgn)); hide(r, False)


def apply(f, mode):
    t = tl(f); surg = mode in ('surg', 'ext')
    set_coll('FIELD', False); set_coll('SECT', surg); set_coll('TOOLS', True)
    for n in ['Median nerve'] + ['Flexor tendon %d' % k for k in range(len(P.TENDONS))]: O[n].hide_render = not surg
    nodeval('Palm tissue', 'clipz', 1000. if surg else P.ZC * MM + .0002); nodeval('Palm tissue', 'bloodamt', t['bloodamt'])
    wound(t, 1. if surg else 0.)
    if surg:
        nerve(t); retractors(t)
        if t['blade'] > 0:
            zt = t['tip_z']; tip = np.array([float(P.xl_of(zt)), -P.LIG_TOP - 1.15, zt]) + A_SCALPEL * (70 * t['lift'])
            sc = O['Scalpel']; sc.matrix_world = pose(tip, A_SCALPEL, xdir=E_SCALPEL) @ Matrix.Diagonal((SC_SCALE, SC_SCALE, SC_SCALE, 1)); hide(sc, False)
        return t
    S_ = O['Wrist section']; G = grid()
    if 'face' not in G:
        co = np.empty(len(S_.data.vertices) * 3, 'f'); S_.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3) / MM
        G['face'] = (co[:, 0].astype(float), co[:, 1].astype(float)); G['static'] = {}
    X, Y = G['face']
    if not G['static']:
        G['static'] = P.section(X, Y, dict(squeeze=0., rise=0., gap=0., round=0.), want=('out', 'canal', 'bone', 'musc', 'ves', 'ext'))
        for k, v in G['static'].items(): setattr_(S_, k, np.clip(v, -60, 60))
    st = dict(squeeze=t['s_squeeze'], rise=t['s_rise'], gap=t['s_gap'], round=t['s_round'], glide=t['s_glide'])
    d = P.section(X, Y, st, want=DYN)
    for k in DYN: setattr_(S_, k, np.clip(d[k], -60, 60))
    nodeval('Wrist section', 'sweep', float(min(1., max(0., (f - 296) / 70.))) if f < 372 else 0.)
    nodeval('Wrist section', 'press', t['s_squeeze'])
    if t['blade2'] > 0:
        tip = np.array([P.XL + 3.0 * (1 - t['b2_down']), float(P.tcl_y(P.XL)) + 7.0 * (1 - t['b2_down']) + .1, P.ZC + .35]) + np.array([.62, .62, .48]) / .96 * 70 * ((1 - ramp(f, 494, 530)) + ramp(f, 584, 648))
        sc = O['Scalpel']; sc.matrix_world = pose(tip, np.array([.62, .62, .48]), xdir=(.2, -1, .0)) @ Matrix.Diagonal((SC_SCALE, SC_SCALE, SC_SCALE, 1)); hide(sc, False)
    return t


def after_place(mode):
    """The master's rig lights the subject from the camera's side; for a wound this deep the key is lowered toward the horizon on the little-finger side and the fill taken down, so the
    walls cast shadow into the wound and the canal falls dark under the ligament's edge."""
    from mathutils import Matrix, Vector as V
    cam = O['Camera']; fwd = -(cam.matrix_world.to_3x3() @ V((0, 0, 1))); aim = cam.matrix_world.translation + fwd * cam.data.dof.focus_distance
    _cards(); O['Fill'].data.energy *= .12; right = cam.matrix_world.to_3x3() @ V((1, 0, 0))
    for nm, off, size in (('Strip A', (-.07, .16, .10), (.07, .012)), ('Strip B', (.10, .12, -.02), (.012, .05))):
        pa = aim + right * off[0] + V((0, off[1], 0)) + (-fwd) * off[2]; c = O[nm]
        c.matrix_world = Matrix.Translation(pa) @ (aim - pa).to_track_quat('-Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((size[0], size[1], 1, 1))
    if mode in ('surg', 'ext'):
        pos = aim + right * (-.075) + V((0, .045, 0)) - fwd * .05
        key = O['Key']; key.matrix_world = Matrix.Translation(pos) @ (aim - pos).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
        key.data.energy = key.data.energy * ((pos - aim).length / .24) ** 2 * 1.3
    else:      # the cut face: lit from the left at a low angle, so the light falls off across the face and the tissue's own relief throws small shadows
        back = -fwd; pos = aim + right * (-.085) + V((0, .05, 0)) + back * .07
        key = O['Key']; key.matrix_world = Matrix.Translation(pos) @ (aim - pos).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
        key.data.energy = key.data.energy * ((pos - aim).length / .27) ** 2 * 1.2


def _cards():
    """Two narrow emissive strips beside the field that no camera ray sees: they give the wet tissue its glints and the steel its sharp reflections."""
    if 'Strip A' in O: return
    for nm in ('Strip A', 'Strip B'):
        me = bpy.data.meshes.new(nm); me.from_pydata([(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [], [(0, 1, 2, 3)])
        ob = bpy.data.objects.new(nm, me); bpy.context.scene.collection.objects.link(ob); ob.visible_camera = False
        m = bpy.data.materials.new(nm); m.use_nodes = True; n = m.node_tree.nodes; n.remove(n['Principled BSDF'])
        em = n.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 4.; m.node_tree.links.new(em.outputs[0], n['Material Output'].inputs['Surface']); me.materials.append(m)
