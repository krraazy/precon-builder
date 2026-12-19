"""Revisions, memory, swap impact and comment revisions through the web API. Offline; temp user data."""
import os
import tempfile
import threading
import time
import types
import unittest
from unittest import mock

os.environ.setdefault("PCB_NO_VENV", "1")
import app  # noqa: E402  (loads the card DB once, ~1s)
from pcb import playtest, preferences, revisions, rules, taste  # noqa: E402
from tests import helpers  # noqa: E402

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


class UndoAddAndShortJobs(AppCase):
    """Taking a swap back, adding a card by name, and swaps for a job the deck is short of (2026-12-18)."""

    def swap(self, b):
        card = self.synergy_card(b)
        alt = app.api_alternatives({"build_id": b["build_id"], "name": card["name"]})["alternatives"][0]
        return card, alt, app.api_swap({"build_id": b["build_id"], "old": card["name"], "new": alt["name"], "tag": "proven"})

    def test_undo_puts_the_cut_card_back_as_it_was(self):
        b = self.build()
        card, alt, out = self.swap(b)
        self.assertTrue(next(e for e in out["deck"] if e["name"] == alt["name"])["can_undo"])
        back = app.api_swap_undo({"build_id": b["build_id"], "name": alt["name"]})
        self.assertEqual(back["undone"], {"cut": alt["name"], "back": card["name"]})
        self.assertEqual([e["name"] for e in back["deck"]], [e["name"] for e in b["deck"]])
        row = next(e for e in back["deck"] if e["name"] == card["name"])
        self.assertEqual((row["tag"], row["why"], row["can_undo"]), (card["tag"], card["why"], False))
        self.assertFalse(back["revision"]["unsaved"])  # nothing else changed, so the deck is the saved one again
        self.assertEqual(app.TASTE.card_scores()[alt["name"]], 0)  # the swap and its undo cancel out
        self.assertEqual(app.TASTE.card_scores()[card["name"]], 0)

    def test_undo_after_a_save_leaves_unsaved_changes(self):
        b = self.build()
        _, alt, _ = self.swap(b)
        app.api_revisions_save({"build_id": b["build_id"]})
        back = app.api_swap_undo({"build_id": b["build_id"], "name": alt["name"]})
        self.assertTrue(back["revision"]["unsaved"])

    def test_undo_twice_or_of_another_card_is_refused(self):
        b = self.build()
        card, alt, _ = self.swap(b)
        app.api_swap_undo({"build_id": b["build_id"], "name": alt["name"]})
        for name in (alt["name"], card["name"]):
            with self.assertRaises(ValueError):
                app.api_swap_undo({"build_id": b["build_id"], "name": name})

    def outsider(self, b, slot="synergy"):
        """A legal card the builder never scored for this deck."""
        state = app._state(b["build_id"])
        known = {e["name"] for e in state["pool"]} | {e["name"] for e in state["deck"]}
        return next(c for c in app.CDB.by_id.values() if c["name"] not in known and app._slot_for(c) == slot
                    and app.CDB.by_name.get(c["name"].lower()) is c and app._why_not(state, c) is None)

    def test_add_options_offer_the_weakest_cards_and_never_a_pick(self):
        b = self.build()
        _, alt, _ = self.swap(b)  # alt is now the player's pick
        card = self.outsider(b)
        out = app.api_add_options({"build_id": b["build_id"], "name": card["name"]})
        self.assertIsNone(out["refused"])
        self.assertEqual(out["slot"], "synergy")
        self.assertTrue(out["cuts"])
        self.assertNotIn(alt["name"], [c["name"] for c in out["cuts"]])
        self.assertTrue(all(c["slot"] == "synergy" for c in out["cuts"]))

    def test_add_swaps_in_a_card_from_outside_the_pool_and_can_be_undone(self):
        b = self.build()
        card = self.outsider(b)
        cut = app.api_add_options({"build_id": b["build_id"], "name": card["name"]})["cuts"][0]["name"]
        out = app.api_swap({"build_id": b["build_id"], "old": cut, "new": card["name"], "reslot": True})
        row = next(e for e in out["deck"] if e["name"] == card["name"])
        self.assertEqual((row["tag"], row["slot"], row["replaced"]), ("pick", "synergy", cut))
        self.assertEqual(sum(e["qty"] for e in out["deck"]), sum(e["qty"] for e in b["deck"]))
        back = app.api_swap_undo({"build_id": b["build_id"], "name": card["name"]})
        self.assertIn(cut, [e["name"] for e in back["deck"]])

    def test_add_refuses_with_a_reason(self):
        b = self.build()
        state = app._state(b["build_id"])
        off = next(c for c in app.CDB.by_id.values() if c["legal_commander"] and "G" in (c["color_identity"] or ""))
        out = app.api_add_options({"build_id": b["build_id"], "name": off["name"]})
        self.assertEqual(out["refused"], "it is outside your commander's colors")
        self.assertEqual(out["cuts"], [])
        with self.assertRaises(ValueError):
            app.api_swap({"build_id": b["build_id"], "old": state["deck"][0]["name"], "new": off["name"], "reslot": True})
        inside = b["deck"][0]["name"]
        self.assertEqual(app.api_add_options({"build_id": b["build_id"], "name": inside})["refused"], "it is already in the deck")
        with self.assertRaises(ValueError):
            app.api_add_options({"build_id": b["build_id"], "name": "Not A Real Card Name"})

    def test_a_plain_swap_still_needs_a_pool_card(self):
        b = self.build()
        card = self.outsider(b)
        with self.assertRaises(ValueError):
            app.api_swap({"build_id": b["build_id"], "old": self.synergy_card(b)["name"], "new": card["name"]})

    def test_swaps_for_a_short_job_cut_the_weakest_theme_card_and_count_as_that_job(self):
        b = self.build()
        state = app._state(b["build_id"])
        out = app.api_alternatives({"build_id": b["build_id"], "role": "wipe"})
        self.assertEqual(out["slot"], "wipe")
        self.assertTrue(out["alternatives"])
        self.assertEqual(out["cut"], app._weakest(state, "synergy", 1)[0]["name"])
        pool = {e["name"]: e for e in state["pool"]}
        self.assertTrue(all(pool[a["name"]]["primary"] == "wipe" for a in out["alternatives"]))
        wipes = lambda p: next(r["value"] for r in p["report"]["comparison"] if r["metric"] == "Board wipes")
        done = app.api_swap({"build_id": b["build_id"], "old": out["cut"], "new": out["alternatives"][0]["name"],
                             "tag": "proven", "reslot": True})
        self.assertEqual(wipes(done), wipes(b) + 1)
        self.assertEqual(next(e for e in done["deck"] if e["name"] == out["alternatives"][0]["name"])["slot"], "wipe")
        with self.assertRaises(ValueError):
            app.api_alternatives({"build_id": b["build_id"], "role": "synergy"})

    def test_card_search_finds_any_card(self):
        out = app.api_card_search("sol rin")["results"]
        self.assertEqual(out[0]["name"], "Sol Ring")
        self.assertEqual(app.api_card_search("so")["results"], [])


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
        with open(app._state(b["build_id"])["review"]["review"], encoding="utf-8") as f:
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
        with open(paths["feedback"], "a", encoding="utf-8") as f:
            f.write("too many rocks\n")
        card = self.synergy_card(b)
        alt = app.api_alternatives({"build_id": b["build_id"], "name": card["name"]})["alternatives"][0]["name"]
        app.api_swap({"build_id": b["build_id"], "old": card["name"], "new": alt, "tag": "proven"})
        saved = app.api_revisions_save({"build_id": b["build_id"]})
        again = app._state(b["build_id"])["review"]
        self.assertNotEqual(again["review"], paths["review"])  # a new revision, a new review
        with open(again["review"], encoding="utf-8") as f:
            self.assertIn(alt, f.read())
        with open(paths["feedback"], encoding="utf-8") as f:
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


class PlaytestViews(AppCase):
    """GET /api/playtest/replay and /api/playtest/cards: one simulated game turn by turn, and what the simulator read
    each card to do, so the player can check the sim (spec s.17)."""

    def test_a_replay_is_one_seeded_game_turn_by_turn(self):
        b = self.build()
        with mock.patch.object(app, "playtest_params", lambda: dict(app.simcards.params(), pod_source=None)):
            g = app.api_playtest_replay(b["build_id"], "5")
            again = app.api_playtest_replay(b["build_id"], "5")
        self.assertEqual(g, again)
        self.assertEqual(g["seed"], 5)
        self.assertTrue(g["turns"])
        for t in g["turns"]:
            for k in ("t", "lands", "mana", "spent", "cast", "damage", "bodies", "power", "table"):
                self.assertIn(k, t)
            self.assertEqual(len(t["table"]), 3)
        for k in ("ko1", "end", "died", "outs", "opponents", "on_pace", "mulligans", "seat", "received"):
            self.assertIn(k, g)
        self.assertNotIn("cards", g)  # the per-card totals aren't part of a replay
        self.assertIn("opponents_modelled", g)

    def test_the_card_reads_cover_the_deck_and_flag_unread_cards(self):
        b = self.build()
        out = app.api_playtest_cards(b["build_id"])
        names = {e["name"] for e in b["deck"]} | set(b["info"]["names"])
        self.assertEqual({c["name"] for c in out["cards"]}, names)
        for c in out["cards"]:
            for k in ("name", "quality", "read", "body", "reads", "unread", "commander"):
                self.assertIn(k, c)
        self.assertTrue(any(c["commander"] for c in out["cards"]))
        self.assertEqual(out["coverage"]["total"], len({e["name"] for e in b["deck"] if e["slot"] != "land"}))
        unread = [c for c in out["cards"] if not c["read"]]
        self.assertEqual({c["name"] for c in unread}, set(out["coverage"]["unread"]))


class Playtest(AppCase):
    """POST /api/playtest: a background job like a comment revision (the loop itself is tested in test_reslot); its
    record is saved with the revision, shown stale once the deck changes, and busies the deck while it runs."""

    def playtest(self, b, swap=True, error=None, **body):
        calls = []

        def fake(cdb, model, state, target=None, fix=True, keep=(), recheck=None, progress=None, P=None):
            calls.append({"target": target, "fix": fix, "keep": keep, "P": P})
            if error:
                raise error
            for stage in ("playtest-baseline", "playtest-round", "playtest-confirm", "playtest-report"):
                progress(stage, stage)
            return helpers.fake_playtest(state, swap=swap, target=target if target is not None else 0.6)

        inline = lambda target, daemon: types.SimpleNamespace(start=target)  # noqa: E731  the job runs here, now
        with mock.patch.object(app.threading, "Thread", inline), mock.patch.object(app.reslot, "run", fake):
            out = app.api_playtest(dict({"build_id": b["build_id"]}, **body))
        self.assertEqual(out, {"build_id": b["build_id"], "pending": True})
        return app.api_progress(b["build_id"]), calls

    def test_playtest_saves_a_revision_with_findings(self):
        b = self.build()
        prog, calls = self.playtest(b, target=0.99)
        self.assertEqual(prog["stage"], "done")
        out = prog["build"]
        rec = out["playtest"]
        self.assertEqual(calls[0]["target"], 0.99)
        self.assertIs(calls[0]["fix"], True)
        self.assertTrue(rec["swaps"])
        self.assertIs(rec["stale"], False)
        self.assertNotIn("deck", rec)
        state = app._state(b["build_id"])
        self.assertEqual(state["revision"]["source"], "revised")
        self.assertTrue(state["revision"]["comment"].startswith("Playtested: 52% -> 58% of games on pace (target 99%), 1 swap"))
        self.assertTrue(state["playtest"]["swaps"])
        self.assertFalse(state.get("unsaved"))
        added = next(e for e in out["deck"] if e.get("tag") == "playtest")
        self.assertTrue(added["why"].startswith("Playtest ("))
        with open(state["review"]["review"], encoding="utf-8") as f:
            text = f.read()
        self.assertIn("## Playtest", text)
        self.assertLess(text.index("## Rule checks"), text.index("## Playtest"))
        self.assertLess(text.index("## Playtest"), text.index("## Decklist"))
        opened = app.api_revisions_open({"rev_id": state["revision"]["rev_id"]})
        self.assertEqual(opened["playtest"]["swaps"], rec["swaps"])
        self.assertIs(opened["playtest"]["stale"], False)
        self.assertIn("Playtest: on pace in 58% of 1,000 simulated games", out["report"]["playtest_line"])

    def test_no_swaps_stores_the_record_on_the_current_revision(self):
        b = self.build()
        prog, _ = self.playtest(b, swap=False, target=0.0)
        state = app._state(b["build_id"])
        self.assertEqual(state["revision"]["rev_id"], b["revision"]["rev_id"])  # no new revision
        self.assertEqual(state["revision"]["source"], "original")
        self.assertEqual(state["playtest"]["swaps"], [])
        opened = app.api_revisions_open({"rev_id": b["revision"]["rev_id"]})
        self.assertEqual(opened["playtest"]["stopped"], "no hole past WotC's line")
        self.assertEqual([e["name"] for e in opened["deck"]], [e["name"] for e in b["deck"]])

    def test_busy_while_playtesting(self):
        b = self.build()
        state = app._state(b["build_id"])
        card = self.synergy_card(b)
        new = next(e for e in state["pool"] if e["name"] not in {d["name"] for d in state["deck"]})
        state["playtesting"] = True
        for call in (lambda: app.api_swap({"build_id": b["build_id"], "old": card["name"], "new": new["name"]}),
                     lambda: app.api_revisions_save({"build_id": b["build_id"]}),
                     lambda: app.api_tune({"build_id": b["build_id"], "bracket": 3}),
                     lambda: app.api_revise({"build_id": b["build_id"], "comment": "more theft"}),
                     lambda: app.api_design({"build_id": b["build_id"]}),
                     lambda: app.api_playtest({"build_id": b["build_id"]})):
            with self.assertRaises(ValueError):
                call()
        state["playtesting"] = False
        prog, _ = self.playtest(b, error=ValueError("boom"))
        self.assertEqual(prog["stage"], "error")
        self.assertIn("boom", prog["error"])
        self.assertFalse(app._state(b["build_id"])["playtesting"])
        self.assertFalse(app._busy(app._state(b["build_id"])))

    def test_a_changed_deck_marks_the_record_stale(self):
        b = self.build()
        prog, _ = self.playtest(b)
        self.assertIs(prog["build"]["playtest"]["stale"], False)
        state = app._state(b["build_id"])
        card = next(e for e in state["deck"] if e["slot"] == "synergy" and e.get("tag") != "playtest")
        new = next(e for e in state["pool"] if e["name"] not in {d["name"] for d in state["deck"]}
                   and e["primary"] == "synergy")
        out = app.api_swap({"build_id": b["build_id"], "old": card["name"], "new": new["name"]})
        self.assertIs(out["playtest"]["stale"], True)
        self.assertEqual(out["playtest"]["signature"], prog["build"]["playtest"]["signature"])
        self.assertNotEqual(playtest.signature(state["deck"]), out["playtest"]["signature"])

    def test_without_a_playtest_the_payload_says_none(self):
        b = self.build()
        self.assertIsNone(b["playtest"])
        self.assertIsNone(b["report"]["playtest_line"])

    def test_the_job_passes_the_design_keep_and_a_pod_source(self):
        b = self.build()
        _, calls = self.playtest(b, fix=False)
        self.assertIs(calls[0]["fix"], False)
        self.assertEqual(calls[0]["keep"], set())
        self.assertTrue(calls[0]["P"].get("pod_source"))


if __name__ == "__main__":
    unittest.main()
