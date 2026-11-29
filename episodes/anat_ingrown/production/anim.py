"""Frame state, cameras and render loop for the ingrown-toenail scene (900 output frames, 30 fps).
Blender -b ingrown.blend -P anim.py -- render A B [--res 270] [--spp 4] [--dof] [--alt] [--out DIR] [--frames f,f,...] [--skip]"""
import json
import math
import os
import sys
import time
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import geo as K
from geo import sstep

MM = .001
S = bpy.context.scene
O = bpy.data.objects
N_OUT = 900
ALT = False
NODOF = True
# (first frame, end frame, outgoing view, incoming view): both sides are rendered and cross-faded in compose.py
DISSOLVES = [(66, 84, 'ext', 'sect'), (172, 188, 'sect', 'surg'), (792, 810, 'surg', 'sect2'), (876, 894, 'sect2', 'ext')]
LOOP = 876   # from here the incoming view is the opening shot before frame 0: output frame F shows opening time F - 900

def mode_of(f, alt=False):
    if alt:
        for a, b, out, inc in DISSOLVES:
            if a <= f < b: return inc
        return None
    if f < 84: return 'ext'
    if f < 188: return 'sect'
    if f < 810: return 'surg'
    if f < 894: return 'sect2'
    return 'ext'

def ramp(f, a, b, lo=0., hi=1.):
    return lo + (hi - lo) * float(sstep(a, b, f))

def lin(f, a, b, lo=0., hi=1.):
    return lo + (hi - lo) * min(1, max(0, (f - a) / (b - a)))

def L(a, b, u): return np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * u

def path(f, keys, smooth=True):
    """Piecewise interpolation through (frame, value) keys."""
    if f <= keys[0][0]: return np.asarray(keys[0][1], float)
    for (a, pa), (b, pb) in zip(keys[:-1], keys[1:]):
        if a <= f <= b:
            u = (f - a) / (b - a)
            if smooth: u = u * u * (3 - 2 * u)
            return L(pa, pb, u)
    return np.asarray(keys[-1][1], float)

def ysurf(x, z):
    return float(K.base_y(x, z) + K.relief(x, z))

def keyv(name, key, v):
    O[name].data.shape_keys.key_blocks[key].value = v

def hide(ob, h):
    ob.hide_render = h
    for c in ob.children_recursive: c.hide_render = h

def set_coll(name, hidden):
    for ob in bpy.data.collections[name].objects: ob.hide_render = hidden

def nodeval(mat_name, name, v):
    bpy.data.materials[mat_name].node_tree.nodes[name].outputs[0].default_value = v

def unit(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v)

def pose(tip, zdir, hint=(0, 1, 0), xdir=None, spin=0.):
    """4x4 placing a tool whose tip is its origin and whose long axis is +Z. hint is the wanted +Y, or xdir the wanted +X."""
    z = unit(zdir)
    if xdir is not None:
        x = np.asarray(xdir, float); x = unit(x - x.dot(z) * z); y = np.cross(z, x)
    else:
        x = unit(np.cross(hint, z)); y = np.cross(z, x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    return Matrix.Translation(V(tip) * MM) @ m @ Matrix.Rotation(spin, 4, 'Z')

def about_z(angle, cx, cy):
    c = V((cx, cy, 0)) * MM
    return Matrix.Translation(c) @ Matrix.Rotation(angle, 4, 'Z') @ Matrix.Translation(-c)

# ------------------------------------------------------------------ timeline
STRIP_C = (6.8, float(K.bed_y(6.8, 2.)) + K.NAIL_T / 2)     # axis the cut strip is rolled about
SEAM_Y = float(K.bed_y(K.SEAM, 0.)) + K.NAIL_T / 2
A_EL = unit((.25, .42, .87)); A_SP = unit((0, .03, 1)); A_HE = unit((.30, .38, .87)); A_AP = unit((.22, .50, .84))
D_A = unit((-.62, .60, .50)); D_B = unit((.62, .60, .50))
P_A = np.array((-9.5, ysurf(-9.5, -34), -34.)); P_B = np.array((9.5, ysurf(9.5, -34), -34.))

def tl(f):
    t = {}
    # hook: an elevator eases the swollen fold aside
    t['hook_press'] = ramp(f, 10, 18) * (1 - ramp(f, 44, 58)) if f < 84 else 0.
    # section: the buried edge presses in with each step
    pulse = .5 - .5 * math.cos(math.tau * (f - 96) / 30) if 96 <= f < 186 else 0.
    t['pulse'] = pulse
    # S1 anaesthesia 180-292
    t['wheal1'] = ramp(f, 210, 238); t['wheal2'] = ramp(f, 268, 282)
    t['plunger'] = 12 * ramp(f, 208, 236) + 12 * ramp(f, 266, 280)
    # S2 the edge is freed 292-405
    t['cuticle'] = ramp(f, 308, 330) * (1 - .5 * ramp(f, 520, 560))
    t['el_z'] = float(path(f, [(342, 7.0), (385, -5.0)], smooth=False))
    t['lift'] = ramp(f, 342, 350)            # how far the strip is raised behind the elevator tip
    # S3 the plate is split 405-540
    t['sp_z'] = float(path(f, [(405, 34.), (420, 9.2), (440, 2.5), (454, 2.5), (472, -3.5), (486, -3.5), (504, -8.0), (518, -8.0), (538, 40.)]))
    t['sp_open'] = 13 * (1 - ramp(f, 441, 445) + ramp(f, 449, 455) - ramp(f, 473, 477) + ramp(f, 481, 487) - ramp(f, 505, 509) + .5 * ramp(f, 516, 522))
    t['bite'] = max(ramp(f, 441, 445) * (1 - ramp(f, 449, 455)), ramp(f, 473, 477) * (1 - ramp(f, 481, 487)), ramp(f, 505, 509) * (1 - ramp(f, 516, 522)))
    t['cutblood'] = .35 * ramp(f, 446, 470) + .35 * ramp(f, 478, 502) + .30 * ramp(f, 510, 536)
    t['cut_z'] = float(path(f, [(441, 9.5), (445, 1.6), (473, 1.6), (477, -4.4), (505, -4.4), (509, K.Z_ROOT - .5)], smooth=False))   # the split runs a little ahead of the blade
    t['tentcut'] = ramp(f, 488, 502) * (1 - ramp(f, 518, 530))
    # S4 the strip is rolled out 540-660
    t['he_open'] = 16 * (1 - ramp(f, 566, 576))
    rock = path(f, [(578, 0.), (590, -30.), (598, -12.), (612, -46.), (640, -60.)])
    t['rock'] = math.radians(float(rock))
    t['pull'] = float(sstep(608, 644, f)) ** 1.5
    t['press'] = max(t['hook_press'], .7 * ramp(f, 342, 352) * (1 - ramp(f, 390, 402)), ramp(f, 578, 590) * (1 - ramp(f, 622, 640)))
    t['blood'] = ramp(f, 600, 650)
    t['ooze'] = .45 * ramp(f, 352, 400) + .35 * ramp(f, 446, 515) + .2 * ramp(f, 600, 640)
    t['settle'] = ramp(f, 636, 700)
    # S5 phenol 660-780
    t['tent'] = ramp(f, 688, 702) * (1 - ramp(f, 764, 778))
    t['ap_z'] = float(path(f, [(682, 5.), (700, -5.5), (712, -8.), (722, -5.5), (734, -8.), (744, -5.5), (756, -8.), (764, -6.)]))
    t['phenol'] = (ramp(f, 704, 714) + ramp(f, 726, 736) + ramp(f, 748, 758)) / 3
    return t

# ------------------------------------------------------------------ cameras
# (frame, target mm, azimuth, elevation, field height mm). Elevation 90 looks straight down on the nail with the toe tip
# toward the bottom of the frame; elevation 0 looks along the toe from its tip.
HOOK = [(0, (1, 6, 0), 20, 62, 80), (84, (2, 3, K.ZS), 8, 24, 62), (188, (5.5, 4, K.ZS), 4, 13, 40)]
SURG = [(172, (-6, 8, -20), -4, 80, 112), (214, (-17, 8, -22), -8, 76, 100), (268, (17, 8, -22), 8, 76, 100), (300, (4, 8, -10), 6, 73, 84), (405, (4, 8, 0), 12, 67, 44), (470, (4.4, 8, -.5), 17, 60, 33),
        (540, (5, 8, -1), 12, 64, 36), (600, (6, 8, 0), 6, 62, 37), (660, (6, 8, -2), 12, 66, 36), (720, (6.3, 8, -4), 16, 70, 31), (780, (6.5, 8, -4), 9, 68, 33), (810, (6, 7, -2), 6, 58, 39)]
END = [(792, (5.5, 4, K.ZS), 4, 16, 42), (899, (3, 3.5, K.ZS), 12, 30, 64)]
DIST = 320.

def camera(f, mode):
    keys = HOOK if mode in ('ext', 'sect') else SURG if mode == 'surg' else END
    f0 = f; f = min(max(f, keys[0][0]), keys[-1][0])
    for ka, kb in zip(keys[:-1], keys[1:]):
        if ka[0] <= f <= kb[0]: break
    u = (f - ka[0]) / (kb[0] - ka[0]); e = .7 * u + .3 * u * u * (3 - 2 * u)
    if f0 < 0 and keys is HOOK: e = .7 * f0 / (kb[0] - ka[0]); f = f0      # before frame 0 the opening move is continued backwards at its starting speed
    Hh = ka[4] * (kb[4] / ka[4]) ** e
    # hand-held: slow drift and a faint tremor, a few tenths of a percent of the field, continuous through every cut
    w = lambda a, b, c: math.sin(.071 * f + a) + .5 * math.sin(.173 * f + b) + .22 * math.sin(.61 * f + c)
    tg = L(ka[1], kb[1], e) + Hh * .0045 * np.array([w(.3, 1.1, 2.0), w(2.2, .4, 5.1), w(4.0, 3.3, .7)])
    for b0 in (443, 475, 507):
        if f >= b0: tg = tg + Hh * .012 * math.exp(-(f - b0) / 4.) * math.cos((f - b0) * .9) * np.array([.3, 0, 1.])
    return tg, float(L(ka[2], kb[2], e)) + .35 * w(1.7, 2.9, 4.4), float(L(ka[3], kb[3], e)) + .30 * w(5.2, .9, 3.1), Hh

LOOK = dict(aperture=.060, gain=1.15, key_size=.035)

def apply_camera(f, mode):
    tg, az, el, Hh = camera(f, mode)
    az, el = math.radians(az), math.radians(el)
    d = np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)])
    upr = np.array([-math.sin(az) * math.sin(el), math.cos(el), -math.cos(az) * math.sin(el)])
    cam = O['Camera']; pos = V(tg + d * DIST) * MM
    fwd = -V(d); right = fwd.cross(V(upr)).normalized(); upv = right.cross(fwd).normalized()
    cam.matrix_world = Matrix.Translation(pos) @ Matrix((right, upv, -fwd)).transposed().to_4x4()
    cam.data.lens = 36 * DIST / Hh
    cam.data.dof.focus_distance = DIST * MM
    cam.data.dof.aperture_fstop = cam.data.lens / (LOOK['aperture'] * Hh); cam.data.dof.use_dof = not NODOF
    r, u_, back = np.array(right), np.array(upv), d
    def place(name, offs, watts, size=None):
        o = O[name]; p = np.asarray(tg) + offs[0] * r + offs[1] * u_ + offs[2] * back
        dirv = V(np.asarray(tg) - p).normalized()
        o.matrix_world = Matrix.Translation(V(p) * MM) @ dirv.to_track_quat('-Z', 'Y').to_matrix().to_4x4()
        o.data.energy = watts * LOOK['gain']
        if size: o.data.size = size
    k = LOOK['key_size']
    if mode == 'surg': place('Key', (-38, 70, 210), .69, k); place('Rim', (210, -70, 40), .45); place('Fill', (30, -40, 300), .05)
    elif mode == 'ext': place('Key', (-62, 118, 200), .86, k); place('Rim', (220, -40, 20), .5); place('Fill', (40, -60, 300), .05)
    else: place('Key', (84, 147, 161), .88, k); place('Rim', (-230, 60, -60), .55); place('Fill', (-60, -120, 280), .12)

# ------------------------------------------------------------------ state
_BASE = {}
def strip_shape(name, t, f):
    """Lift behind the elevator, the kerf behind the splitter, then the roll and pull in the hemostat."""
    ob = O[name]; me = ob.data
    if name not in _BASE:
        a = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', a); _BASE[name] = a.reshape(-1, 3).astype(float) / MM
    P = _BASE[name].copy(); x, y, z = P[:, 0].copy(), P[:, 1].copy(), P[:, 2]
    if name.endswith('section'):
        ang = math.radians(-2.2) * t['pulse']
    else:
        lifted = sstep(t['el_z'] - 1.5, t['el_z'] + 2.5, z) * t['lift'] * (1 - .45 * ramp(f, 390, 404))
        ang = math.radians(8.) * lifted * (1 - ramp(f, 578, 590))
    dx, dy = x - K.SEAM, y - SEAM_Y
    x = K.SEAM + dx * np.cos(ang) - dy * np.sin(ang); y = SEAM_Y + dx * np.sin(ang) + dy * np.cos(ang)
    if not name.endswith('section'):
        k = sstep(t['cut_z'], t['cut_z'] + 1.6, z) if f >= 441 else 0.
        gap = .30 + .22 * ramp(f, 446, 520)
        x = x + gap * k; y = y - .10 * k
        y = y - .30 * t['bite'] * np.exp(-((z - t['sp_z'] - 3.5) / 3.5) ** 2) * (405 <= f < 538)   # the plate gives under the closing blade
        if f >= 578:
            a = t['rock']; dx, dy = x - STRIP_C[0], y - STRIP_C[1]
            x = STRIP_C[0] + dx * math.cos(a) - dy * math.sin(a); y = STRIP_C[1] + dx * math.sin(a) + dy * math.cos(a)
            y = y + 1.4 * ramp(f, 578, 600) + 16 * t['pull']; z = z + 60 * t['pull']; x = x + 6 * t['pull']
    me.vertices.foreach_set('co', (np.stack([x, y, z], 1) * MM).astype('f').ravel()); me.update()

def state(f, alt=False):
    S.frame_set(int(round(f)))
    mode = mode_of(f, alt)
    if mode == 'ext' and f >= LOOP: f = f - N_OUT      # the pre-roll of the opening shot: its motion runs straight on into frame 0
    t = tl(f)
    apply_camera(f, mode)
    field = mode in ('ext', 'surg')
    set_coll('FIELD', not field); set_coll('SECT', field); set_coll('TOOLS', True)
    O['Distal phalanx (BodyParts3D FJ3182)'].hide_render = True
    if not field:
        O['Nail strip section'].hide_render = mode == 'sect2'
        strip_shape('Nail strip section', t, f)
        nodeval('Transverse section of the toe', 'throb', .72 + .28 * t['pulse'] if mode == 'sect' else .62)
        return t, mode
    after = f >= 810
    for k in ('press', 'cuticle', 'tent', 'tentcut', 'wheal1', 'wheal2', 'settle'): keyv('Toe', k, t[k])
    nodeval('Nail plate', 'cutz', t['cut_z'] if f >= 441 else 99.); nodeval('Nail plate', 'cutblood', t['cutblood']); nodeval('Prepared toe skin', 'ooze', t['ooze']); nodeval('Prepared toe skin', 'blood', t['blood']); nodeval('Prepared toe skin', 'phenol', t['phenol'])
    strip_shape('Nail strip', t, f); O['Nail strip'].hide_render = f >= 650
    # elevator
    el = O['Elevator']
    if f < 70:
        tip = np.array((8.75 + .9 * t['hook_press'], ysurf(8.6, 3.) + 1.5 - .5 * t['hook_press'], 3.2))
        off = 62 * (1 - ramp(f, 0, 11)) + 70 * ramp(f, 52, 66)
        el.matrix_world = pose(tip + A_EL * off, A_EL); hide(el, False)
    elif 294 <= f < 404:
        ysul = lambda z: float(K.bed_y(8.3, z)) + .25
        tip = path(f, [(308, (3.0, ysurf(3.0, -6.2) + .9, float(K.z_prox(3.0)) + .5)), (330, (7.9, ysurf(7.9, -5.2) + .7, float(K.z_prox(7.9)) + .5)),
                       (342, (8.35, ysul(7.0) + .2, 7.0)), (385, (8.35, ysul(-5.0), -5.0))])
        if f < 308: tip = tip + A_EL * 70 * (1 - ramp(f, 294, 308))
        if f >= 385: tip = tip + A_EL * 80 * ramp(f, 385, 402) + np.array((0, 3 * ramp(f, 385, 392), 0))
        el.matrix_world = pose(tip, A_EL); hide(el, False)
    # syringe
    sy = O['Syringe']
    if 180 <= f < 294:
        if f < 250:
            tip = P_A - D_A * 6 * (ramp(f, 196, 206) - ramp(f, 238, 248)) + D_A * 95 * (1 - ramp(f, 181, 196)); d = D_A
        else:
            u = ramp(f, 248, 262); d = unit(L(D_A, D_B, u))
            tip = L(P_A, P_B, u) + np.array((0, 9 * math.sin(math.pi * u), 0)) - d * 6 * (ramp(f, 260, 267) - ramp(f, 281, 286)) + d * 130 * ramp(f, 283, 294)
        sy.matrix_world = pose(tip, d); hide(sy, False)
        O['Plunger'].matrix_local = Matrix.Translation((0, 0, (54 - t['plunger']) * MM))
    # nail splitter
    sp = O['Splitter']
    if 405 <= f < 538:
        z = t['sp_z']; zc = min(z, K.Z_FREE)
        tip = np.array((K.SEAM, float(K.bed_y(K.SEAM, max(zc, -7.))) + .13 + .03 * max(z - K.Z_FREE, 0), z))
        sp.matrix_world = pose(tip, A_SP); hide(sp, False)
        O['Splitter blade pivot'].matrix_local = Matrix.Translation((0, 0, 21.5 * MM)) @ Matrix.Rotation(math.radians(t['sp_open']), 4, 'X')
    # hemostat
    he = O['Hemostat']
    if 544 <= f < 650:
        tip = np.array((STRIP_C[0] + .1, STRIP_C[1] + .25, .8)) + A_HE * 85 * (1 - ramp(f, 544, 566))
        m = pose(tip, A_HE, xdir=(-.12, 1, 0))
        if f >= 578:
            lift = V((6 * t['pull'], 1.4 * ramp(f, 578, 600) + 16 * t['pull'], 60 * t['pull'])) * MM
            m = Matrix.Translation(lift) @ about_z(t['rock'], *STRIP_C) @ m
        he.matrix_world = m; hide(he, False)
        for nm, sgn in (('near', 1), ('far', -1)):
            O['Hemostat ' + nm].matrix_local = Matrix.Translation((0, 0, 22 * MM)) @ Matrix.Rotation(sgn * math.radians(t['he_open'] / 2), 4, 'Y')
    # phenol applicator
    ap = O['Applicator']
    if 662 <= f < 792:
        z = t['ap_z']; x = 6.5
        tip = np.array((x, float(K.bed_y(x, max(z, -7.))) + 2.1, z)) + A_AP * (95 * (1 - ramp(f, 662, 682)) + 110 * ramp(f, 764, 790))
        ap.matrix_world = pose(tip, A_AP, spin=math.radians(4.5 * max(0, f - 700))); hide(ap, False)
    return t, mode

# ------------------------------------------------------------------ callouts
LABELS = [(100, 168, '파고든 발톱 끝', 'left'), (322, 392, '발톱 주름', 'left'), (700, 772, '발톱 뿌리', 'left'), (822, 874, '발톱을 떼어 낸 자리', 'left')]

def anchor(f, t):
    for a, b, text, side in LABELS:
        if a <= f < b: break
    else: return None
    if a == 100: P = (K.NAIL_EDGE - .35, float(K.bed_y(K.NAIL_EDGE - .35, K.ZS)) + .3, K.ZS)
    elif a == 322: P = (10.6, ysurf(10.6, -1.5), -1.5)
    elif a == 700: P = (5.4, ysurf(5.4, -7.6) + .2, -7.6)
    else: P = (6.8, float(K.bed_y(6.8, K.ZS)), K.ZS)
    bpy.context.view_layer.update()
    co = world_to_camera_view(S, O['Camera'], V(P) * MM)
    fade = min(1, (f - a + 1) / 8, (b - f) / 8)
    return {'label': text, 'side': side, 'x': round(co.x * 540, 2), 'y': round((1 - co.y) * 960, 2), 'opacity': round(max(0, fade), 3)}

# ------------------------------------------------------------------ render
def setup(res, spp):
    r = S.render; r.resolution_x = res; r.resolution_y = res * 16 // 9; r.resolution_percentage = 100
    r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'; r.image_settings.compression = 15
    c = S.cycles; c.samples = spp; c.use_adaptive_sampling = False; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces = 8; c.transmission_bounces = 8; c.transparent_max_bounces = 8; c.glossy_bounces = 4; c.diffuse_bounces = 3
    c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 6
    S.view_settings.exposure = EXPOSURE
    try:
        p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices()
        for d in p.devices: d.use = True
        c.device = 'GPU'
    except Exception as e: print('GPU unavailable', e)

EXPOSURE = -.55

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:]
    opt = lambda k, d: type(d)(argv[argv.index(k) + 1]) if k in argv else d
    frames = [int(x) for x in opt('--frames', '').split(',')] if '--frames' in argv else None
    res, spp = opt('--res', 270), opt('--spp', 4); ALT = '--alt' in argv; NODOF = '--dof' not in argv
    out = opt('--out', HERE + ('/.cache/draft_alt' if ALT else '/.cache/draft'))
    os.makedirs(out, exist_ok=True); setup(res, spp)
    if frames is None:
        frames = [F for F in range(N_OUT) if mode_of(F, True)] if ALT else range(int(argv[1]), int(argv[2]), opt('--step', 1))
    anchors = {}; apath = out + '/anchors.json'
    if os.path.exists(apath): anchors = json.load(open(apath))
    for F in frames:
        if os.path.exists(f'{out}/{F:04d}.png') and '--skip' in argv: continue
        t, mode = state(F, ALT)
        a = None if ALT else anchor(F, t)
        if a: anchors[str(F)] = a
        S.render.filepath = f'{out}/{F:04d}.png'
        bpy.ops.render.render(write_still=True)
        print('RENDERED', F, mode, round(time.time() % 100000, 1), flush=True)
    json.dump(anchors, open(apath, 'w'), ensure_ascii=False)
