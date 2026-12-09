"""The storyboard a draft is made from, and the gate in front of the draft (owner, 9 Dec 2026: "시안 만들기 전 타이트한 스토리보드 먼저 짜고 그거 리뷰 통과되면 시안 제작").

WORK/storyboard.json (anyone writes it: the planner, an agent, the CTO):
    {"title_question": "...?", "length_s": 30, "landmarks": ["..."],
     "beats": [{"t0": 0, "t1": 3, "view": "SCALE:LANDMARK or the plan's camera",
                "camera": {"move": "push", "direction": "in", "amount": 1.0, "speed": "slow"},
                "events": [{"t": 0, "what": "..."}], "caption": ["...", "..."],
                "sfx": [{"cue": "slice", "kind": "scalpel", "at": 0.4}], "flinch": false, "step": "plan step id (optional)"},
               ..., {"payoff": "the reward shot", "loops_back": true, ...}]}
Stages (owner, 9 Dec: shortest total time, the owner's draft approval the only human gate):
    conti       make.py --conti-check WORK                       storyboard.json checked in seconds; approves itself (conti_approval.json) when clean
    storyboard  make.py PLAN --work WORK --storyboard            keyframes + animatic, checked; approves itself (storyboard_approval.json, bound to the sheet's sha)
    draft       make.py PLAN --work WORK --draft                 refused unless both approvals stand for the current files
    final       make.py PLAN --work WORK                         refused unless the owner approved the draft
A failed check sends the film back to the stage that owns the defect; `make.py --veto WORK --stage conti|storyboard --notes "..."` does the same by hand.
WORK/traveler.json records every attempt of every stage: start, end, wait, result, reasons.
"""
import hashlib
import json
import math
import time
from pathlib import Path

FPS = 30
MAX_EVENT_GAP_S = 2.0           # owner, 8 Dec: something visible happens about every 2 s, never a boring second
MIN_SHOT_S = 0.8                # cuts-not-frantic (18 Nov); "1초 미만 깜빡임 절대 불허" (29 Nov)
SHOTS_PER_30S = (2, 6)          # approved tempo: the pacing masters' 2 shots per 30 s up to the tracheostomy master's 6
FIRST_SHOT_MAX_S = 3.4          # owner, 8 Dec (Neuralink): "첫컷 너무 지루해"; plan.FIRST_STEP_FRAMES is 100
CAMERA_MOVES = ('hold', 'push', 'pull', 'orbit', 'pan', 'tilt', 'drift')
CAMERA_DIRECTIONS = ('none', 'in', 'out', 'left', 'right', 'up', 'down', 'cw', 'ccw')
MAX_CAMERA_AMOUNT = 2.5         # the approved Neuralink master's camera travel (its cache/tune.json, probe.TRAVEL units); owner, 9 Dec (tracheostomy): "카메라무빙 왜케 정신없어"
CAMERA_SPEEDS = ('none', 'slow', 'steady')     # the Neuralink master moves slowly in one direction; nothing faster
SFX_KINDS = ('scalpel', 'metal_instrument', 'cartilage_cut', 'bone_drill', 'bone_cut', 'suction', 'ventilator', 'monitor_beep',
             'heartbeat', 'cautery', 'click', 'needle', 'snap', 'saw', 'irrigation')      # owner, 9 Dec: clean operating-room sounds only
BANNED_SFX = ('squelch', 'gooey', 'goo', 'creature', 'slime', 'wet', 'gurgle', 'zerg', 'ooze', 'squish', '질척', '끈적', '저그')   # owner, 8-9 Dec: "저그 같은 소리 좀 쓰지 마"
CAPTION_LINES = 2
CAPTION_CHARS = 16              # per line, spaces not counted (the approved masters' longest line is 14)
PLAN_TOLERANCE_S = 0.5


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _view(step):
    return step.get('view') or step.get('camera')


def _plan_steps(plan):
    """[(id, t0, t1, view)] of the plan's steps in seconds."""
    out, f = [], 0
    for s in plan.get('steps', []):
        out.append((s.get('id'), f / FPS, (f + s['frames']) / FPS, _view(s))); f += s['frames']
    return out


def _lines(caption):
    return [caption] if isinstance(caption, str) else list(caption or [])


def storyboard_problems(sb, plan=None):
    """Every reason this storyboard is not tight enough to draft from; [] when it is. Cheap and deterministic: no rendering, no network."""
    import soundcheck
    found = []
    q = (sb.get('title_question') or '').strip()
    if not q or not q.rstrip().endswith('?'): found.append('title_question: a question (ending in ?) shown from frame 0 is required')
    if sb.get('title_at', 0) != 0: found.append(f"title_question: shown from {sb['title_at']} s; it must be on screen from frame 0")
    length = sb.get('length_s')
    if not isinstance(length, (int, float)) or length <= 0: return found + ['length_s: missing or not positive']
    if not [m for m in sb.get('landmarks') or [] if str(m).strip()]: found.append('landmarks: name what makes the body part recognisable in the establishing shot (owner, carpal: "하나도 손목같지않아")')
    beats = sb.get('beats') or []
    if not beats: return found + ['beats: none']
    # the beats tile the film
    if beats[0].get('t0') != 0: found.append(f"beats: the first beat starts at {beats[0].get('t0')} s, not 0")
    for a, b in zip(beats, beats[1:]):
        if abs(b['t0'] - a['t1']) > 1e-6: found.append(f"beats: gap or overlap between {a['t1']} s and {b['t0']} s")
    if abs(beats[-1]['t1'] - length) > 1e-6: found.append(f"beats: the last beat ends at {beats[-1]['t1']} s, the film is {length} s")
    for n, b in enumerate(beats):
        where = f'beat {n} ({b.get("t0")}-{b.get("t1")} s)'
        if b['t1'] <= b['t0']: found.append(f'{where}: ends before it starts')
        if not _view(b): found.append(f'{where}: no shot/view')
        cam = b.get('camera')
        if not isinstance(cam, dict) or any(k not in cam for k in ('move', 'direction', 'amount', 'speed')):
            found.append(f'{where}: camera must state move, direction, amount and speed');
        else:
            if cam['move'] not in CAMERA_MOVES: found.append(f"{where}: camera move {cam['move']!r} is not one of {CAMERA_MOVES}")
            if not isinstance(cam['direction'], str) or cam['direction'] not in CAMERA_DIRECTIONS: found.append(f"{where}: camera direction {cam['direction']!r} must be one of {CAMERA_DIRECTIONS} (one direction per shot)")
            if not isinstance(cam['amount'], (int, float)) or not 0 <= cam['amount'] <= MAX_CAMERA_AMOUNT: found.append(f"{where}: camera amount {cam['amount']!r} outside 0-{MAX_CAMERA_AMOUNT} (the approved Neuralink travel)")
            if cam['speed'] not in CAMERA_SPEEDS: found.append(f"{where}: camera speed {cam['speed']!r} must be one of {CAMERA_SPEEDS} (the Neuralink master's slow move)")
        for e in b.get('events') or []:
            if not isinstance(e, dict) or not isinstance(e.get('t'), (int, float)) or not str(e.get('what', '')).strip(): found.append(f'{where}: an event is {{"t": seconds, "what": "..."}}, got {e!r}')
            elif not b['t0'] <= e['t'] <= b['t1']: found.append(f"{where}: event at {e['t']} s is outside its beat")
        lines = _lines(b.get('caption'))
        if len(lines) > CAPTION_LINES: found.append(f'{where}: caption has {len(lines)} lines (at most {CAPTION_LINES})')
        found += [f'{where}: caption line {l!r} is {len(l.replace(" ", ""))} characters (at most {CAPTION_CHARS})' for l in lines if len(l.replace(' ', '')) > CAPTION_CHARS]
        times = [e['t'] for e in b.get('events') or [] if isinstance(e, dict) and isinstance(e.get('t'), (int, float))]
        for s in b.get('sfx') or []:
            cue, kind = str(s.get('cue', '')), str(s.get('kind', ''))
            bad = [w for w in BANNED_SFX if w in cue.lower() or w in kind.lower()]
            if bad: found.append(f'{where}: sfx {cue}/{kind} is a banned wet or creature sound ({bad[0]}); clean operating-room sounds only')
            elif kind not in SFX_KINDS: found.append(f'{where}: sfx kind {kind!r} is not one of {SFX_KINDS}')
            at = s.get('at', b['t0'])
            if not times or min(abs(at - t) for t in times) > .5: found.append(f'{where}: sfx {cue} at {at} s is tied to no on-screen event of its beat (within 0.5 s)')
    # an event at 0 s and never 2 s without one
    times = sorted(e['t'] for b in beats for e in b.get('events') or [] if isinstance(e, dict) and isinstance(e.get('t'), (int, float)))
    if not times or times[0] > 0: found.append('events: nothing happens at 0 s; the film opens on an event')
    for a, b in zip([0.] + times, times + [float(length)]):
        if b - a > MAX_EVENT_GAP_S + 1e-6: found.append(f'events: {b - a:.1f} s without an on-screen event ({a:g}-{b:g} s; at most {MAX_EVENT_GAP_S:g})')
    # shots: a run of beats with one view; one camera move and direction each
    shots = []
    for b in beats:
        if shots and _view(shots[-1][-1]) == _view(b): shots[-1].append(b)
        else: shots.append([b])
    for shot in shots:
        span = shot[-1]['t1'] - shot[0]['t0']; at = f"shot {_view(shot[0])} at {shot[0]['t0']} s"
        if span < MIN_SHOT_S: found.append(f'{at}: {span:.2f} s long (at least {MIN_SHOT_S} s)')
        moves = {(b['camera'].get('move'), b['camera'].get('direction')) for b in shot if isinstance(b.get('camera'), dict)}
        if len(moves) > 1: found.append(f'{at}: the camera changes move or direction inside the shot {sorted(map(str, moves))}; one slow move in one direction per shot')
    if shots[0][-1]['t1'] - shots[0][0]['t0'] > FIRST_SHOT_MAX_S: found.append(f"shots: the first shot holds {shots[0][-1]['t1']:.1f} s (at most {FIRST_SHOT_MAX_S} s)")
    lo, hi = max(1, math.floor(SHOTS_PER_30S[0] * length / 30)), math.ceil(SHOTS_PER_30S[1] * length / 30)
    if not lo <= len(shots) <= hi: found.append(f'shots: {len(shots)} shots in {length:g} s; the approved tempo is {lo}-{hi}')
    if not any(b.get('flinch') for b in beats): found.append('flinch: no beat is marked as the flinch peak')
    end = beats[-1]
    if not str(end.get('payoff', '')).strip(): found.append('end: the last beat must be a reward or payoff shot ("payoff": what the viewer gets)')
    elif not (end.get('loops_back') or _view(end) == _view(beats[0])): found.append('end: the payoff does not loop back to the opening (same view as the first beat, or "loops_back": true)')
    # sound: the same rules as the mix (soundcheck), on the storyboard's cues
    log = [dict(cue=s.get('cue'), recording=soundcheck.RECORDINGS.get(s.get('cue'), s.get('cue')), f0=round(s.get('at', b['t0']) * FPS), f1=round(s.get('at', b['t0']) * FPS) + 15)
           for b in beats for s in b.get('sfx') or []]
    found += ['sfx: ' + m for m in soundcheck.misses(log, seconds=float(length))]
    if plan: found += plan_mismatches(sb, plan)
    return found


def plan_mismatches(sb, plan):
    """The plan must be the storyboard: same length, step boundaries on beat boundaries, same views, a beat event in every step."""
    found, beats = [], sb.get('beats') or []
    steps = _plan_steps(plan)
    if not steps or not beats: return found
    if abs(steps[-1][2] - sb['length_s']) > PLAN_TOLERANCE_S: found.append(f"plan: {steps[-1][2]:g} s long, the storyboard {sb['length_s']:g} s")
    edges = [b['t0'] for b in beats] + [beats[-1]['t1']]
    for sid, t0, t1, view in steps:
        if min(abs(t0 - e) for e in edges) > PLAN_TOLERANCE_S: found.append(f'plan: step {sid} starts at {t0:.1f} s, on no beat boundary (within {PLAN_TOLERANCE_S} s)')
        inside = [e for b in beats for e in b.get('events') or [] if isinstance(e, dict) and isinstance(e.get('t'), (int, float)) and t0 <= e['t'] < t1]
        if not inside: found.append(f'plan: step {sid} ({t0:.1f}-{t1:.1f} s) has no storyboard event')
    for b in beats:
        mid = (b['t0'] + b['t1']) / 2
        step = next((s for s in steps if s[1] <= mid < s[2]), steps[-1])
        if _view(b) != step[3]: found.append(f"plan: beat {b['t0']}-{b['t1']} s shows {_view(b)!r}, the plan's step {step[0]} {step[3]!r}")
        if b.get('step') and b['step'] != step[0]: found.append(f"plan: beat {b['t0']}-{b['t1']} s is for step {b['step']!r}, the plan has {step[0]!r} there")
    return found


def load(work):
    f = Path(work) / 'storyboard.json'
    return json.loads(f.read_text()) if f.exists() else None


# ---- the stages: conti (storyboard.json) -> storyboard (keyframes + animatic) -> draft -> final. The first two approve themselves
# when their checks pass (owner, 9 Dec: no waiting on a person); the owner's draft approval is the only human gate.

STAGES = ('conti', 'storyboard', 'draft', 'final')
APPROVAL = dict(conti='conti_approval.json', storyboard='storyboard_approval.json')
SHEET = 'storyboard_sheet.png'
BUDGET = dict(conti=3, storyboard=3, draft=2, final=2)      # attempts before the dispatcher raises the alarm


def _now(): return time.time()


def traveler(work):
    f = Path(work) / 'traveler.json'
    return json.loads(f.read_text()) if f.exists() else dict(created=_now(), stages={}, events=[])


def _save(work, t):
    f = Path(work) / 'traveler.json'; tmp = f.with_suffix('.tmp')
    tmp.write_text(json.dumps(t, ensure_ascii=False, indent=1)); tmp.replace(f)      # a kill mid-write leaves the last whole checkpoint


from contextlib import contextmanager


@contextmanager
def locked(work):
    """The traveler is written by make.py and by the dispatcher's checkpoints at once: every read-modify-write holds this lock."""
    import fcntl
    Path(work).mkdir(parents=True, exist_ok=True)
    with open(Path(work) / '.traveler.lock', 'w') as fd:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield


def update(work, change):
    """traveler <- change(traveler), under the lock."""
    with locked(work):
        t = traveler(work); change(t); _save(work, t); return t


def stage_start(work, stage):
    """Open an attempt of `stage`; its wait is the time since the stage before it ended (or since the film's traveler began)."""
    with locked(work): _stage_start(work, stage)


def _stage_start(work, stage):
    t = traveler(work); now = _now()
    before = [t['stages'][s]['attempts'][-1].get('end') for s in STAGES[:STAGES.index(stage)] if t['stages'].get(s, {}).get('attempts')]
    ready = max([x for x in before if x] or [t['created']])
    t['stages'].setdefault(stage, dict(attempts=[]))['attempts'].append(dict(start=now, wait=round(max(0., now - ready), 1)))
    _save(work, t)


def stage_end(work, stage, result, reasons=()):
    """Close the open attempt: result is pass | fail | refused | blocked; reasons the failure list."""
    with locked(work): _stage_end(work, stage, result, reasons)


def _stage_end(work, stage, result, reasons):
    t = traveler(work); now = _now()
    att = t['stages'].setdefault(stage, dict(attempts=[]))['attempts']
    if not att or 'end' in att[-1]: att.append(dict(start=now, wait=0.))
    att[-1].update(end=now, seconds=round(now - att[-1]['start'], 1), result=result, reasons=[str(r)[:300] for r in reasons][:20])
    _save(work, t)


def event(work, kind, **row):
    update(work, lambda t: t['events'].append(dict(at=_now(), kind=kind, **row)))


def _approval(work, stage):
    f = Path(work) / APPROVAL[stage]
    return json.loads(f.read_text()) if f.exists() else None


def gate(work, plan, stage='draft'):
    """None when `stage` may start: every earlier automatic stage approved and bound to the current files. Else what is missing, one line each."""
    work = Path(work); f = work / 'storyboard.json'; out = []
    if not f.exists(): return [f'conti: {f} is missing; write it (the planner or an agent), then `make.py --conti-check {work}`']
    try: sb = json.loads(f.read_text())
    except ValueError as bad: return [f'conti: {f} is not JSON ({bad})']
    out += ['conti: ' + p for p in storyboard_problems(sb, plan)]
    note = _approval(work, 'conti')
    if not note: out.append(f'conti approval: {work / APPROVAL["conti"]} is missing; `make.py --conti-check {work}` approves a conti that passes')
    elif note.get('conti_sha256') != sha256(f): out.append('conti approval: conti_sha256 does not match the current storyboard.json; run `make.py --conti-check` again')
    if stage in ('draft', 'final'):
        note = _approval(work, 'storyboard'); sheet = work / SHEET
        if not note: out.append(f'storyboard approval: {work / APPROVAL["storyboard"]} is missing; `make.py PLAN --work {work} --storyboard` renders the keyframes and animatic and approves them when they pass')
        else:
            if note.get('conti_sha256') != sha256(f): out.append('storyboard approval: made from an earlier storyboard.json; render the storyboard again')
            if not sheet.exists() or note.get('sheet_sha256') != sha256(sheet): out.append(f'storyboard approval: sheet_sha256 does not match {sheet}; render the storyboard again')
    return out or None


def conti(work, plan):
    """Stage 1, in seconds: check storyboard.json; when it passes, approve it automatically (approver auto, its sha); when it fails, drop the approval and return the failures for the writer."""
    work = Path(work); f = work / 'storyboard.json'
    stage_start(work, 'conti')
    found = ['storyboard.json is missing'] if not f.exists() else storyboard_problems(json.loads(f.read_text()), plan)
    if found:
        (work / APPROVAL['conti']).unlink(missing_ok=True); stage_end(work, 'conti', 'fail', found); record(work, found, 'conti'); return found
    (work / APPROVAL['conti']).write_text(json.dumps(dict(conti_sha256=sha256(f), approver='auto', at=time.strftime('%Y-%m-%dT%H:%M:%S%z'), checks='storyboard_problems: none'), indent=1))
    stage_end(work, 'conti', 'pass'); return []


def approve_storyboard(work, checks):
    """Stage 2's automatic approval: bound to the keyframe sheet and the conti it was made from, with the check results. Refused (returns the misses) when a check missed."""
    work = Path(work)
    if checks.get('misses'): (work / APPROVAL['storyboard']).unlink(missing_ok=True); return checks['misses']
    (work / APPROVAL['storyboard']).write_text(json.dumps(dict(sheet_sha256=sha256(work / SHEET), conti_sha256=sha256(work / 'storyboard.json'), approver='auto',
                                                               at=time.strftime('%Y-%m-%dT%H:%M:%S%z'), checks=checks), ensure_ascii=False, indent=1))
    return []


def send_back(work, stage, reasons, who='auto'):
    """Send the film back to `stage`: its approval and every later one are dropped, the reasons recorded (traveler and findings)."""
    work = Path(work)
    for s in STAGES[STAGES.index(stage):]:
        if s in APPROVAL: (work / APPROVAL[s]).unlink(missing_ok=True)
    event(work, 'sent_back', stage=stage, by=who, reasons=[str(r)[:300] for r in reasons][:20])
    if who != 'auto': record(work, list(reasons), f'{who} sent back to {stage}')      # automatic misses are already findings (make.record_findings)


# Which stage owns a miss: the pacing, camera and sound are written in the conti; framing, recognisability, voids, materials, light and
# floating parts are seen first in the storyboard's keyframes. Anything else (a tool failure, delivery) stays with the draft.
OWNER = (('conti', ('camera', 'cut_rate', 'replace_rate', 'busy', 'motion', 'soundcheck', 'recording', 'cue', 'caption', 'timing', 'event', 'shots')),
         ('storyboard', ('recognisable', 'void', 'blood', 'instrument', 'floating', 'light', 'contrast', 'chroma', 'material', 'label', 'frame', 'safe', 'landmark')))


def owner_stage(miss):
    m = str(miss).lower()
    return next((stage for stage, words in OWNER if any(w in m for w in words)), 'draft')


def route(work, misses):
    """A failed draft goes back only to the earliest stage that owns one of its misses; None when the draft itself owns them all."""
    owners = {owner_stage(m) for m in misses} - {'draft'}
    if not owners: return None
    stage = min(owners, key=STAGES.index); send_back(work, stage, [m for m in misses if owner_stage(m) == stage]); return stage


def from_plan(plan, length_s=None):
    """A starting storyboard laid on the plan's steps (one beat per step); its events, camera, sfx, landmarks and payoff are for the writer to fill and the check refuses it until they are."""
    beats = [dict(t0=round(t0, 3), t1=round(t1, 3), view=view, step=sid, camera=None, events=[], caption=s.get('caption', []), sfx=[], flinch=False)
             for (sid, t0, t1, view), s in zip(_plan_steps(plan), plan['steps'])]
    return dict(title_question='', length_s=length_s or (beats[-1]['t1'] if beats else 0), landmarks=[], beats=beats)


def record(work, found, source='storyboard'):
    """Storyboard refusals become findings for the improvement loop (improve.py capture); a test's scratch work is not a film."""
    import tempfile
    work = Path(work)
    if not found or not work.is_dir() or Path(tempfile.gettempdir()).resolve() in work.resolve().parents: return
    from improvement_log import append, finding
    append([finding(work.name, source, p[:300], 'blocking', 'storyboard', f'storyboard {work.name}', folder=str(work.resolve())) for p in found])


# ---- stage 2: the camera as it plays (animatic), against the approved Neuralink master

ANIMATIC_FPS = 6
CUT_DIFF = 40.          # mean grey change between two animatic frames above which they are a cut, not a move


def camera_motion(frames, fps=ANIMATIC_FPS):
    """Camera and subject motion between consecutive grey frames (any size), cuts left out: [{i, speed (frame widths per second), dx, dy, scale, subject}] by phase correlation;
    subject is the change left once the camera's move is undone, so a still subject under a moving camera scores low and the two are judged apart."""
    import cv2
    import numpy as np
    out = []
    win = None
    for i, (a, b) in enumerate(zip(frames, frames[1:])):
        a = np.float32(a); b = np.float32(b)
        if np.abs(a - b).mean() > CUT_DIFF: continue
        if win is None: win = cv2.createHanningWindow(a.shape[::-1], cv2.CV_32F)
        (dx, dy), _ = cv2.phaseCorrelate(a, b, win)
        h, w = a.shape; c = (w / 2, h / 2); m = 40.
        la = cv2.warpPolar(a, (256, 256), c, min(c), cv2.WARP_POLAR_LOG); lb = cv2.warpPolar(b, (256, 256), c, min(c), cv2.WARP_POLAR_LOG)
        (zs, _), _ = cv2.phaseCorrelate(np.float32(la), np.float32(lb))
        scale = float(np.exp(zs * np.log(min(c)) / 256))
        # the subject's own motion: what still differs once the camera's shift and zoom are undone (mean grey levels per second, edges cropped)
        warp = cv2.getRotationMatrix2D(c, 0, scale); warp[:, 2] += (dx, dy)
        moved = cv2.warpAffine(a, warp, (w, h), borderMode=cv2.BORDER_REPLICATE)
        e = max(2, int(.08 * min(h, w)))
        subject = float(np.abs(moved - b)[e:-e, e:-e].mean() * fps)
        out.append(dict(i=i, dx=float(dx) / w, dy=float(dy) / w, scale=scale, speed=float(np.hypot(dx, dy) / w * fps + abs(np.log(scale)) * fps), subject=subject))
    return out


def reversals(moves, eps=.004):
    """How often the horizontal or vertical drift changes sign inside a run of consecutive (uncut) moves: a shake, not one direction."""
    n = 0
    for k in ('dx', 'dy'):
        signs = [m[k] > 0 for m in moves if abs(m[k]) > eps]
        n += sum(a != b for a, b in zip(signs, signs[1:]))
    return n


def measure_movie(movie, fps=ANIMATIC_FPS):
    """camera_motion of a finished movie at the animatic's rate and size (135 x 240 grey): how a master is measured for the limits in boards.py."""
    import subprocess
    import numpy as np
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(movie), '-vf', f'fps={fps},scale=135:240', '-f', 'rawvideo', '-pix_fmt', 'gray', 'pipe:1'], capture_output=True, check=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, 240, 135)
    return camera_motion(list(frames), fps)


# ---- conti document (the planner's .md beat sheet + .plan.json) -> storyboard.json

SFX_WORDS = (('bone_drill', ('drill', '리머', '진동톱', '드릴')), ('snap', ('snap', '끼움')), ('metal_instrument', ('knock', '망치', '금속')),
             ('click', ('pop', '펄스', 'click')), ('irrigation', ('rush', '흐름', '물')), ('suction', ('suction', '흡인')), ('scalpel', ('scalpel', '메스')),
             ('saw', ('saw', '톱')), ('cautery', ('cautery', '소작')), ('monitor_beep', ('beep', '모니터')), ('heartbeat', ('heartbeat', '심장')))


def _secs(text):
    import re
    out = []
    for run in re.findall(r'((?:\d+(?:\.\d+)?\s*/\s*)*\d+(?:\.\d+)?)\s*초(?!마다)', text): out += [float(x) for x in run.split('/')]      # '12.7/13.7/14.7/16.0초'
    return out


def from_conti(md, plan):
    """storyboard.json from a conti document's beat table (| 시간 | 샷/뷰·카메라 | 화면 사건 | 자막 | SFX | 움찔 |) laid on its plan: views come from the plan's steps,
    events from the times written in the 화면 사건 cell ('N초마다' repeats), sfx from the SFX cell's words. The check then says what the writer still owes."""
    import re
    rows = [[c.strip() for c in l.strip().strip('|').split('|')] for l in md.splitlines() if re.match(r'\|\s*\d+(\.\d+)?\s*[–-]', l)]
    steps = _plan_steps(plan); beats = []; prev = None
    for cells in rows:
        t0, t1 = map(float, re.split('[–-]', cells[0])[:2]); shot, what, cap, sfx, flinch = (cells + [''] * 6)[1:6]
        mid = (t0 + t1) / 2; step = next((s for s in steps if s[1] <= mid < s[2]), steps[-1])
        if re.search('이어|같은 카메라', shot) and prev: cam = dict(prev['camera'])
        else:
            pct = re.search(r'(\d+(?:\.\d+)?)\s*%', shot)
            move = 'pull' if re.search('후퇴|빠지|pull', shot) else 'push' if re.search('푸시|직진|push|수렴', shot) else 'tilt' if re.search('아래로|위로', shot) else 'hold'
            direction = dict(pull='out', push='in', tilt='down' if '아래' in shot else 'up', hold='none')[move]
            cam = dict(move=move, direction=direction, amount=round(float(pct[1]) / 10, 2) if pct else 0., speed='slow' if move != 'hold' else 'none')
        times = [t for t in _secs(what) if t0 <= t <= t1]
        every = re.search(r'(\d+(?:\.\d+)?)\s*초마다', what)
        if every: times += [round(t0 + k * float(every[1]), 2) for k in range(1, int((t1 - t0) / float(every[1])) + 1) if t0 + k * float(every[1]) < t1]
        if not prev or _view(prev) != step[3] or t0 == 0: times.append(t0)      # a new shot (or the opening) is itself on screen at its first frame
        events = [dict(t=t, what=what[:80]) for t in sorted(set(times))]
        cues = []
        if sfx and not sfx.startswith('없음'):
            kind = next((k for k, words in SFX_WORDS if any(w in sfx.lower() for w in words)), None)
            count = int(re.search(r'(\d+)\s*회', sfx)[1]) if re.search(r'(\d+)\s*회', sfx) else 1
            at = [t for t in _secs(sfx) if t0 <= t <= t1] or [e['t'] for e in events if e['t'] > t0][:count] or [t0]
            cues = [dict(cue=re.split(r'[\s(]', sfx)[0], kind=kind or sfx[:20], at=t) for t in at[:count]]
        b = dict(t0=t0, t1=t1, view=step[3], step=step[0], camera=cam, events=events, caption=[c.replace('**', '').strip() for c in cap.split('/') if c.strip()],
                 sfx=cues, flinch=bool(flinch) and not flinch.startswith('보상'))
        if flinch.startswith('보상'): b.update(payoff=flinch.split(':', 1)[-1].strip(), loops_back='루프' in what or '0초' in shot)
        beats.append(b); prev = b
    seen = md.split('알아보기', 1)[-1].split('\n## ', 1)[0]
    landmarks = [l.lstrip('- ').strip() for l in seen.splitlines() if l.strip().startswith('-')][:3]
    title = re.sub(r'\s*#\S+', '', plan.get('title', '')).strip()
    return dict(title_question=title, length_s=steps[-1][2] if steps else 0, landmarks=landmarks, beats=beats, source='conti document')


if __name__ == '__main__':
    import sys
    if len(sys.argv) != 5 or sys.argv[1] != 'from-conti': sys.exit('usage: storyboard.py from-conti CONTI.md PLAN.json WORK')
    work = Path(sys.argv[4]); work.mkdir(parents=True, exist_ok=True)
    plan = json.loads(Path(sys.argv[3]).read_text()); sb = from_conti(Path(sys.argv[2]).read_text(), plan)
    (work / 'storyboard.json').write_text(json.dumps(sb, ensure_ascii=False, indent=1)); (work / 'plan.json').write_text(json.dumps(plan, ensure_ascii=False, indent=1))
    found = storyboard_problems(sb, plan)
    print(json.dumps(dict(storyboard=str(work / 'storyboard.json'), problems=found), ensure_ascii=False, indent=1)); sys.exit(2 if found else 0)
