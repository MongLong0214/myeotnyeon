"""Person-reads-as-human measurements. usage: Blender -b EPISODE.blend -P human_gate.py -- OUT.json   (then checks.human_reads_as_human on the JSON)
For the payoff frames (f872-f968 every 8) and the neutral ending frame (f1040): projected HumanBody silhouette height / band height, head top above the shoulder dot on screen,
lowest skull/jaw point vs the shoulder (A_Acro) height, and the ear distance in front of the shoulder along the facing axis (-y), measured on the person's own head and shoulder joints (the skeleton anchors, whose ending alignment is a screen-space one, are listed as anchor_gap)."""
import bpy, sys, json, os, numpy as np
from bpy_extras.object_utils import world_to_camera_view as w2c
out = sys.argv[sys.argv.index('--') + 1]; sc = bpy.context.scene; cam = sc.camera; D = bpy.data
def measure(f):
    sc.frame_set(f); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); ps = []
    for nm in ('Skin.001', 'Outfit', 'Hair underlay'):
        e = D.objects[nm].evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world; ps += [w2c(sc, cam, mw @ v.co) for v in list(me.vertices)[::3]]; e.to_mesh_clear()
    ys = np.array([1 - p.y for p in ps if -0.2 < p.x < 1.2]); top = float(max(0.0, ys.min())); bot = float(min(1.0, ys.max()))
    acro = D.objects['A_Acro'].matrix_world.translation; ear = D.objects['A_Ear'].matrix_world.translation
    sh_y = 1 - w2c(sc, cam, acro).y
    zs = [(D.objects[n].matrix_world @ v.co).z for n in ('Skull', 'Mandible') for v in list(D.objects[n].data.vertices)[::7]]
    gap = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), 'scene_dump.json')))['EarShoulderGapCm'][str(f)] / 100.0   # anchors.json ear-ahead-of-shoulder x scale, written by build.py
    return {'f': f, 'anchor_gap': round(acro.y - ear.y, 4), 'band_h': round(bot - top, 3), 'head_above_shoulder': bool(top < sh_y - 0.02), 'skull_min_z': round(min(zs), 4), 'shoulder_z': round(acro.z, 4), 'ear_fwd': round(gap, 4)}
def cord_zfade():
    m = [m for m in D.objects['SpinalCord'].data.materials if m]; return any(n.type == 'SEPXYZ' for mm in m for n in mm.node_tree.nodes)
# frames come from the episode itself (clips differ in length): payoff = the gap-marker window, neutral = the last frame the person is fully visible
_ep = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), 'episode.json'))); _sd = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), 'scene_dump.json')))
_gap = [l for l in _ep['labels'] if l['kind'] == 'gap'][0]; _hf = _sd['HumanFade']; _neutral = max(int(k) for k, v in _hf.items() if v >= 0.99 and int(k) > _gap['f1'])
res = {'cord_zfade': cord_zfade(), 'payoff': [measure(f) for f in range(_gap['f0'], _gap['f1'] + 1, 8)], 'neutral': measure(_neutral)}
json.dump(res, open(out, 'w'), indent=1); print('HUMANGATE', json.dumps(res)[:300])
