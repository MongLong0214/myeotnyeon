"""Measure a film on a few sample plates before the full render, and set its tone from the measurement.

    COMPOSER_WORK=DIR COMPOSER_PLAN=PLAN.json python probe.py [--samples 8] [--keep-grade]

Renders SAMPLES triplets (f, f+1, f+15) at the draft preset, composes them with captions exactly as compose.py will,
and reads what the approved bar reads: light, contrast, chroma (CIELAB at 135 x 240), busy (share of the picture that
changes by more than 14 levels between consecutive frames) and motion (mean change over half a second). The tone
(gamma and contrast of compose.grade) is then solved so that light and contrast land in the middle of the bar's
ranges, and written to cache/grade.json. Prints the measurement as JSON; `misses` lists what the full render would
still miss, so a scene that is too still or too flat is known in about a minute instead of after the render.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import proc
import paths

BLENDER = os.environ.get('BLENDER', '/Applications/Blender.app/Contents/MacOS/Blender')
LIMITS = json.loads((HERE.parent / 'gates/approved_bar.json').read_text())['limits']
MARGIN = dict(motion=1.06, busy=1.0)           # no discount: on three drafts the probe's busy was 0.72, 1.08 and 1.20 of the film's (reflux, implant, gout), which is sampling noise, not a bias
REACH = 1.12                                   # the travel loop stops only this far above the floors, so a noisy reading does not stop it early
TRAVEL = (1.0, 1.7, 2.5, 3.3, 4.5, 6.0)                  # camera travel settings tried, in order, until the film moves enough


def sample_frames(state, count):
    """Moments spread over the film, each with its next frame and the frame half a second on, none inside a dissolve."""
    busy = [range(a - 17, b + 2) for a, b in state.dissolves]
    out = []
    for k in range(count):
        f = round(12 + (state.N - 40 - 12) * (k + .5) / count)
        while any(f in r or f + 15 in r for r in busy): f += 3
        if f + 15 < state.N - 20: out.append(f)
    return out


def measure(frames):
    """frames = {f: BGR uint8 picture}; keys come in triplets f, f+1, f+15."""
    starts = sorted(f for f in frames if f + 1 in frames and f + 15 in frames)
    lab = [cv2.cvtColor(cv2.resize(frames[f], (135, 240), interpolation=cv2.INTER_AREA).astype('float32') / 255, cv2.COLOR_BGR2Lab) for f in sorted(frames)]

    def small(f):
        h, w = frames[f].shape[:2]
        return cv2.GaussianBlur(cv2.cvtColor(cv2.resize(frames[f], (270, round(h * 270 / w)), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY), (3, 3), .8).astype('float32')

    def grey(f): return cv2.cvtColor(cv2.resize(frames[f], (270, 480), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype('float32')
    return dict(light=round(float(np.mean([x[..., 0].mean() for x in lab])), 2), contrast=round(float(np.mean([x[..., 0].std() for x in lab])), 2),
                chroma=round(float(np.mean([np.hypot(x[..., 1], x[..., 2]).mean() for x in lab])), 2),
                busy=round(float(np.mean([(np.abs(small(f + 1) - small(f)) > 14).mean() for f in starts])), 4),
                motion=round(float(np.median([np.abs(grey(f + 15) - grey(f)).mean() for f in starts])), 3),
                replaced=round(float(np.mean([(np.abs(small(f + 15) - small(f)) > 14).mean() >= .5 for f in starts])), 3),
                busy_each={f: round(float((np.abs(small(f + 1) - small(f)) > 14).mean()), 4) for f in starts},
                motion_each={f: round(float(np.abs(grey(f + 15) - grey(f)).mean()), 2) for f in starts})


def measure_tone(frames):
    lab = [cv2.cvtColor(cv2.resize(p, (135, 240), interpolation=cv2.INTER_AREA).astype('float32') / 255, cv2.COLOR_BGR2Lab) for p in frames.values()]
    return dict(light=float(np.mean([x[..., 0].mean() for x in lab])), contrast=float(np.mean([x[..., 0].std() for x in lab])))


def misses(m):
    out = []
    for name in ('light', 'contrast', 'chroma'):
        lim = LIMITS[name]
        if not lim['min'] <= m[name] <= lim['max']: out.append(f"{name} {m[name]} outside {lim['min']}-{lim['max']}")
    for name in ('motion', 'busy'):
        need = LIMITS[name]['min'] * MARGIN[name]
        if m[name] < need: out.append(f"{name} {m[name]} under {round(need, 4)} (bar floor {LIMITS[name]['min']} with the probe margin)")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--samples', type=int, default=20); ap.add_argument('--keep-grade', action='store_true'); ap.add_argument('--spp', default='2')
    args = ap.parse_args()
    cache = paths.CACHE; out = cache / 'probe'
    if not args.keep_grade:
        (cache / 'grade.json').unlink(missing_ok=True)
    import compose                                    # after grade.json is cleared: compose reads it at import
    state = compose.ST; program = compose.Program('draft')
    starts = sample_frames(state, args.samples); wanted = sorted({g for f in starts for g in (f, f + 1, f + 15)})

    def pictures(folder, frames):
        lacking = [f for f in frames if not (folder / f'{f:04d}.png').exists()]
        if lacking:
            with (cache / 'probe.log').open('a') as log:
                proc.run([BLENDER, '-b', str(cache / os.environ.get('COMPOSER_SCENE', 'scene.blend')), '-P', str(HERE / 'render.py'), '--', '0', str(state.N), '--res', '270', '--spp', args.spp, '--fast', '--skip',
                          '--out', str(folder), '--only', *map(str, lacking)], timeout=proc.TIMEOUT['render_chunk'], stdout=log, stderr=subprocess.STDOUT)
        program.base = folder
        return {f: cv2.cvtColor(np.asarray(program.frame(f)), cv2.COLOR_RGB2BGR) for f in frames}

    target = dict(light=(LIMITS['light']['min'] + LIMITS['light']['max']) / 2 - 2, contrast=(LIMITS['contrast']['min'] + LIMITS['contrast']['max']) / 2)
    tune = json.loads((cache / 'tune.json').read_text()) if (cache / 'tune.json').exists() else None
    trail = []
    if tune is None:
        # The surroundings set the contrast: darker around a lit subject spreads the picture's lightness. Solve their value on the base frames
        # (contrast falls as they brighten), then leave the remainder to the tone curve.
        def contrast_at(factor):
            (cache / 'tune.json').write_text(json.dumps(dict(backdrop=round(factor, 4))))
            c = measure_tone(pictures(cache / f'probe_b{len(trail)}', starts))['contrast']; trail.append((factor, c)); return c
        c = contrast_at(1.0)
        if abs(c - target['contrast']) > 1.0:
            contrast_at(.3 if c < target['contrast'] else 2.5)
            for _ in range(3):
                (f0, c0), (f1, c1) = trail[-2:]
                if abs(c1 - target['contrast']) <= 1.0 or abs(c1 - c0) < .05: break
                contrast_at(float(np.clip(np.exp(np.log(f1) + (target['contrast'] - c1) * (np.log(f1) - np.log(f0)) / (c1 - c0)), .04, 6.)))
        best = min(trail, key=lambda t: abs(t[1] - target['contrast']))
        tune = dict(backdrop=round(best[0], 4)); (cache / 'tune.json').write_text(json.dumps(tune))
        for d in cache.glob('probe_b*'):
            for q in d.glob('*.png'): q.unlink()
            d.rmdir()
        for q in out.glob('*.png'): q.unlink()        # plates of an earlier setting
    shots = lambda: pictures(out, wanted)
    before = measure(shots())
    if 'travel' not in tune:
        # A film that reads too still gets more camera travel: a wider swing round the subject, a deeper push and a drift across it.
        # The share of the picture that is new after half a second is watched so the move never counts as replacing the picture.
        for travel in TRAVEL:
            tune['travel'] = travel; (cache / 'tune.json').write_text(json.dumps(tune))
            if travel != TRAVEL[0]:
                for q in out.glob('*.png'): q.unlink()
                compose.ST = compose.State(); compose.CUES = compose.ST.cues; compose.DISSOLVES = compose.ST.dissolves      # the state is read again with the new travel
                program = compose.Program('draft')
                before = measure(shots())
            trail.append(('travel', travel, before['motion'], before['busy'], before['replaced']))
            if before['motion'] >= LIMITS['motion']['min'] * MARGIN['motion'] * REACH and before['busy'] >= LIMITS['busy']['min'] * MARGIN['busy'] * REACH: break     # the least travel that is enough: more replaces the picture too often (implant draft, travel 3.3: 48 a minute against 42.5)
            if before['replaced'] > .1: break
    grade = compose.GRADE; m = before
    if not args.keep_grade:
        for _ in range(7):                            # gamma moves light, the S-curve moves contrast; they interact a little, so alternate
            grade['gamma'] = float(np.clip(grade['gamma'] * (m['light'] / target['light']) ** 1.1, .45, 2.4))
            m = measure(shots())
            grade['contrast'] = float(np.clip(grade['contrast'] + .9 * (target['contrast'] / m['contrast'] - 1) * 1.6, -.6, 1.0))
            if m['chroma'] > .9 * LIMITS['chroma']['max']: grade['sat'] = float(np.clip(grade['sat'] * .9 * LIMITS['chroma']['max'] / m['chroma'], .5, 1.2))
            m = measure(shots())
            if abs(m['light'] - target['light']) < 1.2 and abs(m['contrast'] - target['contrast']) < .45: break
        (cache / 'grade.json').write_text(json.dumps({k: round(grade[k], 4) for k in ('gain', 'gamma', 'contrast', 'sat')}))
    result = dict(frames=starts, before={k: before[k] for k in ('light', 'contrast', 'chroma', 'busy', 'motion', 'replaced')}, graded=m, grade={k: round(grade[k], 3) for k in ('gain', 'gamma', 'contrast', 'sat')}, tune=tune, backdrop_trail=trail, misses=misses(m))
    (cache / 'probe.json').write_text(json.dumps(result, indent=1))
    print(json.dumps(result))


if __name__ == '__main__':
    main()
