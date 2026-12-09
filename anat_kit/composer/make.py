"""Compose a plan into a movie and judge it against the approved bar. No code changes per topic: the plan is the only input.

    python anat_kit/composer/make.py PLAN.json --work DIR [--draft] [--check]
    python anat_kit/composer/make.py --conti-check DIR | PLAN.json --work DIR --storyboard | --veto DIR --stage conti --notes "..."   (stages: storyboard.py)

--check stops after validation. A plan the library cannot make is refused with every reason (exit 2) before any geometry
is built. --draft renders 270 x 480 plates (it misses the bar on size and detail only); without it the plates are 1080 x 1920.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import proc
PY = sys.executable
BLENDER = os.environ.get('BLENDER', '/Applications/Blender.app/Contents/MacOS/Blender')


CHUNK = 150      # frames per Blender session when rendering plates


FLOW_PARTS = 2       # at most two mesh workers (owner, 9 Dec, after the 07:07 kernel panic); with the skin cropped to the camera's box one worker peaks ~2.6 GB


def flow_ranges(n):
    """Scene-frame ranges the per-frame mesh programs split the film into: the n film frames and the 30 pre-roll frames after them, in FLOW_PARTS parts run side by side (a 30 s film: 0-93, 93-186, ... 837-930)."""
    total = n + 30
    step = -(-total // FLOW_PARTS); edges = [min(i * step, total) for i in range(FLOW_PARTS + 1)]
    return list(zip(edges, edges[1:]))


def review_audio(movie, dest):
    """Master the encoded AAC in the film's two-channel loudness layout.

    The review copy folds the mix to a common signal for efficient low-rate
    stereo coding; measure after encoding because AAC changes its peaks.
    """
    import numpy as np
    sys.path.insert(0, str(HERE.parent / 'gates'))
    from approved_bar import sound
    pcm = proc.run(['ffmpeg', '-v', 'error', '-i', str(movie), '-vn', '-ac', '1', '-ar', '22050', '-f', 'f32le', 'pipe:1'], timeout=proc.TIMEOUT['ffmpeg'], capture=True).stdout
    original = np.frombuffer(pcm, dtype='<f4')
    gain, ceiling = 1., 10 ** (-6. / 20)      # headroom for low-rate AAC reconstruction peaks
    for _ in range(30):      # a mix of short loud contacts over quiet music needs more turns than a dense one did: 12 left it at -14.27 LUFS (brain-implant run 19)
        limited = (ceiling * np.tanh(original * gain / ceiling)).astype('<f4')
        proc.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', '22050', '-ac', '1', '-i', 'pipe:0',
                        '-af', 'pan=stereo|c0=c0|c1=c0', '-c:a', 'aac', '-b:a', '16k', str(dest)], input=limited.tobytes(), timeout=proc.TIMEOUT['ffmpeg'])
        measured = sound(dest)
        if measured is None: raise RuntimeError('could not measure the review audio')
        error = -14. - measured['lufs']
        if abs(error) <= .05 and measured['true_peak'] <= -1.5: return measured
        gain *= 10 ** (error / 20)
        if measured['true_peak'] > -1.5: ceiling *= 10 ** ((-1.7 - measured['true_peak']) / 20)
    raise RuntimeError(f'review audio did not meet loudness/peak limits: {measured}')


def glitches(mean):
    """Plates to render again, from the films's plates as small greys (n, h, w): a run of at most 40 frames that jumps away and back (the frames either side of it agree, allowing
    for the camera's own drift over the run), or a run in which a block of the picture has gone black that the frames either side of it do not have (a surface lost by
    the GPU: the carpal draft's f416-449, a black block over a third of the section, 1 Dec 2026, which the first test missed because the camera drifted over its 34 frames)."""
    import numpy as np
    n = len(mean)
    step = np.abs(np.diff(mean, axis=0)).mean((1, 2)); med = float(np.median(step)); limit = 4 * med + 2
    jumps = [i + 1 for i in range(n - 1) if step[i] > limit]
    redo = []
    for a, b in zip(jumps, jumps[1:]):
        if b - a <= 40 and np.abs(mean[a - 1] - mean[min(b, n - 1)]).mean() < limit + 1.5 * med * (b - a): redo += range(a, b)       # out and back: a glitch, not a change of view
    dark = (mean < 5).mean((1, 2))
    rise = [i + 1 for i in range(n - 1) if dark[i + 1] - dark[i] > .04]
    for a in rise:
        b = next((j for j in range(a + 1, min(n, a + CHUNK + 1)) if dark[j] < dark[a] - .03), None)      # as long as one Blender session (f360-449 of the carpal draft: 90 frames)
        if b is not None and dark[b] - dark[a - 1] < .02: redo += range(a, b)       # black that comes and goes with no change of view
    return sorted(set(redo))


def persistent(flagged, first, again):
    """Of the plates still flagged after they were rendered again, those that are a render fault and not the picture: a frame that comes out the same twice (a dab that goes in and out,
    a swab sweeping through the shot) is what the scene shows; a GPU fault does not repeat, so a frame that differs from its first render, or that is dark in part, still counts.
    first, again: small greys (n, h, w), the plates before and after the repair. Found on the fishhook film, 7 Dec 2026: f702-789 (the swab's dabs) were rendered three times and refused each time."""
    import numpy as np
    return [f for f in flagged if np.abs(again[f] - first[f]).mean() > 1.0 or (again[f] < 5).mean() > .02]


def sparse_windows(starts, dissolves, N):
    spans = [(0, 6), (N - 26, N)]
    spans += [(max(0, a - 3), min(N, b + 3)) for a, b in dissolves]
    spans += [(max(0, s - 4), s + 4) for s in starts[1:]]
    spans += [(f, f + 8) for f in range(75, N - 30, 75)]
    # judge_window reports a frame only with two rows either side in the window, so the frames meant are covered with four pictures before and three after
    spans = sorted((max(0, a - 4), min(N, b + 3)) for a, b in spans); merged = []
    for a, b in spans:
        if merged and a <= merged[-1][1]: merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else: merged.append((a, b))
    return merged


def drop_stale_plates(cache, plan):
    """Delete the plates of the shots whose content changed since they were rendered, and all of them when the film's surroundings or grade changed: a fix to one shot costs that shot (and the shots after it, which build on it).

    cache/plates_state.json holds what the plates in the cache were rendered from: the digest of tune.json and grade.json and cachekeys.step_keys. No record means unknown: all go.
    """
    from cachekeys import step_keys
    digest = lambda name: hashlib.sha256((cache / name).read_bytes()).hexdigest() if (cache / name).exists() else ''
    now = dict(tune=digest('tune.json'), grade=digest('grade.json'), steps=step_keys(plan), frames=[s['frames'] for s in plan['steps']])
    record = cache / 'plates_state.json'
    old = json.loads(record.read_text()) if record.exists() else None
    folders = [cache / d for d in ('draft', 'draft_alt', 'final', 'final_alt')]
    if not old or old['tune'] != now['tune'] or old['grade'] != now['grade']:
        for d in folders: shutil.rmtree(d, ignore_errors=True)
    else:
        starts = [sum(now['frames'][:i]) for i in range(len(now['frames']))] + [sum(now['frames'])]
        n = starts[-1]
        changed = [i for i in range(len(now['steps'])) if i >= len(old['steps']) or old['steps'][i] != now['steps'][i]]
        for i in changed:
            span = range(starts[i], starts[i + 1])
            incoming = list(range(max(0, starts[i] - 32), starts[i])) + (list(range(n - 20, n - 2)) if i == 0 else [])      # the dissolve or wipe into this shot, and the loop seam into the first
            for d, frames in ((cache / 'draft', span), (cache / 'final', span), (cache / 'draft_alt', incoming), (cache / 'final_alt', incoming)):
                for f in frames: (d / f'{f:04d}.png').unlink(missing_ok=True)
        if len(old['steps']) > len(now['steps']) or old['frames'] and sum(old['frames']) != n:
            for d in folders: shutil.rmtree(d, ignore_errors=True)
    record.write_text(json.dumps(now))


def incoming_is_checked(timeline):
    """Every film with a dissolve has its incoming plates checked for a surface lost by the GPU, not only films with wipes."""
    return bool(getattr(timeline, 'dissolves', []))


def transition_glitches(plates, after):
    """A wipe's incoming plates, including a black run lasting its entire span.

    The incoming shot's first main plate supplies the reference that is absent
    from an alternate-only range. Continuous edits must not hide GPU failures.
    """
    dark = (plates < 5).mean((1, 2))
    reference = float((after < 5).mean())
    return sorted(set(glitches(plates)) | set((dark > reference + .04).nonzero()[0].tolist()))


# What each subject kind runs: the code its per-frame meshes rest on, the program that makes them, and the scene builder.
PIPES = {
    'tube_into_body': dict(code=('state.py', 'geometry.py', 'organs.py'), geometry='geometry.py', flow='flow', build='build.py', frames=('contents*.npz', 'surge*.npz', 'sphincter*.npz')),
    'part_set': dict(code=('state.py', 'pstate.py', 'parts.py', '../warehouse/primitives.py'), geometry='parts.py', flow='dynamic', build='build_parts.py', frames=('act*.npz', 'hero*.npz')),
    # The approved ingrown-toenail master as parts (warehouse/fieldkit): no per-frame meshes, the scene file holds the geometry and render_field.py poses it, so nothing sits between the plan and the scene.
    'operative_field': dict(code=('state.py', 'fstate.py'), geometry=None, flow=None, build='build_field.py', frames=(),
                            scene_code=tuple('../warehouse/fieldkit/' + n for n in ('geo.py', 'shading.py', 'meshes.py', 'tools.py', 'rig.py', 'finger.py', 'finger_meshes.py', 'nailbed.py', 'palm.py', 'palm_meshes.py', 'palm_shading.py',
                                                                                         'hand.py', 'hand_geo.py', 'hand_base.json', 'wrist.py', 'wrist_build.py', 'wrist_shading.py'))),
}


# What each program is, for its time limit and for the stage a failure is reported under.
STAGE_OF = (('sparse.py', 'sparse', 'render_chunk'), ('render.py', 'render', 'render_chunk'), ('probe.py', 'probe', 'probe'), ('tagpass.py', 'tags', 'blender_scene'), ('audio.py', 'audio', 'ffmpeg'), ('compose.py', 'compose', 'render_chunk'),
            ('build', 'scene', 'blender_scene'), ('geometry.py', 'geometry', 'geometry'), ('parts.py', 'geometry', 'geometry'), ('organs', 'geometry', 'geometry'))
STAGES, WHERE = {}, [None]      # seconds spent per stage in this make() call, and the stage that is running


def stage_of(cmd):
    text = ' '.join(map(str, cmd))
    return next(((name, limit) for key, name, limit in STAGE_OF if key in text), ('other', 'blender_scene'))


def timeout_of(cmd, limit):
    """The stage's fixed limit; a 1080 render's follows its frame count (`--only` frames, else the a..b range after `--`)."""
    c = list(map(str, cmd))
    if limit != 'render_chunk' or 'render.py' not in ' '.join(c) or '--res' not in c: return proc.TIMEOUT[limit]
    if '--only' in c: frames = len([t for t in c[c.index('--only') + 1:] if not t.startswith('--')])
    else: a, b = c[c.index('--') + 1:c.index('--') + 3]; frames = int(b) - int(a)
    return proc.render_timeout(frames, c[c.index('--res') + 1])


def run(cmd, env, log):
    name, limit = stage_of(cmd); WHERE[0] = name; began = time.monotonic()
    try:
        with log.open('a') as out:
            out.write('\n$ ' + ' '.join(map(str, cmd)) + '\n'); out.flush()
            proc.run(cmd, timeout=timeout_of(cmd, limit), env=env, stdout=out, stderr=subprocess.STDOUT)
    finally:
        STAGES[name] = round(STAGES.get(name, 0) + time.monotonic() - began, 1)


def refuse(plan):
    # One input contract at every entry point; render never needs a network lookup.
    sys.path.insert(0, str(HERE.parents[1] / 'planner'))
    from plan import problems
    return problems(plan, online=False)


# CEO ruling #1592 M4: the episode packet every run starts from, and the owner's approval of a draft before any final.
PACKET_FIELDS = ('purpose', 'destination', 'language', 'fixed.characters', 'fixed.art_style', 'fixed.narration', 'changing')


def packet_misses(work):
    """The packet fields WORK/packet.json leaves empty (day.py writes it); every field when the file is missing."""
    f = Path(work) / 'packet.json'
    packet = json.loads(f.read_text()) if f.exists() else {}
    def value(key):
        v = packet
        for part in key.split('.'): v = v.get(part) if isinstance(v, dict) else None
        return v
    return [k for k in PACKET_FIELDS if value(k) in (None, '', [], {})]


def final_approved(work):
    """None when the owner approved this work's draft: WORK/owner_approval.json whose draft_sha256 is the current draft_send.mp4 or draft.mp4, or the ledger's standing `approved` row for this work. Else the refusal."""
    work = Path(work).resolve()
    record = work / 'owner_approval.json'
    if record.exists():
        note = json.loads(record.read_text())
        drafts = {hashlib.sha256((work / n).read_bytes()).hexdigest() for n in ('draft_send.mp4', 'draft.mp4') if (work / n).exists()}
        if note.get('approved_by') and note.get('draft_sha256') in drafts: return None
    try:
        sys.path.insert(0, str(HERE.parent / 'factory')); import day
        mine = [r for r in day.rows() if r.get('work') and Path(r['work']).resolve() == work and r.get('date')]
        if mine and day.approval_of(mine[-1]['date']): return None
    except Exception: pass
    return (f'no owner approval of a draft for {work}: create {record} with {{"draft_sha256": sha256 of draft_send.mp4 or draft.mp4, '
            '"approved_by": "원일", "at": ..., "note": ...}, or record the verdict with `day.py verdict DATE approved`')


def plan_values_to_probe(cache, plan):
    """tune: the plan fixes the surroundings (backdrop, world, lights) and the camera travel instead of letting the probe solve them; grade: the plan's own
    finish (the fishhook's, say), measured with and kept. A probe made with other values says nothing about these (9 Dec: three tune edits read back one stale probe)."""
    for name in ('tune', 'grade'):
        if not plan.get(name): continue
        text = json.dumps(plan[name]); f = cache / f'{name}.json'
        if not f.exists() or f.read_text() != text:
            (cache / 'probe.json').unlink(missing_ok=True); shutil.rmtree(cache / 'probe', ignore_errors=True); f.write_text(text)


def storyboard_stage(cache, env, log, work):
    """Stage 2 on the film's own scene: a keyframe per beat (270 px, 2 samples) and the animatic (136 px, 1 sample, every 5th frame), checked and, when clean, approved."""
    import storyboard
    want = json.loads(subprocess.run([PY, HERE / 'boards.py', 'frames'], env=env, capture_output=True, text=True, check=True, timeout=proc.TIMEOUT['check']).stdout.strip().splitlines()[-1])
    def plates(folder, frames, res, spp):
        for k in range(0, len(frames), CHUNK):
            run([BLENDER, '--factory-startup', '-b', cache / 'scene.blend', '--python-exit-code', '1', '-P', HERE / 'render.py', '--', 0, max(frames) + 1, '--res', res, '--spp', spp, '--skip', '--fast',
                 '--nodof', '--out', cache / folder, '--only', *frames[k:k + CHUNK]], env, log)
    # first the cheap look: the animatic cut into per-shot previews with the film's mix, camera and subject motion judged apart; a miss stops here, before any keyframe
    plates('animatic', want['animatic'], '136', '1')
    if not (cache / 'audio.m4a').exists(): run([PY, HERE / 'audio.py'], env, log)
    run([PY, HERE / 'boards.py', 'motion'], env, log)
    motion = json.loads((work / 'storyboard_motion.json').read_text())
    if motion['misses']:
        storyboard.send_back(work, 'conti', motion['misses'])      # camera and pacing are written in the conti
        return dict(stopped='motion', previews=str(work / 'preview'), misses=motion['misses'], camera=motion['camera'], **{'pass': False})
    plates('keyframes', want['keyframes'], '270', '2')
    run([PY, HERE / 'boards.py', 'check'], env, log)
    checks = json.loads((work / 'storyboard_checks.json').read_text())
    misses = storyboard.approve_storyboard(work, checks)
    if misses: storyboard.send_back(work, 'storyboard', misses)
    return dict(sheet=str(work / storyboard.SHEET), animatic=str(work / 'animatic.mp4'), misses=misses, measured=checks.get('measured'), **{'pass': not misses})


def make(plan_path, work, draft, force=False, spp=None, log_to=print, boards=False, override=None):
    """Compose a plan into a movie and judge it. Holds the machine's render lock (runs queue) and reports seconds per stage ('queued' is the wait for the lock).
    boards: stage 2 only (keyframes and animatic, approved automatically when their checks pass). override: a typed reason that lets a draft start
    without the automatic conti/storyboard approvals; it is logged in make.log, the traveler and the findings."""
    import storyboard
    plan_name = Path(plan_path).parent.name; stage = 'storyboard' if boards else 'draft' if draft else 'final'
    try: storyboard.stage_start(work, stage)
    except OSError as missed: log_to(f'traveler not written: {missed}')      # an unwritable work directory fails below, reported by stage
    with proc.render_lock(f'make {plan_name}', log_to) as waited:
        STAGES.clear(); WHERE[0] = None; started = time.monotonic()
        try:
            result = _make(plan_path, work, draft, force, spp, boards=boards, override=override)
        except proc.Timeout as slow:
            result = dict(blocked=f'timeout after {slow.timeout:g} s in {WHERE[0]}', stage=WHERE[0], error='Timeout', **{'pass': False})
        except Exception as crash:
            result = dict(blocked=f'{type(crash).__name__}: {str(crash)[:300]}', stage=WHERE[0], error=type(crash).__name__, **{'pass': False})
    result['stages'] = dict(STAGES, queued=waited, other_seconds=round(time.monotonic() - started - sum(STAGES.values()), 1))
    try: record_findings(result, Path(work))
    except Exception as missed: log_to(f'findings not recorded: {missed}')
    reasons = result.get('refused') or result.get('misses') or ([result['blocked']] if result.get('blocked') else [])
    try: storyboard.stage_end(work, stage, 'pass' if result['pass'] else 'refused' if result.get('refused') else 'fail', reasons)
    except OSError as missed: log_to(f'traveler not written: {missed}')
    if not result['pass'] and not result.get('refused') and result.get('misses') and stage != 'storyboard':
        result['sent_back_to'] = storyboard.route(work, result['misses'])      # a defect goes back only to the stage that owns it
    return result


def record_findings(result, work):
    """Every bar, probe and delivery miss and every tool failure of this run becomes a finding in the improvement log, with the movie as evidence."""
    from improvement_log import append, digest, finding
    import tempfile
    if not work.is_dir() or Path(tempfile.gettempdir()).resolve() in work.resolve().parents: return      # a test's scratch run is not a film
    if result.get('refused'): return          # a refused plan is fixed by its author before anything is made; make.py --lint reports it
    movie = next((Path(m) for m in (result.get('send'), result.get('movie')) if m and Path(m).is_file()), None)
    media = dict(media=str(movie), media_sha256=digest(movie)) if movie else {}
    rows = [finding(work.name, 'gate', m, 'blocking', 'episode', f'make {work.name}', folder=str(work), **media) for m in result.get('misses', [])]
    if result.get('blocked'):
        tool = result.get('error') is not None
        text = f"tool: {result.get('stage') or 'make'} {result['error']}" if tool else str(result['blocked'])[:300]
        rows.append(finding(work.name, 'tool' if tool else 'gate', text, 'blocking', 'episode', f"make {work.name}: {str(result['blocked'])[:200]}", folder=str(work), log=result.get('log'), **media))
    append(rows)


def _make(plan_path, work, draft, force=False, spp=None, boards=False, override=None):
    sys.path.insert(0, str(HERE))
    from state import film_frames
    started = time.time()
    plan = json.loads(Path(plan_path).read_text())
    if spp is not None and spp < 1: raise ValueError('samples per pixel must be positive')
    found = refuse(plan)
    if found: return dict(refused=found, **{'pass': False})
    empty = packet_misses(work)
    if empty: return dict(refused=[f'episode packet {work / "packet.json"} has empty fields: {", ".join(empty)}'], **{'pass': False})
    import storyboard
    missing = storyboard.gate(work, plan, 'storyboard' if boards else 'draft' if draft else 'final')
    if missing and override and str(override).strip() and not boards:
        line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} OVERRIDE of the conti/storyboard approvals by a typed reason: {override} | skipped: {'; '.join(missing)}"
        with (Path(work) / 'make.log').open('a') as f: f.write(line + '\n')
        storyboard.event(work, 'override', reason=str(override), skipped=missing); storyboard.record(work, [line], 'override')
    elif missing: return dict(refused=missing, **{'pass': False})
    if not draft:
        unapproved = final_approved(work)
        if unapproved: return dict(refused=[unapproved], **{'pass': False})
        import dispatch
        fixed = dispatch.recipe_misses(work, plan)      # after the owner's approval the cuts, timing and mix are those of the approved draft
        if fixed: return dict(refused=fixed, **{'pass': False})
    work.mkdir(parents=True, exist_ok=True); cache = work / 'cache'; cache.mkdir(exist_ok=True)
    (work / 'plan.json').write_text(json.dumps(plan, ensure_ascii=False, indent=1))
    env = dict(os.environ, COMPOSER_WORK=str(work), COMPOSER_PLAN=str(work / 'plan.json'), COMPOSER_PLATES='draft' if draft else 'final')
    log = work / 'make.log'
    # The subject's meshes are kept across plans; everything that depends on the plan's timing is rebuilt when the plan changes.
    kind = plan['subject']['kind']; pipe = PIPES[kind]
    field = kind == 'operative_field'
    if field:
        subject = hashlib.sha256(json.dumps(plan['subject'], sort_keys=True).encode()).hexdigest()
    elif kind == 'part_set':
        import parts
        subject = hashlib.sha256(json.dumps([plan['subject'], parts.record(plan)['files']], sort_keys=True).encode()).hexdigest()
    else:
        import organs
        subject = hashlib.sha256(json.dumps(organs.subject(plan), sort_keys=True).encode()).hexdigest()
    # Three stamps, each resting on the one before: per-frame meshes, the scene file, the plates. A change is paid for from where it lands.
    # The plates also rest on the render settings, so a draft, a final and a different sample count never share plates.
    from cachekeys import stamps as cache_stamps
    stamps = cache_stamps(plan, HERE, pipe, render=dict(width=270 if draft else 1080, spp=spp or (2 if draft else 24), fast=draft))
    if (cache / 'subject.sha').exists() and (cache / 'subject.sha').read_text() != subject: shutil.rmtree(cache); cache.mkdir()
    (cache / 'subject.sha').write_text(subject)
    stale = lambda name: not (cache / f'{name}.sha').exists() or (cache / f'{name}.sha').read_text() != stamps[name]
    if stale('geometry'):
        for pattern in ((), pipe['frames'])[kind != 'part_set']:      # a part set's action meshes are kept or dropped one action at a time by parts.static (act*.key)
            for p in cache.glob(pattern): p.unlink()
        (cache / 'FLOW_DONE').unlink(missing_ok=True)
        if kind == 'part_set': (cache / 'STATIC_DONE').unlink(missing_ok=True)      # which parts are kept as fields depends on the plan's actions; the surroundings do not and stay
    if stale('audio'):
        (cache / 'audio.m4a').unlink(missing_ok=True)
        (work / 'audio_metrics.json').unlink(missing_ok=True)
    kept_tune = False
    if stale('scene'):
        # The same code with another picture (an edited step): the surroundings and grade found for this film still stand, so the plates of the shots that did not change stay valid (step_keys below).
        kept_tune = not stale('plates') and (cache / 'tune.json').exists() and (cache / 'grade.json').exists()
        for p in (cache / 'scene.blend', cache / 'instruments.json', cache / 'blood.json', cache / 'audio.m4a', cache / 'probe.json', cache / 'sparse.json') + (() if kept_tune else (cache / 'tune.json', cache / 'grade.json')): p.unlink(missing_ok=True)
        shutil.rmtree(cache / 'probe', ignore_errors=True)
    if stale('plates'):
        for d in ('draft', 'draft_alt', 'final', 'final_alt'): shutil.rmtree(cache / d, ignore_errors=True)
        (cache / 'audio.m4a').unlink(missing_ok=True)      # the cues come from the clock the plates run on
        (cache / 'probe.json').unlink(missing_ok=True); (cache / 'sparse.json').unlink(missing_ok=True); (cache / 'plates_state.json').unlink(missing_ok=True)
        shutil.rmtree(cache / 'probe', ignore_errors=True)      # pose/light code also changes what the probe sees
    for name in stamps: (cache / f'{name}.sha').write_text(stamps[name])
    (cache / 'timing.sha').unlink(missing_ok=True)
    try:
        if field: (cache / 'landmarks.json').write_text('{}'); jumped = []
        if kind not in ('part_set', 'operative_field') and not (cache / 'landmarks.json').exists(): run([PY, '-c', 'import json, paths, organs; organs.landmarks(json.loads(paths.PLAN.read_text()))'], dict(env, PYTHONPATH=str(HERE)), log)
        if not field and not (cache / 'STATIC_DONE').exists(): run([PY, HERE / pipe['geometry'], 'static'], env, log)
        if not field and not (cache / 'FLOW_DONE').exists():
            WHERE[0] = 'geometry'; began = time.monotonic()
            try:
                with log.open('a') as out: proc.run_all([[PY, HERE / pipe['geometry'], pipe['flow'], a, b] for a, b in flow_ranges(film_frames(plan))], timeout=proc.TIMEOUT['geometry'], env=env, stdout=out)
            finally: STAGES['geometry'] = round(STAGES.get('geometry', 0) + time.monotonic() - began, 1)
            (cache / 'FLOW_DONE').write_text('ok')
        # Before any plate: a mesh that jumps between two frames is found here in seconds, not after the render (meshcheck.py).
        import meshcheck
        import state
        if not field:      # an operative field has no per-frame meshes to compare: its surfaces are one mesh with shape keys, continuous by construction
            timeline = state.State(plan, json.loads((cache / 'landmarks.json').read_text()))      # the plan's own boundaries, from this plan: the environment of this process does not name it
            jumped = meshcheck.check(cache, declared=sorted(set(timeline.starts) | set(timeline.ends) | {f for a, b in timeline.dissolves for f in (a, b)} | meshcheck.cracks(timeline)), n=timeline.N)
        (cache / 'meshcheck.json').write_text(json.dumps(jumped))
        if jumped and not force:
            return dict(blocked='meshcheck', misses=[f"{j['mesh']} jumps at f{j['frame']} ({j['what']} {j['step']} against {j['around']} around it)" for j in jumped], **{'pass': False})
        if not (cache / 'scene.blend').exists(): run(['nice', '-n', '10', BLENDER, '-b', '--factory-startup', '--python-exit-code', '1', '-P', HERE / pipe['build']], env, log)
        if kind == 'part_set':
            # No procedure without its tool: every tooled action must have its instrument's mesh in the scene (owner's bar: a steel rod or an empty hand is refused).
            import pstate
            tooled = state.State(plan, json.loads((cache / 'landmarks.json').read_text())).actions
            drawn = json.loads((cache / 'instruments.json').read_text()) if (cache / 'instruments.json').exists() else {}
            absent = pstate.missing_instruments(tooled, drawn)
            if absent: return dict(blocked='instruments', misses=absent, **{'pass': False})
        # Sample plates first: the probe sets the surroundings and the tone so light and contrast land inside the bar, and says in two minutes
        # whether the film moves enough. A film the probe finds too still is not rendered (force=True renders it anyway).
        plan_values_to_probe(cache, plan)
        # A film that has been probed keeps the surroundings and grade it was probed with (the probe's solve is a feedback loop: a small change of the picture moved gamma 1.06 -> 0.83 on the brain-implant film), so a master is the draft's film.
        kept_tune = (cache / 'tune.json').exists() and (cache / 'grade.json').exists()
        if not (cache / 'probe.json').exists(): run([PY, HERE / 'probe.py'] + (['--keep-grade'] if plan.get('grade') or kept_tune else []), env, log)
        if boards: return storyboard_stage(cache, env, log, work)
        if kept_tune and not plan.get('tune') and json.loads((cache / 'probe.json').read_text())['misses'] and not force:      # never the plan's own values: solving again threw them away (9 Dec)      # the kept surroundings do not suit the edited film: solve them again, once (the plates then follow the new grade)
            for p in (cache / 'tune.json', cache / 'grade.json', cache / 'probe.json'): p.unlink(missing_ok=True)
            shutil.rmtree(cache / 'probe', ignore_errors=True); kept_tune = False
            run([PY, HERE / 'probe.py'] + (['--keep-grade'] if plan.get('grade') else []), env, log)
        probe = json.loads((cache / 'probe.json').read_text())
        if probe['misses'] and not force:
            return dict(blocked='probe', probe=probe['graded'], misses=probe['misses'], **{'pass': False})
        drop_stale_plates(cache, plan)      # before anything reads a plate: the sparse pass below and the full render both work on plates that match the plan
        # Before the full draft: the frames around every event, boundary and the loop seam, rendered into the same cache and judged by the bar's discontinuity checks.
        if draft:
            if not (cache / 'sparse.json').exists(): run([PY, HERE / 'sparse.py'], env, log)
            found = json.loads((cache / 'sparse.json').read_text())['findings']
            if found and not force: return dict(blocked='sparse', misses=found, **{'pass': False})
        name, res, default_spp = ('draft', '270', 2) if draft else ('final', '1080', 24)
        spp = str(spp or default_spp)
        rendering = time.time()
        chunk = CHUNK
        if field:      # a field's timeline may ask for shorter Blender sessions (the whole-hand release: long runs of section frames went black on the GPU after 60-120 frames)
            import importlib, fstate
            chunk = getattr(importlib.import_module(fstate.KITS[plan['subject']['field']]['timeline']), 'RENDER_CHUNK', CHUNK)
        import state
        n = film_frames(plan)
        timeline = state.State(plan, json.loads((cache / 'landmarks.json').read_text()))
        alt_frames = [f for a, b in timeline.dissolves for f in range(a, b)]
        dissolve_frames = len(alt_frames)
        for alt in (False, True):
            out = cache / (name + ('_alt' if alt else ''))
            if len(list(out.glob('[0-9]*.png'))) >= (dissolve_frames if alt else n): continue
            # Bound incoming transition sessions too: four wipes plus the loop
            # exceed the whole-hand kit's bounded GPU session length.
            batches = [(a, min(a + chunk, n), []) for a in range(0, n, chunk)]
            if alt:
                groups = [alt_frames[k:k + chunk] for k in range(0, len(alt_frames), chunk)]
                batches = [(g[0], g[-1] + 1, ['--only', *g]) for g in groups]
            for a, b, selected in batches:
                run([BLENDER, '--factory-startup', '-b', cache / 'scene.blend', '--python-exit-code', '1', '-P', HERE / 'render.py', '--', a, b, '--res', res, '--spp', spp, '--skip', '--out', out, *selected]
                    + (['--alt'] if alt else []) + (['--fast'] if draft else []), env, log)
        # A long GPU session now and then returns a run of plates with a surface gone black (reflux draft, 29 Nov: 852-864). A plate far from
        # the frames either side of its run, while those agree with each other, is rendered again in a fresh Blender.
        import numpy as np
        from PIL import Image
        base = cache / name
        mean = np.array([np.asarray(Image.open(base / f'{f:04d}.png').convert('L').resize((54, 96)), float) for f in range(n)])
        redo = glitches(mean)
        repair_chunk = min(40, chunk)
        if redo:
            first = mean.copy()
            for f in redo: (base / f'{f:04d}.png').unlink()
            for k in range(0, len(redo), repair_chunk):      # respect the kit's shorter safe session length during repair too
                run([BLENDER, '--factory-startup', '-b', cache / 'scene.blend', '--python-exit-code', '1', '-P', HERE / 'render.py', '--', 0, n, '--res', res, '--spp', spp, '--skip', '--out', base, '--only', *redo[k:k + repair_chunk]]
                    + (['--fast'] if draft else []), env, log)
            checked = np.array([np.asarray(Image.open(base / f'{f:04d}.png').convert('L').resize((54, 96)), float) for f in range(n)])
            left = persistent(glitches(checked), first, checked)
            if left:
                return dict(blocked='render glitches remain after repair', frames=left, **{'pass': False})
        if incoming_is_checked(timeline):      # every film's incoming plates, not only a wipe's: the gallbladder draft's loop dissolve (f880-897) carried a laparoscope rendered black, 7 Dec 2026
            incoming = cache / (name + '_alt')
            def bad_incoming():
                found = []
                for a, b in timeline.dissolves:
                    samples = np.array([np.asarray(Image.open(incoming / f'{f:04d}.png').convert('L').resize((54, 96)), float) for f in range(a, b)])
                    after = np.asarray(Image.open(base / f'{b:04d}.png').convert('L').resize((54, 96)), float)
                    found += [a + i for i in transition_glitches(samples, after)]
                return found
            grey = lambda f: np.asarray(Image.open(incoming / f'{f:04d}.png').convert('L').resize((54, 96)), float)
            redo_alt = bad_incoming()
            first_alt = {f: grey(f) for f in redo_alt}
            for f in redo_alt: (incoming / f'{f:04d}.png').unlink()
            for k in range(0, len(redo_alt), repair_chunk):
                run([BLENDER, '--factory-startup', '-b', cache / 'scene.blend', '--python-exit-code', '1', '-P', HERE / 'render.py', '--', 0, n, '--res', res, '--spp', spp, '--skip', '--out', incoming, '--alt', '--only', *redo_alt[k:k + repair_chunk]]
                    + (['--fast'] if draft else []), env, log)
            left_alt = [f for f in bad_incoming() if f not in first_alt or np.abs(grey(f) - first_alt[f]).mean() > 1.0 or (grey(f) < 5).mean() > .02] if redo_alt else []      # as for the main plates: a plate that renders the same twice is the picture
            if left_alt:
                return dict(blocked='incoming transition glitches remain after repair', frames=left_alt, **{'pass': False})
        render_seconds = round(time.time() - rendering)
        # Blood on screen, measured from the scene's own material tags (tagpass.py), not from colour.
        if field: (cache / 'blood.json').write_text(json.dumps(dict(tagged=[], share=None, peak=None, frames={}, note='unmeasured: the blood of an operative field is a shader value of the skin, not a tagged body')))
        elif not (cache / 'blood.json').exists(): run([BLENDER, '--factory-startup', '-b', cache / 'scene.blend', '--python-exit-code', '1', '-P', HERE / 'tagpass.py', '--', cache / 'blood.json'], env, log)
        if not (cache / 'audio.m4a').exists(): run([PY, HERE / 'audio.py'], env, log)
        run([PY, HERE / 'compose.py', 'draft' if draft else 'final'], env, log)
    except proc.Timeout as slow:
        return dict(blocked=f'timeout after {slow.timeout:g} s in {WHERE[0]}', stage=WHERE[0], error='Timeout', log=str(log), tail=log.read_text()[-1500:], **{'pass': False})
    except subprocess.CalledProcessError as failed:
        return dict(blocked=' '.join(map(str, failed.cmd))[-200:], stage=WHERE[0], error='CalledProcessError', log=str(log), tail=log.read_text()[-1500:], **{'pass': False})
    sys.path.insert(0, str(HERE.parent / 'gates'))
    import approved_bar
    movie = work / ('draft.mp4' if draft else 'master.mp4')
    verdict = approved_bar.judge(movie, draft=draft)
    send = None
    if draft:
        # The copy that is sent for review: 270 x 480, small enough for any message limit (the judged draft is a 540-wide near-lossless file of 70 MB or more).
        send = work / 'draft_send.mp4'
        seconds = film_frames(plan) / 30
        # A CRF-only copy exceeded 2.8 MB at two minutes. Reserve room for audio and
        # the MP4 sample tables, then encode the video to an explicit two-pass budget.
        rate = max(18000, int(850000 * 8 / seconds) - 16000)
        preview_track = cache / 'review_audio.m4a'; review_audio(movie, preview_track)
        enc = ['ffmpeg', '-v', 'error', '-y', '-i', str(movie)]
        video = ['-vf', 'scale=270:480', '-c:v', 'libx264', '-b:v', str(rate), '-preset', 'slow', '-pix_fmt', 'yuv420p', '-passlogfile', str(cache / 'send-pass')]
        proc.run(enc + video + ['-pass', '1', '-an', '-f', 'null', os.devnull], timeout=proc.TIMEOUT['ffmpeg'])
        proc.run(enc + ['-i', str(preview_track)] + video + ['-pass', '2', '-map', '0:v:0', '-map', '1:a:0', '-c:a', 'copy', '-t', str(seconds), '-movflags', '+faststart', str(send)], timeout=proc.TIMEOUT['ffmpeg'])
        if send.stat().st_size >= 1000000:
            return dict(blocked='review copy exceeds 1 MB', bytes=send.stat().st_size, **{'pass': False})
    import deliver_check
    verdict['misses'] += [f'deliver: {m}' for m in deliver_check.check(send or movie)]      # the file the owner or the upload gets, checked as played (#1592 M5)
    import soundcheck
    verdict['misses'] += soundcheck.misses(json.loads((work / 'audio_metrics.json').read_text())['cues'], seconds=film_frames(plan) / 30)      # sound only for visible events, sparse, no recording on a metronome
    import blood
    tagged = json.loads((cache / 'blood.json').read_text())
    if not field: verdict['misses'] += blood.tag_misses(tagged)
    verdict['row'].update(blood_share=tagged['share'], blood_peak=tagged['peak'])
    out = dict(movie=str(movie), send=str(send) if send else None, bar=verdict['row'], misses=verdict['misses'], skipped_until_master=verdict.get('skipped', []), render_seconds=render_seconds, probe=probe['graded'], tune=probe.get('tune'), grade=probe['grade'],
               seconds=round(time.time() - started), **{'pass': not verdict['misses']})
    (work / 'bar.json').write_text(json.dumps(out, ensure_ascii=False, indent=1))
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('plan', type=Path, nargs='?'); ap.add_argument('--work', type=Path); ap.add_argument('--draft', action='store_true'); ap.add_argument('--check', action='store_true')
    ap.add_argument('--lint', action='store_true', help='every plan-level refusal at once (schema, timing, new_view, soundcheck, composer, packet) in seconds; nothing is made')
    ap.add_argument('--force', action='store_true', help='render even when the probe predicts a bar miss')
    ap.add_argument('--spp', type=int, help='samples per pixel; the final quality bar still applies in full')
    ap.add_argument('--conti-check', '--storyboard-check', dest='conti', type=Path, metavar='WORK', help='stage 1: check WORK/storyboard.json against WORK/plan.json in seconds and approve it automatically when it passes')
    ap.add_argument('--storyboard', action='store_true', help='stage 2: keyframes and animatic from the film\'s scene, checked and approved automatically')
    ap.add_argument('--veto', type=Path, metavar='WORK', help='send WORK back to --stage (conti or storyboard) with --notes; never blocks anything else')
    ap.add_argument('--stage', choices=['conti', 'storyboard']); ap.add_argument('--notes')
    ap.add_argument('--override', metavar='REASON', help='start a draft without the automatic approvals; the typed reason is logged')
    args = ap.parse_args()
    import storyboard
    if args.conti:
        work = args.conti.resolve(); found = storyboard.conti(work, json.loads((args.plan or work / 'plan.json').read_text()))
        print(json.dumps(dict(problems=found, approved=not found), ensure_ascii=False, indent=1)); sys.exit(2 if found else 0)
    if args.veto:
        if not args.stage or not (args.notes or '').strip(): ap.error('--veto needs --stage and --notes')
        storyboard.send_back(args.veto.resolve(), args.stage, [args.notes], who='veto'); print(f'{args.veto} sent back to {args.stage}'); sys.exit(0)
    if not args.plan or not args.work: ap.error('PLAN and --work are required')
    if args.check or args.lint:
        found = refuse(json.loads(args.plan.read_text())) + [f'packet: {k} is empty' for k in packet_misses(args.work.resolve())]
        print(json.dumps(dict(refused=found), ensure_ascii=False, indent=1)); sys.exit(2 if found else 0)
    result = make(args.plan, args.work.resolve(), args.draft or args.storyboard, args.force, args.spp, boards=args.storyboard, override=args.override)
    print(json.dumps({k: v for k, v in result.items() if k != 'bar'}, ensure_ascii=False, indent=1))
    sys.exit(2 if result.get('refused') else 0 if result['pass'] else 1)
