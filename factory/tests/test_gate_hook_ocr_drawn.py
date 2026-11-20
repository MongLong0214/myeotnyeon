"""hook_text_over_face_ocr: an OCR box counts only where the render drew text (render-time text boxes), so cartoon teeth read as
letters are not text. Negative fixture: bc005v3 final f65, OCR 'OM' (conf 0.876) on the hippo's teeth over the croc's head.
  .venv/bin/python -m pytest factory/tests/test_gate_hook_ocr_drawn.py -q"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from factory.qa.gate import ocr_drawn_text  # noqa: E402

RT_F65 = [[100, 100, 980, 230], [174, 236, 906, 495], [426, 642, 659, 725]]   # title band, stat card, WHAM! (bc005v3 text_boxes_rt.json)


def test_teeth_read_as_text_are_not_drawn_text():
    assert not ocr_drawn_text([552, 1018, 667, 1059], RT_F65)


def test_real_card_and_word_text_still_count():
    assert ocr_drawn_text([181, 391, 742, 488], RT_F65)    # 'NILE CRoc 1,650 LB'
    assert ocr_drawn_text([414, 637, 668, 726], RT_F65)    # 'WHAM!'


def test_without_render_time_boxes_everything_counts():
    assert ocr_drawn_text([552, 1018, 667, 1059], None)
