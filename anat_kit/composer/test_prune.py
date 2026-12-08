import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prune import prunable


class PruneTest(unittest.TestCase):
    def test_keeps_union_of_frames(self):
        self.assertEqual(prunable(['a', 'b', 'c', 'd'], [{'a'}, {'c', 'a'}]), ['b', 'd'])

    def test_nothing_visible_deletes_nothing(self):
        self.assertEqual(prunable(['a', 'b'], []), [])
        self.assertEqual(prunable(['a'], [set()]), [])


if __name__ == '__main__':
    unittest.main()
