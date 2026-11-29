"""Meshes of the great-toe nail unit and its operative field, from the approved ingrown-toenail master (episodes/anat_ingrown/production helpers.py and build.py,
code unchanged): the toe with its shape keys and attribute layers, the nail plate and the strip that is cut off it, the transverse section with the BodyParts3D
phalanx, the drape. Millimetres in, a scene in metres out. Needs bpy.

    setup(materials, collections, scene, bp3d_phalanx)   once, before any builder: materials from shading.build_materials, {name: collection}, the scene, FJ3182.obj
"""
import math
import bpy
import bmesh
import numpy as np
from . import geo as K
from .geo import sstep

MM = .001
COL = {}
M = {}
S = None
BP3D = None


def setup(materials, collections, scene, bp3d_phalanx):
    global S, BP3D
    M.update(materials); COL.update(collections); S = scene; BP3D = bp3d_phalanx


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


# ---------------------------------------------------------------- toe
def thetas(k=560):
    th = np.linspace(0, math.tau, 20001)[:-1]
    c, s = np.cos(th), np.sin(th)
    x = K.A0 * np.sign(c) * np.abs(c) ** (2 / K.N_EXP); y = np.where(s > 0, K.BD, K.BPL) * np.sign(s) * np.abs(s) ** (2 / K.N_EXP)
    ds = np.hypot(np.diff(x, append=x[:1]), np.diff(y, append=y[:1]))
    w = 1 + 2.5 * ((y > 0) & (np.abs(x) > 6) & (np.abs(x) < 12.4)) + .6 * ((y > 0) & (np.abs(x) <= 6))
    cum = np.concatenate([[0], np.cumsum(ds * w)])
    return np.interp(np.arange(k) * cum[-1] / k, cum[:-1], th)

TH = thetas()

def zrows(zmax):
    z = np.concatenate([np.arange(-52, -30, 1.), np.arange(-30, -18, .25), np.arange(-18, -14, .5), np.arange(-14, 10, .14),
                        10 + (K.Z_TIP - .012 - 10) * np.sin(np.linspace(0, math.pi / 2, 24)[1:])])
    if zmax is not None: z = np.append(z[z < zmax - .03], zmax)
    return z

def toe(name, coll, zmax=None, keys=True):
    z = zrows(zmax); k, nz = len(TH), len(z)
    c, s = np.cos(TH), np.sin(TH)
    cx = (np.sign(c) * np.abs(c) ** (2 / K.N_EXP))[:, None]; sy = (np.sign(s) * np.abs(s) ** (2 / K.N_EXP))[:, None]
    Z = np.broadcast_to(z[None, :], (k, nz)).copy()
    X = K.half_width(z)[None, :] * cx
    Y0 = np.where(sy > 0, K.dorsal_b(z)[None, :] * sy, K.plantar_b(z)[None, :] * sy)
    wd = np.broadcast_to(sstep(0., .5, sy), (k, nz))
    Y = Y0 + K.relief(X, Z) * wd
    P = np.stack([X, Y, Z], -1).reshape(-1, 3)
    idx = np.arange(k * nz).reshape(k, nz)
    faces = []
    a = idx[:, :-1]; b = np.roll(idx, -1, 0)[:, :-1]; cc = np.roll(idx, -1, 0)[:, 1:]; d = idx[:, 1:]
    faces = np.stack([a, d, cc, b], -1).reshape(-1, 4).tolist()
    if zmax is None:
        P = np.vstack([P, [[0, 0, K.Z_TIP]]]); tip = len(P) - 1
        faces += [(int(idx[i, -1]), tip, int(idx[(i + 1) % k, -1])) for i in range(k)]
    XR = X; X = X / K.narrow(Z)
    win = K.window(X, Z) * wd
    strip = sstep(K.SEAM - .1, K.SEAM + .1, X)
    at = dict(bed=win, side=win * strip,
              matrix=strip * (1 - sstep(K.z_prox(X) + 2.5, K.z_prox(X) + 4.5, Z)) * sstep(K.z_prox(X) - 1.5, K.z_prox(X) - .3, Z) * wd * (1 - sstep(9.3, 10.2, np.abs(X))),
              inflam=np.clip(np.exp(-((X - 10.0) / 3.0) ** 2) * K.fold_span(Z) + .45 * np.exp(-((X - 9.5) / 5) ** 2 - ((Z - 2) / 9) ** 2), 0, 1) * wd * (1 - win),
              gran=K.granulation(X, Z) * wd * (1 - win), cuticle=np.exp(-((Z - K.z_prox(X) + .35) / .45) ** 2) * (1 - sstep(8, 8.6, np.abs(X))) * wd,
              plantar=np.broadcast_to(1 - sstep(-.3, .3, sy), (k, nz)),
              crease=np.clip(sum(np.exp(-((Z - zk + .7 * np.sin(XR / 2.6 + zk)) / .42) ** 2) for zk in (-20.6, -23.0, -25.4, -27.6))
                             + np.exp(-((np.abs(X) - 8.75) / .55) ** 2) * K.fold_span(Z) + .8 * np.exp(-((Z - K.z_prox(X) + .25) / .4) ** 2) * (np.abs(X) < 8.6), 0, 1) * wd,
              crust=np.exp(-((X - 8.75) / .5) ** 2) * sstep(-5, -1, Z) * (1 - sstep(4.5, 7.5, Z)) * wd,
              oozem=np.clip(np.exp(-((X - 8.9) / 1.2) ** 2) * sstep(-8, -5, Z) * (1 - sstep(8, 10.5, Z))
                            + .45 * sstep(8.6, 9.6, X) * (1 - sstep(10.2, 11.6, X)) * np.exp(-((Z - 4.5) / 3.2) ** 2) + .6 * np.exp(-((X - 6.5) / 2.5) ** 2 - ((Z - 9.2) / 1.5) ** 2), 0, 1))
    at = {n: (np.append(v.ravel(), 0) if zmax is None else v.ravel()) for n, v in at.items()}
    ob = make(name, P, faces, [M['toe']], [0] * len(faces), coll, attrs=at)
    if keys:
        def key(nm, dX=0, dY=0, dZ=0):
            Q = np.stack([XR + dX, Y + dY, Z + dZ], -1).reshape(-1, 3)
            if zmax is None: Q = np.vstack([Q, [[0, 0, K.Z_TIP]]])
            add_key(ob, nm, Q)
        fold = np.exp(-((X - 9.9) / 1.7) ** 2) * K.fold_span(Z) * wd * sstep(8.2, 8.8, X)
        key('press', dX=1.25 * fold, dY=-.5 * fold)
        cz = np.exp(-((Z - K.z_prox(X)) / 1.3) ** 2) * sstep(1.5, 3.5, X) * (1 - sstep(8.6, 9.6, X)) * wd * (1 - win)
        key('cuticle', dZ=-1.0 * cz, dY=.25 * cz)
        tent = np.exp(-((X - 6.3) / 2.2) ** 2 - ((Z + 8.6) / 2.4) ** 2) * wd
        key('tent', dY=1.7 * tent * (1 - win * .8))
        key('tentcut', dY=1.3 * np.exp(-((X - K.SEAM) / 1.6) ** 2 - ((Z + 8.4) / 2.2) ** 2) * wd * (1 - win * .8))
        for nm, x0 in (('wheal1', -9.5), ('wheal2', 9.5)):
            key(nm, dY=1.1 * np.exp(-(((X - x0) / 4.2) ** 2 + ((Z + 34) / 5) ** 2)) * wd)
        key('settle', dX=-.45 * fold, dY=-.35 * fold)
    return ob, (X[:, -1], Y[:, -1])

def nail_attrs(P):
    z = P[:, 2]; x = P[:, 0] / K.narrow(z)
    return dict(free=sstep(K.z_dist(x) + .1, K.z_dist(x) + .8, z), dirt=np.exp(-((z - K.z_dist(x) - .05) / .28) ** 2), kerf=np.exp(-((x - K.SEAM) / .75) ** 2), lun=1 - sstep(K.z_prox(x) + 2.0 - 1.6 * (x / K.NAIL_W) ** 2, K.z_prox(x) + 3.0 - 1.6 * (x / K.NAIL_W) ** 2, z),
                yel=sstep(5.0, 8.5, x) * (.6 + .4 * sstep(-6, 6, z)))

def nail(name, x0, x1, coll, zmax=None):
    xs = np.arange(x0, x1 + 1e-6, .11); xs[-1] = x1
    z1 = K.Z_FREE if zmax is None else zmax
    zs = np.append(np.arange(K.Z_ROOT, z1 - .05, .22), z1)
    def edge(X, Z):
        # rounded free corner on the healthy side; the ingrown corner keeps its spike
        if zmax is not None: return X, Z
        r = np.clip((Z - (K.Z_FREE - 3.2)) / 3.2, 0, 1)
        lim = -K.NAIL_W - .25 + 2.8 * (1 - np.sqrt(1 - r * r))
        X = np.maximum(X, lim) if x0 < -1 else X
        Z = Z - .9 * (X / K.NAIL_W) ** 2 * sstep(3, K.Z_FREE, Z)
        return X * K.narrow(Z), Z
    top = lambda X, Z: K.nail_top(X, Z)
    bot = lambda X, Z: K.bed_y(X, Z)
    ob, P, side, lay = slab(name, xs, zs, top, bot, [M['nail'], M['nailcut'], M['nailcut'], M['nail']], coll, warp=edge)
    for n, v in nail_attrs(P).items():
        a = ob.data.attributes.new(n, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(v, 'f'))
    return ob

# ---------------------------------------------------------------- section face
def bone_section():
    v = np.array([[float(q) for q in l.split()[1:4]] for l in open(BP3D) if l.startswith('v ')])
    f = [[int(q.split('/')[0]) - 1 for q in l.split()[1:]] for l in open(BP3D) if l.startswith('f ')]
    c = v - v.mean(0); w, U = np.linalg.eigh(np.cov(c.T))
    zax = -U[:, 2] if U[1, 2] > 0 else U[:, 2]          # distal is anterior (negative Y in BodyParts3D)
    yax = U[:, 0] if U[2, 0] > 0 else -U[:, 0]          # dorsal is up
    xax = np.cross(yax, zax)
    q = np.stack([c @ xax, c @ yax, c @ zax], 1)
    q[:, 2] += 8.0 - q[:, 2].max()                      # tuft just short of the free edge
    me = bpy.data.meshes.new('Distal phalanx (BodyParts3D FJ3182)'); me.from_pydata(q.tolist(), [], f)
    ob = bpy.data.objects.new(me.name, me); COL['COMMON'].objects.link(ob)
    ob.modifiers.new('s', 'SUBSURF').levels = 2
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); bm = bmesh.new(); bm.from_mesh(ev.to_mesh())
    cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, K.ZS), plane_no=(0, 0, 1))
    pts = np.array([p.co[:2] for p in cut['geom_cut'] if isinstance(p, bmesh.types.BMVert)]); bm.free()
    pts[:, 0] -= pts[:, 0].mean()
    cen = pts.mean(0); pts = pts[np.argsort(np.arctan2(pts[:, 1] - cen[1], pts[:, 0] - cen[0]))]
    top = pts[np.abs(pts[:, 0]) < 2.5][:, 1].max()
    dy = float(K.bed_y(0, K.ZS)) - 1.7 - top
    pts[:, 1] += dy
    ob.hide_render = True; ob.hide_viewport = True
    S['bone_section'] = [float(pts[:, 0].min()), float(pts[:, 0].max()), float(pts[:, 1].min()), float(pts[:, 1].max())]
    return pts

def poly_sdf(p, poly):
    """Signed distance (negative inside) from points p to a closed polygon."""
    a = poly; b = np.roll(poly, -1, 0); out = np.empty(len(p))
    for i in range(0, len(p), 4000):
        q = p[i:i + 4000, None, :]
        ab = (b - a)[None]; t = np.clip(((q - a[None]) * ab).sum(-1) / (ab ** 2).sum(-1), 0, 1)
        d = np.linalg.norm(q - (a[None] + t[..., None] * ab), axis=-1).min(1)
        x, y = q[..., 0], q[..., 1]
        cross = ((a[None, :, 1] > y) != (b[None, :, 1] > y)) & (x < (b[None, :, 0] - a[None, :, 0]) * (y - a[None, :, 1]) / (b[None, :, 1] - a[None, :, 1] + 1e-12) + a[None, :, 0])
        out[i:i + 4000] = np.where(cross.sum(1) % 2 == 1, -d, d)
    return out

def section_face(outline, bone):
    """Fine regular grid over the cut plane; the shader cuts it to the toe outline with the interpolated signed distance."""
    ox, oy = outline; O = np.stack([ox, oy], 1)
    xs = np.arange(-15.5, 15.51, .11); ys = np.arange(-13.2, 12.61, .11)
    X, Y = np.meshgrid(xs, ys, indexing='ij'); P2 = np.stack([X.ravel(), Y.ravel()], 1)
    sd = poly_sdf(P2, O)
    idx = np.arange(len(P2)).reshape(X.shape); S2 = sd.reshape(X.shape)
    a, b, c, d = idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]
    keep = np.minimum(np.minimum(S2[:-1, :-1], S2[1:, :-1]), np.minimum(S2[1:, 1:], S2[:-1, 1:])) < .05
    faces = np.stack([a[keep], b[keep], c[keep], d[keep]], -1)
    used = np.unique(faces); remap = np.full(len(P2), -1); remap[used] = np.arange(len(used))
    faces = remap[faces].tolist(); P2 = P2[used]; sd = sd[used]
    dskin = np.clip(-sd, 0, None)
    x, y = P2[:, 0], P2[:, 1]
    plantar = 1 - sstep(-4, 1, y)
    tipx, tipy = K.NAIL_EDGE, float(K.bed_y(K.NAIL_EDGE, K.ZS)) + .3
    bedz = (1 - sstep(K.NAIL_W - .4, K.NAIL_EDGE + .6, np.abs(x))) * sstep(-.5, 1.0, y) * (1 - sstep(1.6, 3.0, dskin)) * (np.abs(x) < K.NAIL_EDGE + 1)
    spots = lambda pts, r: np.clip(sum(np.exp(-(((x - px) / r) ** 2 + ((y - py) / r) ** 2) ** 2) for px, py in pts), 0, 1)
    at = dict(sd=sd, dskin=dskin, depi=dskin / (1 + 2.4 * plantar), plantar=plantar, bone=poly_sdf(P2, bone), bedz=bedz,
              infl=np.clip(1.15 * np.exp(-(((x - tipx) / 3.0) ** 2 + ((y - tipy) / 2.6) ** 2)), 0, 1),
              ves=spots([(-8.6, -4.6), (8.6, -4.6), (-9.6, 2.4), (9.9, 2.2)], .55), nrv=spots([(-7.2, -5.6), (7.2, -5.6)], .62))
    P = np.column_stack([x, y, np.full(len(x), K.ZS)])
    ob = make('Section face', P, faces, [M['sect']], [0] * len(faces), 'SECT', attrs=at)
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.z < 0]); bm.to_mesh(ob.data); bm.free()
    return ob

# ---------------------------------------------------------------- drape
def drape_y(x, z):
    far = np.clip((np.hypot(np.abs(x), np.clip(np.abs(z + 16) - 30, 0, None)) - 10) / 16, 0, 1)
    wr = (.95 * np.sin(x / 7.5 + 1.1 * np.sin(z / 19)) + .55 * np.sin(z / 6.3 + x / 23) + .3 * np.sin((x + z) / 3.1)) * far
    base = -11.2 - 1.2 * far + wr
    w = 17 + 48 * sstep(-42, -64, z); h = 10.1 + 11 * sstep(-44, -95, z)
    dome = -12.4 + (h + 12.4) * np.sqrt(np.clip(1 - (x / w) ** 2, 0, 1)) + .35 * np.sin(x / 2.3 + z / 4.1)
    ze = z - 5.5 * np.clip(np.abs(x) / 13, 0, 1.6) ** 2          # the opening in the drape is rounded: its edge runs further down the sides of the toe
    k = sstep(-38.5, -41.5, ze)
    return np.maximum(base, (dome + 2.2) * k + base * (1 - k))

def drape():
    xs = np.arange(-80, 80.1, 1.1); zs = np.arange(-125, 85.1, 1.1)
    X, Z = np.meshgrid(xs, zs, indexing='ij'); Y = drape_y(X, Z)
    P = np.stack([X, Y, Z], -1).reshape(-1, 3); nx, nz = X.shape
    idx = np.arange(nx * nz).reshape(nx, nz)
    faces = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4).tolist()
    ob = make('Surgical drape', P, faces, [M['drape']], [0] * len(faces), 'COMMON', uv=[(p[0] / 100, p[2] / 100) for p in P])
    ob.modifiers.new('s', 'SUBSURF').levels = 1; ob.modifiers['s'].render_levels = 1

