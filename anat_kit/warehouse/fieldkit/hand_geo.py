"""Geometry of the hand and forearm lying palm up, in numbers. No Blender import (hand.py turns it into a scene part).

Axes, millimetres: origin at the middle of the wrist on its mid-thickness, +X toward the thumb (to the right in the picture), +Y palmar (up, the way the palm faces), +Z toward the elbow (toward
the camera), so the fingertips lie toward -Z. A right hand.

The surface is the CC0 'Hand - Realistic' of the Human Base Meshes bundle (hand_base.json, see hand_source.py), its capped wrist end opened and continued as a forearm, subdivided (Catmull-Clark),
then posed (fingers drawn in toward the middle and curled the way a hand rests palm up) by linear blend skinning, then given the things a sculpt at that size does not have: joint bulges and
knuckles, the nail folds, the palmar and wrist creases, the cords of the wrist.

    build(levels=3)  -> dict(V, F, rest, attr, nails, landmarks, ...)  the dense surface (V posed, rest = the same vertices before posing), per-vertex attribute arrays, nail patches
    landmarks()      -> the named points (fingertips, thenar, creases, the incision line at the palm base), in the posed hand
"""
import json
import math
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
ORIGIN = np.array([1404.8 + 2., 11.3, 353.6])      # where the source object's wrist centre lies, so that the hand's own origin is the wrist
FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')


def sstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------------------------------ base mesh
def load_base():
    d = json.loads((HERE / 'hand_base.json').read_text())
    V = np.array(d['V'], float).reshape(-1, 3) / 100. - ORIGIN
    F = np.array(d['F']).reshape(-1, 4).tolist()
    return V, F


def open_cap(V, F, zcut=68.):
    """Drop the faces of the flat cap that closes the source at its wrist end; returns the remaining faces and the ring of vertices around the opening, in order."""
    keep = [f for f in F if V[f, 2].min() < zcut]
    edges = set()
    for f in keep:
        for i in range(len(f)): edges.add((f[i], f[(i + 1) % len(f)]))
    nxt = {a: b for (a, b) in edges if (b, a) not in edges}
    start = min(nxt); ring = [start]
    while nxt[ring[-1]] != start: ring.append(nxt[ring[-1]])
    return keep, ring


def forearm_scale(z):
    """Wrist to forearm: the section grows past the wrist, quickly at first (the muscle bellies), then slowly."""
    z = np.asarray(z, float)
    return 1 + .20 * sstep(14, 130, z) + .22 * sstep(60, 300, z)


def extend_forearm(V, F, ring, length=240., step=12.):
    """Continue the opened wrist ring `length` mm further toward the elbow, capped by one polygon far out of frame. Returns (V, F, rows) with the vertex rows of every ring."""
    V = [v for v in V]; ring = list(ring); R = len(ring)
    ctr0 = np.mean([V[i] for i in ring], 0)
    rel = np.array([V[i] - ctr0 for i in ring])
    rows = [ring]
    for r in range(1, int(round(length / step)) + 1):
        k = forearm_scale(ctr0[2] + r * step) / forearm_scale(ctr0[2])
        new = []
        for j in range(R):
            v = ctr0 + rel[j] * np.array([k, k, 1.]); v[2] += r * step
            V.append(v); new.append(len(V) - 1)
        rows.append(new)
    F = [list(f) for f in F]
    for a, b in zip(rows[:-1], rows[1:]):
        for j in range(R): F.append([a[j], b[j], b[(j + 1) % R], a[(j + 1) % R]])
    F.append(list(reversed(rows[-1])))
    return np.array(V), F, rows


def compact(V, F, keep=()):
    """Drop the vertices no face uses (the cap's interior); returns (V, F, remap) where remap[old] is the new index or -1."""
    used = np.zeros(len(V), bool)
    for f in F: used[f] = True
    for k in keep: used[k] = True
    remap = np.full(len(V), -1); remap[used] = np.arange(used.sum())
    return V[used], [[int(remap[i]) for i in f] for f in F], remap


# ------------------------------------------------------------------------------------------ subdivision
def subdivide(V, F, levels=1):
    """Catmull-Clark on a mesh of polygons (the boundary rule on open edges); every new face is a quad."""
    V = np.asarray(V, float)
    for _ in range(levels):
        nv = len(V); nf = len(F)
        fp = np.array([V[f].mean(0) for f in F])
        eface = {}
        for fi, f in enumerate(F):
            for i in range(len(f)):
                a, b = f[i], f[(i + 1) % len(f)]
                eface.setdefault((a, b) if a < b else (b, a), []).append(fi)
        ekeys = list(eface); eid = {k: i for i, k in enumerate(ekeys)}
        E = np.array(ekeys)
        mid = (V[E[:, 0]] + V[E[:, 1]]) / 2
        ep = mid.copy()
        for i, k in enumerate(ekeys):
            fs = eface[k]
            if len(fs) == 2: ep[i] = (V[k[0]] + V[k[1]] + fp[fs[0]] + fp[fs[1]]) / 4
        vf = [[] for _ in range(nv)]; ve = [[] for _ in range(nv)]
        for fi, f in enumerate(F):
            for v in f: vf[v].append(fi)
        for i, k in enumerate(ekeys): ve[k[0]].append(i); ve[k[1]].append(i)
        newV = V.copy()
        for v in range(nv):
            es = ve[v]; n = len(es)
            bnd = [e for e in es if len(eface[ekeys[e]]) == 1]
            if bnd:
                nb = [ekeys[e][0] if ekeys[e][1] == v else ekeys[e][1] for e in bnd]
                if len(nb) == 2: newV[v] = (6 * V[v] + V[nb[0]] + V[nb[1]]) / 8
            else:
                newV[v] = (fp[vf[v]].mean(0) + 2 * mid[es].mean(0) + (n - 3) * V[v]) / n
        V2 = np.vstack([newV, fp, ep]); fo = nv; eo = nv + nf
        G = []
        for fi, f in enumerate(F):
            m = len(f)
            for i in range(m):
                a, b, c = f[i - 1], f[i], f[(i + 1) % m]
                G.append([b, eo + eid[(b, c) if b < c else (c, b)], fo + fi, eo + eid[(a, b) if a < b else (b, a)]])
        V, F = V2, G
    return V, F


def vertex_normals(V, F):
    F = np.asarray(F)
    fn = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
    N = np.zeros_like(V)
    for k in range(4): np.add.at(N, F[:, k], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)


# ------------------------------------------------------------------------------------------ anatomy of the source mesh (measured on it; hand_geo coordinates, source millimetres)
# the sculpt's palm is long and its fingers short beside real hands (palm width ~ finger length, palm about 1.2 times as long as wide, measured on the CC0 photograph the skin detail comes from):
# every z is passed through this monotone map after the pose, shortening the palm and drawing the digits out
WEB_Z = -122.


def zwarp(z, k_palm=.86, k_dig=1.25):
    z = np.asarray(z, float); zw = 10. + (WEB_Z - 10.) * k_palm
    return np.where(z >= 10., z, np.where(z >= WEB_Z, 10. + (z - 10.) * k_palm, zw + (z - WEB_Z) * k_dig))


TEX = dict(x=(-70., 110.), z=(-240., 64.), ppm=8.)      # the skin-detail map's frame: x, z of the warped rest hand, pixels per millimetre
TILT = -3.5          # degrees about the X axis through the wrist (see build)
SCALE = .94          # the source is a large hand (215 mm from tip to the distal wrist crease); this brings it to a 200 mm adult hand

# centre lines of the digits, fingertip first, ending at the knuckle (x, y, z); the y of each is the middle of the finger's thickness
DIGITS = dict(
    thumb=[(90.3, 25.5, -108.), (78.5, 24.6, -100.), (65., 21.7, -84.), (56.6, 17.7, -68.4), (45., 13., -57.)],
    index=[(51.2, 13.5, -187.), (48., 4.3, -161.), (43.8, -1.9, -137.), (37.3, -1.1, -113.), (34.2, 0., -103.)],
    middle=[(16.7, 15., -202.), (15.1, 5.9, -176.), (12.8, -2.3, -152.), (10.4, -3.6, -128.), (9.8, -2., -106.)],
    ring=[(-13.9, 21., -192.), (-15.4, 10.3, -166.), (-15.8, .4, -142.), (-13.9, .1, -118.), (-13., 0., -107.)],
    pinky=[(-52.1, 21., -164.), (-48.7, 13.3, -138.), (-41.6, 8.5, -114.), (-38.5, 8.5, -104.)],
)
NAIL = dict(thumb=(13.5, 13.), index=(11.5, 11.), middle=(12., 11.5), ring=(11., 10.5), pinky=(9., 8.5))   # width, length of the plate, mm
# palmar creases (x, z) in the palm's plane
CREASES = dict(
    thenar=[(50., -74.), (36., -58.), (25., -38.), (16., -20.), (10., -4.), (7., 8.)],
    head=[(49., -77.), (30., -80.), (10., -82.), (-8., -85.), (-26., -91.), (-38., -98.)],
    heart=[(-44., -93.), (-30., -97.), (-12., -101.), (6., -104.), (22., -106.), (34., -104.)],
    wrist1=[(-27., 12.), (-14., 10.6), (0., 9.8), (14., 10.4), (29., 12.5)],
    wrist2=[(-26., 27.), (-14., 25.4), (0., 24.6), (14., 25.2), (28., 26.8)],
    wrist3=[(-20., 40.), (-8., 39.), (6., 38.6), (20., 39.6)],
)
CREASE_DEPTH = dict(thenar=1.15, head=.95, heart=.9, wrist1=.75, wrist2=.6, wrist3=.3)
CREASE_WIDTH = dict(thenar=.95, head=.9, heart=.85, wrist1=.8, wrist2=.7, wrist3=.7)
# the incision at the palm base: in line with the ring finger, from the distal wrist crease distally, ulnar to the thenar crease (clear of the one pole of the quad grid, at x = -6)
INCISION = dict(a=(-11., 6.), b=(-11.5, -33.), half_width=1.1)          # (x, z) of its proximal and distal ends
CLEAN = dict(x=(-22., -1.), z=(-48., 7.5))                              # the region round it kept free of creases and other features
VEINS = [[(6., 62.), (5., 40.), (3.5, 26.), (3., 12.), (3.6, 4.)], [(-9., 70.), (-7.5, 48.), (-6.4, 33.), (-9.5, 18.)], [(20., 72.), (16., 50.), (12., 36.), (9., 28.)]]


def digit_length(name):
    p = np.asarray(DIGITS[name]); return float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum())


def digit_coords(P, name):
    """(distance to the centre line, arc length from the fingertip along it) of points P for one digit."""
    d, arc, seg = polyline_dist(P, DIGITS[name])
    return d, arc


def digit_joints(name):
    """Distances from the fingertip of the DIP and PIP creases and the digital (knuckle) crease; the thumb has an interphalangeal and a metacarpophalangeal one."""
    L = digit_length(name)
    if name == 'thumb': return dict(dip=.36 * L, pip=None, mcp=.78 * L, L=L)
    return dict(dip=.27 * L, pip=.55 * L, mcp=.93 * L, L=L)


# ------------------------------------------------------------------------------------------ features on the dense surface
def gauss(d, w):
    return np.exp(-(np.asarray(d, float) / w) ** 2)


def box(x, z, xr, zr, soft=3.):
    f = lambda v, r: sstep(r[0] - soft, r[0] + soft * .25, v) * (1 - sstep(r[1] - soft * .25, r[1] + soft, v))
    return f(x, xr) * f(z, zr)


def wob(t, seed, amp=1.):
    return amp * (np.sin(t / 7.3 + seed) + .6 * np.sin(t / 3.1 + 2.1 * seed) + .3 * np.sin(t / 1.7 + 3.7 * seed)) / 1.9


def resample(pts, step=1.5, seed=0., amp=0.):
    """A polyline cut every `step` mm, each point moved sideways by a smooth wobble of up to `amp` mm (a skin line is never ruled)."""
    pts = np.asarray(pts, float); seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); L = seg.sum()
    t = np.arange(0, L + 1e-6, step); cum = np.concatenate([[0], np.cumsum(seg)])
    out = np.stack([np.interp(t, cum, pts[:, k]) for k in range(pts.shape[1])], 1)
    tang = np.gradient(out, axis=0); tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-9)
    nrm = np.stack([-tang[:, 1], tang[:, 0]], 1)
    return out + nrm * wob(t, seed, amp)[:, None], t, L


def polyline_dist(P, pts):
    """Distance from points P (n, k) to the polyline `pts` (m, k), the arc length of the foot of the nearest point from pts[0], and the index of that segment."""
    pts = np.asarray(pts, float)
    best = np.full(len(P), 1e9); arc = np.zeros(len(P)); seg = np.zeros(len(P), int); L0 = 0.
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]; ab = b - a; l = np.linalg.norm(ab)
        t = np.clip(((P - a) @ ab) / (l * l), 0, 1)
        d = np.linalg.norm(P - (a + t[:, None] * ab), axis=1)
        m = d < best; best[m] = d[m]; arc[m] = L0 + t[m] * l; seg[m] = i
        L0 += l
    return best, arc, seg


def polyline_dist2(P, pts):
    d, arc, _ = polyline_dist(np.asarray(P, float), np.asarray(pts, float))
    return d, arc


def palmar_mask(P, N):
    pm = sstep(-.25, .4, N[:, 1])
    d, arc, _ = polyline_dist(P, DIGITS['thumb']); near = 1 - sstep(10., 16., d)
    pal = np.array([-.62, .35, -.7]); pal /= np.linalg.norm(pal)
    return np.maximum(pm * (1 - near), near * sstep(-.1, .45, N @ pal))


def minor_creases(seed=11):
    """Short, shallow secondary lines of the palm and wrist that follow the major ones, at fixed places outside the clean region: [(points, depth)]."""
    rng = np.random.RandomState(seed); out = []
    rng2 = np.random.RandomState(5); extra = []
    anchors = extra + [(40., -64.), (30., -50.), (22., -30.), (14., -14.), (-8., -60.), (-24., -66.), (-30., -84.), (4., -92.), (-18., -88.), (24., -94.), (44., -88.), (-34., -52.), (-38., -76.),
               (18., 16.), (-12., 18.), (-4., 32.), (14., 31.), (-22., 32.), (24., 24.), (8., -48.), (16., -66.), (-22., -52.)]
    for (x, z) in anchors:
        if box(np.array([x]), np.array([z]), CLEAN['x'], CLEAN['z'], soft=4.)[0] > .01: continue
        ang = rng.uniform(-.45, .45) + (0. if z > -10 else rng.choice([0., 1.57], p=[.6, .4]))
        ln = rng.uniform(7., 15.); c, s = math.cos(ang), math.sin(ang)
        out.append(([(x - c * ln / 2, z - s * ln / 2), (x, z + rng.uniform(-1.2, 1.2)), (x + c * ln / 2, z + s * ln / 2)], rng.uniform(.14, .26)))
    return out


def nail_frame(name):
    """(centre on the centre line, u toward the tip, v across, w the nail's outward normal) in rest millimetres, and the plate's width and length."""
    pts = np.asarray(DIGITS[name]); u = pts[0] - pts[1]; u /= np.linalg.norm(u)
    w0 = np.array([.8, -.12, .58]) if name == 'thumb' else np.array([0., -1., 0.])
    w = w0 - u * (w0 @ u); w /= np.linalg.norm(w)
    v = np.cross(w, u); v /= np.linalg.norm(v)
    W, Ln = NAIL[name]
    c = pts[0] - u * (2.2 + Ln / 2)
    return c, u, v, w, W, Ln


def nail_sdf(P, name):
    c, u, v, w, W, Ln = nail_frame(name)
    r = P - c; a = r @ u; b = r @ v; h = r @ w
    q = ((np.abs(a) / (Ln / 2)) ** 4 + (np.abs(b) / (W / 2)) ** 4) ** .25 - 1
    return q * min(W, Ln) / 2, a, b, h


def features(P, N):
    """Displacement along the normal (mm) and per-vertex attribute arrays for the rest surface P (n, 3) with unit normals N."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    pm = palmar_mask(P, N)
    pfin = sstep(.3, .8, N[:, 1])                      # palmar side of a finger: creases end well before the sides
    n = len(P); disp = np.zeros(n); crease = np.zeros(n)
    clean = box(x, z, CLEAN['x'], CLEAN['z'])
    free = 1 - clean
    xy = np.stack([x, z], 1)
    # --- eminences, the cupped palm and its pads
    disp += pm * (4.6 * gauss(np.hypot((x - 40.) / 17., (z + 40.) / 24.), 1.) + 2.2 * gauss(np.hypot((x - 52.) / 9., (z + 62.) / 10.), 1.) - 1.6 * gauss(np.hypot((x - 2.) / 17., (z + 72.) / 16.), 1.)
                  + 3.8 * gauss(np.hypot((x + 28.) / 11., (z + 40.) / 24.), 1.))
    for nm in ('index', 'middle', 'ring', 'pinky'):
        mx, my, mz = DIGITS[nm][-1]
        disp += pm * 3.0 * gauss(np.hypot((x - mx) / 9., (z - (mz + 9.)) / 8.), 1.)
    # --- the wrist: cords of the long flexor tendons, the pisiform and scaphoid tubercle, the flexor bulk of the forearm
    wr = sstep(-8., 8., z) * pm
    cords = sum(a * gauss((x - cx - s * (z - 20.)) / sw, 1.) for a, cx, sw, s in ((.50, -1.5, 3.4, .0), (.45, 11., 3.0, .02), (.55, -14., 3.6, -.01)))
    disp += wr * cords * (1 - sstep(60., 120., z)) + wr * 3.0 * sstep(40., 150., z) * gauss(x / 20., 1.)
    disp += pm * (2.4 * gauss(np.hypot((x + 17.) / 3.4, (z - 5.) / 4.), 1.) + 1.6 * gauss(np.hypot((x - 18.) / 3.6, (z - 3.) / 4.4), 1.))
    # --- creases of the palm and wrist: wavering, uneven in depth, tapering at their ends
    lines = [(nm, pts, CREASE_DEPTH[nm], CREASE_WIDTH[nm]) for nm, pts in CREASES.items()]
    for k, (pts, dep) in enumerate(minor_creases()): lines.append(('minor%d' % k, pts, dep, .62))
    for k, (nm, pts, dep, wd) in enumerate(lines):
        poly, t, Ltot = resample(pts, 1.4, seed=1.7 * k + .4, amp=1.1 if nm in ('thenar', 'head', 'heart') else .6)
        d, arc = polyline_dist2(xy, poly)
        arc = arc * 1.4
        taper = sstep(0., 7., arc) * (1 - sstep(Ltot - 7., Ltot, arc))
        vary = .72 + .28 * np.sin(arc / 6.1 + 1.3 * k) * np.sin(arc / 2.7 + k)
        mask = pm if not nm.startswith('wrist') else sstep(-.5, .3, N[:, 1])
        c = gauss(d, wd * (.85 + .3 * np.sin(arc / 9. + k))) * taper * vary * mask
        crease += np.clip(c, 0, 1) * free
        disp -= dep * c * free
    # --- the digits: joint bulges, creases at the joints
    digit_id = np.full(n, -1); digit_d = np.full(n, 99.)
    for k, nm in enumerate(FINGERS):
        d, arc = digit_coords(P, nm); J = digit_joints(nm); L = J['L']
        on = (d < 11.5) & (arc > -3) & (arc < L - 1)
        m = on & (d < digit_d); digit_id[m] = k; digit_d[m] = d[m]
        w = (1 - sstep(9.5, 13., d)) * sstep(-3., 0., arc) * (1 - sstep(L - 3., L + 3., arc)); bulge = 0.
        if J['pip'] is not None:
            bulge = bulge + .5 * gauss(arc - J['pip'], 5.0) * (1 + .7 * (1 - pm))
            bulge = bulge - .35 * gauss(arc - (J['dip'] + J['pip']) / 2, 5.2)
        bulge = bulge + .32 * gauss(arc - J['dip'], 3.6) * (1 + .5 * (1 - pm))
        bulge = bulge + (2.0 if nm != 'thumb' else 1.7) * sstep(4., 12., arc) * (1 - sstep(.85 * L, L, arc)) + 1.3 * pm * gauss(arc - 9., 7.)                 # the digit is fuller than the sculpt's thin tube
        disp += w * bulge
        crs = []
        if J['pip'] is not None: crs += [(J['pip'] - 1.4, .3, .7), (J['pip'] + 1.5, .32, .7)]
        crs += [(J['dip'] + .4, .28, .7), (J['mcp'], .4, 1.0)]
        for j, (t0, dep, wd) in enumerate(crs):
            wav = np.sin(P[:, 0] * .9 + 2.1 * j + 3 * k) * .35                      # the line wanders across the finger, and breaks near its ends
            lat = (1 - sstep(5.5, 9.5, d)) * (.7 + .3 * np.sin(P[:, 0] * 1.3 + j + k))
            c = gauss(arc - t0 + wav, wd) * w * pfin * lat
            crease += c; disp -= dep * c
    crease = np.clip(crease, 0, 1)
    # --- dorsal knuckles (the heads of the metacarpals)
    for nm in ('index', 'middle', 'ring', 'pinky'):
        mx, my, mz = DIGITS[nm][-1]
        disp += (1 - pm) * sstep(.1, .6, -N[:, 1]) * 1.9 * gauss(np.hypot((x - mx) / 7.5, (z - (mz + 3.)) / 7.), 1.)
    # --- the nails sit in a fold: the bed is recessed, a ridge of skin runs round the plate's edge
    for k, nm in enumerate(FINGERS):
        sdf, a, b, h = nail_sdf(P, nm); c, u, v, w, W, Ln = nail_frame(nm)
        dors = (N @ w > .25) & (digit_id == k)
        disp += dors * (-.45 * (1 - sstep(-1.2, .3, sdf)) + .35 * gauss((sdf - 1.1) / 1.0, 1.) * (sdf > 0))
        crease += dors * .55 * gauss((sdf - .25) / .5, 1.) * (a > -Ln / 2 + .5)
    crease = np.clip(crease, 0, 1)
    # --- veins of the volar wrist and forearm
    vein = np.zeros(n)
    for j, pts in enumerate(VEINS):
        poly, t, Lv = resample(pts, 2., seed=j * 2.3, amp=1.4)
        d, arc = polyline_dist2(xy, poly); arc = arc * 2.
        vein = np.maximum(vein, gauss(d, .95) * sstep(0., 8., arc) * (1 - sstep(60., 82., arc)) * (.65 + .35 * np.sin(arc / 5. + j) ** 2))
    vein *= sstep(0., .5, N[:, 1])
    disp += .18 * vein
    flush = np.zeros(n)
    for k, nm in enumerate(FINGERS):
        d, arc = digit_coords(P, nm); J = digit_joints(nm)
        on = (1 - sstep(9.5, 13., d)) * (arc > -3)
        flush += on * (.75 * gauss(arc - 5., 9.) + (.45 * gauss(arc - J['pip'], 5.) if J['pip'] is not None else 0) + .3 * gauss(arc - J['dip'], 3.5))
    flush += pm * (.35 * gauss(np.hypot((x - 38.) / 17., (z + 30.) / 24.), 1.) + .4 * gauss(np.hypot((x + 32.) / 9., (z + 38.) / 22.), 1.)) + (1 - pm) * .3 * gauss(np.hypot((x - 20.) / 40., (z + 95.) / 12.), 1.)
    attrs = dict(flush=np.clip(flush, 0, 1), plantar=.2 * pm, crease=crease, vein=vein, palmar=pm, digit=digit_id.astype(float), incision=incision_weight(x, z) * pm)
    return disp, attrs


def incision_weight(x, z):
    """1 on the incision's line, falling to 0 over 2.5 mm either side and 3 mm past its ends."""
    (ax, az), (bx, bz) = INCISION['a'], INCISION['b']
    d, arc = polyline_dist2(np.stack([x, z], 1), [(ax, az), (bx, bz)])
    L = math.hypot(ax - bx, az - bz)
    return (1 - sstep(INCISION['half_width'], INCISION['half_width'] + 2.5, d)) * sstep(-3., 0., arc) * (1 - sstep(L, L + 3., arc))


# ------------------------------------------------------------------------------------------ pose
# how the hand rests palm up, against the sculpt's own pose: fingers brought a little together and curled further (degrees: MCP, PIP, DIP flexion; turn about Y at the knuckle, + toward the thumb)
POSE = dict(index=((3., 2., 1.), -9.), middle=((5., 2., 1.), -3.5), ring=((7., 3., 1.), -1.), pinky=((9., 4., 2.), 9.), thumb=((0., 0., 0.), -13.))


def polyline_point(pts, t):
    pts = np.asarray(pts, float); seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); cum = np.concatenate([[0], np.cumsum(seg)])
    return np.array([np.interp(t, cum, pts[:, k]) for k in range(3)])


def _rot(p, J, axis, ang):
    """Rotate points p (n, 3) about the line through J along the unit axis by angles ang (n,) (Rodrigues)."""
    r = p - J; c = np.cos(ang)[:, None]; s = np.sin(ang)[:, None]
    return J + r * c + np.cross(axis, r) * s + axis * ((r @ axis)[:, None]) * (1 - c)


def pose(P, amount=1.):
    """The resting pose, as a smooth bend of each digit about its joints, on any points P (n, 3) in rest coordinates; the joints blend over a few millimetres, the web between digits takes the mean."""
    acc = np.zeros_like(P); wsum = np.zeros(len(P)); Y = np.array([0., 1., 0.])
    for nm, ((f1, f2, f3), adduct) in POSE.items():
        pts = np.asarray(DIGITS[nm]); J = digit_joints(nm); L = J['L']
        d, arc = digit_coords(P, nm)
        R = 21. if nm == 'thumb' else 16.
        mem = (1 - sstep(R - 3.5, R, d)) * (arc > -4.)
        dvec = pts[0] - pts[-1]; dvec[1] = 0.; dvec /= np.linalg.norm(dvec)
        steps = []
        if nm == 'thumb': steps = [(J['mcp'], 0., adduct, 6., 10.)]
        else: steps = [(L, f1, adduct, 8., 2.), (J['pip'], f2, 0., 4., 4.), (J['dip'], f3, 0., 3., 3.)]
        p = P.copy(); joints = [polyline_point(pts, t) for (t, *_r) in steps]; dv = dvec.copy()
        for i, (t, flex, turn, lo, hi) in enumerate(steps):
            w = (1 - sstep(t - lo, t + hi, arc)) * amount
            if turn:
                ang = np.radians(turn) * w
                # about -Y by +ang: the direction angle atan2(x, -z) grows by ang
                p = _rot(p, joints[i], np.array([0., -1., 0.]), ang)
                for k in range(i + 1, len(joints)): joints[k] = _rot(joints[k][None], joints[i], np.array([0., -1., 0.]), np.array([np.radians(turn) * amount]))[0]
                ax_ang = math.atan2(dv[0], -dv[2]) + np.radians(turn) * amount; dv = np.array([math.sin(ax_ang), 0., -math.cos(ax_ang)])
            if flex:
                axis = np.cross(dv, Y); axis /= np.linalg.norm(axis); ang = np.radians(flex) * w
                p = _rot(p, joints[i], axis, ang)
                for k in range(i + 1, len(joints)): joints[k] = _rot(joints[k][None], joints[i], axis, np.array([np.radians(flex) * amount]))[0]
        if nm == 'thumb':                                  # a longer thumb: everything past the knuckle slides out along the thumb's own axis
            ax = pts[0] - pts[-1]; ax /= np.linalg.norm(ax); p = p + ax * 17. * amount * (1 - sstep(J['mcp'] - 8, J['mcp'] + 8, arc))[:, None]
        acc += mem[:, None] * (p - P); wsum += mem
    return P + acc / np.maximum(1., wsum)[:, None]


# ------------------------------------------------------------------------------------------ the whole surface
def skin_y(P, N, x, z, r=1.4, side=1.):
    """Height of the skin (side = +1 palmar, -1 dorsal) at (x, z): the outermost of the vertices of that side within r mm."""
    m = (np.abs(P[:, 0] - x) < r) & (np.abs(P[:, 2] - z) < r) & (N[:, 1] * side > .2)
    if not m.any(): m = (np.abs(P[:, 0] - x) < 3 * r) & (np.abs(P[:, 2] - z) < 3 * r)
    return float(P[m, 1].max() if side > 0 else P[m, 1].min())


def make_nail(P, N, name, own):
    """The nail plate of one digit: a squircle of the plate's width and length laid on the skin (found along the nail's normal), 0.35 mm thick, closed at its edge. Returns dict(V, F, attr, frame)."""
    c, u, v, w, W, Ln = nail_frame(name)
    sdf, a, b, h = nail_sdf(P, name)
    cand = own & (np.abs(a) < Ln / 2 + 5) & (np.abs(b) < W / 2 + 5) & (N @ w > -.1)
    Pc = P[cand]; ac, bc, hc = a[cand], b[cand], h[cand]
    nu, nv = 26, 22
    s = np.linspace(-1, 1, nu); t = np.linspace(-1, 1, nv)
    S_, T_ = np.meshgrid(s, t, indexing='ij')
    nn = (np.abs(S_) ** 4 + np.abs(T_) ** 4) ** .25
    f = np.where(nn > 1e-9, np.maximum(np.abs(S_), np.abs(T_)) / np.maximum(nn, 1e-9), 1.)
    A = S_ * f * Ln / 2 * .98; B = T_ * f * W / 2 * .98
    Hh = np.zeros_like(A)
    for i in range(nu):
        for j in range(nv):
            m = (np.abs(ac - A[i, j]) < .55) & (np.abs(bc - B[i, j]) < .55)
            Hh[i, j] = np.sort(hc[m])[-3:].mean() if m.sum() >= 3 else np.nan
    if np.isnan(Hh).any():
        good = ~np.isnan(Hh); Hh[~good] = np.interp(np.flatnonzero(~good), np.flatnonzero(good), Hh[good])
    for _ in range(2):
        Hp = np.pad(Hh, 1, mode='edge'); Hh = (Hp[1:-1, 1:-1] * 4 + Hp[:-2, 1:-1] + Hp[2:, 1:-1] + Hp[1:-1, :-2] + Hp[1:-1, 2:]) / 8
    top = c + A[..., None] * u + B[..., None] * v + (Hh + .08)[..., None] * w
    bot = c + A[..., None] * u + B[..., None] * v + (Hh - .30)[..., None] * w
    Vn = np.concatenate([top.reshape(-1, 3), bot.reshape(-1, 3)]); nt = nu * nv
    idx = np.arange(nt).reshape(nu, nv)
    quads = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    top_f = quads                                   # wound so that the normal points along +w ... checked below
    bot_f = quads[:, ::-1] + nt
    ring = np.concatenate([idx[0, :-1], idx[:-1, -1], idx[-1, :0:-1], idx[:0:-1, 0]])
    edge = np.stack([ring, np.roll(ring, -1), np.roll(ring, -1) + nt, ring + nt], -1)
    F = np.concatenate([top_f, bot_f, edge])
    fn = np.cross(Vn[F[:, 2]] - Vn[F[:, 0]], Vn[F[:, 3]] - Vn[F[:, 1]])
    if (fn[:len(top_f)] @ w).mean() < 0: F = np.concatenate([top_f[:, ::-1], bot_f[:, ::-1], edge[:, ::-1]])
    af = np.concatenate([(S_ * f).ravel(), (S_ * f).ravel()]); bf = np.concatenate([(T_ * f).ravel(), (T_ * f).ravel()])
    edge_b = -.62 + .22 * bf ** 2
    lun = 1 - sstep(edge_b - .07, edge_b + .07, af)
    free = sstep(.80, .93, af)
    return dict(V=Vn, F=F, attr=dict(lun=lun, free=free), frame=dict(c=c, u=u, v=v, w=w, W=W, L=Ln))


def build(levels=3, scale=SCALE):
    """The hand and forearm as arrays, millimetres: dict(V posed vertices, rest, F quads (n, 4), N normals, attr {name: (n,)}, landmarks, nails)."""
    V, F = load_base(); F, ring = open_cap(V, F); V, F, rm = compact(V, F, ring); ring = [int(rm[i]) for i in ring]
    V, F, rows = extend_forearm(V, F, ring)
    V, F = subdivide(V, F, levels)
    F = np.array(F)
    N = vertex_normals(V, F)
    disp, attr = features(V, N)
    rest = V.copy()
    Pd = V + N * disp[:, None]
    Nd = vertex_normals(Pd, F)
    nails = [make_nail(Pd, Nd, nm, attr['digit'] == k) for k, nm in enumerate(FINGERS)]
    P = pose(Pd)
    lm = landmarks(dict(attr=attr, scale=scale), P, vertex_normals(P, F))
    wz = lambda z: zwarp(np.asarray(z) / scale) * scale
    lm = {k: (np.array([v[0], v[1], float(wz(v[2]))]) if v.shape == (3,) else (wz(v) if k == 'clean_z' else v)) for k, v in lm.items()}
    P = P.copy(); P[:, 2] = zwarp(P[:, 2])
    N2 = vertex_normals(P, F)
    # the whole hand tilted a little about the wrist, so that the forearm and the palm's heel both lie on the drape
    c, s_ = math.cos(math.radians(TILT)), math.sin(math.radians(TILT)); T = np.array([[1, 0, 0], [0, c, -s_], [0, s_, c]])
    P = P @ T.T; N2 = N2 @ T.T
    lm = {k: ((v @ T.T) if v.shape == (3,) else v) for k, v in lm.items()}
    for nl in nails:
        q = pose(nl['V']); q[:, 2] = zwarp(q[:, 2]); nl['V'] = (q @ T.T) * scale
    for k in ('incision_a', 'incision_b', 'incision_mid', 'thenar', 'hypothenar', 'palm_centre', 'wrist_crease_distal', 'wrist_crease_proximal'):      # heights re-read on the finished surface
        q = lm[k]; m = (np.abs(P[:, 0] * scale - q[0]) < 1.6) & (np.abs(P[:, 2] * scale - q[2]) < 1.6) & (N2[:, 1] > .5)
        if m.any(): lm[k] = np.array([q[0], float(P[m, 1].max() * scale), q[2]])
    uvw = np.stack([rest[:, 0], zwarp(rest[:, 2])], 1)
    out = dict(V=P * scale, rest=rest * scale, uvmm=uvw, F=F, N=N2, attr=attr, nails=nails, scale=scale, levels=levels, landmarks=lm, tilt=TILT)
    return out


def landmarks(g, P=None, N=None):
    """Named points of the posed hand in output millimetres (g is build()'s dict; P, N in source millimetres, given when the caller has them)."""
    s = g['scale']
    if P is None: P = g['V'] / s; N = g['N']
    lm = {}
    for k, nm in enumerate(FINGERS):
        pp = pose(np.asarray(DIGITS[nm])); u = pp[0] - pp[1]; u /= np.linalg.norm(u)
        m = np.where(g['attr']['digit'] == k)[0]
        i = m[np.argmax((P[m] - pp[0]) @ u)]
        lm['tip_' + nm] = P[i] * s
    ys = lambda x, z, side=1.: skin_y(P, N, x, z, side=side)
    lm['thenar'] = np.array([38., ys(38., -34.), -34.]) * s
    lm['hypothenar'] = np.array([-30., ys(-30., -42.), -42.]) * s
    lm['palm_centre'] = np.array([2., ys(2., -70.), -70.]) * s
    lm['wrist_crease_distal'] = np.array([0., ys(0., CREASES['wrist1'][2][1]), CREASES['wrist1'][2][1]]) * s
    lm['wrist_crease_proximal'] = np.array([0., ys(0., CREASES['wrist2'][2][1]), CREASES['wrist2'][2][1]]) * s
    (ax, az), (bx, bz) = INCISION['a'], INCISION['b']
    lm['incision_a'] = np.array([ax, ys(ax, az), az]) * s
    lm['incision_b'] = np.array([bx, ys(bx, bz), bz]) * s
    lm['incision_mid'] = (lm['incision_a'] + lm['incision_b']) / 2
    lm['incision_mid'][1] = ys((ax + bx) / 2, (az + bz) / 2) * s
    lm['clean_x'] = np.array(CLEAN['x']) * s; lm['clean_z'] = np.array(CLEAN['z']) * s
    return lm


# ------------------------------------------------------------------------------------------ the incision at the palm base
def incision_frame(g):
    """Origin (the proximal end), unit direction along the line and unit direction across it (both in the XZ plane, which the palm's skin lies close to here), the length (mm)."""
    lm = g['landmarks']; a = lm['incision_a']; b = lm['incision_b']
    t = np.array([b[0] - a[0], 0., b[2] - a[2]]); L = float(np.linalg.norm(t)); t /= L
    n = np.array([-t[2], 0., t[0]])
    return a, t, n, L


def zone_mask(V, g, margin=0.):
    """Vertices in the clean region round the incision (the rectangle CLEAN, in output millimetres, grown by `margin`)."""
    s = g['scale']; zx = g['landmarks']['clean_x']; zz = g['landmarks']['clean_z']
    return (V[:, 0] > zx[0] - margin) & (V[:, 0] < zx[1] + margin) & (V[:, 2] > zz[0] - margin) & (V[:, 2] < zz[1] + margin) & (g['N'][:, 1] > .5)


def incise(V, g, opening=1.6, depth=3.0):
    """A plain first cut for the later operation: the skin along the incision line pressed into a groove `depth` mm deep, its two edges drawn `opening` mm apart (V in output mm, returns a
    moved copy). Only vertices within 6 mm of the line move; the rest of the hand is untouched. The wound itself (layers under the skin) is the operation's to write."""
    a, t, n, L = incision_frame(g)
    r = V - a; u = r @ t; d = r @ n
    near = (np.abs(d) < 6.) & (u > -3.) & (u < L + 3.) & (g['N'][:, 1] > .3)
    taper = sstep(-3., 1.5, u) * (1 - sstep(L - 1.5, L + 3., u))
    ad = np.abs(d)
    groove = depth * (1 - sstep(opening / 2, opening / 2 + 2.2, ad)) * taper * near
    spread = np.sign(d) * (opening / 2) * (1 - sstep(0., 4., ad)) * taper * near
    W = V.copy()
    W[:, 1] -= groove
    W += spread[:, None] * n[None, :]
    return W
