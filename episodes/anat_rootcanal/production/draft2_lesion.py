"""Smoothly joined lesion wall and exudate with localised cyclic swelling."""
# Operate in millimetres about the lesion centre. The exposed exudate bulges on the buccal side.
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'.cache/deps'))
import numpy as np
from skimage.measure import marching_cubes
from scipy.ndimage import map_coordinates
import trimesh
out=Path(__file__).resolve().parent/'.cache/d2-tests/lesion.npz'
h=.048;axes=[np.arange(a,b,h) for a,b in [(-2.4,2.4),(-2.15,1.96),(-1.85,1.99)]]
x,y,z=np.ix_(*axes)
warp=.062*np.sin(3.4*x+2.1*y)*np.sin(3.3*z-.3)+.034*np.sin(6.2*x-3.2*z+.4)*np.cos(3.1*y)+.015*np.sin(10*z+4.8*x)
wall=(1-np.sqrt(((x-.12*z)/(1.67+.11*z))**2+(y/1.18)**2+((z+.015)/1.33)**2))*1.22+warp
cap=(1-np.sqrt(((x+.26-.20*z)/1.19)**2+((y+.77)/.81)**2+((z+.20+.19*x)/.83)**2))*.86+.69*warp
k=.46;t=np.clip(.5+.5*(cap-wall)/k,0,1);field=wall*(1-t)+cap*t+k*t*(1-t)
v,f,*_=marching_cubes(field,0,spacing=(h,h,h),allow_degenerate=False);v+=np.array([a[0] for a in axes])
m=trimesh.Trimesh(v,f,process=False)
if m.volume<0:m.invert()
w=map_coordinates(t,((v-np.array([a[0] for a in axes]))/h).T,order=1)
np.savez_compressed(out,v=v.astype('f'),f=m.faces.astype('i'),w=w.astype('f'))
