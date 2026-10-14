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
from pcb import designer, designmode, preferences
from tests import helpers


class DesignOut(unittest.TestCase):
    def test_out_writes_the_list_and_the_design_record(self):
        st = copy.deepcopy(helpers.design_state())
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "compare", "anowon.txt")
            a = argparse.Namespace(commander="Anowon, the Ruin Thief", partner=None, bracket=2, max_price=25.0,
                                   signal="none", out=out)
            with mock.patch.object(designmode, "run", lambda *x, **k: st), \
                    mock.patch.object(designer, "available", lambda: (True, None)), \
                    mock.patch.object(designer, "load_env", lambda path: None), \
                    mock.patch.object(preferences, "Memory", lambda: types.SimpleNamespace(craft_block=lambda: "")), \
                    contextlib.redirect_stdout(io.StringIO()):
                precon.design_cli(helpers.cdb(), helpers.model(), a)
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
