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
        oc.refuse_banned('파고든 쪽만', '세로로 자른다', '부분 발톱 제거술 · 한 사례', '압축')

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


if __name__ == '__main__':
    unittest.main()
