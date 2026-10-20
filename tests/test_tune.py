"""pcb.tune: a WotC deck tuned to bracket 3 or 4 by ordered, explained swaps. Offline: the tests pass the pool."""
import copy
import unittest
from unittest import mock

from pcb import builder, roles, rules, tune, web
from tests import helpers

ANOWON = "Anowon, the Ruin Thief"


def setup(gc=True):
    r = helpers.precon(ANOWON)
    st = copy.deepcopy(helpers.precon_state(ANOWON))
    pool = list(r["pool"])
    if gc:  # the bracket-2 pool has no Game Changers; a bracket-3 pool would
        for n, s in (("Notion Thief", 9.0), ("Opposition Agent", 8.5), ("Narset, Parter of Veils", 8.0)):  # under $25
            c = helpers.card(n)
            pool.append({"name": c["name"], "card": c, "score": s, "primary": roles.primary_role(helpers.cdb().roles(c)),
                         "roles": helpers.cdb().roles(c), "why": ["test"], "staple_rate": 0, "bracket_incl": 0.3})
        pool.sort(key=lambda e: -e["score"])
    return st, pool


def run(st, pool, bracket=3, **kw):
    return tune.tune(helpers.cdb(), helpers.model(), st["info"], st["deck"], bracket, 25.0, pool=pool, **kw)


class Lands(unittest.TestCase):
    def test_only_a_land_that_always_enters_tapped(self):
        self.assertTrue(tune.always_tapped(helpers.card("Dimir Guildgate")))
        for n in ("Hive of the Eye Tyrant", "Castle Locthwain", "Watery Grave"):  # sometimes tapped, or by choice
            self.assertFalse(tune.always_tapped(helpers.card(n)), n)

    def test_a_better_land_still_makes_the_colors_the_cut_one_did(self):
        gate = helpers.card("Dimir Guildgate")
        self.assertTrue(tune.land_fits(gate, helpers.card("Watery Grave"), "UB"))
        self.assertFalse(tune.land_fits(gate, helpers.card("Treasure Vault"), "UB"))
        self.assertFalse(tune.land_fits(gate, helpers.card("Castle Locthwain"), "UB"))  # one color for two
        self.assertFalse(tune.land_fits(helpers.card("Temple of Malice"), helpers.card("Command Tower"), "B"))
        self.assertFalse(tune.land_fits(helpers.card("Dimir Guildgate"), helpers.card("Command Tower"), ""))  # colorless


class Profiles(unittest.TestCase):
    def test_profiles_are_data(self):
        p = rules.profile("b3")
        self.assertEqual((p["bracket"], p["ranges"]["lands"]), (3, [35, 37]))
        self.assertIn("inferred", p["source"])
        self.assertIsNone(rules.profile("wotc")["ranges"])  # WotC mode keeps the measured precon ranges

    def test_the_comparison_uses_a_tuned_profile_with_avg_mana_value(self):
        st, _ = setup()
        b3 = rules.profile("b3")
        rows = {r["metric"]: r for r in builder.validate(helpers.cdb(), helpers.model(), st["info"], st["skel"],
                                                         st["deck"], 3, profile=b3)["comparison"]}
        wotc = {r["metric"]: r for r in builder.validate(helpers.cdb(), helpers.model(), st["info"], st["skel"],
                                                         st["deck"], 3)["comparison"]}
        self.assertEqual(rows["Lands"]["precon_range"], b3["ranges"]["lands"])
        self.assertEqual(rows["Board wipes"]["precon_range"], b3["ranges"]["wipe"])
        self.assertEqual(rows["Avg mana value"]["precon_range"], b3["avg_mv"])
        self.assertTrue(rows["Lands"]["tuned"] and not wotc["Lands"].get("tuned"))
        self.assertEqual(rows["Creatures"], wotc["Creatures"])  # no tuned creature count: WotC's stays
        self.assertNotIn("web_weight", rules.profile("wotc"))  # WotC mode's web weight is builder.WEIGHTS["web"]

    def test_a_profile_changes_the_ranges_the_rules_check(self):
        self.assertEqual(rules.ranges(helpers.model())["lands"][:2], (37, 38))
        self.assertEqual(rules.ranges(helpers.model(), rules.profile("b4"))["lands"][:2], (31, 34))


class Tune(unittest.TestCase):
    def test_swaps_come_in_stage_order_with_a_reason_each(self):
        st, pool = setup()
        deck, swaps, warnings = run(st, pool)
        stages = [s["stage"] for s in swaps]
        self.assertEqual(stages, sorted(stages))
        self.assertTrue({1, 2, 3, 4} & set(stages))
        self.assertTrue(all(s["why"] and s["stage_name"] for s in swaps))
        before = {e["name"] for e in st["deck"]}
        for s in swaps:
            if s["cut"]:
                self.assertIn(s["cut"], before | {x["add"] for x in swaps}, s)

    def test_the_result_is_legal_and_inside_the_tuned_profile(self):
        st, pool = setup()
        deck, swaps, warnings = run(st, pool)
        self.assertEqual(rules.total(st["info"], deck), 100)
        names = [e["name"] for e in deck if not rules.is_basic(e["card"])]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(rules.check(helpers.cdb(), helpers.model(), st["info"], deck, 3, profile=rules.profile("b3")),
                         warnings)
        self.assertNotIn("lands", {w["rule"] for w in warnings})
        lo, hi = rules.profile("b3")["ranges"]["lands"]
        self.assertTrue(lo <= rules.counts(helpers.cdb(), deck)["lands"] <= hi)

    def test_stage_two_keeps_each_role(self):
        st, pool = setup()
        _, swaps, _ = run(st, pool)
        cdb = helpers.cdb()
        for s in (s for s in swaps if s["stage"] == 2):
            self.assertEqual(rules.primary(cdb, helpers.card(s["cut"])), rules.primary(cdb, helpers.card(s["add"])), s)

    def test_game_changers_only_up_to_the_bracket(self):
        st, pool = setup()
        deck, swaps, _ = run(st, pool, 3)
        gcs = [e["name"] for e in deck if e["card"].get("game_changer")]
        self.assertTrue(1 <= len(gcs) <= 3, gcs)
        self.assertTrue(all(s["stage"] == 4 for s in swaps if helpers.card(s["add"]).get("game_changer")))

    def test_the_players_cards_stay(self):
        st, pool = setup()
        theme = [e for e in st["deck"] if e["slot"] == "synergy"]
        theme[0]["pet"] = True
        theme[1]["tag"] = "pick"
        deck, swaps, _ = run(st, pool)
        names = {e["name"] for e in deck}
        self.assertTrue({theme[0]["name"], theme[1]["name"]} <= names)

    def test_tune_never_cuts_playtest_adds(self):
        st, pool = setup()
        theme = [e for e in st["deck"] if e["slot"] == "synergy"]
        theme[0].update(tag="playtest", playtest_round=1, score=0.0)  # the weakest theme card, by score
        deck, swaps, _ = run(st, pool)
        self.assertIn(theme[0]["name"], {e["name"] for e in deck})
        self.assertNotIn(theme[0]["name"], {s["cut"] for s in swaps})

    def test_the_engine_stage_never_thins_the_web_or_moves_a_count(self):
        st, pool = setup()
        deck, swaps, _ = run(st, pool)
        cdb = helpers.cdb()
        for s in (s for s in swaps if s["stage"] == 3):
            self.assertNotIn(rules.primary(cdb, helpers.card(s["cut"])), rules.RANGED, s)
        only3 = dict(rules.profile("b3"), swaps={"1": 0, "2": 0, "3": 4, "4": 0})
        with mock.patch.object(rules, "profile", lambda key: only3):
            alone, swaps3, _ = run(*setup())
        self.assertTrue([s for s in swaps3 if s["stage"] == 3])
        before = web.metrics(cdb, st["deck"], st["info"])["connected_share"]
        self.assertGreaterEqual(web.metrics(cdb, alone, st["info"])["connected_share"], before)

    def test_the_count_fix_never_undoes_a_stage_swap(self):
        for bracket in (3, 4):
            st, pool = setup()
            deck, swaps, _ = run(st, pool, bracket)
            names = {e["name"] for e in deck}
            for s in (s for s in swaps if s["stage"] < 5):
                self.assertIn(s["add"], names, (bracket, s))
                if not rules.is_basic(helpers.card(s["cut"])):
                    self.assertNotIn(s["cut"], names, (bracket, s))

    def test_cards_the_player_cut_by_hand_never_come_back(self):
        added = [s["add"] for s in run(*setup())[1] if s["stage"] < 5]
        self.assertGreater(len(added), 1)
        st, pool = setup()
        theme = [e for e in st["deck"] if e["slot"] == "synergy"]
        theme[0].update(tag="pick", replaced=added[0])
        theme[1]["cut_by_hand"] = added[1:]
        deck, _, _ = run(st, pool)
        self.assertFalse(set(added) & {e["name"] for e in deck})

    def test_the_callers_protected_cards_stay(self):
        cut = [s["cut"] for s in run(*setup())[1] if s["stage"] in (2, 3, 4)]
        self.assertTrue(cut)
        st, pool = setup()
        deck, swaps, _ = run(st, pool, keep=set(cut))  # Design mode passes its concept cards
        self.assertTrue(set(cut) <= {e["name"] for e in deck})

    def test_bracket_four_has_no_game_changer_limit(self):
        _, swaps, _ = run(*setup(), 4)
        gc = [s for s in swaps if s["stage"] == 4]
        self.assertTrue(gc)
        self.assertTrue(all("no limit" in s["why"] and "99" not in s["why"] for s in gc), gc)

    def test_bracket_two_is_refused(self):
        st, pool = setup()
        with self.assertRaises(ValueError):
            run(st, pool, 2)


if __name__ == "__main__":
    unittest.main()
