"""Shade thin blood directly on the moving gum beneath the source fluid caches."""
import bpy


def coat(tissue, liquids, field_name, reach, clocks=()):
    group = bpy.data.node_groups.new(field_name,'GeometryNodeTree')
    for side in ('INPUT','OUTPUT'):
        group.interface.new_socket(name='Geometry',in_out=side,socket_type='NodeSocketGeometry')
    node,link = group.nodes.new,group.links.new
    union = node('GeometryNodeJoinGeometry')
    for liquid in liquids:
        obj = node('GeometryNodeObjectInfo')
        obj.transform_space = 'RELATIVE'
        obj.inputs['Object'].default_value = liquid
        link(obj.outputs['Geometry'],union.inputs['Geometry'])
    nearest = node('GeometryNodeProximity')
    link(union.outputs[0],nearest.inputs['Geometry'])
    coverage = node('ShaderNodeMapRange')
    coverage.interpolation_type = 'SMOOTHSTEP'
    # Express the width of the wet edge in the tissue object's local space.
    scale = tissue.matrix_world.to_scale().length/(3**.5)
    coverage.inputs['From Min'].default_value = .000035/scale
    radius = coverage.inputs['From Max']
    radius.default_value = reach/scale
    coverage.inputs['To Min'].default_value = 1
    coverage.inputs['To Max'].default_value = 0
    link(nearest.outputs['Distance'],coverage.inputs['Value'])
    if clocks:
        for i,frame in enumerate(clocks):
            phase = i/max(1,len(clocks)-1)
            ease = phase*phase*(3-2*phase)
            radius.default_value = (reach*(1-ease)+.00012*ease)/scale
            radius.keyframe_insert('default_value',frame=frame)
    store = node('GeometryNodeStoreNamedAttribute')
    store.domain,store.data_type = 'POINT','FLOAT'
    store.inputs['Name'].default_value = field_name
    link(node('NodeGroupInput').outputs[0],store.inputs['Geometry'])
    link(coverage.outputs[0],store.inputs['Value'])
    link(store.outputs[0],node('NodeGroupOutput').inputs[0])
    tissue.modifiers.new(field_name,'NODES').node_group = group
    for i,source in enumerate(list(tissue.data.materials)):
        material = source.copy()
        tissue.data.materials[i] = material
        tree = material.node_tree
        add,connect = tree.nodes.new,tree.links.new
        output = next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL').inputs['Surface']
        previous = output.links[0].from_socket
        attribute = add('ShaderNodeAttribute')
        attribute.attribute_name = field_name
        blood = add('ShaderNodeBsdfPrincipled')
        for name,value in [('Base Color',(.18,.012,.009,1)),('Roughness',.225),('IOR',1.345),
                           ('Coat Weight',.38),('Coat Roughness',.17)]:
            blood.inputs[name].default_value = value
        mix = add('ShaderNodeMixShader')
        connect(attribute.outputs['Fac'],mix.inputs[0])
        connect(previous,mix.inputs[1])
        connect(blood.outputs[0],mix.inputs[2])
        connect(mix.outputs[0],output)


def coat_suction(clocks):
    objects = bpy.data.objects
    lingual = objects['Lingual gingiva • wound margin']
    buccal = objects['Attached buccal flap • deforming wound lip']
    margin = [objects[f'FLIP margin • {i}'] for i in range(6,10)]
    margin.append(objects['Moving blood meniscus on Lingual gingiva • wound margin'])
    # Reproject the native film, including the moving meniscus, onto the
    # actual gingival mesh. Its silhouette is exactly the tissue silhouette.
    for fluid in margin:
        fluid.visible_camera = fluid.visible_shadow = False
    coat(lingual,margin,'Thin marginal blood on the lingual cuff',.00053)
    # The visible stream itself will be fitted to the flap downstream. Use a
    # separate copy of the original FLIP cache to sample its wet footprint.
    raw = objects['FLIP suction • 1'].copy()
    raw.name = 'Unfitted fluid cache for the suction footprint'
    bpy.context.scene.collection.objects.link(raw)
    raw.visible_camera = raw.visible_shadow = False
    coat(buccal,[raw],'Blood wetting the flap below the inlet',.00145,clocks)
