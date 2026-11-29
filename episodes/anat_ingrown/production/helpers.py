"""Node and mesh helpers copied from ../../anat_trach/production/build.py (materials and mesh helpers sections)."""
import math
import bpy
import bmesh
import numpy as np
MM = .001
COL = {}

# ---------------------------------------------------------------- materials
def nodes(m):
    nt = m.node_tree
    return nt, nt.nodes, nt.links

def coord(nt, kind):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sc = nt.nodes.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'
    nt.links.new(tc.outputs['UV' if kind == 'uv' else 'Object'], sc.inputs[0])
    sc.inputs['Scale'].default_value = 100 if kind == 'uv' else 1000
    return sc.outputs[0]

def stretch(nt, v, s):
    n = nt.nodes.new('ShaderNodeVectorMath'); n.operation = 'MULTIPLY'
    nt.links.new(v, n.inputs[0]); n.inputs[1].default_value = s
    return n.outputs[0]

def noise(nt, v, scale, detail=4, rough=.55):
    n = nt.nodes.new('ShaderNodeTexNoise'); nt.links.new(v, n.inputs['Vector'])
    n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
    n.inputs['Roughness'].default_value = rough
    return n.outputs['Fac']

def voronoi(nt, v, scale, feature='F1', rand=1.0):
    n = nt.nodes.new('ShaderNodeTexVoronoi'); n.feature = feature
    nt.links.new(v, n.inputs['Vector']); n.inputs['Scale'].default_value = scale
    n.inputs['Randomness'].default_value = rand
    return n.outputs['Distance']

def ramp(nt, fac, stops, interp='LINEAR'):
    n = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(fac, n.inputs['Fac'])
    cr = n.color_ramp; cr.interpolation = interp
    cr.elements.remove(cr.elements[1])
    for k, (p, c) in enumerate(stops):
        e = cr.elements[0] if k == 0 else cr.elements.new(p)
        e.position = p; e.color = (*c, 1) if len(c) == 3 else c
    return n.outputs['Color']

def mix(nt, fac, a, b, mode='MIX'):
    n = nt.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode
    for sock, val in ((n.inputs[0], fac), (n.inputs[6], a), (n.inputs[7], b)):
        if hasattr(val, 'is_output'): nt.links.new(val, sock)
        elif isinstance(val, (int, float)): sock.default_value = val
        else: sock.default_value = (*val, 1)
    return n.outputs[2]

def attr(nt, name):
    n = nt.nodes.new('ShaderNodeAttribute'); n.attribute_name = name
    return n.outputs['Fac']

def math_(nt, op, a, b=None):
    n = nt.nodes.new('ShaderNodeMath'); n.operation = op
    for sock, val in ((n.inputs[0], a), (n.inputs[1], b)):
        if val is None: continue
        if hasattr(val, 'is_output'): nt.links.new(val, sock)
        else: sock.default_value = val
    return n.outputs[0]

def material(name, base, rough=.4, sss=0., sss_scale=1.2, coat=0., coat_rough=.07, trans=0., metal=0.,
             spec=.5, bump=None, bump_strength=.3, bump_dist=.2, sheen=0., ior=1.45, emit=None, build=None,
             sss_radius=(1, .35, .2)):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt, N, L = nodes(m)
    p = N['Principled BSDF']
    I = p.inputs
    I['Roughness'].default_value = rough; I['Metallic'].default_value = metal
    I['Subsurface Weight'].default_value = sss; I['Subsurface Scale'].default_value = sss_scale * MM
    I['Subsurface Radius'].default_value = sss_radius
    I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = coat_rough
    I['Transmission Weight'].default_value = trans; I['IOR'].default_value = ior
    I['Specular IOR Level'].default_value = spec; I['Sheen Weight'].default_value = sheen
    col = base; height = None; rtex = None
    if build:
        res = build(nt); col, height = res[0], res[1]; rtex = res[2] if len(res) > 2 else None
        vo = coord(nt, 'obj')
        micro = ramp(nt, noise(nt, vo, 3.2, 5, .7), [(.25, (.80, .80, .80, 1)), (.75, (1.12, 1.12, 1.12, 1))])
        col = mix(nt, 1., col, micro, 'MULTIPLY')
        height = math_(nt, 'ADD', height, math_(nt, 'MULTIPLY', noise(nt, vo, 5.5, 3, .6), .35 if coat >= .5 else .15))
        if rtex is None:
            rtex = math_(nt, 'ADD', rough * .7, math_(nt, 'MULTIPLY', noise(nt, vo, 1.3, 4, .6), rough * .6))
        L.new(rtex, I['Roughness'])
    if hasattr(col, 'is_output'): L.new(col, I['Base Color'])
    else: I['Base Color'].default_value = (*col, 1)
    if emit:
        I['Emission Color'].default_value = (*emit[0], 1); I['Emission Strength'].default_value = emit[1]
    if height is not None:
        b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump_strength
        b.inputs['Distance'].default_value = bump_dist * MM
        L.new(height, b.inputs['Height']); L.new(b.outputs[0], I['Normal'])
        if coat: L.new(b.outputs[0], I['Coat Normal'])
    return m

def value(nt, name, v=0.):
    n = nt.nodes.new('ShaderNodeValue'); n.name = name; n.label = name; n.outputs[0].default_value = v
    return n.outputs[0]

def skin_detail(nt, v, k=1.):
    """Pores, fine creases and vellus-hair streaks as height; freckles and capillary mottling as colour."""
    pores = voronoi(nt, v, 2.2 * k)
    fine = noise(nt, v, 1.1 * k, 6, .7)
    lines = noise(nt, stretch(nt, v, (.35, .35, 2.6)), 1.5 * k, 3)
    hair = ramp(nt, noise(nt, stretch(nt, v, (7, 7, .22)), 1.0 * k, 2, .4), [(.60, (0, 0, 0, 1)), (.68, (1, 1, 1, 1))])
    h = math_(nt, 'ADD', math_(nt, 'ADD', math_(nt, 'MULTIPLY', pores, .9), math_(nt, 'MULTIPLY', hair, .35)),
              math_(nt, 'ADD', math_(nt, 'MULTIPLY', fine, .6), math_(nt, 'MULTIPLY', lines, .6)))
    return h, hair
def b_drape(nt):
    v = coord(nt, 'uv')
    wx = noise(nt, stretch(nt, v, (9, 9, .4)), 1, 2); wz = noise(nt, stretch(nt, v, (.4, .4, 9)), 1, 2)
    weave = math_(nt, 'ADD', wx, wz)
    c = ramp(nt, noise(nt, v, .05, 4), [(.3, (.10, .30, .44)), (.7, (.16, .40, .55))])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(v, sep.inputs[0])
    rx = math_(nt, 'DIVIDE', sep.outputs['X'], 46.); rz = math_(nt, 'DIVIDE', sep.outputs['Y'], 50.)
    near = ramp(nt, math_(nt, 'ADD', math_(nt, 'MULTIPLY', rx, rx), math_(nt, 'MULTIPLY', rz, rz)), [(.5, (1, 1, 1, 1)), (1.5, (0, 0, 0, 1))])
    st = ramp(nt, noise(nt, v, .11, 4, .65), [(.56, (0, 0, 0, 1)), (.66, (1, 1, 1, 1))])
    c = mix(nt, math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', st, near), .85), c, (.30, .02, .03))
    crinkle = math_(nt, 'ADD', math_(nt, 'MULTIPLY', voronoi(nt, v, .12, 'DISTANCE_TO_EDGE'), 3.), noise(nt, v, .25, 4))
    return c, math_(nt, 'ADD', weave, crinkle)

def b_gauze(nt):
    v = coord(nt, 'uv')
    weave = math_(nt, 'ADD', ramp(nt, math_(nt, 'SINE', math_(nt, 'MULTIPLY', nt.nodes.new('ShaderNodeSeparateXYZ').outputs[0], 1.)), [(0, (0, 0, 0, 1)), (1, (1, 1, 1, 1))]), noise(nt, v, 2.2, 3))
    wx = noise(nt, stretch(nt, v, (7, 7, .5)), 1, 2); wz = noise(nt, stretch(nt, v, (.5, .5, 7)), 1, 2)
    soak = ramp(nt, noise(nt, v, .09, 4, .6), [(.40, (0, 0, 0, 1)), (.58, (1, 1, 1, 1))])
    c = mix(nt, math_(nt, 'MULTIPLY', soak, .92), (.86, .85, .80), (.30, .008, .012))
    return c, math_(nt, 'ADD', wx, wz)

def b_tie(nt):
    v = coord(nt, 'uv')
    return (.86, .87, .84), math_(nt, 'ADD', noise(nt, stretch(nt, v, (6, 6, .5)), 1, 2), noise(nt, stretch(nt, v, (.5, .5, 6)), 1, 2))
# ---------------------------------------------------------------- mesh helpers
def axis(lo, hi, flo, fhi, df, dc, must=()):
    vals = list(np.arange(lo, hi + 1e-6, dc)) + list(np.arange(flo, fhi + 1e-6, df)) + list(must) + [hi]
    must = list(must) + [lo, hi]
    vals = np.unique(np.round(vals, 4)); vals = vals[(vals >= lo - 1e-9) & (vals <= hi + 1e-9)]
    keep = [vals[0]]
    for v in vals[1:]:
        if v - keep[-1] > df * .45 or any(abs(v - m) < 1e-6 for m in must): keep.append(v)
    return np.array(keep)

def make(name, P, faces, mat_list, fmat, coll, uv=None, flat=None, attrs=None, parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata((np.asarray(P) * MM).tolist(), [], faces)
    for m in mat_list: me.materials.append(m)
    me.polygons.foreach_set('material_index', list(fmat))
    smooth = [True] * len(faces)
    if flat is not None: smooth = [not f for f in flat]
    me.polygons.foreach_set('use_smooth', smooth)
    if uv is not None:
        layer = me.uv_layers.new(name='UV')
        if callable(uv):
            data = []
            for fi, f in enumerate(faces):
                for vi in f: data.extend(uv(fi, vi))
        else:
            data = [c for f in faces for vi in f for c in uv[vi]]
        layer.data.foreach_set('uv', data)
    for an, arr in (attrs or {}).items():
        a = me.attributes.new(an, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(arr, 'f'))
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.update()
    ob = bpy.data.objects.new(name, me); COL[coll].objects.link(ob)
    if parent: ob.parent = parent
    return ob

def add_key(ob, name, P, value=0.):
    if not ob.data.shape_keys: ob.shape_key_add(name='Basis')
    k = ob.shape_key_add(name=name)
    k.data.foreach_set('co', (np.asarray(P) * MM).ravel()); k.value = value; k.slider_max = 1.5
    return k

def slab(name, xs, zs, top, bot, mat_list, coll, split=None, cut=False, warp=None):
    """Thick sheet between two height fields. Faces: 0 top, 1 outer wall, 2 medial or cut wall, 3 bottom."""
    xs = np.asarray(xs, float); zs = np.asarray(zs, float); nx, nz = len(xs), len(zs)
    X, Z = np.meshgrid(xs, zs, indexing='ij')
    if warp: X, Z = warp(X, Z)
    Yt = top(X, Z); Yb = np.minimum(bot(X, Z), Yt)
    P = []; side = []; lay = []
    idx = np.zeros((2, nx, nz), int)
    for l, Y in ((1, Yt), (0, Yb)):
        for i in range(nx):
            for j in range(nz):
                idx[l, i, j] = len(P); P.append((X[i, j], Y[i, j], Z[i, j])); side.append(np.sign(xs[i])); lay.append(l)
    idxR = idx.copy(); i0 = None
    if split:
        i0 = int(np.argmin(abs(xs)))
        for l, Y in ((1, Yt), (0, Yb)):
            for j in range(nz):
                if split[0] + 1e-6 < zs[j] < split[1] - 1e-6:
                    side[idx[l, i0, j]] = -1
                    idxR[l, i0, j] = len(P); P.append((0, Y[i0, j], zs[j])); side.append(1); lay.append(l)
    faces = []; fm = []; flat = []
    def q(a, b, c, d, m, fl=False): faces.append((a, b, c, d)); fm.append(m); flat.append(fl)
    for i in range(nx - 1):
        I = idx if (i0 is None or i < i0) else idxR
        for j in range(nz - 1):
            q(I[1, i, j], I[1, i, j + 1], I[1, i + 1, j + 1], I[1, i + 1, j], 0)
            q(I[0, i, j], I[0, i + 1, j], I[0, i + 1, j + 1], I[0, i, j + 1], 3)
    for j in range(nz - 1):
        q(idx[1, 0, j], idx[0, 0, j], idx[0, 0, j + 1], idx[1, 0, j + 1], 1, True)
        e = nx - 1
        q(idxR[1, e, j], idxR[1, e, j + 1], idxR[0, e, j + 1], idxR[0, e, j], 2 if cut else 1, True)
    for i in range(nx - 1):
        I = idx if (i0 is None or i < i0) else idxR
        q(I[1, i, 0], I[1, i + 1, 0], I[0, i + 1, 0], I[0, i, 0], 1, True)
        e = nz - 1
        q(I[1, i, e], I[0, i, e], I[0, i + 1, e], I[1, i + 1, e], 1, True)
    if split:
        for j in range(nz - 1):
            if zs[j] >= split[0] - 1e-6 and zs[j + 1] <= split[1] + 1e-6:
                q(idx[1, i0, j], idx[1, i0, j + 1], idx[0, i0, j + 1], idx[0, i0, j], 2, True)
                q(idxR[1, i0, j], idxR[0, i0, j], idxR[0, i0, j + 1], idxR[1, i0, j + 1], 2, True)
    P = np.array(P, float); side = np.array(side); lay = np.array(lay, float)
    def uv(fi, vi):
        x, y, z = P[vi]
        return ((y + 300) / 100, z / 100) if fm[fi] in (1, 2) else (x / 100, z / 100)
    ob = make(name, P, faces, mat_list, fm, coll, uv=uv, flat=flat, attrs={'lay': lay})
    return ob, P, side, lay

def lathe(name, profile, origin, mat, coll, n=48, parent=None, ax='y'):
    """Surface of revolution. profile is [(h, r)] along the axis from origin."""
    P = []; faces = []
    for h, r in profile:
        for k in range(n):
            a = math.tau * k / n
            if ax == 'y': P.append((origin[0] + r * math.cos(a), origin[1] + h, origin[2] + r * math.sin(a)))
            else: P.append((origin[0] + r * math.cos(a), origin[1] + r * math.sin(a), origin[2] + h))
    for i in range(len(profile) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            faces.append((a, b, b + n, a + n))
    return make(name, P, faces, [mat], [0] * len(faces), coll, parent=parent)

def frames(pts):
    pts = np.asarray(pts, float)
    t = np.gradient(pts, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    b = np.tile(np.array([1., 0, 0]), (len(pts), 1))
    n = np.cross(b, t); n /= np.linalg.norm(n, axis=1)[:, None]
    return t, b, n

def sweep(name, pts, radius, mat, coll, n=28, inner=None, parent=None, caps=True):
    """Tube along a curve in the midline plane. radius is a scalar, an array per point or f(i, beta)."""
    pts = np.asarray(pts, float); t, b, nn = frames(pts); m = len(pts)
    def ring(rad):
        out = []
        for i in range(m):
            for k in range(n):
                be = math.tau * k / n
                r = rad(i, be) if callable(rad) else (rad[i] if np.ndim(rad) else rad)
                out.append(pts[i] + r * (math.cos(be) * b[i] + math.sin(be) * nn[i]))
        return out
    P = ring(radius); faces = []
    for i in range(m - 1):
        for k in range(n):
            a, c = i * n + k, i * n + (k + 1) % n
            faces.append((a, c, c + n, a + n))
    if inner is not None:
        off = len(P); P += ring(inner)
        for i in range(m - 1):
            for k in range(n):
                a, c = off + i * n + k, off + i * n + (k + 1) % n
                faces.append((a, a + n, c + n, c))
        for i in (0, m - 1):
            for k in range(n):
                a, c = i * n + k, i * n + (k + 1) % n
                faces.append((a, c, off + c, off + a))
    elif caps:
        for i in (0, m - 1):
            P.append(pts[i]); cidx = len(P) - 1
            for k in range(n):
                faces.append((i * n + k, i * n + (k + 1) % n, cidx))
    return make(name, P, faces, [mat], [0] * len(faces), coll, parent=parent), np.array(P)

def yz(pts2, x=0.):
    pts2 = np.asarray(pts2, float)
    return np.stack([np.full(len(pts2), x), pts2[:, 0], pts2[:, 1]], 1)

