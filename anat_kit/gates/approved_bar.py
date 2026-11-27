"""Judge a finished movie against the published, owner-approved Body Inside episodes.

    python approved_bar.py calibrate            # measure approved.json's movies, write the limits
    python approved_bar.py judge MOVIE [...]    # exit 1 when any movie misses a limit

Every number is measured on the movie file alone, so an approved master, a rejected draft
and a new factory movie are judged the same way. Each limit is derived from the approved
masters (their range plus the stated slack), never typed in. Two controls say what the bar
is worth: each approved master is judged against limits set by the others (it must pass),
and the drafts that were rejected on the way to those masters are judged too (the share
that fails is what the bar can see). The bar is necessary, not sufficient: it reads picture
statistics, motion, continuity and sound, not anatomy. Geometry stays with the scene gates.
"""
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import continuity
import realism

SOURCES = HERE / 'approved.json'
LIMITS = HERE / 'approved_bar.json'
RULE = dict(sample_fps=2, range_slack=0.25, floor_slack=0.80, ceiling_slack=1.25, still_step=0.6, lufs_slack=1.0, look_frames=24)
# name: (kind, what a miss means)
CHECKS = {
    'width': ('floor_exact', 'smaller picture than the published masters'),
    'height': ('floor_exact', 'smaller picture than the published masters'),
    'fps': ('floor_exact', 'lower frame rate than the published masters'),
    'duration': ('range', 'length outside the published range'),
    'pops': ('ceiling_exact', 'one-frame pops or returns'),
    'detail': ('floor', 'softer than the published masters (upscaled or under-sampled render)'),
    'light': ('range', 'exposure outside the published range'),
    'contrast': ('range', 'contrast outside the published range'),
    'chroma': ('range', 'colourfulness outside the published range'),
    'motion': ('floor', 'less movement than the published masters'),
    'longest_still': ('ceiling', 'a longer motionless stretch than any published master'),
    'lufs': ('band', 'loudness away from the published masters'),
    'true_peak': ('ceiling_db', 'true peak above the published masters'),
    'silent': ('ceiling_exact', 'silent passages'),
    'delta_e': ('ceiling', 'palette further from the published frames than they are from each other'),
    'lpips': ('ceiling', 'picture further from the published frames than they are from each other'),
}


def frames(movie):
    """Native frames at RULE['sample_fps'], and the mean step between consecutive samples."""
    cap = cv2.VideoCapture(str(movie))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    every, out, index = max(1, round(fps / RULE['sample_fps'])), [], 0
    while True:
        ok, data = cap.read()
        if not ok:
            break
        if index % every == 0:
            out.append(data)
        index += 1
    cap.release()
    return out, fps, index


def sound(movie):
    run = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(movie), '-vn', '-af',
                          'loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json', '-f', 'null', '-'], capture_output=True)
    log = run.stderr.decode(errors='replace')
    if run.returncode or '{' not in log:
        return None
    loud = json.JSONDecoder().raw_decode(log[log.rindex('{'):])[0]
    pcm = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(movie), '-map', '0:a:0', '-ar', '8000', '-ac', '1', '-f', 'f32le', 'pipe:1'])
    audio = np.frombuffer(pcm, dtype='<f4')
    rms = [float(np.sqrt(np.mean(b * b))) for b in np.array_split(audio, max(1, len(audio) // 4000))]
    return dict(lufs=float(loud['input_i']), true_peak=float(loud['input_tp']), silent=int(sum(r < 1e-5 for r in rms)))


def look(images):
    step = max(1, len(images) // RULE['look_frames'])
    chosen = [realism.normalise(i) for i in images[::step][:RULE['look_frames']]]
    return dict(palettes=[realism.palette(i) for i in chosen], tensor=realism.embed(chosen))


def measure(movie):
    images, fps, count = frames(movie)
    if len(images) < 6:
        raise ValueError(f'{movie}: too few frames')
    h, w = images[0].shape[:2]
    lab = [cv2.cvtColor(cv2.resize(i, (135, 240), interpolation=cv2.INTER_AREA).astype('float32') / 255, cv2.COLOR_BGR2Lab) for i in images]
    grey = [cv2.cvtColor(cv2.resize(i, (270, 480), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype('float32') for i in images]
    steps = [float(np.abs(a - b).mean()) for a, b in zip(grey, grey[1:])]
    run = longest = 0
    for s in steps:
        run = run + 1 if s < RULE['still_step'] else 0
        longest = max(longest, run)
    # Detail is read at 1080 wide whatever the file size, so an enlarged draft cannot hide.
    detail = [float(cv2.Laplacian(cv2.cvtColor(cv2.resize(i, (1080, 1920), interpolation=cv2.INTER_CUBIC), cv2.COLOR_BGR2GRAY), cv2.CV_32F).std())
              for i in images[::3]]
    out = dict(width=w, height=h, fps=round(fps, 2), duration=round(count / fps, 2), pops=len(continuity.scan(movie)),
               detail=round(float(np.median(detail)), 3),
               light=round(float(np.mean([x[..., 0].mean() for x in lab])), 2),
               contrast=round(float(np.mean([x[..., 0].std() for x in lab])), 2),
               chroma=round(float(np.mean([np.hypot(x[..., 1], x[..., 2]).mean() for x in lab])), 2),
               motion=round(float(np.median(steps)), 3), longest_still=round(longest / RULE['sample_fps'], 2))
    audio = sound(movie)
    out.update(audio or dict(lufs=None, true_peak=None, silent=None))
    return out, look(images)


def distances(candidate, others):
    """Median distance from each candidate frame to its nearest frame in the other movies."""
    pal = [p for o in others for p in o['palettes']]
    import torch
    tensor = [torch.cat([o['tensor'][k] for o in others]) for k in range(len(others[0]['tensor']))]
    de = realism.nearest(np.asarray([[realism.palette_distance(a, b) for b in pal] for a in candidate['palettes']]))
    lp = realism.nearest(realism.lpips_matrix(candidate['tensor'], tensor))
    return dict(delta_e=round(float(np.median(de)), 3), lpips=round(float(np.median(lp)), 4))


def limits(rows):
    """Limits from a list of approved measurements (each already carrying delta_e and lpips)."""
    out = {}
    for name, (kind, _) in CHECKS.items():
        values = [r[name] for r in rows if r.get(name) is not None]
        low, high = min(values), max(values)
        if kind == 'floor_exact':
            out[name] = dict(min=low)
        elif kind == 'ceiling_exact':
            out[name] = dict(max=high)
        elif kind == 'floor':
            out[name] = dict(min=round(low * RULE['floor_slack'], 4))
        elif kind == 'ceiling':
            out[name] = dict(max=round(high * RULE['ceiling_slack'], 4))
        elif kind == 'ceiling_db':
            out[name] = dict(max=round(high + 0.5, 2))
        elif kind == 'band':
            out[name] = dict(min=round(low - RULE['lufs_slack'], 2), max=round(high + RULE['lufs_slack'], 2))
        else:
            pad = RULE['range_slack'] * max(high - low, 0.1 * abs(high))
            out[name] = dict(min=round(low - pad, 4), max=round(high + pad, 4))
    return out


def misses(row, limit):
    found = []
    for name, (_, meaning) in CHECKS.items():
        value, bound = row.get(name), limit[name]
        if value is None:
            found.append(f'{name}: not measured')
        elif ('min' in bound and value < bound['min']) or ('max' in bound and value > bound['max']):
            found.append(f'{name} {value} outside {bound}: {meaning}')
    return found


def calibrate():
    src = json.loads(SOURCES.read_text())
    root = Path(src['root'])
    measured = {}
    for group in ('approved', 'rejected'):
        for row in src[group]:
            measured[row['file']] = (group, *measure(root / row['file']))
            print(group, row['file'], measured[row['file']][1], flush=True)
    approved = {f: (r, lk) for f, (g, r, lk) in measured.items() if g == 'approved'}
    for f, (r, lk) in approved.items():
        r.update(distances(lk, [o for k, (_, o) in approved.items() if k != f]))
    full = limits([r for r, _ in approved.values()])
    # Control 1: each approved master against limits set without it (only meaningful with three or more).
    held = {}
    for f, (r, lk) in approved.items():
        rest = {k: v for k, v in approved.items() if k != f}
        if len(rest) < 2:
            held[f] = None
            continue
        rows = []
        for k, (rr, ll) in rest.items():
            rows.append(dict(rr, **distances(ll, [o for j, (_, o) in rest.items() if j != k])))
        held[f] = misses(dict(r, **distances(lk, [o for _, o in rest.values()])), limits(rows))
    # Control 2: the drafts that were rejected on the way.
    pool = [lk for _, lk in approved.values()]
    rejected = {}
    for f, (g, r, lk) in measured.items():
        if g == 'rejected':
            r.update(distances(lk, pool))
            rejected[f] = dict(row=r, misses=misses(r, full))
    record = dict(rule=RULE, approved={f: r for f, (r, _) in approved.items()}, limits=full, held_out=held,
                  rejected=rejected, rejected_caught=sum(bool(v['misses']) for v in rejected.values()), rejected_total=len(rejected))
    LIMITS.write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n')
    return record


_pool = None


def judge(movie):
    global _pool
    record, src = json.loads(LIMITS.read_text()), json.loads(SOURCES.read_text())
    if _pool is None:
        _pool = [look(frames(Path(src['root']) / r['file'])[0]) for r in src['approved']]
    row, lk = measure(movie)
    row.update(distances(lk, _pool))
    found = misses(row, record['limits'])
    return dict(movie=str(movie), row=row, misses=found, **{'pass': not found})


if __name__ == '__main__':
    if sys.argv[1] == 'calibrate':
        rec = calibrate()
        print(json.dumps(dict(limits=rec['limits'], held_out=rec['held_out'], rejected_caught=rec['rejected_caught'], rejected_total=rec['rejected_total'])))
    else:
        results = [judge(m) for m in sys.argv[2:]]
        for r in results:
            print(json.dumps(r, ensure_ascii=False))
        sys.exit(0 if all(r['pass'] for r in results) else 1)
