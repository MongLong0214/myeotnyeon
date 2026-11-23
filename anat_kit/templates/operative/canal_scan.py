"""Sample an oblique CBCT slab and its co-registered mandibular canal label."""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
COUNT = 36
SOURCE = {'title':'DentVoxel: a fully annotated dental CBCT dataset with 38 instance anatomical structures',
          'authors':['You Zhou','Yan Xu','Mihai-Adrian Tarce'],'doi':'10.6084/m9.figshare.31239889.v4',
          'licence':'CC BY 4.0','licence_url':'https://creativecommons.org/licenses/by/4.0/',
          'archive_file':71291560,'archive_md5':'3c8b9ba87d54adbbd99aaf2b4fc70135','case':'0008',
          'img0008.nii.gz':'ce0ebddec7c6a2d1281afa36f6c4df2cc5663039ee4ae59b03fa4b1ea0615bff',
          'label0008.nii.gz':'19e29747e7e2a8342fd72125230fc8d0e3ab124135ed29f4a50c305d6477fae1'}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def extract(directory,output):
    import nibabel as nib
    image,labels = (directory/(s+'0008.nii.gz') for s in ('img','label'))
    for path in (image,labels):
        if digest(path)!=SOURCE[path.name]:
            raise ValueError('Unregistered CBCT source '+path.name)
    img,lab = nib.load(image),nib.load(labels)
    if not np.array_equal(img.affine,lab.affine):
        raise ValueError('CBCT and segmentation occupy different patient coordinates')
    vol,mask = np.asarray(img.dataobj),np.asarray(lab.dataobj)
    teeth = [nib.affines.apply_affine(lab.affine,np.argwhere(mask==i)) for i in (25,26)]
    centre = teeth[1].mean(axis=0)
    axis = np.linalg.svd(teeth[1]-centre,full_matrices=False)[2][0]
    axis *= np.sign(axis@(centre-teeth[0].mean(axis=0)))
    axis[2] = 0
    axis /= np.linalg.norm(axis)
    normal = np.cross(axis,[0,0,1])
    normal *= -np.sign(normal[0])
    window = [np.percentile(vol[mask==2],15),np.percentile(vol[mask==26],97)]
    corners = np.array([centre+x*axis+[0,0,z]+d*normal for x in (-22,21) for z in (-37,36) for d in (-3,6)])
    voxels = nib.affines.apply_affine(np.linalg.inv(img.affine),corners)
    lo = np.maximum(np.floor(voxels.min(axis=0)).astype(int)-2,0)
    hi = np.minimum(np.ceil(voxels.max(axis=0)).astype(int)+3,vol.shape)
    slices = tuple(slice(a,b) for a,b in zip(lo,hi))
    affine = img.affine.copy()
    affine[:3,3] = nib.affines.apply_affine(affine,lo)
    np.savez_compressed(output,density=vol[slices],labels=mask[slices],affine=affine,centre=centre,
                        horizontal=axis,normal=normal,window=window,voxel_origin=lo)


def image_plane(data,pose,size):
    w,h = size
    u = pose/(COUNT-1)
    depth = 1.35+1.30*u
    width = 35.5-.8*u
    up = np.array([0,0,1])
    dx = (np.arange(w)+.5)/w-.5
    dy = .5-(np.arange(h)+.5)/h
    centre = data['centre']-data['horizontal']*1.2+up*.4
    xyz = (centre+depth*data['normal']+width*dx[None,:,None]*data['horizontal']+
           width*h/w*dy[:,None,None]*up)
    inv = np.linalg.inv(data['affine'])
    ijk = (xyz@inv[:3,:3].T+inv[:3,3]).transpose(2,0,1)
    density = ndimage.map_coordinates(data['density'],ijk,order=1,mode='nearest')
    window = data['window']
    grey = (np.clip((density-window[0])/(window[1]-window[0]),0,1)**.88*255).astype(np.uint8)
    ids = ndimage.map_coordinates(data['labels'],ijk,order=0,mode='nearest')
    # The contour is computed from the author-supplied label in each slice.
    # Subvoxel interpolation smooths the annotation at the acquired resolution.
    canal = ndimage.map_coordinates(data['canal'],ijk,order=1,mode='nearest')
    stroke = (.54*np.exp(-((canal-.5)/.16)**2))[...,None]
    color = (1-stroke)*grey[:,:,None]+stroke*np.array([250,185,93])
    return Image.fromarray(color.astype(np.uint8)),ids,canal


def generate(path,output,poses,size,mode):
    with np.load(path,allow_pickle=False) as source:
        data = dict(source)
    data['canal'] = ndimage.gaussian_filter((data['labels']==36).astype('f4'),.68)
    rows = []
    # Track the canal at a common longitudinal station in every displayed slice.
    if mode=='audit':
        probes = [image_plane(data,i,size) for i in range(COUNT)]
        h,w = probes[0][1].shape
        fields = np.stack([ndimage.distance_transform_edt(p[1]==36) for p in probes])
        region = fields[:,int(.49*h):int(.82*h),:]
        # Hold the same posterior station while the scan crosses the canal.
        # Its vertical centre follows the actual segmentation in each plane.
        support = region.max(axis=1).min(axis=0)
        columns = np.arange(w)
        support[(columns<.58*w)|(columns>.77*w)] = 0
        x = int(np.argmax(support-.006*abs(columns-.69*w)))
        ys = region[:,:,x].argmax(axis=1)+int(.49*h)
        ys = np.rint(ndimage.gaussian_filter1d(ys.astype(float),1.2)).astype(int)
        if min(fields[i,y,x] for i,y in enumerate(ys))<4:
            raise ValueError('The canal label cannot contain its leader across the sweep')
    for pose in poses:
        im,ids,canal = probes[pose] if mode=='audit' else image_plane(data,pose,size)
        if mode=='render':
            temp = output/f'working-{pose}.png'
            im.save(temp)
            temp.replace(output/f'{pose:04}.png')
        else:
            y = int(ys[pose])
            counts = {str(i):int((ids==i).sum()) for i in (25,26,36)}
            if ids[y,x]!=36 or min(counts.values())<30:
                raise ValueError(('Lost the canal or a molar from the CBCT plane',pose,counts))
            marker = dict(label='아래턱관',side='right',x=(x+.5)*540/size[0],y=(y+.5)*960/size[1])
            rows.append(dict(f=pose,original=pose,can_reuse=False,depths=[],gaps=[],tissue_gap=None,leader=marker,
                       labelled_pixels=counts,canal_dot_clearance_px=round(float(fields[pose,y,x]),2)))
    if mode=='audit':
        info = dict(frames=rows,excluded=['Mandible','RimOut','RimRam','M2Septum','GumLayer','CanalPlug'],
                    clinical_cbct=dict(**SOURCE,derivative_sha256=digest(path),basis='Native paired CBCT and instance mask. FDI 37 and 38 are labels 25 and 26. Left mandibular canal is label 36.',
                          scope='Separate clinical example. The canal is segmented, the nerve itself is not resolved.'))
        (output/'geometry.json').write_text(json.dumps(info,ensure_ascii=False))


def restore_volume(directory,source,expected):
    import fcntl
    import subprocess
    import sys
    import tempfile
    import urllib.request
    import zlib
    directory.mkdir(parents=True,exist_ok=True)
    # Byte intervals are the two deflated ZIP members in Figshare file 71291560.
    # The source SHA-256 below is checked on the reconstructed NIfTI file.
    members = {'label0008.nii.gz':(2807660,718257),'img0008.nii.gz':(2327373477,88178616)}
    with (directory/'cbct.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        for name,(offset,size) in members.items():
            path = directory/name
            if path.is_file() and digest(path)==SOURCE[name]:
                continue
            with tempfile.TemporaryDirectory(dir=directory) as tmp:
                staged = Path(tmp)/name
                inflate = zlib.decompressobj(-15)
                with staged.open('wb') as dest:
                    for start in range(offset,offset+size,4<<20):
                        end = min(offset+size,start+(4<<20))-1
                        url = f"https://ndownloader.figshare.com/files/{SOURCE['archive_file']}?select={start}-{end}"
                        req = urllib.request.Request(url,headers={'Range':f'bytes={start}-{end}'})
                        with urllib.request.urlopen(req,timeout=60) as response:
                            expected_range = f'bytes {start}-{end}/8799308259'
                            if response.status!=206 or response.headers.get('Content-Range')!=expected_range:
                                raise ValueError('The publisher returned a different CBCT archive range')
                            dest.write(inflate.decompress(response.read()))
                    dest.write(inflate.flush())
                if not inflate.eof or digest(staged)!=SOURCE[name]:
                    raise ValueError('Public CBCT source differs from the registered NIfTI file')
                staged.replace(path)
        if source.is_file():
            if digest(source)!=expected:
                raise ValueError('Clinical scan derivative has changed')
            return
        with tempfile.TemporaryDirectory(dir=source.parent) as tmp:
            staged = Path(tmp)/source.name
            try:
                extract(directory,staged)
            except ModuleNotFoundError:
                subprocess.run(['uv','run','--isolated','--no-project','--python',sys.executable,
                                '--with','numpy==2.5.4','--with','nibabel==5.5.0','--with','scipy==1.18.1',
                                '--with','pillow','python',str(Path(__file__).resolve()),directory,staged],check=True)
            if digest(staged)!=expected:
                raise ValueError('CBCT reconstruction differs from its registered source crop')
            staged.replace(source)


def load_range(root,mode,frames,size):
    import fcntl
    import tempfile
    from recipe import LIB,read,save
    from render import intact
    info = LIB['clinical_cbct']
    source = HERE/info['file']
    restore_volume(root.parent/'dentvoxel',source,info['sha256'])
    key = hashlib.sha256((info['sha256']+digest(Path(__file__))).encode()).hexdigest()
    if mode=='render' and size!=(360,640):
        key+=f'-{size[0]}x{size[1]}'
    output = root/key
    output.mkdir(exist_ok=True)
    with (output/'range.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        geometry = output/'geometry.json'
        if mode=='audit':
            if geometry.is_file() and len(read(geometry)['frames'])==COUNT:
                return output,0
            with tempfile.TemporaryDirectory(dir=output) as tmp:
                stage = Path(tmp)
                generate(source,stage,range(COUNT),(360,640),mode)
                save(output/'audit.json',dict(shot='canal_scan',catalog_shot='canal_scan',start=1,
                                              source=info,mode='audit'))
                (stage/'geometry.json').replace(geometry)
            return output,0
        missing = [f for f in frames if not intact(output/f'{f:04}.png',size)]
        if missing:
            generate(source,output,missing,size,mode)
        return output,len(missing)


if __name__=='__main__':
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('directory',type=Path)
    p.add_argument('output',type=Path)
    args = p.parse_args()
    extract(args.directory,args.output)
