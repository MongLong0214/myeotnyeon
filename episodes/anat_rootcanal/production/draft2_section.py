"""Continuous disease-to-access surface on the registered M1. Local coordinates are mm."""
import sys
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from sections import source,sdf_mesh,section_y,path,rad,ell,knots,marching_cubes,fast_simplification,trimesh
from motion import bur_position
ROOT=Path(__file__).resolve().parent/'.cache/d2-tests';OUT=ROOT/'section';OUT.mkdir(exist_ok=True)
step=.092
axes=[np.arange(a,b,step,dtype='f') for a,b in [(-7,7),(-6.3,6.7),(-13.1,9.4)]]
x,y,z=np.ix_(*axes)
outer=sdf_mesh(source(1254),axes)
face=y-section_y(x,z)
solid=np.minimum(outer,face)
# Preserve the original treatment lumen, working endpoints, and coronal interface.
ch=ell(x,y,z,(-.12,-.60,2.12),(2.82,2.22,1.68))
horn=np.maximum(ell(x,y,z,(-1.95,-.3,3.23),(.65,1.08,1.28)),ell(x,y,z,(1.75,-.2,3.14),(.71,1.1,1.16)))
access=np.minimum(1.71+.22*np.clip((z-3.6)/3,0,1)-np.sqrt(((x+.14)/1.09)**2+((y+.60)/1.04)**2),z-2.83)
prepared=np.maximum.reduce([ch,horn,access])
canals=-np.ones_like(solid)*30
for i in range(3):
    cx=path(i,z);cy=section_y(cx,z)+.035
    tube=rad(i,z)-np.sqrt((x-cx)**2+(y-cy)**2)
    canals=np.maximum(canals,np.minimum(tube,z-knots[i][0][0]+.12))
prepared=np.maximum(prepared,canals)
# Pulp horns sweep up under the cusps; the section cuts an uneven, compact wet chamber.
noise=.080*np.sin(3.8*x+1.8*z+1.2*y)*np.cos(2.8*z-.9*y)+.045*np.sin(7.1*x+4.3*z)
roof=2.82+.40*np.sin(1.52*x+.45)+.79*np.exp(-((x+1.67)/.58)**2)+1.53*np.exp(-((x-1.64)/.56)**2)+.10*np.sin(2.9*y+1.8*x)
floor=1.18+.17*np.sin(2.73*x+.55*y)-.19*np.cos(1.3*y)
chamber=np.minimum.reduce([ell(x,y,z,(-.20,-.53,2.43),(2.66,1.93,2.07))+.65*noise,
                          np.broadcast_to(roof-z,solid.shape),np.broadcast_to(z-floor,solid.shape)])
live=np.maximum(chamber,np.minimum(canals,2.60-z))
# The stained fissure opens unevenly from above, with a narrow breach into the roof.
cx=-.44+.21*np.sin(1.75*z)+.17*np.sin(y*2.6+.9*z)
width=.16+.13*np.clip(z-3,0,4.5)+.25*np.exp(-((z-5.49)/.74)**2)
fissure=width-np.sqrt(((x-cx)/1.13)**2+((y+.75)/1.07)**2)+noise*.94
fissure=np.minimum(fissure,z-2.62)
disease=np.maximum(live,fissure)
# Split static and advancing pieces on the very same face triangles. The low half never changes.
def output(name,field,kind='tooth',region=None,reduce=.80):
    sub=[slice(None)]*3
    # Calculations outside this z-band cannot change during roof removal.
    if region=='lower':sub[2]=slice(None,int(np.searchsorted(axes[2],-.40))+3)
    if region=='upper':sub[2]=slice(int(np.searchsorted(axes[2],-.40))-2,None)
    sub=tuple(sub);a=[t[s] for t,s in zip(axes,sub)]
    v,f,*_=marching_cubes(field[sub],0,spacing=(step,)*3,allow_degenerate=False)
    v+=np.array([q[0] for q in a])
    if region:
        zz=v[f,2].mean(1)
        keep=zz<-.40 if region=='lower' else zz>=-.40
        f=f[keep]
    # Keep seam sampling fixed between pieces. Only simplify the complete static/upper surfaces
    # after extracting both from the same grid. Open borders are fixed with the native simplifier.
    m=trimesh.Trimesh(v,f,process=True);v=np.asarray(m.vertices);f=np.asarray(m.faces)
    v,f=fast_simplification.simplify(v,f,target_reduction=reduce,agg=5)
    m=trimesh.Trimesh(v,f,process=False)
    if m.volume<0:m.invert()
    v=np.asarray(m.vertices);ix=((v-np.array([a[0] for a in axes]))/step).T
    dep=ndi.map_coordinates(outer,ix,order=1,mode='nearest')
    typ=np.clip((np.clip((v[:,2]-1.35)*.255,0,1.22)-dep+.04)/.28,0,1)*np.clip((v[:,2]-1.27)/.45,0,1)
    # Natural colour fades from peritubular amber into the lighter cut dentin.
    np.savez_compressed(OUT/(name+'.npz'),v=v.astype('f'),f=np.asarray(m.faces,'i'),en=typ.astype('f'))
def smoothmin(a,b,k):
    h=np.clip(.5+.5*(b-a)/k,0,1)
    return b*(1-h)+a*h-k*h*(1-h)
def save_gum():
    gum=source(1253)
    for n,p in [((1,0,0),(-28,0,0)),((-1,0,0),(28,0,0)),((0,1,0),(0,-18,0)),((0,-1,0),(0,13,0)),((0,0,1),(0,0,-19))]:
        gum=trimesh.intersections.slice_mesh_plane(gum,n,p)
    np.savez_compressed(ROOT/'external-gum.npz',v=gum.vertices,f=gum.faces)
if __name__=='__main__':
    save_gum()
    native=np.minimum(solid,-disease)
    output('intact',native);output('root',native,region='lower')
    output('opened',np.minimum(solid,-prepared))
    # Fresh pulp conforms to the lumen; the front face is fibrous and gently corrugated.
    front=y-section_y(x,z)-.05+.049*np.sin(4*x+2*z)+.025*np.cos(6*z-3.1*x)
    tissue=np.minimum.reduce([live-.034,outer-.16,front])
    output('soft',tissue,kind='pulp',reduce=.60)
    swipe=-np.ones_like(solid)*70
    for f in range(165,242):
        px,py,pz=bur_position(f);h=(z-pz)/.82
        r=np.interp(h,[0,.18,.43,.85,1.25,1.57,1.93,6.45],[.08,.56,.79,.87,.67,.44,.36,.36])*.82+.066
        clearance=np.minimum(r-np.sqrt((x-px)**2+(y-py)**2),z-pz+.040)
        swipe=np.maximum(swipe,clearance)
        progress=np.clip((f-200)/40,0,1)**1.2
        lum=np.maximum(disease,prepared-5.6*(1-progress))
        surface=np.minimum(solid,-np.maximum(lum,swipe))
        output('roof%03d'%f,surface)
        if f%10==0:print(f,flush=True)
