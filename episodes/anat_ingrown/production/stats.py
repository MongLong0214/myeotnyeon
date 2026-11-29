"""Bar-style tone statistics of composited frames: python stats.py DIR [gain gamma contrast sat]"""
import sys
from pathlib import Path
import cv2, numpy as np
import compose
d = Path(sys.argv[1])
if len(sys.argv) > 2: compose.GRADE.update(dict(zip(('gain', 'gamma', 'contrast', 'sat'), map(float, sys.argv[2:]))))
P = compose.Program('draft'); P.base = d; P.anchors = {}
rows = []
for p in sorted(d.glob('[0-9]*.png')):
    f = int(p.stem)
    if any(a <= f < b for a, b in compose.DISSOLVES): continue
    bgr = np.asarray(P.frame(f))[..., ::-1]
    lab = cv2.cvtColor(cv2.resize(bgr, (135, 240), interpolation=cv2.INTER_AREA).astype('float32') / 255, cv2.COLOR_BGR2Lab)
    rows.append((f, lab[..., 0].mean(), lab[..., 0].std(), np.hypot(lab[..., 1], lab[..., 2]).mean()))
r = np.array(rows)
print(compose.GRADE, 'n', len(r), 'light %.2f contrast %.2f chroma %.2f' % tuple(r[:, 1:].mean(0)))
print(' '.join('%d:%.0f/%.1f' % (a, b, c) for a, b, c, _ in rows))
