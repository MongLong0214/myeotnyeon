"""Certify the body template's shot types under the current look.

    python certify_shots.py [--seeds 8]

Each shot type is rendered for several cases (patient, room, camera), finished, and judged by
gates/realism.py against the photographs of its class. certification.json records the verdict
together with a digest of the look and scene code; a shot type is certified only while that
digest still matches, so a topic authored later inherits the result or loses it visibly.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[1]
sys.path.insert(0, str(KIT / 'look'))
import experiment

CLASS = {'exterior': 'exterior', 'incision': 'surgery', 'cut': 'surgery', 'contact': 'surgery', 'section': 'section'}
OUT = HERE / 'certification.json'
KEYS = ('accuracy', 'floor', 'control_accuracy', 'delta_e', 'delta_e_limit', 'lpips', 'lpips_limit', 'renders', 'reals', 'errors')


def digest():
    files = [KIT / 'look/recipe.json', KIT / 'look/shading.py', KIT / 'look/finish.py', HERE / 'field.py']
    return hashlib.sha256(b''.join(f.read_bytes() for f in files)).hexdigest()


def certified(shot):
    """True only for a passing verdict measured on the look and scene code now on disk."""
    if not OUT.is_file():
        return False
    record = json.loads(OUT.read_text())
    return record['digest'] == digest() and bool(record['shots'].get(shot, {}).get('pass'))


def run(seeds):
    by_shot = experiment.stills({}, range(seeds))
    shots = {}
    for shot, paths in by_shot.items():
        result = experiment.gate(paths, CLASS[shot])
        shots[shot] = dict({k: result.get(k) for k in KEYS}, label=CLASS[shot], **{'pass': not result['errors']})
    pooled = experiment.gate([p for paths in by_shot.values() for p in paths], 'surgery+exterior+section')
    record = dict(digest=digest(), look=json.loads((KIT / 'look/recipe.json').read_text())['version'], seeds=seeds, shots=shots,
                  pooled=dict({k: pooled.get(k) for k in KEYS}, label='surgery+exterior+section', **{'pass': not pooled['errors']}))
    OUT.write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n')
    return record


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seeds', type=int, default=8)
    record = run(parser.parse_args().seeds)
    for shot, r in {**record['shots'], 'pooled': record['pooled']}.items():
        print(shot, r['label'], 'PASS' if r['pass'] else 'fail', r['accuracy'], 'floor', r['floor'], 'dE', r['delta_e'], '/', r['delta_e_limit'], 'lpips', r['lpips'], '/', r['lpips_limit'])
