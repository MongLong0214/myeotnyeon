"""Instruments built here from published nominal dimensions: procedural geometry, no third-party mesh, licence 'original'.

    build(name) -> (vertices mm, faces, record)     find(words) -> name or None

Every size is in DIMS with where it comes from. None was checked against a maker's drawing in this build, so each source
is recorded verified: false, the same way anat_kit/library/catalog.json records nominal pattern sizes. Shapes are the
plain outline of the tool (shaft, tip, thread, ring); maker-specific detail is not imitated.
"""
import numpy as np


def _tm():
    import trimesh
    return trimesh


def rod(profile, sides=24):
    """Surface of revolution about z from [(z, radius), ...]."""
    tm = _tm()
    return tm.creation.revolve(np.array([(max(r, 1e-4), z) for z, r in profile]), sections=sides)


def tube(path, radius, sides=10):
    """A round wire along a polyline; radius may be one number or one per point."""
    tm = _tm()
    path = np.asarray(path, float); radii = np.broadcast_to(np.asarray(radius, float), (len(path),))
    tangent = np.gradient(path, axis=0); tangent /= np.linalg.norm(tangent, axis=1)[:, None] + 1e-12
    normal = np.cross(tangent[0], [0, 0, 1.0]); normal = normal if np.linalg.norm(normal) > 1e-6 else np.array([1.0, 0, 0])
    rings = []
    for p, t, r in zip(path, tangent, radii):
        normal = normal - t * (normal @ t); normal /= np.linalg.norm(normal) + 1e-12
        other = np.cross(t, normal); a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
        rings.append(p + r * (np.cos(a)[:, None] * normal + np.sin(a)[:, None] * other))
    v = np.concatenate(rings); f = []
    for i in range(len(path) - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            f += [(a, b, a + sides), (b, b + sides, a + sides)]
    return tm.Trimesh(v, np.array(f), process=False)


def join(*parts):
    return _tm().util.concatenate([p for p in parts if p is not None])


def helix(radius, pitch, length, start=0.0, steps=24):
    t = np.linspace(0, length / pitch * 2 * np.pi, int(length / pitch * steps) + 2)
    return np.stack([radius * np.cos(t), radius * np.sin(t), start + pitch * t / (2 * np.pi)], 1)


def arc(radius, degrees, steps=40, plane='xz'):
    a = np.radians(np.linspace(0, degrees, steps)); zero = np.zeros_like(a)
    return np.stack([radius * np.cos(a), zero, radius * np.sin(a)] if plane == 'xz' else [radius * np.cos(a), radius * np.sin(a), zero], 1)


def box(size, at=(0, 0, 0)):
    made = _tm().creation.box(extents=size); made.apply_translation(at); return made


def scope(od, shown, bend=60.0):
    """Insertion tube of a scope: straight run, then the bending section, with a flat distal face."""
    straight = np.stack([np.zeros(20), np.zeros(20), np.linspace(0, shown * .75, 20)], 1)
    r = shown * .25 / np.radians(bend); a = np.radians(np.linspace(0, bend, 16))
    bent = np.stack([r * (1 - np.cos(a)), np.zeros(16), shown * .75 + r * np.sin(a)], 1)
    return tube(np.concatenate([straight, bent[1:]]), od / 2, 16)


def _scope(od, shown=220, bend=60.0):
    return lambda: scope(od, shown, bend)


def _implant():
    body = rod([(0, 1.6), (1, 1.9), (10, 2.05), (10, 0)])
    thread = tube(helix(2.05, 0.8, 8.5, 0.8), 0.18, 6)
    abutment = rod([(10, 1.75), (10.8, 2.3), (12, 2.0), (15.5, 1.6), (15.5, 0)])
    return join(body, thread, abutment)


def _valve():
    ring = tube(arc(12.5, 360, 60, 'xy'), 2.0, 12); housing = tube(arc(10.5, 360, 60, 'xy'), 0.9, 10)
    tm = _tm(); leaves = []
    for side in (-1, 1):
        a = np.radians(np.linspace(-90, 90, 24)); edge = np.stack([side * 9.8 * np.cos(a), 9.8 * np.sin(a)], 1)
        leaf = tm.creation.extrude_polygon(__import__('shapely.geometry', fromlist=['Polygon']).Polygon(np.vstack([edge, [[side * .4, 9.8], [side * .4, -9.8]]])), 0.9)
        leaf.apply_transform(tm.transformations.rotation_matrix(np.radians(side * 55), [0, 1, 0])); leaves.append(leaf)
    return join(ring, housing, *leaves)


def _scaler():
    handle = rod([(0, 0), (0, 4.75), (100, 4.75), (118, 1.2)])
    tip = arc(9, 100, 24); tip = tip - tip[0] + [0, 0, 118]
    return join(handle, tube(tip, np.linspace(1.2, 0.15, 24), 8))


def _needle():
    radius = 19 / (2 * np.sin(np.radians(67.5)))                       # 3/8 circle with a 19 mm chord
    curve = arc(radius, 135, 50)
    thread = np.stack([radius + 6 * np.sin(np.linspace(0, 3, 60)), np.zeros(60), -np.linspace(0, 90, 60)], 1)
    return join(tube(curve, np.linspace(0.3, 0.03, 50), 8), tube(thread, 0.115, 6))


def _catheter(od, balloon=None, shown=180):
    def make():
        shaft = rod([(0, od / 2), (shown - 4, od / 2), (shown, od / 4), (shown, 0)], 16)
        return join(shaft, rod([(shown - 32, od / 2), (shown - 29, balloon / 2), (shown - 11, balloon / 2), (shown - 8, od / 2)], 20) if balloon else None)
    return make


def _stent():
    rings = []
    for k in range(12):
        a = np.linspace(0, 2 * np.pi, 97); z = 1.5 * k + 0.6 * np.sin(8 * a)
        rings.append(tube(np.stack([1.5 * np.cos(a), 1.5 * np.sin(a), z], 1), 0.04, 5))
    links = [tube([(1.5 * np.cos(b), 1.5 * np.sin(b), 1.5 * k + .6), (1.5 * np.cos(b), 1.5 * np.sin(b), 1.5 * k + .9)], 0.04, 5) for k in range(11) for b in (k % 2 * .39 + np.arange(4) * np.pi / 2)]
    return join(*rings, *links)


def _trocar():
    return join(rod([(0, 6.0), (100, 6.0)], 24), rod([(100, 6.0), (102, 15), (125, 15), (125, 0)], 24), rod([(0, 5.4), (-14, 0.2)], 24))


def _stapler():
    return join(box((10, 8, 60), (0, 5, 30)), box((10, 6, 60), (0, -4.5, 30)), rod([(60, 6), (260, 6), (260, 0)], 20))


def _drill():
    return join(rod([(0, 0), (1.2, 1.1), (16, 1.1), (16, 1.17), (34, 1.17), (34, 0)], 16), tube(helix(1.1, 6, 15, .8), 0.12, 5))


def _blade(width, thick, length, handle=(6, 120)):
    return lambda: join(box((width, thick, length), (0, 0, length / 2)), rod([(length, handle[0]), (length + handle[1], handle[0]), (length + handle[1], 0)], 16))


def _phaco():
    return join(rod([(0, 0.45), (20, 0.45), (22, 6), (120, 6), (120, 0)], 20))


def _iol():
    optic = rod([(-0.35, 0), (-0.15, 2.4), (0, 3.0), (0.15, 2.4), (0.35, 0)], 40)
    loops = []
    for side in (1, -1):
        a = np.radians(np.linspace(0, 150, 30)); loops.append(tube(np.stack([side * (3.0 + 3.5 * np.sin(a) * .0 + 3.5 * (1 - np.cos(a)) * .5), side * 3.5 * np.sin(a) * 1.0, np.zeros(30)], 1), 0.075, 6))
    return join(optic, *loops)


def _punch(od, bore_len, handle_d=6.0, handle_len=90):
    return lambda: join(rod([(0, od / 2), (bore_len, od / 2), (bore_len + 6, handle_d / 2), (bore_len + handle_len, handle_d / 2), (bore_len + handle_len, 0)], 20))


def _hip():
    tm = _tm(); head = tm.creation.icosphere(3, 16.0); head.apply_translation([0, 0, 0])
    neck = tube([(0, 0, 0), (-18, 0, -22)], [6.5, 7.5], 16)
    stem = tube([(-18, 0, -22), (-24, 0, -60), (-25, 0, -170)], [9, 8, 4], 16)
    cup = tm.creation.icosphere(3, 26.0); keep = cup.triangles_center[:, 2] > 4; cup.update_faces(keep); cup.remove_unreferenced_vertices()
    return join(head, neck, stem, cup)


def _screw():
    return join(rod([(0, 0), (2, 1.2), (30, 1.2), (30, 3.0), (32.5, 3.0), (32.5, 0)], 16), tube(helix(1.45, 1.25, 26, 1.5), 0.3, 6), box((11, 3.5, 60), (0, 8, 15)))


def _loop(ring, wire, shaft_d, shaft_len):
    def make():
        circle = arc(ring / 2, 360, 40, 'xz') + [0, 0, shaft_len + ring / 2]
        return join(rod([(0, 0), (0, shaft_d / 2), (shaft_len, shaft_d / 2), (shaft_len, 0)], 12), tube(circle, wire / 2, 6))
    return make


def _basket():
    wires = []
    for k in range(4):
        t = np.linspace(0, np.pi, 30); b = k * np.pi / 2 + t * .5
        wires.append(tube(np.stack([5 * np.sin(t) * np.cos(b), 5 * np.sin(t) * np.sin(b), 12 * t / np.pi], 1), 0.1, 5))
    return join(rod([(-120, 0.5), (0, 0.5)], 10), *wires)


def _clip():
    a = np.radians(np.linspace(-90, 90, 20)); bend = np.stack([1.2 * np.cos(a) - 8, np.zeros(20), 1.2 * np.sin(a)], 1)[::-1]
    return tube(np.concatenate([[(0, 0, 1.2)], bend, [(0, 0, -1.2)]]), 0.4, 8)


def _pencil():
    return join(rod([(0, 0), (0, 6), (150, 6), (158, 2), (158, 0)], 16), box((2.5, 0.4, 25), (0, 0, 170)))


def _mesh_patch():
    return join(*[tube([(x, 0, -50), (x, 0, 50)], 0.25, 4) for x in np.arange(-75, 76, 5)], *[tube([(-75, 0, z), (75, 0, z)], 0.25, 4) for z in np.arange(-50, 51, 5)])


def _forceps():
    return join(box((1.2, 9, 120), (-2.2, 0, 60)), box((1.2, 9, 120), (2.2, 0, 60)), box((5.6, 9, 12), (0, 0, 114)))


def lathe(loop, sides=48):
    """Closed solid of revolution about z from a closed (r, z) outline; a point with r == 0 is a pole on the axis. Watertight, so it can be cut."""
    tm = _tm(); loop = [(float(r), float(z)) for r, z in loop]
    if loop[0] == loop[-1]: loop = loop[:-1]
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False); verts, rings = [], []
    for r, z in loop:
        if r <= 0:
            rings.append([len(verts)] * sides); verts.append((0, 0, z))
        else:
            rings.append(list(range(len(verts), len(verts) + sides))); verts += [(r * np.cos(t), r * np.sin(t), z) for t in a]
    faces = []
    for i in range(len(loop)):
        p, q = rings[i], rings[(i + 1) % len(loop)]
        for k in range(sides):
            k2 = (k + 1) % sides
            for tri in ((p[k], q[k], q[k2]), (p[k], q[k2], p[k2])):
                if len(set(tri)) == 3: faces.append(tri)
    mesh = tm.Trimesh(np.array(verts), np.array(faces), process=False)
    if mesh.volume < 0: mesh.invert()
    return mesh


def cut(first, *rest):
    """first minus every other solid, by the Manifold engine that Blender's own MANIFOLD boolean solver also uses."""
    rest = [r for r in rest if r is not None]
    return _tm().boolean.difference([first, *rest], engine='manifold') if rest else first


def fuse(*parts):
    return _tm().boolean.union([p for p in parts if p is not None], engine='manifold')


def _prism(points, depth, at=(0, 0, 0), rotate=None):
    """A polygon given in x, y extruded depth along z, then turned (4 x 4 matrix) and moved."""
    shapely = __import__('shapely.geometry', fromlist=['Polygon'])
    made = _tm().creation.extrude_polygon(shapely.Polygon(points), depth)
    if rotate is not None: made.apply_transform(rotate)
    made.apply_translation(at); return made


def _rounded(width, depth, corner, height, z0=0.0, segs=8):
    """Upright block with rounded vertical edges."""
    shapely = __import__('shapely.geometry', fromlist=['box'])
    outline = shapely.box(-width / 2, -depth / 2, width / 2, depth / 2).buffer(-corner, quad_segs=segs).buffer(corner, quad_segs=segs)
    made = _tm().creation.extrude_polygon(outline, height); made.apply_translation([0, 0, z0]); return made


def _trephine():
    """Cranial trephine: a hollow cutting crown with twelve saw teeth, vent windows, a stepped neck, a knurled shaft and a hex drive."""
    tm = _tm(); ro, ri, h, teeth = 7.0, 5.7, 13.0, 12
    crown = lathe([(ri, 0), (ro, 0), (ro, h), (3.6, h + 5), (3.0, h + 5), (ri - .6, h + .6), (ri, h - .2)], 72)
    gap = _prism([(-1.55, -.2), (1.55, -.2), (1.55, 0), (-1.55, 2.2)], ro + 1.5, rotate=tm.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
    cutters = []
    for k in range(teeth):
        c = gap.copy(); c.apply_transform(tm.transformations.rotation_matrix(2 * np.pi * k / teeth, [0, 0, 1])); cutters.append(c)
    for a in (0, np.pi):                                                                                # two chip-clearance windows
        win = tm.creation.box(extents=(2.2, 4, 5)); win.apply_translation([0, ro, 8.5]); win.apply_transform(tm.transformations.rotation_matrix(a, [0, 0, 1])); cutters.append(win)
    crown = cut(crown, *cutters)
    shaft = lathe([(0, h + 4.5), (3.4, h + 4.5), (3.4, h + 9), (4.4, h + 9.8), (4.4, h + 12), (3.0, h + 12.8), (3.0, h + 52), (3.6, h + 53), (3.6, h + 60), (0, h + 60)], 48)
    rings = [lathe([(2.6, h + 14 + 1.6 * k), (3.2, h + 14 + 1.6 * k), (3.2, h + 14.7 + 1.6 * k), (2.6, h + 14.7 + 1.6 * k)], 48) for k in range(7)]
    shaft = cut(shaft, *rings)
    hexd = tm.creation.cylinder(radius=3.6 / np.cos(np.pi / 6), height=8, sections=6); hexd.apply_translation([0, 0, h + 64])
    pin = tm.creation.cylinder(radius=1.1, height=10, sections=16); pin.apply_transform(tm.transformations.rotation_matrix(np.pi / 2, [1, 0, 0])); pin.apply_translation([0, 0, h + 38])
    return cut(fuse(crown, shaft, hexd), pin)


def _robot_needle_head():
    """Robotic insertion head: sharpened needle in a hollow cannula, guide funnel, clamp collar with four screws, housing with window recesses, cooling slits, hex-socket screws and a ribbed cable gland. Tip at the origin."""
    tm = _tm(); cr = 1.25
    needle = lathe([(0, 0), (.32, 0), (.32, 22), (0, 22)], 24)
    bevel = tm.creation.box(extents=(4, 4, 6)); bevel.apply_translation([0, 0, -3]); bevel.apply_transform(tm.transformations.rotation_matrix(np.radians(75), [0, 1, 0])); bevel.apply_translation([0, 0, 1.2])   # the lancet bevel of a cut needle
    needle = cut(needle, bevel)
    cannula = cut(lathe([(0, 8), (cr, 8), (cr, 22), (cr + .1, 22.4), (cr + .1, 24), (0, 24)], 32), lathe([(0, 7.9), (.72, 7.9), (.72, 24.1), (0, 24.1)], 24))
    funnel = cut(lathe([(.72, 24), (cr + .1, 24), (3.6, 28.5), (3.6, 30), (.72, 30)], 40), lathe([(0, 23.9), (.75, 23.9), (3.0, 29.3), (3.0, 30.1), (0, 30.1)], 40))
    collar = cut(lathe([(0, 24.6), (4.4, 24.6), (4.4, 29.2), (0, 29.2)], 48), lathe([(0, 24.5), (1.6, 24.5), (1.6, 29.3), (0, 29.3)], 24))
    screws = []
    for k in range(4):
        s = tm.creation.cylinder(radius=.55, height=1.6, sections=16); s.apply_transform(tm.transformations.rotation_matrix(np.pi / 2, [0, 1, 0])); s.apply_translation([4.4, 0, 26.9])
        s.apply_transform(tm.transformations.rotation_matrix(k * np.pi / 2, [0, 0, 1])); screws.append(s)
    nose = _rounded(11, 9, .6, 7, 22.2)
    housing = _rounded(15, 12, 2.2, 26, 29.2)
    cuts = [tm.creation.box(extents=(9, 1.2, 14)) for _ in (0, 1)]
    cuts[0].apply_translation([0, 6, 43]); cuts[1].apply_translation([0, -6, 43])
    for z in (33, 40, 47, 54):
        for sx in (7.5, -7.5):
            slit = tm.creation.box(extents=(1.5, 7, .7)); slit.apply_translation([sx, 0, z]); cuts.append(slit)
    housing = cut(housing, *cuts)
    bosses = []
    for sx, sz in ((5.3, 31.5), (-5.3, 31.5), (5.3, 52), (-5.3, 52)):
        b = tm.creation.cylinder(radius=1.15, height=.9, sections=20); b.apply_transform(tm.transformations.rotation_matrix(np.pi / 2, [1, 0, 0])); b.apply_translation([sx, 6.0, sz]); bosses.append(b)
    gland = lathe([(0, 55.0), (3.0, 55.0), (3.0, 58), (2.0, 59), (2.0, 63), (0, 63)], 40)
    gland = cut(gland, *[lathe([(1.6, 59.4 + .7 * k), (2.2, 59.4 + .7 * k), (2.2, 59.6 + .7 * k), (1.6, 59.6 + .7 * k)], 40) for k in range(5)])
    body = fuse(needle, cannula, funnel, collar, nose, housing, gland, *bosses, *screws)
    sockets = []
    for sx, sz in ((5.3, 31.5), (-5.3, 31.5), (5.3, 52), (-5.3, 52)):
        k = tm.creation.cylinder(radius=.7, height=1.2, sections=6); k.apply_transform(tm.transformations.rotation_matrix(np.pi / 2, [1, 0, 0])); k.apply_translation([sx, 6.9, sz]); sockets.append(k)
    return cut(body, *sockets)


def _seated_implant():
    """The puck of a skull-seated implant: no suture lugs and no side lead (the thread bundle leaves its underside; the threads action draws it)."""
    return _implant_puck(ears=False)


def _implant_puck(ears=True):
    """Cranial-implant puck: low rounded can with a seam groove, recessed lid, a port boss, three suture lugs with holes and a lead stub."""
    tm = _tm(); r = 11.5
    can = lathe([(0, 0), (r - 1, 0), (r, 1.2), (r, 6.4), (r - 1.2, 7.6), (0, 7.6)], 96)
    grooves = [lathe([(r - .05, 3.6), (r + .5, 3.6), (r + .5, 4.0), (r - .05, 4.0)], 96), lathe([(3.0, 7.0), (r - 3.0, 7.0), (r - 3.0, 7.7), (3.0, 7.7)], 96)]
    can = cut(can, *grooves)
    lugs = []
    for a in ((0, 120, 240) if ears else ()):
        lug = _rounded(7, 6, 2.4, 1.1, .45); lug.apply_translation([r + 2.0, 0, 0])
        hole = tm.creation.cylinder(radius=1.1, height=3, sections=20); hole.apply_translation([r + 3.0, 0, 1.0])
        lug = cut(lug, hole); lug.apply_transform(tm.transformations.rotation_matrix(np.radians(a), [0, 0, 1])); lugs.append(lug)
    port = lathe([(0, 7.4), (2.4, 7.4), (2.4, 8.6), (1.8, 9.0), (0, 9.0)], 40)
    stub = tm.creation.cylinder(radius=1.4, height=6, sections=24); stub.apply_transform(tm.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0])); stub.apply_translation([0, r + 1.5, 3.4])
    return fuse(can, port, *([stub] if ears else []), *lugs)


def _shockwave_head():
    """Therapy head of an extracorporeal lithotripter: a water cushion bulging from a round source housing (its membrane is the working end), an in-line imaging probe in the
    middle, a clamping ring with screws and a cable boss on the back. The cushion's apex is at the origin; the shock wave meets at the focus, FOCUS_MM beyond it along -z."""
    tm = _tm(); R = 75.0
    cushion = lathe([(0, 0), (30, 1.6), (52, 6.5), (66, 13), (R - 3, 20), (R - 3, 22), (0, 22)], 96)
    ring = cut(lathe([(R - 4, 20), (R + 4, 20), (R + 4, 34), (R - 4, 34)], 96), *[lathe([(R + 3.4, 24 + 4 * k), (R + 4.5, 24 + 4 * k), (R + 4.5, 25 + 4 * k), (R + 3.4, 25 + 4 * k)], 96) for k in range(2)])
    housing = lathe([(0, 33), (R, 33), (R, 130), (R - 8, 142), (0, 142)], 96)
    probe = lathe([(0, 1.5), (11, 1.5), (12.5, 3), (12.5, 60), (0, 60)], 48)      # the in-line ultrasound probe that aims the head, seen through the clear cushion
    screws = []
    for k in range(8):
        s = tm.creation.cylinder(radius=2.4, height=3, sections=16); s.apply_transform(tm.transformations.rotation_matrix(np.pi / 2, [0, 1, 0])); s.apply_translation([R + 4.8, 0, 27])
        s.apply_transform(tm.transformations.rotation_matrix(2 * np.pi * k / 8, [0, 0, 1])); screws.append(s)
    boss = lathe([(0, 142), (18, 142), (18, 156), (12, 162), (12, 190), (0, 190)], 48)
    return fuse(cushion, ring, housing, probe, boss, *screws)


def _trach_tube():
    """Cuffed tracheostomy tube, size 8: a cannula bent through about 100 degrees (the curve that turns from the neck down the trachea), an inflated cuff near the tip and a
    flat neck flange with two tie slots at the outer end. The tip (inner, lower end) is at the origin; the cannula leaves it along +z and curves toward +x to the flange."""
    tm = _tm(); OD, ID, R = 10.8, 8.0, 36.0
    a = np.radians(np.linspace(0, 100, 48)); path = np.stack([R - R * np.cos(a), np.zeros_like(a), R * np.sin(a)], 1)      # starts at the origin heading +z
    path = np.concatenate([[[0, 0, -4.0]], path, [path[-1] + 14 * np.array([np.sin(a[-1]), 0, np.cos(a[-1])])]])
    cannula = tube(path, OD / 2, 32)
    lumen = tube(path, ID / 2, 32)      # drawn as a second wall so the open bore reads at the tip
    cuff = tube(path[2:14], np.concatenate([np.linspace(OD / 2, 11.5, 4), np.full(4, 11.5), np.linspace(11.5, OD / 2, 4)]), 32)
    end, t = path[-1], np.array([np.sin(a[-1]), 0, np.cos(a[-1])])
    flange = _rounded(56, 14, 6, 2.2); slots = [_rounded(10, 4, 1.8, 6, -2) for _ in range(2)]
    for s, x in zip(slots, (-21, 21)): s.apply_translation([x, 0, 0])
    flange = cut(flange, *slots)
    turn = tm.geometry.align_vectors([0, 0, 1], t); flange.apply_transform(turn); flange.apply_translation(end - t * 3)
    hub = rod([(0, OD / 2 + 1.5), (12, OD / 2 + 1.5), (12, 0)], 32); hub.apply_transform(turn); hub.apply_translation(end - t * 2)
    return join(cannula, lumen, cuff, flange, hub)


N = 'nominal size from the cited class of product; not checked against a maker drawing in this build'
DIMS = {
    'bronchoscope': (_scope(5.0), ['bronchoscope', 'flexible bronchoscope'], {'insertion tube OD 5.0 mm': 'flexible bronchoscopes are sold with 4.9-6.0 mm insertion tubes (maker catalogues)', 'shown length 220 of a 600 mm working length': N}),
    'colonoscope': (_scope(12.8, 300, 90), ['colonoscope', 'colonoscopy scope', 'sigmoidoscope'], {'insertion tube OD 12.8 mm': 'adult colonoscopes are sold at 12.8-13.2 mm (maker catalogues)', 'shown length 300 of 1330-1680 mm': N}),
    'gastroscope': (_scope(9.8, 260, 90), ['gastroscope', 'endoscope', 'upper endoscope', 'flexible endoscope'], {'insertion tube OD 9.8 mm': 'standard gastroscopes are sold at 9.2-9.9 mm (maker catalogues)'}),
    'ureteroscope': (_scope(2.8, 200, 120), ['ureteroscope', 'flexible ureteroscope'], {'shaft 8.4 Fr = 2.8 mm': '1 Fr = 1/3 mm; flexible ureteroscopes are sold at 7.5-9 Fr'}),
    'cystoscope': (_scope(8.7, 200, 0.01), ['cystoscope', 'resectoscope'], {'sheath 26 Fr = 8.7 mm': '1 Fr = 1/3 mm; resectoscope sheaths are 24-27 Fr'}),
    'arthroscope': (_scope(4.0, 160, 0.01), ['arthroscope'], {'rod 4.0 mm, 160 mm': 'the standard large-joint arthroscope is 4 mm'}),
    'laparoscope': (_scope(10.0, 330, 0.01), ['laparoscope'], {'rod 10 mm, 330 mm': 'standard adult laparoscope'}),
    'dental_implant': (_implant, ['dental implant', 'implant fixture', 'implant body', 'titanium implant', 'implant abutment', 'implant'], {'body 4.1 x 10 mm, thread pitch 0.8 mm': 'regular-diameter two-piece implants (maker catalogues)', 'abutment height 5.5 mm': N}),
    'prosthetic_heart_valve': (_valve, ['prosthetic heart valve', 'prosthetic valve', 'artificial heart valve', 'mechanical valve', 'valve prosthesis'], {'size 23: orifice 21 mm, sewing ring OD 29 mm, two leaflets': 'bileaflet mechanical valves are labelled 19-31 mm by tissue annulus', 'leaflet opening 55 degrees here': 'published opening angles are 75-90 degrees; drawn half open'}),
    'dental_scaler': (_scaler, ['dental scaler', 'scaler', 'ultrasonic scaler', 'hand scaler', 'curette scaler'], {'handle 9.5 mm': 'hand instrument handles are sold at 8-10 mm', 'sickle tip 9 mm radius': N}),
    'suture_needle': (_needle, ['suture', 'suture needle', 'surgical suture', 'needle and thread', 'surgical needle'], {'3/8 circle, 19 mm chord, 0.6 mm wire': 'common skin needle pattern', 'thread 0.23 mm': 'USP 3-0 is 0.20-0.249 mm (USP <861>)'}),
    'catheter': (_catheter(2.0), ['catheter', 'guide catheter', 'vascular catheter'], {'6 Fr = 2.0 mm': '1 Fr = 1/3 mm'}),
    'balloon_catheter': (_catheter(0.9, 3.0), ['balloon catheter', 'angioplasty balloon', 'balloon'], {'balloon 3.0 x 18 mm on a 0.9 mm shaft': 'coronary balloons are labelled by inflated diameter x length'}),
    'urinary_catheter': (_catheter(5.3, 30.0, 120), ['urinary catheter', 'foley catheter'], {'16 Fr = 5.3 mm': '1 Fr = 1/3 mm', 'balloon 30 mm': 'a 10 mL retention balloon is about 27-30 mm'}),
    'stent': (_stent, ['stent', 'coronary stent', 'vascular stent'], {'3.0 x 18 mm, struts 0.08 mm': 'drug-eluting stents are labelled by diameter x length; struts 60-90 micrometres'}),
    'laser_fibre': (lambda: rod([(0, 0.136), (2, 0.136), (2, 0.21), (150, 0.21), (150, 0)], 12), ['laser fibre', 'laser fiber', 'holmium laser'], {'core 272 micrometres, jacket 0.42 mm': 'holmium fibres are sold as 200, 272 and 365 micrometre cores'}),
    'trocar': (_trocar, ['trocar', 'laparoscopic port', 'cannula port'], {'12 mm cannula, 100 mm long': 'ports are sold as 5, 10 and 12 mm'}),
    'surgical_stapler': (_stapler, ['stapler', 'surgical stapler', 'linear stapler', 'linear cutter'], {'60 mm jaws on a 12 mm shaft': 'endoscopic linear cutters are sold with 45 and 60 mm reloads for 12 mm ports'}),
    'ligation_clip': (_clip, ['clip', 'ligation clip', 'surgical clip', 'hemoclip'], {'8 mm legs, 0.8 mm wire': 'medium-large titanium ligation clip'}),
    'bone_drill': (_drill, ['drill', 'bone drill', 'implant drill', 'pilot drill', 'surgical drill', 'craniotome'], {'2.2 mm pilot drill, 34 mm': 'first drill of two-piece implant kits'}),
    'osteotome': (_blade(8, 1.5, 60), ['osteotome', 'chisel', 'bone chisel'], {'8 mm blade': 'osteotomes are sold 2-20 mm wide'}),
    'bone_rasp': (_blade(8, 2.5, 50), ['rasp', 'bone rasp', 'nasal rasp', 'bone file'], {'8 x 50 mm working end': N}),
    'bone_saw': (_blade(20, 0.9, 70, (10, 130)), ['saw', 'bone saw', 'oscillating saw'], {'20 mm blade, 0.9 mm thick': 'sagittal saw blades are sold 0.6-1.3 mm thick'}),
    'phaco_tip': (_phaco, ['phaco tip', 'phacoemulsification probe', 'phaco probe', 'phaco handpiece'], {'needle OD 0.9 mm': 'a 20 gauge phaco needle is 0.9 mm'}),
    'intraocular_lens': (_iol, ['intraocular lens', 'iol', 'artificial lens'], {'optic 6.0 mm, overall 13.0 mm': 'the usual single-piece lens size'}),
    'hair_punch': (_punch(1.1, 5), ['punch', 'fue punch', 'hair punch', 'follicle punch'], {'punch 0.9 mm bore, 1.1 mm outside': 'follicular unit punches are sold 0.8-1.0 mm'}),
    'liposuction_cannula': (_punch(4.0, 250, 14, 110), ['liposuction cannula', 'suction cannula', 'cannula'], {'4 mm x 250 mm': 'body cannulas are sold 3-5 mm'}),
    'suction_tip': (_punch(4.0, 150, 8, 60), ['suction tip', 'suction', 'aspirator'], {'12 Fr = 4.0 mm': '1 Fr = 1/3 mm'}),
    'hypodermic_needle': (_punch(1.27, 38, 6, 60), ['needle', 'syringe', 'injection needle', 'hypodermic needle'], {'18 gauge = 1.27 mm, 38 mm': 'ISO 9626 gauge table'}),
    'guidewire': (lambda: rod([(0, 0.445), (200, 0.445), (200, 0)], 10), ['guidewire', 'guide wire'], {'0.035 inch = 0.89 mm': 'the standard peripheral guidewire'}),
    'hip_prosthesis': (_hip, ['hip prosthesis', 'joint prosthesis', 'artificial joint', 'hip implant', 'femoral stem', 'prosthesis'], {'head 32 mm, cup 52 mm, stem 150 mm': 'heads are sold 28, 32 and 36 mm; cups 44-66 mm'}),
    'bone_screw_plate': (_screw, ['bone screw', 'screw', 'bone plate', 'plate and screw', 'fixation plate', 'anchor'], {'3.5 mm cortical screw, pitch 1.25 mm': 'ISO 5835 HA 3.5', 'plate 11 x 3.5 mm': 'small-fragment plate section'}),
    'ear_curette': (_loop(3, 0.5, 2, 150), ['ear curette', 'curette', 'cerumen loop'], {'3 mm loop on a 2 mm shaft': N}),
    'polypectomy_snare': (_loop(15, 0.4, 2.3, 120), ['snare', 'polypectomy snare', 'wire loop'], {'15 mm loop, 2.3 mm sheath': 'snares are sold 10-30 mm for a 2.8 mm channel'}),
    'stone_basket': (_basket, ['stone basket', 'basket', 'retrieval basket'], {'10 mm basket of 0.2 mm wire on a 3 Fr sheath': N}),
    'electrocautery_pencil': (_pencil, ['electrocautery', 'cautery', 'electrosurgical pencil', 'bovie', 'radiofrequency probe', 'ablation probe'], {'blade electrode 2.5 x 25 mm': 'the standard blade electrode'}),
    'hernia_mesh': (_mesh_patch, ['hernia mesh', 'surgical mesh', 'mesh patch'], {'150 x 100 mm, 5 mm cells': 'flat meshes are sold 6 x 11 to 30 x 30 cm; cells drawn coarse'}),
    'tissue_forceps': (_forceps, ['forceps', 'tissue forceps', 'grasper', 'tweezers'], {'120 mm': 'Adson pattern length'}),
    'trephine': (_trephine, ['trephine', 'cranial trephine', 'bone trephine', 'craniotomy trephine', 'trepan'], {'crown 14 mm outside, 11.4 mm inside, 13 mm deep, 12 saw teeth': N, 'shaft 6 mm, 60 mm': N}),
    'robot_needle_head': (_robot_needle_head, ['robot needle head', 'needle inserter', 'insertion head', 'robotic inserter', 'implant inserter'], {'needle 0.64 mm, guide cannula 2.5 mm, housing 15 x 12 mm': N}),
    'seated_implant': (_seated_implant, ['neural implant', 'skull implant', 'seated implant'], {'can 23 mm across, 7.6 mm tall, sealed, seam groove and port; no lugs, the thread bundle leaves the underside': N}),
    'shockwave_head': (_shockwave_head, ['shockwave head', 'shock wave head', 'lithotripter', 'shock wave lithotripter', 'shockwave lithotripter', 'extracorporeal lithotripter', 'eswl head', 'eswl machine', 'therapy head'],
                       {'source housing 150 mm across, water cushion 22 mm proud': 'electromagnetic therapy heads of current lithotripters have apertures of roughly 120-300 mm (maker data sheets); ' + N,
                        'focus 150 mm beyond the cushion (FOCUS_MM)': 'focal depths of current lithotripters are roughly 120-170 mm (maker data sheets); ' + N}),
    'tracheostomy_tube': (_trach_tube, ['tracheostomy tube', 'trach tube', 'tracheotomy tube', 'tracheostomy cannula', 'shiley tube'],
                          {'size 8: inner diameter 8.0 mm, outer 10.8 mm': 'ISO 5366 labels tracheostomy tubes by inner diameter; adult cuffed tubes of ID 8.0 are about 10.8-12.2 mm outside (maker catalogues); ' + N,
                           'cuff 23 mm inflated, bend about 100 degrees, flange 56 mm': N}),
    'implant_puck': (_implant_puck, ['implant puck', 'neural implant', 'brain implant', 'cranial implant', 'implant housing'], {'can 23 mm across, 7.6 mm tall, three suture lugs': N}),
}


TIPS = {'shockwave_head': [0, 0, 0], 'trephine': [0, 0, 0], 'seated_implant': [0, 0, 0], 'implant_puck': [0, 0, 0], 'robot_needle_head': [0, 0, 0]}      # where the working end is when it is not the narrower end (the cutter's teeth are its widest part; the implant's face is as wide as its back)


RIMS = {'trephine': 7.0}


FOCUS_MM = {'shockwave_head': 150.0}      # how far beyond its working end a tool that works at a distance acts: the composer holds the head this far back from the stone      # outer radius of a cutter's crown in mm: the composer scales the tool to the window it is asked to cut


def find(words):
    """The instrument whose alias is wholly inside the need's words; the longest alias wins."""
    held = [(len(alias.split()), name) for name, (_, aliases, _) in DIMS.items() for alias in aliases + [name.replace('_', ' ')] if set(alias.split()) <= set(words)]
    return max(held)[1] if held else None


def build(name):
    make, aliases, dims = DIMS[name]
    made = make()
    return np.asarray(made.vertices, 'f'), np.asarray(made.faces, 'i'), [dict(what=k, source=v, verified=False) for k, v in dims.items()]
