"""precon.py: the Design CLI (--out writes the decklist and the design record; designmode.run is faked) and the Precon
CLI's review loop and --tune. Offline."""
import argparse
import contextlib
import copy
import io
import json
import os
import sys
import tempfile
import types
import unittest
from unittest import mock

import precon
from pcb import designer, designmode, preferences, review
from tests import helpers


def args(out=None, **kw):
    return argparse.Namespace(**dict(dict(commander="Anowon, the Ruin Thief", partner=None, bracket=2, max_price=25.0,
                                          signal="none", out=out, brief_only=False, brief=None), **kw))


class DesignOut(unittest.TestCase):
    @contextlib.contextmanager
    def cli(self, run=None, prepare=None, stdout=None):
        st = helpers.design_state()  # built before designmode.run is patched (it calls the real run)
        reviews = tempfile.TemporaryDirectory()
        self.addCleanup(reviews.cleanup)
        self.reviews = reviews.name
        with mock.patch.object(designmode, "run", run or (lambda *x, **k: copy.deepcopy(st))), \
                mock.patch.object(review, "ROOT", reviews.name), \
                mock.patch.object(designmode, "prepare", prepare or (lambda *x, **k: None)), \
                mock.patch.object(designer, "available", lambda: (True, None)), \
                mock.patch.object(designer, "load_env", lambda path: None), \
                mock.patch.object(preferences, "Memory", lambda: types.SimpleNamespace(craft_block=lambda: "")), \
                contextlib.redirect_stdout(stdout or io.StringIO()):
            yield

    def test_brief_only_saves_the_brief_and_says_how_to_build_from_it(self):
        brief = helpers.design_state()["design_mode"]["design_brief"]
        printed = io.StringIO()
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "anowon-brief.json")
            with self.cli(prepare=lambda *x, **k: {"design_brief": brief}, stdout=printed):
                precon.design_cli(helpers.cdb(), helpers.model(), args(path, brief_only=True))
            with open(path, encoding="utf-8") as f:
                self.assertEqual(json.load(f), brief)
        self.assertIn("Main plan: Rogues connect", printed.getvalue())
        self.assertIn("--brief " + path, printed.getvalue())

    def test_the_printed_follow_up_keeps_every_option(self):
        brief = helpers.design_state()["design_mode"]["design_brief"]
        printed = io.StringIO()
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "b.json")
            with self.cli(prepare=lambda *x, **k: {"design_brief": brief}, stdout=printed):
                precon.design_cli(helpers.cdb(), helpers.model(),
                                  args(path, commander="Rin and Seri, Inseparable", brief_only=True, bracket=3,
                                       max_price=50.0, signal="art", partner=None))
        out = printed.getvalue()
        self.assertIn("precon.py 'Rin and Seri, Inseparable' --design --bracket 3 --max-price 50 --signal art "
                      "--brief " + path, out)

    def test_brief_file_is_the_build_brief(self):
        seen, st = {}, helpers.design_state()
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "b.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"main_plan": "edited", "twists": [], "big_moments": [], "anchors": []}, f)
            printed = io.StringIO()
            with self.cli(run=lambda *x, **k: seen.update(k) or copy.deepcopy(st), stdout=printed):
                precon.design_cli(helpers.cdb(), helpers.model(), args(brief=path))
        self.assertEqual(seen["design_brief"]["main_plan"], "edited")
        written = sorted(os.listdir(self.reviews))  # the review and the feedback form, under review.ROOT
        self.assertEqual(len(written), 2)
        main = next(n for n in written if not n.endswith("-feedback.md"))
        self.assertIn("Review: " + os.path.join(self.reviews, main), printed.getvalue())

    def test_out_writes_the_list_and_the_design_record(self):
        st = copy.deepcopy(helpers.design_state())
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "compare", "anowon.txt")
            with self.cli(run=lambda *x, **k: st):
                precon.design_cli(helpers.cdb(), helpers.model(), args(out))
            with open(out, encoding="utf-8") as f:
                lines = f.read().splitlines()
            with open(os.path.join(d, "compare", "anowon.design.json"), encoding="utf-8") as f:
                rec = json.load(f)
        self.assertEqual(lines[0], "1 Anowon, the Ruin Thief")
        self.assertEqual(sum(int(x.split(" ", 1)[0]) for x in lines), 100)
        self.assertEqual(rec["design_mode"]["concept"]["name"], "Library Heist")
        self.assertNotIn("card", rec["deck"][0])
        self.assertEqual([r["metric"] for r in rec["comparison"]][:2], ["Lands", "Creatures"])


class PreconCli(unittest.TestCase):
    def main(self, argv):
        from tests import test_tune
        _, pool = test_tune.setup()
        reviews = tempfile.TemporaryDirectory()
        self.addCleanup(reviews.cleanup)
        with mock.patch.object(sys, "argv", ["precon.py"] + argv), \
                mock.patch.object(precon.builder, "candidate_pool", lambda *a, **k: copy.deepcopy(pool)), \
                mock.patch.object(precon.builder, "find_combos", return_value=[]), \
                mock.patch.object(precon, "design_cli", side_effect=AssertionError("Design mode ran")), \
                mock.patch.object(review, "ROOT", reviews.name), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return precon.main()

    def test_a_swap_in_the_review_loop_is_the_players_pick(self):
        st = copy.deepcopy(helpers.precon_state())
        old = next(e for e in st["deck"] if e["slot"] == "synergy")
        answers = iter([old["name"], "1", ""])
        with mock.patch.object(precon, "ask", lambda *a, **k: next(answers)), contextlib.redirect_stdout(io.StringIO()):
            deck = precon.review_loop(helpers.cdb(), helpers.model(), st["info"], st["skel"], st["deck"], st["pool"], 2)
        new = next(e for e in deck if e.get("replaced") == old["name"])
        self.assertEqual((new["tag"], new["cut_by_hand"]), ("pick", [old["name"]]))  # Tune never undoes it

    def test_tune_out_records_the_tuned_bracket_and_target(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "anowon.txt")
            self.main(["Anowon, the Ruin Thief", "--yes", "--bracket", "2", "--tune", "3", "--out", out])
            with open(os.path.join(d, "anowon.json"), encoding="utf-8") as f:
                rec = json.load(f)
        self.assertEqual((rec["bracket"], rec["tuned"]["bracket"]), (3, 3))
        lands = next(r for r in rec["report"]["comparison"] if r["metric"] == "Lands")
        self.assertEqual(lands["precon_range"], [35, 37])

    def playtest_main(self, argv, out):
        calls = []

        def fake(cdb, model, state, target=None, fix=True, keep=(), recheck=None, progress=None, P=None):
            calls.append({"target": target, "P": P})
            return helpers.fake_playtest(state, target=target if target is not None else 0.6)

        with mock.patch.object(precon.reslot, "run", fake):
            self.main(argv)
        with open(os.path.splitext(out)[0] + ".json", encoding="utf-8") as f:
            return json.load(f), calls

    def test_no_playtest_skips_it(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "anowon.txt")
            rec, calls = self.playtest_main(["Anowon, the Ruin Thief", "--yes", "--no-playtest", "--out", out], out)
        self.assertEqual(calls, [])
        self.assertNotIn("playtest", rec)

    def test_the_default_run_playtests_and_the_json_carries_the_record(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "anowon.txt")
            printed = io.StringIO()
            with mock.patch.object(precon.reslot, "run", lambda cdb, model, state, **kw: helpers.fake_playtest(
                    state, target=kw.get("target") or 0.6)), contextlib.redirect_stdout(printed), \
                    mock.patch.object(sys, "argv", ["precon.py", "Anowon, the Ruin Thief", "--yes", "--target", "0.7",
                                                    "--out", out]):
                from tests import test_tune
                _, pool = test_tune.setup()
                with mock.patch.object(precon.builder, "candidate_pool", lambda *a, **k: copy.deepcopy(pool)), \
                        mock.patch.object(precon.builder, "find_combos", return_value=[]), \
                        mock.patch.object(review, "ROOT", tempfile.mkdtemp()):
                    precon.main()
            with open(os.path.join(d, "anowon.json"), encoding="utf-8") as f:
                rec = json.load(f)
        text = printed.getvalue()
        self.assertIn("Playtest:", text)
        self.assertIn("(simulated", text)
        self.assertIn("A code model of your deck against three average opponents.", text)
        self.assertEqual(rec["playtest"]["target"], 0.7)
        self.assertTrue(rec["playtest"]["swaps"])
        self.assertNotIn("deck", rec["playtest"])
        self.assertIn(rec["playtest"]["swaps"][0]["add"], [e["name"] for e in rec["deck"]])  # the swap is in the list

    def test_design_and_tune_together_are_refused(self):
        with self.assertRaises(SystemExit):
            self.main(["Anowon, the Ruin Thief", "--design", "--tune", "3"])


if __name__ == "__main__":
    unittest.main()
