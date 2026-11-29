"""Identity gate: an off-model pose sheet never ships. Run before split.py; exit code 1 if any sheet fails.

usage: python gate.py <ref> <sheet...>      (names relative to gen/)
checks (dark = mane for the lion, stripes for the tiger; pixels with L < 35 inside the matte):
  dark dE  <= 5      CIELAB mean of the dark pixels vs the reference
  dark %   within +-4 points of the reference share of the silhouette (mane size / stripe density)
  scale    within +-5%: with marks, the sheet is normalised by body length (hip-shoulder = 390 rig units);
           head length in rig units must then match the reference's, i.e. proportions agree after normalising
Sheets without marks are checked on colour only and marked 'unmarked' (they cannot be rigged anyway).
"""
import sys, json, os
import numpy as np
from ident import stats, HERE

def head_units(name):
    p = os.path.join(HERE, 'marks', name + '.json')
    if not os.path.exists(p):
        return None
    m = json.load(open(p))
    d = lambda u, v: float(np.hypot(u[0] - v[0], u[1] - v[1]))
    return 390 * d(m['NB'], m['nose']) / d(m['HP'], m['SH'])

ref = stats(sys.argv[1]); rh = head_units(sys.argv[1]); bad = 0
print(f"{'sheet':34s} {'dark dE':>8s} {'dark %':>7s} {'scale':>7s}  verdict")
for n in sys.argv[2:]:
    s = stats(n)
    de = float(np.linalg.norm(s['mane'] - ref['mane'])) if not np.isnan(s['mane']).any() else 99.
    dr = 100 * (s['dark'] - ref['dark'])
    h = head_units(n); sc = (h / rh - 1) * 100 if h and rh else None
    why = [w for w, f in [('dark dE', de > 5), ('dark %', abs(dr) > 4), ('scale', sc is not None and abs(sc) > 5)] if f]
    ok = not why
    bad += not ok
    print(f"{n:34s} {de:8.1f} {100 * s['dark']:6.1f}% {('%+6.1f%%' % sc) if sc is not None else '      -':>7s}  {'PASS' if ok else 'REJECT: ' + ', '.join(why)}{'' if sc is not None else ' (unmarked)'}")
sys.exit(1 if bad else 0)
