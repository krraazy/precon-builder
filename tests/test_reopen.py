"""pcb.reopen: the triggers, the validation that protects the concept, and conflicts. Offline, fake answers."""
import collections
import copy
import unittest
from unittest import mock

from pcb import builder, curate, designer, directions, identity, reopen
from tests import helpers

ANOWON = "Anowon, the Ruin Thief"


def change(cut, add):
    """A repair change. Its claimed scores pass the gate; for scored candidates the scorer's scores are used."""
    return {"cut": cut, "add": add, "job": "", "why": "w", "M": 3, "T": 3, "E": 3, "R": 3, "purpose": "thematic"}


def edit(action, package="", into="", job="", min_=0):
    return {"action": action, "package": package, "into": into, "job": job, "min": min_, "why": "w"}


class Checks(unittest.TestCase):
    def clean(self):
        deck = [{"name": "x%d" % i, "slot": "synergy"} for i in range(4)]
        view = {"packages": [{"name": "Rogues", "live": True, "weak": False}], "isolated": []}
        closing = {"primary": {"missing": []}, "short": [], "no_backup": False}
        essentials = [{"id": "e", "what": "w", "expressed": True}, {"id": "t", "what": "tone", "expressed": None}]
        return deck, view, closing, essentials, [{"dimension": "identity", "answer": "a", "ok": True}]

    def fired(self, change_state):
        state = self.clean()
        change_state(*state)
        return [f["check"] for f in reopen.checks(*state)]

    def test_a_clean_deck_fails_nothing(self):
        self.assertEqual(reopen.checks(*self.clean()), [])

    def test_each_check_fires_on_its_own(self):
        self.assertEqual(self.fired(lambda d, v, c, e, s: c["primary"]["missing"].append("Bolt")), ["win path"])
        self.assertEqual(self.fired(lambda d, v, c, e, s: c["short"].append("Mill payoffs")), ["win path"])
        self.assertEqual(self.fired(lambda d, v, c, e, s: c.update(no_backup=True)), ["win path"])
        self.assertEqual(self.fired(lambda d, v, c, e, s: v["packages"][0].update(live=False)), ["package"])
        self.assertEqual(self.fired(lambda d, v, c, e, s: v["packages"][0].update(weak=True)), ["package"])
        self.assertEqual(self.fired(lambda d, v, c, e, s: v["packages"][0].update(live=None)), [])  # no jobs
        self.assertEqual(self.fired(lambda d, v, c, e, s: v["isolated"].extend(["x0", "x1"])), ["isolated"])
        self.assertEqual(self.fired(lambda d, v, c, e, s: v["isolated"].append("x0")), [])  # 1 of 4 isn't over 25%
        self.assertEqual(self.fired(lambda d, v, c, e, s: e[0].update(expressed=False)), ["essentials"])
        self.assertEqual(self.fired(lambda d, v, c, e, s: s[0].update(ok=False)), ["self-check"])

    def test_conflicts_come_from_the_repair_and_from_refusals_that_blocked_that_check(self):
        still = [{"check": "package", "detail": "Rogues is not live"},
                 {"check": "isolated", "detail": "3 of 10 theme cards are isolated"},
                 {"check": "essentials", "detail": "essential heist has no card in the deck"}]
        statuses = [{"check": "package", "status": "conflict", "why": "no card"},
                    {"check": "win path", "status": "conflict", "why": "it passes now"}]  # not still failing: not shown
        sig = [{"add": "X", "cut": "Y", "reason": reopen.PROTECT + "Y is a signature card", "blocks": []}]
        ess = [{"action": "drop", "package": "rogues", "reason": reopen.PROTECT + "rogues is essential",
                "blocks": ["essentials", "package"]}]
        self.assertEqual(reopen.conflicts(statuses, still, sig), [{"check": "package", "why": "no card"}])
        self.assertEqual([c["check"] for c in reopen.conflicts(statuses, still, ess)], ["package", "essentials"])
        self.assertEqual(reopen.conflicts([], [{"check": "win path", "detail": "there's no backup path"}], ess), [])

    def test_pets_dont_count_toward_the_isolated_share(self):
        deck, view, closing, essentials, sc = self.clean()
        deck[0]["pet"] = deck[1]["pet"] = True  # the player's picks: the reopen can't cut them
        view["isolated"].extend(["x0", "x1"])
        self.assertEqual(reopen.checks(deck, view, closing, essentials, sc), [])
        view["isolated"].append("x2")  # 1 of the 2 non-pet theme cards
        self.assertEqual([f["check"] for f in reopen.checks(deck, view, closing, essentials, sc)], ["isolated"])

    def test_every_check_has_a_stable_key(self):
        deck, view, closing, essentials, sc = self.clean()
        closing.update(no_backup=True)
        view["packages"][0].update(id="rogues", weak=True)
        essentials[0].update(expressed=False)
        sc[0].update(ok=False)
        self.assertEqual([f["key"] for f in reopen.checks(deck, view, closing, essentials, sc)],
                         ["win path:no_backup", "package:rogues", "essentials:e", "self-check:identity"])

    def test_signature_status_says_what_the_repair_did(self):
        before, after = [{"name": "A"}, {"name": "B"}], [{"name": "Z"}, {"name": "B"}]
        cb = {"interactions": [{"how": "h", "cards": ["A", "B"]}, {"how": "t", "cards": []}]}
        out = reopen.signature_status(before, after, ["A"], cb, [{"cut": "A", "add": "Z", "why": "w"}])
        self.assertEqual([s["status"] for s in out], ["cut", "changed", "not code-checked"])
        self.assertEqual(out[0]["why"], "swapped for Z: w")


class Apply(unittest.TestCase):
    def setUp(self):
        self.st = copy.deepcopy(helpers.design_state())
        dm = self.st["design_mode"]
        self.deck, self.pool, self.brief, self.cb = self.st["deck"], self.st["pool"], dm["identity"], dm["creative_brief"]
        cdb, by_pool, used = helpers.cdb(), {e["name"]: e for e in self.pool}, {d["name"] for d in self.deck}
        protected = reopen.signature_cards([], [], self.cb)  # the brief's intended-interaction cards
        self.theme = [d["name"] for d in self.deck if d["slot"] == "synergy" and not d.get("pet")
                      and d["name"] not in protected
                      and by_pool.get(d["name"], {}).get("staple_rate", 0) < curate.STAPLE]
        self.adds = [e["name"] for e in sorted(self.pool, key=lambda e: -e.get("total", 0))
                     if "total" in e and e["name"] not in used and curate.defensible(e) is not False
                     and not e["card"].get("game_changer") and not designer._is_tutor(cdb, e["card"])
                     and designer.why_not(cdb, e["card"], self.st["info"], 2, 25.0, self.deck) is None]

    def apply(self, changes=(), edits=(), rels=(), new_rels=(), deck=None, pool=None, brief=None, cb=None):
        result = dict(helpers.FAKE_REOPEN, changes=list(changes), package_edits=list(edits),
                      relationships=list(new_rels))
        with mock.patch.object(builder, "find_combos", return_value=[]):
            return reopen.apply(helpers.cdb(), self.st["info"], deck or self.deck, pool or self.pool,
                                brief or self.brief, cb or self.cb, list(rels), [], result, 2, 25.0)

    def test_at_most_eight_swaps_and_slots_never_move(self):
        self.assertGreaterEqual(min(len(self.theme), len(self.adds)), 10)
        with mock.patch.object(curate, "BODY_FLOOR", 0):  # Anowon's bodies floor would refuse some swaps first
            deck, _, applied, rejected, _ = self.apply([change(c, a) for c, a in zip(self.theme[:10],
                                                                                     self.adds[:10])])
        self.assertEqual(len(applied), reopen.MAX_CHANGES)
        self.assertEqual([r["reason"] for r in rejected], ["over the 8-change limit"] * 2)
        slots = lambda dk: collections.Counter(d["slot"] for d in dk)  # noqa: E731
        self.assertEqual(slots(deck), slots(self.deck))

    def test_adds_come_only_from_scored_candidates(self):
        pool = [{k: v for k, v in e.items() if k != "total"} if e["name"] == self.adds[0] else e for e in self.pool]
        deck, _, applied, rejected, _ = self.apply([change(self.theme[0], self.adds[0])], pool=pool)
        self.assertEqual(applied, [])
        self.assertIn("isn't one of the scored candidates", rejected[0]["reason"])

    def test_a_gate_failing_candidate_is_refused_whatever_the_repair_claims(self):
        pool = [dict(e, M=1, T=1, E=1) if e["name"] == self.adds[0] else e for e in self.pool]
        deck, _, applied, rejected, _ = self.apply([change(self.theme[0], self.adds[0])], pool=pool)
        self.assertEqual(applied, [])
        self.assertIn("fails the purpose gate: M1 T1 E1", rejected[0]["reason"])

    def test_a_signature_card_needs_a_replacement_relationship(self):
        a, b, add = self.theme[0], self.theme[1], self.adds[0]
        rels = [{"cards": [a, b], "package": "rogues", "type": "rules", "how": "", "quotes": [], "evidence": "quoted"}]
        deck, _, applied, rejected, _ = self.apply([change(a, add)], rels=rels)
        self.assertIn(a, {d["name"] for d in deck})
        self.assertTrue(rejected[-1]["reason"].startswith(reopen.PROTECT))
        replacement = [{"cards": [add, b], "package": "rogues", "type": "synergy", "how": "h", "quotes": []}]
        deck, _, applied, _, _ = self.apply([change(a, add)], rels=rels, new_rels=replacement)
        self.assertIn(add, {d["name"] for d in deck})
        with_commander = [{"cards": [ANOWON, add], "package": "rogues", "type": "synergy", "how": "h", "quotes": []}]
        deck, _, applied, _, _ = self.apply([change(a, add)], rels=rels, new_rels=with_commander)
        self.assertIn(add, {d["name"] for d in deck})  # the commander counts as a deck card

    def test_a_chained_swap_cant_sneak_a_signature_card_out(self):
        a, b = self.theme[0], self.theme[1]
        rels = [{"cards": [a, b], "package": "rogues", "type": "rules", "how": "", "quotes": [], "evidence": "quoted"}]
        deck, _, applied, rejected, _ = self.apply([change(a, self.adds[0]), change(self.adds[0], self.adds[1])],
                                                   rels=rels)
        self.assertIn(a, {d["name"] for d in deck})
        self.assertEqual(applied, [])
        self.assertTrue(any(r["reason"].startswith(reopen.PROTECT) for r in rejected))

    def test_a_claimed_job_doesnt_count_for_a_scored_card(self):
        by_pool = {e["name"]: e for e in self.pool}
        add = next(n for n in self.adds if "mill_payoffs" not in by_pool[n]["jobs"])
        deck, _, applied, _, _ = self.apply([dict(change(self.theme[0], add), job="mill_payoffs")])
        new = next(d for d in deck if d["name"] == add)
        self.assertEqual(sorted(new.get("jobs") or []), sorted(by_pool[add]["jobs"]))  # the scorer's jobs stand

    def test_an_essential_keeps_a_card(self):
        brief, cb, deck = copy.deepcopy(self.brief), copy.deepcopy(self.cb), copy.deepcopy(self.deck)
        directions.chosen(brief["directions"])["packages"].append(
            {"id": "solo", "name": "Solo", "loop": "", "essential": True, "twist": False})
        brief["jobs"].append({"id": "solo_job", "name": "Solo job", "description": "", "min": 1, "max": 1,
                              "directions": ["C"], "package": "solo", "part": "payoff", "essential": True})
        cb["essentials"].append({"id": "solo_e", "what": "the solo card", "kind": "package", "package": "solo"})
        holder = next(d for d in deck if d["name"] == self.theme[0])
        holder["jobs"] = list(holder.get("jobs") or []) + ["solo_job"]
        out, _, applied, rejected, _ = self.apply([change(holder["name"], self.adds[0])], deck=deck, brief=brief, cb=cb)
        self.assertIn(holder["name"], {d["name"] for d in out})
        self.assertEqual(applied, [])
        self.assertTrue(any(r["reason"].startswith(reopen.PROTECT) and "solo_e" in r["reason"] for r in rejected))

    def test_an_interaction_essential_keeps_its_last_named_card(self):
        cb = copy.deepcopy(self.cb)
        cb["essentials"].append({"id": "steal", "what": "w", "kind": "interaction", "package": ""})
        cb["interactions"] = [{"how": "h", "cards": [self.theme[0]]}]
        replacement = [{"cards": [self.adds[0], self.theme[1]], "package": "", "type": "synergy", "how": "h",
                        "quotes": []}]
        deck, _, applied, rejected, _ = self.apply([change(self.theme[0], self.adds[0])], new_rels=replacement, cb=cb)
        self.assertIn(self.theme[0], {d["name"] for d in deck})
        self.assertEqual(applied, [])
        self.assertTrue(any(r["reason"].startswith(reopen.PROTECT) and "steal" in r["reason"] for r in rejected))

    def test_package_edits_respect_essentials_and_win_paths(self):
        brief = copy.deepcopy(self.brief)
        edits = [edit("drop", "rogues"), edit("set_target", job="rogue_bodies", min_=1),
                 edit("set_target", job="evasion", min_=2), edit("merge", "mill", "evasion"), edit("drop", "nope")]
        applied, rejected = reopen.edit_packages(brief, self.cb, edits)
        self.assertEqual([e["action"] for e in applied], ["set_target", "merge"])
        self.assertEqual([r["reason"].startswith(reopen.PROTECT) for r in rejected], [True, True, False])
        jobs = {j["id"]: j for j in brief["jobs"]}
        self.assertEqual(jobs["evasion"]["min"], 2)
        self.assertEqual(jobs["rogue_bodies"]["min"], {j["id"]: j for j in self.brief["jobs"]}["rogue_bodies"]["min"])
        self.assertEqual(jobs["mill_payoffs"]["package"], "evasion")
        self.assertNotIn("mill", [p["id"] for p in directions.chosen(brief["directions"])["packages"]])
        cb = dict(self.cb, win_path={"how": "h", "needs": ["mill_payoffs"]})
        applied, rejected = reopen.edit_packages(copy.deepcopy(self.brief), cb, [edit("drop", "mill")])
        self.assertEqual(applied, [])
        self.assertTrue(rejected[0]["reason"].startswith(reopen.PROTECT))  # holds a win-path job

    def test_a_package_holding_an_essential_cant_be_dropped_merged_or_emptied(self):
        cb = dict(self.cb, essentials=self.cb["essentials"] + [{"id": "sneak", "what": "w", "kind": "package",
                                                                 "package": "evasion"}])
        for e in (edit("drop", "evasion"), edit("merge", "evasion", "mill"),
                  edit("move_job", into="mill", job="evasion")):
            brief = copy.deepcopy(self.brief)
            applied, rejected = reopen.edit_packages(brief, cb, [e])
            self.assertEqual(applied, [], e["action"])
            self.assertTrue(rejected[0]["reason"].startswith(reopen.PROTECT), e["action"])
            self.assertIn("evasion", {j.get("package") for j in brief["jobs"]})

    def test_nothing_merges_or_moves_into_an_essential_package(self):
        for e in (edit("merge", "evasion", "rogues"), edit("move_job", into="rogues", job="evasion")):
            brief = copy.deepcopy(self.brief)
            before = {j["id"]: j.get("package") for j in brief["jobs"]}
            applied, rejected = reopen.edit_packages(brief, self.cb, [e])
            self.assertEqual(applied, [], e["action"])
            self.assertTrue(rejected[0]["reason"].startswith(reopen.PROTECT), e["action"])
            self.assertEqual({j["id"]: j.get("package") for j in brief["jobs"]}, before)  # nothing else counts for it

    def test_a_package_an_essential_names_is_protected_by_its_flag(self):
        raw = copy.deepcopy(helpers.FAKE_IDENTITY)
        raw["directions"]["C"]["essentials"].append({"id": "slip", "what": "w", "kind": "interaction",
                                                     "package": "evasion"})
        brief = identity.normalize(raw)
        cb = dict(directions.creative_brief(brief), essentials=[])  # only normalize's package flag protects it now
        applied, rejected = reopen.edit_packages(brief, cb, [edit("drop", "evasion")])
        self.assertEqual(applied, [])
        self.assertTrue(rejected[0]["reason"].startswith(reopen.PROTECT))

    def test_a_win_path_job_keeps_its_target_and_package(self):
        brief = copy.deepcopy(self.brief)
        before = next(j["min"] for j in brief["jobs"] if j["id"] == "evasion")
        cb = dict(self.cb, win_path={"how": "h", "needs": ["evasion"]})  # evasion is optional: only the path guards it
        applied, rejected = reopen.edit_packages(brief, cb, [edit("set_target", job="evasion", min_=1),
                                                             edit("move_job", into="mill", job="evasion")])
        self.assertEqual(applied, [])
        self.assertEqual(len(rejected), 2)
        self.assertTrue(all(r["reason"].startswith(reopen.PROTECT) for r in rejected))
        jobs = {j["id"]: j for j in brief["jobs"]}
        self.assertEqual((jobs["evasion"]["min"], jobs["evasion"]["package"]), (before, "evasion"))

    def test_a_role_slot_keeps_its_role(self):
        by_pool = {e["name"]: e for e in self.pool}
        ramp = next(d["name"] for d in self.deck if d["slot"] == "ramp" and not d.get("pet")
                    and by_pool.get(d["name"], {}).get("staple_rate", 0) < curate.STAPLE)
        add = next(a for a in self.adds if not curate.performs(helpers.cdb(), helpers.card(a), "ramp"))
        deck, _, applied, rejected, _ = self.apply([change(ramp, add)])
        self.assertEqual(applied, [])
        self.assertIn("ramp slot", rejected[0]["reason"])
        self.assertIn(ramp, {d["name"] for d in deck})


class Prompt(unittest.TestCase):
    def test_the_prompt_names_the_failing_checks_brief_and_candidates(self):
        st = helpers.design_state()
        dm = st["design_mode"]
        failing = [{"check": "win path", "detail": "there's no backup path"}]
        args = (st["info"], dm["identity"], dm["creative_brief"], st["deck"])
        p = reopen.prompt(*args, st["pool"], dm["relationships"], [], failing, 2, 25.0)
        self.assertIn("- win path: there's no backup path", p)
        self.assertIn("Essential heist", p)
        self.assertIn("Intended interaction: Rogues that enter make each opponent mill. (Thieves' Guild Enforcer)", p)
        self.assertIn("rogues | Rogues | essential |", p)
        self.assertIn("mill | theft | optional, twist |", p)
        self.assertIn("# Candidates you may add", p)
        self.assertIn("name-only, inferred, unverified", p)
        self.assertIn("rogue_bodies | rogues | enabler", p)
        self.assertIn("# Bodies (creatures and creature-token makers, marked [body] in the deck): %d, floor %d"
                      % (curate.bodies(st["deck"]), curate.BODY_FLOOR), p)  # Anowon's Rogues must connect
        self.assertIn("[body]", p)
        used = {d["name"] for d in st["deck"]}
        top = next(e for e in sorted(st["pool"], key=lambda e: -e.get("total", 0))
                   if "total" in e and e["jobs"] and e["name"] not in used and curate.defensible(e) is not False)
        self.assertIn(top["name"], p)
        pool = [dict(e, M=1, T=1, E=1) if e["name"] == top["name"] else e for e in st["pool"]]
        self.assertNotIn(top["name"], reopen.prompt(*args, pool, dm["relationships"], [], failing, 2, 25.0))


if __name__ == "__main__":
    unittest.main()
