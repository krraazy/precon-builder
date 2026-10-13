"""Build data/arts.db: every artwork of every card, plus the exact art WotC shipped in each precon.

1. Scryfall /sets -> set families (FIC's parent is FIN, so a Final Fantasy deck matches both).
2. Scryfall unique-artwork bulk file -> `arts` (one row per artwork; English paper printings only).
3. MTGJSON precon decklists -> `precon_arts` (which artwork each precon used). Reuses data/raw/precons/ when
   scripts/fetch_precons.py already downloaded them.

The file is gitignored and rebuilt from scratch each run (written beside, then swapped in, so a running app keeps
reading the old one until it's done). Takes a minute or two; the bulk file is a few hundred MB.

Usage: python3 scripts/fetch_arts.py [--skip-precons]
"""
import gzip
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pcb import art, net  # noqa: E402

DECK_TYPES = {"Commander Deck", "MTGO Commander Deck"}


def iter_bulk(path):
    if path.endswith(".jsonl.gz"):
        with gzip.open(path, "rt", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    yield json.loads(line)
    else:
        with open(path) as f:
            yield from json.load(f)


def load_arts(con):
    families = art.set_families(net.get_json(art.SCRYFALL + "/sets", cache_days=0)["data"])
    meta = net.get_json(art.SCRYFALL + "/bulk-data/unique-artwork", cache_days=0)
    uri = meta.get("jsonl_download_uri") or meta["download_uri"]
    dest = os.path.join(net.DATA, "raw", os.path.basename(uri))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if not os.path.exists(dest):
        print("downloading", uri)
        net.download(uri, dest)
    n = skipped = 0
    batch = []
    for c in iter_bulk(dest):
        if not art.eligible(c):
            skipped += 1
            continue
        batch.append(art.row_from_scryfall(c, families))
        if len(batch) >= 5000:
            con.executemany("INSERT OR REPLACE INTO arts VALUES (%s)" % ",".join("?" * len(art.COLUMNS)), batch)
            n += len(batch)
            batch = []
    con.executemany("INSERT OR REPLACE INTO arts VALUES (%s)" % ",".join("?" * len(art.COLUMNS)), batch)
    n += len(batch)
    con.commit()
    print("artworks: %d (skipped %d digital / non-English / oversized / gold-bordered / non-card)" % (n, skipped))


def load_precon_arts(con):
    listing = net.get_json("https://mtgjson.com/api/v5/DeckList.json", cache_days=1)["data"]
    decks = [d for d in listing if d["type"] in DECK_TYPES]
    raw_dir = os.path.join(net.DATA, "raw", "precons")
    os.makedirs(raw_dir, exist_ok=True)
    rows = 0
    for d in decks:
        raw = os.path.join(raw_dir, d["fileName"] + ".json")
        if os.path.exists(raw):
            with open(raw) as f:
                deck = json.load(f)["data"]
        else:
            full = net.get_json("https://mtgjson.com/api/v5/decks/%s.json" % d["fileName"], cache_days=0)
            if not full:
                print("  missing", d["fileName"])
                continue
            with open(raw, "w") as f:
                json.dump(full, f)
            deck = full["data"]
        cmdrs = json.dumps([c["name"] for c in deck.get("commander", [])])
        for board, cards in (("commander", deck.get("commander", [])), ("main", deck.get("mainBoard", []))):
            for c in cards:
                ids = c.get("identifiers") or {}
                if not ids.get("scryfallOracleId") or not ids.get("scryfallIllustrationId"):
                    continue
                con.execute("INSERT OR IGNORE INTO precon_arts VALUES (?,?,?,?,?,?,?,?)",
                            (d["fileName"], d["name"], cmdrs, board, ids["scryfallOracleId"],
                             ids["scryfallIllustrationId"], (c.get("setCode") or "").upper(), c.get("number")))
                rows += 1
    con.commit()
    print("precon printings: %d across %d decks" % (rows, len(decks)))


def main():
    tmp = art.PATH + ".tmp"
    if os.path.exists(tmp):
        os.remove(tmp)
    con = sqlite3.connect(tmp)
    con.executescript(art.SCHEMA)
    load_arts(con)
    if "--skip-precons" not in sys.argv:
        load_precon_arts(con)
    con.close()
    os.replace(tmp, art.PATH)
    print("wrote", art.PATH)


if __name__ == "__main__":
    main()
