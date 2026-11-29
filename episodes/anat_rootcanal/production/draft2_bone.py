"""Section fresh marrow just behind the cut trabeculae in the registered mandible."""
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from sections import source,sdf_mesh,ell,marching_cubes,fast_simplification,trimesh
o=Path(__file__).resolve().parent/'.cache/d2-tests'
h=.145;axes=[np.arange(a,b,h,dtype='f') for a,b in [(-21,22),(-3.3,4),(-20,5)]]
x,y,z=np.ix_(*axes);jaw=sdf_mesh(source(3289),axes);m=sdf_mesh(source(1254),axes)
face=y+.9-.12*np.sin(.37*x)-.06*np.cos(.86*z+x*.12)
ap=ell(x,y,z,(-1.98,-.55,-11.61),(1.84,1.47,1.34))
local=np.minimum(np.minimum(m+1.23,1.12+.48*np.sin(.59*x+.24*y)-z),-m-.19)
volume=np.minimum.reduce([np.maximum(jaw,local),-m-.19,-ap-.05])
g=np.random.default_rng(727)
def band(sig):
    v=ndi.gaussian_filter(g.standard_normal(m.shape,dtype='f'),sig);return v/v.std()
trab=.018+.16*band((2.3,2.6,3.8))+.106*band((1.10,1.38,1.67))+.034*band((.79,1.04,1.17))
for name,field in [('spicules',np.minimum.reduce([volume,face+np.zeros_like(m),trab,2.0-y+np.zeros_like(m)])),('marrow',np.minimum(volume,face-(.16+.12*np.tanh(trab*3.1)+.055*np.sin(x*3.3+z*1.26))))]:
    for axis in range(3):
        for j in (0,-1):
            sl=[slice(None)]*3;sl[axis]=j;field[tuple(sl)]=-h
    v,f,*_=marching_cubes(field,0,spacing=(h,)*3,allow_degenerate=False);v+=np.array([a[0] for a in axes])
    v,f=fast_simplification.simplify(v,f,target_reduction=.72,agg=5);mesh=trimesh.Trimesh(v,f,process=False)
    if mesh.volume<0:mesh.invert()
    np.savez_compressed(o/(name+'.npz'),v=np.asarray(mesh.vertices,'f'),f=np.asarray(mesh.faces,'i'))
