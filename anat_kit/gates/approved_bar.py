"""Judge a finished movie against the published, owner-approved Body Inside episodes.

    python approved_bar.py calibrate            # measure approved.json's movies, write the limits
    python approved_bar.py judge MOVIE [...]    # exit 1 when any movie misses a limit
    python approved_bar.py status               # what the recorded limits rest on, without measuring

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
import blood
import continuity
import realism

SOURCES = HERE / 'approved.json'
LIMITS = HERE / 'approved_bar.json'
CUTS = HERE / 'approved_cuts.json'
LOOK = ('delta_e', 'lpips')
PACING = ('cut_rate', 'replace_rate', 'busy')
RULE = dict(sample_fps=2, range_slack=0.25, floor_slack=0.80, ceiling_slack=1.25, still_step=0.6, lufs_slack=1.0, look_frames=24)
# name: (kind, what a miss means)
CHECKS = {
    'width': ('floor_exact', 'smaller picture than the published masters'),
    'height': ('floor_exact', 'smaller picture than the published masters'),
    'fps': ('floor_exact', 'lower frame rate than the published masters'),
    'duration': ('range', 'length outside the published range'),
    'pops': ('ceiling_exact', 'one-frame pops or returns'),
    'cut_rate': ('ceiling', 'more hard cuts per minute than the approved masters the pacing rests on'),
    'replace_rate': ('ceiling', 'the picture is replaced more often (by cuts, dissolves or moves) than in the approved masters'),
    'detail': ('floor', 'softer than the published masters (upscaled or under-sampled render)'),
    'stable': ('floor', 'fine detail does not repeat from one frame to the next (grain over an enlargement, or boiling texture)'),
    'light': ('range', 'exposure outside the published range'),
    'contrast': ('range', 'contrast outside the published range'),
    'chroma': ('range', 'colourfulness outside the published range'),
    'motion': ('floor', 'less movement than the published masters'),
    # Owner, 29 November 2026, on a draft that met `motion` with slow camera travel alone: "너무 정적이야. 자극적이지 않아."
    'busy': ('floor', 'less of the picture moves inside the shots than in the approved masters the pacing rests on (camera travel without action)'),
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


def stable(movie, pairs=16):
    """Share of the detail finer than a half-size picture that is still there in the next frame.

    The next frame is first moved onto this one by optical flow, so real texture on a moving
    surface repeats and counts. Grain does not repeat, with or without sharpening, so grain laid
    over an enlargement scores low here however high it pushes `detail`. An enlargement without
    grain has no fine band at all and misses `detail` instead. A grain pattern frozen across
    frames would still count. An earlier version without the flow step read motion as missing
    detail and failed a sharp render; do not remove the alignment.
    """
    def grey(frame):
        return cv2.cvtColor(cv2.resize(frame, (1080, 1920), interpolation=cv2.INTER_CUBIC), cv2.COLOR_BGR2GRAY).astype('float32')

    def high(g):
        return g - cv2.resize(cv2.resize(g, (540, 960), interpolation=cv2.INTER_AREA), (1080, 1920), interpolation=cv2.INTER_CUBIC)

    cap = cv2.VideoCapture(str(movie))
    total, values = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), []
    yy, xx = np.mgrid[0:1920, 0:1080].astype('float32')
    for index in np.linspace(10, max(11, total - 10), pairs).astype(int):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(index))
        ok, first = cap.read()
        ok2, second = cap.read()
        if not (ok and ok2):
            continue
        a, b = grey(first), grey(second)
        small = [cv2.resize(cv2.GaussianBlur(g, (0, 0), 2), (540, 960), interpolation=cv2.INTER_AREA).astype('uint8') for g in (a, b)]
        flow = cv2.resize(cv2.calcOpticalFlowFarneback(small[0], small[1], None, 0.5, 4, 21, 3, 5, 1.1, 0), (1080, 1920)) * 2
        moved = cv2.remap(b, xx + flow[..., 0], yy + flow[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        ha, hb = high(a), high(moved)
        values.append(max(float((ha * hb).mean()), 0.0) / (float(np.sqrt((ha * ha).mean() * (hb * hb).mean())) + 1e-6))
    cap.release()
    return round(float(np.median(values)), 3) if values else None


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


def movement(images):
    """Median step between consecutive samples, and the longest motionless run in seconds."""
    grey = [cv2.cvtColor(cv2.resize(i, (270, 480), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype('float32') for i in images]
    steps = [float(np.abs(a - b).mean()) for a, b in zip(grey, grey[1:])]
    run = longest = 0
    for s in steps:
        run = run + 1 if s < RULE['still_step'] else 0
        longest = max(longest, run)
    return round(float(np.median(steps)), 3), round(longest / RULE['sample_fps'], 2)


def measure(movie):
    images, fps, count = frames(movie)
    steps = continuity.measure(movie)
    if len(images) < 6:
        raise ValueError(f'{movie}: too few frames')
    h, w = images[0].shape[:2]
    lab = [cv2.cvtColor(cv2.resize(i, (135, 240), interpolation=cv2.INTER_AREA).astype('float32') / 255, cv2.COLOR_BGR2Lab) for i in images]
    motion, longest_still = movement(images)
    # Share of the picture that changes from one frame to the next, cuts left out: instruments, debris and fluid count, a slow drift does not.
    inside = [c for c, s in zip(steps['changed'], steps['steps']) if s <= continuity.RULE['cut']]
    busy = round(float(np.mean(inside)) * (fps / 30) if inside else 0.0, 4)
    # Detail is read at 1080 wide whatever the file size, so an enlarged draft cannot hide.
    detail = [float(cv2.Laplacian(cv2.cvtColor(cv2.resize(i, (1080, 1920), interpolation=cv2.INTER_CUBIC), cv2.COLOR_BGR2GRAY), cv2.CV_32F).std())
              for i in images[::3]]
    out = dict(width=w, height=h, fps=round(fps, 2), duration=round(count / fps, 2), pops=len(continuity.judge(steps)), **continuity.pacing(steps, fps),
               detail=round(float(np.median(detail)), 3), stable=stable(movie),
               light=round(float(np.mean([x[..., 0].mean() for x in lab])), 2),
               contrast=round(float(np.mean([x[..., 0].std() for x in lab])), 2),
               chroma=round(float(np.mean([np.hypot(x[..., 1], x[..., 2]).mean() for x in lab])), 2),
               motion=motion, busy=busy, longest_still=longest_still)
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


def tighten(limit, approved, rejected):
    """Pull a limit in when a rejected movie that passes everything sits in its slack.

    A rejected movie that misses no limit shows the slack is too wide somewhere. For each such
    movie the one limit whose slack it uses most is moved halfway between the nearest approved
    value and the rejected value. No approved value is ever excluded; a rejected movie whose
    every value lies inside the approved range cannot be separated and is reported as unseen.
    """
    limit, unseen = json.loads(json.dumps(limit)), []
    for name, row in rejected.items():
        if misses(row, limit, LOOK + PACING):
            continue
        best = None
        for key, bound in limit.items():
            values, value = [r[key] for r in approved if r.get(key) is not None], row.get(key)
            if value is None or CHECKS[key][0].endswith('exact') or key in PACING:
                continue
            for side, edge in (('min', min(values)), ('max', max(values))):
                if side in bound and ((side == 'min' and value < edge) or (side == 'max' and value > edge)):
                    used = abs(value - edge) / max(abs(bound[side] - edge), 1e-9)
                    if best is None or used > best[0]:
                        best = (used, key, side, round((value + edge) / 2, 4))
        if best:
            limit[best[1]][best[2]] = best[3]
            limit[best[1]]['tightened_by'] = name
        else:
            unseen.append(name)
    return limit, unseen


def limits(rows, pacing=None):
    """Limits from approved measurements: the fixed slack, widened by what held-out references showed.

    With three or more references each one is set aside in turn. Where it falls outside the
    limits the others give, that overshoot is how far a genuinely approved episode can sit
    beyond its predecessors, and the largest overshoot per check is added to that side.
    """
    out = base_limits(rows)
    paced = {}
    if pacing:
        # The owner's ruling of 28 November 2026 puts the pacing checks on the masters named for it.
        paced = {name: limits(pacing)[name] for name in PACING}
    if len(rows) < 3:
        return out | paced
    for name, (kind, _) in CHECKS.items():
        if kind.endswith('exact'):
            continue
        over = dict(min=0.0, max=0.0)
        for i, row in enumerate(rows):
            bound = base_limits(rows[:i] + rows[i + 1:])[name]
            if 'min' in bound:
                over['min'] = max(over['min'], bound['min'] - row[name])
            if 'max' in bound:
                over['max'] = max(over['max'], row[name] - bound['max'])
        for side in [k for k in ('min', 'max') if k in out[name]]:
            if over[side] > 0:
                out[name][side] = round(out[name][side] + (over[side] if side == 'max' else -over[side]), 4)
                out[name]['held_out_margin'] = round(max(over.values()), 4)
    return out | paced


def base_limits(rows):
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


def outside(value, bound):
    return ('min' in bound and value < bound['min']) or ('max' in bound and value > bound['max'])


def misses(row, limit, unmeasured_ok=()):
    found = []
    for name, (_, meaning) in CHECKS.items():
        value, bound = row.get(name), limit[name]
        if value is None:
            if name not in unmeasured_ok:
                found.append(f'{name}: not measured')
        elif outside(value, bound):
            found.append(f'{name} {value} outside {bound}: {meaning}')
    return found


def calibrate():
    src = json.loads(SOURCES.read_text())
    root = Path(src['root'])
    # A rejected draft whose file is gone keeps the measurements taken while it existed. Its distances
    # to the approved frames hold only while the approved list is the one they were measured against.
    previous = json.loads(LIMITS.read_text()) if LIMITS.is_file() else {}
    same_pool = list(previous.get('approved', {})) == [r['file'] for r in src['approved']]
    measured, stored = {}, {}
    for group in ('approved', 'rejected'):
        for row in src[group]:
            kept = previous.get('rejected', {}).get(row['file'])
            if group == 'rejected' and kept and not (root / row['file']).is_file():
                stored[row['file']] = dict(kept['row'], **({} if same_pool else {k: None for k in LOOK}))
                print('rejected', row['file'], 'stored measurements', flush=True)
                continue
            measured[row['file']] = (group, *measure(root / row['file']))
            print(group, row['file'], measured[row['file']][1], flush=True)
    approved = {f: (r, lk) for f, (g, r, lk) in measured.items() if g == 'approved'}
    for f, (r, lk) in approved.items():
        r.update(distances(lk, [o for k, (_, o) in approved.items() if k != f]))
    paced = [r['file'] for r in src['approved'] if r.get('pacing_reference')]
    full = limits([r for r, _ in approved.values()], [approved[f][0] for f in paced])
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
        held[f] = misses(dict(r, **distances(lk, [o for _, o in rest.values()])), limits(rows, [approved[k][0] for k in paced if k != f]))
    # Control 2: the drafts that were rejected on the way.
    pool = [lk for _, lk in approved.values()]
    rejected = {}
    for f, (g, r, lk) in measured.items():
        if g == 'rejected':
            r.update(distances(lk, pool))
            rejected[f] = dict(row=r)
    rejected.update({f: dict(row=r, stored=True) for f, r in stored.items()})
    rejected = {r['file']: rejected[r['file']] for r in src['rejected']}
    full, unseen = tighten(full, [r for r, _ in approved.values()], {f: v['row'] for f, v in rejected.items()})
    for v in rejected.values():
        # A draft removed before a check existed cannot be measured for it; it is judged on the rest.
        v['misses'] = misses(v['row'], full, LOOK + PACING if v.get('stored') else LOOK)
    import hashlib
    record = dict(sources_sha256=hashlib.sha256(SOURCES.read_bytes()).hexdigest(), rule=RULE, approved={f: r for f, (r, _) in approved.items()}, pacing_reference=paced, limits=full, held_out=held,
                  rejected=rejected, rejected_unseen=unseen, rejected_caught=sum(bool(v['misses']) for v in rejected.values()), rejected_total=len(rejected))
    LIMITS.write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n')
    declare_approved()
    return record


def declare_approved():
    """Record where each approved movie changes between two frames, for those not yet recorded.

    An approved movie has no maker's declaration, so what it shows is what the owner accepted:
    its cuts, its label changes and its time-compression steps. New movies declare their own.
    """
    import hashlib
    src = json.loads(SOURCES.read_text())
    listed = json.loads(CUTS.read_text()) if CUTS.is_file() else {}
    for row in src['approved']:
        path = Path(src['root']) / row['file']
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest not in listed:
            listed[digest] = dict(file=row['file'], observed=True, frames=continuity.judge_steps(continuity.measure_steps(path)))
    CUTS.write_text(json.dumps(listed, ensure_ascii=False, indent=1) + '\n')
    return listed


_pool = None


SHORTS_MAX_S = 180        # a vertical Short may run to 3 minutes: the length window's upper end is raised to this (the lower end stays the approved masters')
PER_FILM_S = 30           # the approved masters' count limits (pops) rest on films of about this length; a longer film gets the same rate


def for_length(limits, seconds):
    """The recorded limits as they apply to a film of `seconds`. Everything per second or per minute (cut_rate, replace_rate, busy, longest_still, motion, loudness) is unchanged;
    the length window ends at SHORTS_MAX_S; a per-film count (pops) grows with the length at the 30 s rate and is never below the recorded limit."""
    out = {k: dict(v) for k, v in limits.items()}
    out['duration']['max'] = max(out['duration'].get('max', 0), SHORTS_MAX_S)
    if 'max' in out['pops']: out['pops']['max'] = max(out['pops']['max'], int(out['pops']['max'] * seconds / PER_FILM_S + 1e-9))
    return out


DRAFT_SKIPS = ('width', 'height', 'detail', 'stable')   # owner, 29 Nov 2026: a 270 x 480 draft is judged on what does not depend on resolution


def judge(movie, draft=False):
    global _pool
    record, src = json.loads(LIMITS.read_text()), json.loads(SOURCES.read_text())
    if _pool is None:
        _pool = [look(frames(Path(src['root']) / r['file'])[0]) for r in src['approved']]
    row, lk = measure(movie)
    row.update(distances(lk, _pool))
    found = misses(row, for_length(record['limits'], row['duration']))
    loose = continuity.undeclared(movie, CUTS, continuity.DRAFT_SLACK if draft else 1.0)
    if loose is None:
        found.append('cuts: not declared (no MOVIE.cuts.json carrying this file\'s digest)')
    elif loose:
        found.append(f"cuts: undeclared one-frame change at {', '.join(f'f{f}' for f in loose)}: something appears, vanishes or changes surface inside a shot")
    found += labels(movie)
    found += outlines(movie)
    hue = blood.measure(movie); row.update(red_hue_share=hue['share'], red_hue_peak=hue['peak'])      # advisory: red of any source; the blood gate is the composer's tag pass
    if draft:
        # Size, detail and stable are measured on the master; the verdict says which checks it left out.
        found = [m for m in found if m.split()[0] not in DRAFT_SKIPS]
        return dict(movie=str(movie), row=row, misses=found, skipped=list(DRAFT_SKIPS), **{'pass': not found})
    return dict(movie=str(movie), row=row, misses=found, **{'pass': not found})


def labels(movie):
    """Misses of the caption and label schedule its maker declared in MOVIE.cuts.json (owner, 29 November 2026).

    A caption or label must hold 1.5 s at full opacity and a label text is shown once. The picture cannot tell
    a label from the anatomy behind it, so the schedule is declared like the cuts are; no declaration is a miss.
    """
    sys.path.insert(0, str(HERE.parent / 'layout'))
    import operative_captions
    side = Path(movie).with_suffix('.cuts.json')
    sched = json.loads(side.read_text()).get('schedule') if side.is_file() else None
    if not sched:
        return ['labels: caption and label schedule not declared (no "schedule" in MOVIE.cuts.json)']
    return ['labels: ' + m for m in operative_captions.schedule_misses(sched)]


# Amber edge pixels with no dark outline, per frame, above which a settled caption frame fails (counted at 540 x 960, the design size).
# Measured on the nailhema draft, 1 Dec 2026: 34-131 on the frames of captions whose amber word lacked an outline, 1-16 on the same captions once outlined.
BARE_AMBER_LIMIT = 25


def bare_amber_edge(bgr):
    """Amber caption pixels of a decoded frame with a bright pixel two pixels beyond them, where the dark outline should be.

    A larger picture is first brought to 540 wide. Only the caption band is read, only amber blobs the size of a glyph (a skin-coloured
    backdrop is wider and taller) that hold a flat core of the caption's own amber (5 x 5 px within 45 of #FFCA6B, summed over the three channels:
    the glyph's fill is a flat colour, the amber fat lobules of an operative picture are shaded and never hold one), and white glyphs beyond the
    amber are not counted. A bright backdrop beside a glyph reads as bare, so a caption still fading in or out is not a fair frame, and a pale
    backdrop can hide a missing outline only if it is dark enough to pass for ink.
    Carpal-tunnel draft, 1 Dec 2026: the 28 'bare' pixels of the encoded draft at frames 112 and 180 lay on two or three amber fat lobules of the
    wound under the caption, none on a glyph; the same lobules gave 15 and 24 in the composited PNG (video noise decides which side of 25 they fall).
    """
    if bgr.shape[1] != 540:
        bgr = cv2.resize(bgr, (540, round(bgr.shape[0] * 540 / bgr.shape[1])), interpolation=cv2.INTER_AREA)
    band = bgr[140:300].astype(int)
    b, g, r = band[..., 0], band[..., 1], band[..., 2]
    amber = ((r > 235) & (g > 175) & (g < 225) & (b > 60) & (b < 150)).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(amber, connectivity=8)
    flat = (np.abs(band - np.array([107, 202, 255])).sum(-1) < 45).astype(np.uint8)      # BGR of AMBER
    core = cv2.erode(flat, np.ones((5, 5), np.uint8)) > 0
    glyph = np.zeros(amber.shape, bool)
    for i in range(1, count):
        if stats[i, cv2.CC_STAT_HEIGHT] <= 70 and stats[i, cv2.CC_STAT_WIDTH] <= 70 and core[labels == i].any():
            glyph |= labels == i
    white = (r > 228) & (g > 222) & (b > 205)

    def grow(mask, reach):
        h, w = mask.shape
        pad, out = np.pad(mask, reach), np.zeros_like(mask)
        for dy in range(-reach, reach + 1):
            for dx in range(-reach, reach + 1):
                if dx * dx + dy * dy <= reach * reach + 1:
                    out |= pad[reach + dy:reach + dy + h, reach + dx:reach + dx + w]
        return out
    ring = grow(glyph, 2) & ~grow(glyph, 1) & ~glyph & ~white      # the outline is 1.7 px wide: this ring lies inside it
    # A draft is judged on a yuv420p file: chroma at half resolution takes the amber out of a glyph's one-pixel rim, the rim fails the colour test above,
    # and the ring then lies on the glyph itself. A bright ring pixel with ink within two pixels of it is that rim, with its outline beside it; a word with
    # no outline on a bright backdrop has no ink there. (An outlined word measured 1 to 54 with only its pixel alignment changed; brain-implant runs 11, 12.)
    lum = .299 * r + .587 * g + .114 * b
    return int((ring & (lum >= 100) & ~grow(lum < 100, 2)).sum())


def outlines(movie):
    """Misses of the amber caption word: on a settled frame of each caption, amber text with no dark outline beyond it (owner, 1 Dec 2026: "노란글씨 자막 테두리 없는것도있어").

    Frames come from the cue changes MOVIE.cuts.json declares; a caption still fading in or out is not sampled.
    The unit test of the renderer is the stricter check (every glyph, any backdrop); this one reads the finished picture.
    """
    side = Path(movie).with_suffix('.cuts.json')
    if not side.is_file():
        return []      # labels() already reports the missing declaration
    cap = cv2.VideoCapture(str(movie))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    declared = json.loads(side.read_text())
    # A caption changes where the maker declares it (caption_changes) or a wipe starts; sampling only the wipes put the one frame of a film without wipes at its last caption's fade-in (the gallbladder draft, f892)
    starts = sorted({0, *declared.get('frames', []), *(c['frame'] for c in declared.get('caption_changes', []))})
    found = []
    for first, end in zip(starts, starts[1:] + [total]):
        worst = (0, first)
        for f in (first + 10, (first + end) // 2, end - 8):
            if not first + 8 <= f <= end - 6:
                continue
            cap.set(cv2.CAP_PROP_POS_FRAMES, f)
            ok, data = cap.read()
            if ok:
                worst = max(worst, (bare_amber_edge(data), f))
        if worst[0] > BARE_AMBER_LIMIT:
            found.append(f'outlines: amber caption text without its dark outline at frame {worst[1]} ({worst[0]} bare edge pixels; limit {BARE_AMBER_LIMIT})')
    cap.release()
    return found


def verdict(kind, movie, note=''):
    """Record an owner verdict (approve or reject) on a movie file; calibrate() then uses it."""
    import hashlib
    import time
    src = json.loads(SOURCES.read_text())
    path = Path(movie).resolve()
    name = str(path.relative_to(src['root'])) if path.is_relative_to(src['root']) else str(path)
    group = {'approve': 'approved', 'reject': 'rejected'}[kind]
    for other in ('approved', 'rejected'):
        src[other] = [r for r in src[other] if r['file'] != name]
    src[group].append(dict(file=name, sha256=hashlib.sha256(path.read_bytes()).hexdigest(), recorded=time.strftime('%Y-%m-%dT%H:%M%z'), evidence=note))
    SOURCES.write_text(json.dumps(src, ensure_ascii=False, indent=1) + '\n')


def sync():
    """Nightly: take in what was published, then recalibrate if the verdicts changed.

    A movie becomes a reference when the upload ledger names its file and the channel's own
    analytics list its video as public. Rejections are entered with `reject` by whoever relays
    the owner's verdict. Returns one line for the improvement log.
    """
    import glob
    import hashlib
    import re
    src = json.loads(SOURCES.read_text())
    work = Path(src['root']).parent
    added = []
    try:
        public = set()
        for path in sorted(glob.glob(str(work / 'channel/analytics/daily/api_*_anatomy.json')))[-3:]:
            public |= {row[0] for row in json.loads(Path(path).read_text()).get('per_video', {}).get('rows', [])}
        known = {r['file'] for r in src['approved']} | {r.get('video_id') for r in src['approved']}
        ledger = json.dumps(json.loads((work / 'upload/ledger.json').read_text()), ensure_ascii=False)
        for found in re.finditer(r'"video_id": "([\w-]{11})".{0,400}?file (episodes/\S+?\.mp4) sha256 ([0-9a-f]{64})', ledger):
            video, name, digest = found.group(1), found.group(2).split('/', 1)[1], found.group(3)
            path = Path(src['root']) / name
            if video in public and video not in known and name not in known and path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == digest:
                src['approved'].append(dict(file=name, video_id=video, sha256=digest, evidence='upload ledger file digest matches; listed as public by channel analytics'))
                src['rejected'] = [r for r in src['rejected'] if r['file'] != name]
                added.append(name)
    except (OSError, ValueError, KeyError) as problem:
        return f'Approved bar: could not read publications ({problem}).'
    if added:
        SOURCES.write_text(json.dumps(src, ensure_ascii=False, indent=1) + '\n')
    record = json.loads(LIMITS.read_text()) if LIMITS.is_file() else {}
    if record.get('sources_sha256') == hashlib.sha256(SOURCES.read_bytes()).hexdigest():
        return status('unchanged')
    try:
        calibrate()
    except (OSError, ValueError, KeyError) as problem:
        return status(f'recalibration failed ({problem})')
    return status(f'recalibrated, {len(added)} newly published')


def status(event='recorded'):
    """One line saying what the recorded limits rest on today. Reads the two JSON files and the movie paths only."""
    import hashlib
    if not LIMITS.is_file():
        return f'Approved bar: {event}, not calibrated.'
    record, src = json.loads(LIMITS.read_text()), json.loads(SOURCES.read_text())
    held = [f for f, m in record['held_out'].items() if m]
    line = (f"Approved bar: {event}, {len(record['approved'])} references, {record['rejected_caught']} of {record['rejected_total']} "
            f"rejected drafts miss it, {len(held)} references fail held out.")
    if record.get('sources_sha256') != hashlib.sha256(SOURCES.read_bytes()).hexdigest():
        line += ' The verdicts changed after these limits were set.'
    listed = [r['file'] for group in ('approved', 'rejected') for r in src[group]]
    gone = [f for f in listed if not (Path(src['root']) / f).is_file()]
    kept = [f for f in gone if record.get('rejected', {}).get(f, {}).get('row') and f not in record['approved']]
    if kept:
        line += f' {len(kept)} rejected drafts are judged from measurements stored before their files were removed.'
    if len(gone) > len(kept):
        line += f' {len(gone) - len(kept)} of {len(listed)} listed movies are missing with nothing stored, so the limits cannot be measured again.'
    return line


if __name__ == '__main__':
    if sys.argv[1] in ('sync', 'status'):
        print(sync() if sys.argv[1] == 'sync' else status())
        sys.exit(0)
    if sys.argv[1] in ('approve', 'reject'):
        verdict(sys.argv[1], sys.argv[2], ' '.join(sys.argv[3:]))
        sys.argv[1] = 'calibrate'
    if sys.argv[1] == 'declare':
        print(json.dumps({v['file']: len(v['frames']) for v in declare_approved().values()}))
        sys.exit(0)
    if sys.argv[1] == 'calibrate':
        rec = calibrate()
        print(json.dumps(dict(limits=rec['limits'], held_out=rec['held_out'], rejected_unseen=rec['rejected_unseen'], rejected_caught=rec['rejected_caught'], rejected_total=rec['rejected_total'])))
    else:
        draft = '--draft' in sys.argv        # judge --draft MOVIE: a 270 x 480 draft, without the size, detail and stable checks
        results = [judge(m, draft=draft) for m in sys.argv[2:] if m != '--draft']
        for r in results:
            print(json.dumps(r, ensure_ascii=False))
        sys.exit(0 if all(r['pass'] for r in results) else 1)
