"""One-variable look experiments on template stills, logged to experiments.jsonl.

    python experiment.py NAME [--set group.name=value ...] [--seeds 0,1] [--shots exterior,cut] [--label surgery+exterior]

Render-side values (recipe groups rig, camera, render, surface, blood, wet, optics_mm) re-render
the stills; finish.* values only re-run the camera finish. Each row records the pooled gate
numbers for the whole set and the classifier score per shot type when it has enough stills.
"""
import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
sys.path.insert(0, str(KIT / 'gates'))
sys.path.insert(0, str(KIT / 'library'))
import load
import realism
from finish import finish_file

SHOTS = ('exterior', 'incision', 'cut', 'contact', 'section')
CACHE = load.WORK / 'anat_kit/look/stills'
LOG = HERE / 'experiments.jsonl'
FIELD = KIT / 'templates/body/field.py'


def digest(*parts):
    return hashlib.sha256(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()[:16]


def stills(change, seeds, shots=SHOTS, size=(540, 960)):
    """Finished stills for a recipe change; raw renders are cached by scene code, look and seed."""
    render = {k: v for k, v in change.items() if not k.startswith('finish.')}
    post = {k.split('.')[1]: v for k, v in change.items() if k.startswith('finish.')}
    code = digest(*[(HERE / n).read_text() for n in ('shading.py',)], FIELD.read_text(),
                  {k: v for k, v in json.loads((HERE / 'recipe.json').read_text()).items() if k != 'finish'})
    raw = CACHE / digest(code, render, size)
    raw.mkdir(parents=True, exist_ok=True)
    jobs = [dict(shot=shot, seed=seed, out=str(raw / f'{shot}_{seed}.png'), size=size, look=render) for seed in seeds for shot in shots]
    if not all(Path(j['out']).is_file() for j in jobs):
        (raw / 'jobs.json').write_text(json.dumps(jobs))
        with (raw / 'render.log').open('a') as log:
            subprocess.run([KIT / 'blender/launch.py', '-b', '--factory-startup', '-t', '4', '--python-exit-code', '1', '-P', FIELD,
                            '--', raw / 'jobs.json'], stdout=log, stderr=subprocess.STDOUT, check=True)
    done = raw / ('finish_' + digest(post, (HERE / 'finish.py').read_text(), json.loads((HERE / 'recipe.json').read_text())['finish']))
    done.mkdir(exist_ok=True)
    out = {}
    for job in jobs:
        target = done / Path(job['out']).name
        if not target.is_file():
            finish_file(job['out'], target, seed=job['seed'] * 7 + SHOTS.index(job['shot']), case=job['seed'], size=size, **post)
        out.setdefault(job['shot'], []).append(target)
    return out


def gate(paths, label, use_lpips=True):
    result = realism.measure(paths, realism.corpus(label), use_lpips=use_lpips)
    return dict(result, errors=realism.judge(result))


def run(name, change, seeds, shots=SHOTS, label='surgery+exterior', note=''):
    started = time.time()
    by_shot = stills(change, seeds, shots)
    pooled = gate([p for group in by_shot.values() for p in group], label)
    row = dict(name=name, change=change, seeds=list(seeds), label=label, note=note,
               pooled={k: pooled.get(k) for k in ('accuracy', 'floor', 'control_accuracy', 'delta_e', 'delta_e_limit', 'lpips', 'lpips_limit', 'renders', 'reals')},
               per_shot={shot: gate(group, label, False).get('accuracy') for shot, group in by_shot.items() if len(group) >= realism.RULE['min_images']},
               seconds=round(time.time() - started))
    with LOG.open('a') as log:
        log.write(json.dumps(row) + '\n')
    return row


def value(text):
    try:
        return json.loads(text)
    except ValueError:
        return text


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name')
    parser.add_argument('--set', action='append', default=[])
    parser.add_argument('--seeds', default='0,1')
    parser.add_argument('--shots', default=','.join(SHOTS))
    parser.add_argument('--label', default='surgery+exterior')
    parser.add_argument('--note', default='')
    args = parser.parse_args()
    row = run(args.name, {k: value(v) for k, v in (s.split('=', 1) for s in args.set)}, [int(s) for s in args.seeds.split(',')],
              args.shots.split(','), args.label, args.note)
    print(json.dumps({k: row[k] for k in ('name', 'pooled', 'per_shot', 'seconds')}))
