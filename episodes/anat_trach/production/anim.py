"""Draft-3 frame state, cameras, render loop and contact checks for the tracheostomy scene.
Blender -b trach.blend -P anim.py -- render A B [--res 270] [--spp 4] [--dof] [--alt] [--out DIR] [--frames f,f,...]
Blender -b trach.blend -P anim.py -- check [--frames ...]"""
import json
import math
import os
import sys
import time
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as K
from common import sstep, field, tr_out

MM = .001
S = bpy.context.scene
O = bpy.data.objects
N = 630           # animation clock: the action is authored on a 630-tick clock
N_OUT = 900       # output frames: 30.000 s at 30 fps; output frame F shows clock time F * TS
TS = N / N_OUT
ALT = False      # render the incoming side of each dissolve
NODOF = True
# (first frame, end frame, outgoing view, incoming view): both sides are rendered and cross-faded in compose.py
DISSOLVES = [(90, 112, 'ext', 'sect'), (172, 182, 'sect', 'surg'), (505, 515, 'surg', 'sect'), (520, 532, 'sect', 'sect'), (600, 612, 'sect', 'ext')]
SEAT = (520, 532)   # master v3: the tube's passage is not shown; the poised tube dissolves to the seated tube

def mode_of(f, alt=False):
    if alt:
        for a, b, out, inc in DISSOLVES:
            if a <= f < b: return inc
        return None
    if f < 112 or f >= 612: return 'ext'
    if f < 182: return 'sect'
    if f < 515: return 'surg'
    return 'sect'

def ramp(f, a, b, lo=0., hi=1.):
    return lo + (hi - lo) * float(sstep(a, b, f))

def lin(f, a, b, lo=0., hi=1.):
    return lo + (hi - lo) * min(1, max(0, (f - a) / (b - a)))

def blend(u):
    return .45 * u + .55 * u * u * (3 - 2 * u)

def keyv(name, key, v):
    O[name].data.shape_keys.key_blocks[key].value = v

def mat(cols, pos, scale=1.):
    m = Matrix((cols[0], cols[1], cols[2])).transposed().to_4x4()
    m = Matrix.Translation(V(pos) * MM) @ m
    if scale != 1.: m = m @ Matrix.Scale(scale, 4)
    return m

def hide(ob, h):
    ob.hide_render = h
    for c in ob.children_recursive: c.hide_render = h

def set_coll(name, hidden):
    for ob in bpy.data.collections[name].objects: ob.hide_render = hidden

def nodeval(mat_name, name, v):
    bpy.data.materials[mat_name].node_tree.nodes[name].outputs[0].default_value = v

def about_c(angle):
    c = V((0, K.C[0], K.C[1])) * MM
    return Matrix.Translation(c) @ Matrix.Rotation(angle, 4, 'X') @ Matrix.Translation(-c)

# ------------------------------------------------------------------ timeline

def tl(f, seated=None):
    t = {}
    # S02 f180-255: skin incision, tip from z=13 to z=-8
    q = float(sstep(198, 232, f)); t['z_tip'] = (K.ZC + 11) - 21 * q
    zo = t['z_tip'] - 6.6; hw = 2 * K.LI / 12
    cut = [float(np.clip((((K.ZC + K.LI) - (k + .5) * hw) - zo) / hw, 0, 1)) * float(sstep(192, 198, f)) for k in range(12)]
    t['cut'] = [1.] * 12 if f >= 233 else cut
    t['blood'] = ramp(f, 200, 250); t['front'] = t['z_tip'] + 1.5 if f < 233 else -99.
    # S03 f255-315: retraction of skin, fat, platysma
    t['ret_in'] = ramp(f, 255, 265)
    t['retract'] = lin(f, 256, 264, 0, .24) if f < 264 else ramp(f, 264, 280, .24, 1)
    t['fat'] = ramp(f, 280, 294); t['plat'] = ramp(f, 292, 306)
    # S04 f315-375: strap muscles; S05 f375-435: isthmus
    t['strap'] = ramp(f, 322, 352)
    t['cran_in'] = ramp(f, 376, 385); t['isth'] = ramp(f, 385, 401)
    t['A'] = .85 + t['retract'] * (K.A_MAX - .85)
    y = 12.12
    y = ramp(f, 294, 299, y, 8.42); y = ramp(f, 306, 311, y, 7.62) if f >= 306 else y
    y = ramp(f, 352, 362, y, 2.78) if f >= 352 else y
    t['ret_y'] = y
    # S06 f425-510: lower cut, Allis clamp, side and upper cuts, fragment out
    xt = -2.8 + 6.0 * float(sstep(432, 442, f)); t['xt'] = xt
    xf = xt + 1.6 + .5 + K.SLIT_W / 3
    if f < 427: s = [0.] * 6
    else:
        pre = lin(f, 427, 432)
        s = [float(np.clip((xf - (-K.SLIT_W + (k + .5) * (K.SLIT_W / 3))) / (K.SLIT_W / 3) + 1, 0, 1)) * pre for k in range(6)]
    t['slit'] = [1.] * 6 if f >= 443 else s
    t['lift'] = 80 * float(sstep(489, 507, f)) ** 1.6
    t['open'] = 1. if f >= 489 else 0.
    # S07 f510-565 and S08 f565-612 in section; everything is seated outside that span
    live = 505 <= f < 612
    if seated is None: seated = f >= SEAT[1]
    here = live and not seated          # before the dissolve: wound held open, tube poised outside the window
    t['u'] = 0. if here else 1.
    t['advance'] = 6 * ramp(f, 516, 531) if here else 0.
    t['stretch'] = 0. if here else 1.
    t['wide'] = 1. if here else 0.
    t['ret_out'] = 0. if here else 1.
    t['obt'] = ramp(f, 542, 553) if live else 1.
    t['inner'] = 1 - ramp(f, 552, 558) if live else 0.
    t['circ'] = 1 - ramp(f, 557, 564) if live else 0.
    t['cuff'] = ramp(f, 556, 568) if live else 1.
    t['ett'] = ramp(f, 508, 530) if live else 1.
    t['slack'] = 1 - ramp(f, 578, 594) if live else 0.
    return t

# ------------------------------------------------------------------ cameras
def L(a, b, u): return np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * u

def hook_cam(g):
    """g 600..630: pull back from the seated tube to the draped neck. g 630..810 (frames 0..180): one slow
    continuous push from the draped neck into the stoma. The move comes to rest at the loop point."""
    if g < 630:
        u = max(0., (g - 600) / 30); e = u * u * (3 - 2 * u)
        return L((0, 5, -2), (0, 14, 14), e), (L(36, 47, e), L(-4, -11, e)), 104 * (200 / 104) ** e
    u = min(1., (g - 630) / 180); e = (.2 * u + .8 * u * u * (3 - 2 * u)) ** .85
    return L((0, 14, 14), (0, 3, 0), e), (L(47, 33, e), L(-11, -6, e)), 200 * (70 / 200) ** e

SURG_KEYS = [(172, 160, (0, 14, 4), (.22, 1, -.30)), (255, 96, (0, 14, 2), (.16, 1, -.34)), (315, 66, (0, 11, 3), (-.06, 1, -.30)),
             (375, 47, (0, 7, 3), (.14, 1, -.26)), (420, 40, (0, 2, 2), (.12, 1, -.30)), (489, 36, (0, 0, 2.2), (.08, 1, -.24)), (515, 30, (0, 0, 2.2), (.05, 1, -.2))]

def surg_cam(f):
    f = min(max(f, 172), 515)
    for (a, Ha, ta, da), (b, Hb, tb, db) in zip(SURG_KEYS[:-1], SURG_KEYS[1:]):
        if a <= f <= b: break
    u = (f - a) / (b - a); e = .6 * u + .4 * u * u * (3 - 2 * u)
    return L(ta, tb, e), L(da, db, e), Ha * (Hb / Ha) ** e

def camera(f, mode):
    """Target (mm), direction to camera (vector, or azimuth/elevation in degrees), field height (mm)."""
    if mode == 'surg': return surg_cam(f)
    g = f + 630 if f < 300 else f
    if mode == 'ext' or f < 300 or f >= 600: return hook_cam(g)
    if f < 565:
        u = blend(lin(f, 505, 565)); return L((0, 9, 4), (0, 3, -3), u), (L(22, 30, u), -5), L(96, 80, u)
    u = blend(lin(f, 565, 600)); tg, d, H = hook_cam(600)
    return L((0, 3, -3), tg, u), (L(30, d[0], u), L(-5, d[1], u)), 80 * (H / 80) ** u

DIST = 320.

def apply_camera(f, mode):
    tg, d, H = camera(f, mode)
    sect = mode != 'surg'
    if sect:
        az, el = math.radians(d[0]), math.radians(d[1])
        d = np.array([math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)])
    d = np.asarray(d, float); d /= np.linalg.norm(d)
    cam = O['Camera']; pos = V(tg + d * DIST) * MM
    fwd = -V(d); right = fwd.cross(V((0, 0, 1))).normalized(); upv = right.cross(fwd).normalized()
    cam.matrix_world = Matrix.Translation(pos) @ Matrix((right, upv, -fwd)).transposed().to_4x4()
    cam.data.lens = 36 * DIST / H
    cam.data.dof.focus_distance = DIST * MM
    cam.data.dof.aperture_fstop = cam.data.lens / (LOOK['aperture'] * H); cam.data.dof.use_dof = not NODOF
    r, u_, back = np.array(right), np.array(upv), d
    def place(name, offs, watts, size=None):
        o = O[name]; p = np.asarray(tg) + offs[0] * r + offs[1] * u_ + offs[2] * back
        dirv = V(np.asarray(tg) - p).normalized()
        o.matrix_world = Matrix.Translation(V(p) * MM) @ dirv.to_track_quat('-Z', 'Y').to_matrix().to_4x4()
        o.data.energy = watts * LOOK['gain']
        if size: o.data.size = size
    k = LOOK['key_size']
    if mode == 'surg': place('Key', (-60, 110, 330), 1.7, k); place('Rim', (210, -70, 40), .45); place('Fill', (30, -40, 300), .05)
    elif mode == 'ext': place('Key', (140, 230, 170), 1.9, k); place('Rim', (-230, 70, -70), .6); place('Fill', (-70, -150, 260), .05)
    else: place('Key', (150, 240, 150), 1.7, k); place('Rim', (-230, 60, -60), .55); place('Fill', (-60, -160, 260), .06)

LOOK = dict(aperture=.035, gain=1.15, key_size=.05)

# ------------------------------------------------------------------ state
_PATH = None
def tracer_path():
    global _PATH
    if _PATH is None:
        cy, cz = K.Y0 + 30, K.Z0 - 14
        p = [(cy + 14, cz - s) for s in np.arange(22, 0, -.5)]
        p += [(cy + 14 * math.sin(a), cz + 14 * math.cos(a)) for a in np.linspace(math.pi / 2, 0, 44)]
        p += [(y, K.Z0) for y in np.arange(K.Y0 + 30, K.Y0, -.5)]
        p += [tuple(q) for q in K.centerline(step=.5)]
        p += [(K.YL, z) for z in np.arange(K.Z0 - K.R - K.LS - .5, -96, -.5)]
        p = np.array(p); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        _PATH = (p, s)
    return _PATH

CLAMP_S = np.array((0, .94, -.34)) / np.linalg.norm((0, .94, -.34))

def clamp_offset(f):
    """The hooked jaw comes down the shaft axis, passes in through the incision, then rises behind the edge."""
    a = 100 * (1 - float(sstep(442, 449, f))); b = 3.4 * (1 - float(sstep(449, 452, f))); c = .635 * (1 - float(sstep(452, 454, f)))
    return V(CLAMP_S) * a + V((0, b, -c))

def outline(p):
    """Tip position for the side and upper cuts: up the left margin, across the top, down the right margin."""
    w = K.WIN_W - .4
    xs = np.concatenate([np.full(8, -w), np.linspace(-w, w, 30), np.full(8, w)])
    zs = np.concatenate([np.linspace(K.WIN_LO + .8, float(K.win_top(w)), 8), K.win_top(np.linspace(-w, w, 30)), np.linspace(float(K.win_top(w)), K.WIN_LO + .8, 8)])
    sl = np.concatenate([[0], np.cumsum(np.hypot(np.diff(xs), np.diff(zs)))]); q = p * sl[-1]
    return float(np.interp(q, sl, xs)), float(np.interp(q, sl, zs))

def tube_pose(u, advance=0.):
    psi, tt = K.insert_pose(u); a = -psi; tt = tt - advance if u <= 0 else tt
    return Matrix.Translation(-tt * MM * V((0, math.sin(a), -math.cos(a)))) @ about_c(a)

def state(f, alt=False):
    S.frame_set(int(round(f)))
    mode = mode_of(f, alt)
    t = tl(f, True if (alt and SEAT[0] <= f < SEAT[1]) else None)
    apply_camera(f, mode)
    surg = mode == 'surg'; ext = mode == 'ext'
    set_coll('SURG', not surg); set_coll('SECT', mode != 'sect'); set_coll('TOOLS', not surg); set_coll('EXT', not ext)
    if surg:
        set_coll('DEVICE', True)
        O['Blood pool'].hide_render = True   # its straight edges showed in the wound; pooling stays in the tissue shading
        for k in range(12): keyv('Skin', f'cut{k}', t['cut'][k])
        keyv('Skin', 'retract', t['retract'])
        keyv('Fat', 'open', t['fat']); keyv('Platysma', 'open', t['plat']); keyv('Strap muscles', 'open', t['strap'])
        keyv('Thyroid isthmus', 'retract', t['isth'])
        for k in range(6): keyv('Trachea', f'slit{k}', t['slit'][k])
        keyv('Trachea', 'open', t['open'])
        for m_ in ('Prepped skin',): nodeval(m_, 'blood', t['blood']); nodeval(m_, 'front', t['front'])
        sc = O['No. 15 scalpel']; show = True
        if 181 <= f < 255:
            a = math.radians(35); s_, c_ = math.sin(a), math.cos(a)
            z = t['z_tip']; L_ = 110 * (1 - float(sstep(181, 198, f))) + 110 * float(sstep(238, 254, f)); up_ = 14 * float(sstep(233, 241, f))
            y = float(field('skin_t')(0, z)) - 1.0
            sc.matrix_world = mat(((0, c_, s_), (1, 0, 0), (0, s_, -c_)), (0, y + up_ + L_ * s_, z - L_ * c_), 2.)
        elif 421 <= f < 449:
            a = math.radians(75); s_, c_ = math.sin(a), math.cos(a)
            L_ = 70 * (1 - float(sstep(421, 431, f))) + 70 * float(sstep(444, 449, f)); up_ = 8 * float(sstep(442, 445, f))
            sc.matrix_world = mat(((-s_, c_, 0), (0, 0, 1), (c_, s_, 0)), (t['xt'] + L_ * c_, float(tr_out(t['xt'])) - 1.0 + up_ + L_ * s_, K.WIN_LO + .55), 1.3)
        elif 453 <= f < 490:
            x, z = outline(blend(lin(f, 456, 486)) * .999)
            a = math.radians(90 + 15 * max(-1., min(1., x / 5.))); s_, c_ = math.sin(a), math.cos(a)
            L_ = 70 * (1 - float(sstep(453, 456, f))) + 70 * float(sstep(486, 489, f))
            sc.matrix_world = mat(((-s_, c_, 0), (0, 0, 1), (c_, s_, 0)), (x + L_ * c_, float(tr_out(x)) + .75 + L_ * s_, z), 1.3)
        else: show = False
        hide(sc, not show)
        A = t['A'] * .845; zb = K.ZC + 6; up = 34 * (1 - t['ret_in']); vis = f >= 255
        r = O['Retractor right']; r.children[0].scale = (1.7, 1.25, 1.0)
        r.matrix_world = mat(((0, 0, -1), (-1, 0, 0), (0, 1, 0)), (-A + .1 + .73, t['ret_y'] + .3 + up, zb + .6)); hide(r, not vis)
        l = O['Retractor left']; l.matrix_world = mat(((0, 0, 1), (1, 0, 0), (0, 1, 0)), (A - .1 - .73, t['ret_y'] + .3 + up, zb - .6)); hide(l, not vis)
        c = O['Retractor cranial']; c.children[0].scale = (1.2, 1.25, 1.5)
        tau = math.radians(5); R = Matrix.Rotation(-tau, 3, 'X') @ Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0))).transposed()
        zbord = -8 + 21.5 * t['isth']
        lip = V((0, .95, zbord - .2)) + V((0, 32, 3)) * (1 - t['cran_in'])
        c.matrix_world = Matrix.Translation((lip - R @ V((.42, .73, -.45))) * MM) @ R.to_4x4(); hide(c, f < 376)
        # clamp and the window fragment
        cl = O['Allis clamp']; fr = O['Tracheal window fragment']
        T = Matrix.Translation(V(CLAMP_S) * t['lift'] * MM)
        cl.matrix_world = T @ Matrix.Translation(clamp_offset(f) * MM); hide(cl, not (442 <= f < 508))
        fr.matrix_world = T; fr.hide_render = not (489 <= f < 508); keyv('Tracheal window fragment', 'slit', 1 - ramp(f, 489, 495))
        return t, mode
    for n in ('Skin section', 'Fat section', 'Platysma section', 'Strap muscles section', 'Pretracheal tissue section'):
        keyv(n, 'wide', t['wide'])
    keyv('Trachea section', 'stretch', t['stretch']); keyv('Tracheal ring sections', 'stretch', t['stretch'])
    r = O['Retractor right']; held = mode == 'sect' and 505 <= f < 612 and t['ret_out'] < 1; r.children[0].scale = (1.7, 1.25, 1.0)
    r.matrix_world = mat(((0, 0, -1), (-1, 0, 0), (0, 1, 0)), (-K.A_MAX * .845 + .1 + .73, 2.78 + .3 + 45 * t['ret_out'], K.ZC + 6 + .6)); hide(r, not held)
    rig = O['Tracheostomy tube rig']; hide(rig, False)
    rig.matrix_world = tube_pose(t['u'], t['advance'])
    ob = O['Obturator']; q = t['obt']
    ob.matrix_local = Matrix.Translation((0, 62 * MM * q, 0))
    hide(ob, q >= 1); O['Obturator shaft'].hide_render = q > 0 or q >= 1; O['Obturator stem'].hide_render = not (0 < q < 1)
    O['Inner cannula connector'].matrix_local = Matrix.Translation((0, 55 * MM * t['inner'], 0)); O['Inner cannula connector'].hide_render = t['inner'] >= 1
    O['Breathing circuit'].matrix_local = Matrix.Translation((0, 70 * MM * t['circ'], 0)); O['Breathing circuit'].hide_render = t['circ'] >= 1
    keyv('Cuff', 'inflate', t['cuff'])
    tie = O['Neck tie']; tie.hide_render = (505 <= f < 565) and mode == 'sect'; keyv('Neck tie', 'slack', t['slack'])
    ett = O['Oral endotracheal tube']; ett.matrix_world = Matrix.Translation((0, 0, 75 * MM * t['ett'])); hide(ett, t['ett'] >= 1 or ext)
    p, s = tracer_path(); Ltot = 18 * 9.
    on = mode == 'sect' and not (505 <= f < 568)
    gain = ramp(f, 568, 576) if 505 <= f < 612 else 1.
    for k in range(26):
        b = O[f'Tracer bead {k:02d}']
        if k >= 18 or not on: b.hide_render = True; continue
        sv = (k * 9. + 1.5 * f) % Ltot
        if sv > s[-1] - 1: b.hide_render = True; continue
        i = int(np.searchsorted(s, sv)); i = min(max(i, 1), len(p) - 1)
        a_, b_ = p[i - 1], p[i]; w = (sv - s[i - 1]) / max(s[i] - s[i - 1], 1e-9)
        pos = a_ + (b_ - a_) * w; tan = V((0, b_[0] - a_[0], b_[1] - a_[1])).normalized()
        scl = gain * float(sstep(0, 10, sv)) * float(1 - sstep(s[-1] - 16, s[-1] - 2, sv))
        b.hide_render = scl < .03
        b.matrix_world = Matrix.Translation(V((0, pos[0], pos[1])) * MM) @ tan.to_track_quat('Z', 'X').to_matrix().to_4x4() @ Matrix.Scale(max(scl, .01), 4)
    return t, mode

# ------------------------------------------------------------------ anchors
LABELS = [(122, 172, '코·입 우회', 'left'), (326, 372, '목 앞쪽 근육', 'left'), (388, 419, '기관 연골', 'right'), (517, 562, '기관 내강', 'left')]

def anchor(f, t):
    for a, b, text, side in LABELS:
        if a <= f < b: break
    else: return None
    if a == 122: P = (0, -3.5, float(K.arc(math.asin((K.Y0 + 3.5) / K.R))[1]))
    elif a == 326:
        w = t['strap'] * K.A_MAX; P = (min(w + 1.2, 11.0) * .9, 7.4 if w < 9.6 else 5.6, -2.0)
    elif a == 388: P = (-3.6, float(tr_out(3.6)) + .45, -5.0)
    else: P = (-2.5, -11.5, -17.0)
    bpy.context.view_layer.update()
    co = world_to_camera_view(S, O['Camera'], V(P) * MM)
    fade = min(1, (f - a + 1) / 8, (b - f) / 8)
    return {'label': text, 'side': side, 'x': round(co.x * 540, 2), 'y': round((1 - co.y) * 960, 2), 'opacity': round(max(0, fade), 3)}

# ------------------------------------------------------------------ contact check
def bvh(ob, dg):
    e = ob.evaluated_get(dg); me = e.to_mesh()
    try:
        vs = [e.matrix_world @ v.co for v in me.vertices]
        me.calc_loop_triangles()
        return BVHTree.FromPolygons(vs, [tuple(tr.vertices) for tr in me.loop_triangles]), vs, [tuple(tr.vertices) for tr in me.loop_triangles]
    finally: e.to_mesh_clear()

TISSUE_SURG = ['Skin', 'Fat', 'Platysma', 'Strap muscles', 'Pretracheal bed', 'Thyroid isthmus', 'Trachea', 'Surgical drape']
TISSUE_SECT = ['Skin section', 'Fat section', 'Platysma section', 'Strap muscles section', 'Pretracheal tissue section', 'Thyroid isthmus.001',
               'Trachea section', 'Tracheal ring sections', 'Deep cervical tissue section', 'Oesophagus section',
               'Cricoid cartilage (BodyParts3D FJ2440)', 'Thyroid cartilage (BodyParts3D FJ2808)']

def check(frames):
    worst = {}
    for f in frames:
        t, mode = state(f); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        if mode == 'ext': continue
        tools = []
        if mode == 'sect':
            for n in ('Outer cannula', 'Neck flange', 'Flange hub', 'Obturator shaft', 'Obturator cap', 'Inner cannula connector', 'Breathing circuit', 'Oral tube wall', 'Neck tie', 'Pilot line', 'Pilot balloon'):
                if not O[n].hide_render: tools.append(O[n])
            names = ['Retractor right']
        else: names = ['No. 15 scalpel', 'Retractor right', 'Retractor left', 'Retractor cranial', 'Allis clamp']
        for n in names:
            for c in O[n].children_recursive:
                if c.type == 'MESH' and not c.hide_render: tools.append(c)
        tb_all = [(tool, bvh(tool, dg)) for tool in tools]
        for tis in (TISSUE_SECT if mode == 'sect' else TISSUE_SURG):
            tb, tv, tt = bvh(O[tis], dg)
            for tool, (ob_, ov, ot) in tb_all:
                pairs = ob_.overlap(tb)
                if not pairs: continue
                depth = 0.
                for vi in {v for a, _ in pairs for v in ot[a]}:
                    hit = tb.find_nearest(ov[vi])
                    if hit[0] is None: continue
                    if (ov[vi] - hit[0]).dot(hit[1]) < 0: depth = max(depth, hit[3] * 1000)
                key = (tool.name[:28], tis[:26])
                if depth > worst.get(key, (0, 0))[0]: worst[key] = (round(depth, 3), f)
    return worst

# ------------------------------------------------------------------ render
def setup(res, spp):
    r = S.render; r.resolution_x = res; r.resolution_y = res * 16 // 9; r.resolution_percentage = 100
    r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'; r.image_settings.compression = 15
    c = S.cycles; c.samples = spp; c.use_adaptive_sampling = False; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces = 8; c.transmission_bounces = 8; c.transparent_max_bounces = 8; c.glossy_bounces = 4; c.diffuse_bounces = 3
    c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 6
    S.view_settings.exposure = -.55
    try:
        p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices()
        for d in p.devices: d.use = True
        c.device = 'GPU'
    except Exception as e: print('GPU unavailable', e)

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:]
    opt = lambda k, d: type(d)(argv[argv.index(k) + 1]) if k in argv else d
    frames = [int(x) for x in opt('--frames', '').split(',')] if '--frames' in argv else None
    if argv[0] == 'check':
        frames = frames or (list(range(182, 505, 3)) + list(range(505, 612, 2)) + [120, 150])
        w = check(frames)
        json.dump({f'{a} | {b}': v for (a, b), v in w.items()}, open(HERE + '/penetration_master.json', 'w'), indent=1, ensure_ascii=False)
        for k, v in sorted(w.items(), key=lambda kv: -kv[1][0])[:16]: print('PEN', k, v)
        print('PEN worst', max([v[0] for v in w.values()], default=0))
    elif argv[0] == 'render':
        res, spp = opt('--res', 270), opt('--spp', 4); ALT = '--alt' in argv; NODOF = '--dof' not in argv
        out = opt('--out', HERE + ('/.cache/final_alt' if ALT else '/.cache/final'))
        os.makedirs(out, exist_ok=True); setup(res, spp)
        if frames is None:   # output frame numbers
            frames = [F for F in range(N_OUT) if mode_of(F * TS, True)] if ALT else range(int(argv[1]), int(argv[2]))
        anchors = {}; apath = out + '/anchors.json'
        if os.path.exists(apath): anchors = json.load(open(apath))
        for F in frames:
            f = F * TS
            if os.path.exists(f'{out}/{F:04d}.png') and '--skip' in argv: continue
            t, mode = state(f, ALT)
            a = None if ALT else anchor(f, t)
            if a: anchors[str(F)] = a
            S.render.filepath = f'{out}/{F:04d}.png'
            bpy.ops.render.render(write_still=True)
            print('RENDERED', F, mode, round(time.time() % 100000, 1), flush=True)
        json.dump(anchors, open(apath, 'w'), ensure_ascii=False)
