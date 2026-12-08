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


class Facing(unittest.TestCase):
    def state(self):
        st = object.__new__(pstate.PartState); st.d0 = np.array([1., 0, 0]); st.up = np.array([0, 0, 1.]); st.right = np.array([0, 1., 0]); return st

    def test_a_cutter_and_an_implant_meet_the_work_face_on_and_a_needle_comes_in_slanted(self):
        st = self.state(); base = dict(index=0, step=1, start=100, end=200, params=dict(depth_mm=6, radius_mm=8), at=[0, 0, 0], axis=[0, 1, 0], into=[-1., 0, 0], target=None)
        facing = st.tool_pose(dict(base, family='trephine', instrument='cranial_trephine'), 150)[1]
        slanted = st.tool_pose(dict(base, family='insert', instrument='aspiration_needle', into=[-.6, 0, -.8]), 150)[1]
        robot = st.tool_pose(dict(base, family='insert', instrument='insertion_needle'), 150)[1]
        self.assertGreater(float(robot @ st.d0), .45)                   # the robot's needle head comes down the opening toward the cortex, not across the field
        self.assertGreater(float(facing @ st.d0), .45)                 # its round face looks toward the lens, tilted up so the cut round it is seen
        self.assertLess(float(slanted @ st.d0), .3)                    # a needle stands up from the work

    def test_sound_is_one_window_for_each_event_and_a_kind_of_event_is_one_recording(self):
        st = object.__new__(pstate.PartState); st.N = 1800
        st.actions = [dict(family='incise', start=10, end=200), dict(family='thread', start=300, end=480), dict(family='insert', start=900, end=1000, instrument='insertion_needle'),
                      dict(family='insert', start=1100, end=1200, instrument='neural_implant'), dict(family='trephine', start=1300, end=1500)]
        cues = st.sound_cues()
        self.assertEqual([c[2] for c in cues], ['slice', 'tick', 'pierce', 'snap', 'drill'])          # a blade, a thread, a needle touching, an implant clicking home, a drill turning in bone: five kinds, five recordings
        self.assertEqual([(a, b) for a, b, _ in cues], [(22, 64), (312, 320), (912, 924), (1112, 1121), (1312, 1402)])      # each sounds at its contact (12 frames into the step) for as long as a contact does (event_cues.HOLD_S), never for the whole step


class DepositSurface(unittest.TestCase):
    def test_every_point_a_deposit_can_settle_on_is_bare_target_surface(self):
        import parts
        h = .5; axes = [np.arange(-12, 12, h)] * 3; x, y, z = np.ix_(*axes)
        tooth = 6 - np.sqrt(x ** 2 + y ** 2 + z ** 2)                         # the target
        gum = np.minimum(9 - np.sqrt(x ** 2 + y ** 2 + (z + 7) ** 2), 20 + 0 * x)   # another tissue wrapping its lower half
        base = parts.deposit_base(tooth, gum, h)
        spots = np.abs(base) < 1.5 * h                                        # exactly what primitives.field settles pieces on
        self.assertTrue(spots.any())
        self.assertTrue((np.abs(tooth[spots]) < 1.5 * h).all())               # on the target's surface
        self.assertTrue((gum[spots] <= -1.5 * h).all())                       # and never in or against the other tissue
        self.assertGreater(np.broadcast_to(z, tooth.shape)[spots].min(), -2.5)     # so only above the gumline


class Removal(unittest.TestCase):
    def test_a_crust_is_there_from_the_start_and_comes_off_as_the_scaler_works(self):
        st = object.__new__(pstate.PartState); st.lm = dict(parts=[dict(lo=[0, 0, 0], hi=[10, 10, 12], slot='tooth')])
        scaler = dict(index=0, step=1, start=100, end=200, name='remove_calculus', family='ablate', words='remove_calculus tartar is scraped', instrument='dental_scaler',
                      params=dict(radius_mm=3, length_mm=10), at=[0, 0, 0], axis=[1, 0, 0], into=[0, 1, 0], target=0, on=0)
        st.actions = [scaler]; st._removals()
        crust = st.actions[1]
        self.assertTrue(crust['implicit'] and crust['family'] == 'deposit' and crust['params']['size_mm'] <= .6)
        self.assertEqual(st.shown(crust, 50), 'final')                         # whole before the scaler arrives
        self.assertEqual(st.shown(crust, 150), 'frame'); self.assertAlmostEqual(st.progress(crust, 150), 1 - st.progress(scaler, 150))
        self.assertIsNone(st.shown(crust, 250))                                # gone after
        (thrown,) = st.shards()                                                # and what it breaks into flies from the scaler's tip
        self.assertEqual((thrown['kind'], thrown['tool'], thrown['deposit']), ('shard', 0, 1))
        self.assertTrue(2 * crust['params']['count'] <= thrown['count'] <= 5 * crust['params']['count'])     # two to five shards a piece
        self.assertTrue(scaler['spares'] and scaler['target'] is None)         # the scaler takes the crust and leaves the tooth's own mesh alone
        self.assertEqual((thrown['start'], thrown['end']), (100, 200))


class Aspiration(unittest.TestCase):
    def test_a_needle_put_in_draws_out_the_crystals_laid_there_and_adds_no_crust_of_its_own(self):
        st = object.__new__(pstate.PartState); st.lm = dict(parts=[dict(lo=[0, 0, 0], hi=[20, 20, 60], slot='bone')])
        common = dict(at=[0, 0, 0], axis=[1, 0, 0], into=[0, 1, 0], on=0, target=None)
        crystals = dict(index=0, step=0, start=0, end=100, name='deposit_urate_crystals', family='deposit', words='urate crystals', instrument=None, params=dict(count=40, size_mm=1, spread_mm=6), **common)
        needle = dict(index=1, step=2, start=300, end=400, name='insert_needle', family='insert', words='a needle goes in', instrument='aspiration_needle', params=dict(depth_mm=8, radius_mm=1), **common)
        st.actions = [crystals, needle]; st._removals()
        self.assertEqual(len(st.actions), 2); self.assertEqual(crystals['removed_by'], 1)
        self.assertEqual(st.shown(crystals, 200), 'final'); self.assertEqual(st.shown(crystals, 350), 'frame'); self.assertIsNone(st.shown(crystals, 450))
        self.assertEqual(st.shards()[0]['tool'], 1)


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
        self.assertEqual((got['count'], got['size_mm'], got['spread_mm']), (90, .6, 5.4))
        self.assertEqual(pstate.deposit_limits(dict(count=400, size_mm=2, spread_mm=14), 12., 'tooth')['count'], 140)

    def test_every_tissue_caps_a_piece_by_its_own_size(self):
        got = pstate.deposit_limits(dict(count=14, size_mm=3, spread_mm=16, shape='round'), 110., 'organ')       # a stone in a kidney
        self.assertEqual((got['count'], got['size_mm'], got['spread_mm']), (14, 2.2, 16.))
        self.assertEqual(pstate.deposit_limits(dict(count=120, size_mm=3, spread_mm=12, shape='needle'), 65., 'bone')['size_mm'], 1.3)      # the 통풍 plan's crystals on the toe bone


if __name__ == '__main__':
    unittest.main()
