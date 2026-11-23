"""Carry two continuous tails to the same scissor bite before removing the offcuts."""
import json
import math
import runpy
import sys
from pathlib import Path
import bpy
from mathutils import Vector

spec=json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
scene=bpy.context.scene
O=bpy.data.objects
source=json.loads(Path(spec['audit']).read_text())['frames']
shear=827.4
def at(frame):
    scene.frame_set(math.floor(frame),subframe=frame%1)
at(shear)
ends=sorted((o for o in scene.objects if o.name.startswith('Free suture end tightening')),key=lambda o:o.name)
offcuts=sorted((o for o in scene.objects if o.name.startswith('Trimmed violet free end')),key=lambda o:o.name)
scissors=O['Iris scissors · trim pivot']
if len(ends)!=2 or len(offcuts)!=2:
    raise ValueError('Expected both free stitch ends and their registered offcuts')
for tail,scrap in zip(ends,offcuts):
    original=tail.data
    spline=original.splines[0]
    free_points=list(spline.bezier_points)[2:]
    fixed=[p.co.copy() for p in free_points]
    # The source also keys point coordinates via the object. Give the retained
    # tail a fresh spline so no inherited channel can retract its terminal point.
    tail.animation_data_clear()
    fresh=bpy.data.curves.new('Retained suture ending at scissor bite','CURVE')
    fresh.dimensions='3D'
    fresh.bevel_depth=original.bevel_depth
    fresh.bevel_resolution=original.bevel_resolution
    fresh.resolution_u=original.resolution_u
    fresh.materials.append(original.materials[0])
    shape=fresh.splines.new('BEZIER')
    shape.bezier_points.add(len(fixed)-1)
    for p,old,co in zip(shape.bezier_points,free_points,fixed):
        p.co=co
        p.radius=old.radius
        p.handle_left_type='AUTO'
        p.handle_right_type='AUTO'
    tail.data=fresh
    tail.hide_viewport=False
    for f,hidden in ((1,True),(781,False)):
        tail.hide_render=hidden
        tail.keyframe_insert('hide_render',frame=f)
    # The attached part is the same curve before and after the blades close.
    # The additional length is joined exactly end to end until that moment.
    end_world=tail.matrix_world@fixed[-1]
    scrap.animation_data_clear()
    scrap.scale=(1,1,1)
    start=scrap.data.splines[0].bezier_points[0].co
    scrap.location=end_world-scrap.rotation_euler.to_matrix()@start
    scrap.keyframe_insert('location',frame=shear)
    scrap.hide_render=False
    scrap.hide_viewport=False
    initial=scrap.location.copy()
    at(shear)
    pivot=scissors.matrix_world.translation.copy()
    for f in range(828,842):
        at(f)
        scrap.location=initial+scissors.matrix_world.translation-pivot
        scrap.keyframe_insert('location',frame=f)
    # Draw each connected end into view while the pulling holder is in frame.
    for obj,keys in ((tail,((781,0.),(785,.34),(791,.84),(794,1.))),
                     (scrap,((793,0.),(794,0.),(798,1.)))):
        for f,val in keys:
            obj.data.bevel_factor_end=val
            obj.data.keyframe_insert('bevel_factor_end',frame=f)
    at(shear)
# The original stitch already bridges the two lips. Its cut ends pass below
# the tissue surface while the retained tails leave the knot toward the blades.
bridge=O['Suture drawing the incision together'].data.splines[0].bezier_points
for i,depth in ((0,.00055),(1,.00022),(-2,.00020),(-1,.00055)):
    bridge[i].co.z-=depth
at(1)
runpy.run_path(str(Path(__file__).with_name(spec['stitch_base'])),run_name='__main__')

if spec['mode']=='audit':
    path=Path(spec['out'])/'geometry.json'
    result=json.loads(path.read_text())
    joined=[]
    detached=[]
    for row in result['frames']:
        f=source[row['original']-1]['source_frame']
        if f<798: continue
        at(f)
        graph=bpy.context.evaluated_depsgraph_get()
        gap=[]
        for tail,scrap in zip(ends,offcuts):
            a=tail.evaluated_get(graph)
            b=scrap.evaluated_get(graph)
            main=a.matrix_world@a.data.splines[0].bezier_points[-1].co
            tip=b.matrix_world@b.data.splines[0].bezier_points[0].co
            gap.append(round(1000*(main-tip).length,5))
        (joined if f<=shear else detached).append(gap)
        row['can_reuse']=False
    if not joined or not detached or max(max(r) for r in joined)>.01 or min(detached[-1])<2.:
        raise ValueError(('Suture must remain continuous until the blades close and leave two cut ends',joined,detached))
    result['suture_trim']=dict(two_joined_ends_poses=len(joined),cut_source_frame=shear,
        max_pre_cut_gap_mm=max(max(r) for r in joined),last_offcut_gap_mm=detached[-1],post_cut_poses=len(detached))
    path.write_text(json.dumps(result,ensure_ascii=False))
