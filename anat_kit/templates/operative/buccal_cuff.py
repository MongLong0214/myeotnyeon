"""Turn the native vascular flap over the fixed outer cortical crest."""
import hashlib
import json
import math
from pathlib import Path

import bpy
import numpy as np


def seat_edge(wall,settling):
    flap = bpy.data.objects['Attached buccal flap • deforming wound lip']
    fit = json.loads((Path(__file__).with_name('evidence')/'folded_mucosa_fit.json').read_text())
    basis = np.asarray([p.co[:] for p in settling.relative_key.data],dtype='<f4')
    if hashlib.sha256(basis.tobytes()).hexdigest()!=fit['source_rest_sha256']:
        raise ValueError('Unregistered flap topology at the buccal crest')
    y,dx,dz,weight=np.asarray(fit['free_edge']).T
    t=np.minimum(1.,np.arange(33)[:,None]/14.)
    blend=1-t*t*(3-2*t)
    # The first several existing rows turn from the contact at the crest over
    # the cheek-side fold. Its fullness and oblique creases vary along the jaw.
    fullness=.48+.38*np.cos(.56*(y+36))+.17*np.sin(1.11*(y+30))
    shoulder=np.sin(np.pi*t)**2*np.exp(-((t-.23)/.29)**2)
    creases=np.zeros((len(t),len(y)))
    for at,depth,width,slope in ((-41.7,.44,.61,2.1),(-36.3,.37,.74,-1.5),
                                 (-30.6,.53,.83,2.2),(-27.8,.29,.54,-1.6)):
        creases+=depth*np.exp(-((y-at-slope*t)/width)**2)
    offset=np.zeros((len(t),len(y),3))
    offset[:,:,0]=blend*dx
    offset[:,:,1]=.22*weight*np.sin(np.pi*t)**2*np.cos(.51*y+t)
    offset[:,:,2]=blend*dz+weight*(shoulder*fullness-creases*np.sin(np.pi*t)**1.5)
    local=offset.reshape(-1,3)*.001@np.linalg.inv(np.asarray(flap.matrix_world)[:3,:3]).T
    seated=np.asarray([p.co[:] for p in settling.data])+local
    settling.data.foreach_set('co',np.ascontiguousarray(seated,'f4').ravel())
    flap['Cortical bed beneath the folded mucosa']=wall.name


def check_edge(spec):
    from contact import MeshCache,measure,use_render_modifiers
    path=Path(spec['out'])/'geometry.json'
    report=json.loads(path.read_text())
    archive=json.loads(Path(spec['audit']).read_text())
    edge=bpy.data.objects['Attached buccal flap • deforming wound lip']
    use_render_modifiers([edge])
    bpy.context.view_layer.update()
    vertices=len(edge.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices)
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
        underlay=edge['Cortical bed beneath the folded mucosa'],rest_vertices=len(edge.data.vertices),rendered_vertices=vertices,contacts=contacts)
    path.write_text(json.dumps(report,ensure_ascii=False))
