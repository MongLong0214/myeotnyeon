"""The bar's limits come from the approved rows and nothing else."""
import json
import unittest
from pathlib import Path

import approved_bar as bar

ROW = dict(width=1080, height=1920, fps=20.0, duration=44.3, pops=2, detail=15.0, light=43.8, contrast=17.4, chroma=30.2, motion=19.2,
           longest_still=0.0, lufs=-14.0, true_peak=-1.8, silent=0, delta_e=15.2, lpips=0.64)
OTHER = dict(ROW, fps=30.0, duration=31.0, detail=18.0, light=55.2, contrast=19.0, chroma=16.1, motion=13.8, true_peak=-2.4, delta_e=14.2, lpips=0.62)


class ApprovedBar(unittest.TestCase):
    def test_approved_rows_pass_their_own_limits(self):
        limit = bar.limits([ROW, OTHER])
        assert bar.misses(ROW, limit) == [] and bar.misses(OTHER, limit) == []


    def test_a_small_soft_short_static_movie_misses(self):
        limit = bar.limits([ROW, OTHER])
        found = bar.misses(dict(ROW, width=540, height=960, detail=7.0, duration=15.2, motion=3.6, pops=8, contrast=24.5), limit)
        assert [m.split()[0] for m in found] == ['width', 'height', 'duration', 'pops', 'detail', 'contrast', 'motion']


    def test_an_unmeasured_value_is_a_miss(self):
        assert bar.misses(dict(ROW, lufs=None), bar.limits([ROW, OTHER])) == ['lufs: not measured']


    def test_recorded_calibration_holds(self):
        record = json.loads(Path(bar.LIMITS).read_text())
        assert all(bar.misses(row, record['limits']) == [] for row in record['approved'].values())
        assert record['rejected_caught'] == record['rejected_total'] > 0


if __name__ == '__main__':
    unittest.main()
