"""Frame state, cameras, render loop and contact checks for the tracheostomy scene.
Blender -b trach.blend -P anim.py -- render A B [--res 540] [--spp 12] [--out DIR] [--frames f,f,...]
Blender -b trach.blend -P anim.py -- check"""
import json
import math
import os
import sys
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
N = 630

def ramp(f, a, b, lo=0., hi=1.):
    return lo + (hi - lo) * float(sstep(a, b, f))

def lin(f, a, b, lo=0., hi=1.):
    return lo + (hi - lo) * min(1, max(0, (f - a) / (b - a)))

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

# ------------------------------------------------------------------ timeline values
def tl(f):
    t = {}
    # skin incision: tip runs from z=17 to z=-13
    q = float(sstep(62, 96, f)); t['z_tip'] = 13 - 21 * q
    zo = t['z_tip'] - 6.3 if f < 97 else -99
    t['cut'] = [1. if f >= 97 else float(np.clip(((17 - (k + .5) * 2.5) - zo) / 2.5, 0, 1)) for k in range(12)]
    if f < 97: t['cut'] = [c * float(sstep(56, 62, f)) for c in t['cut']]
    t['retract'] = lin(f, 118, 126, 0, .24) if f < 126 else ramp(f, 126, 146, .24, 1)
    t['fat'] = ramp(f, 146, 164); t['plat'] = ramp(f, 164, 182); t['strap'] = ramp(f, 208, 244)
    t['isth'] = ramp(f, 283, 306)
    t['A'] = .85 + t['retract'] * (K.A_MAX - .85)
    y = 12.12
    y = ramp(f, 164, 170, y, 8.42); y = ramp(f, 182, 188, y, 7.62) if f >= 182 else y
    y = ramp(f, 244, 255, y, 2.78) if f >= 244 else y
    t['ret_y'] = y
    t['ret_in'] = ramp(f, 117, 127)
    t['cran_in'] = ramp(f, 268, 281)
    # tracheal incision
    xb = -2.9 + 4.8 * float(sstep(400, 423, f)); t['xb'] = xb
    t['plunge'] = ramp(f, 392, 400) * (1 - ramp(f, 424, 432))
    xf = xb + 3.4 + .4 + 1.87
    if f < 392: s = [0.] * 6
    else:
        pre = lin(f, 392, 397)
        s = [float(np.clip((xf - (-K.SLIT_W + (k + .5) * 1.8667)) / 1.8667 + 1, 0, 1)) * pre for k in range(6)]
    if f >= 424: s = [1.] * 6
    t['slit'] = s
    t['open'] = ramp(f, 430, 450)
    # section
    t['wide'] = 1 - ramp(f, 506, 515) if 453 <= f else 0.
    u = lin(f, 486, 492, -1, 0) if f < 492 else (lin(f, 492, 506, 0, .5) if f < 506 else lin(f, 506, 520, .5, 1))
    t['u'] = u if 453 <= f else 1.
    t['obt'] = ramp(f, 520, 531) if f >= 453 else 1.
    t['inner'] = 1 - ramp(f, 532, 540) if f >= 453 else 0.
    t['circ'] = 1 - ramp(f, 541, 548) if f >= 453 else 0.
    t['cuff'] = ramp(f, 536, 548) if f >= 453 else 1.
    t['ett'] = ramp(f, 498, 530)
    t['slack'] = 1 - ramp(f, 584, 600) if 453 <= f else 0.
    return t

# ------------------------------------------------------------------ cameras
SHOTS = [(0, 45), (45, 117), (117, 195), (195, 267), (267, 360), (360, 453), (453, 489), (489, 552), (552, 606), (606, 630)]

def blend(u):
    return .45 * u + .55 * u * u * (3 - 2 * u)

def camera(f):
    """Return target (mm), unit direction to camera, field height (mm), section flag."""
    L = lambda a, b, u: np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * u
    if f < 18 or f >= 606:
        u = ((f + 630 if f < 18 else f) - 606) / 42
        return L((0, 23, 6), (0, 22, 14), u), (L(46, 38, u), L(-11, -8, u)), L(100, 185, u), 'ext'
    if f < 45:
        u = (f - 18) / 27
        return L((0, 4, -6), (0, 4, -5), u), (L(37, 31, u), L(-8, -7, u)), L(84, 72, u), 'sect'
    for a, b in SHOTS:
        if a <= f < b: break
    u = blend((f - a) / (b - a))
    if a == 45: return L((0, 14, 4), (0, 14, 1), u), L((.22, 1, -.30), (.16, 1, -.34), u), L(150, 92, u), 'surg'
    if a == 117: return L((0, 12, 3), (0, 11, 2), u), L((-.20, 1, -.26), (-.10, 1, -.30), u), L(76, 60, u), 'surg'
    if a == 195: return L((0, 8, 2), (0, 7, 2), u), L((.04, 1, -.22), (.26, 1, -.26), u), L(56, 44, u), 'surg'
    if a == 267: return L((0, 4, 2), (0, 2, -1), u), L((.22, 1, -.25), (.10, 1, -.32), u), L(46, 35, u), 'surg'
    if a == 360: return L((0, 1, -.5), (0, 0, 0), u), L((-.16, 1, -.30), (-.06, 1, -.18), u), L(38, 25, u), 'surg'
    if a == 453: return L((0, 1, -3), (0, 1, -3), u), (L(35, 27, u), -6), L(66, 60, u), 'sect'
    if a == 489: return L((0, 7, 0), (0, 4, -5), u), (L(24, 31, u), -5), L(78, 70, u), 'sect'
    if a == 552: return L((0, 4, -5), (0, 5, -6), u), (L(30, 39, u), L(-4, 3, u)), L(66, 96, u), 'sect'

DIST = 320.

def apply_camera(f):
    tg, d, H, mode = camera(f)
    sect = mode != 'surg'
    if sect:
        az, el = math.radians(d[0]), math.radians(d[1])
        d = np.array([math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)])
    d = np.asarray(d, float); d /= np.linalg.norm(d)
    pos = V(tg + d * DIST) * MM
    cam = O['Camera']
    q = (-V(d)).to_track_quat('-Z', 'Y')
    up = q @ V((0, 1, 0))
    # keep world +Z up on screen
    cam.matrix_world = Matrix.Translation(pos) @ q.to_matrix().to_4x4()
    fwd = -V(d); right = fwd.cross(V((0, 0, 1))).normalized(); upv = right.cross(fwd).normalized()
    cam.matrix_world = Matrix.Translation(pos) @ Matrix((right, upv, -fwd)).transposed().to_4x4()
    cam.data.lens = 36 * DIST / H
    cam.data.dof.focus_distance = DIST * MM
    cam.data.dof.aperture_fstop = cam.data.lens / (.09 * H)
    # lights follow the view
    r, u_, back = np.array(right), np.array(upv), d
    def place(name, offs, watts, aim=tg):
        o = O[name]; p = np.asarray(tg) + offs[0] * r + offs[1] * u_ + offs[2] * back
        dirv = V(np.asarray(aim) - p).normalized()
        o.matrix_world = Matrix.Translation(V(p) * MM) @ dirv.to_track_quat('-Z', 'Y').to_matrix().to_4x4()
        o.data.energy = watts
    if sect:
        place('Key', (150, 240, 150), 1.3); place('Rim', (-230, 60, -60), .5); place('Fill', (-60, -160, 260), .12)
    else:
        place('Key', (-110, 150, 300), .9); place('Rim', (200, -60, 60), .35); place('Fill', (90, -140, 280), .15)
    return mode

# ------------------------------------------------------------------ state
def set_coll(name, hidden):
    for ob in bpy.data.collections[name].objects: ob.hide_render = hidden

def tube_matrix(u):
    psi, t = K.insert_pose(u)
    a = -psi
    c = V((0, K.C[0], K.C[1])) * MM
    d = V((0, math.sin(a), -math.cos(a)))
    return Matrix.Translation(-t * MM * d) @ Matrix.Translation(c) @ Matrix.Rotation(a, 4, 'X') @ Matrix.Translation(-c)

def about_c(angle):
    c = V((0, K.C[0], K.C[1])) * MM
    return Matrix.Translation(c) @ Matrix.Rotation(angle, 4, 'X') @ Matrix.Translation(-c)

_PATH = None
def tracer_path():
    global _PATH
    if _PATH is None:
        cy, cz = K.Y0 + 30, K.Z0 - 14
        p = [(cy + 14, cz - s) for s in np.arange(22, 0, -.5)]
        p += [(cy + 14 * math.sin(a), cz + 14 * math.cos(a)) for a in np.linspace(math.pi / 2, 0, 44)]
        p += [(y, K.Z0) for y in np.arange(K.Y0 + 30, K.Y0, -.5)]
        p += [tuple(q) for q in K.centerline(extra=0, step=.5)]
        p += [(K.YL, z) for z in np.arange(K.Z0 - K.R - K.TIP - .5, -76, -.5)]
        p = np.array(p); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        _PATH = (p, s)
    return _PATH

def state(f):
    S.frame_set(f)
    t = tl(f)
    mode = apply_camera(f); sect = mode != 'surg'
    set_coll('SURG', sect); set_coll('SECT', mode != 'sect'); set_coll('TOOLS', sect); set_coll('EXT', mode != 'ext')
    if not sect:
        set_coll('DEVICE', True)
        for k in range(12): keyv('Skin', f'cut{k}', t['cut'][k])
        keyv('Skin', 'retract', t['retract'])
        keyv('Fat', 'open', t['fat'] if f >= 146 else 0); keyv('Platysma', 'open', t['plat']); keyv('Strap muscles', 'open', t['strap'])
        keyv('Thyroid isthmus', 'retract', t['isth'])
        for k in range(6): keyv('Trachea', f'slit{k}', t['slit'][k])
        keyv('Trachea', 'open', t['open'])
        # scalpel
        sc = O['No. 15 scalpel']
        if 46 <= f < 117:
            a = math.radians(35); s_, c_ = math.sin(a), math.cos(a)
            z = t['z_tip']; L_ = 95 * (1 - float(sstep(46, 62, f))) + 95 * float(sstep(101, 116, f)); up_ = 14 * float(sstep(97, 105, f))
            y = float(field('skin_t')(0, z)) - 1.0
            sc.matrix_world = mat(((0, c_, s_), (1, 0, 0), (0, s_, -c_)), (0, y + up_ + L_ * s_, z - L_ * c_), 2.)
            hide(sc, False)
        elif 372 <= f < 442:
            a = math.radians(62); s_, c_ = math.sin(a), math.cos(a)
            lift = 60 * (1 - float(sstep(372, 400, f))) + 60 * float(sstep(424, 441, f))
            sc.matrix_world = mat(((-1, 0, 0), (0, c_, s_), (0, s_, -c_)), (t['xb'], -2.2 + lift * s_, .77 - lift * c_), 2.)
            hide(sc, False)
        else: hide(sc, True)
        # lateral retractors
        A = t['A']; zb = K.ZC + 1; away = 0; up = 34 * (1 - t['ret_in'])
        vis = f >= 117
        r = O['Retractor right']; r.matrix_world = mat(((0, 0, -1), (-1, 0, 0), (0, 1, 0)), (-A + .1 + .73 - away, t['ret_y'] + .3 + up, zb + .6)); hide(r, not vis)
        l = O['Retractor left']; l.matrix_world = mat(((0, 0, 1), (1, 0, 0), (0, 1, 0)), (A - .1 - .73 + away, t['ret_y'] + .3 + up, zb - .6)); hide(l, not vis)
        c = O['Retractor cranial']; c.children[0].scale = (1.2, 1.25, 1.5)
        tau = math.radians(5); R = Matrix.Rotation(-tau, 3, 'X') @ Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0))).transposed()
        zbord = -8 + 15.47 * t['isth']
        lip = V((0, .95, zbord - .2)) + V((0, 32, 3)) * (1 - t['cran_in'])
        e = lip - R @ V((.42, .73, -.45))
        c.matrix_world = Matrix.Translation(e * MM) @ R.to_4x4(); hide(c, f < 268)
        return t
    # section
    for n in ('Skin section', 'Fat section', 'Platysma section', 'Strap muscles section', 'Pretracheal tissue section', 'Thyroid isthmus.001'):
        keyv(n, 'wide', t['wide'])
    rig = O['Tracheostomy tube rig']
    show = f < 45 or f >= 486
    ext = mode == 'ext'
    hide(rig, not show)
    rig.matrix_world = tube_matrix(t['u'])
    if ext: rig.matrix_world = Matrix.Translation((0, (S['ext_y'] + .25 - K.Y0) * MM, 0))
    O['Neck flange'].hide_render = ext or not show
    ob = O['Obturator']; ob.matrix_local = Matrix.Translation(V((0, 40, -12)) * MM * float(sstep(.72, 1, t['obt']))) @ about_c(-math.radians(118) * float(sstep(0, .8, t['obt'])))
    hide(ob, (not show) or t['obt'] >= 1)
    ic = O['Inner cannula connector']; ic.matrix_local = Matrix.Translation((0, 55 * MM * t['inner'], 0)); ic.hide_render = (not show) or (453 <= f < 531)
    ci = O['Breathing circuit']; ci.matrix_local = Matrix.Translation((0, 60 * MM * t['circ'], 0)); ci.hide_render = (not show) or (453 <= f < 540)
    keyv('Cuff', 'inflate', t['cuff'])
    tie = O['Neck tie']; tie.hide_render = ext or not (f < 45 or f >= 552); keyv('Neck tie', 'slack', t['slack'])
    ett = O['Oral endotracheal tube']; ett.matrix_world = Matrix.Translation((0, 0, 75 * MM * t['ett'])); hide(ett, not (453 <= f < 531))
    p, s = tracer_path(); Ltot = 18 * 9.
    on = (f < 45 or f >= 552) and not ext
    gain = 1.0 if f < 45 or f >= 560 else ramp(f, 552, 560)
    for k in range(26):
        b = O[f'Tracer bead {k:02d}']
        if k >= 18 or not on: b.hide_render = True; continue
        sv = (k * 9. + 1.5 * f) % Ltot
        if sv > s[-1] - 1: b.hide_render = True; continue
        i = int(np.searchsorted(s, sv)); i = min(max(i, 1), len(p) - 1)
        a_, b_ = p[i - 1], p[i]; w = (sv - s[i - 1]) / max(s[i] - s[i - 1], 1e-9)
        pos = a_ + (b_ - a_) * w; tan = V((0, b_[0] - a_[0], b_[1] - a_[1])).normalized()
        sc = gain * float(sstep(0, 10, sv)) * float(1 - sstep(s[-1] - 16, s[-1] - 2, sv))
        b.hide_render = sc < .03
        b.matrix_world = Matrix.Translation(V((0, pos[0], pos[1])) * MM) @ tan.to_track_quat('Z', 'X').to_matrix().to_4x4() @ Matrix.Scale(max(sc, .01), 4)
    return t

# ------------------------------------------------------------------ anchors
def anchor(f, t):
    P = None
    if 220 <= f < 260:
        a = t['strap'] * K.A_MAX
        P = (min(a + 1.2, 11.0), 7.4 if a < 9.6 else 5.6, -2.0); lab = ('목 앞쪽 근육', 'left', 220, 260)
    elif 321 <= f < 360: P = (-3.6, float(tr_out(3.6)) + .45, -3.0); lab = ('기관 연골', 'right', 321, 360)
    elif 453 <= f < 489: P = (-2.5, -9.5, -17.0); lab = ('기관 내강', 'right', 453, 489)
    elif 609 <= f < 623:
        P = (0, S['ext_y'] + 16, K.Z0); lab = ('코·입 우회', 'left', 609, 623)
    if P is None: return None
    bpy.context.view_layer.update()
    co = world_to_camera_view(S, O['Camera'], V(P) * MM)
    fade = min(1, (f - lab[2] + 1) / (8 if lab[3] - lab[2] > 20 else 6), (lab[3] - f) / (8 if lab[3] - lab[2] > 20 else 6))
    return {'label': lab[0], 'side': lab[1], 'x': round(co.x * 540, 2), 'y': round((1 - co.y) * 960, 2), 'opacity': round(max(0, fade), 3)}

# ------------------------------------------------------------------ contact check
def bvh(ob, dg):
    e = ob.evaluated_get(dg); me = e.to_mesh()
    try:
        vs = [e.matrix_world @ v.co for v in me.vertices]
        me.calc_loop_triangles()
        tris = [tuple(tr.vertices) for tr in me.loop_triangles]
        return BVHTree.FromPolygons(vs, tris), vs, tris
    finally: e.to_mesh_clear()

TISSUE_SURG = ['Skin', 'Fat', 'Platysma', 'Strap muscles', 'Pretracheal bed', 'Thyroid isthmus', 'Trachea', 'Surgical drape']
TISSUE_SECT = ['Skin section', 'Fat section', 'Platysma section', 'Strap muscles section', 'Pretracheal tissue section', 'Thyroid isthmus.001',
               'Trachea section', 'Tracheal ring sections', 'Deep cervical tissue section', 'Oesophagus section',
               'Cricoid cartilage (BodyParts3D FJ2440)', 'Thyroid cartilage (BodyParts3D FJ2808)']

def check(frames):
    worst = {}
    for f in frames:
        t = state(f); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        sect = camera(f)[3] == 'sect'
        if camera(f)[3] == 'ext': continue
        tools = []
        if sect:
            for n in ('Outer cannula', 'Neck flange', 'Flange hub', 'Obturator shaft', 'Obturator cap', 'Inner cannula connector', 'Breathing circuit', 'Oral tube wall', 'Neck tie'):
                if not O[n].hide_render: tools.append(O[n])
        else:
            for n in ('No. 15 scalpel', 'Retractor right', 'Retractor left', 'Retractor cranial'):
                for c in O[n].children_recursive:
                    if c.type == 'MESH' and not c.hide_render: tools.append(c)
        tb_all = [(tool, bvh(tool, dg)) for tool in tools]
        for tis in (TISSUE_SECT if sect else TISSUE_SURG):
            tb, tv, tt = bvh(O[tis], dg)
            for tool, (ob_, ov, ot) in tb_all:
                pairs = ob_.overlap(tb)
                if not pairs: continue
                depth = 0.
                for vi in {v for a, _ in pairs for v in ot[a]}:
                    hit = tb.find_nearest(ov[vi])
                    if hit[0] is None: continue
                    inside = (ov[vi] - hit[0]).dot(hit[1]) < 0
                    if inside: depth = max(depth, hit[3] * 1000)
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
    r.use_persistent_data = False
    S.view_settings.exposure = -.55
    try:
        p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices()
        for d in p.devices: d.use = True
        c.device = 'GPU'
    except Exception as e: print('GPU unavailable', e)

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:]
    opt = lambda k, d: type(d)(argv[argv.index(k) + 1]) if k in argv else d
    if argv[0] == 'check':
        frames = [int(x) for x in opt('--frames', '').split(',')] if '--frames' in argv else list(range(45, 453, 3)) + list(range(453, 630, 2)) + list(range(0, 45, 6))
        w = check(frames)
        json.dump({f'{a} | {b}': v for (a, b), v in w.items()}, open(HERE + '/penetration_draft.json', 'w'), indent=1, ensure_ascii=False)
        for k, v in sorted(w.items(), key=lambda kv: -kv[1][0])[:25]: print('PEN', k, v)
        print('PEN worst', max([v[0] for v in w.values()], default=0))
    else:
        res, spp = opt('--res', 540), opt('--spp', 12); out = opt('--out', HERE + '/.cache/draft')
        os.makedirs(out, exist_ok=True); setup(res, spp)
        NODOF = '--nodof' in argv
        frames = [int(x) for x in opt('--frames', '').split(',')] if '--frames' in argv else range(int(argv[1]), int(argv[2]))
        anchors = {}
        apath = out + '/anchors.json'
        if os.path.exists(apath): anchors = json.load(open(apath))
        for f in frames:
            t = state(f)
            a = anchor(f, t)
            if a: anchors[str(f)] = a
            if NODOF: O['Camera'].data.dof.use_dof = False
            S.render.filepath = f'{out}/{f:04d}.png'
            if os.path.exists(S.render.filepath) and '--skip' in argv: continue
            bpy.ops.render.render(write_still=True)
            import time; print('RENDERED', f, round(time.time() % 10000, 1), flush=True)
        json.dump(anchors, open(apath, 'w'), ensure_ascii=False)
