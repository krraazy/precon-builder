"""Code-verified grounding for Design mode: the concept, pool depth per job (F1), resonance and baggage (F2, F3).
Offline: no arts.db, no Claude."""
import copy
import os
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

    def grade(self, brief, grade=None):
        return grounding.grade_directions(helpers.cdb(), self.info, brief, 2, 25.0, self.concept, self.printings,
                                          **({"grade": grade} if grade else {}))

    @staticmethod
    def depths(**jobs):
        """A fake one-pass grader that reports these job depths."""
        return mock.Mock(return_value={"jobs": {j: {"depth": n, "sample": []} for j, n in jobs.items()},
                                       "pool_depth": 100, "baggage_share": 0.0, "distinct_share": 0.0,
                                       "limitations": []})

    def test_concept_comes_from_the_brief_and_the_commanders_set(self):
        c = self.concept
        self.assertEqual(c["commander"], "Anowon, the Ruin Thief")
        self.assertEqual(c["setting"], {"sets": [], "families": []})
        self.assertIsNone(c["world"])  # no arts.db in this test
        self.assertEqual([x["term"] for x in c["excluded"]], ["Phyrexian"])
        self.assertIn("thief", [t["term"] for t in c["terms"]])
        self.assertEqual(c["types"], ["Rogue", "Vampire"])

    def test_a_thin_job_lightens_the_direction_and_its_target(self):
        brief = copy.deepcopy(self.brief)
        next(j for j in brief["jobs"] if j["id"] == "evasion")["min"] = 999
        out, depth, grades, limitations = self.grade(brief)
        evasion = next(j for j in out["jobs"] if j["id"] == "evasion")
        self.assertEqual(out["directions"]["chosen"], "C-light")
        self.assertEqual(evasion["min"], depth["jobs"]["evasion"])
        self.assertLess(evasion["min"], 999)
        self.assertGreaterEqual(evasion["max"], evasion["min"])
        self.assertTrue(any("evasion" in x.lower() and "C-light" in x for x in limitations))
        self.assertEqual(next(j for j in brief["jobs"] if j["id"] == "evasion")["min"], 999)  # input untouched

    def test_deep_jobs_change_nothing(self):
        out, depth, grades, limitations = self.grade(self.brief)
        self.assertEqual(out["directions"]["chosen"], "C")
        self.assertEqual(out["jobs"], self.brief["jobs"])
        self.assertEqual(out["queries"], self.brief["queries"])  # the job-less flavor query stays
        self.assertFalse(any("-light" in x for x in limitations))
        self.assertIn("evasion", depth["jobs"])
        self.assertNotIn("distinct_share", depth)  # needs the EDHREC top list (F7), which isn't passed: no fake 1.0
        self.assertNotIn("", depth["jobs"])  # a query with no job has nothing to check
        self.assertEqual(grades["C"]["ungraded"], ["Mill payoffs"])  # no query: never thin

    def test_unsafe_regexes_never_reach_grading(self):
        brief = copy.deepcopy(self.brief)
        brief["queries"] = [{"job": "evasion", "pipeline": "interaction", "why": "x",
                             "filter": {"oracle": r"(\w+\s?)+:"}}]
        grade = self.depths()
        self.grade(brief, grade)
        passed = grade.call_args[0][2] if grade.called else []
        self.assertEqual(passed, [])

    def test_a_lower_ranked_direction_wins_when_the_higher_ones_are_thin(self):
        brief = copy.deepcopy(self.brief)
        for k in "AC":  # evasion is essential in A and C; B has no evasion job
            next(p for p in brief["directions"][k]["packages"] if p["id"] == "evasion")["essential"] = True
        grade = self.depths(evasion=1, rogue_bodies=70)
        out, depth, grades, limitations = self.grade(brief, grade)
        self.assertEqual(grade.call_count, 1)  # one pool pass for all three directions
        self.assertEqual(out["directions"]["chosen"], "B")
        self.assertEqual([k for k in "ABC" if grades[k]["feasible"]], ["B"])
        self.assertEqual({j["id"] for j in out["jobs"]}, {"rogue_bodies", "mill_payoffs"})
        self.assertEqual({q["job"] for q in out["queries"]}, {"rogue_bodies", ""})
        self.assertIn("Code chose B", out["directions"]["why"])

    def test_none_feasible_keeps_essential_minimums_and_reports_a_conflict(self):
        out, depth, grades, limitations = self.grade(copy.deepcopy(self.brief),
                                                     self.depths(evasion=1, rogue_bodies=2))
        jobs = {j["id"]: j for j in out["jobs"]}
        self.assertEqual(out["directions"]["chosen"], "C-light")  # the top-ranked one; its optional evasion lightened
        self.assertEqual((jobs["rogue_bodies"]["min"], jobs["evasion"]["min"]), (10, 1))
        self.assertEqual([c["what"] for c in grades["conflicts"]], ["Rogue bodies"])
        self.assertTrue(any(x.startswith("Conflict:") and "Rogue bodies" in x for x in limitations))

    def test_a_thin_win_path_job_is_a_conflict_and_keeps_its_target(self):
        brief = copy.deepcopy(self.brief)
        for k in "ABC":
            brief["directions"][k]["win_path"]["needs"] = ["evasion"]  # B has no evasion job: not checkable
        out, depth, grades, limitations = self.grade(brief, self.depths(evasion=1, rogue_bodies=70))
        self.assertEqual([k for k in "ABC" if grades[k]["feasible"]], [])
        self.assertEqual((grades["C"]["checkable"], grades["B"]["checkable"]), (True, False))
        self.assertEqual(next(j for j in out["jobs"] if j["id"] == "evasion")["min"], 4)
        self.assertEqual([c["what"] for c in grades["conflicts"]], ["Evasion"])  # no false "names nothing" conflict
        self.assertEqual(out["directions"]["chosen"], "C")

    def test_a_win_path_needs_something_code_can_check(self):
        out, depth, grades, limitations = self.grade(copy.deepcopy(self.brief),
                                                     self.depths(evasion=50, rogue_bodies=70))
        self.assertTrue(grades["C"]["win_ok"])  # needs ["commander"]: the engine is the threat
        brief = copy.deepcopy(self.brief)
        brief["directions"]["C"]["win_path"]["needs"] = ["no_such_job"]
        out, depth, grades, limitations = self.grade(brief, self.depths(evasion=50, rogue_bodies=70))
        self.assertFalse(grades["C"]["checkable"])
        self.assertEqual(out["directions"]["chosen"], "A")  # ranking C, A, B
        self.assertIn("C ranked higher, but its win path names nothing code can check", out["directions"]["why"])
        self.assertNotIn("pool check", out["directions"]["why"])  # C's card pool was fine

    def test_grades_no_longer_require_a_twist_package(self):
        out, depth, grades, limitations = self.grade(copy.deepcopy(self.brief),
                                                     self.depths(evasion=50, rogue_bodies=70))
        self.assertNotIn("twist", grades["C"])
        self.assertFalse(any("twist" in x for x in limitations))

    def test_resonance_and_baggage_are_attached(self):
        cands = [discover.new_entry(helpers.cdb(), helpers.card("Master Thief")),
                 discover.new_entry(helpers.cdb(), helpers.card("Phyrexian Rager"))]
        out = grounding.attach_resonance(cands, self.concept, self.printings, discover.FlavorIndex(NO_ARTS))
        self.assertIn({"channel": "name", "match": "thief"}, out[0]["verified"])
        self.assertEqual(out[0]["baggage"], [])
        self.assertEqual(out[1]["baggage"][0]["term"], "Phyrexian")
        self.assertNotIn("verified", cands[0])  # inputs untouched


class Factions(unittest.TestCase):
    """A card that shares a faction watermark with the commander says so, like world: evidence, never a theme link."""

    @classmethod
    def setUpClass(cls):
        from tests.test_discover import fake_arts
        cls.info = builder.analyze_commander(helpers.cdb(), "Anowon, the Ruin Thief")
        thief, rager = helpers.card("Master Thief"), helpers.card("Phyrexian Rager")
        cls.flavor = discover.FlavorIndex(fake_arts([
            (cls.info["card"]["oracle_id"], "ZNR", "dimir"), (thief["oracle_id"], "M19", "dimir"),
            (rager["oracle_id"], "APC", "phyrexian")]))
        cls.cands = [discover.new_entry(helpers.cdb(), thief), discover.new_entry(helpers.cdb(), rager)]

    def test_the_concept_carries_the_commanders_factions(self):
        concept = grounding.build_concept(self.info, identity.normalize(helpers.FAKE_IDENTITY), self.flavor)
        self.assertEqual(concept["factions"], ["dimir"])

    def test_a_shared_faction_is_attached(self):
        concept = grounding.build_concept(self.info, identity.normalize(helpers.FAKE_IDENTITY), self.flavor)
        out = grounding.attach_resonance(self.cands, concept, flavor_eval.Printings(NO_ARTS), self.flavor)
        self.assertEqual(out[0]["faction"], ["dimir"])
        self.assertIsNone(out[1]["faction"])

    def test_a_faction_alone_is_not_on_concept(self):
        self.assertFalse(grounding.on_concept({"faction"}))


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

    def test_low_density_is_descriptive_not_a_failure(self):
        st = helpers.design_state()
        brief = copy.deepcopy(st["design_mode"]["identity"])
        brief["concept"] = {}  # no concept words: almost nothing matches
        concept = grounding.build_concept(st["info"], brief, discover.FlavorIndex(NO_ARTS))
        deck = [dict(d, T=0) if "T" in d else d for d in st["deck"]]
        out = grounding.audit(deck, concept, [], st["pool"], flavor_eval.Printings(NO_ARTS))
        self.assertLess(out["coverage"], out["coverage_target"] - 0.15)
        self.assertFalse(any(r.startswith("coverage") for r in out["reasons"]))  # spec K: never a failure reason


@unittest.skipUnless(os.path.exists(discover.ARTS_DB), "needs data/arts.db (scripts/fetch_arts.py)")
class World(unittest.TestCase):
    """P2: "the commander's world" = the family of its first printing in an expansion (or an expansion's Commander
    set). Core sets, masters, Secret Lair, promos and standalone Commander products are not worlds."""

    @classmethod
    def setUpClass(cls):
        cls.flavor = discover.FlavorIndex()

    def world(self, name):
        return self.flavor.origin(helpers.card(name)["oracle_id"])

    def test_first_real_printing_decides_the_world(self):
        self.assertEqual(self.world("Rashmi, Eternities Crafter"), "KLD")  # the card DB says DSC
        self.assertEqual(self.world("Anowon, the Ruin Thief"), "ZNR")      # ZNC belongs to ZNR
        self.assertEqual(self.world("Ygra, Eater of All"), "BLB")
        self.assertIsNone(self.world("Meren of Clan Nel Toth"))            # C15 is a product, not a world
        self.assertIsNone(self.world("Sol Ring"))                          # first printed in a core set

    def test_concept_uses_the_commanders_world(self):
        info = builder.analyze_commander(helpers.cdb(), "Rashmi, Eternities Crafter")
        c = grounding.build_concept(info, identity.normalize(helpers.FAKE_IDENTITY), self.flavor)
        self.assertEqual(c["world"], "KLD")
        self.assertEqual(c["setting"], {"sets": [], "families": []})  # flavor_eval's own home_setting stays off

    def test_world_cards_are_first_printed_there(self):
        members = self.flavor.world_members("BLB")
        self.assertIn(helpers.card("Ygra, Eater of All")["oracle_id"], members)
        self.assertNotIn(helpers.card("Sol Ring")["oracle_id"], members)


class Evidence(unittest.TestCase):
    """P2: theme evidence (name, flavor text, quoted speaker, names the commander) is kept apart from weak signals
    (world, creature type, a keyword in rules text)."""

    def test_only_real_theme_channels_count_as_on_concept(self):
        self.assertTrue(grounding.on_concept(["name"], None))
        self.assertTrue(grounding.on_concept(["flavor_text", "type"], None))
        self.assertFalse(grounding.on_concept(["type"], None))
        self.assertFalse(grounding.on_concept(["rules_keyword", "type"], None))
        self.assertFalse(grounding.on_concept([], None))
        self.assertTrue(grounding.on_concept([], 3))  # the scorer's own theme judgment still counts

    def test_rules_hits_are_labelled_as_keyword_matches(self):
        concept = flavor_eval.make_concept("Ygra, Eater of All", terms=["Food"])
        out = grounding.attach_resonance([discover.new_entry(helpers.cdb(), helpers.card("Gilded Goose"))], concept,
                                         flavor_eval.Printings(NO_ARTS), discover.FlavorIndex(NO_ARTS))
        self.assertIn("rules_keyword", [c["channel"] for c in out[0]["verified"]])
        self.assertNotIn("rules", [c["channel"] for c in out[0]["verified"]])
        self.assertIsNone(out[0]["world"])


if __name__ == "__main__":
    unittest.main()
