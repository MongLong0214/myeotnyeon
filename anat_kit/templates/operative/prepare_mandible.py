"""Register the CC BY 4.0 G21 CT segmentation to the scene's DBCLS jaw coordinates."""
import argparse
import fcntl
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

RECORD = json.loads(Path(__file__).with_name('library.json').read_text())['ct_mandible']


def prepare(volume, reference, output):
    import numpy as np
    from scipy import ndimage
    from scipy.spatial import cKDTree
    from skimage.measure import marching_cubes

    if hashlib.sha256(volume.read_bytes()).hexdigest() != RECORD['source_sha256']:
        raise ValueError('G21 v2 volume has changed')
    if hashlib.sha256(reference.read_bytes()).hexdigest() != RECORD['registration_reference_sha256']:
        raise ValueError('The DBCLS registration reference has changed')
    mask = np.load(volume, allow_pickle=False)
    if mask.shape != (125, 85, 108) or not np.all((mask == 0) | (mask == 1)):
        raise ValueError('Expected the published binary CT segmentation')
    field = ndimage.gaussian_filter(np.pad(mask, 3), .95)
    vertices, faces, _, _ = marching_cubes(field, .5)
    vertices -= 3
    # The anterior end runs along +axis 1 of the volume, opposite the atlas Y.
    vertices[:, 1] *= -1
    target = np.array([list(map(float, line.split()[1:4]))
                       for line in reference.read_text().splitlines() if line.startswith('v ')])
    # The deposit omits a physical voxel spacing. Fit one isotropic scale to
    # the atlas width. A rigid trimmed ICP fit preserves the segmented shape.
    scale = np.ptp(target[:, 0]) / np.ptp(vertices[:, 0])
    points = vertices.astype(float) * scale
    points += (target.max(0) + target.min(0) - points.max(0) - points.min(0)) / 2
    tree = cKDTree(target)
    for _ in range(80):
        d, nearest = tree.query(points[::3])
        keep = d <= np.quantile(d, .85)
        a, b = points[::3][keep], target[nearest[keep]]
        u, _, vt = np.linalg.svd((a-a.mean(0)).T @ (b-b.mean(0)))
        u[:, -1] *= np.linalg.det(u @ vt)
        rotated = (points-a.mean(0)) @ (u @ vt) + b.mean(0)
        change = np.max(np.linalg.norm(points-rotated, axis=1))
        points = rotated
        if change < .001:
            break
    error = tree.query(points)[0]
    # A reflected axis reverses winding. Orient the resulting closed shell outward.
    a,b,c = points[faces].transpose(1,0,2)
    if np.einsum('ij,ij->', a, np.cross(b,c)) < 0:
        faces = faces[:, ::-1]
    np.savez_compressed(output, vertices=points.astype('float32'), faces=faces.astype('int32'))
    print(f'{len(points)} vertices, {len(faces)} faces, atlas scale {scale:.5f} mm/voxel, '
          f'atlas nearest-surface distance median {np.median(error):.2f} mm, P90 {np.quantile(error,.9):.2f} mm')


def ensure_registered(cache, reference):
    """Restore the local render asset from the public release on a fresh checkout."""
    path = Path(__file__).parent/RECORD['mesh']
    cache.mkdir(parents=True, exist_ok=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    key=hashlib.sha256(str(path.resolve()).encode()).hexdigest()
    with (Path(tempfile.gettempdir())/('operative-mandible-'+key+'.lock')).open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if path.exists():
            if hashlib.sha256(path.read_bytes()).hexdigest() != RECORD['mesh_sha256']:
                raise ValueError('The installed G21 surface changed')
            return path
        source = cache/'g21-all.npy'
        with tempfile.TemporaryDirectory(dir=path.parent) as scratch:
            scratch = Path(scratch)
            if not source.exists():
                with tempfile.TemporaryDirectory(dir=cache) as staging:
                    download=Path(staging)/'download.npy'
                    with urllib.request.urlopen(RECORD['source_url'], timeout=90) as response, download.open('wb') as dest:
                        shutil.copyfileobj(response,dest)
                    if hashlib.sha256(download.read_bytes()).hexdigest() != RECORD['source_sha256']:
                        raise ValueError('Publisher download differs from the registered G21 file')
                    download.replace(source)
            result = scratch/'ct_mandible.npz'
            try:
                prepare(source,reference,result)
            except ModuleNotFoundError:
                subprocess.run(['uv','run','--no-project','--isolated','--python',sys.executable,
                                '--with','numpy==2.5.4','--with','scipy==1.18.1','--with','scikit-image==0.26.0',
                                'python',str(Path(__file__).resolve()),source,reference,result],check=True)
            if hashlib.sha256(result.read_bytes()).hexdigest() != RECORD['mesh_sha256']:
                raise ValueError('Reconstructed CT surface differs from the approved derivative')
            result.replace(path)
    return path


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('volume','reference','output'):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    prepare(args.volume,args.reference,args.output)
