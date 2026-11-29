"""Render the four key stills at full quality, apply the camera finish and measure them with the realism gate.
python lookdev.py TAG    (run after build.py; needs trach.blend)"""
import json, subprocess, sys
from pathlib import Path
import cv2
HERE = Path(__file__).resolve().parent; EP = HERE.parent
sys.path.insert(0, str(HERE))
from finish import camera_finish
import realism_trach as RT
STILLS = {'exterior': 30, 'incision': 238, 'window': 504, 'seated': 150}
tag = sys.argv[1]; out = HERE / '.cache' / ('look_' + tag); out.mkdir(parents=True, exist_ok=True)
if '--norender' not in sys.argv:
    subprocess.run(['nice', '-n', '10', '/Applications/Blender.app/Contents/MacOS/Blender', '-b', str(HERE / 'trach.blend'), '-P', str(HERE / 'anim.py'), '--', 'render', '0', '1',
                    '--res', '1080', '--spp', '64', '--dof', '--frames', ','.join(str(f) for f in STILLS.values()), '--out', str(out)], check=True, capture_output=True)
res = {}; tiles = out / 'tiles'; tiles.mkdir(exist_ok=True)
dest = EP / 'lookdev/stills'; dest.mkdir(parents=True, exist_ok=True)
for name, f in STILLS.items():
    im = cv2.imread(str(out / f'{f:04d}.png'))
    fin = cv2.cvtColor(camera_finish(cv2.cvtColor(im, cv2.COLOR_BGR2RGB), seed=f), cv2.COLOR_RGB2BGR)
    p = dest / f'{name}_{tag}.png'; cv2.imwrite(str(p), fin)
    r = RT.realism.measure(RT.tiles(p, name, tiles), RT.REAL, seed=0)
    res[name] = {k: r.get(k) for k in ('accuracy', 'control_accuracy', 'delta_e', 'delta_e_limit', 'lpips', 'lpips_limit', 'held_out_patches')}
    print(name, res[name]['accuracy'], res[name]['delta_e'], res[name]['lpips'], res[name]['held_out_patches'])
(EP / f'lookdev/realism_{tag}.json').write_text(json.dumps(res, indent=1))
