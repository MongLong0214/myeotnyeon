"""Let real cusp relief govern colour and roughness on the retrieved enamel."""
def resolve_fissures(material):
    tree = material.node_tree
    node,link = tree.nodes.new,tree.links.new
    shader = next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    ao = node('ShaderNodeAmbientOcclusion')
    ao.only_local,ao.samples = True,12
    ao.inputs['Distance'].default_value = .0022
    cavity = node('ShaderNodeMapRange')
    cavity.interpolation_type = 'SMOOTHSTEP'
    cavity.inputs['From Min'].default_value,cavity.inputs['From Max'].default_value = .48,.98
    cavity.inputs['To Min'].default_value,cavity.inputs['To Max'].default_value = .88,0.
    link(ao.outputs['AO'],cavity.inputs[0])
    base = shader.inputs['Base Color']
    tint = node('ShaderNodeMixRGB')
    tint.blend_type = 'MULTIPLY'
    link(cavity.outputs[0],tint.inputs[0])
    if base.is_linked:
        link(base.links[0].from_socket,tint.inputs[1])
    else:
        tint.inputs[1].default_value = base.default_value
    tint.inputs[2].default_value = (.55,.38,.23,1)
    link(tint.outputs[0],base)
    rest = node('ShaderNodeAttribute')
    rest.attribute_name = 'Molar rest coordinate'
    patches = node('ShaderNodeTexNoise')
    patches.inputs['Scale'].default_value,patches.inputs['Detail'].default_value = 1850,2.4
    link(rest.outputs['Vector'],patches.inputs['Vector'])
    damp = node('ShaderNodeMapRange')
    damp.inputs['To Min'].default_value,damp.inputs['To Max'].default_value = .24,.42
    link(patches.outputs['Fac'],damp.inputs['Value'])
    rough = node('ShaderNodeMath')
    rough.operation = 'MULTIPLY_ADD'
    link(cavity.outputs[0],rough.inputs[0])
    rough.inputs[1].default_value = .22
    link(damp.outputs[0],rough.inputs[2])
    link(rough.outputs[0],shader.inputs['Roughness'])
    for name,value in [('Coat Weight',.13),('Coat Roughness',.23),('Specular IOR Level',.32)]:
        socket = shader.inputs[name]
        for edge in list(socket.links):
            tree.links.remove(edge)
        socket.default_value = value


def align_retrieved_roots():
    import math
    import bpy
    from mathutils import Quaternion,Vector
    obj = bpy.data.objects['Retrieved superior root segment']
    inferior = bpy.data.objects['Retrieved inferior root segment']
    # Open the matched cuts along the native longitudinal axis. Compensate
    # for the final rotation the archive applies while it seats the specimen.
    base = Quaternion((0,1,0),-.94)
    presented = inferior.rotation_quaternion @ Quaternion((0,1,0),math.radians(160))
    rotation = presented @ base.inverted()
    def contact(q):
        points = [q@v.co for v in obj.data.vertices]
        return Vector(((min(p.x for p in points)+max(p.x for p in points))/2,
                       (min(p.y for p in points)+max(p.y for p in points))/2,min(p.z for p in points)))
    obj.parent.location += contact(obj.rotation_quaternion)-contact(rotation)+Vector((.00055,-.0012,0))
    obj.rotation_quaternion = rotation
