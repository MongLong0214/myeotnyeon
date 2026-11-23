"""Differentiate the compact cortical lip from the exposed cancellous substrate."""
import hashlib
import json
from pathlib import Path
import runpy
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent


def mandibular_patch(shape):
    source = json.loads((HERE/'library.json').read_text())['clinical_cbct']
    volume = HERE/source['file']
    if hashlib.sha256(volume.read_bytes()).hexdigest() != source['sha256']:
        raise ValueError('The mandibular material source changed')
    fit = json.loads((HERE/'evidence/mandibular_section_fit.json').read_text())
    y,x = np.mgrid[-46.8:-31.3:complex(0,shape[0]),31.2:38.9:complex(0,shape[1])]
    # A parallel 7.7 by 15.5 mm donor section in the same posterior body.
    # Its entire sampled field is labelled mandible in the original scan.
    field = np.stack((x,y-3,np.full_like(x,1521.)),axis=-1)
    patient = ((field-fit['translate'])/fit['scale'])@np.array(fit['basis']).T+fit['center']
    with np.load(volume) as data:
        inverse = np.linalg.inv(data['affine'])
        index = patient@inverse[:3,:3].T+inverse[:3,3]
        if not np.all(data['labels'][tuple(np.rint(index).astype(int).T)]==2):
            raise ValueError('The material section crosses an unlabelled or dental voxel')
        base = np.floor(index).astype(int)
        fraction = index-base
        signal = np.zeros(shape)
        density = data['density']
        for corner in np.ndindex(2,2,2):
            weight = np.where(corner,fraction,1-fraction).prod(axis=-1)
            signal += weight*density[tuple((base+corner).transpose(2,0,1))]
    return np.clip((signal-np.percentile(signal,7))/np.diff(np.percentile(signal,[7,94]))[0],0,1)


def install(cap,materials):
    keys=cap.data.shape_keys
    rest=np.array([p.co[:] for p in keys.reference_key.data])
    if rest.shape!=(30*46*2,3):
        raise ValueError('Unknown source topology on the cortical shelf')
    # Thin the distal outer shelf into the supporting alveolus. Its lower
    # surface stays attached and the native bur path at its mesial end stays fixed.
    size=30*46
    upper,bottom=rest[:size],rest[size:,2]
    u=np.clip((upper[:,1]+.0349)/.0022,0,1)
    width=np.clip((upper[:,0]-.0312)/.0077,0,1)
    drop=np.minimum(.00215,np.maximum(0,upper[:,2]-bottom)*.58)*u*u*(3-2*u)*np.sin(np.pi*width)**.75
    for key in keys.key_blocks:
        coords=np.empty(len(rest)*3,'f4')
        key.data.foreach_get('co',coords)
        top=coords.reshape(-1,3)[:size,2]
        top[:]=np.minimum(top,np.maximum(bottom+.00010,top-drop))
        key.data.foreach_set('co',coords)
    height = np.array([p.co.z for p in cap.data.shape_keys.reference_key.data[:30*46]]).reshape(46,30)
    rgba = np.ones((46,30,4),'f4')
    rgba[:,:,0] = mandibular_patch(height.shape)
    rgba[:,:,1] = (height-.020)/.025
    image = bpy.data.images.new('DentVoxel 0008 mandibular donor and original cortical height',30,46,float_buffer=True,is_data=True)
    image.pixels.foreach_set(rgba.ravel())
    image.update()
    for mat in materials:
        node,link = mat.node_tree.nodes.new,mat.node_tree.links.new
        mineral = next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED' and
                       abs(n.inputs['Subsurface Scale'].default_value-.00058)<.000001)
        coord = node('ShaderNodeTexCoord')
        coord.object = cap
        xyz = node('ShaderNodeSeparateXYZ')
        link(coord.outputs['Object'],xyz.inputs[0])
        def calc(op,a,b):
            n=node('ShaderNodeMath')
            n.operation=op
            for i,v in enumerate((a,b)):
                if isinstance(v,(float,int)):
                    n.inputs[i].default_value=v
                else:
                    link(v,n.inputs[i])
            return n.outputs[0]
        uv = node('ShaderNodeCombineXYZ')
        for axis,(lo,extent,count) in enumerate(((.0312,.0077,30),(-.0468,.0155,46))):
            t=calc('MULTIPLY',calc('SUBTRACT',xyz.outputs[axis],lo),(count-1)/(extent*count))
            link(calc('ADD',t,.5/count),uv.inputs[axis])
        scan = node('ShaderNodeTexImage')
        scan.image,scan.extension=image,'EXTEND'
        link(uv.outputs[0],scan.inputs[0])
        channels=node('ShaderNodeSeparateColor')
        link(scan.outputs[0],channels.inputs[0])
        rest=calc('ADD',.020,calc('MULTIPLY',channels.outputs['Green'],.025))
        depth=calc('SUBTRACT',rest,xyz.outputs['Z'])
        expose=node('ShaderNodeMapRange')
        expose.interpolation_type='SMOOTHERSTEP'
        expose.inputs['From Min'].default_value=.00020
        expose.inputs['From Max'].default_value=.00118
        link(depth,expose.inputs[0])
        tone=node('ShaderNodeValToRGB')
        elements=tone.color_ramp.elements
        elements[0].color=(.27,.095,.047,1)
        elements[1].color=(.75,.55,.36,1)
        elements.new(.43).color=(.42,.22,.13,1)
        link(channels.outputs['Red'],tone.inputs[0])
        shell=node('ShaderNodeMixRGB')
        shell.inputs[0].default_value=.78
        shell.inputs[1].default_value=(.71,.55,.37,1)
        link(mineral.inputs['Base Color'].links[0].from_socket,shell.inputs[2])
        compact=node('ShaderNodeMixRGB')
        compact.inputs[0].default_value=.27
        link(shell.outputs[0],compact.inputs[1])
        link(tone.outputs[0],compact.inputs[2])
        blend=node('ShaderNodeMixRGB')
        link(compact.outputs[0],blend.inputs[1])
        link(expose.outputs[0],blend.inputs[0])
        link(tone.outputs[0],blend.inputs[2])
        link(blend.outputs[0],mineral.inputs['Base Color'])
        bump=node('ShaderNodeBump')
        bump.inputs['Distance'].default_value=.00024
        link(mineral.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
        link(calc('MULTIPLY',expose.outputs[0],.61),bump.inputs['Strength'])
        link(channels.outputs['Red'],bump.inputs['Height'])
        link(bump.outputs[0],mineral.inputs['Normal'])
    cap['cortical_donor_samples']=int(rgba.shape[0]*rgba.shape[1])


if __name__=='__main__':
    spec=json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
    runpy.run_path(str(HERE/spec['cut_face_base']),run_name='__main__')
    cap=bpy.data.objects['Buccal cortical bone to be removed']
    samples=cap.get('cortical_donor_samples')
    if samples!=1380:
        raise ValueError('The cortical material was not installed')
    if spec['mode']=='audit':
        path=Path(spec['out'])/'geometry.json'
        result=json.loads(path.read_text())
        scan=json.loads((HERE/'library.json').read_text())['clinical_cbct']
        result['milled_cortex']=dict(source_sha256=scan['sha256'],donor='DentVoxel 0008 posterior mandible',
            size_mm=[7.7,15.5],sample_shape=[46,30],mandible_label=2,
            labelled_samples=samples,render='Attenuation modulates the colour and relief of the exposed bone.')
        path.write_text(json.dumps(result,ensure_ascii=False))
