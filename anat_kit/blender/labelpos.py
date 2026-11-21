"""Projects every anchor empty named in episode.json labels to band-normalised screen coordinates, per frame.
usage: Blender -b X.blend -P labelpos.py -- EPISODE_DIR   -> EPISODE_DIR/label_pos.json  {frame: {anchor: [x, y]}}  (x,y in 0..1, y from the top)
Labels are drawn in 2D (labels2d.py) above the finished 3D frames, so nothing in the scene can occlude them."""
import bpy, json, sys
from bpy_extras.object_utils import world_to_camera_view
E = sys.argv[sys.argv.index('--') + 1]; ep = json.load(open(E + '/episode.json')); sc = bpy.context.scene; cam = sc.camera
names = sorted({l[k] for l in ep.get('labels', []) for k in ('anchor', 'anchor2') if l.get(k)}); out = {}
frames = sorted({f for l in ep.get('labels', []) for f in range(l['f0'], l['f1'] + 1)})
for f in frames:
    sc.frame_set(f); bpy.context.view_layer.update(); row = {}
    for n in names:
        c = world_to_camera_view(sc, cam, bpy.data.objects[n].matrix_world.translation); row[n] = [round(c.x, 4), round(1 - c.y, 4)]
    out[f] = row
json.dump(out, open(E + '/label_pos.json', 'w')); print('LABELPOS', len(out), 'frames', names)
