"""Parts warehouse: find a part a plan needs and the library lacks, check its licence, normalise it, register it, smoke-render it.

    python anat_kit/warehouse/warehouse.py NEED.json        # or a JSON object on the command line
    python anat_kit/warehouse/warehouse.py --offer          # print the vocabulary the warehouse adds to the composer's

A need is {kind, name, label_ko, topic, ...}:
    subject     terms: [English anatomical names]   meshes from BodyParts3D 4.0, one set of adjacent parts
    action      family, draws                        a parametric primitive from primitives.py
    instrument  terms                                the existing catalog.json, then Smithsonian CC0
    texture     terms                                Poly Haven, then ambientCG (both CC0)
    sound       terms                                Freesound (CC0 or CC BY), needs a token in the keychain

Nothing is modelled by hand here and nothing unlicensed is kept: a need no source satisfies is refused and the reason is
written to manifest.json under `refused`. Files stay on disk under STORE (never in git); manifest.json carries their
hashes, licence, credit and provenance in the field names of anat_kit/library/catalog.json.
Exit 0 registered, 1 usage or environment, 2 refused.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SHARED = Path(os.environ.get('ANAT_SHARED_WORK', '/Users/isaac/projects/verdict-kr/work'))
STORE = Path(os.environ.get('ANAT_WAREHOUSE_STORE', SHARED / 'anat_kit/warehouse'))
DEPS = SHARED / 'episodes/anat_rootcanal/production'       # trimesh, scikit-image, fast_simplification: the composer's own packages
BP3D = SHARED / 'research/anatomy3d/bodyparts3d_4.0'
BP3D_OBJ = BP3D / 'obj/isa_BP3D_4.0_obj_99'
ZANATOMY = SHARED / 'research/anatomy3d/zanatomy'
CATALOG = REPO / 'anat_kit/library/catalog.json'
MANIFEST = Path(os.environ.get('ANAT_WAREHOUSE_MANIFEST', HERE / 'manifest.json'))
BLENDER = os.environ.get('BLENDER', '/Applications/Blender.app/Contents/MacOS/Blender')
AGENT = 'asset-library-client/0.1'
FACES = 30000          # per part after decimation
ADJACENT_MM = 12.0     # a part further than this from every other part of its set is floating
SMOKE = (270, 480)

# What each source may contribute. Z-Anatomy is share-alike; new work does not use it (decision of 2026-11-21, ASSETS_RIGHTS.md).
ACCEPTS = {'bodyparts3d': {'CC-BY-4.0'}, 'zanatomy': set(), 'nih3d': {'CC0-1.0', 'CC-BY-4.0'}, 'smithsonian': {'CC0-1.0'},
           'polyhaven': {'CC0-1.0'}, 'ambientcg': {'CC0-1.0'}, 'freesound': {'CC0-1.0', 'CC-BY-4.0', 'CC-BY-3.0'}, 'original': {'original'}, 'factory_template': {'CC-BY-4.0'}}
NEEDS_CREDIT = {'CC-BY-4.0', 'CC-BY-3.0'}
TISSUES = (('hair', 'eyebrow|hair'), ('skin', 'skin|dermis|epidermis|nail fold|ear'), ('tooth', 'tooth|incisor|molar|canine'), ('cartilage', 'cartilage|meniscus|disc'), ('artery', 'artery|aorta|arterial'), ('vein', 'vein|vena|venous'),
           ('nerve', 'nerve|plexus|ganglion'), ('brain', 'gyrus|lobule|cerebral|cerebrum|cortex'), ('muscle', 'muscle|sphincter|diaphragm'), ('valve', 'valve|cusp|leaflet'),
           ('bone', 'bone|phalanx|vertebra|rib|skull|mandible|maxilla|femur|tibia|fibula|humerus|radius|ulna|scapula|clavicle|sternum|patella|sacrum|trapezium|scaphoid|calcaneus|talus|carpal|tarsal|concha|vomer'))


class Refused(Exception):
    pass


def deps():
    for path in (DEPS, DEPS / '.cache/deps'):
        if str(path) not in sys.path:
            sys.path.insert(0, str(path))


def sha256(path):
    with open(path, 'rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def manifest():
    if MANIFEST.exists():
        return json.loads(MANIFEST.read_text())
    return {'_about': 'Parts the warehouse acquired. Files are under STORE (see warehouse.py), not in git. status "smoke" = licensed, normalised and '
            'smoke-rendered; it is not the catalogue\'s "certified" (gates/realism.py has not judged it).', 'assets': {}, 'primitives': {}, 'refused': {}}


def save(record):
    MANIFEST.write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n')


def slug(text):
    return re.sub(r'[^a-z0-9]+', '_', str(text).lower()).strip('_')[:48]


# ---- licences

def licence_id(text):
    """The licence a source page or file states, as one id; anything unclear is 'unknown' and is refused."""
    t = ' '.join(str(text).lower().split())
    if re.search(r'share-?\s?alike|by-sa', t):
        return 'CC-BY-SA'
    if re.search(r'non-?\s?commercial|by-nc', t):
        return 'CC-BY-NC'
    if re.search(r'no-?\s?deriv|by-nd', t):
        return 'CC-BY-ND'
    if re.search(r'cc0|creative commons 0|public domain|publicdomain/zero', t):
        return 'CC0-1.0'
    if re.search(r'attribution 4\.0|by/4\.0|cc[ -]by[ -]4\.0', t):
        return 'CC-BY-4.0'
    if re.search(r'attribution 3\.0|by/3\.0|cc[ -]by[ -]3\.0', t):
        return 'CC-BY-3.0'
    return 'unknown'


def licence_problem(source, licence, credit=''):
    if licence not in ACCEPTS.get(source, set()):
        return f'{source} material under {licence} is not accepted (accepted from {source}: {sorted(ACCEPTS.get(source, set())) or "nothing"})'
    if licence in NEEDS_CREDIT and not credit.strip():
        return f'{licence} needs a credit line and none was recorded'
    return None


def get(url, timeout=30, binary=False):
    request = urllib.request.Request(url, headers={'User-Agent': AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as reply:
        data = reply.read()
    return data if binary else data.decode('utf-8', 'replace')


def text_of(markup):
    import html
    return html.unescape(re.sub(r'\s+', ' ', re.sub(r'<(script|style)\b.*?</\1>|<[^>]+>', ' ', markup, flags=re.S)))


# ---- BodyParts3D 4.0 (local)

def bp3d_licence():
    """(licence, credit, note) read from the downloaded licence page, not assumed."""
    page = text_of((BP3D / 'lic.html').read_text(errors='replace'))
    start = page.find('The license for this database')
    stated = page[start:start + 400] if start >= 0 else ''
    credit = re.search(r'"(BodyParts3D, [^"]+)"', page)
    if not stated or not credit:
        raise Refused(f'{BP3D / "lic.html"} does not state a licence and a credit line')
    note = ('lic.html (last updated 2025/02/25) states Creative Commons Attribution 4.0 International; README_e.html carries one stale link '
            'to by-sa/2.1/jp next to the same CC BY 4.0 text. The licence page is the record used.')
    return licence_id(stated), credit[1], note


def bp3d_index():
    """{anatomical name: {fma, files}} from the is-a table; a name lists every element file under it."""
    names = {}
    for line in (BP3D / 'isa_element_parts.txt').read_text().splitlines()[1:]:
        cells = line.split('\t')
        if len(cells) == 3:
            entry = names.setdefault(cells[1].strip().lower(), {'fma': cells[0], 'files': []})
            if cells[2] not in entry['files']:
                entry['files'].append(cells[2])
    return names


def words(text):
    return [w for w in re.sub(r'[^a-z0-9]+', ' ', str(text).lower()).split() if w not in ('of', 'the', 'a')]


def bp3d_match(term, names):
    """The index name for a term: exact, else the shortest name holding all its words. Left side when the term names no side."""
    term = ' '.join(str(term).lower().split())
    name = term if term in names else None
    if not name:
        wanted = set(words(term))
        held = sorted((n for n in names if wanted and wanted <= set(words(n)) and not re.match(r'(left|right) ', n)), key=lambda n: (len(words(n)), len(n), n))
        name = held[0] if held and set(words(held[0])) - wanted <= {'bone', 'proper', 'organ'} else None      # a longer name may be another structure: daily.extract asks
    if name and 'left' not in words(name) and 'right' not in words(name) and len(names[name]['files']) > 1:
        left = [n for n in names if sorted(words(n)) == sorted(words(name) + ['left'])]      # 'left first metatarsal bone', 'proximal phalanx of left big toe'
        name = left[0] if left else name
    return name


def bp3d_near(term, names, count=12):
    wanted = set(words(term)) - {'left', 'right', 'bone', 'joint'}
    scored = sorted(((len(wanted & set(words(n))), -len(n), n) for n in names if wanted & set(words(n))), reverse=True)
    return [n for _, _, n in scored[:count]]


def tissue(name):
    return next((t for t, pattern in TISSUES if re.search(rf'\b({pattern})', name)), 'organ')


def nearest_gaps(clouds):
    """For each vertex cloud, the distance in mm to the nearest vertex of any other cloud."""
    from scipy.spatial import cKDTree
    trees = [cKDTree(c) for c in clouds]
    return [min(float(trees[j].query(c[:: max(1, len(c) // 4000)])[0].min()) for j in range(len(clouds)) if j != i) for i, c in enumerate(clouds)]


# A term that names part of one BodyParts3D element: the index name it is filed under, and the plane that keeps the part (z in the source frame, mm; the head's skin is a piece of the whole-body skin FJ2810, 'skin of head' is its upper end).
# The cut is a crop of the DBCLS mesh and nothing is reshaped; the provenance says so (CC BY 4.0 asks for the change to be stated).
CROPS = {'skin of head': ('skin', 1400.0)}
SKIN_MARGIN_MM = 40.0      # the whole-body skin (FJ2810) named with organs of the trunk is cut to the band and the side of the body they lie in, this much beyond them
# Layers of the body wall that lie between a deep organ and the skin over it. When a set's skin (or another part) floats, the nearest of these that touch both
# are added to the set, so the skin is shown over the organ without a gap (owner, 2026-11-20: a part shown without its neighbour floats). Only meshes, never modelled.
BRIDGES = ('left twelfth rib', 'left eleventh rib', 'iliocostalis lumborum', 'left psoas major', 'left external oblique', 'right twelfth rib', 'right psoas major')


def crop_box(mesh, lo, hi):
    """The part of a mesh inside the box lo..hi (source mm; None leaves a side open), cut open at its planes."""
    for k in range(3):
        for bound, sign in ((lo[k], 1), (hi[k], -1)):
            if bound is not None:
                normal = [0, 0, 0]; normal[k] = sign; point = [0, 0, 0]; point[k] = bound
                mesh = mesh.slice_plane(point, normal, cap=False)
    return mesh


def crop_above(mesh, z):
    """The part of a mesh at or above z (source mm), cut open at the plane."""
    return mesh.slice_plane([0, 0, z], [0, 0, 1], cap=False)


TOOTH_WORDS = {'tooth', 'teeth', 'enamel', 'dentin', 'dentine', 'pulp', 'molar', 'cementum'}      # not 'canal' or 'crown': 'anal canal' and 'ear canal' were registered as a molar (29 Nov)
TOOTH_CACHE = Path(os.environ.get('ANAT_TOOTH_CACHE', REPO.parent / 'anat-kit-pipeline/.astra-work/restorative/cache'))
TOOTH_PARTS = (('m1', 'dentin of lower first molar, cut lengthwise', 'tooth'), ('enamel', 'enamel', 'tooth'), ('pulp', 'pulp chamber and root canals', 'nerve'),
               ('ligament', 'periodontal ligament', 'cartilage'), ('gingiva', 'gingiva', 'organ'), ('jaw', 'mandible around the socket', 'bone'))


def wrap_tooth(need):
    """The sectioned lower first molar the approved root-canal and cavity films are built from, copied from the cavity template's cache."""
    licence, credit, note = bp3d_licence()
    lacking = [f for f, _, _ in TOOTH_PARTS if not (TOOTH_CACHE / f'{f}.npz').exists()]
    if lacking:
        raise Refused(f'the cavity template cache {TOOTH_CACHE} lacks {lacking}; run anat_kit/templates/restorative/geometry.py hero and surroundings there')
    name = slug(need['name']); folder = STORE / 'assets' / name; folder.mkdir(parents=True, exist_ok=True)
    entries, parts = [], []
    for index, (file, part, slot) in enumerate(TOOTH_PARTS):
        data = np.load(TOOTH_CACHE / f'{file}.npz')
        np.savez_compressed(folder / f'part{index}.npz', v=data['v'], f=data['f'])
        entries.append(dict(file=str(folder / f'part{index}.npz'), tissue=slot))
        parts.append(dict(part=part, file=file, slot=slot, faces=int(len(data['f'])), sha256=sha256(folder / f'part{index}.npz')))
    smoke = smoke_render(name, [entries])
    return 'assets', name, dict(
        kind='subject', label=need.get('label_ko') or name, tags=sorted({need.get('topic', ''), 'tooth'} - {''}), licence=licence, credit=credit,
        provenance='Layers of the lower first molar built by anat_kit/templates/restorative/geometry.py (the cavity film (the owner rejected draft4 as too static and approved the revised draft on 29 Nov; its master is scheduled for 30 Nov 12:00)) on the registration of the approved '
                   'root-canal film: the tooth is BodyParts3D 4.0 FJ1254 (DBCLS); enamel thickness, pulp chamber, canals and ligament are distance fields authored in this '
                   f'repository on that mesh. {note} Copied unchanged, in the template\'s own millimetre frame (z = occlusal axis).',
        source=dict(name='factory_template', template='restorative', parts=parts), objects=[p['part'] for p in parts],
        normalised=dict(units='mm', scale=1.0, up='+Z (occlusal)', origin_mm=[0, 0, 0], slots={p['file']: p['slot'] for p in parts}, nearest_gap_mm=[]),
        files=[dict(path=str((folder / f'part{i}.npz').relative_to(STORE)), sha256=p['sha256'], bytes=(folder / f'part{i}.npz').stat().st_size) for i, p in enumerate(parts)],
        smoke=smoke, status='smoke')


def acquire_subject(need):
    if TOOTH_WORDS & set(words(' '.join(need.get('terms') or []) + ' ' + need['name'])):
        return wrap_tooth(need)
    licence, credit, note = bp3d_licence()
    problem = licence_problem('bodyparts3d', licence, credit)
    if problem:
        raise Refused(problem)
    names, parts, missing = bp3d_index(), [], []
    cropped = {}
    for term in need.get('terms') or []:
        crop = CROPS.get(' '.join(str(term).lower().split()))
        name = crop[0] if crop and crop[0] in names else bp3d_match(term, names)
        if crop and name == crop[0]: cropped[name] = crop[1]
        if not name:
            missing.append(f'{term!r} (nearest BodyParts3D names: {bp3d_near(term, names)[:6]})')
        elif len(names[name]['files']) > 64:
            missing.append(f'{term!r} matches {name!r}, a class of {len(names[name]["files"])} meshes; name the parts')
        else:
            parts += [dict(part=name, fma=names[name]['fma'], file=f, **({'crop_above_z_mm': cropped[name]} if name in cropped else {})) for f in names[name]['files'] if f not in [p['file'] for p in parts]]
    if not parts:
        zanatomy = f' Z-Anatomy ({licence_id((ZANATOMY / "License.txt").read_text(errors="replace")) if (ZANATOMY / "License.txt").exists() else "not on disk"}) is not accepted.'
        raise Refused('no accepted source has ' + ('; '.join(missing) or 'any named part') + '.' + zanatomy + ' Nothing was modelled in its place.')
    if len(missing) * 2 >= len(need['terms']):
        raise Refused(f"only {len(need['terms']) - len(missing)} of the {len(need['terms'])} structures of {need['name']!r} are in an accepted source; no accepted source has "
                      + '; '.join(missing) + '. A subject missing half of itself is not registered and nothing was modelled in its place.')
    absent = ['no accepted source has ' + m + '; the set was registered without it and nothing was modelled in its place' for m in missing]
    deps()
    import trimesh
    import fast_simplification
    meshes = []
    load = lambda part: trimesh.load_mesh(BP3D_OBJ / f'{part["file"]}.obj', process=True)
    others = [load(p) for p in parts if p['part'] != 'skin'] if any(p['part'] == 'skin' and 'crop_above_z_mm' not in p for p in parts) else []
    if others:      # the skin over these organs, not the whole body: the band they lie in and their side of the midline
        lo = np.min([m.bounds[0] for m in others], 0); hi = np.max([m.bounds[1] for m in others], 0); mid = (lo + hi) / 2
        box = [[None, None, float(lo[2] - SKIN_MARGIN_MM)], [None, None, float(hi[2] + SKIN_MARGIN_MM)]]
        if abs(mid[0]) > 15: box[0 if mid[0] > 0 else 1][0] = 0.0
        for p in parts:
            if p['part'] == 'skin' and 'crop_above_z_mm' not in p: p['crop_box_mm'] = box
    for part in parts:
        source = BP3D_OBJ / f'{part["file"]}.obj'
        if not source.exists():
            raise Refused(f'{part["file"]}.obj is in the BodyParts3D index and not in {BP3D_OBJ}')
        mesh = trimesh.load_mesh(source, process=True)
        if 'crop_above_z_mm' in part: mesh = crop_above(mesh, part['crop_above_z_mm'])
        if 'crop_box_mm' in part: mesh = crop_box(mesh, *part['crop_box_mm'])
        part.update(sha256=sha256(source), faces_source=int(len(mesh.faces)), watertight=bool(mesh.is_watertight))
        v, f = np.asarray(mesh.vertices, 'f'), np.asarray(mesh.faces, 'i')
        if len(f) > FACES:
            v, f = fast_simplification.simplify(v, f, target_reduction=1 - FACES / len(f))
        part.update(faces=int(len(f)), slot=tissue(part['part']))
        meshes.append((np.asarray(v, 'f'), np.asarray(f, 'i')))
    gaps = nearest_gaps([v for v, _ in meshes]) if len(meshes) > 1 else []
    for _ in range(3):      # bridge a floating part with the body-wall layers between it and the rest (BRIDGES), nearest first
        if not any(g > ADJACENT_MM for g in gaps): break
        from scipy.spatial import cKDTree
        held = {p['part'] for p in parts}; added = False
        for term in BRIDGES:
            name = bp3d_match(term, names)
            if not name or name in held or len(names[name]['files']) != 1 or not (BP3D_OBJ / f"{names[name]['files'][0]}.obj").exists(): continue
            mesh = trimesh.load_mesh(BP3D_OBJ / f"{names[name]['files'][0]}.obj", process=True); v, f = np.asarray(mesh.vertices, 'f'), np.asarray(mesh.faces, 'i')
            tree = cKDTree(v); near = [float(tree.query(c[:: max(1, len(c) // 4000)])[0].min()) for c, _ in meshes]
            if not any(n <= ADJACENT_MM for n, g in zip(near, gaps) if g > ADJACENT_MM) or not any(n <= ADJACENT_MM for n, g in zip(near, gaps) if g <= ADJACENT_MM): continue
            if len(f) > FACES: v, f = fast_simplification.simplify(v, f, target_reduction=1 - FACES / len(f))
            parts.append(dict(part=name, fma=names[name]['fma'], file=names[name]['files'][0], sha256=sha256(BP3D_OBJ / f"{names[name]['files'][0]}.obj"), faces_source=int(len(mesh.faces)),
                              watertight=bool(mesh.is_watertight), faces=int(len(f)), slot=tissue(name), bridge=True))
            meshes.append((np.asarray(v, 'f'), np.asarray(f, 'i'))); gaps = nearest_gaps([v for v, _ in meshes]); added = True; break
        if not added: break
    floating = [f'{p["part"]} ({g:.1f} mm)' for p, g in zip(parts, gaps) if g > ADJACENT_MM]
    if floating:
        raise Refused(f'parts of one subject must touch or adjoin in the source: {floating} are further than {ADJACENT_MM} mm from every other part; '
                      'a part shown without its neighbour floats (owner, 2026-11-20). Name the structure between them.')
    lo = np.min([v.min(0) for v, _ in meshes], 0); hi = np.max([v.max(0) for v, _ in meshes], 0)
    origin = (lo + hi) / 2
    name = slug(need['name']); folder = STORE / 'assets' / name; folder.mkdir(parents=True, exist_ok=True)
    lines, offset, entries = [f'# {name}: BodyParts3D 4.0 parts, mm, +Z up, origin = set centre (source = this + {origin.round(3).tolist()})', f'# {credit}'], 1, []
    for index, (part, (v, f)) in enumerate(zip(parts, meshes)):
        v = v - origin
        np.savez_compressed(folder / f'part{index}.npz', v=v, f=f)
        entries.append(dict(file=str(folder / f'part{index}.npz'), tissue=part['slot']))
        lines += [f'o {part["file"]}_{slug(part["part"])}', f'usemtl {part["slot"]}'] + ['v %.4f %.4f %.4f' % tuple(p) for p in v] + ['f %d %d %d' % tuple(t + offset) for t in f]
        offset += len(v)
    obj = folder / f'{name}.obj'
    obj.write_text('\n'.join(lines) + '\n')
    smoke = smoke_render(name, [entries])
    record = dict(
        kind='subject', label=need.get('label_ko') or name, tags=sorted({need.get('topic', ''), *[p['slot'] for p in parts]} - {''}), licence=licence, credit=credit,
        provenance=f'BodyParts3D Release 4.0, The Database Center for Life Science (DBCLS), isa_BP3D_4.0_obj_99, downloaded {(BP3D / "downloaded_at.txt").read_text().strip()}. '
                   f'{note} Changes: decimated to at most {FACES} faces a part, recentred, no reshaping'
                   + ''.join(f"; {p['part']} cropped to the part of it above z = {p['crop_above_z_mm']:g} mm of the source frame (a plane cut, cap left open)" for p in parts if 'crop_above_z_mm' in p)
                   + ''.join(f"; {p['part']} cropped to the box {p['crop_box_mm']} mm of the source frame (plane cuts, caps left open)" for p in parts if 'crop_box_mm' in p)
                   + ''.join(f"; {p['part']} added as the body wall between parts that would otherwise float" for p in parts if p.get('bridge')) + '.',
        source=dict(name='bodyparts3d', release='4.0', licence_page_sha256=sha256(BP3D / 'lic.html'), parts=parts),
        objects=[p['part'] for p in parts],
        normalised=dict(units='mm', scale=1.0, up='+Z', origin_mm=[round(float(c), 3) for c in origin], size_mm=[round(float(c), 1) for c in hi - lo],
                        slots={p['file']: p['slot'] for p in parts}, nearest_gap_mm=[round(g, 2) for g in gaps]),
        files=[dict(path=str(obj.relative_to(STORE)), sha256=sha256(obj), bytes=obj.stat().st_size)], smoke=smoke, status='smoke', not_found=absent)
    return 'assets', name, record


# ---- actions

def acquire_action(need):
    import primitives
    family = primitives.FAMILIES.get(need.get('family'))
    if not family:
        raise Refused(f"action {need['name']!r} fits none of the primitive families {sorted(primitives.FAMILIES)}; no asset can stand in for a motion, so it stays missing")
    deps()
    name = slug(need['name']); folder = STORE / 'primitives' / name; folder.mkdir(parents=True, exist_ok=True)
    frames = []
    for index, u in enumerate((0.15, 0.55, 1.0)):
        v, f = primitives.demo_mesh(need['family'], u)
        np.savez_compressed(folder / f'u{index}.npz', v=v, f=f)
        frames.append([dict(file=str(folder / f'u{index}.npz'), tissue='organ')])
    smoke = smoke_render(name, frames)
    record = dict(kind='action', family=need['family'], params=family['params'], draws=need.get('draws') or family['draws'], label=need.get('label_ko') or name,
                  tags=sorted({need.get('topic', '')} - {''}), licence='original',
                  provenance='Parametric distance-field primitive authored in this repository (anat_kit/warehouse/primitives.py); no third-party geometry. '
                             'Sizes and rates come from the plan, which cites them.',
                  call=f"primitives.field('{need['family']}', base, axes, u, at, **params)", smoke=smoke, status='smoke')
    return 'primitives', name, record


# ---- instruments, textures, sounds

def smithsonian(term):
    """CC0 3-D records of the Smithsonian Open Access API (public demo key; a few requests an hour)."""
    query = urllib.parse.quote(f'{term} AND online_media_type:"3D Models"')
    reply = json.loads(get(f'https://api.si.edu/openaccess/api/v1.0/search?q={query}&rows=5&api_key=DEMO_KEY'))
    rows = (reply.get('response') or {}).get('rows') or []
    return [dict(id=r.get('id'), title=r.get('title'), url=(r.get('content') or {}).get('descriptiveNonRepeating', {}).get('record_link')) for r in rows
            if 'CC0' in json.dumps((r.get('content') or {}).get('descriptiveNonRepeating', {}).get('metadata_usage', {}))]


def library_instruments():
    """Catalogue ids that library/instruments.py can build."""
    sys.path.insert(0, str(HERE.parent / 'library'))
    return {'scalpel_15', 'tissue_forceps_adson', 'elevator_straight', 'extraction_forceps_150', 'needle_holder_crile_wood'}


def acquire_instrument(need):
    """The catalogue's own instrument when the need names it, else one built here from published sizes (instruments.py)."""
    import instruments
    catalogue = json.loads(CATALOG.read_text())['assets'] if CATALOG.exists() else {}
    named = set(words(need['name'].replace('_', ' '))) - {'dental', 'surgical', 'medical', 'instrument', 'tool'}
    held = [i for i, a in catalogue.items() if a.get('kind') == 'instrument' and named and named <= set(words(i + ' ' + ' '.join(a.get('objects', []))))]
    if held:
        asset = catalogue[held[0]]
        import library_tool
        if held[0] in library_instruments():      # the library builds it: give the entry its mesh (a catalogue entry without one is never drawn, and a plan then shows a smooth rod)
            name = slug(need['name']); folder = STORE / 'assets' / name; folder.mkdir(parents=True, exist_ok=True); out = folder / 'part0.npz'
            try: size = library_tool.export(held[0], out)
            except RuntimeError as error: raise Refused(str(error))
            return 'assets', name, dict(kind='instrument', label=need.get('label_ko') or held[0], tags=sorted({need.get('topic', '')} - {''}), licence=asset['licence'], provenance=f'Already in anat_kit/library/catalog.json as {held[0]!r} (status {asset["status"]}): ' + asset['provenance'] + ' Exported from the library builder (anat_kit/warehouse/library_tool.py) with its bevels and grind applied: working tip at the origin, long axis +Z.',
                                        objects=asset.get('objects', []), catalog_id=held[0], normalised=dict(units='mm', scale=1.0, up='+Z (working end at z=0)', tip_mm=[0, 0, 0], size_mm=size),
                                        files=[dict(path=str(out.relative_to(STORE)), sha256=sha256(out), bytes=out.stat().st_size)], status='exported')
        return 'assets', slug(need['name']), dict(kind='instrument', label=need.get('label_ko') or held[0], tags=sorted({need.get('topic', '')} - {''}), licence=asset['licence'],
                                                   provenance=f'Already in anat_kit/library/catalog.json as {held[0]!r} (status {asset["status"]}): ' + asset['provenance'],
                                                   objects=asset.get('objects', []), catalog_id=held[0], status='in_catalog')
    deps()
    kind = instruments.find(words(' '.join([need['name'].replace('_', ' ')] + list(need.get('terms') or []))))
    if not kind:
        raise Refused(f"no generator in instruments.py is a {need['name']!r} (terms {need.get('terms')}); it has {sorted(instruments.DIMS)}. Add one with its published sizes; none was improvised.")
    v, f, sources = instruments.build(kind)
    name = slug(need['name']); folder = STORE / 'assets' / name; folder.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(folder / 'part0.npz', v=v, f=f)
    smoke = smoke_render(name, [[dict(file=str(folder / 'part0.npz'), tissue='instrument')]], least=0.001)
    return 'assets', name, dict(kind='instrument', label=need.get('label_ko') or kind, tags=sorted({need.get('topic', ''), kind} - {''}), licence='original',
                                provenance=f'Original parametric model authored in this repository (anat_kit/warehouse/instruments.py, generator {kind!r}). No third-party geometry. '
                                           'Sizes are published nominal sizes, each listed with its source and not yet checked against a maker drawing.',
                                generator=kind, dimension_sources=sources, objects=[kind], normalised=dict(units='mm', scale=1.0, up='+Z (working end at z=0 or the far end)', size_mm=[round(float(c), 2) for c in v.max(0) - v.min(0)], **({'tip_mm': instruments.TIPS[kind]} if kind in instruments.TIPS else {}), **({'rim_mm': instruments.RIMS[kind]} if kind in instruments.RIMS else {})),
                                files=[dict(path=str((folder / 'part0.npz').relative_to(STORE)), sha256=sha256(folder / 'part0.npz'), bytes=(folder / 'part0.npz').stat().st_size)], smoke=smoke, status='smoke')


def polyhaven(term):
    wanted = set(words(term))
    catalogue = json.loads(get('https://api.polyhaven.com/assets?t=textures'))
    scored = sorted(((len(wanted & set(words(' '.join([k, a['name']] + a.get('tags', []) + a.get('categories', []))))), a.get('download_count', 0), k) for k, a in catalogue.items()), reverse=True)
    if not scored or scored[0][0] < len(wanted):
        return None
    key = scored[0][2]
    stated = licence_id(text_of(get('https://polyhaven.com/license')))
    files = json.loads(get(f'https://api.polyhaven.com/files/{key}'))['Diffuse']['1k']['jpg']
    return dict(source='polyhaven', id=key, title=catalogue[key]['name'], licence=stated, url=files['url'], page=f'https://polyhaven.com/a/{key}',
                licence_page='https://polyhaven.com/license', authors=sorted(catalogue[key].get('authors', {})))


def ambientcg(term):
    reply = json.loads(get('https://ambientcg.com/api/v2/full_json?' + urllib.parse.urlencode(dict(q=term, type='Material', limit=5, sort='Popular', include='downloadData'))))
    wanted = set(words(term))
    for asset in reply.get('foundAssets', []):
        if wanted <= set(words(' '.join([asset['assetId'], asset.get('displayName', '')] + asset.get('tags', [])))):
            packs = asset['downloadFolders']['default']['downloadFiletypeCategories']['zip']['downloads']
            pack = next((p for p in packs if p.get('attribute') == '1K-JPG'), None)
            if pack:
                return dict(source='ambientcg', id=asset['assetId'], title=asset.get('displayName'), licence=licence_id(text_of(get('https://docs.ambientcg.com/license/'))),
                            url=pack['downloadLink'], page=asset.get('shortLink'), licence_page='https://docs.ambientcg.com/license/', authors=['ambientCG'])
    return None


def acquire_texture(need):
    tried = []
    for term in need.get('terms') or [need['name']]:
        for finder in (polyhaven, ambientcg):
            try:
                hit = finder(term)
            except Exception as error:
                tried.append(f'{finder.__name__} did not answer for {term!r} ({type(error).__name__})'); continue
            if not hit:
                tried.append(f'{finder.__name__} has nothing tagged {term!r}'); continue
            problem = licence_problem(hit['source'], hit['licence'])
            if problem:
                tried.append(problem); continue
            name = slug(need['name']); folder = STORE / 'assets' / name; folder.mkdir(parents=True, exist_ok=True)
            data = get(hit['url'], timeout=120, binary=True)
            if hit['url'].endswith('.zip') or data[:2] == b'PK':
                import io, zipfile
                pack = zipfile.ZipFile(io.BytesIO(data))
                member = next((m for m in pack.namelist() if re.fullmatch(r'[\w.-]+_Color\.jpg', m)), None)
                if not member:
                    tried.append(f'{hit["id"]} has no colour map'); continue
                data = pack.read(member)
            image = folder / f'{name}.jpg'
            image.write_bytes(data)
            deps(); import trimesh
            ball = trimesh.creation.uv_sphere(radius=20, count=[48, 48])
            np.savez_compressed(folder / 'ball.npz', v=np.asarray(ball.vertices, 'f'), f=np.asarray(ball.faces, 'i'))
            smoke = smoke_render(name, [[dict(file=str(folder / 'ball.npz'), tissue='organ', image=str(image))]])
            return 'assets', name, dict(
                kind='texture', label=need.get('label_ko') or hit['title'], tags=sorted({need.get('topic', ''), *words(term)} - {''}), licence=hit['licence'],
                provenance=f'{hit["source"]} asset {hit["id"]} ({hit["title"]}), {hit["page"]}, by {", ".join(hit["authors"])}; fetched {time.strftime("%Y-%m-%d")}. '
                           f'Licence read from {hit["licence_page"]} on the same day. 1k colour map, unchanged.',
                source=dict(name=hit['source'], id=hit['id'], url=hit['url']), objects=[hit['title']],
                files=[dict(path=str(image.relative_to(STORE)), sha256=sha256(image), bytes=image.stat().st_size)], smoke=smoke, status='smoke')
    raise Refused(f"no accepted texture for {need['name']!r}: " + '; '.join(tried))


def acquire_sound(need):
    """Synthesised here from the description (sounds.py). Freesound is skipped: its API needs a token the keychain does not hold."""
    import sounds
    import wave
    made = sounds.make(words(' '.join([need['name'].replace('_', ' ')] + list(need.get('terms') or []))))
    if not made:
        raise Refused(f"sound {need['name']!r}: no recipe in sounds.py matches {need.get('terms')} ({[k for k in sounds.RECIPES.values()]}); Freesound has no token in the keychain. Nothing was fetched.")
    recipe, samples = made
    name = slug(need['name']); folder = STORE / 'assets' / name; folder.mkdir(parents=True, exist_ok=True)
    sound = folder / f'{name}.wav'
    with wave.open(str(sound), 'wb') as out:
        out.setnchannels(1); out.setsampwidth(2); out.setframerate(sounds.RATE); out.writeframes((samples * 32767).astype('<i2').tobytes())
    return 'assets', name, dict(kind='sound', label=need.get('label_ko') or name, tags=sorted({need.get('topic', ''), recipe} - {''}), licence='original',
                                provenance=f'Synthesised in this repository (anat_kit/warehouse/sounds.py, recipe {recipe!r}); no recording was used. A stand-in until a recorded CC0 sound is sourced.',
                                objects=[recipe], seconds=round(len(samples) / sounds.RATE, 2), peak=round(float(np.abs(samples).max()), 3),
                                files=[dict(path=str(sound.relative_to(STORE)), sha256=sha256(sound), bytes=sound.stat().st_size)], status='synthesised')


# ---- smoke render

def view_of(clouds):
    """Bounds and a view direction: along the horizontal axis the set is thinnest in, tilted down a little."""
    lo = np.min([c.min(0) for c in clouds], 0); hi = np.max([c.max(0) for c in clouds], 0)
    size = hi - lo
    return lo.tolist(), hi.tolist(), ([1.0, 0.0, -0.25] if size[0] < size[1] else [0.0, 1.0, -0.25])


def smoke_render(name, frames, spp=16, least=0.03):
    """Render each frame (a list of {file: npz, tissue, image?}) at 270 x 480 and measure the first picture. Returns the manifest's smoke record."""
    out = STORE / 'smoke' / name
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob('*.png'):
        old.unlink()
    lo, hi, view = view_of([np.load(e['file'])['v'] for frame in frames for e in frame])
    job = out / 'job.json'
    job.write_text(json.dumps(dict(out=str(out), res=SMOKE, spp=spp, lo=lo, hi=hi, view=view, frames=frames)))
    sys.path.insert(0, str(HERE.parent)); import proc
    try:
        with proc.render_lock(f'smoke {name}'):
            run = proc.run(['nice', '-n', '10', BLENDER, '-b', '--factory-startup', '-P', str(HERE / 'smoke.py'), '--', str(job)], timeout=proc.TIMEOUT['smoke'], capture=True, text=True, check=False)
    except proc.Timeout:
        raise Refused(f'smoke render of {name} timed out after {proc.TIMEOUT["smoke"]} s')
    pictures = sorted(out.glob('[0-9]*.png'))
    if run.returncode or len(pictures) != len(frames):
        raise Refused(f'smoke render of {name} failed: ' + (run.stderr or run.stdout)[-400:])
    measured = measure(pictures[-1])
    problem = smoke_problem(measured, least)
    if problem:
        raise Refused(f'smoke render of {name}: {problem} ({pictures[-1]})')
    return dict(pictures=[str(p.relative_to(STORE)) for p in pictures], sha256=sha256(pictures[-1]), **measured)


def measure(picture):
    from PIL import Image
    image = np.asarray(Image.open(picture).convert('RGBA'), float)
    seen = image[..., 3] > 25
    edge = np.concatenate([seen[:2].ravel(), seen[-2:].ravel(), seen[:, :2].ravel(), seen[:, -2:].ravel()])
    return dict(size=[image.shape[1], image.shape[0]], coverage=round(float(seen.mean()), 4), edge_pixels=int(edge.sum()),
                contrast=round(float(image[..., :3][seen].std()) if seen.any() else 0.0, 2))


def smoke_problem(measured, least=0.03):
    """Why a smoke picture does not prove the part: wrong size, nothing drawn, cut by the frame (owner, 2026-11-15), or a flat blob."""
    if measured['size'] != list(SMOKE):
        return f"picture is {measured['size']}, not {list(SMOKE)}"
    if not least <= measured['coverage'] <= 0.85:
        return f"the part covers {measured['coverage']:.1%} of the frame ({least:.1%}-85% expected)"
    if measured['edge_pixels']:
        return f"the part is cut by the frame edge ({measured['edge_pixels']} edge pixels)"
    if measured['contrast'] < 4:
        return f"the part is a flat shape (contrast {measured['contrast']})"
    return None


# ---- register

KINDS = dict(subject=acquire_subject, action=acquire_action, instrument=acquire_instrument, texture=acquire_texture, sound=acquire_sound)
BANNED = ('한 사례', '시간 압축', '과정')


def capability():
    """Changes when the warehouse can make something it could not: a refusal recorded under an older value is tried again."""
    import instruments, primitives, sounds
    return hashlib.sha256(json.dumps([sorted(primitives.FAMILIES), sorted(instruments.DIMS), sorted(r.__name__ for r in sounds.RECIPES), TOOTH_CACHE.exists()]).encode()).hexdigest()[:10]


def key_of(need):
    return f"{need.get('kind')}:{slug(need.get('name', ''))}"


def acquire(need, log=print):
    """Fill one need. Returns the manifest record; raises Refused (and records it) when no accepted source can."""
    record = manifest()
    need = dict(need, name=slug(need.get('name', '')))
    try:
        if need.get('kind') not in KINDS or not need['name']:
            raise Refused(f"a need is {{kind: one of {sorted(KINDS)}, name, ...}}; got {need}")
        if any(b in str(need.get('label_ko', '')) + str(need.get('draws', '')) for b in BANNED):
            raise Refused(f"label or description carries a phrase the screen refuses {BANNED}")
        label = need.get('label_ko') or need['name']
        named = {a['label']: i for i, a in {**record['assets'], **record['primitives']}.items() if i != need['name']}
        if label in named:
            raise Refused(f"label {label!r} already names {named[label]!r}; a label appears once (owner, 2026-11-29)")
        section, name, made = KINDS[need['kind']](need)
        problem = licence_problem('original' if made['licence'] == 'original' else made['source']['name'], made['licence'], made.get('credit', ''))
        if problem:
            raise Refused(problem)
        if need['kind'] == 'subject':
            # Admission: a set is registered only if it is the anatomy it was asked for (audit.py). Three sets named for other anatomy held a molar before this stood here.
            import audit
            sys.path.insert(0, str(HERE.parent / 'composer'))
            import parts
            wrong = audit.problems(name, dict(made, need=need), bp3d_index(), parts.bp3d_boxes())
            if wrong:
                raise Refused('the set is not what was asked for: ' + '; '.join(wrong))
    except Refused as refusal:
        record['refused'][key_of(need)] = dict(need=need, reason=str(refusal), date=time.strftime('%Y-%m-%d'), capability=capability())
        save(record)
        raise
    made.update(need=need, acquired=time.strftime('%Y-%m-%d'))
    record[section][name] = made
    for stale in [k for k in record['refused'] if k == key_of(need) or k.startswith(key_of(need) + '/')]:
        del record['refused'][stale]
    for number, reason in enumerate(made.pop('not_found', [])):
        record['refused'][f'{key_of(need)}/{number}'] = dict(need=dict(kind='subject', name=f"{need['name']} part"), reason=reason, date=time.strftime('%Y-%m-%d'))
    save(record)
    log(f"registered {section}/{name}: {made['licence']}, {made['status']}")
    return made


def has(need, record=None):
    record = record or manifest()
    held = record['primitives' if need.get('kind') == 'action' else 'assets'].get(slug(need.get('name', '')))
    if held and held.get('kind') == 'instrument' and not held.get('files') and held.get('catalog_id') in library_instruments(): return False      # a catalogue entry the library can build has no mesh yet: it is not on the shelf until it has been exported
    return held is not None


def offer(vocabulary, record=None):
    """The composer's vocabulary plus the parts on the shelf, in the vocabulary's own shape. What could not be sourced is listed, not hidden."""
    record = record or manifest()
    merged = json.loads(json.dumps(vocabulary))
    merged['_about'] += ' Plus the parts warehouse (anat_kit/warehouse/manifest.json): licensed mesh sets, instruments and action primitives that exist on disk.'
    sets = [(i, a) for i, a in record['assets'].items() if a['kind'] == 'subject' and a.get('status') != 'unverified' and not a.get('superseded_by')]     # a superseded set is not offered for scenes
    if sets:
        entry = merged['subjects'].setdefault('part_set', {
            'needs': {'set': 'one registered set of adjoining meshes, shown whole or cut lengthwise'},
            'landmarks': {'whole': 'the whole set', 'part:NAME': 'the middle of the named part', 'between:A:B': 'the gap or junction between two parts of the set'}})
        entry['supported'] = [{'set': i, 'label': a['label'], 'parts': a['objects']} for i, a in sets]
        for i, a in sets:
            merged['meshes'].update({p['part']: p['file'] for p in a['source']['parts'] if a['source']['name'] == 'bodyparts3d'})
    for kind in ('instrument', 'texture', 'sound'):
        held = {i: a['label'] for i, a in record['assets'].items() if a['kind'] == kind and a['status'] != 'unverified' and (kind != 'instrument' or a.get('files'))}     # an instrument is offered only when its mesh is on disk: the composer draws it
        if held:
            merged[kind + 's'] = held
    for name, primitive in record['primitives'].items():
        merged['actions'][name] = {'for': 'part_set', 'family': primitive.get('family'), 'kinetic': True, 'params': {k: v for k, v in primitive['params'].items()}, 'draws': primitive['draws']}
    merged['could_not_source'] = [f"{r['need'].get('kind')} {r['need'].get('name')}: {r['reason'][:160]}" for r in record['refused'].values()]
    return merged


def composer_vocabulary():
    """The composer's file where it is checked out, else the planner's dated copy."""
    for path in (Path(os.environ.get('ANAT_COMPOSER_VOCABULARY', '')), REPO / 'anat_kit/composer/vocabulary.json', REPO / 'planner/vocabulary.json'):
        if path.is_file():
            return json.loads(path.read_text())
    raise Refused('no composer vocabulary.json found')


def main():
    if len(sys.argv) != 2:
        print(__doc__); sys.exit(1)
    if sys.argv[1] == '--offer':
        print(json.dumps(offer(composer_vocabulary()), ensure_ascii=False, indent=1)); return
    need = json.loads(Path(sys.argv[1]).read_text() if Path(sys.argv[1]).is_file() else sys.argv[1])
    try:
        made = acquire(need)
        print(json.dumps({k: made[k] for k in ('kind', 'label', 'licence', 'status')}, ensure_ascii=False))
    except Refused as refusal:
        print('REFUSED:', refusal); sys.exit(2)


if __name__ == '__main__':
    sys.path.insert(0, str(HERE))
    main()
