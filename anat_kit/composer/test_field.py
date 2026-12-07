"""The operative-field path: the ingrown-toenail plan, its clock and camera against the approved master's own numbers, refusals, and the pause of the nightly day run.
No Blender: run with the production Python, `python -m unittest test_field` from anat_kit/composer."""
import copy
import json
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ.setdefault('COMPOSER_PLAN', str(HERE / 'plans/ingrown_toenail.json'))
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent / 'warehouse'))
import state
import fstate
import make

PLAN = json.loads((HERE / 'plans/ingrown_toenail.json').read_text())


class FieldPlan(unittest.TestCase):
    def test_plan_has_no_problems_and_no_refusal(self):
        self.assertEqual(state.problems(PLAN), [])
        self.assertEqual(make.refuse(PLAN), [])

    def test_kind_is_routed_without_geometry_stage(self):
        pipe = make.PIPES['operative_field']
        self.assertEqual(pipe['build'], 'build_field.py'); self.assertIsNone(pipe['geometry'])
        self.assertIsInstance(state.State(PLAN), fstate.FieldState)

    def test_refusals(self):
        for edit, words in ((lambda p: p['steps'][2].update(mode='cutaway'), 'mode'), (lambda p: p['steps'][3].update(procedure='bone_saw'), 'procedure'),
                            (lambda p: p['steps'][2].update(camera='drone'), 'camera'), (lambda p: p['steps'][1]['label'].update(at='heel'), 'label'),
                            (lambda p: p['steps'][4].update(pmid='12'), 'pmid'), (lambda p: p['steps'][0].update(frames=80), 'frames')):
            bad = copy.deepcopy(PLAN); edit(bad)
            self.assertTrue(any(words in found for found in state.problems(bad)), words)


class MasterClock(unittest.TestCase):
    def test_identity_when_steps_match_the_masters_windows(self):
        st = state.State(PLAN)
        for f in (0, 83, 84, 130, 188, 222, 345, 478, 606, 712, 850):
            self.assertAlmostEqual(st.master_time(f), f, places=6, msg=f)

    def test_a_longer_step_runs_the_whole_procedure(self):
        plan = copy.deepcopy(PLAN); plan['steps'][4]['frames'] += 30; plan['steps'][6]['frames'] -= 30      # the split takes 165 frames, the swab 120
        st = state.State(plan)
        self.assertAlmostEqual(st.master_time(st.starts[4]), 405); self.assertAlmostEqual(st.master_time(st.ends[4]), 540)
        self.assertAlmostEqual(st.master_time(st.starts[6] + 60), 660 + 150 / 2)

    def test_camera_is_the_masters(self):
        """Values read from the master's anim.py camera() run in Blender on 30 Nov 2026."""
        st = state.State(PLAN)
        aim, d, height = st.camera(*st.shot_of(0))
        self.assertTrue(abs(aim - [1.33882096, 6.28782948, -0.24982108]).max() < 1e-6); self.assertAlmostEqual(height, 80.)
        self.assertTrue(abs(d - [.16377107, .88175837, .4423587]).max() < 1e-6)
        aim, d, height = st.camera(*st.shot_of(850))
        self.assertTrue(abs(aim - [3.83341247, 3.7291657, 2.14746267]).max() < 1e-6); self.assertAlmostEqual(height, 52.91195598222622)

    def test_dissolves_follow_the_masters(self):
        st = state.State(PLAN)
        self.assertEqual([b for a, b in st.dissolves[:3]], [84, 188, 810])
        self.assertEqual(st.modes, ['ext', 'sect', 'surg', 'sect2'])


class NightlyPause(unittest.TestCase):
    def test_pause_reads_its_file_and_names_a_reason(self):
        import improve
        reason = improve.day_run_pause()
        marker = improve.KIT / 'factory/DAY_RUN_PAUSED.txt'
        self.assertEqual(reason is not None, marker.exists())
        if marker.exists(): self.assertIn('내성발톱', reason)


if __name__ == '__main__':
    unittest.main()
