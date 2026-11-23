"""Keep the exterior cementum distinct from exposed dentin and local blood."""
import bpy


def finish_roots():
    for material in list(bpy.data.materials):
        if 'cementum' not in material.name.lower() or not material.node_tree:
            continue
        tree = material.node_tree
        node, link = tree.nodes.new, tree.links.new
        shader = tree.nodes.get('Principled BSDF')
        if not shader:
            continue
        inputs = shader.inputs
        base = inputs['Base Color']
        previous = base.links[0].from_node if base.is_linked else None
        authored_blood = (previous.inputs[0].links[0].from_socket
                          if previous and previous.type == 'MIX_RGB' and previous.inputs[0].is_linked else None)
        coordinates = node('ShaderNodeTexCoord')
        grain = node('ShaderNodeTexNoise')
        link(coordinates.outputs['Object'], grain.inputs['Vector'])
        grain.inputs['Scale'].default_value = 2800
        grain.inputs['Detail'].default_value = 2.5
        shade = node('ShaderNodeMixRGB')
        link(grain.outputs['Fac'], shade.inputs[0])
        shade.inputs[1].default_value = (.50, .38, .22, 1)
        shade.inputs[2].default_value = (.77, .64, .44, 1)
        link(shade.outputs[0], base)
        for name, value in [('Roughness', .61), ('Coat Weight', .06), ('Coat Roughness', .38), ('Specular IOR Level', .27)]:
            socket = inputs[name]
            for old in list(socket.links):
                tree.links.remove(old)
            socket.default_value = value
        if authored_blood:
            mask = node('ShaderNodeMapRange')
            mask.interpolation_type = 'SMOOTHSTEP'
            mask.inputs['From Min'].default_value = .50
            mask.inputs['From Max'].default_value = .95
            link(authored_blood, mask.inputs['Value'])
            film = node('ShaderNodeMixRGB')
            link(mask.outputs[0], film.inputs[0])
            link(shade.outputs[0], film.inputs[1])
            film.inputs[2].default_value = (.29, .071, .039, 1)
            link(film.outputs[0], base)
            wet = node('ShaderNodeMapRange')
            wet.inputs['To Min'].default_value = .66
            wet.inputs['To Max'].default_value = .32
            link(mask.outputs[0], wet.inputs['Value'])
            link(wet.outputs[0], inputs['Roughness'])
        bump = node('ShaderNodeBump')
        bump.inputs['Strength'].default_value = .20
        bump.inputs['Distance'].default_value = .000030
        link(grain.outputs['Fac'], bump.inputs['Height'])
        link(bump.outputs[0], inputs['Normal'])
        # The legacy edition applies its own gloss to materials marked cementum.
        material.name = material.name.replace('cementum', 'external root surface')
