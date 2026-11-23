"""Sample registered patient attenuation across each moving native fracture face."""
import json
import math
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent


def register(path):
    with np.load(path,allow_pickle=False) as raw:
        density = raw['density'].astype('f4')
        interior = raw['interior_mm']
        inverse = np.linalg.inv(raw['affine'])
    fit = json.loads((HERE/'evidence/mandibular_section_fit.json').read_text())
    basis,scale,centre,translation = [np.array(fit[k]) for k in ('basis','scale','center','translate')]
    scene,objects = bpy.context.scene,bpy.data.objects
    scene.frame_set(471)
    subjects = ('Crown','Root','Superior root segment','Inferior root segment',
                'Retrieved crown','Retrieved superior root segment','Retrieved inferior root segment')
    name = 'Patient molar CBCT voxel'
    for label in subjects:
        obj = objects[label]
        original = objects[label.removeprefix('Retrieved ').capitalize()] if label.startswith('Retrieved ') else obj
        mesh = obj.data
        if mesh.attributes.get(name):
            continue
        points = np.empty(len(mesh.vertices)*3,'f4')
        mesh.vertices.foreach_get('co',points)
        mx = np.asarray(original.matrix_world)
        world = 1000*(points.reshape(-1,3)@mx[:3,:3].T+mx[:3,3])
        patient = ((world-translation)/scale)@basis.T+centre
        indices = patient@inverse[:3,:3].T+inverse[:3,3]
        field = mesh.attributes.new(name,'FLOAT_VECTOR','POINT')
        field.data.foreach_set('vector',np.ascontiguousarray(indices,dtype='f4').ravel())
        mesh.update()
    nx,ny,nz = density.shape
    cols = math.ceil(math.sqrt(nz))
    rows = math.ceil(nz/cols)
    tw,th = nx+2,ny+2
    atlas = np.ones((rows*th,cols*tw,4),'f4')
    samples = np.stack((np.clip((density-1300)/2200,0,1),np.clip(.5+interior/.4,0,1),
                        np.clip((density-200)/1220,0,1)),axis=-1)
    for k in range(nz):
        y,x = (k//cols)*th,(k%cols)*tw
        atlas[y:y+th,x:x+tw,:3] = np.pad(samples[:,:,k,:].transpose(1,0,2),((1,1),(1,1),(0,0)),mode='edge')
    image = bpy.data.images.new('DentVoxel case 0008 third molar',cols*tw,rows*th,float_buffer=True,is_data=True)
    image.pixels.foreach_set(atlas.ravel())
    image.update()
    group = bpy.data.node_groups.new('Case 0008 registered tooth voxel','ShaderNodeTree')
    group.interface.new_socket(name='Signal',in_out='OUTPUT',socket_type='NodeSocketColor')
    node,link = group.nodes.new,group.links.new
    source = node('ShaderNodeAttribute')
    source.attribute_name = name
    separate = node('ShaderNodeSeparateXYZ')
    link(source.outputs['Vector'],separate.inputs[0])
    x,y,z = separate.outputs
    def calc(op,a,b=0):
        n = node('ShaderNodeMath')
        n.operation = op
        for i,v in enumerate((a,b)):
            if isinstance(v,(int,float)):
                n.inputs[i].default_value=v
            else:
                link(v,n.inputs[i])
        return n.outputs[0]
    def plane(k):
        u = calc('ADD',calc('MULTIPLY',calc('MODULO',k,cols),tw),x)
        v = calc('ADD',calc('MULTIPLY',calc('FLOOR',calc('DIVIDE',k,cols)),th),y)
        uv = node('ShaderNodeCombineXYZ')
        link(calc('DIVIDE',calc('ADD',u,1.5),cols*tw),uv.inputs[0])
        link(calc('DIVIDE',calc('ADD',v,1.5),rows*th),uv.inputs[1])
        tex = node('ShaderNodeTexImage')
        tex.image,tex.extension = image,'EXTEND'
        link(uv.outputs[0],tex.inputs[0])
        return tex.outputs[0]
    level = calc('FLOOR',z)
    mix = node('ShaderNodeMixRGB')
    link(calc('FRACT',z),mix.inputs[0])
    link(plane(level),mix.inputs[1])
    link(plane(calc('ADD',level,1)),mix.inputs[2])
    link(mix.outputs[0],node('NodeGroupOutput').inputs[0])
    return group


def apply(group,tree,shader):
    node,link = tree.nodes.new,tree.links.new
    original = shader.inputs['Base Color'].links[0].from_socket
    sample = node('ShaderNodeGroup')
    sample.node_tree = group
    channels = node('ShaderNodeSeparateColor')
    link(sample.outputs[0],channels.inputs[0])
    def ramp(channel,a,b):
        value = node('ShaderNodeValToRGB')
        value.color_ramp.elements[0].color = (*a,1)
        value.color_ramp.elements[1].color = (*b,1)
        link(channels.outputs[channel],value.inputs[0])
        return value.outputs[0]
    tint = node('ShaderNodeMixRGB')
    tint.blend_type = 'MULTIPLY'
    tint.inputs[0].default_value = .86
    link(original,tint.inputs[1])
    link(ramp('Red',(.48,.37,.25),(.96,.88,.72)),tint.inputs[2])
    tissue = node('ShaderNodeMixRGB')
    link(channels.outputs['Green'],tissue.inputs[0])
    link(tint.outputs[0],tissue.inputs[1])
    link(ramp('Blue',(.08,.018,.021),(.31,.111,.081)),tissue.inputs[2])
    link(tissue.outputs[0],shader.inputs['Base Color'])
    relief = node('ShaderNodeBump')
    relief.inputs['Distance'].default_value = .00010
    relief.inputs['Strength'].default_value = .25
    relief.invert = True
    link(channels.outputs['Green'],relief.inputs['Height'])
    if shader.inputs['Normal'].is_linked:
        link(shader.inputs['Normal'].links[0].from_socket,relief.inputs['Normal'])
    for name in ('Normal','Coat Normal'):
        link(relief.outputs[0],shader.inputs[name])


def attach(path):
    group = register(path)
    def finish(scene,*args):
        mats = [m for m in bpy.data.materials if m.node_tree and m.name.startswith(('Longitudinal dentin','Dentin • fresh fracture'))]
        if not any(n.type=='TEX_IMAGE' and n.image and n.image.name.startswith('Ahmed dentin')
                   for m in mats for n in m.node_tree.nodes):
            return
        for material in mats:
            tree = material.node_tree
            shader = next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
            # The native UV mark was a placeholder for the canal. The clinical
            # interior now supplies its position in both moving and tray pieces.
            for tex in [n for n in tree.nodes if n.type=='TEX_IMAGE' and n.image and n.image.name.startswith('Canal exposed in')]:
                for wire in list(tex.outputs['Color'].links):
                    channel = wire.to_node
                    for out in list(channel.outputs[0].links):
                        dest = out.to_socket
                        if out.to_node.type=='MIX_RGB' and dest==out.to_node.inputs[0]:
                            tree.links.remove(out)
                            dest.default_value=0
            if shader.inputs['Base Color'].is_linked:
                apply(group,tree,shader)
                material['patient_attenuation']=True
        bpy.app.handlers.frame_change_pre.remove(finish)
    bpy.app.handlers.frame_change_pre.append(finish)
