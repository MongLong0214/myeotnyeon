"""Carry the lingual incision into the continuous retromolar surface."""
import json
from pathlib import Path

import bpy
import numpy as np


def fit_fold(wall):
    # The source overlays a reflected sheet on the same tissue in these open
    # views. Transfer its measured free-edge course onto the continuous bed.
    path = Path(__file__).with_name('evidence')/'released_lingual_edge.json'
    fit = json.loads(path.read_text())
    bank = bpy.data.objects[fit['mesh']]
    edge = np.asarray(fit['xy_mm'])
    xyz = 1000*np.asarray([wall.matrix_world@p.co for p in wall.data.vertices])
    x,y = xyz[:,0],xyz[:,1]
    free = np.interp(y,edge[:,1],edge[:,0])-.35+.19*np.sin((y+37)*.85)

    def ease(t):
        t=np.clip(t,0,1)
        return t*t*(3-2*t)

    def store(name, values):
        attr=wall.data.attributes.new(name,'FLOAT','POINT')
        attr.data.foreach_set('value',np.ascontiguousarray(values,dtype='f4'))

    signed = 'Signed transverse distance from the lingual incision in mm'
    length = 'Attached length of the reflection'
    store(signed,x-free)
    store(length,ease((y+42.2)/3.9)*ease((-24.5-y)/4.8))
    group = bpy.data.node_groups.new('Contiguous retromolar reflection','GeometryNodeTree')
    for io in ('INPUT','OUTPUT'):
        group.interface.new_socket(name='Geometry',in_out=io,socket_type='NodeSocketGeometry')
    node,link = group.nodes.new,group.links.new

    def field(name):
        value=node('GeometryNodeInputNamedAttribute')
        value.data_type='FLOAT'
        value.inputs['Name'].default_value=name
        return value.outputs['Attribute']

    def math_node(op,a,b):
        result=node('ShaderNodeMath')
        result.operation=op
        for item,socket in zip((a,b),result.inputs):
            if isinstance(item,(float,int)):
                socket.default_value=item
            else:
                link(item,socket)
        return result.outputs[0]

    distance,span = field(signed),field(length)

    def profile(centre,width):
        scaled=math_node('DIVIDE',math_node('SUBTRACT',distance,centre),width)
        squared=math_node('MULTIPLY',scaled,scaled)
        return math_node('POWER',np.e,math_node('MULTIPLY',squared,-1))

    # Build the medial fold on the subdivided tissue. The basal surface,
    # ridge, shallow cleft and the attachment share the same vertices.
    ridge=profile(-.21,.86)
    groove=profile(.67,.34)
    height=math_node('SUBTRACT',math_node('MULTIPLY',ridge,.00135),math_node('MULTIPLY',groove,.00020))
    offset=node('ShaderNodeCombineXYZ')
    link(math_node('MULTIPLY',height,span),offset.inputs['Z'])
    move=node('GeometryNodeSetPosition')
    link(node('NodeGroupInput').outputs[0],move.inputs['Geometry'])
    link(offset.outputs[0],move.inputs['Offset'])
    geometry=move.outputs[0]
    lining='Reflected mucosa of the lingual bank'
    cut='Vascular edge of the lingual incision'
    for name,band in ((lining,profile(-.12,1.13)),(cut,profile(.43,.42))):
        attr=node('GeometryNodeStoreNamedAttribute')
        attr.data_type,attr.domain='FLOAT','POINT'
        attr.inputs['Name'].default_value=name
        link(math_node('MULTIPLY',span,band),attr.inputs['Value'])
        link(geometry,attr.inputs['Geometry'])
        geometry=attr.outputs[0]
    link(geometry,node('NodeGroupOutput').inputs[0])
    wall.modifiers.new('Lingual fold continuous with the socket rim','NODES').node_group=group
    # A second visible sheet would duplicate the same tissue above the fold.
    bank.visible_camera=bank.visible_shadow=False
    tree=wall.data.materials[0].node_tree
    shader=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    base=shader.inputs['Base Color'].links[0].from_socket
    for field_name,colour in ((lining,(.99,.62,.66,1)),(cut,(.85,.35,.27,1))):
        cover=tree.nodes.new('ShaderNodeAttribute')
        cover.attribute_name=field_name
        tint=tree.nodes.new('ShaderNodeMixRGB')
        tint.blend_type='MULTIPLY'
        tree.links.new(cover.outputs['Fac'],tint.inputs[0])
        tree.links.new(base,tint.inputs[1])
        tint.inputs[2].default_value=colour
        base=tint.outputs[0]
    tree.links.new(base,shader.inputs['Base Color'])

def coat_released_margin(wall, films):
    from marginal_blood import coat
    from wound_film import fit_film

    # The parent scene keeps untouched copies of each moving fluid cache.
    # Project them onto the upstream mesh inside the wall modifier itself.
    # This leaves a single ray-visible tissue shell and a one-way dependency.
    sources=[film for film,target in films if target==wall]
    meniscus=bpy.data.objects.get('Moving blood meniscus on Lingual gingiva • wound margin')
    if meniscus:
        sources.append(meniscus)
    originals=[bpy.data.objects['Original marginal fluid for '+film.name] for film in sources]
    for film in sources:
        fit_film(film,wall,thickness=.012)
        for ray in ('camera','shadow','glossy','transmission','diffuse','volume_scatter'):
            setattr(film,'visible_'+ray,False)
    name='Native marginal bleeding on the continuous lingual fold'
    coat(wall,originals,name,.00028)
    group=wall.modifiers[name].node_group
    union=next(n for n in group.nodes if n.bl_idname=='GeometryNodeJoinGeometry')
    coverage=next(n for n in group.nodes if n.bl_idname=='GeometryNodeProximity')
    upstream=next(n for n in group.nodes if n.bl_idname=='NodeGroupInput')
    nearest=group.nodes.new('GeometryNodeProximity')
    group.links.new(upstream.outputs['Geometry'],nearest.inputs['Geometry'])
    profile=group.nodes.new('ShaderNodeMix')
    profile.data_type='VECTOR'
    profile.inputs[0].default_value=.012
    group.links.new(nearest.outputs['Position'],profile.inputs[4])
    group.links.new(group.nodes.new('GeometryNodeInputPosition').outputs[0],profile.inputs[5])
    projected=group.nodes.new('GeometryNodeSetPosition')
    group.links.new(union.outputs[0],projected.inputs['Geometry'])
    group.links.new(profile.outputs[1],projected.inputs['Position'])
    group.links.new(projected.outputs[0],coverage.inputs['Geometry'])
