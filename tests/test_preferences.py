"""What the player tells us: why-chips, comment lessons, deck scoping and craft promotion."""
import json
import os
import tempfile
import unittest

from pcb import deckbrief, preferences
from tests import helpers

A, R = "Anowon, the Ruin Thief", "Rhys the Exiled"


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
                    "More tokens please", "Loves equipment"):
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

    def test_promotion_needs_two_commanders(self):
        self.m.add_why(A, "aaaaaaaaaaaa", "Counterspell", "Murder", chip="role:removal:counterspells")
        self.m.add_why(A, "bbbbbbbbbbbb", "Negate", "Murder", chip="role:removal:counterspells")
        self.assertEqual(self.m.craft_lessons(), [])  # same commander twice: still a local habit
        self.m.add_why(R, "cccccccccccc", "Counterspell", "Beast Within", chip="role:removal:counterspells")
        lessons = self.m.craft_lessons()
        self.assertEqual([(l["text"], l["commanders"]) for l in lessons],
                         [("Prefers removal over counterspells", [A, R])])
        self.assertIn("Prefers removal over counterspells", self.m.craft_block())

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
        key = self.m.craft_lessons()[0]["key"]
        self.m.dismiss(key)
        self.assertEqual(self.m.craft_lessons(), [])
        self.m.add_why(R, "eeeeeeeeeeee", "X", "Y", chip="cheaper")
        self.assertEqual(self.m.craft_lessons(), [])  # dismissed stays dismissed
        self.assertTrue(self.m.delete_reason(r1["id"]))
        self.assertFalse(self.m.delete_reason(r1["id"]))

    def test_persists_and_survives_a_corrupt_file(self):
        self.m.add_why(A, "aaaaaaaaaaaa", "X", "Y", chip="cheaper")
        self.assertEqual(len(preferences.Memory(self.path).deck_reasons("aaaaaaaaaaaa")), 1)
        with open(self.path, "w") as f:
            f.write('{"reasons": [')
        fresh = preferences.Memory(self.path)
        self.assertEqual(fresh.deck_reasons("aaaaaaaaaaaa"), [])
        self.assertTrue([n for n in os.listdir(os.path.dirname(self.path)) if n.startswith("memory.json.bad")])

    def test_reasons_with_the_wrong_shape_are_dropped(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        good = {"id": "r1", "source": "why", "commander": A, "build_id": "aaaaaaaaaaaa", "cut": "X", "add": "Y",
                "chip": "cheaper", "text": "t", "scope": "craft", "key": "cheaper", "created": 1}
        with open(self.path, "w") as f:
            json.dump({"reasons": [good, {"text": "no keys"}, "junk"], "dismissed": "abc"}, f)
        m = preferences.Memory(self.path)
        self.assertEqual([r["id"] for r in m.deck_reasons("aaaaaaaaaaaa")], ["r1"])
        self.assertEqual(m.craft_lessons(), [])
        self.assertIn("(cut X for Y)", m.prompt_block("aaaaaaaaaaaa", None))
        with open(self.path, "w") as f:
            json.dump({"reasons": "abc"}, f)
        self.assertEqual(preferences.Memory(self.path).deck_reasons("aaaaaaaaaaaa"), [])

    def test_prompt_block_is_empty_with_no_memory(self):
        self.assertEqual(self.m.prompt_block("aaaaaaaaaaaa", None), "")
        self.assertEqual(self.m.prompt_block("aaaaaaaaaaaa", deckbrief.normalize({})), "")


if __name__ == "__main__":
    unittest.main()
