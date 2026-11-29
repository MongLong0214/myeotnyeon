"""python anat_kit/composer/test_instruments.py"""
import unittest

import numpy as np

import pstate

ACTIONS = [dict(index=0, name='remove_calculus', family='ablate', instrument='dental_scaler'), dict(index=1, name='deposit_plaque', family='deposit', instrument=None),
           dict(index=2, name='drill_bone', family='bore', instrument=None)]


class Gate(unittest.TestCase):
    def test_a_tooled_action_without_its_instrument_in_the_scene_fails_and_an_untooled_one_does_not(self):
        self.assertEqual(pstate.missing_instruments(ACTIONS[:2], {'0': 'Instrument: dental_scaler'}), [])
        missing = pstate.missing_instruments(ACTIONS, {'0': 'Instrument: dental_scaler'})
        self.assertEqual(len(missing), 1); self.assertIn('drill_bone', missing[0])
        self.assertEqual(len(pstate.missing_instruments(ACTIONS, {})), 2)          # the scaler was asked for and not drawn: that fails too

    def test_a_plan_whose_tooled_action_names_no_shelf_instrument_is_refused_before_anything_is_built(self):
        sets, primitives, _ = pstate.shelf()
        name, held = next((k, v) for k, v in sets.items() if len(v['source']['parts']) >= 1 and not v.get('superseded_by'))
        tooled = next(k for k, v in primitives.items() if v['family'] in pstate.TOOLED)
        part = held['source']['parts'][0]['part']
        step = dict(id='a', frames=900, caption=['가', '나'], keyword='가', view=f'macro:part:{part}', pmid='12345678', actions=[dict(do=tooled, at=f'part:{part}')])
        plan = dict(subject=dict(kind='part_set', set=name), steps=[step])
        self.assertTrue(any('is done with an instrument' in r for r in pstate.problems(plan)))
        step['actions'][0]['instrument'] = sorted(pstate.instruments())[0]
        self.assertFalse(any('is done with an instrument' in r for r in pstate.problems(plan)))


class Pose(unittest.TestCase):
    def test_the_tip_follows_the_action_comes_in_and_leaves_and_is_absent_outside_its_step(self):
        st = object.__new__(pstate.PartState); st.d0 = np.array([0, -1., 0]); st.up = np.array([0, 0, 1.]); st.right = np.array([1., 0, 0])
        a = dict(index=0, step=1, start=100, end=200, family='ablate', instrument='dental_scaler', params=dict(length_mm=20, radius_mm=2), at=[0, 0, 0], axis=[1, 0, 0], into=[0, 1, 0], target=0)
        self.assertIsNone(st.tool_pose(a, 99)); self.assertIsNone(st.tool_pose(a, 200))
        far, mid, late = (st.tool_pose(a, t)[0] for t in (100, 150, 185))
        self.assertGreater(np.linalg.norm(far), 40)                                  # arriving from outside the work
        self.assertLess(abs(mid[0] - 10.2), 1.5); self.assertLess(np.linalg.norm(mid - [mid[0], 0, 0]), 1.5)   # half-way along the track, on the surface
        self.assertGreater(late[0], mid[0])
        self.assertAlmostEqual(float(np.linalg.norm(st.tool_pose(a, 150)[1])), 1.)


class Shelf(unittest.TestCase):
    def test_an_oral_scene_is_the_approved_mouth_and_the_single_tooth_is_refused(self):
        sets, _, _ = pstate.shelf()
        self.assertEqual(sets['molar_tooth_site']['superseded_by'], 'mouth_molar_row')
        self.assertIn('mouth_molar_row', pstate.problems(dict(subject=dict(kind='part_set', set='molar_tooth_site'), steps=[dict(id='a')]))[0])
        import warehouse as W
        offered = {s['set'] for s in W.offer(W.composer_vocabulary())['subjects']['part_set']['supported']}
        self.assertIn('mouth_molar_row', offered)
        self.assertFalse(offered & {'molar_tooth_site', 'tooth_crown_site', 'anorectal_junction', 'ear_canal_site', 'incisor_tooth_site'})


class RealMeshes(unittest.TestCase):
    def test_the_scaler_meets_the_work_with_its_tip_not_its_handle(self):
        import warehouse as W
        v = pstate.working_end(np.load(W.STORE / 'assets/dental_scaler/part0.npz')['v'])
        low = v[v[:, 2] < v[:, 2].min() + .06 * np.ptp(v[:, 2])]; high = v[v[:, 2] > v[:, 2].max() - .06 * np.ptp(v[:, 2])]
        self.assertLess(np.sort(np.ptp(low[:, :2], axis=0))[0], 3.)                 # the curved tip, 2.1 mm
        self.assertGreater(np.sort(np.ptp(high[:, :2], axis=0))[0], 9.)             # the handle, 9.5 mm
        self.assertLess(float(np.linalg.norm(v[v[:, 2].argmin()])), 1.)             # and the tip is the origin the pose moves


class Deposits(unittest.TestCase):
    def test_plaque_on_a_tooth_is_a_crust_not_balls(self):
        got = pstate.deposit_limits(dict(count=90, size_mm=2, spread_mm=14, shape='round'), 12., 'tooth')       # the first 스케일링 plan's numbers
        self.assertEqual((got['count'], got['size_mm'], got['spread_mm']), (60, .6, 5.4))

    def test_a_stone_in_a_kidney_keeps_a_stone_size(self):
        got = pstate.deposit_limits(dict(count=14, size_mm=3, spread_mm=16, shape='round'), 110., 'organ')
        self.assertEqual((got['count'], got['size_mm'], got['spread_mm']), (14, 3., 16.))


if __name__ == '__main__':
    unittest.main()
