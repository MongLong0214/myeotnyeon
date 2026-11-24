"""Seat the thin reflected mucoperiosteal edge on the cheek side of the native socket."""
import json
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


def seat_edge(wall,settling):
    scene=bpy.context.scene
    surface=wall.evaluated_get(bpy.context.evaluated_depsgraph_get())
    inverse=surface.matrix_world.inverted()
    down=inverse.to_3x3()@Vector((0,0,-1))
    def seated(angle,radius):
        # The radial grid is registered to the 128-column source alveolus.
        x=(30.05+5.72*radius*math.cos(angle))*.001
        y=(-35.65+9.42*radius*math.sin(angle))*.001
        found,point,_,_=surface.ray_cast(inverse@Vector((x,y,1.56)),down)
        if not found:
            raise ValueError(('No native buccal wall beneath the soft edge',angle,radius))
        return point[:]
    angles=np.linspace(-1.22,1.62,116)
    fractions=(0,.022,.055,.095,.15,.23,.34,.48,.66,.83,1.)
    rest,settled,thickness,margin,coverage,faces=[],[],[],[],[],[]
    columns=len(fractions)
    for i,a in enumerate(angles):
        blend=min(1.,(a-angles[0])/.30,(angles[-1]-a)/.34)
        blend=blend*blend*(3-2*blend)
        inner=1.117+.033*math.sin(4.3*a+.4)+.038*math.cos(6.2*a-.93)+.019*math.sin(13.4*a)
        for j,u in enumerate(fractions):
            outer=1.77+.04*math.sin(2.6*a)
            edge=inner+.34*(1-blend)
            open_edge=edge+.26*blend
            rest.append(seated(a,open_edge+(outer-open_edge)*u))
            settled.append(seated(a,edge+(outer-edge)*u))
            mm=(outer-edge)*u*math.hypot(5.72*math.cos(a),9.42*math.sin(a))
            roll=(1-math.exp(-mm/.059))*math.exp(-mm/.40)
            raised=.000085+.000135*(.5+.5*math.sin(7.2*a+.8))
            thickness.append(.000014+blend*(raised*roll+.000045*math.sin(math.pi*u)))
            margin.append(roll)
            translucency=.54+.46*(.5+.5*math.sin(4.7*a-2.8*u+.6*math.cos(8.2*a)))
            coverage.append(blend*min(1.,(1-u)*4.5)*(translucency+(1-translucency)*u))
            if i and j:
                n=i*columns+j
                faces.append((n-columns-1,n-columns,n,n-1))
    mesh=bpy.data.meshes.new('Attached soft edge over the outer alveolar crest')
    mesh.from_pydata(rest,[],faces)
    mesh.update()
    edge=bpy.data.objects.new(mesh.name,mesh)
    scene.collection.objects.link(edge)
    edge.parent=wall
    edge.shape_key_add(name='Reflected cheek-side position')
    key=edge.shape_key_add(name='Resting on the outer alveolar wall',from_mix=False)
    key.data.foreach_set('co',np.asarray(settled,dtype='f4').ravel())
    driver=key.driver_add('value').driver
    driver.type='AVERAGE'
    target=driver.variables.new().targets[0]
    target.id_type,target.id='KEY',settling.id_data
    target.data_path=settling.path_from_id('value')
    project=edge.modifiers.new('Conform the tissue to the fixed periosteal surface','SHRINKWRAP')
    project.target=wall
    project.wrap_method='NEAREST_SURFACEPOINT'
    for name,values in (('Soft edge thickness',thickness),('Rolled inner edge',margin),('Continuous attached tissue',coverage)):
        field=mesh.attributes.new(name,'FLOAT','POINT')
        field.data.foreach_set('value',np.asarray(values,dtype='f4'))
    geometry=bpy.data.node_groups.new('Thickness of the moist cheek-side reflection','GeometryNodeTree')
    for side in ('INPUT','OUTPUT'):
        geometry.interface.new_socket(name='Geometry',in_out=side,socket_type='NodeSocketGeometry')
    node,link=geometry.nodes.new,geometry.links.new
    height=node('GeometryNodeInputNamedAttribute')
    height.data_type='FLOAT'
    height.inputs['Name'].default_value='Soft edge thickness'
    offset=node('ShaderNodeVectorMath')
    offset.operation='SCALE'
    link(node('GeometryNodeInputNormal').outputs[0],offset.inputs[0])
    link(height.outputs['Attribute'],offset.inputs['Scale'])
    move=node('GeometryNodeSetPosition')
    link(node('NodeGroupInput').outputs[0],move.inputs[0])
    link(offset.outputs[0],move.inputs['Offset'])
    link(move.outputs[0],node('NodeGroupOutput').inputs[0])
    edge.modifiers.new('Rounded periosteal reflection','NODES').node_group=geometry
    backing=edge.modifiers.new('Thin closed periosteal edge','SOLIDIFY')
    backing.thickness=.000032
    backing.offset=-1.
    for face in mesh.polygons:
        face.use_smooth=True
    flap=bpy.data.objects['Attached buccal flap • deforming wound lip']
    material=flap.data.materials[0].copy()
    material.name='Vascular cheek-side mucosa continuous with the reflected flap'
    uv=mesh.uv_layers.new(name='Vessels in resting epithelium')
    to_flap=flap.matrix_world.inverted()@wall.matrix_world
    for loop in mesh.loops:
        point=to_flap@Vector(settled[loop.vertex_index])*1000
        uv.data[loop.index].uv=((point.x-12)/46,(point.y+59)/45)
    tree=material.node_tree
    node,link=tree.nodes.new,tree.links.new
    skin=tree.nodes['Principled BSDF']
    pigment=skin.inputs['Base Color'].links[0].from_socket
    moist=node('ShaderNodeMixRGB')
    moist.inputs[0].default_value=.22
    link(pigment,moist.inputs[1])
    moist.inputs[2].default_value=(.13,.019,.025,1)
    rim=node('ShaderNodeAttribute')
    rim.attribute_name='Rolled inner edge'
    cuff=node('ShaderNodeMixRGB')
    link(rim.outputs['Fac'],cuff.inputs[0])
    link(moist.outputs[0],cuff.inputs[1])
    cuff.inputs[2].default_value=(.40,.135,.12,1)
    link(cuff.outputs[0],skin.inputs['Base Color'])
    skin.inputs['Coat Weight'].default_value=.17
    fade=node('ShaderNodeAttribute')
    fade.attribute_name='Continuous attached tissue'
    joint=node('ShaderNodeMixShader')
    link(fade.outputs[0],joint.inputs[0])
    link(node('ShaderNodeBsdfTransparent').outputs[0],joint.inputs[1])
    link(skin.outputs[0],joint.inputs[2])
    link(joint.outputs[0],tree.nodes['Material Output'].inputs['Surface'])
    mesh.materials.append(material)
    return edge


def check_edge(spec):
    from contact import MeshCache,measure
    path=Path(spec['out'])/'geometry.json'
    report=json.loads(path.read_text())
    archive=json.loads(Path(spec['audit']).read_text())
    edge=bpy.data.objects['Attached soft edge over the outer alveolar crest']
    scene,cache=bpy.context.scene,MeshCache()
    contacts=[]
    for row in report['frames']:
        pose=archive['frames'][row['original']-1]
        clock=pose['source_frame']
        scene.frame_set(math.floor(clock),subframe=clock%1)
        graph=bpy.context.evaluated_depsgraph_get()
        cuff=cache.get(edge,graph,clock)
        names={archive['tools'][i] for i in pose['tools']}
        names.update(('Superior root segment','Inferior root segment','Irrigation cannula bore'))
        for name in sorted(names):
            item=bpy.data.objects.get(name)
            if not item or item.hide_render or not item.visible_camera:
                continue
            metal=cache.get(item,graph,clock)
            depth,crossings=measure(metal,cuff)
            if depth or crossings:
                contacts.append([row['f'],name,round(depth,6),crossings])
            if depth:
                row['depths'].append([name,edge.name,round(depth,6)])
    report['attached_buccal_edge']=dict(poses=len(report['frames']),body=edge.name,
        underlay=edge.parent.name,rest_vertices=len(edge.data.vertices),contacts=contacts)
    path.write_text(json.dumps(report,ensure_ascii=False))
