"""Comment revisions: the prompt, validation of Claude's swaps, caching."""
import json
import tempfile
import unittest
from unittest import mock

from pcb import builder, curate, designer, revise, roles
from tests import helpers


def reply(changes=(), learned=(), text="Swapped two cards."):
    return {"reply": text, "changes": list(changes), "learned": list(learned)}


class Fixture(unittest.TestCase):
    def setUp(self):
        self.cdb, self.model = helpers.cdb(), helpers.model()
        self.st = helpers.precon_state()
        self.pool = {e["name"]: e for e in self.st["pool"]}
        used = {e["name"] for e in self.st["deck"]}
        self.theme = next(e for e in self.st["deck"] if e["slot"] == "synergy"
                          and self.pool.get(e["name"], {}).get("staple_rate", 0) < curate.STAPLE)["name"]
        self.unplayed = [e["name"] for e in self.st["pool"] if e["name"] not in used and e["primary"] == "synergy"
                         and designer.why_not(self.cdb, e["card"], self.st["info"], 2, 25.0, self.st["deck"]) is None]
        self.removal = next(e["name"] for e in self.st["deck"]
                            if e["slot"] == "removal" and roles.primary_role(self.cdb.roles(e["card"])) == "removal")


class Prompt(Fixture):
    def test_prompt_is_deterministic_and_complete(self):
        self.st["deck"][0]["pet"] = True
        a = revise.build_prompt(self.cdb, self.model, self.st, "fewer counterspells", "# Craft lessons\n- x",
                                ["more theft"])
        b = revise.build_prompt(self.cdb, self.model, self.st, "fewer counterspells", "# Craft lessons\n- x",
                                ["more theft"])
        self.assertEqual(a, b)
        self.assertIn("# The player's comment\nfewer counterspells", a)
        self.assertIn("# Earlier comments on this deck (oldest first)\n- more theft", a)
        self.assertIn("# Craft lessons\n- x", a)
        self.assertIn("[keep]", a)
        self.assertIn("Removal ", a)
        deck_names = {e["name"] for e in self.st["deck"]}
        self.assertFalse([e["name"] for e in revise.shortlist(self.st) if e["name"] in deck_names])
        self.assertLessEqual(len(revise.shortlist(self.st)), revise.SHORTLIST)


class Apply(Fixture):
    def test_legal_theme_swap_is_applied_with_impact(self):
        deck, applied, rejected = revise.apply(self.cdb, self.model, self.st, reply(
            [{"cut": self.theme, "add": self.unplayed[0], "why": "steals more"}]))
        self.assertEqual(rejected, [])
        self.assertEqual(applied[0]["add"], self.unplayed[0])
        row = next(e for e in deck if e["name"] == self.unplayed[0])
        self.assertEqual((row["tag"], row["replaced"], row["why"]), ("design", self.theme, "steals more"))
        self.assertIn("impact", row)
        self.assertEqual(row["_was"]["name"], self.theme)
        self.assertEqual(len(deck), len(self.st["deck"]))

    def test_rules_reject_bad_swaps(self):
        land = next(e["name"] for e in self.st["deck"] if e["slot"] == "land" and "Basic" not in e["card"]["type_line"])
        staple = next(e["name"] for e in self.st["deck"] if e["slot"] != "land"
                      and self.pool.get(e["name"], {}).get("staple_rate", 0) >= curate.STAPLE)
        self.st["deck"][[e["name"] for e in self.st["deck"]].index(self.theme)]["pet"] = True
        _, applied, rejected = revise.apply(self.cdb, self.model, self.st, reply([
            {"cut": self.theme, "add": self.unplayed[0], "why": ""},          # pet
            {"cut": land, "add": self.unplayed[0], "why": ""},                # land
            {"cut": staple, "add": self.unplayed[0], "why": ""},              # staple
            {"cut": self.removal, "add": self.unplayed[0], "why": ""},        # role floor
            {"cut": "Not In Deck", "add": self.unplayed[0], "why": ""},
            {"cut": self.removal, "add": "Lightning Bolt", "why": ""},        # off-color
        ]))
        self.assertEqual(applied, [])
        reasons = [r["reason"] for r in rejected]
        self.assertIn("pet card", reasons[0])
        self.assertIn("lands stay", reasons[1])
        self.assertIn("auto-include", reasons[2])
        self.assertIn("doesn't fill that role", reasons[3])
        self.assertIn("isn't in the deck", reasons[4])
        self.assertIn("color identity", reasons[5])

    def test_never_cards_are_refused(self):
        self.st["deck_brief"] = {"never": [self.unplayed[0]]}
        _, applied, rejected = revise.apply(self.cdb, self.model, self.st, reply(
            [{"cut": self.theme, "add": self.unplayed[0], "why": ""}]))
        self.assertEqual(applied, [])
        self.assertIn("never-play", rejected[0]["reason"])

    def test_at_most_eight(self):
        cut_ok = designer.cuttable(self.cdb, self.st["deck"])
        cuts = [e["name"] for e in self.st["deck"] if e["name"] in cut_ok
                and self.pool.get(e["name"], {}).get("staple_rate", 0) < curate.STAPLE][:10]
        changes = [{"cut": c, "add": a, "why": ""} for c, a in zip(cuts, self.unplayed)]
        self.assertGreaterEqual(len(changes), 9)
        _, applied, rejected = revise.apply(self.cdb, self.model, self.st, reply(changes))
        self.assertEqual(len(applied), revise.MAX_CHANGES)
        self.assertIn("8-swap limit", rejected[-1]["reason"])


class Call(Fixture):
    def test_revise_end_to_end_and_cached(self):
        answer = reply([{"cut": self.theme, "add": self.unplayed[0], "why": "x"}],
                       [{"text": "Wants more theft", "scope": "deck"}] + [{"text": "t%d" % i, "scope": "deck"}
                                                                          for i in range(9)])
        client = helpers.FakeClient([helpers.block("text", json.dumps(answer))])
        with tempfile.TemporaryDirectory() as d, mock.patch.object(builder, "find_combos", return_value=[]):
            out = revise.revise(self.cdb, self.model, self.st, " more  theft ", client=client, cache_dir=d)
            again = revise.revise(self.cdb, self.model, self.st, "more theft", client=client, cache_dir=d)
        self.assertEqual(len(client.calls), 1)  # same deck + comment + memory: cache hit
        self.assertFalse(out["call"]["cached"])
        self.assertTrue(again["call"]["cached"])
        self.assertEqual(out["reply"], "Swapped two cards.")
        self.assertEqual(len(out["learned"]), 5)
        self.assertEqual([a["add"] for a in out["applied"]], [self.unplayed[0]])

    def test_banned_combo_add_is_reverted(self):
        answer = reply([{"cut": self.theme, "add": self.unplayed[0], "why": "x"}])
        combo = {"cards": [self.unplayed[0], "Anowon, the Ruin Thief"], "produces": ["Infinite mill"], "size": 2,
                 "infinite": True}
        client = helpers.FakeClient([helpers.block("text", json.dumps(answer))])
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(builder, "find_combos", side_effect=[[combo], []]):
            out = revise.revise(self.cdb, self.model, self.st, "theft", client=client, cache_dir=d)
        self.assertEqual(out["applied"], [])
        self.assertIn(self.theme, {e["name"] for e in out["deck"]})
        self.assertIn("2-card infinite", out["rejected"][0]["reason"])

    def test_empty_comment_is_refused(self):
        with self.assertRaises(ValueError):
            revise.revise(self.cdb, self.model, self.st, "   ")


if __name__ == "__main__":
    unittest.main()
