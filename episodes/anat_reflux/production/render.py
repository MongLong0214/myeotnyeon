"""Render plates of reflux.blend. The shot (camera, burn reach, erosion, acidity) is applied per frame.

    Blender -b reflux.blend -P render.py -- A B [--alt] [--res 270] [--spp 4] [--skip] [--out DIR] [--cpu] [--only F F ...]

--alt renders, for every dissolve frame in [A, B), the incoming shot; compose.py blends it over the outgoing plate.
"""
import argparse, json, math, sys, time
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shots as SH
import motion as M

ap = argparse.ArgumentParser()
ap.add_argument('a', type=int); ap.add_argument('b', type=int); ap.add_argument('--alt', action='store_true'); ap.add_argument('--res', type=int, default=270)
ap.add_argument('--spp', type=int, default=4); ap.add_argument('--skip', action='store_true'); ap.add_argument('--out'); ap.add_argument('--cpu', action='store_true')
ap.add_argument('--only', type=int, nargs='*'); ap.add_argument('--nodof', action='store_true')
args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
S = bpy.context.scene; D = bpy.data; cam = S.camera
out = Path(args.out) if args.out else HERE / '.cache' / ('draft_alt' if args.alt else 'draft'); out.mkdir(parents=True, exist_ok=True)
if not args.cpu:
    prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'METAL'; prefs.refresh_devices()
    for d in prefs.devices: d.use = d.type == 'METAL'
    S.cycles.device = 'GPU'
else: S.cycles.device = 'CPU'
S.cycles.samples = args.spp; S.cycles.use_adaptive_sampling = args.spp > 8; S.cycles.adaptive_min_samples = 6
S.cycles.use_denoising = True; S.cycles.denoiser = 'OPENIMAGEDENOISE'
S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = args.res, args.res * 16 // 9, 100
S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'; S.render.image_settings.compression = 15
S.render.use_persistent_data = True; cam.data.dof.use_dof = not args.nodof
burn = D.materials['Mucosa'].node_tree.nodes; acid = D.materials['Gastric acid'].node_tree.nodes


def apply(f, alt):
    name, t = SH.shot_of(f, alt)
    scene_frame, clock = SH.state(t)
    S.frame_set(scene_frame)
    burn['reach'].outputs[0].default_value, burn['erosion'].outputs[0].default_value = M.burn(clock)
    acid['acidity'].outputs[0].default_value = 1 - .8 * min(1., max(0., (clock % M.N - 612) / 90.)) * (1 - min(1., max(0., (clock % M.N - 860) / 30.)))
    aim, d, height = SH.camera(name, t)
    aim, d = Vector(aim), Vector(d)
    cam.location = aim + SH.DIST * d; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 32 * SH.DIST / height; cam.data.dof.focus_distance = SH.DIST - 2
    bpy.context.view_layer.update()
    return name


frames = args.only if args.only else range(args.a, args.b)
if args.alt and not args.only: frames = [f for f in frames if any(a <= f < b for a, b in SH.DISSOLVES)]
S.render.filepath = str(out / 'writing.png')
for f in frames:
    dest = out / f'{f:04d}.png'
    if args.skip and dest.exists(): continue
    start = time.monotonic(); name = apply(f, args.alt)
    bpy.ops.render.render(write_still=True)
    (out / 'writing.png').replace(dest)
    print('PLATE', f, name, round(time.monotonic() - start, 2), flush=True)
print('RENDERDONE', args.a, args.b, 'alt' if args.alt else 'main', flush=True)
