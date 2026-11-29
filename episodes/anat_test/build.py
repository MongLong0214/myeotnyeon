# Builds anat_test.blend: Z-Anatomy head/neck skin (translucent) over skull + C1-C7 highlight reveal.
import bpy, re, math, sys
from mathutils import Vector
A="/Users/isaac/projects/verdict-kr/work/research/anatomy3d/zanatomy/"
OUT="/Users/isaac/projects/verdict-kr/work/episodes/anat_test/anat_test.blend"
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
FPS=30; N=270
sc.render.fps=FPS; sc.frame_start=1; sc.frame_end=N

def bbox(o):
    b=[o.matrix_world@Vector(c) for c in o.bound_box]
    return [min(v[i] for v in b) for i in range(3)],[max(v[i] for v in b) for i in range(3)]

def import_fbx(p):
    before=set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=p)
    return [o for o in bpy.data.objects if o not in before]

def bake_world(objs):
    # unparent keeping transforms, apply transforms, drop empties
    for o in objs:
        if o.type=='MESH':
            mw=o.matrix_world.copy(); o.parent=None; o.matrix_world=mw
    for o in [o for o in objs if o.type!='MESH']:
        bpy.data.objects.remove(o)

# ---------- bones ----------
objs=import_fbx(A+"SkeletalSystem100.fbx")
bake_world(objs)
SKIP=re.compile(r"muscle|Masseter|Temporalis|Bucinator|Levator|Depressor|Nasalis|Procerus|Orbital part|Orbicularis|trapezius|Scalenus|Splenius|Longissimus|Serratus|Supraspinatus|Iliocostalis|Levatores|Subclavius|Pectoralis|Zygomaticus|Sinus|cells of ethmoid|Humerus|Cross Section|\.j$|\.[oe]\d*[lr]?$",re.I)
bones=[]
for o in list(bpy.data.objects):
    if o.type!='MESH': continue
    lo,hi=bbox(o)
    if SKIP.search(o.name) or len(o.data.vertices)<60 or hi[2]<1.36:
        bpy.data.objects.remove(o); continue
    bones.append(o)
print("BONES",len(bones))
bpy.ops.object.select_all(action='DESELECT')
for o in bones: o.select_set(True)
bpy.context.view_layer.objects.active=bones[0]
bpy.ops.object.make_single_user(object=True,obdata=True)
bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)

# ---------- skin ----------
objs=import_fbx(A+"Regions of human body100.fbx")
meshes=[o for o in objs if o.type=='MESH']
bake_world(objs)
skin=[]
for o in meshes:
    lo,hi=bbox(o)
    if o.name.endswith('.j') or 'Cross Section' in o.name or re.search(r'Hair|Eyelash|Eyebrow',o.name) or lo[2]<1.37 or abs(lo[0])>0.20:
        bpy.data.objects.remove(o); continue
    skin.append(o)
bpy.ops.object.select_all(action='DESELECT')
for o in skin: o.select_set(True)
bpy.context.view_layer.objects.active=skin[0]
bpy.ops.object.join()
S=bpy.context.active_object; S.name="Skin"
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.0008); bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode='OBJECT')
if S.data.has_custom_normals: bpy.ops.mesh.customdata_custom_splitnormals_clear()
bpy.ops.object.shade_smooth()
m=S.modifiers.new("sub",'SUBSURF'); m.levels=2; m.render_levels=2
for o in bones:
    bpy.context.view_layer.objects.active=o; o.select_set(True)
bpy.ops.object.shade_smooth()

# ---------- materials ----------
def node_mat(name):
    m=bpy.data.materials.new(name); m.use_nodes=True
    nt=m.node_tree; nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial'); return m,nt,out

# skin: SSS principled mixed with transparency, edge (fresnel) kept -> x-ray look
mS,nt,out=node_mat("SkinMat")
p=nt.nodes.new('ShaderNodeBsdfPrincipled')
p.inputs['Base Color'].default_value=(0.70,0.40,0.31,1)
p.inputs['Subsurface Weight'].default_value=0.35
p.inputs['Subsurface Radius'].default_value=(1.0,0.35,0.2)
p.inputs['Subsurface Scale'].default_value=0.004
p.inputs['Roughness'].default_value=0.42
p.inputs['Specular IOR Level'].default_value=0.45
tr=nt.nodes.new('ShaderNodeBsdfTransparent')
lw=nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value=0.35
rev=nt.nodes.new('ShaderNodeValue'); rev.name="Reveal"; rev.outputs[0].default_value=0.0
# opacity = mix(1, 0.12 + 0.75*facing, reveal)
mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value=0.05; mr.inputs['To Max'].default_value=0.70
nt.links.new(lw.outputs['Facing'],mr.inputs['Value'])
mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='FLOAT'
nt.links.new(rev.outputs[0],mx.inputs['Factor']); mx.inputs['A'].default_value=1.0
nt.links.new(mr.outputs['Result'],mx.inputs['B'])
ms=nt.nodes.new('ShaderNodeMixShader')
geo=nt.nodes.new('ShaderNodeNewGeometry'); inv=nt.nodes.new('ShaderNodeMath'); inv.operation='SUBTRACT'; inv.inputs[0].default_value=1.0
nt.links.new(geo.outputs['Backfacing'],inv.inputs[1])
mul=nt.nodes.new('ShaderNodeMath'); mul.operation='MULTIPLY'
nt.links.new(mx.outputs['Result'],mul.inputs[0]); nt.links.new(inv.outputs[0],mul.inputs[1])
nt.links.new(mul.outputs[0],ms.inputs['Fac'])
nt.links.new(tr.outputs[0],ms.inputs[1]); nt.links.new(p.outputs[0],ms.inputs[2])
nt.links.new(ms.outputs[0],out.inputs['Surface'])
S.data.materials.clear(); S.data.materials.append(mS)
def key_reveal(f,v):
    rev.outputs[0].default_value=v; rev.outputs[0].keyframe_insert('default_value',frame=f)
key_reveal(1,0.0); key_reveal(40,0.0); key_reveal(95,1.0)

def bone_mat(name,color=(0.78,0.70,0.57,1)):
    m,nt,out=node_mat(name)
    p=nt.nodes.new('ShaderNodeBsdfPrincipled')
    p.inputs['Base Color'].default_value=color
    p.inputs['Subsurface Weight'].default_value=0.15
    p.inputs['Subsurface Radius'].default_value=(1.0,0.6,0.4)
    p.inputs['Subsurface Scale'].default_value=0.002
    p.inputs['Roughness'].default_value=0.45
    p.inputs['Emission Color'].default_value=(1.0,0.38,0.03,1)
    p.inputs['Emission Strength'].default_value=0.0
    nt.links.new(p.outputs[0],out.inputs['Surface']); return m,p
mB,_=bone_mat("BoneMat")
mT,pt=bone_mat("TeethMat",(0.93,0.91,0.86,1)); pt.inputs['Roughness'].default_value=0.15; pt.inputs['Coat Weight'].default_value=0.6
for o in bones:
    o.data.materials.clear()
    o.data.materials.append(mT if ('tooth' in o.name.lower() or 'incisor' in o.name or 'canine' in o.name or 'premolar' in o.name) else mB)

# per-vertebra highlight
names=["Atlas (C1)","Axis (C2)","Vertebra C3","Vertebra C4","Vertebra C5","Vertebra C6","Vertebra C7"]
T0=105; STEP=18
for i,n in enumerate(names):
    o=bpy.data.objects[n]
    m,p=bone_mat("V%d"%(i+1))
    o.data.materials.clear(); o.data.materials.append(m)
    bc=p.inputs['Base Color']; es=p.inputs['Emission Strength']
    f=T0+i*STEP
    for fr,col,e in [(f-1,(0.78,0.70,0.57,1),0.0),(f+5,(1.0,0.35,0.02,1),5.0),(f+14,(0.95,0.42,0.04,1),0.8)]:
        bc.default_value=col; bc.keyframe_insert('default_value',frame=fr)
        es.default_value=e; es.keyframe_insert('default_value',frame=fr)
    # small pop
    o.scale=(1,1,1); o.keyframe_insert('scale',frame=f-1)
    o.scale=(1.06,1.06,1.06); o.keyframe_insert('scale',frame=f+5)
    o.scale=(1,1,1); o.keyframe_insert('scale',frame=f+14)
# scale around own centre
for n in names:
    o=bpy.data.objects[n]
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
    bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY',center='BOUNDS')

# ---------- camera ----------
target=Vector((0.0,0.025,1.535))
cam_d=bpy.data.cameras.new("Cam"); cam_d.lens=85
cam=bpy.data.objects.new("Cam",cam_d); sc.collection.objects.link(cam); sc.camera=cam
tgt=bpy.data.objects.new("Target",None); tgt.location=target; sc.collection.objects.link(tgt)
c=cam.constraints.new('TRACK_TO'); c.target=tgt; c.track_axis='TRACK_NEGATIVE_Z'; c.up_axis='UP_Y'
dirv=Vector((1.0,-0.22,0.04)).normalized()
for fr,dist in [(1,0.88),(N,0.74)]:
    cam.location=target+dirv*dist; cam.keyframe_insert('location',frame=fr)
cam_d.dof.use_dof=True; cam_d.dof.focus_object=tgt; cam_d.dof.aperture_fstop=5.6
for fc in cam.animation_data.action.fcurves if hasattr(cam.animation_data.action,'fcurves') else []:
    for k in fc.keyframe_points: k.interpolation='BEZIER'

# ---------- lights ----------
def area(name,loc,energy,size,color=(1,1,1)):
    d=bpy.data.lights.new(name,'AREA'); d.energy=energy; d.size=size; d.color=color
    o=bpy.data.objects.new(name,d); o.location=loc; sc.collection.objects.link(o)
    t=o.constraints.new('TRACK_TO'); t.target=tgt; t.track_axis='TRACK_NEGATIVE_Z'; t.up_axis='UP_Y'
area("Key",target+Vector((0.55,-0.75,0.45)),30,0.6,(1.0,0.95,0.88))
area("Fill",target+Vector((0.9,0.3,-0.1)),4,0.8,(0.75,0.85,1.0))
area("Rim",target+Vector((-0.6,0.8,0.35)),90,0.35,(0.80,0.90,1.0))
area("Rim2",target+Vector((-0.2,0.9,-0.2)),45,0.3,(1.0,0.85,0.75))

w=bpy.data.worlds.new("W"); sc.world=w; w.use_nodes=True
bg=w.node_tree.nodes['Background']; bg.inputs['Color'].default_value=(0.012,0.014,0.018,1); bg.inputs['Strength'].default_value=1

# ---------- render ----------
r=sc.render; r.engine='CYCLES'; r.resolution_x=1080; r.resolution_y=1080; r.film_transparent=True
cy=sc.cycles; cy.device='GPU'; cy.samples=96; cy.use_denoising=True; cy.transparent_max_bounces=24; cy.max_bounces=8
cy.use_adaptive_sampling=True; cy.adaptive_threshold=0.02
sc.view_settings.view_transform='Khronos PBR Neutral'; sc.view_settings.look='None'; sc.view_settings.exposure=-0.3
r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGBA'
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED",OUT)
