"""Revisions, memory, swap impact and comment revisions through the web API. Offline; temp user data."""
import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("PCB_NO_VENV", "1")
import app  # noqa: E402  (loads the card DB once, ~1s)
from pcb import preferences, revisions, taste  # noqa: E402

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
        self.assertEqual(r, {"saved": True, "promoted": []})
        mem = app.api_memory(b["build_id"])
        self.assertEqual([x["text"] for x in mem["deck"]], ["Takes raw power over a weaker on-theme card"])
        app.PREFS.add_why("Rhys the Exiled", "cccccccccccc", "X", "Y", chip="stronger")
        b2, out2 = self.swap()
        r2 = app.api_why({"build_id": b2["build_id"], "cut": out2["why"]["cut"], "add": out2["why"]["add"],
                          "chip": "stronger"})
        self.assertEqual(r2["promoted"], [])  # already promoted by Rhys + the first Anowon reason
        self.assertEqual([l["text"] for l in app.api_memory("")["craft"]],
                         ["Takes raw power over a weaker on-theme card"])

    def test_promotion_is_reported(self):
        app.PREFS.add_why("Rhys the Exiled", "cccccccccccc", "X", "Y", chip="cheaper")
        b, out = self.swap()
        r = app.api_why({"build_id": b["build_id"], "cut": out["why"]["cut"], "add": out["why"]["add"],
                         "chip": "cheaper"})
        self.assertEqual(r["promoted"], ["Prefers the cheaper card when the job is the same"])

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


if __name__ == "__main__":
    unittest.main()
