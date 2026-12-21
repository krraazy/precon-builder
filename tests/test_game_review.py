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


if __name__ == "__main__":
    unittest.main()
