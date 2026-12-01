"""The hand and forearm, lying palm up on a surgical drape, as a warehouse part: skin, five nails and the drape under it, in the approved masters' skin and drape materials. Needs bpy.
Geometry and its numbers are hand_geo.py (no Blender needed there); the source mesh is CC0, see hand_source.py. Millimetres in, a scene in metres out.

    build_scene(scene, library=None, hdri=None, levels=3)  -> dict(hand, nails, drape, landmarks, M, collections): collections, the masters' materials, the hand, the drape, the theatre rig
    add_hand(coll, M, levels=3)                            -> dict(ob, nails, landmarks, geo): the hand alone into collection `coll` (a bpy collection) with materials M
    skin_material()                                        -> the fishhook master's prepared skin (shading.b_toe) with the hand's own layers added
    place_camera(view, aim=None)                           camera and lights for 'whole', 'three_quarter' or 'palm_base'
    cut_incision(hand, opening=1.6, depth=3.)              presses the skin along the palm-base incision line into a groove and draws its edges apart (hand is add_hand's dict; a plain first cut. The
                                                           vertex group 'incision' and the point attribute 'incision' mark the line, the clean region round it is hand_geo.zone_mask)
"""
import math
import os
from pathlib import Path
import bpy
import numpy as np
from . import hand_geo as G
from . import shading as S

MM = .001
SRC = Path(os.environ.get('ANAT_SHARED_WORK', '/Users/isaac/projects/verdict-kr/work'))
LIBRARY = SRC / 'anat_kit/library/v0.2.0/body_inside_library.blend'
HDRI = SRC / 'anat_kit/assets/studio_small_09_2k.exr'
PROVENANCE = 'cc0:human_base_meshes_bundle_v1.4.1:3c121505651140ceb4d69fd1d8923f7788ffadd81672f5be14845a5f2c75c137'    # provenance_gate: sha256 of the bundle .blend


# ------------------------------------------------------------------------------------------ materials
DETAIL = {}          # 'rgb' and 'height': bpy images of the photograph-derived skin detail (anat_kit/composer/hand_photos.py derive), set by load_detail


def load_detail(folder=None):
    """Load hand_detail.png / hand_height.png (hand_photos.py --derive) from `folder` (env ANAT_HAND_DETAIL, else the work folder .astra-work/composer/hand/sk). Without them the skin is the master's alone."""
    folder = Path(folder or os.environ.get('ANAT_HAND_DETAIL') or Path(__file__).resolve().parents[3] / '.astra-work/composer/hand/sk')
    DETAIL.clear()
    for k, f in (('rgb', 'hand_detail.png'), ('height', 'hand_height.png')):
        if (folder / f).exists():
            im = bpy.data.images.load(str(folder / f)); im.colorspace_settings.name = 'Non-Color'; DETAIL[k] = im
    return bool(DETAIL)
def b_hand(nt):
    """The fishhook master's prepared skin (shading.b_toe, unchanged), then what a hand has that a fingertip window does not: bluish veins under the volar wrist, darker grooves in the creases,
    and the creases' own bump."""
    tone, height, rough = S.b_toe(nt)
    v = S.coord(nt, 'obj')
    crease = S.attr(nt, 'crease'); vein = S.attr(nt, 'vein'); pal = S.attr(nt, 'palmar')
    tone = S.mix(nt, S.math_(nt, 'MULTIPLY', vein, .38), tone, (.20, .27, .34))
    tone = S.mix(nt, .16, tone, (.66, .44, .36))
    tone = S.mix(nt, S.math_(nt, 'MULTIPLY', pal, .30), tone, (.80, .40, .35))
    tone = S.mix(nt, S.math_(nt, 'MULTIPLY', S.attr(nt, 'flush'), .30), tone, (.82, .34, .28))
    tone = S.mix(nt, S.math_(nt, 'MULTIPLY', S.math_(nt, 'MULTIPLY', crease, pal), .22), tone, (.66, .26, .22))
    tone = S.mix(nt, S.math_(nt, 'MULTIPLY', crease, .12), tone, (.36, .16, .11))
    # palmar skin has its own fine network of lines (cells about 2 mm across) and tiny ridges; the dorsal side keeps the master's skin as it was
    net = S.ramp(nt, S.voronoi(nt, v, .5, 'DISTANCE_TO_EDGE'), [(.0, (1, 1, 1, 1)), (.07, (0, 0, 0, 1))])
    ridge = S.ramp(nt, S.noise(nt, S.stretch(nt, v, (1., 1., 1.)), 2.4, 2, .5), [(.4, (0, 0, 0, 1)), (.6, (1, 1, 1, 1))])
    blot = S.ramp(nt, S.noise(nt, v, .08, 4, .6), [(.35, (0, 0, 0, 1)), (.75, (1, 1, 1, 1))])
    tone = S.mix(nt, S.math_(nt, 'MULTIPLY', blot, .22), tone, (.78, .38, .32))
    tone = S.mix(nt, S.math_(nt, 'MULTIPLY', net, S.math_(nt, 'MULTIPLY', pal, .16)), tone, (.45, .22, .18))
    height = S.math_(nt, 'SUBTRACT', height, S.math_(nt, 'MULTIPLY', net, S.math_(nt, 'MULTIPLY', pal, .55)))
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.inputs['Scale'].default_value = 1.9; wv.inputs['Distortion'].default_value = 7.; wv.inputs['Detail'].default_value = 2.
    nt.links.new(v, wv.inputs['Vector']); rg = S.ramp(nt, wv.outputs['Fac'], [(.35, (0, 0, 0, 1)), (.65, (1, 1, 1, 1))])
    height = S.math_(nt, 'SUBTRACT', height, S.math_(nt, 'MULTIPLY', rg, S.math_(nt, 'ADD', S.math_(nt, 'MULTIPLY', S.attr(nt, 'tip'), .7), S.math_(nt, 'MULTIPLY', pal, .15))))
    height = S.math_(nt, 'SUBTRACT', height, S.math_(nt, 'MULTIPLY', crease, 1.1))
    if DETAIL:       # the real palm's mottling, lines, creases and pads (CC0 photograph, warped onto the hand), on the palmar side only
        uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV'
        t1 = nt.nodes.new('ShaderNodeTexImage'); t1.image = DETAIL['rgb']; t1.interpolation = 'Linear'; t1.extension = 'EXTEND'; nt.links.new(uvn.outputs[0], t1.inputs[0])
        sc = nt.nodes.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.inputs['Scale'].default_value = 2.; nt.links.new(t1.outputs['Color'], sc.inputs[0])
        tone = S.mix(nt, S.math_(nt, 'MULTIPLY', pal, .9), tone, sc.outputs[0], 'MULTIPLY')
        t2 = nt.nodes.new('ShaderNodeTexImage'); t2.image = DETAIL['height']; t2.extension = 'EXTEND'; nt.links.new(uvn.outputs[0], t2.inputs[0])
        sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(t2.outputs['Color'], sep.inputs[0])
        hd = S.math_(nt, 'SUBTRACT', sep.outputs[0], .5)
        height = S.math_(nt, 'ADD', height, S.math_(nt, 'MULTIPLY', hd, S.math_(nt, 'MULTIPLY', pal, 14.)))
        rough = S.math_(nt, 'SUBTRACT', rough, S.math_(nt, 'MULTIPLY', hd, S.math_(nt, 'MULTIPLY', pal, .8)))
    return tone, height, rough


def skin_material():
    m = S.material('Hand skin', None, rough=.5, sss=.8, sss_scale=1.3, coat=.2, coat_rough=.2, sheen=.25, build=b_hand, bump_strength=.6, bump_dist=.22)
    nt = m.node_tree; p = nt.nodes['Principled BSDF']
    nt.links.new(S.math_(nt, 'ADD', .18, S.math_(nt, 'MULTIPLY', nt.nodes['wet'].outputs[0], .8)), p.inputs['Coat Weight'])
    p.inputs['Coat Roughness'].default_value = .09
    return m


def nail_material():
    """The nail plate: pink where the bed shows through, pale at the lunula and the free edge (the attributes 'lun' and 'free' that hand_geo.make_nail writes), the master's own noise and ridges."""
    def b(nt):
        v = S.coord(nt, 'obj')
        c = S.ramp(nt, S.noise(nt, v, .2, 3), [(.3, (.55, .22, .18)), (.7, (.68, .33, .27))])
        c = S.mix(nt, S.math_(nt, 'MULTIPLY', S.ramp(nt, S.noise(nt, S.stretch(nt, v, (5, 5, .25)), .6, 3), [(.45, (0, 0, 0, 1)), (.7, (1, 1, 1, 1))]), .16), c, (.74, .46, .38))
        c = S.mix(nt, S.math_(nt, 'MULTIPLY', S.attr(nt, 'lun'), .6), c, (.80, .62, .55))
        c = S.mix(nt, S.math_(nt, 'MULTIPLY', S.attr(nt, 'free'), .7), c, (.74, .66, .56))
        ridges = S.math_(nt, 'ADD', S.math_(nt, 'MULTIPLY', S.noise(nt, S.stretch(nt, v, (9, 9, .10)), 1, 3), 1.2), S.math_(nt, 'MULTIPLY', S.noise(nt, v, .8, 3), .3))
        return c, ridges, S.math_(nt, 'ADD', .34, S.math_(nt, 'MULTIPLY', S.noise(nt, v, 2.5, 4, .7), .12))
    return S.material('Nail plate (hand)', None, rough=.34, sss=.25, sss_scale=.9, sss_radius=(1, .5, .35), coat=.08, coat_rough=.2, spec=.3, build=b, bump_strength=.4, bump_dist=.15)


# ------------------------------------------------------------------------------------------ meshes
def _mesh(name, P, F, mats, coll, attrs=None, uv=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata((np.asarray(P) * MM).tolist(), [], np.asarray(F).tolist())
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons))
    for an, arr in (attrs or {}).items():
        a = me.attributes.new(an, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(arr, 'f'))
    if uv is not None:
        layer = me.uv_layers.new(name='UV'); layer.data.foreach_set('uv', np.asarray(uv)[np.asarray(F).ravel()].ravel().astype('f'))
    me.update()
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
    ob['src'] = PROVENANCE
    return ob


def add_hand(coll, M, levels=3, geo=None):
    g = geo or G.build(levels)
    tx = G.TEX; uv = np.stack([(g['uvmm'][:, 0] - tx['x'][0]) / (tx['x'][1] - tx['x'][0]), 1 - (g['uvmm'][:, 1] - tx['z'][0]) / (tx['z'][1] - tx['z'][0])], 1)
    mat = M.get('hand') or skin_material(); M['hand'] = mat
    if 'hand_nail' not in M: M['hand_nail'] = nail_material()
    ob = _mesh('Hand', g['V'], g['F'], [mat], coll, attrs=g['attr'], uv=uv)
    vg = ob.vertex_groups.new(name='incision')
    w = g['attr']['incision']; idx = np.where(w > .02)[0]
    for i in idx: vg.add([int(i)], float(w[i]), 'REPLACE')
    nails = []
    for k, nl in enumerate(g['nails']):
        n_ob = _mesh('Nail ' + G.FINGERS[k], nl['V'], nl['F'], [M['hand_nail']], coll, attrs=nl['attr'])
        nails.append(n_ob)
    return dict(ob=ob, nails=nails, landmarks=g['landmarks'], geo=g)


def cut_incision(hand, opening=1.6, depth=3.):
    V = G.incise(hand['geo']['V'], hand['geo'], opening, depth)
    me = hand['ob'].data; me.vertices.foreach_set('co', (V * MM).astype('f').ravel()); me.update()
    return V


def _blur(A, sigma):
    r = int(3 * sigma) + 1; k = np.exp(-.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    A = np.pad(A, r, mode='edge')
    A = np.apply_along_axis(lambda v: np.convolve(v, k, 'valid'), 0, A)
    return np.apply_along_axis(lambda v: np.convolve(v, k, 'valid'), 1, A)


def add_drape(coll, M, g):
    """The drape: a sheet that lies on the lowest points of the back of the hand and forearm and hangs between them (the dorsal heights, blurred together with the table level), wrinkled
    further out, with the masters' drape material."""
    V = g['V']; N = g['N']
    floor = float(V[:, 1].min()) - .3
    cell = 3.; gx = np.arange(-130, 150, cell); gz = np.arange(-230, 330, cell)
    H = np.full((len(gx), len(gz)), 1e9)
    m = N[:, 1] < .2
    ix = np.round((V[m, 0] - gx[0]) / cell).astype(int); iz = np.round((V[m, 2] - gz[0]) / cell).astype(int)
    ok = (ix >= 0) & (ix < len(gx)) & (iz >= 0) & (iz < len(gz))
    np.minimum.at(H, (ix[ok], iz[ok]), V[m, 1][ok])
    occ = H < 1e8
    touch = occ & (H - floor < 11.)
    T0 = _blur(np.where(touch, H - .35, floor), 1.9)
    T0 = np.minimum(np.maximum(T0, floor), np.where(occ, H - .3, 1e9))
    xs = np.concatenate([np.arange(-420, -130, 8.), np.arange(-130, 150, 2.), np.arange(150, 421, 8.)])
    zs = np.concatenate([np.arange(-700, -230, 8.), np.arange(-230, 330, 2.), np.arange(330, 561, 8.)])
    X, Z = np.meshgrid(xs, zs, indexing='ij')
    fx = np.clip((X - gx[0]) / cell, 0, len(gx) - 1.001); fz = np.clip((Z - gz[0]) / cell, 0, len(gz) - 1.001)
    i0 = fx.astype(int); j0 = fz.astype(int); tx = fx - i0; tz = fz - j0
    T = T0[i0, j0] * (1 - tx) * (1 - tz) + T0[i0 + 1, j0] * tx * (1 - tz) + T0[i0, j0 + 1] * (1 - tx) * tz + T0[i0 + 1, j0 + 1] * tx * tz
    outside = (X < gx[0]) | (X > gx[-1]) | (Z < gz[0]) | (Z > gz[-1]); T = np.where(outside, floor, T)
    far = np.clip((np.hypot(np.clip(np.abs(X - 10) - 80, 0, None), np.clip(np.abs(Z + 50) - 220, 0, None)) - 5) / 45., 0, 1)
    wr = (1.1 * np.sin(X / 9. + 1.1 * np.sin(Z / 23.)) + .6 * np.sin(Z / 7. + X / 26.) + .3 * np.sin((X + Z) / 3.4)) * far
    Y = T + wr
    P = np.stack([X, Y, Z], -1).reshape(-1, 3); nx, nz = X.shape
    idx = np.arange(nx * nz).reshape(nx, nz)
    F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    ob = _mesh('Surgical drape', P, F, [M['drape']], coll, uv=np.stack([P[:, 0] / 100., P[:, 2] / 100.], 1))
    ob.modifiers.new('s', 'SUBSURF').levels = 1; ob.modifiers['s'].render_levels = 1
    ob['src'] = 'own'
    return ob


# ------------------------------------------------------------------------------------------ the scene
def build_scene(scene, library=None, hdri=None, levels=3):
    """Collections, the masters' materials (shading.build_materials), the hand with its nails, the drape and the theatre light rig (rig.build)."""
    from . import rig
    COL = {}
    for n in ('HAND', 'COMMON', 'RIG'):
        COL[n] = bpy.data.collections.new(n); scene.collection.children.link(COL[n])
    S.configure(.001)
    load_detail()
    M = S.build_materials(library or LIBRARY)
    h = add_hand(COL['HAND'], M, levels)
    d = add_drape(COL['COMMON'], M, h['geo'])
    rig.build(scene, COL, hdri or HDRI)
    return dict(hand=h['ob'], nails=h['nails'], drape=d, landmarks=h['landmarks'], M=M, collections=COL, geo=h['geo'])


def _basis(az, el, roll=0.):
    """Camera axes (right, up, back) for a camera that looks at the palm from elevation `el` degrees above the drape and azimuth `az` degrees around +Y (0 = from the wrist side, the picture's up
    toward the fingers; positive turns toward the thumb)."""
    a, e = math.radians(az), math.radians(el)
    back = np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
    up0 = np.array([0., 1., 0.])                      # the picture's up is the world's up, which for the top view is the direction toward the fingertips
    up = up0 - back * (up0 @ back); up /= np.linalg.norm(up)
    right = np.cross(up, back)
    return right, up, back


VIEWS = dict(
    whole=dict(az=0., el=82., aim=(8., 0., -40.), dist=620., height=322., mode='surg', rake=(-90., 90., 60., .6), gain=.9),
    three_quarter=dict(az=150., el=34., aim=(30., 14., -100.), dist=520., height=280., mode='ext', rake=(-110., 60., -20., .55)),
    tops=dict(az=0., el=80., aim=(55., 25., -150.), dist=400., height=110., mode='surg'),
    tips=dict(az=172., el=24., aim=(15., 10., -185.), dist=300., height=70., mode='surg'),
    palm_base=dict(az=0., el=62., aim=(8., 20., -22.), dist=400., height=175., mode='surg', rake=(-75., 45., 50., .8)),
)


def place_camera(view, aim=None):
    """Camera and the master's three lights; for the close views the key is brought down toward the skin's plane on the ulnar side (as palm_operate.after_place does for the open wound), so the
    skin's own relief throws small shadows."""
    from . import rig
    from mathutils import Matrix, Vector as V
    v = VIEWS[view]
    aim = np.array(aim if aim is not None else v['aim'], float)
    r, u, b = _basis(v['az'], v['el'])
    rig.place(v['mode'], aim, r, u, b, v['dist'], v['height'])
    if v.get('rake'):
        O = bpy.data.objects; rk = v['rake']
        pos = V(aim * MM) + V(r) * (rk[0] * MM) + V((0, rk[1] * MM, 0)) + V(b) * (rk[2] * MM)
        key = O['Key']; key.matrix_world = Matrix.Translation(pos) @ (V(aim * MM) - pos).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
        key.data.energy = rk[3] * ((pos - V(aim * MM)).length / .24) ** 2 * v.get('gain', 1.)
