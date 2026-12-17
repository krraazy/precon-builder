"""Build the card database from Scryfall.

1. Oracle-cards bulk file -> `cards` (one row per unique card).
2. Scryfall Tagger oracle tags (otag:...) -> `card_tags`, used for role labels
   (ramp / draw / removal / wipe / ...). These are hand-curated by the community,
   far better than regexing oracle text.

This rebuilds data/precon.db, which Precon mode and the playtest are tuned on. The audit's daily copy is pcb/cardfeed.py.

Usage: python3 scripts/fetch_cards.py [--skip-bulk] [--skip-tags]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pcb import cardfeed, db, net  # noqa: E402


def load_bulk(con):
    meta = net.get_json(cardfeed.BULK, cache_days=0)
    # Scryfall moved bulk files to gzipped JSON-lines; keep the old format as a fallback.
    uri = meta.get("jsonl_download_uri") or meta["download_uri"]
    dest = os.path.join(net.DATA, "raw", os.path.basename(uri))
    if not os.path.exists(dest):
        print("downloading", uri)
        net.download(uri, dest)
    rows = cardfeed.read_bulk(dest)
    con.execute("DELETE FROM cards")
    con.executemany(cardfeed.INSERT, rows)
    con.commit()
    print("cards:", len(rows))


def load_tags(con):
    con.execute("DELETE FROM card_tags")
    for ours, slug in cardfeed.TAGS.items():
        ids = cardfeed.tagged(slug, cache_days=30)
        con.executemany("INSERT OR IGNORE INTO card_tags VALUES (?, ?)", [(i, ours) for i in ids])
        con.commit()
        print("tag %-20s %5d" % (ours, len(ids)))


if __name__ == "__main__":
    con = db.connect()
    if "--skip-bulk" not in sys.argv:
        load_bulk(con)
    if "--skip-tags" not in sys.argv:
        load_tags(con)
