"""Expose the hollow Frazier bevel to the operative camera while retaining its inlet."""
import bpy
from mathutils import Vector


def present_bevel(camera):
    tip = bpy.data.objects['Suction bevel and annular steel wall']
    mesh = tip.data
    if len(mesh.vertices)!=200:
        raise ValueError('Expected the five registered rings of the Frazier bevel')
    direction = tip.matrix_world.inverted() @ camera.matrix_world.translation
    eye = Vector((direction.x,direction.y)).normalized()
    for i in (0,1,4):
        for j in range(40):
            vertex = mesh.vertices[40*i+j]
            radial = Vector((vertex.co.x,vertex.co.y)).normalized()
            # The low side stays against the liquid. Cutting back the near
            # side exposes the inner tangent ring and the film crossing it.
            vertex.co.z += .00083*(1+radial.dot(eye))
    inside = tip.data.materials[0].copy()
    inside.name = 'Satin interior of the wet Frazier cannula'
    tree = inside.node_tree
    shader = next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    for name,value in [('Base Color',(.16,.17,.18,1)),('Roughness',.41),('Metallic',.82)]:
        socket = shader.inputs[name]
        for edge in list(socket.links):
            tree.links.remove(edge)
        socket.default_value = value
    # Metal at the entrance picks up the operatory light. The same bore
    # receives substantially less light a few millimetres inside the tip.
    coordinate = tree.nodes.new('ShaderNodeTexCoord')
    coordinate.object = tip
    xyz = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(coordinate.outputs['Object'],xyz.inputs[0])
    gradient = tree.nodes.new('ShaderNodeMapRange')
    gradient.inputs['From Min'].default_value = .0004
    gradient.inputs['From Max'].default_value = .0024
    tree.links.new(xyz.outputs['Z'],gradient.inputs[0])
    tint = tree.nodes.new('ShaderNodeValToRGB')
    tint.color_ramp.elements[0].color = (.27,.28,.29,1)
    tint.color_ramp.elements[1].color = (.011,.013,.016,1)
    tree.links.new(gradient.outputs[0],tint.inputs[0])
    tree.links.new(tint.outputs[0],shader.inputs['Base Color'])
    mesh.materials.append(inside)
    for face in mesh.polygons[120:160]:
        face.material_index = len(mesh.materials)-1
    for face in mesh.polygons[160:200]:
        face.use_smooth = False
    mesh.update()


def drain_to_inlet(liquid,flap,rig,clocks):
    from marginal_blood import coat

    # Finish the draw before the last six poses so the drained margin is visible
    # while the native bevel continues its approach.
    drain_end = max(1,len(clocks)-6)
    sources = []
    objects = bpy.data.objects
    margin = [objects[f'FLIP margin • {i}'] for i in range(1,6)]
    margin.append(objects['Moving blood meniscus on '+flap.name])
    for wet in margin:
        raw = wet.copy()
        raw.name = 'Unprojected blood on the suction side '+wet.name
        bpy.context.scene.collection.objects.link(raw)
        for modifier in list(raw.modifiers):
            if modifier.name=='Adhere blood film to wound':
                raw.modifiers.remove(modifier)
        sources.append(raw)
        for ob in (wet,raw):
            for ray in ('camera','shadow','glossy','transmission','diffuse','volume_scatter'):
                setattr(ob,'visible_'+ray,False)
    coat(flap,sources,'Residual blood on the suction margin',.00063,clocks)
    for material in flap.data.materials:
        tree = material.node_tree
        width = next((n for n in tree.nodes if n.label=='Blood film reach'),None)
        if width is None:
            continue
        outputs = [e.to_socket for e in width.outputs[0].links]
        coord = tree.nodes.new('ShaderNodeTexCoord')
        coord.object = rig
        radius = tree.nodes.new('ShaderNodeVectorMath')
        radius.operation = 'LENGTH'
        tree.links.new(coord.outputs['Object'],radius.inputs[0])
        reach = tree.nodes.new('ShaderNodeMapRange')
        reach.interpolation_type = 'SMOOTHSTEP'
        reach.inputs['From Min'].default_value = .0012
        reach.inputs['From Max'].default_value = .006
        tree.links.new(radius.outputs['Value'],reach.inputs[0])
        scale = tree.nodes.new('ShaderNodeMath')
        scale.operation = 'MULTIPLY'
        tree.links.new(width.outputs[0],scale.inputs[0])
        tree.links.new(reach.outputs[0],scale.inputs[1])
        for dst in outputs:
            tree.links.new(scale.outputs[0],dst)
        for i,clock in enumerate(clocks):
            u = min(1.,i/drain_end)
            reach.inputs['To Min'].default_value = 1-.94*u*u*(3-2*u)
            reach.inputs['To Min'].keyframe_insert('default_value',frame=clock)

    group = bpy.data.node_groups.new('Thinning blood between mucosa and suction mouth','GeometryNodeTree')
    for side in ('INPUT','OUTPUT'):
        group.interface.new_socket(name='Geometry',in_out=side,socket_type='NodeSocketGeometry')
    node,link = group.nodes.new,group.links.new
    def object_info(ob):
        item = node('GeometryNodeObjectInfo')
        item.transform_space = 'RELATIVE'
        item.inputs['Object'].default_value = ob
        return item.outputs
    def vector(op,a,b):
        item = node('ShaderNodeVectorMath')
        item.operation = op
        link(a,item.inputs[0])
        link(b,item.inputs['Scale' if op=='SCALE' else 1])
        return item.outputs['Value' if op=='DOT_PRODUCT' else 0]
    inlet = object_info(rig)['Location']
    nearest = node('GeometryNodeProximity')
    link(object_info(flap)['Geometry'],nearest.inputs['Geometry'])
    link(inlet,nearest.inputs['Sample Position'])
    axis = vector('SUBTRACT',nearest.outputs['Position'],inlet)
    position = node('GeometryNodeInputPosition').outputs[0]
    delta = vector('SUBTRACT',position,inlet)
    fraction = node('ShaderNodeMath')
    fraction.operation, fraction.use_clamp = 'DIVIDE', True
    link(vector('DOT_PRODUCT',axis,delta),fraction.inputs[0])
    link(vector('DOT_PRODUCT',axis,axis),fraction.inputs[1])
    centre = vector('ADD',inlet,vector('SCALE',axis,fraction.outputs[0]))
    thinner = node('ShaderNodeMix')
    thinner.data_type = 'VECTOR'
    link(position,thinner.inputs[4])
    link(centre,thinner.inputs[5])
    for i,clock in enumerate(clocks):
        u=min(1.,i/drain_end)
        thinner.inputs[0].default_value = .18+.66*u*u*(3-2*u)
        thinner.inputs[0].keyframe_insert('default_value',frame=clock)
    move = node('GeometryNodeSetPosition')
    link(node('NodeGroupInput').outputs[0],move.inputs['Geometry'])
    link(thinner.outputs[1],move.inputs['Position'])
    link(move.outputs[0],node('NodeGroupOutput').inputs[0])
    liquid.modifiers.new('Continuous reduction in aspirated volume','NODES').node_group=group
    material = bpy.data.materials.new('Blood and saline drawn into the Frazier lumen')
    material.use_nodes = True
    shader = material.node_tree.nodes['Principled BSDF']
    for name,value in [('Base Color',(.16,.011,.005,1)),('Roughness',.18),
                       ('Coat Weight',.44),('IOR',1.345),('Transmission Weight',.13)]:
        shader.inputs[name].default_value = value
    liquid.data.materials.clear()
    liquid.data.materials.append(material)
    pool_on_mucosa(flap,rig,clocks)
    from suction_meniscus import draw_meniscus
    draw_meniscus(liquid,flap,rig,clocks,material)


def pool_on_mucosa(flap,rig,clocks):
    # These positions follow the actual wet strip on the reflected mucosa in
    # the source scene, sampled in world millimetres at the aspiration pose.
    trace=[(37.0,-44.2,1536.8),(37.8,-42.1,1535.2),(38.2,-41.2,1534.5),
           (38.9,-39.6,1533.5),(39.8,-38.0,1533.7),(40.1,-36.0,1534.0),
           (40.4,-34.0,1534.1),(40.5,-32.0,1534.6),(40.4,-29.5,1534.8)]
    mesh=bpy.data.meshes.new('Measured path of blood on the inner flap')
    mesh.from_pydata([Vector(p)*.001 for p in trace],[(i,i+1) for i in range(len(trace)-1)],[])
    mesh.update()
    path=bpy.data.objects.new(mesh.name,mesh)
    bpy.context.scene.collection.objects.link(path)
    group=bpy.data.node_groups.new('Wet footprint on the reflected tissue','GeometryNodeTree')
    for io in ('INPUT','OUTPUT'):
        group.interface.new_socket(name='Geometry',in_out=io,socket_type='NodeSocketGeometry')
    node,link=group.nodes.new,group.links.new
    obj=node('GeometryNodeObjectInfo')
    obj.transform_space='RELATIVE'
    obj.inputs['Object'].default_value=path
    nearest=node('GeometryNodeProximity')
    nearest.target_element='EDGES'
    link(obj.outputs['Geometry'],nearest.inputs['Geometry'])
    store=node('GeometryNodeStoreNamedAttribute')
    store.domain,store.data_type='POINT','FLOAT'
    store.inputs['Name'].default_value='Distance from inner wet margin'
    link(nearest.outputs['Distance'],store.inputs['Value'])
    link(node('NodeGroupInput').outputs[0],store.inputs['Geometry'])
    link(store.outputs[0],node('NodeGroupOutput').inputs[0])
    flap.modifiers.new('Register the surface pool to mucosa','NODES').node_group=group

    # Only the inner wet footprint carries the moving pool. Its irregular
    # margin exposes the collagen surface progressively from the free end.
    tree=flap.data.materials[0].node_tree
    node,link=tree.nodes.new,tree.links.new
    output=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL').inputs['Surface']
    substrate=output.links[0].from_socket
    original=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    def calc(op,a,b):
        v=node('ShaderNodeMath')
        v.operation=op
        for socket,value in zip(v.inputs,(a,b)):
            if isinstance(value,(int,float)):
                socket.default_value=value
            else:
                link(value,socket)
        return v.outputs[0]
    def ramp(value,lo,hi,reverse=False):
        v=node('ShaderNodeMapRange')
        v.interpolation_type='SMOOTHERSTEP'
        v.inputs['From Min'].default_value,v.inputs['From Max'].default_value=lo,hi
        if reverse:
            v.inputs['To Min'].default_value,v.inputs['To Max'].default_value=1.,0.
        link(value,v.inputs[0])
        return v.outputs[0]
    pos=node('ShaderNodeNewGeometry').outputs['Position']
    noise=node('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value,noise.inputs['Detail'].default_value=1280.,2.8
    link(pos,noise.inputs[0])
    field=node('ShaderNodeAttribute')
    field.attribute_name=store.inputs['Name'].default_value
    distance=calc('MULTIPLY',field.outputs['Fac'],1000*flap.matrix_world.to_scale().x)
    distance=calc('ADD',distance,calc('MULTIPLY',noise.outputs['Fac'],.42))
    footprint=ramp(distance,1.13,1.98,True)
    coords=node('ShaderNodeSeparateXYZ')
    link(pos,coords.inputs[0])
    front=node('ShaderNodeValue')
    front.label='Remaining wet length on each side of the inlet (mm)'
    inlet_y=1000*rig.matrix_world.translation.y
    for i,clock in enumerate(clocks):
        u=min(1.,i/(len(clocks)-4))
        radius=abs(trace[-1][1]-inlet_y)+.35
        front.outputs[0].default_value=radius+(.52-radius)*u*u*(3-2*u)
        front.outputs[0].keyframe_insert('default_value',frame=clock)
    longitudinal=calc('SUBTRACT',calc('MULTIPLY',coords.outputs['Y'],1000),inlet_y)
    along=calc('SUBTRACT',front.outputs[0],calc('ABSOLUTE',longitudinal,0))
    rim_distance=calc('MULTIPLY',calc('MULTIPLY',distance,distance),1.16)
    edge=calc('SUBTRACT',calc('ADD',along,calc('MULTIPLY',noise.outputs['Fac'],.64)),rim_distance)
    width=ramp(edge,-.28,1.4)
    pool=ramp(calc('SUBTRACT',distance,calc('MULTIPLY',width,.69)),.37,1.03,True)
    pool=calc('MULTIPLY',pool,ramp(edge,-.23,.22))
    tissue=node('ShaderNodeBsdfPrincipled')
    collagen=node('ShaderNodeValToRGB')
    collagen.color_ramp.elements[0].color=(.38,.12,.111,1)
    collagen.color_ramp.elements[1].color=(.75,.35,.29,1)
    link(noise.outputs['Fac'],collagen.inputs[0])
    colour=collagen.outputs[0]
    if original.inputs['Base Color'].links:
        fibres=node('ShaderNodeMixRGB')
        fibres.inputs[0].default_value=.57
        link(original.inputs['Base Color'].links[0].from_socket,fibres.inputs[1])
        link(colour,fibres.inputs[2])
        colour=fibres.outputs[0]
    link(colour,tissue.inputs['Base Color'])
    tissue.inputs['Roughness'].default_value=.42
    tissue.inputs['Subsurface Weight'].default_value=.13
    tissue.inputs['Subsurface Scale'].default_value=.00044
    if original.inputs['Normal'].links:
        link(original.inputs['Normal'].links[0].from_socket,tissue.inputs['Normal'])
    blood=node('ShaderNodeBsdfPrincipled')
    tint=node('ShaderNodeMixRGB')
    absorption=calc('MULTIPLY',pool,calc('ADD',.40,calc('MULTIPLY',noise.outputs['Fac'],.56)))
    link(absorption,tint.inputs[0])
    link(colour,tint.inputs[1])
    tint.inputs[2].default_value=(.24,.012,.023,1)
    link(tint.outputs[0],blood.inputs['Base Color'])
    blood.inputs['IOR'].default_value=1.34
    blood.inputs['Roughness'].default_value=.155
    blood.inputs['Coat Weight'].default_value=.36
    # A shallow meniscus is visible at the pigment boundary in grazing light.
    rim=node('ShaderNodeBump')
    rim.inputs['Distance'].default_value=.00012
    rim.inputs['Strength'].default_value=.55
    ripple=node('ShaderNodeTexNoise')
    ripple.noise_dimensions='4D'
    ripple.inputs['Scale'].default_value,ripple.inputs['Detail'].default_value=2100.,2.
    link(pos,ripple.inputs[0])
    for i,clock in enumerate(clocks):
        ripple.inputs['W'].default_value=.055*i
        ripple.inputs['W'].keyframe_insert('default_value',frame=clock)
    link(calc('MULTIPLY',pool,calc('ADD',.64,calc('MULTIPLY',ripple.outputs['Fac'],.45))),rim.inputs['Height'])
    if original.inputs['Normal'].links:
        link(original.inputs['Normal'].links[0].from_socket,rim.inputs['Normal'])
    link(rim.outputs[0],blood.inputs['Normal'])
    layers=node('ShaderNodeMixShader')
    link(pool,layers.inputs[0])
    link(tissue.outputs[0],layers.inputs[1])
    link(blood.outputs[0],layers.inputs[2])
    mix=node('ShaderNodeMixShader')
    link(footprint,mix.inputs[0])
    link(substrate,mix.inputs[1])
    link(layers.outputs[0],mix.inputs[2])
    link(mix.outputs[0],output)


def inlet_evidence(scene,result,source,archive,liquid,flap,rig):
    import math
    import numpy as np
    from contact import MeshCache, measure

    tip=bpy.data.objects['Suction bevel and annular steel wall']
    cache=MeshCache()
    samples=[]
    for row in result['frames']:
        pose=source[row['original']-1]
        clock=pose['source_frame']
        scene.frame_set(math.floor(clock),subframe=clock%1)
        graph=bpy.context.evaluated_depsgraph_get()
        metal=cache.get(tip,graph,clock)
        row['depths']=[d for d in row['depths'] if d[0]!=tip.name]
        for j in pose['targets']:
            body=bpy.data.objects[archive['targets'][j]]
            if body.hide_render or body.name in result['excluded']:
                continue
            depth,_=measure(metal,cache.get(body,graph,clock),sheet=j==0)
            if depth:
                row['depths'].append([tip.name,body.name,round(depth,6)])
        tissue=flap.evaluated_get(graph)
        inlet=rig.matrix_world.translation
        hit,near,_,_=tissue.closest_point_on_mesh(tissue.matrix_world.inverted()@inlet)
        if not hit:
            raise ValueError('Cannot locate the gingival end of the aspirated blood')
        axis=(tissue.matrix_world@near-inlet).normalized()
        fluid=cache.get(liquid,graph,clock)
        delta=fluid.points-np.asarray(inlet)*1000
        distance=np.linalg.norm(delta-np.outer(delta@axis,axis),axis=1)
        samples.append(round(float(np.quantile(distance,.9)),4))
    if samples[-1]>=.73*samples[0]:
        raise ValueError(('Aspirated fluid did not visibly narrow toward the lumen',samples))
    result['draining_inlet']=dict(bevel=tip.name,liquid=liquid.name,
        radial_distance_90th_percentile_mm=samples,hard_contact_poses=len(samples))
