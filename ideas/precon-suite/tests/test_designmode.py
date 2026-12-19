"""Design mode end to end with fake Claude replies: stage order, draft fallback, failures. Offline."""
import copy
import json
import tempfile
import unittest
from unittest import mock

from pcb import builder, claude, curate, designer, designmode, discover, flavor_eval, packages, rules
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
        in_deck = next(d["name"] for d in helpers.design_state()["deck"] if d["slot"] == "synergy"
                       and not d.get("rule_fix"))  # in the deck before the rule checks ran too
        sig = [{"name": in_deck, "role": "r", "concept_link": "c", "over": ""},
               {"name": "Shadowspear", "role": "evasion", "concept_link": "mechanical only", "over": ""}]
        st = helpers.run_fake_design(curation_reply=dict(helpers.FAKE_CURATION, signature=sig))
        dm = st["design_mode"]
        self.assertEqual([s["name"] for s in dm["signature"]], [in_deck])
        self.assertTrue(any("Shadowspear" in x and "not in the final deck" in x for x in dm["report"]["limitations"]))

    def test_text_naming_a_rejected_card_is_flagged(self):
        in_deck = next(d["name"] for d in helpers.design_state()["deck"] if d["slot"] == "synergy"
                       and not d.get("rule_fix"))  # in the deck before the rule checks ran too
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
        twins = sum(1 for r in base if set(r["cards"]) == set(base[0]["cards"]))  # Rogues are mill sources too, so
        self.assertEqual(len(dm["relationships"]), len(base) - twins + 1)  # a pair can sit in both packages
        self.assertIn("the repair's reading", [r["how"] for r in dm["relationships"]])

    def test_a_check_the_repair_broke_is_marked_new(self):
        tighten = {"action": "set_target", "package": "", "into": "", "job": "mill_payoffs", "min": 60, "why": "w"}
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

    def test_cards_that_fire_the_commanders_trigger_count_for_its_theme(self):
        dm = helpers.design_state()["design_mode"]
        mill = next(j for j in dm["report"]["jobs"] if j["id"] == "mill_payoffs")
        self.assertGreaterEqual(mill["have"], 20)  # every Rogue and changeling is a mill source for Anowon, not 4
        fired = [d for d in helpers.design_state()["deck"] if d.get("fires")]
        self.assertGreaterEqual(len(fired), 20)
        self.assertTrue(all("mill_payoffs" in d["jobs"] for d in fired))

    def test_prepare_stops_at_the_brief_after_one_call(self):
        client = helpers.SequenceClient([helpers.FAKE_IDENTITY])
        with tempfile.TemporaryDirectory() as d:
            plan = designmode.prepare(helpers.cdb(), helpers.model(), "Anowon, the Ruin Thief", client=client,
                                      art_loader=lambda url: b"jpeg", cache_dir=d,
                                      flavor=discover.FlavorIndex("/nonexistent"),
                                      printings=flavor_eval.Printings("/nonexistent"))
        self.assertEqual(len(client.calls), 1)
        self.assertEqual(plan["design_brief"]["big_moments"][0]["card"], "Thieves' Guild Enforcer")
        self.assertEqual(plan["design_brief"]["twists"][0]["cards"], ["Maddening Cacophony"])

    def test_a_never_play_card_in_the_brief_is_refused_and_reported(self):
        st = helpers.run_fake_design_with(deck_brief={"never": ["Guul Draz Assassin"]})
        self.assertNotIn("Guul Draz Assassin", {d["name"] for d in st["deck"]})
        refused = st["design_mode"]["brief_refused"]
        self.assertEqual([(r["card"], r["label"]) for r in refused], [("Guul Draz Assassin", "flavor anchor")])

    def test_an_edited_brief_reaches_the_deck_and_the_prompts(self):
        edited = {"main_plan": "Ninjas sneak in and every hit strips a library.",
                  "twists": [], "big_moments": [{"card": "Fallen Shinobi", "why": "steals their best card"},
                                                {"card": "Grumbletooth the Imaginary", "why": "x"}],
                  "anchors": [{"card": "Guul Draz Assassin", "lore": "Zendikar's vampire killers"}]}
        calls = []
        st = helpers.run_fake_design(design_brief=edited, calls_out=calls)
        dm = st["design_mode"]
        self.assertTrue(dm["brief_edited"])
        self.assertEqual(dm["design_brief"]["twists"], [])
        names = {d["name"]: d for d in st["deck"]}
        self.assertNotIn("Maddening Cacophony", names)  # the twist was removed, so its card isn't forced
        self.assertTrue(any("Grumbletooth" in x for x in dm["report"]["limitations"]))
        self.assertEqual(names["Fallen Shinobi"]["label"], "big moment")  # legal here ($7, U/B): in, like a pet
        self.assertTrue(names["Fallen Shinobi"]["pet"])
        later = [json.dumps(c["messages"]) for c in calls[1:3]]  # scoring and curation
        self.assertTrue(all("Ninjas sneak in and every hit strips a library." in x for x in later))
        self.assertTrue(all("No twist" in x for x in later))

    @mock.patch.dict(builder.WEIGHTS, {"web": 0.0})  # this fake draft runs 15 card draw without the web
    def test_the_finished_deck_passes_the_rule_checks(self):
        st = helpers.run_fake_design()
        self.assertTrue(st["rules"]["fixed"])  # the fake draft runs 15 card draw, one over WotC's range
        self.assertEqual(rules.check(helpers.cdb(), helpers.model(), st["info"], st["deck"], st["bracket"]), [])
        fixed = next(d for d in st["deck"] if d.get("rule_fix"))
        self.assertEqual(fixed["replaced"], st["rules"]["fixed"][0]["cut"])
        self.assertIn("total", fixed)  # a card Claude scored, not an unscored EDHREC favourite
        self.assertIsNot(curate.defensible(fixed), False)

    @mock.patch.dict(builder.WEIGHTS, {"web": 0.0})  # this fake draft runs 15 card draw without the web
    def test_rule_fixes_spare_the_concept_and_the_record_matches_the_final_deck(self):
        cut = helpers.run_fake_design()["rules"]["fixed"][0]["cut"]  # the plain draw card the rules trim
        sig = [{"name": cut, "role": "draw", "purpose": "mechanical", "concept_link": "x", "over": ""}]
        st = helpers.run_fake_design(curation_reply={"signature": sig})
        names = {d["name"] for d in st["deck"]}
        self.assertIn(cut, names)  # a signature card is never a rule fix's cut
        self.assertNotIn(cut, {f["cut"] for f in st["rules"]["fixed"]})
        self.assertEqual(rules.check(helpers.cdb(), helpers.model(), st["info"], st["deck"], st["bracket"]), [])
        dm = st["design_mode"]
        for p in dm["packages"]:
            self.assertLessEqual(set(p["cards"]), names, p["id"])  # checked on the deck as it ends
        self.assertLessEqual(set(dm["isolated"]), names)

    def test_an_old_cached_self_check_is_ignored(self):
        miss = [{"dimension": "identity", "answer": "No.", "ok": False}]
        dm = helpers.run_fake_design(curation_reply={"creative_check": miss})["design_mode"]
        self.assertEqual(dm["reopen"]["triggers"], [])
        self.assertFalse(dm["reopen"]["ran"])
        self.assertNotIn("creative_check", dm)

    def test_the_brief_cards_go_in_like_pets_and_the_brief_is_reported(self):
        st = helpers.design_state()
        dm = st["design_mode"]
        self.assertEqual(dm["design_brief"]["main_plan"],
                         "Rogues connect, every hit mills, and milled creatures refill the hand.")
        by = {d["name"]: d for d in st["deck"]}
        for name, label in (("Thieves' Guild Enforcer", None), ("Maddening Cacophony", "twist"),
                            ("Guul Draz Assassin", "flavor anchor")):
            self.assertIn(name, by)
            self.assertTrue(by[name].get("pet"), name)  # nothing later may cut it
            if label:
                self.assertEqual(by[name]["label"], label)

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


if __name__ == "__main__":
    unittest.main()
