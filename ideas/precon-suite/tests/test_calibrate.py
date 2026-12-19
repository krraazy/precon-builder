"""pcb.wotcdecks and scripts/calibrate_playtest.py: WotC's modern precons loaded offline as decks the simulator plays,
the opponents' blocker table, and the calibration's model file. Offline: the card DB only; every game is seeded."""
import collections
import contextlib
import functools
import importlib.util
import io
import json
import os
import random
import tempfile
import unittest
from unittest import mock

from pcb import db, diagnose, engine, playtest, revisions, simcards, web, wotcdecks
from pcb.simcards import FLYING, MENACE, TRAMPLE, UNBLOCKABLE
from tests import helpers

_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "calibrate_playtest.py")
_spec = importlib.util.spec_from_file_location("calibrate_playtest", _path)
calibrate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(calibrate)

MODEL_KEYS = ("version", "parser_version", "date", "source", "kappa", "noncreature_removal_share", "reference", "checks",
              "calibrated", "certified", "excluded")


def _no_network(*a, **k):
    raise AssertionError("the calibration must stay offline")


@functools.lru_cache(maxsize=None)
def decks():
    con = db.connect()
    try:
        with mock.patch("urllib.request.urlopen", _no_network):
            return wotcdecks.load(helpers.cdb(), con)
    finally:
        con.close()


class Load(unittest.TestCase):
    def test_seventy_five_modern_precons_of_100_cards(self):
        ds = decks()
        self.assertEqual(len(ds), 75)
        for d in ds:
            cmdrs = [c for c in (d["info"]["card"], d["info"]["partner"]) if c]
            self.assertEqual(len(cmdrs) + sum(e["qty"] for e in d["deck"]), 100, d["name"])
            self.assertGreaterEqual(d["release_date"], "2023")
        self.assertEqual(len({d["deck_id"] for d in ds}), 75)
        self.assertEqual(sum(1 for d in ds if d["info"]["partner"]), 4)  # the Doctor Who pairs and Frodo + Sam

    def test_offline_info_like_analyze_commander(self):
        d = next(d for d in decks() if d["name"] == "Ahoy Mateys")
        info = d["info"]
        for k in ("card", "partner", "names", "color_identity", "mechanics", "tribe", "themes"):
            self.assertIn(k, info)
        self.assertEqual(info["color_identity"], "UBR")
        self.assertEqual(info["names"], ["Admiral Brass, Unsinkable"])
        self.assertIn("tribal:Pirate", info["mechanics"])  # the commander's text names Pirates
        self.assertIn("mill", info["mechanics"])
        self.assertEqual(info["themes"], [])                # no EDHREC: no themes

    def test_real_basics_and_land_slots(self):
        d = decks()[0]
        basics = [e for e in d["deck"] if "Basic" in (e["card"]["type_line"] or "")]
        self.assertTrue(basics and all(e["card"].get("oracle_id") for e in basics))  # real cards, not builder stubs
        self.assertTrue(any(e["qty"] > 1 for e in basics))
        for e in d["deck"]:
            land = "Land" in (e["card"]["type_line"] or "").split("//")[0]
            self.assertEqual(e["slot"], "land" if land else "synergy")
        self.assertEqual([e["name"] for e in d["deck"]], [e["name"] for e in decks()[0]["deck"]])  # stable order

    def test_the_decks_compile_to_99_positions(self):
        d = decks()[-1]
        lib, cmdrs = simcards.compile_deck(helpers.cdb(), d["deck"], d["info"])
        self.assertEqual(len(lib) + len(cmdrs), 100)

    def test_a_pod_is_seeded_and_never_holds_my_commander(self):
        ds = decks()
        me = ds[5]
        a = wotcdecks.sample_pod(ds, me["info"]["names"], random.Random(3))
        b = wotcdecks.sample_pod(ds, me["info"]["names"], random.Random(3))
        self.assertEqual([d["deck_id"] for d in a], [d["deck_id"] for d in b])
        self.assertEqual(len({d["deck_id"] for d in a}), 3)
        seen = set()
        for seed in range(40):
            pod = wotcdecks.sample_pod(ds, me["info"]["names"], random.Random(seed))
            seen.add(tuple(d["deck_id"] for d in pod))
            for d in pod:
                self.assertFalse(set(d["info"]["names"]) & set(me["info"]["names"]))
        self.assertGreater(len(seen), 20)
        self.assertEqual(wotcdecks.sample_pod(ds, "nobody", random.Random(1), n=2).__len__(), 2)

    def test_pods_compile_the_decks_once(self):
        ps = wotcdecks.pods(helpers.cdb())
        self.assertEqual(len(ps), 75)
        for d in ps:
            self.assertEqual(len(d["lib"]) + len(d["cmdrs"]), 100, d["name"])
            for k in ("name", "deck_id", "info", "deck"):
                self.assertIn(k, d)
        self.assertIs(wotcdecks.pods(helpers.cdb()), ps)


class Opponents(unittest.TestCase):
    def test_blockers_are_wotcs_creatures_as_ints(self):
        rows = wotcdecks.blockers(decks())
        self.assertGreater(len(rows), 1000)  # ~29 creatures in each of 75 decks
        for r in rows:
            self.assertEqual(len(r), 4)
            self.assertTrue(all(isinstance(x, int) for x in r))
            p, t, fly, mv = r
            self.assertIn(fly, (0, 1))
            self.assertGreaterEqual(t, 1)
            self.assertGreaterEqual(mv, 0)
        self.assertTrue(any(r[2] for r in rows) and not all(r[2] for r in rows))
        self.assertEqual(rows, wotcdecks.blockers(decks()))  # the engine samples by index: the order is stable

    def test_flying_is_the_creatures_own_keyword(self):
        info = {"card": helpers.card("Krenko, Mob Boss"), "partner": None}
        deck = [{"name": n, "qty": 1, "slot": "synergy", "card": helpers.card(n)}
                for n in ("Serra Angel", "Delver of Secrets // Insectile Aberration", "Grizzly Bears")]
        rows = wotcdecks.blockers([{"info": info, "deck": deck}])
        self.assertEqual(rows, [[4, 4, 1, 5], [1, 1, 0, 1], [2, 2, 0, 2]])  # Delver flies only once transformed

    def test_noncreature_removal_share(self):
        share = wotcdecks.noncreature_removal_share(helpers.cdb(), decks())
        self.assertGreater(share, 0.05)
        self.assertLess(share, 0.6)


class FitRules(unittest.TestCase):
    """The fit's rules (spec s.11.3-4, revised 2026-10-20): kappa by Playgroup's four-player game-length histogram,
    the length-shape and KO-cause checks, on pure helpers with no games: a broken rule fails here even when a small
    run still writes a well-formed file."""

    def test_buckets_are_playgroups_four_with_unfinished_games_past_14(self):
        b = calibrate.buckets([3, 6, 7, 9, 10, 13, 14, None], cap=21)
        self.assertEqual(b, {"<=6": 25.0, "7-9": 25.0, "10-13": 25.0, ">=14": 25.0})
        self.assertEqual(calibrate.buckets([], cap=21), {"<=6": 0.0, "7-9": 0.0, "10-13": 0.0, ">=14": 0.0})
        self.assertEqual(calibrate.buckets([6, 6, 7], cap=21)["<=6"], 66.7)

    def test_distance_is_the_sum_of_absolute_bucket_differences(self):
        b = {"<=6": 10.0, "7-9": 50.0, "10-13": 30.0, ">=14": 10.0}
        t = {"<=6": 13.2, "7-9": 45.5, "10-13": 35.0, ">=14": 6.3}
        self.assertAlmostEqual(calibrate.distance(b, t), 3.2 + 4.5 + 5.0 + 3.7)
        self.assertEqual(calibrate.distance(t, t), 0.0)

    def test_pick_takes_the_smallest_distance_ties_to_the_larger_kappa(self):
        r = lambda k, d: {"kappa": k, "distance": d}  # noqa: E731
        self.assertEqual(calibrate.pick({0.3: r(0.3, 12.0), 0.8: r(0.8, 9.5), 1.2: r(1.2, 15.0)})["kappa"], 0.8)
        self.assertEqual(calibrate.pick({0.3: r(0.3, 9.5), 0.8: r(0.8, 9.5)})["kappa"], 0.8)
        self.assertEqual(calibrate.pick({0.8: r(0.8, 9.5), 0.3: r(0.3, 9.5)})["kappa"], 0.8)  # whatever the order
        self.assertEqual(calibrate.pick({0.0: r(0.0, 1.0), 1.5: r(1.5, 1.1)})["kappa"], 0.0)  # not the larger

    def test_a_flat_fit_falls_back_to_the_hand_set_kappa(self):
        rows = [{"name": "deck"}]
        P = {"kappa": 1.0, "max_turn": 20, "seeds": {}, "playgroup": calibrate.base_params()["playgroup"]}
        fitted = []

        def at_kappa(rs, P, kappa, n):
            fitted.append(kappa)
            d = 100.0 + {0.5: 0.4, 1.0: 1.2, 1.5: 0.0}.get(kappa, 0.0)  # all within FIT_TOL (2.0) of each other
            return {"kappa": kappa, "distance": d, "buckets": {}, "median": 13, "ko": {}, "per": [{"pass_share": 0.7}],
                    "games": 1}

        with mock.patch.object(calibrate, "at_kappa", at_kappa):
            best, results = calibrate.fit(rows, P, [0.5, 1.0, 1.5], 10, lambda line: None)
        self.assertEqual(best["kappa"], 1.0)      # not 1.5, the grid's closest: the fit can't tell them apart
        self.assertIs(best["flat"], True)
        self.assertEqual(fitted, [0.5, 1.0, 1.5])
        self.assertTrue(calibrate.flat(results))
        results[1.5]["distance"] = 90.0
        self.assertFalse(calibrate.flat(results))
        with mock.patch.object(calibrate, "at_kappa", at_kappa):
            best, _ = calibrate.fit(rows, P, [0.5, 1.5], 10, lambda line: None)  # 1.0 not on the grid: played
        self.assertEqual((best["kappa"], best["flat"]), (1.0, True))

    def test_the_playgroup_target_reads_the_published_histogram_without_round_one_noise(self):
        PG = calibrate.base_params()["playgroup"]["length_buckets"]
        self.assertEqual(list(PG["published"]), ["<=6", "7-9", "10-13", ">=14"])
        self.assertAlmostEqual(sum(PG["published"].values()), 100.0, places=1)  # 15.5 / 44.3 / 34.1 / 6.1
        self.assertAlmostEqual(sum(PG["target"].values()), 100.0, places=1)
        self.assertLess(PG["target"]["<=6"], PG["published"]["<=6"])  # the 2.7% round-1 games taken out
        self.assertEqual(PG["median"], 9)
        self.assertIn("playgroup.gg", PG["source"])
        self.assertEqual(PG["games"], 284950)

    def test_the_length_shape_check(self):
        def ok(le6, median):
            b = {"<=6": le6, "7-9": 40.0, "10-13": 40.0, ">=14": 20.0 - le6}
            return calibrate.length_shape(b, median)["ok"]
        self.assertTrue(ok(8.0, 8)); self.assertTrue(ok(25.0, 10)); self.assertTrue(ok(15.0, 9.0))
        self.assertFalse(ok(7.9, 9)); self.assertFalse(ok(25.1, 9))
        self.assertFalse(ok(15.0, 11)); self.assertFalse(ok(15.0, 7))
        self.assertFalse(ok(15.0, None))

    def test_the_ko_cause_check_holds_combat_and_noncombat_within_10_points(self):
        target = {"combat": 62.6, "noncombat": 24.5, "commander": 9.4, "mill": 2.1, "poison": 1.4}
        rest = {"commander": 9.4, "mill": 2.1, "poison": 1.4}
        self.assertTrue(calibrate.ko_check(dict(rest, combat=72.6, noncombat=14.5), target)["ok"])
        self.assertFalse(calibrate.ko_check(dict(rest, combat=72.7, noncombat=14.5), target)["ok"])
        self.assertFalse(calibrate.ko_check(dict(rest, combat=62.6, noncombat=14.4), target)["ok"])
        self.assertFalse(calibrate.ko_check({}, target)["ok"])  # no game ended
        self.assertEqual(calibrate.ko_check(target, target)["value"], {"combat": 0.0, "noncombat": 0.0})

    def test_ko_shares_come_from_the_game_ending_cause(self):
        logs = ([{"game_end_cause": c} for c in ["combat"] * 5 + ["drain", "burn", "commander", "mill", "poison"]]
                + [{"game_end_cause": None}, {"game_end_cause": "decked"}])  # not ended, or nobody's: left out
        self.assertEqual(calibrate.ko_shares(logs),
                         {"combat": 50.0, "noncombat": 20.0, "commander": 10.0, "mill": 10.0, "poison": 10.0})
        self.assertEqual(calibrate.ko_shares([]), {})

    def test_playgroups_ko_target_renormalises_the_compared_causes(self):
        PG = calibrate.base_params()["playgroup"]["ko_causes"]
        t = calibrate.ko_target(PG)
        self.assertEqual(set(t), {"combat", "noncombat", "commander", "mill", "poison"})  # combo and alt-win left out
        self.assertAlmostEqual(sum(t.values()), 100.0, places=1)
        self.assertAlmostEqual(t["combat"], 100 * 53.3 / 85.2, places=1)

    def holdout(self, ends, fit_buckets, dates=("2023-08-04", "2024-12-31", "2025-01-01", "2026-03-13")):
        rows = [{"name": "deck %d" % i, "release_date": d} for i, d in enumerate(dates)]
        fitted, played = [], []

        def fit(rs, P, grid, n, say):
            fitted.append([x["name"] for x in rs])
            return {"kappa": 0.45, "buckets": fit_buckets, "distance": 1.0}, {}

        def sweep(rs, P, n, base=calibrate.FIT_SEEDS):
            played.append(([x["name"] for x in rs], P["kappa"], P.get("play_out")))
            return [], list(ends), {}

        with mock.patch.object(calibrate, "fit", fit), mock.patch.object(calibrate, "sweep", sweep):
            return calibrate.holdout(rows, {}, None, 10, lambda line: None), fitted, played

    def test_the_holdout_fits_before_2025_and_checks_2025_on_by_bucket(self):
        fit_b = {"<=6": 13.0, "7-9": 45.0, "10-13": 35.0, ">=14": 7.0}
        ends = [5] * 13 + [8] * 45 + [11] * 35 + [15] * 7
        r, fitted, played = self.holdout(ends, fit_b)
        self.assertEqual(fitted, [["deck 0", "deck 1"]])  # released before 2025, 2024-12-31 included
        self.assertEqual(played, [(["deck 2", "deck 3"], 0.45, True)])  # 2025 on, at the refit's kappa, whole games
        self.assertEqual((r["value"], r["ok"], r["kappa"], r["fit_decks"], r["decks"]), (0.0, True, 0.45, 2, 2))
        self.assertEqual(r["max_points"], 8)
        self.assertEqual(r["buckets"], fit_b)

    def test_the_holdout_fails_past_8_points_in_any_bucket(self):
        fit_b = {"<=6": 13.0, "7-9": 45.0, "10-13": 35.0, ">=14": 7.0}
        self.assertIs(self.holdout([5] * 22 + [8] * 36 + [11] * 35 + [15] * 7, fit_b)[0]["ok"], False)  # 9 points
        self.assertIs(self.holdout([5] * 21 + [8] * 37 + [11] * 35 + [15] * 7, fit_b)[0]["ok"], True)   # 8 points

    def test_the_holdout_needs_both_eras(self):
        r, fitted, played = self.holdout([9], {}, dates=("2023-08-04", "2024-02-09"))
        self.assertEqual((r["value"], r["ok"], fitted, played), (None, False, [], []))


class Calibrate(unittest.TestCase):
    def run_main(self, *argv):
        argv = list(argv)
        if "--cert-games" not in argv:
            argv += ["--cert-games", "20"]  # the default 500 is for the real run
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "playtest_model.json")
            with mock.patch("urllib.request.urlopen", _no_network), contextlib.redirect_stdout(io.StringIO()) as s:
                calibrate.main(argv + ["--out", out])
            with open(out, encoding="utf-8") as f:
                return json.load(f), s.getvalue()

    def test_a_small_run_writes_every_key(self):
        m, printed = self.run_main("--decks", "3", "--games", "20", "--histogram", "--grid", "0.5,1.0",
                                   "--ref-games", "40")
        for k in MODEL_KEYS:
            self.assertIn(k, m)
        self.assertEqual(m["parser_version"], simcards.PARSER_VERSION)
        self.assertNotIn("mirror", m)    # spec s.9 (2026-10-20): the mirror and the blocker table went away
        self.assertNotIn("blockers", m)
        self.assertIn(m["kappa"], (0.5, 1.0))
        self.assertEqual(set(m["reference"]["length_buckets"]), {"<=6", "7-9", "10-13", ">=14"})
        self.assertEqual(set(m["reference"]["ko_causes"]), {"combat", "noncombat", "commander", "mill", "poison"})
        self.assertIn("died_share", m["reference"]["decks"][0])
        for k in ("length_shape", "ko_causes", "holdout_buckets"):
            self.assertIn("value", m["checks"][k]); self.assertIn("ok", m["checks"][k])
        self.assertIn("playgroup", m["source"])
        self.assertIn("playgroup.gg", json.dumps(m["source"]["playgroup"]))
        self.assertIn("2026-10-20", json.dumps(m["source"]["playgroup"]))
        self.assertIsInstance(m["source"]["fit"], str)
        self.assertEqual(m["calibration"]["pods"], "WotC's modern precons, drawn per game, never the deck's own commander")
        for k in ("pass_share", "mean_end", "ko1_median"):
            self.assertEqual(set(m["reference"][k]), {"p10", "p25", "p50", "p75", "p90"})
        measures, symptoms = m["reference"]["measures"], m["reference"]["symptoms"]
        for k in ("lands_t4", "bodies_t8", "power_t8", "extra_draws", "blocked"):  # WotC's per-deck medians
            self.assertEqual(set(measures[k]), {"p10", "p25", "p50", "p75", "p90"}, k)
        self.assertEqual(set(symptoms), set(diagnose.KEYS))  # each deck's share of games showing it
        for k, v in symptoms.items():
            self.assertTrue(all(x is None or 0 <= x <= 1 for x in v.values()), k)  # None: no deck it applies to
        self.assertEqual(set(m["certified"]), set(diagnose.KEYS))
        for k, c in m["certified"].items():
            self.assertIn(c["ok"], (True, False), k)
        for k in ("too_much_draw", "out_of_gas", "stranded"):  # spec s.11.6's added changes (2026-10-20)
            self.assertIn("perturbation", m["certified"][k])
            self.assertIn("false_alarm", m["certified"][k])
        self.assertIs(m["certified"]["no_recovery"]["ok"], False)  # no fair change creates it
        self.assertIn("not acted on", m["certified"]["no_recovery"]["note"])
        self.assertIn("certified", printed)
        self.assertIn("as good as 3 in 4 WotC precons", printed)  # the resolved target
        self.assertNotIn("50-70%", printed)
        self.assertEqual(m["checks"]["decks_kept"]["ok"], False)  # 3 decks, not the 50 the check needs
        for c in m["checks"].values():
            self.assertIn("value", c); self.assertIn("ok", c)
        self.assertIs(m["calibrated"], False)
        self.assertTrue(0 < m["noncreature_removal_share"] < 1)
        self.assertIn("kappa", printed)
        self.assertIn("Playgroup", printed)

    def test_decks_under_80_percent_read_stay_out_of_the_fit_and_the_references(self):
        real_compile, real_sweep, real_reference = calibrate.compile_decks, calibrate.sweep, calibrate.reference
        names, played, referenced = {}, set(), set()

        def compile_decks(cdb, ds):
            rows = real_compile(cdb, ds)
            rows[0]["coverage"], rows[1]["coverage"] = 0.80, 0.5  # at the cut is kept, under it is left out
            names.update(at_cut=rows[0]["name"], under=rows[1]["name"])
            return rows

        def sweep(rows, P, n, base=calibrate.FIT_SEEDS):  # the fit, the holdout and the kappa band
            played.update(r["name"] for r in rows)
            return real_sweep(rows, P, n, base)

        def reference(rows, P, n):
            referenced.update(r["name"] for r in rows)
            return real_reference(rows, P, n)

        with mock.patch.object(calibrate, "compile_decks", compile_decks), \
                mock.patch.object(calibrate, "sweep", sweep), mock.patch.object(calibrate, "reference", reference):
            m, printed = self.run_main("--decks", "3", "--games", "10", "--grid", "0.6", "--ref-games", "20")
        under, at_cut = names["under"], names["at_cut"]
        self.assertEqual(m["excluded"], [under])
        self.assertNotIn(under, played)
        self.assertNotIn(under, referenced)
        self.assertNotIn(under, [d["name"] for d in m["reference"]["decks"]])
        self.assertIn(at_cut, played)
        self.assertIn(at_cut, [d["name"] for d in m["reference"]["decks"]])
        self.assertEqual((m["checks"]["decks_kept"]["value"], m["reference"]["decks_n"]), (2, 2))
        self.assertEqual(m["calibration"]["coverage"][under], 0.5)  # still listed with its coverage
        self.assertIn("%s 50%%" % under, printed)

    def test_the_same_run_writes_the_same_numbers(self):
        a, _ = self.run_main("--decks", "2", "--games", "10", "--grid", "0.6", "--ref-games", "20")
        b, _ = self.run_main("--decks", "2", "--games", "10", "--grid", "0.6", "--ref-games", "20")
        self.assertEqual({k: v for k, v in a.items() if k != "date"}, {k: v for k, v in b.items() if k != "date"})

    def test_a_hand_chosen_kappa(self):
        m, _ = self.run_main("--decks", "2", "--games", "10", "--kappa", "0.7", "--ref-games", "20")
        self.assertEqual(m["kappa"], 0.7)
        self.assertTrue(m["source"]["fit"].startswith("user playtests "))
        self.assertEqual(m["checks"]["kappa_fit"]["value"], "hand-set")  # never "fitted" when it wasn't
        self.assertIn("note", m["checks"]["kappa_fit"])

    def test_kappa_is_symmetric_by_default_and_the_shape_checks_are_context(self):
        """2026-10-20: the committed model keeps data/playtest.json's kappa (my seat like any other seat) because the
        whole-table histogram can identify kappa only through the deck under test's own immunity to removal; the
        length-shape and KO-cause comparisons with Playgroup are recorded as context and do not gate calibrated."""
        m, printed = self.run_main("--decks", "2", "--games", "10", "--ref-games", "20")
        self.assertEqual(m["kappa"], calibrate.base_params()["kappa"])
        self.assertIn("by symmetry", m["source"]["fit"])
        self.assertEqual(m["checks"]["kappa_fit"], dict(m["checks"]["kappa_fit"], value="symmetric", ok=True))
        self.assertIn("immune", m["checks"]["kappa_fit"]["note"])
        self.assertIn("nothing to hold out", m["checks"]["holdout_buckets"]["note"])
        self.assertIn("by symmetry", printed)
        for k in ("length_shape", "ko_causes"):
            self.assertIs(m["checks"][k]["gates"], False)
            self.assertIn("context", m["checks"][k]["note"])
        self.assertIn("(context, not a gate)", printed)
        gating = {k: c for k, c in m["checks"].items() if c.get("gates", True)}
        self.assertEqual(m["calibrated"], all(c["ok"] for c in gating.values()))  # 2 decks: decks_kept fails
        self.assertIs(m["calibrated"], False)

    def test_calibrated_ignores_the_context_checks(self):
        checks = {"decks_kept": {"ok": True}, "seed_stability": {"ok": True},
                  "length_shape": {"ok": False, "gates": False}, "ko_causes": {"ok": False, "gates": False}}
        self.assertTrue(calibrate.calibrated(checks))
        checks["too_fast"] = {"ok": False}
        self.assertFalse(calibrate.calibrated(checks))

    def test_show_prints_a_saved_decks_simulated_numbers(self):
        st = helpers.precon_state()
        with tempfile.TemporaryDirectory() as root:
            store = revisions.Store(root=root)
            rev = store.save_revision("0123456789ab", st, "original")
            with mock.patch.object(calibrate.revisions, "Store", lambda: store), \
                    contextlib.redirect_stdout(io.StringIO()) as s:
                calibrate.main(["--show", rev["rev_id"]])
        out = s.getvalue()
        self.assertIn("Anowon", out)
        self.assertIn("(simulated)", out)
        self.assertIn("on pace", out)


def deck_named(name):
    d = next(d for d in decks() if d["name"] == name)
    lib, cmdrs = simcards.compile_deck(helpers.cdb(), d["deck"], d["info"])
    return d, lib, cmdrs


def ctx_of(d, lib):
    st = {"deck": d["deck"], "info": d["info"], "bracket": 2}
    return diagnose.context(helpers.cdb(), helpers.model(), st, lib)


class Perturbations(unittest.TestCase):
    """Spec s.11.6: each change that should create a hole, made position by position so the games stay paired."""

    def perturbed(self, kind, name="Rebellion Rising"):
        d, lib, _ = deck_named(name)
        new = calibrate.perturb(kind, lib, ctx_of(d, lib))
        if new is not None:
            self.assertEqual(len(new), len(lib))
        changed = [] if new is None else [i for i, (a, b) in enumerate(zip(lib, new)) if a is not b]
        return lib, new, changed

    def test_mana_turns_6_lands_into_blank_4_drops(self):
        lib, new, changed = self.perturbed("mana")
        self.assertEqual(len(changed), 6)
        for i in changed:
            self.assertTrue(lib[i].land)
            s = new[i]
            self.assertEqual((s.land, s.creature, s.perm, s.cmc, s.generic, s.pips, s.abilities),
                             (False, False, False, 4, 4, {}, ()))
        self.assertGreater(len({lib[i].name for i in changed}), 1)  # spread over the deck's lands, not one basic

    def test_colors_turns_second_color_basics_into_the_first(self):
        lib, new, changed = self.perturbed("colors")
        basics = collections.Counter(next(iter(s.land_colors)) for s in lib if s.land and s.name in calibrate.BASICS)
        first, second = sorted(basics, key=lambda c: (-basics[c], "WUBRG".index(c)))[:2]
        self.assertEqual(len(changed), basics[second])
        for i in changed:
            self.assertEqual(lib[i].land_colors, frozenset(second))
            self.assertEqual(new[i].land_colors, frozenset(first))
        st = helpers.precon_state("Krenko, Mob Boss")  # no WotC modern precon has one color
        lib, _ = simcards.compile_deck(helpers.cdb(), st["deck"], st["info"])
        self.assertIsNone(calibrate.perturb("colors", lib, ctx_of(st, lib)))  # one color: nothing to get wrong

    def test_flood_turns_6_spells_into_basics(self):
        lib, new, changed = self.perturbed("flood")
        self.assertEqual(len(changed), 6)
        for i in changed:
            self.assertFalse(lib[i].land)
            self.assertTrue(new[i].land and new[i].name in calibrate.BASICS)

    def test_clunky_makes_6_cheap_spells_cost_6(self):
        lib, new, changed = self.perturbed("clunky")
        self.assertEqual(len(changed), 6)
        for i in changed:
            self.assertLessEqual(lib[i].cmc, 3)
            self.assertEqual(new[i].cmc, 6)
            self.assertEqual(new[i].generic + sum(new[i].pips.values()), 6)
            self.assertEqual((new[i].abilities, new[i].power, new[i].name), (lib[i].abilities, lib[i].power,
                                                                             lib[i].name))

    def test_bodies_blanks_half_the_creatures(self):
        lib, new, changed = self.perturbed("bodies")
        creatures = [i for i, s in enumerate(lib) if s.creature]
        self.assertEqual(changed, creatures[::2])
        for i in changed:
            self.assertFalse(new[i].creature or new[i].abilities or new[i].perm)
            self.assertEqual((new[i].cmc, new[i].pips), (lib[i].cmc, lib[i].pips))

    def test_small_board_halves_power(self):
        lib, new, changed = self.perturbed("small_board")
        self.assertTrue(changed)
        for i, (a, b) in enumerate(zip(lib, new)):
            if a.creature:
                self.assertEqual(b.power, a.power // 2)
            for x, y in zip(a.abilities, b.abilities):
                if x.effect == "tokens" and isinstance(x.extra["p"], int):
                    self.assertEqual(y.extra["p"], x.extra["p"] // 2)

    def test_strategy_idles_the_trigger_and_keeps_the_bodies(self):
        lib, new, changed = self.perturbed("strategy", "Cavalry Charge")  # "whenever a Knight attacks": read, typed
        self.assertEqual(changed, [i for i, s in enumerate(lib) if s.fires])
        self.assertTrue(changed)
        for i in changed:
            s, n = lib[i], new[i]
            self.assertFalse(n.fires, s.name)
            if s.creature:  # the body stays, the type (and so the trigger) goes
                self.assertTrue(n.creature)
                self.assertEqual((n.cmc, n.power, n.tough), (s.cmc, s.power, s.tough))
                self.assertNotIn("knight", n.types, s.name)
                self.assertNotIn(simcards.EVERY_TYPE, n.types, s.name)
            else:
                self.assertTrue(n.name.startswith("Blank "), s.name)
        self.assertIsNone(self.perturbed("strategy", "Blood Rites")[1])  # "whenever you attack": every creature fires it
        name = next(d["name"] for d in decks() if engine.read_trigger(d["info"]) is None)
        self.assertIsNone(self.perturbed("strategy", name)[1])  # trigger decks only
        self.assertIsNone(self.perturbed("strategy", "Rebellion Rising")[1])  # its trigger isn't read: can't idle

    def test_closing_removes_evasion_and_anthems(self):
        lib, new, changed = self.perturbed("closing")
        self.assertTrue(changed)
        evasion = FLYING | MENACE | UNBLOCKABLE | TRAMPLE
        for s in new:
            self.assertFalse(s.kw & evasion, s.name)
            self.assertFalse([a for a in s.abilities if a.effect == "anthem"], s.name)
            for a in s.abilities:
                if a.effect == "grant":  # a grant of haste stays; flying, menace, trample go
                    self.assertFalse(a.amount & evasion, s.name)
                if a.effect in ("tokens", "equip"):
                    self.assertFalse(a.extra["kw"] & evasion, s.name)

    def test_too_much_draw_turns_6_threats_into_draw_1_cantrips(self):
        lib, new, changed = self.perturbed("too_much_draw")
        self.assertEqual(len(changed), 6)
        threats = [i for i, s in enumerate(lib) if s.creature or any(a.effect == "tokens" for a in s.abilities)]
        self.assertEqual(changed, calibrate._spread(threats, 6))
        for i in changed:
            s = new[i]
            self.assertEqual((s.creature, s.perm, s.ctypes, s.body), (False, False, frozenset({"sorcery"}), False))
            self.assertEqual([(a.when, a.effect, a.amount) for a in s.abilities], [("spell", "draw", 1)])
            self.assertEqual((s.cmc, s.generic, s.pips), (lib[i].cmc, lib[i].generic, lib[i].pips))  # same cost

    def test_out_of_gas_blanks_the_draw_cards(self):
        lib, new, changed = self.perturbed("out_of_gas")
        self.assertEqual(changed, [i for i, s in enumerate(lib) if s.role == "draw"])  # counted like rules.counts
        self.assertTrue(changed)
        for i in changed:
            self.assertFalse(new[i].abilities or new[i].creature or new[i].perm)
            self.assertEqual((new[i].cmc, new[i].pips), (lib[i].cmc, lib[i].pips))

    def test_stranded_blanks_the_producers_of_the_biggest_resource(self):
        d, lib, _ = deck_named("Rebellion Rising")
        ctx = ctx_of(d, lib)
        res, payoffs, producers = calibrate.stranded_resource(lib, ctx)
        # every creature feeds a creature_tokens payoff, so that one has no fair change: the biggest of the others
        self.assertEqual(res, "artifact_tokens")
        tags = lambda s: ctx["web"].get(s.name, web.EMPTY)  # noqa: E731
        self.assertEqual(payoffs, [i for i, s in enumerate(lib)
                                   if s.perm and not s.land and res in tags(s)["consumes"]])
        self.assertTrue(payoffs and producers)
        self.assertFalse(set(payoffs) & set(producers))  # the payoffs stay, to sit stranded
        for i in producers:
            self.assertIn(res, tags(lib[i])["produces"])
        new = calibrate.perturb("stranded", lib, ctx)
        self.assertEqual([i for i in range(len(lib)) if lib[i] is not new[i]], producers)
        for i in producers:
            self.assertFalse(new[i].abilities or new[i].perm)
        d, lib, _ = deck_named("Sliver Swarm")  # creature tokens only: nothing to strand fairly
        self.assertIsNone(calibrate.perturb("stranded", lib, ctx_of(d, lib)))

    def test_unchanged_positions_keep_their_card(self):
        for kind in calibrate.PERTURBATIONS:
            lib, new, changed = self.perturbed(kind)
            if new is not None:
                self.assertEqual([i for i in range(len(lib)) if lib[i] is not new[i]], changed)


class CertifyGates(unittest.TestCase):
    """Spec s.11.6 (2026-10-20): naming tests the why (holes past WotC's line, no target gate); false alarms test the
    full rule (target gate included) on the unchanged deck."""

    def test_naming_runs_without_the_target_gate_and_false_alarms_with_it(self):
        d, lib, cmdrs = deck_named("Blood Rites")
        row = {"name": d["name"], "lib": lib, "cmdrs": cmdrs, "ctx": ctx_of(d, lib)}
        P = calibrate.base_params()
        P["reference"] = {"pass_share": {"p25": 0.5}, "measures": {}, "symptoms": {}}
        calls, real = [], diagnose.holes

        def holes(logs, ctx, P, target_gate=True):
            calls.append((target_gate, ctx["target"]))
            return real(logs, ctx, P, target_gate=target_gate)

        with mock.patch.object(calibrate.diagnose, "holes", holes):
            out = calibrate.certify([row], P, 4, lambda line: None)
        applied = [k for k in calibrate.PERTURBATIONS if calibrate.perturb(k, lib, row["ctx"]) is not None]
        self.assertEqual(len(calls), 1 + len(applied))
        self.assertEqual(calls[0], (True, 0.5))  # the unchanged deck: the full rule, at WotC's p25 deck's share
        self.assertEqual({c for c in calls[1:]}, {(False, 0.5)})  # every changed deck: the naming check
        self.assertEqual(set(out), set(diagnose.KEYS))

    def test_a_false_alarm_is_a_hole_in_the_top_2_of_the_unchanged_deck(self):
        """Spec s.11.6 (2026-10-22): the alarm counts the top 2, as the naming check does; a hole third in the list
        is no false alarm."""
        d, lib, cmdrs = deck_named("Blood Rites")
        row = {"name": d["name"], "lib": lib, "cmdrs": cmdrs, "ctx": ctx_of(d, lib)}
        P = calibrate.base_params()
        P["reference"] = {"pass_share": {"p25": 0.5}, "measures": {}, "symptoms": {}}

        def holes(logs, ctx, P, target_gate=True):
            if target_gate:  # the unchanged deck: flood and clunky lead, screw is third
                return [{"key": "flood"}, {"key": "clunky"}, {"key": "screw"}]
            return []

        with mock.patch.object(calibrate.diagnose, "holes", holes):
            out = calibrate.certify([row], P, 4, lambda line: None)
        self.assertEqual((out["flood"]["false_alarm"], out["clunky"]["false_alarm"], out["screw"]["false_alarm"]),
                         (1.0, 1.0, 0.0))


class CertifyRules(unittest.TestCase):
    def test_a_hole_certifies_on_all_three_counts(self):
        ok = calibrate.certify_hole
        self.assertIs(ok(moved=0.8, named=0.7, alarm=0.10, decks=40)["ok"], True)
        self.assertIs(ok(moved=0.79, named=0.9, alarm=0.0, decks=40)["ok"], False)  # the change didn't hurt enough
        self.assertIs(ok(moved=1.0, named=0.69, alarm=0.0, decks=40)["ok"], False)  # diagnose didn't name it
        self.assertIs(ok(moved=1.0, named=1.0, alarm=0.11, decks=40)["ok"], False)  # it fires on healthy decks
        self.assertIs(ok(moved=1.0, named=1.0, alarm=0.0, decks=0)["ok"], False)    # never tested

    def test_moved_by_more_than_2_paired_se(self):
        moved = calibrate.moved
        self.assertTrue(moved({"pass": -0.05, "pass_se": 0.02, "end": 0.0, "end_se": 0.1}))
        self.assertTrue(moved({"pass": 0.0, "pass_se": 0.0, "end": 0.5, "end_se": 0.2}))
        self.assertFalse(moved({"pass": -0.04, "pass_se": 0.02, "end": 0.4, "end_se": 0.2}))  # exactly 2 SE
        self.assertFalse(moved({"pass": 0.05, "pass_se": 0.01, "end": -1.0, "end_se": 0.1}))  # better


class CommittedModel(unittest.TestCase):
    def test_the_committed_model_matches_the_parser(self):
        with open(simcards.MODEL_PATH, encoding="utf-8") as f:
            m = json.load(f)
        self.assertEqual(m["parser_version"], simcards.PARSER_VERSION,
                         "the card compiler changed: re-run scripts/calibrate_playtest.py")
        for k in MODEL_KEYS:
            self.assertIn(k, m)

    def test_the_committed_model_has_wotcs_diagnosis_references(self):
        with open(simcards.MODEL_PATH, encoding="utf-8") as f:
            m = json.load(f)
        self.assertEqual(set(m["reference"]["symptoms"]), set(diagnose.KEYS))
        for k in ("bodies_t8", "power_t8"):  # the board holes' cut-offs
            self.assertIsNotNone(m["reference"]["measures"][k]["p25"])
        self.assertEqual(set(m["certified"]), set(diagnose.KEYS))
        for k in ("too_much_draw", "out_of_gas", "stranded"):  # certified or not, they were tested
            self.assertIn("perturbation", m["certified"][k], k)

    def test_the_committed_target_is_wotcs_p25_deck(self):
        with open(simcards.MODEL_PATH, encoding="utf-8") as f:
            m = json.load(f)
        P = simcards.params()
        self.assertEqual(playtest.target(P), m["reference"]["pass_share"]["p25"])

    def test_the_committed_model_records_playgroups_comparison(self):
        with open(simcards.MODEL_PATH, encoding="utf-8") as f:
            m = json.load(f)
        self.assertNotIn("mirror", m)
        self.assertIn("length_buckets", m["reference"])
        self.assertIn("ko_causes", m["reference"])
        for k in ("length_shape", "ko_causes", "holdout_buckets"):
            self.assertIn(k, m["checks"])
        self.assertIn("playgroup", m["source"])
        self.assertEqual(m["kappa"], 1.0)                              # by symmetry, not fitted (2026-10-20)
        self.assertEqual(m["checks"]["kappa_fit"]["value"], "symmetric")
        self.assertIs(m["checks"]["length_shape"]["gates"], False)   # context, not a gate
        self.assertEqual(m["calibration"]["cert_games"], calibrate.CERT_GAMES)


if __name__ == "__main__":
    unittest.main()
