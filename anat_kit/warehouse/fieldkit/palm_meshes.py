"""Meshes of the carpal-tunnel field (geometry is palm.py): the hand lying palm up (one surface whose wound is rewritten per frame), the median nerve and the flexor tendons
under the ligament, the wrist's cut face, the drape, and the instruments (a #15 scalpel from the library, two Army-Navy retractors). Millimetres in, a scene in metres out. Needs bpy.

    hand(coll)       -> dict with the object 'Palm' and the grid arrays palm_operate rewrites (x, z, base height, attribute names)
    nerve(coll), tendons(coll), wrist_face(coll), drape(), tools(M, library, collections)
"""
import math
import bpy
import numpy as np
from . import palm as P
from . import meshes as H
from .geo import sstep

MM = .001


def _cols():
    s0 = .44
    mid = np.arange(-s0, s0 + 1e-9, .0034)
    u = np.linspace(0, 1, 44)[1:]; out = s0 + (1 - s0) * (1 - (1 - u) ** 2.3)
    return np.concatenate([-out[::-1], mid, out])


def _rows():
    return np.concatenate([np.arange(-76., -26., .8), np.arange(-26., 26.0001, .16), np.arange(26.8, 80.1, .8)])


def hand(coll):
    s = _cols(); z = _rows(); nc, nr = len(s), len(z)
    hw = P.half_width(z)[None, :]; X = P.HX0 + s[:, None] * hw; Z = np.broadcast_to(z[None, :], X.shape)
    Y = P.skin_top(X, Z)
    nb = 44; sb = np.cos(np.linspace(.07, math.pi - .07, nb))
    BX = P.HX0 + sb[:, None] * hw; BY = (P.yc(z)[None, :] - P.thickness(z)[None, :] / 2 * P.se(sb)[:, None])
    top = np.stack([X, Y, Z], -1)                                   # (nc, nr, 3)
    bot = np.stack([BX, BY, np.broadcast_to(z[None, :], BX.shape)], -1)
    ring = np.concatenate([top, bot], 0)                            # (nc + nb, nr, 3)
    R = nc + nb
    Pall = ring.transpose(1, 0, 2).reshape(-1, 3)                  # row-major: vertex j*R + k
    faces = []
    jj = np.arange(nr - 1)[:, None]; kk = np.arange(R)[None, :]
    a = jj * R + kk; b = jj * R + (kk + 1) % R
    faces = np.stack([a, b, b + R, a + R], -1).reshape(-1, 4).tolist()
    # end caps
    cap0 = len(Pall); cap1 = cap0 + 1
    Pall = np.vstack([Pall, ring[:, 0].mean(0), ring[:, -1].mean(0)])
    faces += [(int(k), int((k + 1) % R), cap0) for k in range(R)] + [(int((nr - 1) * R + (k + 1) % R), int((nr - 1) * R + k), cap1) for k in range(R)]
    n = len(Pall); is_top = np.zeros(n, bool)
    idx_top = (np.arange(nr)[:, None] * R + np.arange(nc)[None, :])         # (nr, nc)
    is_top[idx_top.ravel()] = True
    zero = np.zeros(n)
    at = {k: zero.copy() for k in ('dz', 'slope', 'slit', 'blood', 'tension', 'plantar', 'crease', 'inflam')}
    cr = np.zeros(n); cr[idx_top.ravel()] = P.crease(X.T.ravel() if False else X.T.ravel(), Z.T.ravel())
    at['crease'] = cr
    pl = np.zeros(n); pl[idx_top.ravel()] = .22 + .08 * np.sin(.4 * X.T.ravel() + .2 * Z.T.ravel()); at['plantar'] = pl
    ob = H.make('Palm', Pall, faces, [H.M['palm']], [0] * len(faces), coll, attrs=at)
    return dict(ob=ob, P=Pall.copy(), top=idx_top, X=X.T.copy(), Z=Z.T.copy(), Y0=Y.T.copy(), nr=nr, nc=nc, mask=is_top)


def tube_arrays(z, cx, cy, a, b, n=28, power=2.3):
    """Ring vertices (len(z) * n, 3) of a rounded tube along z with half-width a(z), half-thickness b(z), centred on (cx(z), cy(z))."""
    t = np.linspace(0, math.tau, n, endpoint=False)
    c = np.cos(t); s = np.sin(t)
    ex = np.sign(c) * np.abs(c) ** (2 / power); ey = np.sign(s) * np.abs(s) ** (2 / power)
    X = cx[:, None] + a[:, None] * ex[None, :]; Y = cy[:, None] + b[:, None] * ey[None, :]; Z = np.broadcast_to(z[:, None], X.shape)
    return np.stack([X, Y, Z], -1).reshape(-1, 3)


def _tube_faces(m, n):
    jj = np.arange(m - 1)[:, None]; kk = np.arange(n)[None, :]
    a = jj * n + kk; b = jj * n + (kk + 1) % n
    return np.stack([a, b, b + n, a + n], -1).reshape(-1, 4).tolist()


def nerve(coll):
    z = np.linspace(-26, 26, 261); n = 28
    Pn = tube_arrays(z, np.full(len(z), P.NERVE_X), np.full(len(z), P.NERVE_Y), np.full(len(z), 2.4), np.full(len(z), 1.3), n)
    faces = _tube_faces(len(z), n)
    nv = len(Pn); Pn = np.vstack([Pn, [P.NERVE_X, P.NERVE_Y, z[0]], [P.NERVE_X, P.NERVE_Y, z[-1]]])
    faces += [(k, (k + 1) % n, nv) for k in range(n)] + [((len(z) - 1) * n + (k + 1) % n, (len(z) - 1) * n + k, nv + 1) for k in range(n)]
    ob = H.make('Median nerve', Pn, faces, [H.M['nerve']], [0] * len(faces), coll, attrs=dict(cong=np.zeros(len(Pn))))
    return dict(ob=ob, z=z, n=n)


def tendons(coll):
    obs = []; z = np.linspace(-26, 26, 105); n = 24
    for k, (x, y, r) in enumerate(P.TENDONS):
        cx = x + .35 * np.sin(z / 6 + k) + .15 * np.sin(z / 2.1 + 3 * k); cy = np.full(len(z), y) + .3 * np.sin(z / 8 + 2 * k)
        rr = r * (1 + .09 * np.sin(z / 4.3 + 5 * k) + .05 * np.sin(z / 1.7 + k))
        Pt = tube_arrays(z, cx, cy, rr * 1.06, rr * .9, n, 2.1)
        faces = _tube_faces(len(z), n); nv = len(Pt)
        Pt = np.vstack([Pt, [cx[0], cy[0], z[0]], [cx[-1], cy[-1], z[-1]]])
        faces += [(i, (i + 1) % n, nv) for i in range(n)] + [((len(z) - 1) * n + (i + 1) % n, (len(z) - 1) * n + i, nv + 1) for i in range(n)]
        obs.append(H.make('Flexor tendon %d' % k, Pt, faces, [H.M['tendon']], [0] * len(faces), coll))
    return obs


def wrist_face(coll):
    xs = np.concatenate([np.arange(-29., -14., .4), np.arange(-14., 14., .1), np.arange(14., 29.01, .4)])
    ys = np.concatenate([np.arange(-33.5, -26., .4), np.arange(-26., -3., .1), np.arange(-3., 2.01, .4)])
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    st = dict(squeeze=0., rise=0., gap=0., round=0.)
    o = P.section(X, Y, st, want=('out',)); sd = np.clip(o['out'], -60, 60)
    idx = np.arange(X.size).reshape(X.shape)
    a, b, c, d = idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]
    keep = np.minimum(np.minimum(sd[:-1, :-1], sd[1:, :-1]), np.minimum(sd[1:, 1:], sd[:-1, 1:])) < .6
    faces = np.stack([a[keep], b[keep], c[keep], d[keep]], -1)
    used = np.unique(faces); remap = np.full(X.size, -1); remap[used] = np.arange(len(used))
    faces = remap[faces].tolist()
    x = X.ravel()[used]; y = Y.ravel()[used]
    Pm = np.column_stack([x, y, np.full(len(x), P.ZC + .03)])
    names = ('out', 'canal', 'bone', 'tcl', 'gapd', 'ten', 'nrv', 'musc', 'ves', 'ext', 'tid', 'tlx', 'tly', 'nlx', 'nly')
    at = {k: np.zeros(len(x)) for k in names}
    ob = H.make('Wrist section', Pm, faces, [H.M['wrist']], [0] * len(faces), coll, attrs=at)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.z < 0]); bm.to_mesh(ob.data); bm.free()
    return dict(ob=ob, x=x, y=y, names=names)


def drape_y(x, z):
    far = np.clip((np.hypot(np.clip(np.abs(x) - 34, 0, None), np.clip(np.abs(z + 8) - 60, 0, None)) - 2) / 18, 0, 1)
    near = np.clip((np.hypot(np.clip(np.abs(x) - 30, 0, None), np.clip(np.abs(z + 8) - 60, 0, None)) - 2) / 12, 0, 1)
    wr = (.95 * np.sin(x / 7.5 + 1.1 * np.sin(z / 19)) + .55 * np.sin(z / 6.3 + x / 23) + .3 * np.sin((x + z) / 3.1)) * near
    return -P.HS - .12 + wr * (.25 + .75 * far)


def drape():
    xs = np.concatenate([np.arange(-400, -100, 6.), np.arange(-100, 100.1, 1.2), np.arange(106, 400.1, 6.)]); zs = np.concatenate([np.arange(-700, -130, 6.), np.arange(-130, 110.1, 1.2), np.arange(116, 300.1, 6.)])
    X, Z = np.meshgrid(xs, zs, indexing='ij'); Y = drape_y(X, Z)
    Pp = np.stack([X, Y, Z], -1).reshape(-1, 3); nx, nz = X.shape
    idx = np.arange(nx * nz).reshape(nx, nz)
    faces = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4).tolist()
    ob = H.make('Surgical drape', Pp, faces, [H.M['drape']], [0] * len(faces), 'COMMON', uv=[(p[0] / 100, p[2] / 100) for p in Pp])
    ob.modifiers.new('s', 'SUBSURF').levels = 1; ob.modifiers['s'].render_levels = 1
    return ob


def scalpel_steel():
    """Polished steel for the blade and handle. The room is dark (the backdrop and world are turned down for the field), so a mirror would show nothing: the surface carries its own
    reflection of a studio softbox, a diagonal bright band across the blade and a soft gradient down the handle's ridges, under a clear low-roughness specular coat."""
    from .shading import math_, ramp, mix, noise, stretch
    m = bpy.data.materials.new('Scalpel polished steel'); m.use_nodes = True; nt = m.node_tree; N_, L_ = nt.nodes, nt.links
    p = N_['Principled BSDF']
    tc = N_.new('ShaderNodeTexCoord'); sp = N_.new('ShaderNodeSeparateXYZ'); L_.new(tc.outputs['Object'], sp.inputs[0])
    x, z = sp.outputs['X'], sp.outputs['Z']
    s_ = math_(nt, 'ADD', math_(nt, 'MULTIPLY', x, .9), math_(nt, 'MULTIPLY', z, .38))                    # position along a diagonal across the face
    band = math_(nt, 'POWER', math_(nt, 'MAXIMUM', math_(nt, 'SUBTRACT', 1., math_(nt, 'MULTIPLY', math_(nt, 'ABSOLUTE', math_(nt, 'SUBTRACT', s_, 7.2)), .22)), 0.), 2.)
    band2 = math_(nt, 'POWER', math_(nt, 'MAXIMUM', math_(nt, 'SUBTRACT', 1., math_(nt, 'MULTIPLY', math_(nt, 'ABSOLUTE', math_(nt, 'SUBTRACT', s_, 12.5)), .5)), 0.), 2.)
    fall = math_(nt, 'ADD', .16, math_(nt, 'MULTIPLY', ramp(nt, math_(nt, 'DIVIDE', math_(nt, 'ADD', z, 4.), 60.), [(.0, (.25, .25, .25, 1)), (1., (1., 1., 1., 1))]), .30))
    streak = ramp(nt, noise(nt, stretch(nt, tc.outputs['Object'], (1.2, 1.2, .06)), 1.0, 2, .5), [(.3, (.88, .88, .88, 1)), (.7, (1.0, 1.0, 1.0, 1))])
    shine = math_(nt, 'ADD', fall, math_(nt, 'ADD', math_(nt, 'MULTIPLY', band, 1.5), math_(nt, 'MULTIPLY', band2, .5)))
    shine = math_(nt, 'MULTIPLY', shine, streak)
    base = ramp(nt, math_(nt, 'MINIMUM', 1., math_(nt, 'MULTIPLY', shine, .55)), [(.0, (.10, .105, .115, 1)), (.5, (.55, .57, .60, 1)), (1., (.96, .97, 1., 1))])
    p.inputs['Metallic'].default_value = 1.; p.inputs['Roughness'].default_value = .16; p.inputs['Coat Weight'].default_value = .5; p.inputs['Coat Roughness'].default_value = .05
    L_.new(base, p.inputs['Base Color']); L_.new(base, p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = .30
    return m


def scalpel_edge():
    """The ground bevel of the cutting edge: a thin bright line wherever the light finds it."""
    m = bpy.data.materials.new('Scalpel edge'); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (1, 1, 1, 1); p.inputs['Metallic'].default_value = 1.; p.inputs['Roughness'].default_value = .06
    p.inputs['Emission Color'].default_value = (1, 1, 1, 1); p.inputs['Emission Strength'].default_value = 1.6
    return m


def tools(M, library, collections):
    """Rigs 'Scalpel' (empty at the blade's point, long axis +Z toward the handle) and 'Retractor' (empty at the hooked edge, +Z up the blade, a handle that bends away along local +X)."""
    from . import tools as T
    T.COL.update(collections); H.COL = T.COL
    import instruments as I
    names = ['Scalpel No. 15 on No. 3 handle']
    with bpy.data.libraries.load(str(library)) as (src, dst):
        dst.objects = list(names)
    ob = dst.objects[0]
    for i in range(len(ob.data.materials)): ob.data.materials[i] = scalpel_steel() if i == 0 else scalpel_edge()
    T.adopt(ob, T.rig('Scalpel'))
    st = M['steel']; shiny = scalpel_steel()
    for nm in ('Retractor', 'Retractor 2'):
        r = T.rig(nm)
        blade = I.loft(nm + ' blade', [(0, 0, 0, 5.5, .9), (0, 0, 2, 6.2, 1.1), (0, 0, 14, 6.2, 1.3), (0, 0, 17, 5.8, 1.8)], st, bevel=.12)
        elbow = I.loft(nm + ' elbow', [(0, 0, 16, 5.8, 1.6), (0, 0, 19.5, 5.5, 1.7), (0, 0, 23, 5.0, 1.8)], st, bevel=.14)
        handle = I.loft(nm + ' handle', [(0, 0, 0, 5.0, 1.8), (0, 0, 30, 5.0, 1.8), (0, 0, 70, 6.0, 1.8), (0, 0, 118, 9, 1.8)], st, bevel=.14)
        for o_ in (blade, elbow, handle):
            o_.data.polygons.foreach_set('use_smooth', [True] * len(o_.data.polygons))
            o_.data.materials.clear(); o_.data.materials.append(shiny)
        T.adopt(blade, r); T.adopt(elbow, r)
        hp = T.rig(nm + ' handle pivot'); hp.parent = r; hp.location = (0, 0, 21 * MM); hp.rotation_euler = (math.radians(-80), 0, 0)
        T.adopt(handle, hp)
    return r
