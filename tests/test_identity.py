"""Identity stage: prompt, schema answer and normalization. Fake client: no network, no key, no cost."""
import collections
import copy
import json
import tempfile
import unittest

from pcb import builder, identity
from tests import helpers
from tests.helpers import FakeClient, block


class Prompt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info = builder.analyze_commander(helpers.cdb(), "Anowon, the Ruin Thief")

    def test_content_has_art_rules_text_flavor_and_signal(self):
        content = identity.build_content(self.info, 2, 25.0, signal="art", art=b"\xff\xd8jpeg",
                                         flavor_text="Ruins whisper.")
        self.assertEqual([b["type"] for b in content], ["image", "text"])
        self.assertEqual(content[0]["source"]["media_type"], "image/jpeg")
        text = content[1]["text"]
        self.assertIn("Rogues you control deal combat damage", text)
        self.assertIn("Ruins whisper.", text)
        self.assertIn(identity.SIGNAL_TEXT["art"], text)
        self.assertIn("Bracket 2", text)

    def test_no_art_means_text_only(self):
        content = identity.build_content(self.info)
        self.assertEqual([b["type"] for b in content], ["text"])
        self.assertIn("art isn't available", content[0]["text"])

    def test_player_text_matches_the_old_signal_line_when_the_brief_is_empty(self):
        for sig in (None, "art", "theme:Dragons"):
            kind, theme = identity.parse_signal(sig)
            old = identity.SIGNAL_TEXT["theme"] % theme if kind == "theme" else identity.SIGNAL_TEXT[kind]
            self.assertEqual(identity.player_text(sig, None), old)
            self.assertEqual(identity.player_text(sig, {}), old)

    def test_player_text_with_a_brief(self):
        text = identity.player_text(None, {"draws": "lore", "style": "grind", "avoid": "stax"})
        self.assertEqual(text.split("\n"), [identity.SIGNAL_TEXT["lore"], "Play style: grind for value.", "Avoid: stax"])
        text = identity.player_text(None, {"style": "wide"})
        self.assertEqual(text.split("\n")[0], "The player isn't drawn to one thing in particular.")

    def test_craft_block_follows_the_player(self):
        text = identity.build_content(self.info, 2, 25.0, "art", None, "", craft="# Craft lessons\n- x")[-1]["text"]
        self.assertIn(identity.SIGNAL_TEXT["art"] + "\n\n# Craft lessons\n- x", text)

    def test_parse_signal(self):
        cases = {"art": ("art", ""), "theme:Dragons": ("theme", "Dragons"), "theme:": ("none", ""),
                 "bogus": ("none", ""), None: ("none", "")}
        for raw, want in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(identity.parse_signal(raw), want)


class Normalize(unittest.TestCase):
    def test_jobs_and_queries_are_cleaned(self):
        raw = copy.deepcopy(helpers.FAKE_IDENTITY)
        raw["jobs"] = ([{"id": "Food Makers!", "name": "Food makers", "description": "d", "min": 12, "max": 8},
                        {"id": "food_makers", "name": "dupe", "description": "d", "min": 1, "max": 2}]
                       + [{"id": "j%d" % i, "name": "J", "description": "d", "min": 1, "max": 99} for i in range(10)])
        raw["queries"] = [{"job": "Food Makers!", "pipeline": "flavor", "why": "w", "filter": {"name": "x"}}] * 24
        out = identity.normalize(raw)
        self.assertEqual(out["jobs"][0], {"id": "food_makers", "name": "Food makers", "description": "d",
                                          "min": 12, "max": 12, "directions": ["A", "B", "C"], "package": "",
                                          "part": "support", "essential": False})
        self.assertEqual(len(out["jobs"]), identity.MAX_JOBS)  # jobs without directions count for all three
        self.assertEqual(out["jobs"][1]["max"], 30)
        self.assertEqual(len(out["queries"]), identity.MAX_QUERIES)
        self.assertEqual(out["queries"][0]["job"], "food_makers")

    def test_concept_is_required_and_defaults_when_missing(self):
        self.assertIn("concept", identity.SCHEMA["required"])
        self.assertIn("excluded", identity.SCHEMA["properties"]["concept"]["required"])
        raw = copy.deepcopy(helpers.FAKE_IDENTITY)
        del raw["concept"]
        self.assertEqual(identity.normalize(raw)["concept"],
                         {"terms": [], "types": [], "characters": [], "excluded": []})
        self.assertEqual(identity.normalize(helpers.FAKE_IDENTITY)["concept"]["excluded"][0]["term"], "Phyrexian")
        self.assertIn("excluded", identity.SYSTEM)

    def test_query_with_unknown_job_keeps_running(self):
        out = identity.normalize(helpers.FAKE_IDENTITY)
        self.assertEqual(out["queries"][2]["job"], "")
        self.assertEqual(len(out["queries"]), 3)

    def test_directions_are_cleaned_and_ranked(self):
        raw = copy.deepcopy(helpers.FAKE_IDENTITY)
        raw["directions"]["ranking"] = ["B", "B", "Z"]
        raw["directions"]["C"]["packages"].append("Old string package")
        raw["directions"]["C"]["essentials"].append({"id": "x", "what": "w", "kind": "bogus", "package": "nope"})
        raw["jobs"][2]["name"] = "Payoffs for milling"  # a name whose slug is not the id
        raw["directions"]["C"]["win_path"]["needs"] = ["Payoffs for milling", "Commander", "mill_payoffs"]
        out = identity.normalize(raw)
        d = out["directions"]
        self.assertEqual(d["ranking"], ["B", "C", "A"])
        self.assertEqual(d["chosen"], "B")  # provisional until grading picks
        self.assertIn({"id": "old_string_package", "name": "Old string package", "loop": "", "essential": False},
                      d["C"]["packages"])
        self.assertEqual(d["C"]["essentials"][-1], {"id": "x", "what": "w", "kind": "tone", "package": ""})
        self.assertEqual(d["C"]["win_path"]["needs"], ["mill_payoffs", "commander"])  # job names become ids, deduped
        self.assertEqual(raw["directions"]["ranking"], ["B", "B", "Z"])  # input untouched

    def test_jobs_carry_directions_package_part_and_essential(self):
        jobs = {j["id"]: j for j in identity.normalize(helpers.FAKE_IDENTITY)["jobs"]}
        self.assertEqual(jobs["evasion"]["directions"], ["A", "C"])
        self.assertTrue(jobs["rogue_bodies"]["essential"])  # its package is essential
        self.assertFalse(jobs["evasion"]["essential"])
        self.assertEqual(jobs["mill_payoffs"]["part"], "payoff")

    def test_a_package_an_essential_names_becomes_essential(self):
        raw = copy.deepcopy(helpers.FAKE_IDENTITY)
        raw["directions"]["C"]["essentials"].append({"id": "slip", "what": "unblockable thieves", "kind": "interaction",
                                                     "package": "evasion"})
        out = identity.normalize(raw)
        self.assertTrue(next(p for p in out["directions"]["C"]["packages"] if p["id"] == "evasion")["essential"])
        self.assertTrue({j["id"]: j for j in out["jobs"]}["evasion"]["essential"])

    def test_a_query_may_name_its_job_by_display_name(self):
        raw = copy.deepcopy(helpers.FAKE_IDENTITY)
        raw["jobs"][2] = dict(raw["jobs"][2], id="payoffs")  # its name stays "Mill payoffs"
        raw["queries"] = [dict(raw["queries"][0], job="Mill payoffs"), dict(raw["queries"][0], job="nobody")]
        out = identity.normalize(raw)
        self.assertEqual([q["job"] for q in out["queries"]], ["payoffs", ""])  # so grading can measure the job

    def test_an_essential_may_name_its_package_by_display_name(self):
        raw = copy.deepcopy(helpers.FAKE_IDENTITY)
        raw["directions"]["C"]["essentials"].append({"id": "steal", "what": "stealing", "kind": "package",
                                                     "package": "theft"})  # C's package "mill" is named "theft"
        out = identity.normalize(raw)
        self.assertEqual(out["directions"]["C"]["essentials"][-1]["package"], "mill")
        self.assertTrue(next(p for p in out["directions"]["C"]["packages"] if p["id"] == "mill")["essential"])

    def test_unknown_job_letters_parts_and_packages_are_dropped_and_names_resolve(self):
        raw = copy.deepcopy(helpers.FAKE_IDENTITY)
        raw["jobs"] += [{"id": "odd", "name": "Odd", "description": "d", "min": 1, "max": 2,
                         "directions": ["C", "Z"], "package": "no_such_package", "part": "finisher"},
                        {"id": "elsewhere", "name": "Elsewhere", "description": "d", "min": 1, "max": 2,
                         "directions": ["B"], "package": "evasion", "part": "payoff"},
                        {"id": "named", "name": "Named", "description": "d", "min": 1, "max": 2,
                         "directions": ["C"], "package": "theft", "part": "payoff"}]
        jobs = {j["id"]: j for j in identity.normalize(raw)["jobs"]}
        self.assertEqual((jobs["odd"]["directions"], jobs["odd"]["package"], jobs["odd"]["part"],
                          jobs["odd"]["essential"]), (["C"], "", "support", False))
        self.assertEqual(jobs["elsewhere"]["package"], "")  # evasion is a package of A and C, not of B
        self.assertEqual(jobs["named"]["package"], "mill")  # C's package named "theft" has the id "mill"

    def test_caps_per_direction_and_in_total(self):
        raw = copy.deepcopy(helpers.FAKE_IDENTITY)
        raw["jobs"] = [{"id": "c%d" % i, "name": "C", "description": "d", "min": 1, "max": 2, "directions": ["C"],
                        "package": "", "part": "support"} for i in range(10)]
        raw["jobs"] += [{"id": "a%d" % i, "name": "A", "description": "d", "min": 1, "max": 2, "directions": ["A"],
                         "package": "", "part": "support"} for i in range(10)]
        out = identity.normalize(raw)
        per = collections.Counter(x for j in out["jobs"] for x in j["directions"])
        self.assertEqual(per["C"], identity.MAX_JOBS)
        self.assertEqual(len(out["jobs"]), identity.MAX_TOTAL_JOBS)  # 8 C jobs, then A jobs up to 14

    def test_each_direction_carries_a_design_brief(self):
        props = identity.SCHEMA["properties"]["directions"]["properties"]["C"]["properties"]
        for k in ("main_plan", "twists", "big_moments", "anchors"):
            self.assertIn(k, props)
        self.assertNotIn("twist", props["packages"]["items"]["properties"])  # the old off-type package flag is gone
        d = identity.normalize(helpers.FAKE_IDENTITY)["directions"]
        self.assertEqual(d["C"]["twists"][0]["cards"], ["Maddening Cacophony"])
        self.assertEqual(d["A"]["twists"], [])  # zero twists is allowed
        self.assertIn("about a quarter of WotC precons have none", identity.SYSTEM)
        self.assertNotIn("at least one twist", identity.SYSTEM)

    def test_directions_carry_no_self_grading(self):
        props = identity.SCHEMA["properties"]["directions"]["properties"]["C"]
        self.assertNotIn("checks", props["properties"])
        self.assertNotIn("checks", props["required"])
        self.assertNotIn("six checks", identity.SYSTEM)

    def test_invented_brief_cards_are_dropped(self):
        brief = identity.normalize(helpers.FAKE_IDENTITY)
        brief["directions"]["C"]["big_moments"].append({"card": "Grumbletooth the Imaginary", "why": "w"})
        brief["directions"]["C"]["twists"].append({"how": "", "cards": []})  # its note names no card
        brief["directions"]["C"]["anchors"][0]["card"] = "guul draz assassin"
        out, lims = identity.drop_unknown_cards(helpers.cdb(), brief)
        self.assertEqual([m["card"] for m in out["directions"]["C"]["big_moments"]], ["Thieves' Guild Enforcer"])
        self.assertEqual(out["directions"]["C"]["anchors"][0]["card"], "Guul Draz Assassin")
        self.assertTrue(any("Grumbletooth" in x for x in lims))
        self.assertFalse(any("how" in x for x in lims), lims)

    def test_invented_interaction_cards_are_dropped(self):
        brief = identity.normalize(helpers.FAKE_IDENTITY)
        brief["directions"]["C"]["interactions"][0]["cards"].append("Grumbletooth the Imaginary")
        out, lims = identity.drop_unknown_cards(helpers.cdb(), brief)
        self.assertEqual(out["directions"]["C"]["interactions"][0]["cards"], ["Thieves' Guild Enforcer"])
        self.assertIn("Grumbletooth the Imaginary", lims[0])
        self.assertIn("Grumbletooth the Imaginary", brief["directions"]["C"]["interactions"][0]["cards"])


class Interpret(unittest.TestCase):
    def test_call_shape_and_missing_art_limitation(self):
        info = builder.analyze_commander(helpers.cdb(), "Anowon, the Ruin Thief")
        client = FakeClient([block("text", json.dumps(helpers.FAKE_IDENTITY))])
        with tempfile.TemporaryDirectory() as d:
            out = identity.interpret(info, 2, 25.0, client=client, cache_dir=d)
        self.assertEqual(out["identity"]["directions"]["chosen"], "C")
        self.assertEqual(client.calls[0]["output_config"]["format"]["schema"], identity.SCHEMA)
        self.assertEqual(client.calls[0]["system"], identity.SYSTEM)
        self.assertTrue(any("art" in x for x in out["limitations"]))
        self.assertFalse(out["call"]["cached"])

    def test_with_art_no_limitation(self):
        info = builder.analyze_commander(helpers.cdb(), "Anowon, the Ruin Thief")
        client = FakeClient([block("text", json.dumps(helpers.FAKE_IDENTITY))])
        with tempfile.TemporaryDirectory() as d:
            out = identity.interpret(info, art=b"jpeg", client=client, cache_dir=d)
        self.assertEqual(out["limitations"], [])


if __name__ == "__main__":
    unittest.main()
