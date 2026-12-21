"""Build the card database from Scryfall.

1. Oracle-cards bulk file -> `cards` (one row per unique card).
2. Oracle-tags bulk file (Scryfall Tagger) -> `card_tags`, used for role labels
   (ramp / draw / removal / wipe / ...). These are hand-curated by the community,
   far better than regexing oracle text.

This rebuilds data/precon.db, which Precon mode and the playtest are tuned on. The audit's daily copy is pcb/cardfeed.py.

Usage: python3 scripts/fetch_cards.py [--skip-bulk] [--skip-tags]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pcb import cardfeed, db, net  # noqa: E402


def fetch(kind):
    uri = cardfeed.files()[kind][1]
    dest = os.path.join(net.DATA, "raw", os.path.basename(uri))
    if not os.path.exists(dest):
        print("downloading", uri)
        net.download(uri, dest)
    return dest


def load_bulk(con):
    rows = cardfeed.read_cards(fetch("oracle_cards"))
    db.add_artist(con)
    con.execute("DELETE FROM cards")
    con.executemany(cardfeed.INSERT, rows)
    con.commit()
    print("cards:", len(rows))


def load_tags(con):
    con.execute("DELETE FROM card_tags")
    for ours, ids in cardfeed.read_tags(fetch("oracle_tags")).items():
        con.executemany("INSERT OR IGNORE INTO card_tags VALUES (?, ?)", [(i, ours) for i in ids])
        print("tag %-20s %5d" % (ours, len(ids)))
    con.commit()


if __name__ == "__main__":
    con = db.connect()
    if "--skip-bulk" not in sys.argv:
        load_bulk(con)
    if "--skip-tags" not in sys.argv:
        load_tags(con)
