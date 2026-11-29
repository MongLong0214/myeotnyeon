"""Meshes of the reflux episode from BodyParts3D FJ2563 (oesophagus) and FJ2564 (stomach), millimetres.

    python geometry.py static        wall, mucosa, uncut exterior
    python geometry.py fluid A B     gastric contents and refluxed column for frames A..B-1 (run several ranges in parallel)

The organs are low-polygon closed surfaces; their signed distance fields are smoothed, hollowed to a wall of anatomical
thickness with rugal folds, joined at the cardia and cut on a plane through the oesophageal axis and the gastric body.
"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
RC = HERE.parents[1] / 'anat_rootcanal/production'
sys.path.insert(0, str(RC)); sys.path.insert(0, str(RC / '.cache/deps')); sys.path.insert(0, str(HERE))
import numpy as np
import trimesh
from scipy import ndimage as ndi
import sections as S
import motion as M

CACHE = HERE / '.cache'
S.CACHE = CACHE
ROOT = HERE.parents[2] / 'research/anatomy3d/bodyparts3d_4.0/obj/isa_BP3D_4.0_obj_99'
BOX = [(-48, 124), (-206, -52), (1028, 1336)]
H = 1.0


def grid(h=H, box=BOX): return [np.arange(a, b, h, dtype='f') for a, b in box]


def organ(num, axes, sigma):
    m = trimesh.load_mesh(ROOT / f'FJ{num}.obj', process=True)
    return ndi.gaussian_filter(S.sdf_mesh(m, axes), sigma / (axes[0][1] - axes[0][0]))


def fields(axes):
    """Outer surface and lumen (positive inside), cached on the 1 mm grid and resampled for finer crops."""
    p = CACHE / 'fields.npz'
    base = grid()
    if not p.exists():
        st, es = organ(2564, base, 2.2), organ(2563, base, 1.6)
        np.savez_compressed(p, st=st, es=es)
    d = np.load(p)
    idx = np.meshgrid(*[(a - b[0]) / H for a, b in zip(axes, base)], indexing='ij')
    st, es = (ndi.map_coordinates(d[k], idx, order=1, mode='nearest').astype('f') for k in ('st', 'es'))
    x, y, z = np.ix_(*axes)

    def capsule(p, q):
        d = q - p; L = float(d @ d)
        t = np.clip(((x - p[0]) * d[0] + (y - p[1]) * d[1] + (z - p[2]) * d[2]) / L, 0, 1)
        return np.sqrt((x - p[0] - t * d[0]) ** 2 + (y - p[1] - t * d[1]) ** 2 + (z - p[2] - t * d[2]) ** 2)
    path = np.minimum(capsule(M.P0, M.LES), capsule(M.LES, M.P2))      # distance from the lumen path through the cardia
    outer = np.maximum(st, es)
    k = 5.; outer = outer + np.maximum(k - np.abs(st - es), 0) ** 2 / (4 * k) * (path < 30)   # soft fillet where the organs meet
    rugae = 1.7 * np.maximum(0, np.sin(.36 * x + .22 * z + 1.1 * np.sin(.05 * y))) * np.clip((st - 4) / 6, 0, 1) ** .5
    lumen = np.maximum(np.maximum(st - 4.2 - rugae, es - 3.1), 2.6 - path)   # the sphincter cuff (build.py) closes the channel
    return outer, lumen, path, st, es


def cut(x, y, z):
    """Positive behind the cut surface (kept). The surface follows the oesophageal centreline, the channel through the cardia
    and the middle of the gastric body, so one curved longitudinal section opens all three."""
    from scipy.interpolate import RBFInterpolator
    line = [(16.3, -116.1, 1120), (15.6, -115.7, 1124), (14.4, -114.1, 1128), (10.5, -108.8, 1136), (7.9, -103.2, 1144), (6, -98, 1152), (2, -83, 1186), (1, -74, 1219),
            (0, -71, 1253), (0, -73, 1287), (1, -81, 1321), (0, -86, 1340)]
    pts = line + [tuple(M.P2), (64, -131, 1112), (100, -131, 1100), (30, -132, 1060), (64, -131, 1045), (-30, -78, 1253), (30, -64, 1253), (-30, -90, 1186), (40, -76, 1186),
                  (-30, -80, 1321), (30, -82, 1321), (110, -131, 1150), (-40, -118, 1100), (-40, -110, 1140), (60, -110, 1160)]
    p = np.array(pts, float)
    f = RBFInterpolator(p[:, [0, 2]], p[:, 1], kernel='thin_plate_spline', smoothing=2.0)
    xs, zs = np.asarray(x).ravel(), np.asarray(z).ravel()
    surf = f(np.stack(np.meshgrid(xs, zs, indexing='ij'), -1).reshape(-1, 2)).reshape(len(xs), 1, len(zs)).astype('f')
    return y - surf


FINE = [(-34, 112), (-204, -56), (1034, 1336)]


def static():
    axes = grid(.7, FINE); x, y, z = np.ix_(*axes)
    outer, lumen, path, st, es = fields(axes)
    face = cut(x, y, z)
    wall = np.minimum(outer, -lumen)
    S.save('wall', np.minimum(wall, face), axes, .88)
    S.save('mucosa', np.minimum.reduce([wall + .12, face + .12, 1.3 + lumen]), axes, .86)
    print('wall voxels', int((wall > 0).sum()), 'lumen voxels', int((lumen > 0).sum()))
    (CACHE / 'STATIC_DONE').write_text('ok')


def slosh(x, y, f):
    """Free surface of the gastric contents: travelling waves, and a swell under the cardia while the sphincter is open."""
    swell = 5.5 * M.opening(f) * np.exp(-((x - M.P2[0]) ** 2 + (y - M.P2[1]) ** 2) / 14. ** 2)
    return (M.stomach_level(f) + 2.0 * np.sin(.085 * x + .21 * f) + 1.3 * np.sin(.12 * y - .17 * f + 1.) + .9 * np.sin(.19 * x + .1 * y + .33 * f) + swell)


def fluid(a, b):
    """Gastric contents (1 mm grid) and the refluxed column with the sphincter cuff (0.5 mm grid around the cardia), per frame."""
    body = grid(1.0, [(-32, 110), (-202, -84), (1036, 1136)]); x, y, z = np.ix_(*body)
    outer, lumen, path, st, es = fields(body); room = np.minimum(lumen - .25, cut(x, y, z) + .04)
    gastric = np.minimum(room, st - 4.0)                 # only inside the stomach
    col = grid(.5, [(-14, 40), (-134, -58), (1108, 1236)]); cx, cy, cz = np.ix_(*col)
    outer2, lumen2, path2, st2, es2 = fields(col); face2 = cut(cx, cy, cz)
    tube = np.minimum(np.maximum(es2 - 3.1, 2.6 - path2) - .2, face2 + .04)     # the oesophageal lumen and the channel through the cardia
    for f in range(a, b):
        g = (f - M.N) if f >= M.N else f                 # frames 900-929 are the loop pre-roll (-30..-1) for the last dissolve
        S.save('acid%04d' % f, np.minimum(gastric, slosh(x, y, g) - z), body, .7)
        o = M.opening(g); top = M.Z0 + M.climb(g)
        r_in = 2.35 * o + (2.9 - 2.35 * o) * np.clip(np.abs((cz - M.Z0) / .79) / 9., 0, 1) ** 2      # cuff: closed at the middle, flaring into the channel wall
        if o > .02:
            front = top + 1.6 * np.sin(.55 * cx + .45 * g) + 1.0 * np.sin(.8 * cy - .3 * g) - cz
            S.save('column%04d' % f, np.minimum.reduce([tube, front, r_in - .15 - path2 + 50 * (np.abs(cz - M.Z0) > 9)]), col, .6)
        S.save('cuff%04d' % f, np.minimum.reduce([face2 + .12, 3.0 - path2, path2 - r_in, 9.5 - np.abs(cz - M.Z0) / .79 + 0 * path2]), col, .6)
    print('fluid', a, b, flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'static': static()
    else: fluid(int(sys.argv[2]), int(sys.argv[3]))
