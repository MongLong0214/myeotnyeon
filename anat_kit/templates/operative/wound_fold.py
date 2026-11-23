"""Thin the exposed edge of the reflected flap while preserving its attached base."""
import json
import math
import runpy
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def relax_flap(flap):
    across, along = 32, 88
    if len(flap.data.vertices) != (across+1)*(along+1):
        raise ValueError('Unrecognized topology in the registered buccal flap')
    reflected = flap.data.shape_keys.key_blocks['Buccal reflection, attached at base']
    shell = flap.modifiers['Full mucoperiosteal thickness']
    thickness = flap.vertex_groups.new(name='Thickness toward exposed edge')
    shell.vertex_group, shell.thickness_vertex_group = thickness.name, .16
    edge = flap.data.attributes.new('Exposed reflected margin', 'FLOAT', 'POINT')
    for i in range(across+1):
        free = 1-i/across
        for j in range(along+1):
            index = i*(along+1)+j
            s = j/along
            middle = math.sin(math.pi*s)**.78
            wave = math.sin(math.tau*s)
            shift = Vector((-.0020*free**2, .00036*wave*free**2,
                            .00078*free**1.7-.00038*wave*free**3))
            reflected.data[index].co += middle*shift
            taper = .67+.17*math.sin(math.tau*s+.6)+.09*math.sin(5*math.pi*s)
            thickness.add([index], 1-middle*free**2.1*taper, 'REPLACE')
            edge.data[index].value = middle*free**2.6
    return edge.name


def cut_edge(material, field_name, roughness):
    tree = material.node_tree
    node, link = tree.nodes.new, tree.links.new
    shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    mask = node('ShaderNodeAttribute')
    mask.attribute_name = field_name
    for name, value in [('Roughness', roughness), ('Coat Weight', .19), ('Coat Roughness', .32)]:
        socket = shader.inputs[name]
        blend = node('ShaderNodeMixRGB')
        link(mask.outputs['Fac'], blend.inputs[0])
        if socket.is_linked:
            link(socket.links[0].from_socket, blend.inputs[1])
        else:
            blend.inputs[1].default_value = (socket.default_value,)*3 + (1,)
        blend.inputs[2].default_value = (value, value, value, 1)
        link(blend.outputs[0], socket)


sys.path.insert(0, str(Path(__file__).resolve().parent))
from wound_film import fit_film


def finish_fold():
    flap = bpy.data.objects['Attached buccal flap • deforming wound lip']
    field = relax_flap(flap)
    # Refit the blood to the relaxed fold. The blood cache follows the old, thicker
    # lip and would otherwise stand clear of the new tissue at its free edge.
    for film in bpy.context.scene.objects:
        coating = film.modifiers.get('Adhere blood film to wound')
        if coating is None:
            if film.name.startswith('FLIP margin •') and int(film.name.split()[-1]) < 6:
                fit_film(film, flap, .045)
            continue
        nodes = coating.node_group.nodes
        if any(n.bl_idname == 'GeometryNodeObjectInfo' and n.inputs['Object'].default_value == flap for n in nodes):
            blend = next(n for n in nodes if n.bl_idname == 'ShaderNodeMix' and n.data_type == 'VECTOR')
            blend.inputs[0].default_value = .045
    for index, (material, roughness) in enumerate(zip(list(flap.data.materials), (.42, .48), strict=True)):
        isolated = material.copy()
        flap.data.materials[index] = isolated
        cut_edge(isolated, field, roughness)


if __name__=='__main__':
    spec = json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
    finish_fold()
    runpy.run_path(str(Path(__file__).with_name(spec['fold_base'])), run_name='__main__')
