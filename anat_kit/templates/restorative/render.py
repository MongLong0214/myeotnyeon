"""Render plates of cavity.blend. The shot (camera, sectioned or restored tooth, lesion reach, films) is applied per frame.

    Blender -b cavity.blend -P render.py -- A B [--alt] [--res 270] [--spp 4] [--skip] [--out DIR] [--cpu] [--only F F ...]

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
import paths

ap = argparse.ArgumentParser()
ap.add_argument('a', type=int); ap.add_argument('b', type=int); ap.add_argument('--alt', action='store_true'); ap.add_argument('--res', type=int, default=270)
ap.add_argument('--spp', type=int, default=4); ap.add_argument('--skip', action='store_true'); ap.add_argument('--out'); ap.add_argument('--cpu', action='store_true')
ap.add_argument('--only', type=int, nargs='*'); ap.add_argument('--nodof', action='store_true')
args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
S = bpy.context.scene; D = bpy.data; cam = S.camera
out = Path(args.out) if args.out else paths.CACHE / ('draft_alt' if args.alt else 'draft'); out.mkdir(parents=True, exist_ok=True)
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
front = D.node_groups['Caries front'].nodes
gel = D.materials['Etchant gel'].node_tree.nodes; bond = D.materials['Adhesive film'].node_tree.nodes
section = [o for o in S.objects if o.get('set') == 'section']; exterior = [o for o in S.objects if o.get('set') == 'exterior']
DIST = 63.


def apply(f, alt):
    name, t = SH.shot_of(f, alt)
    S.frame_set(0 if t < 0 else f)
    front['gD'].outputs[0].default_value, front['gE'].outputs[0].default_value = SH.growth(t if t < 0 else f)
    gl, ga, bl, ba = SH.films(0 if t < 0 else f)
    gel['level'].outputs[0].default_value = gl; gel['amount'].outputs[0].default_value = ga
    bond['level'].outputs[0].default_value = bl; bond['amount'].outputs[0].default_value = ba
    for o in section: o.hide_render = o.hide_viewport = name == 'restored'
    for o in exterior: o.hide_render = o.hide_viewport = name != 'restored'
    height, x, z, ang, el = SH.pose(name, t)
    aim = Vector((x, -.32, z)); d = Vector((math.sin(ang) * math.cos(el), -math.cos(ang) * math.cos(el), math.sin(el)))
    cam.location = aim + DIST * d; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 32 * DIST / height; cam.data.dof.focus_distance = DIST - .35
    bpy.context.view_layer.update()
    return name


anchors_path = out / 'anchors.json'
anchors = json.loads(anchors_path.read_text()) if anchors_path.exists() else {}
frames = args.only if args.only else range(args.a, args.b)
if args.alt and not args.only: frames = [f for f in frames if any(a <= f < b for a, b in SH.DISSOLVES)]
S.render.filepath = str(out / 'writing.png')
for f in frames:
    dest = out / f'{f:04d}.png'
    if args.skip and dest.exists(): continue
    start = time.monotonic(); name = apply(f, args.alt)
    if not args.alt:
        anchors.pop(str(f), None)
        for a, b, label, point, side in SH.CALLOUTS:
            if a <= f <= b:
                v = world_to_camera_view(S, cam, Vector(point))
                if not (8 < 540 * v.x < 532 and 310 < 960 * (1 - v.y) < 790): continue      # a label that leaves the safe field is dropped, not clamped
                anchors[str(f)] = dict(label=label, side=side, x=round(540 * v.x, 2), y=round(960 * (1 - v.y), 2), opacity=round(min(1., (f - a + 1) / 4., (b - f + 1) / 4.), 2))
    bpy.ops.render.render(write_still=True)
    (out / 'writing.png').replace(dest)
    print('PLATE', f, name, round(time.monotonic() - start, 2), flush=True)
if not args.alt: anchors_path.write_text(json.dumps(anchors, ensure_ascii=False))
print('RENDERDONE', args.a, args.b, 'alt' if args.alt else 'main', flush=True)
