"""Pose the CC0 MPFB hand into a grip and export it (verts in mm, hand frame) for the gloved-hand props.
Blender -b --factory-startup -P make_hand.py -- <curl_axis> """
import bpy, sys, math, numpy as np
from mathutils import Matrix, Vector as V
bpy.ops.wm.open_mainfile(filepath='/Users/isaac/projects/verdict-kr/work/anat_kit/assets/mpfb/human_mpfb.blend')
rig = bpy.data.objects['HumanRig']; body = bpy.data.objects['HumanBody']
argv = sys.argv[sys.argv.index('--') + 1:]; axis = argv[0] if argv else 'X'; sign = float(argv[1]) if len(argv) > 1 else 1
names = [b.name for b in rig.pose.bones if b.name.endswith('_r')]
print('RBONES', names)
for pb in rig.pose.bones:
    n = pb.name
    if not n.endswith('_r'): continue
    pb.rotation_mode = 'XYZ'
    seg = n.split('_')[-2] if n.count('_') >= 2 else ''
    for finger, amt in (('index', (48, 62, 38)), ('middle', (55, 66, 40)), ('ring', (60, 68, 42)), ('pinky', (64, 70, 44)), ('thumb', (18, 26, 30))):
        if n.startswith(finger) and seg in ('01', '02', '03'):
            a = math.radians(amt[int(seg) - 1]) * sign
            pb.rotation_euler = (a if axis == 'X' else 0, a if axis == 'Y' else 0, a if axis == 'Z' else 0)
print('ROT', axis, sign, rig.pose.bones['index_02_r'].rotation_euler[:], rig.pose.bones['index_02_r'].tail[:])
print('VL', rig.name in bpy.context.view_layer.objects, body.name in bpy.context.view_layer.objects, rig.hide_viewport, [m.object.name if m.object else None for m in body.modifiers], [m.show_viewport for m in body.modifiers])
for m in body.modifiers: m.show_viewport = True; m.object = rig
print('ANIM', rig.animation_data and rig.animation_data.action, [c.type for c in rig.pose.bones['index_01_r'].constraints], rig.data.pose_position)
rig.animation_data_clear(); rig.data.pose_position = 'POSE'
bpy.context.scene.frame_set(bpy.context.scene.frame_current); bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); me = ev.to_mesh()
groups = {g.index: g.name for g in body.vertex_groups}
keep = set()
for v in body.data.vertices:
    w = {groups[g.group]: g.weight for g in v.groups}
    hand = sum(wt for nm, wt in w.items() if nm.endswith('_r') and any(k in nm for k in ('hand', 'index', 'middle', 'ring', 'pinky', 'thumb')))
    arm = w.get('lowerarm_r', 0)
    if hand > .05 or arm > .5: keep.add(v.index)
P = np.array([(ev.matrix_world @ me.vertices[i].co)[:] for i in sorted(keep)]) * 1000
idx = {i: k for k, i in enumerate(sorted(keep))}
faces = [[idx[i] for i in p.vertices] for p in me.polygons if all(i in keep for i in p.vertices)]
isarm = np.array([sum(g.weight for g in body.data.vertices[i].groups if groups[g.group] == 'lowerarm_r') > .5 for i in sorted(keep)])
mw = rig.matrix_world
re = rig.evaluated_get(dg); hb = re.pose.bones['hand_r']; mid = re.pose.bones['middle_01_r']; idxb = re.pose.bones['index_01_r']; pk = re.pose.bones['pinky_01_r']
o = np.array((mw @ mid.head)[:]) * 1000; wrist = np.array((mw @ hb.head)[:]) * 1000
fx = o - wrist; fx /= np.linalg.norm(fx)                                  # wrist -> knuckles
kn = np.array((mw @ idxb.head)[:]) * 1000 - np.array((mw @ pk.head)[:]) * 1000; kn -= fx * kn.dot(fx); kn /= np.linalg.norm(kn)   # pinky -> index
nz = np.cross(fx, kn)
R = np.stack([fx, kn, nz], 1)
Q = (P - o) @ R
np.savez('/Users/isaac/projects/verdict-kr/work/episodes/anat_trach/production/hand_grip.npz', P=Q, faces=np.array([f + [-1] * (4 - len(f)) for f in faces]), arm=isarm)
tips = {f: (np.array((mw @ re.pose.bones[f + '_03_r'].tail)[:]) * 1000 - o) @ R for f in ('index', 'middle', 'pinky', 'thumb')}
print('HAND verts', len(Q), 'bbox', Q.min(0).round(0), Q.max(0).round(0), 'tips', {k: v.round(0).tolist() for k, v in tips.items()})
