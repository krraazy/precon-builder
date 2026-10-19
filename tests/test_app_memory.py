"""Revisions, memory, swap impact and comment revisions through the web API. Offline; temp user data."""
import os
import tempfile
import threading
import time
import unittest
from unittest import mock

os.environ.setdefault("PCB_NO_VENV", "1")
import app  # noqa: E402  (loads the card DB once, ~1s)
from pcb import preferences, revisions, rules, taste  # noqa: E402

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
                mock.patch.object(app.designer, "available", lambda: (True, None)),
                mock.patch.object(app, "REVS", revisions.Store(os.path.join(self.tmp.name, "user"))),
                mock.patch.object(app, "PREFS", preferences.Memory(os.path.join(self.tmp.name, "user", "memory.json")))]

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


class Revisions(AppCase):
    def test_build_auto_saves_the_original(self):
        b = self.build()
        self.assertEqual((b["revision"]["source"], b["revision"]["unsaved"]), ("original", False))
        self.assertEqual(len(app.api_revisions()["groups"][0]["revisions"]), 1)

    def test_swap_marks_unsaved_then_save_makes_a_manual_revision(self):
        b = self.build()
        card = self.synergy_card(b)
        alt = app.api_alternatives({"build_id": b["build_id"], "name": card["name"]})["alternatives"][0]
        out = app.api_swap({"build_id": b["build_id"], "old": card["name"], "new": alt["name"], "tag": "proven"})
        self.assertTrue(out["revision"]["unsaved"])
        saved = app.api_revisions_save({"build_id": b["build_id"]})
        self.assertEqual((saved["revision"]["source"], saved["revision"]["unsaved"]), ("manual", False))
        self.assertEqual(saved["revision"]["diff"], {"added": [alt["name"]], "cut": [card["name"]]})

    def test_open_restores_a_swappable_deck(self):
        b = self.build()
        orig = b["revision"]["rev_id"]
        card = self.synergy_card(b)
        alt = app.api_alternatives({"build_id": b["build_id"], "name": card["name"]})["alternatives"][0]
        app.api_swap({"build_id": b["build_id"], "old": card["name"], "new": alt["name"], "tag": "proven"})
        opened = app.api_revisions_open({"rev_id": orig})
        self.assertEqual(sorted(e["name"] for e in opened["deck"]), sorted(e["name"] for e in b["deck"]))
        self.assertEqual(opened["revision"]["rev_id"], orig)
        alts = app.api_alternatives({"build_id": opened["build_id"], "name": card["name"]})["alternatives"]
        self.assertTrue(alts)

    def test_delete_original_needs_confirm_and_clears_the_open_deck(self):
        b = self.build()
        app.api_revisions_save({"build_id": b["build_id"]})
        with self.assertRaises(ValueError):
            app.api_revisions_delete({"rev_id": b["revision"]["rev_id"]})
        out = app.api_revisions_delete({"rev_id": b["revision"]["rev_id"], "confirm": True})
        self.assertEqual(len(out["deleted"]), 2)
        self.assertIsNone(app._state(b["build_id"]).get("revision"))
        self.assertEqual(app.api_revisions()["groups"], [])

    def test_star(self):
        b = self.build()
        self.assertTrue(app.api_revisions_star({"rev_id": b["revision"]["rev_id"]})["starred"])

    def test_started_over_source(self):
        self.assertEqual(self.build(source="started_over")["revision"]["source"], "started_over")
        self.assertEqual(self.build(source="bogus")["revision"]["source"], "original")

    def test_designer_pass_updates_the_original_in_place(self):
        b = self.build()
        state = app._state(b["build_id"])
        fake = {"deck": state["deck"], "concept": {"name": "Library Heist"}, "engine": None, "applied": [],
                "rejected": [], "usage": {}, "cost_usd": 0.0, "seconds": 0, "cached": True, "model": "m",
                "billing": "subscription"}
        with mock.patch.object(app.designer, "design", return_value=fake):
            out = app.api_design({"build_id": b["build_id"]})
        self.assertEqual((out["revision"]["rev_id"], out["revision"]["name"]),
                         (b["revision"]["rev_id"], "Library Heist"))
        self.assertEqual(len(app.api_revisions()["groups"][0]["revisions"]), 1)



class DesignerPassRules(AppCase):
    def test_the_designer_pass_fixes_respect_never_play(self):
        b = self.build(deck_brief={"never": ["Steel Hellkite"]})
        state = app._state(b["build_id"])
        fake = {"deck": state["deck"], "concept": {"name": "x"}, "engine": None, "applied": [], "rejected": [],
                "usage": {}, "cost_usd": 0.0, "seconds": 0, "cached": True, "model": "m", "billing": "subscription"}
        seen = []
        real = app.rules.enforce

        def spy(*a, **k):
            seen.append(set(k.get("never") or (a[7] if len(a) > 7 else ())))
            return real(*a, **k)
        with mock.patch.object(app.designer, "design", return_value=fake), \
                mock.patch.object(app.rules, "enforce", spy):
            app.api_design({"build_id": b["build_id"]})
        self.assertTrue(seen and all("Steel Hellkite" in s for s in seen), seen)

    def test_two_swaps_on_one_slot_remember_both_cuts(self):
        b = self.build()
        first = self.synergy_card(b)["name"]
        alt1 = app.api_alternatives({"build_id": b["build_id"], "name": first})["alternatives"][0]["name"]
        app.api_swap({"build_id": b["build_id"], "old": first, "new": alt1, "tag": "proven"})
        alt2 = next(a["name"] for a in app.api_alternatives({"build_id": b["build_id"], "name": alt1})["alternatives"]
                    if a["name"] != first)
        app.api_swap({"build_id": b["build_id"], "old": alt1, "new": alt2, "tag": "proven"})
        now = next(e for e in app._state(b["build_id"])["deck"] if e["name"] == alt2)
        self.assertEqual(now["cut_by_hand"], [first, alt1])


class Rules(AppCase):
    def test_the_report_carries_the_web(self):
        b = self.build()
        self.assertIn("WotC precons", b["report"]["web"]["line"])

    def test_the_report_carries_rule_fixes_and_live_warnings(self):
        b = self.build(commander="Lathliss, Dragon Queen", theme="dragons")
        fixed = b["report"]["rules"]["fixed"]
        self.assertEqual({f["rule"] for f in fixed}, {"wipe", "ramp"})
        self.assertEqual(b["report"]["rules"]["warnings"], [])
        added = next(e for e in b["deck"] if e["name"] == fixed[0]["add"])
        self.assertTrue(added)
        st = app._state(b["build_id"])
        spare = [e for e in st["pool"] if rules.primary(app.CDB, e["card"]) == "synergy"
                 and e["name"] not in {d["name"] for d in b["deck"]}]
        lo = rules.ranges(app.MODEL)["removal"][0]
        while rules.counts(app.CDB, st["deck"])["removal"] >= lo:  # the player swaps answers out by hand
            cut = next(e for e in st["deck"] if e["slot"] != "land" and rules.kind(app.CDB, e) == "removal")
            app._swap({"build_id": b["build_id"], "old": cut["name"], "new": spare.pop(0)["name"]}, st)
        rep = app.report_payload(st)  # a manual swap is never undone, only warned about
        self.assertIn("removal", {w["rule"] for w in rep["rules"]["warnings"]})
        self.assertEqual(rep["rules"]["fixed"], fixed)


class PetCombos(AppCase):
    def test_a_pet_that_completes_a_combo_is_checked_and_its_partner_goes(self):
        plain = self.build()
        partner = self.synergy_card(plain)["name"]
        pet = "Thieves' Guild Enforcer"

        def spellbook(info, deck):
            names = {e["name"] for e in deck}
            return [{"cards": [pet, partner], "size": 2, "infinite": True, "produces": ["Infinite mill"]}] \
                if {pet, partner} <= names else []
        with mock.patch.object(app.builder, "find_combos", spellbook):
            b = self.build(deck_brief={"pets": [pet]})
        names = {e["name"] for e in b["deck"]}
        self.assertIn(pet, names)
        self.assertNotIn(partner, names)
        self.assertEqual(b["report"]["rules"]["warnings"], [])


class Tuning(AppCase):
    def tune(self, b, bracket=3):
        from tests import test_tune
        _, pool = test_tune.setup()
        with mock.patch.object(app.builder, "candidate_pool", lambda *a, **k: list(pool)):
            return app.api_tune({"build_id": b["build_id"], "bracket": bracket})

    def test_tuning_swaps_by_stage_saves_a_revision_and_keeps_its_bracket(self):
        b = self.build()
        t = self.tune(b)
        self.assertEqual((t["bracket"], t["tuned"]["bracket"]), (3, 3))
        self.assertTrue(t["tuned"]["swaps"])
        self.assertEqual(t["revision"]["source"], "revised")
        self.assertIn("Tuned to bracket 3", t["revision"]["comment"])
        self.assertEqual(sum(e["qty"] for e in t["deck"]) + 1, 100)
        self.assertIn("Tuned: bracket 3", t["report"]["profile"]["label"])
        with open(app._state(b["build_id"])["review"]["review"]) as f:
            self.assertIn("## Tuning", f.read())
        opened = app.api_revisions_open({"rev_id": t["revision"]["rev_id"]})
        self.assertEqual((opened["bracket"], opened["tuned"]["bracket"]), (3, 3))

    def test_after_tuning_alternatives_still_work_and_never_play_cards_stay_out(self):
        b = self.build()
        app._state(b["build_id"])["deck_brief"]["never"] = ["Notion Thief"]
        t = self.tune(b)
        state = app._state(b["build_id"])
        self.assertNotIn("Notion Thief", {e["name"] for e in state["pool"]})
        self.assertNotIn("Notion Thief", {e["name"] for e in t["deck"]})
        for card in [e for e in t["deck"] if e["slot"] == "synergy"][:3]:
            self.assertIn("alternatives", app.api_alternatives({"build_id": b["build_id"], "name": card["name"]}))

    def test_a_tuned_deck_is_compared_with_its_tuned_target_everywhere(self):
        b = self.build()
        t = self.tune(b)
        state = app._state(b["build_id"])
        rows = {r["metric"]: r for r in t["report"]["comparison"]}
        self.assertEqual(rows["Lands"]["precon_range"], [35, 37])
        self.assertEqual(rows["Avg mana value"]["precon_range"], [2.9, 3.3])
        self.assertEqual(t["report"]["profile"]["avg_mv"], [2.9, 3.3])
        self.assertEqual(app._stats(state, state["deck"])["rows"]["Lands"]["precon_range"], [35, 37])
        land = next(e for e in state["deck"] if e["slot"] == "land" and rules.is_basic(e["card"]))
        before = app._stats(state, state["deck"])
        fewer = [dict(e, qty=e["qty"] - 1) if e is land else e for e in state["deck"]]
        lands = before["rows"]["Lands"]["value"]
        if lands - 1 < 35:
            notes = app.impact.notes(before, app._stats(state, fewer), 3)
            self.assertTrue(any("target 35–37" in n["text"] for n in notes), notes)
        prompt = app.revise.build_prompt(app.CDB, app.MODEL, state, "more removal")
        self.assertIn("tuned target", prompt)
        self.assertIn("Lands %d (target 35–37)" % lands, prompt)

    def test_the_designer_pass_after_tuning_fixes_counts_to_the_tuned_target(self):
        b = self.build()
        self.tune(b)
        state = app._state(b["build_id"])
        fake = {"deck": state["deck"], "concept": {"name": "x"}, "engine": None, "applied": [], "rejected": [],
                "usage": {}, "cost_usd": 0.0, "seconds": 0, "cached": True, "model": "m", "billing": "subscription"}
        with mock.patch.object(app.designer, "design", return_value=fake), \
                mock.patch.object(app.rules, "enforce", wraps=app.rules.enforce) as spy:
            app.api_design({"build_id": b["build_id"]})
        self.assertEqual(spy.call_args.kwargs.get("profile"), rules.profile("b3"))

    def test_design_mode_concept_cards_are_kept(self):
        b = self.build()
        state = app._state(b["build_id"])
        theme = [e["name"] for e in state["deck"] if e["slot"] == "synergy"]
        state.update(mode="design", design_mode={
            "signature": [{"name": theme[0]}], "creative_brief": {"interactions": [{"cards": [theme[1]]}]},
            "relationships": [{"cards": [theme[2], theme[3]], "evidence": "quoted"},
                              {"cards": [theme[4]], "evidence": "thematic"}],
            "closing_paths": {"primary": {"cards": [theme[5]]}}})
        self.assertEqual(app.design_keep(state), {theme[i] for i in (0, 1, 2, 3, 5)})
        with mock.patch.object(app.tune, "tune", wraps=app.tune.tune) as spy, \
                mock.patch.object(app, "design_checks", lambda s: None):  # a stand-in design_mode, not a real one
            self.tune(b)
        self.assertEqual(spy.call_args.kwargs["keep"], app.design_keep(state))
        self.assertEqual(app.design_keep({"mode": "precon"}), set())

    def test_only_brackets_three_and_four(self):
        b = self.build()
        with self.assertRaises(ValueError):
            app.api_tune({"build_id": b["build_id"], "bracket": 2})


class Reviews(AppCase):
    def test_every_saved_revision_writes_a_review_and_a_feedback_form(self):
        b = self.build()
        paths = app._state(b["build_id"])["review"]
        self.assertTrue(paths["review"].startswith(os.path.join(self.tmp.name, "user", "reviews")))
        self.assertTrue(os.path.exists(paths["review"]) and os.path.exists(paths["feedback"]))
        self.assertTrue(b["review"]["review"].endswith(".md"))
        with open(paths["feedback"], "a") as f:
            f.write("too many rocks\n")
        card = self.synergy_card(b)
        alt = app.api_alternatives({"build_id": b["build_id"], "name": card["name"]})["alternatives"][0]["name"]
        app.api_swap({"build_id": b["build_id"], "old": card["name"], "new": alt, "tag": "proven"})
        saved = app.api_revisions_save({"build_id": b["build_id"]})
        again = app._state(b["build_id"])["review"]
        self.assertNotEqual(again["review"], paths["review"])  # a new revision, a new review
        with open(again["review"]) as f:
            self.assertIn(alt, f.read())
        with open(paths["feedback"]) as f:
            self.assertIn("too many rocks", f.read())  # the player's notes are never touched
        opened = app.api_revisions_open({"rev_id": b["revision"]["rev_id"]})
        self.assertEqual(app._state(opened["build_id"])["review"], paths)
        self.assertTrue(saved["review"]["feedback"].endswith("-feedback.md"))


class Brief(AppCase):
    def test_precon_build_applies_never_and_pets_and_keeps_the_brief(self):
        plain = self.build()
        never = self.synergy_card(plain)["name"]
        pet = "Thieves' Guild Enforcer"
        b = self.build(deck_brief={"never": [never], "pets": [pet, "Not A Real Card"]})
        names = {e["name"] for e in b["deck"]}
        self.assertNotIn(never, names)
        self.assertIn(pet, names)
        self.assertEqual(sum(e["qty"] for e in b["deck"]), sum(e["qty"] for e in plain["deck"]))
        self.assertEqual(b["deck_brief"]["pets"], [pet, "Not A Real Card"])
        self.assertTrue(any("Not A Real Card" in n for n in b["skeleton"]["notes"]))

    def test_blank_brief_changes_nothing(self):
        self.assertEqual([e["name"] for e in self.build(deck_brief={})["deck"]],
                         [e["name"] for e in self.build()["deck"]])



class Why(AppCase):
    def swap(self):
        b = self.build()
        card = self.synergy_card(b)
        alt = app.api_alternatives({"build_id": b["build_id"], "name": card["name"]})["alternatives"][0]
        return b, app.api_swap({"build_id": b["build_id"], "old": card["name"], "new": alt["name"], "tag": "proven"})

    def test_swap_offers_chips(self):
        _, out = self.swap()
        self.assertEqual([c["id"] for c in out["why"]["chips"]][-4:], ["stronger", "flavor", "theme", "testing"])

    def test_why_saves_to_this_deck_and_promotes_across_commanders(self):
        b, out = self.swap()
        w = out["why"]
        r = app.api_why({"build_id": b["build_id"], "cut": w["cut"], "add": w["add"], "chip": "stronger"})
        self.assertEqual(r, {"saved": True, "suggested": []})
        mem = app.api_memory(b["build_id"])
        self.assertEqual([x["text"] for x in mem["deck"]], ["Takes raw power over a weaker on-theme card"])
        app.PREFS.add_why("Rhys the Exiled", "cccccccccccc", "X", "Y", chip="stronger")
        app.PREFS.add_why("Krenko, Mob Boss", "dddddddddddd", "X", "Y", chip="stronger")
        b2, out2 = self.swap()
        r2 = app.api_why({"build_id": b2["build_id"], "cut": out2["why"]["cut"], "add": out2["why"]["add"],
                          "chip": "stronger"})
        self.assertEqual(r2["suggested"], [])  # already suggested by Anowon, Rhys and Krenko
        craft = app.api_memory("")["craft"]
        self.assertEqual([(l["text"], l["status"]) for l in craft],
                         [("Takes raw power over a weaker on-theme card", "suggested")])
        app.api_memory_confirm({"craft_key": "stronger"})
        self.assertEqual(app.api_memory("")["craft"][0]["status"], "confirmed")
        app.api_memory_delete({"craft_key": "stronger"})
        self.assertEqual(app.api_memory("")["craft"], [])
        app.api_memory_restore({"craft_key": "stronger"})
        self.assertEqual(len(app.api_memory("")["craft"]), 1)

    def test_a_new_suggestion_is_reported(self):
        app.PREFS.add_why("Rhys the Exiled", "cccccccccccc", "X", "Y", chip="cheaper")
        app.PREFS.add_why("Krenko, Mob Boss", "dddddddddddd", "X", "Y", chip="cheaper")
        b, out = self.swap()
        r = app.api_why({"build_id": b["build_id"], "cut": out["why"]["cut"], "add": out["why"]["add"],
                         "chip": "cheaper"})
        self.assertEqual(r["suggested"], ["Prefers the cheaper card when the job is the same"])

    def test_testing_chip_and_unknown_card(self):
        b, out = self.swap()
        self.assertFalse(app.api_why({"build_id": b["build_id"], "cut": out["why"]["cut"], "add": out["why"]["add"],
                                      "chip": "testing"})["saved"])
        with self.assertRaises(ValueError):
            app.api_why({"build_id": b["build_id"], "cut": "X", "add": "Not In Deck", "chip": "stronger"})

    def test_memory_delete(self):
        b, out = self.swap()
        app.api_why({"build_id": b["build_id"], "cut": out["why"]["cut"], "add": out["why"]["add"], "chip": "flavor"})
        rid = app.api_memory(b["build_id"])["deck"][0]["id"]
        self.assertEqual(app.api_memory_delete({"reason_id": rid}), {"ok": True})
        self.assertEqual(app.api_memory(b["build_id"])["deck"], [])
        with self.assertRaises(ValueError):
            app.api_memory_delete({"reason_id": rid})

    def test_memory_shows_the_brief(self):
        b = self.build(deck_brief={"style": "wide"})
        self.assertEqual(app.api_memory(b["build_id"])["brief"], ["Play style: go wide."])

    def test_card_search(self):
        names = app.api_cards("blackblade")["names"]
        self.assertIn("Blackblade Reforged", names)
        self.assertEqual(app.api_cards("b")["names"], [])



def wait(build_id):
    for _ in range(200):
        p = app.api_progress(build_id)
        if p["stage"] in ("done", "error"):
            return p
        time.sleep(0.02)
    raise AssertionError("revise job never finished")


class Revise(AppCase):
    def fake(self, seen, gate=None):
        def run(cdb, model, state, comment, memory="", earlier=(), **kw):
            if gate:
                gate.wait(5)
            seen.append({"comment": comment, "memory": memory, "earlier": list(earlier)})
            deck = [dict(d) for d in state["deck"]]
            used = {d["name"] for d in deck}
            i = next(k for k, d in enumerate(deck) if d["slot"] == "synergy")
            new = next(e for e in state["pool"] if e["name"] not in used and e["primary"] == "synergy")
            old = deck[i]["name"]
            deck[i] = {"name": new["name"], "qty": 1, "slot": "synergy", "card": new["card"], "score": 1.0,
                       "why": "x", "tag": "design", "replaced": old}
            return {"deck": deck, "combos": [], "reply": "Done.", "learned": [{"text": "Wants theft", "scope": "deck"}],
                    "applied": [{"cut": old, "add": new["name"], "why": "x", "impact": []}], "rejected": [],
                    "self_scored": 0,
                    "call": {"cached": False, "usage": {}, "cost_usd": 0, "seconds": 1, "model": "m",
                             "billing": "subscription"}}
        return run

    def test_revise_saves_a_revision_and_learns(self):
        b, seen = self.build(), []
        with mock.patch.object(app.revise, "revise", self.fake(seen)):
            self.assertTrue(app.api_revise({"build_id": b["build_id"], "comment": "more theft"})["pending"])
            p = wait(b["build_id"])
            self.assertEqual(p["stage"], "done")
            out = p["build"]
            self.assertEqual((out["revision"]["source"], out["revision"]["comment"]), ("revised", "more theft"))
            self.assertEqual(out["revise"]["reply"], "Done.")
            self.assertFalse(out["revising"])
            self.assertEqual([r["text"] for r in app.api_memory(b["build_id"])["deck"]], ["Wants theft"])
            app.api_revise({"build_id": b["build_id"], "comment": "less lifegain"})
            wait(b["build_id"])
        self.assertEqual(seen[1]["earlier"], ["more theft"])  # the comment lineage travels with the revision
        self.assertNotIn("Wants theft", seen[1]["memory"])  # comment lessons stay out of the prompt

    def test_refuses_while_running_and_blocks_swaps(self):
        b, seen, gate = self.build(), [], threading.Event()
        with mock.patch.object(app.revise, "revise", self.fake(seen, gate)):
            app.api_revise({"build_id": b["build_id"], "comment": "more theft"})
            with self.assertRaises(ValueError):
                app.api_revise({"build_id": b["build_id"], "comment": "again"})
            card = self.synergy_card(b)
            with self.assertRaises(ValueError):
                app.api_swap({"build_id": b["build_id"], "old": card["name"], "new": "X", "tag": "proven"})
            gate.set()
            self.assertEqual(wait(b["build_id"])["stage"], "done")

    def test_empty_comment_and_claude_errors(self):
        b = self.build()
        with self.assertRaises(ValueError):
            app.api_revise({"build_id": b["build_id"], "comment": "  "})

        def boom(*a, **k):
            raise app.claude.ClaudeError("Your Claude plan's usage limit is reached.")
        with mock.patch.object(app.revise, "revise", boom):
            app.api_revise({"build_id": b["build_id"], "comment": "x"})
            p = wait(b["build_id"])
        self.assertEqual(p["stage"], "error")
        self.assertIn("usage limit", p["error"])
        self.assertFalse(app._state(b["build_id"]).get("revising"))



class Busy(AppCase):
    def designer_fake(self, state, swap=True):
        deck = [dict(d) for d in state["deck"]]
        added = None
        if swap:
            used = {d["name"] for d in deck}
            i = next(k for k, d in enumerate(deck) if d["slot"] == "synergy")
            new = next(e for e in state["pool"] if e["name"] not in used and e["primary"] == "synergy")
            deck[i] = dict(deck[i], name=new["name"], card=new["card"], replaced=deck[i]["name"])
            added = new["name"]
        return {"deck": deck, "concept": {"name": "Library Heist"}, "engine": None, "applied": [], "rejected": [],
                "usage": {}, "cost_usd": 0.0, "seconds": 0, "cached": True, "model": "m",
                "billing": "subscription"}, added

    def test_open_and_design_are_refused_while_revising(self):
        b, seen, gate = self.build(), [], threading.Event()
        with mock.patch.object(app.revise, "revise", Revise.fake(self, seen, gate)):
            app.api_revise({"build_id": b["build_id"], "comment": "more theft"})
            with self.assertRaises(ValueError):
                app.api_revisions_open({"rev_id": b["revision"]["rev_id"]})
            with self.assertRaises(ValueError):
                app.api_design({"build_id": b["build_id"]})
            gate.set()
            self.assertEqual(wait(b["build_id"])["stage"], "done")

    def test_designer_pass_resets_the_originals_baseline(self):
        b = self.build()
        fake, added = self.designer_fake(app._state(b["build_id"]))
        with mock.patch.object(app.designer, "design", return_value=fake):
            out = app.api_design({"build_id": b["build_id"]})
        self.assertIn(added, {e["name"] for e in out["deck"]})
        self.assertEqual(out["revision"]["diff"], {"added": [], "cut": []})
        later = app.api_revisions_save({"build_id": b["build_id"]})
        self.assertEqual(later["revision"]["diff"], {"added": [], "cut": []})

    def test_designer_retry_never_overwrites_a_later_revision(self):
        b = self.build()
        manual = app.api_revisions_save({"build_id": b["build_id"]})["revision"]
        fake, _ = self.designer_fake(app._state(b["build_id"]))
        with mock.patch.object(app.designer, "design", return_value=fake):
            out = app.api_design({"build_id": b["build_id"]})
        self.assertEqual(out["revision"]["rev_id"], manual["rev_id"])
        self.assertTrue(out["revision"]["unsaved"])  # the designer's changes are new, unsaved work
        stored = app.REVS.load_revision(app.CDB, manual["rev_id"])
        self.assertEqual([e["name"] for e in stored["deck"]], [e["name"] for e in b["deck"]])


if __name__ == "__main__":
    unittest.main()
