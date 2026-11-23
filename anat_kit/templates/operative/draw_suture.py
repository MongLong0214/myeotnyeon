"""Show traction from the held needle through both moving wound margins."""
import json
import math
import runpy
import sys
from pathlib import Path

import bpy
from mathutils import Vector

spec = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
scene, objects = bpy.context.scene, bpy.data.objects
source = json.loads(Path(spec['audit']).read_text())['frames']
clocks = [row['source_frame'] for row in source[spec['start']-1:spec['start']-1+119]]
near = objects['Lingual gingiva • wound margin']
far = objects['Attached buccal flap • deforming wound lip']
needle = objects['3/8-circle stainless suture needle']
trail = objects['Braided thread trailing the curved needle']
camera = objects[spec['camera']]
first, stop = 36, 73

def at(frame):
    scene.frame_set(math.floor(frame),subframe=frame%1)

def tissue_at(obj, graph):
    body = obj.evaluated_get(graph)
    # The first rim row and the two adjacent rows retain their native indices
    # through the solidify and subdivision modifiers in the registered scene.
    row = [body.matrix_world@p.co for p in body.data.vertices[:89]]
    i = min(range(len(row)), key=lambda j:abs(row[j].y+.03525))
    return row[i],body.matrix_world@body.data.vertices[2*89+i].co

def on_surface(body, point):
    inverse=body.matrix_world.inverted()
    down=inverse.to_3x3()@Vector((0,0,-1))
    found,co,normal,_=body.ray_cast(inverse@(point+Vector((0,0,.009))),down,distance=.022)
    if not found:
        found,co,normal,_ = body.closest_point_on_mesh(inverse@point)
    if not found:
        raise ValueError('Missing buccal surface below the trailing suture')
    normal = body.matrix_world.to_quaternion()@normal
    if normal.z<0:
        normal.negate()
    return body.matrix_world@co+normal*.00010

curve=bpy.data.curves.new('Continuous thread from needle through both bites','CURVE')
curve.dimensions='3D'
curve.bevel_depth=.000078
curve.bevel_resolution=3
curve.resolution_u=8
curve.materials.append(trail.data.materials[0])
spline=curve.splines.new('BEZIER')
lay_distances=[i*.3 for i in range(1,41)]
spline.bezier_points.add(6+len(lay_distances))
thread=objects.new('Thread drawing both wound margins together',curve)
scene.collection.objects.link(thread)

originals=[trail,objects['Suture drawing the incision together'],objects['Tied suture knot']]
originals.extend(ob for ob in scene.objects if ob.name.startswith(('Free suture end tightening','Trimmed violet free end')))
for frame,insert in ((1,False),(clocks[first]-.01,False),(clocks[first],True),
                     (clocks[stop-1],True),(clocks[stop],False)):
    thread.hide_render=not insert
    thread.keyframe_insert('hide_render',frame=frame)
    for obj in originals:
        obj.visible_camera=not insert
        obj.keyframe_insert('visible_camera',frame=frame)

optics=[]
sys.path.insert(0,str(Path(__file__).resolve().parent))
from contact import use_render_modifiers
use_render_modifiers([near,far,needle])
# The underlying closure already measured both tissue poses with its final
# apposition animation. Sample that same deformation before attaching silk.
registered=json.loads(Path(spec['settled_geometry']).read_text())['frames']
edge_keys=[]
for body in (near,far):
    keys=body.data.shape_keys
    edge=keys.key_blocks['Edge apposition at knot']
    ad=keys.animation_data
    curves=ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
    curve=next(c for c in curves if c.data_path==edge.path_from_id('value'))
    edge_keys.append((edge,curve,curve.mute))
    curve.mute=True
for f in range(first-1,stop+1):
    frame=clocks[f]
    at(frame)
    weights=registered[f]['posterior_opening_weights']
    if weights[0]!=weights[1]:
        raise ValueError('Expected the registered paired apposition of both lips')
    for edge,_,_ in edge_keys:
        edge.value=weights[0]
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    near_edge,a=tissue_at(near,graph)
    far_edge,b=tissue_at(far,graph)
    swage=needle.matrix_world@needle.data.splines[0].bezier_points[0].co
    far_surface=far.evaluated_get(graph)
    # The running end lies on the buccal surface, then continues outside the
    # field. Its available length decreases by the amount taken by the holder.
    tangent=Vector((.68,.72,-.12)).normalized()
    left=swage.lerp(a,.54)+Vector((0,-.00012,.00009))
    under=(near_edge+far_edge)*.5-Vector((0,0,.00047))
    lay=[on_surface(far_surface,b+tangent*mm*.001) for mm in lay_distances]
    points=[swage,swage.lerp(a,.19),left,a,under,b,*lay]
    taken=sum((q-p).length for p,q in zip(points,points[1:]))
    if taken>=.066:
        raise ValueError('Both bites and the visible tail exceed the thread length')
    points.append(lay[-1]+tangent*(.066-taken))
    for i,(point,co) in enumerate(zip(spline.bezier_points,points,strict=True)):
        before=points[max(0,i-1)]
        after=points[min(i+1,len(points)-1)]
        direction=(after-before).normalized()
        point.handle_left_type=point.handle_right_type='FREE'
        point.co=co
        point.handle_left=co-direction*(co-before).length/3
        point.handle_right=co+direction*(after-co).length/3
        for prop in ('co','handle_left','handle_right'):
            point.keyframe_insert(prop,frame=frame)
    rotation=camera.matrix_world.to_quaternion()
    lens=camera.data.lens
    focus=camera.data.dof.use_dof
    if first<=f<stop:
        centre=(a+b)*.5
        forward=rotation@Vector((0,0,-1))
        towards=(centre-camera.matrix_world.translation).normalized()
        rotation=forward.rotation_difference(forward.lerp(towards,.74).normalized())@rotation
        lens*=1.27
        focus=False
    optics.append((frame,rotation,lens,focus))
for _,curve,muted in edge_keys:
    curve.mute=muted
if spec.get('follow_bite'):
    # Keep both punctures in the same shot. The native point enters the
    # lingual margin at pose 12 and emerges through the buccal margin at 33.
    optics=[o for o in optics if o[0]>=clocks[first]]
    for f in range(first):
        at(clocks[f])
        graph=bpy.context.evaluated_depsgraph_get()
        _,a=tissue_at(near,graph)
        _,b=tissue_at(far,graph)
        point=needle.matrix_world@needle.data.splines[0].bezier_points[-1].co
        u=f/(first-1)
        progress=u*u*(3-2*u)
        centre=(a+b)*.5
        target=point.lerp(centre,.48+.52*progress)
        rotation=camera.matrix_world.to_quaternion()
        forward=rotation@Vector((0,0,-1))
        toward=(target-camera.matrix_world.translation).normalized()
        rotation=forward.rotation_difference(forward.lerp(toward,.74).normalized())@rotation
        optics.append((clocks[f],rotation,camera.data.lens*(1.13+.14*progress),False))
for fr,rotation,lens,focus in optics:
    camera.rotation_quaternion=rotation
    camera.keyframe_insert('rotation_quaternion',frame=fr)
    camera.data.lens=lens
    camera.data.keyframe_insert('lens',frame=fr)
    camera.data.dof.use_dof=focus
    camera.data.dof.keyframe_insert('use_dof',frame=fr)
at(1)
runpy.run_path(str(Path(__file__).with_name(spec['draw_base'])),run_name='__main__')
if spec['mode']=='audit':
    path=Path(spec['out'])/'geometry.json'
    data=json.loads(path.read_text())
    samples=[]
    for f in range(first,stop):
        at(clocks[f])
        graph=bpy.context.evaluated_depsgraph_get()
        rim_a,bite_a=tissue_at(near,graph)
        rim_b,bite_b=tissue_at(far,graph)
        evaluated=thread.evaluated_get(graph)
        knots=[evaluated.matrix_world@p.co for p in evaluated.data.splines[0].bezier_points]
        swage=needle.matrix_world@needle.data.splines[0].bezier_points[0].co
        error=max((knots[0]-swage).length,(knots[3]-bite_a).length,(knots[5]-bite_b).length)
        if error>.00008 or thread.hide_render or any(o.visible_camera for o in originals):
            raise ValueError(('Disconnected suture or unrelated free end during traction',f,error))
        samples.append(dict(pose=f,attachment_error_mm=round(error*1000,5),
                            wound_gap_mm=round((rim_a-rim_b).length*1000,5),
                            swage_to_bite_mm=round((knots[0]-knots[3]).length*1000,4)))
    if (samples[-1]['wound_gap_mm']>=samples[0]['wound_gap_mm']*.45
            or samples[-1]['swage_to_bite_mm']<=samples[0]['swage_to_bite_mm']+5):
        raise ValueError('The holder must draw the thread as the wound margins approach')
    if spec.get('follow_bite'):
        from bpy_extras.object_utils import world_to_camera_view
        bites=[]
        for f in range(first):
            at(clocks[f])
            graph=bpy.context.evaluated_depsgraph_get()
            tip=needle.matrix_world@needle.data.splines[0].bezier_points[-1].co
            distances=[]
            for tissue in (near,far):
                body=tissue.evaluated_get(graph)
                hit,point,normal,_=body.closest_point_on_mesh(body.matrix_world.inverted()@tip)
                if not hit:
                    raise ValueError(('Missing tissue at the needle bite',f,tissue.name))
                normal=body.matrix_world.to_quaternion()@normal
                distances.append(round(1000*(tip-body.matrix_world@point).dot(normal),5))
            uv=world_to_camera_view(scene,camera,tip)
            if camera.data.dof.use_dof or not (.1<uv.x<.9 and .15<uv.y<.85):
                raise ValueError(('Needle bite leaves the focal field',f))
            bites.append(dict(pose=f,signed_tip_to_lingual_mm=distances[0],
                              signed_tip_to_buccal_mm=distances[1],tip_uv=[round(uv.x,4),round(uv.y,4)]))
        for prop in ('signed_tip_to_lingual_mm','signed_tip_to_buccal_mm'):
            if not (bites[0][prop]>0 and min(b[prop] for b in bites)<-.05 and bites[-1][prop]>0):
                raise ValueError(('Missing entry or emergence through the gum',prop))
        data['needle_bites']=bites
    data['suture_traction']=dict(source_range=[first,stop],samples=samples)
    path.write_text(json.dumps(data,ensure_ascii=False))
