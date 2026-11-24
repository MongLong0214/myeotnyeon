"""Light the registered FLIP surface and expose the wall as the saline drains."""
import json
import runpy
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def measure_water_column(liquid,wall,floor):
    group=bpy.data.node_groups.new('Depth of saline above the socket lining','GeometryNodeTree')
    for flow in ('INPUT','OUTPUT'):
        group.interface.new_socket(name='Geometry',in_out=flow,socket_type='NodeSocketGeometry')
    node,link=group.nodes.new,group.links.new
    surfaces=node('GeometryNodeJoinGeometry')
    for body in (wall,floor):
        info=node('GeometryNodeObjectInfo')
        info.inputs['Object'].default_value=body
        info.transform_space='RELATIVE'
        link(info.outputs['Geometry'],surfaces.inputs['Geometry'])
    ray=node('GeometryNodeRaycast')
    link(surfaces.outputs['Geometry'],ray.inputs['Target Geometry'])
    link(node('GeometryNodeInputPosition').outputs[0],ray.inputs['Source Position'])
    vertical=liquid.matrix_world.inverted().to_3x3()@Vector((0,0,-1))
    ray.inputs['Ray Direction'].default_value=vertical.normalized()
    ray.inputs['Ray Length'].default_value=.020*vertical.length
    millimetres=node('ShaderNodeMath')
    millimetres.operation='MULTIPLY'
    millimetres.inputs[1].default_value=1000/vertical.length
    link(ray.outputs['Hit Distance'],millimetres.inputs[0])
    depth=node('GeometryNodeSwitch')
    depth.input_type='FLOAT'
    link(ray.outputs['Is Hit'],depth.inputs['Switch'])
    depth.inputs['False'].default_value=5.
    link(millimetres.outputs[0],depth.inputs['True'])
    field=node('GeometryNodeStoreNamedAttribute')
    field.data_type,field.domain='FLOAT','POINT'
    field.inputs['Name'].default_value='Depth to the socket lining in mm'
    link(depth.outputs[0],field.inputs['Value'])
    link(node('NodeGroupInput').outputs[0],field.inputs['Geometry'])
    link(field.outputs[0],node('NodeGroupOutput').inputs[0])
    liquid.modifiers.new('Measure the receding water column','NODES').node_group=group


def seat_rinsed_floor(scene,*unused):
    wall=bpy.data.objects['Alveolar bed, cortical rim and contiguous vestibule']
    keys=wall.data.shape_keys
    if 'Distal alveolar ridge fitted to the direct second molar' not in keys.key_blocks:
        return
    from released_socket import fit_floor
    floor=bpy.data.objects['Irregular posterior socket floor']
    fit_floor(wall,floor)
    measure_water_column(bpy.data.objects['FLIP socket • 1'],wall,floor)
    bpy.app.handlers.frame_change_post.remove(seat_rinsed_floor)


def wet_tissue(material, levels, mask=None):
    tree = material.node_tree
    node, link = tree.nodes.new, tree.links.new
    shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    height = node('ShaderNodeSeparateXYZ')
    link(node('ShaderNodeNewGeometry').outputs['Position'], height.inputs[0])
    distance = node('ShaderNodeMath')
    distance.operation = 'SUBTRACT'
    link(height.outputs['Z'], distance.inputs[0])
    for frame, mm in levels:
        distance.inputs[1].default_value = mm / 1000
        distance.inputs[1].keyframe_insert('default_value', frame=frame)
    wet = node('ShaderNodeMapRange')
    wet.interpolation_type = 'SMOOTHSTEP'
    wet.inputs['From Min'].default_value = -.00023
    wet.inputs['From Max'].default_value = .0004
    wet.inputs['To Min'].default_value = 1
    wet.inputs['To Max'].default_value = 0
    link(distance.outputs[0], wet.inputs[0])
    amount = wet.outputs[0]
    if mask is not None:
        multiply = node('ShaderNodeMath')
        multiply.operation = 'MULTIPLY'
        link(amount, multiply.inputs[0])
        link(mask, multiply.inputs[1])
        amount = multiply.outputs[0]
    tint = node('ShaderNodeMixRGB')
    tint.blend_type = 'MULTIPLY'
    link(amount, tint.inputs[0])
    link(shader.inputs['Base Color'].links[0].from_socket, tint.inputs[1])
    tint.inputs[2].default_value = (.67,.75,.81,1) if spec.get('clinical_finish') else (.55,.68,.73,1)
    link(tint.outputs[0], shader.inputs['Base Color'])
    finishes = [('Roughness',.49,.115),('Coat Weight',.14,.78),('Coat Roughness',.33,.075)]
    if spec.get('clinical_finish'):
        finishes = [('Roughness',.49,.36),('Coat Weight',.14,.16),('Coat Roughness',.33,.25)]
    for key, dry_value, wet_value in finishes:
        value = node('ShaderNodeMapRange')
        value.inputs['To Min'].default_value = dry_value
        value.inputs['To Max'].default_value = wet_value
        link(amount, value.inputs[0])
        link(value.outputs[0], shader.inputs[key])


def meniscus_reflection(liquid,normal,depth,base,surface):
    tree=liquid.data.materials[0].node_tree
    node,link=tree.nodes.new,tree.links.new
    # A shallow column gives a narrow operating-light reflection. The maximum
    # reflected fraction stays below 1.3 percent so tissue shows through it.
    thickness=node('ShaderNodeMath')
    thickness.operation='MULTIPLY'
    thickness.inputs[1].default_value=1/2.1
    link(depth,thickness.inputs[0])
    ramp=node('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation='B_SPLINE'
    for x,intensity in ((0,.01),(.08,.17),(.22,.42),(.53,.21),(1,.065)):
        stops=ramp.color_ramp.elements
        stop=stops[0] if x==0 else stops[-1] if x==1 else stops.new(x)
        stop.color=(intensity,intensity,intensity,1)
    link(thickness.outputs[0],ramp.inputs[0])
    reflectance=node('ShaderNodeMath')
    reflectance.operation='MULTIPLY'
    reflectance.inputs[1].default_value=.029
    link(ramp.outputs[0],reflectance.inputs[0])
    highlight=node('ShaderNodeBsdfGlossy')
    highlight.inputs['Roughness'].default_value=.23
    highlight.inputs['Color'].default_value=(.82,.945,1,1)
    link(normal,highlight.inputs['Normal'])
    film=node('ShaderNodeMixShader')
    link(reflectance.outputs[0],film.inputs[0])
    link(base,film.inputs[1])
    link(highlight.outputs[0],film.inputs[2])
    link(film.outputs[0],surface)
    strip=bpy.data.lights.new('Soft reflection along the receding saline','AREA')
    strip.shape,strip.size,strip.size_y='ELLIPSE',.007,.018
    strip.energy,strip.diffuse_factor,strip.color=.00022,0,(.84,.94,1.)
    lamp=bpy.data.objects.new(strip.name,strip)
    bpy.context.scene.collection.objects.link(lamp)
    lamp.location=(.02352107,-.0323698,1.55244647)
    target=Vector((.0305,-.0354,1.5255))
    lamp.rotation_euler=(target-lamp.location).to_track_quat('-Z','Y').to_euler()
    receivers=bpy.data.collections.new('Saline meniscus under the operating strip')
    receivers.objects.link(liquid)
    lamp.light_linking.receiver_collection=receivers
    fill=bpy.data.objects['Socket operating light']
    fill.data.energy=.025
    tissue=bpy.data.collections.new('Illuminated inner socket')
    for name in ('Alveolar bed, cortical rim and contiguous vestibule','Irregular posterior socket floor'):
        tissue.objects.link(bpy.data.objects[name])
    fill.light_linking.receiver_collection=tissue


def light_liquid(liquid, camera):
    tree = liquid.data.materials[0].node_tree
    node, link = tree.nodes.new, tree.links.new
    surface = tree.nodes['Material Output'].inputs['Surface']
    original = surface.links[0].from_socket
    fresnel = node('ShaderNodeFresnel')
    fresnel.inputs['IOR'].default_value = 1.333
    gain = node('ShaderNodeMapRange')
    gain.inputs['To Min'].default_value = .065
    gain.inputs['To Max'].default_value = .47
    link(fresnel.outputs[0], gain.inputs[0])
    glossy = node('ShaderNodeBsdfGlossy')
    glossy.inputs['Color'].default_value = (.92, .966, 1, 1)
    glossy.inputs['Roughness'].default_value = .135
    mix = node('ShaderNodeMixShader')
    link(gain.outputs[0], mix.inputs[0])
    link(original, mix.inputs[1])
    link(glossy.outputs[0], mix.inputs[2])
    link(mix.outputs[0], surface)

    focus = Vector((.030, -.035, 1.528))
    view = (camera.matrix_world.translation-focus).normalized()
    reflected = Vector((-view.x, -view.y, abs(view.z))).normalized()
    lamp = bpy.data.lights.new('Rinse reflected operating strip', 'AREA')
    lamp.shape, lamp.energy = 'RECTANGLE', .095
    lamp.size, lamp.size_y, lamp.diffuse_factor = .0075, .025, .05
    light = bpy.data.objects.new(lamp.name, lamp)
    bpy.context.scene.collection.objects.link(light)
    light.location = focus + reflected * .030
    light.rotation_euler = (focus-light.location).to_track_quat('-Z', 'Y').to_euler()
    if spec.get('clinical_finish'):
        # The folded pool produced several strong, superposed reflections.
        # Preserve its measured surface and show the bed through the saline.
        for source in bpy.data.lights:
            if source.name.startswith(('Rinse strip reflection','Rinse reflected operating strip')):
                source.energy *= .15
                source.shape = 'ELLIPSE'
        transmission = node('ShaderNodeBsdfRefraction')
        transmission.inputs['Color'].default_value = (.97,.975,.98,1)
        transmission.inputs['Roughness'].default_value = .075
        transmission.inputs['IOR'].default_value = 1.333
        clear = node('ShaderNodeMixShader')
        clear.inputs[0].default_value = .105
        link(node('ShaderNodeBsdfTransparent').outputs[0],clear.inputs[1])
        link(transmission.outputs[0],clear.inputs[2])
        glint = node('ShaderNodeBsdfGlossy')
        glint.inputs['Roughness'].default_value = .145
        glancing = node('ShaderNodeMath')
        glancing.operation = 'MULTIPLY'
        glancing.inputs[1].default_value = .12
        link(fresnel.outputs[0],glancing.inputs[0])
        dielectric = node('ShaderNodeMixShader')
        link(glancing.outputs[0],dielectric.inputs[0])
        link(clear.outputs[0],dielectric.inputs[1])
        link(glint.outputs[0],dielectric.inputs[2])
        pool = node('ShaderNodeMixShader')
        height = node('ShaderNodeSeparateXYZ')
        link(node('ShaderNodeTexCoord').outputs['Object'],height.inputs[0])
        inlet = node('ShaderNodeMapRange')
        inlet.interpolation_type = 'SMOOTHERSTEP'
        inlet.inputs['From Min'].default_value,inlet.inputs['From Max'].default_value = -.38,-.10
        inlet.inputs['To Min'].default_value,inlet.inputs['To Max'].default_value = .07,.22
        link(height.outputs['Z'],inlet.inputs[0])
        link(inlet.outputs[0],pool.inputs[0])
        link(dielectric.outputs[0],pool.inputs[1])
        link(mix.outputs[0],pool.inputs[2])
        link(pool.outputs[0],surface)
        field = node('ShaderNodeAttribute')
        field.attribute_name = 'Meniscus shading normal'
        normal = node('ShaderNodeVectorTransform')
        normal.vector_type,normal.convert_from,normal.convert_to = 'NORMAL','OBJECT','WORLD'
        link(field.outputs['Vector'],normal.inputs[0])
        # Keep the local impact ripples while softening the voxel-scale edges.
        ripple = node('ShaderNodeMixRGB')
        ripple.inputs[0].default_value = .27
        link(node('ShaderNodeNewGeometry').outputs['Normal'],ripple.inputs[1])
        link(normal.outputs[0],ripple.inputs[2])
        unit = node('ShaderNodeVectorMath')
        unit.operation = 'NORMALIZE'
        link(ripple.outputs[0],unit.inputs[0])
        for layer in (glint,glossy,transmission,fresnel):
            link(unit.outputs[0],layer.inputs['Normal'])
        # The thinnest part of the film reveals the wet tissue. Restore the
        # complete water response through the deeper part of the pool and jet.
        depth=node('ShaderNodeAttribute')
        depth.attribute_name='Depth to the socket lining in mm'
        amount=node('ShaderNodeMapRange')
        amount.interpolation_type='SMOOTHERSTEP'
        amount.inputs['From Min'].default_value=.08
        amount.inputs['From Max'].default_value=2.55
        amount.inputs['To Min'].default_value=.035
        amount.inputs['To Max'].default_value=.43
        link(depth.outputs['Fac'],amount.inputs[0])
        film=node('ShaderNodeMixShader')
        # Preserve the optical response of the inlet above the draining pool.
        inlet_strength=node('ShaderNodeMapRange')
        inlet_strength.interpolation_type='SMOOTHERSTEP'
        inlet_strength.inputs['From Min'].default_value=-.32
        inlet_strength.inputs['From Max'].default_value=-.06
        link(height.outputs['Z'],inlet_strength.inputs[0])
        response=node('ShaderNodeMath')
        response.operation='MAXIMUM'
        link(amount.outputs[0],response.inputs[0])
        link(inlet_strength.outputs[0],response.inputs[1])
        link(response.outputs[0],film.inputs[0])
        link(node('ShaderNodeBsdfTransparent').outputs[0],film.inputs[1])
        link(pool.outputs[0],film.inputs[2])
        meniscus_reflection(liquid,unit.outputs[0],depth.outputs['Fac'],film.outputs[0],surface)


spec = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
if spec.get('clinical_finish'):
    # The buccal wall relaxes after the elevator leaves. Fit the lining only
    # after Blender has evaluated the wall's shape keys at the rinse pose.
    from released_socket import match_rinse_view
    match_rinse_view(spec)
    bpy.app.handlers.frame_change_post.append(seat_rinsed_floor)
if spec['mode'] == 'render':
    # The outer irrigation gate measures this exact mesh at each source pose.
    proof = json.loads(Path(spec['measured_geometry']).read_text())
    source = json.loads(Path(spec['audit']).read_text())['frames']
    frames = [source[row['original']-1]['source_frame'] for row in proof['frames']]
    levels = list(zip(frames, proof['irrigation']['surface_elevation_mm'], strict=True))
    objects = bpy.data.objects
    wall = objects[proof['irrigation']['bed']].data.materials[0]
    mask = next(n for n in wall.node_tree.nodes if n.type == 'ATTRIBUTE' and n.attribute_name == 'Irrigated inner socket')
    wet_tissue(wall, levels, mask.outputs['Fac'])
    wet_tissue(objects[proof['wound_margin']['socket_floor']].data.materials[0], levels)
    light_liquid(objects[proof['irrigation']['liquid']], objects[spec['camera']])
runpy.run_path(str(Path(__file__).with_name(spec['optics_base'])), run_name='__main__')
if seat_rinsed_floor in bpy.app.handlers.frame_change_post:
    raise ValueError('The rinsed socket lining did not meet the native crest')
