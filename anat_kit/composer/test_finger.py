"""The fingertip field: the hook's contact with the skin as numbers (no renderer), the fishhook plan, and that the toe's clock is untouched by the second field.
No Blender: run with the production Python, `python -m unittest test_finger` from anat_kit/composer."""
import copy
import json
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ.setdefault('COMPOSER_PLAN', str(HERE / 'plans/fishhook_fingertip.json'))
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent / 'warehouse'))
import state
import make
from fieldkit import finger as F
from fieldkit import finger_timeline as T

PLAN = json.loads((HERE / 'plans/fishhook_fingertip.json').read_text())
H = F.HOOK


class Contact(unittest.TestCase):
    def test_lodged_the_point_and_barb_are_under_the_skin_and_the_shank_stands_out(self):
        self.assertGreater(H.depth(H.tip(0)), .5); self.assertGreater(H.depth(H.barb_apex(0)), .5); self.assertGreater(H.depth(H.cut_point(0)), .5)
        self.assertLess(H.depth(H.shank_end(0)), -5)

    def test_the_push_clears_the_barb_and_the_cutters_bite_outside_the_skin(self):
        self.assertLess(F.TIP_OUT, F.PUSH_PHI); self.assertLessEqual(F.PUSH_PHI, F.CUT_PHI)
        self.assertLess(H.depth(H.tip(F.TIP_OUT + 1)), .2)
        self.assertLess(H.depth(H.barb_apex(F.PUSH_PHI)), 0); self.assertLess(H.depth(H.cut_point(F.CUT_PHI)), -.5)

    def test_the_shank_never_enters_the_finger_while_the_hook_is_pushed(self):
        for phi in range(0, int(F.CUT_PHI) + 1, 3): self.assertLess(H.depth(H.shank_end(phi)), -1.5, phi)

    def test_backing_out_takes_the_whole_cut_hook_out_of_the_tunnel(self):
        for p in H.wire(F.OUT_PHI, F.ALPHA_CUT, 60): self.assertLessEqual(H.depth(p), -.2)
        self.assertLess(F.OUT_PHI, -90)

    def test_the_bend_stays_off_the_bone(self):
        bone = F.bone(); near = bone[(bone[:, 1] > F.Z_ROOT) & (bone[:, 1] < 4) & (bone[:, 0] > 0)][:, 0].max()
        self.assertGreater(F.C[0] - F.R - F.WIRE - near, .5)

    def test_the_wire_crosses_the_skin_at_fixed_places_and_the_entry_slides_less_than_5_mm(self):
        zi = [F.crossings(p)[0] for p in (0, F.TIP_OUT, F.PUSH_PHI, F.CUT_PHI)]
        self.assertLess(max(zi) - min(zi), 5.)
        a, b = F.crossings(F.PUSH_PHI), F.crossings(F.PUSH_PHI + 5.)
        self.assertAlmostEqual(a[1], b[1], places=1)

    def test_skin_is_lifted_only_where_the_hook_is_shallow_and_relaxes_after_the_point_is_through(self):
        import numpy as np
        z = np.array([H.tip(0)[2]]); y = np.array([F.Y_HOOK])
        self.assertGreater(F.tent(z, y, F.TIP_OUT - 3)[0], .2)
        self.assertLess(F.tent(z, y, F.CUT_PHI + 5, cut=True)[0], .05)


class OnScreen(unittest.TestCase):
    """Each caption's named instrument or event is on screen for the caption's window, and a label waits for its landmark."""
    def test_every_caption_window_shows_what_it_names(self):
        import fstate
        self.assertEqual(fstate.visibility_misses(PLAN), [])

    def test_the_check_fails_when_the_instrument_is_missing(self):
        import fstate
        old = T.SHOWN['cut_barb']
        try:
            T.SHOWN['cut_barb'] = [('cutter', lambda f: f > 560, True, .8)]
            found = fstate.visibility_misses(PLAN)
        finally: T.SHOWN['cut_barb'] = old
        self.assertTrue(any('cutter' in m for m in found), found)

    def test_the_syringe_is_in_frame_for_the_whole_anaesthesia_caption(self):
        st = state.State(PLAN); i = [x['id'] for x in st.steps].index('block')
        for t in range(st.cues[i][0], st.cues[i + 1][0]): self.assertTrue(T.syringe_in(st.master_time(t)), t)

    def test_the_exit_label_waits_for_the_point_to_be_through(self):
        st = state.State(PLAN); lab = [c for c in st.callouts if c[2] == '바늘 끝이 나온 곳'][0]
        self.assertGreaterEqual(lab[0], st.film_frame(T.T_PIERCE)); self.assertLessEqual(lab[1], st.ends[3])

    def test_a_caption_changes_with_the_picture(self):
        st = state.State(PLAN)
        for i, x in enumerate(st.steps):
            if i and x['new_view']: self.assertEqual(st.cues[i][0], st.dissolves[[j for j in range(len(st.steps)) if j and st.steps[j]['new_view']].index(i)][0])
        for a, b in zip(st.cues, st.cues[1:]): self.assertGreaterEqual(b[0] - a[0], 63)

    def test_the_hook_is_on_screen_for_the_whole_back_out(self):
        st = state.State(PLAN); i = [x['id'] for x in st.steps].index('out')
        for t in range(st.cues[i][0], st.cues[i + 1][0]): self.assertTrue(T.hook_in(st.master_time(t)))
        self.assertGreater(T.T_CUT, T.MASTER_WINDOWS['cut_barb'][0] + 60); self.assertLess(T.tl(T.MASTER_WINDOWS['back_out'][1] - 2)['phi'], F.OUT_PHI + 1); self.assertTrue(T.hook_in(T.MASTER_WINDOWS['back_out'][1]))


class FishhookPlan(unittest.TestCase):
    def test_plan_has_no_problems_and_no_refusal(self):
        self.assertEqual(state.problems(PLAN), []); self.assertEqual(make.refuse(PLAN), [])

    def test_the_hook_is_in_the_finger_at_frame_zero_and_the_film_has_few_cuts(self):
        self.assertEqual(PLAN['steps'][0]['procedure'], 'hook_view'); self.assertEqual(T.tl(0)['phi'], 0.)
        self.assertLessEqual(sum(bool(s['new_view']) for s in PLAN['steps'][1:]), 3)

    def test_order_of_the_procedures(self):
        self.assertEqual([s['procedure'] for s in PLAN['steps']], ['hook_view', 'barb_lodged', 'inject', 'push_through', 'cut_barb', 'back_out', 'clean', 'after'])

    def test_clock_events_sit_in_the_steps_they_belong_to(self):
        st = state.State(PLAN)
        self.assertEqual(st.jolts, [392, 550]); w = T.MASTER_WINDOWS
        self.assertTrue(w['push_through'][0] < T.T_PIERCE < w['push_through'][1] and w['cut_barb'][0] < T.T_CUT < w['cut_barb'][1])
        self.assertAlmostEqual(T.tl(T.T_PIERCE)['phi'], F.TIP_OUT + 3.5, delta=4); self.assertAlmostEqual(T.tl(467)['phi'], F.CUT_PHI, delta=1)
        self.assertEqual(T.tl(T.T_CUT - 1)['cut'], 0.); self.assertEqual(T.tl(T.T_CUT)['cut'], 1.)

    def test_a_toe_plan_still_runs_on_the_toes_own_clock(self):
        toe = json.loads((HERE / 'plans/ingrown_toenail.json').read_text())
        self.assertEqual(state.State(toe).jolts, [443, 475, 507])

    def test_refusals(self):
        for edit, words in ((lambda p: p['steps'][4].update(procedure='bone_saw'), 'procedure'), (lambda p: p['steps'][1]['label'].update(at='heel'), 'label'),
                            (lambda p: p['subject'].update(field='great_toe'), 'field')):
            bad = copy.deepcopy(PLAN); edit(bad)
            self.assertTrue(any(words in found for found in state.problems(bad)), words)


if __name__ == '__main__':
    unittest.main()
