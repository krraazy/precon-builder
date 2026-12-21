"""What a saved game log shows by counting (pcb/gamefacts.py). Offline; temp user data."""
import os
import tempfile
import unittest

from pcb import accounts, gamefacts


def line(turn, text, *ev, seat="s1"):
    return dict({"turn": turn, "seat": seat, "text": text}, **({"ev": list(ev)} if ev else {}))


def land(name="Island"):
    return {"k": "play", "card": name, "land": True, "from": "hand"}


def play(name, source="hand", **more):
    return dict({"k": "play", "card": name, "from": source}, **more)


TURN = {"k": "turn"}
SEAT = {"id": "s1", "player": "Player 1", "deck": "Anowon thieves", "commander": "Anowon, the Ruin Thief", "life": 40}


def game(lines, turn=5, seats=(SEAT,), gid="g1"):
    return {"id": gid, "started": 1734800000000, "turn": turn, "seats": list(seats), "log": lines}


SMOOTH = [line(1, "Mulligan", {"k": "mulligan", "opening": True}), line(1, "Kept 7 cards", {"k": "keep", "n": 7}),
          line(1, "Island", land()), line(1, "Sol Ring", play("Sol Ring", mv=1)),
          line(2, "Turn 2 begins", TURN), line(2, "Swamp", land("Swamp")),
          line(3, "Turn 3 begins", TURN), line(3, "Island", land()),
          line(3, "Anowon", play("Anowon, the Ruin Thief", "command", cmd=True)),
          line(4, "Turn 4 begins", TURN), line(4, "Swamp", land("Swamp")),
          line(5, "Turn 5 begins", TURN), line(5, "Notorious Throng", {"k": "cast", "card": "Notorious Throng"})]
STUCK = [line(1, "Kept 7 cards", {"k": "keep", "n": 7}), line(1, "Island", land()),
         line(2, "Turn 2 begins", TURN), line(2, "Swamp", land("Swamp")),
         line(3, "Turn 3 begins", TURN), line(4, "Turn 4 begins", TURN),
         line(4, "Bojuka Bog", {"k": "play", "card": "Bojuka Bog", "land": True, "from": "library"}),
         line(4, "Zulaport Duelist", play("Zulaport Duelist"))]


class OneGame(unittest.TestCase):
    def test_a_log_without_notes_is_not_counted_or_guessed(self):
        old = game([line(1, "Island to the battlefield from hand"), line(2, "Turn 2 begins, untapped, drew a card")])
        self.assertEqual(gamefacts.read(old), {"counted": False, "seats": []})
        self.assertEqual(gamefacts.by_deck([old]), [])

    def test_a_smooth_game(self):
        seat = gamefacts.read(game(SMOOTH))["seats"][0]
        self.assertEqual(seat["flags"], {"mulligan": True, "missed_land": False, "slow_start": False})
        self.assertEqual(seat["commander"], [3])
        facts = {f["label"]: f["value"] for f in seat["facts"]}
        self.assertEqual(facts["Opening hand"], "Kept 7 cards after 1 mulligan")
        self.assertEqual(facts["Land drops, first four turns"], "One played on each of turns 1 to 4")
        self.assertEqual(facts["Lands played from hand"], "4 over 5 turns")
        self.assertEqual(facts["First card besides a land"], "Turn 1: Sol Ring")
        self.assertEqual(facts["Commander"], "From the command zone on turn 3")
        self.assertEqual(seat["turns"][4], {"turn": 5, "lands": [], "plays": ["Notorious Throng"]})

    def test_missed_drops_and_a_land_that_did_not_come_from_the_hand(self):
        seat = gamefacts.read(game(STUCK, turn=4))["seats"][0]
        self.assertEqual(seat["flags"], {"mulligan": False, "missed_land": True, "slow_start": True})
        facts = {f["label"]: f["value"] for f in seat["facts"]}
        self.assertEqual(facts["Land drops, first four turns"], "None played on turns 3 and 4")
        self.assertEqual(facts["First card besides a land"], "Turn 4: Zulaport Duelist")
        self.assertEqual(facts["Commander"], "Never left the command zone")

    def test_moments_point_at_the_turns_and_play_checks_stay_apart(self):
        seat = gamefacts.read(game(STUCK, turn=4))["seats"][0]
        self.assertEqual(seat["moments"], [{"turn": 3, "key": "missed_land", "text": "No land played from hand"},
                                           {"turn": 3, "key": "slow_start", "text": "No card besides lands yet"},
                                           {"turn": 4, "key": "missed_land", "text": "No land played from hand"}])
        self.assertEqual(seat["checks"], [])
        odd = SMOOTH + [line(5, "Island", land()), line(5, "Swamp", land("Swamp")), line(5, "Mulligan", {"k": "mulligan"}),
                        line(5, "Anowon", play("Anowon, the Ruin Thief", "command", cmd=True)),
                        line(5, "Anowon", play("Anowon, the Ruin Thief", "command", cmd=True))]
        seat = gamefacts.read(game(odd))["seats"][0]
        self.assertEqual([c["text"] for c in seat["checks"]],
                         ["2 lands played from hand: Island, Swamp", "A new seven was drawn after the opening hand was kept",
                          "The commander came from the command zone 2 times"])
        # A play check never becomes a count against the deck.
        self.assertEqual(seat["flags"], {"mulligan": True, "missed_land": False, "slow_start": False})
        self.assertEqual(seat["moments"], [{"turn": 1, "key": "mulligan", "text": "Took 1 mulligan"}])

    def test_a_short_game_shows_neither_way(self):
        seat = gamefacts.read(game(SMOOTH[:6], turn=2))["seats"][0]
        self.assertEqual(seat["flags"], {"mulligan": True})  # it never reached turn 3 or 4

    def test_each_seat_has_its_own_turns(self):
        other = dict(SEAT, id="s2", deck="Rhys tokens", commander="Rhys the Redeemed")
        lines = [line(1, "Island", land()), line(1, "Turn 1 begins", TURN, seat="s2"), line(1, "Forest", land("Forest"), seat="s2"),
                 line(2, "Turn 2 begins", TURN), line(2, "Turn 2 begins", TURN, seat="s2"), line(2, "Forest", land("Forest"), seat="s2")]
        first, second = gamefacts.read(game(lines, turn=2, seats=(SEAT, other)))["seats"]
        self.assertEqual([t["lands"] for t in first["turns"]], [["Island"], []])
        self.assertEqual([t["lands"] for t in second["turns"]], [["Forest"], ["Forest"]])


class AcrossGames(unittest.TestCase):
    def test_how_often_it_came_up(self):
        games = [game(STUCK, 4, gid="g4"), game(SMOOTH, gid="g3"), game(STUCK, 4, gid="g2"), game(SMOOTH[:6], 2, gid="g1")]
        (deck,) = gamefacts.by_deck(games)
        self.assertEqual((deck["deck"], deck["games"]), ("Anowon thieves", 4))
        counters = {c["key"]: (c["n"], c["of"]) for c in deck["counters"]}
        # The two-turn game counts for mulligans only: it never reached the turns the other two watch.
        self.assertEqual(counters, {"mulligan": (2, 4), "missed_land": (2, 3), "slow_start": (2, 3)})
        self.assertEqual(deck["commander"], {"turns": [3], "of": 4})
        self.assertEqual(deck["last"][0], {"id": "g4", "started": 1734800000000,
                                           "flags": ["Missed a land drop in the first four turns", "No card played besides lands by turn 3"]})

    def test_only_the_last_ten_games_of_a_deck(self):
        games = [game(SMOOTH, gid="g%d" % i) for i in range(14)]
        self.assertEqual(gamefacts.by_deck(games)[0]["games"], gamefacts.RECENT)

    def test_nothing_is_graded(self):
        text = repr(gamefacts.by_deck([game(STUCK, 4)])) + repr(gamefacts.read(game(STUCK, 4)))
        for word in ("score", "grade", "should", "bad", "good", "too "):
            self.assertNotIn(word, text.lower())


class Saved(unittest.TestCase):
    def test_the_notes_survive_saving_and_junk_is_dropped(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = accounts.Accounts(os.path.join(tmp, "accounts.db"))
            lines = STUCK + [line(4, "Odd", {"k": "hack", "card": "x"}, {"k": "play", "card": 7, "land": "yes", "mv": -3}, "nope")]
            a.save_game("local", dict(game(lines, 4), id="g1734800000000"))
            got = a.game("local", "g1734800000000")
            self.assertEqual(got["log"][1]["ev"], [land()])
            self.assertEqual(got["log"][-1]["ev"], [{"k": "play"}])
            self.assertTrue(gamefacts.read(got)["counted"])
            self.assertEqual(gamefacts.by_deck(a.all_games("local"))[0]["games"], 1)


if __name__ == "__main__":
    unittest.main()
