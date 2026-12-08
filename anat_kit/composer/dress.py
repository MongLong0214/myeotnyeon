"""Inside Blender: what a part_set scene lays on its tissue that no field can hold, drawn as curves and small meshes (millimetres, the set's frame).

    Surface(v, f, toward)           where a line from the camera side first meets a mesh: snap(p) -> (point, normal)
    tube(coll, name, pts, radii, material)   a bevelled curve; its bevel_factor_end grows it along its length
    bleed_*                         wet blood at a cut: a glossy film hugging the lip of the cut, a few irregular runs that follow gravity over the skin, a pool where they gather

Blood here is a film, not beads: one continuous glossy tube along the edge (radius 0.25-0.55 mm, thicker where it gathers), runs that wander and end in a drop, and a flat pool on the low side.
"""
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


class Surface:
    def __init__(self, v, f, toward):
        self.t = Vector(toward).normalized()
        self.tree = BVHTree.FromPolygons([tuple(map(float, p)) for p in v], [tuple(map(int, t)) for t in f])

    def snap(self, p, lift=0.):
        """(point on the mesh straight under p as the camera sees it, its normal), or None."""
        p = Vector(p); hit, n, _, _ = self.tree.ray_cast(p + self.t * 60., -self.t, 200.)
        if hit is None: return None
        return np.array(hit + n * lift), np.array(n)


def tube(coll, name, pts, radii, material, resolution=2):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.resolution_u = 2; cu.bevel_depth = 1.; cu.bevel_resolution = resolution; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1); sp.use_smooth = True
    for i, (p, r) in enumerate(zip(pts, radii)):
        sp.points[i].co = (float(p[0]), float(p[1]), float(p[2]), 1.); sp.points[i].radius = float(r)
    ob = bpy.data.objects.new(name, cu); coll.objects.link(ob); cu.materials.append(material)
    return ob


def wobble(n, rng, scale=1., smooth=4):
    """n values of smooth noise in -1..1."""
    raw = rng.normal(size=n + 2 * smooth); k = np.hanning(2 * smooth + 1); k /= k.sum()
    out = np.convolve(raw, k, mode='same')[smooth:-smooth]; return np.clip(out / (out.std() + 1e-9) * scale, -2.2 * scale, 2.2 * scale)


CROSS_X = np.array([-1., -.66, -.33, 0., .33, .66, 1.]); CROSS_H = np.array([0., .5, .85, 1., .85, .5, 0.])


def ribbon(coll, name, pts, normals, widths, heights, material, duration=100):
    """A flat wet smear laid on a surface: along `pts` (normals: the surface's), `widths` across and `heights` high at the middle, domed across like a drop that has spread. Its faces are in order
    along the path, so a Build modifier shows it growing from its first point; grow() sets how far it has got."""
    pts = np.asarray(pts, float); n = len(pts); nrm = np.asarray(normals, float); nrm = nrm / (np.linalg.norm(nrm, axis=1)[:, None] + 1e-9)
    tang = np.gradient(pts, axis=0); tang = tang / (np.linalg.norm(tang, axis=1)[:, None] + 1e-9); side = np.cross(tang, nrm); side = side / (np.linalg.norm(side, axis=1)[:, None] + 1e-9)
    verts = [pts[i] + side[i] * widths[i] / 2 * x + nrm[i] * heights[i] * h for i in range(n) for x, h in zip(CROSS_X, CROSS_H)]
    m = len(CROSS_X); faces = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in verts], [], faces); me.update()
    for q in me.polygons: q.use_smooth = True
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob); me.materials.append(material)
    mod = ob.modifiers.new('Build', 'BUILD'); mod.frame_duration = duration; mod.frame_start = 0; ob['build_duration'] = duration
    return ob


def grow(ob, frame, fraction):
    """Key how much of a ribbon is shown on `frame` (its Build modifier shows faces in order from frame_start over frame_duration frames)."""
    mod = ob.modifiers['Build']; mod.frame_start = int(round(frame - fraction * ob['build_duration'])) if fraction < 1. else int(frame - ob['build_duration'] - 1)
    ob.keyframe_insert(data_path='modifiers["Build"].frame_start', frame=frame)


def puddle(coll, name, centre, skin, ax, bx, rx, ry, height, rng, material, rings=5, sides=28):
    """A flat irregular pool lying on the skin around `centre` (an ellipse of semi-axes rx along ax and ry along bx, a ragged outline, domed in the middle). The object sits at `centre`; scale it to grow."""
    c = np.asarray(centre, float); verts = [c - c]; faces = []
    edge = 1 + wobble(sides, rng, .16, 3)
    for k in range(1, rings + 1):
        for i in range(sides):
            th = 2 * math.pi * i / sides; r = k / rings * edge[i]; q = c + (rx * math.cos(th) * np.asarray(ax) + ry * math.sin(th) * np.asarray(bx)) * r
            hit = skin.snap(q, lift=0.); base = hit[0] if hit else q; n_ = hit[1] if hit else np.array(skin.t)
            verts.append(base + n_ * height * max(0., 1 - (k / rings) ** 2) ** .7 * (1 + .1 * edge[i]) - c)
    for i in range(sides): faces.append((0, 1 + i, 1 + (i + 1) % sides))
    for k in range(1, rings):
        for i in range(sides):
            a_, b_ = 1 + (k - 1) * sides + i, 1 + (k - 1) * sides + (i + 1) % sides; faces.append((a_, a_ + sides, b_ + sides)); faces.append((a_, b_ + sides, b_))
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in verts], [], faces); me.update()
    for q in me.polygons: q.use_smooth = True
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob); me.materials.append(material); ob.location = Vector(c)
    return ob


def lips(skin, a, rng, count=60):
    """Both lips of an incision at its final width: ([points left], [points right]) snapped to the intact skin, along the cut from its start. a: the action's dict (at, axis, into, params)."""
    from_ = np.array(a['at'], float); axis = np.array(a['axis'], float); into = np.array(a['into'], float); side = np.cross(axis, into); side /= np.linalg.norm(side)
    p = a['params']; L = float(p.get('length_mm', 22)); gap = float(p.get('gap_mm', 2)); out = ([], []); nrm = ([], [])
    for k in range(count):
        y = (k + .5) / count; w = gap / 2 * (4 * y * (1 - y) + 1e-6) ** .16 + .12
        for j, sg in enumerate((1, -1)):
            q = from_ + axis * (y - .5) * L + side * sg * w; hit = skin.snap(q, lift=-.1)
            out[j].append(hit[0] if hit else q); nrm[j].append(hit[1] if hit else np.array(skin.t))
    return out, nrm


def ring(skin, a, count=96):
    """The cut edge of an excised round that is a flap: points along the arc over the top, from the lower left end round to the lower right end, snapped to the intact skin; (points, angle of each)."""
    at = np.array(a['at'], float); axis = np.array(a['axis'], float); into = np.array(a['into'], float); side = np.cross(axis, into); side /= np.linalg.norm(side)
    R = float(a['params'].get('radius_mm', 7)); psi0 = math.acos(-.8); pts, nrm = [], []
    for k in range(count):
        psi = -psi0 + 2 * psi0 * k / (count - 1); q = at + (R + .25) * (math.cos(psi) * axis + math.sin(psi) * side)
        hit = skin.snap(q, lift=-.1); pts.append(hit[0] if hit else q); nrm.append(hit[1] if hit else np.array(skin.t))
    return np.array(pts), np.array(nrm)


def run_path(skin, start, up, right, length, rng, step=.45):
    """A rivulet from `start` down the skin: it goes where gravity (the screen's down) takes it with a slow wander, staying on the surface."""
    pts = [np.asarray(start, float)]; nrm = [np.array(skin.t)]; heading = 0.; w = wobble(int(length / step) + 4, rng, .16, 3)
    for k in range(int(length / step)):
        heading = .85 * heading + w[k]
        d = -up + right * heading; d = d / np.linalg.norm(d)
        nxt = pts[-1] + d * step; hit = skin.snap(nxt, lift=.0)
        pts.append(hit[0] if hit else nxt); nrm.append(hit[1] if hit else np.array(skin.t))
    nrm[0] = nrm[1]
    return np.array(pts), np.array(nrm)


def smooth_path(pts, rounds=2):
    pts = np.array(pts, float)
    for _ in range(rounds): pts[1:-1] = .25 * pts[:-2] + .5 * pts[1:-1] + .25 * pts[2:]
    return pts


def film_radii(n, rng, base, lift=1.):
    """Thickness of a film along its length: a slow swell and thinning, never constant."""
    w = wobble(n, rng, .22, max(3, n // 12))
    return np.clip(base * lift * (1 + w), .6 * base, 1.9 * base)
