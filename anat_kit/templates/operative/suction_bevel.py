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
