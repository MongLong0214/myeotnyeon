"""nums_in: numbers with thousands commas and a decimal part must not raise.
  .venv/bin/python -m unittest factory.tests.test_nums_in"""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from factory.shorts import core  # noqa: E402


class NumsIn(unittest.TestCase):
    def test_commas_and_decimal(self):
        self.assertIn(246676.46, core.nums_in('He owed $246,676.46 in fines', 'en'))

    def test_commas_only_and_plain_decimal(self):
        n = core.nums_in('1,234 people paid 3.5 each', 'en')
        self.assertIn(1234, n)
        self.assertIn(3.5, n)


if __name__ == '__main__':
    unittest.main()
