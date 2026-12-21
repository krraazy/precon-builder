"""Card data from Scryfall, and the copy the audit keeps fresh.

scripts/fetch_cards.py builds data/precon.db, the cards Precon mode, Design mode and the playtest are tuned and tested
on; nothing here ever writes to it. Feed keeps a second database, data/live/cards.db (gitignored), for the audit: new
cards, new wordings, prices, legality and community tags every day. A download that fails or looks wrong
changes nothing: yesterday's copy stays, and the status says why.

python3 -m pcb.cardfeed     update now and print what changed
"""
import gzip
import json
import os
import shutil
import sqlite3
import threading
import time

from . import db, net, pool

BULK = "https://api.scryfall.com/bulk-data"
INSERT = "INSERT OR REPLACE INTO cards VALUES (%s)" % ",".join("?" * 25)
DAY = 86400
RETRY = 3600  # after a failure
KEEP_TAG = 0.8  # the same for one community tag: they get renamed
KEEP = 0.98  # a file with fewer cards than this share of the last one isn't believed
SHIPPED = "2026-10-13"  # when data/precon.db was built

# Tags we pull from Scryfall Tagger. Keys are our names, values are the slugs in its oracle-tags file.
TAGS = {
    "ramp": "ramp",
    "mana-rock": "mana-rock",
    "mana-dork": "mana-dork",
    "land-ramp": "land-ramp",
    "draw": "draw",
    "card-advantage": "card-advantage",
    "removal": "removal",
    "spot-removal": "spot-removal",
    "creature-removal": "removal-creature",
    "board-wipe": "sweeper",
    "counterspell": "counterspell",
    "tutor": "tutor",
    "extra-turn": "extra-turn",
    "mass-land-denial": "mass-land-denial",
    "reanimate": "reanimate",
    "lifegain": "lifegain",
    "sacrifice-outlet": "sacrifice-outlet",
    "protection": "gives-protection",
    "hexproof": "gives-hexproof",
    "indestructible": "gives-indestructible",
    "evasion": "evasion",
    "anthem": "anthem",
    "burn": "burn",
    "mill": "mill",
    "graveyard-hate": "hate-graveyard",
    "artifact-removal": "removal-artifact",
    "enchantment-removal": "removal-enchantment",
    "repeatable-draw": "repeatable-draw",
    "cantrip": "cantrip",
    "wheel": "wheel",
    "discard": "discard",
    "bounce": "bounce",
    "theft": "theft",
    "copy": "copy",
    "blink": "blink",
    "landfall": "landfall",
    "untapper": "untapper",
    "cost-reducer": "cost-reducer",
    "extra-combat": "extra-combat-phase",
}


# ------------------------------------------------------------------------------------------------ reading Scryfall
def front_face(card):
    return card["card_faces"][0] if card.get("card_faces") else card


def text_of(card):
    if card.get("card_faces"):
        return "\n//\n".join(f.get("oracle_text", "") for f in card["card_faces"])
    return card.get("oracle_text", "")


def can_be_commander(card):
    face = front_face(card)
    tl = face.get("type_line", card.get("type_line", ""))
    if "Legendary" in tl and ("Creature" in tl or ("Vehicle" in tl or "Spacecraft" in tl) and face.get("power")):
        return True
    return "can be your commander" in text_of(card)


def image_of(card):
    uris = card.get("image_uris") or (card.get("card_faces") or [{}])[0].get("image_uris") or {}
    return net.card_image(uris)


def row(c):
    """One Scryfall card as a row of db.SCHEMA's cards table."""
    face = front_face(c)
    price = (c.get("prices") or {}).get("usd") or (c.get("prices") or {}).get("usd_foil")
    return (
        c["oracle_id"] if c.get("oracle_id") else face.get("oracle_id"),
        c["name"], face.get("name", c["name"]),
        c.get("mana_cost", face.get("mana_cost")), c.get("cmc", 0), c.get("type_line", ""),
        text_of(c), face.get("power"), face.get("toughness"),
        json.dumps(c.get("colors", face.get("colors", []))), "".join(c.get("color_identity", [])),
        json.dumps(c.get("keywords", [])), json.dumps(c.get("produced_mana", [])),
        1 if (c.get("legalities") or {}).get("commander") == "legal" else 0,
        1 if can_be_commander(c) else 0,
        1 if c.get("game_changer") else 0,
        c.get("edhrec_rank"), float(price) if price else None,
        c.get("rarity"), c.get("released_at"), c.get("set"), image_of(c), c.get("scryfall_uri"),
        1 if c.get("reserved") else 0,
        face.get("artist") or c.get("artist"),  # the front face's: its image is the one shown
    )


def lines(path):
    """The objects in a Scryfall bulk file: gzipped JSON lines, or the older single JSON list."""
    if path.endswith(".jsonl.gz"):
        with gzip.open(path, "rt", encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def read_cards(path):
    """Rows for every real card in an oracle-cards file."""
    return [row(c) for c in lines(path)
            if c.get("layout") not in ("token", "double_faced_token", "emblem", "art_series", "vanguard", "scheme", "planar")
            and c.get("set_type") not in ("memorabilia", "token")]


def read_tags(path):
    """{our tag: oracle ids} from an oracle-tags file. A tag holds its own cards and those of every tag under it."""
    tags = {t["id"]: t for t in lines(path)}
    slugs, out = {a.lower().replace(" ", "-"): i for i, t in tags.items() for a in t.get("aliases") or []}, {}
    slugs.update((t["slug"], i) for i, t in tags.items())  # a tag that was renamed keeps its old name as an alias
    for ours, slug in TAGS.items():
        seen, todo = set(), [slugs[slug]] if slug in slugs else []
        while todo:
            i = todo.pop()
            if i in tags and i not in seen:
                seen.add(i)
                todo += tags[i].get("child_ids") or []
        out[ours] = {x["oracle_id"] for i in seen for x in tags[i].get("taggings") or []}
    return out


def files():
    """{"oracle_cards": (updated_at, address), "oracle_tags": ...}: today's files, from one request."""
    got = (net.get_json(BULK, cache_days=0) or {}).get("data") or []
    return {f["type"]: (f["updated_at"], f.get("jsonl_download_uri") or f["download_uri"]) for f in got}


# ------------------------------------------------------------------------------------------------ the fresh copy
def differs(cards):
    """Where fresh cards disagree with the primer's own lists. The primer is only patched when the owner says so."""
    from .audit import primer
    core = primer.load()
    listed = {n for names in core["game_changers"].values() for n in names}
    have = {c["name"].split(" //")[0]: c for c in cards}
    now = {n for n, c in have.items() if c["game_changer"]}
    return {"new_game_changers": sorted(now - listed), "dropped_game_changers": sorted((listed & set(have)) - now),
            "legality": sorted(n for n, v in core["legality_changes"].items()
                               if n in have and isinstance(v, (bool, int)) and bool(v) != bool(have[n]["legal_commander"]))}


class Feed:
    def __init__(self, root=None, base=None):
        self.root, self.base = root or os.path.join(net.DATA, "live"), base or db.DB_PATH
        self.path, self._status = os.path.join(self.root, "cards.db"), os.path.join(self.root, "status.json")
        self.lock = threading.Lock()

    def status(self):
        """{cards_from, tags_from, checked, failed, error, new, changed}; empty values before the first update."""
        out = {"cards_from": None, "checked": 0, "failed": 0, "error": None, "tags_from": None, "new": [], "changed": 0}
        try:
            with open(self._status, encoding="utf-8") as f:
                got = json.load(f)
            out.update(got if isinstance(got, dict) else {})
        except (OSError, ValueError):
            pass
        return out

    def _say(self, **k):
        os.makedirs(self.root, exist_ok=True)
        with open(self._status + ".tmp", "w", encoding="utf-8") as f:
            json.dump(dict(self.status(), **k), f, ensure_ascii=False)
        os.replace(self._status + ".tmp", self._status)

    def due(self, now=None):
        now, s = now or time.time(), self.status()
        if s["failed"] > s["checked"]:
            return now - s["failed"] >= RETRY
        return now - s["checked"] >= DAY or not s["cards_from"] or self._before_artist()

    def _before_artist(self):
        """A copy written before cards had their artist: written again at once, for the art credits."""
        return os.path.exists(self.path) and "artist" not in self._columns(self.path)

    def open(self):
        """The freshest cards there are: this copy, or the ones the app came with."""
        if os.path.exists(self.path):
            try:
                con = db.connect(self.path)
                try:
                    cdb = pool.CardDB(con)
                finally:
                    con.close()
                if cdb.by_id:
                    cdb.live = True
                    for c in cdb.by_id.values():
                        c["live"] = True
                    return cdb
            except sqlite3.Error as e:
                print("  card updates: the fresh copy can't be read (%s); using the cards the app came with" % e)
        return pool.CardDB(db.connect(self.base))

    def update(self, now=None, on_change=None):
        """Check Scryfall and bring the copy up to date. Never raises: the answer says what happened."""
        if not self.lock.acquire(blocking=False):
            return {"state": "busy"}
        now = now or time.time()
        try:
            try:
                state = self._cards(now)
            except Exception as e:
                print("  card updates: %s: %s" % (type(e).__name__, str(e)[:200]))
                said = str(e) if isinstance(e, ValueError) and not isinstance(e, json.JSONDecodeError) else \
                    "Scryfall isn't answering right now. I'll try again in an hour."
                self._say(failed=now, error=said)
                return {"state": "failed", "error": said}
            if state == "updated" and on_change:
                on_change()
            return {"state": state}
        finally:
            self.lock.release()

    def _fetch(self, address, read):
        os.makedirs(self.root, exist_ok=True)
        dest = os.path.join(self.root, "download-%d-%s" % (os.getpid(), os.path.basename(address)))
        try:
            net.download(address, dest)
            return read(dest)
        finally:
            if os.path.exists(dest):
                os.remove(dest)

    def _cards(self, now):
        have, s = files(), self.status()
        if "oracle_cards" not in have:
            raise RuntimeError("no card file listed")
        stamp, address = have["oracle_cards"]
        if stamp == s["cards_from"] and have.get("oracle_tags", (s["tags_from"],))[0] == s["tags_from"] \
                and os.path.exists(self.path) and not self._before_artist():
            self._say(checked=now, error=None)
            return "current"
        rows = [r for r in self._fetch(address, read_cards) if r[0]]
        old = self._rows(self.path) or self._rows(self.base)
        self._believe(rows, old)
        tags, tags_from = {}, s["tags_from"]
        try:
            tags = self._fetch(have["oracle_tags"][1], read_tags)
            tags_from = have["oracle_tags"][0]
        except Exception as e:  # yesterday's tags will do
            print("  card updates: tags not refreshed (%s: %s)" % (type(e).__name__, str(e)[:200]))
        self._write(rows, tags)
        new = sorted(r[1] for r in rows if r[0] not in old)
        changed = sum(r[0] in old and (r[1], r[6], r[13]) != old[r[0]] for r in rows)
        self._say(cards_from=stamp, tags_from=tags_from, checked=now, error=None, new=new, changed=changed)
        return "updated"

    def _write(self, rows, tags):
        """A complete new copy beside the old one, then switch in one step. WotC's precons come from the shipped file."""
        tmp = "%s.%d.new" % (self.path, os.getpid())  # the app and a script may both be updating
        try:
            shutil.copyfile(self.base, tmp)
            con = db.connect(tmp)
            try:
                db.add_artist(con)
                old = {}
                for source in (self.path, self.base):
                    if not old and os.path.exists(source):
                        old = self._tags_in(source)
                con.execute("DELETE FROM cards")
                con.executemany(INSERT, rows)
                con.execute("DELETE FROM card_tags")
                for tag in set(old) | set(tags):
                    had, got = old.get(tag, set()), tags.get(tag, set())
                    if len(got) < KEEP_TAG * len(had):
                        if tags:
                            print("  card updates: kept the old %s tag (%d cards, was %d)" % (tag, len(got), len(had)))
                        got = had
                    con.executemany("INSERT OR IGNORE INTO card_tags VALUES (?, ?)", [(i, tag) for i in got])
                con.commit()
            finally:
                con.close()
            os.replace(tmp, self.path)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)

    @staticmethod
    def _tags_in(path):
        out = {}
        try:
            con = sqlite3.connect(path)
            try:
                for i, tag in con.execute("SELECT oracle_id, tag FROM card_tags"):
                    out.setdefault(tag, set()).add(i)
            finally:
                con.close()
        except sqlite3.Error:
            return {}
        return out

    @staticmethod
    def _columns(path):
        try:
            con = sqlite3.connect(path)
            try:
                return {r[1] for r in con.execute("PRAGMA table_info(cards)")}
            finally:
                con.close()
        except sqlite3.Error:
            return set()

    @staticmethod
    def _rows(path):
        """{oracle id: (name, text, legal)} of a database, or {}."""
        if not os.path.exists(path):
            return {}
        try:
            con = sqlite3.connect(path)
            try:
                return {r[0]: r[1:] for r in con.execute("SELECT oracle_id, name, oracle_text, legal_commander FROM cards")}
            finally:
                con.close()
        except sqlite3.Error:
            return {}

    @staticmethod
    def _believe(rows, old):
        """Refuse a file that lost cards or has holes in it."""
        whole = [r for r in rows if r[0] and r[1] and r[5]]
        legal, before = sum(r[13] for r in whole), sum(v[2] for v in old.values())
        if len(whole) < KEEP * max(len(rows), len(old)) or legal < KEEP * before or not any(r[1] == "Sol Ring" for r in whole):
            raise ValueError("Scryfall's newest card file looks incomplete, so I kept the last good one.")

    def watch(self, on_change):
        """Keep the copy fresh for as long as the app runs, in the background."""
        def work():
            while True:
                if self.due():
                    self.update(on_change=on_change)
                time.sleep(600)
        threading.Thread(target=work, daemon=True, name="card updates").start()


if __name__ == "__main__":
    feed = Feed()
    print(feed.update())
    st = feed.status()
    print("Cards from %s. %d new, %d changed.%s" % (st["cards_from"] or SHIPPED, len(st["new"]), st["changed"],
                                                   " " + st["error"] if st["error"] else ""))
    print(json.dumps(differs(feed.open().by_id.values()), indent=1))
