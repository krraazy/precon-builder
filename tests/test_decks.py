"""Decks built by hand: the store, every change and the page, through the web API. Offline; temp user data."""
import json
import os
import tempfile
import unittest
from unittest import mock

from pcb import decks, net, printings
from pcb.audit import store
from tests import helpers

app = helpers.app()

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
        self.assertEqual(tile["art"], net.art_image(tile["image"]))
        self.assertTrue(tile["art"].startswith("https://cards.scryfall.io/art/"))
        self.assertEqual(tile["artist"], app.audit_cards().by_name["teysa karlov"].get("artist"))
        self.assertGreaterEqual(tile["updated"], tile["created"])
        app.api_deck_rename({"id": first["id"], "name": "Teysa's Aristocrats"})
        self.assertEqual({d["name"] for d in app.api_decks()["decks"]}, {"Rogues", "Teysa's Aristocrats"})
        self.assertEqual([d["name"] for d in app.api_deck_delete({"id": second["id"]})["decks"]], ["Teysa's Aristocrats"])


class Art(unittest.TestCase):
    """Scryfall's image change (2026-10-14): from 2027-01-01 the art_crop JPEG is gone and the `art` WebP replaces it;
    the `normal` JPEG stays, renamed `jpeg` in the API."""
    def test_the_art_is_the_webp_beside_the_card_image(self):
        self.assertEqual(
            net.art_image("https://cards.scryfall.io/normal/front/8/e/8ee443cc-e17a-493b-9c93-1f9e141a30e4.jpg?1789644446"),
            "https://cards.scryfall.io/art/front/8/e/8ee443cc-e17a-493b-9c93-1f9e141a30e4.webp?1789644446")
        self.assertEqual(net.art_image("https://cards.scryfall.io/normal/back/f/6/f6cd.jpg"),
                         "https://cards.scryfall.io/art/back/f/6/f6cd.webp")
        for no in (None, "", "https://cards.scryfall.io/large/front/a.jpg", "https://example.com/normal/front/a.jpg",
                   "https://cards.scryfall.io/normal/front/a.png", "/img?u=x"):
            with self.subTest(image=no):
                self.assertIsNone(net.art_image(no))

    def test_the_card_image_is_read_under_either_name(self):
        self.assertEqual(net.card_image({"normal": "a", "jpeg": "b"}), "a")
        self.assertEqual(net.card_image({"jpeg": "b", "grid": "c"}), "b")
        self.assertIsNone(net.card_image({}))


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


class Printings(Case):
    """The printing a Moxfield or Archidekt list names (set and collector number) is the art the deck shows, saves and
    exports. Scryfall is faked: it knows three printings."""
    LIST = ("Commander\n1 Teysa Karlov (RNA) 212 *F*\n\nDeck\n1 Sol Ring (C21) 263 #Ramp\n"
            "1 Swords to Plowshares (STA) 10 *E*\n1 Mind Stone\n1 Arcane Signet (ZZZ) 1\n1 Orzhov Signet (C21) 263\n")

    def setUp(self):
        super().setUp()
        cdb = app.audit_cards()
        self.known = {k: cdb.by_name[n]["oracle_id"] for k, n in
                      (("rna/212", "teysa karlov"), ("c21/263", "sol ring"), ("sta/10", "swords to plowshares"))}
        self.asked, self.down = [], False
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for p in (mock.patch.object(net, "post_json", side_effect=self.scryfall),
                  mock.patch.object(net, "_throttle", lambda host: None),
                  mock.patch.object(printings, "PATH", os.path.join(tmp.name, "printings.json")),
                  mock.patch.object(printings, "_missed", set())):
            p.start()
            self.addCleanup(p.stop)

    def scryfall(self, url, payload):
        self.assertEqual(url, printings.COLLECTION)
        keys = ["%s/%s" % (i["set"], i["collector_number"]) for i in payload["identifiers"]]
        self.asked.append(keys)
        if self.down:
            return None
        return {"object": "list", "not_found": [k for k in keys if k not in self.known],
                "data": [{"set": k.split("/")[0], "collector_number": k.split("/")[1], "oracle_id": self.known[k],
                          "image_uris": {"normal": self.art(k)}, "artist": "Artist of " + k} for k in keys if k in self.known]}

    @staticmethod
    def art(key):
        return "https://cards.scryfall.io/normal/front/x/%s.jpg" % key.replace("/", "-")

    def usual(self, name):
        return app.audit_cards().by_name[name.lower()]["image"]

    def images(self, p):
        return {c["name"]: c["image"] for c in p["commanders"] + p["cards"]}

    def test_the_lists_art_is_shown_saved_and_exported(self):
        p = self.new(text=self.LIST)
        self.assertEqual(self.images(p), {
            "Teysa Karlov": self.art("rna/212"), "Sol Ring": self.art("c21/263"),
            "Swords to Plowshares": self.art("sta/10"), "Mind Stone": self.usual("Mind Stone"),
            "Arcane Signet": self.usual("Arcane Signet"),  # Scryfall doesn't know that printing
            "Orzhov Signet": self.usual("Orzhov Signet")})  # that printing is Sol Ring's
        self.assertEqual(p["decklist"].split("\n"), [
            "Commander", "1 Teysa Karlov (RNA) 212", "", "Deck", "1 Sol Ring (C21) 263", "1 Swords to Plowshares (STA) 10",
            "1 Mind Stone", "1 Arcane Signet (ZZZ) 1", "1 Orzhov Signet (C21) 263"])
        self.assertEqual(self.asked, [["c21/263", "rna/212", "sta/10", "zzz/1"]])  # one request for the whole deck
        again = app.api_deck_open({"id": p["id"]})
        self.assertEqual((self.images(again), len(self.asked)), (self.images(p), 1))  # looked up once
        tile = app.api_decks()["decks"][0]
        self.assertEqual((tile["image"], tile["art"], tile["artist"]),
                         (self.art("rna/212"), "https://cards.scryfall.io/art/front/x/rna-212.webp", "Artist of rna/212"))
        self.assertEqual(self.card(again, "Sol Ring")["artist"], "Artist of c21/263")  # the printing's, not the usual
        self.assertEqual(self.card(again, "Mind Stone")["artist"], app.audit_cards().by_name["mind stone"].get("artist"))

    def test_while_scryfall_is_down_the_usual_art_shows_and_it_is_asked_again(self):
        self.down = True
        p = self.new(text=self.LIST)
        self.assertEqual(self.images(p)["Sol Ring"], self.usual("Sol Ring"))
        self.assertIn("1 Sol Ring (C21) 263", p["decklist"])  # the printing is kept all the same
        self.down = False
        self.assertEqual(self.images(app.api_deck_open({"id": p["id"]}))["Sol Ring"], self.art("c21/263"))

    def test_pasting_a_list_into_a_deck_brings_its_art(self):
        deck_id = self.new(text="Commander\n1 Teysa Karlov\n\nDeck\n1 Sol Ring\n")["id"]
        p = app.api_deck_import({"id": deck_id, "text": "1 Sol Ring (C21) 263\n1 Swords to Plowshares (STA) 10\n"})
        self.assertEqual((self.images(p)["Sol Ring"], self.images(p)["Swords to Plowshares"]),
                         (self.art("c21/263"), self.art("sta/10")))
        self.assertEqual(self.images(p)["Teysa Karlov"], self.usual("Teysa Karlov"))
        app.api_deck_qty({"id": deck_id, "name": "Swords to Plowshares", "qty": 0})
        app.api_deck_import({"id": deck_id, "text": "1 Mind Stone\n"})
        self.assertEqual(set(app.DECKS.load(deck_id)["printings"]), {"Sol Ring"})  # a card that left lost its printing

    def test_an_unread_line_keeps_its_printing(self):
        deck_id = self.new(commander="Teysa Karlov")["id"]
        p = app.api_deck_import({"id": deck_id, "text": "1 Sol Rnig (C21) 263\n"})
        p = app.api_deck_line({"id": deck_id, "line": p["unread"][0]["line"], "name": "Sol Ring"})
        self.assertEqual(self.images(p)["Sol Ring"], self.art("c21/263"))

    def test_the_audit_shows_the_same_art(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        exported = self.new(text=self.LIST)["decklist"]
        with mock.patch.object(app, "AUDITS", store.Store(os.path.join(tmp.name, "audits"))), \
                mock.patch.object(app.pool, "find_combos", return_value=[]):
            p = app.api_audit_start({"text": exported, "bracket": 3, "role": "accelerator"})
            listed = app.api_audits()["audits"]
        self.assertEqual({n: p["cards"][n]["image"] for n in ("Teysa Karlov", "Sol Ring", "Mind Stone")},
                         {"Teysa Karlov": self.art("rna/212"), "Sol Ring": self.art("c21/263"),
                          "Mind Stone": self.usual("Mind Stone")})
        self.assertEqual({n: p["cards"][n]["artist"] for n in ("Sol Ring", "Mind Stone")},
                         {"Sol Ring": "Artist of c21/263", "Mind Stone": app.audit_cards().by_name["mind stone"].get("artist")})
        self.assertIn("1 Sol Ring (C21) 263", p["decklist"])
        self.assertEqual(listed[0]["image"], self.art("rna/212"))

    def test_a_printing_kept_before_artists_were_is_asked_once_more(self):
        net.write_atomic(printings.PATH, json.dumps({"c21/263": {"oracle_id": self.known["c21/263"], "image": self.art("c21/263")}}))
        text = "Commander\n1 Teysa Karlov\n\nDeck\n1 Sol Ring (C21) 263\n"
        self.assertEqual(self.card(self.new(text=text), "Sol Ring")["artist"], "Artist of c21/263")
        self.assertEqual(self.card(self.new(text=text), "Sol Ring")["artist"], "Artist of c21/263")
        self.assertEqual(self.asked, [["c21/263"]])


class Considering(Case):
    """The pile beside the deck: kept with it, never counted, exported or audited."""

    def test_a_card_set_beside_the_deck_is_not_counted(self):
        p = self.new(text=LIST)
        q = app.api_deck_add({"id": p["id"], "name": "Mind Stone", "board": "maybe"})
        self.assertEqual(([c["name"] for c in q["considering"]], q["stats"]["cards"]), (["Mind Stone"], p["stats"]["cards"]))
        self.assertEqual((q["stats"]["curve"], q["stats"]["price"]), (p["stats"]["curve"], p["stats"]["price"]))
        self.assertNotIn("Mind Stone", q["decklist"])
        self.assertIsNone(self.card(q, "Mind Stone"))

    def test_moving_a_card_out_and_back_keeps_its_copies_and_tags(self):
        deck_id = self.new(text=LIST)["id"]
        app.api_deck_tags({"id": deck_id, "name": "Swamp", "tags": ["mana"]})
        p = app.api_deck_move({"id": deck_id, "name": "Swamp", "to": "maybe"})
        self.assertEqual((p["stats"]["cards"], p["considering"][0]["qty"], p["considering"][0]["tags"]), (3, 30, ["mana"]))
        p = app.api_deck_move({"id": deck_id, "name": "Swamp", "to": "deck"})
        self.assertEqual((p["considering"], self.card(p, "Swamp")["qty"], self.card(p, "Swamp")["tags"]), ([], 30, ["mana"]))
        with self.assertRaisesRegex(ValueError, "in the deck or in the Considering pile"):
            app.api_deck_move({"id": deck_id, "name": "Swamp", "to": "sideboard"})
        with self.assertRaisesRegex(ValueError, "isn't in the deck"):
            app.api_deck_move({"id": deck_id, "name": "Mind Stone", "to": "maybe"})

    def test_a_card_is_in_one_pile(self):
        deck_id = self.new(text=LIST)["id"]
        with self.assertRaisesRegex(ValueError, "already in the deck"):
            app.api_deck_add({"id": deck_id, "name": "Sol Ring", "board": "maybe"})
        app.api_deck_add({"id": deck_id, "name": "Mind Stone", "board": "maybe"})
        p = app.api_deck_add({"id": deck_id, "name": "Mind Stone"})  # adding the card they were considering puts it in
        self.assertEqual((p["considering"], self.card(p, "Mind Stone")["qty"]), ([], 1))

    def test_a_list_brings_its_sideboard_and_maybeboard(self):
        p = self.new(text=LIST + "\nSideboard\n1 Mind Stone\n1 Sol Ring\n\nMaybeboard\n2 Arcane Signet\n\nTokens\n1 Thought Vessel\n")
        self.assertEqual([(c["name"], c["qty"]) for c in p["considering"]], [("Mind Stone", 1), ("Arcane Signet", 2)])
        self.assertEqual(p["stats"]["cards"], 33)

    def test_the_audit_never_sees_the_pile(self):
        from pcb.audit import names
        deck = names.read(app.audit_cards(), LIST.replace("1 Not A Real Card Name\n", "") + "\nConsidering\n1 Mind Stone\n")
        self.assertEqual(([e.card["name"] for e in deck.beside], "Mind Stone" in [e.card["name"] for e in deck.entries]),
                         (["Mind Stone"], False))


class Undo(Case):
    def test_every_change_can_be_taken_back_and_put_back(self):
        p = self.new(text=LIST)
        self.assertEqual((p["can_undo"], p["can_redo"]), (False, False))
        deck_id = p["id"]
        app.api_deck_add({"id": deck_id, "name": "Mind Stone"})
        p = app.api_deck_qty({"id": deck_id, "name": "Sol Ring", "qty": 0})
        self.assertEqual((self.card(p, "Sol Ring"), p["can_undo"]), (None, True))
        p = app.api_deck_undo({"id": deck_id})
        self.assertEqual((self.card(p, "Sol Ring")["qty"], self.card(p, "Mind Stone")["qty"], p["can_redo"]), (1, 1, True))
        p = app.api_deck_undo({"id": deck_id})
        self.assertEqual((self.card(p, "Mind Stone"), p["can_undo"]), (None, False))
        with self.assertRaisesRegex(ValueError, "nothing to undo"):
            app.api_deck_undo({"id": deck_id})
        p = app.api_deck_undo({"id": deck_id, "redo": True})
        p = app.api_deck_undo({"id": deck_id, "redo": True})
        self.assertEqual((self.card(p, "Sol Ring"), self.card(p, "Mind Stone")["qty"], p["can_redo"]), (None, 1, False))

    def test_a_new_change_ends_redo_and_a_refused_one_leaves_nothing(self):
        deck_id = self.new(text=LIST)["id"]
        app.api_deck_add({"id": deck_id, "name": "Mind Stone"})
        app.api_deck_undo({"id": deck_id})
        with self.assertRaises(ValueError):
            app.api_deck_add({"id": deck_id, "name": "Not A Card At All"})
        self.assertTrue(app.api_deck_open({"id": deck_id})["can_redo"])
        p = app.api_deck_rename({"id": deck_id, "name": "Other"})
        self.assertEqual((p["can_redo"], p["can_undo"]), (False, True))
        self.assertEqual(app.api_deck_undo({"id": deck_id})["name"], "Teysa Karlov")

    def test_only_the_last_steps_are_kept(self):
        deck_id = self.new(text=LIST)["id"]
        for n in range(2, decks.MAX_STEPS + 8):
            app.api_deck_qty({"id": deck_id, "name": "Swamp", "qty": n})
        self.assertEqual(len(app.DECKS.load(deck_id)["past"]), decks.MAX_STEPS)


class Numbers(Case):
    def test_the_curve_by_type_and_the_land_odds(self):
        p = self.new(text="Commander\n1 Teysa Karlov\n\nDeck\n1 Sol Ring\n1 Swords to Plowshares\n38 Swamp\n59 Mind Stone\n")
        s = p["stats"]
        self.assertEqual((s["lands"], s["nonlands"], s["median_mv"]), (38, 62, 2))
        self.assertEqual((s["curve_kinds"][1]["Artifact"], s["curve_kinds"][1]["Instant"], s["curve_kinds"][4]["Creature"]), (1, 1, 1))
        self.assertEqual(sum(sum(v for k, v in row.items() if k != "mv") for row in s["curve_kinds"]), 62)
        odds_ = s["odds"]
        self.assertEqual((odds_["lands"], odds_["library"]), (38, 99))
        self.assertAlmostEqual(sum(row["pct"] for row in odds_["hand"]), 100, delta=0.5)
        self.assertEqual(odds_["hand"][3]["pct"], 29.6)  # 38 lands in 99: three in the opening seven
        self.assertEqual([d["turn"] for d in odds_["drops"]], [2, 3, 4, 5, 6])
        self.assertTrue(all(a["pct"] > b["pct"] for a, b in zip(odds_["drops"], odds_["drops"][1:])))

    def test_no_odds_for_a_deck_too_small_to_draw_from(self):
        self.assertIsNone(self.new(text="1 Sol Ring\n3 Swamp\n")["stats"]["odds"])


class PickedArt(Case):
    """The art picker: every printing of a card from one Scryfall search, and the player's pick kept with the deck."""
    FOUND = {"data": [
        {"set": "c21", "collector_number": "263", "set_name": "Commander 2021", "released_at": "2021-04-23", "artist": "Mike Bierek",
         "oracle_id": None, "image_uris": {"normal": "https://cards.scryfall.io/normal/front/c/2/c21-263.jpg"}},
        {"set": "lea", "collector_number": "270", "set_name": "Limited Edition Alpha", "released_at": "1993-08-05", "artist": "Mark Tedin",
         "oracle_id": None, "image_uris": {"normal": "https://cards.scryfall.io/normal/front/l/e/lea-270.jpg"}},
        {"set": "xxx", "collector_number": "1", "set_name": "Another card", "released_at": "2020-01-01", "artist": "Nobody",
         "oracle_id": "not-this-card", "image_uris": {"normal": "https://cards.scryfall.io/normal/front/x/x/xxx-1.jpg"}}]}

    def setUp(self):
        super().setUp()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        ring = app.audit_cards().by_name["sol ring"]["oracle_id"]
        found = {"data": [dict(c, oracle_id=c["oracle_id"] or ring) for c in self.FOUND["data"]]}
        self.asked = []
        for p in (mock.patch.object(printings, "PATH", os.path.join(tmp.name, "printings.json")),
                  mock.patch.object(printings, "_missed", set()),
                  mock.patch.object(printings, "_fetch", side_effect=AssertionError("a picked printing is already known")),
                  mock.patch.object(net, "get_json", lambda url, params=None, **k: self.asked.append(params) or found)):
            p.start()
            self.addCleanup(p.stop)

    def test_the_picker_lists_this_card_s_printings_from_one_search(self):
        deck_id = self.new(text=LIST)["id"]
        got = app.api_deck_printings({"id": deck_id, "name": "sol ring"})
        self.assertEqual([(p["set"], p["number"], p["released"], p["artist"]) for p in got["printings"]],
                         [("C21", "263", "2021", "Mike Bierek"), ("LEA", "270", "1993", "Mark Tedin")])
        self.assertEqual((len(self.asked), self.asked[0]["unique"]), (1, "prints"))

    def test_a_pick_shows_exports_and_can_be_undone(self):
        deck_id = self.new(text=LIST)["id"]
        app.api_deck_printings({"id": deck_id, "name": "Sol Ring"})
        p = app.api_deck_printing({"id": deck_id, "name": "Sol Ring", "set": "lea", "number": "270"})
        self.assertEqual((self.card(p, "Sol Ring")["image"], self.card(p, "Sol Ring")["artist"], p["printings"]["Sol Ring"]),
                         ("https://cards.scryfall.io/normal/front/l/e/lea-270.jpg", "Mark Tedin", {"set": "LEA", "number": "270"}))
        self.assertIn("1 Sol Ring (LEA) 270", p["decklist"])
        p = app.api_deck_printing({"id": deck_id, "name": "Sol Ring"})
        self.assertEqual((p["printings"], "1 Sol Ring\n" in p["decklist"]), ({}, True))
        self.assertEqual(app.api_deck_undo({"id": deck_id})["printings"], {"Sol Ring": {"set": "LEA", "number": "270"}})

    def test_what_is_not_a_printing_or_not_in_the_deck_is_refused(self):
        deck_id = self.new(text=LIST)["id"]
        with self.assertRaisesRegex(ValueError, "isn't a printing"):
            app.api_deck_printing({"id": deck_id, "name": "Sol Ring", "set": "not a set!", "number": "1"})
        with self.assertRaisesRegex(ValueError, "isn't in the deck"):
            app.api_deck_printing({"id": deck_id, "name": "Mind Stone", "set": "c21", "number": "1"})


if __name__ == "__main__":
    unittest.main()
