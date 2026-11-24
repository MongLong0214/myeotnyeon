"""Round the chipped cementum-dentin junction on the last delivered root."""
import json
import runpy
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector, kdtree

HERE=Path(__file__).resolve().parent


def coronal_face(mesh, slot):
    """Reduce the two sawtooth ridges where the coronal cut meets cementum."""
    face_vertices={i for face in mesh.polygons if face.material_index==slot for i in face.vertices}
    points=np.array([v.co[:] for v in mesh.vertices])*1000
    cut=points[sorted(face_vertices)]
    if len(cut)<3 or np.ptp(cut[:,1])>1.1 or np.ptp(cut[:,0])<6:
        raise ValueError('Unknown coronal fracture on the inferior root')
    x,y,z=points.T
    # The cut faces the local -Y axis. Keep a shallow curved dentin surface
    # and its finest natural relief, carrying its edge into the existing skin.
    target=(-4.26+.020*x+.015*(z+2)+.008*x*x+.020*(z+2)**2
            +.035*np.sin(.73*x-.33*z)+.025*np.cos(.74*z+.29*x))
    collar=np.clip((-2.7-y)/1.1,0,1)
    shift=.90*collar**2*(3-2*collar)*(target-y)
    points[:,1]+=shift
    mesh.vertices.foreach_set('co',np.ascontiguousarray(points*.001,'f4').ravel())
    mesh.update()
    return float(np.max(abs(shift)))


def shade_margin(material, exterior, attribute, coronal):
    tree=material.node_tree
    node,link=tree.nodes.new,tree.links.new
    shader=tree.nodes['Principled BSDF']
    distance=node('ShaderNodeAttribute')
    distance.attribute_name=attribute
    blend=node('ShaderNodeMapRange')
    blend.interpolation_type='SMOOTHERSTEP'
    blend.inputs['From Max'].default_value=.44
    # Almost all of the coronal face's native vertices lie on its outline.
    # Interpolating a strong rim tint between them also paints its interior.
    blend.inputs['To Min'].default_value=.16 if coronal else .83 if exterior else .72
    blend.inputs['To Max'].default_value=0.
    link(distance.outputs['Fac'],blend.inputs[0])
    tint=node('ShaderNodeMixRGB')
    link(blend.outputs[0],tint.inputs[0])
    link(shader.inputs['Base Color'].links[0].from_socket,tint.inputs[1])
    tint.inputs[2].default_value=(.56,.395,.24,1)
    link(tint.outputs[0],shader.inputs['Base Color'])
    bevel=node('ShaderNodeBevel')
    bevel.samples=12
    bevel.inputs['Radius'].default_value=.00018
    if shader.inputs['Normal'].is_linked:
        link(shader.inputs['Normal'].links[0].from_socket,bevel.inputs['Normal'])
    link(bevel.outputs[0],shader.inputs['Normal'])
    if coronal:
        coord=node('ShaderNodeTexCoord')
        xyz=node('ShaderNodeSeparateXYZ')
        link(coord.outputs['Object'],xyz.inputs[0])
        uv=node('ShaderNodeCombineXYZ')
        link(xyz.outputs['X'],uv.inputs['X'])
        link(xyz.outputs['Z'],uv.inputs['Y'])
        scale=node('ShaderNodeVectorMath')
        scale.operation='SCALE'
        scale.inputs['Scale'].default_value=238.
        link(uv.outputs[0],scale.inputs[0])
        photo=node('ShaderNodeTexImage')
        photo.image=bpy.data.images['Ahmed dentin · luminance and surface detail']
        photo.extension='MIRROR'
        link(scale.outputs[0],photo.inputs[0])
        channels=node('ShaderNodeSeparateColor')
        link(photo.outputs[0],channels.inputs[0])
        grain=node('ShaderNodeValToRGB')
        grain.color_ramp.elements[0].color=(.59,.48,.37,1)
        grain.color_ramp.elements[1].color=(1.,.96,.87,1)
        link(channels.outputs['Red'],grain.inputs[0])
        stained=node('ShaderNodeMixRGB')
        stained.blend_type='MULTIPLY'
        stained.inputs[0].default_value=.69
        link(tint.outputs[0],stained.inputs[1])
        link(grain.outputs[0],stained.inputs[2])
        link(stained.outputs[0],shader.inputs['Base Color'])
        relief=node('ShaderNodeBump')
        relief.inputs['Strength'].default_value=.22
        relief.inputs['Distance'].default_value=.000063
        link(channels.outputs['Green'],relief.inputs['Height'])
        link(bevel.outputs[0],relief.inputs['Normal'])
        link(relief.outputs[0],shader.inputs['Normal'])


def dress(scene,*unused):
    piece=bpy.data.objects[name]
    mesh=piece.data
    outer={i for i,mat in enumerate(mesh.materials) if mat and mat.name.startswith('Registered external root tissue')}
    cuts={i for i,mat in enumerate(mesh.materials) if mat and mat.get('patient_attenuation')}
    if not outer or not cuts:
        return
    coronal=next(i for i in cuts if mesh.materials[i].name.startswith('Dentin • fresh fracture |'))
    piece['coronal_fracture_travel_mm']=coronal_face(mesh,coronal)
    uses=[set() for _ in mesh.vertices]
    neighbours=[set() for _ in mesh.vertices]
    for face in mesh.polygons:
        for i in face.vertices:
            uses[i].add(face.material_index)
        if face.material_index in cuts:
            face.use_smooth=True
    for edge in mesh.edges:
        a,b=edge.vertices
        neighbours[a].add(b)
        neighbours[b].add(a)
    seam=[i for i,slots in enumerate(uses) if slots&outer and slots&cuts]
    if not seam:
        raise ValueError('No native cementum-dentin junction on the delivered root')
    points=[v.co.copy() for v in mesh.vertices]
    tree=kdtree.KDTree(len(seam))
    for i in seam:
        tree.insert(points[i],i)
    tree.balance()
    distance=mesh.attributes.new('Distance to chipped cementum in millimetres','FLOAT','POINT')
    distance.data.foreach_set('value',np.array([tree.find(p)[2]*1000 for p in points],'f4'))
    for slot in outer|cuts:
        material=mesh.materials[slot].copy()
        shade_margin(material,slot in outer,distance.name,slot==coronal)
        mesh.materials[slot]=material
    # Ease only points of the original fracture perimeter. Keep both the outer
    # envelope and the contact with the elevator within a tenth of a millimetre.
    maximum=0.
    for i in seam:
        adjacent=neighbours[i]
        shift=.45*(sum((points[j] for j in adjacent),Vector())/len(adjacent)-points[i])
        if shift.length>.00009:
            shift=shift.normalized()*.00009
        mesh.vertices[i].co+=shift
        maximum=max(maximum,shift.length*1000)
    mesh.update()
    # The registered split bends several six- and seven-sided cut faces out
    # of plane. Tessellate their final outlines after both cutter booleans.
    # The same triangles now determine the exposed face and tool contacts.
    facets=piece.modifiers.new('Nonplanar fracture facets','TRIANGULATE')
    facets.min_vertices=5
    facets.ngon_method='BEAUTY'
    piece['fracture_margin_vertices']=len(seam)
    piece['fracture_margin_travel_mm']=maximum
    bpy.app.handlers.frame_change_post.remove(dress)


if __name__=='__main__':
    spec=json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
    name='Retrieved inferior root segment' if spec['shot']=='specimen' else 'Inferior root segment'
    bpy.app.handlers.frame_change_post.append(dress)
    runpy.run_path(str(HERE/spec['fracture_base']),run_name='__main__')
    if dress in bpy.app.handlers.frame_change_post:
        raise ValueError('The native cut face was not dressed')
    if spec['mode']=='audit':
        path=Path(spec['out'])/'geometry.json'
        receipt=json.loads(path.read_text())
        piece=bpy.data.objects[name]
        receipt['fracture_margin']=dict(root=name,junction_vertices=piece['fracture_margin_vertices'],
                                        maximum_displacement_mm=piece['fracture_margin_travel_mm'],
                                        coronal_collar_travel_mm=piece['coronal_fracture_travel_mm'])
        path.write_text(json.dumps(receipt,ensure_ascii=False))
