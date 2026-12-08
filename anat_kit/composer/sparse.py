"""Before the full draft: render only the frames around what can go wrong and run the bar's discontinuity checks on them.

    COMPOSER_WORK=DIR COMPOSER_PLAN=PLAN python sparse.py      # writes cache/sparse.json {findings: [...], frames: n}

Windows: the first frames, the loop seam, every dissolve with three frames either side, every shot start, and eight frames every 75 (a motion keyed to the film's own clock, a heartbeat,
shows within a few frames anywhere). The plates go into the same cache folders the full render fills (--skip), so none of this is spent twice. The pictures are composed with captions and
labels as the film will be, then judged by the bar's own step check (gates/continuity.py) with the declarations compose.py would write, and the incoming plates of each dissolve by the
GPU-fault check make.py uses. A film whose seam or boundaries show an appearing, vanishing or black surface is found in minutes, not after the render.
"""
import json
import sys

import cv2
import numpy as np
from PIL import Image

import compose
import make
import paths
import proc

sys.path.insert(0, str(make.HERE.parent / 'gates'))
import continuity

ST, N, CACHE = compose.ST, compose.N, paths.CACHE


def render(frames, alt):
    folder = CACHE / ('draft_alt' if alt else 'draft')
    lacking = [f for f in frames if not (folder / f'{f:04d}.png').exists()]
    for k in range(0, len(lacking), 150):
        with (CACHE / 'sparse.log').open('a') as log:
            proc.run([make.BLENDER, '-b', '--factory-startup', CACHE / 'scene.blend', '--python-exit-code', '1', '-P', make.HERE / 'render.py', '--', 0, N, '--res', 270, '--spp', 2, '--skip',
                      '--out', folder, '--fast', '--only', *lacking[k:k + 150]] + (['--alt'] if alt else []), timeout=proc.TIMEOUT['render_chunk'], stdout=log, stderr=make.subprocess.STDOUT)


def grey(path): return np.asarray(Image.open(path).convert('L').resize((54, 96)), float)


def main():
    spans = make.sparse_windows(ST.starts, ST.dissolves, N)
    frames = sorted({f for a, b in spans for f in range(a, b)})
    alt = [f for f in frames if any(a <= f < b for a, b in ST.dissolves)]
    render(frames, False); render(alt, True)
    program = compose.Program('draft')
    pictures = {f: cv2.cvtColor(np.asarray(program.frame(f).convert('RGB')), cv2.COLOR_RGB2BGR) for f in frames}
    caption_edges = sorted({f for span in getattr(ST, 'caption_spans', []) for f in span if 0 < f < N}) or [c[0] for c in compose.CUES[1:]]
    changes = [dict(frame=f, boxes=compose.CAPTION_BOXES.get(f - 1, []) + compose.CAPTION_BOXES.get(f, [])) for f in caption_edges]
    declared = sorted({f for a, b in getattr(ST, 'wipes', []) for f in range(a, b)})
    findings = []
    for a, b in spans:
        if b - a < 4: continue
        measured = continuity.measure_pictures([pictures[f] for f in range(a, b)], changes, 1080, first=a)
        for f in continuity.judge_window(measured, declared, continuity.DRAFT_SLACK):
            findings.append(f'f{f}: something appears, vanishes or changes surface inside a shot (undeclared one-frame change), seen in the window f{a}-f{b - 1}')
    base = CACHE / 'draft'; incoming = CACHE / 'draft_alt'
    for a, b in ST.dissolves:
        samples = np.array([grey(incoming / f'{f:04d}.png') for f in range(a, b)]); after = grey(base / f'{b:04d}.png')
        bad = [a + i for i in make.transition_glitches(samples, after)]
        if bad: findings.append(f'f{bad[0]}-f{bad[-1]}: the incoming plate of the dissolve {a}-{b} has a surface the GPU rendered black ({len(bad)} frames)')
    (CACHE / 'sparse.json').write_text(json.dumps(dict(findings=findings, frames=len(frames), alt=len(alt), spans=spans), ensure_ascii=False))
    print(json.dumps(dict(findings=findings, frames=len(frames)), ensure_ascii=False))


if __name__ == '__main__':
    main()
