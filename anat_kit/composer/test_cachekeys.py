"""Cache keys hold what a stage reads, and a plan edit costs only the shots it changed."""
import copy
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('COMPOSER_WORK', tempfile.mkdtemp())
HERE = Path(__file__).resolve().parent
os.environ.setdefault('COMPOSER_PLAN', str(HERE / 'fixture_reflux.json'))
sys.path.insert(0, str(HERE))
import cachekeys
import make

PLAN = json.loads((HERE.parents[1] / 'planner/plans/reflux.json').read_text())
PIPE = make.PIPES['tube_into_body']


def keys(plan, changed=None):
    read = Path.read_bytes
    with patch.object(Path, 'read_bytes', lambda p: read(p) + (b'\n#edit' if changed and str(p).endswith(changed) else b'')):
        return cachekeys.stamps(plan, HERE, PIPE, render=dict(width=270, spp=2, fast=True))


class Keys(unittest.TestCase):
    def test_words_and_sources_stale_nothing_that_renders(self):
        edited = copy.deepcopy(PLAN)
        edited['title'] += ' x'; edited['steps'][2]['caption'] = ['다른', '문장이다']; edited['steps'][2]['keyword'] = '문장'; edited['claims'][0]['text'] = 'changed'
        self.assertEqual(keys(PLAN), keys(edited))

    def test_an_action_edit_stales_meshes_scene_and_sound_but_not_the_plates_stamp(self):
        edited = copy.deepcopy(PLAN); edited['steps'][3]['actions'][0]['height_mm'] = 45
        a, b = keys(PLAN), keys(edited)
        self.assertNotEqual((a['geometry'], a['scene'], a['audio']), (b['geometry'], b['scene'], b['audio']))
        self.assertEqual(a['plates'], b['plates'])      # which shots follow is step_keys' business

    def test_each_stage_follows_its_own_code_only(self):
        base = keys(PLAN)
        self.assertEqual(base, keys(PLAN, 'compose.py'))      # captions are composed after everything is cached
        self.assertEqual(base, keys(PLAN, 'proc.py'))
        self.assertNotEqual(base['plates'], keys(PLAN, 'render.py')['plates']); self.assertEqual(base['geometry'], keys(PLAN, 'render.py')['geometry'])
        self.assertNotEqual(base['scene'], keys(PLAN, 'build.py')['scene']); self.assertEqual(base['geometry'], keys(PLAN, 'build.py')['geometry'])
        self.assertNotEqual(base['audio'], keys(PLAN, 'audio.py')['audio']); self.assertEqual(base['plates'], keys(PLAN, 'audio.py')['plates'])
        self.assertNotEqual(base['geometry'], keys(PLAN, 'geometry.py')['geometry'])

    def test_a_step_edit_changes_its_own_key_and_the_later_ones_only(self):
        before = cachekeys.step_keys(PLAN)
        edited = copy.deepcopy(PLAN); edited['steps'][3]['actions'][0]['height_mm'] = 45
        after = cachekeys.step_keys(edited)
        self.assertEqual(before[:3], after[:3]); self.assertTrue(all(a != b for a, b in zip(before[3:], after[3:])))
        words = copy.deepcopy(PLAN); words['steps'][3]['caption'] = ['x']
        self.assertEqual(before, cachekeys.step_keys(words))
        view = copy.deepcopy(PLAN); view['steps'][4]['view'] = 'macro:junction'
        self.assertNotEqual(before[3], cachekeys.step_keys(view)[3])      # the camera eases toward the next view


class Plates(unittest.TestCase):
    def fill(self, cache, plan):
        n = sum(s['frames'] for s in plan['steps'])
        for d in ('draft', 'draft_alt'): (cache / d).mkdir(parents=True, exist_ok=True)
        for f in range(n): (cache / 'draft' / f'{f:04d}.png').write_bytes(b'x')
        for f in range(n - 20, n - 2): (cache / 'draft_alt' / f'{f:04d}.png').write_bytes(b'x')
        a = 0
        for s in plan['steps'][1:]:
            a += plan['steps'][plan['steps'].index(s) - 1]['frames']
            for f in range(a - 16, a): (cache / 'draft_alt' / f'{f:04d}.png').write_bytes(b'x')
        return n

    def test_only_the_changed_shots_and_those_after_them_are_rendered_again(self):
        cache = Path(tempfile.mkdtemp()); (cache / 'tune.json').write_text('{"backdrop": 1}'); (cache / 'grade.json').write_text('{}')
        make.drop_stale_plates(cache, PLAN); n = self.fill(cache, PLAN)      # no record: everything is unknown and goes; then the plates are rendered
        make.drop_stale_plates(cache, PLAN); self.assertEqual(len(list((cache / 'draft').glob('*.png'))), n)      # same plan: nothing goes
        edited = copy.deepcopy(PLAN); edited['steps'][4]['actions'][0]['height_mm'] = 99
        start = sum(s['frames'] for s in PLAN['steps'][:4])
        make.drop_stale_plates(cache, edited)
        left = sorted(int(p.stem) for p in (cache / 'draft').glob('*.png'))
        self.assertEqual(left, list(range(start)))      # steps 0-3 keep their plates
        self.assertTrue((cache / 'draft_alt' / f'{start - 160:04d}.png').exists())      # the dissolve into step 3 (frames 404-419) is untouched
        self.assertFalse((cache / 'draft_alt' / f'{start - 6:04d}.png').exists())      # the dissolve into step 4 goes with it
        make.drop_stale_plates(cache, edited); self.fill(cache, edited)
        (cache / 'grade.json').write_text('{"gamma": 1.2}')      # another grade: every plate is another picture
        make.drop_stale_plates(cache, edited); self.assertEqual(list((cache / 'draft').glob('*.png')), [])


if __name__ == '__main__':
    unittest.main()
