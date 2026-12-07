"""Render plates of cache/scene.blend for an operative_field plan (dispatched from render.py). Same arguments as render.py.

The frame is posed by the field's operate.apply (fieldkit.operate for the toe, finger_operate for the fingertip) on the field's clock (FieldState.master_time), the camera is FieldState.camera, the lights are the master's rig.
"""
import argparse, json, sys, time
from pathlib import Path
import numpy as np
import bpy
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / 'warehouse'))
import paths
from state import State
import importlib
from fieldkit import rig

ST = State()
operate = importlib.import_module(__import__('fstate').KITS[ST.field]['operate'])      # the module that poses this field's scene
ap = argparse.ArgumentParser()
ap.add_argument('a', type=int); ap.add_argument('b', type=int); ap.add_argument('--alt', action='store_true'); ap.add_argument('--res', type=int, default=270)
ap.add_argument('--spp', type=int, default=4); ap.add_argument('--skip', action='store_true'); ap.add_argument('--out'); ap.add_argument('--cpu', action='store_true')
ap.add_argument('--only', type=int, nargs='*'); ap.add_argument('--nodof', action='store_true'); ap.add_argument('--fast', action='store_true')
args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
S = bpy.context.scene; D = bpy.data
out = Path(args.out) if args.out else paths.CACHE / ('draft_alt' if args.alt else 'draft'); out.mkdir(parents=True, exist_ok=True)
r = S.render; r.resolution_x = args.res; r.resolution_y = args.res * 16 // 9; r.resolution_percentage = 100
r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'; r.image_settings.compression = 15
c = S.cycles; c.samples = args.spp; c.use_adaptive_sampling = False; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
c.max_bounces = 8; c.transmission_bounces = 8; c.transparent_max_bounces = 8; c.glossy_bounces = 4; c.diffuse_bounces = 3
c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 6
S.view_settings.exposure = -.55
r.use_persistent_data = True; r.use_motion_blur = False
if args.fast:      # the draft preset: the master's draft was 4 samples, no depth of field; fewer bounces and no subsurface here
    c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transmission_bounces = 2; c.transparent_max_bounces = 4
if not args.cpu:
    prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'METAL'; prefs.refresh_devices()
    for d in prefs.devices: d.use = d.type == 'METAL'
    c.device = 'GPU'
    c.denoising_use_gpu = True      # OIDN on Metal avoids returning every native plate to the busy CPU
else: c.device = 'CPU'
# tune.json from the probe: 'backdrop' scales the drape's colour, 'world' the light of the room
TUNE = json.loads((paths.CACHE / 'tune.json').read_text()) if (paths.CACHE / 'tune.json').exists() else {}
if TUNE.get('backdrop', 1) != 1:
    for n in D.materials['Slate surgical drape'].node_tree.nodes:
        if n.type == 'VALTORGB':
            for e in n.color_ramp.elements: e.color = (*[v * TUNE['backdrop'] for v in e.color[:3]], 1)
if TUNE.get('world', 1) != 1: S.world.node_tree.nodes['Background'].inputs[1].default_value *= TUNE['world']


def apply(f, alt):
    shot, t = ST.shot_of(f, alt)
    mode = ST.modes[shot]
    operate.apply(ST.master_time(t), mode)
    aim, d, height = ST.camera(shot, t)
    forward = -d; right = np.cross(forward, ST.basis[2]); right /= np.linalg.norm(right); up = np.cross(right, forward)
    rig.place(mode, aim, right, up, d, ST.distance(height), height, nodof=args.nodof or True)
    getattr(operate, 'after_place', lambda m: None)(mode)
    bpy.context.view_layer.update()
    return f'shot {shot} {mode}'


frames = args.only if args.only else range(args.a, args.b)
if args.alt and not args.only: frames = [f for f in frames if any(a <= f < b for a, b in ST.dissolves)]
S.render.filepath = str(out / 'writing.png')
for f in frames:
    dest = out / f'{f:04d}.png'
    if args.skip and dest.exists(): continue
    start = time.monotonic(); name = apply(f, args.alt)
    bpy.ops.render.render(write_still=True)
    (out / 'writing.png').replace(dest)
    print('PLATE', f, name, round(time.monotonic() - start, 2), flush=True)
print('RENDERDONE', args.a, args.b, 'alt' if args.alt else 'main', flush=True)
