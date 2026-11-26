import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from surface_look import judge

# Measured on programme f171 of the 7.0 crown-lengthening terminal and on the
# retuned expose_crown still; the images stay local.
MEASURED = json.loads((Path(__file__).resolve().parent / 'fixtures/surface_look/measured.json').read_text())


class SurfaceLook(unittest.TestCase):
    def test_leather_gingiva_of_the_crown_trial_blocks(self):
        self.assertEqual(len(judge(MEASURED['crown_trial_f171_leather'])), 1)

    def test_retuned_gingiva_passes(self):
        self.assertEqual(judge(MEASURED['retuned_gingiva']), [])


if __name__ == '__main__':
    unittest.main()
