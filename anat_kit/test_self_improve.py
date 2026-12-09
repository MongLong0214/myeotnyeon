"""Regression tests for the self-improving loop: capture, tool findings, the nightly's open-class list, and the tool bugs of 9 Dec 2026."""
import json
import sys
import tempfile
import tracemalloc
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

KIT = Path(__file__).resolve().parent
for p in (KIT, KIT / 'composer', KIT / 'gates', KIT.parent / 'planner'):
    sys.path.insert(0, str(p))
import improve
import improvement_log


class LoopTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); d = Path(self.tmp.name)
        self.patches = [mock.patch.object(improvement_log, 'FACTORY', d), mock.patch.object(improvement_log, 'LOG', d / 'findings.jsonl'),
                        mock.patch.object(improve, 'FACTORY', d)]
        for p in self.patches: p.start()
        self.d = d

    def tearDown(self):
        for p in self.patches: p.stop()
        self.tmp.cleanup()

    def test_capture_one_liner_takes_the_episode_movie_as_evidence(self):
        ep = self.d / 'ep'; ep.mkdir(); (ep / 'draft_send.mp4').write_bytes(b'movie')
        row = improve.capture(str(ep), 'tube floats above the skin', 'f600-f700')
        got = improvement_log.records()
        self.assertEqual([r['id'] for r in got], [row['id']])
        self.assertEqual(got[0]['source'], 'cto'); self.assertTrue(got[0]['media'].endswith('draft_send.mp4')); self.assertEqual(got[0]['location'], 'f600-f700')

    def test_guard_kills_of_this_project_become_tool_findings(self):
        log = self.d / 'guard.log'
        log.write_text('2026-12-09 09:04:09 KILLED mem-guard killed Blender pid=1 rss=8.4GB cwd=/Users/x/worktrees/verdict-kr/trach (SIGTERM) cmd=/B -b -P /w/anat_kit/composer/build_parts.py\n'
                       '2026-12-09 08:45:30 KILLED mem-guard killed swift-frontend pid=2 rss=11GB cwd=/Users/x/worktrees/other (SIGTERM) cmd=/s\n')
        rows = improve.guard_kills(log)
        self.assertEqual(len(rows), 1); self.assertEqual(rows[0]['source'], 'tool'); self.assertIn('build_parts.py', rows[0]['description'])

    def test_recurring_unenforced_class_is_the_top_item_and_posted_once(self):
        classes = {'a': dict(id='a', enforcement={'type': 'unenforced'}, recurrence={'episodes': ['x', 'y']}),
                   'b': dict(enforcement={'type': 'gate', 'check': 'sheet_defects', 'calibration': 'unseparated'}),
                   'c': dict(enforcement={'type': 'unenforced'})}
        lines = improve.open_classes(classes, {'c': [{}]})
        self.assertIn('a', lines[0]); self.assertIn('c', lines[1]); self.assertIn('b', lines[2])
        with mock.patch.object(improve.subprocess, 'run') as run:
            improve.post_gaps(lines); improve.post_gaps(lines)
            self.assertEqual(run.call_count, 1)
            improve.post_gaps(lines[:1])
            self.assertEqual(run.call_count, 2)

    def test_make_records_misses_and_tool_failures(self):
        import make
        work = KIT.parent / '.astra-work' / 'test_self_improve_work'
        work.mkdir(parents=True, exist_ok=True)
        try:
            make.record_findings(dict(misses=['sheet: black void inside the subject'], blocked='x', stage='parts', error='Timeout'), work)
        finally:
            work.rmdir()
        got = improvement_log.records()
        self.assertEqual(sorted(r['source'] for r in got), ['gate', 'tool'])


class ToolBugRegressions(unittest.TestCase):
    def test_a_changed_tune_drops_the_stale_probe(self):
        import make
        with tempfile.TemporaryDirectory() as d:
            cache = Path(d); (cache / 'probe').mkdir(); (cache / 'probe.json').write_text('{}')
            make.plan_values_to_probe(cache, dict(tune={'backdrop': 0.2}))
            self.assertFalse((cache / 'probe.json').exists())
            (cache / 'probe.json').write_text('{}')
            make.plan_values_to_probe(cache, dict(tune={'backdrop': 0.2}))
            self.assertTrue((cache / 'probe.json').exists(), 'the same tune keeps the probe')
            make.plan_values_to_probe(cache, dict(tune={'backdrop': 0.3}))
            self.assertFalse((cache / 'probe.json').exists(), 'another tune value is another probe input')
            self.assertEqual(json.loads((cache / 'tune.json').read_text()), {'backdrop': 0.3})

    def test_banded_distance_holds_peak_memory_and_matches(self):
        import parts
        occ = np.zeros((60, 60, 400), bool); occ[10:50, 10:50, 20:380] = True
        tracemalloc.start(); full = parts.signed(occ, 1.); _, peak_full = tracemalloc.get_traced_memory(); tracemalloc.stop()
        tracemalloc.start(); band = parts.signed(occ, 1., band=12); _, peak_band = tracemalloc.get_traced_memory(); tracemalloc.stop()
        near = np.abs(full) < 8
        self.assertLess(np.abs(full - band)[near].max(), 0.5)
        self.assertLess(peak_band, peak_full * 0.6)

    def test_whole_body_skin_is_cropped_to_the_camera_box(self):
        import parts
        fr = dict(parts=[dict(name='skin', lo=[-300, -200, -900], hi=[300, 200, 900]), dict(name='trachea', lo=[-10, -10, -20], hi=[10, 10, 20])], scales={'mid': (175., 112.)})
        grid = parts.hero_grid(fr, fr['parts'][0])
        self.assertLess(np.prod([len(a) for a in grid]), 30e6)

    def test_lint_lists_sound_with_the_other_refusals(self):
        import plan as planner
        p = json.loads((KIT / 'composer/plans/ingrown_toenail.json').read_text())
        p['steps'][0]['frames'] += 1                  # a timing refusal
        with mock.patch('soundcheck.misses', return_value=['recording 1 recurs every 165 frames']):
            found = planner.problems(p)
        self.assertTrue(any(m.startswith('timing') for m in found), found)
        self.assertTrue(any(m.startswith('soundcheck') for m in found), found)


class SafeZone(unittest.TestCase):
    def test_captions_in_the_button_bands_are_refused(self):
        import deliver_check
        with tempfile.TemporaryDirectory() as d:
            movie = Path(d) / 'draft.mp4'
            (Path(d) / 'caption_boxes_draft.json').write_text(json.dumps({'0': [[108, 292, 972, 525]]}))
            self.assertEqual(deliver_check.safe_zone(movie), [])
            (Path(d) / 'caption_boxes_draft.json').write_text(json.dumps({'0': [[108, 1600, 972, 1700]], '1': [[600, 1100, 1040, 1200]]}))
            self.assertEqual(len(deliver_check.safe_zone(movie)), 2)


class SheetDefects(unittest.TestCase):
    def test_void_inside_the_subject_is_found_and_background_is_not(self):
        import sheet_defects as sd
        f = np.full((1, sd.H, sd.W, 3), 170, np.uint8)
        self.assertEqual(sd.void(f), 0.0)
        f[0, 300:360, 100:170] = 5
        self.assertGreater(sd.void(f), 0.02)
        g = np.full((1, sd.H, sd.W, 3), 170, np.uint8); g[0, 200:, :60] = 5      # backdrop at the frame edge
        self.assertEqual(sd.void(g), 0.0)

    def test_blood_reads_a_wet_area_not_thin_lines(self):
        import sheet_defects as sd
        f = np.full((1, sd.H, sd.W, 3), 170, np.uint8)
        lines = f.copy(); lines[0, 300:400:8, 50:200] = (170, 30, 30)
        pool = f.copy(); pool[0, 300:360, 80:180] = (170, 30, 30)
        self.assertLess(sd.blood(lines, 0), 0.001); self.assertGreater(sd.blood(pool, 0), 0.02)


if __name__ == '__main__':
    unittest.main()
