"""Build data/card_names.json: the names reskinned cards are printed with -> the card they are.

Secret Lair and Universes Beyond print cards under other names (Barrow-Downs is Bojuka Bog). Decklists use those names.
Reads Scryfall's unique-artwork bulk file, the one scripts/fetch_arts.py downloads to data/raw/.

Usage: python3 scripts/fetch_names.py [--refresh]
"""
import collections
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pcb import art, db, net  # noqa: E402
from scripts.fetch_arts import iter_bulk  # noqa: E402

OUT = os.path.join(net.DATA, "card_names.json")


def bulk_path(refresh):
    have = sorted(glob.glob(os.path.join(net.DATA, "raw", "unique-artwork-*")))
    if have and not refresh:
        return have[-1]
    meta = net.get_json(art.SCRYFALL + "/bulk-data/unique-artwork", cache_days=0)
    uri = meta.get("jsonl_download_uri") or meta["download_uri"]
    dest = os.path.join(net.DATA, "raw", os.path.basename(uri))
    if not os.path.exists(dest):
        net.download(uri, dest)
    return dest


def collect(cards, real):
    """{printed name: {oracle ids}} for names that aren't already a card's own name."""
    found = collections.defaultdict(set)
    for c in cards:
        oid = c.get("oracle_id") or (c.get("card_faces") or [{}])[0].get("oracle_id")
        if not oid or c.get("lang") != "en":
            continue
        for part in [c] + (c.get("card_faces") or []):
            for name in (part.get("flavor_name"), part.get("printed_name")):
                if name and name.lower() not in real:
                    found[name.lower()].add(oid)
    return found


if __name__ == "__main__":
    con = db.connect()
    real, ids = set(), set()
    for name, front, oid in con.execute("SELECT name, front_name, oracle_id FROM cards"):
        real |= {name.lower(), (front or name).lower()} | {p.strip().lower() for p in name.split("//")}
        ids.add(oid)
    found = collect(iter_bulk(bulk_path("--refresh" in sys.argv)), real)
    for name in sorted(n for n, o in found.items() if len(o) > 1):
        print("ambiguous, skipped:", name)
    out = {n: next(iter(o)) for n, o in sorted(found.items()) if len(o) == 1 and o <= ids}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=0, ensure_ascii=False)
        f.write("\n")
    print("names:", len(out))
