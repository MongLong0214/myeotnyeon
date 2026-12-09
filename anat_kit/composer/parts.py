"""Subject kind part_set: any registered set of adjoining meshes from the parts warehouse, shown inside the body it belongs to.

    python parts.py static             the frame (view, cut, landmarks), the surrounding anatomy in section, the set's own parts
    python parts.py dynamic A B        per-frame meshes of every action for scene frames A..B-1 (900-929 are the loop pre-roll)

Nothing here knows a topic. The set's parts come from anat_kit/warehouse (licence and provenance in its manifest). The anatomy
around them is every BodyParts3D 4.0 element that reaches into the scene box, cut by one plane that faces the camera, with the
space between them and the skin filled as soft tissue, so the set is never shown floating (owner, 20 Nov). The view is measured
from the set: the camera looks along its thinnest direction, from the side nearer the skin, with its longest direction upright.
Actions are the warehouse's primitives (primitives.field) applied at landmarks measured from the meshes.
"""
import gc
import json
import os
import re
import sys
from pathlib import Path

import numpy as np

import paths
from state import film_frames

sys.path.insert(0, str(paths.DEPS)); sys.path.insert(0, str(paths.DEPS / '.cache/deps')); sys.path.insert(0, str(paths.KIT / 'warehouse'))

CACHE = paths.CACHE
VOXELS = 7e6                     # budget of the surrounding-anatomy grid
BACK = 0.45                      # depth of the slab kept behind the cut, as a share of the set's longest extent
# Hollow organs: BodyParts3D gives the outer surface only. Wall thickness in mm for the section (typical adult values; a rendering parameter, not a claim on screen).
HOLLOW = (('stomach', 4.0), ('esophagus|oesophagus', 3.0), ('colon|rectum|duodenum|jejunum|ileum|intestine|appendix|cecum|caecum', 2.5), ('urinary bladder', 3.5), ('gallbladder', 2.0),
          ('ureter', 1.2), ('urethra', 1.5), ('trachea', 2.0), ('bronch', 1.5), ('aorta', 2.0), ('artery|arterial', 1.2), ('vein|vena', 0.9), ('duct', 1.0))
ORDER = ('bone', 'tooth', 'cartilage', 'artery', 'vein', 'nerve', 'organ', 'valve', 'muscle')     # where two elements overlap in the source, the earlier one keeps the space
SKIN = 2.2                       # thickness of the skin band at the edge of the soft tissue, mm
RESHAPE = ('swell', 'constrict', 'incise', 'rupture', 'erode', 'bore', 'ablate', 'excise', 'trephine')


def warehouse():
    import warehouse as W
    W.deps()
    return W


def record(plan):
    W = warehouse(); held = W.manifest()['assets']
    name = (plan.get('subject') or {}).get('set')
    if name not in held or held[name]['kind'] != 'subject': raise ValueError(f'subject.set {name!r} is not a mesh set in the warehouse manifest')
    return held[name]


def heroes(plan):
    """The set's parts in its own millimetre frame: [{name, file, slot, v, f}]."""
    W = warehouse(); rec = record(plan); folder = W.STORE / 'assets' / plan['subject']['set']
    out = []
    for i, part in enumerate(rec['source']['parts']):
        d = np.load(folder / f'part{i}.npz')
        out.append(dict(name=part['part'], file=part['file'], slot=part.get('slot', 'organ'), v=np.asarray(d['v'], float), f=np.asarray(d['f'], int)))
    return out


def wall_of(name):
    return next((t for pattern, t in HOLLOW if re.search(pattern, name)), None)


def find_part(parts, name):
    """Index of the part a plan names: its exact name, its file id, or words that pick out one part."""
    key = name.strip().lower()
    exact = [i for i, p in enumerate(parts) if key in (p['name'].lower(), p['file'].lower())]
    if exact: return exact[0]
    loose = [i for i, p in enumerate(parts) if all(w in p['name'].lower() for w in key.replace('_', ' ').split())]
    if len(loose) == 1: return loose[0]
    raise ValueError(f'{name!r} names {len(loose)} parts of the set; its parts are {[p["name"] for p in parts]}')


# ---- the body around the set

def bp3d_boxes():
    """{file id: [lo, hi]} of every BodyParts3D element, measured once."""
    W = warehouse(); path = W.STORE / 'bp3d_boxes.json'
    if path.exists(): return json.loads(path.read_text())
    out = {}
    for obj in sorted(W.BP3D_OBJ.glob('FJ*.obj')):
        v = np.array([line.split()[1:4] for line in obj.read_text().splitlines() if line.startswith('v ')], float)
        if len(v): out[obj.stem] = [v.min(0).round(2).tolist(), v.max(0).round(2).tolist()]
    path.write_text(json.dumps(out))
    return out


def element_names():
    """{file id: its most specific BodyParts3D name}."""
    W = warehouse(); best = {}
    for name, entry in W.bp3d_index().items():
        for f in entry['files']:
            if f not in best or len(entry['files']) < best[f][0]: best[f] = (len(entry['files']), name)
    return {f: n for f, (_, n) in best.items()}


CLASSES = (('bone', ('bone organ',)), ('tooth', ('tooth',)), ('cartilage', ('cartilage organ', 'ligament organ', 'tendon', 'intervertebral disk')), ('artery', ('artery', 'segment of arterial tree organ')),
           ('vein', ('vein', 'segment of venous tree organ')), ('nerve', ('nerve', 'segment of neural tree organ')), ('muscle', ('muscle organ',)), ('valve', ('cardiac valve',)))


def element_tissues():
    """{file id: tissue} from the classes BodyParts3D files each element under (its is-a table); an element in none of them is 'organ'."""
    W = warehouse(); member = {}
    for line in (W.BP3D / 'isa_element_parts.txt').read_text().splitlines()[1:]:
        cells = line.split('\t')
        if len(cells) == 3: member.setdefault(cells[2], set()).add(cells[1])
    return {f: next((t for t, names in CLASSES if names_ & set(names)), 'organ') for f, names_ in member.items()}


def crossings(mesh, axes):
    """How many times a line along x has crossed the mesh before each grid point (scan conversion, as sections.sdf_mesh)."""
    import trimesh
    xx, yy, zz = axes; count = np.zeros(tuple(map(len, axes)), np.int16)
    for iz, z in enumerate(zz):
        seg = trimesh.intersections.mesh_plane(mesh, [0, 0, 1], [0, 0, float(z)])
        if len(seg) == 0: continue
        a, b = seg[:, 0], seg[:, 1]
        mask = (np.minimum(a[:, 1], b[:, 1])[:, None] <= yy) & (yy < np.maximum(a[:, 1], b[:, 1])[:, None])
        lines, ys = np.where(mask)
        xs = a[lines, 0] + (yy[ys] - a[lines, 1]) * (b[lines, 0] - a[lines, 0]) / (b[lines, 1] - a[lines, 1])
        for j in np.unique(ys): count[:, j, iz] = np.searchsorted(np.sort(xs[ys == j]), xx)
    return count


def signed(occupied, h, smooth=.85, band=None):
    """Signed distance (mm) to the boundary of `occupied`, smoothed. band: distances are exact up to this many voxels and computed slab by slab along z
    (a whole-body skin grid is ~80M voxels; one transform of it took 6 GB, 9 Dec); farther from the boundary they are at least band voxels."""
    from scipy import ndimage as ndi
    if band:
        d = np.empty(occupied.shape, 'f'); n = occupied.shape[2]; step = 64
        for z0 in range(0, n, step):
            a, b = max(0, z0 - band), min(n, z0 + step + band); part = occupied[:, :, a:b]
            d[:, :, z0:min(n, z0 + step)] = (ndi.distance_transform_edt(part) - ndi.distance_transform_edt(~part))[:, :, z0 - a:z0 - a + min(step, n - z0)]
            del part; gc.collect()
    else:
        d = ndi.distance_transform_edt(occupied).astype('f'); gc.collect()
        d -= ndi.distance_transform_edt(~occupied).astype('f'); gc.collect()
    d = ndi.gaussian_filter(d, smooth, output=np.float32); d *= h
    return d


def flesh(axes, origin):
    """Distance field of the body's inside on the grid (set frame). The BodyParts3D skin is a thin double-walled shell, so a line
    from outside has crossed it 2, 6, 10... times when it is inside the body; single-voxel sheets left by grazing lines are filtered."""
    import trimesh
    from scipy import ndimage as ndi
    W = warehouse()
    skin = trimesh.load_mesh(W.BP3D_OBJ / 'FJ2810.obj', process=True)
    count = crossings(skin, [np.asarray(a, float) + o for a, o in zip(axes, origin)])
    inside = ndi.median_filter((count % 4 == 2).astype(np.uint8), size=(1, 5, 1)) > 0
    inside = ndi.binary_opening(ndi.binary_closing(inside, iterations=2), iterations=1)
    return signed(inside, float(axes[0][1] - axes[0][0]), 1.2)


def mesh_field(v, f, axes):
    """Signed distance of a mesh on the grid. BodyParts3D elements are often not watertight; a line that grazes an edge flips a
    whole row, so single-voxel sheets are filtered out before the distance is taken."""
    import trimesh
    from scipy import ndimage as ndi
    inside = crossings(trimesh.Trimesh(v, f, process=False), axes) % 2 == 1
    inside = ndi.median_filter(inside.astype(np.uint8), size=(1, 3, 3)) > 0
    return signed(inside, float(axes[0][1] - axes[0][0]))


def paste(total, axes, v, f, pad=3):
    """Union the mesh's field into `total` over the part of the grid it reaches."""
    h = float(axes[0][1] - axes[0][0]); cut = []
    for k in range(3):
        a = int(np.floor((v[:, k].min() - axes[k][0]) / h)) - pad; b = int(np.ceil((v[:, k].max() - axes[k][0]) / h)) + pad + 1
        a, b = max(a, 0), min(b, len(axes[k]))
        if b - a < 4: return
        cut.append(slice(a, b))
    sub = [axes[k][cut[k]] for k in range(3)]
    field = mesh_field(v, f, sub)
    total[tuple(cut)] = np.maximum(total[tuple(cut)], field)


def save(name, field, axes, reduction=.6, smooth=0):
    """Mesh the 0 surface and store it; False when the field is empty. smooth: Taubin iterations on the stored mesh (a grid of about a millimetre leaves terraces on a gentle slope: contour ripples all over a scalp)."""
    import sections
    empty = CACHE / (name + '.empty')
    if not np.isfinite(field).all(): raise ValueError(f'{name}: non-finite mesh field')
    if not (np.asarray(field) > 0).any():
        (CACHE / (name + '.npz')).unlink(missing_ok=True)
        empty.write_text('empty isosurface\n'); return False
    sections.CACHE = CACHE
    sections.save(name, field, axes, reduction)
    empty.unlink(missing_ok=True)
    if smooth:
        import trimesh
        d = np.load(CACHE / (name + '.npz')); v, f = d['v'], d['f']
        h = float(axes[0][1] - axes[0][0]) * 1.5 + SCALP; lo = np.array([a[0] for a in axes]) + h; hi = np.array([a[-1] for a in axes]) - h      # the cap a cut box leaves lies SCALP under its face
        edge = ((v < lo) | (v > hi)).any(1); f = f[~edge[f].all(1)]      # a skin cropped to the camera's box (focus) is left open where the box cut it, not capped
        m = trimesh.Trimesh(v, f, process=False); m.remove_unreferenced_vertices()
        trimesh.smoothing.filter_taubin(m, lamb=.5, nu=-.53, iterations=smooth)
        np.savez_compressed(CACHE / (name + '.npz'), v=np.array(m.vertices, 'f'), f=np.array(m.faces, 'i'))
        if len(m.vertices) > DRAFT_VERTS:      # a draft's scene loads a lighter copy: hundreds of frames of a ~440k-vertex skin passed 8 GB in Blender (9 Dec)
            import fast_simplification
            v, f = fast_simplification.simplify(np.asarray(m.vertices, 'f'), np.asarray(m.faces, 'i'), target_reduction=1 - DRAFT_VERTS / len(m.vertices), agg=5)
            np.savez_compressed(CACHE / (name + '_lo.npz'), v=np.asarray(v, 'f'), f=np.asarray(f, 'i'))
    return True


DRAFT_VERTS = 60000      # vertices a skin mesh keeps in a draft scene (build_parts reads <name>_lo when COMPOSER_PLATES is draft)


FOLDS = dict(depth=2.2, width=.17, correlation=5.0, seed=11)


def cortex_folds(v, f, cell=1.5, extent=130.):
    """The cortex of BodyParts3D is a set of smooth gyral segments; this gives it folds. The surface is subdivided twice (smooth loop subdivision) and each vertex is pushed in along its normal by
    a groove: the grooves are the contour lines of one smooth three-dimensional noise (the same for every part of the cortex, so the folds run on across neighbouring gyri), which wander, branch and
    close the way sulci do. Returns (vertices, faces). A smooth surface is displaced by at most FOLDS['depth'] mm."""
    import trimesh
    from scipy import ndimage as ndi
    rng = np.random.default_rng(FOLDS['seed']); n = int(2 * extent / cell)
    field = ndi.gaussian_filter(rng.normal(size=(n, n, n)).astype('f'), FOLDS['correlation'] / cell, mode='wrap'); field = (field - field.mean()) / field.std()
    welded = trimesh.Trimesh(np.asarray(v, float), np.asarray(f, int), process=True); trimesh.repair.fix_normals(welded)      # the stored triangles are not welded: a subdivision of a mesh with split seams tears them
    v2, f2 = trimesh.remesh.subdivide(welded.vertices, welded.faces); v2, f2 = trimesh.remesh.subdivide(v2, f2)
    m = trimesh.Trimesh(v2, f2, process=True); m = trimesh.smoothing.filter_taubin(m, lamb=.5, nu=-.53, iterations=12) or m; v2, f2 = np.asarray(m.vertices), np.asarray(m.faces); normals = m.vertex_normals
    if float(((v2 - v2.mean(0)) * normals).sum(1).mean()) < 0: normals = -normals          # outward
    idx = (v2 + extent) / cell
    g = ndi.map_coordinates(field, idx.T, order=1, mode='nearest')
    groove = np.exp(-(g / FOLDS['width']) ** 2)
    return (v2 - normals * (FOLDS['depth'] * groove)[:, None]).astype('f'), np.asarray(f2, 'i')


# ---- the frame: view, cut, scales, landmarks

def frame(plan):
    """cache/landmarks.json: the view, the cut plane, the field heights of the three scales and the parts' measured points."""
    path = CACHE / 'landmarks.json'
    if path.exists(): return json.loads(path.read_text())
    rec = record(plan); parts = heroes(plan)
    cloud = np.concatenate([p['v'] for p in parts]); lo, hi = cloud.min(0), cloud.max(0); centre = (lo + hi) / 2; extent = float((hi - lo).max())
    origin = np.array(rec['normalised'].get('origin_mm', [0, 0, 0]), float)
    in_body = rec['source']['name'] == 'bodyparts3d'
    # View: along the set's thinnest direction, longest direction upright.
    sample = cloud[:: max(1, len(cloud) // 20000)] - cloud.mean(0)
    axes3 = np.linalg.svd(sample, full_matrices=False)[2]
    d = axes3[2] / np.linalg.norm(axes3[2]); up = axes3[0] - (axes3[0] @ d) * d; up /= np.linalg.norm(up)
    if abs(up[2]) > .3: up *= np.sign(up[2])
    elif abs(up[1]) > .3: up *= -np.sign(up[1])           # a part lying flat: its front end (BodyParts3D -y) is at the top of the screen
    depth = {}
    if in_body:
        h = max(1.2, extent / 60); margin = max(90., extent)
        grid = [np.arange(a - margin, b + margin, h, dtype='f') for a, b in zip(lo, hi)]
        body = flesh(grid, origin)
        from scipy import ndimage as ndi
        # The camera looks in from where the skin is nearest, the way a surgeon would reach the set: behind the set there is then
        # the rest of the body, never open air. (The set's thinnest direction alone looked across the foot at the drape, 29 Nov.)
        grad = np.stack(np.gradient(ndi.gaussian_filter(body, 2.)), -1)
        pts = cloud[:: max(1, len(cloud) // 4000)]
        g = np.stack([ndi.map_coordinates(grad[..., k], [(pts[:, j] - grid[j][0]) / h for j in range(3)], order=1, mode='nearest') for k in range(3)], -1).mean(0)
        inside = ndi.map_coordinates(body, [(pts[:, j] - grid[j][0]) / h for j in range(3)], order=1, mode='nearest')
        depth = dict(mean_mm=float(inside.mean()), share_inside=float((inside > 0).mean()))
        if np.linalg.norm(g) > .05:
            d = -g / np.linalg.norm(g)
            up = axes3[0] - (axes3[0] @ d) * d
            if np.linalg.norm(up) < .3: up = axes3[1] - (axes3[1] @ d) * d
            up /= np.linalg.norm(up)
            if abs(up[2]) > .3: up *= np.sign(up[2])
            elif abs(up[1]) > .3: up *= -np.sign(up[1])
    elif d @ np.array([0, -1., .2]) < 0: d = -d
    if not in_body:                                        # a set in its own frame (the mouth, a tooth) stands the way its record says: +Z up
        up = np.array([0, 0, 1.]) - d[2] * d
        if np.linalg.norm(up) > .3: up /= np.linalg.norm(up)
        else: up = axes3[0] - (axes3[0] @ d) * d; up /= np.linalg.norm(up)
    fixed = (rec.get('need') or {}).get('view')       # a set whose natural side is known says so (the head: its left profile); the measured view of a symmetric head is arbitrary
    if fixed:
        d = np.array(fixed['d'], float); d /= np.linalg.norm(d); up = np.array(fixed['up'], float); up = up - (up @ d) * d; up /= np.linalg.norm(up)
    right = np.cross(-d, up); right /= np.linalg.norm(right)
    rel = cloud - centre
    tall, wide = float(np.ptp(rel @ up)), float(np.ptp(rel @ right))
    whole = max(tall * 1.5, wide * 1.3 * 16 / 9)
    scales = dict(wide=whole, mid=max(whole * .52, 30.), macro=max(whole * .24, 16.), micro=max(whole * .02, 4.))
    fixed = (rec.get('need') or {}).get('view') or {}
    if fixed.get('micro_field_mm'): scales['micro'] = float(fixed['micro_field_mm'])
    if fixed.get('mid_field_mm'): scales['mid'] = float(fixed['mid_field_mm'])
    if fixed.get('macro_field_mm'): scales['macro'] = float(fixed['macro_field_mm'])      # a set that is worked on at the scale of a wound says how much a macro shot shows
    cut = bool(plan['subject'].get('cut'))
    from scipy import ndimage as ndi
    step = max(.5, extent / 240); a, b, depth_s = rel @ right, rel @ up, rel @ d
    a0, b0 = float(a.min() - 40 * step), float(b.min() - 40 * step)
    grid2 = np.zeros((int((np.ptp(a)) / step) + 81, int(np.ptp(b) / step) + 81), bool)
    grid2[((a - a0) / step).astype(int), ((b - b0) / step).astype(int)] = True
    grid2 = ndi.binary_fill_holes(ndi.binary_closing(grid2, iterations=4))
    outline = (ndi.distance_transform_edt(~grid2) * step).astype('f')
    # A set deep in the body (a kidney, not a toe joint) is not left lying on everything behind it: the window goes right through, a
    # little wider, so the set stands against the drape inside a frame of cut body wall. With the body kept behind it the picture was
    # one dark mass and the surroundings' value could not move the contrast (요로결석 probe, 29 Nov: 14.7 at every setting).
    deep = in_body and depth.get('mean_mm', 0) > 40
    skinned = any(p['slot'] == 'skin' for p in parts)      # a set that holds its own skin stands clear of the body around it: the rim of context skin, fat and hair beside the silhouette showed as fins
    window = dict(outline=outline.round(2).tolist(), step=step, a0=a0, b0=b0, pad=(.06 * extent + 4.) if deep else (.10 * extent + 4.) if skinned else (.035 * extent + 1.5), flare=.2 if deep else .28,
                  floor=-1e4 if deep else 0. if cut else float(depth_s.min()) - 1., deep=bool(deep))
    out = dict(set=plan['subject']['set'], origin=origin.tolist(), centre=centre.tolist(), extent=extent, lo=lo.tolist(), hi=hi.tolist(), in_body=in_body, skin_depth=depth,
               d=d.tolist(), up=up.tolist(), right=right.tolist(), window=window, scales={k: [1.18 * v, .80 * v] for k, v in scales.items()}, cut=cut, parts=[],
               lift=fixed.get('lift') or {}, tilt=fixed.get('tilt') or {}, preroll=fixed.get('preroll_frames'))
    for p in parts:
        v = p['v']; c = v.mean(0); ax = np.linalg.svd(v[:: max(1, len(v) // 5000)] - c, full_matrices=False)[2][0]
        along = (v - c) @ d; off = np.linalg.norm((v - c) - along[:, None] * d[None], axis=1)
        near = off < max(1.5, .12 * float(np.ptp(v, axis=0).max()))
        face = c + d * float(along[near].max() if near.any() else along.max())       # the point of its surface that faces the camera, over its middle
        if cut: face = c - d * float((c - centre) @ d)                               # in section: its middle on the cut
        order = np.argsort((v - c) @ ax); slabs = np.array_split(order, 24)
        line = np.array([v[s].mean(0) for s in slabs if len(s)])
        if line[0, 2] < line[-1, 2]: line = line[::-1]                               # paths run downward unless the plan reverses them
        out['parts'].append(dict(name=p['name'], file=p['file'], slot=p['slot'], wall=wall_of(p['name']) if cut else None, centre=c.tolist(), axis=ax.tolist(), face=face.tolist(),
                                 line=line.round(2).tolist(), lo=v.min(0).tolist(), hi=v.max(0).tolist()))
    CACHE.mkdir(parents=True, exist_ok=True); path.write_text(json.dumps(out))
    return out


def between(parts, a, b):
    """Middle of the narrowest gap between two parts, and the unit direction from the first to the second."""
    from scipy.spatial import cKDTree
    va, vb = parts[a]['v'], parts[b]['v']
    dist, near = cKDTree(vb).query(va); i = int(dist.argmin())
    way = vb.mean(0) - va.mean(0)
    return (va[i] + vb[near[i]]) / 2, way / (np.linalg.norm(way) + 1e-9)


def over(parts, a, b, face, d):
    """The point of part a's surface that lies straight over part b as the camera sees it: along the line through b's camera-facing point `face` toward the camera `d`, the outermost vertex of a
    within a few millimetres of the line (the widest search that finds one). So the scalp over the cortex, the skull over the cortex."""
    va = parts[a]['v']; rel = va - np.asarray(face, float); along = rel @ d; off = np.linalg.norm(rel - along[:, None] * d[None], axis=1)
    for reach in (3., 6., 12., 25.):
        near = np.where(off < reach)[0]
        if len(near): return va[near[along[near].argmax()]]
    return va[off.argmin()]


def window_field(fr, axes):
    """Positive inside the window cut into the body: a pit that follows the set's outline as the camera sees it, flaring toward
    the camera so its walls show the layers, with its floor just behind the set (at the cut, when the set is shown in section)."""
    from scipy import ndimage as ndi
    x, y, z = np.ix_(*axes); c, d, r, u = (np.array(fr[k]) for k in ('centre', 'd', 'right', 'up')); w = fr['window']
    rel = lambda k: (x - c[0]) * k[0] + (y - c[1]) * k[1] + (z - c[2]) * k[2]
    s, a, b = rel(d), rel(r), rel(u)
    m = np.array(w['outline']); step = w['step']
    idx = [(a - w['a0']) / step, (b - w['b0']) / step]
    outside = ndi.map_coordinates(m, [i.ravel() for i in idx], order=1, mode='nearest').reshape(a.shape)
    pad = w['pad'] + w['flare'] * np.maximum(0, s - w['floor'])
    return np.minimum(s - w['floor'], pad - outside).astype('f')


def plane_field(fr, axes):
    """Positive behind the cut (kept), negative on the camera's side."""
    x, y, z = np.ix_(*[np.asarray(a, 'f') for a in axes]); c, d = (np.asarray(fr[k], 'f') for k in ('centre', 'd'))
    return -((x - c[0]) * d[0] + (y - c[1]) * d[1] + (z - c[2]) * d[2])


def focus(fr):
    """The box the camera works in: the set's other parts and the places the plan acts on, padded by half the mid shot. A whole-body skin is cropped to it
    (9 Dec: a neck film meshed the whole body's skin every frame, 80M voxels and 8 GB in the scene); the body around it is the surroundings' skin."""
    pts = [np.array(q[k]) for q in fr['parts'] if q.get('name') != 'skin' for k in ('lo', 'hi')] + [np.array(v) for v in fr.get('over', {}).values()]
    if not pts: return None
    pad = .5 * max(fr['scales']['mid']); return np.min(pts, 0) - pad, np.max(pts, 0) + pad


def hero_grid(fr, part, reach=6.):
    lo, hi = np.array(part['lo'], float) - reach, np.array(part['hi'], float) + reach
    box = focus(fr) if part.get('name') == 'skin' else None
    if box is not None: lo, hi = np.maximum(lo, box[0]), np.minimum(hi, box[1])
    h = float(np.clip(max(hi - lo - 2 * reach) / 150, .3, .9))
    return [np.arange(a, b, h, dtype='f') for a, b in zip(lo, hi)]


SCALP = 4.5      # mm: the skin of the head is a double-walled shell of almost no thickness in BodyParts3D; a part of slot 'skin' is made a solid layer this thick under its outer surface (scalp: skin, connective tissue and galea)


def scalp_field(hero, axes):
    """A layer SCALP mm thick under the outer surface of a double-walled skin shell: the region between the outer wall and the deeper of the two walls is the shell, the inside of the head is the part of a line
    from outside that has crossed both (as flesh() reads the whole body); the outer envelope is the two together, and the layer is the envelope's own outer SCALP mm."""
    import trimesh
    from scipy import ndimage as ndi
    h = float(axes[0][1] - axes[0][0]); full, keep = list(axes[:2]), []
    for k in range(2):                                                                       # a grid cropped across (focus) is widened in x and y on the same lattice, so each section's ring is whole
        a = np.asarray(axes[k]); lo, hi = hero['v'][:, k].min() - 3 * h, hero['v'][:, k].max() + 3 * h
        before = max(0, int(np.ceil((a[0] - lo) / h))); after = max(0, int(np.ceil((hi - a[-1]) / h)))
        full[k] = (a[0] + h * np.arange(-before, len(a) + after)).astype('f'); keep.append(slice(before, before + len(a)))
    count = crossings(trimesh.Trimesh(hero['v'], hero['f'], process=False), [full[0], full[1], axes[2]])
    shell = ndi.binary_closing(count % 2 == 1, structure=np.ones((1, 3, 3), bool)); del count  # between the two walls
    envelope = np.zeros_like(shell)
    for k in range(shell.shape[2]):                                                          # each horizontal section of the head is a closed ring: filled, it is the head
        if shell[:, :, k].any(): envelope[:, :, k] = ndi.binary_fill_holes(shell[:, :, k])
    del shell
    envelope = (ndi.median_filter(envelope.astype(np.uint8), size=(3, 3, 3)) > 0)[keep[0], keep[1]]
    depth = signed(envelope, h, 1.0, band=int(np.ceil(3 * SCALP / h)) + 4)      # only the outer SCALP mm matter
    return np.minimum(depth, SCALP - depth).astype('f')


def hero_field(fr, hero, part, axes):
    """A part of the set as a field: whole, or in section (a hollow organ keeps its wall only)."""
    f = scalp_field(hero, axes) if part['name'] == 'skin' else mesh_field(hero['v'], hero['f'], axes)
    if not fr['cut']: return f
    if part['wall']:
        wall = min(part['wall'], .3 * float(f.max()))
        f = np.minimum(f, wall - f)
    return np.minimum(f, plane_field(fr, axes))


def action_key(code, fr, a, before):
    """What action a's per-frame meshes are made from, on its own clock: not its index or where its cut sits in the film."""
    import hashlib
    own = {k: v for k, v in a.items() if k not in ('index', 'start', 'end')}; own['length'] = a['end'] - a['start']
    return hashlib.sha256(json.dumps([code, fr['cut'], fr['d'], fr.get('preroll'), own, before], sort_keys=True, default=str).encode()).hexdigest()


def shift_frames(k, delta, old_n, new_n):
    """Rename action k's per-frame meshes after its cut moved by `delta` frames (film frames) and the film's length went old_n -> new_n (the pre-roll frames follow the end)."""
    import re
    moves = []
    for f in CACHE.glob(f'act{k}_[0-9][0-9][0-9][0-9]*'):
        m = re.fullmatch(rf'act{k}_(\d{{4}})(.*)', f.name)
        if not m: continue
        frame = int(m[1]); new = frame - old_n + new_n if frame >= old_n else frame + delta
        if new < 0: f.unlink(); continue
        moves.append((f, CACHE / f'act{k}_{new:04d}{m[2]}'))
    for f, _ in moves: f.rename(f.with_name(f.name + '.mv'))
    for f, to in moves: f.with_name(f.name + '.mv').rename(to)


def static(plan):
    fr = frame(plan); parts = heroes(plan); W = warehouse()
    from pstate import PartState
    st = PartState(plan, fr)
    reshaped = {a['target'] for a in st.actions if a['family'] in RESHAPE}
    for i, (hero, part) in enumerate(zip(parts, fr['parts'])):
        if fr['cut'] or i in reshaped or part['name'] == 'skin':
            axes = hero_grid(fr, part); f = hero_field(fr, hero, part, axes)
            np.savez_compressed(CACHE / f'herofield{i}.npz', f=f, x=axes[0], y=axes[1], z=axes[2])
            save(f'hero{i}', f, axes, .5, smooth=30 if part['name'] == 'skin' else 0)
        elif part['slot'] == 'brain': v, f = cortex_folds(hero['v'], hero['f']); np.savez_compressed(CACHE / f'hero{i}.npz', v=v, f=f)
        else: np.savez_compressed(CACHE / f'hero{i}.npz', v=hero['v'].astype('f'), f=hero['f'].astype('i'))
    # Per-frame meshes are kept by what made them: an action whose own inputs (its primitive, numbers, place, span, and the reshapes
    # before it on the same part) and the meshing code are unchanged keeps its files, so a retry or a fix recomputes only the beats
    # that changed (owner, 29 Nov: drafts are ultra-low; most of a draft's time was these meshes).
    import hashlib
    code = hashlib.sha256((paths.HERE / 'parts.py').read_bytes() + (paths.KIT / 'warehouse/primitives.py').read_bytes()).hexdigest()
    # The key is relative to the action's own clock (its length, not where it sits in the film), so an edit to another cut that moves this one in time keeps its
    # meshes: they are renamed to their new frames (tracheostomy, 9 Dec: one plan edit dropped 853 cached meshes to 232). act{k}.key holds the key, the start and the film length.
    chain = {}; n = film_frames(plan)
    for a in st.actions:
        key = action_key(code, fr, a, chain.get(a['target']))
        if a['target'] is not None: chain[a['target']] = key
        stamp = CACHE / f"act{a['index']}.key"
        old_key, old_start, old_n = (stamp.read_text().split() + ['', '', ''])[:3] if stamp.exists() else ('', '', '')
        if old_key == key and old_start and (int(old_start), int(old_n)) != (a['start'], n):
            shift_frames(a['index'], a['start'] - int(old_start), int(old_n), n)
        elif old_key != key:
            for old in list(CACHE.glob(f"act{a['index']}_*.npz")) + list(CACHE.glob(f"act{a['index']}_*.empty")) + list(CACHE.glob(f"thr{a['index']}.npz")): old.unlink()
        stamp.write_text(f"{key} {a['start']} {n}")
    for stamp in CACHE.glob('act*.key'):
        if int(stamp.stem[3:]) >= len(st.actions):
            for old in list(CACHE.glob(f'{stamp.stem}_*.npz')) + list(CACHE.glob(f'{stamp.stem}_*.empty')): old.unlink()
            stamp.unlink()
    made = []
    if (CACHE / 'context.json').exists(): pass                # the surroundings rest on the subject alone and are kept across plans
    elif fr['in_body']:
        lo, hi, origin = np.array(fr['lo']), np.array(fr['hi']), np.array(fr['origin'])
        margin = float(min(.62 * fr['scales']['wide'][0], 70. if fr['window'].get('deep') else 140.))   # the widest view stays inside the box where it can; a deep set keeps a tight neighbourhood
        h = float(np.clip((np.prod(hi - lo + 2 * margin) / VOXELS) ** (1 / 3), .7, 1.25))               # never coarser than 1.25 mm: at 2.3 mm the skin came out in terraces
        axes = [np.arange(a - margin, b + margin, h, dtype='f') for a, b in zip(lo, hi)]
        shape = tuple(map(len, axes))
        slab = -window_field(fr, axes)                                   # > 0 where the body is kept
        names = element_names(); kinds = element_tissues(); own = {p['file'] for p in parts}
        tissue = {t: np.full(shape, -1e3, 'f') for t in ORDER}
        glo, ghi = lo - margin + origin, hi + margin + origin; used = []
        import trimesh
        for file, (blo, bhi) in bp3d_boxes().items():
            if file in own or file not in names or 'skin' in names[file] or np.any(np.array(bhi) < glo) or np.any(np.array(blo) > ghi): continue
            m = trimesh.load_mesh(W.BP3D_OBJ / f'{file}.obj', process=True)
            kind = kinds.get(file, 'organ'); kind = kind if kind in tissue else 'organ'
            paste(tissue[kind], axes, np.asarray(m.vertices, float) - origin, np.asarray(m.faces, int)); used.append(file)
        mine = np.full(shape, -1e3, 'f')
        for hero in parts: paste(mine, axes, hero['v'], hero['f'])
        taken = mine + .4
        for kind in ORDER:
            f = np.minimum.reduce([tissue[kind], slab, -taken])
            if save(f'ctx_{kind}', f, axes): made.append(kind)
            taken = np.maximum(taken, tissue[kind] + .2)
        body = flesh(axes, origin)
        if save('ctx_fat', np.minimum.reduce([body - SKIN, slab, -taken]), axes): made.append('fat')
        if save('ctx_skin', np.minimum.reduce([body, SKIN - body + .2, slab]), axes, .4): made.append('skin')
        (CACHE / 'context.json').write_text(json.dumps(dict(tissues=made, elements=used, grid_mm=round(h, 3), credit=record(plan)['credit'])))
    else: (CACHE / 'context.json').write_text(json.dumps(dict(tissues=[], elements=[], credit=record(plan)['credit'])))
    (CACHE / 'STATIC_DONE').write_text('ok')


# ---- actions, frame by frame

def deposit_base(mine, rest, h):
    """The field a deposit settles on: the target part where it is bare. Within a voxel and a half of any other part the field is
    pushed far from zero, so no surface point is found inside or against the gum, the bone or a neighbour (white balls sat inside
    the gum and the bone section of the first 스케일링 draft)."""
    return np.where(rest > -1.5 * h, -1e3, mine).astype('f')


def action_job(st, fr, parts, a):
    """What one action needs to be meshed on any frame: its grid, its base field, where it acts and which way."""
    import primitives
    job = dict(a=a)
    if a.get('lining'):
        reach = st.radius(a) * 1.8 + 6; h = float(np.clip(reach / 60, .25, .8)); at = np.array(a['at'])
        axes = [np.arange(x - reach, x + reach, h, dtype='f') for x in at]
        base = np.full(tuple(map(len, axes)), -1e3, 'f')
        for hero in parts: paste(base, axes, hero['v'], hero['f'])
        job.update(axes=axes, base=base)
        return job
    if a['family'] in RESHAPE:      # the base is read from disk when it is used (memory-mapped), never held per action
        src = CACHE / f"herofield{a['target']}.npz"; flat = CACHE / f"herofield{a['target']}.npy"
        d = np.load(src)
        if not flat.exists() or flat.stat().st_mtime < src.stat().st_mtime:
            tmp = flat.with_suffix(f'.{os.getpid()}.npy'); np.save(tmp, d['f']); tmp.replace(flat)
        job.update(axes=[d['x'], d['y'], d['z']], base_path=flat)
        return job
    p = dict(primitives.DEFAULTS[a['family']], **a['params'])
    if a['family'] == 'flow':
        path = np.array(a['path']); reach = p['radius_mm'] * 1.4 + 2; h = float(np.clip(p['radius_mm'] / 4, .3, 1.2))
        lo, hi = path.min(0) - reach, path.max(0) + reach
    else:
        reach = {'deposit': p.get('spread_mm', 10) + 2 * p.get('size_mm', 2) + 2, 'thread': p.get('spread_mm', 8) + p.get('length_mm', 6) + 16, 'suture': p.get('length_mm', 24) + 6, 'staple': p.get('length_mm', 24) + 6,
                 'insert': p.get('depth_mm', 12) + 24, 'deploy': max(p.get('radius_mm', 6), p.get('length_mm', 16)) + 4, 'shatter': 3 * p.get('size_mm', 6) + 6}[a['family']]
        h = float(np.clip(reach / 70, .18, .8)) if a['family'] != 'thread' else float(np.clip(reach / 60, .3, .8)); at = np.array(a['at']); lo, hi = at - reach, at + reach
    axes = [np.arange(x, y, h, dtype='f') for x, y in zip(lo, hi)]
    base = None
    if a['family'] == 'thread':                                # threads leave the bare surface of the part they are laid on, as deposits settle on theirs
        on = a.get('on'); mine = np.full(tuple(map(len, axes)), -1e3, 'f'); rest = np.full(tuple(map(len, axes)), -1e3, 'f')
        for i, hero in enumerate(parts): paste(mine if on is None or i == on else rest, axes, hero['v'], hero['f'])
        base = deposit_base(mine, rest, float(axes[0][1] - axes[0][0]))
    elif a['family'] == 'deposit':                               # pieces settle on the bare surface of the part they belong to, never in or on another tissue
        on = a.get('on'); mine = np.full(tuple(map(len, axes)), -1e3, 'f'); rest = np.full(tuple(map(len, axes)), -1e3, 'f')
        for i, hero in enumerate(parts): paste(mine if on is None or i == on else rest, axes, hero['v'], hero['f'])
        base = deposit_base(mine, rest, float(axes[0][1] - axes[0][0]))
    job.update(axes=axes, base=base)
    return job


def dynamic(plan, first, last):
    import primitives
    from pstate import PartState
    fr = frame(plan); parts = heroes(plan); st = PartState(plan, fr); n = film_frames(plan)      # scene frames n..n+29 are the loop pre-roll
    chain = {}                                                 # a part reshaped twice: the later action starts from the earlier one's end
    jobs = []
    for a in st.actions:
        job = dict(a=a) if a.get('spares') or (a['family'] == 'insert' and a.get('instrument')) else action_job(st, fr, parts, a)
        if a['family'] in RESHAPE and not a.get('lining') and not a.get('spares'):
            if a['target'] in chain: job['base_path'] = chain[a['target']]
            done = primitives.field(a['family'], np.load(job['base_path'], mmap_mode='r'), job['axes'], 1., a['at'], axis=a['axis'], into=a['into'], **a['params'])
            chain[a['target']] = CACHE / f"chain{a['index']}_{first}.npy"; np.save(chain[a['target']], done); del done; gc.collect()
        jobs.append(job)
    for job in jobs:
        a = job['a']; k = a['index']
        base = np.load(job['base_path'], mmap_mode='r') if 'base_path' in job else job.get('base')
        if a['family'] == 'insert' and a.get('instrument'): continue      # the instrument's own mesh goes in; no bare shaft is made
        if a.get('spares'): continue                                      # a removal that only takes a crust off makes no mesh of its own
        where = a['path'] if a['family'] == 'flow' else a['at']
        smooth = 30 if a.get('target') is not None and parts[a['target']]['name'] == 'skin' else 0
        if a['family'] == 'trephine' and first == 0:      # the disc this cut frees: one mesh, posed frame by frame by the scene (pstate.disc_pose)
            p = dict(primitives.DEFAULTS['trephine'], **a['params']); v, f = primitives.disc_mesh(p['radius_mm'] - 1.4, p['depth_mm']); np.savez_compressed(CACHE / f'act{k}_disc.npz', v=v, f=f)
        make = lambda u: primitives.field(a['family'], base, job['axes'], u, where, axis=a['axis'], into=a['into'], seed=7 + k, **a['params'])
        if a['family'] == 'excise' and a['params'].get('flap') and first == 0 and not (CACHE / f'act{k}_flap.npz').exists():      # the flap this cut leaves hinged: one solid, turned back by the scene (pstate.flap_pose)
            save(f'act{k}_flap', primitives.flap_field(np.load(CACHE / f"herofield{a['target']}.npz")['f'], job['axes'], a['at'], a['axis'], a['into'], **a['params']), job['axes'], .5, smooth=smooth)
        if a['family'] == 'thread':      # threads are finer than any grid and each is its own rigid piece (build_parts / micro.py): only where they lie is written, from the surface of the part they are laid on
            if first == 0 and not (CACHE / f'thr{k}.npz').exists():
                put = {}
                for i, t in enumerate(primitives.threads(base, job['axes'], where, axis=a['axis'], into=a['into'], seed=7 + k, **a['params'])): put.update({f'p{i}': t['path'], f'b{i}': t['beads']})
                np.savez_compressed(CACHE / f'thr{k}.npz', **put)
            if first == 0 and a['params'].get('hair'): np.savez_compressed(CACHE / f'act{k}_hair.npz', **dict(zip('vf', primitives.hair_mesh(base, job['axes'], where, axis=a['axis'], into=a['into'], seed=7 + k, draw=a.get('draw', 1.), **a['params']))))
            continue
        if a.get('lining'):
            x, y, z = np.ix_(*job['axes']); r = np.sqrt((x - where[0]) ** 2 + (y - where[1]) ** 2 + (z - where[2]) ** 2)
            p = dict(primitives.DEFAULTS['swell'], **a['params']); bell = np.exp(-(r / p.get('radius_mm', p.get('length_mm', 9))) ** 2); outside = -base
            make = lambda u: np.minimum(p['amount_mm'] * u * bell - outside, outside + .35).astype('f')      # a layer on the hard surface, thickest at the landmark
        cutface = plane_field(fr, job['axes']) if fr['cut'] and a['family'] in RESHAPE and not a.get('lining') else None
        if first == 0 and a['family'] == 'deposit' and not a.get('lining'):          # where and when each piece is: read by the scene to throw shards from the piece that is coming off
            (CACHE / f'act{k}_pieces.json').write_text(json.dumps([[born, centre.tolist()] for born, centre, _, _ in primitives.pieces(base, job['axes'], where, seed=7 + k, **a['params'])]))
        if first == 0 and not (CACHE / f'act{k}_final.npz').exists():
            f = make(1.); save(f'act{k}_final', f if cutface is None else np.minimum(f, cutface), job['axes'], .5, smooth=smooth)
        for scene in range(first, last):
            t = scene - (n + 30) if scene >= n else scene
            u = st.progress(a, t)
            if u is None or (CACHE / f'act{k}_{scene:04d}.npz').exists(): continue
            f = make(u)
            save(f'act{k}_{scene:04d}', f if cutface is None else np.minimum(f, cutface), job['axes'], .5, smooth=smooth)
            del f; gc.collect()
        del base, cutface, make; gc.collect()
    for path in chain.values(): path.unlink(missing_ok=True)
    print('dynamic', first, last, flush=True)


if __name__ == '__main__':
    PLAN = json.loads(paths.PLAN.read_text())
    static(PLAN) if sys.argv[1] == 'static' else dynamic(PLAN, int(sys.argv[2]), int(sys.argv[3]))
