"""Accounts, saved game logs and the waitlist: data/user/accounts.db (SQLite, standard library only).

Nobody needs an account to build, audit or playtest: Wizards' Fan Content Policy rules out a sign-up as the door. A
visitor who saves something gets a guest id in a cookie, and what they save belongs to that id. Signing in is an
email link (no passwords are kept): what the guest saved moves into the account, and follows it to any device.

    python3 -m pcb.accounts          # the numbers the launch plan watches: weekly players, saved logs, the waitlist

Kept here: users (a guest has no email), sessions and sign-in links (only their SHA-256, never the secret itself),
game logs (one row per game and owner) and the waitlist for "Talk this game through with Claude". Decks and audits
stay JSON files (pcb/audit/store.py); each carries its `owner`.
"""
import contextlib
import hashlib
import json
import os
import re
import secrets
import smtplib
import sqlite3
import ssl
import time
from email.message import EmailMessage

from .net import DATA

PATH = os.path.join(DATA, "user", "accounts.db")
LOCAL = "local"  # the owner of everything saved on a machine that runs the app for one person
USER_RX = re.compile(r"^u[0-9a-f]{16}$")
EMAIL_RX = re.compile(r"^[^@\s]{1,64}@[^@\s.]+(\.[^@\s.]+)+$")
GAME_RX = re.compile(r"^[A-Za-z0-9_-]{6,40}$")
LINK_LIFE = 15 * 60  # seconds a sign-in link works
SESSION_LIFE = 180 * 86400
LINKS_PER_EMAIL, LINKS_PER_PLACE, GUESTS_PER_PLACE = (3, 15 * 60), (10, 3600), (30, 3600)  # (how many, in seconds)
MAX_GAMES, MAX_LINES, MAX_LINE, MAX_SEATS = 1000, 5000, 300, 8
MAX_EVENTS = 40  # notes on one line (a group of cards moved at once)
EVENT_KINDS = ("turn", "play", "cast", "mulligan", "keep", "draw")

SCHEMA = """
create table if not exists users (id text primary key, email text unique, created real, seen real);
create table if not exists sessions (hash text primary key, user text not null, created real, expires real);
create table if not exists links (hash text primary key, email text not null, expires real);
create table if not exists sends (key text not null, at real not null);
create table if not exists games (owner text not null, id text not null, started real, saved real, turns integer,
                                  lines integer, title text, body text, primary key (owner, id));
create table if not exists waitlist (user text primary key, email text not null, game text, created real);
create table if not exists events (user text not null, what text not null, at real not null);
create index if not exists sends_key on sends (key, at);
create index if not exists sessions_user on sessions (user);
"""


class TooMany(ValueError):
    """Asked too often: the handler answers 429."""


def _hash(secret):
    return hashlib.sha256(secret.encode()).hexdigest()


def clean_email(value):
    email = value.strip().lower() if isinstance(value, str) else ""
    if len(email) > 254 or not EMAIL_RX.match(email):
        raise ValueError("That doesn't look like an email address.")
    return email


class Accounts:
    def __init__(self, path=PATH):
        self.path, self._made = path, False

    @contextlib.contextmanager
    def db(self):
        """One connection per call (each request has its own thread); the change is kept only when nothing raised."""
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        con = sqlite3.connect(self.path, timeout=10)
        con.row_factory = sqlite3.Row
        try:
            if not self._made:
                con.execute("pragma journal_mode=wal")
                con.executescript(SCHEMA)
                self._made = True
            with con:
                yield con
        finally:
            con.close()

    # -------------------------------------------------------------------------------------- limits
    @staticmethod
    def _limit(con, key, limit, now):
        """Books one more of `key`, or refuses when `limit` (how many, in how many seconds) is used up."""
        most, window = limit
        con.execute("delete from sends where at < ?", (now - 86400,))
        if con.execute("select count(*) from sends where key = ? and at > ?", (key, now - window)).fetchone()[0] >= most:
            raise TooMany("That's too many tries for now. Wait a few minutes and try again.")
        con.execute("insert into sends values (?, ?)", (key, now))

    # -------------------------------------------------------------------------------------- who is asking
    def _session(self, con, user, now):
        secret = secrets.token_urlsafe(32)
        con.execute("insert into sessions values (?, ?, ?, ?)", (_hash(secret), user, now, now + SESSION_LIFE))
        return secret

    def guest(self, place=None):
        """A new guest and the secret for their cookie."""
        now, user = time.time(), "u" + secrets.token_hex(8)
        with self.db() as con:
            if place:
                self._limit(con, "guest:" + place, GUESTS_PER_PLACE, now)
            con.execute("insert into users values (?, null, ?, ?)", (user, now, now))
            return user, self._session(con, user, now)

    def user(self, secret):
        """Whose cookie this is: {"id", "email"} (a guest's email is None), or None. Notes that they were here."""
        if not isinstance(secret, str) or not 20 <= len(secret) <= 100:
            return None
        now = time.time()
        with self.db() as con:
            row = con.execute("select u.id, u.email, u.seen from sessions s join users u on u.id = s.user "
                              "where s.hash = ? and s.expires > ?", (_hash(secret), now)).fetchone()
            if not row:
                return None
            if now - (row["seen"] or 0) > 3600:  # an hour is fine for "seen this week"
                con.execute("update users set seen = ? where id = ?", (now, row["id"]))
            return {"id": row["id"], "email": row["email"]}

    def sign_out(self, secret):
        with self.db() as con:
            con.execute("delete from sessions where hash = ?", (_hash(secret or ""),))

    # -------------------------------------------------------------------------------------- sign in by email link
    def link(self, email, place=None):
        """The secret for a sign-in link to this address. It works once, for LINK_LIFE seconds."""
        email, now, secret = clean_email(email), time.time(), secrets.token_urlsafe(32)
        with self.db() as con:
            self._limit(con, "link:" + email, LINKS_PER_EMAIL, now)
            if place:
                self._limit(con, "link@" + place, LINKS_PER_PLACE, now)
            con.execute("delete from links where expires < ?", (now,))
            con.execute("insert into links values (?, ?, ?)", (_hash(secret), email, now + LINK_LIFE))
        return secret

    def redeem(self, secret, guest=None):
        """Uses a sign-in link: answers (account id, cookie secret, the guest id whose things now move in or None)."""
        now = time.time()
        with self.db() as con:
            row = con.execute("select email from links where hash = ? and expires > ?",
                              (_hash(secret) if isinstance(secret, str) else "", now)).fetchone()
            if not row:
                raise ValueError("That sign-in link was already used or is too old. Ask for a new one.")
            con.execute("delete from links where email = ?", (row["email"],))  # this one and any older one
            known = con.execute("select id from users where email = ?", (row["email"],)).fetchone()
            was = con.execute("select email from users where id = ?", (guest or "",)).fetchone()
            moving = guest if was and was["email"] is None else None
            if known:
                user = known["id"]
                con.execute("update users set seen = ? where id = ?", (now, user))
            elif moving:  # the guest becomes the account: nothing has to move
                user, moving = moving, None
                con.execute("update users set email = ?, seen = ? where id = ?", (row["email"], now, user))
            else:
                user = "u" + secrets.token_hex(8)
                con.execute("insert into users values (?, ?, ?, ?)", (user, row["email"], now, now))
            if moving:
                self._move(con, moving, user)
                con.execute("delete from sessions where user = ?", (moving,))
                con.execute("delete from users where id = ?", (moving,))
            return user, self._session(con, user, now), moving

    @staticmethod
    def _move(con, old, new):
        """A guest's logs and waitlist place go to the account. The account's own copy of a game is kept."""
        con.execute("update or ignore games set owner = ? where owner = ?", (new, old))
        con.execute("update or ignore waitlist set user = ? where user = ?", (new, old))
        con.execute("update events set user = ? where user = ?", (new, old))
        con.execute("delete from games where owner = ?", (old,))
        con.execute("delete from waitlist where user = ?", (old,))

    def adopt(self, user):
        """On a one-person machine: the logs saved before anyone signed in go to the first account."""
        with self.db() as con:
            self._move(con, LOCAL, user)

    def delete(self, user):
        """The account and everything the database holds about it. (Decks and audits are files: app.py removes them.)"""
        with self.db() as con:
            for table, col in (("games", "owner"), ("waitlist", "user"), ("events", "user"), ("sessions", "user"), ("users", "id")):
                con.execute("delete from %s where %s = ?" % (table, col), (user,))

    # -------------------------------------------------------------------------------------- game logs
    @staticmethod
    def _words(value, limit):
        return re.sub(r"\s+", " ", value).strip()[:limit] if isinstance(value, str) else ""

    @staticmethod
    def _number(value, low=0, high=10 ** 15):
        return value if isinstance(value, (int, float)) and not isinstance(value, bool) and low <= value <= high else None

    def _events(self, events):
        """What a line means, for counting (pcb/gamefacts.py): the table's own short notes, kept to the known kinds."""
        out = []
        for ev in events[:MAX_EVENTS] if isinstance(events, list) else []:
            if not isinstance(ev, dict) or ev.get("k") not in EVENT_KINDS:
                continue
            kept = {"k": ev["k"]}
            for key in ("card", "from"):
                if self._words(ev.get(key), 200):
                    kept[key] = self._words(ev[key], 200)
            for key in ("land", "cmd", "opening"):
                if ev.get(key) is True:
                    kept[key] = True
            for key in ("n", "mv", "bottom"):
                if self._number(ev.get(key), 0, 1000) is not None:
                    kept[key] = ev[key]
            out.append(kept)
        return out

    def clean_game(self, game):
        """What the table sent, kept to what a log is: who sat where with which deck, and every line in order."""
        if not isinstance(game, dict) or not isinstance(game.get("id"), str) or not GAME_RX.match(game["id"]):
            raise ValueError("That game can't be saved: it has no valid id.")
        seats, lines = game.get("seats"), game.get("log")
        if not isinstance(seats, list) or not isinstance(lines, list) or not 1 <= len(seats) <= MAX_SEATS:
            raise ValueError("That game can't be saved: its seats or its log are missing.")
        out_seats = []
        for s in seats:
            if not isinstance(s, dict) or not self._words(s.get("id"), 40):
                raise ValueError("That game can't be saved: a seat is damaged.")
            out_seats.append({"id": self._words(s["id"], 40), "player": self._words(s.get("player"), 60),
                              "deck": self._words(s.get("deck"), 120), "commander": self._words(s.get("commander"), 200),
                              "life": self._number(s.get("life"), -10 ** 6, 10 ** 6)})
        out_lines = []
        for e in lines[-MAX_LINES:]:  # a longer game keeps its latest lines
            if isinstance(e, dict) and self._words(e.get("text"), MAX_LINE):
                line = {"turn": int(self._number(e.get("turn"), 0, 10 ** 4) or 0),
                        "seat": self._words(e.get("seat"), 40), "text": self._words(e["text"], MAX_LINE)}
                events = self._events(e.get("ev"))
                if events:
                    line["ev"] = events
                out_lines.append(line)
        rules = game.get("rules") if isinstance(game.get("rules"), dict) else {}
        return {"id": game["id"], "started": self._number(game.get("started")),
                "turn": int(self._number(game.get("turn"), 0, 10 ** 4) or 0),
                "rules": {"life": self._number(rules.get("life"), 0, 10 ** 6), "mulligan": self._words(rules.get("mulligan"), 20)},
                "seats": out_seats, "log": out_lines}

    @staticmethod
    def _summary(row):
        return {"id": row["id"], "started": row["started"], "saved": row["saved"], "turns": row["turns"],
                "lines": row["lines"], "title": row["title"]}

    def save_game(self, owner, game):
        """Writes the log as it is now over the copy from a moment ago (the same game is sent again as it grows)."""
        game, now = self.clean_game(game), time.time()
        title = " vs ".join(s["deck"] or s["commander"] or s["player"] or "A deck" for s in game["seats"])[:300]
        started = (game["started"] or now * 1000) / 1000  # the table counts in milliseconds
        with self.db() as con:
            mine = con.execute("select count(*) from games where owner = ? and id != ?", (owner, game["id"])).fetchone()[0]
            if mine >= MAX_GAMES:
                raise ValueError("You have %d saved games, which is the most One Shot keeps. Delete one you no longer "
                                 "need and this game will save." % MAX_GAMES)
            con.execute("insert or replace into games values (?, ?, ?, ?, ?, ?, ?, ?)",
                        (owner, game["id"], started, now, game["turn"], len(game["log"]), title, json.dumps(game, ensure_ascii=False)))
            return self._summary(con.execute("select * from games where owner = ? and id = ?", (owner, game["id"])).fetchone())

    def games(self, owner):
        with self.db() as con:
            return [self._summary(r) for r in con.execute(
                "select id, started, saved, turns, lines, title from games where owner = ? order by started desc", (owner or "",))]

    def game(self, owner, game_id):
        with self.db() as con:
            row = con.execute("select * from games where owner = ? and id = ?", (owner or "", game_id if isinstance(game_id, str) else "")).fetchone()
        if not row:
            raise ValueError("That game was deleted.")
        return dict(self._summary(row), **{k: v for k, v in json.loads(row["body"]).items() if k in ("seats", "log", "rules")})

    def all_games(self, owner):
        """Every saved game in full, newest first (for the counts across a deck's games)."""
        with self.db() as con:
            rows = con.execute("select * from games where owner = ? order by started desc", (owner or "",)).fetchall()
        return [dict(json.loads(r["body"]), id=r["id"], started=r["started"]) for r in rows]

    def delete_game(self, owner, game_id):
        with self.db() as con:
            con.execute("delete from games where owner = ? and id = ?", (owner or "", game_id if isinstance(game_id, str) else ""))

    # -------------------------------------------------------------------------------------- the waitlist
    def note(self, user, what):
        """One thing a player did that the launch plan counts (a click on the Claude button)."""
        with self.db() as con:
            con.execute("insert into events values (?, ?, ?)", (user, what, time.time()))

    def waiting(self, user):
        with self.db() as con:
            row = con.execute("select email from waitlist where user = ?", (user or "",)).fetchone()
        return row["email"] if row else None

    def join(self, user, email, game=None):
        email = clean_email(email)
        with self.db() as con:
            con.execute("insert or replace into waitlist values (?, ?, ?, ?)",
                        (user, email, game if isinstance(game, str) and GAME_RX.match(game) else None, time.time()))
        return email

    def leave(self, user):
        with self.db() as con:
            con.execute("delete from waitlist where user = ?", (user,))

    # -------------------------------------------------------------------------------------- the launch numbers
    def stats(self, now=None):
        """What the plan's gates ask: players this week, saved logs, who clicked the Claude button, who is waiting."""
        now = now or time.time()
        with self.db() as con:
            one = lambda sql, *a: con.execute(sql, a).fetchone()[0]  # noqa: E731
            loggers = one("select count(distinct owner) from games")
            clicked = one("select count(distinct user) from events where what = 'claude_button' "
                          "and user in (select owner from games)")
            return {"accounts": one("select count(*) from users where email is not null"),
                    "guests": one("select count(*) from users where email is null"),
                    "weekly_players": one("select count(*) from users where seen > ?", now - 7 * 86400),
                    "saved_logs": one("select count(*) from games"),
                    "players_with_a_log": loggers, "of_them_clicked_claude": clicked,
                    "click_share": round(clicked / loggers, 3) if loggers else None,
                    "waitlist": one("select count(distinct email) from waitlist")}


# ------------------------------------------------------------------------------------------ the email itself
class Mail:
    """Sends the sign-in link. Set up with the environment, never in a file in the repository:
    ONESHOT_SMTP_HOST, ONESHOT_SMTP_PORT (587), ONESHOT_SMTP_USER, ONESHOT_SMTP_PASSWORD, ONESHOT_MAIL_FROM."""

    def __init__(self, env=None):
        env = os.environ if env is None else env
        self.host, self.port = env.get("ONESHOT_SMTP_HOST", ""), int(env.get("ONESHOT_SMTP_PORT") or 587)
        self.user, self.password = env.get("ONESHOT_SMTP_USER", ""), env.get("ONESHOT_SMTP_PASSWORD", "")
        self.sender = env.get("ONESHOT_MAIL_FROM", "") or self.user

    @property
    def ready(self):
        return bool(self.host and self.sender)

    def message(self, to, url):
        msg = EmailMessage()
        msg["Subject"], msg["From"], msg["To"] = "Your One Shot sign-in link", self.sender, to
        msg.set_content("Open this link to sign in to One Shot:\n\n%s\n\nIt works once, for %d minutes. If you didn't "
                        "ask for it, you can ignore this email: nobody gets in without the link.\n" % (url, LINK_LIFE // 60))
        return msg

    def send(self, to, url):
        msg = self.message(to, url)
        if self.port == 465:
            server = smtplib.SMTP_SSL(self.host, self.port, timeout=15, context=ssl.create_default_context())
        else:
            server = smtplib.SMTP(self.host, self.port, timeout=15)
        with server:
            if self.port != 465:
                server.starttls(context=ssl.create_default_context())
            if self.user:
                server.login(self.user, self.password)
            server.send_message(msg)


if __name__ == "__main__":
    for key, value in Accounts().stats().items():
        print("%-24s %s" % (key.replace("_", " "), "-" if value is None else value))
