"""pcb.review: the readable per-deck review file and the blank feedback form next to it. Offline, no AI."""
import copy
import os
import re
import tempfile
import unittest
from unittest import mock

from pcb import review, rules, salt, web
from tests import helpers

ORDER = ["Lands", "Ramp", "Card draw", "Removal", "Board wipes", "Theme", "Twist", "Big moments", "Flavor anchors"]


def card_lines(text):
    """Decklist lines ('- 1 Name ...') under the decklist heading."""
    deck = text.split("## Decklist", 1)[1]
    return re.findall(r"^- (\d+) (.+?)(?: — .*)?$", deck, re.M)


class Render(unittest.TestCase):
    def test_precon_review_has_every_part_in_order(self):
        st = helpers.precon_state()
        text = review.render(helpers.cdb(), helpers.model(), st)
        heads = [text.index(h) for h in ("## Brief", "## Counts", "## Rule checks", "## Decklist")]
        self.assertEqual(heads, sorted(heads))
        groups = [text.index("### " + g) for g in ORDER]
        self.assertEqual(groups, sorted(groups))
        self.assertIn("Precon mode has no design brief", text)
        self.assertIn("| Lands | 38 | 37–38 |", text)
        self.assertIn("| Ramp |", text)
        self.assertIn("All rule checks pass.", text)

    def test_the_web_is_counted_next_to_wotcs_range(self):
        text = review.render(helpers.cdb(), helpers.model(), helpers.precon_state())
        counts = text.split("## Counts", 1)[1].split("## Rule checks", 1)[0]
        self.assertIn("| Cards linked to 2+ others |", counts)
        self.assertIn("| Packages |", counts)
        for pk in web.summary(helpers.cdb(), helpers.precon_state()["deck"], helpers.precon_state()["info"])["packages"]:
            self.assertIn("| Enablers per payoff: %s |" % pk["label"], counts)

    def test_the_brief_names_salty_cards(self):
        st = helpers.precon_state()
        name = next(e["name"] for e in st["deck"] if e["slot"] != "land")
        with mock.patch.object(salt, "scores", return_value={name: 2.4}):
            text = review.render(helpers.cdb(), helpers.model(), st)
        self.assertIn("- Salt: 1 card EDHREC players rate 2+ of 4 to play against: %s 2.4" % name, text)

    def test_a_tuned_deck_is_counted_against_its_tuned_target_with_avg_mana_value(self):
        st = dict(copy.deepcopy(helpers.precon_state()), tuned={"bracket": 3, "label": "Tuned: bracket 3 (Upgraded)",
                                                               "source": "inferred", "swaps": []})
        counts = review.render(helpers.cdb(), helpers.model(), st).split("## Counts", 1)[1].split("## Rule checks")[0]
        self.assertIn("| Target | Middle |", counts)
        self.assertRegex(counts, r"\| Lands \| \d+ \| 35–37 \|")
        self.assertRegex(counts, r"\| Avg mana value \| [\d.]+ \| 2\.9–3\.3 \|")

    def test_the_playtest_section_lists_before_after_swaps_unfilled_and_honesty(self):
        st = copy.deepcopy(helpers.precon_state())
        rec = helpers.fake_playtest(st)
        st["deck"] = rec.pop("deck")
        st["playtest"] = rec
        text = review.render(helpers.cdb(), helpers.model(), st)
        self.assertLess(text.index("## Rule checks"), text.index("## Playtest"))
        self.assertLess(text.index("## Playtest"), text.index("## Decklist"))
        section = text.split("## Playtest", 1)[1].split("## Decklist", 1)[0]
        self.assertIn("52% -> 58% of games on pace (simulated", section)
        self.assertIn("target 60%", section)
        self.assertIn(rec["honesty"][0], section)
        for s in rec["swaps"]:
            self.assertIn(s["finding"], section)
            self.assertIn("%s -> %s" % (s["cut"], s["add"]), section)
        for u in rec["unfilled"]:
            self.assertIn(u["question"], section)
            self.assertIn(u["reason"], section)
        self.assertIn("read 54 of 61", section.lower())
        self.assertIn("Not enough creatures?", section)
        tuned = dict(st, tuned={"bracket": 3, "label": "Tuned: bracket 3 (Upgraded)", "source": "inferred", "swaps": []})
        text = review.render(helpers.cdb(), helpers.model(), tuned)
        self.assertLess(text.index("## Tuning"), text.index("## Playtest"))
        self.assertNotIn("## Playtest", review.render(helpers.cdb(), helpers.model(), helpers.precon_state()))

    def test_a_stale_playtest_record_is_marked_in_the_review(self):
        # the review file is the durable record: a record of an earlier deck must not read as this deck's
        st = copy.deepcopy(helpers.precon_state())
        rec = helpers.fake_playtest(st)
        st["deck"] = rec.pop("deck")
        st["playtest"] = rec
        fresh = review.render(helpers.cdb(), helpers.model(), st).split("## Playtest", 1)[1].split("## Decklist")[0]
        self.assertNotIn("stale", fresh.lower())
        st["playtest"] = dict(rec, signature="000000000000")
        text = review.render(helpers.cdb(), helpers.model(), st)
        section = text.split("## Playtest", 1)[1].split("## Decklist")[0]
        self.assertIn("stale", section.lower())
        self.assertIn("the deck changed after", section)

    def test_every_card_is_listed_once(self):
        st = helpers.precon_state()
        lines = card_lines(review.render(helpers.cdb(), helpers.model(), st))
        names = [n for _, n in lines]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(sum(int(q) for q, _ in lines), 99)  # the commander is listed above the groups

    def test_design_review_puts_the_brief_on_top_and_groups_its_cards(self):
        st = copy.deepcopy(helpers.design_state())
        text = review.render(helpers.cdb(), helpers.model(), st)
        brief = text.split("## Counts", 1)[0]
        self.assertIn("Main plan: Rogues connect, every hit mills, and milled creatures refill the hand.", brief)
        self.assertIn("Twist: One huge mill turn empties a library.", brief)
        self.assertIn("Theme by trigger:", brief)
        section = lambda g: text.split("### " + g, 1)[1].split("###", 1)[0]  # noqa: E731
        self.assertIn("Maddening Cacophony", section("Twist"))
        self.assertIn("Guul Draz Assassin", section("Flavor anchors"))

    def test_a_refused_brief_pick_says_why_it_isnt_in_the_deck(self):
        st = copy.deepcopy(helpers.design_state())
        st["design_mode"]["brief_refused"] = [{"card": "Damnation", "label": "big moment",
                                                "why": "costs $21.32, over the $20 cap"}]
        brief = review.render(helpers.cdb(), helpers.model(), st).split("## Counts", 1)[0]
        self.assertIn("Not in the deck: Damnation (big moment): costs $21.32, over the $20 cap", brief)

    def test_rule_warnings_and_fixes_are_listed(self):
        st = helpers.precon_state()
        st["deck"] = [e for e in st["deck"] if rules.kind(helpers.cdb(), e) != "wipe"]  # no wipes, 9x cards
        st["rules"] = {"fixed": [{"rule": "ramp", "detail": "Ramp 17 above WotC's range 11-16", "cut": "Mind Stone",
                                  "add": "Thing"}]}
        text = review.render(helpers.cdb(), helpers.model(), st)
        checks = text.split("## Rule checks", 1)[1].split("## Decklist", 1)[0]
        self.assertIn("Board wipes 0 is below WotC's range 3-4", checks)
        self.assertIn("The deck has", checks)
        self.assertIn("Mind Stone → Thing", checks)


class Write(unittest.TestCase):
    def test_writes_the_review_and_a_feedback_form_it_never_overwrites(self):
        st = helpers.precon_state()
        with tempfile.TemporaryDirectory() as d:
            paths = review.write(helpers.cdb(), helpers.model(), st, "0123456789ab", root=d, date="2026-10-15")
            self.assertEqual(os.path.basename(paths["review"]), "2026-10-15-anowon-the-ruin-thief-0123456789ab.md")
            self.assertEqual(os.path.basename(paths["feedback"]),
                             "2026-10-15-anowon-the-ruin-thief-0123456789ab-feedback.md")
            with open(paths["feedback"], encoding="utf-8") as f:
                form = f.read()
            for s in ("Date: 2026-10-15", "Commander: Anowon, the Ruin Thief", "## What's wrong",
                      "## “WotC would never” cards", "## Missing cards", "## Playtest log", "| Turn it ended |",
                      "8 turns"):
                self.assertIn(s, form)
            with open(paths["feedback"], "a", encoding="utf-8") as f:
                f.write("my notes\n")
            review.write(helpers.cdb(), helpers.model(), st, "0123456789ab", root=d, date="2026-10-15")
            with open(paths["feedback"], encoding="utf-8") as f:
                self.assertTrue(f.read().endswith("my notes\n"))  # the player's notes stay
            with open(paths["review"], encoding="utf-8") as f:
                self.assertIn("## Decklist", f.read())
            self.assertEqual(review.find(d, "0123456789ab"), paths)
            later = review.write(helpers.cdb(), helpers.model(), st, "0123456789ab", root=d, date="2026-10-16")
            self.assertEqual(later, paths)  # the same revision saved again on a later day keeps its files
            self.assertEqual(len(os.listdir(d)), 2)
            self.assertIsNone(review.find(d, "ffffffffffff"))


if __name__ == "__main__":
    unittest.main()
