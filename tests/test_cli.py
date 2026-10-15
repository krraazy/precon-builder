"""precon.py's Design CLI: --out writes the decklist and the design record. Offline: designmode.run is faked."""
import argparse
import contextlib
import copy
import io
import json
import os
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
            with open(path) as f:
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
            with open(path, "w") as f:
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
            with open(out) as f:
                lines = f.read().splitlines()
            with open(os.path.join(d, "compare", "anowon.design.json")) as f:
                rec = json.load(f)
        self.assertEqual(lines[0], "1 Anowon, the Ruin Thief")
        self.assertEqual(sum(int(x.split(" ", 1)[0]) for x in lines), 100)
        self.assertEqual(rec["design_mode"]["concept"]["name"], "Library Heist")
        self.assertNotIn("card", rec["deck"][0])
        self.assertEqual([r["metric"] for r in rec["comparison"]][:2], ["Lands", "Creatures"])


if __name__ == "__main__":
    unittest.main()
