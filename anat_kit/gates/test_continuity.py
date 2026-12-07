import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import json

import continuity
from continuity import judge

CLIPS = Path(__file__).resolve().parent / 'fixtures/continuity'


class Continuity(unittest.TestCase):
    def test_returning_tooth_and_forceps_block(self):
        # Measured on the decoded 7.5 extraction terminal; the clips stay local.
        # Programme frames 357, 369 and 381 of the 7.5 extraction trial, offset by 348.
        self.assertEqual([p['frame'] for p in judge(json.loads((CLIPS / 'extraction_returning_tooth.json').read_text()))], [9, 21, 33])

    def test_planned_cuts_and_a_fast_retractor_pass(self):
        self.assertEqual(judge(json.loads((CLIPS / 'planned_cuts_fast_retractor.json').read_text())), [])


class Pacing(unittest.TestCase):
    def test_a_cut_changes_half_the_picture_and_a_fast_instrument_does_not(self):
        steps, changed = [2.0] * 89, [0.02] * 89
        steps[29], changed[29] = 45.0, 0.8      # a new picture at frame 30
        steps[59], changed[59] = 14.0, 0.3      # an instrument crossing a third of the frame
        measured = dict(steps=steps, changed=changed)
        self.assertEqual(continuity.cuts(measured), [30])
        measured['replaced'] = [30, 61, 70]
        self.assertEqual(continuity.pacing(measured, 30.0), dict(cut_rate=20.0, shortest_shot=1.0, median_shot=1.5, replace_rate=60.0))


class DeclaredCuts(unittest.TestCase):
    """A lasting one-frame change is a defect unless the maker declared a cut there."""

    def setUp(self):
        import yaml
        self.kit = Path(__file__).resolve().parents[1]
        self.data = json.loads((CLIPS.parent / 'undeclared-one-frame-changes/measurement.json').read_text())['movies']
        self.rows = [r for r in yaml.safe_load((self.kit / 'defects.yaml').read_text()) if r['enforcement'].get('check') == 'undeclared_change']

    def test_a_declared_cut_is_not_flagged_and_the_same_change_elsewhere_is(self):
        quiet = [[f, 0.0, 0] for f in range(2, 40)]
        measured = dict(pixels=129600, rows=quiet[:18] + [[20, 90000.0, 1300]] + quiet[19:])
        self.assertEqual(continuity.judge_steps(measured), [20])
        self.assertEqual(continuity.judge_steps(measured, [21]), [])
        self.assertEqual(continuity.judge_steps(measured, [30]), [20])
        # Steady fast motion repeats in the neighbouring frames and is not a step.
        moving = dict(pixels=129600, rows=[[f, 90000.0, 1300] for f in range(2, 40)])
        self.assertEqual(continuity.judge_steps(moving), [])

    def test_each_class_names_a_frame_the_scan_flags_in_its_own_movie(self):
        self.assertTrue(self.rows)
        by_digest = {m['sha256']: m for m in self.data.values()}
        for row in self.rows:
            with self.subTest(row['id']):
                movie = by_digest[row['evidence']['source_sha256']]
                frame = int(row['evidence']['location'][1:])
                self.assertIn(frame, movie['flagged'])
                self.assertFalse(any(abs(frame - cut) <= continuity.STEP['near'] for cut in movie['declared']))

    def test_an_instrument_in_continuous_motion_is_carried_by_the_flow(self):
        record = json.loads((CLIPS.parent / 'undeclared-one-frame-changes/instrument_motion.json').read_text())
        self.assertFalse(set(record['carried']) & set(record['flagged']))
        self.data = {record['movie']: record}
        self.test_recorded_flags_are_what_the_cited_movies_measure()

    def test_recorded_flags_are_what_the_cited_movies_measure(self):
        import hashlib
        seen = 0
        for name, record in self.data.items():
            movie = self.kit.parent / name
            if not movie.is_file() or hashlib.sha256(movie.read_bytes()).hexdigest() != record['sha256']:
                continue
            seen += 1
            self.assertEqual(continuity.judge_steps(continuity.measure_steps(movie), record['declared']), record['flagged'])
        if not seen:
            self.skipTest('the cited movies are not on this machine')

    def test_every_approved_master_on_this_machine_has_no_undeclared_change(self):
        import approved_bar
        src = json.loads(approved_bar.SOURCES.read_text())
        seen = 0
        for row in src['approved']:
            movie = Path(src['root']) / row['file']
            if movie.is_file():
                seen += 1
                self.assertEqual(continuity.undeclared(movie, approved_bar.CUTS), [], row['file'])
        if not seen:
            self.skipTest('the approved masters are not on this machine')

    def test_a_movie_nobody_declared_is_reported_as_such(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as temp:
            movie = Path(temp) / 'new.mp4'
            movie.write_bytes(b'not a listed movie')
            self.assertIsNone(continuity.declared(movie, Path(temp) / 'none.json'))
            movie.with_suffix('.cuts.json').write_text(json.dumps(dict(sha256='another file', frames=[3])))
            self.assertIsNone(continuity.declared(movie))


class WindowOfAFilm(unittest.TestCase):
    def test_a_surface_that_appears_inside_a_window_is_found_unless_it_is_declared(self):
        """The sparse pass judges a few frames of a film: frame numbers start at the window's first, and a declared cut explains the change."""
        import numpy as np
        rng = np.random.default_rng(5)
        pictures = []
        for k in range(14):
            p = np.full((480, 270, 3), 90, np.uint8); p += rng.integers(0, 3, p.shape, dtype=np.uint8)
            if k >= 7: p[100:300, 60:200] = (20, 30, 40)
            pictures.append(p)
        found = continuity.judge_steps(continuity.measure_pictures(pictures, first=300), [])
        self.assertTrue(found and all(305 <= f <= 309 for f in found), found)
        self.assertEqual(continuity.judge_steps(continuity.measure_pictures(pictures, first=300), found), [])


class AWindowOfAFilm(unittest.TestCase):
    """The sparse pass judges windows of a film. A frame at a window's edge must not be reported for want of the neighbours the whole film has."""
    PIXELS = 129600

    def test_the_tail_of_a_movement_that_began_before_the_window_is_not_a_change_of_its_own(self):
        whole = dict(pixels=self.PIXELS, rows=[[775, 101222.3, 1645], [776, 51211.0, 1479], [777, 86377.7, 1342], [778, 25223.6, 863], [779, 0.0, 0], [780, 0.0, 0], [781, 0.0, 0], [782, 0.0, 0]])
        window = dict(whole, rows=whole['rows'][3:])                      # the rows a window of pictures f776-f783 yields: its first row is f778
        self.assertEqual(continuity.judge_steps(whole), [])              # the bar, on the whole film (brain-implant run 13)
        self.assertEqual(continuity.judge_steps(window), [778])          # the same frame, judged without the rows before it
        self.assertEqual(continuity.judge_window(window), [])

    def test_a_change_inside_the_window_is_still_reported(self):
        window = dict(pixels=self.PIXELS, rows=[[10, 300.0, 40], [11, 280.0, 35], [12, 50000.0, 900], [13, 310.0, 30], [14, 290.0, 45]])
        self.assertEqual(continuity.judge_window(window), [12])


if __name__ == '__main__':
    unittest.main()
