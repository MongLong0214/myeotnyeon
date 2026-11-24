"""Keep the suction inlet and its attached fluid film visible during bur withdrawal."""
import json
import math
import runpy
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector


def frame_set(scene, clock):
    scene.frame_set(math.floor(clock), subframe=clock%1)


def frame_inlet(scene, camera, rig, clocks, elevation=0.):
    orbit = Quaternion((0, 0, 1), math.radians(55))
    poses = []
    for clock in clocks:
        frame_set(scene, clock)
        inlet = rig.matrix_world.translation
        shaft = rig.matrix_world.to_quaternion() @ Vector((0, 0, 1))
        previous_view = (camera.matrix_world.translation-inlet).normalized()
        view = orbit @ (.77*previous_view-.23*shaft).normalized()
        if elevation:
            view = view.lerp(Vector((0,0,1)),elevation).normalized()
        side = camera.rotation_quaternion @ Vector((1, 0, 0))
        aim = inlet+.0016*side+Vector((0, 0, -.0005))
        eye = aim+.025*view
        poses.append((clock, eye, (aim-eye).to_track_quat('-Z', 'Y'), .93*camera.data.lens))
    for marker in scene.timeline_markers:
        marker.camera = None
    scene.camera = camera
    camera.animation_data_clear()
    camera.data.animation_data_clear()
    camera.data.dof.use_dof = False
    for clock, eye, rotation, lens in poses:
        camera.location, camera.rotation_quaternion, camera.data.lens = eye, rotation, lens
        camera.keyframe_insert('location', frame=clock)
        camera.keyframe_insert('rotation_quaternion', frame=clock)
        camera.data.keyframe_insert('lens', frame=clock)


def attach_pool(liquid, rig, flap):
    group = bpy.data.node_groups.new('Aspirated film on mucosa', 'GeometryNodeTree')
    for direction in ('INPUT', 'OUTPUT'):
        group.interface.new_socket(name='Geometry', in_out=direction, socket_type='NodeSocketGeometry')
    node, link = group.nodes.new, group.links.new
    position = node('GeometryNodeInputPosition').outputs[0]
    inlet = node('GeometryNodeObjectInfo')
    inlet.transform_space = 'RELATIVE'
    inlet.inputs['Object'].default_value = rig
    distance = node('ShaderNodeVectorMath')
    distance.operation = 'DISTANCE'
    link(position, distance.inputs[0])
    link(inlet.outputs['Location'], distance.inputs[1])
    # Preserve the original FLIP cache at the lumen. Its remote film follows
    # the folded tissue, retaining five percent of its simulated thickness.
    amount = node('ShaderNodeMapRange')
    amount.interpolation_type = 'SMOOTHSTEP'
    amount.inputs['From Min'].default_value = .066
    amount.inputs['From Max'].default_value = .175
    amount.inputs['To Max'].default_value = .95
    link(distance.outputs['Value'], amount.inputs[0])
    tissue = node('GeometryNodeObjectInfo')
    tissue.transform_space = 'RELATIVE'
    tissue.inputs['Object'].default_value = flap
    nearest = node('GeometryNodeProximity')
    link(tissue.outputs['Geometry'], nearest.inputs['Geometry'])
    mix = node('ShaderNodeMix')
    mix.data_type = 'VECTOR'
    link(amount.outputs[0], mix.inputs[0])
    link(position, mix.inputs[4])
    link(nearest.outputs['Position'], mix.inputs[5])
    move = node('GeometryNodeSetPosition')
    link(node('NodeGroupInput').outputs[0], move.inputs['Geometry'])
    link(mix.outputs[1], move.inputs['Position'])
    link(move.outputs[0], node('NodeGroupOutput').inputs[0])
    liquid.modifiers.new('Continuous aspirated film', 'NODES').node_group = group


def dilute_film(material):
    node, link = material.node_tree.nodes.new, material.node_tree.links.new
    surface = material.node_tree.nodes['Material Output'].inputs['Surface']
    original = surface.links[0].from_socket
    clear = node('ShaderNodeBsdfTransparent')
    clear.inputs[0].default_value = (.97, .90, .90, 1)
    fresnel = node('ShaderNodeFresnel')
    fresnel.inputs[0].default_value = 1.34
    wet = node('ShaderNodeBsdfGlossy')
    wet.inputs['Roughness'].default_value = .09
    mix = node('ShaderNodeMixShader')
    link(fresnel.outputs[0], mix.inputs[0])
    link(clear.outputs[0], mix.inputs[1])
    link(wet.outputs[0], mix.inputs[2])
    opacity = node('ShaderNodeMixShader')
    opacity.inputs[0].default_value = .56
    link(original, opacity.inputs[1])
    link(mix.outputs[0], opacity.inputs[2])
    link(opacity.outputs[0], surface)


def measure_film(scene, camera, rig, liquid, flap):
    graph = bpy.context.evaluated_depsgraph_get()
    sim, tissue = liquid.evaluated_get(graph), flap.evaluated_get(graph)
    inlet = rig.matrix_world.translation
    inverse = tissue.matrix_world.inverted()
    inlet_distance, tissue_distance = math.inf, math.inf
    vertices = sim.data.vertices
    for i in range(0, len(vertices), max(1, len(vertices)//400)):
        p = sim.matrix_world @ vertices[i].co
        inlet_distance = min(inlet_distance, (p-inlet).length)
        hit, near, _, _ = tissue.closest_point_on_mesh(inverse @ p)
        if hit:
            tissue_distance = min(tissue_distance, (tissue.matrix_world@near-p).length)
    if liquid.hide_render or inlet_distance>.00085 or tissue_distance>.00020:
        raise ValueError(('Missing continuous aspirated film', inlet_distance, tissue_distance))
    ray = (inlet-camera.matrix_world.translation).normalized()
    origin = camera.matrix_world.translation.copy()
    for _ in range(32):
        hit, p, _, _, obj, _ = scene.ray_cast(graph, origin, ray, distance=.055)
        if not hit:
            break
        if obj.visible_camera and not obj.hide_render:
            return [round(inlet_distance*1000, 4), round(tissue_distance*1000, 4), obj.name]
        origin = p+ray*.00001
    raise ValueError('No visible geometry on the suction inlet ray')


spec = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
source = json.loads(Path(spec['audit']).read_text())['frames']
clocks = [row['source_frame'] for row in source[spec['start']-1:spec['start']-1+spec['count']]]
scene, objects = bpy.context.scene, bpy.data.objects
camera = objects[spec['camera']]
rig = objects['Assistant suction • fenestrated Frazier tip']
flap = objects['Attached buccal flap • deforming wound lip']
liquid = objects['FLIP suction • 1']
frame_inlet(scene, camera, rig, clocks,.44 if spec.get('wet_cuff') else 0.)
if spec.get('visible_lumen'):
    from suction_bevel import present_bevel
    frame_set(scene,clocks[len(clocks)//2])
    present_bevel(camera)
attach_pool(liquid, rig, flap)
if spec.get('visible_lumen'):
    from suction_bevel import drain_to_inlet
    drain_to_inlet(liquid,flap,rig,clocks)
else:
    dilute_film(liquid.data.materials[0])
runpy.run_path(str(Path(__file__).with_name(spec['aspiration_base'])), run_name='__main__')
if spec['mode'] == 'audit':
    path = Path(spec['out'])/'geometry.json'
    data = json.loads(path.read_text())
    from contact import use_render_modifiers
    use_render_modifiers([flap])
    bpy.context.view_layer.update()
    samples = []
    for row in data['frames']:
        frame_set(scene, clocks[row['f']])
        samples.append(measure_film(scene, camera, rig, liquid, flap))
    data['aspiration'] = dict(inlet=rig.name, fluid=liquid.name, tissue=flap.name,
                              sample_columns=['inlet_gap_mm', 'tissue_gap_mm', 'first_visible_on_inlet_ray'],
                              samples=samples)
    if spec.get('visible_lumen'):
        from suction_bevel import inlet_evidence
        archive=json.loads(Path(spec['audit']).read_text())
        inlet_evidence(scene,data,source,archive,liquid,flap,rig)
    path.write_text(json.dumps(data, ensure_ascii=False))
