"""Download every official Commander precon decklist from MTGJSON into the DB.

Usage: python3 scripts/fetch_precons.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pcb import db, net  # noqa: E402

DECK_TYPES = {"Commander Deck", "MTGO Commander Deck"}


def main():
    con = db.connect()
    listing = net.get_json("https://mtgjson.com/api/v5/DeckList.json", cache_days=1)["data"]
    decks = [d for d in listing if d["type"] in DECK_TYPES]
    print("precon decks:", len(decks))
    by_name = {r["name"]: r["oracle_id"] for r in con.execute("SELECT name, oracle_id FROM cards")}
    by_front = {r["front_name"]: r["oracle_id"] for r in con.execute("SELECT front_name, oracle_id FROM cards")}

    def oid(name):
        return by_name.get(name) or by_front.get(name) or by_front.get(name.split(" // ")[0])

    for d in decks:
        raw = os.path.join(net.DATA, "raw", "precons", d["fileName"] + ".json")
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
        cmdrs = [c["name"] for c in deck.get("commander", [])]
        display = [c["name"] for c in deck.get("displayCommander", [])] or cmdrs
        ci = set()
        for c in deck.get("commander", []):
            ci.update(c.get("colorIdentity", []))
        con.execute(
            "INSERT OR REPLACE INTO precons VALUES (?,?,?,?,?,?,?)",
            (d["fileName"], d["name"], d["code"], d["releaseDate"], json.dumps(cmdrs), json.dumps(display),
             "".join(c for c in "WUBRG" if c in ci)),
        )
        con.execute("DELETE FROM precon_cards WHERE deck_id=?", (d["fileName"],))
        rows = {}
        for board, cards in (("commander", deck.get("commander", [])), ("main", deck.get("mainBoard", []))):
            for c in cards:
                key = (c["name"], board)
                if key in rows:
                    rows[key][3] += c.get("count", 1)
                else:
                    rows[key] = [d["fileName"], c["name"], oid(c["name"]), c.get("count", 1), board,
                                 1 if c.get("isReprint") else 0]
        con.executemany("INSERT INTO precon_cards VALUES (?,?,?,?,?,?)", list(rows.values()))
    con.commit()
    unmatched = con.execute("SELECT COUNT(*) FROM precon_cards WHERE oracle_id IS NULL").fetchone()[0]
    print("loaded; unmatched card names:", unmatched)


if __name__ == "__main__":
    main()
