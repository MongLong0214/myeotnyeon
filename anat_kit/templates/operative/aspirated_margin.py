"""Draw saline from the reflected flap to the open Frazier inlet."""
import json
import math
import runpy
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion, Vector


def dress_reflection(flap):
    """Roll the free periosteal turn onto its native attached cheek."""
    key=flap.data.shape_keys.key_blocks['Buccal reflection, attached at base']
    if len(key.data)!=33*89:
        raise ValueError('Unexpected native buccal reflection grid')
    before=[v.co.copy() for v in key.data]
    shell=flap.modifiers['Full mucoperiosteal thickness']
    thickness=flap.vertex_groups.new(name='Thickness along the reflected periosteum')
    thickness.add(list(range(len(before))),1.,'REPLACE')
    shell.vertex_group=thickness.name
    shell.thickness_vertex_group=.73
    travel=[]
    for j in range(1,88):
        distal=math.exp(-((j-72)/12.)**2)
        corrugation=.19*math.sin((j-23)/5.5)*math.exp(-((j-45)/22.)**2)
        transition=max(0.,min(1.,(j-49)/13))
        transition=transition**2*(3-2*transition)
        pivot=before[22*89+j]
        tangent=(before[22*89+j+1]-before[22*89+j-1]).normalized()
        for i in range(22):
            index=i*89+j
            free=1-i/22
            turn=Quaternion(tangent,(-.65*distal+corrugation)*free**.8)
            point=pivot+turn@(before[index]-pivot)
            # As the ridge reaches the attachment its convex turn subsides.
            # Match the surface to its own cheekward shoulder on the same row.
            shoulder=before[2*89+j].lerp(pivot,max(0.,(i-2)/20))
            blend=distal*.80*math.sin(math.pi*i/22)**1.5
            point=point.lerp(shoulder,blend)
            # The free edge continues onto the cheek here. Preserve its
            # attachment while allowing the central convex turn to relax.
            middle=math.exp(-((i-12)/6.1)**2)
            support=1-transition*(1-.37*(.38+.62*middle))
            point=before[index].lerp(point,support)
            key.data[index].co=point
            travel.append((point-before[index]).length*1000)
            thin=.27*distal+.24*(.5+.5*math.sin((j+3)/7))**2
            thickness.add([index],1-thin*math.sin(math.pi*(i+.5)/22)**.8,'REPLACE')
    material=flap.data.materials[1].copy()
    flap.data.materials[1]=material
    shader=material.node_tree.nodes['Principled BSDF']
    node,link=material.node_tree.nodes.new,material.node_tree.links.new
    pigment=shader.inputs['Base Color'].links[0].from_socket
    # In the reflected face the collagen has long irregular fibres between
    # areas of the original vascular tissue. Keep the external gingiva intact.
    stretch=node('ShaderNodeVectorMath')
    stretch.operation='MULTIPLY'
    stretch.inputs[1].default_value=(1800.,610.,2450.)
    link(node('ShaderNodeTexCoord').outputs['Object'],stretch.inputs[0])
    fibres=node('ShaderNodeTexNoise')
    fibres.inputs['Scale'].default_value=1.9
    fibres.inputs['Detail'].default_value=2.7
    fibres.inputs['Distortion'].default_value=.31
    link(stretch.outputs[0],fibres.inputs['Vector'])
    exposure=node('ShaderNodeMapRange')
    exposure.interpolation_type='SMOOTHERSTEP'
    exposure.inputs['From Min'].default_value,exposure.inputs['From Max'].default_value=.28,.74
    exposure.inputs['To Min'].default_value,exposure.inputs['To Max'].default_value=.06,.35
    link(fibres.outputs['Fac'],exposure.inputs[0])
    collagen=node('ShaderNodeMixRGB')
    link(exposure.outputs[0],collagen.inputs[0])
    link(pigment,collagen.inputs[1])
    collagen.inputs[2].default_value=(.46,.246,.18,1)
    link(collagen.outputs[0],shader.inputs['Base Color'])
    rough=node('ShaderNodeMapRange')
    rough.inputs['To Min'].default_value,rough.inputs['To Max'].default_value=.36,.65
    link(fibres.outputs['Fac'],rough.inputs[0])
    link(rough.outputs[0],shader.inputs['Roughness'])
    shader.inputs['Coat Weight'].default_value=.125
    shader.inputs['Coat Roughness'].default_value=.37
    return dict(native_shape_key=key.name,edited_vertices=sum(d>.001 for d in travel),
                maximum_travel_mm=round(max(travel),4),inner_face=material.name)


def drill_film(spec):
    objects,scene=bpy.data.objects,bpy.context.scene
    cache=objects['FLIP suction • 1']
    flap=objects['Attached buccal flap • deforming wound lip']
    tip=objects['Assistant suction • fenestrated Frazier tip']
    rows=json.loads(Path(spec['audit']).read_text())['frames'][spec['start']-1:spec['start']-1+spec['count']]
    rings,sides=14,12
    faces=[(i*sides+j,i*sides+(j+1)%sides,(i+1)*sides+(j+1)%sides,(i+1)*sides+j)
           for i in range(rings-1) for j in range(sides)]
    mesh=bpy.data.meshes.new('Saline meniscus entering the open Frazier inlet')
    mesh.from_pydata([(0,0,0)]*(rings*sides),[],faces)
    mesh.update()
    film=bpy.data.objects.new(mesh.name,mesh)
    scene.collection.objects.link(film)
    material=bpy.data.materials.new('Translucent blood and saline at the working cannula')
    material.use_nodes=True
    tree=material.node_tree
    shader=tree.nodes['Principled BSDF']
    for key,value in [('Base Color',(.23,.028,.018,1)),('Transmission Weight',.55),
                      ('IOR',1.34),('Roughness',.13),('Coat Weight',.26)]:
        shader.inputs[key].default_value=value
    mix=tree.nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value=.23
    tree.links.new(shader.outputs[0],mix.inputs[1])
    tree.links.new(tree.nodes.new('ShaderNodeBsdfTransparent').outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],tree.nodes['Material Output'].inputs['Surface'])
    mesh.materials.append(material)
    for face in mesh.polygons:
        face.use_smooth=True
    film.shape_key_add(name='Aspiration rest')
    keys=mesh.shape_keys
    keys.use_relative=False
    for ray in ('camera','shadow','glossy','transmission','diffuse','volume_scatter'):
        setattr(cache,'visible_'+ray,False)
    samples=[]
    active_poses=0
    for i,row in enumerate(rows):
        clock=row['source_frame']
        scene.frame_set(math.floor(clock),subframe=clock%1)
        graph=bpy.context.evaluated_depsgraph_get()
        tissue=flap.evaluated_get(graph)
        inlet=tip.matrix_world.translation
        shaft=tip.matrix_world.to_quaternion()@Vector((0,0,1))
        # Sample the tissue just downstream of the open mouth. The meniscus
        # remains seated on this surface as the assistant tracks the bur.
        probe=inlet+Vector((.00060,.00125,-.00125))
        found,point,normal,_=tissue.closest_point_on_mesh(tissue.matrix_world.inverted()@probe)
        if not found:
            raise ValueError('Missing mucosa below the moving cannula')
        contact=tissue.matrix_world@point
        normal=(tissue.matrix_world.inverted().transposed().to_3x3()@normal).normalized()
        mouth=inlet+shaft*.00036
        axis=(mouth-contact).normalized()
        span=axis.cross(normal)
        if span.length<.1:
            span=axis.cross(Vector((0,1,0)))
        span.normalize()
        across=axis.cross(span).normalized()
        native=cache.evaluated_get(graph)
        fluid=np.asarray([native.matrix_world@v.co for v in native.data.vertices])
        volume=float(np.quantile(np.linalg.norm(fluid-np.median(fluid,axis=0),axis=1),.8))
        occupied=not cache.hide_render and (mouth-contact).length<.0038
        active_poses=active_poses+1 if occupied else 0
        onset=min(1.,active_poses/5)
        filling=min(1.,max(0.,(.0038-(mouth-contact).length)/.0016))
        mix.inputs[0].default_value=1-.77*onset*onset*(3-2*onset)*filling
        mix.inputs[0].keyframe_insert('default_value',frame=clock)
        film.hide_render=not occupied
        film.keyframe_insert('hide_render',frame=clock)
        shape=film.shape_key_add(name=f'Wound to inlet {i}',from_mix=False)
        shape.interpolation='KEY_LINEAR'
        coordinates=[]
        for ring in range(rings):
            u=ring/(rings-1)
            wave=.5+.5*math.sin(.57*i-6.2*u)
            width=min(.00065,max(.00024,volume*.38))*(.28+.66*(1-u)**2+.39*wave**2)
            height=.000032+.000061*wave+.000058*u
            centre=contact.lerp(mouth,u)+normal*(.00007*math.sin(math.pi*u))
            centre+=span*(.00018*math.sin(math.pi*u)*math.sin(.32*i-4.1*u))
            for j in range(sides):
                angle=2*math.pi*j/sides
                coordinates.append(centre+width*math.cos(angle)*span+height*math.sin(angle)*across)
        shape.data.foreach_set('co',np.ascontiguousarray(coordinates,'f4').ravel())
        keys.eval_time=shape.frame
        keys.keyframe_insert('eval_time',frame=clock)
        if occupied:
            samples.append(dict(pose=i,span_mm=round((mouth-contact).length*1000,4),
                                surface_to_mouth_mm=[np.round(np.asarray(p,dtype=float)*1000,4).tolist() for p in (contact,mouth)]))
    if not samples:
        raise ValueError('The visible cannula never approached the wound fluid')
    return dict(tissue=flap.name,inlet=tip.name,source=cache.name,film=film.name,
                rings=rings,sides=sides,samples=samples)


def verify_film(spec,evidence):
    scene,objects=bpy.context.scene,bpy.data.objects
    poses=json.loads(Path(spec['audit']).read_text())['frames'][spec['start']-1:spec['start']-1+spec['count']]
    for sample in evidence['samples']:
        clock=poses[sample['pose']]['source_frame']
        scene.frame_set(math.floor(clock),subframe=clock%1)
        graph=bpy.context.evaluated_depsgraph_get()
        film=objects[evidence['film']].evaluated_get(graph)
        tissue=objects[evidence['tissue']].evaluated_get(graph)
        if film.hide_render:
            raise ValueError(('Missing aspirated meniscus',sample['pose']))
        rings=np.asarray([film.matrix_world@v.co for v in film.data.vertices]).reshape(evidence['rings'],evidence['sides'],3)
        contact,mouth=(Vector(v.mean(axis=0)) for v in (rings[0],rings[-1]))
        hit,point,_,_=tissue.closest_point_on_mesh(tissue.matrix_world.inverted()@contact)
        target=Vector(sample['surface_to_mouth_mm'][1])*.001
        errors=[(tissue.matrix_world@point-contact).length*1000,(target-mouth).length*1000]
        if not hit or max(errors)>.20:
            raise ValueError(('The rendered meniscus has separated from the tissue or inlet',sample['pose'],errors))
        sample['endpoint_errors_mm']=[round(d,4) for d in errors]
        middle=rings[len(rings)//2]
        sample['midstream_radius_mm']=round(float(np.max(np.linalg.norm(middle-middle.mean(axis=0),axis=1)))*1000,4)


if __name__=='__main__':
    spec=json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
    fold=dress_reflection(bpy.data.objects['Attached buccal flap • deforming wound lip'])
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from field_surfaces import coat_margins
    coat_margins()
    evidence=drill_film(spec)
    runpy.run_path(str(Path(__file__).with_name(spec['fluid_base'])),run_name='__main__')
    if spec['mode']=='audit':
        verify_film(spec,evidence)
        path=Path(spec['out'])/'geometry.json'
        report=json.loads(path.read_text())
        report['drill_aspiration']=evidence
        report['drill_reflection']=fold
        path.write_text(json.dumps(report,ensure_ascii=False))
