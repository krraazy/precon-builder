"""scripts/cheatsheet_pilot.py: the sampling, the measurement and the dry run (no network, no key)."""
import importlib.util
import json
import os
import tempfile
import unittest
from unittest import mock

from pcb import cheatsheet, forgeread, simcards
from tests import helpers

spec = importlib.util.spec_from_file_location("cheatsheet_pilot", os.path.join(helpers.FIXTURES, "..", "..", "scripts", "cheatsheet_pilot.py"))
pilot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pilot)


class Sampling(unittest.TestCase):
    def test_keyword_only_cards_are_skipped(self):
        c = helpers.card("Mulldrifter")
        self.assertTrue(pilot.keyword_only(c, ["evoke {2}{u}"]))
        self.assertFalse(pilot.keyword_only(c, ["when cardname enters, draw two cards."]))

    def test_measure_and_summaries_on_a_fake_result(self):
        c = helpers.card("Sol Ring")
        info = {"card": helpers.card("Krenko, Mob Boss"), "partner": None, "color_identity": "R", "mechanics": [], "tribe": None}
        good = {"abilities": [{"line": 0, "when": "act", "subject": [], "effect": "mana", "amount": "2",
                               "extra": [{"key": "colors", "value": "C"}, {"key": "cost.tap", "value": "true"}]}], "noops": [], "unread": []}
        results = {cheatsheet.sheet_key(c, "haiku"): {"sheet": good, "usage": {"input_tokens": 100, "output_tokens": 50}, "error": None}}
        if forgeread.available():
            rows = pilot.measure(helpers.cdb(), [(c, info)], results, "haiku", True)
            self.assertEqual((rows[0]["valid"], rows[0]["lines"], rows[0]["exact"], rows[0]["loose"]), (True, 1, 1, 1))
            s = pilot.summarize(rows, True)
            self.assertEqual((s["cards"], s["lines"], s["exact"], s["cards_exact"], s["cards_loose"]), (1, 1, 1, 1, 1))
        rows = pilot.measure(helpers.cdb(), [(c, info)], results, "haiku", False)
        self.assertEqual((rows[0]["valid"], rows[0]["claimed"]), (True, 1))
        md = pilot.markdown({"haiku": {"known": pilot.summarize(rows, True), "unread": pilot.summarize(rows, False),
                                       "rows_known": rows, "rows_unread": rows, "skipped": 3, "usage": {}}})
        self.assertIn("claude-haiku-5-5", md)

    def test_dry_run_touches_no_network(self):
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(cheatsheet, "PILOT", d), mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": ""}):
                with mock.patch.object(pilot, "unread_cards", lambda cdb, decks, n, seed=0: ([], 0)), \
                        mock.patch.object(pilot, "known_cards", lambda cdb, decks, n, seed=0: [(helpers.card("Sol Ring"), {"card": helpers.card("Krenko, Mob Boss"), "partner": None, "color_identity": "R", "mechanics": [], "tribe": None})]):
                    self.assertEqual(pilot.main(["--model", "haiku", "--dry-run", "--known", "1", "--unread", "0"]), 0)
            with open(os.path.join(d, "haiku", "requests_v%d.json" % cheatsheet.PROMPT_VERSION)) as f:
                reqs = json.load(f)
        self.assertEqual(reqs["cards"], ["Sol Ring"])
        self.assertEqual(reqs["requests"][0]["params"]["model"], "claude-haiku-5-5")


if __name__ == "__main__":
    unittest.main()
