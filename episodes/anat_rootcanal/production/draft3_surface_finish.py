"""Transfer the clinical exudate's wet colour to its tracked, depth-tested surface."""
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

EP = Path(__file__).resolve().parents[1]
MASKS = EP/'production/.cache/d3/specimen-surfaces'


@lru_cache(maxsize=1)
def discharge_field():
    # Four corners entirely inside the exudate in Priya Fig. 7B. Avoid the arrow,
    # suction tip, mirror and gingiva. Coordinates refer to the displayed 820 × 425 plate.
    with Image.open(EP/'lookdev/references/discharge.jpg') as source:
        photo = np.asarray(source.convert('RGB'))
    h,w = photo.shape[:2]
    corners = np.float32([[637,349],[680,339],[671,358],[636,368]])
    corners *= [w/820,h/425]
    transfer = cv2.getPerspectiveTransform(corners,np.float32([[0,0],[191,0],[191,191],[0,191]]))
    return cv2.warpPerspective(photo,transfer,(192,192),flags=cv2.INTER_LINEAR)

@lru_cache(maxsize=1)
def mineral_field():
    # Both cut halves are in Ahmed's photograph. A clean patch of crown dentin
    # on the left preserves real striae beside the differently shaped model chamber.
    with Image.open(EP/'lookdev/references/section.jpg') as im:
        photo=np.asarray(im.convert('L'),dtype='float32')
    ratio=photo.shape[1]/600
    z,x=np.mgrid[9:-12.5:1024j,-6.6:6.6:640j].astype('float32')
    donor=cv2.remap(photo,(232+2.4*x+.9*z)*ratio,(164-2.2*z+.65*x)*ratio,cv2.INTER_CUBIC)
    medium=cv2.GaussianBlur(donor,(0,0),1.8)
    broad=cv2.GaussianBlur(donor,(0,0),22)
    texture=.70*(donor-medium)+.72*(medium-broad)
    return np.clip(texture,-28,28).astype('float32')

@lru_cache(maxsize=1)
def wet_tissue_field():
    # Transfer local contrast from a moist soft-tissue patch in the same
    # clinical exposure, retaining the pulp's own colour, vessels and contour.
    with Image.open(EP/'lookdev/references/discharge.jpg') as im:
        a=np.asarray(im.convert('L'),dtype='float32')
    y,x=np.mgrid[0:1:384j,0:1:512j].astype('float32')
    h,w=a.shape
    sample=cv2.remap(a,(501+84*x+9*y)*w/820,(198+39*y-13*x)*h/425,cv2.INTER_CUBIC)
    return np.clip(sample-cv2.GaussianBlur(sample,(0,0),19),-33,33)


def surface_finish(image,frame):
    if 150<=frame<=165 or 529<=frame<=558 or 750<=frame<915:
        return image
    with Image.open(MASKS/f'{frame:04}.png') as plate:
        data = np.asarray(plate)
    mapping=data[:,:,2]
    result=np.array(image)
    for low,high in [(100,150),(175,201),(220,255)]:
        raw=cv2.inRange(mapping,low,high)
        x,y,w,h=cv2.boundingRect(raw)
        if w<3 or h<3:continue
        x0=max(0,x-3);y0=max(0,y-3)
        roi=np.s_[y0:y+h+3,x0:x+w+3]
        mask=cv2.GaussianBlur(cv2.erode(raw[roi],np.ones((3,3),'uint8')),(0,0),.90)/255
        rgb=result[roi].astype('float32')
        r,g,b=cv2.split(rgb)
        luma=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
        if low!=220:
            local=data[roi]
            u=(16*local[:,:,0].astype('float32')+(local[:,:,3]>>4))/4095
            v=(16*local[:,:,1].astype('float32')+(local[:,:,3]&15))/4095
        if low==100:
            # Bring back the amber body of sectioned dentin while retaining the
            # neutral enamel and the dark cavity from the path-traced exposure.
            body=np.clip((r-b-3)/31,0,1)*np.clip((252-luma)/50,0,1)
            body*=np.clip((luma-48)/65,0,1)
            contrast=np.clip((luma-cv2.GaussianBlur(luma,(0,0),4))*.16,-4,4)
            target=rgb+np.stack((6+contrast,2+contrast,-7+contrast),axis=-1)*body[:,:,None]
            mineral=cv2.remap(mineral_field(),u*639,v*1023,cv2.INTER_LINEAR)
            z=9-21.5*v
            crown=np.clip((z+.9)/1.4,0,1)
            field=crown*np.clip((luma-64)/58,0,1)*np.clip((244-luma)/43,0,1)
            target+=mineral[:,:,None]*field[:,:,None]*np.array([.67,.68,.61],'float32')
            # Light from the vascular tissue diffuses into the wet inner dentin.
            wet=cv2.GaussianBlur(np.float32((r-g>29)&(r-b>23)&(r>115)),(0,0),4.2)
            shadow=np.clip(cv2.GaussianBlur(luma,(0,0),2.3)-luma,0,34)
            target+=(wet*crown)[:,:,None]*(np.array([5,-1,-3],'float32')+.50*shadow[:,:,None])
        elif low==175:
            xx=13.2*u-6.6;zz=9-21.5*v
            px=np.clip((xx+2.95)/5.9,0,1)*511
            py=np.clip((4.1-zz)/4.4,0,1)*383
            micro=cv2.remap(wet_tissue_field(),px,py,cv2.INTER_LINEAR)
            coverage=np.clip((zz+.7)/1.7,0,1)
            thickness=np.clip((211-luma)/105,0,1)
            stain=(.40+.60*np.clip(-micro/28,0,1))*thickness
            target=rgb+coverage[:,:,None]*(micro[:,:,None]*np.array([.43,.56,.48],'float32')+
                                          stain[:,:,None]*np.array([1,-13,-12],'float32'))
            # The thin contact film catches a little light in the deepest
            # shadow at the pulp wall. Preserve the adjacent vessel shadows.
            edge=cv2.GaussianBlur(cv2.inRange(mapping[roi],110,140),(0,0),1.9)/255
            damp=np.clip(cv2.GaussianBlur(luma,(0,0),1.4)-luma,0,50)*edge
            target+=damp[:,:,None]*np.array([1.05,.68,.48],'float32')
        else:
            uv=data[roi][:,:,:2].astype('float32')
            u=np.clip((uv[:,:,0]-23)/173,0,1)*191
            v=np.clip((202-uv[:,:,1])/171,0,1)*191
            photo=cv2.remap(discharge_field(),u,v,cv2.INTER_LINEAR).astype('float32')
            # Keep the changing grazing reflection and contact shadow from Cycles.
            shade=np.clip(.62+.38*luma/146,.63,1.23)
            target=.38*rgb+.62*(photo*shade[:,:,None])
            # A shallow liquid meniscus catches the off-axis operatory light.
            # Angular falloff confines the reflection to the lit part of the lip.
            dist=cv2.distanceTransform(raw[roi],cv2.DIST_L2,5)
            dy,dx=np.gradient(cv2.GaussianBlur(dist,(0,0),1.3))
            incidence=np.clip((-dx+.47*dy)/1.1,0,1)**3
            width=np.clip(np.sqrt(np.count_nonzero(raw[roi]))*.012,.65,2.4)
            rim=np.exp(-.5*((dist-1.75*width)/width)**2)*incidence
            fleck=np.clip((luma-cv2.GaussianBlur(luma,(0,0),3.4)-3)/55,0,.25)
            target+=(252-target)*(.45*rim+fleck)[:,:,None]
        a=mask[:,:,None]
        result[roi]=np.uint8(np.clip(rgb*(1-a)+target*a+.5,0,255))
    return Image.fromarray(result)
