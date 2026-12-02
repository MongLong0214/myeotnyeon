"""The sound of a film: sparse, tied to what is on screen, no recording on a metronome. The old cue rule (a recording every 34 frames through every step) must fail the check;
the hematoma film's cues must pass and each must sit on its event. No audio and no Blender: `python -m unittest test_soundcheck` from anat_kit/composer."""
import json
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ.setdefault('COMPOSER_PLAN', str(HERE / 'plans/subungual_hematoma.json'))
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent / 'warehouse'))
import fstate
import soundcheck
from fieldkit import nail_timeline as T

NAIL = json.loads((HERE / 'plans/subungual_hematoma.json').read_text())
FISH = json.loads((HERE / 'plans/fishhook_fingertip.json').read_text())


class Check(unittest.TestCase):
    def test_more_than_four_uses_of_a_recording_fail(self):
        log = [dict(cue='wet', recording='211605', f0=f, f1=f + 10) for f in (0, 50, 130, 220, 400)]
        self.assertTrue(any('5 times' in m for m in soundcheck.misses(log)))

    def test_a_regular_interval_fails_even_with_few_uses(self):
        log = [dict(cue='wet', recording='211605', f0=f, f1=f + 10) for f in (100, 200, 300)]
        self.assertTrue(any('metronome' in m for m in soundcheck.misses(log)))

    def test_irregular_sparse_uses_pass(self):
        log = [dict(cue='wet', recording='211605', f0=f, f1=f + 10) for f in (100, 240, 280)]
        self.assertEqual(soundcheck.misses(log), [])

    def test_the_old_cue_rule_fails(self):
        """The fishhook's mix: the same wet recording every 34 frames in every step. The check refuses it (that published film is left alone; a new one would be refused)."""
        st = fstate.FieldState(FISH)
        old = [(f, min(hi - 1, f + 16), 'wet') for lo, hi in zip(st.starts, st.ends) for f in range(lo + 8, hi - 10, 34)]
        self.assertEqual(soundcheck.misses(soundcheck.log_of(st.sound_cues())), [])
        found = soundcheck.misses(soundcheck.log_of(old))
        self.assertTrue(any('times in 30 s' in m for m in found), found); self.assertTrue(any('metronome' in m or 'every' in m for m in found) or len(old) > 20, found)


class Hematoma(unittest.TestCase):
    cues = fstate.FieldState(NAIL).sound_cues()

    def test_the_cues_pass_the_check(self):
        self.assertEqual(soundcheck.misses(soundcheck.log_of(self.cues)), [])

    def test_it_is_sparse(self):
        self.assertLessEqual(len(self.cues), 12)
        by = {}
        for a, b, c in self.cues: by[soundcheck.RECORDINGS[c]] = by.get(soundcheck.RECORDINGS[c], 0) + 1
        self.assertLessEqual(max(by.values()), 3)

    def test_each_cue_sits_on_its_event(self):
        st = fstate.FieldState(NAIL); at = lambda name: [a for a, b, c in self.cues if c == name]
        self.assertEqual(at('pop'), [int(round(st.film_frame(T.T_PIERCE)))])                      # the wire goes through
        self.assertTrue(all(abs(a - st.film_frame(T.T_TOUCH)) < 60 for a in at('sizzle')))        # while it burns on the plate
        self.assertEqual(at('heart'), [0]); heart = next(b for a, b, c in self.cues if c == 'heart')
        self.assertGreater(heart, T.T_PIERCE); self.assertLess(heart, T.T_PIERCE + 60)            # the throb stops when the pressure is let out
        self.assertTrue(all(T.T_PIERCE < a < T.T_PIERCE + 100 for a in at('weld')))               # blood welling out
        self.assertTrue(all(668 <= a < 752 for a in at('dab')))                                   # the cotton step
        self.assertFalse([c for a, b, c in self.cues if c in ('wet', 'fizz', 'rush')])            # no filler


if __name__ == '__main__':
    unittest.main()
