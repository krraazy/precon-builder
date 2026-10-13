#!/usr/bin/env python3
"""Build docs/research/PRECON_FLAVOR_AUDIT.json (+ .csv): one row per card per official precon in the research
window (2024-10-13 .. 2026-10-13).

Two depths, never mixed up:
  manual     rows written by researchers in docs/research/raw/*_audit.json (labels, references, confidence, sources)
  automated  every other card: facts from MTGJSON + Scryfall only (new in product, product printing, flavor name,
             flavor text, artist, functional role). No labels or references are guessed for these rows.

Collector's Editions share their deck's list, so only the regular deck is audited.

    python3 scripts/build_flavor_audit.py [--since 2024-10-13] [--until 2026-10-13]
"""
import argparse
import csv
import glob
import json
import os
import re
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pcb import db, net, roles  # noqa: E402

OUT_DIR = os.path.join(ROOT, "docs", "research")
RAW = os.path.join(OUT_DIR, "raw")
ARTS_DB = os.path.join(net.DATA, "arts.db")
COLLECTION = "https://api.scryfall.com/cards/collection"
PRINTING_CACHE = os.path.join(net.CACHE, "research", "printings.json")

PRODUCTS = {"SLD": "Secret Lair Commander deck", "DRC": "Aetherdrift Commander", "TDC": "Tarkir: Dragonstorm Commander",
            "FIC": "FINAL FANTASY Commander", "EOC": "Edge of Eternities Commander",
            "ECC": "Lorwyn Eclipsed Commander", "TMC": "Teenage Mutant Ninja Turtles Commander",
            "SOC": "Secrets of Strixhaven Commander", "MSC": "Marvel Super Heroes Commander",
            "FDC": "Foundations Commander", "FRC": "Reality Fracture: Multiverse Reforged"}
QUOTE_RX = re.compile(r"[—–-]\s*([A-Z][^\n,.;]{1,60})\s*$")


def window_decks(con, since, until):
    rows = con.execute("SELECT deck_id, name, set_code, release_date, commanders FROM precons "
                       "WHERE release_date >= ? AND release_date <= ? ORDER BY release_date, set_code, name",
                       (since, until)).fetchall()
    return [r for r in rows if "Collector" not in r[1]]


def product_printings():
    con = sqlite3.connect(ARTS_DB)
    try:
        return {(d, o): (s, n) for d, o, s, n in con.execute(
            "SELECT deck_id, oracle_id, set_code, collector_number FROM precon_arts")}
    finally:
        con.close()


def fetch_printings(keys):
    """{(SET, number): scryfall card} via /cards/collection, 75 per request, cached on disk."""
    cache = {}
    if os.path.exists(PRINTING_CACHE):
        with open(PRINTING_CACHE) as f:
            cache = json.load(f)
    todo = sorted({"%s|%s" % k for k in keys} - set(cache))
    for i in range(0, len(todo), 75):
        chunk = todo[i:i + 75]
        res = net.post_json(COLLECTION, {"identifiers": [{"set": k.split("|")[0].lower(),
                                                          "collector_number": k.split("|")[1]} for k in chunk]})
        for c in (res or {}).get("data", []):
            cache["%s|%s" % (c["set"].upper(), c["collector_number"])] = _slim(c)
        for nf in (res or {}).get("not_found", []):
            cache["%s|%s" % (nf.get("set", "").upper(), nf.get("collector_number"))] = None
        print("  printings %d/%d" % (min(i + 75, len(todo)), len(todo)), file=sys.stderr)
    os.makedirs(os.path.dirname(PRINTING_CACHE), exist_ok=True)
    with open(PRINTING_CACHE, "w") as f:
        json.dump(cache, f)
    return cache


def _slim(c):
    face = (c.get("card_faces") or [c])[0]
    uris = c.get("image_uris") or face.get("image_uris") or {}
    return {"set": c["set"].upper(), "number": c["collector_number"], "set_name": c.get("set_name"),
            "artist": c.get("artist"), "flavor_name": c.get("flavor_name"),
            "flavor_text": c.get("flavor_text") or face.get("flavor_text"),
            "illustration_id": c.get("illustration_id") or face.get("illustration_id"),
            "frame_effects": c.get("frame_effects") or [], "full_art": bool(c.get("full_art")),
            "image": uris.get("normal"), "scryfall_uri": c.get("scryfall_uri")}


def manual_rows():
    out = {}
    for path in sorted(glob.glob(os.path.join(RAW, "*_audit.json"))):
        try:
            with open(path) as f:
                rows = json.load(f)
        except (OSError, ValueError) as e:
            print("  skipping %s: %s" % (path, e), file=sys.stderr)
            continue
        for r in rows:
            out[(r.get("deck_id"), r.get("card"))] = dict(r, audit_depth="manual",
                                                          audit_file=os.path.relpath(path, ROOT))
    return out


def automated_row(deck, card, c, printing, printed_set):
    p = printing or {}
    flavor = p.get("flavor_text") or ""
    m = QUOTE_RX.search(flavor.strip())
    return {
        "product": PRODUCTS.get(deck["set_code"], deck["set_code"]), "set_code": deck["set_code"],
        "deck": deck["name"], "deck_id": deck["deck_id"], "card": card["name"], "commander": card["commander"],
        "new_in_product": card["new"],
        "printing": {"set": p.get("set") or printed_set, "number": p.get("number"), "artist": p.get("artist"),
                     "flavor_name": p.get("flavor_name"), "flavor_text_present": bool(flavor),
                     "art_checked": False, "image": p.get("image")},
        "type_line": c.get("type_line"), "mechanical_role": card["role"],
        "signals": {
            "printed_in_product_set": bool(p.get("set")) and p.get("set") == deck["set_code"],
            "flavor_name": p.get("flavor_name"),
            "flavor_text_speaker": m.group(1).strip() if m else None,
            "flavor_text": flavor or None,
        },
        "reference": None, "connection_via": None, "labels": [], "strength": None, "confidence": None,
        "why_useful": None, "better_alternative": None, "notes": None,
        "sources": [p["scryfall_uri"]] if p.get("scryfall_uri") else [],
        "audit_depth": "automated",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2024-10-13")
    ap.add_argument("--until", default="2026-10-13")
    a = ap.parse_args()
    con = db.connect()
    cdb_tags = {}
    for oid, tag in con.execute("SELECT oracle_id, tag FROM card_tags"):
        cdb_tags.setdefault(oid, set()).add(tag)
    decks = [{"deck_id": r[0], "name": r[1], "set_code": r[2], "release_date": r[3]}
             for r in window_decks(con, a.since, a.until)]
    printed = product_printings()
    plan = []
    for d in decks:
        for name, oid, board, is_reprint in con.execute(
                "SELECT name, oracle_id, board, is_reprint FROM precon_cards WHERE deck_id = ? ORDER BY board, name",
                (d["deck_id"],)):
            row = con.execute("SELECT * FROM cards WHERE oracle_id = ?", (oid,)).fetchone()
            c = db.row_to_card(row) if row else {"name": name}
            role = roles.primary_role(roles.roles_for(c, cdb_tags.get(oid, set()))) if row else None
            plan.append((d, {"name": name, "commander": board == "commander", "new": not is_reprint, "role": role},
                         c, printed.get((d["deck_id"], oid))))
    cache = fetch_printings([k for *_, k in plan if k])
    manual = manual_rows()
    rows, used_manual = [], set()
    for d, card, c, key in plan:
        m = manual.get((d["deck_id"], card["name"]))
        if m:
            used_manual.add((d["deck_id"], card["name"]))
            rows.append(m)
        else:
            rows.append(automated_row(d, card, c, cache.get("%s|%s" % key) if key else None, key[0] if key else None))
    orphans = sorted(set(manual) - used_manual)
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "PRECON_FLAVOR_AUDIT.json"), "w") as f:
        json.dump({"window": [a.since, a.until], "decks": len(decks), "rows": len(rows),
                   "manual_rows": len(used_manual), "unmatched_manual_rows": [list(o) for o in orphans],
                   "cards": rows}, f, indent=1, ensure_ascii=False)
    cols = ["product", "set_code", "deck", "card", "commander", "new_in_product", "audit_depth", "mechanical_role",
            "printing_set", "printing_number", "artist", "flavor_name", "flavor_text_speaker", "reference_kind",
            "reference_subject", "connection_via", "labels", "strength", "confidence", "why_useful",
            "better_alternative", "sources"]
    with open(os.path.join(OUT_DIR, "PRECON_FLAVOR_AUDIT.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            p, s, ref = r.get("printing") or {}, r.get("signals") or {}, r.get("reference") or {}
            w.writerow([r.get("product"), r.get("set_code"), r.get("deck"), r.get("card"), r.get("commander"),
                        r.get("new_in_product"), r.get("audit_depth"), r.get("mechanical_role"), p.get("set"),
                        p.get("number"), p.get("artist"), p.get("flavor_name") or s.get("flavor_name"),
                        s.get("flavor_text_speaker"), ref.get("kind"), ref.get("subject"),
                        ";".join(r.get("connection_via") or []), ";".join(r.get("labels") or []), r.get("strength"),
                        r.get("confidence"), r.get("why_useful"), r.get("better_alternative"),
                        ";".join(r.get("sources") or [])])
    print("wrote %d rows for %d decks (%d manual, %d manual rows unmatched)" % (len(rows), len(decks),
                                                                             len(used_manual), len(orphans)))


if __name__ == "__main__":
    main()
