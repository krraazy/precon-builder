"""Comment revisions: the prompt, validation of Claude's swaps, caching."""
import copy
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
    def test_a_card_cut_in_this_batch_cant_come_back(self):
        other = next(e["name"] for e in self.st["deck"] if e["slot"] == "synergy" and e["name"] != self.theme
                     and self.pool.get(e["name"], {}).get("staple_rate", 0) < curate.STAPLE)
        changes = [{"cut": self.theme, "add": self.unplayed[0], "why": "w"},
                   {"cut": other, "add": self.theme, "why": "w"}]
        deck, applied, rejected = revise.apply(self.cdb, self.model, self.st, {"changes": changes})
        self.assertEqual([a["add"] for a in applied], [self.unplayed[0]])
        self.assertIn("was cut earlier in this batch", rejected[0]["reason"])
        self.assertEqual(len({d["name"] for d in deck}), len(deck))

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



class DesignGate(unittest.TestCase):
    """Spec J: in Design builds, comment revisions self-score their adds and the purpose gate checks them."""

    def setUp(self):
        self.cdb, self.model = helpers.cdb(), helpers.model()
        self.st = copy.deepcopy(helpers.design_state())
        self.pool = {e["name"]: e for e in self.st["pool"]}
        self.cut = next(d["name"] for d in self.st["deck"] if d["slot"] == "synergy" and not d.get("pet")
                        and self.pool.get(d["name"], {}).get("staple_rate", 0) < curate.STAPLE)
        taken = set(self.pool) | {d["name"] for d in self.st["deck"]}
        self.unscored = next(c["name"] for c in self.cdb.by_id.values() if c["name"] not in taken
                             and not c.get("game_changer") and roles.primary_role(self.cdb.roles(c)) == "synergy"
                             and not designer._is_tutor(self.cdb, c)
                             and curate.is_body(c)  # a body, so Anowon's bodies floor stays out of these tests
                             and designer.why_not(self.cdb, c, self.st["info"], 2, 25.0, self.st["deck"]) is None)

    def apply(self, add, scores, state=None):
        m, t, e, r = scores
        ch = {"cut": self.cut, "add": add, "why": "w", "M": m, "T": t, "E": e, "R": r, "purpose": "thematic"}
        return revise.apply(self.cdb, self.model, state or self.st, {"changes": [ch]})

    def test_an_unscored_add_that_fails_the_gate_is_refused(self):
        deck, applied, rejected = self.apply(self.unscored, (1, 5, 1, 2))
        self.assertEqual(applied, [])
        self.assertIn("fails the purpose gate: M1 T5 E1", rejected[0]["reason"])

    def test_an_unscored_add_that_passes_is_self_scored(self):
        deck, applied, rejected = self.apply(self.unscored, (4, 4, 3, 3))
        new = next(d for d in deck if d["name"] == self.unscored)
        self.assertEqual((new["M"], new["T"], new["E"], new["R"], new["self_scored"]), (4, 4, 3, 3, True))
        self.assertTrue(applied[0]["self_scored"])

    def test_the_scorers_scores_beat_a_higher_claim(self):
        used = {d["name"] for d in self.st["deck"]}
        name = next(n for n, e in self.pool.items() if "total" in e and n not in used and e["primary"] != "land"
                    and not e["card"].get("game_changer") and not designer._is_tutor(self.cdb, e["card"])
                    and designer.why_not(self.cdb, e["card"], self.st["info"], 2, 25.0, self.st["deck"]) is None)
        st = copy.deepcopy(self.st)
        for e in st["pool"]:
            if e["name"] == name:
                e.update(M=1, T=1, E=1)
        deck, applied, rejected = self.apply(name, (5, 5, 5, 5), st)
        self.assertEqual(applied, [])
        self.assertIn("fails the purpose gate: M1 T1 E1", rejected[0]["reason"])

    def test_precon_revisions_are_not_gated(self):
        st = helpers.precon_state()
        pool = {e["name"]: e for e in st["pool"]}
        cut = next(e["name"] for e in st["deck"] if e["slot"] == "synergy"
                   and pool.get(e["name"], {}).get("staple_rate", 0) < curate.STAPLE)
        used = {e["name"] for e in st["deck"]}
        add = next(e["name"] for e in st["pool"] if e["name"] not in used and e["primary"] == "synergy"
                   and designer.why_not(self.cdb, e["card"], st["info"], 2, 25.0, st["deck"]) is None)
        ch = {"cut": cut, "add": add, "why": "w", "M": 1, "T": 5, "E": 1, "R": 2, "purpose": "thematic"}
        deck, applied, rejected = revise.apply(self.cdb, self.model, st, {"changes": [ch]})
        self.assertEqual(len(applied), 1)
        self.assertNotIn("self_scored", next(d for d in deck if d["name"] == add))

    def test_curation_and_revise_give_the_same_verdict(self):
        card = self.cdb.by_name[self.unscored.lower()]
        old = next(d for d in self.st["deck"] if d["name"] == self.cut)
        claim = {"M": 1, "T": 5, "E": 1, "R": 2, "purpose": "thematic"}
        said = curate.role_floor(self.cdb, old, card, self.pool, claimed=claim, gate=True)
        _, _, rejected = self.apply(self.unscored, (1, 5, 1, 2))
        self.assertEqual(rejected[0]["reason"], said)

    def test_the_shortlist_leaves_out_cards_that_fail_the_gate(self):
        names = [e["name"] for e in revise.shortlist(self.st)]
        weak = names[0]
        st = copy.deepcopy(self.st)
        for e in st["pool"]:
            if e["name"] == weak:
                e.update(M=1, T=1, E=1)
        self.assertNotIn(weak, [e["name"] for e in revise.shortlist(st)])
        precon = helpers.precon_state()  # the gate is Design-only: a Precon shortlist is never filtered
        first = revise.shortlist(precon)[0]["name"]
        for e in precon["pool"]:
            if e["name"] == first:
                e.update(M=1, T=1, E=1)
        self.assertIn(first, [e["name"] for e in revise.shortlist(precon)])

    def swap(self, state, body_cut):
        pool = {e["name"]: e for e in state["pool"]}
        cut = next(d["name"] for d in state["deck"] if d["slot"] == "synergy" and not d.get("pet")
                   and curate.is_body(d["card"]) == body_cut and pool.get(d["name"], {}).get("staple_rate", 0) < curate.STAPLE)
        used = {d["name"] for d in state["deck"]}
        add = next(e["name"] for e in state["pool"] if e["name"] not in used and e["primary"] == "synergy"
                   and not curate.is_body(e["card"]) and curate.defensible(e) is not False
                   and designer.why_not(self.cdb, e["card"], state["info"], 2, 25.0, state["deck"]) is None)
        return {"changes": [{"cut": cut, "add": add, "why": "w", "M": 4, "T": 4, "E": 3, "R": 3,
                             "purpose": "thematic"}]}

    def test_a_design_revision_cant_cut_a_body_for_a_non_body_at_the_floor(self):
        have = curate.bodies(self.st["deck"])
        with mock.patch.object(curate, "BODY_FLOOR", have):
            _, applied, rejected = revise.apply(self.cdb, self.model, self.st, self.swap(self.st, True))
        self.assertEqual(applied, [])
        self.assertIn("needs %d bodies" % have, rejected[0]["reason"])
        with mock.patch.object(curate, "BODY_FLOOR", have - 1):  # above the floor, it's fine
            _, applied, rejected = revise.apply(self.cdb, self.model, self.st, self.swap(self.st, True))
        self.assertEqual((len(applied), rejected), (1, []))

    def test_precon_revisions_have_no_bodies_floor(self):
        st = helpers.precon_state()
        with mock.patch.object(curate, "BODY_FLOOR", 99), \
                mock.patch.object(curate.engine, "needs_bodies", return_value=["attack"]):
            _, applied, rejected = revise.apply(self.cdb, self.model, st, self.swap(st, True))
            self.assertNotIn("# Bodies", revise.build_prompt(self.cdb, self.model, st, "more removal"))
        self.assertEqual((len(applied), rejected), (1, []))

    def test_the_design_prompt_states_the_floor(self):
        p = revise.build_prompt(self.cdb, self.model, self.st, "more removal")
        self.assertIn("# Bodies (creatures and creature-token makers, marked [body] in the deck): %d, floor %d"
                      % (curate.bodies(self.st["deck"]), curate.BODY_FLOOR), p)
        self.assertIn("[body]", p)
        self.assertNotIn("[body]", revise.build_prompt(self.cdb, self.model, helpers.precon_state(), "more removal"))

    def test_the_prompt_and_schema_ask_for_scores(self):
        self.assertTrue(set("MTER") <= set(revise.SCHEMA["properties"]["changes"]["items"]["required"]))
        self.assertIn(curate.SCORE_RUBRIC, revise.SYSTEM)

if __name__ == "__main__":
    unittest.main()
