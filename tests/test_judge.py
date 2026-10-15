"""scripts/judge.py: blinding, the rubric, the success bar, the frozen panel and compare mode. The paid calls go
through fake clients here."""
import argparse
import glob
import importlib.util
import json
import os
import tempfile
import unittest
from unittest import mock

from pcb import db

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
    def test_rubric_keeps_the_function_benchmark_and_judges_experience(self):
        self.assertIn("function (mana, curve, interaction, card flow: can it execute its plan and win)", judge.SYSTEM)
        self.assertIn("synergy (cards work with the commander and with each other)", judge.SYSTEM)
        self.assertIn("not the share of on-theme cards", judge.SYSTEM)
        self.assertEqual(judge.CREATIVE, ["identity", "expression", "experience", "cohesion", "distinctiveness"])
        self.assertEqual(judge.DIMS[:2], ["function", "synergy"])
        self.assertTrue(set(judge.CREATIVE) < set(judge.DIMS))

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
        result = {"decks": [dict(scores(identity=5), deck="2", notes="n"), dict(scores(), deck="1", notes="m")]}
        out = judge.unblind(result, key)
        self.assertEqual(out["design"]["identity"], 5)
        self.assertEqual(out["precon"]["identity"], 3)

    def test_verdict(self):
        win = {"scores": {"design": scores(identity=4, experience=4), "precon": scores()}}
        lose = {"scores": {"design": scores(identity=2), "precon": scores()}}
        self.assertTrue(judge.verdict([win] * 6 + [lose] * 2)["pass"])
        self.assertFalse(judge.verdict([win] * 5 + [lose] * 3)["pass"])
        weak = {"scores": {"design": scores(identity=4, function=2), "precon": scores(function=3)}}
        v = judge.verdict([weak] * 8)
        self.assertEqual((v["creative_wins"], v["function_gap"], v["pass"]), (8, -1.0, False))

    def test_ties_are_not_wins(self):
        tie = {"scores": {"design": scores(), "precon": scores()}}
        self.assertEqual(judge.verdict([tie] * 8)["creative_wins"], 0)

    def test_one_much_worse_dimension_blocks_a_win(self):
        mixed = {"scores": {"design": scores(identity=5, expression=4, experience=4, cohesion=4, distinctiveness=2),
                            "precon": scores()}}
        self.assertEqual(judge.verdict([mixed])["creative_wins"], 0)

    def test_samples_swap_the_order_and_average(self):
        _, k0 = judge.blind_pair("D", "P", "X", sample=0)
        _, k1 = judge.blind_pair("D", "P", "X", sample=1)
        self.assertEqual(k0["1"], k1["2"])  # the order flips between samples
        means, spread = judge.average([{"design": scores(identity=5), "precon": scores()},
                                       {"design": scores(identity=3), "precon": scores()}])
        self.assertEqual(means["design"]["identity"], 4.0)
        self.assertEqual(spread["identity"], 1.0)  # spread of design-minus-precon across samples

    def test_judge_pair_sends_the_art_and_the_sample_number_and_flips_the_order(self):
        def reply(kw):
            return {"decks": [dict(scores(identity=5), deck="1", notes=""), dict(scores(), deck="2", notes="")]}
        client = helpers.SequenceClient([reply, reply])
        with tempfile.TemporaryDirectory() as d:
            samples, spent = judge.judge_pair({"a": "A LIST", "b": "B LIST"}, "seed", 2, b"jpeg", client, d)
        first = client.calls[0]["messages"][0]["content"]
        self.assertEqual(first[0]["type"], "image")
        self.assertIn("# Sample 1", first[1]["text"])
        self.assertIn("A LIST", first[1]["text"])
        self.assertIn("# Sample 2", client.calls[1]["messages"][0]["content"][1]["text"])
        winners = [next(k for k, v in s.items() if v["identity"] == 5) for s in samples]
        self.assertEqual(sorted(winners), ["a", "b"])  # deck "1" was a different side each time
        self.assertGreater(spent, 0)

    def test_without_art_the_judge_is_told_so(self):
        content = judge.content_for("BODY", 0, None)
        self.assertEqual([b["type"] for b in content], ["text"])
        self.assertIn("art isn't available", content[0]["text"])

    def test_held_out_panel_avoids_everything_used_in_development(self):
        panel, notes = judge.held_out_panel(helpers.cdb(), n=8)
        self.assertEqual(len(panel), 8)
        self.assertEqual(panel, judge.held_out_panel(helpers.cdb(), n=8)[0])  # repeatable
        text = judge.repo_text()
        precon = judge.precon_commanders(db.connect())
        for name in panel:
            self.assertNotIn(name.lower(), text, name)
            self.assertNotIn(name, precon, name)
            self.assertNotIn(name, judge.DEV_PANEL)
        self.assertGreater(notes["excluded"], 0)
        json.dumps(notes)  # recorded with the results

    def test_no_commander_from_an_earlier_summary_is_drawn(self):
        seen = set()
        for path in glob.glob(os.path.join(judge.EVAL_DIR, "judge-*.json")):
            with open(path) as f:
                seen |= {r["commander"] for r in json.load(f).get("rows") or []}
        self.assertTrue(seen)  # docs/evals holds the first held-out run
        panel, _ = judge.held_out_panel(helpers.cdb(), n=8)
        self.assertFalse(seen & set(panel))
        self.assertNotEqual(judge.PANEL_SEED, "held-out 2026-10-14")

    def test_a_fresh_panel_holds_commanders_that_need_bodies(self):
        cdb = helpers.cdb()
        panel, notes = judge.held_out_panel(cdb, n=8)
        hungry = [nm for nm in panel if judge.needs_bodies(cdb, nm)]
        self.assertGreaterEqual(len(hungry), judge.PANEL_MIN_BODIES)  # a random 8 often holds none (11% of the pool)
        self.assertEqual((notes["bodies"], notes["min_bodies"]), (len(hungry), judge.PANEL_MIN_BODIES))
        self.assertEqual(len(set(panel)), 8)
        self.assertNotEqual(judge.PANEL_SEED, "judge-v2 2026-10-14")  # that panel's results led to the bodies floor
        plain, notes = judge.held_out_panel(cdb, n=8, min_bodies=0)  # no quota: the plain seeded draw
        self.assertEqual((len(plain), notes["min_bodies"]), (8, 0))
        self.assertTrue(judge.needs_bodies(cdb, "Adeline, Resplendent Cathar"))
        self.assertFalse(judge.needs_bodies(cdb, "Kenrith, the Returned King"))

    def test_the_panel_is_frozen_after_the_first_draw(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "panel.json")
            first, _ = judge.frozen_panel(helpers.cdb(), path)
            with mock.patch.object(judge, "held_out_panel", side_effect=AssertionError("drew again")):
                again, notes = judge.frozen_panel(helpers.cdb(), path)
        self.assertEqual(first, again)
        self.assertEqual(notes["frozen"], path)

    def test_a_baseline_run_fixes_the_panel(self):
        base = {"panel": "held-out", "rows": [{"commander": "A"}, {"commander": "B"}], "panel_notes": {"seed": "s"},
                "rubric": judge.CREATIVE}
        a = argparse.Namespace(only=None, panel="held-out", baseline="b.json", samples=3)
        with mock.patch.object(judge, "frozen_panel", side_effect=AssertionError("drew")):
            label, names, notes = judge.choose_panel(helpers.cdb(), a, base)
        self.assertEqual((label, names, notes["baseline"]), ("held-out", ["A", "B"], "b.json"))
        with self.assertRaises(SystemExit):
            judge.choose_panel(helpers.cdb(), argparse.Namespace(only=["C"], panel="held-out", baseline="b.json",
                                                                 samples=3), base)
        with self.assertRaises(SystemExit) as cm:  # a different sample count changes the noise: not comparable
            judge.choose_panel(helpers.cdb(), argparse.Namespace(only=None, panel="held-out", baseline="b.json",
                                                                 samples=1), dict(base, samples=3))
        self.assertIn("--samples 1", str(cm.exception))

    def test_a_v1_summary_cant_be_a_baseline(self):
        base = {"panel": "held-out", "rows": [{"commander": "A"}], "rubric": ["flavor", "surprise", "coherence"]}
        with self.assertRaises(SystemExit) as cm:
            judge.choose_panel(helpers.cdb(), argparse.Namespace(only=None, panel="held-out", baseline="v1.json",
                                                                 samples=3), base)
        self.assertIn("isn't a judge v2 summary", str(cm.exception))

    def test_compare_refuses_a_bad_decklist_in_plain_words(self):
        with tempfile.TemporaryDirectory() as d:
            bad = os.path.join(d, "bad.txt")
            with open(bad, "w") as f:
                f.write("1 Sol Ring\n1 Not A Real Card\n")
            a = argparse.Namespace(commander="Anowon, the Ruin Thief", compare=[bad, bad], samples=3, yes=False)
            with self.assertRaises(SystemExit) as cm:
                judge.compare(helpers.cdb(), a)
            self.assertIn("Not A Real Card", str(cm.exception))

    def test_decklist_hides_reasons_and_scores(self):
        st = helpers.design_state()
        text = judge.decklist(st["info"], st["deck"])
        self.assertTrue(text.startswith("Commander: Anowon, the Ruin Thief"))
        self.assertNotIn("fake reason", text)
        self.assertNotIn("proven", text)

    def test_read_decklist_handles_set_codes_faces_comments_and_the_commander(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "deck.txt")
            with open(path, "w") as f:
                f.write("# EDHREC average, unvalidated\n1 Anowon, the Ruin Thief\n1 Sol Ring (FIC) 359\n\n"
                        "1 Adventurous Eater // Have a Bite\n12 Swamp\n")
            deck = judge.read_decklist(helpers.cdb(), path, ["Anowon, the Ruin Thief"])
            self.assertEqual([(e["qty"], e["name"]) for e in deck],
                             [(1, "Sol Ring"), (1, "Adventurous Eater // Have a Bite"), (12, "Swamp")])
            with open(path, "a") as f:
                f.write("1 Not A Real Card Name\n")
            with self.assertRaises(ValueError) as cm:
                judge.read_decklist(helpers.cdb(), path, [])
            self.assertIn("Not A Real Card Name", str(cm.exception))

    def test_against_baseline(self):
        names = ["C%d" % i for i in range(8)]
        base = {"verdict": {"function_gap": 0.0, "creative_wins": 7, "commanders": 8},
                "rows": [{"commander": n} for n in names]}
        v = {"function_gap": -0.25, "creative_wins": 6, "commanders": 8}
        self.assertTrue(judge.against_baseline(v, base, names)["ok"])
        self.assertFalse(judge.against_baseline(dict(v, function_gap=-0.3), base, names)["ok"])
        self.assertFalse(judge.against_baseline(dict(v, creative_wins=5), base, names)["ok"])
        short = judge.against_baseline(dict(v, creative_wins=6, commanders=7), base, names[:7])
        self.assertEqual((short["same_panel"], short["ok"]), (False, False))  # 6/7 isn't comparable with 7/8

    def test_compare_uses_an_even_number_of_samples(self):
        with tempfile.TemporaryDirectory() as d:
            deck = os.path.join(d, "deck.txt")
            with open(deck, "w") as f:
                f.write("1 Sol Ring\n")
            a = argparse.Namespace(commander="Anowon, the Ruin Thief", compare=[deck, deck], samples=3, yes=True)
            fake = [{"a": {k: 3 for k in judge.DIMS}, "b": {k: 3 for k in judge.DIMS}}] * 4
            with mock.patch.object(judge, "_ready"), mock.patch.object(judge.designmode, "_art", return_value=None), \
                    mock.patch.object(judge, "judge_pair", return_value=(fake, 0.0)) as jp, \
                    mock.patch.object(judge, "OUT_DIR", d):
                judge.compare(helpers.cdb(), a)
        self.assertEqual(jp.call_args[0][2], 4)  # 3 rounds up: each deck is shown first twice
        firsts = [judge.blind_texts({"a": "x", "b": "y"}, "Anowon, the Ruin Thief", s)[1]["1"] for s in range(4)]
        self.assertEqual(sorted(firsts), ["a", "a", "b", "b"])


if __name__ == "__main__":
    unittest.main()
