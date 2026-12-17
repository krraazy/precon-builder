"""pcb.playtest: the seeded game engine (me against three opponents: WotC's precons piloted by the engine, or the
rate model's fallback), the user's pace rule and the summary. Offline: the Anowon precon's EDHREC pages are cached;
every game is seeded."""
import functools
import statistics
import time
import unittest
from unittest import mock

from pcb import playtest, simcards, wotcdecks
from tests import helpers


def params(**over):
    """simcards.params() with top-level overrides; opponents=... merges into the opponents section."""
    p = simcards.params()
    opp = over.pop("opponents", None)
    p.update(over)
    if opp:
        p["opponents"] = dict(p["opponents"], **opp)
    return p


# no removal, no wipes, no table damage and no blockers: a pure goldfish (creature cards aren't scaled by kappa)
P0 = params(kappa=0.0, mirror=[0] * 21, opponents={"creature_per99": 0})


def info_for(*names):
    cards = [helpers.card(n) for n in names]
    ci = "".join(c for c in "WUBRG" if any(c in (x["color_identity"] or "") for x in cards))
    return {"card": cards[0], "partner": cards[1] if len(cards) > 1 else None, "names": [c["name"] for c in cards],
            "color_identity": ci, "mechanics": [], "tribe": None}


def deck_of(lands, spells):
    """Entries like builder decks: [(name, qty), ...] -> deck entries with real cards."""
    out = []
    for slot, rows in (("land", lands), ("synergy", spells)):
        for name, qty in rows:
            out.append({"name": name, "qty": qty, "slot": slot, "card": helpers.card(name)})
    return out


def compiled(lands, spells, *commanders):
    """(library, commanders) for a test deck; the commanders only set the colors unless they're played."""
    return simcards.compile_deck(helpers.cdb(), deck_of(lands, spells), info_for(*commanders))


@functools.lru_cache(maxsize=None)
def anowon():
    st = helpers.precon_state()
    lib, cmdrs = simcards.compile_deck(helpers.cdb(), st["deck"], st["info"])
    return tuple(lib), tuple(cmdrs)


def games(lib, cmdrs, P, n, base=0):
    return [playtest.play(list(lib), list(cmdrs), P, base + i) for i in range(n)]


def through(logs):
    """Combat damage that got through, over every game."""
    return sum(t["combat"] for g in logs for t in g["turns"])


def table(lib, cmdrs=(), P=None):
    """My seat of a game set up on turn 1 with nothing in play or in hand (rate-model opponents), to check one rule
    at a time."""
    T = playtest._Table(playtest._deck(list(lib), list(cmdrs)), P or P0, 0, "", None)
    T.t = 1
    g = T.me
    g.t = 1
    g._new_round()
    return g


def put(g, name):
    """Cast one of the deck's cards for free (its own triggers and everyone's enters triggers happen); the body or
    the noncreature permanent it made, if any."""
    plan = next(p for p in g.plans if p.name == name)
    g.hand.append(plan)
    g._cast(plan, None, 0)
    g._fresh()
    return next((x for x in g.bodies + g.perms if x.plan is plan), None)


def stack(g, n, name="Goblin", p=1, t=1):
    """n identical tokens entering at once: one record with a count, like a token maker's."""
    b = playtest._Body(None, name, n, p, t, 0, frozenset({name.lower()}), playtest._CREATURE, True)
    g._enter_body(b)
    g._fresh()
    return b


class Rules(unittest.TestCase):
    def test_the_users_pace_rule(self):
        pace = simcards.params()["pace"]["wotc"]
        self.assertTrue(playtest.on_pace(8, None, pace)); self.assertTrue(playtest.on_pace(12, 12, pace))
        self.assertTrue(playtest.on_pace(9, 9, pace))   # the turn-9 ruling
        self.assertFalse(playtest.on_pace(9, 16, pace)); self.assertFalse(playtest.on_pace(None, None, pace))
        self.assertTrue(playtest.too_fast(7, 2)); self.assertFalse(playtest.too_fast(8, 2))
        self.assertFalse(playtest.too_fast(None, 2))

    def test_the_pace_a_deck_is_held_to(self):
        self.assertEqual(playtest.pace_for("wotc")["ko_by"], 8)
        self.assertEqual(playtest.pace_for({"bracket": 2})["key"], "wotc")
        self.assertEqual(playtest.pace_for({"bracket": 2, "tuned": {"bracket": 3}})["key"], "b3")
        self.assertEqual(playtest.pace_for({"bracket": 4})["end"], [6, 11])  # a direct bracket 4 build

    def test_the_signature_ignores_order_and_sees_counts(self):
        a = [{"name": "Island", "qty": 10}, {"name": "Sol Ring", "qty": 1}]
        self.assertEqual(playtest.signature(a), playtest.signature(list(reversed(a))))
        self.assertNotEqual(playtest.signature(a), playtest.signature([dict(a[0], qty=9), a[1]]))
        self.assertEqual(len(playtest.signature(a)), 12)


class Determinism(unittest.TestCase):
    def test_same_seed_same_game_and_seeds_differ(self):
        lib, cmdrs = anowon()
        P = simcards.params()
        a, b = playtest.play(list(lib), list(cmdrs), P, 7), playtest.play(list(lib), list(cmdrs), P, 7)
        self.assertEqual(a, b)
        self.assertNotEqual(playtest.play(list(lib), list(cmdrs), P, 1)["turns"],
                            playtest.play(list(lib), list(cmdrs), P, 2)["turns"])

    def test_a_swap_keeps_games_identical_until_the_new_card_is_drawn_or_milled(self):
        lib, cmdrs = anowon()
        P = simcards.params()
        i = next(k for k, s in enumerate(lib) if s.name == "Murder")
        swapped = list(lib)
        rager = helpers.card("Phyrexian Rager")  # a 3-drop creature for a 3-drop removal spell
        swapped[i] = simcards.compile_card(helpers.cdb(), rager, helpers.precon_state()["info"])
        same = differ = 0
        milled, bury = set(), playtest._Seat._to_grave

        def spy(seat, plan, origin):  # a milled card matters too: Syr Konrad drains for a creature, not for a Murder
            if origin == "library":
                milled.add(plan.name)
            return bury(seat, plan, origin)
        for seed in range(120):
            milled.clear()
            with mock.patch.object(playtest._Seat, "_to_grave", spy):
                a = playtest.play(list(lib), list(cmdrs), P, seed)
            b = playtest.play(swapped, list(cmdrs), P, seed)
            if "Murder" not in a["cards"] and "Murder" not in milled:
                self.assertNotIn("Phyrexian Rager", b["cards"])
                self.assertEqual(a, b, "seed %d: the swapped position was never drawn or milled" % seed)
                same += 1
            elif a != b:
                differ += 1
        self.assertGreater(same, 20)
        self.assertGreater(differ, 0)  # the swap does change the games where it's drawn

    def test_run_uses_the_seed_set(self):
        lib, cmdrs = anowon()
        P = simcards.params()
        logs = playtest.run(list(lib), list(cmdrs), P, "A", n=3)
        base = P["seeds"]["A"][0]
        self.assertEqual([g["seed"] for g in logs], [base, base + 1, base + 2])
        self.assertEqual(logs[1], playtest.play(list(lib), list(cmdrs), P, base + 1))


class FirstDraw(unittest.TestCase):
    """H4 (2026-10-20): CR 103.8c, in a multiplayer game nobody skips the first draw; seat 0 used to (the two-player
    rule, CR 103.8a). data/playtest.json engine.first_player_skips_draw true restores it."""

    def seed_at_seat_zero(self):
        lib, cmdrs = anowon()
        for seed in range(40):
            if playtest.play(list(lib), list(cmdrs), P0, seed)["seat"] == 0:
                return seed
        self.fail("no seed put me in seat 0")

    def test_seat_zero_draws_on_turn_one(self):
        lib, cmdrs = anowon()
        seed = self.seed_at_seat_zero()
        g = playtest.play(list(lib), list(cmdrs), P0, seed)
        self.assertEqual(g["seat"], 0)
        self.assertGreaterEqual(g["turns"][0]["drew"], 1)      # the draw step happened
        P = params(kappa=0.0, mirror=[0] * 21, opponents={"creature_per99": 0})
        self.assertIs(P["engine"]["first_player_skips_draw"], False)  # the pod rule is the default
        P["engine"]["first_player_skips_draw"] = True
        g2 = playtest.play(list(lib), list(cmdrs), P, seed)
        self.assertEqual(g2["turns"][0]["drew"], 0)            # the two-player rule, by the flag
        other = next(s for s in range(40) if playtest.play(list(lib), list(cmdrs), P, s)["seat"] != 0)
        self.assertGreaterEqual(playtest.play(list(lib), list(cmdrs), P, other)["turns"][0]["drew"], 1)


class Targeting(unittest.TestCase):
    """H1a (2026-10-20): the attack target is the seat closest to dying by the damage I can actually connect for
    under its own blocks, not by raw power against its life."""

    def seats(self, by_through):
        P = params(kappa=0.0, mirror=[0] * 21, opponents={"creature_per99": 0})
        P["engine"]["target_by_through"] = by_through
        lib, cmdrs = anowon()
        g = table(lib, cmdrs, P)
        g.t = 5
        b = stack(g, 2, "Soldier", 3, 3)  # two 3/3s
        walled, open_ = g.opps[0], g.opps[1]
        walled.life, open_.life, g.opps[2].life = 20, 40, 40
        walled.board = [[5, 5, 0, 5, None], [5, 5, 0, 5, None]]  # two 5/5s kill both 3/3s and survive: nothing connects
        return g, walled, open_, b

    def test_the_open_seat_is_the_target_when_the_low_seat_is_walled(self):
        g, walled, open_, _ = self.seats(True)
        self.assertIs(g._target(), open_)
        g, walled, open_, _ = self.seats(False)
        self.assertIs(g._target(), walled)  # the build's rule: 20 life / 6 power beats 40 / 6

    def test_the_clock_counts_unblocked_damage(self):
        g, walled, open_, b = self.seats(True)
        units = g._attack_units()
        self.assertEqual(len(units), 2)
        self.assertEqual(g._through(units, walled), (0, 0))
        self.assertEqual(g._through(units, open_), (6, 0))
        walled.board = walled.board[:1]                          # one 5/5: it blocks one 3/3, the other connects
        self.assertEqual(g._through(units, walled), (3, 0))

    def test_the_lowest_life_wins_when_everyone_is_walled(self):
        g, walled, open_, _ = self.seats(True)
        for v in g.opps:
            v.board = [[5, 5, 0, 5, None], [5, 5, 0, 5, None]]
        self.assertIs(g._target(), walled)


class AlphaStrike(unittest.TestCase):
    """H1b (2026-10-20): the attackers the per-body rule leaves home join when the damage they add pays for the
    board they cost under the defender's own blocks (engine.attack_exchange); null keeps the build's rule."""

    def seats(self, exchange, n, blockers=1):
        P = params(kappa=0.0, mirror=[0] * 21, opponents={"creature_per99": 0})
        P["engine"]["attack_exchange"] = exchange
        lib, cmdrs = anowon()
        g = table(lib, cmdrs, P)
        g.t = 5
        b = playtest._Body(None, "Knight", n, 3, 3, 0, frozenset({"knight"}), playtest._CREATURE, False)  # n 3/3 cards
        g._enter_body(b)
        g._fresh()
        b.sick = False
        for v in g.opps:
            v.board = [[5, 5, 0, 5, None] for _ in range(blockers)]  # every seat walled alike: the per-body rule says stay home
        return g, g._target(), b

    def test_five_knights_swing_into_one_wall(self):
        g, o, b = self.seats(1.0, 5)
        g._combat()
        self.assertEqual(o.life, 40 - 12)          # one blocked and killed, four connect
        self.assertEqual(b.n, 4)

    def test_the_builds_rule_keeps_them_home(self):
        g, o, b = self.seats(None, 5)
        g._combat()
        self.assertEqual((o.life, b.n), (40, 5))

    def test_one_knight_stays_home(self):
        g, o, b = self.seats(1.0, 1)
        g._combat()
        self.assertEqual((o.life, b.n), (40, 1))   # it would die for nothing

    def test_two_knights_into_one_wall_is_even_and_goes(self):
        g, o, b = self.seats(1.0, 2)
        g._combat()
        self.assertEqual((o.life, b.n), (37, 1))   # 3 damage for a 3-power body: the even exchange

    def test_two_knights_stay_home_at_a_dearer_exchange(self):
        g, o, b = self.seats(2.0, 2)
        g._combat()
        self.assertEqual((o.life, b.n), (40, 2))

    def test_the_forecast_reads_the_defenders_blocks(self):
        g, o, b = self.seats(1.0, 5)
        f = g._forecast(g._attack_units(), o)
        self.assertEqual(f[:4], [12, 0, 3, 0])     # 12 through, nothing to poison, one 3/3 lost, the 5/5 lives
        self.assertEqual(f[4], [b])                # the stack is the one that dies without killing


class FinishingBlow(unittest.TestCase):
    """H3a (2026-10-20): a life KO is labelled by its finishing blow, what the winning table records (Playgroup);
    P["ko_cause"] "majority" restores the build's label, the axis that took most of the life. Who gets the KO is the
    same either way."""

    def kill(self, ko_cause):
        P = params(kappa=0.0, mirror=[0] * 21, opponents={"creature_per99": 0})
        P["ko_cause"] = ko_cause
        lib, cmdrs = anowon()
        g = table(lib, cmdrs, P)
        v = g.opps[0]
        v.life = 10
        g._hurt(v, 9, 0, "Knight")   # combat took most of it
        g._hurt(v, 1, 1, "Vampire")  # a drain finished it
        return g, v

    def test_the_drain_that_finished_it_is_the_cause(self):
        g, v = self.kill("blow")
        self.assertEqual(v.out, 1)
        self.assertEqual(g.outs, [[1, "drain", True]])
        self.assertEqual(g.ko_causes, ["drain"])

    def test_majority_is_the_builds_label(self):
        g, v = self.kill("majority")
        self.assertEqual(g.outs, [[1, "combat", True]])

    def test_the_default_is_the_finishing_blow(self):
        self.assertEqual(simcards.params()["ko_cause"], "blow")


class XBurn(unittest.TestCase):
    """H3b (2026-10-20): a held X burn spell is judged and cast with X = the mana left after its cost; the build used
    X = 0, so Electrodominance was never cast."""

    def seat(self):
        P = params(kappa=0.0, mirror=[0] * 21, opponents={"creature_per99": 0})
        lib, cmdrs = compiled([("Mountain", 90)], [("Electrodominance", 9)], "Krenko, Mob Boss")
        g = table(lib, cmdrs, P)
        g.t = 7
        plan = next(p for p in g.plans if p.name == "Electrodominance")
        self.assertTrue(plan.held and plan.x and plan.rem)
        g.hand = [plan]
        for _ in range(7):
            g._land_in(next(p for p in g.plans if p.land), False)
        g.in_main = True
        g.pool = g._pool()
        return g, plan

    def test_x_burn_finishes_a_seat_at_x_life(self):
        g, plan = self.seat()
        v = g.opps[0]
        v.life = 5  # {X}{R}{R} with 7 lands: X = 5
        g._interact()
        self.assertIsNotNone(v.out)
        self.assertEqual([o[1:] for o in g.outs], [["burn", True]])  # the table's clock stays on turn 1 in this harness
        self.assertNotIn(plan, g.hand)

    def test_x_burn_stays_held_when_nothing_is_in_range(self):
        g, plan = self.seat()
        for v in g.opps:
            v.life = 40
        g._interact()
        self.assertIn(plan, g.hand)  # no blocker to kill, no face in range: held


class Concession(unittest.TestCase):
    """H2 (2026-10-20): the table concedes to a seat that has the game decided (P["concede_turns"] swings on
    everyone, no lethal back, no wipe held); null plays every last point."""

    def table(self, n=2, my_power=8):
        P = with_pods()
        P["concede_turns"] = n
        lib, cmdrs = anowon()
        pod = playtest._pod_entries([(d["lib"], d["cmdrs"]) for d in pods()[:3]])
        T = playtest._Table(playtest._deck(list(lib), list(cmdrs)), P, 0, "", pod)
        T.t = 9
        for s in T.seats:
            s.t = 9
            s._new_round()
            s.hand = []  # nobody holds anything
        me = T.me
        b = playtest._Body(None, "Giant", 3, my_power, my_power, 0, frozenset({"giant"}), playtest._CREATURE, False)
        me._enter_body(b)
        return T, me

    def test_the_table_concedes_to_a_decided_board(self):
        T, me = self.table(2)        # three 8/8s: 24 a swing, two swings kill a seat at 40 with no blockers
        T._concede()
        self.assertTrue(T.over)
        self.assertEqual((T.game_end, T.game_end_cause), (9, "combat"))
        self.assertEqual([v.out for v in me.opps], [9, 9, 9])
        self.assertEqual(me.outs, [[9, "combat", True]] * 3)   # the leader's KOs
        self.assertEqual((me.ko1, me.end, me.died), (9, 9, None))

    def test_null_plays_every_last_point(self):
        T, me = self.table(None)
        T._concede()
        self.assertFalse(T.over)
        self.assertEqual([v.out for v in me.opps], [None, None, None])

    def test_a_held_wipe_keeps_the_table_playing(self):
        T, me = self.table(2)
        v = me.opps[0]
        wipe = next((p for d in pods() for p in playtest._deck(d["lib"], d["cmdrs"])[0] if p.wipe is not None), None)
        self.assertIsNotNone(wipe)
        v.hand = [wipe]
        T._concede()
        self.assertFalse(T.over)

    def test_one_swing_short_keeps_the_table_playing(self):
        T, me = self.table(2, my_power=6)   # 18 a swing: two swings deal 36 against 40
        T._concede()
        self.assertFalse(T.over)
        T.concede_n = 3
        T._concede()
        self.assertTrue(T.over)

    def test_lethal_back_keeps_the_table_playing(self):
        T, me = self.table(2)
        for v in me.opps:
            b = playtest._Body(None, "Dragon", 1, 7, 7, playtest.FLYING, frozenset({"dragon"}), playtest._CREATURE, False)
            v._enter_body(b)                  # 7 flying each: together 21 a turn, 42 in two against my 40
        T._concede()
        self.assertFalse(T.over)

    def test_my_own_concession_ends_my_game(self):
        T, me = self.table(2, my_power=1)
        L = me.opps[0]
        b = playtest._Body(None, "Giant", 3, 8, 8, 0, frozenset({"giant"}), playtest._CREATURE, False)
        L._enter_body(b)
        T._concede()
        self.assertEqual((me.died, me.out), (9, 9))
        self.assertTrue(T.over)
        self.assertEqual(me.outs, [[9, "combat", False], [9, "combat", False]])  # the two others conceded first


class ClearTurn(unittest.TestCase):
    """2026-10-20: the pace rule reads a death in the window as on pace (the user's), but the quality measures (mean
    end, paired comparisons) count a game the deck didn't win at the cap, so dying sooner never reads as better."""

    def test_a_death_is_on_pace_but_counts_at_the_cap(self):
        from pcb import diagnose
        won = {"end": 12, "died": None, "on_pace": True}
        died = {"end": 12, "died": 12, "on_pace": True}       # the literal reading: on pace
        never = {"end": None, "died": None, "on_pace": False}
        self.assertEqual([playtest.clear_turn(g) for g in (won, died, never)], [12, 21, 21])
        d = diagnose.paired([won, won], [died, won])
        self.assertEqual((d["pass"], d["end"]), (0.0, 4.5))  # same pace, but one game no longer won: worse by 9/2
        d = diagnose.paired([died], [{"end": 9, "died": 9, "on_pace": True}])
        self.assertEqual(d["end"], 0.0)                      # dying sooner is not an improvement


class Goldfish(unittest.TestCase):
    def test_a_deck_of_lands_never_wins(self):
        lib, cmdrs = compiled([("Mountain", 99)], [], "Krenko, Mob Boss")
        for g in games(lib, [], P0, 20):
            self.assertEqual((g["ko1"], g["end"], g["on_pace"]), (None, None, False))
            self.assertEqual(g["ko_causes"], [])

    def test_more_power_kills_sooner(self):
        # same mana value, no keywords: only power differs (Raging Goblin, a hasty 1-drop, gets its first KO before
        # Hill Giant does, so cost has to be equal for power to be the test)
        raptors, _ = compiled([("Mountain", 38)], [("Frenzied Raptor", 61)], "Krenko, Mob Boss")  # 4/2 for 3
        ogres, _ = compiled([("Mountain", 38)], [("Gray Ogre", 61)], "Krenko, Mob Boss")           # 2/2 for 3
        big, small = games(raptors, [], P0, 60), games(ogres, [], P0, 60)
        self.assertLess(playtest.summarize(big)["ko1_median"], playtest.summarize(small)["ko1_median"])
        self.assertLess(playtest.summarize(big)["mean_end"], playtest.summarize(small)["mean_end"])
        self.assertTrue(all(c == "combat" for g in big for c in g["ko_causes"]))

    def test_flyers_get_through_blockers(self):
        # kappa 1.0 and the hypothesis blocker (a 3/3 for 3 that neither flies nor reaches), no table damage: pinned,
        # since the calibrated model's blockers include WotC's own flyers
        P = params(kappa=1.0, mirror=[], blockers=None)
        drakes, _ = compiled([("Island", 38)], [("Wind Drake", 61)], "Thrasios, Triton Hero")
        bears, _ = compiled([("Forest", 38)], [("Grizzly Bears", 61)], "Thrasios, Triton Hero")
        self.assertGreater(through(games(drakes, [], P, 60)), 1.5 * through(games(bears, [], P, 60)))

    def test_anowon_mills(self):
        lib, cmdrs = anowon()
        logs = games(lib, cmdrs, simcards.params(), 200)
        self.assertTrue(any(c == "mill" for g in logs for c in g["ko_causes"]))
        self.assertTrue(any(t["fires"] for g in logs for t in g["turns"]))  # Anowon's own trigger fires


class Interaction(unittest.TestCase):
    def test_opponents_remove_and_wipe(self):
        lib, cmdrs = anowon()
        s = playtest.summarize(games(lib, cmdrs, params(kappa=1.0), 200))
        self.assertGreater(s["received_per_game"]["removal"], 0.5)
        self.assertGreater(s["received_per_game"]["wipes"], 0.1)

    def test_no_interaction_at_kappa_zero(self):
        lib, cmdrs = anowon()
        s = playtest.summarize(games(lib, cmdrs, params(kappa=0.0), 50))
        self.assertEqual(s["received_per_game"], {"removal": 0.0, "wipes": 0.0})

    def test_more_interaction_slows_the_deck(self):
        lib, cmdrs = anowon()
        low = playtest.summarize(games(lib, cmdrs, params(kappa=0.6), 200))
        high = playtest.summarize(games(lib, cmdrs, params(kappa=1.2), 200))
        self.assertGreaterEqual(high["mean_end"], low["mean_end"])

    def test_blockers_wait_for_mana(self):
        lib, _ = compiled([("Mountain", 38)], [("Hill Giant", 61)], "Krenko, Mob Boss")
        logs = games(lib, [], params(kappa=0.0, blockers=[[2, 2, 0, 4]]), 60)
        self.assertTrue(all(t["blockers"] == 0 for g in logs for t in g["turns"] if t["t"] < 4))
        self.assertTrue(any(t["blockers"] for g in logs for t in g["turns"] if t["t"] >= 4))

    def test_blockers_wear_down(self):
        lib, _ = compiled([("Mountain", 38)], [("Hill Giant", 61)], "Krenko, Mob Boss")
        P = dict(kappa=0.0, mirror=[0] * 21, blockers=[[3, 3, 0, 4]])  # Hill Giant trades up into these
        kept = games(lib, [], params(opponents={"blocker_attrition": 0.0}, **P), 60)
        worn = games(lib, [], params(opponents={"blocker_attrition": 0.9}, **P), 60)
        blocked = lambda logs: sum(t["blocked"] for g in logs for t in g["turns"])  # noqa: E731
        self.assertGreater(blocked(kept), 0)
        self.assertLess(blocked(worn), blocked(kept))

    def test_removal_can_hit_my_engines(self):
        lib, _ = compiled([("Mountain", 38)], [("Impact Tremors", 1), ("Hill Giant", 60)], "Krenko, Mob Boss")
        gone = lambda share: sum(  # noqa: E731
            1 for g in games(lib, [], params(kappa=1.0, opponents={"noncreature_removal_share": share}), 100)
            if (g["cards"].get("Impact Tremors") or {}).get("gone") is not None)
        self.assertGreater(gone(1.0), 0)
        self.assertEqual(gone(0.0), 0)


class RateBoard(unittest.TestCase):
    def test_blocking_never_removes_a_surviving_rate_blocker(self):
        # the rate model's units are its real board: a block must not delete the blocker (the final review's finding)
        lib, _ = compiled([("Mountain", 38)], [("Raging Goblin", 61)], "Krenko, Mob Boss")
        g = table(lib, P=params(kappa=0.0, blockers=[[10, 10, 0, 1]]))
        opp = g.opps[0]
        wall = [10, 10, 0, 1, None]
        opp.board.append(wall)
        goblin = put(g, "Raging Goblin")
        blocks = g._blocks([goblin], opp)
        self.assertEqual(blocks, [[wall]])           # the 10/10 blocks the 1/1
        self.assertEqual(opp.board, [wall])          # and is still there afterwards
        self.assertEqual(opp.units(), [wall])
        self.assertIsNot(opp.units(), opp.board)     # a copy, like a pilot's units()


class Equipment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # every body is X/1 but Gray Ogre (2/2); the commander is Rograkh, a 0/1 with menace (evasive: equipment's
        # first pick). Skullclamp (+1/-1, draw two when its creature dies), Barbed Battlegear (+4/-1) and Guise of
        # Fire (an aura, +1/-1) would kill an X/1; Bonesplitter (+2/+0) wouldn't
        lib, cmdrs = compiled([("Mountain", 38)],
                              [("Skullclamp", 10), ("Barbed Battlegear", 10), ("Bonesplitter", 10),
                               ("Guise of Fire", 5), ("Goblin Piker", 10), ("Gray Ogre", 6), ("Krenko's Command", 10)],
                              "Rograkh, Son of Rohgahh")
        cls.logs = games(lib, cmdrs, P0, 200)  # a goldfish: nothing of mine dies unless my own cards kill it

    def test_equipment_that_kills_its_body_never_crashes(self):
        # Skullclamp kills a toughness-1 body; the next equipment then found no body left (the calibration hit this on
        # Squirreled Away: Skullclamp on Nested Shambler, then Sword of the Squeak). 200 games ran in setUpClass
        self.assertTrue(any((g["cards"].get("Skullclamp") or {}).get("cards") for g in self.logs))  # it killed: drew

    def test_equipment_never_kills_a_card_or_the_commander(self):
        # a toughness-lowering equipment or aura only goes on a body it leaves alive; Skullclamp kills tokens only
        for g in self.logs:
            self.assertEqual({n: c["gone"] for n, c in g["cards"].items() if c["gone"] is not None}, {})
            self.assertLessEqual(g["cards"]["Rograkh, Son of Rohgahh"]["cast"], 1)

    def test_skullclamp_goes_on_a_token_it_kills(self):
        lib, _ = compiled([("Mountain", 38)], [("Skullclamp", 1), ("Gray Ogre", 60)], "Rograkh, Son of Rohgahh")
        g = table(lib)
        ogre = put(g, "Gray Ogre")
        clamp = put(g, "Skullclamp")
        g.pool = [(frozenset("R"), None)] * 3
        g._equip_all()
        self.assertIsNone(clamp.on)            # no token to kill: it waits (on the Ogre it would only be +1/-1)
        g.lib = [g.plans[0]] * 5               # something to draw
        stack(g, 2, "Soldier")
        g._equip_all()
        g._fresh()
        self.assertEqual((g.nb, len(g.hand)), (2, 2))  # one Soldier died, Skullclamp drew two
        self.assertIn(ogre, g.bodies)

    def test_a_shrinking_equipment_goes_on_a_body_it_leaves_alive(self):
        lib, _ = compiled([("Mountain", 38)], [("Barbed Battlegear", 1), ("Gray Ogre", 30), ("Dragon Hatchling", 30)],
                          "Rograkh, Son of Rohgahh")
        g = table(lib)
        hatchling = put(g, "Dragon Hatchling")  # 0/1 flying: evasive, so equipment's first pick, but +4/-1 kills it
        ogre = put(g, "Gray Ogre")
        gear = put(g, "Barbed Battlegear")
        g.pool = [(frozenset("R"), None)] * 3
        g._equip_all()
        g._fresh()
        self.assertIs(gear.on, ogre)
        self.assertEqual((ogre.p, ogre.t), (6, 1))
        self.assertIn(hatchling, g.bodies)


class CostReducers(unittest.TestCase):
    def test_a_counted_reducer_lowers_the_cost(self):
        # Magnus the Red: instants and sorceries cost {1} less for each creature token you control
        lib, cmdrs = compiled([("Mountain", 19), ("Island", 19)], [("Lava Axe", 61)], "Magnus the Red")
        g = table(lib, cmdrs)
        axe = next(p for p in g.plans if p.name == "Lava Axe")
        self.assertEqual(g._cost(axe, None)[0], 4)
        g._cast(g.cplans[0], 0, 0)
        stack(g, 2, "Spawn", 3, 3)
        self.assertEqual(g._cost(axe, None)[0], 2)

    def test_counted_reducers_never_crash_a_game(self):
        magnus, mc = compiled([("Mountain", 19), ("Island", 19)], [("Lava Axe", 30), ("Lightning Bolt", 31)],
                              "Magnus the Red")
        sokka, sc = compiled([("Plains", 38)], [("Bonesplitter", 30), ("Savannah Lions", 31)], "Sokka, Swordmaster")
        for lib, cmdrs in ((magnus, mc), (sokka, sc)):
            logs = games(lib, cmdrs, P0, 50)
            self.assertTrue(any(g["cards"].get(cmdrs[0].name, {}).get("cast") for g in logs))


class TokenStacks(unittest.TestCase):
    """Identical tokens are one record with a count, so a trigger about them comes once with times = the count."""

    def deck(self):
        return compiled([("Plains", 19), ("Forest", 19)],
                        [("Champion of Lambholt", 1), ("Cathars' Crusade", 1), ("Griffin Protector", 1),
                         ("Goldnight Commander", 1), ("Primal Forcemage", 1), ("Raise the Alarm", 1),
                         ("Grizzly Bears", 55)],
                        "Rhys the Redeemed")[0]

    def test_identical_tokens_are_one_record(self):
        g = table(self.deck())
        put(g, "Raise the Alarm")
        put(g, "Raise the Alarm")               # two 1/1 Soldiers each time
        g._merge_stacks()                       # as my turn starts
        self.assertEqual([b.n for b in g.bodies if b.token], [4])
        self.assertEqual(g.nb, 4)

    def test_a_counter_on_itself_per_token(self):
        g = table(self.deck())
        champ = put(g, "Champion of Lambholt")
        stack(g, 5)
        self.assertEqual(champ.ctr, 5)

    def test_a_counter_on_each_creature_per_token(self):
        g = table(self.deck())
        bear = put(g, "Grizzly Bears")
        put(g, "Cathars' Crusade")
        goblins = stack(g, 5)
        self.assertEqual((bear.ctr, goblins.ctr), (5, 5))  # five triggers: the new tokens get all five too

    def test_one_turn_pumps_per_token(self):
        # measured from before the stack enters: these two also trigger on their own entering (the compiler loses
        # "another" when the effect has its own "other" key), which isn't what this test is about
        g = table(self.deck())
        griffin = put(g, "Griffin Protector")   # gets +1/+1 for each other creature that enters
        was = griffin.p, griffin.t
        stack(g, 5)
        self.assertEqual((griffin.p - was[0], griffin.t - was[1]), (5, 5))
        g = table(self.deck())
        gold = put(g, "Goldnight Commander")    # creatures you control get +1/+1 for each other one that enters
        was = gold.p
        goblins = stack(g, 5)
        self.assertEqual((gold.p - was, goblins.p), (5, 6))

    def test_a_boost_on_the_entering_creature_comes_once_each(self):
        g = table(self.deck())
        put(g, "Primal Forcemage")              # that creature gets +3/+3: each of the five once, not five times
        goblins = stack(g, 5)
        self.assertEqual((goblins.p, goblins.t), (4, 4))


class Attribution(unittest.TestCase):
    """ko1 counts only my KOs: the table's kills don't count (spec s.10)."""

    def test_table_kills_are_never_mine(self):
        lib, _ = compiled([("Mountain", 99)], [], "Krenko, Mob Boss")
        P = params(kappa=0.0, mirror=[0] + [6] * 20, opponents={"creature_per99": 0})
        logs = games(lib, [], P, 30)
        self.assertGreater(sum(len(g["outs"]) for g in logs), 0)
        for g in logs:
            self.assertTrue(all(cause == "table" and not mine for _, cause, mine in g["outs"]), g["outs"])
            self.assertEqual((g["ko1"], g["ko_causes"]), (None, []))

    def test_my_kos_and_the_tables_are_told_apart(self):
        lib, _ = compiled([("Mountain", 38)], [("Hill Giant", 61)], "Krenko, Mob Boss")
        logs = games(lib, [], params(kappa=0.0, mirror=[0] + [3] * 20, opponents={"creature_per99": 0}), 60)
        outs = [o for g in logs for o in g["outs"]]
        self.assertTrue(any(mine for _, _, mine in outs) and any(not mine for _, _, mine in outs))
        for g in logs:
            self.assertNotIn("table", g["ko_causes"])
            mine = [t for t, cause, m in g["outs"] if m]
            self.assertEqual(g["ko1"], min(mine) if mine else None)
            self.assertEqual(len(g["ko_causes"]), len(mine))
            self.assertTrue(all(cause == "table" for _, cause, m in g["outs"] if not m))

    def test_a_big_commander_kills_by_commander_damage(self):
        # nothing else of mine deals damage, so 21 from Avacyn (8/8 flying) comes before 40 life
        lib, cmdrs = compiled([("Plains", 99)], [], "Avacyn, Angel of Hope")
        logs = games(lib, cmdrs, P0, 20)
        self.assertTrue(any(g["ko_causes"] for g in logs))
        for g in logs:
            self.assertEqual(set(g["ko_causes"]), {"commander"} if g["ko_causes"] else set())


class Partners(unittest.TestCase):
    def deck(self):
        return compiled([("Plains", 10), ("Island", 10), ("Swamp", 9), ("Forest", 9)],
                        [("Grizzly Bears", 61)], "Tymna the Weaver", "Thrasios, Triton Hero")

    def test_two_commanders_both_cast(self):
        lib, cmdrs = self.deck()
        self.assertEqual(len(cmdrs), 2)
        logs = games(lib, cmdrs, simcards.params(), 30)
        cast = [{n for t in g["turns"] for n in t["cast"]} for g in logs]
        self.assertTrue(any({"Tymna the Weaver", "Thrasios, Triton Hero"} <= c for c in cast))

    def test_each_commander_has_its_own_tax(self):
        lib, cmdrs = self.deck()
        g = table(lib, cmdrs)
        tymna, thrasios = g.cplans
        base = [g._cost(c, i)[0] for i, c in enumerate(g.cplans)]
        for _ in range(2):  # Tymna cast twice, dying in between; Thrasios once
            g._cast(tymna, 0, 0)
            g._kill(next(b for b in g.bodies if b.cmdr == 0))
        g._cast(thrasios, 1, 0)
        self.assertEqual([g._cost(c, i)[0] - base[i] for i, c in enumerate(g.cplans)], [4, 2])
        self.assertTrue(g.zone[0] and not g.zone[1])  # Tymna is back in the command zone


class Summary(unittest.TestCase):
    def test_summary_fields_and_interval(self):
        lib, cmdrs = anowon()
        s = playtest.summarize(playtest.run(list(lib), list(cmdrs), simcards.params(), "A", n=100))
        self.assertEqual(s["games"], 100)
        lo, hi = s["interval"]
        self.assertTrue(0 <= lo <= s["pass_share"] <= hi <= 1)
        for k in ("pass_share", "ko_by8_share", "end_window_share", "never_share", "too_fast_share"):
            self.assertTrue(0 <= s[k] <= 1, k)
        self.assertLessEqual(s["mean_end"], 21)
        self.assertEqual(set(s["received_per_game"]), {"removal", "wipes"})
        self.assertIn("died_share", s)
        self.assertIn("died_median", s)

    def test_the_interval_of_a_known_share(self):
        logs = [{"on_pace": i < 60, "too_fast": False, "ko1": 8 if i < 60 else None, "end": None,
                 "received": {"removal": 0, "wipes": 0}, "ko_causes": [], "died": 12 if i < 10 else None}
                for i in range(100)]
        s = playtest.summarize(logs)
        self.assertEqual(s["pass_share"], 0.6)
        self.assertAlmostEqual(s["interval"][0], 0.502, places=2)
        self.assertAlmostEqual(s["interval"][1], 0.691, places=2)
        self.assertEqual((s["never_share"], s["mean_end"]), (1.0, 21))
        self.assertEqual((s["died_share"], s["died_median"]), (0.1, 12))
        self.assertIsNone(playtest.summarize(logs[10:])["died_median"])  # nobody died


class Speed(unittest.TestCase):
    def test_three_hundred_games_in_under_two_seconds(self):
        lib, cmdrs = anowon()
        P = simcards.params()
        playtest.play(list(lib), list(cmdrs), P, 0)  # warm the card plans
        t0 = time.perf_counter()
        playtest.run(list(lib), list(cmdrs), P, "A")
        self.assertLess(time.perf_counter() - t0, 2.0)


@functools.lru_cache(maxsize=None)
def pods():
    """WotC's modern precons, compiled, as the opponents (spec s.9, revised 2026-10-20)."""
    return wotcdecks.pods(helpers.cdb())


def with_pods(**over):
    P = params(**over)
    P["pod_source"] = pods()
    return P


class Pods(unittest.TestCase):
    """Opponents are real WotC precons piloted by the engine, drawn per game from P["pod_source"] (spec s.9, Task 4c)."""

    def test_the_pods_are_wotcs_decks_compiled(self):
        ds = pods()
        self.assertEqual(len(ds), 75)
        for d in ds:
            self.assertEqual(len(d["lib"]) + len(d["cmdrs"]), 100, d["name"])
            self.assertTrue(d["name"] and d["info"]["names"])
        self.assertIs(wotcdecks.pods(helpers.cdb()), ds)  # loaded once

    def test_three_real_decks_play_their_own_cards(self):
        lib, cmdrs = anowon()
        P = with_pods()
        logs = playtest.run(list(lib), list(cmdrs), P, "A", n=12)
        names = {d["name"] for d in pods()}
        own = {d["name"]: {s.name for s in d["lib"]} | {c.name for c in d["cmdrs"]} for d in pods()}
        mine = {s.name for s in lib} | {c.name for c in cmdrs}
        theirs = 0
        for g in logs:
            self.assertEqual(len(g["opponents"]), 3)
            self.assertEqual(len(set(g["opponents"])), 3)
            self.assertTrue(set(g["opponents"]) <= names)
            for r in g["turns"]:
                self.assertEqual(len(r["table"]), 3)
                for o, row in enumerate(r["table"]):
                    for k in ("life", "bodies", "power", "cast"):
                        self.assertIn(k, row)
                    for n in row["cast"]:
                        self.assertIn(n, own[g["opponents"][o]])   # cast from its own list
                        theirs += n not in mine
        self.assertGreater(theirs, 0)

    def test_opponents_hurt_each_other_without_the_mirror(self):
        P = with_pods()
        P.pop("mirror", None)
        lib, _ = compiled([("Mountain", 99)], [], "Krenko, Mob Boss")  # I never deal damage
        logs = [playtest.play(list(lib), [], P, s) for s in range(20)]
        self.assertTrue(any(not mine for g in logs for _, _, mine in g["outs"]))  # an opponent out, not by me
        self.assertEqual([c for g in logs for c in g["ko_causes"]], [])
        self.assertTrue(any(row["life"] < 40 for g in logs for r in g["turns"] for row in r["table"]))
        self.assertTrue(all(cause != "table" for g in logs for _, cause, _ in g["outs"]))  # no mirror: real seats

    def test_i_can_die(self):
        P = with_pods()
        lib, _ = compiled([("Mountain", 99)], [], "Krenko, Mob Boss")
        logs = [playtest.play(list(lib), [], P, s) for s in range(30)]
        died = [g for g in logs if g["died"] is not None]
        self.assertGreater(len(died), 20)  # a deck of lands against three precons
        self.assertIs(P["pace"]["wotc"]["death_in_window_counts"], True)  # the user's literal reading (2026-10-20)
        for g in died:
            self.assertEqual(g["end"], g["died"])   # the turn I died is the game's end for the pace rule
            self.assertEqual(g["on_pace"], 9 <= g["died"] <= 15)  # inside the window (turn 9 counts): on pace
            self.assertFalse(g["too_fast"])         # dying early is a loss, not a fast win
            self.assertEqual(g["turns"][-1]["t"], g["died"])  # my log stops where I went out
        s = playtest.summarize(logs)
        self.assertEqual(s["mean_end"], 21.0)       # the measures count a game the deck didn't win at the cap
        self.assertEqual(s["cleared_share"], 0.0)   # a deck of lands never clears the table
        self.assertGreater(s["died_share"], 0.6)
        self.assertEqual(s["died_median"], statistics.median(g["died"] for g in died))
        P2 = with_pods()
        P2["pace"]["wotc"]["death_in_window_counts"] = False  # Task 4c's reading, by the data flag
        g = playtest.play(list(lib), [], P2, died[0]["seed"])
        self.assertIsNone(g["end"])
        self.assertFalse(g["on_pace"])

    def test_a_deck_that_wins_does_not_die(self):
        lib, cmdrs = anowon()
        logs = playtest.run(list(lib), list(cmdrs), with_pods(), "A", n=40)
        won = [g for g in logs if g["died"] is None and g["end"] is not None]
        self.assertTrue(won)
        for g in won:
            self.assertEqual(len(g["outs"]), 3)
            self.assertEqual(g["game_end"], g["end"])

    def test_play_out_measures_the_whole_game(self):
        P = with_pods(play_out=True)
        lib, _ = compiled([("Mountain", 99)], [], "Krenko, Mob Boss")
        logs = [playtest.play(list(lib), [], P, s) for s in range(12)]
        for g in logs:
            if g["died"] is not None and g["game_end"] is not None:
                self.assertGreaterEqual(g["game_end"], g["died"])
                self.assertIn(g["game_end_cause"], ("combat", "drain", "burn", "commander", "poison", "mill",
                                                    "decked"))
        self.assertTrue(any(g["game_end"] is not None and g["game_end"] > g["died"] for g in logs
                            if g["died"] is not None))

    def test_same_seed_same_pod_same_game(self):
        lib, cmdrs = anowon()
        P = with_pods()
        a, b = playtest.play(list(lib), list(cmdrs), P, 7), playtest.play(list(lib), list(cmdrs), P, 7)
        self.assertEqual(a, b)
        self.assertEqual(a["opponents"], b["opponents"])
        self.assertNotEqual(playtest.play(list(lib), list(cmdrs), P, 1)["opponents"],
                            playtest.play(list(lib), list(cmdrs), P, 2)["opponents"])

    def test_a_pod_never_holds_my_own_commander(self):
        d = pods()[0]
        P = with_pods()
        for seed in range(10):
            g = playtest.play(list(d["lib"]), list(d["cmdrs"]), P, seed)
            self.assertNotIn(d["name"], g["opponents"])

    def test_an_explicit_pod_is_used_as_given(self):
        lib, cmdrs = anowon()
        pod = [(d["lib"], d["cmdrs"]) for d in pods()[:3]]
        g = playtest.play(list(lib), list(cmdrs), simcards.params(), 3, pod=pod)
        self.assertEqual(g["opponents"], [" + ".join(c.name for c in d["cmdrs"]) for d in pods()[:3]])

    def test_the_rate_model_still_runs_without_pods(self):
        lib, cmdrs = anowon()
        P = params(kappa=1.0)
        P["pod_source"] = None
        g = playtest.play(list(lib), list(cmdrs), P, 3)
        self.assertIsNone(g["opponents"])
        self.assertTrue(all(row["cast"] == [] for r in g["turns"] for row in r["table"]))
        s = playtest.summarize(games(lib, cmdrs, P, 100))
        self.assertGreater(s["received_per_game"]["removal"], 0.3)

    def test_kappa_zero_aims_no_removal_at_me(self):
        lib, cmdrs = anowon()
        none = playtest.summarize(playtest.run(list(lib), list(cmdrs), with_pods(kappa=0.0), "A", n=60))
        some = playtest.summarize(playtest.run(list(lib), list(cmdrs), with_pods(kappa=1.0), "A", n=60))
        self.assertEqual(none["received_per_game"]["removal"], 0.0)
        self.assertGreater(some["received_per_game"]["removal"], 0.0)

    def test_three_hundred_games_with_pods_in_under_2_5_seconds(self):
        lib, cmdrs = anowon()
        P = with_pods()
        playtest.play(list(lib), list(cmdrs), P, 0)  # warm the plans
        c0 = time.process_time()
        playtest.run(list(lib), list(cmdrs), P, "A")
        self.assertLess(time.process_time() - c0, 2.5)


if __name__ == "__main__":
    unittest.main()


# ---------------------------------------------------------------------------------------------------- Forge reader slice
def fake(name, abilities, perm=True, creature=False, power=0, tough=0, ctypes=None, types=()):
    """A hand-built Sim (a permanent by default) for one engine rule at a time."""
    s = simcards._blank(name)
    s.perm, s.creature, s.power, s.tough = perm, creature, power, tough
    s.ctypes = frozenset(ctypes or ({"creature"} if creature else {"enchantment"}))
    s.types = frozenset(types)
    s.abilities = tuple(abilities)
    s.quality = "parsed"
    return s


def table_of(*sims, P=None):
    """A goldfish table whose library is the given Sims, the first one castable with put()."""
    lib = list(sims) + [fake("Blank %d" % i, [], perm=False) for i in range(5)]
    g = table(lib, P=P)
    return g


A = simcards.Ability
E = frozenset()


class Conditions(unittest.TestCase):
    """The condition evaluator (spec 2026-10-21 section 7.8 / 10.5): an ability with extra["if"] happens only when
    its condition holds; the engine checks the count, the turn, this turn's casts and entries, its own counters."""

    def test_a_count_condition_gates_a_trigger(self):
        g = table_of(fake("Rally", [A("begin_combat", E, "draw", 1, {"if": ("count", frozenset({"human"}), "GE", 2)})]))
        g.lib = [g.plans[-1]] * 5
        put(g, "Rally")
        stack(g, 1, "Human", 2, 2)
        g._fire_simple("begin_combat")
        self.assertEqual(len(g.hand), 0)
        stack(g, 1, "Human", 2, 2)
        g._fire_simple("begin_combat")
        self.assertEqual(len(g.hand), 1)

    def test_my_turn_gates_a_static(self):
        g = table_of(fake("Banner", [A("static", E, "anthem", 2, {"t": 0, "scope": E, "other": False, "if": ("my_turn",)})]))
        put(g, "Banner")
        b = stack(g, 1, "Soldier", 1, 1)
        g.mine = True
        g.dirty = True
        g._fresh()
        self.assertEqual(b.p, 3)
        g.mine = False
        g.dirty = True
        g._fresh()
        self.assertEqual(b.p, 1)

    def test_cast_this_turn_counts_spells(self):
        g = table_of(fake("Spark", [A("end", E, "draw", 1, {"if": ("cast", E, "GE", 3)})]),
                     fake("Bolt A", [], perm=False), fake("Bolt B", [], perm=False))
        g.lib = [g.plans[-1]] * 5
        put(g, "Spark")  # cast: the first spell this turn
        put(g, "Bolt A")
        g._fire_simple("end")
        self.assertEqual(len(g.hand), 0)
        put(g, "Bolt B")
        g._fire_simple("end")
        self.assertEqual(len(g.hand), 1)
        g._new_round()
        g._my_turn(True)  # a new turn: the count starts over
        self.assertFalse(any(p.name.startswith(("Spark", "Bolt")) for p in g.cast_turn))

    def test_entered_this_turn(self):
        g = table_of(fake("Herald", [A("begin_combat", E, "draw", 1, {"if": ("entered", frozenset({"human"}), "GE", 1)})]))
        g.lib = [g.plans[-1]] * 5
        put(g, "Herald")
        g._fire_simple("begin_combat")
        self.assertEqual(len(g.hand), 0)
        stack(g, 1, "Human", 2, 2)
        g._fire_simple("begin_combat")
        self.assertEqual(len(g.hand), 1)

    def test_an_opponents_life_lost_this_turn(self):
        g = table_of(fake("Davros", [A("end", E, "draw", 1, {"if": ("opp_lost", "GE", 3)})]))
        g.lib = [g.plans[-1]] * 5
        put(g, "Davros")
        g._fire_simple("end")
        self.assertEqual(len(g.hand), 0)
        g.opps[0].hurt(3, 1, g.k)
        g._fire_simple("end")
        self.assertEqual(len(g.hand), 1)

    def test_an_unknown_condition_falls_back_to_the_coin(self):
        P = params(kappa=0.0, mirror=[0] * 21, opponents={"creature_per99": 0})
        P["engine"]["cond_p"] = 0.0
        g = table_of(fake("Odd", [A("end", E, "draw", 1, {"if": ("nothing_the_engine_knows",)})]), P=P)
        g.lib = [g.plans[-1]] * 5
        put(g, "Odd")
        g._fire_simple("end")
        self.assertEqual(len(g.hand), 0)

    def test_the_spells_own_power(self):
        g = table_of(fake("Eshki", [A("cast", frozenset({"creature"}), "draw", 1, {"whose": "mine", "if": ("stat_it", "power", "GE", 4)})]),
                     fake("Bear", [], creature=True, power=2, tough=2), fake("Ogre", [], creature=True, power=4, tough=4))
        g.lib = [g.plans[-1]] * 5
        put(g, "Eshki")
        put(g, "Bear")
        self.assertEqual(len(g.hand), 0)
        put(g, "Ogre")
        self.assertEqual(len(g.hand), 1)


class OtherCounters(unittest.TestCase):
    def test_charge_counters_live_on_the_permanent(self):
        g = table_of(fake("Station", [A("etb", E, "counters", 2, {"scope": "self", "kind": "charge"}),
                                      A("end", E, "drain", ("ctr", "charge"), {"who": "each"})]))
        pm = put(g, "Station")
        self.assertEqual(pm.ctrs, {"charge": 2})
        life = g.opps[0].life
        g._fire_simple("end")
        self.assertEqual(g.opps[0].life, life - 2)

    def test_time_counters_on_a_body_size_it(self):
        g = table_of(fake("Rose", [A("self_attack", E, "counters", 1, {"scope": "self", "kind": "time"}),
                                   A("static", E, "anthem", ("ctr", "time"), {"t": ("ctr", "time"), "scope": "self", "other": False})],
                          creature=True, power=2, tough=2))
        b = put(g, "Rose")
        self.assertEqual((b.p, b.t), (2, 2))
        g._run(b.plan.when["self_attack"][0], b, body=b)
        g._fresh()
        self.assertEqual((b.ctrs, b.p, b.t), ({"time": 1}, 3, 3))

    def test_energy_is_a_pool_the_cost_spends(self):
        g = table_of(fake("Li", [A("cast", frozenset({"artifact"}), "energy", 1, {"whose": "mine"}),
                                 A("act", E, "draw", 1, {"cost": {"tap": True, "generic": 0, "pips": {}, "x": False, "sac": False,
                                                                  "other": False, "loyalty": None, "energy": 3}})],
                          creature=True, power=2, tough=3),
                     fake("Rock", [], ctypes={"artifact"}))
        g.lib = [g.plans[-1]] * 5
        b = put(g, "Li")
        put(g, "Rock")
        self.assertEqual(g.energy, 1)
        g.energy = 3
        b.sick = False
        self.assertTrue(g._activate_one(b, b.plan.acts[0]))
        self.assertEqual((g.energy, len(g.hand)), (0, 1))
        self.assertFalse(g._activate_one(b, b.plan.acts[0]))  # tapped, and no energy left

    def test_stat_amounts_read_the_body(self):
        g = table_of(fake("Big", [A("self_attack", E, "drain", ("stat", "power", "self"), {"who": "each"})],
                          creature=True, power=5, tough=5))
        b = put(g, "Big")
        life = g.opps[0].life
        g._run(b.plan.when["self_attack"][0], b, body=b)
        self.assertEqual(g.opps[0].life, life - 5)


def act_cost(**over):
    c = {"tap": False, "generic": 0, "pips": {}, "x": False, "sac": False, "other": False, "loyalty": None}
    c.update(over)
    return c


class Costs(unittest.TestCase):
    """Sacrifice and other non-mana costs (spec 2026-10-21 s.10.2-10.3): paid from tokens, the land count, energy,
    life and the hand under labelled hypotheses; a cost the seat can't pay skips the effect."""

    def test_a_sacrifice_cost_takes_a_token_first(self):
        g = table_of(fake("Altar", [A("act", E, "draw", 1, {"cost": act_cost(sac_what=(1, E))})]))
        g.lib = [g.plans[-1]] * 5
        pm = put(g, "Altar")
        ogre = stack(g, 1, "Ogre", 3, 3)
        ogre.token = False
        tok = stack(g, 2, "Soldier", 1, 1)
        self.assertTrue(g._activate_one(pm, pm.plan.acts[0]))
        self.assertEqual((tok.n, g.nb, len(g.hand)), (1, 2, 1))
        self.assertIn(ogre, g.bodies)

    def test_a_sacrifice_cost_never_takes_a_card(self):
        g = table_of(fake("Altar", [A("act", E, "draw", 1, {"cost": act_cost(sac_what=(1, E))})]))
        g.lib = [g.plans[-1]] * 5
        pm = put(g, "Altar")
        ogre = stack(g, 1, "Ogre", 3, 3)
        ogre.token = False
        self.assertFalse(g._activate_one(pm, pm.plan.acts[0]))
        self.assertEqual((g.nb, len(g.hand)), (1, 0))

    def test_a_land_sacrifice_keeps_seven(self):
        g = table_of(fake("Yuma", [A("act", E, "draw", 1, {"cost": act_cost(sac_what=(1, frozenset({"land"})))})]))
        g.lib = [g.plans[-1]] * 5
        pm = put(g, "Yuma")
        land = g.plans[-1]
        for _ in range(7):
            g.lands.append([land, False])
        self.assertFalse(g._activate_one(pm, pm.plan.acts[0]))
        g.lands.append([land, False])
        self.assertTrue(g._activate_one(pm, pm.plan.acts[0]))
        self.assertEqual((len(g.lands), len(g.hand)), (7, 1))

    def test_artifact_tokens_pay_an_artifact_sacrifice(self):
        g = table_of(fake("Smith", [A("act", E, "draw", 1, {"cost": act_cost(sac_what=(2, frozenset({"treasure"})))})]))
        g.lib = [g.plans[-1]] * 5
        pm = put(g, "Smith")
        g.treasure = 1
        self.assertFalse(g._activate_one(pm, pm.plan.acts[0]))
        g.treasure = 2
        self.assertTrue(g._activate_one(pm, pm.plan.acts[0]))
        self.assertEqual((g.treasure, len(g.hand)), (0, 1))

    def test_an_unpaid_trigger_cost_skips_the_effect(self):
        g = table_of(fake("Toll", [A("self_attack", E, "draw", 1, {"cost": act_cost(generic=2)})], creature=True, power=2, tough=2))
        g.lib = [g.plans[-1]] * 5
        b = put(g, "Toll")
        g.in_main = g.mine = True
        g.pool = []
        g._run(b.plan.when["self_attack"][0], b, body=b)
        self.assertEqual(len(g.hand), 0)
        g.pool = [(frozenset("R"), None)] * 2
        g._run(b.plan.when["self_attack"][0], b, body=b)
        self.assertEqual((len(g.hand), g.pool), (1, []))

    def test_off_turn_a_trigger_cost_comes_from_held_mana(self):
        g = table_of(fake("Watcher", [A("dies", E, "draw", 1, {"whose": "any", "cost": act_cost(generic=1)})]))
        g.lib = [g.plans[-1]] * 5
        put(g, "Watcher")
        g.in_main = g.mine = False
        g.open = 0
        g._their_event("dies", 1)
        self.assertEqual(len(g.hand), 0)
        g.open = 1
        g._their_event("dies", 1)
        self.assertEqual((len(g.hand), g.open), (1, 0))

    def test_life_and_discard_costs_have_floors(self):
        g = table_of(fake("Pact", [A("act", E, "draw", 1, {"cost": act_cost(life=5)}),
                                   A("act", E, "draw", 2, {"cost": act_cost(discard=1)})]))
        g.lib = [g.plans[-1]] * 9
        pm = put(g, "Pact")
        life, disc = pm.plan.acts
        g.life = 24
        self.assertFalse(g._activate_one(pm, life))  # 19 would be under the floor of 20
        g.life = 25
        self.assertTrue(g._activate_one(pm, life))
        self.assertEqual((g.life, len(g.hand)), (20, 1))
        g.hand = [g.plans[-1]] * 3
        self.assertFalse(g._activate_one(pm, disc))  # 3 cards: under discard_cost_hand_min
        g.hand = [g.plans[-1]] * 4
        self.assertTrue(g._activate_one(pm, disc))
        self.assertEqual(len(g.hand), 5)  # 4 - 1 + 2

    def test_sac_triggers_fire_on_a_sacrifice(self):
        g = table_of(fake("Dina", [A("sac", frozenset({simcards.ONCE}), "draw", 1, {"whose": "mine", "other": False})]),
                     fake("Altar", [A("act", E, "gain", 1, {"cost": act_cost(sac_what=(1, E))})]))
        g.lib = [g.plans[-1]] * 5
        put(g, "Dina")
        pm = put(g, "Altar")
        stack(g, 3, "Soldier", 1, 1)
        g._activate_one(pm, pm.plan.acts[0])
        self.assertEqual(len(g.hand), 1)
        pm.used = False
        g._activate_one(pm, pm.plan.acts[0])
        self.assertEqual(len(g.hand), 1)  # once each turn

    def test_the_new_hypotheses_are_in_the_file(self):
        E_ = simcards.params()["engine"]
        for k in ("food_life_below", "blood_land_floor", "sac_land_keep", "pay_life_floor", "discard_cost_hand_min"):
            self.assertIn(k, E_)
            self.assertIn("_" + k, E_)


class ArtifactTokens(unittest.TestCase):
    """Food, Clue and Blood by count (spec s.10.1), the who of draws and mills, lost life, discards and taps."""

    def test_food_is_cracked_when_low(self):
        g = table_of(fake("Sam", [A("begin_combat", E, "food", 1, {})]))
        put(g, "Sam")
        g._fire_simple("begin_combat")
        self.assertEqual(g.food, 1)
        g.life = 35
        g.pool = [(frozenset("G"), None)] * 2
        g._sinks()
        self.assertEqual((g.food, g.life), (1, 35))
        g.life = 25
        g.pool = [(frozenset("G"), None)] * 2
        g._sinks()
        self.assertEqual((g.food, g.life, g.pool), (0, 28, []))

    def test_sam_reduces_food_to_one_mana(self):
        g = table_of(fake("Sam", [A("static", frozenset({"food"}), "reduce", 1, {"kind": "ability"})]))
        put(g, "Sam")
        g.food, g.life = 1, 20
        g.pool = [(frozenset("G"), None)]
        g._sinks()
        self.assertEqual((g.food, g.life), (0, 23))

    def test_blood_needs_a_dead_land(self):
        g = table_of(fake("Vein", [A("etb", E, "blood", 1, {})]))
        g.lib = [g.plans[-1]] * 5
        put(g, "Vein")
        land = g.plans[-2] if g.plans[-2].land else None
        self.assertEqual(g.blood, 1)
        g.hand = [g.lib[0]]
        g.pool = [(frozenset("B"), None)]
        g._sinks()
        self.assertEqual(g.blood, 1)  # no land in hand
        lands = [p for p in table(compiled([("Swamp", 40)], [], "Krenko, Mob Boss")[0]).plans if p.land]
        g.hand = [lands[0]]
        for _ in range(7):
            g.lands.append([lands[0], False])
        g.pool = [(frozenset("B"), None)]
        g._sinks()
        self.assertEqual((g.blood, len(g.hand)), (0, 1))  # the land went, a card came

    def test_the_opponent_draws_and_i_mill_myself(self):
        g = table_of(fake("Gift", [A("etb", E, "draw", 2, {"who": "opponent"}), A("etb", E, "mill", 3, {"who": "self"})]))
        g.lib = [g.plans[-1]] * 10
        o = g.opps[0]
        before = o.lib_n if hasattr(o, "lib_n") else None
        put(g, "Gift")
        self.assertEqual((len(g.hand), len(g.lib)), (0, 7))

    def test_losing_life_can_kill_me(self):
        g = table_of(fake("Whisper", [A("spell", E, "lose", 5, {})], perm=False))
        g.life = 5
        put(g, "Whisper")
        self.assertEqual(g.life, 0)
        self.assertIsNotNone(g.out)

    def test_a_discard_effect_and_a_tap(self):
        g = table_of(fake("Rack", [A("etb", E, "discard", 1, {})]))
        g.hand = [g.plans[-1]] * 2
        put(g, "Rack")
        self.assertEqual(len(g.hand), 2 - 1)
        g2 = table_of(fake("Freeze", [A("spell", E, "tap", 1, {})], perm=False), P=params(kappa=0.0, blockers=[[5, 5, 0, 5]]))
        opp = g2.opps[0]
        opp.board.append([5, 5, 0, 5, None])
        self.assertEqual(len(opp.units()), 1)
        plan = next(p for p in g2.plans if p.name == "Freeze")
        g2._run(plan.when["spell"][0], plan, opp=opp)
        self.assertEqual(len(opp.units()), 0)
        opp.turn(False)  # its untap step (the rate model may also wear its own board down: check the freeze only)
        self.assertEqual(opp.frozen, [])

    def test_token_counts_see_the_artifact_tokens(self):
        g = table_of(fake("Smith", [A("end", E, "drain", ("count", frozenset({"artifact"})), {"who": "each"})]))
        put(g, "Smith")
        g.treasure, g.food, g.clues = 1, 1, 1
        life = g.opps[0].life
        g._fire_simple("end")
        self.assertEqual(g.opps[0].life, life - 3)
        self.assertEqual(g._count(frozenset({"token"})), 3)
        self.assertEqual(g._count(frozenset({"food"})), 1)


class Impulse(unittest.TestCase):
    """Exile with "may play" (spec 2026-10-21 s.10.6): the card comes to hand with an expiry; cast first while it
    lasts; gone at my end step if unplayed; a land this way is a land drop; without an expiry it is a plain draw."""

    def pricey(self, name, cmc=6, creature=False):
        s = fake(name, [], perm=creature, creature=creature, power=3, tough=3)
        s.cmc = s.generic = cmc
        return s

    def test_an_unplayed_impulse_card_leaves_at_end_step(self):
        g = table_of(fake("Light", [A("etb", E, "draw", 1, {"impulse": True, "until": "turn"})]), self.pricey("Pricey"))
        g.lib = [g.plans[1]] * 3
        g.mine = True
        put(g, "Light")
        self.assertEqual([p.name for p in g.hand], ["Pricey"])
        g._expire_impulse()
        self.assertEqual((g.hand, g.cur["discarded"], g.impulse), ([], 0, {}))

    def test_a_next_turn_impulse_survives_one_end_step(self):
        g = table_of(fake("Light", [A("etb", E, "draw", 1, {"impulse": True, "until": "next_turn"})]), self.pricey("Pricey"))
        g.lib = [g.plans[1]] * 3
        g.mine = True
        put(g, "Light")
        g._expire_impulse()
        self.assertEqual(len(g.hand), 1)
        g.t += 1
        g._expire_impulse()
        self.assertEqual(len(g.hand), 0)

    def test_a_plain_impulse_or_forever_is_a_draw(self):
        g = table_of(fake("Dig", [A("etb", E, "draw", 1, {"impulse": True})]),
                     fake("Forever", [A("etb", E, "draw", 1, {"impulse": True, "until": "ever"})]), self.pricey("Pricey"))
        g.lib = [g.plans[2]] * 4
        g.mine = True
        put(g, "Dig")
        put(g, "Forever")
        g.t += 5
        g._expire_impulse()
        self.assertEqual(len(g.hand), 2)

    def test_an_impulse_card_is_cast_before_a_cheaper_card_of_its_class(self):
        g = table_of(self.pricey("Bear", 2, creature=True), self.pricey("Ogre", 3, creature=True))
        bear, ogre = g.plans[0], g.plans[1]
        g.hand = [bear, ogre]
        g.impulse[id(ogre)] = g.t
        g.mine = g.in_main = True
        g.pool = [(frozenset("R"), None)] * 3
        self.assertTrue(g._cast_one(True, False))
        self.assertEqual(([b.name for b in g.bodies], [p.name for p in g.hand]), (["Ogre"], ["Bear"]))

    def test_an_impulse_land_is_a_land_drop(self):
        lib, _ = compiled([("Swamp", 40)], [], "Krenko, Mob Boss")
        g = table(lib)
        swamp = g.plans[0]
        g.hand = [swamp]
        g.impulse[id(swamp)] = g.t
        g.drops = 1
        g._land_drop()
        self.assertEqual((len(g.lands), g.hand), (1, []))

    def test_an_off_turn_this_turn_card_is_gone_at_once(self):
        g = table_of(fake("Watcher", [A("dies", E, "draw", 1, {"whose": "any", "impulse": True, "until": "turn"})]), self.pricey("Pricey"))
        g.lib = [g.plans[1]] * 3
        put(g, "Watcher")
        g.mine = g.in_main = False
        g._their_event("dies", 1)
        self.assertEqual(g.hand, [])  # exiled on another seat's turn: never castable here


class Graveyard(unittest.TestCase):
    """The graveyard (spec 2026-10-21 slice 2, s.4): cards that die, are milled, discarded or resolve land there;
    return effects bring them back; to_grave and leaves_grave triggers; graveyard counts and conditions."""

    def creature(self, name, p, cmc=None):
        s = fake(name, [], creature=True, power=p, tough=p)
        s.cmc = cmc if cmc is not None else p
        return s

    def test_dead_cards_milled_and_discarded_land_in_the_graveyard(self):
        g = table_of(self.creature("Bear", 2))
        g.lib = [g.plans[-1]] * 5
        b = put(g, "Bear")
        g._kill(b)
        self.assertEqual([p.name for p in g.grave], ["Bear"])
        g.mill(3, g.k)
        g.hand = [g.plans[-1]]
        g._discard(1)
        self.assertEqual(len(g.grave), 5)
        tok = stack(g, 2, "Soldier", 1, 1)
        g._kill(tok)
        self.assertEqual(len(g.grave), 5)  # tokens vanish

    def test_the_commander_never_goes_to_the_graveyard(self):
        lib, cmdrs = compiled([("Mountain", 38)], [("Raging Goblin", 61)], "Krenko, Mob Boss")
        g = table(lib, cmdrs)
        g._cast(g.cplans[0], 0, 0)
        krenko = next(b for b in g.bodies if b.cmdr == 0)
        g._kill(krenko)
        self.assertEqual((g.grave, g.zone[0]), ([], True))

    def test_a_spell_goes_to_the_graveyard_after_resolving(self):
        g = table_of(fake("Bolt", [A("spell", E, "drain", 1, {"who": "one"})], perm=False))
        put(g, "Bolt")
        self.assertEqual([p.name for p in g.grave], ["Bolt"])

    def test_return_to_battlefield_picks_the_biggest_creature(self):
        g = table_of(fake("Raise", [A("spell", E, "return", 1, {"what": E, "to": "battlefield"})], perm=False),
                     self.creature("Bear", 2), self.creature("Ogre", 4))
        bear, ogre = g.plans[1], g.plans[2]
        g.grave = [bear, ogre]
        put(g, "Raise")
        creatures = lambda: [p.name for p in g.grave if p.creature]  # noqa: E731  (the spell itself lands there too)
        self.assertEqual(([b.name for b in g.bodies], creatures()), (["Ogre"], ["Bear"]))
        self.assertTrue(g.bodies[0].sick)
        put(g, "Raise")  # a returned card left the graveyard: the second return finds the Bear
        self.assertEqual((sorted(b.name for b in g.bodies), creatures()), (["Bear", "Ogre"], []))
        put(g, "Raise")  # nothing left: nothing happens
        self.assertEqual(len(g.bodies), 2)

    def test_return_to_hand_picks_by_mana_value(self):
        g = table_of(fake("Regrow", [A("spell", E, "return", 1, {"what": E, "to": "hand"})], perm=False),
                     self.creature("Bear", 2), self.creature("Ogre", 4))
        g.grave = [g.plans[1], g.plans[2]]
        put(g, "Regrow")
        self.assertEqual(([p.name for p in g.hand], [p.name for p in g.grave]), (["Ogre"], ["Bear", "Regrow"]))

    def test_a_land_return_enters_tapped_without_using_the_drop(self):
        lib, _ = compiled([("Swamp", 40)], [], "Krenko, Mob Boss")
        g = table(lib)
        swamp = g.plans[0]
        g.grave = [swamp]
        g.drops = 1
        a = A("self_attack", E, "return", 1, {"what": frozenset({"land"}), "to": "battlefield", "tapped": True})
        g._run(a, playtest._Perm(g.plans[0]), body=None)
        self.assertEqual((len(g.lands), g.lands[0][1], g.drops, g.grave), (1, True, 1, []))

    def test_to_grave_and_leaves_grave_triggers(self):
        g = table_of(fake("Konrad", [A("to_grave", E, "drain", 1, {"who": "each", "from": "not_battlefield"})]),
                     fake("Teval", [A("leaves_grave", E, "draw", 1, {"batch": True})]),
                     fake("Raise", [A("spell", E, "return", 2, {"what": E, "to": "battlefield"})], perm=False),
                     self.creature("Bear", 2), self.creature("Ogre", 4))
        g.lib = [g.plans[-1]] * 6
        put(g, "Konrad")
        put(g, "Teval")
        life = g.opps[0].life
        g.mill(1, g.k)
        self.assertEqual(g.opps[0].life, life - 1)  # from the library: fires
        b = stack(g, 1, "Bear", 2, 2)
        b.token = False
        b.plan = g.plans[3]
        g._kill(b)
        self.assertEqual(g.opps[0].life, life - 1)  # from the battlefield: not for this trigger
        g.grave = [g.plans[3], g.plans[4]]
        put(g, "Raise")  # two cards leave at once: one draw
        self.assertEqual(len(g.hand), 1)

    def test_grave_counts_and_threshold(self):
        g = table_of(fake("Ghoul", [A("end", E, "drain", ("grave", E), {"who": "each"}),
                                    A("upkeep", E, "draw", 1, {"if": ("grave", E, "GE", 7)})]),
                     self.creature("Bear", 2))
        g.lib = [g.plans[-1]] * 10
        put(g, "Ghoul")
        g.grave = [g.plans[1]] * 3
        life = g.opps[0].life
        g._fire_simple("end")
        self.assertEqual(g.opps[0].life, life - 3)
        g._fire_simple("upkeep")
        self.assertEqual(len(g.hand), 0)
        g.grave = [g.plans[1]] * 7
        g._fire_simple("upkeep")
        self.assertEqual(len(g.hand), 1)
        self.assertTrue(g._holds(("grave_types", "GE", 1), None, None))
        self.assertFalse(g._holds(("grave_types", "GE", 2), None, None))

    def test_a_return_spell_waits_for_a_target(self):
        g = table_of(fake("Raise", [A("spell", E, "return", 1, {"what": E, "to": "battlefield"})], perm=False),
                     self.creature("Ogre", 4))
        raise_ = g.plans[0]
        g.hand = [raise_]
        g.mine = g.in_main = True
        g.pool = [(frozenset("B"), None)] * 3
        self.assertFalse(g._cast_one(True, False))
        g.grave = [g.plans[1]]
        self.assertTrue(g._cast_one(True, False))
        self.assertEqual([b.name for b in g.bodies], ["Ogre"])


class AttackersTap(unittest.TestCase):
    """H10 (slice 2, spec s.6): attackers tap and a tapped creature can't block; H10b: blockers stay home when an
    opponent's crack-back would be lethal."""

    def seat(self, life, reserve=True):
        P = params(kappa=0.0, mirror=[0] * 21, opponents={"creature_per99": 0})
        P["engine"] = dict(P["engine"], reserve_when_lethal=reserve)
        g = table_of(fake("Ogre A", [], creature=True, power=4, tough=4), fake("Ogre B", [], creature=True, power=4, tough=4), P=P)
        g.life = life
        a, b = put(g, "Ogre A"), put(g, "Ogre B")
        a.sick = b.sick = False
        g.opps[0].board += [[5, 5, 0, 5, None], [3, 3, 0, 3, None]]  # an 8-power crack-back
        g.mine = g.in_main = True
        return g, a, b

    def test_tapped_attackers_do_not_block(self):
        g, a, b = self.seat(20)
        g._combat()
        self.assertTrue(a.tapped and b.tapped)
        self.assertEqual(g.units(), [])
        a.tapped = b.tapped = False
        self.assertEqual(len(g.units()), 2)

    def test_blockers_stay_home_when_the_crack_back_is_lethal(self):
        g, a, b = self.seat(6)
        g._combat()
        self.assertEqual(sum(1 for x in (a, b) if x.tapped), 1)  # one 4/4 stays home: 8 - 5 = 3 < 6

    def test_everything_attacks_when_safe(self):
        g, a, b = self.seat(20)
        g._combat()
        self.assertTrue(a.tapped and b.tapped)

    def test_the_flag_off_restores_the_old_rule(self):
        g, a, b = self.seat(6, reserve=False)
        g._combat()
        self.assertTrue(a.tapped and b.tapped)

    def test_a_lethal_target_does_not_hold_blockers_home(self):
        g, a, b = self.seat(6)
        o = g._target()
        o.life = 8  # both Ogres kill it: its crack-back doesn't count
        for v in g.opps:
            if v is not o:
                v.board = []
        o.board = [[5, 5, 0, 5, None], [3, 3, 0, 3, None]]
        g._combat()
        self.assertTrue(a.tapped and b.tapped)

    def test_vigilance_bodies_count_as_blockers_and_attack(self):
        g, a, b = self.seat(6)
        a.kw0 |= simcards.VIGILANCE
        g._fresh()
        g._combat()
        self.assertTrue(b.tapped)  # the vigilant Ogre stays a blocker: 8 - 5 = 3 < 6, so the other attacks too
        self.assertFalse(a.tapped)
