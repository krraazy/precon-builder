"""pcb.reslot: the playtest's swap loop (spec s.14): flavor first, the questionnaire's protections, counts inside the
ranges, findings from counts, the net check, report-only cases. Offline: the Anowon build is cached, every game is
seeded; the seed sets are shrunk and the acceptance helpers patched where a test is about the mechanics."""
import copy
import functools
import unittest
from unittest import mock

from pcb import diagnose, flavorfit, playtest, reslot, rules, simcards, wotcdecks
from tests import helpers

SMALL = {"A": [1000, 40], "B": [2000, 60], "D": [3000, 60], "C": [5000, 60]}


@functools.lru_cache(maxsize=None)
def pods():
    return wotcdecks.pods(helpers.cdb())


def params(**over):
    """A calibrated model with every hole certified, small seed sets and a long budget: the loop's mechanics. The
    diagnosis's lift rule is off (40 games can't tell lift from luck) and WotC's bodies line is pinned above the weak
    deck's board, so the same hole fires whatever the committed references say."""
    P = simcards.params()
    P["seeds"] = dict(SMALL)
    P["calibrated"] = True
    P["certified"] = {k: {"ok": True} for k in diagnose.KEYS}
    P["reslot"] = dict(P["reslot"], budget_seconds=300)
    P["diagnosis"] = dict(P["diagnosis"], lift_games=10 ** 6)
    ref = dict(P.get("reference") or {})
    ref["measures"] = dict(ref.get("measures") or {},
                           bodies_t8={"p10": 4.5, "p25": 5.0, "p50": 5.5, "p75": 6.0, "p90": 6.5})
    P["reference"] = ref
    P["pod_source"] = pods()
    P.update(over)
    return P


def weak_state(n=8):
    """The Anowon precon with n of its creatures turned into Islands: short on bodies, so holes fire."""
    st = helpers.precon_state()
    deck = st["deck"]
    island = next(e for e in deck if e["name"] == "Island")
    creatures = [e for e in deck if e["slot"] == "synergy" and "Creature" in (e["card"]["type_line"] or "")]
    for e in creatures[:n]:
        deck.remove(e)
        island["qty"] += 1
    return st


def names_of(deck):
    return {e["name"] for e in deck}


def run(st, P=None, confirm=True, net=True, **kw):
    """reslot.run with the acceptance helpers patched (every tested candidate improves and confirms, the net check
    passes), so the loop's mechanics are tested on small seed sets without the real statistics."""
    with mock.patch.object(reslot, "confirmed", return_value=confirm), \
            mock.patch.object(reslot, "improves", return_value=confirm), \
            mock.patch.object(reslot, "net_ok", return_value=net):
        return reslot.run(helpers.cdb(), helpers.model(), st, P=P or params(), **kw)


class Protections(unittest.TestCase):
    def test_the_players_cards_stay_and_hand_cuts_never_return(self):
        st = weak_state()
        deck, pool = st["deck"], st["pool"]
        have = names_of(deck)
        spare = [e["name"] for e in pool if e["name"] not in have and e["primary"] == "synergy"]
        theme = [e for e in deck if e["slot"] == "synergy"]
        theme[0]["pet"] = True
        theme[1].update(tag="pick", replaced=spare[0])
        theme[2].update(tag="tuned")
        theme[3]["cut_by_hand"] = [spare[1]]
        keep = theme[4]["name"]
        self.assertIn("Counterspell", have)  # the precon runs it: liked interaction once the brief says counters
        st["deck_brief"] = {"interaction": ["counters"], "never": [spare[2]]}
        rec = run(st, target=0.99, keep={keep})
        self.assertGreater(len(rec["swaps"]), 0)
        names = names_of(rec["deck"])
        for n in (theme[0]["name"], theme[1]["name"], theme[2]["name"], keep, "Counterspell"):
            self.assertIn(n, names, n)
        for n in spare[:3]:
            self.assertNotIn(n, names, n)
            self.assertNotIn(n, [s["add"] for s in rec["swaps"]], n)
        for s in rec["swaps"]:
            self.assertNotIn(s["cut"], (theme[0]["name"], theme[1]["name"], theme[2]["name"], keep, "Counterspell"))

    def test_counts_stay_inside_the_ranges_and_the_bodies_floor_holds(self):
        st = weak_state()
        rec = run(st, target=0.99)
        self.assertGreater(len(rec["swaps"]), 0)
        cdb, model = helpers.cdb(), helpers.model()
        have, rng = rules.counts(cdb, rec["deck"]), rules.ranges(model)
        for role in rules.RANGED:
            self.assertTrue(rng[role][0] <= have[role] <= rng[role][1], (role, have[role], rng[role]))
        floor = rules.body_floor(cdb, st["info"])
        if floor and not floor["warn_only"]:
            self.assertGreaterEqual(rules.bodies(rec["deck"]), floor["n"])
        self.assertEqual(rules.total(st["info"], rec["deck"]), 100)
        self.assertEqual(len({e["name"] for e in rec["deck"] if not rules.is_basic(e["card"])}),
                         sum(1 for e in rec["deck"] if not rules.is_basic(e["card"])))  # singleton

    def test_a_playtest_add_is_never_cut_again(self):
        st = weak_state()
        theme = [e for e in st["deck"] if e["slot"] == "synergy"]
        theme[0].update(tag="playtest", playtest_round=1)
        rec = run(st, target=0.99)
        self.assertIn(theme[0]["name"], names_of(rec["deck"]))
        adds = {s["add"] for s in rec["swaps"]}
        self.assertFalse(adds & {s["cut"] for s in rec["swaps"]})


class FlavorFirst(unittest.TestCase):
    def test_a_strong_flavor_candidate_wins_over_a_stronger_plain_one(self):
        # pass 1, no flavor anywhere: the loop's first swap takes the best plain candidate of the ones it tried
        plain = lambda cdb, card, ctx, entry=None: {"score": 0.0, "strong": False, "signals": [], "kin": [],  # noqa: E731
                                                     "reasons": [], "baggage": [], "want": False, "avoid": False}
        with mock.patch.object(flavorfit, "fit", plain):
            first = run(weak_state(), target=0.99)["swaps"][0]
        self.assertEqual(first["tier"], 3)
        loser = next(n for n in reversed(first["tried"]) if n != first["add"])  # a candidate that lost on pass 1

        # pass 2: that loser is the one card with strong flavor; it wins the same round from tier 1
        def fit(cdb, card, ctx, entry=None):
            f = plain(cdb, card, ctx, entry)
            if card["name"] == loser:
                return dict(f, score=4.0, strong=True, signals=["world"],
                            reasons=["first printed in Zendikar Rising like Anowon"])
            return f

        with mock.patch.object(flavorfit, "fit", fit):
            rec = run(weak_state(), target=0.99)
        swap = rec["swaps"][0]
        self.assertEqual((swap["tier"], swap["add"], swap["hole"]), (1, loser, first["hole"]))
        self.assertIn("Zendikar Rising", swap["flavor_note"])
        self.assertIn("Zendikar Rising", swap["finding"])

    def test_without_flavor_the_note_says_so(self):
        st = weak_state()
        plain = lambda cdb, card, ctx, entry=None: {"score": 0.0, "strong": False, "signals": [], "kin": [],  # noqa: E731
                                                     "reasons": [], "baggage": [], "want": False, "avoid": False}
        with mock.patch.object(flavorfit, "fit", plain):
            rec = run(st, target=0.99)
        self.assertTrue(rec["swaps"])
        self.assertEqual(rec["swaps"][0]["tier"], 3)
        self.assertIn("no card that does this job fits the deck's flavor", rec["swaps"][0]["flavor_note"])

    def test_avoid_words_are_never_added_and_want_words_rank_first(self):
        st = weak_state()
        st["deck_brief"] = {"avoid": "Rogue"}
        rec = run(st, target=0.99)
        for s in rec["swaps"]:
            add = next(e for e in rec["deck"] if e["name"] == s["add"])
            self.assertFalse(flavorfit.matches(add["card"], flavorfit.words("Rogue")), s["add"])


class Colors(unittest.TestCase):
    def test_stub_basics_count_as_sources_and_the_short_colors_basics_are_never_victims(self):
        # builder basics are stubs without produced_mana (the final review's finding): the colors plan must read
        # their color from the name, count them as sources, and never cut one that makes the short color
        st = helpers.precon_state()
        deck = st["deck"]
        island = next(e for e in deck if e["name"] == "Island")
        self.assertNotIn("produced_mana", island["card"])
        self.assertEqual(reslot._produced(island["card"]), {"U"})
        self.assertEqual(reslot._produced(helpers.card("Command Tower")), set(helpers.card("Command Tower")["produced_mana"]))
        L = reslot._Loop(helpers.cdb(), helpers.model(), st, None, True, (), None, None, params())
        short = L.short_color(deck)
        self.assertIn(short, "UB")
        hole = next(h for h in diagnose.HOLES if h["key"] == "colors")
        victims, adds, _ = L.plans(hole, deck)[0]
        basic = next(i for i, e in enumerate(deck) if e["name"] == {"U": "Island", "B": "Swamp"}[short])
        self.assertNotIn(basic, victims)
        for i in victims:
            self.assertNotIn(short, reslot._produced(deck[i]["card"]), deck[i]["name"])
        for c in adds:
            self.assertIn(short, reslot._produced(c["card"]), c["name"])


class Findings(unittest.TestCase):
    def test_every_swap_carries_a_finding_from_counts(self):
        rec = run(weak_state(), target=0.99)
        self.assertTrue(rec["swaps"])
        for s in rec["swaps"]:
            if s["round"] == "Counts":
                continue
            self.assertTrue(s["finding"].startswith("In "), s["finding"])
            self.assertIn("simulated games that missed the pace", s["finding"])
            self.assertIn("Cut %s" % s["cut"], s["finding"])
            self.assertIn("Same games again:", s["finding"])
            self.assertIn(s["category"], diagnose.CATEGORIES)
            self.assertTrue(s["why"])
        added = [e for e in rec["deck"] if e.get("tag") == "playtest"]
        self.assertEqual(len(added), sum(1 for s in rec["swaps"] if s["round"] != "Counts"))
        for e in added:
            self.assertTrue(e["why"].startswith("Playtest ("))
            for k in ("replaced", "playtest_round", "finding", "flavor_note", "impact"):
                self.assertIn(k, e)
            self.assertEqual(e["qty"], 1)

    def test_holes_are_reported_with_their_questions(self):
        rec = run(weak_state(), target=0.99)
        self.assertTrue(rec["holes"])
        for h in rec["holes"]:
            for k in ("key", "category", "question", "finding", "certified", "acted_on"):
                self.assertIn(k, h)
            self.assertNotIn("symptom", h)  # no callables in the record


class Determinism(unittest.TestCase):
    def test_two_runs_give_the_same_record(self):
        a = run(weak_state(), target=0.99)
        b = run(weak_state(), target=0.99)
        strip = lambda r: {k: v for k, v in r.items() if k not in ("seconds",)}  # noqa: E731
        self.assertEqual(strip(a), strip(b))


class Stops(unittest.TestCase):
    def test_a_deck_at_the_target_makes_no_swaps(self):
        rec = run(helpers.precon_state(), target=0.0)
        self.assertEqual((rec["swaps"], rec["stopped"], rec["reverted"]), ([], "passed", False))
        self.assertEqual(rec["after"], rec["before"])

    def test_the_net_check_can_undo_everything(self):
        st = weak_state()
        rec = run(st, target=0.99, net=False)
        self.assertIs(rec["reverted"], True)
        self.assertEqual([(e["name"], e["qty"]) for e in rec["deck"]], [(e["name"], e["qty"]) for e in st["deck"]])
        self.assertTrue(rec["swaps"])  # what was tried is still listed
        self.assertIn("undone", rec["stopped"])

    def test_the_caps_hold_and_fix_false_only_reports(self):
        rec = run(weak_state(), target=0.99)
        self.assertLessEqual(sum(1 for s in rec["swaps"] if s["round"] != "Counts"), 8)
        self.assertLessEqual(max((s["round"] for s in rec["swaps"] if s["round"] != "Counts"), default=0), 8)
        st = weak_state()
        rec = run(st, target=0.99, fix=False)
        self.assertEqual(rec["swaps"], [])
        self.assertEqual(names_of(rec["deck"]), names_of(st["deck"]))
        self.assertEqual(rec["stopped"], "report only")
        self.assertTrue(rec["holes"])

    def test_report_only_when_uncalibrated_bracket_3_or_tuned(self):
        st = weak_state()
        rec = run(st, P=params(calibrated=False), target=0.99)
        self.assertEqual((rec["swaps"], rec["stopped"]), ([], "uncalibrated"))
        self.assertTrue(any("uncalibrated" in h for h in rec["honesty"]))
        st3 = weak_state()
        st3["bracket"] = 3
        rec = run(st3, target=0.99)
        self.assertEqual((rec["swaps"], rec["stopped"]), ([], "bracket 3: report only"))
        self.assertEqual(rec["pace"]["key"], "b3")
        self.assertIsNone(rec["wotc"])
        stt = weak_state()
        stt["tuned"] = {"bracket": 3, "swaps": []}
        rec = run(stt, target=0.99)
        self.assertEqual((rec["swaps"], rec["stopped"]), ([], "tuned: report only"))

    def test_pace_and_closing_holes_never_drive_a_swap_before_the_forge_check(self):
        st = weak_state()
        rec = run(st, target=0.99)
        for s in rec["swaps"]:
            self.assertNotIn(s["hole"], ("walled", "no_reach"))


class Coverage(unittest.TestCase):
    def test_low_coverage_limits_fixes_to_mana_and_cards_and_cuts_no_unread_card(self):
        st = weak_state()
        real = simcards.coverage
        unread = [e["name"] for e in st["deck"] if e["slot"] == "synergy"][:5]

        def coverage(sims):
            c = real(sims)
            return dict(c, share=0.6, unread=unread, read=c["total"] - len(unread))

        with mock.patch.object(simcards, "coverage", coverage), mock.patch.object(reslot.simcards, "coverage",
                                                                                   coverage):
            rec = run(st, target=0.99)
        self.assertIs(rec["low_confidence"], True)
        self.assertTrue(any("low confidence" in h.lower() for h in rec["honesty"]))
        for h in rec["holes"]:
            if h["acted_on"]:
                self.assertIn(h["category"], ("mana", "cards"))
        for s in rec["swaps"]:
            if s["round"] != "Counts":
                self.assertIn(s["category"], ("mana", "cards"))
                self.assertNotIn(s["cut"], unread)
        self.assertTrue(set(unread) <= names_of(rec["deck"]))
        self.assertEqual(rec["coverage"]["share"], 0.6)


class SeedSets(unittest.TestCase):
    def test_decisions_never_read_set_c_and_the_net_check_uses_d(self):
        used = []
        real = playtest.run

        def spy(lib, cmdrs, P, seed_set, style="", n=None):
            used.append(seed_set)
            return real(lib, cmdrs, P, seed_set, style, n)

        with mock.patch.object(reslot.playtest, "run", spy):
            rec = run(weak_state(), target=0.99)
        self.assertTrue(rec["swaps"])
        self.assertIn("D", used)
        self.assertEqual(used.count("C"), 4)  # before, after, and the two band runs
        first_a, last_d = used.index("A"), len(used) - 1 - used[::-1].index("D")
        self.assertNotIn("C", used[first_a:last_d + 1])  # no reported number inside a decision

    def test_progress_is_called_at_every_stage(self):
        stages = []
        rec = run(weak_state(), target=0.99, progress=lambda stage, msg: stages.append((stage, msg)))
        self.assertEqual(stages[0][0], "playtest-baseline")
        self.assertTrue(any(s == "playtest-round" and m.startswith("round 1: ") for s, m in stages))
        self.assertIn("playtest-confirm", [s for s, _ in stages])
        self.assertEqual(stages[-1][0], "playtest-report")
        self.assertGreater(rec["seconds"], 0)


class Record(unittest.TestCase):
    def test_the_record_has_every_field(self):
        rec = run(weak_state(), target=0.99)
        for k in ("target", "version", "parser_version", "signature", "pace", "before", "after", "wotc", "band",
                  "holes", "swaps", "unfilled", "stopped", "reverted", "coverage", "low_confidence", "honesty",
                  "seconds", "deck"):
            self.assertIn(k, rec, k)
        self.assertEqual(rec["signature"], playtest.signature(rec["deck"]))
        self.assertEqual(rec["target"], 0.99)
        self.assertEqual(rec["parser_version"], simcards.PARSER_VERSION)
        self.assertEqual(rec["before"]["games"], SMALL["C"][1])
        self.assertIn("percentile", rec["wotc"])
        self.assertEqual(set(rec["band"]), {"low", "high"})
        self.assertEqual(rec["honesty"][0], "A code model of your deck against three average opponents. Your own "
                                            "games are the real test; log them on the feedback form.")
        for u in rec["unfilled"]:
            for k in ("key", "question", "reason", "tried"):
                self.assertIn(k, u)


if __name__ == "__main__":
    unittest.main()
