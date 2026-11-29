"""Recover the specimen's native surface detail after path-tracing and denoising."""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parent/'.cache/d3/marrow-detail'

def add_detail(image,frame):
    if 150<=frame<=165 or 529<=frame<=558 or 750<=frame<915:return image
    matte=Image.open(ROOT/f'{frame:04}.png')
    with matte:
        sample=np.array(matte,dtype='float32')
    base=np.asarray(image,dtype='float32')
    mask=sample[:,:,3]/255
    if not np.any(mask>.1):return image
    # Preserve the path-traced rim highlights, the vascular margin and the
    # lens blur along foreground contours. The scan's jaw geometry sets depth.
    mask=cv2.erode(mask,np.ones((3,3),'uint8'))
    mask=cv2.GaussianBlur(mask,(0,0),.85)
    written=sample[:,:,3:4]>0
    pigment=np.where(written,sample[:,:,:3],base)
    luminance=cv2.cvtColor(pigment,cv2.COLOR_RGB2GRAY)
    pigment=.86*pigment+.14*luminance[:,:,None]
    field=cv2.GaussianBlur(cv2.cvtColor(base,cv2.COLOR_RGB2GRAY),(0,0),5.0)
    diffuse=cv2.GaussianBlur(luminance,(0,0),5.0)
    relight=.16+.84*np.clip((field+6)/(diffuse+6),.50,1.29)
    pigment*=relight[:,:,None]
    pigment=cv2.GaussianBlur(pigment,(0,0),.49)
    # Keep the native colour of the larger tissue and mineral structures.
    # Return higher-frequency photographic variation lost to OIDN at this scale.
    native_low=cv2.GaussianBlur(base,(0,0),5.0)
    photo_low=cv2.GaussianBlur(pigment,(0,0),5.0)
    pigment+=(native_low-photo_low)*.62
    weight=.75*mask[:,:,None]
    return Image.fromarray(np.uint8(np.clip(base*(1-weight)+pigment*weight+.5,0,255)))
