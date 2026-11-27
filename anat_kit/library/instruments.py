"""Operative instruments built the way they are made: flat stock, turned stock, forged arms.

Units are millimetres. Every instrument has its working tip at the origin and its long
axis along +Z. Dimensions come from catalog.json, where each one names its source and
whether it was verified; nothing here is a swept ellipse.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector


def finish(bm, name, materials, bevel=.03):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for mat in materials:
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('use_smooth', [True] * len(mesh.polygons))
    mesh.set_sharp_from_angle(angle=math.radians(32))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if bevel:
        mod = obj.modifiers.new('Broken edges', 'BEVEL')
        mod.width, mod.segments, mod.limit_method, mod.angle_limit = bevel, 2, 'ANGLE', math.radians(32)
    return obj


def bake(obj):
    """Replace the modifier stack with its evaluated mesh so the library holds plain geometry."""
    graph = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(graph))
    old = obj.data
    obj.modifiers.clear()
    obj.data = mesh
    mesh.name = old.name
    bpy.data.meshes.remove(old)
    return obj


def ring(kind, w, t):
    """Eight-point cross-sections of bar stock: a chamfered rectangle or a hollow-ground crescent."""
    if kind == 'crescent':
        return [(-w / 2, 0), (-.35 * w, -.71 * t), (0, -t), (.35 * w, -.71 * t), (w / 2, 0),
                (.25 * w, -.45 * t), (0, -.6 * t), (-.25 * w, -.45 * t)]
    c = min(w, t) * .2
    return [(-w / 2 + c, -t / 2), (w / 2 - c, -t / 2), (w / 2, -t / 2 + c), (w / 2, t / 2 - c),
            (w / 2 - c, t / 2), (-w / 2 + c, t / 2), (-w / 2, t / 2 - c), (-w / 2, -t / 2 + c)]


def loft(name, rows, mat, bevel=.03, flip=1):
    """Bar stock through (cx, cy, z, width, thickness[, kind]) stations."""
    bm = bmesh.new()
    loops = []
    for row in rows:
        cx, cy, z, w, t = row[:5]
        kind = row[5] if len(row) > 5 else 'rect'
        loops.append([bm.verts.new((cx + x, cy + flip * y, z)) for x, y in ring(kind, w, t)])
    for a, b in zip(loops, loops[1:]):
        for k in range(8):
            bm.faces.new((a[k], a[(k + 1) % 8], b[(k + 1) % 8], b[k]))
    bm.faces.new(loops[0])
    bm.faces.new(loops[-1])
    return finish(bm, name, [mat], bevel)


def lathe(name, profile, mat, segments=48, bevel=.02, matrix=None):
    """Turned stock from (radius, z) stations."""
    bm = bmesh.new()
    loops = [[bm.verts.new((max(r, 1e-3) * math.cos(2 * math.pi * k / segments),
                            max(r, 1e-3) * math.sin(2 * math.pi * k / segments), z)) for k in range(segments)]
             for r, z in profile]
    for a, b in zip(loops, loops[1:]):
        for k in range(segments):
            bm.faces.new((a[k], a[(k + 1) % segments], b[(k + 1) % segments], b[k]))
    bm.faces.new(loops[0])
    bm.faces.new(loops[-1])
    if matrix:
        bmesh.ops.transform(bm, matrix=matrix, verts=bm.verts)
    return finish(bm, name, [mat], bevel)


def ribbed(z0, z1, pitch, cx, w, t, depth):
    """Stations for a milled grip: full stock between grooves cut across the face."""
    rows, z = [], z0
    while z < z1:
        rows += [(cx, 0, z, w, t), (cx, 0, z + pitch * .45, w, t), (cx, 0, z + pitch * .5, w, t - depth),
                 (cx, 0, z + pitch * .95, w, t - depth)]
        z += pitch
    return rows


def densify(obj, reach=9., edge=.3):
    """Give the working end vertices at the spacing the occlusion gate samples (0.25 mm bins).

    Flat stock otherwise has vertices on its outline only, and a gate that traces vertices
    would see the tip through three or four points.
    """
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    low = min(v.co.z for v in bm.verts)
    for _ in range(8):
        long = [e for e in bm.edges if e.calc_length() > edge and min(v.co.z for v in e.verts) - low < reach]
        if not long:
            break
        bmesh.ops.subdivide_edges(bm, edges=long, cuts=1)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def join(name, parts):
    """One object per instrument part group; material slots are merged by name."""
    for obj in parts:
        bake(obj)
    bpy.ops.object.select_all(action='DESELECT')
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    parts[0].name = parts[0].data.name = name
    return densify(parts[0])


def blade_15(d, steel, ground):
    """Stamped sheet with a double-bevel grind on the curved edge and the keyed fitment slot."""
    t, g = d['thickness'], d['grind_width']
    L, W, s = d['overall_length'], d['belly_width'], d['spine_offset']
    cut = d['cutting_edge_end']
    outline = [(0, 0, 1), (.16 * W, .025 * cut, 1), (.36 * W, .09 * cut, 1), (.55 * W, .18 * cut, 1), (.73 * W, .32 * cut, 1),
               (.87 * W, .48 * cut, 1), (.96 * W, .67 * cut, 1), (W, .86 * cut, 1), (W, cut, 1),
               (W, d['heel_start'], 0), (d['tail_width'] - s, L, 0), (-s, L, 0), (-s, .3 * L, 0), (-.75 * s, .125 * L, 0), (-.4 * s, .04 * L, 0)]
    n = len(outline)
    pts = [Vector((x, z)) for x, z, _ in outline]
    area = sum(pts[i].x * pts[(i + 1) % n].y - pts[(i + 1) % n].x * pts[i].y for i in range(n))
    bm = bmesh.new()
    top, bottom, edge = [], [], []
    for i, (x, z, sharp) in enumerate(outline):
        if sharp:
            tangent = (pts[(i + 1) % n] - pts[i - 1]).normalized()
            inward = Vector((-tangent.y, tangent.x)) * (1 if area > 0 else -1)
            # The grind fades out at the tip and where the edge meets the unsharpened heel.
            width = g * min(1, .25 + i / 3, .25 + (8 - i) / 2)
            q = pts[i] + inward * width
            top.append(bm.verts.new((q.x, t / 2, q.y)))
            bottom.append(bm.verts.new((q.x, -t / 2, q.y)))
            edge.append(bm.verts.new((x, 0, z)))
        else:
            top.append(bm.verts.new((x, t / 2, z)))
            bottom.append(bm.verts.new((x, -t / 2, z)))
            edge.append(None)
    flat = [bm.faces.new(top), bm.faces.new(list(reversed(bottom)))]
    bevels = []
    for i in range(n):
        j = (i + 1) % n
        if edge[i] and edge[j]:
            bevels += [bm.faces.new((top[i], top[j], edge[j], edge[i])), bm.faces.new((edge[i], edge[j], bottom[j], bottom[i]))]
        elif edge[i] or edge[j]:
            e, a, b = (edge[i], j, i) if edge[i] else (edge[j], i, j)
            bevels += [bm.faces.new((top[a], top[b], e)), bm.faces.new((top[a], e, bottom[a])), bm.faces.new((bottom[a], e, bottom[b]))]
        else:
            bm.faces.new((top[i], top[j], bottom[j], bottom[i]))
    for face in bevels:
        face.material_index = 1
    bmesh.ops.triangulate(bm, faces=flat)
    blade = finish(bm, 'No. 15 blade', [steel, ground], bevel=0)
    # Keyed slot: a narrow run toward the tip and a wider window toward the handle.
    slot = bmesh.new()
    cx = d['slot_centre']
    for z0, z1, w in ((d['slot_start'], d['slot_step'] + .01, d['slot_narrow']), (d['slot_step'], d['slot_end'], d['slot_wide'])):
        made = bmesh.ops.create_cube(slot, size=1, matrix=Matrix.Translation((cx, 0, (z0 + z1) / 2)) @ Matrix.Diagonal((w, 3, z1 - z0, 1)))
    cutter = finish(slot, 'slot cutter', [], bevel=0)
    mod = blade.modifiers.new('Fitment slot', 'BOOLEAN')
    # The exact solver returns an empty mesh for this two-box cutter (Blender 5.2.3).
    mod.object, mod.operation, mod.solver = cutter, 'DIFFERENCE', 'FLOAT'
    bake(blade)
    if len(blade.data.vertices) < 50:
        raise ValueError('The fitment slot removed the blade')
    bpy.data.objects.remove(cutter, do_unlink=True)
    blade.data.set_sharp_from_angle(angle=math.radians(20))
    return blade


def scalpel(d, mats):
    b, h = d['blade'], d['handle']
    blade = blade_15(b, mats['steel'], mats['ground'])
    cx, z0 = b['slot_centre'], b['slot_start'] - 1
    end = z0 + h['overall_length']
    grip0, grip1 = z0 + h['grip_start'], z0 + h['grip_end']
    rows = [(cx, 0, z0, b['slot_narrow'] - .5, h['tang_thickness']), (cx, 0, b['slot_step'], b['slot_narrow'] - .3, h['tang_thickness']),
            (cx, 0, b['slot_end'] - .4, b['slot_wide'] - .4, h['tang_thickness']), (cx, 0, b['slot_end'] + 1, h['neck_width'], h['thickness']),
            (cx, 0, grip0 - 6, h['width'] * .8, h['thickness']), (cx, 0, grip0, h['width'], h['thickness'])]
    rows += ribbed(grip0, grip1, h['rib_pitch'], cx, h['width'], h['thickness'], h['rib_depth'])
    rows += [(cx, 0, grip1 + 1, h['width'], h['thickness']), (cx, 0, end - 8, h['width'] * .95, h['thickness']),
             (cx, 0, end - 2, h['width'] * .8, h['thickness']), (cx, 0, end, h['width'] * .45, h['thickness'] * .8)]
    handle = loft('No. 3 handle', rows, mats['steel'])
    return join('Scalpel No. 15 on No. 3 handle', [blade, handle])


def tissue_forceps(d, mats):
    """Adson pattern: two sprung leaves of flat stock joined at the heel, 1x2 teeth at the tip."""
    L, tip, t = d['overall_length'], d['tip_width'], d['leaf_thickness']
    arms = []
    for side in (-1, 1):
        def y(z):
            # Leaves sit apart at rest and meet at the welded heel.
            return side * (t / 2 + d['rest_gap'] / 2 * math.sin(math.pi * min(1, z / (L * .92))) ** .8 * (1 if z < L * .92 else 0))
        rows = [(0, y(0), 0, tip, t * .7), (0, y(4), 4, tip * 1.15, t), (0, y(14), 14, tip * 1.9, t),
                (0, y(d['shoulder']), d['shoulder'], tip * 2.4, t), (0, y(d['shoulder'] + 4), d['shoulder'] + 4, d['grip_width'], t)]
        z = d['shoulder'] + 6
        for row in ribbed(z, z + d['grip_length'], 1.2, 0, d['grip_width'], t * 1.6, t * .45):
            rows.append((0, y(row[2]) + side * t * .3, *row[2:]))
        z += d['grip_length'] + 1
        rows += [(0, y(z), z, d['grip_width'], t), (0, y(L * .92), L * .92, d['grip_width'] * .8, t),
                 (0, side * t / 2, L - 1, d['grip_width'] * .6, t), (0, side * t / 2, L, d['grip_width'] * .35, t)]
        leaf = loft(f'Adson leaf {side}', rows, mats['steel'], bevel=.04)
        teeth = [lathe('tooth', [(.16, 0), (.02, .55)], mats['steel'], 10, 0,
                       Matrix.Translation((x, y(0) - side * t * .3, .25)) @ Matrix.Rotation(side * math.pi / 2, 4, 'X'))
                 for x in ((0,) if side < 0 else (-.28, .28))]
        arms.append(join(f'Adson tissue forceps {"near" if side < 0 else "far"} leaf', [leaf, *teeth]))
    return arms


def elevator(d, mats):
    """Straight elevator: turned handle and shank, hollow-ground blade."""
    blade_l, shank_l, L = d['blade_length'], d['shank_length'], d['overall_length']
    w = d['tip_width']
    blade = loft('Elevator blade', [(0, 0, 0, w * .9, .25, 'crescent'), (0, 0, 1.2, w, .7, 'crescent'),
                                    (0, 0, blade_l * .6, w, 1.3, 'crescent'), (0, .5, blade_l, w, 2.4, 'crescent'),
                                    (0, 1.3, blade_l + 3, w, w, 'rect')], mats['steel'], flip=-1)
    r = d['handle_diameter'] / 2
    z1 = blade_l + 2
    z2 = z1 + shank_l
    shank = lathe('Elevator shank', [(w / 2 * .9, z1), (w / 2, z1 + 4), (d['shank_diameter'] / 2, z2 - 3), (d['shank_diameter'] / 2 + .6, z2)], mats['steel'],
                  matrix=Matrix.Translation((0, 1.3 - w * .1, 0)))
    profile = [(d['shank_diameter'] / 2 + .6, z2), (r * .62, z2 + 3), (r * .7, z2 + 10), (r * .86, z2 + 25)]
    profile += [(r * (1 if k % 2 else .93), z2 + 30 + k * 2.2) for k in range(18)]
    profile += [(r, L - 12), (r * .82, L - 4), (r * .45, L - .5), (.3, L)]
    handle = lathe('Elevator handle', profile, mats['steel'], matrix=Matrix.Translation((0, 1.3 - w * .1, 0)))
    return join('Straight dental elevator', [blade, shank, handle])


def extraction_forceps(d, mats):
    """Upper universal pattern: two forged arms crossing at a screw joint, hollow beaks."""
    L, joint, beak = d['overall_length'], d['joint_to_tip'], d['beak_width']
    arms = []
    for side in (-1, 1):
        rows = [(0, side * .9, 0, beak * .7, .9, 'crescent'), (0, side * 1.6, 3, beak, 1.9, 'crescent'),
                (0, side * 2.6, 9, beak, 2.6, 'crescent'), (0, side * 2.9, joint * .55, beak * 1.05, 3.4, 'crescent'),
                (0, side * 1.6, joint - 7, d['joint_width'] * .8, 4.2), (0, 0, joint, d['joint_width'], d['joint_thickness'] / 2),
                (0, -side * 2.4, joint + 9, d['handle_width'], d['handle_thickness']),
                (0, -side * 7.5, joint + 34, d['handle_width'], d['handle_thickness'])]
        z = joint + 36
        for row in ribbed(z, L - 28, 1.6, 0, d['handle_width'], d['handle_thickness'], .5):
            u = (row[2] - z) / (L - 28 - z)
            rows.append((0, -side * (7.5 + 4.5 * math.sin(math.pi * u)), *row[2:]))
        rows += [(0, -side * 7.5, L - 26, d['handle_width'], d['handle_thickness']), (0, -side * 5.5, L - 6, d['handle_width'] * .9, d['handle_thickness']),
                 (0, -side * 5, L, d['handle_width'] * .55, d['handle_thickness'] * .6)]
        arm = loft(f'Forceps arm {side}', rows, mats['steel'], bevel=.08, flip=-side)
        # Half-lap the two arms across the joint so they share one pivot plane.
        bm = bmesh.new()
        bm.from_mesh(arm.data)
        for v in bm.verts:
            if abs(v.co.z - joint) < 8:
                v.co.x += side * d['joint_thickness'] * .25 * (1 - abs(v.co.z - joint) / 8)
        bm.to_mesh(arm.data)
        bm.free()
        parts = [arm]
        if side > 0:
            parts.append(lathe('Joint screw', [(d['screw_diameter'] / 2 * .7, -d['joint_thickness'] * .62), (d['screw_diameter'] / 2, -d['joint_thickness'] * .55),
                                               (d['screw_diameter'] / 2, d['joint_thickness'] * .55), (d['screw_diameter'] / 2 * .7, d['joint_thickness'] * .62)],
                               mats['steel'], 32, .05, Matrix.Translation((0, 0, joint)) @ Matrix.Rotation(math.pi / 2, 4, 'Y')))
        arms.append(join(f'Extraction forceps {"labial" if side < 0 else "palatal"} arm', parts))
    return arms


def handpiece(d, mats):
    """High-speed turbine: turned head on the bur axis, angled neck, knurled sleeve, FG bur."""
    head_r, head_h = d['head_diameter'] / 2, d['head_height']
    shank_r, exposed = d['bur_shank_diameter'] / 2, d['bur_exposed']
    bur_head = d['bur_head_diameter'] / 2
    bur = lathe('FG bur shank', [(shank_r * .8, bur_head * 1.6), (shank_r, bur_head * 2.4), (shank_r, exposed + 2)], mats['steel'], 24, 0)
    grit = lathe('Round diamond', [(.05, 0), (bur_head * .6, bur_head * .2), (bur_head, bur_head), (bur_head * .6, bur_head * 1.8),
                                   (shank_r * .8, bur_head * 2.1)], mats['grit'], 24, 0)
    z = exposed
    head = lathe('Turbine head', [(shank_r + .5, z), (head_r * .55, z + .3), (head_r * .93, z + 1.2), (head_r, z + 2.6), (head_r, z + head_h - 3.2),
                                  (head_r * .96, z + head_h - 3), (head_r * .96, z + head_h - 2.6), (head_r, z + head_h - 2.4),
                                  (head_r * .97, z + head_h - .8), (head_r * .8, z + head_h), (.3, z + head_h + .15)], mats['steel'])
    # The sleeve leaves the head at right angles and bends at the contra-angle.
    axis = Matrix.Translation((0, 0, z + head_h * .52)) @ Matrix.Rotation(math.radians(90), 4, 'X')
    neck_l, body_l = d['neck_length'], d['overall_length'] - d['neck_length']
    neck = lathe('Neck', [(head_r * .5, head_r * .5), (head_r * .56, head_r * .95), (d['neck_diameter'] / 2, neck_l * .5), (d['neck_diameter'] / 2 + .4, neck_l)],
                 mats['steel'], matrix=axis)
    bend = axis @ Matrix.Translation((0, 0, neck_l)) @ Matrix.Rotation(math.radians(d['neck_angle']), 4, 'X')
    r = d['body_diameter'] / 2
    profile = [(d['neck_diameter'] / 2 + .4, 0), (r * .8, 6), (r, 16)]
    profile += [(r * (1 if k % 2 else .955), 18 + k * 1.1) for k in range(40)]
    profile += [(r, 63), (r * 1.04, body_l - 14), (r * 1.04, body_l - 3), (r * .9, body_l), (r * .5, body_l + .2)]
    body = lathe('Sleeve', profile, mats['steel'], matrix=bend)
    return join('High-speed handpiece with FG bur', [head, bur, grit, neck, body])


def needle_holder(d, mats):
    """Crile-Wood pattern: box joint, cross-hatched jaws, ring handles and ratchet."""
    L, joint, jaw = d['overall_length'], d['joint_to_tip'], d['jaw_width']
    ring_r = d['ring_inner_diameter'] / 2
    halves = []
    for side in (-1, 1):
        spread = lambda z: side * (1.2 + (d['ring_spacing'] / 2 - 1.2) * ((z - joint) / (L - ring_r * 2 - joint)) ** 1.25)
        rows = [(side * .0, side * .75, 0, jaw * .55, 1.3), (0, side * .85, joint * .5, jaw * .8, 1.6), (0, side * .9, joint - 6, jaw, 1.8),
                (side * .6, 0, joint - 2, d['box_width'], d['box_thickness']), (side * .6, 0, joint + 5, d['box_width'], d['box_thickness'])]
        for k in range(1, 9):
            z = joint + 5 + (L - ring_r * 2 - 3 - joint - 5) * k / 8
            rows.append((spread(z), 0, z, d['shank_width'], d['shank_thickness']))
        shank = loft(f'Needle holder half {side}', rows, mats['steel'], bevel=.06)
        bm = bmesh.new()
        bmesh.ops.create_circle(bm, segments=40, radius=ring_r + d['shank_thickness'] / 2)
        outer = list(bm.verts)
        made = bmesh.ops.create_circle(bm, segments=40, radius=ring_r)['verts']
        for a, b in zip(range(40), range(1, 41)):
            bm.faces.new((outer[a], outer[b % 40], made[b % 40], made[a]))
        up = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
        bmesh.ops.translate(bm, vec=(0, 0, d['shank_thickness'] * .9), verts=[g for g in up['geom'] if isinstance(g, bmesh.types.BMVert)])
        centre = Vector((spread(L - ring_r * 2 - 3) + side * ring_r * .55, d['shank_thickness'] * .45, L - ring_r - d['shank_thickness'] / 2))
        bmesh.ops.transform(bm, matrix=Matrix.Translation(centre) @ Matrix.Rotation(math.pi / 2, 4, 'X'), verts=bm.verts)
        loop = finish(bm, 'Finger ring', [mats['steel']], .25)
        z = L - ring_r * 2 - 9
        reach = abs(spread(z)) + 1.5
        bar = bmesh.new()
        bmesh.ops.create_cube(bar, size=1, matrix=Matrix.Translation((spread(z) - side * reach / 2, side * .7, z)) @ Matrix.Diagonal((reach, 1.2, 2.2, 1)))
        ratchet = finish(bar, 'Ratchet', [mats['steel']], .08)
        halves.append(join(f'Needle holder {"near" if side < 0 else "far"} half', [shank, loop, ratchet]))
    return halves


BUILDERS = dict(scalpel_15=scalpel, tissue_forceps_adson=tissue_forceps, elevator_straight=elevator,
                extraction_forceps_150=extraction_forceps, handpiece_highspeed=handpiece, needle_holder_crile_wood=needle_holder)
