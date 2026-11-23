"""Keep the held needle and trailing strand visible as they withdraw from the flap."""
import json
import math
import runpy
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

spec=json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
scene=bpy.context.scene
O=bpy.data.objects
source=json.loads(Path(spec['audit']).read_text())['frames']
cam=O[spec['camera']]
needle=O['Suture needle pivot']
holder=O['Needle holder']
trail=O['Braided thread trailing the curved needle']
steel=[O['3/8-circle stainless suture needle'],*holder.children]
shown=[*steel,trail]
first=787
last=807


def set_frame(frame):
    scene.frame_set(math.floor(frame),subframe=frame%1)


def channels(block):
    ad=block.animation_data
    if ad is None or ad.action is None:return []
    return ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves


def remove_later(block,paths):
    for fc in channels(block):
        if fc.data_path in paths:
            for key in reversed(list(fc.keyframe_points)):
                if key.co.x>first:
                    fc.keyframe_points.remove(key,fast=True)
            fc.update()


set_frame(first)
for obj in shown:
    remove_later(obj,{'hide_render','hide_viewport'})
    for attr in ('hide_render','hide_viewport'):
        setattr(obj,attr,False)
        obj.keyframe_insert(attr,frame=first)
origin={obj:obj.location.copy() for obj in (needle,holder,trail)}
for obj in origin:
    remove_later(obj,{'location','rotation_quaternion','rotation_euler'})
    obj.keyframe_insert('location',frame=first)
# The source trajectory has already lifted the needle. Lead it clear of the
# incision and out of the shot before cutting to the tied wound.
rot=cam.matrix_world.to_quaternion()
outward=rot@Vector((-.035,.021,.003))+Vector((0,0,.005))
for f in range(first+1,last+1):
    u=(f-first)/(last-first)
    travel=u*u*(3-2*u)
    for obj,start in origin.items():
        obj.location=start+outward*travel
        obj.keyframe_insert('location',frame=f)
# The two free ends emerge progressively from their respective bites. The
# existing stitch spans the incision while the holder and needle lift away.
for obj in [o for o in scene.objects if o.name.startswith('Free suture end tightening')]:
    for f,end in ((782,0.),(785,.09),(788,.31),(793,.74),(798,1.)):
        obj.data.bevel_factor_end=end
        obj.data.keyframe_insert('bevel_factor_end',frame=f)
    for f in range(782,789):
        obj.hide_render=False
        obj.keyframe_insert('hide_render',frame=f)
set_frame(1)
runpy.run_path(str(Path(__file__).with_name(spec.get('scene_base','finish_surfaces.py'))),run_name='__main__')

if spec['mode']=='audit':
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from contact import MeshCache,measure
    out=Path(spec['out'])/'geometry.json'
    geometry=json.loads(out.read_text())
    pairs=MeshCache()
    hard=[O[n] for n in ('Alveolar bed, cortical rim and contiguous vestibule','Lower second molar tooth.l',
                          'Lower first molar tooth.l','Buccal cortical bone to be removed')]
    distance=[]
    for row in geometry['frames']:
        f=source[row['original']-1]['source_frame']
        if f<first:continue
        set_frame(f)
        if any(obj.hide_render for obj in steel):
            raise ValueError(('Needle holder or needle disappeared',f))
        graph=bpy.context.evaluated_depsgraph_get()
        for obj in steel:
            tool=pairs.get(obj,graph,f)
            for surface in hard:
                if surface.hide_render:continue
                depth,_=measure(tool,pairs.get(surface,graph,f))
                if depth:row['depths'].append([obj.name,surface.name,round(depth,6)])
        xy=world_to_camera_view(scene,cam,holder.matrix_world.translation)
        distance.append([row['f'],round(xy.x,4),round(xy.y,4)])
        row['can_reuse']=False
    if not distance or all(0<=v<=1 for v in distance[-1][1:]):
        raise ValueError('The holder has not left the clinical field')
    geometry['withdrawal']=dict(holder_projection=distance,retained_tools=[o.name for o in steel])
    out.write_text(json.dumps(geometry,ensure_ascii=False))
