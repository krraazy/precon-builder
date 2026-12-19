"""scripts/backtest.py: each test deck is held out of the precon-derived features (audit P3)."""
import copy
import importlib.util
import os
import unittest
from unittest import mock

from pcb import db
from tests import helpers

_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "backtest.py")
_spec = importlib.util.spec_from_file_location("backtest", _path)
backtest = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(backtest)


class LeaveOneOut(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cdb, cls.model = helpers.cdb(), helpers.model()
        cls.deck = next(d for d in backtest.test_decks(db.connect(), "2025-01-01", 0) if d["deck_id"] == "TemurRoar_TDC")

    def test_the_test_deck_is_removed_from_precon_history_and_put_back(self):
        oid = next(o for o in self.deck["oids"] if self.cdb.precon_appearances.get(o) == 1)
        before = dict(self.cdb.precon_appearances)
        with backtest.held_out(self.cdb, self.model, self.deck) as model:
            self.assertEqual(self.cdb.precon_appearances.get(oid, 0), 0)  # only this deck had it
            self.assertIsNot(model, self.model)
        self.assertEqual(dict(self.cdb.precon_appearances), before)

    def test_staple_rates_leave_the_test_deck_out(self):
        rows = {s["name"]: s for s in self.model["staples"]["modern_2023_plus"]}
        with backtest.held_out(self.cdb, self.model, self.deck) as model:
            held = {s["name"]: s for s in model["staples"]["modern_2023_plus"]}
        sol = rows["Sol Ring"]
        self.assertEqual((held["Sol Ring"]["decks"], held["Sol Ring"]["eligible"]), (sol["decks"] - 1, sol["eligible"] - 1))
        self.assertTrue(all(s["rate"] >= 0.12 and s["eligible"] >= 8 for s in held.values()))
        self.assertEqual(rows["Sol Ring"], sol)  # the shared model is untouched

    def test_staples_only_baseline_is_a_deck_of_staples(self):
        with backtest.held_out(self.cdb, self.model, self.deck) as model:
            r = backtest.staples_only(self.cdb, model, self.deck)
        self.assertGreater(r, 0.0)
        self.assertLess(r, 1.0)


class Evaluate(unittest.TestCase):
    def test_the_weights_web_weight_is_the_one_built_with(self):
        """--tune's random search varies "web" with the rest: evaluate must build with it, not WEIGHTS["web"]."""
        r = helpers.precon()
        d = next(d for d in backtest.test_decks(db.connect(), "2025-01-01", 0) if d["deck_id"] == "TemurRoar_TDC")
        prep = {"info": r["info"], "skel": r["skeleton"], "pool": copy.deepcopy(r["pool"]), "theme": None}
        with mock.patch.object(backtest.builder, "fill_deck", wraps=backtest.builder.fill_deck) as spy:
            backtest.evaluate(helpers.cdb(), helpers.model(), d, prep, dict(backtest.builder.WEIGHTS, web=0.5))
        self.assertEqual(spy.call_args.kwargs.get("web_weight"), 0.5)
