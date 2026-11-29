"""Refusals of plan.py's checker, on the reflux plan with one thing broken. No network: PubMed is checked by `plan.py --check`."""
import copy
import json
import unittest
from pathlib import Path

import plan

GOOD = json.loads((Path(__file__).parent / 'plans/reflux.json').read_text())


class Refusals(unittest.TestCase):
    def broken(self, change):
        bad = copy.deepcopy(GOOD)
        change(bad)
        return ' | '.join(plan.problems(bad, online=False))

    def test_good_plan_passes(self):
        self.assertEqual(plan.problems(GOOD, online=False), [])

    def test_refusals(self):
        cases = {
            'X 과정': lambda p: p.update(title='역류성식도염 진행 과정 #식도'),
            'title: must read': lambda p: p.update(title='역류성식도염의 모든 것 #식도'),
            'steps sum to': lambda p: p['steps'][1].update(frames=140),
            'schema: steps/0/frames': lambda p: p['steps'][0].update(frames=30),
            'a label text appears once': lambda p: p['steps'][3].update(label={'text': '식도 점막', 'at': 'junction'}),
            "action 'dissolve_wall'": lambda p: p['steps'][2].update(actions=[{'do': 'dissolve_wall'}]),
            'height_mm=400 is outside': lambda p: p['steps'][0].update(actions=[{'do': 'surge', 'height_mm': 400, 'times': 1}]),
            'first step': lambda p: p['steps'][0].update(actions=[{'do': 'sphincter', 'state': 'closed'}]),
            "scale 'orbit'": lambda p: p['steps'][5].update(view='orbit:whole'),
            'new_view must be': lambda p: p['steps'][2].update(new_view=False),
            'claim C9 is not in the claims table': lambda p: p['steps'][4].update(claim='C9'),
            'is not claim': lambda p: p['steps'][4].update(pmid='1'),
            'not in the BodyParts3D': lambda p: (p['subject'].update(tube='FJ9999'), [s.update(target='FJ9999') for s in p['steps'] if s['target'] == 'FJ2563']),
            'only for': lambda p: (p['subject'].update(body='FJ2573'), p['steps'][5].update(target='FJ2573')),
            'is not Korean': lambda p: p['steps'][1].update(caption=['LES opens'], keyword='LES'),
            'refused phrase': lambda p: p['steps'][5].update(caption=['반드시 낫는다'], keyword='낫는다'),
            'depicted by no step': lambda p: p['steps'][3].update(claim='C3', pmid='29037470'),
        }
        for expected, change in cases.items():
            with self.subTest(expected):
                self.assertIn(expected, self.broken(change))


if __name__ == '__main__':
    unittest.main()
