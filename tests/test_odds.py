"""Draw odds are plain counting: checked against numbers worked out by hand."""
import math
import unittest

from pcb import odds


class Odds(unittest.TestCase):
    def test_exactly_and_at_least(self):
        self.assertAlmostEqual(odds.exactly(1, 1, 1, 2), 0.5)
        self.assertAlmostEqual(odds.exactly(0, 38, 7, 99), math.comb(61, 7) / math.comb(99, 7))
        self.assertAlmostEqual(odds.exactly(0, 38, 7, 99), 0.0293, places=4)
        self.assertAlmostEqual(sum(odds.exactly(k, 38, 7, 99) for k in range(8)), 1)
        self.assertAlmostEqual(odds.at_least(1, 38, 7, 99), 1 - odds.exactly(0, 38, 7, 99))
        self.assertEqual((odds.exactly(8, 38, 7, 99), odds.exactly(0, 99, 7, 99), odds.exactly(7, 99, 7, 99)), (0.0, 0.0, 1.0))

    def test_lands(self):
        got = odds.lands(38, 99)
        self.assertEqual((got["average"], got["keepable"], len(got["hand"])), (2.69, 75.5, 8))
        self.assertEqual(got["drops"][0], {"turn": 2, "pct": 92.5})  # two lands among the first nine cards
        self.assertEqual(odds.lands(0, 99)["hand"][0]["pct"], 100.0)
        self.assertIsNone(odds.lands(5, 10))
        self.assertIsNone(odds.lands(100, 99))


if __name__ == "__main__":
    unittest.main()
