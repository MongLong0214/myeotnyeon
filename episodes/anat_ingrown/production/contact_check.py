"""Deepest overlap of each visible instrument part with the toe, nail and drape, sampled through the film.
Blender -b ingrown.blend -P contact_check.py   -> contact_master.json ; also lists external files the scene uses."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = sys.argv + ['--']
exec(open(HERE + '/anim.py').read().split("if __name__ == '__main__':")[0])
from mathutils.bvhtree import BVHTree

def bvh(ob, dg):
    e = ob.evaluated_get(dg); me = e.to_mesh()
    try:
        vs = [e.matrix_world @ v.co for v in me.vertices]; me.calc_loop_triangles()
        tr = [tuple(t.vertices) for t in me.loop_triangles]
        return BVHTree.FromPolygons(vs, tr), vs, tr
    finally: e.to_mesh_clear()

worst = {}
for f in range(0, 810, 3):
    t, mode = state(f)
    if mode not in ('ext', 'surg'): continue
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    tools = [o for o in bpy.data.collections['TOOLS'].objects if o.type == 'MESH' and not o.hide_render]
    if not tools: continue
    tb = [(o, bvh(o, dg)) for o in tools]
    for name in ('Toe', 'Nail plate', 'Nail strip', 'Surgical drape'):
        if O[name].hide_render: continue
        tis, tv, tt = bvh(O[name], dg)
        for o, (ob_, ov, ot) in tb:
            pairs = ob_.overlap(tis)
            if not pairs: continue
            depth = 0.
            for vi in {v for a, _ in pairs for v in ot[a]}:
                hit = tis.find_nearest(ov[vi])
                if hit[0] is not None and (ov[vi] - hit[0]).dot(hit[1]) < 0: depth = max(depth, hit[3] * 1000)
            key = f'{o.name} | {name}'
            if depth > worst.get(key, (0, 0))[0]: worst[key] = (round(depth, 2), f)
ext = dict(images=[(i.name, i.filepath) for i in bpy.data.images if i.filepath], libraries=[l.filepath for l in bpy.data.libraries],
           materials=sorted(m.name for m in bpy.data.materials if m.users), fonts=[x.filepath for x in bpy.data.fonts if x.filepath != '<builtin>'])
json.dump(dict(unit='mm, deepest instrument vertex below the surface; frames 0-809 every third frame', worst=worst, scene_external=ext), open(HERE + '/contact_master.json', 'w'), indent=1, ensure_ascii=False)
for k, v in sorted(worst.items(), key=lambda kv: -kv[1][0]): print('PEN', k, v)
print('EXT', json.dumps(ext, ensure_ascii=False))
