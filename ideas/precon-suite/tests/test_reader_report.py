"""scripts/reader_report.py: the Forge reader measured against the regex (lines read, play changed, the unread list).
Offline; the real-deck smoke needs the checkout and is skipped without it."""
import importlib.util
import json
import os
import tempfile
import unittest

from pcb import forgeread, simcards
from tests import helpers

spec = importlib.util.spec_from_file_location("reader_report", os.path.join(helpers.FIXTURES, "..", "..", "scripts",
                                                                            "reader_report.py"))
reader_report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader_report)


def deck(name, cards, commander):
    cmdr = helpers.card(commander)
    info = {"card": cmdr, "partner": None, "names": [cmdr["name"]], "color_identity": cmdr["color_identity"] or "",
            "mechanics": [], "tribe": None}
    return {"name": name, "info": info, "deck": [{"name": n, "qty": 1, "slot": "synergy", "card": helpers.card(n)} for n in cards]
            + [{"name": "Forest", "qty": 30, "slot": "land", "card": helpers.card("Forest")}]}


class Measure(unittest.TestCase):
    def test_the_shape_and_the_sums(self):
        decks = [deck("A", ["Sol Ring", "Grizzly Bears", "Stolen Identity"], "Krenko, Mob Boss"),
                 deck("B", ["Sol Ring", "Cultivate"], "Sam, Loyal Attendant")]
        m = reader_report.measure(helpers.cdb(), decks, {"Sam, Loyal Attendant": "today"})
        self.assertEqual(m["pool"]["n"], 4)
        self.assertEqual(sum(m["pool"]["regex"].values()), 4)
        self.assertEqual(sum(m["pool"]["forge"].values()), 4)
        self.assertEqual([d["cards"] for d in m["decks"]], [3, 2])
        self.assertEqual([c["tier"] for c in m["commanders"]], ["?", "today"])
        self.assertTrue(all(len(v["lines"]) == 3 for v in [{"lines": (0, 0, 0)}]))
        for row in m["unread"]:
            self.assertEqual(sorted(row), ["name", "quality", "unread"])
        md = reader_report.markdown(m)
        self.assertIn("## The pool: 4 distinct nonland cards", md)
        self.assertIn("| Sam, Loyal Attendant | today |", md)
        self.assertNotIn("TriggerDescription", md)  # numbers only, no Forge text

    def test_the_whole_pool_measure_on_a_few_cards(self):
        cards = [helpers.card(n) for n in ("Sol Ring", "Grizzly Bears", "Forest", "Stolen Identity")]
        A = reader_report.measure_all(helpers.cdb(), cards)
        self.assertEqual(A["n"], 3)  # the land is left out
        self.assertEqual(sum(A["forge"].values()), 3)
        self.assertTrue(all(sorted(r) == ["name", "quality", "unread"] for r in A["unread"]))
        md = reader_report.markdown(dict(reader_report.measure(helpers.cdb(), [], {}), all=A))
        self.assertIn("## The whole Commander-legal pool: 3 nonland cards", md)

    def test_play_words_leave_out_defaults_and_the_reader_tag(self):
        A = simcards.Ability
        s = simcards._blank("X")
        s.abilities = (A("etb", frozenset(), "draw", 1, {"by": "forge"}), A("etb", frozenset(), "removal", 1, {"default": True}))
        self.assertEqual(reader_report.play_words(s), ["etb draw 1"])

    @unittest.skipUnless(forgeread.available(), "data/raw/forge is not checked out")
    def test_the_script_runs_on_two_decks(self):
        with tempfile.TemporaryDirectory() as d:
            out, unread = os.path.join(d, "r.md"), os.path.join(d, "u.json")
            self.assertEqual(reader_report.main(["--decks", "2", "--out", out, "--unread", unread, "--no-all"]), 0)
            with open(unread) as f:
                u = json.load(f)
            self.assertEqual(u["count"], len(u["cards"]))
            self.assertTrue(os.path.getsize(out) > 500)


if __name__ == "__main__":
    unittest.main()
