"""Track a single crown landmark while the entire rendered dot fits on visible enamel."""
import json
import math
import runpy
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

spec_path=Path(sys.argv[sys.argv.index('--')+1])
spec=json.loads(spec_path.read_text())
out=Path(spec['out'])
source=json.loads(Path(spec['audit']).read_text())['frames']
# Load the same camera, teeth and surface edits as the original range without
# rendering plates or repeating its tool-to-tissue penetration measurements.
setup=out/'landmark_scene.json'
setup.write_text(json.dumps(dict(spec,mode='render',frames=[])))
sys.argv[sys.argv.index('--')+1]=str(setup)
scene_base=spec['scene_base']
if spec['shot']=='specimen' and spec.get('clinical_finish') and scene_base=='posterior_field.py':
    scene_base='specimen_pose.py'
runpy.run_path(str(Path(__file__).with_name(scene_base)),run_name='__main__')
scene=bpy.context.scene
objects=bpy.data.objects
crown=objects['Retrieved crown' if spec['shot']=='specimen' else 'Crown']
# A field-finish wrapper retains the native shot's intact/cut tooth identity.
anatomy_entry=spec.get('surface_base',spec['scene_base'])
section_view=anatomy_entry in ('cusp_view.py','section_spray.py')
matched=anatomy_entry=='tooth_continuity.py' or section_view
if spec['shot']=='section' and (matched or anatomy_entry=='section_channel.py'):
    crown=objects['ThirdMolar']
count=spec['count']
hidden=['Mandible','RimOut','RimRam','M2Septum','GumLayer','CanalPlug']
if spec['shot']=='elevate':
    hidden.append('Nerve2')
    hidden.extend(o.name for o in scene.objects if o.name.startswith(('FLIP root','FLIP crown','Impact droplets','Saliva filament')))
camera=objects[spec['camera']]


def pose(f):
    scene.camera=camera
    fr=source[spec['start']+f-1]['source_frame']
    scene.frame_set(math.floor(fr),subframe=fr%1)
    for name in hidden:
        if objects.get(name):
            objects[name].hide_render=True
    bpy.context.view_layer.update()
    cam=scene.camera
    corners=cam.data.view_frame(scene=scene)
    xs=[p.x for p in corners]
    ys=[p.y for p in corners]
    return cam,bpy.context.evaluated_depsgraph_get(),(min(xs),max(xs),min(ys),max(ys),corners[0].z)


def front_surface(view,x,y):
    cam,graph,(left,right,bottom,top,z)=view
    ray=cam.matrix_world.to_quaternion()@Vector((left+x*(right-left),top-y*(top-bottom),z)).normalized()
    origin=cam.matrix_world.translation.copy()
    for _ in range(40):
        hit,point,_,face,obj,_=scene.ray_cast(graph,origin,ray,distance=.30)
        if not hit:return None
        if obj.hide_render or not obj.visible_camera:
            origin=point+ray*.000008
            continue
        return obj,face,point
    return None


def enamel_hit(view,x,y):
    hit=front_surface(view,x,y)
    if hit and hit[0]==crown:
        mesh=crown.evaluated_get(view[1]).data
        mat=mesh.materials[mesh.polygons[hit[1]].material_index]
        wanted='cusp enamel' if matched else 'enamel'
        if mat and wanted in mat.name.lower() and 'sectioned' not in mat.name.lower():
            return hit[2]
    return None


def visible_bur(view):
    bur=objects['Round cutting bur'].evaluated_get(view[1])
    box=[world_to_camera_view(scene,view[0],bur.matrix_world@Vector(corner)) for corner in bur.bound_box]
    xs,ys=zip(*[(p.x,1-p.y) for p in box])
    visible=0
    for i in range(7):
        x=min(xs)+(max(xs)-min(xs))*(i+.5)/7
        for j in range(7):
            y=min(ys)+(max(ys)-min(ys))*(j+.5)/7
            if 0<x<1 and 0<y<1:
                hit=front_surface(view,x,y)
                if hit and hit[0].name.startswith(('Round cutting bur','Cutting flute','Polished cutting land')):
                    visible+=1
    return visible


def project(view,local):
    world=crown.matrix_world@local
    point=world_to_camera_view(scene,view[0],world)
    x,y=point.x,1-point.y
    if not (.13<x<.85 and .32<y<.70 and point.z>0):return None
    centre=enamel_hit(view,x,y)
    if centre is None or (centre-world).length>.00015:return None
    # Dot outer radius is 4.5 logical pixels. Check eight surrounding rays at
    # six pixels to prevent a correct centre landing half on a tool or cut face.
    for k in range(8):
        angle=k*math.tau/8
        if enamel_hit(view,x+6*math.cos(angle)/540,y+6*math.sin(angle)/960) is None:
            return None
    return dict(x=round(540*x,2),y=round(960*y,2),side='left',label='치관')


candidates=[]
xs=(.43,.53,.33,.63,.73)
ys=(.47,.54,.40,.61)
if section_view:
    xs=tuple(i/100 for i in range(15,77,3))
    ys=tuple(i/100 for i in range(34,64,3))
for f in (count//2,count//4,3*count//4):
    view=pose(f)
    inv=crown.matrix_world.inverted()
    for y in ys:
        for x in xs:
            hit=enamel_hit(view,x,y)
            if hit is None:continue
            local=inv@hit
            if all((old-local).length>.0009 for old in candidates) and project(view,local):
                candidates.append(local)
    if len(candidates)>=14:break
candidates=candidates[:18]
runs=[[] for _ in candidates]
bur_samples=[]
for f in range(count):
    view=pose(f)
    if section_view:
        bur_samples.append(visible_bur(view))
    for i,local in enumerate(candidates):
        runs[i].append(project(view,local))

best=None
for point,track in zip(candidates,runs):
    start=0
    for end in range(count+1):
        if end<count and track[end] is not None:continue
        if end-start>=12 and (best is None or end-start>best[0]):
            best=end-start,start,track[start:end],point
        start=end+1
markers=[None]*count
coordinate=None
if best:
    length,start,track,point=best
    coordinate=list(point)
    # Choose the lane once for this physically tracked patch. Near the outside
    # of the image, a per-frame clearance decision can flip a label mid-shot.
    lane='right' if min(m['x'] for m in track)<100 else 'left'
    for i,marker in enumerate(track):
        if matched:
            marker=dict(marker,side=lane,fixed_side=True)
        markers[start+i]=dict(marker,opacity=round(min(1,(i+1)/4,(length-i)/4),3))
(out/'track.json').write_text(json.dumps(dict(shot=spec['shot'],markers=markers,object=crown.name,
    local_coordinate=coordinate,clearance_pixels=6,
    required_material='Registered cusp enamel on retrieved crown' if matched else 'enamel',
    visible_bur_samples=bur_samples,**({'specimen_scene':scene_base} if spec['shot']=='specimen' else {})),ensure_ascii=False))
