"""Register the photographed mineral bands to the M1 section in millimetres."""
from pathlib import Path
import cv2
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter
from PIL import Image
EP=Path(__file__).resolve().parents[1]
CACHE=EP/'production/.cache'
REF=EP/'lookdev/references'
def prepare():
    image=cv2.cvtColor(cv2.imread(str(REF/'section.jpg')),cv2.COLOR_BGR2RGB)
    # Reference coordinates are on a 600-pixel-wide proof of the right-hand specimen.
    # Pull colour into the background to exclude the backing and the specimen border.
    gray=cv2.cvtColor(image,cv2.COLOR_RGB2GRAY)
    yy,xx=np.indices(gray.shape)
    mask=(gray>44)&(xx>image.shape[1]*.482)&(xx<image.shape[1]*.795)&(yy<image.shape[0]*.83)
    mask=cv2.erode(mask.astype('uint8'),np.ones((7,7),np.uint8)).astype(bool)
    near=distance_transform_edt(~mask,return_distances=False,return_indices=True)
    image=image[tuple(near)]
    x,z=np.meshgrid(np.linspace(-6.6,6.6,1056),np.linspace(9,-12.5,1720))
    # Rows give the outer margins, two canal walls and the furcation of each section.
    # Intermediate rows keep the mineral pattern attached as the root branches.
    knots=np.array([
       [-12,374,-2.4,-2.05,-1,3.38,3.7,357,360,384,437,441],
       [-10.7,357,-2.44,-2.07,-.2,3.45,3.93,349,360,385,434,446],
       [-9,333,-3.47,-2.67,-.14,3.07,4.29,334,350,377,420,440],
       [-6,292,-4.6,-3.39,-.23,2.66,4.84,322,340,373,405,431],
       [-4.5,270,-5.03,-3.5,-.24,2.64,5.13,319,340,377,404,430],
       [-2.2,243,-5.67,-3.47,-.24,2.72,5.49,316,345,377,404,437],
       [0,214,-5.69,-2.55,-.13,2.15,5.48,311,354,379,401,444],
       [2.1,187,-5.53,-2.58,-.13,2.37,5.29,307,350,375,399,450],
       [3.8,161,-5.62,-1.91,-.13,1.85,5.45,302,341,374,400,457],
       [5.8,124,-6.0,-2.12,-.13,1.87,5.70,298,335,380,421,462],
       [7.4,97,-5.47,-2.12,-.13,1.87,5.22,302,337,385,419,460],
       [9,79,-5.1,-2.1,-.13,1.83,5.12,323,341,382,410,432]])
    vals=[np.interp(z[:,0],knots[:,0],col) for col in knots.T[1:]]
    X=np.stack([np.interp(a,[v[j] for v in vals[1:6]],[v[j] for v in vals[6:]]) for j,a in enumerate(x)])
    Y=np.broadcast_to(vals[0][:,None],x.shape)
    sc=image.shape[1]/600
    mapped=cv2.remap(image,(X*sc).astype('f'),(Y*sc).astype('f'),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype('f')/255
    # In the specimen the pulp chamber occupies a different position. Remove that chamber
    # and its floor reflections from the mineral map used on this tooth's interradicular dentin.
    donor_x=np.asarray(X);donor_y=np.asarray(Y)
    bad=(((donor_x-378)/24)**2+((donor_y-200)/25)**2<1).astype('uint8')
    if bad.any():
        small=cv2.resize(np.uint8(mapped*255),(528,860),interpolation=cv2.INTER_AREA)
        mask=cv2.resize(bad,(528,860),interpolation=cv2.INTER_NEAREST)
        fill=cv2.resize(cv2.inpaint(small,mask,6,cv2.INPAINT_TELEA),(1056,1720)).astype('f')/255
        t=gaussian_filter(bad.astype('f'),5)[:,:,None]
        mapped=mapped*(1-t)+fill*t
    # Suppress baked flash and olive white balance. Retain radial bands and saw striae.
    lum=mapped@np.array([.2126,.7152,.0722],dtype='f')
    base=np.clip(.16+.66*lum+.20*(lum-gaussian_filter(lum,28)),.20,.90)
    target=base[:,:,None]*np.array([1.11,1.006,.817])+(.17*(mapped-lum[:,:,None]))
    Image.fromarray(np.uint8(np.clip(target,0,1)*255)).save(CACHE/'d2-tests'/ 'dentin-scan.png')
if __name__=='__main__':prepare()
