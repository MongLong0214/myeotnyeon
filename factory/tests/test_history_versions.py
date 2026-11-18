"""history(): a version id (ja004v2) is numbered by its base (4), so it is not preceded by its own base package; ja005 is."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from factory.shorts import core


class HistoryVersions(unittest.TestCase):
    def names(self, i):
        return [r[0] for r in core.history({'id': i, 'channel': 'nannenderu'})]

    def test_version_not_preceded_by_its_base(self):
        self.assertNotIn('ja004', self.names('ja004v2'))
        self.assertNotIn('ja004v2', self.names('ja004v2'))

    def test_next_number_is_preceded_by_the_base(self):
        self.assertIn('ja004', self.names('ja005'))

    def test_version_sees_the_same_history_as_its_base(self):
        self.assertEqual(self.names('ja004v2'), self.names('ja004'))


if __name__ == '__main__':
    unittest.main()
