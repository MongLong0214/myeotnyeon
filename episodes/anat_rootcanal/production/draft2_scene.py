"""Photographic look pass applied to the registered, fitted draft-one scene."""
import json, math, os, random
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
EP=Path(__file__).resolve().parents[1];CACHE=EP/'production/.cache';TEST=CACHE/'d2-tests'
S=bpy.context.scene;D=bpy.data;O=S.objects
R=random.Random(23456);tau=2*math.pi
S.frame_set(0)
def bs(m):return m.node_tree.nodes.get('Principled BSDF')
def ins(m,**attrs):
    for name,val in attrs.items():
        p=bs(m).inputs[name.replace('_',' ')]
        if p.is_linked:m.node_tree.links.remove(p.links[0])
        p.default_value=val
def N(m,kind):return m.node_tree.nodes.new(kind)
def wire(m,a,b):
    if hasattr(a,'is_output'):m.node_tree.links.new(a,b)
    elif b.type=='RGBA' and isinstance(a,(float,int)):b.default_value=(a,a,a,1)
    else:b.default_value=a
def vec(m,op,a,b):
    n=N(m,'ShaderNodeVectorMath');n.operation=op
    wire(m,a,n.inputs[0]);wire(m,b,n.inputs[1]);return n.outputs[0]
def op(m,opname,a,b=0):
    n=N(m,'ShaderNodeMath');n.operation=opname;wire(m,a,n.inputs[0]);wire(m,b,n.inputs[1]);return n.outputs[0]
def mix(m,f,a,b):
    n=N(m,'ShaderNodeMixRGB')
    for i,v in enumerate((f,a,b)):wire(m,v,n.inputs[i])
    return n.outputs[0]
def ramp(m,x,stops):
    n=N(m,'ShaderNodeValToRGB');c=n.color_ramp;c.interpolation='EASE'
    for i,(p,col) in enumerate(stops):
        e=c.elements[i] if i<2 else c.elements.new(p);e.position=p
        e.color=(*((col,)*3 if isinstance(col,(int,float)) else col),1)
    wire(m,x,n.inputs[0]);return n.outputs[0]
def pos(m):return N(m,'ShaderNodeNewGeometry').outputs['Position']
def comp(m,coord,i):
    n=N(m,'ShaderNodeSeparateXYZ');wire(m,coord,n.inputs[0]);return n.outputs[i]
def noise(m,v,scale,detail=3,dist=.1):
    n=N(m,'ShaderNodeTexNoise');wire(m,v,n.inputs['Vector']);n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail;n.inputs['Distortion'].default_value=dist
    return n.outputs[0]
def bump(m,height,dist,strength,carry=False):
    p=bs(m).inputs['Normal'];n=N(m,'ShaderNodeBump');n.inputs['Distance'].default_value=dist;n.inputs['Strength'].default_value=strength
    if carry and p.is_linked:wire(m,p.links[0].from_socket,n.inputs['Normal'])
    wire(m,height,n.inputs['Height']);wire(m,n.outputs[0],p)
def palette(name,stops,rough,coat,sss,scale,sheen=.2,relief=.023):
    m=D.materials[name];v=pos(m)
    hue=noise(m,v,scale,4,.4);wire(m,ramp(m,hue,stops),bs(m).inputs['Base Color'])
    ins(m,Coat_Weight=coat,Coat_Roughness=sheen,Subsurface_Weight=sss,Subsurface_Scale=.20)
    var=noise(m,v,scale*2.4,2)
    wire(m,ramp(m,var,[(.23,rough*.53),(.77,min(1,rough*1.5))]),bs(m).inputs['Roughness'])
    bump(m,noise(m,v,scale*18,2),relief,.30)
    return m
def color(name,lo,hi,rough,coat,sss,scale=1,**kw):
    return palette(name,[(.22,lo),(.77,hi)],rough,coat,sss,scale,**kw)
def newmat(name,base):
    m=D.materials[base].copy();m.name=name;return m
photo=D.images.load(str(TEST/'dentin-scan.png'),check_existing=True)
def scan(m,v):
    uv=N(m,'ShaderNodeCombineXYZ')
    for idx,axis,off,span in [(0,0,6.6,13.2),(1,2,12.5,21.5)]:
        wire(m,op(m,'DIVIDE',op(m,'ADD',comp(m,v,axis),off),span),uv.inputs[idx])
    img=N(m,'ShaderNodeTexImage');img.image=photo;img.extension='EXTEND';wire(m,uv.outputs[0],img.inputs[0]);return img.outputs[0]
dent=D.materials['Tubular dentin'];iv=D.materials['Hydrated enamel'];car=D.materials['Cavitated dentin']
for m in (dent,car,iv):
    v=pos(m);x=comp(m,v,0);y=comp(m,v,1);z=comp(m,v,2)
    face=op(m,'MINIMUM',1,op(m,'MAXIMUM',0,op(m,'SUBTRACT',1.4,op(m,'MULTIPLY',op(m,'ADD',y,.96),.95))))
    # The adjacent wall and swept carious roof share the same registered mineral colour.
    mineral=scan(m,v)
    if m==iv:
        base=mix(m,.17,mineral,(.52,.49,.35,1))
        normal=N(m,'ShaderNodeNewGeometry').outputs['Normal']
        face=op(m,'MULTIPLY',face,op(m,'MAXIMUM',0,op(m,'MULTIPLY',comp(m,normal,1),-1)))
        color_out=mix(m,op(m,'MULTIPLY',face,.41),(.62,.61,.50,1),base)
    else:
        shift=op(m,'ADD',op(m,'ADD',x,.18),op(m,'MULTIPLY',noise(m,v,1.65,4),.59))
        rad=op(m,'ADD',op(m,'ABSOLUTE',shift),op(m,'MULTIPLY',op(m,'MAXIMUM',0,op(m,'SUBTRACT',4.9,z)),1.24))
        # A broken umber demineralisation front under the darkest occlusal fissure.
        stain=ramp(m,op(m,'DIVIDE',rad,2.28),[(.06,.99),(.43,.89),(.73,.54),(.97,0.)])
        decay=ramp(m,noise(m,v,2.1,4,.54),[(.18,(.012,.004,.002)),(.47,(.048,.018,.006)),(.79,(.20,.082,.020))])
        clean=mix(m,op(m,'ADD',.56,op(m,'MULTIPLY',face,.40)),(.44,.305,.158,1),mineral)
        color_out=mix(m,stain,clean,decay) if m in (dent,car) else clean
    wire(m,color_out,bs(m).inputs['Base Color'])
    ins(m,Coat_Weight=.35 if m!=iv else .49,Coat_Roughness=.16,Subsurface_Weight=.18 if m!=iv else .31,Subsurface_Scale=.31 if m==iv else .19,IOR=1.58 if m!=iv else 1.62)
    if m==iv:ins(m,Transmission_Weight=.18)
    stria=vec(m,'MULTIPLY',v,(1.1,1.6,64))
    saw=noise(m,stria,1.25,2,.32)
    tub=noise(m,vec(m,'MULTIPLY',v,(33,23,2.6)),1,2,.20)
    relief=mix(m,.43,saw,tub)
    bump(m,relief,.038 if m!=iv else .017,.34)
    wire(m,ramp(m,mix(m,.52,relief,noise(m,v,1.33,3)),[(.22,.14),(.76,.36)]),bs(m).inputs['Roughness'])
    wire(m,bs(m).outputs[0],m.node_tree.nodes.get('Material Output').inputs[0])
# Decrease the relief on supporting bone and expose moist vascular marrow in its pores.
bone=palette('Exposed cancellous bone',[(.20,(.25,.099,.061)),(.48,(.53,.31,.19)),(.79,(.74,.59,.38))],.37,.28,.18,1.7)
marrow=palette('Cut marrow',[(.24,(.082,.011,.009)),(.48,(.25,.044,.025)),(.72,(.49,.19,.093))],.25,.42,.22,1.94)
gum=color('Moist attached gingiva',(.14,.018,.022),(.49,.128,.105),.25,.45,.34,.56)
color('Periodontal ligament',(.17,.044,.028),(.40,.155,.080),.31,.35,.19,2)
pulp=palette('Necrotic pulp',[(.16,(.023,.002,.003)),(.43,(.093,.009,.009)),(.69,(.29,.057,.027)),(.84,(.52,.156,.071))],.245,.56,.27,1.22)
pv=pos(pulp);fiber=noise(pulp,vec(pulp,'MULTIPLY',pv,(9,8,1.4)),1.35,3,.6);bump(pulp,fiber,.083,.45,True)
vein=color('Small venule',(.036,.0028,.004),(.15,.014,.012),.20,.44,.20,3)
halo=palette('Inflamed periodontal tissue',[(.20,(.103,.005,.006)),(.46,(.28,.022,.013)),(.73,(.54,.083,.039)),(.90,(.67,.17,.045))],.26,.56,.30,2.7)
pus=palette('Apical exudate',[(.19,(.38,.188,.046)),(.46,(.73,.48,.18)),(.70,(.84,.68,.40)),(.87,(.92,.77,.50))],.20,.65,.39,2.7,sheen=.12,relief=.017)
gp=color('Gutta-percha',(.47,.123,.086),(.68,.284,.175),.38,.24,.105,3.7,relief=.009)
color('Thin sealer',(.51,.38,.26),(.70,.55,.40),.29,.32,.1,4)
rubber=color('Tensioned dental dam',(.016,.18,.126),(.039,.34,.252),.32,.36,.14,.42,relief=.015)
cer=color('Glazed ceramic',(.52,.44,.29),(.78,.72,.52),.19,.60,.22,.64,relief=.009);ins(cer,Transmission_Weight=.14,Subsurface_Scale=.31)
for name in ['Satin instrument steel','Polished flute edge']:
    m=D.materials[name];v=pos(m);scuff=noise(m,vec(m,'MULTIPLY',v,(28,33,2)),1.8,2,.18)
    wire(m,ramp(m,scuff,[(.22,.145 if name.startswith('Satin') else .094),(.66,.31 if name.startswith('Satin') else .23),(.8,.41)]),bs(m).inputs['Roughness'])
    bump(m,scuff,.007,.23)
    for socket in bs(m).inputs:
        if socket.name.startswith('Anisotrop') and socket.type=='VALUE' and 'Rotation' not in socket.name:socket.default_value=.43;break
water=D.materials['Irrigant meniscus'];ins(water,Base_Color=(.86,.965,.94,1),Roughness=.07,Coat_Weight=.15,Transmission_Weight=.97,IOR=1.333)
def visible(o,ranges):
    keys={0:False}
    for a,b in ranges:keys[a]=True;keys[b+1]=False
    for f,v in sorted(keys.items()):
        for prop in ('hide_render','hide_viewport'):
            setattr(o,prop,not v);o.keyframe_insert(prop,frame=f)
def key(o,path,f,v):
    setattr(o,path,v);o.keyframe_insert(path,frame=f)
def ball(name,xyz,scale,mat,dist=.0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28,ring_count=16,location=xyz)
    o=bpy.context.object;o.name=name;o.scale=scale;o.data.materials.append(mat)
    seed=R.uniform(0,8)
    for v in o.data.vertices:
        x,y,z=v.co
        v.co*=1+dist*(.55*math.sin(x*5.2+z*3.3+seed)*math.cos(y*8-z)+.3*math.sin(x*7-z*5+seed)+.15*math.sin(z*11+y*4))
    for p in o.data.polygons:p.use_smooth=True
    return o
def strand(name,pts,radii,mat,windows=None):
    cu=D.curves.new(name,'CURVE');cu.dimensions='3D';cu.resolution_u=3;cu.bevel_resolution=2;cu.bevel_depth=1;cu.use_fill_caps=True
    s=cu.splines.new('BEZIER');s.bezier_points.add(len(pts)-1)
    for b,p,r in zip(s.bezier_points,pts,radii):
        b.co=p;b.radius=r;b.handle_left_type=b.handle_right_type='AUTO'
    o=D.objects.new(name,cu);S.collection.objects.link(o);cu.materials.append(mat)
    if windows:visible(o,windows)
    return o
from mathutils.bvhtree import BVHTree
surface_trees={}
def surface_tree(obj):
    if obj.name not in surface_trees:
        surface_trees[obj.name]=BVHTree.FromPolygons([v.co.copy() for v in obj.data.vertices],[p.vertices[:] for p in obj.data.polygons])
    return surface_trees[obj.name]
def intersect(obj,x,z):
    loc,_,_,_=surface_tree(obj).ray_cast((x,-18,z),(0,1,0))
    return loc.y if loc is not None else None
# Fragmented craze lines on the mineralised cut; follow the actual surface on every point.
body=O['M1 • patent canal section'];enamel=O['M1 • enamel mantle']
crack=newmat('Oxide in craze line','Periodontal ligament');ins(crack,Base_Color=(.145,.085,.037,1),Roughness=.46)
for j,(x,z,dx,dz,length) in enumerate([(-4.25,7.2,.36,-.92,3.15),(3.65,6.48,-.52,-.79,2.05),(-2.0,7.45,-.14,-.95,1.72),(-4.55,-2.4,.30,-.97,2.9),(4.15,-3.83,-.56,-.86,1.67),(2.7,7.05,.52,-.81,1.17)]):
    pts=[]
    for i in range(20):
        u=i/19;xx=x+dx*u*length+.037*math.sin(16*u+j)+.027*math.sin(29*u);zz=z+dz*u*length
        ys=[y for ob in (body,enamel) if (y:=intersect(ob,xx,zz)) is not None]
        if ys:pts.append((xx,min(ys)-.005,zz))
    if len(pts)>3:strand('Hairline mineral stain',pts,[.003+.011*(math.sin(i/(len(pts)-1)*math.pi)**.7) for i in range(len(pts))],crack,[(0,749),(915,929)])
# Vascular arbor on exposed tissue. Keep each branch clipped to its tissue surface.
dead=O['Infected chamber and residual canal contents']
for j in range(21):
    sign=(-1)**j;startx=R.uniform(-1.25,1.1);startz=R.uniform(.9,2.42);pts=[]
    for i in range(11):
        u=i/10;xx=startx+sign*(.48+.54*math.sin(.7*j)**2)*u+.073*math.sin(6*u+j);zz=startz+.95*u+.17*math.sin(4*u+j)
        yy=intersect(dead,xx,zz)
        if yy is not None:pts.append((xx,yy-.011,zz))
    if len(pts)>2:strand('Pulp microvessel',pts,np.linspace(R.uniform(.016,.036),.004,len(pts)),vein,[(0,310),(915,929)])
# Thin blood film after access, with a pooled rim on the inside wall. Withdrawal clears the pool.
blood=newmat('Chamber blood film','Small venule')
ins(blood,Base_Color=(.123,.0037,.0047,1),Roughness=.135,Coat_Weight=.66,Coat_Roughness=.09,Subsurface_Weight=.17)
pool=ball('Blood at opened chamber wall',(-.31,-.55,2.86),(1.77,.59,.62),blood,.18)
visible(pool,[(224,329)])
for f,sc in [(224,(.17,.11,.09)),(240,(1.65,.59,.56)),(267,(1.74,.59,.62)),(309,(1.61,.57,.53)),(323,(.61,.29,.20)),(329,(.19,.13,.07))]:key(pool,'scale',f,sc)
# Make the extracted remnant tapered, irregular and ropy as in the broach photograph.
rem=O['Short attached pulp remnant']
for v in rem.data.vertices:
    h=(v.co.z+1)*.5
    v.co.x=v.co.x*(.23+.57*math.sin(math.pi*h)**2)+.23*math.sin(5*h)
    v.co.y*=.72;v.co.z*=1.45
for j in range(6):
    pts=[(.15*math.sin(i*.51+j)+.045*j,.1*math.cos(i*.63+j),-1.21-i*.20) for i in range(9)]
    o=strand('Torn wet pulp fibril',pts,np.linspace(.065,.010,9),pulp,[(303,341)]);o.parent=rem
# Replace the beaded surface with a cohesive, asymmetric meniscus and a lobed vascular wall.
pocket=next(o for o in O if o.name.startswith('Periapical abscess •'));wall=O['Inflamed tissue at mesial foramen']
for o in list(O):
    if o.name.startswith('Exudate lobule'):D.objects.remove(o,do_unlink=True)
pocket.location=(-2.03,-1.24,-11.90);pocket.rotation_euler.y=-.23
for v in pocket.data.vertices:
    x,y,z=v.co;v.co.x+=.13*z*z-.07;v.co.y+=.22*x*z;v.co.z+=.13*x-.10*x*x+.06*math.sin(3*x+4*y)
for j in range(32):
    a=R.uniform(0,tau);rad=R.uniform(.80,1.0);x=math.cos(a)*rad;z=math.sin(a)*rad
    w=R.uniform(.045,.18)
    o=ball('Congested lesion border',(-1.98+1.54*x,-1.36-.24*(1-rad),-11.81+1.20*z),(w*1.54,w*.59,w*.86),halo,.23)
for j in range(11):
    a=R.uniform(0,tau);r=R.uniform(.68,.97);x=math.cos(a)*r;z=math.sin(a)*r
    # Thin wrinkling where the pus adheres to the wall rather than a pile of spheres.
    pts=[(x*(.93+.07*i/5)+.038*math.sin(i*.8+a),-.92*math.sqrt(max(.02,1-x*x-z*z))-.025,z+(i-2.5)*.035) for i in range(6)]
    o=strand('Folds in exudate',pts,np.linspace(.025,.006,6),pus);o.parent=pocket
for f in list(range(0,151))+list(range(915,930)):
    t=(f-930 if f>=915 else f)/30
    wave=.64*math.sin(tau*1.14*t-.37)+.25*math.sin(tau*2.28*t-1.15)
    acc=math.exp(-max(0,t-1.45)*1.9);amp=.095*acc
    key(pocket,'scale',f,(1.38*(1+amp*wave),.70*(1+1.86*amp*wave),1.02*(1+1.28*amp*wave)))
    key(wall,'scale',f,(1.83*(1+.023*wave*acc),1.22*(1+.038*wave*acc),1.46*(1+.030*wave*acc)))
# Reflux on the open chamber floor. Several thin annular bubbles form and move with the wash.
fluid=ball('Curved chamber meniscus',(-.60,-.36,1.68),(1.57,.69,.29),water,.10)
visible(fluid,[(523,565)])
for f,s in [(523,.03),(536,.82),(548,1),(555,.83),(565,.02)]:key(fluid,'scale',f,(1.57*s,.69*s,.29*s))
for j in range(19):
    f=525+j%13;end=551+j%12;u=R.uniform(-1.45,.76);y=R.uniform(-.81,-.03);r=R.uniform(.035,.115)
    bpy.ops.mesh.primitive_torus_add(major_segments=20,minor_segments=8,major_radius=r,minor_radius=r*.14,location=(u,y,1.92))
    o=bpy.context.object;o.name='Reflux bubble rim';o.data.materials.append(water);visible(o,[(f,end)])
    for i,sc in [(f,.04),(f+4,1),(end-2,.9),(end,.10)]:key(o,'scale',i,(sc,sc,.48*sc));key(o,'location',i,(u+.013*(i-f),y,1.86+.055*math.sin(j+i*.13)))
# Real tension creases radiate away from the fenestration while its seated margin stays fixed.
dam=O['Fenestrated green rubber dam • section']
for v in dam.data.vertices:
    x,y,z=v.co;r=math.hypot(x,y);a=math.atan2(y,x);u=max(0,min(1,(r-5.5)/9.5))
    dz=(.47*math.sin(17*a+1.9*u)+.22*math.sin(28*a-2.5*u)+.09*math.sin(42*a))*math.sin(math.pi*u)**.8
    v.co.z+=dz
sub=dam.modifiers.new('Rounded tension folds','SUBSURF');sub.levels=1;sub.render_levels=1
# Through-holes in the measured clamp wings, replacing the dark painted recesses.
for suf in ('','.001'):
    wing=O['Perforated clamp wing'+suf];fake=O['Clamp forceps perforation'+suf]
    hole=wing.matrix_world.inverted()@fake.matrix_world.translation
    bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=.27,depth=2,location=fake.matrix_world.translation)
    cutter=bpy.context.object;mod=wing.modifiers.new('Forceps aperture','BOOLEAN');mod.operation='DIFFERENCE';mod.object=cutter
    bpy.context.view_layer.objects.active=wing;bpy.ops.object.modifier_apply(modifier=mod.name)
    D.objects.remove(cutter,do_unlink=True);D.objects.remove(fake,do_unlink=True)
# Re-profile the existing animated rings at nominal dimensions. Each absolute pose keeps its centreline.
# Steel hand file ISO 25/.02 and NiTi rotary ISO 25/.04. 16 mm of active cutting length.
niti=newmat('Machined nickel–titanium','Satin instrument steel');ins(niti,Base_Color=(.58,.56,.48,1),Metallic=.96)
red=color('Cobalt file handle',(.30,.008,.007),(.67,.026,.015),.33,.28,.09,3.2)
for ob in O:
    if not ob.name.startswith(('Hand K-file','Rotary file •')):continue
    hand=ob.name.startswith('Hand');taper=.02 if hand else .04
    if not hand:ob.data.materials[0]=niti
    def resize(points):
        ar=np.empty(len(points)*3,'f');points.foreach_get('co',ar);v=ar.reshape(-1,12,3);c=v.mean(axis=1,keepdims=True)
        h=(c[:,0,2]-c[0,0,2]).copy();theta=np.arange(12)*tau/12
        taper_r=(.25+taper*np.minimum(h,16))*.5;taper_r[0]=.029
        shape=(.73+.27*np.cos((4 if hand else 3)*theta))
        turn=(h*6.15 if hand else (h*4.1-.046*h*h))
        profile=1+(shape[None,:]-1)*np.clip((16.25-h)/.36,0,1)[:,None]
        r=taper_r[:,None]*profile;ang=turn[:,None]+theta[None,:]
        v[:,:,0]=c[:,:,0]+r*np.cos(ang);v[:,:,1]=c[:,:,1]+r*np.sin(ang)
        points.foreach_set('co',v.ravel())
    resize(ob.data.vertices)
    for k in ob.data.shape_keys.key_blocks:resize(k.data)
    for p in ob.data.polygons:
        if p.index>=len(ob.data.polygons)-2:continue
        ring,side=divmod(p.index,12);p.material_index=int(side%(3 if hand else 4)==0 and ring<117)
# Keep a yellow size-20 broach handle distinct from the red size-25 K-file.
for o in O:
    if o.name=='Ribbed hand-file grip':o.data.materials[0]=D.materials['Silicone working stop']
# Use the photographed mucosal texture on the defocused buccal wall. Reinstate buccal gingiva for exterior views.
oral=color('Defocused oral lining',(.033,.005,.008),(.145,.023,.027),.27,.36,.27,.22,relief=.07)
assets=EP.parent/'anat_wisdom/astra_surgery/assets'
tex=N(oral,'ShaderNodeTexImage');tex.image=D.images.load(str(assets/'clinical_lining.png'),check_existing=True)
tex.projection='BOX';tex.projection_blend=.25
wire(oral,vec(oral,'MULTIPLY',pos(oral),(.053,.09,.10)),tex.inputs[0])
wire(oral,mix(oral,.30,bs(oral).inputs['Base Color'].links[0].from_socket,tex.outputs[0]),bs(oral).inputs['Base Color'])
O['Buccal background fold'].scale=(86,13,34);O['Posterior fold'].location=(15,41,26)
if (TEST/'external-gum.npz').exists():
    dat=np.load(TEST/'external-gum.npz');mesh=D.meshes.new('DBCLS intact gingival margin');mesh.from_pydata(dat['v'].tolist(),[],dat['f'].tolist());mesh.update()
    outer=D.objects.new('Restored exterior • buccal gingiva',mesh);S.collection.objects.link(outer);mesh.materials.append(gum)
    for p in mesh.polygons:p.use_smooth=True
    visible(outer,[(868,914)])
# Calcified cervical flecks and adherent tissue occur on the side wall of the root.
calc=newmat('Cervical deposit','Tubular dentin')
ins(calc,Base_Color=(.34,.21,.096,1),Roughness=.49,Coat_Weight=.11,Transmission_Weight=0)
for sign in (-1,1):
    for j in range(24):
        z=R.uniform(-1.15,1.53);y=R.uniform(-.64,1.32);hit,p,n,idx=body.ray_cast((sign*12,y,z),(-sign,0,0))
        if not hit:continue
        o=ball('Cervical calculus island',p,(R.uniform(.04,.12),R.uniform(.06,.24),R.uniform(.05,.19)),calc,.40)
        visible(o,[(0,749),(915,929)])
for stage in ('draft2_refine.py','draft2_isolation.py'):
    refine=EP/'production'/stage
    exec(compile(refine.read_text(),str(refine),'exec'),globals())
# Narrow paired flash heads give curved, asymmetric highlights. Reduce veiling ambient fill.
S.world.node_tree.nodes['Background'].inputs[1].default_value=.16
for name,energy,size in [('Operatory softbox',5700,11),('Cool lingual rim',2700,6),('Narrow steel reflection',1050,2.3),('Apical fill',780,9)]:
    l=O[name].data;l.energy=energy;l.size=size
O['Apical fill'].data.color=(1,.89,.80)
def light(name,loc,energy,sx,sy,tgt,color):
    l=D.lights.new(name,'AREA');l.shape='RECTANGLE';l.size=sx;l.size_y=sy;l.energy=energy;l.color=color
    o=D.objects.new(name,l);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(tgt)-o.location).to_track_quat('-Z','Y').to_euler();return o
light('Twin flash left',(-8,-19,7),3100,3.6,7,(0,-.5,0),(1,.965,.90))
light('Twin flash right',(11,-14,4),1700,2.8,4.7,(0,0,0),(.90,.95,1))
S.view_settings.look='AgX - Medium High Contrast'
# Frame by frame poses keep the 30 fps tool and reveal clock. Millimetres are scene units.
# Entries: frame, vertical field mm, horizontal/vertical aim, azimuth, elevation, focus Y.
poses=np.array([
 (0,34.8,-.03,1.85,-.13,.13,-1),(44,32.7,-.22,1.5,-.074,.17,-1.12),
 (45,21.6,-.1,4.5,-.09,.25,-1.0),(74,18.7,-.25,4.26,-.047,.228,-.97),(98,18.2,-.40,3.22,.018,.16,-.95),
 (99,18.6,-1.32,-6.35,-.065,.087,-1.20),(125,15.2,-1.78,-8.24,-.102,.11,-1.73),(149,15.8,-1.57,-7.76,-.087,.142,-1.55),
 (150,28.7,.1,5.65,-.23,1.22,.30),(165,26.7,.05,5.5,-.18,1.24,.0),(166,22.2,-.1,5.6,-.12,.84,-.1),(169,21.4,-.07,5.61,-.116,.80,-.2),(205,19.5,-.22,5.34,-.092,.64,-.65),(254,19.6,-.08,4.75,-.05,.40,-.74),
 (255,20,-.22,4.28,-.07,.39,-.84),(302,18.3,-.41,4.42,-.043,.36,-.90),(325,18.9,-.47,6.82,-.022,.32,-.84),(344,22,-.44,6.81,-.06,.27,-.72),
 (345,31.7,-.46,1.50,-.09,.19,-.91),(391,29.8,-.66,.36,-.108,.144,-.96),(409,31,-.57,.81,-.075,.167,-.91),
 (410,25.7,-.48,.84,.09,.23,-.60),(447,24.1,-.61,-.49,.115,.18,-.57),(462,25.5,-.24,.92,.08,.24,-.66),
 (463,26.2,.78,.9,-.085,.18,-.76),(496,24.7,1.14,.18,-.071,.19,-.91),(509,25.3,.77,.82,-.075,.22,-.83),
 (510,20.1,-.37,3.48,-.10,.39,-.73),(528,18.7,-.4,2.87,-.07,.41,-.78),(529,23.5,-.24,5.70,-.19,1.23,-.59),(547,22.2,-.35,5.54,-.23,1.27,-.56),(558,22.6,-.36,5.49,-.25,1.24,-.59),(559,18.2,-.4,2.68,-.03,.42,-.77),(568,17.7,-.37,2.62,-.039,.40,-.80),(584,22,-.39,3.1,.015,.29,-.73),
 (585,27.5,-.61,.48,-.074,.18,-.90),(614,25.7,-.64,-.12,-.078,.14,-.91),(650,24.8,.33,.24,.038,.17,-.83),(692,25.5,.35,.59,.067,.19,-.92),
 (693,24,.17,3.0,.045,.24,-.83),(749,19.8,.04,4.56,.023,.31,-.59),
 (750,22.8,.03,6.73,-.084,.34,-.18),(786,20.4,.15,6.38,-.09,.32,-.45),(812,19.5,.15,5.74,-.068,.35,-.45),(863,20.7,.12,5.49,-.015,.37,-.42),
 (864,20.7,.12,5.49,-.015,.37,-.42),(884,21.8,.16,5.76,.17,.48,-2.84),(914,23.4,.14,5.91,.28,.53,-3.04),
 (915,35.5,.08,2.04,-.14,.12,-1),(929,34.846,-.025,1.862,-.131,.129,-1)])
cam=S.camera
cam.animation_data_clear();cam.data.animation_data_clear()
cam.data.dof.use_dof=True;cam.data.dof.aperture_blades=9
# A camera at 1 BU/mm uses a scaled aperture to reproduce a macro lens entrance pupil.
f_stop=float(os.environ.get('D2_IRIS','.044'))
can=np.load(CACHE/'canals.npz')
def pathpt(i,z):return (np.interp(z,can['z'],can['x'][i]),np.interp(z,can['z'],can['y'][i]),z)
old=json.loads((CACHE/'anchors.json').read_text());anchors={}
# Fix label anchors to physical landmarks and project them from the revised camera.
for f in range(930):
    h,x,z,ang,el,fy=[np.interp(f,poses[:,0],col) for col in poses.T[1:]]
    t=f*tau/930;hand_x=.042*math.sin(37*t+.23)+.012*math.sin(94*t+1.2);hand_z=.032*math.sin(29*t-.23)+.012*math.sin(85*t+1.4)
    in_mouth=150<=f<=165 or 529<=f<=558
    aim=Vector((x+hand_x,1.42 if in_mouth else -.31,z+hand_z));ang+=.00095*math.sin(19*t);el+=.00125*math.sin(27*t+.97)
    direction=Vector((math.sin(ang)*math.cos(el),-math.cos(ang)*math.cos(el),math.sin(el)));dist=70
    cam.location=aim+dist*direction;rot=(-direction).to_track_quat('-Z','Y').to_euler();rot.rotate_axis('Z',.0018*math.sin(15*t+.36));cam.rotation_euler=rot
    focus=dist+(fy+.31)*math.cos(el)  # focus falls toward the front surface as Y decreases
    # Place the focus plane at the action's elevation, independent of caption headroom.
    offset=np.interp(f,[0,44,45,98,99,149,150,254,255,344,345,509,510,584,585,749,750,863,864,914,915,929],
        [0,0,.4,.4,.22,.35,1.6,1.0,.8,1.1,.5,.5,.72,.72,.2,.3,.4,.50,.10,.10,0,0])
    focus+=offset+.044*math.sin(33*t)
    if in_mouth:focus=dist+(2.22 if f>=529 else -.88)+.05*math.sin(33*t)
    # Small change in angle of view with helicoid extension.
    lens=32*dist/h*(1+(dist-focus)*.0019)
    for prop in ('location','rotation_euler'):cam.keyframe_insert(prop,frame=f)
    key(cam.data,'lens',f,lens);key(cam.data.dof,'focus_distance',f,focus)
    key(cam.data.dof,'aperture_fstop',f,f_stop*(1.25 if f<45 or f>=915 else 1))
    if str(f) not in old:continue
    S.frame_set(f);a=old[str(f)].copy();label=a['label']
    if label=='치근단 농양':pt=(-2.13,-1.87,-11.86)
    elif label=='치수강':pt=(-.30,-1.04,2.35)
    elif label=='뿌리 끝':pt=(-2.04,-1.28,-10.85)
    elif label=='러버댐':pt=tuple(full_dam.data.vertices[156*4+109].co) if f<=165 else tuple(dam.data.vertices[109*2+71].co)
    elif label=='근관 파일':
        ob=O['Hand K-file • mesial buccal'].evaluated_get(bpy.context.evaluated_depsgraph_get());pt=ob.matrix_world@ob.data.vertices[22*12+9].co
    elif label=='세척액':pt=(-.73,-.44,3.27) if in_mouth else pathpt(0,-.65)
    elif label=='충전된 근관':pt=pathpt(2,-2.9)
    else:
        crown=O['Ceramic crown in section'];pt=crown.matrix_world@Vector((3.55,-1.11,2.55))
    v=world_to_camera_view(S,cam,Vector(pt));a.update(x=round(540*v.x,2),y=round(960*(1-v.y),2));anchors[str(f)]=a
(TEST/'anchors.json').write_text(json.dumps(anchors,ensure_ascii=False))
S.frame_set(0);S.cycles.max_bounces=6;S.cycles.diffuse_bounces=2;S.cycles.transmission_bounces=4
S.cycles.sample_clamp_indirect=3
D.images['dentin-scan.png'].pack()
bpy.ops.file.pack_all();bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(EP/'production/rootcanal_draft2.blend'),compress=True)
