"""Apply the local field and specimen finishes before the registered shot is built."""
import json
import math
from pathlib import Path
import runpy
import sys

import bpy

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import dentin_texture
from field_surfaces import clear_specimen, coat_margins, lay_reflected_flap, shape_retromolar_fold
from photographic_dentin import sampled_patch

spec = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
shot = spec['catalog_shot']
if spec.get('dentin_image'):
    path = Path(spec['dentin_image'])
    source = json.loads(path.with_suffix('.json').read_text())
    dentin_texture.photograph = sampled_patch(str(path),source['crop_xyxy'])
if shot!='specimen':
    lay_reflected_flap()
    shape_retromolar_fold()
if shot in ('deliver_first_root','deliver_root','irrigate') or (spec.get('apical_profile') and shot in ('fracture','separate','elevate')):
    coat_margins()
if shot=='specimen':
    clear_specimen()
runpy.run_path(str(here/spec['surface_base']),run_name='__main__')

if spec['mode']=='audit' and shot in ('deliver_first_root','specimen'):
    from field_visibility import cheek_window, tray_release
    path = Path(spec['out'])/'geometry.json'
    result = json.loads(path.read_text())
    source = json.loads(Path(spec['audit']).read_text())['frames']
    scene,camera = bpy.context.scene,bpy.data.objects[spec['camera']]
    if shot=='deliver_first_root':
        clock = source[spec['start']-1+56]['source_frame']
        scene.frame_set(math.floor(clock),subframe=clock%1)
        result['cheek_window'] = dict(pose=56,pixel_samples=cheek_window(scene,camera))
    else:
        result['tray_visibility'] = tray_release(result,scene,camera,source)
    path.write_text(json.dumps(result,ensure_ascii=False))
