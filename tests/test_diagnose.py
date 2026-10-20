"""pcb.diagnose: why a deck misses the pace, from its simulated games. Synthetic game logs pin the gates, the why-chain
and the finding sentence; one real deck (the Anowon precon with half its creatures turned into Islands) checks that a
deck short on bodies is diagnosed as one. Offline: Anowon's EDHREC pages are cached; every game is seeded."""
import copy
import functools
import unittest

from pcb import diagnose, playtest, simcards, web
from tests import helpers

KEYS = ["screw", "colors", "flood", "clunky", "too_much_draw", "out_of_gas", "few_bodies", "small_board",
        "no_recovery", "trigger_idle", "stranded", "walled", "no_reach"]


def pct(p10, p25, p50, p75, p90):
    return {"p10": p10, "p25": p25, "p50": p50, "p75": p75, "p90": p90}


def P_ref(certified=True, calibrated=True, p75=0.10):
    """The committed numbers with the references these tests reason about: WotC's p25 deck has 4 creatures and 12
    power on turn 8, its median 13 power, and its p75 deck shows each symptom in 10% of its games."""
    P = simcards.params()
    P["reference"] = dict(P.get("reference") or {}, measures={"bodies_t8": pct(3, 4, 5, 5, 6),
                                                              "power_t8": pct(10, 12, 13, 16, 17)},
                          symptoms={k: pct(0.0, 0.02, 0.05, p75, 0.2) for k in KEYS})
    P["certified"] = {k: {"ok": certified} for k in KEYS}
    P["calibrated"] = calibrated
    return P


@functools.lru_cache(maxsize=None)
def anowon():
    st = helpers.precon_state()
    lib, cmdrs = simcards.compile_deck(helpers.cdb(), st["deck"], st["info"])
    return st, lib, cmdrs


def ctx_for(P):
    st, lib, _ = anowon()
    return diagnose.context(helpers.cdb(), helpers.model(), st, lib, P)


def turn(t, **over):
    """A healthy round: a land a turn up to 7, mana all spent, spells to cast, a board that grows, the commander out
    and firing from turn 3."""
    r = {"t": t, "lands": min(t, 7), "mana": min(t, 7), "spent": min(t, 7), "hand": 4, "spells": 3, "castable": 2,
         "color_blocked": 0, "drop": True, "blockers": 2, "bodies": min(t, 6), "power": 2 * min(t, 8), "damage": 8,
         "combat": 8, "blocked": 0, "milled": 0, "fires": 1 if t >= 3 else 0, "cmdr_out": t >= 3, "drew": 1,
         "threats": 1, "discarded": 0, "cast": [], "wiped": False, "removed": 0, "lost_power": 0, "cmdr_removed": 0,
         "life": 40}
    r.update(over)
    return r


def game(on_pace, rounds=16, at=None, cards=None, seat=1):
    """A synthetic GameLog: healthy rounds, with at = {turn: {field: value}} overrides. A passing game has its first
    KO on turn 7 and ends on 12; a failing one KOs on turn 9 (not late enough to read as 'no reach') and never ends."""
    at = at or {}
    return {"seed": 0, "ko1": 7 if on_pace else 9, "end": 12 if on_pace else None, "on_pace": on_pace,
            "too_fast": False, "seat": seat, "mulligans": 0, "outs": [], "ko_causes": [],
            "received": {"removal": 0, "wipes": 0},
            "turns": [turn(t, **at.get(t, {})) for t in range(1, (12 if on_pace else rounds) + 1)],
            "cards": cards or {}}


SCREWED = {4: {"lands": 2}}
FEW_BODIES = {8: {"bodies": 1}}


def logs(fail_with, n_fail_with, n_fail, pass_with, n_pass_with, n_pass):
    return ([game(False, at=fail_with) for _ in range(n_fail_with)] + [game(False) for _ in range(n_fail - n_fail_with)]
            + [game(True, at=pass_with) for _ in range(n_pass_with)] + [game(True) for _ in range(n_pass - n_pass_with)])


class Holes(unittest.TestCase):
    def test_the_holes_in_why_chain_order(self):
        self.assertEqual([h["key"] for h in diagnose.HOLES], KEYS)
        for h in diagnose.HOLES:
            self.assertIn(h["category"], ("mana", "cards", "board", "strategy", "closing"))
            self.assertTrue(callable(h["symptom"]))
            for k in ("question", "measure", "cut", "add"):
                self.assertTrue(isinstance(h[k], str) and h[k], (h["key"], k))

    def test_a_healthy_game_shows_no_symptom(self):
        P = P_ref()
        ctx = ctx_for(P)
        for g in (game(True), game(False)):
            self.assertEqual([h["key"] for h in diagnose.HOLES if h["symptom"](g, ctx)], [])

    def test_screw_with_its_finding(self):
        P = P_ref()
        found = diagnose.holes(logs(SCREWED, 20, 30, SCREWED, 2, 70), ctx_for(P), P)
        self.assertEqual(found[0]["key"], "screw")
        h = found[0]
        self.assertEqual((h["category"], h["failing"], h["nf"], h["np"]), ("mana", 20, 30, 70))
        self.assertAlmostEqual(h["failing_rate"], 20 / 30)
        self.assertAlmostEqual(h["passing_rate"], 2 / 70)
        self.assertEqual(h["wotc_rate"], 0.10)
        self.assertEqual(h["finding"], "In 20 of the 30 simulated games that missed the pace, you had 2 or fewer lands "
                                       "on turn 4 or missed 2+ land drops on turns 2-5 (games on pace: 2 of 70).")
        self.assertTrue(h["certified"] and h["acted_on"])
        self.assertTrue(h["cut"] and h["add"])

    def test_missed_land_drops_are_screw_too(self):
        P = P_ref()
        missed = {2: {"drop": False}, 3: {"drop": False}}
        found = diagnose.holes(logs(missed, 20, 30, {}, 0, 70), ctx_for(P), P)
        self.assertEqual(found[0]["key"], "screw")

    def test_a_symptom_as_common_in_passing_games_never_fires(self):
        P = P_ref()
        # first symptom in 10 of 30 failing games (gate a passes), 33% of the deck's games (gate c passes), but
        # passing games show it as often (23 of 70): it doesn't tell a failing game apart
        found = diagnose.holes(logs(SCREWED, 10, 30, SCREWED, 23, 70), ctx_for(P), P)
        self.assertNotIn("screw", [h["key"] for h in found])

    def test_a_symptom_no_worse_than_wotcs_p75_deck_never_fires(self):
        P = P_ref(p75=0.30)  # the deck shows screw in 22% of its games: a quarter of WotC's decks show it more
        found = diagnose.holes(logs(SCREWED, 20, 30, SCREWED, 2, 70), ctx_for(P), P)
        self.assertNotIn("screw", [h["key"] for h in found])

    def test_a_symptom_in_too_few_failing_games_never_fires(self):
        P = P_ref()
        found = diagnose.holes(logs(SCREWED, 5, 30, {}, 0, 70), ctx_for(P), P)  # 5 < 20% of 30 failing games
        self.assertNotIn("screw", [h["key"] for h in found])

    def test_a_game_goes_to_the_first_symptom_in_the_why_chain(self):
        P = P_ref()
        both = {4: {"lands": 2}, 8: {"bodies": 1}}
        games = ([game(False, at=both) for _ in range(20)] + [game(False, at=FEW_BODIES) for _ in range(8)]
                 + [game(False) for _ in range(2)] + [game(True) for _ in range(70)])
        found = {h["key"]: h for h in diagnose.holes(games, ctx_for(P), P)}
        self.assertEqual(found["screw"]["failing"], 20)       # mana comes before board
        self.assertEqual(found["few_bodies"]["failing"], 8)   # only the games screw doesn't explain
        self.assertAlmostEqual(found["few_bodies"]["failing_rate"], 28 / 30)  # the symptom itself, in any order
        self.assertEqual([h["key"] for h in diagnose.holes(games, ctx_for(P), P)][:2], ["screw", "few_bodies"])

    def test_an_uncertified_hole_is_seen_not_acted_on(self):
        P = P_ref(certified=False)
        h = diagnose.holes(logs(SCREWED, 20, 30, SCREWED, 2, 70), ctx_for(P), P)[0]
        self.assertEqual(h["key"], "screw")
        self.assertIs(h["certified"], False)
        self.assertIs(h["acted_on"], False)

    def test_uncalibrated_means_nothing_is_acted_on(self):
        P = P_ref(calibrated=False)
        h = diagnose.holes(logs(SCREWED, 20, 30, SCREWED, 2, 70), ctx_for(P), P)[0]
        self.assertIs(h["acted_on"], False)

    def test_low_coverage_acts_on_mana_and_cards_holes_only(self):
        P = P_ref()
        ctx = ctx_for(P)
        ctx["coverage"] = dict(ctx["coverage"], share=0.6)
        games = ([game(False, at=SCREWED) for _ in range(15)] + [game(False, at=FEW_BODIES) for _ in range(15)]
                 + [game(True) for _ in range(70)])
        found = {h["key"]: h for h in diagnose.holes(games, ctx, P)}
        self.assertIs(found["screw"]["acted_on"], True)
        self.assertIs(found["few_bodies"]["acted_on"], False)
        self.assertIs(found["few_bodies"]["certified"], True)

    def test_no_failing_games_no_holes(self):
        P = P_ref()
        self.assertEqual(diagnose.holes([game(True, at=SCREWED) for _ in range(50)], ctx_for(P), P), [])
        self.assertEqual(diagnose.holes([], ctx_for(P), P), [])


class Symptoms(unittest.TestCase):
    """Each symptom on a synthetic game, at the cut-offs in data/playtest.json."""

    def has(self, key, at=None, cards=None, on_pace=False, ctx=None):
        P = P_ref()
        ctx = ctx or ctx_for(P)
        g = game(on_pace, at=at, cards=cards)
        return next(h for h in diagnose.HOLES if h["key"] == key)["symptom"](g, ctx)

    def test_colors(self):
        self.assertTrue(self.has("colors", {3: {"color_blocked": 1}, 6: {"color_blocked": 2}}))
        self.assertFalse(self.has("colors", {3: {"color_blocked": 1}}))
        self.assertFalse(self.has("colors", {3: {"color_blocked": 1}, 9: {"color_blocked": 1}}))  # turn 9: too late

    def test_flood(self):
        idle = {"mana": 8, "spent": 3, "castable": 0, "spells": 0}
        self.assertTrue(self.has("flood", {6: idle, 9: idle}))
        self.assertFalse(self.has("flood", {6: idle, 9: dict(idle, castable=1)}))  # something to cast
        self.assertFalse(self.has("flood", {6: idle, 9: dict(idle, spent=6)}))     # only 2 left over

    def test_clunky(self):
        stuck = {"spells": 3, "castable": 0}
        self.assertTrue(self.has("clunky", {3: stuck, 5: stuck}))
        self.assertFalse(self.has("clunky", {3: stuck, 5: dict(stuck, spells=1)}))

    def test_a_turn_the_commander_was_cast_isnt_clunky(self):
        st, _, _ = anowon()
        stuck = {"spells": 3, "castable": 0}
        self.assertFalse(self.has("clunky", {3: stuck, 5: dict(stuck, cast=[st["info"]["card"]["name"]])}))

    def test_too_much_draw(self):
        drew = {t: {"drew": 2, "threats": 0} for t in range(1, 9)}  # 8 extra cards, nothing to show for them
        drew[3]["threats"] = 2
        self.assertTrue(self.has("too_much_draw", drew))
        drew[5]["threats"] = 2
        self.assertFalse(self.has("too_much_draw", drew))  # 4 threats cast

    def test_out_of_gas(self):
        self.assertTrue(self.has("out_of_gas", {5: {"spells": 0}, 7: {"spells": 0}}))
        self.assertFalse(self.has("out_of_gas", {4: {"spells": 0}, 7: {"spells": 0}}))  # turn 4: before the window

    def test_few_bodies_and_small_board(self):
        self.assertTrue(self.has("few_bodies", {8: {"bodies": 4}}))      # at WotC's p25: 4
        self.assertFalse(self.has("few_bodies", {8: {"bodies": 5}}))
        self.assertTrue(self.has("small_board", {8: {"power": 11}}))     # under WotC's p25: 12
        self.assertFalse(self.has("small_board", {8: {"power": 12}}))
        self.assertFalse(self.has("small_board", {8: {"power": 11, "bodies": 3}}))  # that's few bodies

    def test_no_recovery(self):
        wiped = {6: {"wiped": True, "lost_power": 12}, 7: {"power": 2}, 8: {"power": 2}}
        self.assertTrue(self.has("no_recovery", wiped))
        self.assertFalse(self.has("no_recovery", {**wiped, 8: {"power": 8}}))  # back to 8 of 12 two turns on
        self.assertFalse(self.has("no_recovery", {6: {"wiped": True}}))  # wiped, and the board came back: no hole

    def test_a_commander_removed_twice_and_recast_late(self):
        at = {5: {"cmdr_removed": 1}, 6: {"cmdr_out": False}, 9: {"cmdr_removed": 1}}
        self.assertTrue(self.has("no_recovery", at))
        self.assertFalse(self.has("no_recovery", {5: {"cmdr_removed": 1}, 9: {"cmdr_removed": 1}}))  # back at once
        self.assertFalse(self.has("no_recovery", {5: {"cmdr_removed": 1}, 6: {"cmdr_out": False}}))   # removed once

    def test_trigger_idle_needs_a_trigger(self):
        idle = {t: {"fires": 0} for t in range(4, 11)}
        self.assertTrue(self.has("trigger_idle", idle))   # Anowon: "whenever one or more Rogues ... deal combat damage"
        P = P_ref()
        ctx = dict(ctx_for(P), trig=None)
        self.assertFalse(self.has("trigger_idle", idle, ctx=ctx))
        ctx = dict(ctx_for(P), trig_read=False)  # a trigger the compiler couldn't read never counts as firing
        self.assertFalse(self.has("trigger_idle", idle, ctx=ctx))
        self.assertFalse(diagnose.applies("trigger_idle", ctx))
        off = {t: {"fires": 0, "cmdr_out": t > 8} for t in range(4, 11)}
        self.assertFalse(self.has("trigger_idle", off))   # out on 2 of turns 4-10 only

    def test_stranded_payoffs(self):
        P = P_ref()
        ctx = ctx_for(P)
        artist, outlet = helpers.card("Blood Artist"), helpers.card("Viscera Seer")
        ctx["web"] = dict(ctx["web"], **{"Blood Artist": web.tags(helpers.cdb(), artist),
                                         "Viscera Seer": web.tags(helpers.cdb(), outlet)})
        sims = {n: simcards.compile_card(helpers.cdb(), c, anowon()[0]["info"]) for n, c in
                (("Blood Artist", artist), ("Viscera Seer", outlet))}
        ctx["sims"] = dict(ctx["sims"], **sims)
        alone = {"Blood Artist": {"drawn": 2, "cast": 1, "turn_cast": 3, "stuck": 1, "damage": 0, "cards": 0,
                                  "mana": 0, "tokens": 0, "gone": None}}
        self.assertTrue(self.has("stranded", cards=alone, ctx=ctx))
        fed = dict(alone, **{"Viscera Seer": dict(alone["Blood Artist"], turn_cast=4)})
        self.assertFalse(self.has("stranded", cards=fed, ctx=ctx))  # a sacrifice outlet from turn 4
        gone = {"Blood Artist": dict(alone["Blood Artist"], gone=5)}
        self.assertFalse(self.has("stranded", cards=gone, ctx=ctx))  # off the battlefield after turn 4

    def test_walled_and_no_reach(self):
        # 82 power on the board over turns 3-9 could have attacked on turns 4-10; 14 got through
        walled = {t: {"blocked": 2, "combat": 2} for t in range(4, 11)}
        self.assertTrue(self.has("walled", walled))
        self.assertFalse(self.has("walled", {**walled, 8: {"blocked": 2, "combat": 2, "power": 12}}))  # small board
        held = {t: {"blocked": 0, "combat": 2} for t in range(4, 11)}
        self.assertTrue(self.has("walled", held))  # nothing blocked: the attacks the blockers would eat stayed home
        wiped = {t: {"combat": 2, "wiped": True} for t in range(4, 11)}
        self.assertFalse(self.has("walled", wiped))  # that power went to the graveyard, not into a wall
        P = P_ref()
        ctx = ctx_for(P)
        g = game(False)
        g["ko1"] = None
        no_reach = next(h for h in diagnose.HOLES if h["key"] == "no_reach")["symptom"]
        self.assertTrue(no_reach(g, ctx))           # 16 power on turn 8, nobody out by turn 10
        g["ko1"] = 10
        self.assertFalse(no_reach(g, ctx))
        g = game(False, at=walled)
        g["ko1"] = None
        self.assertFalse(no_reach(g, ctx))          # walled, not short of reach


class Measures(unittest.TestCase):
    def test_a_real_games_measures(self):
        P = P_ref()
        st, lib, cmdrs = anowon()
        ctx = ctx_for(P)
        g = playtest.play(lib, cmdrs, P, 7)
        m = diagnose.measures(g, ctx)
        for k in ("lands_t4", "missed_drops", "color_turns", "flood_turns", "clunky_turns", "extra_draws", "threats",
                  "empty_turns", "bodies_t8", "power_t8", "unrecovered", "cmdr_removed", "late_recasts",
                  "cmdr_out_turns", "fire_turns", "stranded_turns", "blocked", "stopped", "through", "ko1"):
            self.assertIsInstance(m[k], (int, float), k)
        for h in diagnose.HOLES:
            self.assertIn(h["measure"], m)
        self.assertEqual(diagnose.measures(g, ctx), m)  # deterministic

    def test_rates_are_shares_of_games(self):
        P = P_ref()
        r = diagnose.rates(logs(SCREWED, 20, 30, SCREWED, 2, 70), ctx_for(P))
        self.assertEqual(set(r), set(KEYS))
        self.assertAlmostEqual(r["screw"], 0.22)
        self.assertEqual(r["few_bodies"], 0.0)

    def test_paired_differences_and_their_standard_errors(self):
        a = [{"on_pace": True, "end": 12}, {"on_pace": True, "end": 12}, {"on_pace": False, "end": None}]
        b = [{"on_pace": False, "end": 16}, {"on_pace": True, "end": 14}, {"on_pace": False, "end": None}]
        d = diagnose.paired(a, b)
        self.assertAlmostEqual(d["pass"], -1 / 3)
        self.assertAlmostEqual(d["end"], 2.0)  # (4 + 2 + 0) / 3, a game never over counts as 21
        self.assertAlmostEqual(d["pass_se"], (1 / 3) ** 0.5 / 3 ** 0.5)
        self.assertAlmostEqual(d["end_se"], 2.0 / 3 ** 0.5)
        self.assertEqual(diagnose.paired(a, a)["pass_se"], 0.0)


class RealDeck(unittest.TestCase):
    def test_half_the_creatures_turned_into_islands_reads_as_a_thin_board(self):
        st, _, _ = anowon()
        st = copy.deepcopy(st)
        island = helpers.card("Island")
        creatures = [i for i, e in enumerate(st["deck"])
                     if e["slot"] != "land" and "Creature" in (e["card"]["type_line"] or "").split("//")[0]]
        for i in creatures[::2]:
            st["deck"][i] = {"name": "Island", "qty": 1, "slot": "land", "card": island}
        lib, cmdrs = simcards.compile_deck(helpers.cdb(), st["deck"], st["info"])
        P = simcards.params()
        ctx = diagnose.context(helpers.cdb(), helpers.model(), st, lib, P)
        found = diagnose.holes(playtest.run(lib, cmdrs, P, "A"), ctx, P)
        self.assertTrue({"few_bodies", "small_board"} & {h["key"] for h in found[:2]},
                        [(h["key"], h["failing"]) for h in found])


if __name__ == "__main__":
    unittest.main()
