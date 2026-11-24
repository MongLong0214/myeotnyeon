"""Reformat a labelled clinical mandible around the registered operative nerve."""
from pathlib import Path
import json

import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import PchipInterpolator

HERE = Path(__file__).resolve().parent
FIT = HERE/'evidence/mandibular_section_fit.json'


def surface_points(mask, affine, label):
    import nibabel as nib
    from skimage.measure import marching_cubes
    indices = np.argwhere(mask==label)
    lo,hi = indices.min(0)-2,indices.max(0)+3
    selected = mask[tuple(slice(a,b) for a,b in zip(lo,hi))]==label
    smooth = ndi.gaussian_filter(selected.astype('f4'),.70)
    vertices = marching_cubes(smooth,.5)[0]+lo
    return nib.affines.apply_affine(affine,vertices).astype('f4')


def stations(points):
    ys = np.arange(np.ceil(points[:,1].min()+1),np.floor(points[:,1].max()),.65)
    centres = []
    for y in ys:
        band = points[abs(points[:,1]-y)<.68]
        if len(band):
            centres.append([y,*((band[:,[0,2]].max(0)+band[:,[0,2]].min(0))/2)])
    centres = np.array(centres)
    centres[:,1:] = ndi.gaussian_filter1d(centres[:,1:],2.1,axis=0)
    return centres


def centre_at(stations, y):
    yy = stations[:,0]
    return PchipInterpolator(yy,stations[:,1:])(np.clip(y,yy[0],yy[-1]))


def exposed_canal_plane(axis,y,z):
    # Stop the cut obliquely at each end of the exposed canal. The remaining
    # roof comes from the same labelled bone and attenuation as the recess.
    height=z-axis[...,1]
    mesial=2.75/(1+np.exp((y+43.1)/.98))*np.exp(-((height+.8)/7.5)**4)
    distal=2.55/(1+np.exp(-(y+29.05)/1.16))*np.exp(-((height-1.1)/4.5)**2)
    return axis[...,0]+.16+mesial+distal


def smooth_section_outline(vertices, faces, canal):
    # Keep the matched canal untouched. Elsewhere smooth only within the
    # subvoxel uncertainty of the 0.28 mm displayed section.
    from scipy.sparse import coo_matrix
    edges = np.concatenate((faces[:, :2], faces[:, 1:], faces[:, ::2]))
    edges = np.unique(np.sort(edges,axis=1),axis=0)
    a,b = edges.T
    adjacency = coo_matrix((np.ones(2*len(a)),(np.r_[a,b],np.r_[b,a])),
                           shape=(len(vertices),len(vertices))).tocsr()
    degree = adjacency.sum(axis=1).A
    source = vertices.copy()
    axis = centre_at(canal,source[:,1])
    radial = np.linalg.norm(source[:,[0,2]]-axis,axis=1)
    weight = np.clip((radial-2.2)/1.2,0.,1.)[:,None]
    cut = abs(source[:,0]-exposed_canal_plane(axis,source[:,1],source[:,2]))<.018
    for _ in range(9):
        proposed = vertices+.58*(adjacency@vertices/degree-vertices)
        proposed[cut,0] = exposed_canal_plane(centre_at(canal,proposed[cut,1]),proposed[cut,1],proposed[cut,2])
        delta = proposed-source
        vertices = source+delta*np.minimum(1.,.19/np.maximum(np.linalg.norm(delta,axis=1)[:,None],1e-9))*weight
    displacement = np.linalg.norm(vertices-source,axis=1)
    if displacement.max()>.19001 or displacement[radial<=2.2].max(initial=0)>.00001:
        raise ValueError('Section smoothing changed a protected landmark')
    return vertices,displacement.max()


def rebuild(directory, output):
    import nibabel as nib
    from skimage.measure import marching_cubes
    from canal_scan import SOURCE,digest
    paths = [directory/(n+'0008.nii.gz') for n in ('label','img')]
    for path in paths:
        if digest(path)!=SOURCE[path.name]:
            raise ValueError('Unregistered clinical volume '+path.name)
    labels,image = [nib.load(path) for path in paths]
    if not np.array_equal(labels.affine,image.affine):
        raise ValueError('Acquisition and mandibular segmentation disagree')
    fit = json.loads(FIT.read_text())
    basis,scale,centre,translation = [np.array(fit[k]) for k in ('basis','scale','center','translate')]
    native = np.array(fit['native_canal_stations_mm'])
    raw,attenuation = np.asarray(labels.dataobj),np.asarray(image.dataobj)
    canal,molar = [(surface_points(raw,labels.affine,k)-centre)@basis*scale+translation for k in (36,25)]
    clinical = stations(canal)
    offset = (molar.max(0)+molar.min(0))/2-fit['native_second_molar_center_mm']
    low,high,step = np.array([13.,-61.,1502.]),np.array([50.,1.,1551.]),.28
    grid = np.stack(np.meshgrid(*[np.arange(a,b+step,step) for a,b in zip(low,high)],indexing='ij'),axis=-1)
    # The y map depends only on y, z on (y,z), and x is a lateral shear.
    # Its Jacobian is triangular. Check positivity throughout the volume.
    mapped = grid.copy()
    tooth_weight = np.exp(-((grid[...,1]+46.)/7.)**2)
    mapped[...,1] += tooth_weight*offset[1]
    target = centre_at(native,grid[...,1])
    displacement = centre_at(clinical,mapped[...,1])-target
    width = np.maximum(8.,2*abs(displacement[...,1]-tooth_weight*offset[2]))
    nerve_weight = np.exp(-((grid[...,2]-target[...,1])/width)**2)
    for i,coordinate in enumerate((0,2)):
        mapped[...,coordinate] += nerve_weight*displacement[...,i]+(1-nerve_weight)*tooth_weight*offset[coordinate]
    det = np.gradient(mapped[...,1],step,axis=1)*np.gradient(mapped[...,2],step,axis=2)
    if det.min()<=0:
        raise ValueError('Folding in the registered mandible')
    patient = ((mapped-translation)/scale)@basis.T+centre
    inverse = np.linalg.inv(labels.affine)
    voxels = (patient@inverse[:3,:3].T+inverse[:3,3]).transpose(3,0,1,2)
    ids = ndi.map_coordinates(raw,voxels,order=0,mode='constant')
    gray = ndi.map_coordinates(attenuation,voxels,order=1,mode='nearest')
    bone = ndi.gaussian_filter((ids==2).astype('f4'),.80)>.48
    signed = (ndi.distance_transform_edt(bone)-ndi.distance_transform_edt(~bone))*step
    cut = exposed_canal_plane(target,grid[...,1],grid[...,2])-grid[...,0]
    field = np.minimum(ndi.gaussian_filter(signed,.60),cut)
    for i in range(3):
        field = np.minimum(field,np.minimum(grid[...,i]-low[i]-.2,high[i]-.2-grid[...,i]))
    v,f,*_ = marching_cubes(field,0)
    v = v*step+low
    tri = v[f]-v.mean(0)
    if np.einsum('ij,ij->',tri[:,0],np.cross(tri[:,1],tri[:,2]))<0:
        f = f[:,::-1]
    v,max_smoothing = smooth_section_outline(v,f,native)
    signal = ndi.map_coordinates(gray.astype('f4'),((v-low)/step).T,order=1,mode='nearest')
    inner = abs(exposed_canal_plane(centre_at(native,v[:,1]),v[:,1],v[:,2])-v[:,0])<.28
    np.savez_compressed(output,vertices=v.astype('f4'),faces=f.astype('i4'),signal=signal,
                        section=inner.astype('i1'),max_outline_adjustment_mm=max_smoothing,jacobian_range=np.array([det.min(),det.max()]))


def prepared(root):
    import fcntl
    import hashlib
    import subprocess
    import sys
    import tempfile
    from canal_scan import restore_volume
    from recipe import LIB,digest
    source = LIB['clinical_cbct']
    originals = root.parent/'dentvoxel'
    restore_volume(originals,HERE/source['file'],source['sha256'])
    key = hashlib.sha256((source['sha256']+digest(FIT)+digest(Path(__file__))).encode()).hexdigest()
    assets = root.parent/'assets'
    assets.mkdir(exist_ok=True)
    dest = assets/('mandibular-section-'+key+'.npz')
    with dest.with_suffix('.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if not dest.is_file():
            with tempfile.TemporaryDirectory(dir=assets) as tmp:
                output = Path(tmp)/dest.name
                subprocess.run(['uv','run','--no-project','--python',sys.executable,
                    '--with','nibabel==5.5.0','--with','scikit-image==0.26.0','--with','scipy==1.18.1',
                    '--with','numpy==2.5.4','--with','pillow','python',str(Path(__file__).resolve()),originals,output],check=True)
                output.replace(dest)
    return dest


if __name__=='__main__':
    import sys
    rebuild(*map(Path,sys.argv[1:]))
