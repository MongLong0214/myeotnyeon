"""Render plates of cache/scene.blend. The plan state (camera, burn, acidity) is applied per frame.

    Blender -b scene.blend -P render.py -- A B [--alt] [--res 270] [--spp 4] [--skip] [--out DIR] [--cpu] [--only F F ...]

--alt renders, for every dissolve frame in [A, B), the incoming shot; compose.py blends it over the outgoing plate.
"""
import argparse, json, math, sys, time
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import paths
from prune import prunable
from state import State, DIST
if (json.loads(paths.PLAN.read_text()).get('subject') or {}).get('kind') == 'operative_field':      # an operative field is posed by render_field.py, same arguments
    import runpy; runpy.run_path(str(HERE / 'render_field.py'), run_name='__main__'); raise SystemExit(0)
ST = State()

ap = argparse.ArgumentParser()
ap.add_argument('a', type=int); ap.add_argument('b', type=int); ap.add_argument('--alt', action='store_true'); ap.add_argument('--res', type=int, default=270)
ap.add_argument('--spp', type=int, default=4); ap.add_argument('--skip', action='store_true'); ap.add_argument('--out'); ap.add_argument('--cpu', action='store_true')
ap.add_argument('--only', type=int, nargs='*'); ap.add_argument('--nodof', action='store_true')
ap.add_argument('--fast', action='store_true', help='draft preset (owner, 29 Nov): fewest bounces, no subsurface')
args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
S = bpy.context.scene; D = bpy.data; cam = S.camera
out = Path(args.out) if args.out else paths.CACHE / ('draft_alt' if args.alt else 'draft'); out.mkdir(parents=True, exist_ok=True)
if not args.cpu:
    prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'METAL'; prefs.refresh_devices()
    for d in prefs.devices: d.use = d.type == 'METAL'
    if hasattr(prefs, 'metalrt'): prefs.metalrt = 'ON'
    S.cycles.device = 'GPU'
else: S.cycles.device = 'CPU'
S.cycles.samples = args.spp; S.cycles.use_adaptive_sampling = args.spp > 8; S.cycles.adaptive_min_samples = 6
S.cycles.use_denoising = True; S.cycles.denoiser = 'OPENIMAGEDENOISE'
S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = args.res, args.res * 16 // 9, 100
S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'; S.render.image_settings.compression = 15
S.render.use_persistent_data = True; cam.data.dof.use_dof = not args.nodof
S.render.use_motion_blur = False
if args.fast:
    S.cycles.max_bounces = 3; S.cycles.diffuse_bounces = 1; S.cycles.glossy_bounces = 2; S.cycles.transmission_bounces = 2; S.cycles.use_adaptive_sampling = False
    for m in D.materials:
        b = m.node_tree.nodes.get('Principled BSDF') if m.use_nodes else None
        if b: b.inputs['Subsurface Weight'].default_value = 0

# cache/tune.json holds this film's scene settings found by the probe: {backdrop: value factor of the surroundings, world: strength factor, lights: {name: energy factor}}.
TUNE = json.loads((paths.CACHE / 'tune.json').read_text()) if (paths.CACHE / 'tune.json').exists() else {}
for m in D.materials:
    if m.name in ('Body cavity', 'Backdrop') and TUNE.get('backdrop', 1) != 1:
        for n in m.node_tree.nodes:
            if n.type == 'VALTORGB':
                for e in n.color_ramp.elements: e.color = (*[c * TUNE['backdrop'] for c in e.color[:3]], 1)
if S.world and TUNE.get('world', 1) != 1: S.world.node_tree.nodes['Background'].inputs[1].default_value *= TUNE['world']
for o in D.objects:
    if o.type == 'LIGHT' and o.name in TUNE.get('lights', {}): o.data.energy *= TUNE['lights'][o.name]

from mathutils import Matrix


def apply(f, alt):
    shot, t = ST.shot_of(f, alt)
    S.frame_set(ST.scene_frame(t))
    for material, values in ST.drive(t).items():
        nodes = D.node_groups[material[1:]].nodes if material.startswith('@') else D.materials[material].node_tree.nodes     # '@Name' is a node group shared by materials
        for name, value in values.items():
            if hasattr(value, '__len__'):                      # a point: the three sockets of a Combine XYZ node
                for k in range(3): nodes[name].inputs[k].default_value = value[k]
            else: nodes[name].outputs[0].default_value = value
    aim, d, height = ST.camera(shot, t)
    for c in D.collections:      # parts of shots of one scale only (build_parts): shown while this camera's field (mm) is within the collection's field_min .. field_max
        lo, hi = c.get('field_min'), c.get('field_max')
        if lo is not None or hi is not None: c.hide_render = not ((lo or 0.) <= height <= (hi if hi is not None else 1e9))
    aim, d = Vector(aim), Vector(d).normalized()
    right, up = (Vector(v) for v in ST.frame_up(np.array(d), getattr(ST, '_roll', 0.)))
    cam.matrix_world = Matrix.Translation(aim + ST.dist * d) @ Matrix((right, up, d)).transposed().to_4x4()
    cam.data.lens = 32 * ST.dist / height; cam.data.dof.focus_distance = ST.dist - min(2., .15 * height)
    bpy.context.view_layer.update()
    return 'shot %d' % shot


frames = args.only if args.only else range(args.a, args.b)
if args.alt and not args.only: frames = [f for f in frames if any(a <= f < b for a, b in ST.dissolves)]
todo = [f for f in frames if not (args.skip and (out / f'{f:04d}.png').exists())]
if todo:      # per-frame meshes hidden in every frame of this chunk are deleted: same pixels, about 2x faster
    seen = []
    for f in todo:
        apply(f, args.alt); seen.append({i.object.original.name for i in bpy.context.evaluated_depsgraph_get().object_instances})
    gone = prunable([o.name for o in D.objects if o.type == 'MESH'], seen)
    for n in gone: D.objects.remove(D.objects[n], do_unlink=True)
    print('PRUNED', len(gone), flush=True)
S.render.filepath = str(out / 'writing.png')
for f in frames:
    dest = out / f'{f:04d}.png'
    if args.skip and dest.exists(): continue
    start = time.monotonic(); name = apply(f, args.alt)
    bpy.ops.render.render(write_still=True)
    (out / 'writing.png').replace(dest)
    print('PLATE', f, name, round(time.monotonic() - start, 2), flush=True)
print('RENDERDONE', args.a, args.b, 'alt' if args.alt else 'main', flush=True)
