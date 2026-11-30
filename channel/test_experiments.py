"""experiments.py judge: a row is scored only from analytics that cover the video's first 48 h.

    python channel/test_experiments.py
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import experiments


class Judge(unittest.TestCase):
    def setUp(self):
        home = Path(tempfile.mkdtemp())
        experiments.ROWS = home / 'experiments.jsonl'; experiments.DAILY = home / 'daily'; experiments.DAILY.mkdir()
        experiments.write([dict(video_id='open', topic='내성발톱', title='t', publish_at='2026-11-29T12:00:00+09:00', variable='title_form', value='v', hypothesis='h', expected_engaged=.42, result=None)])

    def pull(self, last_day):
        table = lambda *names: dict(columnHeaders=[dict(name=n) for n in names])
        (experiments.DAILY / 'api_2026-12-01_anatomy.json').write_text(json.dumps(dict(
            per_video=dict(table('video', 'views', 'averageViewPercentage', 'subscribersGained', 'subscribersLost'), rows=[['open', 1195, 77.0, 1, 0]]),
            shorts_swipe=dict(table('video', 'views', 'engagedViews'), rows=[['open', 1195, 320]]),
            daily=dict(table('day', 'views'), rows=[[last_day, 1195]]))))

    def test_48_hours_of_wall_time_are_not_coverage(self):
        # published 2026-11-29 03:00 UTC; the pull file is dated 12-01 (more than 48 h later) but analytics reach only 11-28 Pacific, which ends 11-29 08:00 UTC: the first 5 hours
        self.pull('2026-11-28')
        experiments.judge()
        self.assertIsNone(experiments.read()[0]['result'])

    def test_a_pull_that_covers_the_first_48_hours_judges_the_row(self):
        self.pull('2026-11-30')      # ends 12-01 08:00 UTC, after publish + 48 h = 12-01 03:00 UTC
        experiments.judge()
        result = experiments.read()[0]['result']
        self.assertEqual((result['views'], result['engaged']), (1195, round(320 / 1195, 4)))


if __name__ == '__main__':
    unittest.main()
