"""Accounts, guests, what each person may see, saved game logs and the waitlist. Offline; temp user data."""
import http.client
import json
import os
import tempfile
import threading
import time
import unittest
from http.server import ThreadingHTTPServer
from unittest import mock

from pcb import accounts, decks
from pcb.audit import store, tags
from tests import helpers

app = helpers.app()

GAME = {"id": "g1734800000000", "started": 1734800000000, "turn": 4, "rules": {"life": 40, "mulligan": "commander"},
        "seats": [{"id": "s1", "player": "Player 1", "deck": "Teysa tokens", "commander": "Teysa Karlov", "life": 31, "zones": {"hand": ["secret"]}},
                  {"id": "s2", "player": "Player 2", "deck": "", "commander": "Atraxa, Praetors' Voice", "life": 40}],
        "log": [{"id": "e1", "turn": 1, "seat": "s1", "text": "Kept 7 cards"}, {"id": "e2", "turn": 2, "seat": "s2", "text": "Sol Ring to the battlefield"}]}

AUDIT = {"text": "Commander\n1 Teysa Karlov\n\nDeck\n1 Sol Ring\n30 Swamp\n", "bracket": 3, "role": "accelerator"}


class Book(unittest.TestCase):
    """pcb/accounts.py by itself."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.a = accounts.Accounts(os.path.join(tmp.name, "user", "accounts.db"))

    def test_a_link_signs_in_once(self):
        secret = self.a.link(" Krazy@Example.com ")
        user, cookie, moved = self.a.redeem(secret)
        self.assertEqual((self.a.user(cookie), moved), ({"id": user, "email": "krazy@example.com"}, None))
        with self.assertRaisesRegex(ValueError, "already used"):
            self.a.redeem(secret)
        again, _, _ = self.a.redeem(self.a.link("krazy@example.com"))
        self.assertEqual(again, user)  # the same address is the same account

    def test_a_newer_link_ends_the_older_ones_and_an_old_link_is_refused(self):
        first, second = self.a.link("a@b.co"), self.a.link("a@b.co")
        self.a.redeem(second)
        with self.assertRaises(ValueError):
            self.a.redeem(first)
        late = self.a.link("c@d.co")
        with mock.patch.object(accounts.time, "time", return_value=time.time() + accounts.LINK_LIFE + 1):
            with self.assertRaisesRegex(ValueError, "too old"):
                self.a.redeem(late)

    def test_only_the_hash_of_a_secret_is_kept(self):
        link = self.a.link("a@b.co")
        _, cookie = self.a.guest()
        with open(self.a.path, "rb") as f:
            raw = f.read()
        for path in (self.a.path + "-wal",):
            if os.path.exists(path):
                with open(path, "rb") as f:
                    raw += f.read()
        self.assertNotIn(link.encode(), raw)
        self.assertNotIn(cookie.encode(), raw)

    def test_bad_addresses_and_bad_cookies(self):
        for bad in ("", "nobody", "a@b", "a b@c.de", "a@b@c.de", None, 7, "x" * 250 + "@b.co"):
            with self.assertRaises(ValueError, msg=bad):
                self.a.link(bad)
        for bad in (None, "", "short", 5, "x" * 500):
            self.assertIsNone(self.a.user(bad))

    def test_links_are_limited_per_address_and_per_place(self):
        for _ in range(accounts.LINKS_PER_EMAIL[0]):
            self.a.link("a@b.co")
        with self.assertRaises(accounts.TooMany):
            self.a.link("a@b.co")
        for i in range(accounts.LINKS_PER_PLACE[0]):
            self.a.link("p%d@b.co" % i, "1.2.3.4")
        with self.assertRaises(accounts.TooMany):
            self.a.link("more@b.co", "1.2.3.4")
        self.a.link("more@b.co", "5.6.7.8")

    def test_a_guest_who_signs_up_keeps_their_id_and_a_guest_who_signs_in_moves_in(self):
        guest, cookie = self.a.guest()
        self.a.save_game(guest, GAME)
        user, _, moved = self.a.redeem(self.a.link("new@b.co"), guest)
        self.assertEqual((user, moved), (guest, None))  # a new address: the guest is now the account
        self.assertEqual(self.a.user(cookie)["email"], "new@b.co")
        other, other_cookie = self.a.guest()
        self.a.save_game(other, dict(GAME, id="another-game"))
        self.a.join(other, "new@b.co")
        user2, _, moved = self.a.redeem(self.a.link("new@b.co"), other)
        self.assertEqual((user2, moved), (user, other))
        self.assertEqual({g["id"] for g in self.a.games(user)}, {GAME["id"], "another-game"})
        self.assertEqual((self.a.games(other), self.a.user(other_cookie), self.a.waiting(user)), ([], None, "new@b.co"))

    def test_signing_out_ends_that_cookie_only(self):
        user, one, _ = self.a.redeem(self.a.link("a@b.co"))
        _, two, _ = self.a.redeem(self.a.link("a@b.co"))
        self.a.sign_out(one)
        self.assertEqual((self.a.user(one), self.a.user(two)["id"]), (None, user))

    def test_a_game_log_is_kept_per_owner_and_rewritten_as_it_grows(self):
        a, b = self.a.guest()[0], self.a.guest()[0]
        first = self.a.save_game(a, GAME)
        self.assertEqual((first["lines"], first["turns"], first["title"], first["started"]), (2, 4, "Teysa tokens vs Atraxa, Praetors' Voice", 1734800000.0))
        longer = dict(GAME, turn=5, log=GAME["log"] + [{"turn": 5, "seat": "s1", "text": "  Life 31   to 29 "}])
        self.assertEqual(self.a.save_game(a, longer)["lines"], 3)
        self.assertEqual(len(self.a.games(a)), 1)
        got = self.a.game(a, GAME["id"])
        self.assertEqual(got["log"][-1], {"turn": 5, "seat": "s1", "text": "Life 31 to 29"})
        self.assertNotIn("zones", json.dumps(got))  # only the log is kept, not the cards in hand
        self.assertEqual(self.a.games(b), [])
        with self.assertRaisesRegex(ValueError, "deleted"):
            self.a.game(b, GAME["id"])
        self.a.save_game(b, GAME)  # the same id under another owner is another game
        self.a.delete_game(b, GAME["id"])
        self.assertEqual(len(self.a.games(a)), 1)
        self.assertEqual(self.a.games(None), [])

    def test_a_damaged_game_is_refused(self):
        for bad in (None, [], {}, dict(GAME, id="../x"), dict(GAME, id=5), dict(GAME, seats=[]), dict(GAME, seats="x"),
                    dict(GAME, log=None), dict(GAME, seats=[{"player": "no id"}]), dict(GAME, seats=[GAME["seats"][0]] * 9)):
            with self.assertRaises(ValueError, msg=bad):
                self.a.save_game("u" + "0" * 16, bad)
        odd = dict(GAME, turn="x", started=True, rules=None, log=[{"text": "x" * 999, "turn": -4}, "junk", {"text": ""}])
        self.a.save_game("u" + "0" * 16, odd)
        got = self.a.game("u" + "0" * 16, GAME["id"])
        self.assertEqual((len(got["log"]), len(got["log"][0]["text"]), got["log"][0]["turn"]), (1, accounts.MAX_LINE, 0))

    def test_a_very_long_log_keeps_its_latest_lines(self):
        lines = [{"turn": 1, "seat": "s1", "text": "line %d" % i} for i in range(accounts.MAX_LINES + 5)]
        self.a.save_game("local", dict(GAME, log=lines))
        got = self.a.game("local", GAME["id"])["log"]
        self.assertEqual((len(got), got[-1]["text"]), (accounts.MAX_LINES, "line %d" % (accounts.MAX_LINES + 4)))

    def test_the_most_games_one_person_keeps(self):
        with mock.patch.object(accounts, "MAX_GAMES", 2):
            for i in range(2):
                self.a.save_game("local", dict(GAME, id="game-%d" % i))
            with self.assertRaisesRegex(ValueError, "most One Shot keeps"):
                self.a.save_game("local", dict(GAME, id="game-2"))
            self.a.save_game("local", dict(GAME, id="game-1", turn=9))  # a game already saved still grows

    def test_the_waitlist_and_the_numbers_the_plan_watches(self):
        a, b, c = (self.a.guest()[0] for _ in range(3))
        self.a.save_game(a, GAME)
        self.a.save_game(b, GAME)
        self.a.note(a, "claude_button")
        self.a.note(a, "claude_button")
        self.a.note(c, "claude_button")  # clicked without a saved game: not part of the share
        self.assertIsNone(self.a.waiting(a))
        self.assertEqual(self.a.join(a, "A@b.co", GAME["id"]), "a@b.co")
        self.a.join(a, "a@b.co")
        with self.assertRaises(ValueError):
            self.a.join(b, "not an address")
        s = self.a.stats()
        self.assertEqual((s["guests"], s["accounts"], s["weekly_players"], s["saved_logs"], s["players_with_a_log"],
                          s["of_them_clicked_claude"], s["click_share"], s["waitlist"]), (3, 0, 3, 2, 2, 1, 0.5, 1))
        self.assertEqual(self.a.stats(time.time() + 8 * 86400)["weekly_players"], 0)
        self.a.leave(a)
        self.assertIsNone(self.a.waiting(a))

    def test_deleting_an_account_removes_everything_about_it(self):
        user, cookie, _ = self.a.redeem(self.a.link("a@b.co"))
        self.a.save_game(user, GAME)
        self.a.join(user, "a@b.co")
        self.a.note(user, "claude_button")
        self.a.delete(user)
        s = self.a.stats()
        self.assertEqual((self.a.user(cookie), self.a.games(user), s["accounts"], s["saved_logs"], s["waitlist"]), (None, [], 0, 0, 0))

    def test_the_email_carries_the_link_and_no_secret_is_needed_to_build_it(self):
        mail = accounts.Mail({"ONESHOT_SMTP_HOST": "smtp.example.com", "ONESHOT_MAIL_FROM": "One Shot <hi@example.com>"})
        msg = mail.message("a@b.co", "https://one.shot/#signin=abc")
        self.assertTrue(mail.ready)
        self.assertEqual((msg["To"], msg["From"]), ("a@b.co", "One Shot <hi@example.com>"))
        self.assertIn("https://one.shot/#signin=abc", msg.get_content())
        self.assertFalse(accounts.Mail({}).ready)


class Online(unittest.TestCase):
    """The app as other people reach it: each visitor's cookie, and what it lets them see."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name
        self.mail = mock.Mock(ready=True)
        for p in (mock.patch.object(app, "prefetch_images", lambda urls: None),
                  mock.patch.object(app, "DECKS", decks.Store(os.path.join(tmp.name, "decks"))),
                  mock.patch.object(app, "AUDITS", store.Store(os.path.join(tmp.name, "audits"))),
                  mock.patch.object(app, "ACCOUNTS", accounts.Accounts(os.path.join(tmp.name, "accounts.db"))),
                  mock.patch.object(app, "_audit_combos", lambda state: state.update(combos=[])),
                  mock.patch.object(tags, "DATA", tmp.name),
                  mock.patch.object(tags, "OVERRIDES_PATH", os.path.join(tmp.name, "user", "card_tags.json")),
                  mock.patch.object(app, "MAIL", self.mail),
                  mock.patch.object(app, "SITE", "https://one.shot"),
                  mock.patch.object(app, "PUBLIC", True)):
            p.start()
            self.addCleanup(p.stop)
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def ask(self, path, body=None, cookie=None, headers=None):
        """One request: (status, JSON, the cookie the app set or None)."""
        con = http.client.HTTPConnection("127.0.0.1", self.srv.server_address[1], timeout=20)
        self.addCleanup(con.close)
        head = dict(headers or {})
        if cookie:
            head["Cookie"] = "%s=%s" % (app.COOKIE, cookie)
        raw = None if body is None else json.dumps(body).encode()
        con.request("GET" if body is None else "POST", path, raw, head)
        r = con.getresponse()
        return r.status, json.loads(r.read()), r.getheader("Set-Cookie")

    def secret(self, set_cookie):
        return set_cookie.split(";")[0].split("=", 1)[1]

    def sign_in(self, email, cookie=None):
        code, out, _ = self.ask("/api/auth/link", {"email": email}, cookie)
        self.assertEqual((code, out), (200, {"sent": True}))
        url = self.mail.send.call_args[0][1]
        self.assertTrue(url.startswith("https://one.shot/#signin="))
        code, out, made = self.ask("/api/auth/verify", {"token": url.split("=", 1)[1]}, cookie)
        self.assertEqual((code, out["account"]), (200, {"email": email}))
        return self.secret(made)

    def test_a_visitor_needs_no_account_and_gets_a_guest_cookie_on_the_first_save(self):
        code, out, made = self.ask("/api/me")
        self.assertEqual((code, out["account"], out["guest"], made), (200, None, False, None))
        self.assertEqual(self.ask("/api/decks")[1], {"decks": []})
        code, deck, made = self.ask("/api/deck/new", {"name": "Mine"})
        self.assertEqual(code, 200)
        self.assertRegex(made, r"^one_shot=[\w-]{40,}; Path=/; HttpOnly; SameSite=Lax; Max-Age=\d+; Secure$")
        mine = self.secret(made)
        self.assertTrue(self.ask("/api/me", cookie=mine)[1]["guest"])
        self.assertEqual([d["name"] for d in self.ask("/api/decks", cookie=mine)[1]["decks"]], ["Mine"])
        code, _, again = self.ask("/api/deck/rename", {"id": deck["id"], "name": "Still mine"}, mine)
        self.assertEqual((code, again), (200, None))

    def test_nobody_else_can_see_change_or_delete_a_deck_or_an_audit(self):
        _, deck, made = self.ask("/api/deck/new", {"name": "Mine"})
        mine = self.secret(made)
        _, audit, _ = self.ask("/api/audit/start", AUDIT, mine)
        _, _, made = self.ask("/api/deck/new", {"name": "Theirs"})
        other = self.secret(made)
        for who in (None, other, "not-a-real-cookie-not-a-real-cookie"):
            self.assertNotIn("Mine", json.dumps(self.ask("/api/decks", cookie=who)[1]))
            self.assertEqual(self.ask("/api/audits", cookie=who)[1], {"audits": []})
            for path, body in (("/api/deck/open", {"id": deck["id"]}), ("/api/deck/rename", {"id": deck["id"], "name": "Stolen"}),
                               ("/api/deck/add", {"id": deck["id"], "name": "Sol Ring"}), ("/api/deck/delete", {"id": deck["id"]}),
                               ("/api/audit/open", {"id": audit["id"]}), ("/api/audit/report", {"id": audit["id"]}),
                               ("/api/audit/undo", {"id": audit["id"]}), ("/api/audit/delete", {"id": audit["id"]}),
                               ("/api/audit/tag", {"id": audit["id"], "card": "Sol Ring", "key": "ramp_early", "value": False})):
                code, out, _ = self.ask(path, body, who)
                self.assertEqual((code, "deleted" in out["error"]), (400, True), (path, who))
        self.assertEqual(self.ask("/api/deck/open", {"id": deck["id"]}, mine)[1]["name"], "Mine")
        self.assertEqual(self.ask("/api/audit/open", {"id": audit["id"]}, mine)[0], 200)
        self.assertEqual([a["id"] for a in self.ask("/api/audits", cookie=mine)[1]["audits"]], [audit["id"]])

    def test_a_card_answer_is_one_persons_own(self):
        _, a, made = self.ask("/api/audit/start", AUDIT)
        mine = self.secret(made)
        _, b, made = self.ask("/api/audit/start", AUDIT)
        other = self.secret(made)
        code, out, _ = self.ask("/api/audit/tag", {"id": a["id"], "card": "Sol Ring", "key": "ramp_early", "value": False}, mine)
        self.assertEqual((code, out["cards"]["Sol Ring"]["answers"]), (200, {"ramp_early": False}))
        self.assertEqual(self.ask("/api/audit/open", {"id": b["id"]}, other)[1]["cards"]["Sol Ring"]["answers"], {})
        self.assertFalse(os.path.exists(tags.OVERRIDES_PATH))  # nothing went to the one-person file
        # Signing in takes the guest's answers along.
        signed = self.sign_in("me@b.co", mine)
        self.assertEqual(self.ask("/api/audit/open", {"id": a["id"]}, signed)[1]["cards"]["Sol Ring"]["answers"], {"ramp_early": False})

    def test_signing_in_moves_the_guests_decks_and_logs_into_the_account(self):
        first = self.sign_in("me@b.co")  # the account exists already, from another device
        self.ask("/api/deck/new", {"name": "From the laptop"}, first)
        _, _, made = self.ask("/api/deck/new", {"name": "Built as a guest"})
        guest = self.secret(made)
        self.ask("/api/games/save", {"game": GAME}, guest)
        phone = self.sign_in("me@b.co", guest)
        names = {d["name"] for d in self.ask("/api/decks", cookie=phone)[1]["decks"]}
        self.assertEqual(names, {"From the laptop", "Built as a guest"})
        self.assertEqual(names, {d["name"] for d in self.ask("/api/decks", cookie=first)[1]["decks"]})
        self.assertEqual(len(self.ask("/api/games", cookie=first)[1]["games"]), 1)
        self.assertEqual(self.ask("/api/decks", cookie=guest)[1], {"decks": []})  # the guest cookie is over
        # Signing out ends that cookie; the other device stays in.
        code, out, made = self.ask("/api/auth/signout", {}, phone)
        self.assertEqual((code, out["account"]), (200, None))
        self.assertIn("Max-Age=0", made)
        self.assertEqual(self.ask("/api/decks", cookie=phone)[1], {"decks": []})
        self.assertEqual(len(self.ask("/api/decks", cookie=first)[1]["decks"]), 2)

    def test_game_logs_are_saved_listed_opened_and_deleted_by_their_owner_only(self):
        code, out, made = self.ask("/api/games/save", {"game": GAME})
        mine = self.secret(made)
        self.assertEqual((code, out["game"]["lines"]), (200, 2))
        self.assertEqual(self.ask("/api/games")[1], {"games": []})
        self.assertEqual(self.ask("/api/games/open", {"id": GAME["id"]})[0], 400)
        got = self.ask("/api/games/open", {"id": GAME["id"]}, mine)[1]["game"]
        self.assertEqual((got["seats"][0]["deck"], got["log"][1]["text"]), ("Teysa tokens", "Sol Ring to the battlefield"))
        self.assertEqual(self.ask("/api/games/save", {"game": {"id": "x"}}, mine)[0], 400)
        self.ask("/api/games/delete", {"id": GAME["id"]})  # nobody: nothing happens
        self.assertEqual(len(self.ask("/api/games", cookie=mine)[1]["games"]), 1)
        self.assertEqual(self.ask("/api/games/delete", {"id": GAME["id"]}, mine)[1], {"games": []})

    def test_the_claude_button_counts_the_click_and_the_waitlist_takes_an_address(self):
        code, out, made = self.ask("/api/claude/button", {})
        mine = self.secret(made)
        self.assertEqual((code, out), (200, {"waiting": None}))
        self.assertEqual(self.ask("/api/waitlist/join", {"email": "nope"}, mine)[0], 400)
        self.assertEqual(self.ask("/api/waitlist/join", {"email": "Me@b.co", "game": GAME["id"]}, mine)[1], {"waiting": "me@b.co"})
        self.assertEqual(self.ask("/api/me", cookie=mine)[1]["waiting"], "me@b.co")
        signed = self.sign_in("other@b.co")
        self.assertEqual(self.ask("/api/waitlist/join", {}, signed)[1], {"waiting": "other@b.co"})  # the account's own address
        self.assertEqual(app.ACCOUNTS.stats()["waitlist"], 2)
        self.assertEqual(self.ask("/api/waitlist/leave", {}, signed)[1], {"waiting": None})

    def test_deleting_the_account_takes_its_decks_logs_and_answers(self):
        mine = self.sign_in("me@b.co")
        _, deck, _ = self.ask("/api/deck/new", {"name": "Mine"}, mine)
        self.ask("/api/games/save", {"game": GAME}, mine)
        self.assertEqual(self.ask("/api/auth/delete", {"confirm": "wrong@b.co"}, mine)[0], 400)
        self.assertEqual(self.ask("/api/auth/delete", {"confirm": "me@b.co"})[0], 400)  # nobody is signed in
        code, out, made = self.ask("/api/auth/delete", {"confirm": " Me@b.co "}, mine)
        self.assertEqual((code, out["account"]), (200, None))
        self.assertIn("Max-Age=0", made)
        self.assertEqual(os.listdir(os.path.join(self.tmp, "decks")), [])
        self.assertEqual(app.ACCOUNTS.stats()["saved_logs"], 0)
        again = self.sign_in("me@b.co")  # the address can start over, with nothing in it
        self.assertEqual(self.ask("/api/decks", cookie=again)[1], {"decks": []})

    def test_a_post_from_another_site_is_refused(self):
        _, deck, made = self.ask("/api/deck/new", {"name": "Mine"})
        mine = self.secret(made)
        code, out, _ = self.ask("/api/deck/delete", {"id": deck["id"]}, mine, {"Origin": "https://evil.example"})
        self.assertEqual((code, out["error"]), (403, "That request came from another site."))
        self.assertEqual(self.ask("/api/deck/rename", {"id": deck["id"], "name": "Ours"}, mine, {"Origin": "https://one.shot"})[0], 200)

    def test_only_this_machines_pages_may_post_to_a_one_person_app(self):
        """The screens run on Vite's port while they are worked on, and Vite sends the app's own Host."""
        with mock.patch.object(app, "PUBLIC", False), mock.patch.object(app, "SITE", ""):
            for origin in ("http://localhost:5173", "http://127.0.0.1:5173", "http://[::1]:5173"):
                self.assertEqual(self.ask("/api/deck/new", {"name": "Mine"}, headers={"Origin": origin})[0], 200, origin)
            for origin in ("https://evil.example", "http://localhost.evil.example", "null"):
                self.assertEqual(self.ask("/api/deck/new", {"name": "Mine"}, headers={"Origin": origin})[0], 403, origin)
        self.assertEqual(self.ask("/api/deck/new", {"name": "Mine"}, headers={"Origin": "http://localhost:5173"})[0], 403)  # public

    def test_too_many_links_is_a_429_and_a_public_server_without_mail_says_so(self):
        for _ in range(accounts.LINKS_PER_EMAIL[0]):
            self.assertEqual(self.ask("/api/auth/link", {"email": "me@b.co"})[0], 200)
        self.assertEqual(self.ask("/api/auth/link", {"email": "me@b.co"})[0], 429)
        self.assertEqual(self.ask("/api/auth/link", {"email": "nope"})[0], 400)
        self.assertEqual(self.ask("/api/auth/verify", {"token": "made-up"})[0], 400)
        self.mail.ready = False
        code, out, _ = self.ask("/api/auth/link", {"email": "you@b.co"})
        self.assertEqual((code, "isn't set up" in out["error"], self.ask("/api/me")[1]["mail"]), (400, True, False))
        self.assertNotIn("link", out)
        self.mail.ready = True
        self.mail.send.side_effect = OSError("no route")
        code, out, _ = self.ask("/api/auth/link", {"email": "you@b.co"})
        self.assertEqual((code, out["error"]), (400, "The sign-in email couldn't be sent. Try again in a minute."))

    def test_the_address_in_the_email_is_the_servers_own_never_the_requests(self):
        self.ask("/api/auth/link", {"email": "me@b.co"}, headers={"Host": "evil.example"})
        self.assertTrue(self.mail.send.call_args[0][1].startswith("https://one.shot/#signin="))


class Settings(unittest.TestCase):
    def test_a_env_file_fills_in_what_the_environment_doesnt_set(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"ONESHOT_SMTP_USER": "kept"}, clear=False):
            path = os.path.join(tmp, ".env")
            with open(path, "w") as f:
                f.write("# mail\nONESHOT_SMTP_HOST = smtp.example.com\nexport ONESHOT_MAIL_FROM=\"One Shot <hi@example.com>\"\n"
                        "ONESHOT_SMTP_USER=other\nPATH=/nope\n#ONESHOT_SMTP_PORT=1\nnot a setting\n")
            before = os.environ.get("PATH")
            app.load_env(path)
            try:
                self.assertEqual((os.environ["ONESHOT_SMTP_HOST"], os.environ["ONESHOT_MAIL_FROM"], os.environ["ONESHOT_SMTP_USER"]),
                                 ("smtp.example.com", "One Shot <hi@example.com>", "kept"))
                self.assertEqual((os.environ.get("PATH"), "ONESHOT_SMTP_PORT" in os.environ), (before, False))
            finally:
                os.environ.pop("ONESHOT_SMTP_HOST", None)
                os.environ.pop("ONESHOT_MAIL_FROM", None)
            app.load_env(os.path.join(tmp, "missing"))  # no file is fine


class OnePerson(unittest.TestCase):
    """The app on the player's own machine: no cookie is needed, and signing in adopts what was saved before."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for p in (mock.patch.object(app, "prefetch_images", lambda urls: None),
                  mock.patch.object(app, "DECKS", decks.Store(os.path.join(tmp.name, "decks"))),
                  mock.patch.object(app, "AUDITS", store.Store(os.path.join(tmp.name, "audits"))),
                  mock.patch.object(app, "ACCOUNTS", accounts.Accounts(os.path.join(tmp.name, "accounts.db"))),
                  mock.patch.object(tags, "DATA", tmp.name),
                  mock.patch.object(tags, "OVERRIDES_PATH", os.path.join(tmp.name, "user", "card_tags.json")),
                  mock.patch.object(app, "MAIL", accounts.Mail({})), mock.patch.object(app, "SITE", "")):
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(lambda: [setattr(app.REQ, k, None) for k in ("user", "secret", "cookie", "place", "origin")])

    def test_everything_saved_is_local_and_the_link_comes_straight_back(self):
        deck = app.api_deck_new({"name": "On my Mac"})
        app.api_game_save({"game": GAME})
        self.assertEqual((app.DECKS.load(deck["id"])["owner"], len(app.api_games()["games"])), ("local", 1))
        self.assertEqual(app.api_me(), {"account": None, "guest": False, "public": False, "mail": True, "waiting": None})
        with mock.patch("builtins.print"):
            out = app.api_auth_link({"email": "me@b.co"})
        self.assertEqual((out["sent"], out["link"].split("=")[0]), (False, "http://localhost:8000/#signin"))
        # Signing in: the decks and logs saved before now belong to the account, with their dates as they were.
        before = app.DECKS.load(deck["id"])["updated"]
        me = app.api_auth_verify({"token": out["link"].split("=", 1)[1]})
        self.assertEqual(me["account"], {"email": "me@b.co"})
        self.assertEqual([d["name"] for d in app.api_decks()["decks"]], ["On my Mac"])
        kept = app.DECKS.load(deck["id"])
        self.assertEqual((kept["owner"], kept["updated"]), (app.REQ.user["id"], before))
        self.assertEqual(len(app.api_games()["games"]), 1)
        app.api_auth_signout({})
        self.assertEqual((app.api_decks(), app.api_games()), ({"decks": []}, {"games": []}))


if __name__ == "__main__":
    unittest.main()
