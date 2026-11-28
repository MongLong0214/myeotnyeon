"""One Sonnet-solo run of the restorative case (occlusal cavity, composite filling), judged against the approved bar.

    python trial.py --work DIR --edition NAME [--draft]

Sonnet chooses one caption per step from restorative_case.json and nothing else. The template then makes
the meshes, the scene, the plates and the sound (each only if DIR/cache does not have it), composites the
edition and gates/approved_bar.py judges the movie file. A draft (270 x 480 plates) cannot pass the bar.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[1]
PY = sys.executable
BLENDER = os.environ.get('BLENDER', '/Applications/Blender.app/Contents/MacOS/Blender')
CASE = json.loads((HERE / 'restorative_case.json').read_text())
DISSOLVE_FRAMES = 82


def author(folder):
    """Sonnet's caption index per step; anything outside the closed choices falls back to the first and is counted."""
    sys.path.insert(0, str(HERE.parent / 'operative'))
    from review import sonnet_recipe
    path = folder / 'author.json'
    if path.exists():
        return json.loads(path.read_text())
    rows = [dict(step=s['step'], choices=[c[0] for c in s['captions']]) for s in CASE['steps']]
    schema = {'type': 'object', 'additionalProperties': False, 'required': ['steps'], 'properties': {'steps': {
        'type': 'array', 'minItems': len(rows), 'maxItems': len(rows), 'items': {'type': 'object', 'additionalProperties': False,
        'required': ['step', 'caption'], 'properties': {'step': {'type': 'string'}, 'caption': {'type': 'string'}}}}}}
    prompt = ('You alone author this Korean silent dental short. Select one caption per ordered step. '
              'Select the caption that makes the visible change clearest on a phone. Use only supplied choices. '
              + json.dumps([CASE['title'], rows], ensure_ascii=False))
    start = time.time()
    episode, models, cost = sonnet_recipe(prompt, schema, folder)
    chosen, fallback = {s['step']: 0 for s in CASE['steps']}, []
    given = episode.get('steps', []) if isinstance(episode, dict) else []
    if [r.get('step') for r in given] != [s['step'] for s in CASE['steps']]:
        fallback = ['invalid step order']
    else:
        for row, step in zip(given, CASE['steps']):
            texts = [c[0] for c in step['captions']]
            if row['caption'] in texts: chosen[step['step']] = texts.index(row['caption'])
            else: fallback.append(step['step'])
    result = dict(captions=chosen, submitted=episode, fallback=fallback, models=models, cost_usd=cost, seconds=round(time.time() - start, 2))
    path.write_text(json.dumps(result, ensure_ascii=False, indent=1))
    return result


def run(cmd, env, log):
    with log.open('a') as out:
        subprocess.run(cmd, env=env, stdout=out, stderr=subprocess.STDOUT, check=True)


def plates(cache, env, log, draft):
    """Meshes, scene and plates; every stage is skipped when its output is already in the cache."""
    if not (cache / 'HERO_DONE').exists(): run([PY, str(HERE / 'geometry.py'), 'hero'], env, log)
    if not (cache / 'SURROUND_DONE').exists(): run([PY, str(HERE / 'geometry.py'), 'surroundings'], env, log)
    if not (cache / 'cavity.blend').exists(): run([BLENDER, '-b', '--factory-startup', '-P', str(HERE / 'build.py')], env, log)
    name, res, spp = ('draft', '270', '4') if draft else ('final', '1080', '24')
    for alt in (False, True):
        out = cache / (name + ('_alt' if alt else ''))
        if len(list(out.glob('[0-9]*.png'))) >= (DISSOLVE_FRAMES if alt else 900): continue
        run(['nice', '-n', '10', BLENDER, '-b', str(cache / 'cavity.blend'), '-P', str(HERE / 'render.py'), '--', '0', '900', '--res', res, '--spp', spp, '--skip', '--out', str(out)] + (['--alt'] if alt else []), env, log)
    if not (cache / 'cavity-audio.m4a').exists(): run([PY, str(HERE / 'audio.py')], env, log)


def trial(root, edition, draft=False):
    started = time.time()
    folder = root / edition; folder.mkdir(parents=True, exist_ok=True)
    authored = author(folder)
    env = dict(os.environ, RESTORATIVE_WORK=str(root), RESTORATIVE_EDITION=str(folder), RESTORATIVE_CAPTIONS=json.dumps(authored['captions']),
               RESTORATIVE_PLATES='draft' if draft else 'final')
    out = dict(edition=edition, author={k: authored[k] for k in ('captions', 'fallback', 'models', 'seconds')},
               changed_captions=sum(1 for v in authored['captions'].values() if v))
    try:
        plates(root / 'cache', env, folder / 'build.log', draft)
        run([PY, str(HERE / 'compose.py'), 'draft' if draft else 'final'], env, folder / 'build.log')
        sys.path.insert(0, str(KIT / 'gates'))
        import approved_bar
        verdict = approved_bar.judge(folder / ('restorative_draft.mp4' if draft else 'restorative.mp4'))
        out.update(bar=verdict['row'], misses=verdict['misses'] + (['fallback: ' + ', '.join(authored['fallback'])] if authored['fallback'] else []))
    except subprocess.CalledProcessError as failed:
        out.update(misses=['blocked in the template: ' + ' '.join(map(str, failed.cmd))[-300:] + ' (see build.log)'])
    out.update(seconds=round(time.time() - started), **{'pass': not out['misses']})
    (folder / 'bar.json').write_text(json.dumps(out, ensure_ascii=False, indent=1))
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--edition', required=True)
    parser.add_argument('--draft', action='store_true', help='270 x 480 plates; it cannot pass the bar')
    args = parser.parse_args()
    result = trial(args.work.resolve(), args.edition, args.draft)
    print(json.dumps({k: result.get(k) for k in ('edition', 'pass', 'misses', 'changed_captions', 'seconds')}, ensure_ascii=False))
    sys.exit(0 if result['pass'] else 1)
