"""Run the realism gate on every asset's look-dev crops and record the verdict in catalog.json.

    python certify.py LIBRARY_DIR

An asset becomes `certified` only when gates/realism.py passes; otherwise it stays `candidate`
with the measured numbers and the blocking reasons beside it.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'gates'))
sys.path.insert(0, str(HERE.parent / 'look'))
import realism
from finish import finish_file

CATALOG = HERE / 'catalog.json'


def run(folder):
    catalog = json.loads(CATALOG.read_text())
    build = json.loads((folder / 'build.json').read_text())
    catalog['build'] = dict(blend_sha256=build['_blend_sha256'], diffusion_mm=build['_diffusion_mm'],
                            measured_size_mm={k: v['size_mm'] for k, v in build.items() if not k.startswith('_')})
    for name, asset in catalog['assets'].items():
        crops = sorted((folder / 'lookdev' / name).glob('v*.png'))
        if asset['status'] == 'missing' or not crops:
            continue
        # The camera finish is part of the look every frame gets; each view is its own camera case.
        done = folder / 'lookdev' / name / 'finished'
        done.mkdir(exist_ok=True)
        crops = [finish_file(crop, done / crop.name, seed=i, case=i) for i, crop in enumerate(crops)]
        result = realism.certify(crops, asset['label'])
        asset['realism'] = result
        asset['status'] = 'certified' if result['pass'] else 'candidate'
        print(name, asset['status'], {k: result.get(k) for k in ('accuracy', 'floor', 'control_accuracy', 'delta_e', 'delta_e_limit', 'lpips', 'lpips_limit')})
    CATALOG.write_text(json.dumps(catalog, ensure_ascii=False, indent=1) + '\n')
    return catalog


if __name__ == '__main__':
    run(Path(sys.argv[1]))
