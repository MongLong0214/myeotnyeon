"""Extract the native CBCT signal and low-attenuation interior of the registered third molar."""
import hashlib
from pathlib import Path
import tempfile

import numpy as np
from scipy import ndimage


def prepare(cache):
    from recipe import HERE,LIB,digest
    from canal_scan import restore_volume
    item = LIB['clinical_cbct']
    source = HERE/item['file']
    restore_volume(cache.parent/'dentvoxel',source,item['sha256'])
    key = hashlib.sha256((item['sha256']+digest(Path(__file__))).encode()).hexdigest()
    out = cache.parent/'assets'/('root-attenuation-'+key+'.npz')
    if out.exists():
        return out
    with np.load(source,allow_pickle=False) as volume:
        indices = np.argwhere(volume['labels']==26)
        lo,hi = indices.min(0)-4,indices.max(0)+5
        if np.any(lo<0) or np.any(hi>volume['labels'].shape):
            raise ValueError('The CBCT crop truncates the illustrated donor molar')
        window = tuple(slice(a,b) for a,b in zip(lo,hi))
        tooth = volume['labels'][window]==26
        density = volume['density'][window]
        affine = volume['affine'].copy()
    affine[:3,3] += affine[:3,:3]@lo
    spacing = np.linalg.norm(affine[:3,:3],axis=0)
    depth = ndimage.distance_transform_edt(tooth,sampling=spacing)
    # Lower of the two three-class Otsu thresholds measured inside this
    # case's tooth, more than 1.15 mm from its segmented external surface.
    low = density<1471.5547
    components,_ = ndimage.label(low&(depth>1.15))
    pulp = ndimage.binary_propagation(components==np.bincount(components.ravel())[1:].argmax()+1,
                                      mask=low&(depth>.44))
    signed = ndimage.distance_transform_edt(pulp,sampling=spacing)-ndimage.distance_transform_edt(~pulp,sampling=spacing)
    interior = ndimage.gaussian_filter(signed,.72)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        staged = Path(tmp)/out.name
        np.savez_compressed(staged,density=density,interior_mm=interior.astype('f4'),affine=affine)
        staged.replace(out)
    return out
