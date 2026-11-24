"""Follow the curved needle, its swage and the held thread through both gingival margins."""
import json
import math
import runpy
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Quaternion, Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from contact import MeshCache, measure, use_render_modifiers
from suture_thread import attached, make_strand

spec=json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
scene,objects=bpy.context.scene,bpy.data.objects
source=json.loads(Path(spec['audit']).read_text())['frames']
clocks=[r['source_frame'] for r in source[spec['start']-1:spec['start']-1+119]]
end=73
release_pose = 35
receive_pose = 48 if spec.get('unhurried_regrasp') else 42
camera=objects[spec['camera']]
pivot=objects['Suture needle pivot']
needle=objects['3/8-circle stainless suture needle']
holder=objects['Needle holder']
jaws=sorted((o for o in holder.children if 'jaw' in o.name.lower()),key=lambda o:o.name)
near=objects['Lingual gingiva • wound margin']
far=objects['Attached buccal flap • deforming wound lip']
trail=objects['Braided thread trailing the curved needle']
tips=needle.data.splines[0].bezier_points


def at(frame):
    scene.frame_set(math.floor(frame),subframe=frame%1)


def eased(x):
    u=max(0.,min(1.,x))
    return u*u*(3-2*u)


def key(obj,prop,value,frame):
    setattr(obj,prop,value)
    obj.keyframe_insert(prop,frame=frame)


def rig_pose(obj,location,rotation,frame):
    if obj.parent:
        raise ValueError('Expected a world-space needle or holder rig')
    key(obj,'location',location,frame)
    if obj.rotation_mode=='QUATERNION':
        key(obj,'rotation_quaternion',rotation,frame)
    else:
        key(obj,'rotation_euler',rotation.to_euler(obj.rotation_mode,obj.rotation_euler),frame)


def margin_points(obj,graph):
    body=obj.evaluated_get(graph)
    matrix=body.matrix_world
    row=[matrix @ v.co for v in body.data.vertices[:89]]
    i=min(range(len(row)),key=lambda j:abs(row[j].y+.03525))
    return row[i],matrix @ body.data.vertices[178+i].co


def restore_visibility():
    originals=[trail,objects['Suture drawing the incision together'],objects['Tied suture knot']]
    originals.extend(o for o in scene.objects if o.name.startswith(('Free suture end tightening','Trimmed violet free end')))
    at(clocks[end])
    saved=[o.hide_render for o in originals]
    for obj,hidden in zip(originals,saved):
        for frame in clocks[:end]:
            key(obj,'hide_render',True,frame)
        key(obj,'hide_render',hidden,clocks[end])
    return originals


def frame_bites():
    poses=[]
    for f,frame in enumerate(clocks[:end+1]):
        at(frame)
        graph=bpy.context.evaluated_depsgraph_get()
        _,a=margin_points(near,graph)
        _,b=margin_points(far,graph)
        point=needle.matrix_world @ tips[-1].co
        centre=(a+b)*.5
        u=eased(f/35)
        target=point.lerp(centre,.48+.52*u)
        q=camera.matrix_world.to_quaternion()
        lens=camera.data.lens
        focus=camera.data.dof.use_dof
        if f<end:
            forward=q @ Vector((0,0,-1))
            desired=(target-camera.matrix_world.translation).normalized()
            q=forward.rotation_difference(forward.lerp(desired,.74).normalized()) @ q
            lens*=1.13+.14*u
            focus=False
        poses.append((frame,q,lens,focus))
    for frame,q,lens,focus in poses:
        key(camera,'rotation_quaternion',q,frame)
        key(camera.data,'lens',lens,frame)
        key(camera.data.dof,'use_dof',focus,frame)


def roll_and_regrasp(tensions):
    if len(jaws)!=2:
        raise ValueError('Two jaws must grip the needle')
    # The earlier placement starts several poses before the archive's visibility
    # key. The held needle is already above the gum on that approach.
    for tool in [needle,*holder.children]:
        for frame in clocks[:end]:
            key(tool,'hide_render',False,frame)
            key(tool,'hide_viewport',False,frame)
    if spec.get('unhurried_regrasp'):
        # A narrow reflection travels around the actual metal arc as the point emerges.
        metal=bpy.data.materials.new('Ground stainless steel of the swaged needle')
        metal.use_nodes=True
        steel=metal.node_tree.nodes['Principled BSDF']
        steel.inputs['Base Color'].default_value=(.54,.575,.61,1)
        steel.inputs['Metallic'].default_value=.88
        steel.inputs['Roughness'].default_value=.23
        for slot in needle.material_slots:
            slot.link='OBJECT'
            slot.material=metal
        lamp=bpy.data.lights.new('Raking reflection on the emerging suture needle','AREA')
        lamp.energy,lamp.shape,lamp.size,lamp.size_y=.115,'RECTANGLE',.005,.024
        light=objects.new(lamp.name,lamp)
        scene.collection.objects.link(light)
        polished=bpy.data.collections.new('Curved needle steel')
        polished.objects.link(needle)
        light.light_linking.receiver_collection=polished
    at(clocks[20])
    centre=pivot.matrix_world.translation.copy()
    at(clocks[27])
    origin=pivot.matrix_world.translation.copy()
    basis=pivot.matrix_world.to_quaternion()
    tip=needle.matrix_world @ tips[-1].co-origin
    start=math.degrees(math.atan2(tip.z,tip.x))
    original=[]
    for frame in clocks[:end]:
        at(frame)
        original.append((pivot.matrix_world.to_quaternion(),pivot.matrix_world.translation.copy()))
    # Present the curve side-on while the driving jaws still hold its body.
    # The needle stays in this position during the subsequent free handoff.
    exit_angle = 45 if spec.get('unhurried_regrasp') else -9
    present_pose = release_pose if spec.get('unhurried_regrasp') else 36
    for f,(frame,(rotation,point)) in enumerate(zip(clocks,original)):
        at(frame)
        if f>=27:
            if f<present_pose:
                angle=start+(exit_angle-start)*(f-27)/(present_pose-27)
            else:
                angle=exit_angle+(165-exit_angle)*eased((f-receive_pose)/(14 if spec.get('unhurried_regrasp') else 16))
            rotation=Quaternion((0,1,0),-math.radians(angle-start)) @ basis
            point=origin.lerp(centre,eased((f-27)/7))+tensions[f]*Vector((.011,.002,.017))
        rig_pose(pivot,point,rotation,frame)
        bpy.context.view_layer.update()
        if spec.get('unhurried_regrasp') and f==receive_pose:
            target=needle.matrix_world@tips[-3].co
            light.location=target+Vector((.018,-.019,.012))
            light.rotation_euler=(target-light.location).to_track_quat('-Z','Y').to_euler()
        regrasp=eased((f-release_pose)/(receive_pose-release_pose))
        initial=needle.matrix_world @ tips[2].co
        emerged=needle.matrix_world @ tips[-6 if spec.get('unhurried_regrasp') else -3].co
        grip=initial.lerp(emerged,regrasp)+Vector((0,-.00012,.0052*math.sin(math.pi*regrasp)))
        theta=math.radians(137-(109 if spec.get('unhurried_regrasp') else 89)*regrasp)
        shaft=camera.matrix_world.to_quaternion() @ Vector((math.cos(theta),math.sin(theta),.23)).normalized()
        aim=Vector((0,0,1)).rotation_difference(shaft) @ Quaternion((0,0,1),math.radians(-15))
        rig_pose(holder,grip,aim,frame)
        for sign,jaw in zip((1,-1),jaws):
            delta=jaw.delta_location.copy()
            delta.x=sign*.00038*math.sin(math.pi*regrasp)
            key(jaw,'delta_location',delta,frame)
        for tissue in (near,far):
            edge=tissue.data.shape_keys.key_blocks['Edge apposition at knot']
            key(edge,'value',.94*(1-tensions[f])+.042*tensions[f],frame)


def needle_path():
    rows=[]
    for f,frame in enumerate(clocks[:end]):
        at(frame)
        graph=bpy.context.evaluated_depsgraph_get()
        tissues=[o.evaluated_get(graph) for o in (near,far)]
        row={'pose':f,'eye':needle.matrix_world @ tips[0].co}
        for end_name,point in [('swage',row['eye']),('tip',needle.matrix_world @ tips[-1].co)]:
            distances=[]
            for body in tissues:
                found,co,n,_=body.closest_point_on_mesh(body.matrix_world.inverted() @ point)
                if not found:
                    raise ValueError('Missing gingiva at the measured needle path')
                distances.append(1000*(point-body.matrix_world @ co).dot(body.matrix_world.to_quaternion() @ n))
            row[end_name]=distances
        rows.append(row)
    return rows


def audit_pass(strand,bindings,slots,originals):
    path=Path(spec['out'])/'geometry.json'
    geometry=json.loads(path.read_text())
    rows=needle_path()
    hard=[objects[n] for n in ('Alveolar bed, cortical rim and contiguous vestibule','Lower second molar tooth.l',
                                'Lower first molar tooth.l','Buccal cortical bone to be removed')]
    steel=[needle,*holder.children]
    use_render_modifiers([*steel,*hard])
    cache=MeshCache()
    samples,bites,clamp=[],[],[]
    for f,row in enumerate(rows):
        frame=clocks[f]
        at(frame)
        graph=bpy.context.evaluated_depsgraph_get()
        native=geometry['frames'][f]
        if strand.hide_render or any(not o.hide_render for o in originals):
            raise ValueError(('Duplicate or missing strand during placement',f))
        knots=[p.co.to_3d() for p in strand.evaluated_get(graph).data.splines[0].points]
        error=(knots[0]-row['eye']).length
        for name,body,binding in zip(('lingual','buccal'),(near,far),bindings):
            if name in slots[f]:
                point=attached(body.evaluated_get(graph),binding)
                error=max(error,(knots[slots[f][name]]-point).length)
        if error>.00008:
            raise ValueError(('Disconnected thread',f,error))
        # Replace archived contact rows for each tool whose trajectory changed.
        names={o.name for o in steel}
        native['depths']=[d for d in native['depths'] if d[0] not in names]
        metal=cache.get(needle,graph,f)
        gaps=[]
        for tool in steel:
            if tool.hide_render:
                raise ValueError(('Needle or holder missing in the active field',tool.name,f))
            surface=cache.get(tool,graph,f)
            for target in hard:
                if target.hide_render:
                    continue
                depth,_=measure(surface,cache.get(target,graph,f),sheet=target==hard[0])
                if depth:
                    native['depths'].append([tool.name,target.name,round(depth,6)])
                if depth>.2:
                    raise ValueError(('Needle or holder crosses hard tissue',f,target.name,depth))
            if tool in jaws:
                _,cross=measure(surface,metal)
                gaps.append(0. if cross else min(metal.tree.find_nearest(p)[3] for p in surface.points))
        if (f<=release_pose or f>=receive_pose) and max(gaps)>.12:
            raise ValueError(('Holder loses its purchase on the needle',f,gaps))
        clamp.append([round(g,5) for g in gaps])
        if f>=58:
            rim_a,_=margin_points(near,graph)
            rim_b,_=margin_points(far,graph)
            exit_point=attached(far.evaluated_get(graph),bindings[1])
            samples.append(dict(pose=f,attachment_error_mm=round(error*1000,5),
                                wound_gap_mm=round((rim_a-rim_b).length*1000,5),
                                swage_to_bite_mm=round((row['eye']-exit_point).length*1000,5)))
        if f<=35:
            uv=world_to_camera_view(scene,camera,needle.matrix_world @ tips[-1].co)
            if camera.data.dof.use_dof or not (.1<uv.x<.9 and .15<uv.y<.85):
                raise ValueError(('Needle tip leaves the focal field',f))
            bites.append(dict(pose=f,signed_tip_to_lingual_mm=round(row['tip'][0],5),
                              signed_tip_to_buccal_mm=round(row['tip'][1],5),tip_uv=[round(uv.x,4),round(uv.y,4)]))
    crossings={part:{side:[r['pose'] for r in rows if r[part][j]<0] for j,side in enumerate(('lingual','buccal'))}
               for part in ('tip','swage')}
    for part in ('tip','swage'):
        hits=crossings[part]
        if not hits['lingual'] or not hits['buccal'] or max(hits['lingual'])>=min(hits['buccal']):
            raise ValueError(('Needle did not pass through both margins in order',part,hits))
    if max(crossings['tip']['buccal'])>=min(crossings['swage']['lingual']):
        raise ValueError('The swage must follow the point through the wound')
    if (min(clamp[round((release_pose+receive_pose)/2)])<1 or samples[-1]['wound_gap_mm']>=samples[0]['wound_gap_mm']*.45 or
            samples[-1]['swage_to_bite_mm']<samples[0]['swage_to_bite_mm']+5):
        raise ValueError('The visible regrasp and thread pull did not complete')
    geometry.update(needle_bites=bites,swaged_pass=dict(crossings=crossings,jaw_gaps_mm=clamp,release_pose=release_pose,receive_pose=receive_pose),
                    suture_traction=dict(source_range=[58,end],samples=samples))
    path.write_text(json.dumps(geometry,ensure_ascii=False))


use_render_modifiers([near,far,needle])
old=restore_visibility()
frame_bites()
tensions=[eased((f-58)/14) for f in range(end)]
roll_and_regrasp(tensions)
strand,bindings,slots=make_strand(at,clocks[:end],needle_path(),near,far,camera,trail.data.materials[0],tensions)
key(strand,'hide_render',False,clocks[end-1])
key(strand,'hide_render',True,clocks[end])
for body in (near,far):
    key(body.data.shape_keys.key_blocks['Indentation at the thread puncture'],'value',0.,clocks[end])
at(1)
runpy.run_path(str(HERE/spec['draw_base']),run_name='__main__')
if spec['mode']=='audit':
    audit_pass(strand,bindings,slots,old)
