"""Measured checks on the composited draft frames: pops, frozen stretches, clipping, noise and the loop seam."""
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image
import compose

variant = sys.argv[1] if len(sys.argv) > 1 else 'draft'
P = compose.Program(variant)
CUTS = set()   # draft 3 has no hard cuts: four cross-dissolves and continuous camera moves
small = []; clip_hi = []; clip_lo = []
for f in range(630):
    im = P.frame(f)
    a = np.asarray(im.resize((135, 240), Image.Resampling.BILINEAR), dtype=np.float32)
    small.append(a)
    full = np.asarray(im)
    clip_hi.append(float((full.min(axis=2) >= 252).mean())); clip_lo.append(float((full.max(axis=2) <= 3).mean()))
d = [float(np.abs(small[(f + 1) % 630] - small[f]).mean()) for f in range(630)]   # d[f] = change from f to f+1
in_shot = [d[f] for f in range(629) if (f + 1) not in CUTS]
med = float(np.median(in_shot))
pops = []
for f in range(1, 628):
    if (f + 1) in CUTS or f in CUTS or (f + 2) in CUTS: continue
    # a pop is one frame that differs from both neighbours while the neighbours agree
    skip = float(np.abs(small[f + 2] - small[f]).mean())
    if d[f] > 4 * med + 1.5 and d[f + 1] > 4 * med + 1.5 and skip < .5 * d[f]: pops.append(f + 1)
frozen = []; run = 0
for f in range(629):
    run = run + 1 if d[f] < .04 else 0
    if run == 15: frozen.append(f - 14)
out = dict(median_step=med, max_in_shot_step=float(max(in_shot)), max_in_shot_frame=int(np.argmax([d[f] if (f + 1) not in CUTS else 0 for f in range(629)])) + 1,
           pops=pops, frozen_runs_start=frozen, loop_step_629_to_0=d[629], steps_before_seam=d[624:629], steps_after_seam=d[0:5],
           clipped_white_max=max(clip_hi), clipped_white_frame=int(np.argmax(clip_hi)), clipped_black_max=max(clip_lo), clipped_black_frame=int(np.argmax(clip_lo)),
           cut_steps={c: round(d[c - 1], 2) for c in sorted(CUTS)})
Path(compose.EP / 'production/check_draft4.json').write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
