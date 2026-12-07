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


class Titles(unittest.TestCase):
    def test_each_formula_is_named(self):
        self.assertEqual(experiments.formula_of('충치를 때울 때 치아 속에서 생기는 일 #충치 #치과'), 'when')
        self.assertEqual(experiments.formula_of('낚싯바늘을 그냥 두면 3일 뒤 손끝에서 생기는 일 #낚싯바늘'), 'clock')
        self.assertEqual(experiments.formula_of('멀쩡한 다리뼈를 일부러 부러뜨린다고? #사지연장'), 'doubt')
        self.assertEqual(experiments.formula_of('뇌에 칩을 심는데, 왜 사람 손이 아니라 로봇이 꽂을까? #뉴럴링크'), 'question')
        self.assertEqual(experiments.formula_of('머리카락보다 가는 실을 뇌에 어떻게 꽂을까? #뇌임플란트'), 'question')
        self.assertEqual(experiments.formula_of('손목터널증후군, 왜 인대를 자를까?'), 'question')
        self.assertIsNone(experiments.formula_of('매복 사랑니 수술'))
        self.assertIsNone(experiments.formula_of('뇌 임플란트가 뭔지 아세요 #뇌'))      # a question word and no question

    def test_refusals_stay(self):
        for title in ('기관절개술 과정 #기관절개술', '매복 사랑니 수술', '스케일링을 할 때 치아에서 생기는 일', '포경수술을 하면 몸에서 생기는 일', '충격 그 자체를 보면 눈에서 생기는 일', '가' * 61 + '을 하면 몸에서 생기는 일'):
            self.assertIsNotNone(experiments.title_problem(title), title)
        self.assertIsNone(experiments.title_problem('기관절개술을 할 때 목 속에서 생기는 일 #기관절개술 #수술'))
        self.assertIsNone(experiments.title_problem('뇌에 칩을 심는데, 왜 사람 손이 아니라 로봇이 꽂을까? #뉴럴링크 #뇌임플란트'))      # the question form is approved (7 Dec 2026)
        self.assertIsNotNone(experiments.title_problem('스케일링은 왜 아플까? #스케일링'))      # the owner's refused words stay refused in any form
        self.assertIsNotNone(experiments.title_problem('뇌 수술은 왜 끔찍할까? #뇌수술'))

    def test_rotation_warns_on_over_half_and_picks_the_least_used(self):
        when = '충치를 때울 때 치아 속에서 생기는 일'
        self.assertIsNone(experiments.rotation_note(when, [when, 'x', when, 'y']))      # 3 of 5 titles seen is not over half of 6
        self.assertIsNone(experiments.rotation_note(when, [when, when, 'x', 'y', 'z']))   # 3 of 6
        self.assertIn('rotation', experiments.rotation_note(when, [when, when, when, 'y', 'z']))      # 4 of 6
        self.assertIsNone(experiments.rotation_note('낚싯바늘을 그냥 두면 3일 뒤 손끝에서 생기는 일', [when] * 5))
        self.assertEqual(experiments.next_formula([when] * 5), 'clock')
        self.assertEqual(experiments.next_formula([when, when, when, '낚싯바늘을 그냥 두면 3일 뒤 손끝에서 생기는 일', 'z']), 'doubt')


if __name__ == '__main__':
    unittest.main()
