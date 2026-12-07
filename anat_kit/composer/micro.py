"""Inside Blender: the close work on the cortex, where a thread is a hair-fine line. A pial patch that conforms to the cortex mesh but is smooth and fine enough to be seen at four millimetres, with
pial vessels laid on it, a dimple under the needle; the electrode threads as rigid pieces that are lowered by the needle and stay; the needle; the glow of the pads and the pulses that run up the threads.

    patch(...)       the wet cortex surface in a window round the threads, with one shape key per thread (the dimple)
    vessels(...)     arteries and veins as ribbons on the patch, steering clear of the thread entries
    threads(...)     one tube and one set of gold contact pads per thread
    needle_mesh()    (v, f) of the fine needle in its guide tube, tip at the origin, running up +Z
    spikes_group()   node group whose values render.py sets each frame (pstate.PartState.drive)
Millimetres, the set's frame.
"""
import math

import bpy
import numpy as np
from mathutils import Vector

import dress

THREAD_RADIUS = .03      # warehouse/primitives.py THREAD_RADIUS
CONTACT_RADIUS = .07     # warehouse/primitives.py CONTACT_RADIUS


def blur(a, sigma):
    """Separable Gaussian blur of a 2-D array (sigma in samples)."""
    r = max(1, int(3 * sigma)); k = np.exp(-.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    pad = np.pad(a, r, mode='edge')
    pad = np.apply_along_axis(lambda m: np.convolve(m, k, mode='valid'), 0, pad)
    return np.apply_along_axis(lambda m: np.convolve(m, k, mode='valid'), 1, pad)


def patch(coll, name, hero_v, hero_f, centre, toward, right, up, half, step, material, entries, dimple_depth=.34, dimple_radius=.5):
    """A window of cortex surface: (2 half) mm square, `step` mm between vertices, lying a hair above the cortex mesh `hero` (never under it), smoothed so that the coarse facets of the mesh do not show.
    Returns (object, arrays) with arrays = dict(xs, heights, surface) for later placement. One shape key per entry presses a dimple of that depth under it."""
    surf = dress.Surface(hero_v, hero_f, toward); centre = np.asarray(centre, float); toward = np.asarray(toward, float); right = np.asarray(right, float); up = np.asarray(up, float)
    n = int(2 * half / step) + 1; xs = np.linspace(-half, half, n); T = np.full((n, n), np.nan)
    for i, x in enumerate(xs):
        for j, y in enumerate(xs):
            hit = surf.snap(centre + right * x + up * y)
            if hit is not None: T[i, j] = float((hit[0] - centre) @ toward)
    bad = np.isnan(T); T[bad] = np.nanmean(T)
    smooth = blur(T, .35 / step); X, Y = np.meshgrid(xs, xs, indexing='ij')
    edge = np.clip((half - np.maximum(np.abs(X), np.abs(Y))) / 3., 0, 1); lift = .012 + (dimple_depth + .06) * (3 * edge ** 2 - 2 * edge ** 3)      # clear of the mesh by more than a dimple is deep, so that the mesh never shows through one; it settles onto the mesh at the window's edge
    height = np.maximum(T, smooth) + lift
    v = centre + right * X[..., None] + up * Y[..., None] + toward * height[..., None]; v = v.reshape(-1, 3)
    idx = np.arange(n * n).reshape(n, n); a, b, c, d = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
    faces = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], faces.tolist()); me.update()
    for q in me.polygons: q.use_smooth = True
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob); me.materials.append(material)
    ob.shape_key_add(name='Basis')
    for k, e in enumerate(entries):
        ex, ey = float((np.asarray(e) - centre) @ right), float((np.asarray(e) - centre) @ up)
        r2 = ((X - ex) ** 2 + (Y - ey) ** 2).reshape(-1); push = dimple_depth * np.exp(-r2 / dimple_radius ** 2)
        sk = ob.shape_key_add(name=f'Dimple {k}'); co = v - toward * push[:, None]
        sk.data.foreach_set('co', co.ravel().astype('f'))
    return ob, dict(xs=xs, heights=height)


def vessels(coll, rng, surface, centre, right, up, toward, half, entries, artery_mat, vein_mat):
    """Pial arteries (bright, thin, branching) and veins (dusky, broader, few branches) as ribbons lying on `surface` (a dress.Surface of the patch), steering clear of the entries."""
    centre = np.asarray(centre, float); right = np.asarray(right, float); up = np.asarray(up, float)
    ent = [np.array([(np.asarray(e) - centre) @ right, (np.asarray(e) - centre) @ up]) for e in entries]
    made = []

    def lay(xy):
        hit = surface.snap(centre + right * xy[0] + up * xy[1])
        return (hit[0], hit[1]) if hit else (centre + right * xy[0] + up * xy[1], np.asarray(toward, float))

    def walk(start, theta, radius, length, mat, depth=0):
        pts = [np.array(start, float)]; step = .06 + .6 * radius; branch_at = rng.uniform(.8, 1.6)
        w = dress.wobble(int(length / step) + 4, rng, .09, 4); traveled = 0.
        for k in range(int(length / step)):
            theta += w[k]
            for e in ent:      # a thread goes in between the vessels: steer round the entry
                d = pts[-1] - e; dist = float(np.linalg.norm(d))
                if dist < .5: away = math.atan2(d[1], d[0]); delta = (away - theta + math.pi) % (2 * math.pi) - math.pi; theta += .35 * delta * (1 - dist / .5)
            pts.append(pts[-1] + step * np.array([math.cos(theta), math.sin(theta)])); traveled += step
            if abs(pts[-1][0]) > half - .5 or abs(pts[-1][1]) > half - .5: break
            if depth < 2 and traveled > branch_at and radius > .02 and rng.random() < .42:
                walk(pts[-1], theta + rng.choice([-1, 1]) * rng.uniform(.5, 1.0), radius * rng.uniform(.55, .72), length * .55, mat, depth + 1); branch_at = traveled + rng.uniform(.9, 1.8)
        if len(pts) < 4: return
        lifted = [lay(p) for p in pts]; P = np.array([p for p, _ in lifted]); N = np.array([n for _, n in lifted]); m = len(P)
        taper = np.concatenate([np.linspace(.7, 1., 4), np.ones(max(m - 8, 0)), np.linspace(1., .35, 4)])[:m] if m >= 8 else np.ones(m)
        widths = 2 * radius * taper * (1 + .08 * dress.wobble(m, rng, 1., 3)); heights = .8 * radius * taper
        ob = dress.ribbon(coll, 'Pial vessel', P + N * .003, N, widths, heights, mat); ob.modifiers.remove(ob.modifiers['Build']); made.append(ob)

    for k in range(3):      # arteries: from the edge across the window
        side = rng.integers(4); t = rng.uniform(-half * .8, half * .8)
        start = [(-half + .4, t), (half - .4, t), (t, -half + .4), (t, half - .4)][side]; theta = [0, math.pi, math.pi / 2, -math.pi / 2][side] + rng.uniform(-.5, .5)
        walk(start, theta, rng.uniform(.055, .075), half * 2.4, artery_mat)
    for k in range(1):
        side = rng.integers(4); t = rng.uniform(-half * .6, half * .6)
        start = [(-half + .4, t), (half - .4, t), (t, -half + .4), (t, half - .4)][side]; theta = [0, math.pi, math.pi / 2, -math.pi / 2][side] + rng.uniform(-.4, .4)
        walk(start, theta, rng.uniform(.075, .105), half * 3.6, vein_mat)
    return made


def chaikin(path, rounds=3):
    p = np.asarray(path, float)
    for _ in range(rounds):
        q = np.empty((2 * len(p) - 2, 3)); q[0::2] = .75 * p[:-1] + .25 * p[1:]; q[1::2] = .25 * p[:-1] + .75 * p[1:]
        p = np.vstack([p[:1], q, p[-1:]])
    return p


def tube_arrays(path, radius, sides=10):
    path = np.asarray(path, float); t = np.gradient(path, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-12
    ref = np.array([0, 0, 1.]) if abs(t[0, 2]) < .9 else np.array([1., 0, 0]); normal = np.cross(t[0], ref); normal /= np.linalg.norm(normal) + 1e-12
    rings = []
    for c, tt in zip(path, t):
        normal = normal - tt * (normal @ tt); normal /= np.linalg.norm(normal) + 1e-12; other = np.cross(tt, normal); ang = np.linspace(0, 2 * np.pi, sides, endpoint=False)
        rings.append(c + radius * (np.cos(ang)[:, None] * normal + np.sin(ang)[:, None] * other))
    v = np.concatenate(rings + [path[:1], path[-1:]]); f = []
    for i in range(len(path) - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides; f += [(a, a + sides, b), (b, a + sides, b + sides)]
    first, last = len(path) * sides, len(path) * sides + 1
    for k in range(sides):
        a, b = k, (k + 1) % sides; c, d = (len(path) - 1) * sides + k, (len(path) - 1) * sides + (k + 1) % sides; f += [(first, a, b), (last, d, c)]
    return v, np.array(f, int)


def sphere_arrays(centre, radius, rings=8, sides=14):
    lat = np.linspace(0, np.pi, rings + 2)[1:-1]; a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    v = [centre + [0, 0, radius]] + [centre + radius * np.array([np.sin(t) * np.cos(b), np.sin(t) * np.sin(b), np.cos(t)]) for t in lat for b in a] + [centre - [0, 0, radius]]
    f = [(0, 1 + (k + 1) % sides, 1 + k) for k in range(sides)]
    for r in range(rings - 1):
        for k in range(sides):
            i, j = 1 + r * sides + k, 1 + r * sides + (k + 1) % sides; f += [(i, j, i + sides), (j, j + sides, i + sides)]
    last = len(v) - 1; f += [(last, 1 + (rings - 1) * sides + k, 1 + (rings - 1) * sides + (k + 1) % sides) for k in range(sides)]
    return np.array(v), np.array(f, int)


def mesh_object(coll, name, v, f, material, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(v, float).tolist(), [], np.asarray(f, int).tolist()); me.update()
    for q in me.polygons: q.use_smooth = smooth
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob); me.materials.append(material); return ob


def threads(coll, data, draw, thread_mat, pad_mats):
    """[(thread object, pad object, path, entry)] for each thread in `data` (an npz of p{i}, b{i}): the tube follows the smoothed path, the pads are spheres of the contact radius; pads are children of the tube,
    so that moving the tube moves both."""
    out = []; i = 0
    while f'p{i}' in data:
        path = chaikin(data[f'p{i}'], 3); v, f = tube_arrays(path, THREAD_RADIUS * draw, 10)
        ob = mesh_object(coll, f'Electrode thread {i}', v, f, thread_mat)
        vs, fs, n = [], [], 0
        for c in data[f'b{i}']:
            sv, sf = sphere_arrays(np.asarray(c, float), CONTACT_RADIUS * draw); vs.append(sv); fs.append(sf + n); n += len(sv)
        pads = mesh_object(coll, f'Contact pads {i}', np.concatenate(vs), np.concatenate(fs), pad_mats[i % len(pad_mats)]); pads.parent = ob
        out.append((ob, pads, data[f'p{i}'], data[f'p{i}'][8])); i += 1
    return out


def lathe(profile, sides=24):
    """(v, f) of a body of revolution about +Z from (radius, z) pairs."""
    ang = np.linspace(0, 2 * np.pi, sides, endpoint=False); v = []
    for r, z in profile: v += [(r * math.cos(a), r * math.sin(a), z) for a in ang]
    f = []
    for i in range(len(profile) - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides; f += [(a, b, a + sides), (b, b + sides, a + sides)]
    return np.array(v, float), np.array(f, int)


def needle_mesh():
    """The fine needle of the insertion head in its guide tube, tip at the origin and running up +Z: 0.1 mm across over its working length (drawn at the scale of the threads), cut at a slant at the tip, widening
    to a guide tube above."""
    v, f = lathe([(0, 0), (.015, 0), (.05, .35), (.09, 1.4), (.09, 9.), (.2, 9.1), (.24, 9.6), (.4, 9.7), (.4, 16.), (0, 16.)], 28)
    return v, f


def spikes_group(count):
    """Values render.py sets each frame: p0..p{count-1} (how hard each thread's contacts are firing, 0..1), clock (seconds) and wave (how strongly pulses run up the threads, 0..1)."""
    g = bpy.data.node_groups.new('Spikes', 'ShaderNodeTree'); out = g.nodes.new('NodeGroupOutput')
    for name in [f'p{i}' for i in range(count)] + ['clock', 'wave']:
        g.interface.new_socket(name, in_out='OUTPUT', socket_type='NodeSocketFloat'); n = g.nodes.new('ShaderNodeValue'); n.name = name; n.label = name
        g.links.new(n.outputs[0], out.inputs[name])
    return g
