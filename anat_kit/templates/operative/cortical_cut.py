"""Shape the cortical bevel and project a labelled donor section onto each exposed face."""
import hashlib
import json
from pathlib import Path
import runpy
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent


def mandibular_patch(shape, upright=False):
    source = json.loads((HERE/'library.json').read_text())['clinical_cbct']
    volume = HERE/source['file']
    if hashlib.sha256(volume.read_bytes()).hexdigest() != source['sha256']:
        raise ValueError('The mandibular material source changed')
    fit = json.loads((HERE/'evidence/mandibular_section_fit.json').read_text())
    y,x = np.mgrid[-46.8:-31.3:complex(0,shape[0]),31.2:38.9:complex(0,shape[1])]
    # Both physical planes lie entirely inside the posterior mandible label.
    # Centre their two sampling axes independently in the registered scene.
    short = x-35.05
    long = y+39.05
    if upright:
        field = np.stack((np.full_like(x,38.), -35.+long,1524.+short),axis=-1)
    else:
        field = np.stack((38.+short,-43.+long,np.full_like(x,1521.)),axis=-1)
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
    # Separate local bone struts from the low-frequency attenuation gradient.
    radius=3
    padded=np.pad(signal,radius,mode='reflect')
    kernel=np.array([1,6,15,20,15,6,1],dtype=float)/64
    mean=sum(kernel[i]*kernel[j]*padded[i:i+shape[0],j:j+shape[1]] for i,j in np.ndindex(7,7))
    def window(values):
        lo,hi=np.percentile(values,(6,94))
        return np.clip((values-lo)/(hi-lo),0,1)
    return .51*window(signal)+.49*window(signal-mean)


def install(cap,materials):
    keys=cap.data.shape_keys
    rest=np.array([p.co[:] for p in keys.reference_key.data])
    if rest.shape!=(30*46*2,3):
        raise ValueError('Unknown source topology on the cortical shelf')
    # Thin the distal outer shelf into the supporting alveolus. Its lower
    # surface stays attached. Preserve the taller unworked mesial shoulder.
    size=30*46
    upper,bottom=rest[:size],rest[size:,2]
    x,y=upper[:,0]*1000,upper[:,1]*1000
    thickness=upper[:,2]-bottom
    # Sweep the end of the intact crest in an arc. On the cheek side the
    # taper begins farther back, so the roof turns into the supported wall.
    distal_start=-40.3+.62*np.cos((x-34.3)*.72)
    u=np.clip((y-distal_start)/(-36.38-distal_start),0,1)
    lip=.00062+.00013*np.sin(x*1.35)
    end_fall=u*u*(3-2*u)
    shoulder=np.clip(((x-34.6)/3.6)**2,0,1)*.29
    # Leave the existing narrow, oblique bur bearing on the working aspect.
    shoulder*=1-np.exp(-((x-36.35)/.65)**2-((y+41.5)/1.7)**2)
    amount=end_fall+(1-end_fall)*shoulder
    drop=np.maximum(0,thickness-lip)*amount
    for key in keys.key_blocks:
        coords=np.empty(len(rest)*3,'f4')
        key.data.foreach_get('co',coords)
        top=coords.reshape(-1,3)[:size,2]
        top[:]=np.minimum(top,np.maximum(bottom+.00010,top-drop))
        key.data.foreach_set('co',coords)
    height = upper[:,2].reshape(46,30)
    rgba = np.ones((46,30,4),'f4')
    rgba[:,:,0] = mandibular_patch(height.shape)
    rgba[:,:,2] = mandibular_patch(height.shape,upright=True)
    rgba[:,:,1] = (height-.020)/.025
    image = bpy.data.images.new('DentVoxel 0008 horizontal and upright mandibular donor sections',30,46,float_buffer=True,is_data=True)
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
        # The lateral and terminal faces cross the cancellous structure nearly
        # vertically. Sample the true upright donor section at physical scale.
        normal=node('ShaderNodeSeparateXYZ')
        link(node('ShaderNodeNewGeometry').outputs['True Normal'],normal.inputs[0])
        ny=calc('ABSOLUTE',normal.outputs['Y'],0)
        nx=calc('ABSOLUTE',normal.outputs['X'],0)
        terminal=calc('DIVIDE',ny,calc('ADD',.00001,calc('ADD',nx,ny)))
        def blend_scalar(a,b,factor):
            return calc('ADD',a,calc('MULTIPLY',calc('SUBTRACT',b,a),factor))
        along_y=calc('DIVIDE',calc('ADD',xyz.outputs['Y'],.0468),.0155)
        along_x=calc('DIVIDE',calc('SUBTRACT',xyz.outputs['X'],.0271),.0155)
        upright_uv=node('ShaderNodeCombineXYZ')
        link(calc('DIVIDE',calc('SUBTRACT',xyz.outputs['Z'],.0247),.0077),upright_uv.inputs[0])
        link(blend_scalar(along_y,along_x,terminal),upright_uv.inputs[1])
        upright=node('ShaderNodeTexImage')
        upright.image,upright.extension=image,'MIRROR'
        link(upright_uv.outputs[0],upright.inputs[0])
        cross=node('ShaderNodeSeparateColor')
        link(upright.outputs[0],cross.inputs[0])
        flat=node('ShaderNodeMapRange')
        flat.interpolation_type='SMOOTHERSTEP'
        flat.inputs['From Min'].default_value,flat.inputs['From Max'].default_value=.23,.78
        link(calc('ABSOLUTE',normal.outputs['Z'],0),flat.inputs[0])
        density=blend_scalar(cross.outputs['Blue'],channels.outputs['Red'],flat.outputs[0])
        rest=calc('ADD',.020,calc('MULTIPLY',channels.outputs['Green'],.025))
        depth=calc('SUBTRACT',rest,xyz.outputs['Z'])
        expose=node('ShaderNodeMapRange')
        expose.interpolation_type='SMOOTHERSTEP'
        expose.inputs['From Min'].default_value=.00016
        expose.inputs['From Max'].default_value=.00086
        link(depth,expose.inputs[0])
        tone=node('ShaderNodeValToRGB')
        elements=tone.color_ramp.elements
        elements[0].color=(.27,.14,.080,1)
        elements[1].color=(.80,.65,.46,1)
        elements.new(.43).color=(.55,.36,.22,1)
        link(density,tone.inputs[0])
        shell=node('ShaderNodeMixRGB')
        shell.inputs[0].default_value=.78
        shell.inputs[1].default_value=(.71,.55,.37,1)
        link(mineral.inputs['Base Color'].links[0].from_socket,shell.inputs[2])
        compact=node('ShaderNodeMixRGB')
        compact.inputs[0].default_value=.50
        link(shell.outputs[0],compact.inputs[1])
        link(tone.outputs[0],compact.inputs[2])
        blend=node('ShaderNodeMixRGB')
        link(compact.outputs[0],blend.inputs[1])
        link(expose.outputs[0],blend.inputs[0])
        damp=node('ShaderNodeMixRGB')
        damp.inputs[0].default_value=.13
        link(tone.outputs[0],damp.inputs[1])
        link(shell.outputs[0],damp.inputs[2])
        link(damp.outputs[0],blend.inputs[2])
        link(blend.outputs[0],mineral.inputs['Base Color'])
        bump=node('ShaderNodeBump')
        bump.inputs['Distance'].default_value=.00028
        link(mineral.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
        link(calc('ADD',.21,calc('MULTIPLY',expose.outputs[0],.50)),bump.inputs['Strength'])
        link(density,bump.inputs['Height'])
        link(bump.outputs[0],mineral.inputs['Normal'])
    cap['cortical_donor_samples']=int(rgba.shape[0]*rgba.shape[1])
    config=json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
    if config['shot'] in ('drill','suction'):
        from milled_margin import dress
        dress(cap)


if __name__=='__main__':
    spec=json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
    sys.path.insert(0,str(HERE))
    from osseous_stroke import place,verify
    stroke = spec['shot'] in ('drill','suction')
    if stroke:
        place(spec)
    runpy.run_path(str(HERE/spec['cut_face_base']),run_name='__main__')
    cap=bpy.data.objects['Buccal cortical bone to be removed']
    samples=cap.get('cortical_donor_samples')
    if samples!=1380:
        raise ValueError('The cortical material was not installed')
    if spec['mode']=='audit':
        path=Path(spec['out'])/'geometry.json'
        result=json.loads(path.read_text())
        if stroke:
            verify(spec,result)
        scan=json.loads((HERE/'library.json').read_text())['clinical_cbct']
        result['milled_cortex']=dict(source_sha256=scan['sha256'],donor='DentVoxel 0008 posterior mandible',
            size_mm=[7.7,15.5],sample_shape=[46,30],mandible_label=2,labelled_samples=samples,
            registered_planar_centres_mm={'XY':[38,-43,1521],'ZY':[38,-35,1524]},
            labelled_samples_per_plane=samples,total_labelled_samples=2*samples,
            render='The surface normal selects physical sections of mandibular attenuation for mineral colour and relief.')
        path.write_text(json.dumps(result,ensure_ascii=False))
