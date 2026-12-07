"""forma_check against two boxes whose gap is known. Skipped when FORMA_BIN is not set (the binary is optional)."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forma_check


def box_obj(path, x0, size=2.0):
    v = [(x0 + dx, dy, dz) for dx in (0, size) for dy in (0, size) for dz in (0, size)]
    f = [(1, 3, 4, 2), (5, 6, 8, 7), (1, 2, 6, 5), (3, 7, 8, 4), (1, 5, 7, 3), (2, 4, 8, 6)]
    Path(path).write_text(''.join(f'v {x} {y} {z}\n' for x, y, z in v) + ''.join('f ' + ' '.join(map(str, q)) + '\n' for q in f))


@unittest.skipUnless(forma_check.binary(), 'FORMA_BIN not set')
class Clearance(unittest.TestCase):
    def test_gap_touch_and_overlap(self):
        with tempfile.TemporaryDirectory() as d:
            a, near, over = (str(Path(d) / n) for n in ('a.obj', 'near.obj', 'over.obj'))
            box_obj(a, 0); box_obj(near, 3.5); box_obj(over, 1.0)
            gap = forma_check.clearance(a, near)
            self.assertEqual(gap['state'], 'CLEAR'); self.assertAlmostEqual(gap['min_dist'], 1.5, delta=0.01)
            self.assertEqual(forma_check.clearance(a, over)['state'], 'INTERSECTING')

    def test_a_missing_binary_is_an_error_not_a_pass(self):
        old = os.environ.pop('FORMA_BIN')
        try:
            with self.assertRaises(FileNotFoundError): forma_check.clearance('a', 'b')
        finally:
            os.environ['FORMA_BIN'] = old


if __name__ == '__main__':
    unittest.main()
