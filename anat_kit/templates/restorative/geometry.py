"""Meshes of the cavity episode, in millimetres on the registered root-canal grid (local z = occlusal axis).

    python geometry.py hero          tooth, lesion plug per cutting frame, etch film, composite increments, restored exterior
    python geometry.py surroundings  jaw, gingiva and trabeculae without the periapical lesion of the root-canal case

The molar is BodyParts3D FJ1254 through anat_rootcanal/production/sections.py (same registration, same cut face).
The cavity is exactly the volume the round bur sweeps (motion.py), so every frame of the cut is a contact frame.
"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import paths
RC = paths.ROOTCANAL
sys.path.insert(0, str(RC)); sys.path.insert(0, str(RC / '.cache/deps')); sys.path.insert(0, str(HERE))
import numpy as np
from scipy import ndimage as ndi
import sections as S
from motion import bur_centre, CUT, RB, X0, Y0, CRATER

CACHE = paths.CACHE; CACHE.mkdir(parents=True, exist_ok=True)
S.CACHE = CACHE           # sections.save writes here
save, ell = S.save, S.ell


def tooth(axes):
    """FJ1254 distance field on any grid, from the cached 0.10 mm field."""
    p = CACHE / 'm_field.npy'
    base = [np.arange(a, b, .10, dtype='f') for a, b in [(-7, 7), (-6.3, 6.7), (-13.1, 9.4)]]
    if not p.exists(): np.save(p, S.sdf_mesh(S.source(1254), base))
    m = np.load(p)
    idx = np.meshgrid(*[(a - b[0]) / .10 for a, b in zip(axes, base)], indexing='ij')
    return ndi.map_coordinates(m, idx, order=1, mode='nearest').astype('f')


def lumen(x, y, z):
    """Vital pulp: the root-canal case's chamber, horns and canals, without its access opening."""
    out = np.maximum.reduce([ell(x, y, z, (-.12, -.60, 2.12), (2.82, 2.22, 1.68)),
                             ell(x, y, z, (-1.95, -.30, 2.75), (.65, 1.08, 1.28)), ell(x, y, z, (1.75, -.2, 2.70), (.71, 1.1, 1.16))])
    for i in range(3):
        cx = S.path(i, z); cy = S.section_y(cx, z) + .035
        tube = S.rad(i, z) - np.sqrt((x - cx) ** 2 + (y - cy) ** 2)
        out = np.maximum(out, np.minimum(np.minimum(tube, z - S.knots[i][0][0] + .12), 2.6 - z))
    return out


def swept(x, y, z, frames, sub=4):
    """Union of the bur head over the given frames (positive inside)."""
    out = np.full(np.broadcast(x, y, z).shape, -50., 'f')
    for f in frames:
        for k in range(sub):
            cx, cy, cz = bur_centre(f + k / sub)
            np.maximum(out, RB - np.sqrt((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2), out=out)
    return out


def prep_field(x, y, z):
    """The finished cavity: everything the bur swept, lightly smoothed (the bur's own chatter marks are below the grid)."""
    h = float(x.ravel()[1] - x.ravel()[0])
    return ndi.gaussian_filter(swept(x, y, z, range(CUT[0], CUT[1] + 1)), .9) + .02


def lesion_field(x, y, z):
    """Final carious dentin and the narrow enamel channel above it; the shader in build.py draws the same two ellipsoids."""
    from motion import LESION_D, LESION_E
    return np.maximum(ell(x, y, z, *LESION_D), ell(x, y, z, *LESION_E))


def enamel_thick(z): return np.clip((z - .9) * .32, .012, 1.45)


def hero():
    axes = [np.arange(a, b, .10, dtype='f') for a, b in [(-7, 7), (-6.3, 6.7), (-13.1, 9.4)]]
    x, y, z = np.ix_(*axes); m = tooth(axes)
    face = y - S.section_y(x, z); lum = lumen(x, y, z); prep = prep_field(x, y, z)
    les = lesion_field(x, y, z)
    inside = (m > 0) & (les > 0)
    print('lesion voxels outside the cavity:', int((inside & (prep < 0)).sum()), 'of', int(inside.sum()))
    print('least dentin between cavity and pulp (mm):', round(float(np.min(np.where((prep > -.1) & (m > 0), -lum, 9))), 2))
    body = np.minimum.reduce([m, face, -lum, -prep])
    save('m1', body, axes)
    et = np.broadcast_to(enamel_thick(z), m.shape)
    save('enamel', np.minimum.reduce([body + .016, et - m, z + np.zeros_like(m) - 1.45]), axes, .65)
    save('pulp', np.minimum.reduce([lum - .06, m - .18, face - .02]), axes)
    save('ligament', np.minimum.reduce([m + .25, -m + .015, face - .05, 1.65 - z + np.zeros_like(m)]), axes)
    # Restored, unsectioned tooth for the last shot.
    full = np.minimum(m, -prep)
    save('full', full, axes); save('full_enamel', np.minimum.reduce([full + .016, et - m, z + np.zeros_like(m) - 1.45]), axes, .65)
    # Fine grid around the crown for everything that changes.
    fa = [np.arange(a, b, .06, dtype='f') for a, b in [(-3.2, 2.6), (-3.6, 2.4), (3.7, 8.2)]]
    x, y, z = np.ix_(*fa); m = tooth(fa); face = y - S.section_y(x, z); prep = prep_field(x, y, z)
    et = np.broadcast_to(enamel_thick(z), m.shape)
    # Open, ragged crater (owner, 29 Nov: the decay must read as rotten in macro). Smooth noise breaks the rim and the walls.
    g = np.random.default_rng(77); rough = ndi.gaussian_filter(g.normal(size=m.shape).astype('f'), 3.2); rough *= .19 / rough.std()
    fine = ndi.gaussian_filter(g.normal(size=m.shape).astype('f'), 1.3); fine *= .06 / fine.std()
    pit = ell(x, y, z, *CRATER) + rough + fine
    # Changing pieces sit .01 mm proud of the cut face inside the cavity and dive under it just outside the margin, so no edge shows.
    off = -.02 + .03 * np.clip((prep + .15) / .10, 0, 1)
    solid = np.minimum.reduce([m + off, face + off, prep + .15, -pit])
    for f in range(CUT[0] - 1, CUT[1] + 1):
        gone = swept(x, y, z, range(CUT[0], f + 1)) if f >= CUT[0] else -50.
        plug = np.minimum(solid, -gone)
        save('plug%03d' % f, plug, fa, .5)
        save('plugen%03d' % f, np.minimum(plug + .016, et - m), fa, .5)
    wall = np.minimum.reduce([m, face + .012, prep + .02])
    save('gel', np.minimum.reduce([wall, .14 - prep, 6.95 - z + np.zeros_like(m)]), fa, .5)
    split = 5.72 + .10 * np.sin(2.2 * x + 1.3 * y)
    fill = np.minimum.reduce([m + off, face + off, prep + .15])
    save('fill1', np.minimum(fill, split - z), fa, .5); save('fill2', np.minimum(fill + .006, z - split + .08), fa, .5)
    save('fill_full', np.minimum(m + off, prep + .15), fa, .5)
    (CACHE / 'HERO_DONE').write_text('ok')


def surroundings():
    axes = [np.arange(a, b, .23, dtype='f') for a, b in [(-26, 27), (-7, 18), (-25, 13)]]
    x, y, z = np.ix_(*axes); t = S.sdf_mesh(S.source(1254), axes)
    face = y - .75 - .4 * np.sin(.24 * x) - .11 * np.sin(.6 * z)
    for name, num in [('jaw', 3289), ('gingiva', 1253)]:
        volume = S.sdf_mesh(S.source(num), axes)
        save(name, np.minimum.reduce([volume, np.broadcast_to(face, volume.shape), -t - .28]), axes, .86)
        save(name + '_full', np.minimum(volume, -t - .28), axes, .86)      # uncut, for the restored exterior
    for num, n in [(1257, 'p2'), (1256, 'm2')]:
        m = S.source(num); np.savez_compressed(CACHE / (n + '.npz'), v=np.array(m.vertices, 'f'), f=np.array(m.faces, 'i'))
    axes = [np.arange(a, b, .17, dtype='f') for a, b in [(-18, 19), (-3.3, 3.8), (-23, 9)]]
    x, y, z = np.ix_(*axes); t = S.sdf_mesh(S.source(1254), axes); jaw = S.sdf_mesh(S.source(3289), axes)
    face = y - .75 - .4 * np.sin(.24 * x) - .11 * np.sin(.6 * z)
    g = np.random.default_rng(491); noise = ndi.gaussian_filter(g.normal(size=t.shape).astype('f'), [2.55, 2.65, 3.5])
    fine = ndi.gaussian_filter(g.normal(size=t.shape).astype('f'), 1.35)
    lattice = .18 + noise / noise.std() * .36 + fine / fine.std() * .075
    save('trabecula', np.minimum(np.minimum.reduce([jaw, np.broadcast_to(face + 1.05, t.shape), -t - .26]), lattice), axes, .70)
    (CACHE / 'SURROUND_DONE').write_text('ok')


if __name__ == '__main__':
    {'hero': hero, 'surroundings': surroundings}[sys.argv[1]]()
