"""Render native motion, or selected full-size exposures, from the draft-two scene."""
import os
from itertools import groupby
from pathlib import Path
import bpy
EP=Path(__file__).resolve().parents[1];C=EP/'production/.cache'
S=bpy.context.scene
mode=os.environ.get('D2_MODE','look')
third=Path(bpy.data.filepath).stem=='rootcanal_draft3'
variant='draft3' if third else 'draft2'
proof_root='d3/' if third else 'd2-tests/'
out=C/(proof_root+os.environ.get('D2_PASS','proof') if mode=='look' else variant+('_reveal' if mode=='reveal' else ''))
if 'D2_OUT' in os.environ:out=Path(os.environ['D2_OUT']).resolve()
out.mkdir(exist_ok=True,parents=True)
pref=bpy.context.preferences.addons['cycles'].preferences;pref.compute_device_type='METAL';pref.refresh_devices()
assert any(d.type=='METAL' for d in pref.devices)
for d in pref.devices:d.use=d.type=='METAL'
S.cycles.device='GPU';S.cycles.samples=int(os.environ.get('D2_SPP',32 if mode=='look' else 9))
S.cycles.adaptive_min_samples=5 if mode=='look' else 3
S.cycles.use_denoising=True;S.cycles.denoiser='OPENIMAGEDENOISE';S.cycles.denoising_use_gpu=True
S.render.resolution_percentage=int(os.getenv('LOOK_PERCENT','100')) if mode=='look' else 50;S.render.use_persistent_data=True
S.render.image_settings.file_format='PNG';S.render.image_settings.compression=10;S.render.image_settings.color_mode='RGB'
S.render.filepath=str(out/'####');S.render.use_overwrite=True;S.render.use_placeholder=False
if mode=='reveal':
    for o in S.objects:
        ext=o.name.startswith('Restored exterior •')
        if not ext and not o.name.startswith(('Prepared M1 section','Prepared access core','Ceramic crown in section','Sealer interface','Trimmed gutta-percha')):continue
        for layer in o.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        if fc.data_path in ('hide_render','hide_viewport'):fc.mute=True
    for f in range(862,875):
        S.frame_set(f)
        for o in S.objects:
            if o.name.startswith('Restored exterior •'):o.hide_render=o.hide_viewport=f>=868
            elif o.name.startswith(('Prepared M1 section','Prepared access core','Ceramic crown in section','Sealer interface','Trimmed gutta-percha')):o.hide_render=o.hide_viewport=f<868
        S.render.filepath=str(out/f'{f:04}.png');bpy.ops.render.render(write_still=True)
else:
    frames=sorted(set((int(n) for n in os.environ['D2_FRAMES'].split(',') if n.strip()))) if 'D2_FRAMES' in os.environ else ([0,76,125,152,200,245,325,388,446,547,641,784,882] if mode=='look' else range(930))
    pending=[]
    for f in frames:
        p=out/f'{f:04}.png'
        if p.exists() and p.stat().st_size>12:
            with p.open('rb') as src:
                src.seek(-12,2)
                if src.read()==b'\0\0\0\0IEND\xaeB\x60\x82':continue
        pending.append(f)
    if mode=='look':
        for f in pending:
            S.frame_set(f);S.render.filepath=str(out/f'{f:04}.png');bpy.ops.render.render(write_still=True)
    else:
        for _,group in groupby(enumerate(pending),lambda p:p[1]-p[0]):
            run=[f for _,f in group];S.frame_start=run[0];S.frame_end=run[-1];bpy.ops.render.render(animation=True)
