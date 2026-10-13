"""Creativity level 0 must reproduce the decks the tuned builder made before the creative layer existed."""
import json
import os
import unittest

from pcb import builder
from tests import helpers


class BaselineDecks(unittest.TestCase):
    def test_level0_matches_baseline(self):
        with open(os.path.join(helpers.FIXTURES, "baseline_decks.json")) as f:
            baseline = json.load(f)
        for commander, want in baseline.items():
            with self.subTest(commander=commander):
                r = builder.build(helpers.cdb(), helpers.model(), commander, theme=want["theme"], check_combos=False)
                got = sorted("%d %s" % (e["qty"], e["name"]) for e in r["deck"])
                self.assertEqual(got, want["deck"])


if __name__ == "__main__":
    unittest.main()
