"""Apply the same subtle lens and sensor response to full-size stills and draft plates."""
from functools import lru_cache
import numpy as np
import cv2
from PIL import Image

@lru_cache(maxsize=2)
def lens_maps(w,h):
    y,x=np.indices((h,w),dtype='float32')
    u=(x-w*.5)/(h*.5);v=(y-h*.5)/(h*.5)
    r2=u*u+v*v
    # Lateral colour widens toward the short edge of the macro sensor.
    delta=.00072*r2
    maps=[]
    for k in (.55,-.45):
        maps.append(cv2.convertMaps(x+(x-w*.5)*delta*k,y+(y-h*.5)*delta*k,cv2.CV_16SC2))
    return maps,1-.058*np.minimum(r2,1.4)

def specimen_response(rgb):
    # The photographed marrow is redder in the midtones than the AgX flash
    # exposure. Preserve pale trabeculae, dentin and neutral instrument steel.
    a=rgb.astype('float32')
    red,green,blue=cv2.split(a)
    tissue=np.clip((red-green-21)/55,0,1)*np.clip((red-blue-24)/46,0,1)
    tissue*=np.clip((245-red)/38,0,1)
    a[:,:,0]+=7*tissue
    a[:,:,1]-=6*tissue
    a[:,:,2]-=5*tissue
    # Local contrast comes from the image itself and is applied before sensor grain.
    lum=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY)
    detail=lum-cv2.GaussianBlur(lum,(0,0),.92)
    a+=np.clip(.21*detail,-3.5,3.5)[:,:,None]
    return np.uint8(np.clip(a+.5,0,255))

def process(im,frame,specimen=False):
    a=np.asarray(im.convert('RGB'));h,w=a.shape[:2]
    if specimen:a=specimen_response(a)
    maps,vignette=lens_maps(w,h)
    r=cv2.remap(a[:,:,0],*maps[0],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    b=cv2.remap(a[:,:,2],*maps[1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    arr=np.stack((r,a[:,:,1],b),axis=2).astype('float32')
    rng=np.random.default_rng(473402+frame)
    lum=arr[:,:,1]/255
    signal=(1.60+.94*np.sqrt(lum*(1-lum)))*(w/1080)**.5
    grain=rng.standard_normal((h,w),dtype='float32')*signal
    output=np.uint8(np.clip(arr*vignette[:,:,None]+grain[:,:,None]+.5,0,255))
    if specimen:
        # At the delivery resolution a subpixel reflection on a moving flute
        # integrates over adjacent pixels in the camera's optical low-pass filter.
        gray=cv2.cvtColor(output,cv2.COLOR_RGB2GRAY)
        ring=np.ones((3,3),'uint8');ring[1,1]=0
        strongest=cv2.dilate(gray,ring)
        excess=cv2.subtract(gray,strongest)
        isolated=(excess>42)&(gray>185)
        if isolated.any():
            ratio=(strongest[isolated].astype('float32')+28)/gray[isolated]
            output[isolated]=np.uint8(output[isolated]*ratio[:,None]+.5)
    return Image.fromarray(output)
