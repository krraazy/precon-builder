"""Design mode's scoring, assembly and curation. Fake clients and no combo lookups: offline, no key, no cost."""
import collections
import copy
import json
import tempfile
import unittest
from unittest import mock

from pcb import builder, curate, discover
from tests import helpers
from tests.helpers import FakeClient, block


def anowon_discovery():
    cdb, model = helpers.cdb(), helpers.model()
    info = builder.analyze_commander(cdb, "Anowon, the Ruin Thief")
    builder.resolve_theme(cdb, info, None)
    out = discover.discover(cdb, model, info, helpers.FAKE_IDENTITY, 2, 25.0, discover.FlavorIndex("/nonexistent"),
                            fetch_theme=lambda s, t: None)
    return info, out


class Scoring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info, cls.found = anowon_discovery()
        cls.cands = cls.found["candidates"]

    def score(self, answer, cands=None):
        with tempfile.TemporaryDirectory() as d:
            return curate.score_candidates(helpers.FAKE_IDENTITY, cands or self.cands, "",
                                           FakeClient([block("text", json.dumps(answer))]), d)

    def test_total_formula(self):
        self.assertEqual(curate.total(5, 5, 5, 5), 40.0)
        self.assertEqual(curate.total(0, 0, 0, 0), 0.0)
        self.assertEqual(curate.total(4, 3, 2, 1), 24.4)

    def test_popularity_never_changes_a_total(self):
        a, b = copy.deepcopy(self.cands[0]), copy.deepcopy(self.cands[1])
        a.update(incl_best=0.95, lift=9.0, all_incl=0.9)
        b.update(incl_best=0.0, lift=0.0, all_incl=0.0)
        same = {"M": 3, "T": 4, "R": 2, "D": 1, "jobs": [], "evidence": ["rules"], "reason": "r"}
        out = self.score({"scores": [dict(same, name=a["name"]), dict(same, name=b["name"])]}, [a, b])
        self.assertEqual(out["scored"][0]["total"], out["scored"][1]["total"])

    def test_clamps_drops_unknown_and_logs_missing(self):
        answer = {"scores": [
            {"name": self.cands[0]["name"], "M": 7, "T": -1, "R": "x", "D": 2, "jobs": ["evasion", "bogus"],
             "evidence": ["rules", "vibes"], "reason": "r"},
            {"name": "Not A Candidate", "M": 5, "T": 5, "R": 5, "D": 5, "jobs": [], "evidence": [], "reason": "r"},
            {"name": self.cands[0]["name"], "M": 1, "T": 1, "R": 1, "D": 1, "jobs": [], "evidence": [], "reason": "dupe"}]}
        out = self.score(answer)
        self.assertEqual(len(out["scored"]), 1)
        s = out["scored"][0]
        self.assertEqual((s["M"], s["T"], s["R"], s["D"]), (5, 0, 0, 2))
        self.assertEqual((s["jobs"], s["evidence"]), (["evasion"], ["rules"]))
        text = " ".join(out["limitations"])
        self.assertIn("Not A Candidate", text)
        self.assertIn("got no score", text)

    def test_front_face_name_matches(self):
        dfc = next(c for c in helpers.cdb().by_id.values() if " // " in c["name"] and c.get("front_name"))
        entry = discover.new_entry(helpers.cdb(), dfc)
        answer = {"scores": [{"name": dfc["front_name"], "M": 3, "T": 3, "R": 3, "D": 3, "jobs": [],
                              "evidence": ["rules"], "reason": "r"}]}
        out = self.score(answer, [entry])
        self.assertEqual(out["scored"][0]["name"], dfc["name"])

    def test_prompt_shows_evidence_without_making_it_a_score(self):
        p = curate.score_prompt(helpers.FAKE_IDENTITY, self.cands)
        self.assertIn("found by", p)
        self.assertIn("EDHREC: in", p)
        self.assertIn("never as a reason by themselves", curate.SCORE_SYSTEM)
        self.assertIn("rogue_bodies", p)


if __name__ == "__main__":
    unittest.main()
