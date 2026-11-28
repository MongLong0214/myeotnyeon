"""The caption renderer refuses text the owner has ruled out of the picture."""
import unittest
from pathlib import Path

import operative_captions as oc

FONTS = Path('/Users/isaac/projects/verdict-kr/work/branding/_src/public/fonts')


class Banned(unittest.TestCase):
    def test_phrase_is_refused_however_it_is_spaced(self):
        for text in ('시간 압축', '시술 과정 · 시간 압축', '시간압축', '시간  압축'):
            with self.assertRaises(ValueError):
                oc.refuse_banned(text)

    def test_ordinary_captions_pass(self):
        oc.refuse_banned('파고든 쪽만', '세로로 자른다', '이 사례에서는 재발을', '압축')

    def test_scope_line_is_refused(self):
        for text in ('복합레진 충전 · 한 사례', '부분 발톱 제거술 · 한 사례', '한사례', '한  사례'):
            with self.assertRaises(ValueError):
                oc.refuse_banned(text)

    @unittest.skipUnless((FONTS / 'Pretendard-Bold.otf').exists(), 'caption fonts not installed')
    def test_renderer_refuses_it_in_every_text_slot(self):
        style = oc.OperativeCaptions(FONTS / 'Pretendard-Bold.otf', FONTS / 'BlackHanSans-Regular.ttf')
        with self.assertRaises(ValueError):
            style.title(('수술 과정', '시간 압축'), '수술')
        with self.assertRaises(ValueError):
            style.stage(1, 5, '시간 압축')
        with self.assertRaises(ValueError):
            style.callout(None, dict(x=100, y=400, label='시간 압축', side='left'))
        self.assertIsNotNone(style.title(('파고든 쪽만', '세로로 자른다'), '세로로'))


class Schedule(unittest.TestCase):
    """Owner, 29 Nov 2026: a label came back for under a second and read as a flicker."""
    FPS = 30

    def frames(self, labels, count=300, caption='충치 치료 과정'):
        rows = [[caption, 1., None, 0.] for _ in range(count)]
        for text, first, last in labels:
            for f in range(first, last + 1):
                rows[f][2:] = [text, min(1., (f - first + 1) / 5., (last - f + 1) / 5.)]
        return rows

    def test_a_label_held_a_second_and_a_half_passes(self):
        sched = oc.refuse_schedule(self.frames([('상아질', 100, 154)]), self.FPS)   # 5 fading frames each side, 47 at full opacity
        self.assertEqual(sched['labels'], [['상아질', 100, 154, 1.567]])

    def test_a_label_that_returns_is_refused_even_when_both_runs_are_long(self):
        with self.assertRaisesRegex(ValueError, "'상아질' appears 2 times"):
            oc.refuse_schedule(self.frames([('상아질', 20, 90), ('상아질', 150, 220)]), self.FPS)

    def test_the_flicker_the_owner_saw_is_refused_twice_over(self):
        found = oc.schedule_misses(oc.schedule(self.frames([('상아질', 140, 152), ('상아질', 166, 184)]), self.FPS))
        self.assertEqual(len(found), 3)   # two short holds and the repeat

    def test_a_short_label_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'holds 1.17 s'):
            oc.refuse_schedule(self.frames([('레진', 100, 142)]), self.FPS)   # 43 frames on screen, 35 at full opacity

    def test_a_short_caption_is_refused_and_the_loop_title_is_one_caption(self):
        rows = self.frames([], 300)
        for f in range(100, 240):
            rows[f][0] = '레진을|한 층씩 채운다' if f < 200 else '파란 빛을 쬐어|레진을 굳힌다'   # the second one is up for 40 frames
        found = oc.schedule_misses(oc.schedule(rows, self.FPS))
        self.assertEqual(len(found), 1)
        self.assertIn('파란 빛을 쬐어', found[0])
        self.assertEqual(oc.schedule(rows, self.FPS)['captions'][0][:3], ['충치 치료 과정', -60, 99])

    def test_caption_track_refuses_at_construction(self):
        cues = [(0, ['충치 치료 과정'], '충치', None), (4.0, ['썩은 부분을', '갈아 낸다'], '갈아 낸다', None)]
        tracks = {str(n): dict(label='상아질', x=300, y=500, side='right') for n in range(30, 50)}
        with self.assertRaisesRegex(ValueError, "label '상아질' holds"):
            oc.CaptionTrack(None, cues, tracks, 30, 300)
        self.assertEqual(oc.CaptionTrack(None, cues, {}, 30, 300).schedule['labels'], [])


if __name__ == '__main__':
    unittest.main()
