"""Fit a simulated blood film to the underlying, animated tissue."""
import bpy


def fit_film(film, target, thickness=.11):
    group = bpy.data.node_groups.new(film.name + ' on mucosa', 'GeometryNodeTree')
    for side in ('INPUT', 'OUTPUT'):
        group.interface.new_socket(name='Geometry', in_out=side, socket_type='NodeSocketGeometry')
    node = group.nodes.new
    link = group.links.new
    surface = node('GeometryNodeObjectInfo')
    surface.transform_space = 'RELATIVE'
    surface.inputs['Object'].default_value = target
    closest = node('GeometryNodeProximity')
    link(surface.outputs['Geometry'], closest.inputs['Geometry'])
    # Preserve a fraction of the simulated thickness normal to the animated lip.
    mix = node('ShaderNodeMix')
    mix.data_type = 'VECTOR'
    mix.inputs[0].default_value = thickness
    link(closest.outputs['Position'], mix.inputs[4])
    link(node('GeometryNodeInputPosition').outputs[0], mix.inputs[5])
    move = node('GeometryNodeSetPosition')
    link(node('NodeGroupInput').outputs[0], move.inputs['Geometry'])
    link(mix.outputs[1], move.inputs['Position'])
    link(move.outputs[0], node('NodeGroupOutput').inputs[0])
    film.modifiers.new('Adhere blood film to wound', 'NODES').node_group = group
