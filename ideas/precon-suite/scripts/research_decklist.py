#!/usr/bin/env python3
"""Dump official precons for research: every card with its rules text, functional tags, whether it was new in the
product, and the exact printing that shipped in the box (set, number, artist, flavor text, image).

    python3 scripts/research_decklist.py --list [--since 2024-10-13]     # decks in the window
    python3 scripts/research_decklist.py TurtlePower_TMC [--json]          # one deck (MTGJSON deck id)

Sources: MTGJSON deck files (data/precon.db, product printings), Scryfall card data (exact printing, cached under
data/cache for 30 days). The printing is the one MTGJSON lists for the product, not the newest printing an official
decklist page might show today.
"""
import argparse
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pcb import db, net  # noqa: E402

ARTS_DB = os.path.join(net.DATA, "arts.db")


def decks_since(con, since):
    rows = con.execute("SELECT deck_id, name, set_code, release_date, commanders, color_identity FROM precons "
                       "WHERE release_date >= ? ORDER BY release_date, set_code, name", (since,)).fetchall()
    return [{"deck_id": r[0], "name": r[1], "set_code": r[2], "release_date": r[3],
             "commanders": json.loads(r[4] or "[]"), "color_identity": r[5]} for r in rows]


def product_printings(deck_id):
    """{oracle_id: (set_code, collector_number)} from MTGJSON via data/arts.db (scripts/fetch_arts.py)."""
    if not os.path.exists(ARTS_DB):
        return {}
    con = sqlite3.connect(ARTS_DB)
    try:
        return {o: (s, n) for o, s, n in con.execute(
            "SELECT oracle_id, set_code, collector_number FROM precon_arts WHERE deck_id = ?", (deck_id,))}
    finally:
        con.close()


def scryfall_printing(set_code, number):
    c = net.get_json("https://api.scryfall.com/cards/%s/%s" % (set_code.lower(), number), cache_days=30)
    if not c:
        return None
    face = (c.get("card_faces") or [c])[0]
    uris = c.get("image_uris") or face.get("image_uris") or {}
    return {"set": set_code.upper(), "number": number, "set_name": c.get("set_name"), "artist": c.get("artist"),
            "flavor_text": c.get("flavor_text") or face.get("flavor_text"), "flavor_name": c.get("flavor_name"),
            "illustration_id": c.get("illustration_id") or face.get("illustration_id"),
            "image": uris.get("normal"), "art_crop": uris.get("art_crop"), "scryfall_uri": c.get("scryfall_uri"),
            "frame_effects": c.get("frame_effects") or [], "full_art": c.get("full_art"),
            "released_at": c.get("released_at")}


def deck(con, deck_id, fetch=True):
    meta = con.execute("SELECT name, set_code, release_date, commanders FROM precons WHERE deck_id = ?",
                       (deck_id,)).fetchone()
    if not meta:
        raise SystemExit("unknown deck id %r (try --list)" % deck_id)
    tags = {}
    for oid, tag in con.execute("SELECT oracle_id, tag FROM card_tags WHERE oracle_id IN "
                                "(SELECT oracle_id FROM precon_cards WHERE deck_id = ?)", (deck_id,)):
        tags.setdefault(oid, []).append(tag)
    printed = product_printings(deck_id)
    cards = []
    for name, oid, qty, board, is_reprint in con.execute(
            "SELECT name, oracle_id, qty, board, is_reprint FROM precon_cards WHERE deck_id = ? "
            "ORDER BY board, name", (deck_id,)):
        row = con.execute("SELECT * FROM cards WHERE oracle_id = ?", (oid,)).fetchone()
        c = db.row_to_card(row) if row else {}
        p = printed.get(oid)
        cards.append({
            "name": name, "qty": qty, "commander": board == "commander", "new_in_product": not is_reprint,
            "mana_cost": c.get("mana_cost"), "type_line": c.get("type_line"), "oracle_text": c.get("oracle_text"),
            "color_identity": c.get("color_identity"), "tags": sorted(tags.get(oid, [])),
            "edhrec_rank": c.get("edhrec_rank"),
            "printing": (scryfall_printing(*p) if fetch else {"set": p[0], "number": p[1]}) if p else None,
        })
    return {"deck_id": deck_id, "name": meta[0], "set_code": meta[1], "release_date": meta[2],
            "commanders": json.loads(meta[3] or "[]"), "cards": cards,
            "source": "MTGJSON deck file (product printings) + Scryfall card data for each printing"}


def to_markdown(d):
    out = ["# %s (%s, %s)" % (d["name"], d["set_code"], d["release_date"]),
           "Commanders: %s. %d new cards in this product." % (", ".join(d["commanders"]),
                                                              sum(1 for c in d["cards"] if c["new_in_product"])), ""]
    for c in d["cards"]:
        p = c["printing"] or {}
        flags = ["COMMANDER"] * c["commander"] + ["NEW"] * c["new_in_product"]
        out.append("## %s %s%s" % (c["name"], c["mana_cost"] or "", (" [" + ", ".join(flags) + "]") if flags else ""))
        out.append("%s | tags: %s" % (c["type_line"], ", ".join(c["tags"]) or "-"))
        out.append((c["oracle_text"] or "").replace("\n", " / "))
        if p:
            out.append("Printing: %s #%s (%s), art by %s%s" % (p.get("set"), p.get("number"), p.get("set_name"),
                                                               p.get("artist"),
                                                               ", flavor name: %s" % p["flavor_name"]
                                                               if p.get("flavor_name") else ""))
            if p.get("flavor_text"):
                out.append("Flavor text: " + p["flavor_text"].replace("\n", " / "))
            if p.get("image"):
                out.append("Image: " + p["image"])
        out.append("")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("deck_id", nargs="?")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--since", default="2024-10-13")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-fetch", action="store_true", help="skip Scryfall (printing set/number only)")
    a = ap.parse_args()
    con = db.connect()
    if a.list:
        rows = decks_since(con, a.since)
        if a.json:
            print(json.dumps(rows, indent=1))
        else:
            for r in rows:
                print("%s  %-4s %-40s %s  [%s]" % (r["release_date"], r["set_code"], r["deck_id"], r["name"],
                                                   " + ".join(r["commanders"])))
        return
    if not a.deck_id:
        ap.error("give a deck id or --list")
    d = deck(con, a.deck_id, fetch=not a.no_fetch)
    print(json.dumps(d, indent=1) if a.json else to_markdown(d))


if __name__ == "__main__":
    main()
