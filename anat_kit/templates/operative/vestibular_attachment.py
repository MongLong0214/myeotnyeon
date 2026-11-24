"""Follow the reflected buccal edge into the cheek above the released socket."""
import hashlib
import json
from pathlib import Path

import bpy
import numpy as np


def shared_mucosa(body, weights):
    field=body.data.attributes.new('Joined vestibular mucosa','FLOAT','POINT')
    field.data.foreach_set('value',np.ascontiguousarray(weights,'f4').ravel())
    tree=body.data.materials[0].node_tree
    node,link=tree.nodes.new,tree.links.new
    shader=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    tint=node('ShaderNodeMixRGB')
    link(shader.inputs['Base Color'].links[0].from_socket,tint.inputs[1])
    mask=node('ShaderNodeAttribute')
    mask.attribute_name=field.name
    link(mask.outputs['Fac'],tint.inputs[0])
    # World-space coordinates carry the same wet stipple across both surfaces.
    noise=node('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value,noise.inputs['Detail'].default_value=1860.,3.
    link(node('ShaderNodeNewGeometry').outputs['Position'],noise.inputs[0])
    pigment=node('ShaderNodeValToRGB')
    pigment.color_ramp.elements[0].color=(.36,.074,.079,1)
    pigment.color_ramp.elements[1].color=(.77,.31,.29,1)
    link(noise.outputs['Fac'],pigment.inputs[0])
    link(pigment.outputs[0],tint.inputs[2])
    link(tint.outputs[0],shader.inputs['Base Color'])


def fit_buccal_margin(wall):
    fit=json.loads((Path(__file__).with_name('evidence')/'released_buccal_edge.json').read_text())
    flap=bpy.data.objects['Attached buccal flap • deforming wound lip']
    basis=flap.data.shape_keys.reference_key
    rest=np.array([pt.co[:] for pt in basis.data],dtype='<f4')
    if hashlib.sha256(rest.tobytes()).hexdigest()!=fit['source_rest_sha256']:
        raise ValueError('Unknown vestibular attachment on the reflected flap')
    across,along=fit['grid']
    offsets=np.zeros((across,along,3))
    rows=np.arange(across)
    for axis,name in ((0,'dx_um'),(2,'dz_um')):
        traces=np.asarray(fit[name]).T
        offsets[:,:,axis]=np.column_stack([np.interp(rows,fit['rows'],trace) for trace in traces])
    world=offsets.reshape(-1,3)*(fit['displacement_scale_mm']*.001)
    local=world@np.linalg.inv(np.asarray(flap.matrix_world)[:3,:3]).T
    shape=flap.shape_key_add(name='Settled buccal attachment on the outer crest',from_mix=False)
    shape.data.foreach_set('co',np.ascontiguousarray(rest+local,'f4').ravel())
    shape.value=1.
    edge=np.asarray(fit['vestibular_free_edge_xy_mm'])
    def span(y):
        return np.clip((y+48)/4,0,1)*np.clip((-23-y)/3,0,1)
    y=edge[:,1]
    support=.25+.75*(.5+.5*np.cos(.5*(y+36)))**.85
    free=1-rows[:,None]/(across-1)
    shared_mucosa(flap,span(y)*free**3*(.28+.68*support**1.5))
    surface=np.asarray([wall.matrix_world@p.co for p in wall.data.vertices])*1000
    x,y=surface[:,0],surface[:,1]
    ordered=edge[np.argsort(edge[:,1])]
    seam=np.interp(y,ordered[:,1],ordered[:,0])
    shared_mucosa(wall,.57*np.exp(-((x-seam+.85)/2.3)**2)*span(y))
    from buccal_cuff import seat_edge
    seat_edge(wall,shape)
