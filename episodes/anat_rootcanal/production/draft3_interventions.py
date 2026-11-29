"""Keep withdrawal attached to the file and grow the bonded fill against the cavity walls."""
import os
import math
from pathlib import Path
import bpy
import numpy as np

P=Path(__file__).resolve().parent
S=bpy.context.scene;D=bpy.data

def smooth_tracking():
    # Ease from the chamber landmark to the moving broach tip. Retain the
    # incoming and outgoing velocities of the microscope sled.
    cam=S.camera
    def pose(f):
        S.frame_set(f)
        return np.array([*cam.location,cam.data.dof.focus_distance])
    first,last=296,305
    a,b=pose(first),pose(last)
    da=a-pose(first-1);db=pose(last+1)-b
    n=last-first
    for f in range(first+1,last):
        t=(f-first)/n
        value=(2*t**3-3*t*t+1)*a+(t**3-2*t*t+t)*n*da+(-2*t**3+3*t*t)*b+(t**3-t*t)*n*db
        S.frame_set(f)
        cam.location=value[:3];cam.keyframe_insert('location',frame=f)
        cam.data.dof.focus_distance=value[3];cam.data.dof.keyframe_insert('focus_distance',frame=f)
    S.frame_set(0)

def interventions():
    paths=np.load(P/'.cache/canals.npz')
    def track(i,z):
        return np.stack([np.interp(z,paths['z'],paths[k][i]) for k in ('x','y')]+[z],axis=-1)
    o=S.objects['Chamber • wet tissue']
    basis=o.data.shape_keys.key_blocks[0]
    v=np.empty(len(basis.data)*3,'f');basis.data.foreach_get('co',v);v=v.reshape(-1,3)
    x,y,z=v.T
    pp=np.stack([track(i,z) for i in range(3)])
    nearest=np.argmin(abs(pp[:,:,0]-x),axis=0);canal=pp[nearest,np.arange(len(x))]
    # Thin root tissue in place. Moving the three branches to a single point
    # would visibly pull them out through the dentin.
    root=canal+(v-canal)*.008
    # Expose a connected strand along the floor and wind the chamber tissue
    # onto the lower working tip. The transferred specimen then leaves with it.
    zt=2.02+.14*(x+.75)+.12*(z-2.15)
    roll=track(0,zt);roll[:,0]+=.023*np.sin(4.4*z+x);roll[:,1]+=.019*np.sin(5*x)
    blend=np.clip((z-.69)/.72,0,1);blend=blend*blend*(3-2*blend)
    dest=root*(1-blend[:,None])+roll*blend[:,None]
    key=o.data.shape_keys.key_blocks['Engaged by broach']
    key.data.foreach_set('co',dest.astype('f').ravel())
    for f,val in [(286,0),(293,.12),(301,.54),(307,.95),(309,.997),(310,1)]:
        key.value=val;key.keyframe_insert('value',frame=f)
    core=S.objects['Bonded access core']
    core.animation_data_clear();core.location=(0,0,0);core.scale=(1,1,1)
    for f,hidden in [(0,True),(700,False),(750,True)]:
        for prop in ('hide_render','hide_viewport'):
            setattr(core,prop,hidden);core.keyframe_insert(prop,frame=f)
    # The solid defines the composite meniscus. A boolean clips the full-size
    # anatomically fitted restoration at this surface instead of scaling it in Z.
    n=17;verts=[];faces=[]
    for layer in (0,1):
        for yy in np.linspace(-4.8,4.8,n):
            for xx in np.linspace(-5.2,5.2,n):
                top=.065*xx+.11*math.sin(xx*1.25+.43*yy)+.048*math.cos(yy*2.5-xx*.69)
                verts.append((xx,yy,top if layer else -18))
    for iy in range(n-1):
        for ix in range(n-1):
            k=iy*n+ix
            faces.append((k,k+n,k+n+1,k+1))
            t=k+n*n;faces.append((t,t+1,t+n+1,t+n))
    loop=list(range(n))+[i*n+n-1 for i in range(1,n)]+list(range(n*n-2,n*n-n-1,-1))+[i*n for i in range(n-2,0,-1)]
    for k,l in zip(loop,loop[1:]+loop[:1]):faces.append((k,l,l+n*n,k+n*n))
    me=D.meshes.new('Composite fill volume');me.from_pydata(verts,[],faces);me.update()
    cutter=D.objects.new('Composite meniscus control',me);S.collection.objects.link(cutter)
    cutter.hide_render=True;cutter.hide_set(True);cutter.display_type='WIRE'
    for f,h in [(700,.31),(704,1.19),(712,2.18),(722,4.45),(735,7.5),(739,9.5)]:
        cutter.location.z=h;cutter.keyframe_insert('location',frame=f)
    mod=core.modifiers.new('Bond upward from the chamber floor','BOOLEAN');mod.operation='INTERSECT';mod.solver='EXACT';mod.object=cutter
    for vv in core.data.vertices:
        if vv.co.z<.78:vv.co.z-=.15*(.78-vv.co.z)/.13
    # A hydrated composite has a softer colour transition at the cut dentin edge.
    m=core.data.materials[0].copy();m.name='Bonded resin in the access';core.data.materials[0]=m
    bs=m.node_tree.nodes.get('Principled BSDF')
    if bs:
        old=bs.inputs['Base Color'].links[0].from_socket if bs.inputs['Base Color'].is_linked else None
        if old:
            tint=m.node_tree.nodes.new('ShaderNodeMixRGB');tint.inputs[0].default_value=.22
            m.node_tree.links.new(old,tint.inputs[1]);tint.inputs[2].default_value=(.44,.31,.20,1)
            m.node_tree.links.new(tint.outputs[0],bs.inputs['Base Color'])
    core.data.update()
    smooth_tracking()

if __name__=='__main__':
    if os.getenv('D3_CAMERA_ONLY'):smooth_tracking()
    else:interventions()
    if 'D3_SAVE' in os.environ:
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=os.environ['D3_SAVE'],compress=True)
