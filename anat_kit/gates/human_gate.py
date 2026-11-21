"""Person-reads-as-human measurements. usage: Blender -b EPISODE.blend -P human_gate.py -- OUT.json   (then checks.human_reads_as_human on the JSON)
For the payoff frames (f872-f968 every 8) and the neutral ending frame (f1040): projected HumanBody silhouette height / band height, head top above the shoulder dot on screen,
lowest skull/jaw point vs the shoulder (A_Acro) height, and the ear distance in front of the shoulder along the facing axis (-y), measured on the person's own head and shoulder joints (the skeleton anchors, whose ending alignment is a screen-space one, are listed as anchor_gap)."""
import bpy, sys, json, numpy as np
from bpy_extras.object_utils import world_to_camera_view as w2c
out = sys.argv[sys.argv.index('--') + 1]; sc = bpy.context.scene; cam = sc.camera; D = bpy.data
def measure(f):
    sc.frame_set(f); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); e = D.objects['HumanBody'].evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world
    ps = [w2c(sc, cam, mw @ v.co) for v in list(me.vertices)[::3]]; e.to_mesh_clear()
    ys = np.array([1 - p.y for p in ps if -0.2 < p.x < 1.2]); top = float(max(0.0, ys.min())); bot = float(min(1.0, ys.max()))
    acro = D.objects['A_Acro'].matrix_world.translation; ear = D.objects['A_Ear'].matrix_world.translation
    sh_y = 1 - w2c(sc, cam, acro).y
    zs = [(D.objects[n].matrix_world @ v.co).z for n in ('Skull', 'Mandible') for v in list(D.objects[n].data.vertices)[::7]]
    rg = D.objects['HumanRig']; pb = rg.pose.bones; hd = pb['head']; ax = (hd.tail - hd.head).normalized(); ear_h = rg.matrix_world @ (hd.head + 0.085 * ax); sh_h = rg.matrix_world @ pb['upperarm_l'].head   # the PERSON's ear (0.085 m up the head axis from the head joint) and shoulder joint
    return {'f': f, 'anchor_gap': round(acro.y - ear.y, 4), 'band_h': round(bot - top, 3), 'head_above_shoulder': bool(top < sh_y - 0.02), 'skull_min_z': round(min(zs), 4), 'shoulder_z': round(acro.z, 4), 'ear_fwd': round(sh_h.y - ear_h.y, 4)}
res = {'payoff': [measure(f) for f in range(872, 969, 8)], 'neutral': measure(1040)}
json.dump(res, open(out, 'w'), indent=1); print('HUMANGATE', json.dumps(res)[:300])
