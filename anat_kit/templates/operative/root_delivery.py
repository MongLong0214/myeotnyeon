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


def spread_socket_pool(liquid, floor):
    """Let the moving FLIP surface settle in a shallow layer on the actual floor."""
    group = bpy.data.node_groups.new('Clot conforming to the alveolar floor','GeometryNodeTree')
    for direction in ('INPUT','OUTPUT'):
        group.interface.new_socket(name='Geometry',in_out=direction,socket_type='NodeSocketGeometry')
    node,link = group.nodes.new,group.links.new
    surface = node('NodeGroupInput').outputs['Geometry']
    point = node('GeometryNodeInputPosition').outputs[0]
    def vector(operation,a,b):
        n = node('ShaderNodeVectorMath')
        n.operation = operation
        link(a,n.inputs[0])
        socket = n.inputs['Scale'] if operation=='SCALE' else n.inputs[1]
        if isinstance(b,(float,int,Vector)):
            socket.default_value = b
        else:
            link(b,socket)
        return n.outputs['Vector']
    bounds = node('GeometryNodeBoundBox')
    link(surface,bounds.inputs['Geometry'])
    centre = vector('SCALE',vector('ADD',bounds.outputs['Min'],bounds.outputs['Max']),.5)
    lateral = vector('MULTIPLY',vector('SUBTRACT',point,centre),Vector((.30,.30,0)))
    widened = vector('ADD',point,lateral)
    lining = node('GeometryNodeJoinGeometry')
    for body in (floor,bpy.data.objects['Alveolar bed, cortical rim and contiguous vestibule']):
        tissue = node('GeometryNodeObjectInfo')
        tissue.transform_space = 'RELATIVE'
        tissue.inputs['Object'].default_value = body
        link(tissue.outputs['Geometry'],lining.inputs['Geometry'])
    down = liquid.matrix_world.inverted().to_3x3()@Vector((0,0,-.018))
    cast = node('GeometryNodeRaycast')
    link(lining.outputs[0],cast.inputs['Target Geometry'])
    link(vector('ADD',widened,-down*.55),cast.inputs['Source Position'])
    cast.inputs['Ray Direction'].default_value = down.normalized()
    cast.inputs['Ray Length'].default_value = down.length
    # Compress the source height without collapsing opposing faces onto one plane.
    move = node('GeometryNodeSetPosition')
    link(surface,move.inputs['Geometry'])
    link(cast.outputs['Is Hit'],move.inputs['Selection'])
    delta = vector('SUBTRACT',widened,cast.outputs['Hit Position'])
    skin = vector('ADD',cast.outputs['Hit Position'],-down*(.00004/.018))
    link(vector('ADD',skin,vector('SCALE',delta,.065)),move.inputs['Position'])
    link(move.outputs[0],node('NodeGroupOutput').inputs[0])
    liquid.modifiers.new('Spread the clot over the irregular floor','NODES').node_group = group
    shader = liquid.data.materials[0].node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = (.085,.008,.005,1)
    shader.inputs['Roughness'].default_value = .43
    shader.inputs['Coat Weight'].default_value = .06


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


def sightline(orientation, eye, target):
    forward = orientation @ Vector((0,0,-1))
    return forward.rotation_difference((target-eye).normalized()) @ orientation


def carry_camera(scene, camera, pivot, previous, poses):
    """Carry the outgoing macro camera's position, angular velocity and lens into the next release."""
    root = bpy.data.objects['Superior root segment']
    tail = []
    for frame in previous:
        set_clock(scene,frame)
        matrix = camera.matrix_world.copy()
        aim = pivot.lerp(root.matrix_world.translation,.04)
        tail.append((matrix.translation,sightline(matrix.to_quaternion(),matrix.translation,aim),camera.data.lens))
    (p0,q0,l0),(p1,q1,l1) = tail
    delta = q1 @ q0.inverted()
    delta.make_compatible(Quaternion())
    for i,(frame,eye,rotation,lens) in enumerate(poses[:14]):
        elapsed = (frame-previous[-1])/(previous[-1]-previous[0])
        lead = 3*(-math.expm1(-elapsed/3))
        u = (i+1)/15
        blend = u*u*(3-2*u)
        rotation_from = Quaternion(delta.axis,lead*delta.angle) @ q1
        poses[i] = (frame,(p1+(p1-p0)*lead).lerp(eye,blend),
                    rotation_from.slerp(rotation,blend),(l1+lead*(l1-l0))*(1-blend)+lens*blend)


def frame_socket(scene, camera, moving, clocks, last, match_entry=False, previous=()):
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
        rotation = sightline(base,eye,aim)
        poses.append((frame,eye,rotation,camera.data.lens))
    if previous:
        carry_camera(scene,camera,pivot,previous,poses)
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
    preparing = spec['catalog_shot']=='divide_roots'
    first = spec['catalog_shot']!='deliver_root'
    root = objects['Superior root segment' if first else 'Inferior root segment']
    camera = objects[spec['camera']]
    matched=spec.get('clinical_finish',False)
    previous=[r['source_frame'] for r in source[spec['start']-3:spec['start']-1]] if matched and not first else ()
    levels=frame_socket(scene,camera,root,clocks,last=not first,match_entry=matched,previous=previous)
    if spec.get('clinical_finish'):
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from delivery_handoff import exclude_detached_fluids, present_first_root, present_second_root, returning_elevator
        exclude_detached_fluids(scene)
        if preparing:
            if spec.get('groove_entry'):
                from groove_entry import prepare
                prepare(scene,camera,clocks)
            from field_surfaces import coat_margins
            coat_margins()
        elif first:
            present_first_root(scene,camera,clocks)
            returning_elevator(scene,camera,clocks)
        else:
            present_second_root(scene,clocks)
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
        if not preparing and spec.get('clinical_finish'):
            from delivery_handoff import check_return
            result['returning_elevator' if first else 'second_root_roll'] = check_return(scene,camera,clocks,archive,result,first)
        samples = {}
        for i in range(len(clocks)):
            set_clock(scene,clocks[i])
            samples[i] = visible_socket(scene,camera)
            if samples[i].get('Straight elevator stem and grip',0)>140:
                raise ValueError(('Elevator handle obscures the operative field',i,samples[i]))
        last = samples[len(clocks)-1]
        required = 'Superior root segment' if preparing else ('Inferior root segment' if first else 'Irregular posterior socket floor')
        if not last.get(required) or not last.get('Alveolar bed, cortical rim and contiguous vestibule'):
            raise ValueError(('Missing retained root or visible socket tissue at payoff',required,last))
        if first and any(not samples[i].get(required) for i in range(len(clocks)-8,len(clocks))):
            raise ValueError('The retained root must stay visible as the first elevator withdraws')
        result['delivery_view'] = dict(moving_root=root.name,projected_hits=samples,
            floor_contact_poses=len(result['frames']),floor_contacts=floor_contacts)
        path.write_text(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':
    main()
