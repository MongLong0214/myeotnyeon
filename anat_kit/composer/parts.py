"""Subject kind part_set: any registered set of adjoining meshes from the parts warehouse, shown inside the body it belongs to.

    python parts.py static             the frame (view, cut, landmarks), the surrounding anatomy in section, the set's own parts
    python parts.py dynamic A B        per-frame meshes of every action for scene frames A..B-1 (900-929 are the loop pre-roll)

Nothing here knows a topic. The set's parts come from anat_kit/warehouse (licence and provenance in its manifest). The anatomy
around them is every BodyParts3D 4.0 element that reaches into the scene box, cut by one plane that faces the camera, with the
space between them and the skin filled as soft tissue, so the set is never shown floating (owner, 20 Nov). The view is measured
from the set: the camera looks along its thinnest direction, from the side nearer the skin, with its longest direction upright.
Actions are the warehouse's primitives (primitives.field) applied at landmarks measured from the meshes.
"""
import json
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
RESHAPE = ('swell', 'constrict', 'incise', 'rupture', 'erode', 'bore', 'ablate', 'excise')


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


def signed(occupied, h, smooth=.85):
    from scipy import ndimage as ndi
    d = ndi.distance_transform_edt(occupied) - ndi.distance_transform_edt(~occupied)
    return (ndi.gaussian_filter(d.astype('f'), smooth) * h).astype('f')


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


def save(name, field, axes, reduction=.6):
    """Mesh the 0 surface and store it; False when the field is empty."""
    import sections
    empty = CACHE / (name + '.empty')
    if not np.isfinite(field).all(): raise ValueError(f'{name}: non-finite mesh field')
    if not (np.asarray(field) > 0).any():
        (CACHE / (name + '.npz')).unlink(missing_ok=True)
        empty.write_text('empty isosurface\n'); return False
    sections.CACHE = CACHE
    sections.save(name, field, axes, reduction)
    empty.unlink(missing_ok=True)
    return True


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
    right = np.cross(-d, up); right /= np.linalg.norm(right)
    rel = cloud - centre
    tall, wide = float(np.ptp(rel @ up)), float(np.ptp(rel @ right))
    whole = max(tall * 1.5, wide * 1.3 * 16 / 9)
    scales = dict(wide=whole, mid=max(whole * .52, 30.), macro=max(whole * .24, 16.))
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
    window = dict(outline=outline.round(2).tolist(), step=step, a0=a0, b0=b0, pad=(.06 * extent + 4.) if deep else (.035 * extent + 1.5), flare=.2 if deep else .28,
                  floor=-1e4 if deep else 0. if cut else float(depth_s.min()) - 1., deep=bool(deep))
    out = dict(set=plan['subject']['set'], origin=origin.tolist(), centre=centre.tolist(), extent=extent, lo=lo.tolist(), hi=hi.tolist(), in_body=in_body, skin_depth=depth,
               d=d.tolist(), up=up.tolist(), right=right.tolist(), window=window, scales={k: [1.18 * v, .80 * v] for k, v in scales.items()}, cut=cut, parts=[])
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
    x, y, z = np.ix_(*axes); c, d = fr['centre'], fr['d']
    return -((x - c[0]) * d[0] + (y - c[1]) * d[1] + (z - c[2]) * d[2]).astype('f')


def hero_grid(fr, part, reach=6.):
    h = float(np.clip(max(np.subtract(part['hi'], part['lo'])) / 150, .3, .9))
    return [np.arange(a - reach, b + reach, h, dtype='f') for a, b in zip(part['lo'], part['hi'])]


def hero_field(fr, hero, part, axes):
    """A part of the set as a field: whole, or in section (a hollow organ keeps its wall only)."""
    f = mesh_field(hero['v'], hero['f'], axes)
    if not fr['cut']: return f
    if part['wall']:
        wall = min(part['wall'], .3 * float(f.max()))
        f = np.minimum(f, wall - f)
    return np.minimum(f, plane_field(fr, axes))


def static(plan):
    fr = frame(plan); parts = heroes(plan); W = warehouse()
    from pstate import PartState
    st = PartState(plan, fr)
    reshaped = {a['target'] for a in st.actions if a['family'] in RESHAPE}
    for i, (hero, part) in enumerate(zip(parts, fr['parts'])):
        if fr['cut'] or i in reshaped:
            axes = hero_grid(fr, part); f = hero_field(fr, hero, part, axes)
            np.savez_compressed(CACHE / f'herofield{i}.npz', f=f, x=axes[0], y=axes[1], z=axes[2])
            save(f'hero{i}', f, axes, .5)
        else: np.savez_compressed(CACHE / f'hero{i}.npz', v=hero['v'].astype('f'), f=hero['f'].astype('i'))
    # Per-frame meshes are kept by what made them: an action whose own inputs (its primitive, numbers, place, span, and the reshapes
    # before it on the same part) and the meshing code are unchanged keeps its files, so a retry or a fix recomputes only the beats
    # that changed (owner, 29 Nov: drafts are ultra-low; most of a draft's time was these meshes).
    import hashlib
    code = hashlib.sha256((paths.HERE / 'parts.py').read_bytes() + (paths.KIT / 'warehouse/primitives.py').read_bytes()).hexdigest()
    chain = {}
    for a in st.actions:
        own = {k: v for k, v in a.items() if k != 'index'}
        key = hashlib.sha256(json.dumps([code, fr['cut'], fr['d'], own, chain.get(a['target'])], sort_keys=True, default=str).encode()).hexdigest()
        if a['target'] is not None: chain[a['target']] = key
        stamp = CACHE / f"act{a['index']}.key"
        if not stamp.exists() or stamp.read_text() != key:
            for old in list(CACHE.glob(f"act{a['index']}_*.npz")) + list(CACHE.glob(f"act{a['index']}_*.empty")): old.unlink()
            stamp.write_text(key)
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
    if a['family'] in RESHAPE:
        d = np.load(CACHE / f"herofield{a['target']}.npz")
        job.update(axes=[d['x'], d['y'], d['z']], base=d['f'])
        return job
    p = dict(primitives.DEFAULTS[a['family']], **a['params'])
    if a['family'] == 'flow':
        path = np.array(a['path']); reach = p['radius_mm'] * 1.4 + 2; h = float(np.clip(p['radius_mm'] / 4, .3, 1.2))
        lo, hi = path.min(0) - reach, path.max(0) + reach
    else:
        reach = {'deposit': p.get('spread_mm', 10) + 2 * p.get('size_mm', 2) + 2, 'suture': p.get('length_mm', 24) + 6, 'staple': p.get('length_mm', 24) + 6,
                 'insert': p.get('depth_mm', 12) + 24, 'deploy': max(p.get('radius_mm', 6), p.get('length_mm', 16)) + 4}[a['family']]
        h = float(np.clip(reach / 70, .18, .8)); at = np.array(a['at']); lo, hi = at - reach, at + reach
    axes = [np.arange(x, y, h, dtype='f') for x, y in zip(lo, hi)]
    base = None
    if a['family'] == 'deposit':                               # pieces settle on the bare surface of the part they belong to, never in or on another tissue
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
            if a['target'] in chain: job['base'] = chain[a['target']]
            done = primitives.field(a['family'], job['base'], job['axes'], 1., a['at'], axis=a['axis'], into=a['into'], **a['params'])
            chain[a['target']] = done
        jobs.append(job)
    for job in jobs:
        a = job['a']; k = a['index']
        if a['family'] == 'insert' and a.get('instrument'): continue      # the instrument's own mesh goes in; no bare shaft is made
        if a.get('spares'): continue                                      # a removal that only takes a crust off makes no mesh of its own
        where = a['path'] if a['family'] == 'flow' else a['at']
        make = lambda u: primitives.field(a['family'], job['base'], job['axes'], u, where, axis=a['axis'], into=a['into'], seed=7 + k, **a['params'])
        if a.get('lining'):
            x, y, z = np.ix_(*job['axes']); r = np.sqrt((x - where[0]) ** 2 + (y - where[1]) ** 2 + (z - where[2]) ** 2)
            p = dict(primitives.DEFAULTS['swell'], **a['params']); bell = np.exp(-(r / p.get('radius_mm', p.get('length_mm', 9))) ** 2); outside = -job['base']
            make = lambda u: np.minimum(p['amount_mm'] * u * bell - outside, outside + .35).astype('f')      # a layer on the hard surface, thickest at the landmark
        cutface = plane_field(fr, job['axes']) if fr['cut'] and a['family'] in RESHAPE and not a.get('lining') else None
        if first == 0 and a['family'] == 'deposit' and not a.get('lining'):          # where and when each piece is: read by the scene to throw shards from the piece that is coming off
            (CACHE / f'act{k}_pieces.json').write_text(json.dumps([[born, centre.tolist()] for born, centre, _, _ in primitives.pieces(job['base'], job['axes'], where, seed=7 + k, **a['params'])]))
        if first == 0 and not (CACHE / f'act{k}_final.npz').exists():
            f = make(1.); save(f'act{k}_final', f if cutface is None else np.minimum(f, cutface), job['axes'], .5)
        for scene in range(first, last):
            t = scene - (n + 30) if scene >= n else scene
            u = st.progress(a, t)
            if u is None or (CACHE / f'act{k}_{scene:04d}.npz').exists(): continue
            f = make(u)
            save(f'act{k}_{scene:04d}', f if cutface is None else np.minimum(f, cutface), job['axes'], .5)
    print('dynamic', first, last, flush=True)


if __name__ == '__main__':
    PLAN = json.loads(paths.PLAN.read_text())
    static(PLAN) if sys.argv[1] == 'static' else dynamic(PLAN, int(sys.argv[2]), int(sys.argv[3]))
