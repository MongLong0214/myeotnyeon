"""EVAL4 (Haiku zzh057) gaps: quiz-less result_first, still-card caps, approximation markers, stage fit.
  .venv/bin/python -m unittest factory.tests.test_eval4_gaps"""
import unittest

from factory.shorts import core


def ln(beat, text, fact='F1', shots=()):
    return {'beat': beat, 'text': text, 'fact': fact, 'shots': [{'scene': s} for s in shots]}


class QuizOptional(unittest.TestCase):
    def test_quiz_of_uses_sentence_without_quiz(self):
        self.assertEqual(core.quiz_of({'sentence': '징역 1년 6개월'}), (['징역 1년 6개월'], 0, None))

    def test_quiz_of_prefers_quiz(self):
        q = {'choices': ['a', 'b', 'c'], 'answer': 2, 'answer_text': 'cc'}
        self.assertEqual(core.quiz_of({'quiz': q, 'sentence': 'x'}), (['a', 'b', 'c'], 2, 'cc'))

    def test_schema_does_not_require_quiz(self):
        b3 = next(x for x in core.SCHEMA['allOf'] if x['if']['properties'].get('variant', {}).get('const') == 'B3')
        self.assertNotIn('quiz', b3['then']['required'])
        self.assertIn('sentence', core.SCHEMA['properties'])


class StillCaps(unittest.TestCase):
    def test_long_calendar_fails_with_line_and_alternatives(self):
        e = core.still_shot_errors([('L05', 4.23, ['calendar', 'react'])])
        self.assertEqual(len(e), 1)
        self.assertIn('L05 shot 1 `calendar`', e[0])
        self.assertIn('bubble', e[0])

    def test_short_calendar_and_long_bubble_pass(self):
        self.assertEqual(core.still_shot_errors([('L05', 3.4, ['calendar', 'react']), ('L06', 3.6, ['bubble'])]), [])

    def test_rounding_at_cap_passes(self):
        self.assertEqual(core.still_shot_errors([('L04', 1.8000001, ['judge'])]), [])


class Approx(unittest.TestCase):
    def spec(self, text, quote):
        return {'locale': 'ko', 'facts': [{'id': 'F1', 'quotes': [{'text': quote}]}], 'lines': [ln('fact', text)]}

    def test_dropped_marker_fails(self):
        e = core.approx_errors(self.spec('술값 200만 원은 내지 않았습니다.', '약 200만원 상당의 술값을 내지 않은 채'))
        self.assertEqual(len(e), 1)
        self.assertIn('약 200만', e[0])

    def test_kept_marker_passes(self):
        self.assertEqual(core.approx_errors(self.spec('술값 약 200만 원.', '약 200만원 상당의 술값')), [])
        self.assertEqual(core.approx_errors(self.spec('술값 200만 원가량.', '약 200만원 상당의 술값')), [])

    def test_exact_elsewhere_passes(self):
        self.assertEqual(core.approx_errors(self.spec('6차례, 4억 원.', '6차례에 걸쳐 4억 원을 받았다')), [])

    def test_en_about(self):
        s = {'locale': 'en', 'facts': [{'id': 'F1', 'quotes': [{'text': 'he weighed about 24,000 pounds'}]}], 'lines': [ln('fact', '24,000 pounds!')]}
        self.assertEqual(len(core.approx_errors(s)), 1)


class StageFit(unittest.TestCase):
    def spec(self, stage, open_text, hook=('', ''), cover=''):
        return {'locale': 'ko', 'stage': stage, 'hook': list(hook), 'cover': cover, 'lines': [ln('open', open_text)]}

    def test_bar_case_on_parking_kick_stage_fails_twice(self):
        e = core.stage_fit_errors(self.spec('kick', '신고한 주점을, 출소 후 다시 찾아갔습니다.', ('신고한 사장 가게에 찾아가', '보복 협박 실형')))
        self.assertEqual(len(e), 2)

    def test_bar_case_on_bar_stage_passes(self):
        self.assertEqual(core.stage_fit_errors(self.spec('bar', '신고한 주점을, 출소 후 다시 찾아갔습니다.')), [])

    def test_violent_stage_with_violence_and_place_passes(self):
        self.assertEqual(core.stage_fit_errors(self.spec('glare', '새벽 길거리에서 주먹을 휘둘렀습니다.')), [])


if __name__ == '__main__':
    unittest.main()
