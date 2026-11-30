"""Shelf parts taken from the cavity film (the owner rejected draft4 as too static and approved the revised draft on 29 Nov; its master is scheduled for 30 Nov 12:00), so every dental topic starts from the same mouth. (The owner refused the film's draft4 as too static, then approved the revised draft: ㅇㅇ통과, 29 Nov 07:52 KST.)

    python anat_kit/warehouse/dental.py mouth        # set mouth_molar_row: three lower teeth in their gum, uncut
    python anat_kit/warehouse/dental.py handpiece    # instrument dental_handpiece: the film's high-speed handpiece with its bur

These are library parts, not a template: the composer places the set and calls the instrument like any other on the shelf.
The meshes come from the cavity template's cache (anat_kit/templates/restorative/geometry.py and build.py); nothing is modelled here.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import warehouse as W

ROW = (('full', 'lower first molar', 'tooth', 'FJ1254'), ('m2', 'lower second molar', 'tooth', 'FJ1256'), ('p2', 'lower second premolar', 'tooth', 'FJ1257'),
       ('gingiva_full', 'gingiva', 'organ', 'FJ1253'))      # the mandible is left out: below the gum it showed as a raw rough block (29 Nov); a topic that works in bone needs a variant with it
EXPORT = """
import bpy, numpy as np
root = bpy.data.objects['High-speed handpiece']; inv = root.matrix_world.inverted(); deps = bpy.context.evaluated_depsgraph_get()
def under(o):
    while o: 
        if o == root: return True
        o = o.parent
    return False
vs, fs, n = [], [], 0
for o in bpy.data.objects:
    if o.type != 'MESH' or not under(o) or 'jet' in o.name.lower() or 'droplet' in o.name.lower(): continue
    me = o.evaluated_get(deps).to_mesh(); me.calc_loop_triangles(); m = inv @ o.matrix_world
    v = np.array([m @ p.co for p in me.vertices]); f = np.array([t.vertices[:] for t in me.loop_triangles])
    if len(f): vs.append(v); fs.append(f + n); n += len(v)
np.savez_compressed(%r, v=np.concatenate(vs).astype('f'), f=np.concatenate(fs).astype('i'))
print('EXPORTED', n)
"""


def close_gum(folder, teeth, gum, below=2.5):
    """Carry the gum down past the root tips, so no root shows through its underside: under every column of gum the mass is filled to
    `below` mm under the lowest tooth vertex, with the teeth's own space left out. (The mandible that used to hold the roots is not in the
    set; with the gum as it came, root tips stood out below it.)"""
    sys.path.insert(0, str(HERE.parent / 'composer'))
    import parts
    g = np.load(folder / f'part{gum}.npz'); tv = [np.load(folder / f'part{i}.npz') for i in teeth]
    floor = min(float(t['v'][:, 2].min()) for t in tv) - below
    lo = np.minimum(g['v'].min(0), [1e9, 1e9, floor]) - 2; hi = g['v'].max(0) + 2; h = .35
    axes = [np.arange(a, b, h, dtype='f') for a, b in zip(lo, hi)]
    gumf = parts.mesh_field(g['v'].astype(float), g['f'], axes)
    under = np.maximum.accumulate((gumf > 0)[:, :, ::-1], axis=2)[:, :, ::-1]            # true below any gum in the column
    z = axes[2][None, None, :]
    filled = np.where(under & (z > floor), np.maximum(gumf, h), gumf)
    teeth_f = np.full(gumf.shape, -1e3, 'f')
    for t in tv: parts.paste(teeth_f, axes, t['v'].astype(float), t['f'])
    from scipy import ndimage as ndi
    keep = parts.CACHE; parts.CACHE = folder
    try: parts.save(f'part{gum}', np.minimum(ndi.gaussian_filter(parts.signed(filled > 0, h), .8), -teeth_f - .28), axes, .7)
    finally: parts.CACHE = keep


def mouth():
    licence, credit, note = W.bp3d_licence(); name = 'mouth_molar_row'; folder = W.STORE / 'assets' / name; folder.mkdir(parents=True, exist_ok=True)
    parts, entries = [], []
    for index, (file, part, slot, source) in enumerate(ROW):
        data = np.load(W.TOOTH_CACHE / f'{file}.npz')
        if file == 'full':                      # the film's own first molar carries its cavity; the row is of sound teeth, so take the source tooth in the film's frame, as its neighbours are
            W.deps(); import sections
            import trimesh
            m = sections.source(1254); trimesh.repair.fix_normals(m)       # faces outward: it rendered grey beside its neighbours with them as loaded
            data = dict(v=np.array(m.vertices, 'f'), f=np.array(m.faces, 'i'))
        np.savez_compressed(folder / f'part{index}.npz', v=data['v'], f=data['f'])
        entries.append(dict(file=str(folder / f'part{index}.npz'), tissue=slot))
        parts.append(dict(part=part, file=file, slot=slot, bodyparts3d=source, faces=int(len(data['f'])), sha256=W.sha256(folder / f'part{index}.npz')))
    close_gum(folder, [i for i, r in enumerate(ROW) if r[2] == 'tooth'], next(i for i, r in enumerate(ROW) if r[1] == 'gingiva'))
    for i, p in enumerate(parts): p.update(faces=int(len(np.load(folder / f'part{i}.npz')['f'])), sha256=W.sha256(folder / f'part{i}.npz'))
    record = W.manifest()
    record['assets'][name] = dict(
        kind='subject', label='아래 어금니 치열', tags=['tooth', '스케일링', '임플란트', '신경치료', '충치'], licence=licence, credit=credit,
        provenance='The mouth of the cavity film (the owner rejected draft4 as too static and approved the revised draft on 29 Nov; its master is scheduled for 30 Nov 12:00) (anat_kit/templates/restorative/geometry.py surroundings and hero), uncut: BodyParts3D 4.0 lower first molar FJ1254, '
                   f'second molar FJ1256, second premolar FJ1257, gingiva FJ1253 and mandible FJ3289 (DBCLS). {note} Copied unchanged from the template cache, in its millimetre frame (z = occlusal axis, -y = cheek side).',
        source=dict(name='factory_template', template='restorative', parts=parts), objects=[p['part'] for p in parts],
        normalised=dict(units='mm', scale=1.0, up='+Z (occlusal)', origin_mm=[0, 0, 0], slots={p['file']: p['slot'] for p in parts}, nearest_gap_mm=[]),
        files=[dict(path=str((folder / f'part{i}.npz').relative_to(W.STORE)), sha256=p['sha256'], bytes=(folder / f'part{i}.npz').stat().st_size) for i, p in enumerate(parts)],
        smoke=W.smoke_render(name, [entries]), status='smoke', acquired=time.strftime('%Y-%m-%d'))
    W.save(record); print('registered', name, [p['part'] for p in parts])


def handpiece():
    name = 'dental_handpiece'; folder = W.STORE / 'assets' / name; folder.mkdir(parents=True, exist_ok=True); out = folder / 'part0.npz'
    run = subprocess.run([W.BLENDER, '-b', str(W.TOOTH_CACHE / 'cavity.blend'), '--python-expr', EXPORT % str(out)], capture_output=True, text=True)
    if 'EXPORTED' not in run.stdout: sys.exit('export failed: ' + (run.stdout + run.stderr)[-600:])
    v = np.load(out)['v']; record = W.manifest()
    record['assets'][name] = dict(
        kind='instrument', label='치과 핸드피스', tags=['스케일링', '충치', '임플란트'], licence='original',
        provenance='The high-speed handpiece and FG bur of the cavity film (the owner rejected draft4 as too static and approved the revised draft on 29 Nov; its master is scheduled for 30 Nov 12:00) (anat_kit/templates/restorative/build.py, parametric, authored in this repository; no third-party geometry), '
                   "exported from that film's scene in the handpiece's own frame: bur tip at the origin, bur along +Z.",
        objects=['High-speed handpiece with FG bur'], normalised=dict(units='mm', scale=1.0, up='+Z (working end at z=0)', tip_mm=[0, 0, 0], size_mm=[round(float(c), 2) for c in np.ptp(v, axis=0)]),
        files=[dict(path=str(out.relative_to(W.STORE)), sha256=W.sha256(out), bytes=out.stat().st_size)], status='exported', acquired=time.strftime('%Y-%m-%d'))
    W.save(record); print('registered', name, record['assets'][name]['normalised']['size_mm'])


if __name__ == '__main__':
    {'mouth': mouth, 'handpiece': handpiece}[sys.argv[1]]()
