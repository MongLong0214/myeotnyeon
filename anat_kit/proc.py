"""The one way the factory starts an external process, and the one machine-wide render lock.

run()      a process in its own process group; past `timeout` the whole group is killed and Timeout is raised, so no Blender child outlives its caller.
run_all()  several at once under one deadline (the four flow processes of a film).
render_lock()  every run that renders holds this lock (flock on runstate.DIR/render.lock, shared by all worktrees; the kernel drops it when the holder dies), so renders queue instead of sharing the machine.
"""
import fcntl
import json
import os
import signal
import subprocess
import time
from contextlib import contextmanager

import runstate

# Seconds, by what the process does. A film's plates are rendered in chunks of 150 frames; the longest single chunk on record took under an hour.
TIMEOUT = dict(ffmpeg=900, geometry=7200, blender_scene=1800, render_chunk=3600, probe=3600, smoke=1200, claude=900, check=300)
# A 1080 x 1920 master frame took ~12 s on 8 Dec 2026 (1530 frames = ~5 h); the ceiling per frame is five times that, so a master's budget follows its frames and a fixed hour cannot kill it. Drafts keep the fixed limit.
MASTER_FRAME_CEILING = 60


def render_timeout(frames, res):
    """Seconds a render_chunk of `frames` frames at width `res` may take: the fixed limit, or frames x the ceiling for a master, whichever is more."""
    return max(TIMEOUT['render_chunk'], frames * MASTER_FRAME_CEILING) if int(res) >= 1080 else TIMEOUT['render_chunk']


class Timeout(subprocess.TimeoutExpired):
    pass


def _kill(process):
    try: os.killpg(process.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError): pass


def run(cmd, *, timeout, env=None, cwd=None, input=None, stdout=None, stderr=None, capture=False, text=False, check=True):
    cmd = list(map(str, cmd))
    process = subprocess.Popen(cmd, env=env, cwd=cwd, stdin=subprocess.PIPE if input is not None else None, stdout=subprocess.PIPE if capture else stdout,
                               stderr=subprocess.PIPE if capture else stderr, text=text, start_new_session=True)
    try:
        out, err = process.communicate(input, timeout=timeout)
    except subprocess.TimeoutExpired:
        _kill(process); process.communicate()
        raise Timeout(cmd, timeout) from None
    except BaseException:
        _kill(process); raise
    if check and process.returncode:
        raise subprocess.CalledProcessError(process.returncode, cmd, out, err)
    return subprocess.CompletedProcess(cmd, process.returncode, out, err)


def run_all(cmds, *, timeout, env=None, stdout=None):
    """Start every command, wait for all under one deadline; the first failure or the deadline kills the rest."""
    cmds = [list(map(str, c)) for c in cmds]
    processes = [subprocess.Popen(c, env=env, stdout=stdout, stderr=subprocess.STDOUT, start_new_session=True) for c in cmds]
    deadline = time.monotonic() + timeout
    try:
        pending = dict(zip(range(len(cmds)), processes))
        while pending:
            for i, p in list(pending.items()):
                if p.poll() is None: continue
                if p.returncode: raise subprocess.CalledProcessError(p.returncode, cmds[i])
                del pending[i]
            if pending and time.monotonic() > deadline: raise Timeout(cmds[min(pending)], timeout)
            if pending: time.sleep(.1)
    except BaseException:
        for p in processes: _kill(p)
        for p in processes: p.wait()
        raise


_depth = 0


@contextmanager
def render_lock(what='', log=print):
    """Hold the machine's render lock; re-entrant within a process. Waiting is logged with the holder's note."""
    global _depth
    if _depth:
        _depth += 1
        try: yield 0.
        finally: _depth -= 1
        return
    fd = os.open(runstate.path('render.lock'), os.O_RDWR | os.O_CREAT)
    waited = 0.
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            held = os.pread(fd, 400, 0).decode(errors='replace').strip()
            log(f'render lock is held ({held or "no note"}); waiting')
            start = time.monotonic(); fcntl.flock(fd, fcntl.LOCK_EX); waited = round(time.monotonic() - start, 1)
            log(f'render lock acquired after {waited} s')
        os.ftruncate(fd, 0); os.pwrite(fd, json.dumps(dict(pid=os.getpid(), what=what, since=time.strftime('%Y-%m-%d %H:%M:%S'))).encode(), 0)
        _depth = 1
        try: yield waited
        finally: _depth = 0
    finally:
        os.close(fd)
