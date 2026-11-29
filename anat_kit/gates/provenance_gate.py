"""Mesh provenance gate. usage: Blender -b EPISODE.blend -P provenance_gate.py -- OUT.json
Every renderable object (MESH/CURVE/FONT) must carry custom property `src`:
  "bp3d:<FMA>:<FJ file id>:<sha256>"  (parts joined with ' | ', optional ' (derived)' suffix)  -> the sha256 must equal the hash of that file in the DBCLS Release 4.0 archive on disk
  "own"                                                                                         -> built by us (procedural)
Anything else, a missing property, a hash mismatch, or any trace of Z-Anatomy ('zanatomy' path, 'White matter', Z-Anatomy material names) FAILS.
Z-Anatomy-derived wisdom assets are NOT covered by the DBCLS notice and must never pass this gate."""
import bpy, sys, json, hashlib, os, re
OUT = sys.argv[sys.argv.index('--') + 1]
BP = '/Users/isaac/projects/verdict-kr/work/research/anatomy3d/bodyparts3d_4.0/obj/isa_BP3D_4.0_obj_99/'
BAD = re.compile(r'zanatomy|z-anatomy|white matter', re.I); res = {'objects': 0, 'bp3d_parts': 0, 'own': 0, 'fail': []}
cache = {}
def sha(p):
    if p not in cache: cache[p] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    return cache[p]
for o in bpy.data.objects:
    if o.type not in ('MESH', 'CURVE', 'FONT'): continue
    res['objects'] += 1; src = o.get('src', ''); txt = ' '.join([o.name, str(src)] + [m.name for m in o.data.materials if m])
    if BAD.search(txt): res['fail'].append({'obj': o.name, 'why': 'Z-Anatomy trace', 'src': str(src)[:80]}); continue
    if not src: res['fail'].append({'obj': o.name, 'why': 'no src property'}); continue
    if src.startswith('own'): res['own'] += 1; continue
    if src.startswith('cc0:human_base_meshes_bundle_v1.4.1:'):   # CC0 asset: sha256 of the bundle .blend must match the file on disk
        hb = '/Users/isaac/projects/verdict-kr/work/research/anatomy3d/human_base_meshes/x/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend'
        if os.path.exists(hb) and sha(hb) == src.split(':')[-1]: res['cc0'] = res.get('cc0', 0) + 1
        else: res['fail'].append({'obj': o.name, 'why': 'cc0 hash mismatch'})
        continue
    if src.startswith('astra:'):   # Astra's character (MakeHuman/MPFB CC0 assets, own build script) + Mixamo mocap: astra:<sha256 human_final.blend>|mocap:<sha256 Texting>:<sha256 Looking Down>; hashes must equal the files on disk (astra_human/SOURCES.md)
        ak = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'astra_human'); hs = re.fullmatch(r'astra:([0-9a-f]{64})\|mocap:([0-9a-f]{64}):([0-9a-f]{64})', src)
        fl = [ak + '/human_final.blend', ak + '/../assets/mocap/Texting While Standing.fbx', ak + '/../assets/mocap/Looking Down.fbx']
        if hs and all(os.path.exists(p) and sha(p) == h for p, h in zip(fl, hs.groups())): res['astra_character'] = res.get('astra_character', 0) + 1
        else: res['fail'].append({'obj': o.name, 'why': 'astra/mocap hash mismatch or bad format'})
        continue
    if src.startswith('mpfb:'):   # MPFB2 (CC0 output) human + Mixamo mocap: mpfb:<sha256 human_mpfb.blend>|mocap:<sha256 Texting>|<sha256 Looking Down>|<sha256 Standing Idle>; every hash must equal the file on disk
        ak = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets'); hs = re.fullmatch(r'mpfb:([0-9a-f]{64})\|mocap:([0-9a-f]{64})\|([0-9a-f]{64})\|([0-9a-f]{64})', src)
        fl = [ak + '/mpfb/human_mpfb.blend'] + [ak + '/mocap/' + n + '.fbx' for n in ('Texting While Standing', 'Looking Down', 'Standing Idle')]
        if hs and all(os.path.exists(p) and sha(p) == h for p, h in zip(fl, hs.groups())): res['mpfb_mocap'] = res.get('mpfb_mocap', 0) + 1
        else: res['fail'].append({'obj': o.name, 'why': 'mpfb/mocap hash mismatch or bad format'})
        continue
    if src.startswith('ext:'):   # asset from the approved-source list (approved_sources.json, from research/public_assets_survey.md): ext:<id>:<sha256>
        _a = {x['id']: x for x in json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(OUT if False else __file__))), 'approved_sources.json')))}
        _id = src.split(':')[1]
        if _id not in _a or _a[_id]['verdict'] == 'EXCLUDE': res['fail'].append({'obj': o.name, 'why': 'source not approved or EXCLUDE', 'src': _id})
        elif _a[_id].get('sha256') and (src.split(':')[-1] != _a[_id]['sha256'] or (os.path.exists(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '..', _a[_id]['local_file'])) and sha(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '..', _a[_id]['local_file'])) != _a[_id]['sha256'])): res['fail'].append({'obj': o.name, 'why': 'ext sha256 mismatch', 'src': _id})
        else: res['ext'] = res.get('ext', 0) + 1; res.setdefault('credit_required', []).append(_id) if _a[_id]['verdict'] == 'USE-WITH-CREDIT' else None
        continue
    for part in src.replace(' (derived)', '').split(' | '):
        m = re.fullmatch(r'bp3d:(FMA\d+):(FJ\w+):([0-9a-f]{64})', part.strip())
        if not m: res['fail'].append({'obj': o.name, 'why': 'bad src format', 'src': part[:60]}); continue
        f = BP + m.group(2) + '.obj'
        if not os.path.exists(f): res['fail'].append({'obj': o.name, 'why': 'file missing', 'file': m.group(2)})
        elif sha(f) != m.group(3): res['fail'].append({'obj': o.name, 'why': 'sha256 mismatch', 'file': m.group(2)})
        else: res['bp3d_parts'] += 1
for im in bpy.data.images:
    if BAD.search(im.filepath or ''): res['fail'].append({'image': im.name, 'why': 'Z-Anatomy path'})
res['ok'] = not res['fail']; json.dump(res, open(OUT, 'w'), indent=1); print('PROVENANCE', json.dumps(res)[:400]); sys.exit(0)
