"""Stage 2, the storyboard: keyframe stills (one per beat, with captions, as compose.py makes them) and an animatic of the camera, then the cheap checks.

    COMPOSER_WORK=DIR COMPOSER_PLAN=PLAN.json python boards.py frames      # prints {"keyframes": [...], "animatic": [...]} for make.py to render
    COMPOSER_WORK=DIR COMPOSER_PLAN=PLAN.json python boards.py check       # after the plates: WORK/storyboard_sheet.png, WORK/animatic.mp4, WORK/storyboard_checks.json

make.py renders the plates (keyframes 270 px at 2 samples, animatic 136 px at 1 sample, both the draft preset) from the film's own scene.blend.
Checks: sheet_defects (recognisable opening, enclosed black voids, floating instruments), the subject inside the Shorts safe zone, and the
camera as it plays against the approved Neuralink master (speed and shake). Framing, voids, floating parts and camera chaos show here in minutes.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent / 'gates'))
import storyboard as sbk

ANIMATIC_STEP = 30 // sbk.ANIMATIC_FPS
# The approved Neuralink master (draft_send.mp4 of 2026-12-14_04a56c) measured with storyboard.camera_motion at 6 fps, 135 x 240:
# speed p50/p90 0.079/0.166, drift sign changes 0 per shot at eps 0.008, subject (camera undone) p10/p50 29.5/43.7. The rejected tracheostomy v3 (owner, 9 Dec:
# "카메라무빙 왜케 정신없어") reverses 0.10 times a second (3 in its 30 s run) at a lower p90 (0.12): the shake, not the speed, separates them.
CAMERA_SPEED_P90 = 0.17      # frame widths (or log-zoom) per second
CAMERA_REVERSALS = 1         # sign changes of the drift per shot (REVERSAL_EPS); the master has 0
REVERSAL_EPS = .008
SUBJECT_FLOOR = 15.          # half the master's p10: inside every 2 s of a shot the subject itself must move at least this much (a still subject under a moving camera fails)
SAFE_BOX = (.06, .28, .88, .80)      # x0, y0, x1, y1 shares: below the caption band, clear of the Shorts buttons (right) and title bar (bottom)
SAFE_SHARE = .6                      # at least this share of the subject's pixels inside the box on every keyframe


def plan_frames(sb, n, dissolves):
    """Keyframe per beat (its middle, moved out of a dissolve) and the animatic frames (every ANIMATIC_STEP)."""
    busy = [range(a - 1, b + 1) for a, b in dissolves]
    keys = []
    for b in sb['beats']:
        f = min(n - 1, round((b['t0'] + b['t1']) / 2 * sbk.FPS))
        while any(f in r for r in busy) and f < n - 1: f += 1
        keys.append(f)
    return keys, list(range(0, n, ANIMATIC_STEP))


def shots_of(sb, n):
    """Frame ranges of the storyboard's shots (runs of beats with one view)."""
    out = []
    for b in sb['beats']:
        a, z = round(b['t0'] * sbk.FPS), min(n, round(b['t1'] * sbk.FPS))
        if out and out[-1][2] == sbk._view(b): out[-1][1] = z
        else: out.append([a, z, sbk._view(b)])
    return out


def safe_share(rgb):
    from sheet_defects import _body
    m, _ = _body(rgb); h, w = m.shape
    x0, y0, x1, y1 = SAFE_BOX
    total = m[int(h * .28):].sum()
    return 1.0 if not total else float(m[int(h * y0):int(h * y1), int(w * x0):int(w * x1)].sum() / total)


def motion_check(cache, anim, sb, n):
    """The animatic as it plays, shot by shot: the camera (speed, shake) and the subject (camera undone) judged apart. Runs before any keyframe so a chaotic camera stops the stage early."""
    import cv2
    grey = {f: cv2.cvtColor(cv2.resize(cv2.imread(str(cache / 'animatic' / f'{f:04d}.png')), (135, 240), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY) for f in anim if (cache / 'animatic' / f'{f:04d}.png').exists()}
    misses, shots = [], []
    for a, z, view in shots_of(sb, n):
        fs = [f for f in anim if a <= f < z and f in grey]
        moves = sbk.camera_motion([grey[f] for f in fs])
        speed = float(np.percentile([m['speed'] for m in moves], 90)) if moves else 0.
        flips = sbk.reversals(moves, REVERSAL_EPS)
        subj = [m['subject'] for m in moves]; win = 2 * sbk.ANIMATIC_FPS
        still = [k for k in range(0, max(1, len(subj) - win + 1), win) if subj and max(subj[k:k + win]) < SUBJECT_FLOOR]
        shots.append(dict(shot=view, f0=a, f1=z, speed_p90=round(speed, 4), reversals=flips, subject_p50=round(float(np.median(subj)), 1) if subj else None))
        misses += [f'subject: shot {view} at {(fs[k] if k < len(fs) else a) / 30:.1f} s: the subject does not move for 2 s once the camera is undone (peak {max(subj[k:k + win]):.1f}, at least {SUBJECT_FLOOR})' for k in still]
        if CAMERA_SPEED_P90 and speed > CAMERA_SPEED_P90: misses.append(f'camera: shot {view} at {a / 30:.1f} s moves {speed:.3f} widths/s (p90), the Neuralink master at most {CAMERA_SPEED_P90}')
        if CAMERA_REVERSALS is not None and flips > CAMERA_REVERSALS: misses.append(f'camera: shot {view} at {a / 30:.1f} s changes direction {flips} times (the Neuralink master {CAMERA_REVERSALS}); one direction per shot')
    return dict(misses=misses, camera=shots)


def previews(work, cache, anim, sb, n):
    """WORK/preview/shotNN.mp4: each shot's animatic frames with the film's own mix under them (cache/audio.m4a), so a cue is heard on the picture it belongs to."""
    out = work / 'preview'; out.mkdir(exist_ok=True)
    audio = cache / 'audio.m4a'
    for i, (a, z, view) in enumerate(shots_of(sb, n)):
        fs = [f for f in anim if a <= f < z and (cache / 'animatic' / f'{f:04d}.png').exists()]
        if not fs: continue
        listing = cache / f'preview{i:02d}.txt'
        listing.write_text(''.join(f"file '{cache / 'animatic' / f'{f:04d}.png'}'\nduration {1 / sbk.ANIMATIC_FPS:.4f}\n" for f in fs))
        cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(listing)]
        if audio.exists(): cmd += ['-ss', f'{a / sbk.FPS:.3f}', '-t', f'{(z - a) / sbk.FPS:.3f}', '-i', str(audio), '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-shortest']
        subprocess.run(cmd + ['-vf', 'scale=136:-2', '-pix_fmt', 'yuv420p', str(out / f'shot{i:02d}.mp4')], check=True)


def check(work, cache, keys, anim, sb, n, frame_of):
    """Every miss of the keyframes and the animatic, with what was measured."""
    import cv2
    import sheet_defects as sd
    lim = sd.limits(); misses = []
    stills = [cv2.resize(frame_of(f), (sd.W, sd.H), interpolation=cv2.INTER_AREA) for f in keys]
    opening = [s for s, b in zip(stills, sb['beats']) if b['t0'] < 3] or stills[:1]
    row = dict(recognisable=sd.recognisable(opening * sd.FPS * 3), void=sd.void(stills), blood=None)
    try: row['floating_mm'] = sd.floating(cache)
    except (OSError, KeyError, ValueError, AttributeError) as ex: row['floating_mm'] = None; row['floating_error'] = str(ex)[:200]
    misses += ['storyboard keyframes: ' + m for m in sd.misses(row, lim)]
    if row['recognisable'] < lim['recognisable']: misses.append(f"landmarks: {', '.join(sb.get('landmarks', []))} not readable in the establishing keyframe (outline share {row['recognisable']:.3f})")
    row['safe'] = [round(safe_share(s), 3) for s in stills]
    misses += [f"safe zone: keyframe {k} (beat {i}) has {v:.2f} of the subject inside the Shorts safe box (at least {SAFE_SHARE})" for i, (k, v) in enumerate(zip(keys, row['safe'])) if v < SAFE_SHARE]
    motion = motion_check(cache, anim, sb, n); row['camera'] = motion['camera']; misses += motion['misses']
    return dict(misses=misses, measured=row, keyframes=keys)


def main():
    import paths
    work = paths.CACHE.parent; cache = paths.CACHE
    sb = json.loads((work / 'storyboard.json').read_text())
    import compose
    st = compose.ST; n = st.N
    keys, anim = plan_frames(sb, n, st.dissolves)
    if sys.argv[1] == 'frames':
        print(json.dumps(dict(keyframes=sorted(set(keys)), animatic=anim))); return
    if sys.argv[1] == 'motion':      # stage 2's first look: per-shot preview clips with their sound, and the motion checks; the keyframes are rendered only when this passes
        result = motion_check(cache, anim, sb, n); previews(work, cache, anim, sb, n)
        (work / 'storyboard_motion.json').write_text(json.dumps(result, ensure_ascii=False, indent=1)); print(json.dumps(dict(misses=result['misses']))); return
    program = compose.Program('draft'); program.base = cache / 'keyframes'
    from PIL import Image
    pics = {f: program.frame(f) for f in sorted(set(keys))}
    (work / 'keyframes').mkdir(exist_ok=True)
    for i, f in enumerate(keys): pics[f].save(work / 'keyframes' / f'beat{i:02d}_f{f:04d}.png')
    w, h = pics[keys[0]].size; cols = min(6, len(keys)); rows = -(-len(keys) // cols)
    sheet = Image.new('RGB', (cols * w, rows * h))
    for i, f in enumerate(keys): sheet.paste(pics[f].convert('RGB'), ((i % cols) * w, (i // cols) * h))
    sheet.save(work / sbk.SHEET)
    listing = cache / 'animatic.txt'
    listing.write_text(''.join(f"file '{cache / 'animatic' / f'{f:04d}.png'}'\nduration {1 / sbk.ANIMATIC_FPS:.4f}\n" for f in anim if (cache / 'animatic' / f'{f:04d}.png').exists()))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(listing), '-vf', 'scale=136:-2', '-pix_fmt', 'yuv420p', str(work / 'animatic.mp4')], check=True)
    import cv2
    result = check(work, cache, keys, anim, sb, n, lambda f: cv2.cvtColor(np.asarray(pics[f].convert('RGB')), cv2.COLOR_RGB2BGR)[..., ::-1])
    (work / 'storyboard_checks.json').write_text(json.dumps(result, ensure_ascii=False, indent=1))
    print(json.dumps(dict(misses=result['misses'])))


if __name__ == '__main__':
    main()
