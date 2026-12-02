"""The scene of the carpal-tunnel release on the whole hand (geometry: wrist.py, hand_geo.py, palm.py; materials: wrist_shading.py). Needs bpy.

    build(scene, collections, M, library)   once, from composer/build_field.py: the hand and its nails (hand.add_hand) with the attributes the release needs, the wound patch over
                                            the palm base, the median nerve and the nine flexor tendons under it, the face of the wrist cut across, the drape, and the instruments
                                            (No. 15 scalpel, two retractors, syringe, needle holder with a curved suture needle and its thread, six nylon sutures)

Objects wrist_operate.py poses: 'Hand' (its palm-base patch), 'Median nerve', 'Flexor tendon 0'-'8', 'Wrist section', 'Scalpel', 'Retractor', 'Retractor 2', 'Syringe' ('Plunger'),
'Hemostat' ('Hemostat near', 'Hemostat far'), 'Suture needle', 'Suture thread', 'Suture 0'-'5'.
"""
import math
import bpy
import numpy as np
from . import hand as H
from . import hand_geo as G
from . import wrist as W
from . import palm as P
from . import palm_meshes as PM
from . import wrist_shading as WS
from .geo import sstep

MM = .001
NERVE_Z = np.linspace(-26, 26, 261)
NERVE_N = 28
THREAD_N, THREAD_R = 60, 10


def _mk(name, Pv, F, mats, coll, attrs=None, uv=None, smooth=True):
    """hand._mesh for faces of mixed sizes (caps are triangles)."""
    F = [list(map(int, f)) for f in F]
    me = bpy.data.meshes.new(name); me.from_pydata((np.asarray(Pv) * MM).tolist(), [], F)
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons))
    for an, arr in (attrs or {}).items():
        a = me.attributes.new(an, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(arr, 'f'))
    if uv is not None:
        layer = me.uv_layers.new(name='UV'); layer.data.foreach_set('uv', np.asarray(uv)[np.concatenate(F)].ravel().astype('f'))
    me.update(); ob = bpy.data.objects.new(name, me); coll.objects.link(ob); ob['src'] = H.PROVENANCE if name in ('Wound',) else 'own'
    return ob


def _attr(ob, name, arr):
    a = ob.data.attributes.get(name) or ob.data.attributes.new(name, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(arr, 'f'))


def grid_faces(nr, nc):
    r = np.arange(nr - 1)[:, None]; c = np.arange(nc - 1)[None, :]
    a = r * nc + c
    return np.stack([a, a + nc, a + nc + 1, a + 1], -1).reshape(-1, 4)       # winding so the normal faces +Y (rows run along z, columns along x)


def tube_faces(m, n, caps=True):
    jj = np.arange(m - 1)[:, None]; kk = np.arange(n)[None, :]
    a = jj * n + kk; b = jj * n + (kk + 1) % n
    F = np.stack([a, b, b + n, a + n], -1).reshape(-1, 4).tolist()
    if caps:
        nv = m * n
        F += [(k, (k + 1) % n, nv) for k in range(n)] + [((m - 1) * n + (k + 1) % n, (m - 1) * n + k, nv + 1) for k in range(n)]
    return F


def hand_with_patch(g, coll, M):
    """The hand as one closed surface with the wound patch stitched into its palm base (wrist.stitch): vertices [hand, patch grid], faces [kept hand quads (Hand skin),
    patch quads and the stitching band (Wound tissue)]. The patch is rewritten per frame by wrist_operate; its first vertex is ob['p0'], its grid ob['rows'] x ob['cols']."""
    V, N = g['V'], g['N']; F = np.asarray(g['F'])
    pt = W.patch(V, F, N)
    keep, band = W.stitch(V, F, N, pt)
    nr, nc = pt['X'].shape; p0 = len(V)
    Pp = np.stack([pt['X'], pt['Y0'], pt['Z']], -1).reshape(-1, 3)
    idx = pt['idx'].reshape(-1, 3); w = pt['w'].reshape(-1, 3)
    carry = lambda A: (np.asarray(A, float)[idx] * w).sum(-1)
    glow, arc = W.median_glow(V, N)
    numb = W.numb_weight(V, N, g['attr']['digit'], g['landmarks'])
    per_vertex = dict(g['attr']); per_vertex.update(mglow=glow, marc=arc, numb=numb)
    attrs = {k: np.concatenate([np.asarray(v, float), carry(v)]) for k, v in per_vertex.items()}
    zl = np.repeat(pt['zs'], nc); n = p0 + len(Pp)
    pad = lambda a: np.concatenate([np.zeros(p0), a])
    attrs.update(y0=pad(pt['Y0'].ravel()), sref=pad(pt['sline'](zl)), xl=pad(np.tile(pt['xs'], nr)), zl=pad(zl))
    for k in ('dz', 'slope', 'slit', 'blood', 'tension', 'fasc', 'blanch', 'inflam'): attrs[k] = np.zeros(n)
    uvmm = np.vstack([g['uvmm'], np.stack([carry(g['uvmm'][:, 0]), carry(g['uvmm'][:, 1])], 1)])
    tx = G.TEX; uv = np.stack([(uvmm[:, 0] - tx['x'][0]) / (tx['x'][1] - tx['x'][0]), 1 - (uvmm[:, 1] - tx['z'][0]) / (tx['z'][1] - tx['z'][0])], 1)
    faces = [list(f) for f in keep] + [list(f + p0) for f in grid_faces(nr, nc)] + [list(t) for t in band]
    ob = _mk('Hand', np.vstack([V, Pp]), faces, [M['hand'], M['wound']], coll, attrs=attrs, uv=uv)
    ob.data.polygons.foreach_set('material_index', [0] * len(keep) + [1] * (len(faces) - len(keep)))
    ob['src'] = H.PROVENANCE; ob['p0'], ob['rows'], ob['cols'] = p0, nr, nc
    if 'hand_nail' not in M: M['hand_nail'] = H.nail_material()
    for k, nl in enumerate(g['nails']): H._mesh('Nail ' + G.FINGERS[k], nl['V'], nl['F'], [M['hand_nail']], coll, attrs=nl['attr'])
    return ob, pt


def nerve_mesh(coll, M, sline):
    a, b = W.nerve_profile(NERVE_Z, dict(squeeze=1.))
    cx = np.full(len(NERVE_Z), P.NERVE_X); cy = -7.0 - b
    Pl = PM.tube_arrays(NERVE_Z, cx, cy, a, b, NERVE_N)
    x, y, z = W.to_hand(Pl[:, 0], Pl[:, 1], Pl[:, 2], sline)
    Pv = np.stack([x, y, z], 1); Pv = np.vstack([Pv, Pv[:NERVE_N].mean(0), Pv[-NERVE_N:].mean(0)])
    return _mk('Median nerve', Pv, tube_faces(len(NERVE_Z), NERVE_N), [M['nerve']], coll, attrs=dict(cong=np.zeros(len(Pv))))


def tendon_meshes(coll, M, sline):
    obs = []; z = np.linspace(-26, 26, 105); n = 24
    for k, (x, y, r) in enumerate(P.TENDONS):
        cx = x + .35 * np.sin(z / 6 + k) + .15 * np.sin(z / 2.1 + 3 * k); cy = np.full(len(z), y) + .3 * np.sin(z / 8 + 2 * k)
        rr = r * (1 + .09 * np.sin(z / 4.3 + 5 * k) + .05 * np.sin(z / 1.7 + k))
        Pl = PM.tube_arrays(z, cx, cy, rr * 1.06, rr * .9, n, 2.1)
        hx, hy, hz = W.to_hand(Pl[:, 0], Pl[:, 1], Pl[:, 2], sline)
        Pv = np.stack([hx, hy, hz], 1); Pv = np.vstack([Pv, Pv[:n].mean(0), Pv[-n:].mean(0)])
        obs.append(_mk('Flexor tendon %d' % k, Pv, tube_faces(len(z), n), [M['tendon']], coll))
    return obs


SECTION_NAMES = ('out', 'cav', 'canal', 'bone', 'tcl', 'gapd', 'ten', 'nrv', 'musc', 'ves', 'ext', 'tid', 'tlx', 'tly', 'nlx', 'nly')
SECTION_STATIC = ('out', 'canal', 'bone', 'musc', 'ves', 'ext')


def section_face(g, coll, M):
    """The hand cut across at z = W.ZC: a grid over the outline of its skin there, fine over the canal, with every structure's signed distance as an attribute."""
    ol = W.section_outline(g['V'], np.asarray(g['F']), W.ZC)
    lo, hi = ol.min(0) - .6, ol.max(0) + .6
    cx0, cx1 = -16. + W.OX, 16. + W.OX; cy0, cy1 = W.SREF_C - 27., W.SREF_C + 1.5
    xs = np.unique(np.concatenate([np.arange(lo[0], cx0, .3), np.arange(cx0, cx1, .1), np.arange(cx1, hi[0] + .3, .3)]))
    ys = np.unique(np.concatenate([np.arange(lo[1], cy0, .3), np.arange(cy0, cy1, .1), np.arange(cy1, hi[1] + .3, .3)]))
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    out = W.poly_sdf(X, Y, ol)
    idx = np.arange(X.size).reshape(X.shape)
    a, b, c, d = idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]
    keep = np.minimum(np.minimum(out[:-1, :-1], out[1:, :-1]), np.minimum(out[1:, 1:], out[:-1, 1:])) < .6
    faces = np.stack([a[keep], d[keep], c[keep], b[keep]], -1)          # x then y: normal toward +Z, the camera's side
    used = np.unique(faces); remap = np.full(X.size, -1); remap[used] = np.arange(len(used)); faces = remap[faces]
    x = X.ravel()[used]; y = Y.ravel()[used]
    st = dict(squeeze=0., rise=0., gap=0., round=0.)
    d0 = W.section(x, y, st, outline=ol, want=SECTION_STATIC)
    at = {k: np.zeros(len(x)) for k in SECTION_NAMES}
    for k in SECTION_STATIC: at[k] = np.clip(d0[k], -60, 60)
    at['cav'] = np.full(len(x), -9.)
    Pv = np.column_stack([x, y, np.full(len(x), W.ZC + .03)])
    ob = _mk('Wrist section', Pv, faces, [M['wrist']], coll, attrs=at, smooth=False)
    return ob


def suture_needle(coll, M):
    """A 3/8-circle curved cutting needle, 4 mm radius, swaged to its thread: rig 'Suture needle' with the arc's centre at its origin, the arc in its XY plane from the swage
    at angle 200 deg to the point at 335 deg (so turning the rig about its +Z drives the point down through the skin and up again)."""
    from . import tools as T
    r = T.rig('Suture needle')
    a = np.radians(np.linspace(200, 335, 60)); R = 4.0      # centre 3.2 mm above skin: intersections at x = +/-2.4, the suture punctures
    pts = np.stack([R * np.cos(a), R * np.sin(a), np.zeros_like(a)], 1)
    rad = .16 * np.clip((a[-1] - a) / np.radians(14), .08, 1.)
    n = 12; ring = []
    for i, p in enumerate(pts):
        t = np.array([-np.sin(a[i]), np.cos(a[i]), 0.]); b1 = np.array([0., 0., 1.]); b2 = np.cross(t, b1)
        for k in range(n):
            th = math.tau * k / n; ring.append(p + rad[i] * (math.cos(th) * b1 + math.sin(th) * b2 * (1.25 if math.sin(th) > 0 else 1.)))
    Pv = np.vstack([np.array(ring), pts[0], pts[-1]])
    ob = _mk('Suture needle body', Pv, tube_faces(len(pts), n), [M['needle']], coll)
    T.adopt(ob, r, mm=False); ob.matrix_parent_inverse.identity(); ob.location = (0, 0, 0); ob.scale = (1, 1, 1)
    return r


def thread(coll, M):
    Pv = np.zeros((THREAD_N * THREAD_R + 2, 3)); Pv[:, 2] = np.linspace(0, 1, len(Pv))
    return _mk('Suture thread', Pv, tube_faces(THREAD_N, THREAD_R), [M['nylon']], coll)


def suture(k, coll, M, sline, y0_at):
    """One tied interrupted suture across the closed line at local z: a loop rising out of the skin on the thumb side, over the line, into the skin on the little-finger side,
    a knot just off the line and its two cut tails lying on the skin. Its origin is the knot, so it can be grown from there."""
    z, xe, xx = W.suture_points()[k]
    def pt(x, h, dz=0.):
        dz += .32 * math.sin(1.9 * k + .4) * x / 2.4
        X, Y, Z = W.to_hand(np.array([x]), np.array([0.]), np.array([z + dz]), sline)
        return np.array([X[0], y0_at(x, z + dz) + h, Z[0]])
    knot = pt(.9, .35)
    loop = [pt(xe, -.25), pt(xe - .3, .30), pt(1.6, .55), pt(.9, .62), pt(.0, .58), pt(-1.2, .48), pt(xx + .3, .25), pt(xx, -.25)]
    tails = [[pt(.9, .62), pt(1.6, .55, .45), pt(2.5, .38, 1.05), pt(3.3, .28, 1.6)], [pt(.9, .62), pt(1.7, .55, -.35), pt(2.7, .38, -.8), pt(3.5, .28, -1.2)]]      # two short cut ends, splayed
    parts = []
    for curve, rad in [(loop, .095)] + [(c, .085) for c in tails]:
        c = np.asarray(curve); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); u = np.linspace(0, s[-1], 28)
        # C1-continuous curves keep the monofilament round through its bend.
        tang = np.gradient(c, s, axis=0)
        i = np.clip(np.searchsorted(s, u, side='right') - 1, 0, len(s) - 2)
        ds = s[i + 1] - s[i]; t = (u - s[i]) / ds
        cc = (2*t**3 - 3*t**2 + 1)[:, None] * c[i] + (t**3 - 2*t**2 + t)[:, None] * ds[:, None] * tang[i]
        cc += (-2*t**3 + 3*t**2)[:, None] * c[i + 1] + (t**3 - t**2)[:, None] * ds[:, None] * tang[i + 1]
        parts.append((cc, rad))
    V_, F_ = [], []
    for cc, rad in parts:
        t = np.gradient(cc, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
        b1 = np.cross(t, [0, 1, 0]); b1 /= np.maximum(np.linalg.norm(b1, axis=1), 1e-9)[:, None]; b2 = np.cross(t, b1)
        n = 8; base = sum(len(v) for v in V_)
        ring = np.array([cc[i] + rad * (math.cos(math.tau * j / n) * b1[i] + math.sin(math.tau * j / n) * b2[i]) for i in range(len(cc)) for j in range(n)])
        V_.append(ring); F_ += [[base + f for f in q] for q in tube_faces(len(cc), n, caps=False)]
    # Three real interlocking coils: a nylon strand is still round at its knot.
    for turn in range(3):
        a = np.linspace(0, math.tau, 36, endpoint=False)
        centre = knot + np.array([.05 * turn - .1, .06 * turn, .10 * (turn - 1)])
        axis = np.array([math.cos(.8 * turn), 0., math.sin(.8 * turn)])
        up = np.array([0., 1., 0.]); side = np.cross(axis, up)
        cc = centre + .22 * np.cos(a)[:, None] * axis + .19 * np.sin(a)[:, None] * up
        kb = sum(len(v) for v in V_); n = 10
        blob = np.array([cc[i] + .082 * (math.cos(math.tau * j / n) * (math.cos(a[i]) * axis + math.sin(a[i]) * up) + math.sin(math.tau * j / n) * side)
                         for i in range(len(cc)) for j in range(n)])
        V_.append(blob)
        F_ += [[kb + i * n + j, kb + i * n + (j + 1) % n, kb + ((i + 1) % len(cc)) * n + (j + 1) % n, kb + ((i + 1) % len(cc)) * n + j]
               for i in range(len(cc)) for j in range(n)]
    Pv = np.vstack(V_) - knot
    ob = _mk('Suture %d' % k, Pv, F_, [M['nylon']], coll)
    ob.location = tuple(knot * MM)
    return ob


def build(scene, collections, M, library):
    H.load_detail()
    WS.add(M)
    M['needle'] = M['steel']
    g = G.build(3)
    hand, pt = hand_with_patch(g, collections['FIELD'], M)
    nerve_mesh(collections['FIELD'], M, pt['sline'])
    tendon_meshes(collections['FIELD'], M, pt['sline'])
    section_face(g, collections['SECT'], M)
    H.add_drape(collections['COMMON'], M, g)
    PM.tools(M, library, collections)
    from . import tools as T
    T.tools(M, library, collections)
    suture_needle(collections['TOOLS'], M)
    thread(collections['TOOLS'], M)
    xs, zs = pt['xs'], pt['zs']
    y0_at = lambda x, z: float(pt['Y0'][np.argmin(np.abs(zs - z)), np.argmin(np.abs(xs - x))])
    for k in range(len(W.SUTURES)): suture(k, collections['TOOLS'], M, pt['sline'], y0_at)
    # A few raised beads catch a sharp light; shader blood alone reads as flat ink.
    lat = np.linspace(0, math.pi, 9); lon = np.linspace(0, math.tau, 12, endpoint=False)
    ball = np.array([(math.sin(a) * math.cos(b), math.cos(a), math.sin(a) * math.sin(b)) for a in lat for b in lon])
    faces = [[i * 12 + j, i * 12 + (j + 1) % 12, (i + 1) * 12 + (j + 1) % 12, (i + 1) * 12 + j] for i in range(8) for j in range(12)]
    for k in range(len(W.BLOOD_BEADS)):
        ob = _mk('Wound bead %d' % k, ball, faces, [M['wound_blood']], collections['FIELD'])
        ob.hide_render = True
    for ob in collections['TOOLS'].objects:
        ob.hide_render = True
        if ob.type == 'MESH':
            for i, m in enumerate(ob.data.materials):
                if m and m.name.split('.')[0] in ('Library satin steel', 'Scalpel polished steel'): ob.data.materials[i] = M['polished']
    return dict(hand=hand, landmarks=g['landmarks'])
