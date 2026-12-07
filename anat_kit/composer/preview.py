"""One still, or a few, of a plan at given frames in about a minute: the meshes of just those frames, a small scene, a render.

    COMPOSER_PLAN=PLAN.json python anat_kit/composer/preview.py WORKDIR FRAME [FRAME ...] [--res 540] [--spp 10] [--out DIR]

WORKDIR is a composer work directory: the one a day.py run made (.astra-work/factory/DATE_HASH, with its plan.json and cache/ whose `parts.py static` has run) or any directory whose
cache/ holds STATIC_DONE. Each frame's action meshes are made if missing (parts.dynamic on that one frame; frame 0 also makes every action's end state), scene_preview.blend is built with
COMPOSER_ONLY (a few hundred objects: seconds, not the full scene's ten minutes) and rendered with the draft preset (--fast). Writes OUT/NNNN.png (default WORKDIR/preview). The full
film is unaffected: it uses scene.blend, never scene_preview.blend.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BLENDER = os.environ.get('BLENDER', '/Applications/Blender.app/Contents/MacOS/Blender')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0]); ap.add_argument('work', type=Path); ap.add_argument('frames', type=int, nargs='+')
    ap.add_argument('--res', type=int, default=540); ap.add_argument('--spp', type=int, default=10); ap.add_argument('--out', type=Path)
    args = ap.parse_args(); work = args.work.resolve(); out = (args.out or work / 'preview').resolve()
    plan = work / 'plan.json'
    env = dict(os.environ, COMPOSER_WORK=str(work), COMPOSER_PLAN=str(plan), COMPOSER_PLATES='draft')
    if not (work / 'cache/STATIC_DONE').exists(): sys.exit(f'{work}/cache has no STATIC_DONE: run `python anat_kit/composer/parts.py static` with COMPOSER_WORK and COMPOSER_PLAN set first')
    frames = sorted(set([0] + args.frames))      # frame 0 makes the end state of every action, which the scene needs
    code = 'import json, parts, paths\nplan = json.load(open(paths.PLAN))\nfor f in %r: parts.dynamic(plan, f, f + 1)\n' % frames
    subprocess.run([sys.executable, '-c', code], cwd=HERE, env=env, check=True)
    subprocess.run(['nice', '-n', '10', BLENDER, '-b', '--factory-startup', '--python-exit-code', '1', '-P', str(HERE / 'build_parts.py')], cwd=HERE, env=dict(env, COMPOSER_ONLY=','.join(map(str, frames))), check=True, stdout=subprocess.DEVNULL)
    subprocess.run(['nice', '-n', '10', BLENDER, '-b', '--factory-startup', str(work / 'cache/scene_preview.blend'), '--python-exit-code', '1', '-P', str(HERE / 'render.py'), '--', '0', '1',
                    '--res', str(args.res), '--spp', str(args.spp), '--fast', '--out', str(out), '--only', *map(str, args.frames)], cwd=HERE, env=env, check=True, stdout=subprocess.DEVNULL)
    print('\n'.join(str(out / f'{f:04d}.png') for f in args.frames))


if __name__ == '__main__':
    main()
