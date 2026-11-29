"""Recover the width and colour of the photographed extirpated pulp orthogonal to its axis."""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d, map_coordinates
P=Path(__file__).resolve().parent
rgb=np.asarray(Image.open(P.parent/'lookdev/references/broach.jpg'),dtype='f')/255
# Pick centreline landmarks on the actual thread from its free end to its attachment.
control=np.array([(94,97),(118,111),(150,130),(177,145),(190,153),(197,160),(212,172),(229,183),(251,196),(271,204),(298,222),(330,237),(365,251),(396,263),(421,274),(433,275),(446,267),(458,258),(465,254)])
d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(control,axis=0),axis=1))]
u=np.linspace(0,d[-1],192);xy=PchipInterpolator(d,control)(u)
t=np.gradient(xy,axis=0);t/=np.linalg.norm(t,axis=1)[:,None]
off=np.linspace(-27,27,109)
sx=xy[:,0,None]-t[:,1,None]*off;sy=xy[:,1,None]+t[:,0,None]*off
col=np.stack([map_coordinates(rgb[:,:,k],[sy,sx],order=1) for k in range(3)],axis=2)
sat=col[:,:,0]-col[:,:,1]
mask=(sat>.095)&(col[:,:,1]<.73)
width=[];pigment=[]
for j,line in enumerate(mask):
    from scipy.ndimage import label
    ids,n=label(line)
    if n:
        near=np.argmin(np.where(line,np.abs(off),100));zone=ids==ids[near]
        rr=max(.65,(np.ptp(off[zone])+.5)/2)
        c=np.median(col[j,zone],axis=0)
    else:rr=.70;c=np.array([.69,.38,.30])
    width.append(rr);pigment.append(c)
pigment=gaussian_filter1d(np.array(pigment),1.3,axis=0)
pigment=np.where(pigment<.04045,pigment/12.92,((pigment+.055)/1.055)**2.4)
np.savez(P/'.cache/d3/broach-profile.npz',r=gaussian_filter1d(width,1.6),rgb=pigment)
