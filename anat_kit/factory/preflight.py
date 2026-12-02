"""Run all factory gates and the full test suite. No render, network call or upload.

    python anat_kit/factory/preflight.py

READY requires valid plans/assets, a current locally produced master-quality
review draft passing the complete movie bar, green tests, and no owner pause.
A missing input/evidence is a NOT READY reason, never a skipped green gate.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
KIT = ROOT / 'anat_kit'
for folder in (KIT, HERE, KIT/'composer', KIT/'gates', ROOT/'planner'):
    sys.path.insert(0, str(folder))


def plan_gates():
    import day
    reasons=[]
    for path in sorted((KIT/'composer/plans').glob('*.json')):
        try:
            result=day.check_plan(path)
            reasons += [f'{path.name}: {m}' for m in result['reasons']]
        except Exception as error:
            reasons.append(f'{path.name}: {type(error).__name__}: {error}')
    return reasons


def asset_gates():
    import paths, make, soundcheck
    from event_cues import plan_cues
    reasons=[]
    for name in ('ffmpeg','ffprobe','claude'):
        if not shutil.which(name): reasons.append(f'executable missing: {name}')
    if not Path(make.BLENDER).is_file(): reasons.append(f'headless Blender missing: {make.BLENDER}')
    required=[paths.SRC/'anat_kit/library/v0.2.0/body_inside_library.blend',
              paths.SRC/'anat_kit/assets/studio_small_09_2k.exr', paths.MESHES/'FJ3182.obj']
    score=paths.SRC/'episodes/anat_rootcanal/production/.cache/score'
    required += [score/(name+'.wav') for name in ('drone','pluck-d','pluck-f','pluck-a','pluck-c')]
    for path in required:
        if not path.is_file(): reasons.append(f'asset missing: {path}')
    libraries=[paths.SRC/'episodes/anat_cavity/sfx_real/recordings',paths.SRC/'episodes/anat_wisdom/sfx_real/.sfx-work/recordings',paths.SRC/'anat_kit/assets/sfx_cc0',KIT/'assets/sfx_cc0']
    cues=set()
    for path in (KIT/'composer/plans').glob('*.json'):
        try: cues.update(c for _,_,c in plan_cues(json.loads(path.read_text())))
        except Exception as error: reasons.append(f'{path.name} sound events: {error}')
    for cue in sorted(cues):
        key=soundcheck.RECORDINGS[cue]
        path=next((lib/(key+'.mp3') for lib in libraries if (lib/(key+'.mp3')).is_file()),None)
        if path is None: reasons.append(f'SFX recording missing: {cue} / {key}'); continue
        page=path.with_suffix('.html')
        if not page.is_file() or 'creativecommons.org/publicdomain/zero/1.0/' not in page.read_text() or 'creativecommons.org/licenses/' in page.read_text():
            reasons.append(f'SFX CC0 evidence missing/invalid: {key}')
    spec=importlib.util.spec_from_file_location('preflight_recipe',KIT/'templates/operative/recipe.py')
    recipe=importlib.util.module_from_spec(spec); spec.loader.exec_module(recipe)
    try:
        music=recipe.music_path()
        if recipe.digest(music)!=recipe.LIB['music_sha256']: reasons.append(f'operative music differs from licensed manifest: {music}')
    except (OSError,ValueError) as error: reasons.append(str(error))
    return reasons


def movie_gates(movie=None):
    import day, approved_bar
    candidates=sorted(day.WORK.glob('*/master.mp4'),key=lambda p:p.stat().st_mtime)
    movie=Path(movie) if movie else candidates[-1] if candidates else None
    if movie is None: return ['rendered gates: no local master-quality review draft; produce one before READY']
    if not movie.is_file(): return [f'rendered gates: movie missing: {movie}']
    try:
        result=approved_bar.judge(movie,draft=False)
        return [f'{movie.name}: {m}' for m in result['misses']]
    except Exception as error: return [f'rendered gates: {type(error).__name__}: {error}']


def run(movie=None):
    reasons=[]
    for name,gate in (('plan / schema / duration / title / sources / captions / sound',plan_gates),('persistent assets / licences',asset_gates),('all rendered movie gates',lambda:movie_gates(movie))):
        try: misses=gate()
        except Exception as error: misses=[f'{type(error).__name__}: {error}']
        print(('FAIL ' if misses else 'PASS ')+name,flush=True)
        reasons += misses
    # Always run the suite, even when an earlier gate is red.
    from improve import run_job
    try:
        tests=run_job([sys.executable,str(KIT/'run_tests.py')],timeout=3600)
        print(tests.stdout, end='',flush=True)
        print('PASS full test suite',flush=True)
    except subprocess.CalledProcessError as error:
        print(error.stdout or '',end='',flush=True)
        print(error.stderr or '',end='',flush=True)
        reasons.append(f'full test suite failed (exit {error.returncode})')
    except (subprocess.TimeoutExpired,OSError) as error:
        reasons.append(f'full test suite failed: {type(error).__name__}')
    pause=HERE/'DAY_RUN_PAUSED.txt'
    if pause.is_file(): reasons.append('owner pause remains: '+pause.read_text().strip())
    print('NOT READY' if reasons else 'READY',flush=True)
    for reason in reasons: print('- '+reason,flush=True)
    return reasons


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--movie',type=Path,help='current local master-quality review draft to judge')
    args=parser.parse_args()
    sys.exit(2 if run(args.movie) else 0)
