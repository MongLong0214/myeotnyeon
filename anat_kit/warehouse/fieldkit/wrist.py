"""The carpal-tunnel release on the whole hand, in numbers. No Blender import.

The operative field of palm.py (the wound, the transverse carpal ligament, the median nerve, the nine tendons and the canal's cross-section) set into the hand of
hand_geo.py at its palm-base incision, so that every view of the operation is a view of a hand.

Coordinates are the hand's (hand_geo: millimetres, origin at the middle of the wrist, +X toward the thumb, +Y palmar, +Z toward the elbow). palm.py's field ("local")
coordinates have their origin on the middle of the incision: hand x = local x + OX, hand z = local z + OZ, and a depth under the skin in the field is measured from
the skin line along the incision, sline(z): hand y = sline(local z) + local y. The hand's faces round the incision (inside DROP) are taken out and a dense patch put
in their place (the wound surface), sampled from the hand's own skin with its texture coordinates and attributes and stitched to the hole's edge by a band of triangles
(loft), so the hand stays one closed surface: one skin, lit and scattered the same on both sides of the seam.

    patch_grid()                       local (xs, zs) of the wound patch: fine across and along the cut, coarser out to its rim
    sample_surface(V, F, X, Z, ...)    the top surface of a mesh (and barycentric weights) under points (X, Z): what the patch rests on
    stitch(V, F, N, pt)                the hand's faces kept, the hole's edge loop and the band of triangles joining it to the patch's rim
    depth(X, Z, st)                    mm under the skin line of the wound surface for the state st (incision, retraction, fascia, ligament release, closure)
    nerve_profile(z, st)               the open view's median nerve: half-width and half-thickness along local z (a cord, pinched where the ligament held it)
    section_outline(V, F, z)           the hand cut across at hand z: the outer loop of its skin, (n, 2) x, y
    section(X, Y, st, outline)         signed distances of every structure on the cut face at hand (X, Y) (the canal from palm.section, the rest fitted to this hand)
    median_paths(), numb_weight(...)   the median nerve's course from the wrist to the thumb, index, middle and half the ring finger, and the skin it supplies
    suture_points()                    the six interrupted sutures across the closed incision (local z of each)
"""
import math
import numpy as np
from . import palm as P
from .geo import sstep

OX, OZ = -10.6, -11.0                 # hand x, z of the middle of the incision (hand_geo landmarks incision_mid; test_wrist checks them)
ZC = P.ZC + OZ                        # hand z of the plane the wrist is cut across in the section views (-6: the carpal tunnel under the distal wrist crease)
SREF_C = 21.3                         # the skin line's height at the section plane (sline(P.ZC)), hand y
RIM = (15.6, 21.0)                    # the patch's half-sizes (local x, z)
DROP = (16.5, 21.9)                   # hand faces whose middle lies inside these half-sizes (on the palm side) are replaced by the patch
FAT_FLOOR, FASCIA = 3.0, 3.9          # depth of the bed once the fat is opened, and of the palmar fascia over the ligament
SUTURES = (-12.6, -7.6, -2.6, 2.4, 7.4, 12.4)      # local z of the six interrupted sutures, distal to proximal
INJECT = (-.8, 14.2)                  # local (x, z) where the needle enters, at the proximal end of the incision line
_blood_rng = np.random.default_rng(44)
BLOOD_BEADS = [(float(z), float(side), float(r)) for z, side, r in zip(_blood_rng.uniform(-14., 14., 22), _blood_rng.choice([-1., 1.], 22), _blood_rng.uniform(.16, .40, 22))]


def to_hand(x, y, z, sline):
    """Hand coordinates of local field points (arrays), with sline a function of local z."""
    x, y, z = (np.asarray(v, float) for v in (x, y, z))
    return x + OX, sline(z) + y, z + OZ


# ------------------------------------------------------------------------------------------ the patch
def patch_grid():
    xi = np.arange(-11.6, 11.6 + 1e-9, .08)
    xo = np.linspace(11.9, RIM[0], 14)
    xs = np.concatenate([-xo[::-1], xi, xo])
    zi = np.arange(-19.6, 19.6 + 1e-9, .16)
    zo = np.linspace(20.0, RIM[1], 4)
    zs = np.concatenate([-zo[::-1], zi, zo])
    zs[np.argmin(np.abs(zs - P.ZC))] = P.ZC                     # one row lies exactly on the section plane: the cut face reads the wound's outline from it
    return xs, zs


def sample_surface(V, F, X, Z, ny_min=.15, N=None):
    """For points (X, Z) (any shape, hand mm), the highest triangle of the mesh (V, F quads) facing up (+Y) over each point: returns (Y, idx (..., 3), w (..., 3)),
    the height and the three vertex indices and barycentric weights, so any per-vertex quantity A is (A[idx] * w).sum(-1). Points no triangle covers get Y = nan."""
    X = np.asarray(X, float); Z = np.asarray(Z, float); shp = X.shape
    x = X.ravel(); z = Z.ravel()
    F = np.asarray(F)
    T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
    lo_x, hi_x, lo_z, hi_z = x.min() - 1, x.max() + 1, z.min() - 1, z.max() + 1
    A, B, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    inside = ((np.minimum(np.minimum(A[:, 0], B[:, 0]), C[:, 0]) < hi_x) & (np.maximum(np.maximum(A[:, 0], B[:, 0]), C[:, 0]) > lo_x)
              & (np.minimum(np.minimum(A[:, 2], B[:, 2]), C[:, 2]) < hi_z) & (np.maximum(np.maximum(A[:, 2], B[:, 2]), C[:, 2]) > lo_z))
    n = np.cross(B - A, C - A); up = n[:, 1] / np.maximum(np.linalg.norm(n, axis=1), 1e-12)
    keep = np.where(inside & (np.abs(up) > ny_min))[0]
    if N is not None:      # facing the palm side by the vertex normals (the winding of the source may run either way)
        keep = keep[N[T[keep]].mean(1)[:, 1] > ny_min]
    Y = np.full(x.shape, np.nan); I = np.zeros((len(x), 3), int); W = np.zeros((len(x), 3))
    order = np.argsort(x); xs = x[order]
    for t in keep:
        a, b, c = A[t], B[t], C[t]
        x0, x1 = min(a[0], b[0], c[0]), max(a[0], b[0], c[0])
        i0, i1 = np.searchsorted(xs, x0 - 1e-9), np.searchsorted(xs, x1 + 1e-9)
        if i1 <= i0: continue
        cand = order[i0:i1]; cz = z[cand]
        sel = cand[(cz >= min(a[2], b[2], c[2]) - 1e-9) & (cz <= max(a[2], b[2], c[2]) + 1e-9)]
        if not len(sel): continue
        d = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
        if abs(d) < 1e-12: continue
        px, pz = x[sel], z[sel]
        w0 = ((b[2] - c[2]) * (px - c[0]) + (c[0] - b[0]) * (pz - c[2])) / d
        w1 = ((c[2] - a[2]) * (px - c[0]) + (a[0] - c[0]) * (pz - c[2])) / d
        w2 = 1 - w0 - w1
        ok = (w0 >= -1e-7) & (w1 >= -1e-7) & (w2 >= -1e-7)
        sel, w0, w1, w2 = sel[ok], w0[ok], w1[ok], w2[ok]
        y = w0 * a[1] + w1 * b[1] + w2 * c[1]
        better = np.isnan(Y[sel]) | (y > Y[sel])
        s = sel[better]; Y[s] = y[better]; I[s] = T[t]; W[s] = np.stack([w0[better], w1[better], w2[better]], 1)
    return Y.reshape(shp), I.reshape(shp + (3,)), W.reshape(shp + (3,))


def smooth_line(zs, ys, sigma=3.):
    """ys(zs) smoothed with a Gaussian of `sigma` mm (zs need not be evenly spaced); returns a function of z."""
    zu = np.arange(zs.min(), zs.max() + 1e-9, .2); yu = np.interp(zu, zs, ys)
    r = int(3 * sigma / .2); k = np.exp(-.5 * (np.arange(-r, r + 1) * .2 / sigma) ** 2); k /= k.sum()
    ys2 = np.convolve(np.pad(yu, r, mode='edge'), k, 'valid')
    return lambda z: np.interp(np.asarray(z, float), zu, ys2)


def patch(V, F, N=None):
    """The wound patch resting on the hand (V, F the hand in hand mm): dict(xs, zs (local), X, Z (hand), Y0 (the hand's skin under each point), idx, w (to carry attributes
    across), sline (function of local z)). Rows are local z, columns local x."""
    xs, zs = patch_grid()
    Xl, Zl = np.meshgrid(xs, zs)
    X, Z = Xl + OX, Zl + OZ
    Y0, idx, w = sample_surface(V, F, X, Z, N=N)
    if np.isnan(Y0).any(): raise ValueError(f'{int(np.isnan(Y0).sum())} patch points lie over no palm-facing skin')
    Y0 = _soften(Y0, 2., 4.)              # the hand's facets (0.6 mm) smoothed away, as its smooth shading does
    mid = np.argmin(np.abs(xs))
    sline = smooth_line(zs, Y0[:, mid], 3.)
    return dict(xs=xs, zs=zs, X=X, Z=Z, Y0=Y0, idx=idx, w=w, sline=sline)


def _soften(A, sr, sc):
    """Gaussian blur in index space (rows sr, columns sc), edges held; the outermost ring is kept as it was, so the rim still meets the hand."""
    out = A.copy()
    for ax, sg in ((0, sr), (1, sc)):
        r = int(3 * sg) + 1; k = np.exp(-.5 * (np.arange(-r, r + 1) / sg) ** 2); k /= k.sum()
        out = np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, mode='edge'), k, 'valid'), ax, out)
    out[0], out[-1], out[:, 0], out[:, -1] = A[0], A[-1], A[:, 0], A[:, -1]
    return out


def dropped(V, F, N):
    """Faces of the hand that the patch replaces: middle inside DROP (local), on the palm side."""
    c = V[F].mean(1); n = N[F].mean(1)
    return (np.abs(c[:, 0] - OX) < DROP[0]) & (np.abs(c[:, 2] - OZ) < DROP[1]) & (n[:, 1] > .2)


def boundary_loop(F):
    """The edge loop (vertex indices in order) of the hole in the faces F: the edges used by one face only."""
    from collections import Counter
    cnt = Counter(); own = {}
    for f in F:
        for k in range(len(f)):
            a, b = int(f[k]), int(f[(k + 1) % len(f)]); e = (min(a, b), max(a, b)); cnt[e] += 1; own[e] = (a, b)
    nxt = {}
    for e, c in cnt.items():
        if c == 1: a, b = own[e]; nxt[a] = b
    start = next(iter(nxt)); loop = [start]
    while nxt[loop[-1]] != start: loop.append(nxt[loop[-1]])
    return loop


def perimeter(nr, nc):
    """Indices (into the row-major patch grid) of its outer ring, in order."""
    top = [c for c in range(nc)]; right = [r * nc + nc - 1 for r in range(1, nr)]
    bottom = [(nr - 1) * nc + c for c in range(nc - 2, -1, -1)]; left = [r * nc for r in range(nr - 2, 0, -1)]
    return top + right + bottom + left


def _walk(p):
    """A closed loop of 2D points round the origin: its order made counter-clockwise, started at the point nearest angle -pi, and its angle unwrapped along the loop and made
    non-decreasing (a jagged edge that steps back a little in angle does not reorder its points)."""
    area = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    order = np.arange(len(p)) if area > 0 else np.arange(len(p))[::-1]
    ang = np.arctan2(p[order, 1], p[order, 0]); k = int(np.argmin(ang)); order = np.roll(order, -k)
    u = np.unwrap(np.arctan2(p[order, 1], p[order, 0])); u = u - u[0] + np.arctan2(p[order[0], 1], p[order[0], 0])
    return order, np.maximum.accumulate(u)


def loft(a, b):
    """Triangles joining two closed loops of 2D points (a, b: (n, 2)) that go round the origin: both walked counter-clockwise in their own order (_walk), the next triangle
    advancing on the loop whose next point comes first in angle. Returns (m, 3) triangles of indices, a's as they are and b's offset by len(a)."""
    ia, A_ = _walk(a); ib, B_ = _walk(b)
    A_ = np.append(A_, A_[0] + math.tau); B_ = np.append(B_, B_[0] + math.tau)
    ia = np.append(ia, ia[0]); ib = np.append(ib, ib[0]) + len(a)
    i = j = 0; tris = []
    while i < len(a) or j < len(b):
        if j >= len(b) or (i < len(a) and A_[i + 1] <= B_[j + 1]):
            tris.append((ia[i], ia[i + 1], ib[j])); i += 1
        else:
            tris.append((ia[i], ib[j + 1], ib[j])); j += 1
    return np.array(tris)


def stitch(V, F, N, pt):
    """(kept hand faces, band triangles): the band in indices of [hand vertices, then the patch grid's], wound so its normals face the palm side like the skin round it."""
    F = np.asarray(F); keep = F[~dropped(V, F, N)]
    loop = np.array(boundary_loop(keep))
    nr, nc = pt['X'].shape; per = np.array(perimeter(nr, nc))
    a = np.stack([V[loop, 0] - OX, V[loop, 2] - OZ], 1)
    b = np.stack([pt['X'].ravel()[per] - OX, pt['Z'].ravel()[per] - OZ], 1)
    T = loft(a, b)
    idx = np.where(T < len(a), loop[np.minimum(T, len(a) - 1)], len(V) + per[np.clip(T - len(a), 0, len(per) - 1)])
    P_ = np.vstack([V, np.stack([pt['X'].ravel(), pt['Y0'].ravel(), pt['Z'].ravel()], 1)])
    n = np.cross(P_[idx[:, 1]] - P_[idx[:, 0]], P_[idx[:, 2]] - P_[idx[:, 0]])
    idx = np.where((n[:, 1] < 0)[:, None], idx[:, ::-1], idx)
    return keep, idx


# ------------------------------------------------------------------------------------------ the wound
def skin_half(z, open_):
    """Half-width of the skin opening along local z: a lens (an incision held open is widest at its middle and runs to a point at each end), irregular as cut skin is."""
    z = np.asarray(z, float); u = np.clip(1 - (z / P.Z_INC) ** 2, 0, 1)
    return P.W_SKIN * open_ * u ** .62 * (1 + .03 * np.sin(z * .55 + 1.) + .015 * np.sin(z * 1.3 + 2.))


def lobules(X, Z):
    """0-1: the fat's lobules, about 2.5 mm across, for the walls to bulge with."""
    return .5 + .5 * np.sin(X * 2.3 + 1.7 * np.sin(Z * 1.1)) * np.sin(Z * 2.1 + 1.3 * np.sin(X * 1.7 + .5))


def depth(X, Z, st):
    """Depth (mm) under the skin line of the wound's surface at local (X, Z) for the state st:
       cut_z    the blade's point along the line while the skin is cut (the skin is opened from Z_INC down to cut_z; above Z_INC + 1 nothing is cut)
       open     0 closed, ~.12 the skin cut and its edges just apart, 1 held wide by the retractors
       floor    depth of the bed: under the dermis (fat), FAT_FLOOR, FASCIA, then P.LIG_TOP on the ligament
       fcut_z, fgap   the palmar fascia divided from its proximal end down to fcut_z, its edges `fgap` mm apart (half-width)
       tip_z, gap     the ligament divided as palm.depth has it
       close    0-1 the edges brought back together for the sutures (the opening falls to a fine line)
       wheal    0-1 the bleb of local anaesthetic raised under the skin at INJECT (negative depth: the skin rises)"""
    X = np.asarray(X, float); Z = np.asarray(Z, float)
    o = st.get('open', 0.); cz = st.get('cut_z', P.Z_INC + 2)
    o_eff = o * (1 - st.get('close', 0.))
    # the skin is cut behind the blade: from the proximal end down to cut_z, tapering at the blade's point
    cutmask = sstep(cz - .6, cz + 1.2, Z) * (1 - sstep(P.Z_INC - .3, P.Z_INC + .9, Z)) * sstep(-P.Z_INC - .9, -P.Z_INC + .3, Z) if o > 0 else np.zeros_like(Z)
    ws = skin_half(Z, max(o_eff, 1e-4)) * cutmask
    wall = np.minimum(P.WALL, ws * .9 + .25)
    t_ = np.clip((ws - np.abs(X)) / wall, 0, 1); a = .4 * sstep(0, 1, t_) + .6 * t_
    a = np.where(ws > .03, a, 0.)
    floor = st.get('floor', 2.0) * np.clip(ws / .9, 0, 1) ** .5          # a fresh skin cut is a narrow slit as deep as the dermis and a little fat; it deepens as it is opened
    D = floor * a + .06 * np.sin(X * 2.3 + Z * .7) * a * (1 - a) * 4
    # A cut has a steep dermal lip, then rounded fat shoulders. A single ramp through
    # all layers looks like a painted anatomical diagram even with detailed textures.
    opened = sstep(.3, .9, o_eff) * cutmask
    inward = ws - np.abs(X)
    edge = 1.15 * sstep(0., .65, inward)
    shoulder = np.maximum(floor - 1.15, 0.) * sstep(.45, wall, inward)
    D = D * (1 - opened) + (edge + shoulder) * opened
    if floor.max() > 2.4 and o_eff > .3:
        bulges = np.zeros_like(D)
        rng = np.random.default_rng(23)
        for side in (-1, 1):
            for zc in np.linspace(-14.5, 14.5, 17) + rng.uniform(-.6, .6, 17):
                u = inward - rng.uniform(1.1, 3.5)
                q = (u / rng.uniform(.65, 1.3)) ** 2 + ((Z - zc) / rng.uniform(.65, 1.25)) ** 2
                bulges = np.maximum(bulges, rng.uniform(.35, .85) * np.maximum(1 - q, 0.) ** .65 * (X * side > 0))
        D -= bulges * opened * sstep(.75, 1.5, inward) * (1 - sstep(wall - .4, wall + .2, inward))
        # Before the fascia is exposed, the bed itself is lobulated fat. Bump alone
        # left a flat yellow sheet between otherwise rounded wound shoulders.
        fatbed = opened * sstep(2.3, 2.8, floor) * (1 - sstep(FASCIA - .55, FASCIA, floor)) * sstep(wall - .2, wall + .7, inward)
        if fatbed.max() > 0:
            lobes = np.zeros_like(D); rng = np.random.default_rng(91)
            for zc in np.linspace(-13.5, 13.5, 10):
                for xc in (-4.2, -1.4, 1.4, 4.2):
                    q = ((X - xc - rng.uniform(-.65, .65)) / rng.uniform(.85, 1.65)) ** 2
                    q += ((Z - zc - rng.uniform(-.75, .75)) / rng.uniform(1., 1.9)) ** 2
                    lobes += rng.uniform(.25, .55) * np.exp(-1.7 * q)
            D -= fatbed * lobes
    D = D - .32 * np.exp(-((np.abs(X) - ws - .55) / .65) ** 2) * cutmask * sstep(.3, .9, o_eff)      # the skin's cut edge rolled out a little by the retractors' pull, its thickness showing
    if st.get('close', 0.) > 0:      # the closing incision: a fine dark line where the edges meet, a hair's breadth deep
        line = np.exp(-(X / .10) ** 2) * cutmask * st['close'] * .35
        D = np.maximum(D, line)
    # the palmar fascia, divided along the line: its parted edges uncover the ligament beneath
    if st.get('fgap', 0.) > 0 and floor.max() > FASCIA - .3:
        zf = st.get('fcut_z', -P.Z_INC)
        fm = sstep(zf - .5, zf + 1.0, Z) * (Z < P.Z_LIG[1] + .5)
        fg = st['fgap'] * fm * (1 + .08 * np.sin(Z * 1.7 + .3) + .03 * np.sin(Z * 4.1))
        xl = P.xl_of(Z) - .4
        # As the dissection floor reaches the ligament this reveal must go to zero.
        # Adding the full fascia thickness again put the final bed at 6.5 mm, outside
        # the collagen-relief mask, leaving a flat board for the entire release.
        fdrop = np.maximum(P.LIG_TOP - floor, 0.) * sstep(0, 1, (fg - np.abs(X - xl)) / .35) * (fg > .05)
        D = D + fdrop * sstep(.8, 1., a)
    lig = sstep(P.LIG_TOP - 1.0, P.LIG_TOP - .1, D) * (D < P.LIG_TOP + .3)      # the bared ligament: its fibre bundles run across the wound as low ridges about 2 mm apart
    if not st.get('flat_lig'):
        # A shallow, irregular arch and overlapping transverse bundles, rather than
        # a level white board or a stack of evenly spaced ruled lines.
        arch = 1.8 * np.exp(-((X + .6) / 5.2) ** 2) * (.65 + .35 * np.cos(Z * .12))
        bundles = .24 * np.sin(Z * 2.5 + .65 * np.sin(Z * .63) + .28 * np.sin(X * .42))
        bundles += .08 * np.sin(Z * 8.3 + X * .15 + 1.2 * np.sin(Z * 1.1))
        D -= lig * (arch + bundles)
    if st.get('gap') is not None and st.get('tip_z') is not None and st.get('floor', 0.) >= P.LIG_TOP - .05:
        g = P.gap_of(Z, st); xl = P.xl_of(Z)
        gf = g * (1 + .035 * np.sin(Z * 2.1 + 1.3) + .015 * np.sin(Z * 3.4 + .4))      # frayed a little, not scalloped
        cut = sstep(0, 1, (gf - np.abs(X - xl)) / .30) * (g > .05) * a
        D = D * (1 - cut) + P.CANAL_FLOOR * cut
        for zk, thr in ((11.9, 1.0), (7.1, 1.9), (3.3, 2.6), (-1.6, 1.4), (-5.4, 3.0), (-10.2, 2.2)):
            b = np.exp(-((Z - zk) / .075) ** 2) * (np.abs(X - xl) < gf) * np.clip((thr - g) / .45, 0, 1) * (g > .3)
            D = D * (1 - b) + (P.LIG_TOP + .55 + .25 * np.sin(X * 4.1)) * b
    for (zs_, xe, xx), dn in zip(suture_points(), st.get('sutures', ())):      # each tied suture: two puncture dimples and the skin drawn up into a low ridge between them
        if dn <= 0: continue
        for xp in (xe, xx): D = D + .2 * dn * np.exp(-(((X - xp) / .45) ** 2 + ((Z - zs_) / .45) ** 2))
        D = D - .16 * dn * np.exp(-((Z - zs_) / .7) ** 2) * (1 - sstep(1.6, 2.6, np.abs(X)))
    wh = st.get('wheal', 0.)
    if wh > 0:
        r2 = ((X - INJECT[0]) / 5.5) ** 2 + ((Z - INJECT[1] + 2.5) / 7.0) ** 2
        D = D - 1.5 * wh * np.exp(-r2 ** 1.3)
    return D


def fascia_cover(D, st):
    """0-1: where the bed shows the palmar fascia (its depth, while it has not been taken aside)."""
    f = st.get('fascia', 0.)
    if f <= 0: return np.zeros_like(D)
    return f * np.exp(-((D - FASCIA) / .35) ** 2)


def nerve_profile(z, st):
    """(half-width, half-thickness) of the open view's nerve along local z: a plump cord; held by the ligament (`squeeze` 1) it is pinched to a waist under it (z within +-8) and
    swells just proximal of it, as a pressed median nerve does; relaxed (0) it rounds out."""
    z = np.asarray(z, float); q = st['squeeze']
    pinch = np.exp(-((z + 1.5) / 6.2) ** 2); bulge = np.exp(-((z - 11.5) / 5.0) ** 2)
    a = 2.55 * (1 + .20 * q * pinch + .10 * q * bulge)
    b = 1.60 * (1 - .36 * q * pinch + .38 * q * bulge)
    return a, b


# ------------------------------------------------------------------------------------------ the hand cut across
def section_outline(V, F, z):
    """The longest closed loop of the hand's surface cut by the plane hand z = z, as (n, 2) points (x, y) in order."""
    F = np.asarray(F); seg = {}
    zf = V[F, 2]
    hit = np.where((zf.min(1) < z) & (zf.max(1) > z))[0]
    pts = {}
    def cross(i, j):
        k = (min(i, j), max(i, j))
        if k not in pts:
            a, b = V[k[0]], V[k[1]]; t = (z - a[2]) / (b[2] - a[2]); pts[k] = (a + t * (b - a))[[0, 1]]
        return k
    adj = {}
    for f in hit:
        q = F[f]; ks = []
        for e in range(4):
            i, j = q[e], q[(e + 1) % 4]
            if (V[i, 2] - z) * (V[j, 2] - z) < 0: ks.append(cross(i, j))
        if len(ks) == 2:
            adj.setdefault(ks[0], []).append(ks[1]); adj.setdefault(ks[1], []).append(ks[0])
    loops = []; seen = set()
    for s in adj:
        if s in seen: continue
        loop = [s]; seen.add(s); prev = None; cur = s
        while True:
            nxt = [n for n in adj[cur] if n != prev and n not in seen]
            if not nxt: break
            prev, cur = cur, nxt[0]; loop.append(cur); seen.add(cur)
        loops.append(np.array([pts[k] for k in loop]))
    return max(loops, key=len)


def poly_sdf(X, Y, poly):
    """Signed distance (mm, negative inside) of points (X, Y) to the closed polygon poly (n, 2)."""
    X = np.asarray(X, float); Y = np.asarray(Y, float); shp = X.shape
    p = np.stack([X.ravel(), Y.ravel()], 1); out = np.empty(len(p)); inside = np.empty(len(p), bool)
    a = poly; b = np.roll(poly, -1, 0); ab = b - a; L2 = np.maximum((ab * ab).sum(1), 1e-12)
    for s in range(0, len(p), 4000):
        q = p[s:s + 4000, None, :]
        t = np.clip(((q - a) * ab).sum(-1) / L2, 0, 1)
        d = np.sqrt((((a + t[..., None] * ab) - q) ** 2).sum(-1)).min(1)
        ya, yb = a[:, 1], b[:, 1]
        c = ((ya > q[..., 1]) != (yb > q[..., 1])) & (q[..., 0] < (b[:, 0] - a[:, 0]) * (q[..., 1] - ya) / np.where(yb - ya == 0, 1e-12, yb - ya) + a[:, 0])
        inside[s:s + 4000] = c.sum(1) % 2 == 1; out[s:s + 4000] = d
    return np.where(inside, -out, out).reshape(shp)


def _ell(x, y, cx, cy, a, b, ang=0.):
    c, s = math.cos(ang), math.sin(ang); u = (x - cx) * c + (y - cy) * s; v = -(x - cx) * s + (y - cy) * c
    r = np.sqrt((u / a) ** 2 + (v / b) ** 2)
    return (r - 1.) * min(a, b) * (1 + .15 * (r < 1))


# The rest of the cut face, fitted to this hand (local x; hand y = SREF_C + local y). The hand is thicker here than palm.py's block, so the carpal bones sit lower and larger,
# the thenar mass fills the thumb side with the trapezium and the first metacarpal's base in it, and the extensor tendons lie under the back of the wrist.
BONES = [(0., -26.0, 8.6, 5.4), (-11.6, -21.6, 6.2, 5.6), (8.2, -24.0, 5.6, 5.0), (14.6, -20.4, 5.6, 5.6), (-6.0, -25.4, 5.0, 4.4), (-16.6, -23.2, 4.4, 5.0),
         (-11.4, -13.4, 2.2, 3.4), (12.4, -12.4, 2.6, 3.4), (23.6, -21.8, 6.0, 5.2), (30.6, -18.6, 4.6, 4.4)]
MUSCLES = [(19.0, -9.4, 7.0, 4.6, -12), (27.4, -11.0, 7.4, 6.4, 18), (-17.4, -9.8, 5.6, 3.8, 10), (-8.0, -33.0, 7.0, 2.4, 0), (8.0, -33.4, 7.0, 2.4, 0)]
VESSELS = [(-14.4, -4.6, 1.5, 1.4), (-16.8, -5.0, .9, .8), (12.2, -5.8, .85, .75), (-19.6, -6.0, .65, .6), (17.0, -3.8, .6, .6), (25.0, -4.6, .7, .6)]
EXTENSORS = [(-17.0, -36.0, 1.5, .85), (-11.0, -37.2, 1.6, .85), (-4.0, -37.6, 1.7, .9), (3.0, -37.6, 1.6, .85), (10.0, -37.2, 1.5, .85), (17.0, -36.0, 1.5, .85), (25.0, -32.0, 1.4, .8)]


def section(X, Y, st, outline=None, want=None):
    """Signed distances (negative inside, mm) of every structure on the hand's cut face at hand (X, Y) for the state st (palm.section's squeeze, rise, gap, round, glide).
    'out' is the hand's own outline (from `outline`, section_outline's loop) when given."""
    w = lambda *k: want is None or any(n in want for n in k)
    xl = np.asarray(X, float) - OX; yl = np.asarray(Y, float) - SREF_C
    canal = ('tcl', 'gapd', 'canal', 'ten', 'tid', 'tlx', 'tly', 'nrv', 'nlx', 'nly')
    out = P.section(xl, yl, st, want=tuple(k for k in canal if w(k))) if any(w(k) for k in canal) else {}
    out.pop('out', None)
    for k in ('bone', 'musc', 'ves', 'ext'): out.pop(k, None)
    if w('out') and outline is not None: out['out'] = poly_sdf(X, Y, outline)
    if w('bone'):
        d = np.full(xl.shape, 9.)
        for (x, y, a, b) in BONES: d = np.minimum(d, _ell(xl, yl, x, y, a, b))
        out['bone'] = d
    if w('musc'):
        d = np.full(xl.shape, 9.)
        for (x, y, a, b, ang) in MUSCLES: d = np.minimum(d, _ell(xl, yl, x, y, a, b, math.radians(ang)))
        out['musc'] = d
    if w('ves'):
        d = np.full(xl.shape, 9.)
        for (x, y, a, b) in VESSELS: d = np.minimum(d, _ell(xl, yl, x, y, a, b))
        out['ves'] = d
    if w('ext'):
        d = np.full(xl.shape, 9.)
        for (x, y, a, b) in EXTENSORS: d = np.minimum(d, _ell(xl, yl, x, y, a, b))
        out['ext'] = d
    return out


def cavity(X, Y, xs_hand, ys_surface):
    """Signed distance (negative in tissue) of the face points to the wound's surface where the section plane crosses it: the open wound cut across. xs_hand, ys_surface are
    the patch's row on the plane (hand x, hand y); outside that row there is no cavity."""
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    ys = np.interp(X, xs_hand, ys_surface)
    sl = np.gradient(ys_surface, xs_hand); s = np.interp(X, xs_hand, sl)
    d = (Y - ys) / np.sqrt(1 + s * s)
    return np.where((X > xs_hand[0]) & (X < xs_hand[-1]), d, -9.)


def section_cavity(X, Y, xs_hand, ys_surface, st):
    """Open the skin and roof while retaining the canal's cut face and nerve.

    The surgical bed is a view into the wound, not missing anatomy. Extending its
    hole through the canal erased tendon sections and showed a second nerve in
    the wet bed's reflection below the actual cut end.
    """
    d = section(X, Y, st, want=('canal', 'nrv'))
    return np.minimum.reduce([cavity(X, Y, xs_hand, ys_surface), d['canal'], d['nrv']])


# ------------------------------------------------------------------------------------------ the median nerve's skin
# The nerve's course seen through the palm, hand (x, z): from the wrist through the canal to the common digital nerves, then along the radial and ulnar sides of the thumb,
# index and middle fingers and the radial side of the ring finger (the palmar skin it supplies).
MEDIAN_TRUNK = [(-6.0, 40.), (-7.0, 20.), (-8.6, 4.), (-8.6, -12.), (-6.0, -30.)]
MEDIAN_BRANCHES = {
    'thumb': [(-6.0, -30.), (4.0, -36.), (22.0, -48.), (40.0, -62.), (58.0, -78.), (72.0, -92.), (84.0, -105.)],
    'index': [(-6.0, -30.), (4.0, -50.), (16.0, -80.), (24.0, -110.), (30.0, -140.), (34.0, -172.)],
    'middle': [(-6.0, -30.), (0.0, -55.), (5.0, -85.), (8.0, -120.), (9.5, -155.), (10.0, -186.)],
    'ring': [(-6.0, -30.), (-6.0, -60.), (-9.0, -95.), (-11.0, -130.), (-12.0, -170.)],
}


def _resample(pts, step=1.):
    pts = np.asarray(pts, float); seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(seg)])
    u = np.arange(0, s[-1] + 1e-9, step)
    return np.stack([np.interp(u, s, pts[:, 0]), np.interp(u, s, pts[:, 1])], 1), u


def median_paths():
    """{name: (points (n, 2) of hand (x, z), arc length from the wrist (n,))}: the trunk and its four branches, each branch's arc length continuing the trunk's."""
    trunk, s0 = _resample(MEDIAN_TRUNK)
    out = {'trunk': (trunk, s0)}
    for k, pts in MEDIAN_BRANCHES.items():
        p, s = _resample(pts); out[k] = (p, s + s0[-1])
    return out


def median_glow(V, N, width=1.5):
    """Per hand vertex on the palm-facing skin: (closeness 0-1 to the nerve's course seen through the skin, arc length from the wrist along it in mm)."""
    pal = N[:, 1] > .25
    best = np.full(len(V), 1e9); arc = np.zeros(len(V))
    q = V[:, [0, 2]]
    for name, (p, s) in median_paths().items():
        for k in range(0, len(V), 20000):
            d = np.linalg.norm(q[k:k + 20000, None, :] - p[None, :, :], axis=2); j = d.argmin(1); dm = d[np.arange(len(j)), j]
            better = dm < best[k:k + 20000]
            best[k:k + 20000] = np.where(better, dm, best[k:k + 20000]); arc[k:k + 20000] = np.where(better, s[j], arc[k:k + 20000])
    return np.exp(-(best / width) ** 2) * pal, arc


def numb_weight(V, N, digit, tips):
    """0-1 per hand vertex: the palmar skin of the thumb, index and middle fingers and the radial half of the ring finger, strongest over the last two phalanges (where
    the numbness and tingling are felt). digit is hand_geo's per-vertex digit index (0 thumb .. 4 little, -1 the palm); tips is {name: tip point}."""
    pal = sstep(.0, .4, N[:, 1])
    w = np.zeros(len(V))
    for k, name in enumerate(('thumb', 'index', 'middle', 'ring')):
        on = (digit == k) if k < 3 else (digit == 3) & (V[:, 0] > tips['tip_ring'][0])
        d = np.linalg.norm(V - tips['tip_' + name], axis=1)
        w = np.maximum(w, on * (1 - sstep(18., 45., d)))
    return w * pal


# ------------------------------------------------------------------------------------------ the sutures
def suture_points():
    """[(local z, entry x, exit x)] of the six interrupted sutures: each enters 2.4 mm to the thumb side of the line and comes out 2.4 mm to the little-finger side."""
    return [(z, 2.4, -2.4) for z in SUTURES]
