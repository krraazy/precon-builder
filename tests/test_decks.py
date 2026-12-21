"""Decks built by hand: the store, every change and the page, through the web API. Offline; temp user data."""
import os
import tempfile
import unittest
from unittest import mock

import app
from pcb import decks

LIST = "Commander\n1 Teysa Karlov\n\nDeck\n1 Sol Ring\n1 Swords to Plowshares\n30 Swamp\n1 Not A Real Card Name\n"


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for p in (mock.patch.object(app, "prefetch_images", lambda urls: None),
                  mock.patch.object(app, "DECKS", decks.Store(os.path.join(tmp.name, "decks")))):
            p.start()
            self.addCleanup(p.stop)

    def new(self, **k):
        return app.api_deck_new(k)

    def card(self, p, name):
        return next((c for c in p["cards"] if c["name"] == name), None)

    def note(self, p, key):
        return next((n["text"] for n in p["notes"] if n["key"] == key), None)


class New(Case):
    def test_an_empty_deck(self):
        p = self.new()
        self.assertEqual((p["name"], p["commanders"], p["cards"], p["stats"]["cards"]), ("Untitled deck", [], [], 0))
        self.assertIn("No commander", self.note(p, "commander"))
        self.assertIn("100 to add", self.note(p, "count"))

    def test_with_a_commander(self):
        p = self.new(commander="Teysa Karlov")
        self.assertEqual((p["name"], p["colors"], p["stats"]["cards"]), ("Teysa Karlov", "WB", 1))
        self.assertEqual(p["commanders"][0]["type"], "Creature")
        self.assertIsNone(self.note(p, "commander"))
        with self.assertRaisesRegex(ValueError, "can't be a commander"):
            self.new(commander="Sol Ring")
        with self.assertRaisesRegex(ValueError, "don't know"):
            self.new(commander="Teysa Karlovv")

    def test_a_pasted_list(self):
        p = self.new(text=LIST)
        self.assertEqual([c["name"] for c in p["commanders"]], ["Teysa Karlov"])
        self.assertEqual((self.card(p, "Swamp")["qty"], p["stats"]["cards"]), (30, 33))
        self.assertEqual([u["line"] for u in p["unread"]], ["1 Not A Real Card Name"])
        self.assertTrue(p["decklist"].startswith("Commander\n1 Teysa Karlov\n\nDeck\n1 Sol Ring"))

    def test_a_list_without_a_commander_is_still_a_deck(self):
        p = self.new(text="1 Sol Ring\n1 Mind Stone\n", name="  Rocks  ")
        self.assertEqual((p["name"], p["commanders"], len(p["cards"])), ("Rocks", [], 2))

    def test_it_is_saved_and_listed(self):
        p = self.new(text=LIST)
        again = app.api_deck_open({"id": p["id"]})
        self.assertEqual(again["decklist"], p["decklist"])
        listed = app.api_decks()["decks"]
        self.assertEqual([(d["name"], d["commanders"], d["colors"], d["cards"]) for d in listed],
                         [("Teysa Karlov", ["Teysa Karlov"], "WB", 33)])
        self.assertEqual(app.api_deck_delete({"id": p["id"]}), {"decks": []})
        with self.assertRaisesRegex(ValueError, "deleted"):
            app.api_deck_open({"id": p["id"]})
        for bad in ("../x", None, 5, "zzzzzzzzzzzz"):
            with self.assertRaisesRegex(ValueError, "isn't valid"):
                app.api_deck_open({"id": bad})

    def test_each_import_is_its_own_deck_in_my_decks(self):
        """The user's report (2026-12-21): importing a deck replaced the one there. Every import is a new deck."""
        first = self.new(text=LIST)
        second = self.new(text="Commander\n1 Anowon, the Ruin Thief\n\nDeck\n1 Sol Ring\n", name="Rogues")
        self.assertNotEqual(first["id"], second["id"])
        listed = app.api_decks()["decks"]
        self.assertEqual([d["name"] for d in listed], ["Rogues", "Teysa Karlov"])  # the newest first
        self.assertEqual(app.api_deck_open({"id": first["id"]})["decklist"], first["decklist"])  # untouched
        tile = listed[1]
        self.assertTrue(tile["image"].startswith("https://cards.scryfall.io/normal/"))
        self.assertEqual(tile["art"], tile["image"].replace("/normal/", "/art_crop/"))
        self.assertGreaterEqual(tile["updated"], tile["created"])
        app.api_deck_rename({"id": first["id"], "name": "Teysa's Aristocrats"})
        self.assertEqual({d["name"] for d in app.api_decks()["decks"]}, {"Rogues", "Teysa's Aristocrats"})
        self.assertEqual([d["name"] for d in app.api_deck_delete({"id": second["id"]})["decks"]], ["Teysa's Aristocrats"])
        self.assertEqual(decks.art_crop(None), None)
        self.assertEqual(decks.art_crop("https://cards.scryfall.io/large/front/a.jpg"), None)


class Change(Case):
    def setUp(self):
        super().setUp()
        self.id = self.new(text=LIST)["id"]

    def test_add_any_card_by_name(self):
        p = app.api_deck_add({"id": self.id, "name": "arcane signet"})
        self.assertEqual(self.card(p, "Arcane Signet")["qty"], 1)
        p = app.api_deck_add({"id": self.id, "name": "Arcane Signet", "qty": 2})
        self.assertEqual(self.card(p, "Arcane Signet")["qty"], 3)
        self.assertIn("Arcane Signet", self.note(p, "copies"))
        self.assertEqual(self.card(p, "Arcane Signet")["flags"], ["copies"])
        self.assertIsNone(self.card(p, "Swamp")["flags"] or None)  # any number of a basic land
        with self.assertRaisesRegex(ValueError, "Did you mean"):
            app.api_deck_add({"id": self.id, "name": "Arcane Signte"})
        with self.assertRaisesRegex(ValueError, "already the commander"):
            app.api_deck_add({"id": self.id, "name": "Teysa Karlov"})

    def test_a_refused_change_saves_nothing(self):
        before = app.api_deck_open({"id": self.id})
        for call, body in ((app.api_deck_add, {"name": "Nope Nope"}), (app.api_deck_qty, {"name": "Sol Ring", "qty": -1}),
                           (app.api_deck_qty, {"name": "Sol Ring", "qty": True}), (app.api_deck_qty, {"name": "Island", "qty": 1}),
                           (app.api_deck_tags, {"name": "Sol Ring", "tags": "ramp"}), (app.api_deck_rename, {"name": " "}),
                           (app.api_deck_commander, {"names": ["Sol Ring"]})):
            with self.subTest(body=body), self.assertRaises(ValueError):
                call(dict(body, id=self.id))
        self.assertEqual(app.api_deck_open({"id": self.id}), before)

    def test_counts_and_removing(self):
        p = app.api_deck_qty({"id": self.id, "name": "Swamp", "qty": 12})
        self.assertEqual((self.card(p, "Swamp")["qty"], p["stats"]["cards"]), (12, 15))
        p = app.api_deck_qty({"id": self.id, "name": "Sol Ring", "qty": 0})
        self.assertIsNone(self.card(p, "Sol Ring"))

    def test_tags_are_the_players_own_words(self):
        p = app.api_deck_tags({"id": self.id, "name": "Sol Ring", "tags": ["  Fast   mana ", "fast mana", "", "Pet card", 7]})
        self.assertEqual(self.card(p, "Sol Ring")["tags"], ["Fast mana", "Pet card"])
        self.assertEqual(p["tags"], ["Fast mana", "Pet card"])
        self.assertEqual(self.card(p, "Swamp")["tags"], [])
        p = app.api_deck_tags({"id": self.id, "name": "Sol Ring", "tags": []})
        self.assertEqual(p["tags"], [])

    def test_off_color_cards_are_said_not_blocked(self):
        p = app.api_deck_add({"id": self.id, "name": "Counterspell"})
        self.assertIn("Counterspell", self.note(p, "colors"))
        self.assertEqual(self.card(p, "Counterspell")["flags"], ["colors"])

    def test_changing_the_commander(self):
        app.api_deck_add({"id": self.id, "name": "Elenda, the Dusk Rose"})
        p = app.api_deck_commander({"id": self.id, "names": ["Elenda, the Dusk Rose"]})
        self.assertEqual([c["name"] for c in p["commanders"]], ["Elenda, the Dusk Rose"])
        self.assertIsNone(self.card(p, "Elenda, the Dusk Rose"))
        with self.assertRaisesRegex(ValueError, "can't lead a deck together"):
            app.api_deck_commander({"id": self.id, "names": ["Elenda, the Dusk Rose", "Teysa Karlov"]})
        p = app.api_deck_commander({"id": self.id, "names": []})
        self.assertEqual((p["commanders"], p["colors"]), ([], ""))
        self.assertIsNone(self.note(p, "colors"))

    def test_rename(self):
        self.assertEqual(app.api_deck_rename({"id": self.id, "name": "Ghost  council"})["name"], "Ghost council")

    def test_pasting_more_cards_into_a_deck(self):
        p = app.api_deck_import({"id": self.id, "text": "2 Sol Ring\n1 Mind Stone\n1 Teysa Karlov\n3 Blorp Zzz\n"})
        self.assertEqual((self.card(p, "Sol Ring")["qty"], self.card(p, "Mind Stone")["qty"]), (3, 1))
        self.assertEqual([c["name"] for c in p["commanders"]], ["Teysa Karlov"])
        self.assertIsNone(self.card(p, "Teysa Karlov"))
        self.assertEqual(len(p["unread"]), 2)

    def test_an_unread_line_is_named_or_dropped(self):
        p = app.api_deck_import({"id": self.id, "text": "2 Arcane Signte\n"})
        self.assertEqual(p["unread"][-1]["suggestions"][:1], ["Arcane Signet"])
        p = app.api_deck_line({"id": self.id, "line": "2 Arcane Signte", "name": "Arcane Signet"})
        self.assertEqual((self.card(p, "Arcane Signet")["qty"], len(p["unread"])), (2, 1))
        p = app.api_deck_line({"id": self.id, "line": "1 Not A Real Card Name"})
        self.assertEqual(p["unread"], [])
        with self.assertRaisesRegex(ValueError, "already gone"):
            app.api_deck_line({"id": self.id, "line": "1 Not A Real Card Name"})


class Numbers(Case):
    def test_what_the_page_counts(self):
        p = self.new(text=LIST)
        s = p["stats"]
        self.assertEqual({t["type"]: t["count"] for t in s["types"]}, {"Creature": 1, "Instant": 1, "Artifact": 1, "Land": 30})
        self.assertEqual([r["count"] for r in s["curve"]], [0, 2, 0, 0, 1, 0, 0, 0])  # lands aren't on the curve
        self.assertEqual(s["avg_mv"], 2.0)
        colors = {c["color"]: c for c in s["colors"]}
        self.assertEqual((colors["W"]["pips"], colors["B"]["pips"], colors["B"]["sources"], colors["W"]["sources"]), (2, 1, 30, 0))
        self.assertGreater(s["price"], 0)

    def test_a_full_legal_deck_has_nothing_to_say(self):
        p = self.new(text="Commander\n1 Teysa Karlov\n\nDeck\n1 Sol Ring\n98 Swamp\n")
        self.assertEqual((p["stats"]["cards"], p["notes"]), (100, []))

    def test_the_audit_reads_the_deck_as_written(self):
        from pcb.audit import names
        p = self.new(text=LIST)
        d = names.read(app.audit_cards(), p["decklist"])
        self.assertEqual(([c["name"] for c in d.commanders], sum(e.qty for e in d.entries)), (["Teysa Karlov"], 32))


if __name__ == "__main__":
    unittest.main()
