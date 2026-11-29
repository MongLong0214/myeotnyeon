"""Master v1: break up the pulp-chamber margin of the sectioned molar.

One spatial warp, driven by the resting pulp wall, is applied to every section
state and to the chamber tissue (all shape keys), so the pieces stay registered.
Canals below the chamber floor are left alone: the instrument clearances were
measured against them.
"""
import bpy, bmesh
from pathlib import Path
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree

S = bpy.context.scene
pulp = S.objects['Chamber • wet tissue']
targets = [o for o in S.objects if o.type == 'MESH' and o.name.startswith('Section •')]

def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)

# Resting pulp wall: every face that is not part of the flat saw-cut cap.
rest = pulp.data
verts = [v.co.copy() for v in rest.vertices]
wall = [tuple(p.vertices) for p in rest.polygons if p.normal.y > -0.5]
tree = BVHTree.FromPolygons(verts, wall)

def offset(p):
    """Return (in-plane wall direction, scalar margin shift, weight, pulp-only retraction)."""
    q, n, _, dist = tree.find_nearest(p)
    if q is None or dist > 0.62:
        return None
    zf = smooth(0.35, 1.15, q.z)          # chamber only; fades out above the canal orifices
    if zf <= 0:
        return None
    w = (1 - smooth(0.04, 0.60, dist)) * zf
    s = (0.19 * noise.noise(q / 1.25 + Vector((3.1, 0, 1.7)))
         + 0.085 * noise.noise(q / 0.43 + Vector((7.3, 2.0, 0)))
         + 0.032 * noise.noise(q / 0.15 + Vector((0, 13.0, 5.5))))
    # Uneven shrinkage of the soft tissue away from the mineral wall.
    r = max(0.0, noise.noise(q / 0.7 + Vector((21.0, 4.0, 9.0))) + 0.08) * 0.20
    d = Vector((n.x, 0.0, n.z))
    return d, s, w, r, dist

def refine(me, passes=2):
    bm = bmesh.new(); bm.from_mesh(me)
    for _ in range(passes):
        bm.normal_update()
        cut = set()
        for f in bm.faces:
            if f.normal.y < -0.6:
                cut.update(v.index for v in f.verts)
        near = {}
        for v in bm.verts:
            q, n, _, dist = tree.find_nearest(v.co)
            near[v.index] = q is not None and dist < 0.42 and q.z > 0.3
        edges = [e for e in bm.edges
                 if near[e.verts[0].index] and near[e.verts[1].index]
                 and (e.verts[0].index in cut or e.verts[1].index in cut)
                 and e.calc_length() > 0.05]
        if not edges:
            break
        bmesh.ops.subdivide_edges(bm, edges=edges, cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        bm.verts.index_update()
    bm.to_mesh(me); bm.free(); me.update()

def warp(o, is_pulp):
    me = o.data
    before = len(me.vertices)
    refine(me)
    keys = me.shape_keys.key_blocks if me.shape_keys else None
    base = keys[0].data if keys else me.vertices
    moved = 0; peak = 0.0
    for i in range(len(me.vertices)):
        res = offset(base[i].co)
        if res is None:
            continue
        d, s, w, r, dist = res
        shift = s * w
        if is_pulp:
            shift -= r * (1 - smooth(0.0, 0.35, dist)) * smooth(0.35, 1.15, base[i].co.z)
        delta = d * shift
        if delta.length < 1e-5:
            continue
        moved += 1; peak = max(peak, delta.length)
        if keys:
            for k in keys:
                k.data[i].co = k.data[i].co + delta
        else:
            me.vertices[i].co = me.vertices[i].co + delta
    me.update()
    return before, len(me.vertices), moved, peak

# Sections first: they are warped against the untouched resting wall. The pulp goes last.
report = []
for o in targets:
    report.append((o.name, *warp(o, False)))
report.append((pulp.name, *warp(pulp, True)))
for r in report[:2] + report[-2:]:
    print('MARGIN', r[0], r[1], '->', r[2], 'moved', r[3], 'peak %.3f mm' % r[4])
print('MARGIN objects', len(report), 'max peak %.3f' % max(r[4] for r in report))
out = Path(bpy.data.filepath).with_name('rootcanal_master_v1.blend')
assert not out.exists() or bpy.app.background and __import__('os').environ.get('MASTER_REDO')
bpy.ops.wm.save_as_mainfile(filepath=str(out), copy=True)
print('MARGIN saved', out.name)
