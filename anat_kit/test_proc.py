"""proc.py: a timeout kills the whole process group; the render lock queues runs and is re-entrant."""
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HOME = tempfile.mkdtemp()
os.environ['ANAT_STATE'] = HOME
sys.path.insert(0, str(Path(__file__).resolve().parent))
import proc


def alive(pid):
    try: os.kill(pid, 0); return True
    except OSError: return False


class Proc(unittest.TestCase):
    def test_a_timeout_kills_the_children_too(self):
        pidfile = Path(HOME) / 'child.pid'
        started = time.monotonic()
        with self.assertRaises(proc.Timeout):
            proc.run(['sh', '-c', f'sleep 60 & echo $! > {pidfile}; wait'], timeout=1)
        self.assertLess(time.monotonic() - started, 10)
        pid = int(pidfile.read_text()); time.sleep(.3)
        self.assertFalse(alive(pid))

    def test_failure_and_output(self):
        with self.assertRaises(subprocess.CalledProcessError) as caught: proc.run(['sh', '-c', 'echo no >&2; exit 3'], timeout=5, capture=True, text=True)
        self.assertEqual((caught.exception.returncode, caught.exception.stderr), (3, 'no\n'))
        self.assertEqual(proc.run(['echo', 'hi'], timeout=5, capture=True, text=True).stdout, 'hi\n')

    def test_one_failure_in_a_group_stops_the_others(self):
        pidfile = Path(HOME) / 'sibling.pid'
        with self.assertRaises(subprocess.CalledProcessError):
            proc.run_all([['sh', '-c', f'echo $$ > {pidfile}; sleep 60'], ['sh', '-c', 'sleep .3; exit 2']], timeout=20)
        time.sleep(.3); self.assertFalse(alive(int(pidfile.read_text())))

    def test_the_render_lock_queues_a_second_run_and_is_reentrant(self):
        holder = subprocess.Popen([sys.executable, '-c', f'import sys, time; sys.path.insert(0, {str(Path(__file__).resolve().parent)!r}); import proc\n'
                                   'with proc.render_lock("holder"):\n print("held", flush=True); time.sleep(2)'], env=dict(os.environ), stdout=subprocess.PIPE, text=True)
        self.assertEqual(holder.stdout.readline().strip(), 'held')
        said = []
        with proc.render_lock('second', said.append) as waited:
            self.assertGreater(waited, .5)
            with proc.render_lock('inner') as inner: self.assertEqual(inner, 0.)
        self.assertTrue(any('holder' in s for s in said))
        holder.wait()


if __name__ == '__main__':
    unittest.main()
