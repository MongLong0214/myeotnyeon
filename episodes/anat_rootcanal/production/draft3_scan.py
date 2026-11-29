"""Transfer micro-CT enamel thickness and canal tissue to the registered treatment molar."""
import math
from mathutils.bvhtree import BVHTree

def tree_for_mesh(verts,polys):
    return BVHTree.FromPolygons(verts.tolist(),polys.tolist(),all_triangles=True)

# Sample the distance between the segmented mineral surfaces around the scan crown.
scan_en=O['Adjacent scan • enamel']
scan_de=O['Adjacent scan • dentin']
en=coords(scan_en.data.vertices)
de=coords(scan_de.data.vertices)
tr=BVHTree.FromPolygons(de.tolist(),[p.vertices[:] for p in scan_de.data.polygons],all_triangles=True)
sample=np.asarray([tr.find_nearest(Vector(p))[3] for p in en])
heights=np.linspace(np.percentile(en[:,2],1),np.percentile(en[:,2],99),18)
angle=np.arctan2(en[:,1]-np.median(en[:,1]),en[:,0]-np.median(en[:,0]))
angles=np.linspace(-math.pi,math.pi,20,endpoint=False)
thickness=np.empty((len(heights),len(angles)))
for j,z0 in enumerate(heights):
    for k,phi in enumerate(angles):
        angular=np.angle(np.exp(1j*(angle-phi)))
        patch=sample[(np.abs(en[:,2]-z0)<.78)&(np.abs(angular)<.4)]
        thickness[j,k]=np.percentile(patch,90) if len(patch)>5 else np.percentile(sample,77)
thickness=np.clip(thickness,.08,1.92)
outer=np.load(OUT/'molar-shell.npz')
bvh=tree_for_mesh(outer['v'],outer['f'])
history={}
for obj in O:
    if obj.type!='MESH' or not obj.name.startswith('Section •'):continue
    att=obj.data.attributes.get('Enamel thickness')
    if att is None:continue
    v=coords(obj.data.vertices)
    layer=np.zeros(len(v),'f')
    for j in np.flatnonzero(v[:,2]>.63):
        x,y,z=v[j]
        key=tuple(np.rint(v[j]*80).astype(int))
        cached=history.get(key)
        if cached is None:
            distance=bvh.find_nearest(Vector(v[j]))[3]
            u=float(np.clip((z-.72)/7.62,0,1))
            phi=(math.atan2(y,x)+math.pi)*len(angles)/(2*math.pi)
            i=int(phi)%len(angles);t=phi-int(phi)
            h=u*(len(heights)-1);a=min(int(h),len(heights)-2);b=h-a
            around=(1-t)*thickness[:,i]+t*thickness[:,(i+1)%len(angles)]
            mm=((1-b)*around[a]+b*around[a+1])*min(1,max(0,(z-.63)/1.28))
            cached=float(np.clip((mm-distance+.055)/.21,0,1))*min(1,max(0,(z-.63)/.55))
            history[key]=cached
        layer[j]=cached
    att.data.foreach_set('value',layer)
    obj.data.update()

# Shape each partial canal remnant with the actual triangular scan surface.
# Keep its axial profile, off-centre constrictions and cross-sectional asymmetry.
donor=O['Adjacent scan • pulp']
raw=coords(donor.data.vertices)
u=(raw[:,2]-raw[:,2].min())/np.ptp(raw[:,2])
bins=np.linspace(0,1,73)
cx=[];cy=[];extent=[]
for q in bins:
    v=raw[np.abs(u-q)<.027,:2]
    if len(v):
        mid=(np.percentile(v,95,axis=0)+np.percentile(v,5,axis=0))*.5
        cx.append(mid[0]);cy.append(mid[1]);extent.append(np.percentile(np.linalg.norm(v-mid,axis=1),97))
    else:cx.append(cx[-1]);cy.append(cy[-1]);extent.append(extent[-1])
dv=raw[:,:2]-np.column_stack((np.interp(u,bins,cx),np.interp(u,bins,cy)))
extent=np.maximum(.024,np.interp(u,bins,extent))
for i,endpt in enumerate([-10.84,-10.07,-10.32]):
    o=O['Residual canal tissue '+str(i)]
    o.shape_key_clear()
    # Use a fresh mesh so the scan itself keeps its independent anatomy and material.
    o.data=donor.data.copy();o.data.name='Micro-CT canal remnant '+str(i+1)
    o.data.materials.clear();o.data.materials.append(pulp)
    z=endpt+(1.31-endpt)*u
    centre=path(i,z)
    radius=(.053+.091*u)*(.68+.32*np.sqrt(extent/extent.max()))
    v=centre.copy();v[:,:2]+=dv*(radius/extent)[:,None]
    set_coords(o.data.vertices,v);o.data.update()
    o.shape_key_add(name='Micro-CT canal tissue')
    sk=o.shape_key_add(name='Cleared by file')
    set_coords(sk.data,np.tile(path(i,np.asarray(endpt)),(len(v),1)))
    first=[345,410,463][i];last=[391,447,496][i]
    for f,a in [(285,0),(first+6,0),(first+17,.49),(last-12,.85),(last,1)]:
        sk.value=a;sk.keyframe_insert('value',frame=f)
