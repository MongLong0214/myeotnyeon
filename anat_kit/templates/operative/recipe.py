"""Closed episode authoring vocabulary and immutable source assets."""
import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[1]
LIB = json.loads((HERE / 'library.json').read_text())
WORK = Path(os.environ.get('ANAT_SHARED_WORK', '/Users/isaac/projects/verdict-kr/work'))
WISDOM = WORK / 'episodes/anat_wisdom'
DB = WORK / 'research/anatomy3d/bodyparts3d_4.0'
FONTS = WORK / 'branding/_src/public/fonts'
MUSIC = Path(os.environ.get('ANAT_OPERATIVE_MUSIC', WORK / 'assets/anatomy/operative/music.wav'))


def music_path(path=None):
    music = Path(path) if path is not None else MUSIC
    if any(part in ('tmp', 'private/tmp') for part in music.resolve().parts):
        raise ValueError('ANAT_OPERATIVE_MUSIC must name a persistent asset, not /tmp')
    if not music.is_file():
        raise FileNotFoundError(f'Operative music missing: {music}. Restore the licensed asset there or set ANAT_OPERATIVE_MUSIC to a persistent file.')
    return music

SCENE = WISDOM / 'astra_surgery/draft5/surgery_draft5.blend'
RECORDINGS = WISDOM / 'sfx_real/.sfx-work/recordings'
FPS = 30


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text())


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    tmp.replace(path)


def stage_dentin(directory):
    manifest=HERE/'evidence/ahmed_tooth_section.json'
    photo=read(manifest)
    original=WORK/'episodes/anat_rootcanal/lookdev/references/section.jpg'
    if digest(original)!=photo['sha256']:
        raise ValueError('The registered Ahmed dentin photograph has changed')
    directory.mkdir(parents=True,exist_ok=True)
    image=directory/photo['original']
    for src,dst,sha in ((original,image,photo['sha256']),(manifest,image.with_suffix('.json'),digest(manifest))):
        if dst.is_file() and digest(dst)==sha:
            continue
        with tempfile.TemporaryDirectory(dir=directory) as temp:
            copy=Path(temp)/dst.name
            shutil.copyfile(src,copy)
            if digest(copy)!=sha:
                raise ValueError('Dentin input changed during staging')
            copy.replace(dst)
    return photo,image


def options(case):
    rows = []
    for name in LIB['cases'][case]['steps']:
        spec = LIB['steps'][name]
        rows.append([dict(step=name, tool=spec['tool'], target=spec['target'], pmid=spec['pmid'],
                          caption=caption, thumbnail=spec['thumbnail']) for caption in spec['captions']])
    return rows


def resolve(case, authored):
    """Unknown fields and permutations cannot change the immutable source timeline."""
    allowed = options(case)
    default = [row[0] for row in allowed]
    if not isinstance(authored, dict) or set(authored) != {'steps'}:
        return default, ['invalid envelope']
    rows = authored['steps']
    if not isinstance(rows, list) or len(rows) != len(allowed):
        return default, ['invalid step count']
    repairs = []
    for i, (row, choices) in enumerate(zip(rows, allowed, strict=True)):
        if row in choices:
            default[i] = row
        else:
            repairs.append(choices[0]['step'])
    return default, repairs


def timeline(case, rows, retest=False):
    topic = LIB['cases'][case]
    # The uninterrupted 60-frame cold open straddles the playback boundary.
    hook = topic['hook_shot']
    edit=topic['retest_edit'] if retest else {}
    title=edit.get('hook',topic['hook'])
    segments = [(hook, 24, 60, title, None)]
    for i,row in enumerate(rows,1):
        spec = LIB['steps'][row['step']]
        stage=edit.get('first_stage',spec['stage']) if i==1 else spec['stage']
        segments.append((row['step'], 0, spec['frames'], row['caption'], (i,len(rows),stage)))
    segments.append((hook,0,24,title,None))
    return segments


def assets(case,retest=False):
    music_path()
    uses = {str(cue[0]) for name in LIB['cases'][case]['steps'] for cue in LIB['steps'][name]['sfx']}
    expected = {SCENE: LIB['archive'][str(SCENE.relative_to(WISDOM))], MUSIC: LIB['music_sha256']}
    expected.update({WISDOM/name: LIB['archive'][name] for name in ['LICENCE_AUDIT.md','sfx_real/SOURCES_AUDIO.md']})
    expected.update({FONTS/name: sha for name,sha in LIB['fonts'].items()})
    expected.update({DB/'obj/isa_BP3D_4.0_obj_99'/(name+'.obj'): sha for name,sha in LIB['dbcls'].items() if name not in ('FJ3269','FJ3375')})
    if retest and LIB['cases'][case]['retest_defaults'].get('socket_payoff',{}).get('socket_lining'):
        expected[DB/'obj/isa_BP3D_4.0_obj_99/FJ3269.obj']=LIB['dbcls']['FJ3269']
    expected.update({WORK/name: sha for name,sha in LIB['source_files'].items()})
    expected.update({RECORDINGS/(i+'.mp3'): LIB['audio'][i]['sha256'] for i in uses})
    for path, expected_sha in expected.items():
        if digest(path) != expected_sha:
            raise ValueError(f'Asset differs from licence manifest: {path}')
    return {str(p): h for p,h in expected.items()}
