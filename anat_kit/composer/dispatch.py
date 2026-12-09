"""Run a lot (one film's work directory) through conti -> storyboard -> draft -> (owner) -> final, in a process that outlives the session that started it.

    python dispatch.py start WORK [--plan PLAN]     detach a worker (new session, own log WORK/dispatch.log); returns at once
    python dispatch.py resume [ROOT]                restart every lot (the registry, or under ROOT) whose worker died mid-run; launchd runs it every 120 s
                                                    (~/Library/LaunchAgents/kr.verdict.dispatch-resume.plist)
    python dispatch.py approve WORK --by 원일        the owner's draft approval: locks the recipe and starts the final at once
    python dispatch.py status WORK

The worker is idempotent: every stage is skipped when its output stands (approvals bound to shas, plates already on disk: render.py --skip), so a restart
repeats only what had not reached disk. WORK/traveler.json carries the checkpoints (per-cut plate counts, heartbeat) and the lot's numbers:
draft_ready_s, owner_wait_s, full_rerenders, restarts (each with the work lost: seconds of rendering after the newest plate that survived).
A miss (refused, misses) stops the lot and goes back to its stage; a tool failure is retried up to storyboard.BUDGET attempts, never more.
"""
import argparse
import fcntl
import hashlib
import json
import os
import resource
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))
import storyboard as sb

PY = os.environ.get('DISPATCH_PY', sys.executable)
MAKE = os.environ.get('DISPATCH_MAKE', str(HERE / 'make.py'))      # a test points this at a stand-in
HEAVY = os.environ.get('DISPATCH_HEAVY', os.path.expanduser('~/.local/bin/heavy'))
CHECKPOINT_S = float(os.environ.get('DISPATCH_CHECKPOINT_S', 15))
MACHINE_GB = 8.                    # owner, 9 Dec (kernel panic): the lots together stay under 8 GB
DEFAULT_PEAK_GB = dict(storyboard=4., draft=6., final=7.)


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest() if Path(path).exists() else None


def plan_sha(plan): return hashlib.sha256(json.dumps(plan, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def alive(pid):
    try: os.kill(pid, 0); return True
    except ProcessLookupError: return False
    except PermissionError: return True


def plates(work):
    """Plates on disk per folder (draft, final, animatic, keyframes): what a restart keeps."""
    cache = Path(work) / 'cache'
    return {d: len(list((cache / d).glob('[0-9]*.png'))) for d in ('animatic', 'keyframes', 'draft', 'draft_alt', 'final', 'final_alt') if (cache / d).is_dir()}


def cuts(work):
    """Per cut (plan step): frames and plates on disk in the folder being rendered."""
    plan = json.loads((Path(work) / 'plan.json').read_text()) if (Path(work) / 'plan.json').exists() else {'steps': []}
    cache = Path(work) / 'cache'; out = {}; f = 0
    have = {d: {int(p.stem) for p in (cache / d).glob('[0-9]*.png')} for d in ('draft', 'final') if (cache / d).is_dir()}
    for s in plan['steps']:
        span = range(f, f + s['frames']); f += s['frames']
        out[s.get('id', str(len(out)))] = dict(frames=len(span), **{d: sum(x in got for x in span) for d, got in have.items()})
    return out


def newest_plate(work):
    files = [p for d in ('animatic', 'keyframes', 'draft', 'draft_alt', 'final', 'final_alt') for p in (Path(work) / 'cache' / d).glob('[0-9]*.png')]
    return max((p.stat().st_mtime for p in files), default=None)


def checkpoint(work, stage):
    def change(t):
        d = t.setdefault('dispatch', {})
        d.update(heartbeat=time.time(), stage=stage, plates=plates(work)); t['cuts'] = cuts(work)
    sb.update(work, change)


def lot(t): return t.setdefault('lot', dict(full_rerenders=0, restarts=[]))


def note_restart(work):
    """A worker that died mid-stage: record what was lost (rendering after the newest surviving plate, up to its last heartbeat) and what survived."""
    t = sb.traveler(work); d = t.get('dispatch') or {}
    if d.get('state') != 'running' or not d.get('pid') or alive(d['pid']): return None
    newest = newest_plate(work); beat = d.get('heartbeat') or d.get('started')
    lost_s = round(max(0., beat - max(newest or 0, d.get('stage_started') or 0)), 1) if beat else None
    before = sum((d.get('plates') or {}).values()); now = sum(plates(work).values())
    row = dict(at=time.time(), dead_pid=d['pid'], stage=d.get('stage'), lost_s=lost_s, lost_plates=max(0, before - now), kept_plates=now,
               note='lost_s is an upper bound: rendering after the newest surviving plate, up to the last heartbeat (checkpoint every %g s)' % CHECKPOINT_S)
    sb.update(work, lambda t: (lot(t)['restarts'].append(row), t['dispatch'].update(state='restarting')))
    return row


class Slot:
    """The machine's lots stay under MACHINE_GB together: a stage whose peak (measured on its last attempt, else DEFAULT_PEAK_GB) is over half of it runs alone (exclusive lock); two smaller ones may share."""
    def __init__(self, gb):
        import runstate
        self.fd = open(runstate.path('dispatch.lock'), 'a+'); self.mode = fcntl.LOCK_EX if gb > MACHINE_GB / 2 else fcntl.LOCK_SH

    def __enter__(self): fcntl.flock(self.fd, self.mode); return self

    def __exit__(self, *a): fcntl.flock(self.fd, fcntl.LOCK_UN); self.fd.close()


def run_make(work, stage, args):
    """One make.py attempt under the slot and `heavy`, with checkpoints while it runs. Returns make's JSON result (or a blocked one when it crashed)."""
    t = sb.traveler(work)
    gb = max([a.get('peak_gb', 0) for a in t['stages'].get(stage, {}).get('attempts', [])] + [0]) or DEFAULT_PEAK_GB.get(stage, 4.)
    if stage in ('draft', 'final') and not plates(work).get(stage):
        sb.update(work, lambda t: lot(t).__setitem__('full_rerenders', lot(t)['full_rerenders'] + 1))
    sb.update(work, lambda t: t.setdefault('dispatch', {}).update(stage=stage, stage_started=time.time()))
    cmd = ([HEAVY] if os.path.exists(HEAVY) else []) + [PY, MAKE] + args
    stop = threading.Event()
    def beat():
        while not stop.wait(CHECKPOINT_S): checkpoint(work, stage)
    with Slot(gb):
        th = threading.Thread(target=beat, daemon=True); th.start()
        try: done = subprocess.run(cmd, capture_output=True, text=True, cwd=HERE)
        finally: stop.set(); th.join(); checkpoint(work, stage)
    peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 2 ** 30      # bytes on macOS
    def keep_peak(t):
        att = t['stages'].get(stage, {}).get('attempts') or []
        if att: att[-1]['peak_gb'] = round(peak, 2)
    sb.update(work, keep_peak)
    try: return json.loads(done.stdout[done.stdout.index('{'):])
    except ValueError: return dict(blocked=f'make exited {done.returncode}', tail=(done.stderr or done.stdout)[-800:], **{'pass': False})


def attempts(work, stage): return len(sb.traveler(work)['stages'].get(stage, {}).get('attempts', []))


def recipe_misses(work, plan):
    """After the owner's approval the recipe is fixed: the plan (cuts, timing), the storyboard and the mix are those the approved draft was made from."""
    f = Path(work) / 'recipe.lock.json'
    if not f.exists(): return []
    lock = json.loads(f.read_text()); out = []
    if lock['plan_sha256'] != plan_sha(plan): out.append('recipe: the plan changed after the owner approved the draft (cuts and timing are fixed); approve a new draft instead')
    if lock.get('storyboard_sha256') != sha(Path(work) / 'storyboard.json'): out.append('recipe: storyboard.json changed after approval')
    if lock.get('mix_sha256') and lock['mix_sha256'] != sha(Path(work) / 'audio_metrics.json'): out.append('recipe: the mix (audio_metrics.json) changed after approval')
    return out


def stop(work, state, **row):
    sb.update(work, lambda t: t.setdefault('dispatch', {}).update(state=state, ended=time.time(), **row))
    return state


def worker(work, plan_path):
    work = Path(work).resolve(); plan_path = Path(plan_path or work / 'plan.json')
    held = open(work / '.worker.lock', 'a')
    try: fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)      # kept for the worker's life; the kernel drops it when the worker dies
    except BlockingIOError: return 'another worker holds this lot'
    worker.lock = held
    lost = note_restart(work)
    sb.update(work, lambda t: t.setdefault('dispatch', {}).update(state='running', pid=os.getpid(), started=time.time(), plan=str(plan_path)))
    if lost: print('restart after a dead worker:', json.dumps(lost), flush=True)
    plan = json.loads(plan_path.read_text())
    # 1 conti: seconds, no render
    if sb.gate(work, plan, 'storyboard'):
        found = sb.conti(work, plan)
        if found: return stop(work, 'sent_back', to='conti', reasons=found[:20])
    # 2 storyboard: animatic + per-cut previews with sound, motion checked first (an early stop), then keyframes
    for stage, args, ready in (('storyboard', ['--storyboard'], lambda: not sb.gate(work, plan, 'draft')),
                               ('draft', ['--draft'], lambda: (work / 'draft_send.mp4').exists() and json.loads((work / 'bar.json').read_text()).get('pass') if (work / 'bar.json').exists() else False)):
        while not ready():
            if attempts(work, stage) >= sb.BUDGET[stage]: return stop(work, 'exhausted', at=stage, budget=sb.BUDGET[stage])
            result = run_make(work, stage, [str(plan_path), '--work', str(work)] + args)
            if result.get('pass'): break
            if result.get('refused') or result.get('misses'): return stop(work, 'sent_back', to=result.get('sent_back_to') or stage, reasons=(result.get('refused') or result.get('misses'))[:20])
            # a tool failure (crash, timeout): try again, within the budget
        if stage == 'draft':
            sb.update(work, lambda t: lot(t).setdefault('draft_ready_s', round(time.time() - t['created'], 1)))
            sb.update(work, lambda t: lot(t).setdefault('draft_ready_at', time.time()))
    # 3 the owner's approval is the one human gate; approve() restarts the worker
    if not (work / 'recipe.lock.json').exists(): return stop(work, 'awaiting_owner', draft=str(work / 'draft_send.mp4'))
    misses = recipe_misses(work, plan)
    if misses: return stop(work, 'refused', reasons=misses)
    while not (work / 'master.mp4').exists() or not json.loads((work / 'bar.json').read_text()).get('pass'):
        if attempts(work, 'final') >= sb.BUDGET['final']: return stop(work, 'exhausted', at='final', budget=sb.BUDGET['final'])
        result = run_make(work, 'final', [str(plan_path), '--work', str(work)])
        if result.get('pass'): break
        if result.get('refused') or result.get('misses'): return stop(work, 'failed', at='final', reasons=(result.get('refused') or result.get('misses'))[:20])
    return stop(work, 'done', master=str(work / 'master.mp4'))


KEEP_ENV = ('DISPATCH_MAKE', 'DISPATCH_HEAVY', 'DISPATCH_PY', 'DISPATCH_CHECKPOINT_S', 'ANAT_STATE')      # a lot keeps the tools it was started with across restarts


def registry():
    import runstate
    return runstate.path('dispatch_lots.txt')


def start(work, plan=None, env=None):
    """Detach the worker from this session (its own process group and session, stdio to WORK/dispatch.log): closing the terminal or the agent does not stop it.
    The lot is listed in the registry that `resume` (the launchd agent) reads."""
    work = Path(work).resolve(); work.mkdir(parents=True, exist_ok=True)
    d = sb.traveler(work).get('dispatch') or {}
    if d.get('state') == 'running' and d.get('pid') and alive(d['pid']): return d['pid']
    env = dict(env if env is not None else d.get('env') or {k: os.environ[k] for k in KEEP_ENV if k in os.environ})
    sb.update(work, lambda t: t.setdefault('dispatch', {}).update(env=env))
    with open(registry(), 'a+') as f:
        f.seek(0)
        if str(work) not in f.read().split('\n'): f.write(str(work) + '\n')
    log = open(work / 'dispatch.log', 'a')
    p = subprocess.Popen([sys.executable, __file__, 'run', str(work)] + (['--plan', str(plan)] if plan else []), stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                         start_new_session=True, cwd=HERE, env=dict(os.environ, **env))
    return p.pid


def approve(work, by):
    """The owner's draft approval: owner_approval.json (make.final_approved), the recipe fixed, the owner's wait recorded, the final started."""
    work = Path(work).resolve(); draft = work / 'draft_send.mp4'
    if not draft.exists(): sys.exit(f'{draft} is missing: nothing to approve')
    plan = json.loads((work / 'plan.json').read_text())
    (work / 'owner_approval.json').write_text(json.dumps(dict(draft_sha256=sha(draft), approved_by=by, at=time.strftime('%Y-%m-%dT%H:%M:%S%z'), note='dispatch approve'), ensure_ascii=False, indent=1))
    (work / 'recipe.lock.json').write_text(json.dumps(dict(plan_sha256=plan_sha(plan), storyboard_sha256=sha(work / 'storyboard.json'), mix_sha256=sha(work / 'audio_metrics.json'),
                                                           draft_sha256=sha(draft), at=time.time()), indent=1))
    sb.update(work, lambda t: lot(t).__setitem__('owner_wait_s', round(time.time() - lot(t).get('draft_ready_at', time.time()), 1)))
    return start(work)


def resume(root=None):
    """Restart every unfinished lot whose worker is dead (state running, its pid gone); a live worker is never touched. One resume at a time (a lock),
    and a worker that finds its lot's worker lock held exits, so two never run one lot. The retry budget is the worker's own."""
    import runstate
    with open(runstate.path('dispatch_resume.lock'), 'a') as lk:
        try: fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError: return []
        lots = [Path(r) for r in registry().read_text().split()] if root is None and registry().exists() else [f.parent for f in Path(root).rglob('traveler.json')] if root else []
        out = []
        for work in lots:
            f = work / 'traveler.json'
            if not f.exists(): continue
            d = json.loads(f.read_text()).get('dispatch') or {}
            if d.get('state') == 'running' and d.get('pid') and not alive(d['pid']): out.append((str(work), start(work, d.get('plan'))))
        return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('cmd', choices=['start', 'run', 'resume', 'approve', 'status']); ap.add_argument('work', type=Path, nargs='?')
    ap.add_argument('--plan', type=Path); ap.add_argument('--by')
    a = ap.parse_args()
    if a.cmd == 'run': print(worker(a.work, a.plan), flush=True)
    elif a.cmd == 'start': print(start(a.work, a.plan))
    elif a.cmd == 'resume': print(json.dumps(resume(a.work)), flush=True)      # no WORK: the registry (the launchd agent)
    elif a.cmd == 'approve':
        if not (a.by or '').strip(): ap.error('approve needs --by')
        print(approve(a.work, a.by))
    else:
        t = sb.traveler(a.work); print(json.dumps(dict(dispatch=t.get('dispatch'), lot=t.get('lot'), cuts=t.get('cuts')), ensure_ascii=False, indent=1))
