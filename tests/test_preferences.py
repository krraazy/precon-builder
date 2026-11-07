"""What the player tells us: why-chips, comment lessons, deck scoping and craft promotion."""
import json
import os
import tempfile
import unittest

from pcb import deckbrief, preferences
from tests import helpers

A, R, K = "Anowon, the Ruin Thief", "Rhys the Exiled", "Krenko, Mob Boss"


class Chips(unittest.TestCase):
    def test_counter_to_removal_offers_the_role_shift_and_cheaper(self):
        cdb = helpers.cdb()
        chips = preferences.chips_for(cdb, helpers.card("Counterspell"), helpers.card("Fatal Push"))
        ids = [c["id"] for c in chips]
        self.assertEqual(ids[:2], ["role:removal:counterspells", "cheaper"])
        self.assertEqual(chips[0]["label"], "Prefer removal over counterspells")
        self.assertEqual(ids[-4:], ["stronger", "flavor", "theme", "testing"])

    def test_theme_for_theme_has_no_role_chip(self):
        chips = preferences.chips_for(helpers.cdb(), helpers.card("Blackblade Reforged"), helpers.card("Quietus Spike"))
        self.assertFalse(any(c["id"].startswith("role:") for c in chips))


class Lint(unittest.TestCase):
    def test_craft_lessons_must_not_name_cards_types_or_mechanics(self):
        cdb = helpers.cdb()
        self.assertIsNone(preferences.lint_craft(cdb, "Prefers removal over counterspells"))
        self.assertIsNone(preferences.lint_craft(cdb, "Values instant-speed interaction"))
        self.assertIsNone(preferences.lint_craft(cdb, "Cuts 6+ drops that don't win the game"))
        for bad in ("Likes Blackblade Reforged", "Prefers Counterspell over Murder", "Wants more Elves",
                    "More tokens please", "Loves equipment", "Counterspell is overrated",
                    "Wants more instants and flash", "Prefers blue spells over creatures",
                    "Hates extra combat and infinite combos", "Never play wheels", "Likes cards from Bloomburrow",
                    "Loves big flyers"):
            self.assertIsNotNone(preferences.lint_craft(cdb, bad), bad)


class MemoryStore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = os.path.join(self.tmp.name, "user", "memory.json")
        self.m = preferences.Memory(self.path)

    def test_testing_chip_saves_nothing(self):
        self.assertIsNone(self.m.add_why(A, "aaaaaaaaaaaa", "X", "Y", chip="testing"))

    def test_bad_chip_is_refused(self):
        with self.assertRaises(ValueError):
            self.m.add_why(A, "aaaaaaaaaaaa", "X", "Y", chip="role:everything:nothing")

    def test_a_lesson_is_suggested_at_three_commanders_and_used_only_once_confirmed(self):
        chip = "role:removal:counterspells"
        self.m.add_why(A, "aaaaaaaaaaaa", "Counterspell", "Murder", chip=chip)
        self.m.add_why(A, "bbbbbbbbbbbb", "Negate", "Murder", chip=chip)
        self.m.add_why(R, "cccccccccccc", "Counterspell", "Beast Within", chip=chip)
        self.assertEqual(self.m.craft_lessons(), [])  # two commanders: still collecting, never silent
        self.m.add_why(K, "dddddddddddd", "Counterspell", "Abrade", chip=chip)
        lessons = self.m.craft_lessons()
        self.assertEqual([(l["text"], l["status"], l["commanders"]) for l in lessons],
                         [("Prefers removal over counterspells", "suggested", [A, R, K])])
        self.assertEqual(self.m.craft_block(), "")  # suggested isn't used
        self.assertTrue(self.m.confirm(chip))
        self.assertEqual(self.m.craft_lessons()[0]["status"], "confirmed")
        self.assertIn("Prefers removal over counterspells", self.m.craft_block())

    def test_a_lesson_below_the_bar_cannot_be_confirmed(self):
        self.m.add_why(A, "aaaaaaaaaaaa", "X", "Y", chip="cheaper")
        self.assertFalse(self.m.confirm("cheaper"))
        self.assertEqual(self.m.craft_block(), "")

    def test_partner_order_is_one_commander(self):
        for i, c in enumerate(["Tymna the Weaver + Kraum, Ludevic's Opus", "Kraum, Ludevic's Opus + Tymna the Weaver",
                               A]):
            self.m.add_why(c, "%012d" % i, "X", "Y", chip="cheaper")
        self.assertEqual(self.m.craft_lessons(), [])  # 2 distinct commanders, not 3

    def test_contrary_evidence_holds_a_lesson_back(self):
        for i, c in enumerate([A, R, K]):
            self.m.add_why(c, "%012d" % i, "X", "Y", chip="cheaper")
        for i, c in enumerate([A, R, K, "Ygra, Eater of All"]):
            self.m.add_why(c, "%012d" % (10 + i), "X", "Y", chip="bigger")
        statuses = {l["key"]: l["status"] for l in self.m.craft_lessons()}
        self.assertNotIn("cheaper", statuses)  # more commanders went bigger than cheaper
        self.assertEqual(statuses.get("bigger"), "suggested")

    def test_stronger_never_reaches_design_mode_unless_the_deck_asks_for_power(self):
        for i, c in enumerate([A, R, K]):
            self.m.add_why(c, "%012d" % i, "X", "Y", chip="stronger")
        self.m.confirm("stronger")
        text = "Takes raw power over a weaker on-theme card"
        self.assertIn(text, self.m.craft_block())
        self.assertNotIn(text, self.m.craft_block(design=True))
        self.assertIn(text, self.m.craft_block(design=True, brief={"style": "big"}))
        self.assertNotIn(text, self.m.prompt_block("zzzzzzzzzzzz", {}, design=True))

    def test_repeated_comment_lessons_are_recorded_once(self):
        items = [{"text": "Likes cheap interaction", "scope": "craft"}]
        self.m.add_learned(helpers.cdb(), A, "aaaaaaaaaaaa", items)
        self.m.add_learned(helpers.cdb(), A, "aaaaaaaaaaaa", items)  # a cached revise answers again
        self.assertEqual(len(self.m.deck_reasons("aaaaaaaaaaaa")), 1)

    def test_deck_chips_never_promote_and_stay_in_their_deck(self):
        for cmd, bid in ((A, "aaaaaaaaaaaa"), (R, "cccccccccccc")):
            self.m.add_why(cmd, bid, "X", "Y", chip="flavor")
        self.assertEqual(self.m.craft_lessons(), [])
        block = self.m.deck_block("aaaaaaaaaaaa", None)
        self.assertIn("Better flavor: Y over X", block)
        self.assertEqual(self.m.deck_block("dddddddddddd", None), "")  # another build sees nothing

    def test_deck_block_has_brief_and_why_reasons_not_comment_lessons(self):
        self.m.add_why(A, "aaaaaaaaaaaa", "Counterspell", "Murder", chip="role:removal:counterspells")
        self.m.add_learned(helpers.cdb(), A, "aaaaaaaaaaaa", [{"text": "Wants more theft", "scope": "deck"}])
        block = self.m.deck_block("aaaaaaaaaaaa", deckbrief.normalize({"style": "wide"}))
        self.assertTrue(block.startswith("# The player, for this deck"))
        self.assertIn("Play style: go wide.", block)
        self.assertIn("- Prefers removal over counterspells (cut Counterspell for Murder)", block)
        self.assertNotIn("theft", block)
        self.assertEqual(len(self.m.deck_reasons("aaaaaaaaaaaa")), 2)  # the drawer shows both

    def test_learned_craft_that_fails_the_lint_becomes_deck(self):
        out = self.m.add_learned(helpers.cdb(), A, "aaaaaaaaaaaa", [
            {"text": "Prefers cheap interaction", "scope": "craft"}, {"text": "Loves equipment", "scope": "craft"},
            {"text": "  ", "scope": "deck"}])
        self.assertEqual([(r["text"], r["scope"]) for r in out],
                         [("Prefers cheap interaction", "craft"), ("Loves equipment", "deck")])

    def test_dismiss_stops_a_lesson_and_delete_removes_a_reason(self):
        r1 = self.m.add_why(A, "aaaaaaaaaaaa", "X", "Y", chip="cheaper")
        self.m.add_why(R, "cccccccccccc", "X", "Y", chip="cheaper")
        self.m.add_why(K, "dddddddddddd", "X", "Y", chip="cheaper")
        key = self.m.craft_lessons()[0]["key"]
        self.m.dismiss(key)
        self.assertEqual(self.m.craft_lessons(), [])
        self.m.add_why(R, "eeeeeeeeeeee", "X", "Y", chip="cheaper")
        self.assertEqual(self.m.craft_lessons(), [])  # dismissed stays dismissed
        self.assertEqual([d["key"] for d in self.m.dismissed_lessons()], [key])
        self.m.restore(key)
        self.assertEqual(self.m.craft_lessons()[0]["status"], "suggested")  # undo brings it back
        self.assertTrue(self.m.delete_reason(r1["id"]))
        self.assertFalse(self.m.delete_reason(r1["id"]))

    def test_persists_and_survives_a_corrupt_file(self):
        self.m.add_why(A, "aaaaaaaaaaaa", "X", "Y", chip="cheaper")
        self.assertEqual(len(preferences.Memory(self.path).deck_reasons("aaaaaaaaaaaa")), 1)
        with open(self.path, "w", encoding="utf-8") as f:
            f.write('{"reasons": [')
        fresh = preferences.Memory(self.path)
        self.assertEqual(fresh.deck_reasons("aaaaaaaaaaaa"), [])
        self.assertTrue([n for n in os.listdir(os.path.dirname(self.path)) if n.startswith("memory.json.bad")])

    def test_reasons_with_the_wrong_shape_are_dropped(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        good = {"id": "r1", "source": "why", "commander": A, "build_id": "aaaaaaaaaaaa", "cut": "X", "add": "Y",
                "chip": "cheaper", "text": "t", "scope": "craft", "key": "cheaper", "created": 1}
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump({"reasons": [good, {"text": "no keys"}, "junk"], "dismissed": "abc"}, f)
        m = preferences.Memory(self.path)
        self.assertEqual([r["id"] for r in m.deck_reasons("aaaaaaaaaaaa")], ["r1"])
        self.assertEqual(m.craft_lessons(), [])
        self.assertIn("(cut X for Y)", m.prompt_block("aaaaaaaaaaaa", None))
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump({"reasons": "abc"}, f)
        self.assertEqual(preferences.Memory(self.path).deck_reasons("aaaaaaaaaaaa"), [])

    def test_prompt_block_is_empty_with_no_memory(self):
        self.assertEqual(self.m.prompt_block("aaaaaaaaaaaa", None), "")
        self.assertEqual(self.m.prompt_block("aaaaaaaaaaaa", deckbrief.normalize({})), "")


if __name__ == "__main__":
    unittest.main()
