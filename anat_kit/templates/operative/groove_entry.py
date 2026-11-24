"""Show the elevator entering from the left as the root bur withdraws."""
import json
import math
from pathlib import Path
import runpy
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ELEVATOR = ('Straight elevator spatula','Straight elevator stem and grip')


def ease(value):
    value = max(0.,min(1.,value))
    return value*value*(3-2*value)


def at(scene,clock):
    scene.frame_set(math.floor(clock),subframe=clock%1)


def coolant(clocks):
    # The native FLIP simulation follows the bur. Keep its meniscus local to
    # the working head while the instrument approaches and leaves the groove.
    stream = bpy.data.objects['FLIP bur • 1']
    material = bpy.data.materials.new('Clear coolant at the root purchase')
    material.use_nodes = True
    nodes,link = material.node_tree.nodes,material.node_tree.links.new
    liquid = nodes.get('Principled BSDF')
    for name,value in (('Base Color',(.96,.982,1.,1)),('Transmission Weight',.94),
                       ('Roughness',.15),('IOR',1.333),('Coat Weight',.12)):
        liquid.inputs[name].default_value = value
    local = nodes.new('ShaderNodeTexCoord')
    local.object = bpy.data.objects['Round cutting bur']
    distance = nodes.new('ShaderNodeVectorMath')
    distance.operation = 'LENGTH'
    link(local.outputs['Object'],distance.inputs[0])
    edge = nodes.new('ShaderNodeMapRange')
    edge.interpolation_type = 'SMOOTHERSTEP'
    edge.inputs['From Min'].default_value,edge.inputs['From Max'].default_value = .00055,.00190
    edge.inputs['To Min'].default_value,edge.inputs['To Max'].default_value = .66,0.
    link(distance.outputs['Value'],edge.inputs[0])
    flow = nodes.new('ShaderNodeMath')
    flow.operation = 'MULTIPLY'
    link(edge.outputs[0],flow.inputs[0])
    for f,clock in enumerate(clocks):
        flow.inputs[1].default_value = ease((f-3)/4)*(1-ease((f-15)/5))
        flow.inputs[1].keyframe_insert('default_value',frame=clock)
    blend = nodes.new('ShaderNodeMixShader')
    link(flow.outputs[0],blend.inputs[0])
    link(nodes.new('ShaderNodeBsdfTransparent').outputs[0],blend.inputs[1])
    link(liquid.outputs[0],blend.inputs[2])
    link(blend.outputs[0],nodes.get('Material Output').inputs['Surface'])
    for i in range(len(stream.material_slots)):
        stream.material_slots[i].link = 'OBJECT'
        stream.material_slots[i].material = material


def prepare(scene,camera,clocks):
    if len(clocks)!=26:
        raise ValueError('Unknown grooving pose clock')
    blade = bpy.data.objects[ELEVATOR[0]]
    for name in ELEVATOR:
        body = bpy.data.objects[name]
        animation = body.animation_data
        if animation and animation.action:
            animation.action = animation.action.copy()
            for layer in animation.action.layers:
                for strip in layer.strips:
                    bag = strip.channelbag(animation.action_slot)
                    if bag:
                        for curve in list(bag.fcurves):
                            if curve.data_path in ('hide_render','hide_viewport'):
                                bag.fcurves.remove(curve)
        body.hide_render = body.hide_viewport = False
    at(scene,clocks[24])
    arrival = world_to_camera_view(scene,camera,blade.matrix_world.translation)
    guide = bpy.data.objects.new('Continuous approach to the root groove',None)
    scene.collection.objects.link(guide)
    for f,clock in enumerate(clocks):
        at(scene,clock)
        offset = Vector()
        if f<24:
            u = ease((f-12)/12)
            x,y,depth = Vector((-.32,.65,.016)).lerp(arrival,u)
            corners = camera.data.view_frame(scene=scene)
            xmin,xmax = min(v.x for v in corners),max(v.x for v in corners)
            ymin,ymax = min(v.y for v in corners),max(v.y for v in corners)
            ray = Vector((xmin+x*(xmax-xmin),ymin+y*(ymax-ymin),corners[0].z))
            point = camera.matrix_world@(ray*(-depth/ray.z))
            offset = point-blade.matrix_world.translation
        guide.location = offset
        guide.keyframe_insert('location',frame=clock)
    support = bpy.data.objects['Straight elevator'].constraints.new('COPY_LOCATION')
    support.target,support.use_offset = guide,True
    coolant(clocks)


def verify(spec):
    from contact import MeshCache,measure,use_render_modifiers
    from elevator_purchase import ELEVATOR

    path = Path(spec['out'])/'geometry.json'
    result = json.loads(path.read_text())
    archive = json.loads(Path(spec['audit']).read_text())
    scene,objects = bpy.context.scene,bpy.data.objects
    camera = objects[spec['camera']]
    tools = [objects[name] for name in ELEVATOR]
    use_render_modifiers([*tools,*(objects[name] for name in archive['targets'])])
    cache = MeshCache()
    trace = []
    for row in result['frames']:
        pose = archive['frames'][row['original']-1]
        frame = pose['source_frame']
        at(scene,frame)
        graph = bpy.context.evaluated_depsgraph_get()
        row['depths'] = [hit for hit in row['depths'] if hit[0] not in ELEVATOR]
        targets = {archive['targets'][j] for j in pose['targets']}
        targets.update(('Superior root segment','Inferior root segment','Irregular posterior socket floor'))
        for tool in tools:
            if tool.hide_render:
                raise ValueError(('The elevator disappeared during the approach',row['f'],tool.name))
            metal = cache.get(tool,graph,frame)
            for name in targets-set(result['excluded']):
                target = objects[name]
                if target.hide_render:
                    continue
                depth,_ = measure(metal,cache.get(target,graph,frame),sheet=name==archive['targets'][0])
                if depth>.2:
                    raise ValueError(('Elevator crosses tissue on approach',row['f'],tool.name,name,depth))
                if depth:
                    row['depths'].append([tool.name,name,round(depth,6)])
        uv = world_to_camera_view(scene,camera,tools[0].matrix_world.translation)
        trace.append([row['f'],round(uv.x,6),round(uv.y,6)])
    if max(p[1] for p in trace[:17])>0 or any(not 0<b[1]-a[1]<.14 for a,b in zip(trace[16:24],trace[17:25])):
        raise ValueError(('Discontinuous left-edge entry',trace))
    result['grooving_elevator'] = dict(tip_uv=trace,clear_coolant_radius_mm=1.9,flow_ends_local_pose=20)
    path.write_text(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':
    sys.path.insert(0,str(HERE))
    spec = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
    runpy.run_path(str(HERE/'elevator_purchase.py'),run_name='__main__')
    if spec['mode']=='audit':
        verify(spec)
