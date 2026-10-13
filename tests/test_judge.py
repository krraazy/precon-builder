"""scripts/judge.py: the blinding and the success bar (the paid calls are not exercised here)."""
import importlib.util
import os
import unittest

from tests import helpers

_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "judge.py")
_spec = importlib.util.spec_from_file_location("judge", _path)
judge = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(judge)


def scores(**kw):
    base = {d: 3 for d in judge.DIMS}
    base.update(kw)
    return base


class Judge(unittest.TestCase):
    def test_blind_pair_is_repeatable_and_shuffles(self):
        a = judge.blind_pair("DESIGN", "PRECON", "Ygra")
        self.assertEqual(a, judge.blind_pair("DESIGN", "PRECON", "Ygra"))
        orders = {judge.blind_pair("DESIGN", "PRECON", s)[1]["1"] for s in ("a", "b", "c", "d", "e", "f", "g", "h")}
        self.assertEqual(orders, {"design", "precon"})
        body, key = a
        self.assertIn("# Deck 1", body)
        self.assertEqual(set(key.values()), {"design", "precon"})

    def test_unblind_maps_back(self):
        key = {"1": "precon", "2": "design"}
        result = {"decks": [dict(scores(flavor=5), deck="2", notes="n"), dict(scores(), deck="1", notes="m")]}
        out = judge.unblind(result, key)
        self.assertEqual(out["design"]["flavor"], 5)
        self.assertEqual(out["precon"]["flavor"], 3)

    def test_verdict(self):
        win = {"scores": {"design": scores(flavor=4, surprise=4), "precon": scores()}}
        lose = {"scores": {"design": scores(flavor=2), "precon": scores()}}
        self.assertTrue(judge.verdict([win] * 6 + [lose] * 2)["pass"])
        self.assertFalse(judge.verdict([win] * 5 + [lose] * 3)["pass"])
        weak = {"scores": {"design": scores(flavor=4, function=2), "precon": scores(function=3)}}
        v = judge.verdict([weak] * 8)
        self.assertEqual((v["creative_wins"], v["function_gap"], v["pass"]), (8, -1.0, False))

    def test_decklist_hides_reasons_and_scores(self):
        st = helpers.design_state()
        text = judge.decklist(st["info"], st["deck"])
        self.assertTrue(text.startswith("Commander: Anowon, the Ruin Thief"))
        self.assertNotIn("fake reason", text)
        self.assertNotIn("proven", text)


if __name__ == "__main__":
    unittest.main()
