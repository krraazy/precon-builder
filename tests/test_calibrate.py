"""pcb.wotcdecks and scripts/calibrate_playtest.py: WotC's modern precons loaded offline as decks the simulator plays,
the opponents' blocker table, and the calibration's model file. Offline: the card DB only; every game is seeded."""
import contextlib
import functools
import importlib.util
import io
import json
import os
import tempfile
import unittest
from unittest import mock

from pcb import db, revisions, simcards, wotcdecks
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
        self.assertEqual((m["reference"]["measures"], m["reference"]["symptoms"], m["certified"]), ({}, {}, {}))
        self.assertEqual(m["checks"]["decks_kept"]["ok"], False)  # 3 decks, not the 50 the check needs
        for c in m["checks"].values():
            self.assertIn("value", c); self.assertIn("ok", c)
        self.assertIs(m["calibrated"], False)
        self.assertTrue(m["blockers"] and 0 < m["noncreature_removal_share"] < 1)
        self.assertIn("kappa", printed)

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


class CommittedModel(unittest.TestCase):
    def test_the_committed_model_matches_the_parser(self):
        with open(simcards.MODEL_PATH) as f:
            m = json.load(f)
        self.assertEqual(m["parser_version"], simcards.PARSER_VERSION,
                         "the card compiler changed: re-run scripts/calibrate_playtest.py")
        for k in MODEL_KEYS:
            self.assertIn(k, m)


if __name__ == "__main__":
    unittest.main()
