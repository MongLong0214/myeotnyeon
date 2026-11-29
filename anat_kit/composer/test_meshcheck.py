"""python anat_kit/composer/test_meshcheck.py"""
import json
import unittest
from pathlib import Path

import numpy as np

import meshcheck

REAL = json.loads(Path(__file__).with_name('meshcheck_fixtures.json').read_text())


def found(name):
    series = REAL[name]
    return {series['first_frame'] + i: kind for i, kind, *_ in meshcheck.jumps(series['volume'])}


class Calibration(unittest.TestCase):
    """The series of the drafts the bar refused. The refused frame is found. The only other frames found in its window are the
    same defect a second time (the column leaving or arriving whole at the other end of a surge), which the bar let through on
    that draft and refused on another: 267 is f264's departure one geometry earlier, 280 and 122 are arrivals like f277."""

    def test_f277_the_column_arrives_whole(self):
        self.assertEqual(found('f277'), {267: 'arrival', 277: 'arrival'})

    def test_f264_the_column_leaves_whole(self):
        self.assertEqual(found('f264'), {264: 'arrival', 280: 'arrival'})

    def test_f890_the_preroll_column_arrives_whole(self):
        self.assertEqual(found('f890_preroll'), {920: 'arrival'})          # pre-roll frame -10, which the loop dissolve shows at f890

    def test_f95_the_falling_column_lurches(self):
        self.assertEqual(found('f95'), {96: 'lurch', 122: 'arrival'})      # the bar names the frame before the largest step

    def test_f241_is_not_seen_and_its_window_does_not_flood(self):
        self.assertEqual(found('f241'), {267: 'arrival'})                  # 241 itself is a known blind spot, written down in meshcheck.py


def cube(path, side):
    v = np.array([[x, y, z] for x in (0, side) for y in (0, side) for z in (0, side)], float)
    f = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
    np.savez(path, v=v, f=f)


class Declared(unittest.TestCase):
    """요로결석, 29 Nov: a reshaped part's action mesh is born whole at its step's start and handed to its end state at the step's end."""

    def films(self, tmp, start, end, with_final=True):
        for f in range(start, end): cube(Path(tmp) / f'act0_{f:04d}.npz', 11.5)      # 1,520 mm3 on every frame of its step, as act0 was
        if with_final: cube(Path(tmp) / 'act0_final.npz', 11.5)

    def test_a_birth_at_a_step_start_and_the_hand_over_to_the_end_state_are_not_jumps(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            self.films(tmp, 150, 320)
            self.assertEqual(meshcheck.check(tmp, declared=[0, 150, 320, 510]), [])

    def test_the_same_birth_away_from_any_boundary_is_a_jump(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            self.films(tmp, 200, 320)
            self.assertEqual([(j['frame'], j['what']) for j in meshcheck.check(tmp, declared=[0, 150, 320, 510])], [(200, 'arrival')])

    def test_a_mesh_that_ends_with_no_end_state_mid_step_is_a_jump(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            self.films(tmp, 150, 260, with_final=False)
            self.assertEqual([(j['frame'], j['what']) for j in meshcheck.check(tmp, declared=[0, 150, 320, 510])], [(260, 'arrival')])


class Shape(unittest.TestCase):
    def test_a_column_that_rises_and_falls_smoothly_is_clean(self):
        self.assertEqual(meshcheck.jumps(28 * (30 * np.sin(np.linspace(0, np.pi, 60)) ** 2 + 1)), [])

    def test_a_column_that_grows_from_nothing_is_clean(self):
        self.assertEqual(meshcheck.jumps(np.concatenate([np.zeros(10), 28 * np.linspace(.3, 60, 40), np.zeros(5) + 1680])), [])


if __name__ == '__main__':
    unittest.main()
