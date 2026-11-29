"""Run the factory realism gate (anat_kit/gates/realism.py, branch anat-kit-pipeline) on look-dev stills.
Each 1080x1920 still is cut into six tiles so that the gate's whole-image hold-out has enough images.
python realism_trach.py NAME=path.png [NAME=path.png ...]"""
import json
import sys
from pathlib import Path
import cv2
sys.path.insert(0, '/Users/isaac/worktrees/verdict-kr/anat-kit-pipeline/anat_kit/gates')
import realism

EP = Path(__file__).resolve().parent.parent
man = json.loads((EP / 'lookdev/corpus/manifest.json').read_text())
REAL = sorted(EP / 'lookdev/corpus' / v['file'] for v in man.values() if v['use_in_gate'])

def tiles(path, name, out):
    im = cv2.imread(str(path)); h, w = im.shape[:2]; paths = []
    for r in range(3):
        for c in range(2):
            p = out / f'{name}_{r}{c}.png'
            cv2.imwrite(str(p), im[r * h // 3:(r + 1) * h // 3, c * w // 2:(c + 1) * w // 2]); paths.append(p)
    return paths

if __name__ == '__main__':
    out = EP / 'production/.cache/realism_tiles'; out.mkdir(parents=True, exist_ok=True)
    res = {}
    for arg in sys.argv[1:]:
        name, path = arg.split('=')
        r = realism.measure(tiles(path, name, out), REAL, seed=0)
        res[name] = {k: r.get(k) for k in ('accuracy', 'control_accuracy', 'delta_e', 'delta_e_limit', 'lpips', 'lpips_limit', 'held_out_patches', 'error')}
        print(name, json.dumps(res[name]))
    print(json.dumps(res))
