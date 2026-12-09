"""Changing one cut keeps the other cuts' cached meshes (CTO 9 Dec: one tracheostomy plan edit dropped 853 cached meshes to 232)."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import parts

FR = dict(cut=False, d=1.0)


class CutCache(unittest.TestCase):
    def test_moving_a_cut_keeps_its_key(self):
        a = dict(index=2, step=1, start=90, end=180, family='excise', target=0, params={'radius_mm': 3})
        moved = dict(a, index=3, start=120, end=210)
        self.assertEqual(parts.action_key('c', FR, a, None), parts.action_key('c', FR, moved, None))
        self.assertNotEqual(parts.action_key('c', FR, a, None), parts.action_key('c', FR, dict(a, end=200), None))
        self.assertNotEqual(parts.action_key('c', FR, a, None), parts.action_key('c', FR, dict(a, params={'radius_mm': 4}), None))

    def test_shift_renames_frames_and_preroll(self):
        with tempfile.TemporaryDirectory() as d:
            old, parts.CACHE = parts.CACHE, Path(d)
            try:
                for f in (100, 101, 300): (Path(d) / f'act1_{f:04d}.npz').write_text(str(f)); (Path(d) / f'act1_{f:04d}_lo.npz').write_text(str(f))
                (Path(d) / 'act0_0100.npz').write_text('other cut')
                parts.shift_frames(1, 30, 300, 330)      # the cut moved 30 frames later, the film grew 300 -> 330 (300 was pre-roll)
                names = sorted(p.name for p in Path(d).iterdir())
                self.assertEqual(names, ['act0_0100.npz', 'act1_0130.npz', 'act1_0130_lo.npz', 'act1_0131.npz', 'act1_0131_lo.npz', 'act1_0330.npz', 'act1_0330_lo.npz'])
                self.assertEqual((Path(d) / 'act1_0130.npz').read_text(), '100')
            finally: parts.CACHE = old


if __name__ == '__main__':
    unittest.main()
