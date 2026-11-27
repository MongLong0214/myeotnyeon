"""Which patch statistics give a render set away: per-feature gap to the photographs.

    python diagnose.py LABEL STILL [STILL ...]

Prints, for each of the gate's 29 statistics, the render mean in units of the photographs'
standard deviation and the balanced accuracy that statistic reaches alone. It explains a
gate score; it is not a gate.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'gates'))
import realism

NAMES = ['L', 'a', 'b', 'sdL', 'sda', 'sdb', 'grad_mean', 'grad_sd', 'grad_kurt', 'lap_mean', 'lap_sd', 'lap_kurt',
         'band1', 'band2', 'band4', 'band8', 'band16', 'slope1', 'slope2', 'slope4', 'slope8', 'noise_b', 'noise_g', 'noise_r',
         'noise_corr', 'noise_kurt', 'highlight', 'shadow', 'chroma']


def gaps(render_paths, real_paths):
    real = realism.reference(real_paths, use_lpips=False)['rows'][0]
    fake = realism.table([realism.load(p) for p in render_paths])[0]
    rows = []
    for i, name in enumerate(NAMES):
        a, b = real[:, i], fake[:, i]
        cut = np.quantile(np.concatenate([a, b]), np.linspace(.02, .98, 97))
        alone = max(max(((a < c).mean() + (b >= c).mean()) / 2, ((a >= c).mean() + (b < c).mean()) / 2) for c in cut)
        rows.append((name, (b.mean() - a.mean()) / (a.std() + 1e-9), b.std() / (a.std() + 1e-9), alone))
    return sorted(rows, key=lambda r: -r[3])


if __name__ == '__main__':
    for name, shift, spread, alone in gaps(sys.argv[2:], realism.corpus(sys.argv[1])):
        print(f'{name:10} shift {shift:+.2f} sd   spread x{spread:.2f}   alone {alone:.3f}')
