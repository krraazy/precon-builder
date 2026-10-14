"""Revisions, memory, swap impact and comment revisions through the web API. Offline; temp user data."""
import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("PCB_NO_VENV", "1")
import app  # noqa: E402  (loads the card DB once, ~1s)
from pcb import taste  # noqa: E402

WARN = [{"text": "Removal 8 → 7, below the range (precons 8–10)", "level": "warn"}]


class AppCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        for p in self.patches():
            p.start()
            self.addCleanup(p.stop)

    def patches(self):
        return [mock.patch.object(app, "prefetch_images", lambda urls: None),
                mock.patch.object(app, "TASTE", taste.Taste(os.path.join(self.tmp.name, "taste.jsonl"))),
                mock.patch.object(app.builder, "find_combos", return_value=[]),
                mock.patch.object(app.designer, "available", lambda: (True, None))]

    def build(self, **kw):
        body = {"commander": "Anowon, the Ruin Thief", "bracket": 2, "max_price": 25, "creativity": 0}
        body.update(kw)
        return app.api_build(body)

    def synergy_card(self, payload):
        return next(e for e in payload["deck"] if e["slot"] == "synergy")


class Impact(AppCase):
    def test_alternatives_carry_impact_notes(self):
        b = self.build()
        card = self.synergy_card(b)
        with mock.patch.object(app.impact, "notes", return_value=WARN):
            alts = app.api_alternatives({"build_id": b["build_id"], "name": card["name"]})["alternatives"]
        self.assertTrue(alts)
        self.assertTrue(all(a["impact"] == WARN for a in alts))

    def test_swap_stores_impact_on_the_new_row(self):
        b = self.build()
        card = self.synergy_card(b)
        alt = app.api_alternatives({"build_id": b["build_id"], "name": card["name"]})["alternatives"][0]
        combo = {"cards": [alt["name"], "Anowon, the Ruin Thief"], "produces": ["Infinite mill"], "size": 2,
                 "infinite": True}
        with mock.patch.object(app.impact, "notes", return_value=WARN), \
                mock.patch.object(app.builder, "find_combos", return_value=[combo]):
            out = app.api_swap({"build_id": b["build_id"], "old": card["name"], "new": alt["name"], "tag": "proven"})
        row = next(e for e in out["deck"] if e["name"] == alt["name"])
        self.assertEqual(row["impact"][0], WARN[0])
        self.assertIn("Completes a 2-card combo", row["impact"][1]["text"])

    def test_rows_without_impact_have_an_empty_list(self):
        b = self.build()
        self.assertTrue(all(e["impact"] == [] for e in b["deck"]))


if __name__ == "__main__":
    unittest.main()
