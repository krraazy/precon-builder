"""Game Logs > By deck beside the audit, and Pin to builder, through the web API. Offline; temp user data."""
import os
import unittest
from unittest import mock

import app
from pcb import accounts, decks, gamefacts
from tests import test_app_audit
from tests.test_app_audit import FULL
from tests.test_gamefacts import SMOOTH, STUCK, game

SEAT = {"id": "s1", "player": "Player 1", "deck": "Teysa tokens", "commander": "Teysa Karlov", "life": 40}


class Review(test_app_audit.Case):
    def setUp(self):
        super().setUp()
        for p in (mock.patch.object(app, "ACCOUNTS", accounts.Accounts(os.path.join(self.dir, "accounts.db"))),
                  mock.patch.object(app, "DECKS", decks.Store(os.path.join(self.dir, "decks")))):
            p.start()
            self.addCleanup(p.stop)
        for i, lines in enumerate((STUCK, SMOOTH, STUCK)):
            app.api_game_save({"game": dict(game(lines, 4 if lines is STUCK else 5, seats=(SEAT,)), id="g173480000000%d" % i)})

    def deck(self):
        (deck,) = app.api_games_decks()["decks"]
        return deck

    def counter(self, key):
        return next(c for c in self.deck()["counters"] if c["key"] == key)

    def test_without_an_audit_nothing_is_paired(self):
        deck = self.deck()
        self.assertEqual((deck["audit"], deck["saved"]), (None, None))
        self.assertEqual([c["check"] for c in deck["counters"]], [[], [], []])
        with self.assertRaisesRegex(ValueError, "no deck called Teysa tokens in My Decks"):
            app.api_games_pin({"deck": "Teysa tokens", "key": "missed_land"})

    def test_an_audit_the_player_ran_is_found_by_its_commander_and_paired(self):
        started = self.start()
        deck = self.deck()
        self.assertEqual(deck["audit"]["id"], started["id"])
        (lands,) = self.counter("missed_land")["check"]
        self.assertEqual((lands["key"], lands["label"], lands["value"]), ("lands", "Lands", "60"))
        self.assertTrue(lands["aim"] and lands["said"])
        self.assertEqual({r["key"] for r in self.counter("slow_start")["check"]} - set(gamefacts.PAIRS["slow_start"]), set())

    def test_one_game_carries_its_own_review(self):
        self.start()
        stuck = app.api_game_open({"id": "g1734800000000"})["game"]["facts"]["seats"][0]
        self.assertEqual([(r["key"], r["n"], r["of"]) for r in stuck["review"]], [("missed_land", 2, 3), ("slow_start", 2, 3)])
        self.assertEqual(stuck["review"][0]["check"][0]["key"], "lands")
        self.assertEqual((stuck["audit"]["name"], stuck["saved"]), ("Teysa Karlov", None))
        smooth = app.api_game_open({"id": "g1734800000001"})["game"]["facts"]["seats"][0]
        self.assertEqual([r["key"] for r in smooth["review"]], ["mulligan"])

    def test_pin_to_builder_is_the_players_click_and_only_a_note(self):
        self.start()
        made = app.api_deck_new({"name": "teysa TOKENS", "commander": "Teysa Karlov"})
        before = made["decklist"]
        got = app.api_games_pin({"deck": "Teysa tokens", "key": "missed_land"})
        self.assertEqual(got["pinned"]["id"], made["id"])
        app.api_games_pin({"deck": "Teysa tokens", "key": "missed_land"})  # the same note twice is one note
        page = app.api_deck_open({"id": made["id"]})
        (pin,) = page["pins"]
        self.assertRegex(pin["text"], r"^Missed a land drop in the first four turns in 2 of 3 games\. Lands: 60, the audit aims for 38 to 41\.$")
        self.assertEqual((page["decklist"], page["can_undo"]), (before, False))
        self.assertEqual(app.api_deck_unpin({"id": made["id"], "pin": pin["id"]})["pins"], [])
        with self.assertRaisesRegex(ValueError, "That count is gone"):
            app.api_games_pin({"deck": "Teysa tokens", "key": "nope"})

    def test_request_swaps_come_from_the_players_audit_and_say_their_sources(self):
        with self.assertRaisesRegex(ValueError, "Audit Teysa tokens first"):
            app.api_games_swaps({"deck": "Teysa tokens", "key": "missed_land"})
        started = self.start()
        before = app.api_audit_open({"id": started["id"]})["decklist"]
        got = app.api_games_swaps({"deck": "Teysa tokens", "key": "missed_land"})
        self.assertEqual((got["counter"], got["audit"]["id"]), ("Missed a land drop in the first four turns", started["id"]))
        (lands,) = got["lines"]
        self.assertTrue(lands["off"] and lands["ideas"])  # 60 lands against 38 to 41: off, so there are ideas
        for idea in lands["ideas"]:
            self.assertTrue(any(e["key"] == "lands" and e["change"] == "better" for e in idea["effects"]))
            if idea["add"]:
                self.assertEqual(idea["add_card"]["name"], idea["add"])
                self.assertRegex(idea["why"][0], r"^EDHREC")
        self.assertEqual(app.api_audit_open({"id": started["id"]})["decklist"], before)  # asking changes nothing
        slow = app.api_games_swaps({"deck": "Teysa tokens", "key": "slow_start"})
        self.assertTrue(all(bool(line["ideas"]) <= line["off"] for line in slow["lines"]))  # a line in range gets none
        with self.assertRaisesRegex(ValueError, "That count is gone"):
            app.api_games_swaps({"deck": "Teysa tokens", "key": "nope"})

    def test_an_idea_says_where_it_comes_from(self):
        started = self.start()
        ideas = app.api_audit_ideas({"id": started["id"], "key": "protection"})["ideas"]
        why = " ".join(line for i in ideas for line in i["why"])
        self.assertRegex(why, r"EDHREC")
        self.assertRegex(why, r"Counts for .+ \((read from its text|from Scryfall's community tags|your own answer)")
        self.assertNotRegex(why, r"(?i)\b(grade|score|best|should|tier)\b")


if __name__ == "__main__":
    unittest.main()
