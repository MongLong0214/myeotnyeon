"""verdict_once on rendered frames (q028s 11-16): OCR boxes with the verdict word, two distinct outside the subtitle band fail."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from factory.shorts.post import verdict_ocr_frames

C = {'hook_text': ["'숙박비 4만 원' 탓한 살인", '무기징역 확정']}


class VerdictOcr(unittest.TestCase):
    def test_header_plus_card_fails(self):
        rows = [{'f': 10, 'ocr': [[100, 100, 900, 250, '무기징역', .9], [300, 800, 700, 900, '대법원 · 무기징역', .9]]}]
        self.assertEqual(verdict_ocr_frames(C, rows)[1], [10])

    def test_one_text_passes(self):
        rows = [{'f': 10, 'ocr': [[100, 100, 900, 250, '무기징역확정', .9], [300, 600, 700, 700, '대법원 판결', .9]]}]
        self.assertEqual(verdict_ocr_frames(C, rows)[1], [])

    def test_subtitle_band_is_ignored(self):
        rows = [{'f': 10, 'ocr': [[100, 100, 900, 250, '무기징역', .9], [300, 1200, 800, 1300, '판결은 무기징역,', .9]]}]
        self.assertEqual(verdict_ocr_frames(C, rows)[1], [])

    def test_ocr_slip_and_duplicate_box(self):
        rows = [{'f': 3, 'ocr': [[100, 100, 900, 250, '무기칭역', .9], [105, 104, 895, 246, '무기징역', .9], [300, 800, 700, 900, '무기징역 확정', .8]]}]
        self.assertEqual(verdict_ocr_frames(C, rows)[1], [3])


if __name__ == '__main__':
    unittest.main()
