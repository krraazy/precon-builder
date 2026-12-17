"""Creativity level 0 must reproduce the decks the tuned builder made before the creative layer existed, plus the
rule checks' fixes (pcb/rules.py, 2026-10-15): each fix cuts one card and adds one, and nothing else moves. The card
web's weight (2026-10-19) is pinned to 0 here, so this keeps guarding the old core; tests/test_web.py covers the web.

Offline since 2026-12-17: the builds read EDHREC's pages from tests/fixtures/edhrec_pages.json, recorded together with
the baseline by scripts/record_baseline.py. Before that the test read live EDHREC and drifted as its numbers moved
(2-6 cards per deck in two months, with no change to the builder or the card database)."""
import collections
import json
import os
import unittest
from unittest import mock

from pcb import builder, net
from scripts import record_baseline
from tests import helpers


class BaselineDecks(unittest.TestCase):
    @mock.patch.dict(builder.WEIGHTS, {"web": 0.0})
    def test_level0_matches_baseline(self):
        with open(os.path.join(helpers.FIXTURES, "baseline_decks.json"), encoding="utf-8") as f:
            baseline = json.load(f)
        with open(record_baseline.PAGES, encoding="utf-8") as f:
            pages = json.load(f)["pages"]
        fixed = 0
        for commander, want in baseline.items():
            with self.subTest(commander=commander), mock.patch.object(net, "get_json", record_baseline.frozen(pages)):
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
