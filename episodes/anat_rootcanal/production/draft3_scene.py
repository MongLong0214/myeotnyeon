"""Build the third operative cut from the packed, registered second-draft scene."""
import json
import math
import os
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

EP = Path(__file__).resolve().parents[1]
CACHE = EP/'production/.cache'
OUT = CACHE/'d3'
REF = EP/'lookdev/references/d3'
S = bpy.context.scene
D = bpy.data
O = S.objects
S.frame_set(0)
rng = np.random.default_rng(14802)
can = np.load(CACHE/'canals.npz')

def path(i,z):
    return np.stack([np.interp(z,can['z'],can[k][i]) for k in ('x','y')]+[z],axis=-1)

def coords(points):
    xyz=np.empty(len(points)*3,'f')
    points.foreach_get('co',xyz)
    return xyz.reshape(-1,3)

def set_coords(points,xyz):
    points.foreach_set('co',np.ascontiguousarray(xyz,dtype='f').ravel())

def put(m, value, socket):
    if hasattr(value,'is_output'):
        m.node_tree.links.new(value,socket)
    else:
        for link in list(socket.links): m.node_tree.links.remove(link)
        socket.default_value=value

def node(m,kind):
    return m.node_tree.nodes.new(kind)

def shader(m,**values):
    p=m.node_tree.nodes.get('Principled BSDF')
    for name,value in values.items(): put(m,value,p.inputs[name.replace('_',' ')])

def material(name,**values):
    m=D.materials.new(name)
    m.use_nodes=True
    shader(m,**values)
    return m

def ramp(m,fac,stops):
    n=node(m,'ShaderNodeValToRGB')
    c=n.color_ramp
    c.interpolation='EASE'
    for i,(u,col) in enumerate(stops):
        e=c.elements[i] if i<2 else c.elements.new(u)
        e.position=u
        e.color=(*col,1)
    put(m,fac,n.inputs[0])
    return n.outputs[0]

def attr(m,name):
    n=node(m,'ShaderNodeAttribute')
    n.attribute_name=name
    return n.outputs['Fac']

def mix(m,t,a,b,mode='MIX'):
    n=node(m,'ShaderNodeMixRGB')
    n.blend_type=mode
    for i,val in enumerate((t,a,b)):put(m,val,n.inputs[i])
    return n.outputs[0]

def noise(m,scale=1,stretch=(1,1,1),dist=.28):
    n=node(m,'ShaderNodeTexNoise')
    # Object-local integration keeps texture attached to the extracted and pulsing surfaces.
    p=node(m,'ShaderNodeTexCoord').outputs['Object']
    mul=node(m,'ShaderNodeVectorMath')
    mul.operation='MULTIPLY'
    put(m,p,mul.inputs[0]);put(m,stretch,mul.inputs[1]);put(m,mul.outputs[0],n.inputs['Vector'])
    n.inputs['Scale'].default_value=scale
    n.inputs['Detail'].default_value=3.3
    n.inputs['Distortion'].default_value=dist
    return n.outputs['Fac']

def relief(m,h,dist,strength):
    n=node(m,'ShaderNodeBump')
    n.inputs['Distance'].default_value=dist
    n.inputs['Strength'].default_value=strength
    put(m,h,n.inputs['Height']);shader(m,Normal=n.outputs[0])

def surface(name,v,f,m):
    me=D.meshes.new(name)
    me.from_pydata(v.tolist(),[],f.tolist())
    me.materials.append(m)
    me.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
    me.update()
    o=D.objects.new(name,me);S.collection.objects.link(o)
    return o

def reconstructed(name,archive,m):
    with np.load(OUT/(archive+'.npz')) as dat:
        o=surface(name,dat['v'],dat['f'],m)
        for k in dat.files:
            if k in ('v','f'):continue
            field=o.data.attributes.new(k,'FLOAT','POINT')
            field.data.foreach_set('value',dat[k])
    return o

def visibility(o,ranges):
    for f,on in sorted({0:False,**{j:on for a,b in ranges for j,on in [(a,True),(b+1,False)]}}.items()):
        for prop in ('hide_render','hide_viewport'):
            setattr(o,prop,not on);o.keyframe_insert(prop,frame=f)

def mesh_uv(o,uvcoords):
    idx=np.empty(len(o.data.loops),dtype='i')
    o.data.loops.foreach_get('vertex_index',idx)
    o.data.uv_layers.new(name='Specimen projection').data.foreach_set('uv',np.ascontiguousarray(uvcoords[idx],'f').ravel())

def image_color(m,file):
    im=D.images.load(str(file),check_existing=True);im.pack()
    n=node(m,'ShaderNodeTexImage');n.image=im;n.extension='EXTEND'
    return n.outputs['Color']

def strand(name,points,radii,m,windows):
    cu=D.curves.new(name,'CURVE');cu.dimensions='3D';cu.resolution_u=3
    cu.bevel_depth=1;cu.bevel_resolution=2
    sp=cu.splines.new('BEZIER');sp.bezier_points.add(len(points)-1)
    for b,p,r in zip(sp.bezier_points,points,radii):
        b.co=p;b.radius=float(r);b.handle_left_type=b.handle_right_type='AUTO'
    o=D.objects.new(name,cu);S.collection.objects.link(o);cu.materials.append(m);visibility(o,windows)
    return o

# The photograph controls the actual surface relief as well as the colour of the cut ends.
for n in ['Mandible • exposed trabeculae','Mandible • marrow','Periapical collection • continuous wall']:
    D.objects.remove(O[n],do_unlink=True)
bone=material('Trabeculae in perfused marrow',Roughness=.32,Coat_Weight=.20,Coat_Roughness=.18,Subsurface_Weight=.15,Subsurface_Scale=.23)
atlas=image_color(bone,OUT/'marrow-face.jpg')
hue=node(bone,'ShaderNodeHueSaturation');hue.inputs['Saturation'].default_value=.79
put(bone,atlas,hue.inputs['Color'])
marrow=mix(bone,.09,hue.outputs[0],(.35,.17,.125,1))
strut=ramp(bone,attr(bone,'strut'),[(.26,(0,0,0)),(.68,(.38,.38,.38)),(.93,(.59,.59,.59))])
marrow=mix(bone,strut,marrow,(.62,.47,.32,1))
cortex=ramp(bone,noise(bone,3.3,(1,1,3.2)),[(.18,(.43,.29,.19)),(.66,(.75,.59,.39)),(.81,(.86,.75,.58))])
t=mix(bone,attr(bone,'cortex'),marrow,cortex)
t=mix(bone,attr(bone,'congestion'),t,mix(bone,.62,t,(.43,.19,.16,1),'MULTIPLY'))
shader(bone,Base_Color=t,Subsurface_Weight=.077,Emission_Color=t,Emission_Strength=.15)
# Preserve the vascular contrast in the specimen even where diffuse flash fill is strong.
relief(bone,mix(bone,.28,atlas,noise(bone,13)),.065,.30)
alveolus=reconstructed('Mandible • cortical socket and marrow', 'alveolus',bone)
v=coords(alveolus.data.vertices);mesh_uv(alveolus,np.column_stack(((v[:,0]+23)/46,(v[:,2]+22)/28)))
alveolus['mineralized']=True

sac=material('Friable apical granulation',Roughness=.255,Coat_Weight=.45,Coat_Roughness=.115,Subsurface_Weight=.38,Subsurface_Scale=.33,Subsurface_Radius=(1,.34,.25))
fleck=noise(sac,3.1,(1.1,1,1.4),.64)
shader(sac,Base_Color=ramp(sac,fleck,[(.15,(.054,.004,.008)),(.39,(.23,.026,.037)),(.53,(.42,.074,.067)),(.69,(.65,.19,.15)),(.83,(.71,.39,.28))]))
relief(sac,noise(sac,11.4,(1.4,1,1.2)),.067,.48)
pus=material('Viscous exudate in section',Roughness=.205,Coat_Weight=.49,Coat_Roughness=.12,Subsurface_Weight=.52,Subsurface_Scale=.31,Subsurface_Radius=(1,.78,.45))
shader(pus,Base_Color=ramp(pus,noise(pus,2.4,(1.45,1,.83),.72),[(.15,(.53,.33,.13)),(.40,(.70,.54,.29)),(.62,(.78,.66,.40)),(.84,(.87,.76,.52))]))
p=pus.node_tree.nodes['Principled BSDF']
body=p.inputs['Base Color'].links[0].from_socket
margin=mix(pus,.54,body,(.22,.065,.033,1))
shader(pus,Base_Color=mix(pus,attr(pus,'stained_margin'),body,margin))
relief(pus,noise(pus,11,(2,1,.75)),.028,.30)
lesions=[]
for name,file,m in [('Apical pocket • scalloped granulation wall','granulation',sac),('Apical pocket • exposed fluid','exudate',pus)]:
    o=reconstructed(name,file,m);o.location=(-2,-.56,-11.78);lesions.append(o)
    xyz=coords(o.data.vertices)
    o.shape_key_add(name='Rest');k=o.shape_key_add(name='Local distension')
    w=np.exp(-((xyz[:,0]+.2)/2.2)**2-((xyz[:,2]+.15)/1.45)**2)*np.clip((1.2-xyz[:,1])/2.4,0,1)
    v=xyz.copy();v[:,0]*=1+.08*w;v[:,1]-=.25*w;v[:,2]*=1+.14*w
    set_coords(k.data,v)
    for f in [*range(151),*range(915,930)]:
        t=(f-930 if f>=915 else f)/30
        k.value=.44+math.exp(-max(0,t-1.5)*1.8)*(.30*math.sin(7.3*t-.4)+.11*math.sin(14.6*t-.9))
        k.keyframe_insert('value',frame=f)

# Fit all three micro-CT segment surfaces together at the neighbouring single-root site.
# The source GLB is normalized for a web viewer; derive the display transform from the socket.
p2v=coords(O['P2 • registered neighbor'].data.vertices)
bpy.ops.import_scene.gltf(filepath=str(REF/'tooth-scan.glb'))
scans={o.name:o for o in bpy.context.selected_objects if o.type=='MESH'}
assert set(scans)=={'enamel','dentin','pulp'},set(scans)
world={}
for name,o in scans.items():
    v=coords(o.data.vertices)
    a=np.asarray(o.matrix_world)
    world[name]=v@a[:3,:3].T+a[:3,3]
allv=np.concatenate(list(world.values()))
lo=allv.min(0);hi=allv.max(0)
scan_pulp=D.materials['Necrotic pulp'].copy();scan_pulp.name='Micro-CT pulp'
shader(scan_pulp,Base_Color=(.42,.089,.082,1))
D.objects.remove(O['P2 • registered neighbor'],do_unlink=True)
for name,o in scans.items():
    v=world[name]
    z=(v[:,2]-lo[2])/(hi[2]-lo[2]);z=-15.25+24.02*z
    xs=np.interp(z,[-16,-8,0,9],[-8.40,-8.82,-9.88,-10.14])
    yy=np.interp(z,[-16,-5,8],[.46,-.1,-.16])
    a=np.column_stack(((v[:,0]-(hi[0]+lo[0])*.5)*7.68/(hi[0]-lo[0])+xs,(v[:,1]-(hi[1]+lo[1])*.5)*7.83/(hi[1]-lo[1])+yy,z))
    from mathutils import Matrix
    o.matrix_world=Matrix.Identity(4)
    set_coords(o.data.vertices,a);o.data.update()
    o.name='Adjacent scan • '+name
    o.data.materials.clear();o.data.materials.append({'enamel':D.materials['Hydrated enamel'],'dentin':D.materials['Tubular dentin'],'pulp':scan_pulp}[name])
    o['source']='OdontoIQ / Pereira et al., tomo1b, CC BY 4.0'
    if name!='pulp':o['mineralized']=True
    o.data.polygons.foreach_set('use_smooth',np.ones(len(o.data.polygons),bool))

# M13, 650/550/450 nm. Use the transport mean free path (mm), then tune the
# mixture weight separately for hydrated dentin and gingiva under twin flash.
for name,radius,weight in [('Moist attached gingiva',(10/4.2,10/5.9,10/7.7),.32),
                          ('Cut and hydrated molar',(10/4.32,10/4.43,10/5.18),.16),
                          ('Fresh section with decay',(10/4.32,10/4.43,10/5.18),.16),
                          ('Tubular dentin',(10/4.32,10/4.43,10/5.18),.16)]:
    m=D.materials[name]
    shader(m,Subsurface_Radius=radius,Subsurface_Scale=1)
    p=m.node_tree.nodes.get('Principled BSDF')
    if not p.inputs['Subsurface Weight'].is_linked:shader(m,Subsurface_Weight=weight)

pulp=D.materials['Necrotic pulp']
shader(pulp,Subsurface_Weight=.39,Subsurface_Scale=.30,Subsurface_Radius=(1,.42,.30),Roughness=.28,Coat_Weight=.48,Coat_Roughness=.135)
fiber=noise(pulp,1.8,(5.2,3.4,.87),.68)
shader(pulp,Base_Color=ramp(pulp,fiber,[(.16,(.12,.012,.021)),(.37,(.32,.056,.075)),(.51,(.40,.080,.103)),(.68,(.57,.18,.17)),(.85,(.65,.26,.23))]))
relief(pulp,noise(pulp,4,(6.1,3.6,.82),.57),.037,.31)
vein=material('Subepithelial vascular branches',Base_Color=(.19,.019,.035,1),Roughness=.34,Subsurface_Weight=.38,Subsurface_Scale=.18)
dead=O['Chamber • wet tissue']
xyz=coords(dead.data.vertices);x,y,z=xyz.T.copy()
pp=np.stack([path(i,z) for i in range(3)])
idx=np.abs(pp[:,:,0]-x).argmin(0);cols=np.arange(len(x));cx=pp[idx,cols,0];cy=pp[idx,cols,1]
w=np.clip((1.76-z)/1.52,0,1)
narrow=.59+.13*np.sin(z*1.68+idx)+.043*np.sin(4.2*z-.4*x)
xyz[:,0]+=(x-cx)*(narrow-1)*w+.047*np.sin(z*2.6+idx)*w
xyz[:,1]+=(y-cy)*(-.39)*w+.075*np.sin(x*4.2+z*1.7)+.027*np.sin(z*6.9-2*x)
set_coords(dead.data.vertices,xyz);dead.data.update()
# Withdraw the chamber face towards the broach, while thin material remains deeper in the canals.
for o in list(O):
    if o.name.startswith(('Intrachamber venule','Torn wet pulp fibril')):D.objects.remove(o,do_unlink=True)
dead.shape_key_add(name='Undisturbed')
k=dead.shape_key_add(name='Engaged by broach')
v=xyz.copy()
v[:,0]=-.99+(xyz[:,0]+.99)*.09
v[:,1]=-.63+(xyz[:,1]+.63)*.08
v[:,2]=2.35+(xyz[:,2]-2.35)*.12
set_coords(k.data,v)
for f,val in [(0,0),(286,0),(293,.09),(301,.46),(309,.95),(310,1),(914,1),(915,0)]:
    k.value=val;k.keyframe_insert('value',frame=f)
# Branches are small and anchored into the irregular face instead of lying across its silhouette.
S.frame_set(0)
for j in range(33):
    xx=rng.uniform(-1.96,1.55);zz=rng.uniform(.83,2.55);direction=(-1)**j
    pts=[]
    for u in np.linspace(0,1,12):
        x1=xx+direction*(.55*u+.16*np.sin(4*u+j));z1=zz+.78*u+.055*np.sin(7*u+j)
        hit,p,_,_=dead.ray_cast((x1,-10,z1),(0,1,0))
        if hit:pts.append((x1,p.y-.005,z1))
    if len(pts)>=5:
        o=strand('Pulp capillary',pts,np.linspace(rng.uniform(.006,.016),.003,len(pts)),vein,[(0,292),(915,929)])
        for f,s in [(0,1),(283,1),(292,.012),(914,.012),(915,1)]:
            o.data.bevel_depth=s;o.data.keyframe_insert('bevel_depth',frame=f)

# During withdrawal, separate remnants remain below the engaged chamber.
# The micro-CT fitting stage gives each remnant its own clearance animation.
for i,end in enumerate([391,447,496]):
    o=O['Residual canal tissue '+str(i)]
    o.animation_data_clear();visibility(o,[(285,end)])

# Reconstruct the actual profile of the public-domain broach specimen from its photograph.
# Column samples supply both changing width and intrinsic colour. The body hangs from the tip.
prof=np.load(OUT/'broach-profile.npz')
rem=O['Short attached pulp remnant']
v=[];faces=[];colors=[]
n=128;sides=14
for j,u in enumerate(np.linspace(0,1,n)):
    ix=int(round((1-u)*(len(prof['r'])-1)))
    r=prof['r'][ix]*.0135
    ox=.22*np.sin(6.9*u)+.16*np.sin(3.5*u)-.65*u*u+.11*np.sin(11*u)*u
    oy=.057*np.sin(8*u)+.035*np.sin(17*u)
    for k,theta in enumerate(np.arange(sides)*2*math.pi/sides):
        rr=r*(1+.15*np.cos(3*theta+11*u)+.09*np.sin(theta+22*u))
        v.append((ox+rr*np.cos(theta),oy+.61*rr*np.sin(theta),.30-4.20*u))
        c=prof['rgb'][ix]*np.array([.78,.47,.52]);colors.append((*c,1))
        if j:
            a=j*sides+k;b=j*sides+(k+1)%sides
            faces.append((a-sides,b-sides,b,a))
frag=surface('Broach • actual specimen silhouette',np.array(v),np.array(faces),pulp.copy())
# Key every attached pose on the evaluated leading ring. Its free end only
# unfurls after the tip starts to rise out of the chamber.
visibility(frag,[(301,344)])
broach=O['Fine pulp broach']
for f in range(301,345):
    S.frame_set(f)
    evaluated=broach.evaluated_get(bpy.context.evaluated_depsgraph_get())
    tip=evaluated.matrix_world@Vector(np.mean([vert.co[:] for vert in list(evaluated.data.vertices)[:12]],axis=0))
    frag.location=tip;frag.rotation_euler=(.04,.09*math.sin((f-305)*.18),.06)
    u=np.clip((f-301)/21,0,1);v=u*u*(3-2*u)
    frag.scale=(.18+.82*v,.18+.82*v,.02+.98*v)
    for prop in ('location','rotation_euler','scale'):frag.keyframe_insert(prop,frame=f)
m=frag.data.materials[0];m.name='Extirpated tissue with adherent blood'
c=frag.data.color_attributes.new(name='Specimen colour',type='FLOAT_COLOR',domain='POINT')
c.data.foreach_set('color',np.asarray(colors,'f').ravel())
vc=node(m,'ShaderNodeVertexColor');vc.layer_name='Specimen colour'
shade=ramp(m,noise(m,6,(3.5,2.5,.78)),[(.24,(.17,.018,.025)),(.74,(.40,.085,.064))])
shader(m,Base_Color=mix(m,.19,vc.outputs['Color'],shade),Coat_Weight=.39,Subsurface_Weight=.21)
D.objects.remove(rem,do_unlink=True)
fibril=material('Serohaematic film on stretched fibres',Base_Color=(.29,.061,.052,1),Roughness=.24,Coat_Weight=.38,Subsurface_Weight=.22,Subsurface_Scale=.13)
for j in range(6):
    uu=np.linspace(.18+j*.018,.72+j*.048,17)
    pts=[(.22*np.sin(6.9*u)+.16*np.sin(3.5*u)-.65*u*u+.11*np.sin(11*u)*u+(.027+j*.014)*np.sin((u-uu[0])*8.7+j),
          -.032+.035*np.sin(11*u+j),.30-4.20*u) for u in uu]
    o=strand('Splayed connective fibre',pts,np.linspace(.024-j*.002,.004,len(pts)),fibril,[(301,344)])
    o.parent=frag

# Pigment and a wet sheen adhere to the actual chamber surface. The wash clears
# them. This avoids leaving a moving droplet suspended above an empty lumen.
D.objects.remove(O['Blood at opened chamber wall'],do_unlink=True)
m=D.materials['Cut and hydrated molar']
p=m.node_tree.nodes.get('Principled BSDF')
base=p.inputs['Base Color'].links[0].from_socket
pos=node(m,'ShaderNodeNewGeometry').outputs['Position']
def vector_op(mat,op,a,b):
    n=node(mat,'ShaderNodeVectorMath');n.operation=op
    put(mat,a,n.inputs[0]);put(mat,b,n.inputs[1]);return n.outputs[0]
def math_op(mat,op,a,b):
    n=node(mat,'ShaderNodeMath');n.operation=op
    put(mat,a,n.inputs[0]);put(mat,b,n.inputs[1]);return n.outputs[0]
local=vector_op(m,'SUBTRACT',pos,(-.36,.34,1.94))
local=vector_op(m,'MULTIPLY',local,(.52,.74,1.06))
ln=node(m,'ShaderNodeVectorMath');ln.operation='LENGTH';put(m,local,ln.inputs[0])
grain=noise(m,2.85,(1.65,1.2,1),.67)
dist=math_op(m,'ADD',ln.outputs['Value'],math_op(m,'MULTIPLY',grain,.61))
mask=ramp(m,math_op(m,'MULTIPLY',dist,.62),[(.45,(1,1,1)),(.74,(.78,.78,.78)),(.91,(0,0,0))])
sep=node(m,'ShaderNodeSeparateXYZ');put(m,pos,sep.inputs[0])
inside=math_op(m,'GREATER_THAN',sep.outputs[1],-.84)
intensity=node(m,'ShaderNodeValue')
for f,a in [(0,0),(218,0),(243,.92),(320,.82),(395,.54),(507,.33),(542,.09),(565,0)]:
    intensity.outputs[0].default_value=a;intensity.outputs[0].keyframe_insert('default_value',frame=f)
mask=math_op(m,'MULTIPLY',mask,math_op(m,'MULTIPLY',inside,intensity.outputs[0]))
stain=ramp(m,grain,[(.2,(.031,.002,.004)),(.51,(.12,.011,.012)),(.8,(.29,.042,.027))])
shader(m,Base_Color=mix(m,mask,base,stain))
# Real soft-tissue colour variation under the cut pulp surface.
m=pulp
tex=image_color(m,REF/'bone.jpg')
proj=node(m,'ShaderNodeCombineXYZ')
p=node(m,'ShaderNodeNewGeometry').outputs['Position'];parts=node(m,'ShaderNodeSeparateXYZ');put(m,p,parts.inputs[0])
for ax,ix,scale,offset in [(0,0,.027,.49),(1,2,.015,.221)]:
    chan=math_op(m,'ADD',math_op(m,'MULTIPLY',parts.outputs[ix],scale),offset)
    put(m,chan,proj.inputs[ax])
put(m,proj.outputs[0],tex.node.inputs['Vector'])
old=m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].links[0].from_socket
shader(m,Base_Color=mix(m,.33,old,tex))
# Regrind the two working ends to the double-S profile in I11 and the spaced flutes in I05.
for ob in [o for o in O if o.name.startswith('Rotary file •')]:
    rings=12;theta=np.arange(rings)*2*np.pi/rings
    def flute(points):
        v=coords(points).reshape(-1,rings,3);cen=v.mean(1)
        h=cen[:,2]-cen[0,2];d=(.25+.04*np.minimum(h,16))*.5;d[0]=.029
        phi=4.20*h-.065*h*h
        ang=theta[None,:]+phi[:,None]
        shape=.79+.21*np.cos(2*theta)+.105*np.sin(4*theta)
        rad=d[:,None]*(1+(shape-1)*np.clip((16.2-h)/.32,0,1)[:,None])
        v[:,:,0]=cen[:,0,None]+rad*np.cos(ang);v[:,:,1]=cen[:,1,None]+rad*np.sin(ang)
        set_coords(points,v.reshape(-1,3))
    flute(ob.data.vertices)
    for sk in ob.data.shape_keys.key_blocks:flute(sk.data)
    for poly in list(ob.data.polygons)[:-2]:
        j,k=divmod(poly.index,rings);poly.material_index=int(k in (0,6) and j<117)
niti=D.materials['Machined nickel–titanium']
shader(niti,Base_Color=(.61,.64,.68,1),Metallic=.96,Roughness=.245)
for n in ['Tensioned dental dam']:
    m=D.materials[n]
    shader(m,Base_Color=ramp(m,noise(m,.47),[(.20,(.012,.096,.048)),(.79,(.023,.25,.125))]),Roughness=.45,Coat_Weight=.14)
for name in ['Glazed ceramic']:
    m=D.materials[name]
    old=m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].links[0].from_socket
    shader(m,Base_Color=mix(m,.25,old,(.65,.64,.52,1)),Coat_Weight=.40,Coat_Roughness=.145)

# Asymmetric twin flash; close down for the down-the-chamber view.
for name,e,s in [('Operatory softbox',3500,10),('Twin flash left',4330,3.5),('Twin flash right',1280,2.4),('Cool lingual rim',2550,7),('Apical fill',670,7),('Narrow steel reflection',920,2.6)]:
    o=O[name];o.data.energy=e;o.data.size=s
O['Twin flash left'].data.color=(1,.945,.90)
O['Twin flash right'].data.color=(.86,.93,1)
S.world.node_tree.nodes['Background'].inputs[1].default_value=.13
S.view_settings.look='AgX - Medium High Contrast'

cam=S.camera
anchors=json.loads((CACHE/'d2-tests/anchors.json').read_text())
for f in range(930):
    S.frame_set(f)
    # Pull the opening apex into the lower visual field; preserve the match through frame 929.
    if f<=44 or f>=915:
        cam.location.z-=1.42
        cam.keyframe_insert('location',frame=f)
        if str(f) in anchors:
            # hook leader points to the exposed core.
            q=Vector((-2,-1.4,-11.76));im=world_to_camera_view(S,cam,q)
            anchors[str(f)].update(x=round(im.x*540,2),y=round((1-im.y)*960,2))
    if 45<=f<=149:
        axis=cam.rotation_euler.to_quaternion()@Vector((0,0,-1))
        pt=Vector((-.23,-.97,2.27))
        if f>=99:
            cam.location.z-=.81;cam.keyframe_insert('location',frame=f)
            cam.data.lens*=1.085;cam.data.keyframe_insert('lens',frame=f)
            pt=Vector((-2.18,-1.55,-11.75))
            if str(f) in anchors:
                bpy.context.view_layer.update()
                uv=world_to_camera_view(S,cam,Vector((-2.02,-1.18,-10.85)))
                anchors[str(f)].update(x=round(uv.x*540,2),y=round((1-uv.y)*960,2))
        cam.data.dof.focus_distance=(pt-cam.location).dot(axis)
        cam.data.dof.aperture_fstop=.089 if f>=99 else .072
        for prop in ('aperture_fstop','focus_distance'):cam.data.dof.keyframe_insert(prop,frame=f)
    if 290<=f<=344:
        u=np.clip((f-290)/23,0,1);u=float(u*u*(3-2*u))
        if f>=301:pt=frag.location.copy()
        else:pt=Vector((-.98,-.83,2.7))
        axis=cam.rotation_euler.to_quaternion()@Vector((0,0,-1))
        # The working end sits below the caption with space for the trailing strand.
        aim=pt+Vector((.10,.10,-.80))
        desired=aim-axis*70
        cam.location=cam.location.lerp(desired,u*.91)
        rot=cam.rotation_euler.copy();rot.rotate_axis('Z',-.105*u)
        cam.rotation_euler=rot;cam.keyframe_insert('rotation_euler',frame=f)
        cam.data.lens*=1+.70*u
        cam.data.dof.focus_distance=(pt-cam.location).dot(axis)
        cam.data.dof.aperture_fstop=.077
        cam.keyframe_insert('location',frame=f)
        cam.data.keyframe_insert('lens',frame=f)
        for prop in ('aperture_fstop','focus_distance'):cam.data.dof.keyframe_insert(prop,frame=f)
    if 150<=f<=165 or 529<=f<=558:
        axis=cam.rotation_euler.to_quaternion()@Vector((0,0,-1))
        pt=Vector((-.34,-.26,4.15 if f>=529 else 6.7))
        cam.data.dof.focus_distance=(pt-cam.location).dot(axis)
        cam.data.dof.aperture_fstop=.185 if f>=529 else .13
        for prop in ('aperture_fstop','focus_distance'):cam.data.dof.keyframe_insert(prop,frame=f)
(OUT/'anchors.json').write_text(json.dumps(anchors,ensure_ascii=False))
scan_fit=EP/'production/draft3_scan.py'
exec(compile(scan_fit.read_text(),str(scan_fit),'exec'),globals())
import sys
sys.path.insert(0,str(EP/'production'))
from draft3_restoration import finish_restoration
finish_restoration()
from draft3_interventions import interventions
interventions()
from draft3_landmarks import finish_landmarks
finish_landmarks(OUT/'anchors.json')
S.frame_set(0);bpy.context.preferences.filepaths.save_version=0
S.render.use_persistent_data=True
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.getenv('D3_BUILD_OUT',str(EP/'production/rootcanal_draft3.blend')),compress=True)
