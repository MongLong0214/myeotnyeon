import json
import math
import sys
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'templates/body'))
import finish


class Look(unittest.TestCase):
    def test_finish_is_repeatable_and_keeps_the_frame_size(self):
        frame = np.random.default_rng(0).integers(0, 255, (96, 54, 3), dtype=np.uint8)
        a, b = finish.camera_finish(frame, seed=3, case=2, vary=1), finish.camera_finish(frame, seed=3, case=2, vary=1)
        self.assertTrue(np.array_equal(a, b))
        self.assertEqual(a.shape, frame.shape)
        self.assertFalse(np.array_equal(a, finish.camera_finish(frame, seed=3, case=5, vary=1)))

    def test_without_variation_every_case_is_the_same_camera(self):
        self.assertEqual(finish.camera_case(1, 0), finish.camera_case(9, 0))
        self.assertEqual(finish.camera_case(1, 0)['gain'], 1.0)

    def test_tissue_radii_follow_the_catalogued_m13_coefficients(self):
        optics = json.loads((HERE / 'recipe.json').read_text())['optics_mm']
        assets = json.loads((HERE.parent / 'library/catalog.json').read_text())['assets']
        for name in ('gingiva', 'dentin'):
            cm = assets['tissue_' + name]['optics_cm']
            want = [10 / math.sqrt(3 * cm[b]['mua'] * (cm[b]['mua'] + cm[b]['musp'])) for b in ('red', 'green', 'blue')]
            for got, expected in zip(optics[name], want):
                self.assertAlmostEqual(got, expected, delta=.02 * expected)
        # M13 tabulates 0.17 cm for gum at 550 nm.
        self.assertAlmostEqual(optics['gingiva'][1], 1.7, delta=.1)

    def test_values_outside_the_closed_choices_fall_back_and_are_counted(self):
        import trial
        stages = trial.LIB['cases']['skin_incision']['stages']
        good = dict(hook=trial.LIB['cases']['skin_incision']['hooks'][1], patient='deep',
                    steps=[dict(stage=s, caption=trial.LIB['stages'][s]['captions'][-1]) for s in stages])
        recipe, fallback = trial.resolve('skin_incision', good)
        self.assertEqual((fallback, recipe['patient'], len(recipe['steps'])), (0, 'deep', len(stages)))
        bad = dict(good, patient='blue', steps=good['steps'][:-1] + [dict(stage=stages[-1], caption='made up')])
        recipe, fallback = trial.resolve('skin_incision', bad)
        self.assertEqual(fallback, 2)
        self.assertEqual(recipe['steps'][-1]['caption'], trial.LIB['stages'][stages[-1]]['captions'][0])


if __name__ == '__main__':
    unittest.main()
