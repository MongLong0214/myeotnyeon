"""Framing and text-fit checks (factory/shorts/framing.py, post text_overflow): deliberate failures fail, clean cases pass."""
from pathlib import Path
import json, sys, tempfile, unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from factory.shorts import framing  # noqa: E402


def pkg(heads=None, actors=None, cards=None, tov=None, shots=None):
    d = Path(tempfile.mkdtemp())
    case = {'utterances': [{'id': 'L01', 'mode': 'open', 'from_frame': 0, 'dur': 30, 'shots': shots or [{'s': 'story', 'cut': 'wide'}]}]}
    (d / 'case.json').write_text(json.dumps(case))
    for n, v in (('head_boxes.json', heads), ('actor_boxes.json', actors), ('card_boxes.json', cards), ('text_overflow.json', tov)):
        if v is not None:
            (d / n).write_text(json.dumps(v))
    return d


class Framing(unittest.TestCase):
    def test_clean_frame_passes(self):
        self.assertEqual(framing.check(pkg(heads={'5': [[400, 600, 680, 900]]}, actors={'5': [[300, 600, 780, 2000]]}, cards={'5': [[200, 300, 880, 500, 'ok']]}, tov={})), [])

    def test_head_cut_left_fails(self):
        E = framing.check(pkg(heads={'5': [[-80, 600, 200, 900]]}))
        self.assertTrue(E and E[0][1] == 'head' and 'left' in E[0][2])

    def test_body_may_leave_by_the_bottom_only(self):
        self.assertEqual(framing.check(pkg(actors={'5': [[300, 600, 780, 2300]]})), [])
        self.assertTrue(framing.check(pkg(actors={'5': [[900, 600, 1200, 1500]]})))

    def test_card_outside_fails(self):
        self.assertTrue(framing.check(pkg(cards={'5': [[-40, 300, 600, 500, '대법원']]})))

    def test_text_overflow_fails(self):
        E = framing.check(pkg(tov={'5': [['대법원 상고 기각 무기징역 확정 판결문', 393]]}))
        self.assertTrue(E and E[0][1] == 'text')

    def test_flagged_cut_is_exempt(self):
        self.assertEqual(framing.check(pkg(actors={'5': [[-200, 600, 200, 1500]]}, shots=[{'s': 'story', 'cut': 'ots', 'crop': 'fg'}])), [])
        self.assertEqual(framing.check(pkg(heads={'5': [[-80, 600, 200, 900]]}, shots=[{'s': 'story', 'cut': 'wide', 'crop': 'enter'}])), [])

    def test_head_jump_inside_a_shot_fails(self):
        h = {str(f): [[400, 600, 680, 900]] for f in range(5, 12)}
        h['9'] = [[520, 600, 800, 900]]  # 120 px in one frame
        self.assertTrue(any(e[1] == 'jump' for e in framing.check(pkg(heads=h))))


if __name__ == '__main__':
    unittest.main()
