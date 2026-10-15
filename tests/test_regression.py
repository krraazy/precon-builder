"""Creativity level 0 must reproduce the decks the tuned builder made before the creative layer existed, plus the
rule checks' fixes (pcb/rules.py, 2026-10-15): each fix cuts one card and adds one, and nothing else moves."""
import collections
import json
import os
import unittest

from pcb import builder
from tests import helpers


class BaselineDecks(unittest.TestCase):
    def test_level0_matches_baseline(self):
        with open(os.path.join(helpers.FIXTURES, "baseline_decks.json")) as f:
            baseline = json.load(f)
        fixed = 0
        for commander, want in baseline.items():
            with self.subTest(commander=commander):
                r = builder.build(helpers.cdb(), helpers.model(), commander, theme=want["theme"], check_combos=False)
                expect = collections.Counter()
                for line in want["deck"]:
                    qty, name = line.split(" ", 1)
                    expect[name] += int(qty)
                for f in r["report"]["rules"]["fixed"]:
                    if f["cut"]:
                        expect[f["cut"]] -= 1
                    if f["add"]:
                        expect[f["add"]] += 1
                    fixed += 1
                got = collections.Counter()
                for e in r["deck"]:
                    got[e["name"]] += e["qty"]
                self.assertEqual(+got, +expect)
                self.assertEqual(r["report"]["rules"]["warnings"], [])
        self.assertEqual(fixed, 2)  # Lathliss (dragons): 5 wipes and 17 ramp, one over WotC's range each


if __name__ == "__main__":
    unittest.main()
