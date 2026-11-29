"""Two occlusal inserts share the registered tooth, dam seat, clamp and tool animation."""
insert_windows=[(150,165),(529,558)]
front=import_surface('Buccal crown • before access',sec/'buccal-intact.npz',uncut,[(150,165)],True)
buccal=import_surface('Buccal crown • irrigated',sec/'buccal-access.npz',healthy,[(529,558)],True)
def nearest_y(x,z,sign):
    ob=front if sign<0 else disease_geo
    hit,_,_,_=surface_tree(ob).ray_cast((x,sign*18,z),(0,-sign,0))
    if hit is None:raise ValueError(('Missing clamp seat',x,z,sign))
    return hit.y
def make_mesh(name,v,faces,mat,windows,tool=False):
    me=D.meshes.new(name);me.from_pydata(v,[],faces);me.update()
    ob=D.objects.new(name,me);S.collection.objects.link(ob);me.materials.append(mat)
    for p in me.polygons:p.use_smooth=True
    if tool:ob['instrument']=True
    visible(ob,windows);return ob
# These two wings seat buccolingually. This orientation leaves the mesial and distal contacts clear.
for ob in list(O):
    if ob.name.startswith(('Clamp jaw','Perforated clamp wing','Spring clamp bow')):D.objects.remove(ob,do_unlink=True)
steel=D.materials['Satin instrument steel'];rig=O['Dental dam assembly']
seats={}
for sign in (1,-1):
    windows=[(150,749)] if sign==1 else insert_windows
    # In the reference photograph the aperture is 0.14 of the eye-to-eye span.
    # Sweep an annular stamped wing between its circular eye and four jaw/wing corners.
    xc=.26;zc=4.42;yc=nearest_y(xc,zc,sign)
    cy=yc+sign*1.07;rr=.51;nv=64
    inner=[];outer=[]
    for j in range(nv):
        a=tau*j/nv;ca,sa=math.cos(a),math.sin(a)
        local_x=xc+2.46*math.copysign(abs(ca)**.68,ca)
        row=(1+math.copysign(abs(sa)**.78,sa))*.5
        tooth_y=nearest_y(local_x,zc,sign)
        foot=.028+.17*(1-abs(ca))**2
        y=tooth_y+sign*(foot+row*(1.67+.25*(1-ca)))
        outer.append((local_x,y,zc+.14*row+.14*math.cos(a*2+.5)))
        inner.append((xc+rr*ca,cy+sign*rr*sa,zc+.20))
    vs=[]
    for dz in (-.085,.085):
        for ring in (inner,outer):
            vs.extend([(xx,yy,zz+dz) for xx,yy,zz in ring])
    fs=[]
    for j in range(nv):
        k=(j+1)%nv
        for a,b in ((0,nv),(nv,3*nv),(3*nv,2*nv),(2*nv,0)):fs.append((a+j,b+j,b+k,a+k))
    w=make_mesh('Stamped clamp wing '+str(sign),vs,fs,steel,windows,True);w.parent=rig
    bev=w.modifiers.new('Rounded pressed edge','BEVEL');bev.width=.055;bev.segments=3
    # Use an analytical side contact so the bow ends in the same wing on every pose.
    seats[sign]=np.array([2.33,nearest_y(2.33,zc,sign)+sign*.93,zc+.29])
a=seats[-1];b=seats[1]
span=np.linalg.norm(b-a)
def bridge_point(u):
    q=a*(1-u)+b*u
    q[0]+=2.59*math.sin(math.pi*u);q[2]+=4.39*math.sin(math.pi*u)**.81
    return q
for side,us,win in [('buccal',np.linspace(0,.432,45),insert_windows),('lingual',np.linspace(.432,1,55),[(150,749)])]:
    pts=np.stack([bridge_point(u) for u in us]);vs=[];fs=[];nr=12
    for j,p in enumerate(pts):
        tangent=pts[min(j+1,len(pts)-1)]-pts[max(j-1,0)];tangent/=np.linalg.norm(tangent)
        axis=np.cross(tangent,[1,0,0]);axis/=np.linalg.norm(axis);binormal=np.cross(tangent,axis)
        # 14 px band on 185 px centre span, stamped from narrow polished steel.
        for k in range(nr):
            th=tau*k/nr
            vs.append(tuple(p+axis*.13*np.sign(math.cos(th))*abs(math.cos(th))**.53+binormal*(span*.042)*np.sign(math.sin(th))*abs(math.sin(th))**.53))
        if j:
            for k in range(nr):fs.append(((j-1)*nr+k,(j-1)*nr+(k+1)%nr,j*nr+(k+1)%nr,j*nr+k))
    fs.extend([tuple(range(nr-1,-1,-1)),tuple(range((len(pts)-1)*nr,len(pts)*nr))])
    ob=make_mesh('Stamped clamp bow '+side,vs,fs,steel,win,True);ob.parent=rig
forceps=O['Clamp check forceps beak'];forceps.animation_data_clear()
for f,h in [(150,.73),(152,.015),(155,.13),(164,6.4)]:
    key(forceps,'location',f,(xc,nearest_y(xc,zc,1)+1.07,zc+.31+h))
visible(forceps,[(150,164)])
# The full drape is visible only when looking into the crown. Fold directions correspond to
# pull around the aperture in the clinical isolation photograph; fit to neighboring occlusal heights.
visible(dam,[(166,528),(559,749)])
for name in ('Rolled dam margin','Dental dam wire frame'):
    visible(O[name],[(166,528),(559,749)])
na=156;nr=25;vs=[];fs=[]
neighbors=[O['P2 • registered neighbor'],O['M2 • registered neighbor']]
for j in range(nr):
    u=j/(nr-1)
    for i in range(na):
        angle=tau*i/na;c,s=math.cos(angle),math.sin(angle)
        hits=[pt for ob in (front,disease_geo) if (pt:=surface_tree(ob).ray_cast((14*c,14*s,3.89),(-c,-s,0))[0]) is not None]
        r0=max((v.x*c+v.y*s for v in hits),default=5.4)
        rad=r0+(23-r0)*u;xx=rad*c;yy=rad*s;rel=1-math.exp(-u*15)
        zz=3.9+rel*(.65+.65*abs(s))+1.68*u+.46*math.sin(6*angle+.5)*u
        roof=max([3.58]+[q.z+.19 for ob in neighbors if (q:=surface_tree(ob).ray_cast((xx,yy,20),(0,0,-1))[0]) is not None])
        zz=max(zz,roof);atten=math.sin(math.pi*min(1,u/.88))**.75
        zz+=atten*(.43*math.sin(13*angle-2*u)+.25*math.sin(19*angle+2.6*u)+.13*math.sin(33*angle+u))
        # Stretch around, then under, the two clamp wings.
        for sign in (-1,1):
            wt=math.exp(-((xx-.25)/3.25)**4-((yy-(nearest_y(.25,zc,sign)+1.0*sign))/1.52)**4)
            zz=zz*(1-wt)+(zc-.31)*wt
        bounds=[q.z+.36 for ob in neighbors for dx,dy in ((0,0),(.32,0),(-.32,0),(0,.32),(0,-.32)) if (q:=surface_tree(ob).ray_cast((xx+dx,yy+dy,20),(0,0,-1))[0]) is not None]
        if bounds:zz=max(zz,max(bounds))
        vs.append((xx,yy,zz))
        if j:k=j*na+i;l=j*na+(i+1)%na;fs.append((k-na,l-na,l,k))
full_dam=make_mesh('Occlusal rubber dam',vs,fs,rubber,insert_windows);full_dam.parent=rig
mod=full_dam.modifiers.new('Smooth stretched sheet','SUBSURF');mod.render_levels=1
mod=full_dam.modifiers.new('Dental dam gauge','SOLIDIFY');mod.thickness=.13
# Meniscus with a scalloped contact line at the irregular wall, and a few clear surface bubbles.
pooltop=ball('Occlusal wash surface',(-.25,-.36,3.10),(1.74,1.41,.27),water,.115)
visible(pooltop,[(529,558)])
for f,k in [(529,.75),(539,1),(548,.98),(558,.69)]:key(pooltop,'scale',f,(1.74*k,1.41*k,.24*k))
for j in range(12):
    a=R.uniform(0,tau);r=R.uniform(.20,.89);x0=-.25+1.64*r*math.cos(a);y0=-.36+1.3*r*math.sin(a);z0=3.10+.24*math.sqrt(1-r*r);rad=R.uniform(.042,.139)
    ob=ball('Entrained surface bubble',(x0,y0,z0),(rad,rad,rad*.53),water)
    start=529+j%5;stop=558-j%4;visible(ob,[(start,stop)])
    for f,k in [(start,.35),(start+4,1),(stop-3,.96),(stop,.20)]:key(ob,'scale',f,(rad*k,rad*k,rad*.53*k));key(ob,'location',f,(x0+(f-start)*.009,y0,z0+.035*math.sin(.23*f+j)))
# The clinical crown catchlight crosses a network of shallow occlusal fissures. A small, physical
# depression affects the reflection; a subtle intrinsic stain remains at the base of the groove.
grooves=[[(-3.35,-.40),(-2.25,-.16),(-1.15,.10),(-.10,-.13),(1.12,.10),(2.24,.29),(3.16,.11)],
 [(-1.4,.04),(-1.74,.76),(-2.12,1.7)],[(-.42,-.1),(-.68,-1.02),(-.42,-1.91)],
 [(1.16,.1),(1.66,-.68),(2.35,-1.31)],[(1.97,.25),(2.18,1.10),(2.03,1.73)]]
for ob in (O['Ceramic crown in section'],O['Restored exterior • crown_full']):
    me=ob.data;v=np.array([p.co[:] for p in me.vertices]);p=v[:,:2]
    nearest=np.full(len(v),30.)
    for line in grooves:
        for a,b in zip(line,line[1:]):
            a=np.array(a);d=np.array(b)-a;t=np.clip((p-a)@d/(d@d),0,1)
            nearest=np.minimum(nearest,np.linalg.norm(p-a-t[:,None]*d,axis=1))
    mask=np.clip((v[:,2]-5.80)/.84,0,1);v[:,2]-=.28*np.exp(-(nearest/.38)**2)*mask
    me.vertices.foreach_set('co',v.astype('f').ravel());me.update()
    at=me.attributes.new('Fissure glaze','FLOAT','POINT');at.data.foreach_set('value',(np.exp(-(nearest/.15)**2)*mask).astype('f'))
n=N(cer,'ShaderNodeAttribute');n.attribute_name='Fissure glaze';oldcolor=bs(cer).inputs['Base Color'].links[0].from_socket
wire(cer,mix(cer,op(cer,'MULTIPLY',n.outputs['Fac'],.47),oldcolor,(.24,.142,.053,1)),bs(cer).inputs['Base Color'])
# Outer flash exposures use one unbroken surface. Remove the cut face everywhere inside
# the dam in these two views and confine decay to the physical occlusal pit.
visible(disease_geo,[(0,149),(915,929)]);visible(open_geo,[(242,528),(559,749)])
for o in list(O):
    if o.name=='Section • bur sweep 165':D.objects.remove(o,do_unlink=True)
outer_mat=newmat('Operative enamel and dentin','Hydrated enamel')
v=pos(outer_mat);X=comp(outer_mat,v,0);Y=comp(outer_mat,v,1);Z=comp(outer_mat,v,2)
k=noise(outer_mat,v,1.22,3,.23)
attr=N(outer_mat,'ShaderNodeAttribute');attr.attribute_name='Enamel thickness';ew=attr.outputs['Fac']
body_col=ramp(outer_mat,k,[(.19,(.30,.168,.066)),(.80,(.55,.38,.20))])
coat_col=ramp(outer_mat,k,[(.19,(.42,.371,.246)),(.80,(.68,.63,.48))])
dentclr=mix(outer_mat,ew,body_col,coat_col)
wire(outer_mat,dentclr,bs(outer_mat).inputs['Base Color']);ins(outer_mat,Coat_Weight=.32,Coat_Roughness=.16,Roughness=.265)
buccal.data.materials[0]=outer_mat
dark_outer=outer_mat.copy();dark_outer.name='Operative cavitated crown'
v=pos(dark_outer);x0=op(dark_outer,'ADD',comp(dark_outer,v,0),.4);y0=op(dark_outer,'ADD',comp(dark_outer,v,1),.75)
dist=op(dark_outer,'SQRT',op(dark_outer,'ADD',op(dark_outer,'MULTIPLY',x0,x0),op(dark_outer,'MULTIPLY',y0,y0)))
factor=ramp(dark_outer,op(dark_outer,'DIVIDE',op(dark_outer,'ADD',dist,op(dark_outer,'MULTIPLY',noise(dark_outer,v,2.9),.50)),2.35),[(.17,1.),(.50,.94),(.71,.36),(.96,0.)])
col=bs(dark_outer).inputs['Base Color'].links[0].from_socket
wire(dark_outer,mix(dark_outer,factor,col,(.038,.014,.0036,1)),bs(dark_outer).inputs['Base Color']);front.data.materials[0]=dark_outer
# Overhead cuts do not expose the inner pulp or the illustrative cut-surface fissures.
visible(dead,[(0,149),(166,310),(915,929)])
for o in O:
    if o.name.startswith('Intrachamber venule'):visible(o,[(0,149),(166,310),(915,929)])
    if o.name.startswith('Fine mineral fissure'):visible(o,[(0,149),(166,528),(559,749),(915,929)])
# In a macro flash exposure the far buccal wall falls towards black and its highlights
# defocus; the cut dentin remains the brightest broad area in the wide framing.
O['Buccal background fold'].location.y=55
O['Buccal background fold'].scale=(98,12,51)
O['Posterior fold'].location=(10,73,26)
v=pos(oral);base=ramp(oral,noise(oral,v,.36,3),[(.21,(.029,.006,.008)),(.74,(.082,.019,.024))])
wire(oral,base,bs(oral).inputs['Base Color']);ins(oral,Roughness=.42,Coat_Weight=.14,Coat_Roughness=.22)
# The vessel and membrane highlights sit above a darker translucent red-brown substrate.
ins(pulp,Coat_Weight=.28,Coat_Roughness=.14,Roughness=.32)
v=pos(pulp);fiber=noise(pulp,vec(pulp,'MULTIPLY',v,(5.8,3.2,1.42)),1.3,4,.42)
wire(pulp,ramp(pulp,fiber,[(.18,(.026,.003,.004)),(.48,(.092,.012,.008)),(.77,(.21,.046,.024))]),bs(pulp).inputs['Base Color'])
bump(pulp,fiber,.021,.19)
ins(blood,Base_Color=(.067,.003,.004,1),Coat_Weight=.51,Coat_Roughness=.16)
# The same clinical gingival photograph used in draft one supplies fine colour variation.
gtex=N(gum,'ShaderNodeTexImage');gtex.image=D.images.load(str(assets/'clinical_attached.png'),check_existing=True)
gtex.projection='BOX';gtex.projection_blend=.35;wire(gum,vec(gum,'MULTIPLY',pos(gum),(.165,.19,.182)),gtex.inputs[0])
gum_base=bs(gum).inputs['Base Color'].links[0].from_socket
wire(gum,mix(gum,.27,gum_base,gtex.outputs[0]),bs(gum).inputs['Base Color'])
# Shorten the deepest hand stroke on the revised measured root. The original absolute
# shape keys include the shaft, stop and handle at each insertion depth.
for ob in (O['Hand K-file • mesial buccal'],O['Ribbed hand-file grip.001'],O['Working-length stop.001']):
    keys=ob.data.shape_keys
    knots=keys.key_blocks
    d_min=min(v.co.z for v in knots[0].data);d_max=min(v.co.z for v in knots[-1].data)
    eval_per_mm=(knots[-1].frame-knots[0].frame)/(d_max-d_min)
    S.frame_set(391)
    key(keys,'eval_time',391,keys.eval_time+.72*eval_per_mm)
S.frame_set(0)
# Integrate the collection, capsule and surrounding inflamed tissue into one membrane.
D.objects.remove(pocket,do_unlink=True);D.objects.remove(wall,do_unlink=True)
m=newmat('Vascular capsule with exudate','Apical exudate')
lesion=import_surface('Periapical collection • continuous wall',TEST/'lesion.npz',m)
lesion.location=(-2.00,-.43,-11.68)
d=np.load(TEST/'lesion.npz');w=d['w']
mask=lesion.data.attributes.new('Surface exudate','FLOAT','POINT');mask.data.foreach_set('value',w)
v=pos(m);speck=noise(m,v,3.8,4,.75);a=N(m,'ShaderNodeAttribute');a.attribute_name='Surface exudate'
t=op(m,'ADD',a.outputs['Fac'],op(m,'MULTIPLY',op(m,'SUBTRACT',speck,.5),.64))
wet=ramp(m,t,[(.08,(.17,.023,.014)),(.25,(.32,.061,.025)),(.44,(.47,.155,.047)),(.64,(.63,.33,.092)),(.81,(.71,.48,.19)),(.94,(.79,.65,.37))])
wire(m,wet,bs(m).inputs['Base Color']);ins(m,Roughness=.265,Coat_Weight=.48,Coat_Roughness=.14,Subsurface_Weight=.33,Subsurface_Scale=.32)
fine=noise(m,vec(m,'MULTIPLY',v,(4.6,2.3,3.3)),4,3,.57);bump(m,fine,.032,.29)
basis=lesion.shape_key_add(name='Rest');keyed=lesion.shape_key_add(name='Wall distension');vv=d['v'].copy()
swelling=.35+.65*w
vv[:,0]*=1+.12*swelling;vv[:,1]-=.23*swelling;vv[:,2]*=1+.16*swelling
keyed.data.foreach_set('co',vv.ravel())
for f in list(range(151))+list(range(915,930)):
    t=(f-930 if f>=915 else f)/30
    amp=math.exp(-max(0,t-1.50)*1.9)
    val=.47+amp*(.38*math.sin(tau*1.17*t-.56)+.13*math.sin(tau*2.34*t-.95))
    key(keyed,'value',f,float(np.clip(val,0,1)))
for ob in (O['Mandible • exposed trabeculae'],O['Mandible • marrow'],O['Restored exterior • crown_full'],O['Ceramic crown in section'],front,buccal):
    smooth=ob.modifiers.new('Soften section sampling','SMOOTH');smooth.factor=.39;smooth.iterations=4 if ob in (front,buccal) else 3
    # These dense triangular surfaces already resolve fine detail. Smooth in mesh space;
    # the large marrow surface would generate unnecessary limit-surface patch tables.
    if ob.name.startswith('Mandible'):smooth.iterations=6
    else:smooth.iterations=5
# A forged shank continues the clamp-check beak out of frame.
grip=O['Clamp check forceps beak']
pts=[(-3.16,-1.05,6.12),(-4.9,-1.63,8.6),(-10,-2.7,14.8),(-17,-3.9,24)]
shaft=strand('Clamp check forceps shank',pts,[.36,.41,.55,.61],steel,[(150,164)]);shaft.parent=grip
ins(rubber,Roughness=.47,Coat_Weight=.12,Coat_Roughness=.22)
# Stable pigment deep in anatomical grooves of the exposed occlusal enamel.
for ob,mat in ((front,dark_outer),(buccal,outer_mat)):
    me=ob.data;v=np.array([vt.co[:] for vt in me.vertices]);p=v[:,:2];nearest=np.full(len(v),100.)
    for line in grooves:
        for start,end in zip(line,line[1:]):
            start=np.array(start);delta=np.array(end)-start
            t=np.clip((p-start)@delta/(delta@delta),0,1);nearest=np.minimum(nearest,np.linalg.norm(p-start-t[:,None]*delta,axis=1))
    mask=np.clip((v[:,2]-5.8)/1.1,0,1);v[:,2]-=.23*np.exp(-(nearest/.33)**2)*mask
    me.vertices.foreach_set('co',v.astype('f').ravel());me.update()
    attr=me.attributes.new('Occlusal fissure','FLOAT','POINT');attr.data.foreach_set('value',(mask*np.exp(-(nearest/.15)**2)).astype('f'))
    n=N(mat,'ShaderNodeAttribute');n.attribute_name='Occlusal fissure';orig=bs(mat).inputs['Base Color'].links[0].from_socket
    wire(mat,mix(mat,op(mat,'MULTIPLY',n.outputs['Fac'],.68),orig,(.141,.079,.032,1)),bs(mat).inputs['Base Color'])

# The moving tooth states contain the entire closed root volume for contact measurement.
D.objects.remove(root_geo,do_unlink=True)
# Balance the glare-free body to the clinical and lab photographs. The initial ceramic
# proof sampled sRGB 208/202/190 across its labial face, above the warm reference crowns.
for mat,tint in ((cer,(.66,.54,.34)),(dark_outer,(.77,.67,.43)),(outer_mat,(.77,.67,.43))):
    surf=bs(mat).inputs['Base Color'].links[0].from_socket
    corr=N(mat,'ShaderNodeMixRGB');corr.blend_type='MULTIPLY';corr.inputs[0].default_value=1
    wire(mat,surf,corr.inputs[1]);corr.inputs[2].default_value=(*tint,1);wire(mat,corr.outputs[0],bs(mat).inputs['Base Color'])
    ins(mat,Coat_Weight=.39 if mat==cer else .25)

ins(cer,Coat_Weight=.29,Coat_Roughness=.18,Roughness=.24)
