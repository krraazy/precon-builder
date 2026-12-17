"""Card data from Scryfall, and the copy the audit keeps fresh.

scripts/fetch_cards.py builds data/precon.db, the cards Precon mode, Design mode and the playtest are tuned and tested
on; nothing here ever writes to it. Feed keeps a second database, data/live/cards.db (gitignored), for the audit: new
cards, new wordings, prices and legality every day, the community tags every week. A download that fails or looks wrong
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

from . import builder, db, net

BULK = "https://api.scryfall.com/bulk-data/oracle-cards"
SEARCH = "https://api.scryfall.com/cards/search"
INSERT = "INSERT OR REPLACE INTO cards VALUES (%s)" % ",".join("?" * 24)
DAY = 86400
RETRY = 3600  # after a failure
KEEP = 0.98  # a file with fewer cards than this share of the last one isn't believed
SHIPPED = "2026-10-13"  # when data/precon.db was built

# Tags we pull from Scryfall Tagger. Keys are our names, values are otag slugs.
TAGS = {
    "ramp": "ramp",
    "mana-rock": "mana-rock",
    "mana-dork": "mana-dork",
    "land-ramp": "land-ramp",
    "draw": "draw",
    "card-advantage": "card-advantage",
    "removal": "removal",
    "spot-removal": "spot-removal",
    "creature-removal": "creature-removal",
    "board-wipe": "board-wipe",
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
    "graveyard-hate": "graveyard-hate",
    "artifact-removal": "artifact-removal",
    "enchantment-removal": "enchantment-removal",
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
    "extra-combat": "extra-combat",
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
    return uris.get("normal")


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
    )


def read_bulk(path):
    """Rows for every real card in an oracle-cards file (gzipped JSON lines, or the older single JSON list)."""
    if path.endswith(".jsonl.gz"):
        with gzip.open(path, "rt", encoding="utf-8") as f:
            cards = [json.loads(line) for line in f if line.strip()]
    else:
        with open(path, encoding="utf-8") as f:
            cards = json.load(f)
    return [row(c) for c in cards
            if c.get("layout") not in ("token", "double_faced_token", "emblem", "art_series", "vanguard", "scheme", "planar")
            and c.get("set_type") not in ("memorabilia", "token")]


def tagged(slug, cache_days=0):
    """Oracle ids of the Commander cards Scryfall's community tagged `slug`."""
    out = []
    page = net.get_json(SEARCH, {"q": "otag:%s legal:commander" % slug, "unique": "cards"}, cache_days=cache_days)
    while page:
        out += [c.get("oracle_id") or front_face(c).get("oracle_id") for c in page["data"]]
        page = net.get_json(page["next_page"], cache_days=cache_days) if page.get("has_more") else None
    return out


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
        """{cards_from, checked, failed, error, tags_at, new, changed}; empty values before the first update."""
        out = {"cards_from": None, "checked": 0, "failed": 0, "error": None, "tags_at": None, "new": [], "changed": 0}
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
        return now - s["checked"] >= DAY

    def open(self):
        """The freshest cards there are: this copy, or the ones the app came with."""
        if os.path.exists(self.path):
            try:
                con = db.connect(self.path)
                try:
                    cdb = builder.CardDB(con)
                finally:
                    con.close()
                if cdb.by_id:
                    cdb.live = True
                    for c in cdb.by_id.values():
                        c["live"] = True
                    return cdb
            except sqlite3.Error as e:
                print("  card updates: the fresh copy can't be read (%s); using the cards the app came with" % e)
        return builder.CardDB(db.connect(self.base))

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
            s = self.status()
            if s["tags_at"] is None or now - s["tags_at"] >= 7 * DAY:
                try:
                    self._tags(now)
                    if on_change:
                        on_change()
                except Exception as e:  # the cards are in; the tags are tried again tomorrow
                    print("  card updates: tags not refreshed (%s)" % str(e)[:200])
            return {"state": state}
        finally:
            self.lock.release()

    def _swap(self, fill):
        """Write a complete new copy beside the old one, then switch in one step."""
        os.makedirs(self.root, exist_ok=True)
        tmp = self.path + ".new"
        try:
            shutil.copyfile(self.path if fill == self._put_tags else self.base, tmp)
            con = db.connect(tmp)
            try:
                fill(con)
                con.commit()
            finally:
                con.close()
            os.replace(tmp, self.path)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)

    def _cards(self, now):
        meta = net.get_json(BULK, cache_days=0)
        stamp = (meta or {}).get("updated_at")
        uri = (meta or {}).get("jsonl_download_uri") or (meta or {}).get("download_uri")
        if not stamp or not uri:
            raise RuntimeError("no card file listed")
        if stamp == self.status()["cards_from"] and os.path.exists(self.path):
            self._say(checked=now, error=None)
            return "current"
        os.makedirs(self.root, exist_ok=True)
        dest = os.path.join(self.root, "download-" + os.path.basename(uri))
        try:
            net.download(uri, dest)
            rows = read_bulk(dest)
        finally:
            if os.path.exists(dest):
                os.remove(dest)
        old = self._rows(self.path) or self._rows(self.base)
        self._believe(rows, old)
        self._new = rows
        self._swap(self._put_cards)
        new = sorted(r[1] for r in rows if r[0] not in old)
        changed = sum(r[0] in old and (r[1], r[6], r[13]) != old[r[0]] for r in rows)
        self._say(cards_from=stamp, checked=now, error=None, new=new[:200], changed=changed)
        return "updated"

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

    def _put_cards(self, con):
        con.execute("DELETE FROM cards")
        con.executemany(INSERT, [r for r in self._new if r[0]])
        if os.path.exists(self.path) and self.status()["tags_at"]:  # this week's tags, not the shipped ones
            con.commit()
            con.execute("ATTACH ? AS live", (self.path,))
            con.execute("DELETE FROM card_tags")
            con.execute("INSERT OR IGNORE INTO card_tags SELECT oracle_id, tag FROM live.card_tags")

    def _tags(self, now):
        got = [(i, ours) for ours, slug in TAGS.items() for i in tagged(slug) if i]
        con = sqlite3.connect(self.path)
        had = con.execute("SELECT count(*) FROM card_tags").fetchone()[0]
        con.close()
        if len(got) < 0.9 * had:
            raise ValueError("only %d tags, there were %d" % (len(got), had))
        self._got = got
        self._swap(self._put_tags)
        self._say(tags_at=now)

    def _put_tags(self, con):
        con.execute("DELETE FROM card_tags")
        con.executemany("INSERT OR IGNORE INTO card_tags VALUES (?, ?)", self._got)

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
