"""Compose a plan into a movie and judge it against the approved bar. No code changes per topic: the plan is the only input.

    python anat_kit/composer/make.py PLAN.json --work DIR [--draft] [--check]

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
PY = sys.executable
BLENDER = os.environ.get('BLENDER', '/Applications/Blender.app/Contents/MacOS/Blender')


CHUNK = 150      # frames per Blender session when rendering plates


def flow_ranges(n):
    """Scene-frame ranges the per-frame mesh programs split the film into: the n film frames and the 30 pre-roll frames after them, in four parts (a 30 s film: 0-233, 233-466, 466-699, 699-930)."""
    total = n + 30
    step = -(-total // 4); edges = [min(i * step, total) for i in range(5)]
    return list(zip(edges, edges[1:]))


# What each subject kind runs: the code its per-frame meshes rest on, the program that makes them, and the scene builder.
PIPES = {
    'tube_into_body': dict(code=('state.py', 'geometry.py', 'organs.py'), geometry='geometry.py', flow='flow', build='build.py', frames=('contents*.npz', 'surge*.npz', 'sphincter*.npz')),
    'part_set': dict(code=('state.py', 'pstate.py', 'parts.py', '../warehouse/primitives.py'), geometry='parts.py', flow='dynamic', build='build_parts.py', frames=('act*.npz', 'hero*.npz')),
    # The approved ingrown-toenail master as parts (warehouse/fieldkit): no per-frame meshes, the scene file holds the geometry and render_field.py poses it, so nothing sits between the plan and the scene.
    'operative_field': dict(code=('state.py', 'fstate.py'), geometry=None, flow=None, build='build_field.py', frames=(),
                            scene_code=tuple('../warehouse/fieldkit/' + n for n in ('geo.py', 'shading.py', 'meshes.py', 'tools.py', 'rig.py', 'finger.py', 'finger_meshes.py', 'nailbed.py', 'palm.py', 'palm_meshes.py', 'palm_shading.py'))),
}


def run(cmd, env, log):
    with log.open('a') as out:
        out.write('\n$ ' + ' '.join(map(str, cmd)) + '\n'); out.flush()
        subprocess.run(list(map(str, cmd)), env=env, stdout=out, stderr=subprocess.STDOUT, check=True)


def refuse(plan):
    sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / 'layout')); sys.path.insert(0, str(HERE.parents[1] / 'channel'))
    import state
    import operative_captions as oc
    found = state.problems(plan)
    for s in plan.get('steps', []):
        try: oc.refuse_banned(*s.get('caption', []), (s.get('label') or {}).get('text', ''))
        except ValueError as e: found.append(str(e))
    title = plan.get('title', '')
    import re
    bare = re.sub(r'#\S+', '', title).strip()
    if re.search(r'과정$', bare) or not re.search(r'(때|면)\s.+(에서|에)\s?생기는 일$', bare):
        found.append(f'title {bare!r} is not in the approved form "…할 때/하면 …에서 생기는 일" (channel/experiments.py refuses it at upload)')
    return found


def make(plan_path, work, draft, force=False):
    sys.path.insert(0, str(HERE))
    from state import film_frames
    started = time.time()
    plan = json.loads(Path(plan_path).read_text())
    found = refuse(plan)
    if found: return dict(refused=found, **{'pass': False})
    work.mkdir(parents=True, exist_ok=True); cache = work / 'cache'; cache.mkdir(exist_ok=True)
    (work / 'plan.json').write_text(json.dumps(plan, ensure_ascii=False, indent=1))
    env = dict(os.environ, COMPOSER_WORK=str(work), COMPOSER_PLAN=str(work / 'plan.json'), COMPOSER_PLATES='draft' if draft else 'final')
    log = work / 'make.log'
    # The subject's meshes are kept across plans; everything that depends on the plan's timing is rebuilt when the plan changes.
    kind = plan['subject']['kind']; pipe = PIPES[kind]
    digest = lambda *files: ''.join(hashlib.sha256((HERE / f).read_bytes()).hexdigest() for f in files)
    field = kind == 'operative_field'
    if field:
        subject = hashlib.sha256(json.dumps(plan['subject'], sort_keys=True).encode()).hexdigest()
    elif kind == 'part_set':
        import parts
        subject = hashlib.sha256(json.dumps([plan['subject'], parts.record(plan)['files']], sort_keys=True).encode()).hexdigest()
    else:
        import organs
        subject = hashlib.sha256(json.dumps(organs.subject(plan), sort_keys=True).encode()).hexdigest()
    steps = [[s['frames'], s.get('view') or [s.get('mode'), s.get('camera'), s.get('procedure')], s.get('new_view'), s.get('actions'), (s.get('label') or {}).get('at')] for s in plan['steps']]
    # Three stamps, each resting on the one before: per-frame meshes, the scene file, the plates. A change is paid for from where it lands.
    stamps = dict(geometry=[digest(*pipe['code']), steps, plan.get('cameras')])
    stamps['scene'] = [stamps['geometry'], digest(pipe['build'], *pipe.get('scene_code', ()))]
    stamps['plates'] = [stamps['scene'], digest('render.py', *(('render_field.py', *('../warehouse/fieldkit/' + n for n in ('operate.py', 'timeline.py', 'finger_operate.py', 'finger_timeline.py', 'finger.py', 'nail_operate.py', 'nail_timeline.py', 'nailbed.py', 'palm_operate.py', 'palm_timeline.py', 'palm.py'))) if field else ()))]
    stamps = {k: hashlib.sha256(json.dumps(v, sort_keys=True).encode()).hexdigest() for k, v in stamps.items()}
    if (cache / 'subject.sha').exists() and (cache / 'subject.sha').read_text() != subject: shutil.rmtree(cache); cache.mkdir()
    (cache / 'subject.sha').write_text(subject)
    stale = lambda name: not (cache / f'{name}.sha').exists() or (cache / f'{name}.sha').read_text() != stamps[name]
    if stale('geometry'):
        for pattern in ((), pipe['frames'])[kind != 'part_set']:      # a part set's action meshes are kept or dropped one action at a time by parts.static (act*.key)
            for p in cache.glob(pattern): p.unlink()
        (cache / 'FLOW_DONE').unlink(missing_ok=True)
        if kind == 'part_set': (cache / 'STATIC_DONE').unlink(missing_ok=True)      # which parts are kept as fields depends on the plan's actions; the surroundings do not and stay
    if stale('scene'):
        for p in (cache / 'scene.blend', cache / 'instruments.json', cache / 'blood.json', cache / 'audio.m4a', cache / 'tune.json', cache / 'grade.json', cache / 'probe.json'): p.unlink(missing_ok=True)
        shutil.rmtree(cache / 'probe', ignore_errors=True)
    if stale('plates'):
        for d in ('draft', 'draft_alt', 'final', 'final_alt'): shutil.rmtree(cache / d, ignore_errors=True)
        (cache / 'audio.m4a').unlink(missing_ok=True)      # the cues come from the clock the plates run on
    for name in stamps: (cache / f'{name}.sha').write_text(stamps[name])
    (cache / 'timing.sha').unlink(missing_ok=True)
    try:
        if field: (cache / 'landmarks.json').write_text('{}'); jumped = []
        if kind not in ('part_set', 'operative_field') and not (cache / 'landmarks.json').exists(): run([PY, '-c', 'import json, paths, organs; organs.landmarks(json.loads(paths.PLAN.read_text()))'], dict(env, PYTHONPATH=str(HERE)), log)
        if not field and not (cache / 'STATIC_DONE').exists(): run([PY, HERE / pipe['geometry'], 'static'], env, log)
        if not field and not (cache / 'FLOW_DONE').exists():
            jobs = [subprocess.Popen([PY, str(HERE / pipe['geometry']), pipe['flow'], str(a), str(b)], env=env, stdout=log.open('a'), stderr=subprocess.STDOUT) for a, b in flow_ranges(film_frames(plan))]
            if any(j.wait() for j in jobs): raise subprocess.CalledProcessError(1, pipe['geometry'] + ' ' + pipe['flow'])
            (cache / 'FLOW_DONE').write_text('ok')
        # Before any plate: a mesh that jumps between two frames is found here in seconds, not after the render (meshcheck.py).
        import meshcheck
        import state
        if not field:      # an operative field has no per-frame meshes to compare: its surfaces are one mesh with shape keys, continuous by construction
            timeline = state.State(plan, json.loads((cache / 'landmarks.json').read_text()))      # the plan's own boundaries, from this plan: the environment of this process does not name it
            jumped = meshcheck.check(cache, declared=sorted(set(timeline.starts) | set(timeline.ends) | {f for a, b in timeline.dissolves for f in (a, b)}), n=timeline.N)
        (cache / 'meshcheck.json').write_text(json.dumps(jumped))
        if jumped and not force:
            return dict(blocked='meshcheck', misses=[f"{j['mesh']} jumps at f{j['frame']} ({j['what']} {j['step']} against {j['around']} around it)" for j in jumped], **{'pass': False})
        if not (cache / 'scene.blend').exists(): run(['nice', '-n', '10', BLENDER, '-b', '--factory-startup', '-P', HERE / pipe['build']], env, log)
        if kind == 'part_set':
            # No procedure without its tool: every tooled action must have its instrument's mesh in the scene (owner's bar: a steel rod or an empty hand is refused).
            import pstate
            tooled = state.State(plan, json.loads((cache / 'landmarks.json').read_text())).actions
            drawn = json.loads((cache / 'instruments.json').read_text()) if (cache / 'instruments.json').exists() else {}
            absent = pstate.missing_instruments(tooled, drawn)
            if absent: return dict(blocked='instruments', misses=absent, **{'pass': False})
        # Sample plates first: the probe sets the surroundings and the tone so light and contrast land inside the bar, and says in two minutes
        # whether the film moves enough. A film the probe finds too still is not rendered (force=True renders it anyway).
        if plan.get('tune'): (cache / 'tune.json').write_text(json.dumps(plan['tune']))      # the plan fixes the surroundings (backdrop) and the camera travel instead of letting the probe solve them
        if plan.get('grade'): (cache / 'grade.json').write_text(json.dumps(plan['grade']))      # the plan's own finish (the fishhook's, say): the probe measures with it and keeps it
        if not (cache / 'probe.json').exists(): run([PY, HERE / 'probe.py'] + (['--keep-grade'] if plan.get('grade') else []), env, log)
        probe = json.loads((cache / 'probe.json').read_text())
        if probe['misses'] and not force:
            return dict(blocked='probe', probe=probe['graded'], misses=probe['misses'], **{'pass': False})
        name, res, spp = ('draft', '270', '2') if draft else ('final', '1080', '24')   # draft preset: 270 x 480, 2 samples + denoise, no motion blur, --fast
        rendering = time.time()
        import state
        n = film_frames(plan)
        dissolve_frames = sum(b - a for a, b in state.State(plan, json.loads((cache / 'landmarks.json').read_text())).dissolves)
        for alt in (False, True):
            out = cache / (name + ('_alt' if alt else ''))
            if len(list(out.glob('[0-9]*.png'))) >= (dissolve_frames if alt else n): continue
            # A fresh Blender per 150 frames: one long GPU session went black after about 600 frames (29 Nov).
            for a in ((0,) if alt else range(0, n, CHUNK)):
                run(['nice', '-n', '10', BLENDER, '-b', cache / 'scene.blend', '-P', HERE / 'render.py', '--', a, n if alt else min(a + CHUNK, n), '--res', res, '--spp', spp, '--skip', '--out', out]
                    + (['--alt'] if alt else []) + (['--fast'] if draft else []), env, log)
        # A long GPU session now and then returns a run of plates with a surface gone black (reflux draft, 29 Nov: 852-864). A plate far from
        # the frames either side of its run, while those agree with each other, is rendered again in a fresh Blender.
        import numpy as np
        from PIL import Image
        base = cache / name
        mean = np.array([np.asarray(Image.open(base / f'{f:04d}.png').convert('L').resize((54, 96)), float) for f in range(n)])
        step = np.abs(np.diff(mean, axis=0)).mean((1, 2)); limit = 4 * float(np.median(step)) + 2
        jumps = [i + 1 for i in range(n - 1) if step[i] > limit]
        redo = []
        for a, b in zip(jumps, jumps[1:]):
            if b - a <= 40 and np.abs(mean[a - 1] - mean[min(b, n - 1)]).mean() < limit: redo += range(a, b)       # out and back: a glitch, not a change of view
        if redo:
            for f in redo: (base / f'{f:04d}.png').unlink()
            run(['nice', '-n', '10', BLENDER, '-b', cache / 'scene.blend', '-P', HERE / 'render.py', '--', 0, n, '--res', res, '--spp', spp, '--skip', '--out', base, '--only', *redo]
                + (['--fast'] if draft else []), env, log)
        render_seconds = round(time.time() - rendering)
        # Blood on screen, measured from the scene's own material tags (tagpass.py), not from colour.
        if field: (cache / 'blood.json').write_text(json.dumps(dict(tagged=[], share=None, peak=None, frames={}, note='unmeasured: the blood of an operative field is a shader value of the skin, not a tagged body')))
        elif not (cache / 'blood.json').exists(): run([BLENDER, '-b', cache / 'scene.blend', '-P', HERE / 'tagpass.py', '--', cache / 'blood.json'], env, log)
        if not (cache / 'audio.m4a').exists(): run([PY, HERE / 'audio.py'], env, log)
        run([PY, HERE / 'compose.py', 'draft' if draft else 'final'], env, log)
    except subprocess.CalledProcessError as failed:
        return dict(blocked=' '.join(map(str, failed.cmd))[-200:], log=str(log), tail=log.read_text()[-1500:], **{'pass': False})
    sys.path.insert(0, str(HERE.parent / 'gates'))
    import approved_bar
    movie = work / ('draft.mp4' if draft else 'master.mp4')
    verdict = approved_bar.judge(movie, draft=draft)
    send = None
    if draft:
        # The copy that is sent for review: 270 x 480, small enough for any message limit (the judged draft is a 540-wide near-lossless file of 70 MB or more).
        send = work / 'draft_send.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(movie), '-vf', 'scale=270:480', '-c:v', 'libx264', '-crf', '30', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '64k', '-movflags', '+faststart', str(send)], check=True)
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
    ap.add_argument('plan', type=Path); ap.add_argument('--work', type=Path, required=True); ap.add_argument('--draft', action='store_true'); ap.add_argument('--check', action='store_true')
    ap.add_argument('--force', action='store_true', help='render even when the probe predicts a bar miss')
    args = ap.parse_args()
    if args.check:
        found = refuse(json.loads(args.plan.read_text()))
        print(json.dumps(dict(refused=found), ensure_ascii=False, indent=1)); sys.exit(2 if found else 0)
    result = make(args.plan, args.work.resolve(), args.draft, args.force)
    print(json.dumps({k: v for k, v in result.items() if k != 'bar'}, ensure_ascii=False, indent=1))
    sys.exit(2 if result.get('refused') else 0 if result['pass'] else 1)
