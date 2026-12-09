"""dispatch.py: a worker killed mid-render is resumed by a new one that keeps every plate on disk, records the work lost, and never loops past its budget."""
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))
import storyboard as sb

CAM = dict(move='push', direction='in', amount=.3, speed='slow')
STORY = dict(title_question='왜?', length_s=6, landmarks=['손목'], beats=[
    dict(t0=0, t1=3, view='A', camera=CAM, events=[dict(t=0, what='a'), dict(t=1.5, what='b')], caption=['가'], sfx=[dict(cue='snap', kind='snap', at=1.5)], flinch=True),
    dict(t0=3, t1=6, view='B', camera=CAM, events=[dict(t=3, what='c'), dict(t=4.5, what='d')], caption=['나'], sfx=[], payoff='p', loops_back=True)])
PLAN = dict(steps=[dict(id='a', frames=90, view='A'), dict(id='b', frames=90, view='B')])

# make.py stand-in: storyboard approves itself; a draft writes one plate per 0.02 s with --skip semantics, or fails as a tool when FAKE_FAIL is set.
FAKE = r'''
import json, os, sys, time, hashlib
from pathlib import Path
sys.path.insert(0, %r); import storyboard as sb
work = Path(sys.argv[sys.argv.index('--work') + 1]); stage = 'storyboard' if '--storyboard' in sys.argv else 'draft' if '--draft' in sys.argv else 'final'
sb.stage_start(work, stage)
if os.environ.get('FAKE_FAIL'): sb.stage_end(work, stage, 'blocked', ['tool']); print(json.dumps({'blocked': 'tool', 'pass': False})); sys.exit(1)
if stage == 'storyboard':
    (work / sb.SHEET).write_bytes(b'sheet'); sb.approve_storyboard(work, {'misses': []})
else:
    out = work / 'cache' / stage; out.mkdir(parents=True, exist_ok=True)
    for f in range(180):
        if not (out / f'{f:04d}.png').exists(): time.sleep(.02); (out / f'{f:04d}.png').write_bytes(b'p')
    (work / 'draft_send.mp4').write_bytes(b'movie'); (work / 'bar.json').write_text(json.dumps({'pass': True}))
    if stage == 'final': (work / 'master.mp4').write_bytes(b'master')
sb.stage_end(work, stage, 'pass'); print(json.dumps({'pass': True}))
''' % str(HERE)


class Dispatch(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.work = Path(self.tmp.name) / 'lot'; self.work.mkdir()
        (self.work / 'storyboard.json').write_text(json.dumps(STORY)); (self.work / 'plan.json').write_text(json.dumps(PLAN))
        fake = Path(self.tmp.name) / 'fake_make.py'; fake.write_text(FAKE)
        self.env = dict(os.environ, DISPATCH_MAKE=str(fake), DISPATCH_HEAVY='/nonexistent', DISPATCH_CHECKPOINT_S='0.2', ANAT_STATE=self.tmp.name)

    def tearDown(self): self.tmp.cleanup()

    def worker(self):
        return subprocess.Popen([sys.executable, str(HERE / 'dispatch.py'), 'run', str(self.work)], env=self.env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True)

    def test_kill_and_resume_keeps_plates(self):
        w = self.worker()
        for _ in range(300):
            if len(list((self.work / 'cache/draft').glob('*.png'))) >= 60: break
            time.sleep(.05)
        os.killpg(w.pid, signal.SIGKILL); w.wait()
        kept = len(list((self.work / 'cache/draft').glob('*.png')))
        self.assertTrue(0 < kept < 180)
        out = self.worker().communicate(timeout=60)[0]
        t = sb.traveler(self.work)
        self.assertEqual(t['dispatch']['state'], 'awaiting_owner', out)
        r = t['lot']['restarts'][0]
        self.assertEqual(r['lost_plates'], 0); self.assertGreaterEqual(r['kept_plates'], kept - 1); self.assertLess(r['lost_s'], 1.0)
        self.assertEqual(t['lot']['full_rerenders'], 1)      # the resumed attempt started from the kept plates
        self.assertEqual(t['cuts']['a']['draft'], 90)
        self.assertIn('draft_ready_s', t['lot'])
        # the owner approves: recipe fixed, final runs at once; a plan edit afterwards is refused
        subprocess.run([sys.executable, str(HERE / 'dispatch.py'), 'approve', str(self.work), '--by', '원일'], env=self.env, check=True, capture_output=True)
        for _ in range(300):
            if (sb.traveler(self.work).get('dispatch') or {}).get('state') in ('done', 'failed', 'refused', 'exhausted'): break
            time.sleep(.1)
        t = sb.traveler(self.work)
        self.assertEqual(t['dispatch']['state'], 'done'); self.assertIn('owner_wait_s', t['lot'])
        import dispatch
        self.assertTrue(dispatch.recipe_misses(self.work, dict(PLAN, steps=[dict(PLAN['steps'][0], frames=60), PLAN['steps'][1]])))

    def test_tool_failure_stops_at_budget(self):
        self.env['FAKE_FAIL'] = '1'
        self.worker().communicate(timeout=60)
        t = sb.traveler(self.work)
        self.assertEqual(t['dispatch']['state'], 'exhausted')
        self.assertEqual(len(t['stages']['storyboard']['attempts']), sb.BUDGET['storyboard'])


if __name__ == '__main__':
    unittest.main()
