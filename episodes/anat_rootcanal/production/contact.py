"""Measure visible instruments and fitted points against the evaluated tooth and supporting tissue."""
from pathlib import Path
import json
import os
import sys

import bpy

episode = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(episode.parents[1] / 'anat_kit/gates'))
from penetration_gate import MeshCache, measure, use_render_modifiers

scene = bpy.context.scene
instruments = [o for o in scene.objects if o.get('instrument') or o.name.startswith(('Gutta-percha point', 'Dental dam wire frame', 'Bent irrigation connection', 'Clamp check forceps shank'))]
targets = [o for o in scene.objects if o.get('mineralized') or o.name.startswith(('FJ1253', 'M1 • periodontal ligament', 'Bonded access core', 'Prepared access core', 'Ceramic crown in section'))]
use_render_modifiers(instruments + targets)
cache = MeshCache()
# Static smoothing has the same evaluated geometry on every frame. Keep the evaluated
# mesh and recheck its world transform for a seated or translated restoration.
static_smooth = {o.name for o in targets if not o.data.shape_keys and o.modifiers
                 and all(m.type in ('SMOOTH','SUBSURF','BEVEL','WEIGHTED_NORMAL') for m in o.modifiers)}
surface_cache = {}
def surface(obj, graph, frame):
    if obj.name not in static_smooth:
        return cache.get(obj,graph,frame)
    pose = tuple(tuple(row) for row in obj.evaluated_get(graph).matrix_world)
    old = surface_cache.get(obj.name)
    if old is None or old[0] != pose:
        surface_cache[obj.name] = (pose,cache.get(obj,graph,frame))
    return surface_cache[obj.name][1]
last_time = {}
measurements = {}
frames = []
requested = os.getenv('CONTACT_FRAMES')
indices = [int(i) for i in requested.split(',')] if requested else range(scene.frame_start, scene.frame_end + 1)
for f in indices:
    scene.frame_set(f)
    graph = bpy.context.evaluated_depsgraph_get()
    tools = [o for o in instruments if not o.hide_render]
    tissue = [o for o in targets if not o.hide_render] if tools else []
    for o in tools:
        keys = o.data.shape_keys
        if keys and not keys.use_relative and keys.eval_time != last_time.get(o.name):
            cache.local.pop(o.name, None)
            cache.world.pop(o.name, None)
            last_time[o.name] = keys.eval_time
    rows = []
    for tool in tools:
        a = cache.get(tool, graph, f)
        for target in tissue:
            pair = (tool.name, target.name)
            b = surface(target, graph, f)
            old = measurements.get(pair)
            if old and old[0] is a and old[1] is b:
                depth, count = old[2:]
            else:
                depth, count = measure(a, b)
                measurements[pair] = (a, b, depth, count)
            if depth or count:
                rows.append(dict(tool=tool.name, target=target.name, depth_mm=round(depth, 6), crossings=count))
    frames.append(dict(frame=f, pairs=len(tools)*len(tissue), contacts=rows))
    if requested or f % 30 == 0:
        print('CONTACT', f, [(r['tool'],r['target'],r['depth_mm']) for r in rows if r['depth_mm'] > .2], flush=True)

peak = max((r['depth_mm'] for frame in frames for r in frame['contacts']), default=0)
failed = [frame['frame'] for frame in frames if any(r['depth_mm'] > .2 for r in frame['contacts'])]
second = Path(bpy.data.filepath).stem == 'rootcanal_draft2'
out = episode / (('production/.cache/d2-tests/contact-sample.json' if requested else 'production/penetration_draft2.json') if second else ('production/.cache/contact-sample.json' if requested else 'penetration_report.json'))
if Path(bpy.data.filepath).stem == 'rootcanal_draft3':
    out = episode / ('production/.cache/d3/contact-sample.json' if requested else 'production/penetration_draft3.json')
out.write_text(json.dumps(dict(ok=not failed, threshold_mm=.2, max_depth_mm=peak, failed_frames=failed, frames=frames), ensure_ascii=False))
print('RESULT', out, peak, len(failed), flush=True)
