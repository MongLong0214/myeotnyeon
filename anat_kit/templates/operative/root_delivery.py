"""Show the root crossing the socket rim and the recessed bed it leaves behind."""
import json
import math
import runpy
import sys
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector


def light_socket(floor, bed, liquid):
    lamp = bpy.data.lights.new('Oblique light on the exposed alveolus','AREA')
    lamp.energy, lamp.shape, lamp.size = .085, 'DISK', .013
    light = bpy.data.objects.new(lamp.name,lamp)
    bpy.context.scene.collection.objects.link(light)
    light.location = (.033,-.032,1.562)
    light.rotation_euler = (Vector((.030,-.035,1.527))-light.location).to_track_quat('-Z','Y').to_euler()
    receivers = bpy.data.collections.new('Exposed wall, floor and blood')
    for surface in (floor,bed,liquid):
        receivers.objects.link(surface)
    light.light_linking.receiver_collection = receivers


def settle_blood(scene, liquid, levels):
    for obj in scene.objects:
        if obj.name in ('Rising blood conforming to the socket wall','Nerve2') or obj.name.startswith('Longitudinal fibres on canal contents'):
            obj.visible_camera = obj.visible_shadow = False
    group = bpy.data.node_groups.new('Blood in the recessed alveolus','GeometryNodeTree')
    for direction in ('INPUT','OUTPUT'):
        group.interface.new_socket(name='Geometry',in_out=direction,socket_type='NodeSocketGeometry')
    move = group.nodes.new('GeometryNodeSetPosition')
    offset=move.inputs['Offset']
    local=liquid.matrix_world.inverted().to_3x3()
    offset.default_value=local @ Vector((0,0,-.0042))
    for frame,rise in levels:
        # Removing the remaining root displaces less blood in the socket.
        offset.default_value=local @ Vector((0,0,-.0042-.0015*rise))
        offset.keyframe_insert('default_value',frame=frame)
    group.links.new(group.nodes.new('NodeGroupInput').outputs[0],move.inputs['Geometry'])
    group.links.new(move.outputs[0],group.nodes.new('NodeGroupOutput').inputs[0])
    liquid.modifiers.new('Preserve the animated meniscus inside the socket','NODES').node_group = group
    material = bpy.data.materials.new('Thin blood over the vascular lining')
    material.use_nodes = True
    tree = material.node_tree
    shader = tree.nodes.get('Principled BSDF')
    for name,value in [('Base Color',(.23,.02,.008,1)),('Roughness',.17),('Coat Weight',.44),('IOR',1.34)]:
        shader.inputs[name].default_value = value
    mix = tree.nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = .65
    tree.links.new(shader.outputs[0],mix.inputs[1])
    tree.links.new(tree.nodes.new('ShaderNodeBsdfTransparent').outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],tree.nodes['Material Output'].inputs['Surface'])
    liquid.data.materials.clear()
    liquid.data.materials.append(material)


def set_clock(scene, frame):
    scene.frame_set(math.floor(frame),subframe=frame%1)


def frame_socket(scene, camera, moving, clocks, last, match_entry=False):
    pivot = Vector((.0305,-.0351,1.531))
    poses = []
    levels=[]
    set_clock(scene,clocks[0])
    seated=moving.matrix_world.translation.copy()
    set_clock(scene,clocks[-1])
    travel=(moving.matrix_world.translation-seated).length
    if last and travel<.003:
        raise ValueError('The last root must clear the socket before the reveal')
    for index,frame in enumerate(clocks):
        set_clock(scene,frame)
        original = camera.matrix_world.to_quaternion()
        side = original @ Vector((1,0,0))
        # The first elevator withdraws across the negative-yaw sightline. Keep
        # the original lateral approach until the retained root is exposed.
        fraction=min(1.,index/29) if match_entry else 1.
        yaw=fraction*fraction*(3-2*fraction)
        turn = (Quaternion((0,0,1),math.radians(-52*yaw)) @ Quaternion(side,math.radians(-12*yaw))
                if last else Quaternion())
        eye = pivot + turn @ (camera.matrix_world.translation-pivot)
        if last:
            progress=min(1.,(moving.matrix_world.translation-seated).length/travel)
            rise=progress*progress*(3-2*progress)
            view=eye-pivot
            eye=pivot+view.length*view.normalized().lerp(Vector((0,0,1)),.65*rise).normalized()
            levels.append((frame,rise))
        aim = pivot.lerp(moving.matrix_world.translation,.04)
        base = turn @ original
        forward = base @ Vector((0,0,-1))
        rotation = forward.rotation_difference((aim-eye).normalized()) @ base
        poses.append((frame,eye,rotation,camera.data.lens))
    camera.animation_data_clear()
    camera.data.animation_data_clear()
    camera.data.dof.use_dof = False
    camera.data.shift_y = 0
    for marker in scene.timeline_markers:
        marker.camera = None
    for frame,eye,rotation,lens in poses:
        camera.location, camera.rotation_quaternion, camera.data.lens = eye,rotation,lens
        camera.keyframe_insert('location',frame=frame)
        camera.keyframe_insert('rotation_quaternion',frame=frame)
        camera.data.keyframe_insert('lens',frame=frame)
    return levels


def visible_socket(scene, camera):
    graph = bpy.context.evaluated_depsgraph_get()
    frustum = camera.data.view_frame(scene=scene)
    left,right = min(p.x for p in frustum),max(p.x for p in frustum)
    low,high = min(p.y for p in frustum),max(p.y for p in frustum)
    hits = Counter()
    for yi in range(32,73,3):
        for xi in range(12,90,4):
            direction = Vector((left+xi*.01*(right-left),high-yi*.01*(high-low),frustum[0].z))
            ray = camera.matrix_world.to_quaternion() @ direction.normalized()
            eye = camera.matrix_world.translation.copy()
            for _ in range(48):
                hit,p,_,_,obj,_ = scene.ray_cast(graph,eye,ray,distance=.14)
                if not hit: break
                if obj.visible_camera and not obj.hide_render:
                    hits[obj.name] += 1
                    break
                eye = p + ray*.000006
    return dict(hits)


def main():
    spec = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
    source = json.loads(Path(spec['audit']).read_text())['frames']
    clocks = [row['source_frame'] for row in source[spec['start']-1:spec['start']-1+spec['count']]]
    scene,objects = bpy.context.scene,bpy.data.objects
    first = spec['catalog_shot']=='deliver_first_root'
    root = objects['Superior root segment' if first else 'Inferior root segment']
    camera = objects[spec['camera']]
    levels=frame_socket(scene,camera,root,clocks,last=not first,match_entry=spec.get('clinical_finish',False))
    if spec.get('clinical_finish'):
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from delivery_handoff import exclude_detached_fluids, present_first_root, returning_elevator
        exclude_detached_fluids(scene)
        if first:
            present_first_root(scene,camera,clocks)
            returning_elevator(scene,camera,clocks)
    settle_blood(scene,objects['FLIP socket • 1'],levels)
    runpy.run_path(str(Path(__file__).with_name('wound_surface.py')),run_name='__main__')
    if spec['mode']=='audit':
        path = Path(spec['out'])/'geometry.json'
        result = json.loads(path.read_text())
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from contact import MeshCache, measure, use_render_modifiers
        floor=objects['Irregular posterior socket floor']
        archive=json.loads(Path(spec['audit']).read_text())
        tools=[objects[name] for name in archive['tools']]
        roots=[objects[name] for name in ('Root','Superior root segment','Inferior root segment')]
        use_render_modifiers([floor,*tools,*roots])
        cache=MeshCache()
        floor_contacts=[]
        for row in result['frames']:
            i=row['f']
            set_clock(scene,clocks[i])
            graph=bpy.context.evaluated_depsgraph_get()
            substrate=cache.get(floor,graph,clocks[i])
            active=[tools[j] for j in source[row['original']-1]['tools']]
            for obj in [*active,*roots]:
                if obj.hide_render:
                    continue
                depth,crossings=measure(cache.get(obj,graph,clocks[i]),substrate,sheet=True)
                if depth>.2:
                    raise ValueError(('Instrument or root crosses the exposed socket floor',obj.name,i,depth))
                if crossings or depth:
                    floor_contacts.append([i,obj.name,round(depth,6),crossings])
                if depth:
                    row['depths'].append([obj.name,floor.name,round(depth,6)])
        if first and spec.get('clinical_finish'):
            from delivery_handoff import check_return
            result['returning_elevator'] = check_return(scene,camera,clocks,archive,result)
        samples = {}
        for i in range(len(clocks)):
            set_clock(scene,clocks[i])
            samples[i] = visible_socket(scene,camera)
            if samples[i].get('Straight elevator stem and grip',0)>140:
                raise ValueError(('Elevator handle obscures the operative field',i,samples[i]))
        last = samples[len(clocks)-1]
        required = 'Inferior root segment' if first else 'Irregular posterior socket floor'
        if not last.get(required) or not last.get('Alveolar bed, cortical rim and contiguous vestibule'):
            raise ValueError(('Missing retained root or visible socket tissue at payoff',required,last))
        if first and any(not samples[i].get(required) for i in range(len(clocks)-8,len(clocks))):
            raise ValueError('The retained root must stay visible as the first elevator withdraws')
        result['delivery_view'] = dict(moving_root=root.name,projected_hits=samples,
            floor_contact_poses=len(result['frames']),floor_contacts=floor_contacts)
        path.write_text(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':
    main()
