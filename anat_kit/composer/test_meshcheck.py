"""python anat_kit/composer/test_meshcheck.py"""
import unittest
import numpy as np
import meshcheck

box = lambda h: np.array([0, 0, 0, 6, 6, h], float)


class Jumps(unittest.TestCase):
    def test_a_column_that_rises_and_falls_smoothly_is_clean(self):
        h = 30 * np.sin(np.linspace(0, np.pi, 60)) ** 2 + 1
        self.assertEqual(meshcheck.jumps(28 * h, [box(x) for x in h]), [])

    def test_f241_a_falling_column_that_changes_shape_in_one_frame(self):
        h = np.linspace(30, 6, 40); v = 28 * h; v[25:] -= 150            # the step in the channel term took a slab out between two frames
        self.assertIn(25, [i for i, *_ in meshcheck.jumps(v, [box(x) for x in h])])

    def test_f277_a_column_that_arrives_whole(self):
        v = [0.] * 10 + list(28 * np.linspace(14, 60, 30)); b = [None] * 10 + [box(x) for x in np.linspace(14, 60, 30)]
        self.assertIn(10, [i for i, *_ in meshcheck.jumps(v, b)])

    def test_a_column_that_comes_up_from_nothing_is_clean(self):
        h = np.concatenate([np.zeros(10), np.linspace(.3, 60, 40)]); b = [None] * 10 + [box(x) for x in h[10:]]
        self.assertEqual([j for j in meshcheck.jumps(28 * h, b) if j[1] == 'volume'], [])


if __name__ == '__main__':
    unittest.main()
