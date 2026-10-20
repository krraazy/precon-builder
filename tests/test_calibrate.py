"""pcb.wotcdecks and scripts/calibrate_playtest.py: WotC's modern precons loaded offline as decks the simulator plays,
the opponents' blocker table, and the calibration's model file. Offline: the card DB only; every game is seeded."""
import collections
import contextlib
import functools
import importlib.util
import io
import json
import os
import tempfile
import unittest
from unittest import mock

from pcb import db, diagnose, engine, revisions, simcards, wotcdecks
from pcb.simcards import FLYING, MENACE, TRAMPLE, UNBLOCKABLE
from tests import helpers

_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "calibrate_playtest.py")
_spec = importlib.util.spec_from_file_location("calibrate_playtest", _path)
calibrate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(calibrate)

MODEL_KEYS = ("version", "parser_version", "date", "source", "kappa", "mirror", "blockers", "noncreature_removal_share",
              "reference", "checks", "calibrated", "certified", "excluded")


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
    """The fit's rules (spec s.11.3-4) on its pure helpers, offline and with no games: a broken rule fails here even
    when a small run still writes a well-formed file."""

    @staticmethod
    def result(kappa, end):
        return {"kappa": kappa, "end": end}

    def test_pick_takes_the_kappa_closest_to_12_5(self):
        r = self.result
        self.assertEqual(calibrate.pick({0.30: r(0.30, 12.38), 0.35: r(0.35, 12.66)})["kappa"], 0.30)
        self.assertEqual(calibrate.pick({1.20: r(1.20, 12.7), 0.30: r(0.30, 12.4)})["kappa"], 0.30)  # not the larger

    def test_pick_ties_go_to_the_larger_kappa(self):
        r = self.result
        tied = {0.30: r(0.30, 12.0), 0.45: r(0.45, 13.0), 0.60: r(0.60, 13.0)}  # all 0.5 from 12.5
        self.assertEqual(calibrate.pick(tied)["kappa"], 0.60)
        self.assertEqual(calibrate.pick(dict(reversed(list(tied.items()))))["kappa"], 0.60)  # whatever the order
        self.assertEqual(calibrate.pick({0.5: r(0.5, 13.0), 1.0: r(1.0, 12.0)})["kappa"], 1.0)

    def test_the_mirror_is_each_turns_grouped_median_carried_over_empty_turns(self):
        # [0, 0, 1]: a plain median says 0, the grouped one 0.25; turn 3 no game reached keeps turn 2's value
        self.assertEqual(calibrate.mirror_of([[], [0, 0, 0], [0, 0, 1], [], [3, 5, 9]]), [0.0, 0.0, 0.25, 0.25, 5.0])
        self.assertEqual(calibrate.mirror_of([[], [], [2.5]]), [0.0, 0.0, 2.5])  # no damage before the first game

    def test_a_decks_end_is_its_grouped_median_with_unfinished_games_at_the_cap(self):
        logs = lambda *ends: [{"end": e} for e in ends]
        self.assertEqual(calibrate.end_mid(logs(12, 13, None), 21), 13.0)  # None counts as 21: [12, 13, 21]
        self.assertEqual(calibrate.end_mid(logs(12, 13, 13), 21), 12.75)  # interpolated inside turn 13, not 13
        self.assertEqual(calibrate.end_mid(logs(None, None), 21), 21.0)
        self.assertEqual(calibrate.game_end([{"end_mid": 12.0}, {"end_mid": 13.0}, {"end_mid": 14.5}]), 13.0)

    @staticmethod
    def contracting_sweep(played):
        """A stand-in for the games: each turn's damage is halfway from the mirror played with to 4, so the fixed
        point is 4 and the change halves every round (2, 1, 0.5, 0.25, 0.13)."""
        def sweep(rows, P, n, base=calibrate.FIT_SEEDS):
            played.append(list(P["mirror"]))
            return [{"end_mid": 12.0 + len(played)}], [[]] + [[(x + 4) / 2] for x in P["mirror"][1:]]
        return sweep

    def test_the_mirror_stops_once_no_turn_moves_by_0_2(self):
        played = []
        with mock.patch.object(calibrate, "sweep", self.contracting_sweep(played)):
            r = calibrate.fixed_point([], {}, 0.6, [0.0, 0.0, 0.0], 10, rounds=8)
        self.assertEqual(r["rounds"], 5)  # changes 2, 1, 0.5, 0.25 go on; 0.13 is under 0.2
        self.assertIs(r["converged"], True)
        self.assertEqual(r["change"], 0.13)
        self.assertEqual(r["mirror"], [0.0, 3.75, 3.75])  # the mirror the last games were played with, not the next
        self.assertEqual(r["mirror"], played[-1])
        self.assertEqual((r["kappa"], r["end"]), (0.6, 17.0))  # the last round's games

    def test_the_mirror_at_the_round_cap_is_not_converged(self):
        played = []
        with mock.patch.object(calibrate, "sweep", self.contracting_sweep(played)):
            r = calibrate.fixed_point([], {}, 0.6, [0.0, 0.0, 0.0], 10, rounds=4)
        self.assertEqual((r["rounds"], len(played)), (4, 4))
        self.assertIs(r["converged"], False)
        self.assertEqual(r["change"], 0.25)
        self.assertEqual(r["mirror"], [0.0, 3.5, 3.5])
        self.assertEqual(r["mirror"], played[-1])

    def holdout(self, ends, dates=("2023-08-04", "2024-12-31", "2025-01-01", "2026-03-13")):
        rows = [{"name": "deck %d" % i, "release_date": d} for i, d in enumerate(dates)]
        fitted, played = [], []

        def fit(rs, P, grid, n, say, warm=None):
            fitted.append([x["name"] for x in rs])
            return {"kappa": 0.45, "mirror": [0.0, 1.5]}, {}

        def sweep(rs, P, n, base=calibrate.FIT_SEEDS):
            played.append(([x["name"] for x in rs], P["kappa"], P["mirror"]))
            return [{"end_mid": e} for e in ends[:len(rs)]], []

        with mock.patch.object(calibrate, "fit", fit), mock.patch.object(calibrate, "sweep", sweep):
            return calibrate.holdout(rows, {}, None, 10, lambda line: None, {}), fitted, played

    def test_the_holdout_fits_before_2025_and_checks_2025_on(self):
        r, fitted, played = self.holdout([13.0, 14.0])
        self.assertEqual(fitted, [["deck 0", "deck 1"]])  # released before 2025, 2024-12-31 included
        self.assertEqual(played, [(["deck 2", "deck 3"], 0.45, [0.0, 1.5])])  # 2025 on, at the refit's kappa and mirror
        self.assertEqual((r["value"], r["ok"], r["kappa"], r["fit_decks"], r["decks"]), (13.5, True, 0.45, 2, 2))
        self.assertEqual(r["target"], [11.5, 13.5])

    def test_the_holdout_fails_outside_12_5_plus_or_minus_1(self):
        self.assertIs(self.holdout([13.5, 14.0])[0]["ok"], False)  # 13.75
        self.assertIs(self.holdout([11.0, 11.5])[0]["ok"], False)  # 11.25
        self.assertIs(self.holdout([11.5, 11.5])[0]["ok"], True)

    def test_the_holdout_needs_both_eras(self):
        r, fitted, played = self.holdout([12.5], dates=("2023-08-04", "2024-02-09"))
        self.assertEqual((r["value"], r["ok"], fitted, played), (None, False, [], []))


class Calibrate(unittest.TestCase):
    def run_main(self, *argv):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "playtest_model.json")
            with mock.patch("urllib.request.urlopen", _no_network), contextlib.redirect_stdout(io.StringIO()) as s:
                calibrate.main(list(argv) + ["--out", out])
            with open(out) as f:
                return json.load(f), s.getvalue()

    def test_a_small_run_writes_every_key(self):
        m, printed = self.run_main("--decks", "3", "--games", "20", "--grid", "0.5,1.0", "--ref-games", "40")
        for k in MODEL_KEYS:
            self.assertIn(k, m)
        self.assertEqual(m["parser_version"], simcards.PARSER_VERSION)
        self.assertEqual(len(m["mirror"]), 21)
        self.assertEqual(m["mirror"][0], 0)  # turn 0 doesn't exist: mirror[t] is turn t's table damage
        self.assertTrue(all(isinstance(x, (int, float)) and x >= 0 for x in m["mirror"]))
        self.assertIn(m["kappa"], (0.5, 1.0))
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
        for k in ("too_much_draw", "out_of_gas", "no_recovery", "stranded"):  # no perturbation in spec s.11.6
            self.assertIs(m["certified"][k]["ok"], False)
            self.assertIn("not acted on", m["certified"][k]["note"])
        self.assertIn("certified", printed)
        self.assertEqual(m["checks"]["decks_kept"]["ok"], False)  # 3 decks, not the 50 the check needs
        for c in m["checks"].values():
            self.assertIn("value", c); self.assertIn("ok", c)
        self.assertIs(m["calibrated"], False)
        self.assertTrue(m["blockers"] and 0 < m["noncreature_removal_share"] < 1)
        self.assertIn("kappa", printed)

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
        self.assertTrue(m["source"].startswith("user playtests "))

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

    def test_strategy_blanks_the_cards_that_fire_the_trigger(self):
        lib, new, changed = self.perturbed("strategy", "Blood Rites")  # "whenever you attack": read
        self.assertEqual(changed, [i for i, s in enumerate(lib) if s.fires])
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

    def test_unchanged_positions_keep_their_card(self):
        for kind in calibrate.PERTURBATIONS:
            lib, new, changed = self.perturbed(kind)
            if new is not None:
                self.assertEqual([i for i in range(len(lib)) if lib[i] is not new[i]], changed)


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
        with open(simcards.MODEL_PATH) as f:
            m = json.load(f)
        self.assertEqual(m["parser_version"], simcards.PARSER_VERSION,
                         "the card compiler changed: re-run scripts/calibrate_playtest.py")
        for k in MODEL_KEYS:
            self.assertIn(k, m)

    def test_the_committed_model_has_wotcs_diagnosis_references(self):
        with open(simcards.MODEL_PATH) as f:
            m = json.load(f)
        self.assertEqual(set(m["reference"]["symptoms"]), set(diagnose.KEYS))
        for k in ("bodies_t8", "power_t8"):  # the board holes' cut-offs
            self.assertIsNotNone(m["reference"]["measures"][k]["p25"])
        self.assertEqual(set(m["certified"]), set(diagnose.KEYS))


if __name__ == "__main__":
    unittest.main()
