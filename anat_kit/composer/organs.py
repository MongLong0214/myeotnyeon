"""Subject kind tube_into_body: distance fields, the lumen, the cut surface and the named landmarks, all derived from two meshes.

Nothing here is specific to an organ pair: the junction, the tube's axis and centreline, the way into the body and the cut
surface are measured from the meshes. Run with the production Python (NumPy, SciPy, trimesh); Blender only reads landmarks.json.
"""
import json
import sys
import numpy as np
import paths
sys.path.insert(0, str(paths.DEPS)); sys.path.insert(0, str(paths.DEPS / '.cache/deps'))

VOC = json.loads((paths.HERE / 'vocabulary.json').read_text())
H = 1.0
WALL = dict(tube=3.1, body=4.2, channel=2.6)        # wall thickness of the tube and the body, radius of the open channel, mm


def subject(plan):
    """The plan's subject with mesh names; a plan may give FJ ids or the vocabulary's names."""
    sub = dict(plan.get('subject', {})); ids = {v: k for k, v in VOC['meshes'].items()}
    for k in ('tube', 'body'): sub[k] = ids.get(sub.get(k), sub.get(k))
    return sub


def supported(plan):
    sub = subject(plan)
    return sub.get('kind') in VOC['subjects'] and dict(tube=sub.get('tube'), body=sub.get('body')) in VOC['subjects'][sub['kind']]['supported']


def meshes(plan):
    sub = subject(plan)
    if not supported(plan): raise ValueError(f"subject {sub} is not supported; supported: {VOC['subjects']['tube_into_body']['supported']}")
    return int(VOC['meshes'][sub['tube']][2:]), int(VOC['meshes'][sub['body']][2:])


def base_fields(plan):
    """Smoothed distance fields of tube and body on a 1 mm grid around both, cached."""
    import trimesh
    from scipy import ndimage as ndi
    import sections as S
    p = paths.CACHE / 'fields.npz'
    if not p.exists():
        tube, body = meshes(plan)
        m = [trimesh.load_mesh(paths.MESHES / f'FJ{n}.obj', process=True) for n in (tube, body)]
        lo = np.floor(np.minimum(m[0].bounds[0], m[1].bounds[0])) - 14; hi = np.ceil(np.maximum(m[0].bounds[1], m[1].bounds[1])) + 14
        hi[2] = min(hi[2], lo[2] + 310)             # a long tube is followed 300 mm at most
        axes = [np.arange(a, b, H, dtype='f') for a, b in zip(lo, hi)]
        t = ndi.gaussian_filter(S.sdf_mesh(m[0], axes), 1.6); b = ndi.gaussian_filter(S.sdf_mesh(m[1], axes), 2.2)
        paths.CACHE.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(p, tube=t, body=b, x=axes[0], y=axes[1], z=axes[2])
    d = np.load(p)
    return [d['x'], d['y'], d['z']], d['tube'], d['body']


def landmarks(plan):
    """Junction, axis, centreline, way into the body, body centre, resting level and the cut surface, measured once."""
    p = paths.CACHE / 'landmarks.json'
    if p.exists(): return json.loads(p.read_text())
    from scipy.interpolate import RBFInterpolator
    axes, t, b = base_fields(plan)
    X, Y, Z = np.meshgrid(*axes, indexing='ij'); P = np.stack([X, Y, Z], -1)
    both = (t > 0) & (b > 0)
    if both.sum() < 20: raise ValueError('the tube does not reach the body in these meshes; this pair cannot be composed as tube_into_body')
    j0 = P[both].mean(0)
    grad = np.stack(np.gradient(b), -1)
    near = (t > 0) & (b < 0) & (np.linalg.norm(P - j0, axis=-1) < 38)
    pts = P[near] - j0; axis = np.linalg.svd(pts - pts.mean(0), full_matrices=False)[2][0]
    if axis @ pts.mean(0) < 0: axis = -axis
    along = (P - j0) @ axis

    def slab(a, c): return P[(t > 0) & (along > a) & (along < c) & (np.linalg.norm(P - j0, axis=-1) < 45)].mean(0)
    les = slab(3, 6); p0 = slab(22, 26)
    i = tuple(int(round(float(les[k] - axes[k][0]) / H)) for k in range(3)); into = grad[i] / (np.linalg.norm(grad[i]) + 1e-9)
    p2 = les + 14 * into
    centre = []
    for k, z in enumerate(axes[2]):
        m = t[:, :, k] > 0
        if z >= les[2] - 8 and m.sum() > 12:
            xs, ys = np.where(m); centre.append([float(z), float(axes[0][xs].mean()), float(axes[1][ys].mean())])
    bc = P[np.unravel_index(np.argmax(b), b.shape)]
    ctrl = [(x, y, z) for z, x, y in centre[::6]] + [tuple(p2)]
    ctrl += [(bc[0] + dx, bc[1], bc[2] + dz) for dx, dz in ((0, 0), (40, -10), (-30, -50), (0, -65), (45, 40), (0, 45))]
    ctrl += [(x + dx, y, z) for z, x, y in centre[12::18] for dx in (-34, 34)]
    c = np.array(ctrl, float)
    f = RBFInterpolator(c[:, [0, 2]], c[:, 1], kernel='thin_plate_spline', smoothing=2.0)
    gx, gz = axes[0][::4], axes[2][::4]
    table = f(np.stack(np.meshgrid(gx, gz, indexing='ij'), -1).reshape(-1, 2)).reshape(len(gx), len(gz))
    out = dict(junction=les.tolist(), axis=((p0 - les) / np.linalg.norm(p0 - les)).tolist(), p0=p0.tolist(), p2=p2.tolist(), centreline=centre, body=bc.tolist(),
               level=float(p2[2] - 3.), cut=dict(x=gx.tolist(), z=gz.tolist(), y=np.round(table, 2).tolist()), box=[[float(a[0]), float(a[-1])] for a in axes])
    p.write_text(json.dumps(out))
    return out


def cut_y(lm, x, z):
    """Depth of the cut surface at (x, z), bilinear in the stored table (works in Blender's Python too)."""
    gx, gz, t = np.array(lm['cut']['x']), np.array(lm['cut']['z']), np.array(lm['cut']['y'])
    fx = np.clip((np.asarray(x, float) - gx[0]) / (gx[1] - gx[0]), 0, len(gx) - 1.001); fz = np.clip((np.asarray(z, float) - gz[0]) / (gz[1] - gz[0]), 0, len(gz) - 1.001)
    i, k = fx.astype(int), fz.astype(int); u, v = fx - i, fz - k
    return t[i, k] * (1 - u) * (1 - v) + t[i + 1, k] * u * (1 - v) + t[i, k + 1] * (1 - u) * v + t[i + 1, k + 1] * u * v


def fields(plan, axes):
    """Outer surface, lumen, distance from the channel through the junction, body and tube fields, and the cut (positive = kept)."""
    from scipy import ndimage as ndi
    base, t0, b0 = base_fields(plan); lm = landmarks(plan)
    idx = np.meshgrid(*[(a - g[0]) / H for a, g in zip(axes, base)], indexing='ij')
    t, b = (ndi.map_coordinates(f, idx, order=1, mode='nearest').astype('f') for f in (t0, b0))
    x, y, z = np.ix_(*axes)

    def capsule(p, q):
        p, q = np.array(p), np.array(q); d = q - p; L = float(d @ d)
        s = np.clip(((x - p[0]) * d[0] + (y - p[1]) * d[1] + (z - p[2]) * d[2]) / L, 0, 1)
        return np.sqrt((x - p[0] - s * d[0]) ** 2 + (y - p[1] - s * d[1]) ** 2 + (z - p[2] - s * d[2]) ** 2)
    path = np.minimum(capsule(lm['p0'], lm['junction']), capsule(lm['junction'], lm['p2']))
    outer = np.maximum(b, t)
    k = 5.; outer = outer + np.maximum(k - np.abs(b - t), 0) ** 2 / (4 * k) * (path < 30)
    folds = 1.7 * np.maximum(0, np.sin(.36 * x + .22 * z + 1.1 * np.sin(.05 * y))) * np.clip((b - 4) / 6, 0, 1) ** .5
    lumen = np.maximum(np.maximum(b - WALL['body'] - folds, t - WALL['tube']), WALL['channel'] - path)
    nx, nz = len(axes[0]), len(axes[2])
    face = y - cut_y(lm, np.broadcast_to(x[:, 0, :], (nx, nz)), np.broadcast_to(z[:, 0, :], (nx, nz)))[:, None, :].astype('f')
    return dict(outer=outer, lumen=lumen, path=path, body=b, tube=t, face=face)
