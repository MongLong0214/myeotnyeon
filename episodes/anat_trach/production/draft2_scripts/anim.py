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
ALT = False   # alternate plates for the dissolve from the incision to the finished window
NK, DK = 36, 1.25
NODOF = True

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
    # tracheal incision along the lower edge of the window
    xt = -1.5 + 3.4 * float(sstep(400, 416, f)); t['xt'] = xt
    xf = xt + 1.6 + .5 + 1.6
    if f < 392: s = [0.] * 6
    else:
        pre = lin(f, 392, 399)
        s = [float(np.clip((xf - (-K.SLIT_W + (k + .5) * (K.SLIT_W / 3))) / (K.SLIT_W / 3) + 1, 0, 1)) * pre for k in range(6)]
    if f >= 417: s = [1.] * 6
    t['slit'] = s
    t['open'] = 1. if (f >= 440 or (ALT and f >= 430)) else 0.
    # section
    insec = f >= 453
    t['wide'] = 1 - ramp(f, 508, 519) if insec else 0.
    t['ret_out'] = ramp(f, 503, 511)
    d = lin(f, 486, 494, 75, 37) if f < 494 else 37 * (1 - blend(lin(f, 494, 518)))
    t['delta'] = d if insec else 0.
    t['obt'] = 44 * ramp(f, 520, 531) if insec else 44.
    t['inner'] = 1 - ramp(f, 532, 540) if insec else 0.
    t['circ'] = 1 - ramp(f, 541, 548) if insec else 0.
    t['cuff'] = ramp(f, 536, 548) if insec else 1.
    t['ett'] = ramp(f, 496, 528)
    t['slack'] = 1 - ramp(f, 584, 600) if insec else 0.
    return t

# ------------------------------------------------------------------ cameras
SHOTS = [(0, 45), (45, 117), (117, 195), (195, 267), (267, 360), (360, 453), (453, 489), (489, 552), (552, 606), (606, 630)]


def camera(f):
    """Return target (mm), unit direction to camera, field height (mm), section flag."""
    L = lambda a, b, u: np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * u
    if f < 18 or f >= 606:
        u = ((f + 630 if f < 18 else f) - 606) / 42
        return L((0, 24, 2), (0, 22, 0), u), (L(50, 42, u), L(-14, -10, u)), L(120, 215, u), 'ext'
    if f < 45:
        u = (f - 18) / 27
        return L((0, 4, -6), (0, 4, -5), u), (L(37, 31, u), L(-8, -7, u)), L(84, 72, u), 'sect'
    for a, b in SHOTS:
        if a <= f < b: break
    u = blend((f - a) / (b - a))
    if a == 45: return L((0, 14, 4), (0, 14, 1), u), L((.22, 1, -.30), (.16, 1, -.34), u), L(150, 92, u), 'surg'
    if a == 117: return L((0, 12, 4), (0, 11, 3), u), L((-.20, 1, -.26), (-.10, 1, -.30), u), L(215, 66, u ** .6), 'surg'
    if a == 195: return L((0, 8, 2), (0, 7, 2), u), L((.04, 1, -.22), (.26, 1, -.26), u), L(56, 44, u), 'surg'
    if a == 267: return L((0, 4, 2), (0, 2, -1), u), L((.22, 1, -.25), (.10, 1, -.32), u), L(46, 35, u), 'surg'
    if a == 360: return L((0, 1, 1), (0, 0, 3), u), L((.14, 1, -.30), (.05, 1, -.18), u), L(40, 27, u), 'surg'
    if a == 453: return L((0, 1, -3), (0, 1, -3), u), (L(35, 27, u), -6), L(66, 60, u), 'sect'
    if a == 489: return L((0, 9, 3), (0, 4, -3), u), (L(24, 31, u), -5), L(84, 70, u), 'sect'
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
    if mode == 'ext':
        ro = math.radians(16); right, upv = right * math.cos(ro) + upv * math.sin(ro), upv * math.cos(ro) - right * math.sin(ro)
    cam.matrix_world = Matrix.Translation(pos) @ Matrix((right, upv, -fwd)).transposed().to_4x4()
    cam.data.lens = 36 * DIST / H
    cam.data.dof.focus_distance = DIST * MM
    cam.data.dof.aperture_fstop = cam.data.lens / (.09 * H); cam.data.dof.use_dof = not NODOF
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
        place('Key', (-110, 150, 300), .9); place('Rim', (200, -60, 60), .35); place('Fill', (20, -30, 300), .22)
    return mode

# ------------------------------------------------------------------ state
def set_coll(name, hidden):
    for ob in bpy.data.collections[name].objects: ob.hide_render = hidden

def mm4(M):
    m = Matrix(np.asarray(M).tolist()); m.translation = m.translation * MM
    return m

def thread(name, delta):
    kb = O[name].data.shape_keys.key_blocks; x = max(0., min(NK, delta / DK))
    for k in range(1, NK + 1): kb[f'd{k:02d}'].value = max(0., 1 - abs(x - k))

def nodeval(mat, name, v):
    bpy.data.materials[mat].node_tree.nodes[name].outputs[0].default_value = v

_PATH = None
def tracer_path():
    global _PATH
    if _PATH is None:
        cy, cz = K.Y0 + 30, K.Z0 - 14
        p = [(cy + 14, cz - s) for s in np.arange(22, 0, -.5)]
        p += [(cy + 14 * math.sin(a), cz + 14 * math.cos(a)) for a in np.linspace(math.pi / 2, 0, 44)]
        p += [(y, K.Z0) for y in np.arange(K.Y0 + 30, K.Y0, -.5)]
        p += [tuple(q) for q in K.centerline(step=.5)]
        p += [(K.YL, z) for z in np.arange(K.Z0 - K.RB - K.TIP - .5, -76, -.5)]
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
        O['Retractor right'].children[0].scale = (1.7, 1.25, 1.0)
        for k in range(12): keyv('Skin', f'cut{k}', t['cut'][k])
        keyv('Skin', 'retract', t['retract'])
        keyv('Fat', 'open', t['fat'] if f >= 146 else 0); keyv('Platysma', 'open', t['plat']); keyv('Strap muscles', 'open', t['strap'])
        keyv('Thyroid isthmus', 'retract', t['isth'])
        for k in range(6): keyv('Trachea', f'slit{k}', t['slit'][k])
        keyv('Trachea', 'open', t['open'])
        nodeval('Prepped skin', 'blood', ramp(f, 64, 104)); nodeval('Prepped skin', 'front', t['z_tip'] + 1.5 if f < 97 else -99.)
        # scalpel and the hand that holds it
        sc = O['No. 15 scalpel']; hd = O['Hand on scalpel']; show = True
        if 46 <= f < 117:
            a = math.radians(35); s_, c_ = math.sin(a), math.cos(a)
            z = t['z_tip']; L_ = 95 * (1 - float(sstep(46, 62, f))) + 95 * float(sstep(101, 116, f)); up_ = 14 * float(sstep(97, 105, f))
            y = float(field('skin_t')(0, z)) - 1.0
            tip = np.array((0, y + up_ + L_ * s_, z - L_ * c_)); h = np.array((0, s_, -c_))
            sc.matrix_world = mat(((0, c_, s_), (1, 0, 0), (0, s_, -c_)), tip, 2.)
        elif 372 <= f < 436:
            a = math.radians(75); s_, c_ = math.sin(a), math.cos(a)
            L_ = 70 * (1 - float(sstep(372, 399, f))) + 70 * float(sstep(421, 435, f)); up_ = 8 * float(sstep(416, 423, f))
            tip = np.array((t['xt'] + L_ * c_, float(tr_out(t['xt'])) - 1.0 + up_ + L_ * s_, K.WIN_LO + .38)); h = np.array((c_, s_, 0))
            sc.matrix_world = mat(((-s_, c_, 0), (0, 0, 1), (c_, s_, 0)), tip, 1.3)
        else: show = False
        hide(sc, not show); hd.hide_render = not (show and f < 200)
        if show: hd.matrix_world = mm4(K.grip(tip + h * 82, h, (-1, 1.2, 0)))
        # lateral retractors
        A = t['A'] * .845; zb = K.ZC + 6; away = 0; up = 34 * (1 - t['ret_in'])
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
    # section and exterior
    ext = mode == 'ext'
    for n in ('Skin section', 'Fat section', 'Platysma section', 'Strap muscles section', 'Pretracheal tissue section'):
        keyv(n, 'wide', t['wide'])
    r = O['Retractor right']; held = 453 <= f < 512
    r.matrix_world = mat(((0, 0, -1), (-1, 0, 0), (0, 1, 0)), (-K.A_MAX * .845 + .1 + .73, 2.78 + .3 + 40 * t['ret_out'], K.ZC + 6 + .6)); hide(r, not held); O['Hand on retractor right'].hide_render = True
    rig = O['Tracheostomy tube rig']
    show = f < 45 or f >= 486
    hide(rig, not show)
    rig.matrix_world = Matrix.Translation((0, t['delta'] * MM, 0))
    if ext: rig.matrix_world = Matrix.Translation((0, (S['ext_y'] + .25 - K.Y0) * MM, 0))
    for n in ('Outer cannula', 'Cuff'):
        thread(n, t['delta']); O[n].hide_render = ext or not show
    thread('Obturator shaft', t['delta'] + t['obt'])
    gone = (not show) or t['obt'] >= 43.9
    ob = O['Obturator']; ob.matrix_local = Matrix.Translation((0, t['obt'] * MM, 0)); hide(ob, gone); O['Obturator shaft'].hide_render = gone
    O['Hand on obturator'].hide_render = True
    O['Neck flange'].hide_render = ext or not show
    for n in ('Pilot line', 'Pilot balloon'): O[n].hide_render = ext or not show
    ic = O['Inner cannula connector']; ic.matrix_local = Matrix.Translation((0, 55 * MM * t['inner'], 0)); ic.hide_render = (not show) or (453 <= f < 531)
    ci = O['Breathing circuit']; ci.matrix_local = Matrix.Translation((0, 60 * MM * t['circ'], 0)); ci.hide_render = (not show) or (453 <= f < 540)
    keyv('Cuff', 'inflate', t['cuff'])
    tie = O['Neck tie']; tie.hide_render = ext or not (f < 45 or f >= 552); keyv('Neck tie', 'slack', t['slack'])
    ett = O['Oral endotracheal tube']; ett.matrix_world = Matrix.Translation((0, 0, 75 * MM * t['ett'])); hide(ett, not (453 <= f < 529))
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
LABELS = [(220, 260, '목 앞쪽 근육', 'left'), (321, 360, '기관 연골', 'right'), (453, 489, '기관 내강', 'right'), (606, 648, '코·입 우회', 'left')]

def anchor(f, t):
    for a, b, text, side in LABELS:
        g = f + 630 if (b > 630 and f < b - 630) else f
        if a <= g < b: break
    else: return None
    if a == 220:
        w = t['strap'] * K.A_MAX; P = (min(w + 1.2, 11.0), 7.4 if w < 9.6 else 5.6, -2.0)
    elif a == 321: P = (-3.6, float(tr_out(3.6)) + .45, -3.0)
    elif a == 453: P = (-2.5, -9.5, -17.0)
    else: P = (0, S['ext_y'] + 14, K.Z0)
    bpy.context.view_layer.update()
    co = world_to_camera_view(S, O['Camera'], V(P) * MM)
    fade = min(1, (g - a + 1) / 8, (b - g) / 8)
    return {'label': text, 'side': side, 'x': round(co.x * 540, 2), 'y': round((1 - co.y) * 960, 2), 'opacity': round(max(0, fade), 3)}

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
            for n in ('Outer cannula', 'Neck flange', 'Flange hub', 'Obturator shaft', 'Obturator cap', 'Hand on obturator', 'Inner cannula connector', 'Breathing circuit', 'Oral tube wall', 'Neck tie', 'Pilot line', 'Pilot balloon'):
                if not O[n].hide_render: tools.append(O[n])
            for c in O['Retractor right'].children_recursive:
                if c.type == 'MESH' and not c.hide_render: tools.append(c)
        else:
            for n in ('No. 15 scalpel', 'Retractor right', 'Retractor left', 'Retractor cranial'):
                for c in O[n].children_recursive:
                    if c.type == 'MESH' and not c.hide_render: tools.append(c)
            if not O['Hand on scalpel'].hide_render: tools.append(O['Hand on scalpel'])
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
        res, spp = opt('--res', 270), opt('--spp', 4); out = opt('--out', HERE + '/.cache/draft2')
        ALT = '--alt' in argv; NODOF = '--dof' not in argv
        os.makedirs(out, exist_ok=True); setup(res, spp)
        frames = [int(x) for x in opt('--frames', '').split(',')] if '--frames' in argv else range(int(argv[1]), int(argv[2]))
        anchors = {}
        apath = out + '/anchors.json'
        if os.path.exists(apath): anchors = json.load(open(apath))
        for f in frames:
            t = state(f)
            a = anchor(f, t)
            if a: anchors[str(f)] = a
            S.render.filepath = f'{out}/{f:04d}.png'
            if os.path.exists(S.render.filepath) and '--skip' in argv: continue
            bpy.ops.render.render(write_still=True)
            import time; print('RENDERED', f, round(time.time() % 10000, 1), flush=True)
        json.dump(anchors, open(apath, 'w'), ensure_ascii=False)
