"""Geometry changes following the first photo comparison. Executed inside draft2_scene."""
def import_surface(name,path,mat,windows=None,hard=False):
    with np.load(path) as data:
        v=data['v'];f=data['f']
        me=D.meshes.new(name);me.vertices.add(len(v));me.vertices.foreach_set('co',v.ravel())
        me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel());me.polygons.add(len(f))
        me.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype='i'))
        me.polygons.foreach_set('use_smooth',np.ones(len(f),bool));me.update(calc_edges=True)
        o=D.objects.new(name,me);S.collection.objects.link(o);me.materials.append(mat)
        if 'en' in data:
            attr=me.attributes.new('Enamel thickness','FLOAT','POINT');attr.data.foreach_set('value',data['en'])
    if windows:visible(o,windows)
    if hard:o['mineralized']=True
    return o
sec=TEST/'section'
# Use the same sampled exterior for the cut dentin and its enamel. The enamel transition is a
# thickness field inside one surface, so the bur never reveals the edge of an inserted roof patch.
for ob in list(O):
    if ob.name.startswith(('M1 • patent canal section','M1 • enamel mantle','Cavitated occlusal roof','Advancing access floor','Infected chamber and residual canal contents','Pulp microvessel','M1 • periodontal ligament','Exudate lobule','Hairline mineral stain')):
        D.objects.remove(ob,do_unlink=True)
uncut=newmat('Fresh section with decay','Tubular dentin')
healthy=newmat('Cut and hydrated molar','Tubular dentin')
for mat,is_diseased in [(uncut,True),(healthy,False)]:
    p=pos(mat);x=comp(mat,p,0);y=comp(mat,p,1);z=comp(mat,p,2)
    attr=N(mat,'ShaderNodeAttribute');attr.attribute_name='Enamel thickness';en=attr.outputs['Fac']
    k=noise(mat,p,1.43,4,.4);atlas=scan(mat,p)
    layer=mix(mat,.95,(.47,.31,.19,1),atlas)
    white=mix(mat,.12,(.65,.64,.53,1),atlas)
    mineral=mix(mat,op(mat,'MULTIPLY',en,.84),layer,white)
    if is_diseased:
        off=op(mat,'ADD',op(mat,'ADD',x,.41),op(mat,'MULTIPLY',op(mat,'SINE',op(mat,'MULTIPLY',z,1.6)),.19))
        off=op(mat,'ADD',off,op(mat,'MULTIPLY',op(mat,'SUBTRACT',k,.50),.89))
        radial=op(mat,'ADD',op(mat,'ABSOLUTE',off),op(mat,'MULTIPLY',op(mat,'MAXIMUM',0,op(mat,'SUBTRACT',3.8,z)),1.63))
        radial=op(mat,'ADD',radial,op(mat,'MULTIPLY',op(mat,'MAXIMUM',0,op(mat,'ADD',y,.55)),.75))
        fac=ramp(mat,op(mat,'DIVIDE',radial,2.41),[(.13,1.),(.39,.96),(.64,.57),(.92,.0)])
        stain=ramp(mat,k,[(.17,(.005,.002,.001)),(.44,(.018,.007,.002)),(.61,(.056,.022,.005)),(.83,(.19,.078,.018))])
        mineral=mix(mat,fac,mineral,stain)
        wire(mat,mix(mat,fac,.34,.15),bs(mat).inputs['Coat Weight'])
    wire(mat,mineral,bs(mat).inputs['Base Color'])
    wire(mat,mix(mat,en,.095,.31),bs(mat).inputs['Subsurface Weight'])
    wire(mat,mix(mat,en,.0,.188),bs(mat).inputs['Transmission Weight'])
    ins(mat,Coat_Roughness=.155,Subsurface_Scale=.38)
root_geo=import_surface('Section • registered roots',sec/'root.npz',healthy,[(0,749),(915,929)],True)
disease_geo=import_surface('Section • untreated crown',sec/'intact.npz',uncut,[(0,164),(915,929)],True)
open_geo=import_surface('Section • prepared access',sec/'opened.npz',healthy,[(242,749)],True)
for f in range(165,242):
    o=import_surface('Section • bur sweep %03d'%f,sec/f'roof{f:03}.npz',uncut if f<=235 else healthy,[(f,f)],True)
dead=import_surface('Chamber • wet tissue',sec/'soft.npz',pulp,[(0,310),(915,929)])
for j in range(31):
    sign=(-1)**j;sx=R.uniform(-1.97,1.7);sz=R.uniform(1.04,2.25);pts=[]
    for i in range(13):
        u=i/12;xx=sx+sign*.73*u+.098*math.sin(4.6*u+j);zz=sz+.76*u+.12*math.sin(3.8*u+j)
        yy=intersect(dead,xx,zz)
        if yy is not None:pts.append((xx,yy-.006,zz))
    if len(pts)>3:strand('Intrachamber venule',pts,np.linspace(R.uniform(.013,.034),.003,len(pts)),vein,[(0,310),(915,929)])
# Small dry craze lines follow the new contiguous cut surface and taper into the subsurface stain.
for j,(sx,sz,dx,dz) in enumerate([(-4.23,7.55,.72,-2.26),(3.23,6.85,-.64,-1.48),(-3.85,-2.33,.41,-1.15),(4.24,-4.01,-.49,-1.25)]):
    pts=[];o=disease_geo if sz>0 else root_geo
    for i in range(23):
        u=i/22;xx=sx+dx*u+.046*math.sin(12*u+j)+.023*math.sin(33*u);zz=sz+dz*u;yy=intersect(o,xx,zz)
        if yy is not None:pts.append((xx,yy-.003,zz))
    if len(pts)>2:strand('Fine mineral fissure',pts,[.002+.007*math.sin(math.pi*i/(len(pts)-1)) for i in range(len(pts))],crack,[(0,749),(915,929)])
for o in list(O):
    if o.name.startswith(('Alveolar trabeculae','FJ3289 • mandibular section')):D.objects.remove(o,do_unlink=True)
import_surface('Mandible • exposed trabeculae',TEST/'spicules.npz',bone,hard=True)
import_surface('Mandible • marrow',TEST/'marrow.npz',marrow)
# Wet blood after access and a thin reflective coating on the same chamber surface.
ins(pulp,Base_Color=(.14,.023,.017,1))
pv=pos(pulp);streak=noise(pulp,vec(pulp,'MULTIPLY',pv,(4.4,2.6,.85)),1.77,4,.8)
wire(pulp,ramp(pulp,streak,[(.15,(.027,.002,.003)),(.43,(.098,.011,.011)),(.65,(.24,.047,.027)),(.84,(.37,.11,.068))]),bs(pulp).inputs['Base Color'])
# A thinner, tapered oval wall carries an eccentric honey-coloured pocket. Its appearance
# varies continuously across the tissue membrane, as on the clinical root specimen.
for ob in list(O):
    if ob.name.startswith(('Congested lesion border','Folds in exudate')):D.objects.remove(ob,do_unlink=True)
pocket.location=(-2.02,-1.19,-11.83)
m=pus;local=N(m,'ShaderNodeTexCoord').outputs['Generated'];xg=comp(m,local,0);zg=comp(m,local,2);v=pos(m)
amount=op(m,'ADD',op(m,'MULTIPLY',xg,.45),op(m,'MULTIPLY',zg,.70))
amount=op(m,'ADD',amount,op(m,'MULTIPLY',op(m,'SUBTRACT',noise(m,v,3.22,4,.54),.5),.45))
wet=ramp(m,amount,[(.10,(.65,.44,.13)),(.36,(.79,.57,.26)),(.50,(.82,.67,.38)),(.63,(.49,.224,.064)),(.77,(.32,.063,.027)),(.97,(.19,.024,.016))])
wire(m,wet,bs(m).inputs['Base Color']);ins(m,Coat_Weight=.56,Coat_Roughness=.115,Subsurface_Weight=.44,Subsurface_Scale=.46)
for v in pocket.data.vertices:
    x,y,z=v.co;v.co.y-=.06*math.cos(4.5*x+2*z)*math.sin(3.4*z);v.co.z+=.18*x
# Trace the clamp bow as a flattened spring band. Measurements on the 720-wide isolation
# photograph: eye-to-eye 185 px, bow width 232 px, steel ribbon about 14 px.
bow=O['Spring clamp bow'];mv=np.empty(len(bow.data.vertices)*3,'f');bow.data.vertices.foreach_get('co',mv)
rings=mv.reshape(-1,12,3);centers=rings.mean(1);span=np.linalg.norm(centers[-1]-centers[0]);theta=np.arange(12)*tau/12
for j,c in enumerate(centers):
    u=j/(len(centers)-1);a=math.sin(math.pi*u)
    c=c.copy();c[0]+=(2*u-1)*a*.69;c[2]+=a*1.83
    t=centers[min(j+1,len(centers)-1)]-centers[max(j-1,0)];n=np.cross(t,[0,0,1]);n/=np.linalg.norm(n)
    rings[j]=c+(span*.019*n[None,:]*np.cos(theta)[:,None])+np.array([0,0,span*.041])[None,:]*np.sin(theta)[:,None]
bow.data.vertices.foreach_set('co',mv);bow.data.update()
# Compare aperture and bridge to Diquedegoma2; enlarge the wings toward the distal free edge.
for suf in ('','.001'):
    w=O['Perforated clamp wing'+suf]
    for v in w.data.vertices:
        v.co.y*=1.28;v.co.z*=.77
# Keep the rolled edge, and soften the sheet's fine surface. Speculars follow broad tension folds.
ins(rubber,Subsurface_Weight=.12,Subsurface_Scale=.16,Coat_Weight=.20,Roughness=.36)
# Thin glaze over a warmer body; remove the large cloudy exterior patches apparent on the first proof.
for m,r,lo,hi in [(cer,.21,(.52,.455,.33),(.71,.66,.50)),(iv,.22,(.48,.456,.34),(.67,.64,.51))]:
    v=pos(m);haze=noise(m,vec(m,'MULTIPLY',v,(.67,.69,.30)),.59,3,.15)
    wire(m,ramp(m,haze,[(.21,lo),(.80,hi)]),bs(m).inputs['Base Color'])
    fine=noise(m,vec(m,'MULTIPLY',v,(3,3,18)),1.4,2)
    bump(m,fine,.009,.17);ins(m,Roughness=r,Subsurface_Weight=.26,Coat_Weight=.46,Coat_Roughness=.14)
# The incision of the section leaves this irregular longitudinal stain under the ceramic.
ins(gp,Roughness=.43,Coat_Weight=.20)
# Reduce the contrast of the marrow septa under hydrated mineral.
m=marrow
wire(m,ramp(m,noise(m,pos(m),2.35,4,.32),[(.18,(.14,.047,.026)),(.48,(.31,.125,.062)),(.76,(.43,.242,.116))]),bs(m).inputs['Base Color'])
ins(m,Roughness=.35,Coat_Weight=.25)
