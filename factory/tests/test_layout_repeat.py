"""layout_repeat gate (q056 11-16): the same foreground layout in more than 2 shots must fail even when the backdrops differ."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from factory.shorts.post import layout_repeats, layout_sig, same_layout

SIDE = [(120, 830, 560, 1500), (640, 700, 960, 1400)]  # officer left, driver right
NEAR = [(150, 850, 590, 1520), (660, 690, 990, 1410)]  # shifted by <60 px, almost the same size
FRONT = [(300, 500, 780, 1300)]
CLOSE = [(30, 400, 760, 1500), (700, 600, 1000, 1200)]


class LayoutRepeat(unittest.TestCase):
    def test_same_layout_ignores_background(self):
        self.assertTrue(same_layout(layout_sig(SIDE), layout_sig(NEAR)))
        self.assertFalse(same_layout(layout_sig(SIDE), layout_sig(FRONT)))
        self.assertFalse(same_layout(layout_sig(SIDE), layout_sig(CLOSE)))

    def test_three_same_layouts_fail(self):
        sigs = [('a', layout_sig(SIDE)), ('b', layout_sig(FRONT)), ('c', layout_sig(NEAR)), ('d', layout_sig(SIDE))]
        self.assertEqual(layout_repeats(sigs), [['a', 'c', 'd']])

    def test_two_same_layouts_pass(self):
        sigs = [('a', layout_sig(SIDE)), ('b', layout_sig(FRONT)), ('c', layout_sig(NEAR)), ('d', layout_sig(CLOSE))]
        self.assertEqual(layout_repeats(sigs), [])

    def test_shots_without_characters_are_not_grouped(self):
        self.assertEqual(layout_repeats([('a', []), ('b', []), ('c', [])]), [])


if __name__ == '__main__':
    unittest.main()
