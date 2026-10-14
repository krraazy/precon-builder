"""Code-verified grounding for Design mode: the concept, pool depth per job (F1), resonance and baggage (F2, F3).
Offline: no arts.db, no Claude."""
import copy
import unittest
from unittest import mock

from pcb import builder, discover, flavor_eval, grounding, identity
from tests import helpers

NO_ARTS = "/nonexistent/arts.db"


class Grounding(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info = builder.analyze_commander(helpers.cdb(), "Anowon, the Ruin Thief")
        cls.brief = identity.normalize(helpers.FAKE_IDENTITY)
        cls.printings = flavor_eval.Printings(NO_ARTS)
        cls.concept = grounding.build_concept(cls.info, cls.brief, discover.FlavorIndex(NO_ARTS))

    def check(self, brief, grade=None):
        return grounding.check_depth(helpers.cdb(), self.info, brief, 2, 25.0, self.concept, self.printings,
                                     **({"grade": grade} if grade else {}))

    def test_concept_comes_from_the_brief_and_the_commanders_set(self):
        c = self.concept
        self.assertEqual(c["commander"], "Anowon, the Ruin Thief")
        self.assertEqual(c["setting"]["sets"], [self.info["card"]["set_code"].upper()])
        self.assertEqual([x["term"] for x in c["excluded"]], ["Phyrexian"])
        self.assertIn("thief", [t["term"] for t in c["terms"]])
        self.assertEqual(c["types"], ["Rogue", "Vampire"])

    def test_a_thin_job_lightens_the_direction_and_its_target(self):
        brief = copy.deepcopy(self.brief)
        next(j for j in brief["jobs"] if j["id"] == "evasion")["min"] = 999
        out, depth, limitations = self.check(brief)
        evasion = next(j for j in out["jobs"] if j["id"] == "evasion")
        self.assertEqual(out["directions"]["chosen"], "C-light")
        self.assertEqual(evasion["min"], depth["jobs"]["evasion"])
        self.assertLess(evasion["min"], 999)
        self.assertGreaterEqual(evasion["max"], evasion["min"])
        self.assertTrue(any("evasion" in x.lower() and "C-light" in x for x in limitations))
        self.assertEqual(next(j for j in brief["jobs"] if j["id"] == "evasion")["min"], 999)  # input untouched

    def test_deep_jobs_change_nothing(self):
        out, depth, limitations = self.check(self.brief)
        self.assertEqual(out["directions"]["chosen"], "C")
        self.assertEqual(out["jobs"], self.brief["jobs"])
        self.assertFalse(any("C-light" in x for x in limitations))
        self.assertIn("evasion", depth["jobs"])
        self.assertNotIn("distinct_share", depth)  # needs the EDHREC top list (F7), which isn't passed: no fake 1.0
        self.assertNotIn("", depth["jobs"])  # a query with no job has nothing to check

    def test_unsafe_regexes_never_reach_grading(self):
        brief = copy.deepcopy(self.brief)
        brief["queries"] = [{"job": "evasion", "pipeline": "interaction", "why": "x",
                             "filter": {"oracle": r"(\w+\s?)+:"}}]
        grade = mock.Mock(return_value={"jobs": {}, "pool_depth": 0, "baggage_share": 0.0, "distinct_share": 0.0,
                                        "limitations": []})
        self.check(brief, grade)
        passed = grade.call_args[0][2] if grade.called else []
        self.assertEqual(passed, [])

    def test_resonance_and_baggage_are_attached(self):
        cands = [discover.new_entry(helpers.cdb(), helpers.card("Master Thief")),
                 discover.new_entry(helpers.cdb(), helpers.card("Phyrexian Rager"))]
        out = grounding.attach_resonance(cands, self.concept, self.printings)
        self.assertIn({"channel": "name", "match": "thief"}, out[0]["verified"])
        self.assertEqual(out[0]["baggage"], [])
        self.assertEqual(out[1]["baggage"][0]["term"], "Phyrexian")
        self.assertNotIn("verified", cands[0])  # inputs untouched


class Audit(unittest.TestCase):
    """F4/F6/F7: report-only deck metrics from flavor_eval.audit_deck."""

    def test_audit_reports_coverage_consistency_and_distinctness(self):
        st = helpers.design_state()
        concept = grounding.build_concept(st["info"], st["design_mode"]["identity"], discover.FlavorIndex(NO_ARTS))
        sig = [d["name"] for d in st["deck"] if d["slot"] == "synergy"][:4]
        base = [e for e in st["pool"] if e["primary"] != "land"]
        out = grounding.audit(st["deck"], concept, sig, base, flavor_eval.Printings(NO_ARTS))
        self.assertEqual(set(out), {"coverage", "coverage_target", "consistency", "distinct_share", "pass", "reasons",
                                    "key_cards"})
        self.assertEqual(out["coverage_target"], 0.6)
        self.assertGreater(out["consistency"], 0)
        self.assertIsNotNone(out["distinct_share"])  # the EDHREC top list is passed this time
        self.assertEqual(out["key_cards"], sig)
        self.assertFalse(any("baggage" in r for r in out["reasons"]))  # the report lists baggage per card already

    def test_audit_falls_back_to_the_best_themed_cards_without_signature_picks(self):
        st = helpers.design_state()
        concept = grounding.build_concept(st["info"], st["design_mode"]["identity"], discover.FlavorIndex(NO_ARTS))
        out = grounding.audit(st["deck"], concept, [], st["pool"], flavor_eval.Printings(NO_ARTS))
        self.assertEqual(len(out["key_cards"]), 5)
        self.assertGreater(out["consistency"], 0)


if __name__ == "__main__":
    unittest.main()
