"""The carpal-tunnel field: its plan composes, every caption names something on screen, the sound is sparse, and the wound's numbers hold (the blade lies on the ligament, the cut opens behind it)."""
import json
import sys
import unittest
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / 'warehouse'))
import fstate
import soundcheck
from fieldkit import palm as P
from fieldkit import palm_timeline as T

PLAN = json.loads((HERE / 'plans/carpal_tunnel_release.json').read_text())


class Palm(unittest.TestCase):
    def test_plan_composes(self):
        self.assertEqual(fstate.problems(PLAN), [])

    def test_sound_is_sparse_and_irregular(self):
        cues = FieldCues().cues
        self.assertEqual(soundcheck.misses(soundcheck.log_of(cues)), [])

    def test_cut_opens_behind_the_blade(self):
        st = dict(tip_z=0., gap=2., open=1.)
        X = np.array([P.XL, P.XL]); Z = np.array([6., -6.])
        d = P.depth(X, Z, st)
        self.assertGreater(d[0], P.CANAL_FLOOR - .5)      # behind the blade the ligament is parted down to the canal
        self.assertAlmostEqual(d[1], P.LIG_TOP, 1)        # ahead of it the ligament's face is intact

    def test_nerve_is_pinched_then_relaxed(self):
        a1, b1 = P.nerve_profile(-1.5, dict(squeeze=1.)); a0, b0 = P.nerve_profile(-1.5, dict(squeeze=0.))
        self.assertLess(b1, .6 * b0)
        self.assertGreater(a1, a0)

    def test_wrist_section_has_nine_tendons(self):
        self.assertEqual(len(P.TENDONS), 9)


class FieldCues:
    def __init__(self):
        st = fstate.FieldState(PLAN); self.cues = st.sound_cues()


if __name__ == '__main__':
    unittest.main()
