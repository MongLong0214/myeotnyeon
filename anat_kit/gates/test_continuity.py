import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import json

from continuity import judge

CLIPS = Path(__file__).resolve().parent / 'fixtures/continuity'


class Continuity(unittest.TestCase):
    def test_returning_tooth_and_forceps_block(self):
        # Measured on the decoded 7.5 extraction terminal; the clips stay local.
        # Programme frames 357, 369 and 381 of the 7.5 extraction trial, offset by 348.
        self.assertEqual([p['frame'] for p in judge(json.loads((CLIPS / 'extraction_returning_tooth.json').read_text()))], [9, 21, 33])

    def test_planned_cuts_and_a_fast_retractor_pass(self):
        self.assertEqual(judge(json.loads((CLIPS / 'planned_cuts_fast_retractor.json').read_text())), [])


if __name__ == '__main__':
    unittest.main()
