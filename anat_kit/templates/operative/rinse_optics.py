"""Light the registered FLIP surface and expose the wall as the saline drains."""
import json
import math
import runpy
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def settle_pool(group, geometry, ray, liquid):
    """Draw the pooled part of the FLIP cache into a film over the real lining."""
    node,link=group.nodes.new,group.links.new
    def multiply(a,b):
        value=node('ShaderNodeMath')
        value.operation='MULTIPLY'
        for socket,arg in zip(value.inputs,(a,b)):
            if isinstance(arg,float):
                socket.default_value=arg
            else:
                link(arg,socket)
        return value.outputs[0]

    def ramp(field,lo,hi,start,end):
        value=node('ShaderNodeMapRange')
        value.interpolation_type='SMOOTHERSTEP'
        for name,amount in zip(('From Min','From Max','To Min','To Max'),(lo,hi,start,end)):
            value.inputs[name].default_value=amount
        link(field,value.inputs[0])
        return value.outputs[0]

    position=node('GeometryNodeInputPosition').outputs[0]
    xyz=node('ShaderNodeSeparateXYZ')
    link(position,xyz.inputs[0])
    # At the archive's 0.01 object scale, the upper limit is 1.15 mm
    # below the local origin. The incoming stream and cannula are above it.
    pooled=ramp(xyz.outputs['Z'],-.40,-.115,1.,0.)
    planar=node('ShaderNodeCombineXYZ')
    for axis in ('X','Y'):
        link(xyz.outputs[axis],planar.inputs[axis])
    radius=node('ShaderNodeVectorMath')
    radius.operation='LENGTH'
    link(planar.outputs[0],radius.inputs[0])
    shoreline=ramp(radius.outputs['Value'],.21,.51,0.,1.)
    inset=node('ShaderNodeVectorMath')
    inset.operation='SCALE'
    link(planar.outputs[0],inset.inputs[0])
    link(multiply(-.23,multiply(pooled,shoreline)),inset.inputs['Scale'])
    inward=node('GeometryNodeSetPosition')
    link(geometry,inward.inputs['Geometry'])
    link(inset.outputs[0],inward.inputs['Offset'])
    # The far lobe recedes toward the point where the jet meets the bed.
    # Its shoreline moves on the fixed native floor as the outer film thins.
    source=json.loads(Path(spec['audit']).read_text())['frames']
    poses=source[spec['start']-1:spec['start']+43]
    retreat=node('ShaderNodeValue')
    for i,pose in enumerate(poses):
        u=max(0.,min(1.,(i-10)/33))
        retreat.outputs[0].default_value=u*u*(3-2*u)
        retreat.outputs[0].keyframe_insert('default_value',frame=pose['source_frame'])
    y_line=liquid.matrix_world.inverted()@Vector((.0308,-.0344,1.5256))
    distance=node('ShaderNodeMath')
    distance.operation='SUBTRACT'
    distance.inputs[0].default_value=y_line.y
    link(xyz.outputs['Y'],distance.inputs[1])
    upstream=node('ShaderNodeMath')
    upstream.operation='MAXIMUM'
    link(distance.outputs[0],upstream.inputs[0])
    amount=multiply(pooled,retreat.outputs[0])
    upstream.inputs[1].default_value=0.
    across=node('ShaderNodeCombineXYZ')
    link(multiply(.61,multiply(upstream.outputs[0],amount)),across.inputs['Y'])
    shoreline_move=node('GeometryNodeSetPosition')
    link(inward.outputs[0],shoreline_move.inputs['Geometry'])
    link(across.outputs[0],shoreline_move.inputs['Offset'])
    depth=node('ShaderNodeMapRange')
    link(retreat.outputs[0],depth.inputs[0])
    depth.inputs['To Min'].default_value=-.36
    depth.inputs['To Max'].default_value=-.86
    vertical=node('ShaderNodeCombineXYZ')
    link(multiply(depth.outputs[0],multiply(pooled,ray.outputs['Hit Distance'])),vertical.inputs['Z'])
    film=node('GeometryNodeSetPosition')
    link(shoreline_move.outputs[0],film.inputs['Geometry'])
    link(ray.outputs['Is Hit'],film.inputs['Selection'])
    link(vertical.outputs[0],film.inputs['Offset'])
    return film.outputs[0]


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
    geometry=settle_pool(group,node('NodeGroupInput').outputs[0],ray,liquid)
    link(geometry,field.inputs['Geometry'])
    link(field.outputs[0],node('NodeGroupOutput').inputs[0])
    liquid.modifiers.new('Measure the receding water column','NODES').node_group=group


def seat_rinsed_floor(scene,*unused):
    wall=bpy.data.objects['Alveolar bed, cortical rim and contiguous vestibule']
    keys=wall.data.shape_keys
    if 'Distal alveolar ridge fitted to the direct second molar' not in keys.key_blocks:
        return
    from released_socket import fit_floor
    from vestibular_attachment import fit_buccal_margin
    floor=bpy.data.objects['Irregular posterior socket floor']
    fit_floor(wall,floor)
    fit_buccal_margin(wall)
    measure_water_column(bpy.data.objects['FLIP socket • 1'],wall,floor)
    bpy.app.handlers.frame_change_post.remove(seat_rinsed_floor)


def expose_fossa(wall,levels):
    """Shade the damp, blood-stained floor revealed behind the retreating water."""
    material=wall.data.materials[0]
    tree=material.node_tree
    node,link=tree.nodes.new,tree.links.new
    def ramp(value,lo,hi,a,b):
        m=node('ShaderNodeMapRange')
        m.interpolation_type='SMOOTHERSTEP'
        for k,x in zip(('From Min','From Max','To Min','To Max'),(lo,hi,a,b)):m.inputs[k].default_value=x
        link(value,m.inputs[0])
        return m.outputs[0]
    def product(a,b):
        m=node('ShaderNodeMath');m.operation='MULTIPLY'
        link(a,m.inputs[0]);link(b,m.inputs[1]);return m.outputs[0]
    geo=node('ShaderNodeNewGeometry')
    axes=node('ShaderNodeSeparateXYZ');link(geo.outputs['Position'],axes.inputs[0])
    side=ramp(axes.outputs['Y'],-.0396,-.0353,1.,0.)
    below=ramp(axes.outputs['Z'],1.5246,1.5270,1.,0.)
    extent=node('ShaderNodeAttribute');extent.attribute_name='Irrigated inner socket'
    local=product(extent.outputs['Fac'],product(side,below))
    drained=node('ShaderNodeValue')
    for i,(clock,mm) in enumerate(levels):
        u=max(0.,min(1.,(i-10)/33));drained.outputs[0].default_value=u*u*(3-2*u)
        drained.outputs[0].keyframe_insert('default_value',frame=clock)
    mineral=node('ShaderNodeTexNoise');mineral.inputs['Scale'].default_value=3100
    mineral.inputs['Detail'].default_value=3.;mineral.inputs['Distortion'].default_value=.41
    link(geo.outputs['Position'],mineral.inputs[0])
    tint=node('ShaderNodeValToRGB');stops=tint.color_ramp.elements
    stops[0].position,stops[0].color=.24,(.079,.020,.018,1)
    stops[1].position,stops[1].color=.75,(.24,.085,.059,1)
    stops.new(.49).color=(.128,.041,.03,1)
    link(mineral.outputs['Fac'],tint.inputs[0])
    lining=node('ShaderNodeBsdfPrincipled')
    native=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED' and n!=lining)
    tissue=node('ShaderNodeMixRGB')
    tissue.inputs[0].default_value=.42
    link(native.inputs['Base Color'].links[0].from_socket,tissue.inputs[1])
    link(tint.outputs[0],tissue.inputs[2])
    link(tissue.outputs[0],lining.inputs['Base Color'])
    lining.inputs['Roughness'].default_value=.64
    lining.inputs['Specular IOR Level'].default_value=.18
    lining.inputs['Coat Weight'].default_value=.025
    b=node('ShaderNodeBump')
    b.inputs['Distance'].default_value=.000084;b.inputs['Strength'].default_value=.30
    link(mineral.outputs['Fac'],b.inputs['Height']);link(b.outputs[0],lining.inputs['Normal'])
    destination=tree.nodes['Material Output'].inputs['Surface'];previous=destination.links[0].from_socket
    mix=node('ShaderNodeMixShader');link(product(local,drained.outputs[0]),mix.inputs[0])
    link(previous,mix.inputs[1]);link(lining.outputs[0],mix.inputs[2]);link(mix.outputs[0],destination)



def open_cannula(tube):
    """Continue the existing metal tube around the inner bore at its outlet."""
    curve=tube.data
    points=curve.splines[0].bezier_points
    mouth=points[0].co
    axis=(points[1].co-mouth).normalized()
    u=axis.orthogonal().normalized()
    v=axis.cross(u).normalized()
    radius=curve.bevel_depth*points[0].radius
    curve.use_fill_caps=False
    rings=((0.,1.),(-.000010,.96),(-.000014,.75),(0.,.718),(.00015,.715),(.00135,.715))
    vertices,faces=[],[]
    count=32
    for row,(depth,fraction) in enumerate(rings):
        for i in range(count):
            angle=math.tau*i/count
            vertices.append(mouth+depth*axis+radius*fraction*(u*math.cos(angle)+v*math.sin(angle)))
            if row:
                a=(row-1)*count+i
                b=(row-1)*count+(i+1)%count
                faces.append((a,b,b+count,a+count))
    mesh=bpy.data.meshes.new('Irrigation cannula bore')
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    rim=bpy.data.objects.new(mesh.name,mesh)
    bpy.context.scene.collection.objects.link(rim)
    rim.parent=tube
    mesh.materials.append(tube.material_slots[0].material)
    for face in mesh.polygons:
        face.use_smooth=True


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
        amount.inputs['To Max'].default_value=.30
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
        # Above the pool, retain a little more of the refracted steel and wall
        # in the registered stream leaving the open end of the cannula.
        pooled=surface.links[0].from_socket
        z=node('ShaderNodeSeparateXYZ')
        link(node('ShaderNodeNewGeometry').outputs['Position'],z.inputs[0])
        jet=node('ShaderNodeMapRange')
        jet.interpolation_type='SMOOTHERSTEP'
        jet.inputs['From Min'].default_value,jet.inputs['From Max'].default_value=1.5289,1.5324
        jet.inputs['To Max'].default_value=.19
        link(z.outputs['Z'],jet.inputs[0])
        liquid_jet=node('ShaderNodeBsdfPrincipled')
        for key,value in [('Base Color',(.57,.77,.83,1)),('Transmission Weight',.77),
                          ('Roughness',.115),('IOR',1.333),('Coat Weight',.18)]:
            liquid_jet.inputs[key].default_value=value
        efflux=node('ShaderNodeMixShader')
        link(jet.outputs[0],efflux.inputs[0])
        link(pooled,efflux.inputs[1])
        link(liquid_jet.outputs[0],efflux.inputs[2])
        link(efflux.outputs[0],surface)


spec = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
if spec.get('clinical_finish'):
    # The buccal wall relaxes after the elevator leaves. Fit the lining only
    # after Blender has evaluated the wall's shape keys at the rinse pose.
    from released_socket import match_rinse_view
    match_rinse_view(spec)
    open_cannula(bpy.data.objects['Bent metal irrigation tip'])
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
    if spec.get('clinical_finish'):
        def finish_fossa(scene,*unused):
            expose_fossa(objects[proof['irrigation']['bed']],levels)
            bpy.app.handlers.render_pre.remove(finish_fossa)
        bpy.app.handlers.render_pre.append(finish_fossa)
runpy.run_path(str(Path(__file__).with_name(spec['optics_base'])), run_name='__main__')
if seat_rinsed_floor in bpy.app.handlers.frame_change_post:
    raise ValueError('The rinsed socket lining did not meet the native crest')
if spec.get('clinical_finish') and spec['mode']=='audit':
    from buccal_cuff import check_edge
    check_edge(spec)
