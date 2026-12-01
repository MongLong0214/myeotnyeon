"""Three stills of the hand part (warehouse/fieldkit/hand.py) in the fishhook master's drape, light, render settings and grade (gamma .8355, contrast .1187, sat .95).

    Blender -b --factory-startup -P render_hand_stills.py -- OUT_DIR [--res 540] [--spp 48] [--views whole three_quarter palm_base] [--cpu]

Renders the ungraded plates at twice the final size (1080 x 1920) to OUT_DIR/<view>_raw.png; hand_sheet.py (the kit's venv: it needs PIL) grades them with the fishhook master's grade (gamma .8355,
contrast .1187, sat .95, from its cache/grade.json), scales them to 540 x 960 and makes the comparison sheet.
"""
import argparse
import sys
from pathlib import Path
import bpy
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'warehouse'))
from fieldkit import hand as HD

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--res', type=int, default=540); ap.add_argument('--spp', type=int, default=48)
ap.add_argument('--views', nargs='*', default=['whole', 'three_quarter', 'palm_base']); ap.add_argument('--cpu', action='store_true')
ap.add_argument('--levels', type=int, default=3)
args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
sc = HD.build_scene(S, levels=args.levels)
r = S.render; r.resolution_x = args.res * 2; r.resolution_y = args.res * 2 * 16 // 9; r.resolution_percentage = 100
r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'
c = S.cycles; c.samples = args.spp; c.use_adaptive_sampling = False; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
c.max_bounces = 8; c.transmission_bounces = 8; c.transparent_max_bounces = 8; c.glossy_bounces = 4; c.diffuse_bounces = 3
c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 6
S.view_settings.exposure = -.55
r.use_persistent_data = True
if not args.cpu:
    prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'METAL'; prefs.refresh_devices()
    for d in prefs.devices: d.use = d.type == 'METAL'
    c.device = 'GPU'
else: c.device = 'CPU'
for v in args.views:
    HD.place_camera(v)
    bpy.context.view_layer.update()
    r.filepath = str(out / (v + '_raw.png'))
    bpy.ops.render.render(write_still=True)
    print('rendered', v, flush=True)
