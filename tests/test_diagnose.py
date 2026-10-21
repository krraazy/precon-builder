"""pcb.diagnose: why a deck misses the pace, from its simulated games, measured against WotC's precons. Synthetic game
logs pin the target gate, WotC's line (a rate above WotC's p75 deck, or a median below its p25 deck where low is bad),
the ranking by distance past that line, the why-chain and the finding sentence; one real deck (the
Anowon precon with half its creatures turned into Islands) checks that a deck short on bodies is diagnosed as one.
playtest.target (the default target: WotC's p25 deck) is pinned here too. Offline: Anowon's EDHREC pages are cached;
every game is seeded."""
import copy
import functools
import math
import unittest

from pcb import diagnose, playtest, simcards, web
from tests import helpers

KEYS = ["screw", "colors", "flood", "clunky", "too_much_draw", "out_of_gas", "few_bodies", "small_board",
        "no_recovery", "trigger_idle", "stranded", "walled", "no_reach"]


def pct(p10, p25, p50, p75, p90):
    return {"p10": p10, "p25": p25, "p50": p50, "p75": p75, "p90": p90}


def P_ref(certified=True, calibrated=True, p75=0.10):
    """The committed numbers with the references these tests reason about: WotC's p25 deck is on pace in 87% of
    games (the target, so a synthetic deck at 70% is below it), has 4 creatures and 12 power on turn 8, its median 13
    power, and its p75 deck shows each symptom in 10% of its games. Pinned here so the tests check the rules, not the
    committed calibration (18% at the 2026-10-20 pods calibration, 2.7 creatures)."""
    P = simcards.params()
    P["reference"] = dict(P.get("reference") or {}, pass_share=pct(0.80, 0.87, 0.92, 0.96, 0.98),
                          measures={"bodies_t8": pct(3, 4, 5, 5, 6), "power_t8": pct(10, 12, 13, 16, 17)},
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
         "life": 40, "hand_lands": 0, "deaths": 0}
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


def asr(p):
    """The arcsine-root scale a rate hole's distance is measured on (s.18 item 19)."""
    return math.asin(math.sqrt(p))


FINDING_SCREW = ("In 20 of the 30 simulated games that missed the pace, you had 2 or fewer lands on turn 4 or missed 2+ "
                 "land drops on turns 2-5 (games on pace: 2 of 70). Across all 100 games it happened in 22% of games; "
                 "WotC precons: 10% (3 in 4 do better).")


class Target(unittest.TestCase):
    """Spec s.10: the target is WotC's p25 deck's pass share (the user's decision, 2026-10-20), resolved at run time."""

    def test_the_default_target_is_wotcs_p25_deck(self):
        P = simcards.params()
        self.assertEqual(P["default_target"], "wotc_p25")
        t = playtest.target(P)
        self.assertEqual(t, P["reference"]["pass_share"]["p25"])
        self.assertTrue(0.0 < t < 1.0, t)  # 87% on the first engine; 18% against WotC pods (2026-10-20)
        self.assertEqual(playtest.target(None), t)  # the committed numbers by default

    def test_an_override_wins(self):
        P = simcards.params()
        self.assertEqual(playtest.target(P, override=0.6), 0.6)
        self.assertEqual(playtest.target(P, {"bracket": 2, "deck": []}, 0.5), 0.5)
        self.assertEqual(playtest.target(P, override=0), 0.0)  # zero is a target, not "no override"

    def test_without_a_model_the_fallback(self):
        P = simcards.params()
        P.pop("reference")
        self.assertEqual(playtest.target(P), 0.87)
        P["reference"] = {"pass_share": {"p25": None}}
        self.assertEqual(playtest.target(P), 0.87)

    def test_a_number_in_the_file_is_used_as_it_is(self):
        self.assertEqual(playtest.target(dict(simcards.params(), default_target=0.6)), 0.6)
        P = dict(simcards.params(), default_target="wotc_p50")
        self.assertEqual(playtest.target(P), P["reference"]["pass_share"]["p50"])

    def test_the_target_in_words(self):
        P = simcards.params()
        P["reference"] = dict(P["reference"], pass_share=dict(P["reference"]["pass_share"], p25=0.8745))
        self.assertEqual(playtest.target_words(P), "as good as 3 in 4 WotC precons (87% of games)")
        self.assertEqual(playtest.target_words(P, override=0.6), "60% of games (your target)")

    def test_the_context_carries_the_target(self):
        P = P_ref()
        ctx = ctx_for(P)
        self.assertEqual(ctx["target"], playtest.target(P))
        self.assertIsNone(ctx["pass_share"])  # None: the games' own share
        st, lib, _ = anowon()
        ctx = diagnose.context(helpers.cdb(), helpers.model(), st, lib, P, target=0.5)
        self.assertEqual(ctx["target"], 0.5)


class Holes(unittest.TestCase):
    def test_the_holes_in_why_chain_order(self):
        self.assertEqual([h["key"] for h in diagnose.HOLES], KEYS)
        for h in diagnose.HOLES:
            self.assertIn(h["category"], ("mana", "cards", "board", "strategy", "closing"))
            self.assertTrue(callable(h["symptom"]))
            for k in ("question", "measure", "cut", "add"):
                self.assertTrue(isinstance(h[k], str) and h[k], (h["key"], k))
        # low is bad for bodies and power on turn 8 and the trigger's fires: their line is WotC's p25 deck's median
        self.assertEqual([h["key"] for h in diagnose.HOLES if h["low_is_bad"]],
                         ["few_bodies", "small_board", "trigger_idle"])

    def test_a_healthy_game_shows_no_symptom(self):
        P = P_ref()
        ctx = ctx_for(P)
        for g in (game(True), game(False)):
            self.assertEqual([h["key"] for h in diagnose.HOLES if h["symptom"](g, ctx)], [])

    def test_screw_with_its_finding(self):
        P = P_ref()
        found = diagnose.holes(logs(SCREWED, 20, 30, SCREWED, 2, 70), ctx_for(P), P)  # 70% on pace: below target
        self.assertEqual(found[0]["key"], "screw")
        h = found[0]
        self.assertEqual((h["category"], h["failing"], h["nf"], h["np"]), ("mana", 20, 30, 70))
        self.assertAlmostEqual(h["failing_rate"], 20 / 30)
        self.assertAlmostEqual(h["passing_rate"], 2 / 70)
        self.assertAlmostEqual(h["rate"], 0.22)
        self.assertEqual((h["wotc_rate"], h["wotc_line"], h["line_kind"]), (0.10, 0.10, "rate"))
        self.assertAlmostEqual(h["value"], 0.22)
        # past WotC's line in its p25-p75 spread, on the arcsine-root scale (s.18 item 19)
        self.assertAlmostEqual(h["distance"], (asr(0.22) - asr(0.10)) / (asr(0.10) - asr(0.02)))
        self.assertEqual(h["finding"], FINDING_SCREW)
        self.assertIn("WotC precons:", h["finding"])
        self.assertIn("3 in 4 do better", h["finding"])
        self.assertTrue(h["certified"] and h["acted_on"])
        self.assertTrue(h["cut"] and h["add"])

    def test_missed_land_drops_are_screw_too(self):
        P = P_ref()
        missed = {2: {"drop": False}, 3: {"drop": False}}
        found = diagnose.holes(logs(missed, 20, 30, {}, 0, 70), ctx_for(P), P)
        self.assertEqual(found[0]["key"], "screw")

    def test_a_deck_at_its_target_fires_no_hole(self):
        P = P_ref()
        # screw in 30% of the games, three times WotC's p75 deck, but 90% on pace: above the target
        games = logs(SCREWED, 10, 10, SCREWED, 20, 90)
        self.assertGreaterEqual(0.90, playtest.target(P))
        self.assertEqual(diagnose.holes(games, ctx_for(P), P), [])
        below = logs(SCREWED, 20, 30, SCREWED, 2, 70)
        ctx = ctx_for(P)
        ctx["target"] = 0.6  # the player's own target: 70% on pace passes it
        self.assertEqual(diagnose.holes(below, ctx, P), [])
        ctx = ctx_for(P)
        ctx["pass_share"] = 0.95  # a share measured elsewhere (the reslot loop's confirm set) wins over these games'
        self.assertEqual(diagnose.holes(below, ctx, P), [])

    def test_the_naming_check_runs_without_the_target_gate(self):
        P = P_ref()
        games = logs(SCREWED, 10, 10, SCREWED, 20, 90)  # above target
        self.assertEqual(diagnose.holes(games, ctx_for(P), P), [])
        found = diagnose.holes(games, ctx_for(P), P, target_gate=False)
        self.assertEqual([h["key"] for h in found], ["screw"])

    def test_a_symptom_no_worse_than_wotcs_p75_deck_never_fires(self):
        P = P_ref(p75=0.30)  # the deck shows screw in 22% of its games: a quarter of WotC's decks show it more
        found = diagnose.holes(logs(SCREWED, 20, 30, SCREWED, 2, 70), ctx_for(P), P)
        self.assertNotIn("screw", [h["key"] for h in found])

    def test_a_few_lost_games_are_enough_when_the_deck_is_past_wotcs_line(self):
        P = P_ref()
        # 5 of 30 lost games and 10 of 70 on pace: the deck shows it in 15% of its games, past WotC's 10%
        found = diagnose.holes(logs(SCREWED, 5, 30, SCREWED, 10, 70), ctx_for(P), P)
        self.assertEqual([h["key"] for h in found], ["screw"])
        self.assertIn("In 5 of the 30 simulated games that missed the pace", found[0]["finding"])

    def test_a_symptom_rarer_in_lost_games_still_fires(self):
        """The lift rule went 2026-10-20 (spec s.18 item 17): under the literal pace rule lost games are early deaths
        and stalls, and a planted hole was rarer in the stalls. The deck's own rate against WotC's line decides."""
        P = P_ref()
        # 5 of 30 lost games (17%) against 20 of 70 on pace (29%): 25% of all games, past WotC's 10%
        found = diagnose.holes(logs(SCREWED, 5, 30, SCREWED, 20, 70), ctx_for(P), P)
        self.assertIn("screw", [h["key"] for h in found])
        self.assertEqual(found[0]["with_failing"], 5)
        self.assertEqual(found[0]["with_passing"], 20)

    def test_bodies_fire_on_the_decks_median_below_wotcs_p25(self):
        P = P_ref()
        three = {8: {"bodies": 3}}
        games = logs(three, 30, 30, three, 30, 70)  # 3 creatures on turn 8 in 60 of 100 games: median 3.3
        found = {h["key"]: h for h in diagnose.holes(games, ctx_for(P), P)}
        h = found["few_bodies"]
        self.assertEqual((h["line_kind"], h["wotc_line"]), ("median", 4))
        self.assertAlmostEqual(h["value"], 3 + 1 / 3)
        self.assertAlmostEqual(h["distance"], (4 - (3 + 1 / 3)) / (5 - 4))
        self.assertEqual(h["finding"].split(". ", 1)[1],
                         "Across all 100 games your median was 3.3 creatures on turn 8; WotC precons: 4.0 (3 in 4 do "
                         "better).")
        self.assertNotIn("small_board", found)  # the board is small because it's thin: that's few bodies

    def test_low_is_bad_holes_read_the_median_not_the_rate(self):
        P = P_ref()
        one = {8: {"bodies": 1}}
        # 1 creature on turn 8 in 30% of the games (3x WotC's p75 rate), 6 in the rest: the median deck is fine
        games = logs(one, 20, 30, one, 10, 70)
        self.assertNotIn("few_bodies", [h["key"] for h in diagnose.holes(games, ctx_for(P), P)])

    def test_holes_rank_by_distance_past_wotcs_line(self):
        P = P_ref()
        both = {4: {"lands": 2}, 8: {"bodies": 1}}
        one = {8: {"bodies": 1}}
        games = ([game(False, at=both) for _ in range(20)] + [game(False, at=one) for _ in range(10)]
                 + [game(True, at=one) for _ in range(50)] + [game(True) for _ in range(20)])
        found = diagnose.holes(games, ctx_for(P), P)
        # screw takes more lost games first (20 against 10), but few bodies sits further past WotC's line
        self.assertEqual([h["key"] for h in found], ["few_bodies", "screw"])
        self.assertEqual((found[1]["failing"], found[0]["failing"]), (20, 10))
        self.assertGreater(found[0]["distance"], found[1]["distance"])

    def test_a_rare_symptom_at_a_modest_rate_doesnt_outrank_a_common_one_far_past_its_line(self):
        """Rate holes are measured on the arcsine-root scale (2026-10-20, s.18 item 19), where a symptom's spread means
        the same sampling noise at every rate. Too much draw, which WotC's p75 deck shows in 1.6% of games, in 6% of
        a deck's games sits 1.6 spreads past its line; a clunky hand (WotC 33-50%) in 90% of them sits 2.7 past. In
        raw rate the rare symptom's spread is a percentage point, so it sat 3.2 past against 2.4 and ranked first."""
        P = P_ref()
        P["reference"]["symptoms"].update(too_much_draw=pct(0.0, 0.0028, 0.007, 0.0163, 0.03),
                                          clunky=pct(0.2, 0.329, 0.3885, 0.4975, 0.6))
        stuck = {3: {"spells": 3, "castable": 0}, 5: {"spells": 3, "castable": 0}}
        both = {t: {"drew": 2, "threats": 0, **stuck.get(t, {})} for t in range(1, 9)}
        games = ([game(False, at=both) for _ in range(6)] + [game(False, at=stuck) for _ in range(24)]
                 + [game(True, at=stuck) for _ in range(60)] + [game(True) for _ in range(10)])
        found = diagnose.holes(games, ctx_for(P), P)
        self.assertEqual([h["key"] for h in found], ["clunky", "too_much_draw"])
        self.assertAlmostEqual(found[0]["distance"], (asr(0.90) - asr(0.4975)) / (asr(0.4975) - asr(0.329)))
        self.assertAlmostEqual(found[1]["distance"], (asr(0.06) - asr(0.0163)) / (asr(0.0163) - asr(0.0028)))

    def test_a_few_games_measure_a_narrow_line_against_their_own_noise(self):
        """The spread is never less than the deck's sampling noise, 1 / (2 sqrt n) on the arcsine-root scale: 20
        games can't tell WotC's p75 deck's 1.6% from its p25 deck's 0.3%."""
        P = P_ref()
        P["reference"]["symptoms"]["too_much_draw"] = pct(0.0, 0.0028, 0.007, 0.0163, 0.03)
        drew = {t: {"drew": 2, "threats": 0} for t in range(1, 9)}
        games = [game(False, at=drew) for _ in range(2)] + [game(False) for _ in range(4)] + [game(True) for _ in range(14)]
        found = diagnose.holes(games, ctx_for(P), P)
        self.assertEqual([h["key"] for h in found], ["too_much_draw"])
        self.assertLess(asr(0.0163) - asr(0.0028), 1 / (2 * math.sqrt(20)))  # the line's spread is under the noise
        self.assertAlmostEqual(found[0]["distance"], (asr(0.10) - asr(0.0163)) / (1 / (2 * math.sqrt(20))))

    def test_a_game_goes_to_the_first_symptom_in_the_why_chain(self):
        P = P_ref()
        both = {4: {"lands": 2}, 8: {"bodies": 1}}
        games = ([game(False, at=both) for _ in range(20)] + [game(False, at=FEW_BODIES) for _ in range(8)]
                 + [game(False) for _ in range(2)] + [game(True, at=FEW_BODIES) for _ in range(40)]
                 + [game(True) for _ in range(30)])
        found = {h["key"]: h for h in diagnose.holes(games, ctx_for(P), P)}
        self.assertEqual(found["screw"]["failing"], 20)       # mana comes before board
        self.assertEqual(found["few_bodies"]["failing"], 8)   # only the games screw doesn't explain
        self.assertAlmostEqual(found["few_bodies"]["failing_rate"], 28 / 30)  # the symptom itself, in any order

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
        both = {4: {"lands": 2}, 8: {"bodies": 1}}
        games = ([game(False, at=both) for _ in range(15)] + [game(False, at=FEW_BODIES) for _ in range(15)]
                 + [game(True, at=FEW_BODIES) for _ in range(30)] + [game(True) for _ in range(40)])
        found = {h["key"]: h for h in diagnose.holes(games, ctx, P)}
        self.assertIs(found["screw"]["acted_on"], True)
        self.assertIs(found["few_bodies"]["acted_on"], False)
        self.assertIs(found["few_bodies"]["certified"], True)

    def test_no_failing_games_no_holes(self):
        P = P_ref()
        self.assertEqual(diagnose.holes([game(True, at=SCREWED) for _ in range(50)], ctx_for(P), P), [])
        self.assertEqual(diagnose.holes([], ctx_for(P), P), [])
        self.assertEqual(diagnose.holes([], ctx_for(P), P, target_gate=False), [])

    def test_no_reference_no_hole(self):
        P = P_ref()
        P["reference"] = dict(P["reference"], symptoms={}, measures={})  # before calibration: fails closed
        self.assertEqual(diagnose.holes(logs(SCREWED, 20, 30, SCREWED, 2, 70), ctx_for(P), P), [])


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
        """Lands stuck in hand (2026-10-20): the engine spends its mana, so unspent mana never showed a flood."""
        idle = {"hand_lands": 2}
        self.assertTrue(self.has("flood", {6: idle, 9: idle}))
        self.assertFalse(self.has("flood", {6: idle, 9: {"hand_lands": 1}}))  # one land in hand is normal
        self.assertFalse(self.has("flood", {6: idle, 11: idle}))              # turn 11: past the window
        self.assertFalse(self.has("flood", {6: dict(idle, mana=8, spent=3, castable=0)}))  # one turn only

    def test_clunky(self):
        """3+ spells in hand the turn's mana doesn't pay for, colors aside (2026-10-20)."""
        stuck = {"spells": 3, "castable": 0}
        self.assertTrue(self.has("clunky", {3: stuck, 5: stuck}))
        self.assertFalse(self.has("clunky", {3: stuck, 5: dict(stuck, spells=1)}))
        self.assertTrue(self.has("clunky", {3: {"spells": 4, "castable": 1}, 5: {"spells": 5, "castable": 2}}))
        self.assertFalse(self.has("clunky", {3: {"spells": 3, "castable": 1}, 5: {"spells": 3, "castable": 1}}))
        # a spell waiting on its colors is the colors hole, not a clunky hand
        self.assertFalse(self.has("clunky", {3: {"spells": 3, "castable": 0, "color_blocked": 1},
                                             5: {"spells": 3, "castable": 0, "color_blocked": 1}}))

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
        """Topdecking (2026-10-20): one spell in hand at most, and no lands waiting, on 2+ of turns 5-10."""
        self.assertTrue(self.has("out_of_gas", {5: {"spells": 0}, 7: {"spells": 0}}))
        self.assertTrue(self.has("out_of_gas", {5: {"spells": 1}, 7: {"spells": 1}}))
        self.assertFalse(self.has("out_of_gas", {4: {"spells": 0}, 7: {"spells": 0}}))  # turn 4: before the window
        self.assertFalse(self.has("out_of_gas", {5: {"spells": 2}, 7: {"spells": 1}}))  # two spells is a hand
        self.assertFalse(self.has("out_of_gas", {5: {"spells": 1, "hand_lands": 2}, 7: {"spells": 1}}))  # flooding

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
        died = {t: {"deaths": 1} for t in range(4, 11)}
        self.assertFalse(self.has("stranded", at=died, cards=alone, ctx=ctx))  # my creatures died: deaths were made
        died = {t: {"deaths": 1} for t in range(4, 10)}
        self.assertFalse(self.has("stranded", at=died, cards=alone, ctx=ctx))  # one stranded turn (10) is under 2

    def test_walled_and_no_reach(self):
        # 82 power on the board over turns 3-9 could have attacked on turns 4-10; 14 got through
        walled = {t: {"blocked": 2, "combat": 2} for t in range(4, 11)}
        self.assertTrue(self.has("walled", walled))
        self.assertFalse(self.has("walled", {**walled, 8: {"blocked": 2, "combat": 2, "power": 11}}))  # small board
        self.assertTrue(self.has("walled", {**walled, 8: {"blocked": 2, "combat": 2, "power": 12}}))   # WotC's p25: a board
        held = {t: {"blocked": 0, "combat": 2} for t in range(4, 11)}
        self.assertTrue(self.has("walled", held))  # nothing blocked: the attacks the blockers would eat stayed home
        wiped = {t: {"combat": 2, "wiped": True} for t in range(4, 11)}
        self.assertFalse(self.has("walled", wiped))  # that power went to the graveyard, not into a wall
        P = P_ref()
        ctx = ctx_for(P)
        g = game(False)
        g["ko1"] = None
        no_reach = next(h for h in diagnose.HOLES if h["key"] == "no_reach")["symptom"]
        self.assertTrue(no_reach(g, ctx))           # 16 power on turn 8, nobody out by turn 15
        g["ko1"] = 15
        self.assertFalse(no_reach(g, ctx))
        g["ko1"] = 16
        self.assertTrue(no_reach(g, ctx))           # the first KO came after the pace window
        g["turns"][7]["power"] = 11
        self.assertFalse(no_reach(g, ctx))          # under WotC's p25 board: small board, not short of reach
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
        P = P_ref()  # WotC's line pinned at 4 creatures on turn 8 (against pods WotC's own p25 deck keeps only 2.7)
        ctx = diagnose.context(helpers.cdb(), helpers.model(), st, lib, P)
        # the naming question (does the why see the thin board?), so without the target gate. 18 creatures became
        # Islands (56 lands, 4 fewer draw cards): flooding, running out of gas and too few threats are past WotC's line
        # as well, and further in WotC's spreads, so the thin board is found but needn't rank first (spec s.13)
        found = {h["key"]: h for h in diagnose.holes(playtest.run(lib, cmdrs, P, "A"), ctx, P, target_gate=False)}
        self.assertIn("few_bodies", found, sorted(found))
        h = found["few_bodies"]
        self.assertEqual(h["line_kind"], "median")
        self.assertLess(h["value"], h["wotc_line"])  # fewer creatures on turn 8 than WotC's p25 deck


if __name__ == "__main__":
    unittest.main()
