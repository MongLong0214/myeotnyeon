"""The restorative case stays inside what the owner approved: macro on the action, things flying, no banned caption text."""
import json
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[1] / 'layout'))
import shots
import operative_captions as oc

CASE = json.loads((HERE / 'restorative_case.json').read_text())


class Restorative(unittest.TestCase):
    def test_the_opening_and_every_instrument_frame_are_macro(self):
        macro = CASE['macro']
        self.assertLessEqual(shots.pose(*shots.shot_of(0))[0], macro['hook_field_mm'])
        for a, b in macro['action_frames']:
            worst = max(shots.pose(*shots.shot_of(f))[0] for f in range(a, b + 1))
            self.assertLessEqual(worst, macro['action_field_mm'], f'frames {a}-{b} are {worst:.1f} mm high')

    def test_the_rejected_calm_camera_would_fail(self):
        calm = [(60, 23.0, -.10, 4.6, .16, .17), (200, 17.6, -.30, 5.1, -.03, .24), (290, 16.6, -.35, 5.15, -.13, .29), (400, 19.6, -.45, 5.2, -.23, .23)]   # draft 4
        kept, shots.SHOTS['lesion'] = shots.SHOTS['lesion'], calm
        try:
            self.assertGreater(max(shots.pose('lesion', f)[0] for f in range(216, 352)), CASE['macro']['action_field_mm'])
        finally:
            shots.SHOTS['lesion'] = kept

    def test_debris_and_coolant_fly_while_the_bur_cuts(self):
        counts = [int(n) for n in re.findall(r"^for i in range\((\d+)\):\s+# (?:coolant|dark slurry|pieces)", (HERE / 'build.py').read_text(), re.M)]
        self.assertEqual(len(counts), 3)
        self.assertGreaterEqual(sum(counts), CASE['macro']['min_flying_pieces'])

    def test_every_caption_choice_is_allowed_on_screen_and_cited_where_it_claims(self):
        for step in CASE['steps']:
            for text, word in step['captions']:
                oc.refuse_banned(*text.split('|'))
                self.assertIn(word, text.replace('|', ' '))
        claims = [s['step'] for s in CASE['steps'] if s['step'] not in ('title', 'finish', 'restored')]
        self.assertTrue(all(s.get('pmid') for s in CASE['steps'] if s['step'] in claims))

    def test_caption_frames_follow_the_dissolves(self):
        frames = [s['frame'] for s in CASE['steps']]
        self.assertEqual(frames, sorted(frames))
        for a, b in shots.DISSOLVES[:-1]:
            self.assertIn(b, frames)


if __name__ == '__main__':
    unittest.main()
