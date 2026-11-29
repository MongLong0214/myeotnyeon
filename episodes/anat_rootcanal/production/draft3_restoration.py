"""Finish the seated crown, cervical soft tissue and final oblique view."""
import math
import os
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

EP=Path(__file__).resolve().parents[1]
S=bpy.context.scene
D=bpy.data
def finish_restoration():
    S.frame_set(880)
    tooth=S.objects['Restored exterior • crown_full']
    gum=S.objects['Restored exterior • buccal gingiva']
    stump=S.objects['Restored exterior • stump_full']
    # The original registration exposes a thin line of substrate on the buccal
    # side. Seat the complete margin into the cervical cuff, tapering to zero at the cusps.
    for vertex in tooth.data.vertices:
        x,y,z=vertex.co;near=max(0,min(1,(3.44-z)/1.45))
        vertex.co.z-=.23*near
        vertex.co.x+=.035*near*x/5.7;vertex.co.y+=.045*near*y/5.5
    tree=BVHTree.FromPolygons([p.co[:] for p in tooth.data.vertices],[p.vertices[:] for p in tooth.data.polygons])
    for vertex in gum.data.vertices:
        x,y,z=vertex.co
        if abs(x)>8.7 or y>1.2 or z<-.8 or z>5.4:continue
        nearest=tree.find_nearest(vertex.co)
        if nearest[0] is None:continue
        d=nearest[3]
        blend=math.exp(-((d/.98)**2))*min(1,max(0,(5.4-z)/1.0))
        vertex.co.z+=(.48+.27*abs(x/5.8)**2)*blend
    for vertex in stump.data.vertices:
        x,y,z=vertex.co
        near=math.exp(-((z-1.94)/.41)**2)
        vertex.co.x*=1-.018*near;vertex.co.y*=1-.018*near
    for o in (tooth,stump,gum):o.data.update()
    # Instrument-polished porcelain has a warm cervical body, translucent cusp
    # tips, small mill marks in its grooves, and a hydrated reflected edge.
    mat=tooth.data.materials[0].copy();mat.name='Seated porcelain • cervical and incisal layering'
    tooth.data.materials[0]=mat
    nt=mat.node_tree;b=nt.nodes['Principled BSDF']
    tex=nt.nodes.new('ShaderNodeTexCoord')
    sep=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(tex.outputs['Generated'],sep.inputs[0])
    tint=nt.nodes.new('ShaderNodeValToRGB')
    cr=tint.color_ramp;cr.elements[0].position=.02;cr.elements[0].color=(.43,.307,.193,1)
    cr.elements[1].position=.94;cr.elements[1].color=(.75,.76,.65,1)
    e=cr.elements.new(.61);e.color=(.73,.64,.48,1)
    nt.links.new(sep.outputs['Z'],tint.inputs[0])
    old=b.inputs['Base Color'].links[0].from_socket
    mix=nt.nodes.new('ShaderNodeMixRGB');mix.inputs[0].default_value=.37
    nt.links.new(old,mix.inputs[1]);nt.links.new(tint.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],b.inputs['Base Color'])
    rough=nt.nodes.new('ShaderNodeTexNoise');rough.inputs['Scale'].default_value=38;rough.inputs['Detail'].default_value=3
    nt.links.new(tex.outputs['Generated'],rough.inputs['Vector'])
    rr=nt.nodes.new('ShaderNodeMapRange');rr.inputs['To Min'].default_value=.17;rr.inputs['To Max'].default_value=.35
    nt.links.new(rough.outputs['Fac'],rr.inputs['Value']);nt.links.new(rr.outputs[0],b.inputs['Roughness'])
    b.inputs['Coat Weight'].default_value=.30;b.inputs['Coat Roughness'].default_value=.17
    # Find the central valley on the registered occlusal table and preserve
    # its small oblique developmental grooves under the ceramic glaze.
    xs=np.linspace(-3.65,3.50,45)
    track=[]
    for x in xs:
        yy=np.linspace(-1.35,1.14,32)
        zz=[tree.ray_cast((x,y,18),(0,0,-1))[0] for y in yy]
        heights=np.array([v.z if v is not None else 20 for v in zz])
        track.append(yy[np.argmin(heights+.12*np.abs(yy))])
    yy=np.convolve(np.pad(track,(3,3),mode='edge'),np.ones(7)/7,mode='valid')
    crest=np.column_stack((xs,yy))
    branches=[crest]
    for x0,side,l in [(-2.6,1,2.3),(-1.2,-1,2.45),(-.20,1,2.3),(1.24,-1,2.25),(2.1,1,1.35)]:
        src=np.interp(x0,xs,yy);t=np.linspace(0,1,15)
        branches.append(np.column_stack((x0+.52*side*t+.16*np.sin(3.4*t),src+side*l*t)))
    xyz=np.array([v.co[:] for v in tooth.data.vertices])
    dist=np.full(len(xyz),50.)
    for line in branches:
        for a,bb in zip(line,line[1:]):
            delta=bb-a
            q=np.clip(((xyz[:,:2]-a)@delta)/(delta@delta),0,1)
            dist=np.minimum(dist,np.linalg.norm(xyz[:,:2]-a-q[:,None]*delta,axis=1))
    top=np.clip((xyz[:,2]-5.6)/.65,0,1)
    fine=np.exp(-(dist/.124)**2)*top
    xyz[:,2]-=.14*np.exp(-(dist/.24)**2)*top
    tooth.data.vertices.foreach_set('co',xyz.astype('f').ravel());tooth.data.update()
    field=tooth.data.attributes.new('Occlusal characterization','FLOAT','POINT')
    field.data.foreach_set('value',fine.astype('f'))
    att=nt.nodes.new('ShaderNodeAttribute');att.attribute_name=field.name
    amount=nt.nodes.new('ShaderNodeMath');amount.operation='MULTIPLY';amount.inputs[1].default_value=.49
    nt.links.new(att.outputs['Fac'],amount.inputs[0])
    variation=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(amount.outputs[0],variation.inputs[0])
    nt.links.new(mix.outputs[0],variation.inputs[1]);variation.inputs[2].default_value=(.21,.127,.066,1)
    nt.links.new(variation.outputs[0],b.inputs['Base Color'])
    # Keep oral tissue behind the distal tooth throughout the higher view.
    back=S.objects['Buccal background fold'];base=back.scale.copy();loc=back.location.copy()
    for f,q in [(0,0),(874,0),(903,1),(914,1),(915,0),(929,0)]:
        back.scale=(base.x*(1+.12*q),base.y,base.z*(1+1.17*q))
        back.location=(loc.x,loc.y,loc.z-31*q)
        for prop in ('location','scale'):back.keyframe_insert(prop,frame=f)
    # Reveal the occlusal anatomy by moving the camera above the restored tooth.
    # Match the existing camera exactly until the section/exterior wipe is over.
    cam=S.camera
    for f in range(875,915):
        S.frame_set(f);u=(f-875)/39;u=u*u*(3-2*u)
        axis=cam.rotation_euler.to_quaternion()@Vector((0,0,-1))
        centre=cam.location+axis*70
        ang=.12+.19*u;el=.59+.265*u
        direction=Vector((math.sin(ang)*math.cos(el),-math.cos(ang)*math.cos(el),math.sin(el)))
        aim=Vector((.14,.46,6.18+.62*u))
        wanted=aim+70*direction
        cam.location=cam.location.lerp(wanted,u)
        orient=cam.rotation_euler.to_quaternion().slerp((-direction).to_track_quat('-Z','Y'),u)
        cam.rotation_euler=orient.to_euler()
        axis=orient@Vector((0,0,-1))
        cam.data.dof.focus_distance=(1-u)*cam.data.dof.focus_distance+u*(Vector((.0,-1.42,6.59))-cam.location).dot(axis)
        cam.data.dof.aperture_fstop=(1-u)*cam.data.dof.aperture_fstop+u*.115
        cam.data.lens*=1-.065*u
        for prop in ('location','rotation_euler'):cam.keyframe_insert(prop,frame=f)
        cam.data.keyframe_insert('lens',frame=f)
        for prop in ('focus_distance','aperture_fstop'):cam.data.dof.keyframe_insert(prop,frame=f)
    S.frame_set(0)
if __name__=='__main__':
    finish_restoration()
    if 'D3_SAVE' in os.environ:
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=os.environ['D3_SAVE'],compress=True)
