"""Meshes of the fingertip operative field: the digit's skin, its nail, the horizontal section through the hook's plane. Same material set, mesh helpers and attribute
names as the great-toe field (meshes.make, shading.b_toe's attributes), so the skin that was approved on the toe wears the finger. Needs bpy; geometry is finger.py.

    finger(name, coll)      skin of the finger as a closed surface; returns (object, base vertex array in mm). Attributes oozem, crust and inflam are rewritten per frame.
    nail(name, coll)        nail plate on the dorsal side
    section(name, coll)     horizontal section face at height finger.ZS with the distal phalanx
"""
import math
import bpy
import bmesh
import numpy as np
from . import finger as F
from . import nailbed as B
from . import meshes as H
from .geo import sstep

MM = .001


def thetas(k=420):
    th = np.linspace(0, math.tau, 20001)[:-1]
    c, s = np.cos(th), np.sin(th)
    x = F.A0 * np.sign(c) * np.abs(c) ** (2 / F.N_EXP); y = np.where(s > 0, F.BD, F.BP) * np.sign(s) * np.abs(s) ** (2 / F.N_EXP)
    ds = np.hypot(np.diff(x, append=x[:1]), np.diff(y, append=y[:1]))
    w = 1 + 2.4 * ((c > .35) & (np.abs(s) < .75)) + .5 * (s > .3)
    cum = np.concatenate([[0], np.cumsum(ds * w)])
    return np.interp(np.arange(k) * cum[-1] / k, cum[:-1], th)

def zrows():
    return np.concatenate([np.arange(-46, -30, 1.), np.arange(-30, -14, .4), np.arange(-14, 9, .16),
                           9 + (F.Z_TIP - .012 - 9) * np.sin(np.linspace(0, math.pi / 2, 26)[1:])])

def finger(name, coll):
    th = thetas(); z = zrows(); k, nz = len(th), len(z)
    c, s = np.cos(th), np.sin(th)
    cx = (np.sign(c) * np.abs(c) ** (2 / F.N_EXP))[:, None]; sy = (np.sign(s) * np.abs(s) ** (2 / F.N_EXP))[:, None]
    Z = np.broadcast_to(z[None, :], (k, nz)).copy()
    X = F.half_width(z)[None, :] * cx
    Y0 = np.where(sy > 0, F.dorsal_b(z)[None, :] * sy, F.plantar_b(z)[None, :] * sy)
    wd = np.broadcast_to(sstep(0., .5, sy), (k, nz))
    Y = Y0 + F.relief(X, Z) * wd
    P = np.stack([X, Y, Z], -1).reshape(-1, 3)
    idx = np.arange(k * nz).reshape(k, nz)
    a = idx[:, :-1]; b = np.roll(idx, -1, 0)[:, :-1]; cc = np.roll(idx, -1, 0)[:, 1:]; d = idx[:, 1:]
    faces = np.stack([a, d, cc, b], -1).reshape(-1, 4).tolist()
    P = np.vstack([P, [[0, 0, F.Z_TIP]]]); tip = len(P) - 1
    faces += [(int(idx[i, -1]), tip, int(idx[(i + 1) % k, -1])) for i in range(k)]
    zero = np.zeros(len(P))
    crease = np.clip(sum(np.exp(-((Z - zk + .5 * np.sin(X / 2.2 + zk)) / .38) ** 2) for zk in (F.Z_JOINT - 1.2, F.Z_JOINT + .4, F.Z_JOINT + 2.0)) * (1 - np.clip(np.abs(X) / 8.5, 0, 1) ** 4)
                     + np.exp(-((np.abs(X) - (F.NAIL_W + .9)) / .5) ** 2) * F.fold_span(Z) + .8 * np.exp(-((Z - (F.Z_ROOT - .3)) / .4) ** 2) * (np.abs(X) < F.NAIL_W + .2), 0, 1) * wd
    cuticle = np.exp(-((Z - (F.Z_ROOT + .1)) / .5) ** 2) * (np.abs(X) < F.NAIL_W - .2) * wd
    at = dict(plantar=.5 * np.broadcast_to(1 - sstep(-.3, .3, sy), (k, nz)), crease=crease, cuticle=cuticle)
    at = {n: np.append(v.ravel(), 0) for n, v in at.items()}
    for n in ('oozem', 'crust', 'inflam'): at[n] = zero.copy()
    ob = H.make(name, P, faces, [H.M['toe']], [0] * len(faces), coll, attrs=at)
    return ob, P

def nail(name, coll):
    xs = np.arange(-F.NAIL_W + .2, F.NAIL_W - .2 + 1e-6, .1); zs = np.append(np.arange(F.Z_ROOT, F.Z_FREE - .05, .2), F.Z_FREE)      # the plate stops short of the window's edge: the skin, not a wall, meets it
    def edge(X, Z):
        r = np.clip((Z - (F.Z_FREE - 2.4)) / 2.4, 0, 1)
        lim = F.NAIL_W - 1.9 * (1 - np.sqrt(1 - r * r))
        return np.clip(X, -lim, lim), Z
    edge_m = H.M.get('nailedge_f', H.M['nailcut'])      # the walls of the plate: skin-pink, not the cream of a cut edge
    ob, P, side, lay = H.slab(name, xs, zs, B.nail_top_f, F.bed_y, [H.M['nail'], edge_m, edge_m, H.M['nail']], coll, warp=edge)
    z = P[:, 2]; x = P[:, 0]
    free = sstep(F.Z_FREE - .75, F.Z_FREE - .08, z) * .3
    at = dict(free=free, dirt=np.exp(-((z - F.Z_FREE + .05) / .25) ** 2), kerf=np.zeros(len(z)), lun=1 - sstep(F.Z_ROOT + 2.1 - .6 * (x / F.NAIL_W) ** 2, F.Z_ROOT + 3.1 - .6 * (x / F.NAIL_W) ** 2, z),
              yel=np.zeros(len(z)))
    at.update(bruise=B.bruise(x, z), bdepth=B.bdepth(x, z), scorchm=B.scorch(x, z), holem=B.hole(x, z), speckm=B.specks(x, z))      # blood under the plate, the charred ring, the hole: read by the nail shader, 0 until a clock raises them
    for n, v in at.items():
        a = ob.data.attributes.new(n, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(v, 'f'))
    return ob

def section(name, coll):
    """Fine regular grid over the horizontal cut plane; the sect shader cuts it to the finger's outline with the signed distance, as on the toe."""
    O = F.outline(); B = F.bone()
    xs = np.arange(-9.2, 9.21, .1); zs = np.arange(-42, F.Z_TIP + .5, .1)
    X, Z = np.meshgrid(xs, zs, indexing='ij'); P2 = np.stack([X.ravel(), Z.ravel()], 1)
    sd = H.poly_sdf(P2, O)
    idx = np.arange(len(P2)).reshape(X.shape); S2 = sd.reshape(X.shape)
    a, b, c, d = idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]
    keep = np.minimum(np.minimum(S2[:-1, :-1], S2[1:, :-1]), np.minimum(S2[1:, 1:], S2[:-1, 1:])) < .05
    faces = np.stack([a[keep], b[keep], c[keep], d[keep]], -1)
    used = np.unique(faces); remap = np.full(len(P2), -1); remap[used] = np.arange(len(used))
    faces = remap[faces].tolist(); P2 = P2[used]; sd = sd[used]
    x, z = P2[:, 0], P2[:, 1]
    dskin = np.clip(-sd, 0, None)
    spots = lambda pts, r: np.clip(sum(np.exp(-(((x - px) / r) ** 2 + ((z - pz) / r) ** 2) ** 2) for px, pz in pts), 0, 1)
    tip = F.HOOK.tip(0); apex = F.HOOK.barb_apex(0)
    infl = np.clip(.95 * np.exp(-(((x - apex[0]) / 2.0) ** 2 + ((z - apex[2]) / 2.4) ** 2)) + .55 * np.exp(-(((x - tip[0]) / 1.5) ** 2 + ((z - tip[2]) / 1.5) ** 2)), 0, 1)
    at = dict(sd=sd, dskin=dskin, depi=dskin, plantar=np.zeros(len(x)), bone=H.poly_sdf(P2, B), bedz=np.zeros(len(x)), infl=infl,
              ves=spots([(-6.2, -9.5), (6.6, -11.0), (-5.6, 3.0), (5.9, -16.0), (-6.0, -24.0), (6.1, -26.0)], .5), nrv=spots([(-5.3, -6.0), (5.6, -7.5)], .55))
    Pm = np.column_stack([x, np.full(len(x), F.ZS), z])
    ob = H.make(name, Pm, faces, [H.M['sect']], [0] * len(faces), coll, attrs=at)
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.y < 0]); bm.to_mesh(ob.data); bm.free()
    return ob


def section_sag(name, coll):
    """The fingertip cut lengthwise through its middle (plane x = 0, facing +X): skin, nail bed, the distal phalanx, fat, and over the bed the nail plate and the blood lens
    that lifts it. What is plate, blood or air above it is decided by the shader from per-vertex heights above the bed (ydn) and the lens value, so the plate can rise and
    sink without the mesh changing. Attributes as the horizontal section's, plus ydn, nzp, hdm, lensz and holez (see shading.b_sect)."""
    O, Bn = B.profile()
    zs = np.arange(-28., F.Z_TIP + 1.0, .09); ys = np.arange(-8.2, 8.2, .09)
    Z, Y = np.meshgrid(zs, ys, indexing='ij'); P2 = np.stack([Z.ravel(), Y.ravel()], 1)
    sd = H.poly_sdf(P2, O)
    idx = np.arange(len(P2)).reshape(Z.shape); S2 = sd.reshape(Z.shape)
    a, b, c, d = idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]
    keep = np.minimum(np.minimum(S2[:-1, :-1], S2[1:, :-1]), np.minimum(S2[1:, 1:], S2[:-1, 1:])) < .05
    faces = np.stack([a[keep], b[keep], c[keep], d[keep]], -1)
    used = np.unique(faces); remap = np.full(len(P2), -1); remap[used] = np.arange(len(used))
    faces = remap[faces].tolist(); P2 = P2[used]; sd = sd[used]
    z, y = P2[:, 0], P2[:, 1]
    dskin = np.clip(-sd, 0, None); plantar = 1 - sstep(-4, 1, y)
    ydn = y - F.bed_y(np.zeros_like(z), z)
    nzp = sstep(F.Z_ROOT - 5.0, F.Z_ROOT - 4.6, z) * (1 - sstep(F.Z_FREE - .05, F.Z_FREE + .25, z))
    hdm = ((sstep(F.Z_ROOT - .2, F.Z_ROOT + 1.3, z) * (1 - sstep(F.Z_FREE + .2, F.Z_FREE + 1.2, z))) > .5).astype(float)
    bedz = sstep(F.Z_ROOT - 1.5, F.Z_ROOT + .5, z) * (1 - sstep(F.Z_FREE - .5, F.Z_FREE + .5, z)) * sstep(-1.9, -1.2, ydn) * (1 - sstep(-.1, .1, ydn))      # the nail bed under the plate
    at = dict(sd=sd, dskin=dskin, depi=dskin / (1 + 2.4 * plantar), plantar=plantar, bone=H.poly_sdf(P2, Bn), bedz=bedz, infl=np.zeros(len(z)), ves=np.zeros(len(z)), nrv=np.zeros(len(z)),
              ydn=ydn, nzp=nzp, hdm=hdm, lensz=B.lens_profile(z), holez=np.exp(-((z - B.HZ) / .28) ** 2))
    P = np.column_stack([np.zeros(len(z)), y, z])
    ob = H.make(name, P, faces, [H.M['sect']], [0] * len(faces), coll, attrs=at)
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.x < 0]); bm.to_mesh(ob.data); bm.free()
    return ob
