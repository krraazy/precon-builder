"""Design mode end to end with fake Claude replies: stage order, draft fallback, failures. Offline."""
import copy
import json
import unittest
from unittest import mock

from pcb import claude, curate, designer, designmode, packages
from tests import helpers


class Run(unittest.TestCase):
    def test_full_run_reports_stages_in_order_and_totals_100(self):
        stages, calls = [], []
        st = helpers.run_fake_design(progress=lambda s, m: stages.append(s), calls_out=calls)
        self.assertEqual(stages, [s for s in designmode.STAGES if s != "reopen"])  # no check failed
        self.assertEqual(st["mode"], "design")
        self.assertEqual(1 + sum(d["qty"] for d in st["deck"]), 100)
        dm = st["design_mode"]
        self.assertTrue(dm["curated"])
        self.assertEqual(dm["concept"]["name"], "Library Heist")
        self.assertEqual(dm["report"]["total"], 100)
        self.assertEqual(set(dm["report"]["calls"]), {"identity", "scoring", "curation"})
        self.assertIn("A", dm["discovery"])
        self.assertEqual((dm["reopen"]["triggers"], dm["reopen"]["ran"], len(calls)), ([], False, 3))
        self.assertEqual(dm["reopen"]["essentials"], [])

    def test_curation_failure_keeps_the_draft(self):
        st = helpers.run_fake_design(curation_reply="refusal")
        dm = st["design_mode"]
        self.assertFalse(dm["curated"])
        self.assertTrue(any("Curation didn't run" in x for x in dm["report"]["limitations"]))
        self.assertEqual(dm["report"]["total"], 100)

    def test_signature_only_lists_cards_in_the_final_deck(self):
        in_deck = next(d["name"] for d in helpers.design_state()["deck"] if d["slot"] == "synergy")
        sig = [{"name": in_deck, "role": "r", "concept_link": "c", "over": ""},
               {"name": "Shadowspear", "role": "evasion", "concept_link": "mechanical only", "over": ""}]
        st = helpers.run_fake_design(curation_reply=dict(helpers.FAKE_CURATION, signature=sig))
        dm = st["design_mode"]
        self.assertEqual([s["name"] for s in dm["signature"]], [in_deck])
        self.assertTrue(any("Shadowspear" in x and "not in the final deck" in x for x in dm["report"]["limitations"]))

    def test_text_naming_a_rejected_card_is_flagged(self):
        in_deck = next(d["name"] for d in helpers.design_state()["deck"] if d["slot"] == "synergy")
        reply = dict(helpers.FAKE_CURATION,
                     identity=dict(helpers.FAKE_CURATION["identity"], core_loop="Connect, then Lightning Bolt them."),
                     changes=[{"cut": in_deck, "add": "Lightning Bolt", "job": "evasion", "why": "burn"}],
                     selections=[{"job": "evasion", "function": "f", "strongest": "Lightning Bolt",
                                  "most_thematic": "x", "balanced": "y", "chosen": "Lightning Bolt, Sol Ring", "why": "w",
                                  "tradeoff": "t"},
                                 {"job": "mill_payoffs", "function": "f", "strongest": "a", "most_thematic": "b",
                                  "balanced": "c", "chosen": in_deck, "why": "w", "tradeoff": "t"}])
        dm = helpers.run_fake_design(curation_reply=reply)["design_mode"]
        self.assertIn("Lightning Bolt", dm["selections"][0]["rejected"])
        self.assertIn("outside the color identity", dm["selections"][0]["rejected"])
        self.assertNotIn("rejected", dm["selections"][1])
        self.assertEqual(len(dm["concept"]["caveats"]), 1)
        self.assertIn("Lightning Bolt", dm["concept"]["caveats"][0])
        self.assertIn("outside the color identity", dm["concept"]["caveats"][0])

    def test_no_caveats_when_nothing_was_rejected(self):
        dm = helpers.design_state()["design_mode"]
        self.assertEqual(dm["concept"]["caveats"], [])

    def test_grounding_reaches_the_report(self):
        dm = helpers.design_state()["design_mode"]
        self.assertIn("evasion", dm["report"]["depth"]["jobs"])
        self.assertIsInstance(dm["report"]["baggage"], list)
        self.assertEqual(dm["excluded"][0]["term"], "Phyrexian")

    def test_a_thin_job_is_lightened_before_scoring(self):
        ident = copy.deepcopy(helpers.FAKE_IDENTITY)  # the evasion query reaches one card; the job wants 4+
        ident["queries"][0]["filter"] = {"name": "^Slither Blade$"}
        dm = helpers.run_fake_design(identity_reply=ident)["design_mode"]
        self.assertEqual(dm["identity"]["directions"]["chosen"], "C-light")
        self.assertEqual(next(j for j in dm["identity"]["jobs"] if j["id"] == "evasion")["min"], 1)
        self.assertTrue(any("C-light" in x for x in dm["report"]["limitations"]))

    def test_custom_gaps_are_capped_and_tied_to_known_jobs(self):
        gaps = [{"job": "evasion", "missing": "a Rogue that mills on block", "idea": "2U Rogue, mills 2 when blocked"},
                {"job": "not_a_job", "missing": "m", "idea": "i"},
                {"job": "mill_payoffs", "missing": "m", "idea": "i"}, {"job": "evasion", "missing": "m", "idea": "i"}]
        dm = helpers.run_fake_design(curation_reply=dict(helpers.FAKE_CURATION, custom_gaps=gaps))["design_mode"]
        self.assertEqual(len(dm["custom_gaps"]), 3)
        self.assertEqual([g["job"] for g in dm["custom_gaps"]], ["evasion", "", "mill_payoffs"])
        self.assertTrue(all(g["custom"] for g in dm["custom_gaps"]))  # never a real card, never a deck slot

    def test_audit_reaches_the_report(self):
        audit = helpers.design_state()["design_mode"]["report"]["audit"]
        self.assertIn("coverage", audit)
        self.assertIn("consistency", audit)

    def test_never_cards_never_appear_and_pets_go_in(self):
        base = helpers.design_state()
        never = next(e["name"] for e in base["deck"] if e["slot"] == "synergy" and e.get("tag") != "pick")
        pet = "Thieves' Guild Enforcer"
        st = helpers.run_fake_design_with(deck_brief={"never": [never], "pets": [pet]})
        names = {e["name"] for e in st["deck"]}
        self.assertNotIn(never, names)
        self.assertNotIn(never, {e["name"] for e in st["pool"]})
        self.assertIn(pet, names)
        self.assertTrue(next(e for e in st["deck"] if e["name"] == pet)["pet"])
        self.assertEqual(st["deck_brief"]["never"], [never])

    def test_identity_failure_raises(self):
        with self.assertRaises(claude.ClaudeError):
            helpers.run_fake_design(identity_reply="refusal")

    def test_missing_art_is_a_limitation(self):
        st = helpers.run_fake_design(art=None)
        self.assertTrue(any("art" in x for x in st["design_mode"]["report"]["limitations"]))

    def test_grades_and_creative_brief_reach_the_result(self):
        dm = helpers.design_state()["design_mode"]
        self.assertEqual((dm["grades"]["chosen"], dm["grades"]["ranking"]), ("C", ["C", "A", "B"]))
        self.assertTrue(all(dm["grades"][k]["feasible"] for k in "ABC"))
        self.assertEqual(dm["creative_brief"]["direction"], "C")
        self.assertEqual([e["id"] for e in dm["creative_brief"]["essentials"]], ["heist", "mood"])
        json.dumps(dm)  # the web layer sends it with plain json.dumps

    def test_invented_cards_in_call_1_become_a_limitation(self):
        ident = copy.deepcopy(helpers.FAKE_IDENTITY)
        ident["directions"]["C"]["interactions"][0]["cards"].append("Grumbletooth the Imaginary")
        dm = helpers.run_fake_design(identity_reply=ident)["design_mode"]
        self.assertEqual(dm["creative_brief"]["interactions"][0]["cards"], ["Thieves' Guild Enforcer"])
        self.assertTrue(any("Grumbletooth" in x for x in dm["report"]["limitations"]))

    def test_the_deck_checks_reach_the_result(self):
        dm = helpers.design_state()["design_mode"]
        self.assertEqual({p["id"] for p in dm["packages"]}, {"rogues", "evasion", "mill"})
        self.assertTrue(all(len(p["cards"]) >= 3 for p in dm["packages"]),
                        [(p["id"], len(p["cards"])) for p in dm["packages"]])  # the fixture can drift: say so
        self.assertTrue(all(p["live"] and not p["weak"] for p in dm["packages"]))
        self.assertTrue(dm["relationships"] and all(r["evidence"] == "inferred" for r in dm["relationships"]))
        self.assertFalse(dm["closing_paths"]["no_backup"])
        self.assertEqual(dm["closing_paths"]["note"], packages.PATH_NOTE)
        self.assertEqual([(e["id"], e["expressed"], e["status"]) for e in dm["essentials"]],
                         [("heist", True, "kept"), ("mood", None, "kept")])
        self.assertEqual(set(dm["on_type"]), {"cards", "theme_slots"})
        json.dumps(dm)

    def test_relationships_naming_cards_outside_the_deck_are_dropped(self):
        reply = {"relationships": [{"cards": ["Lightning Bolt", "Slither Blade"], "package": "rogues",
                                    "type": "synergy", "how": "x", "quotes": []}]}
        dm = helpers.run_fake_design(curation_reply=reply)["design_mode"]
        self.assertEqual(dm["relationships"], [])
        self.assertTrue(any("Lightning Bolt" in x for x in dm["report"]["limitations"]))

    def test_a_relationship_with_the_commander_is_kept(self):
        rel = {"cards": ["Anowon, the Ruin Thief", "Slither Blade"], "package": "rogues", "type": "synergy",
               "how": "x", "quotes": []}
        dm = helpers.run_fake_design(curation_reply={"relationships": [rel]})["design_mode"]
        self.assertIn(["Anowon, the Ruin Thief", "Slither Blade"], [r["cards"] for r in dm["relationships"]])
        self.assertFalse(any("Anowon" in x for x in dm["report"]["limitations"]))

    NO_BACKUP = {"primary": {"how": "Rogues connect.", "cards": [], "depends_on": [], "vulnerable_to": []},
                 "backup": {"how": "", "cards": [], "depends_on": [], "vulnerable_to": []}}

    def test_a_failing_check_reopens_the_deck_once(self):
        fixed = dict(self.NO_BACKUP, backup={"how": "Beat down with evasive Rogues.", "cards": [], "depends_on": [],
                                             "vulnerable_to": []})
        fix = dict(helpers.FAKE_REOPEN, closing_paths=fixed,
                   essentials=[{"id": "heist", "status": "changed", "why": "named a backup"}],
                   checks=[{"check": "win path", "status": "fixed", "why": "named a backup"}])
        stages, calls = [], []
        st = helpers.run_fake_design(curation_reply={"closing_paths": self.NO_BACKUP}, reopen_reply=fix,
                                     progress=lambda s, m: stages.append(s), calls_out=calls)
        dm = st["design_mode"]
        self.assertEqual([f["check"] for f in dm["reopen"]["triggers"]], ["win path"])
        self.assertTrue(dm["reopen"]["ran"])
        self.assertEqual((dm["reopen"]["still_failing"], dm["reopen"]["conflicts"]), ([], []))
        self.assertFalse(dm["closing_paths"]["no_backup"])
        self.assertEqual([(e["id"], e["before"]["status"], e["status"]) for e in dm["reopen"]["essentials"]],
                         [("heist", "kept", "changed"), ("mood", "kept", "")])
        self.assertEqual(dm["essentials"][0]["status"], "changed")
        self.assertTrue(all(s["status"] in ("kept", "not code-checked") for s in dm["reopen"]["signature"]))
        self.assertIn("reopen", dm["report"]["calls"])
        self.assertEqual(stages[-1], "reopen")
        self.assertEqual(len(calls), 4)  # one repair call
        self.assertEqual(dm["report"]["total"], 100)
        json.dumps(dm)

    def test_an_unfixable_check_is_reported_as_a_conflict(self):
        fix = dict(helpers.FAKE_REOPEN, checks=[{"check": "win path", "status": "conflict",
                                                 "why": "no backup without breaking the heist"}])
        stages, calls = [], []
        dm = helpers.run_fake_design(curation_reply={"closing_paths": self.NO_BACKUP}, reopen_reply=fix,
                                     progress=lambda s, m: stages.append(s), calls_out=calls)["design_mode"]
        self.assertEqual(dm["reopen"]["conflicts"], [{"check": "win path", "why": "no backup without breaking the heist"}])
        self.assertEqual([f["check"] for f in dm["reopen"]["still_failing"]], ["win path"])
        self.assertEqual((len(calls), stages.count("reopen")), (4, 1))  # still failing, yet never a second reopen
        self.assertFalse(dm["reopen"]["still_failing"][0]["new"])  # it failed before the repair too

    FIXED = {"primary": {"how": "Rogues connect.", "cards": [], "depends_on": [], "vulnerable_to": []},
             "backup": {"how": "Beat down with evasive Rogues.", "cards": [], "depends_on": [], "vulnerable_to": []}}

    def test_a_repair_adds_relationships_without_dropping_curations(self):
        base = helpers.design_state()["design_mode"]["relationships"]
        fix = dict(helpers.FAKE_REOPEN, closing_paths=self.FIXED,
                   relationships=[{"cards": base[0]["cards"], "package": base[0]["package"], "type": "synergy",
                                   "how": "the repair's reading", "quotes": []}])
        dm = helpers.run_fake_design(curation_reply={"closing_paths": self.NO_BACKUP}, reopen_reply=fix)["design_mode"]
        self.assertEqual(dm["reopen"]["still_failing"], [])
        self.assertEqual(len(dm["relationships"]), len(base))  # the repair's one replaces its twin, the rest stay
        self.assertIn("the repair's reading", [r["how"] for r in dm["relationships"]])

    def test_a_check_the_repair_broke_is_marked_new(self):
        tighten = {"action": "set_target", "package": "", "into": "", "job": "mill_payoffs", "min": 9, "why": "w"}
        fix = dict(helpers.FAKE_REOPEN, closing_paths=self.FIXED, package_edits=[tighten])
        dm = helpers.run_fake_design(curation_reply={"closing_paths": self.NO_BACKUP}, reopen_reply=fix)["design_mode"]
        self.assertEqual([(f["check"], f["new"]) for f in dm["reopen"]["still_failing"]], [("package", True)])
        self.assertTrue(any("The reopen broke 1 check" in x for x in dm["report"]["limitations"]))

    def test_a_failed_reopen_call_keeps_the_deck(self):
        dm = helpers.run_fake_design(curation_reply={"closing_paths": self.NO_BACKUP},
                                     reopen_reply="refusal")["design_mode"]
        self.assertFalse(dm["reopen"]["ran"])
        self.assertTrue(any("reopen didn't run" in x for x in dm["report"]["limitations"]))
        self.assertEqual(dm["report"]["total"], 100)

    def test_a_self_check_miss_triggers_the_reopen_and_stays_listed_unless_fixed(self):
        miss = [dict(c) for c in helpers.FIVE_OK]
        miss[0]["ok"] = False
        dm = helpers.run_fake_design(curation_reply={"creative_check": miss})["design_mode"]
        self.assertEqual([f["check"] for f in dm["reopen"]["triggers"]], ["self-check"])
        self.assertTrue(dm["reopen"]["ran"])
        self.assertEqual([f["check"] for f in dm["reopen"]["still_failing"]], ["self-check"])  # nothing changed
        self.assertIn("not re-asked", dm["reopen"]["still_failing"][0]["detail"])
        ok = dict(helpers.FAKE_REOPEN, checks=[{"check": "self-check", "status": "fixed", "why": "w"}])
        dm = helpers.run_fake_design(curation_reply={"creative_check": miss}, reopen_reply=ok)["design_mode"]
        self.assertEqual(dm["reopen"]["still_failing"], [])

    def test_dropping_the_twist_package_is_reported(self):
        drop = {"action": "drop", "package": "mill", "into": "", "job": "", "min": 0, "why": "w"}
        fix = dict(helpers.FAKE_REOPEN, package_edits=[drop])
        dm = helpers.run_fake_design(curation_reply={"closing_paths": self.NO_BACKUP}, reopen_reply=fix)["design_mode"]
        self.assertEqual([e["package"] for e in dm["reopen"]["package_edits"]], ["mill"])
        self.assertTrue(any("twist package mill" in x for x in dm["report"]["limitations"]))

    def test_pets_forced_in_after_curation_never_break_the_checks(self):
        base = helpers.design_state()
        names = {d["name"] for d in base["deck"]}
        pet = next(e["name"] for e in base["pool"] if "total" in e and e["name"] not in names and
                   designer.why_not(helpers.cdb(), e["card"], base["info"], 2, 25.0, base["deck"]) is None)
        st = helpers.run_fake_design_with(deck_brief={"pets": [pet]})
        self.assertIn(pet, {d["name"] for d in st["deck"]})
        self.assertEqual(st["design_mode"]["report"]["total"], 100)
        cut = names - {d["name"] for d in st["deck"]}
        named = {n for r in base["design_mode"]["relationships"] for n in r["cards"]}
        self.assertTrue(cut & named)  # the pet displaced a card curation's relationships named
        self.assertTrue(any("outside the final deck were dropped" in x
                            for x in st["design_mode"]["report"]["limitations"]))
        json.dumps(st["design_mode"])

    def test_bodies_reach_the_result(self):
        st = helpers.run_fake_design()  # Anowon's Rogues have to connect: his decks keep a bodies floor
        dm = st["design_mode"]
        self.assertEqual(dm["bodies"]["have"], curate.bodies(st["deck"]))
        self.assertGreaterEqual(dm["bodies"]["have"], dm["bodies"]["floor"])
        self.assertIn("attack", dm["bodies"]["why"])
        self.assertFalse(any("bodies" in x for x in dm["report"]["limitations"]))
        with mock.patch.object(curate, "BODY_FLOOR", 0):
            self.assertIsNone(helpers.run_fake_design()["design_mode"]["bodies"])

    def test_a_deck_left_under_the_floor_says_so(self):
        with mock.patch.object(curate, "BODY_FLOOR", 80):  # more than the theme slots can hold
            dm = helpers.run_fake_design()["design_mode"]
        self.assertLess(dm["bodies"]["have"], 80)
        self.assertTrue(any("bodies" in x and "under the floor of 80" in x for x in dm["report"]["limitations"]))


if __name__ == "__main__":
    unittest.main()
