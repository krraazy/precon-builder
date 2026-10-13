"""Build the card database from Scryfall.

1. Oracle-cards bulk file -> `cards` (one row per unique card).
2. Scryfall Tagger oracle tags (otag:...) -> `card_tags`, used for role labels
   (ramp / draw / removal / wipe / ...). These are hand-curated by the community,
   far better than regexing oracle text.

Usage: python3 scripts/fetch_cards.py [--skip-bulk] [--skip-tags]
"""
import gzip
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pcb import db, net  # noqa: E402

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


def load_bulk(con):
    meta = net.get_json("https://api.scryfall.com/bulk-data/oracle-cards", cache_days=0)
    # Scryfall moved bulk files to gzipped JSON-lines; keep the old format as a fallback.
    uri = meta.get("jsonl_download_uri") or meta["download_uri"]
    dest = os.path.join(net.DATA, "raw", os.path.basename(uri))
    if not os.path.exists(dest):
        print("downloading", uri)
        net.download(uri, dest)
    if dest.endswith(".jsonl.gz"):
        with gzip.open(dest, "rt", encoding="utf-8") as f:
            cards = [json.loads(line) for line in f if line.strip()]
    else:
        with open(dest) as f:
            cards = json.load(f)
    rows = []
    for c in cards:
        if c.get("layout") in ("token", "double_faced_token", "emblem", "art_series", "vanguard", "scheme", "planar"):
            continue
        if c.get("set_type") in ("memorabilia", "token"):
            continue
        face = front_face(c)
        price = (c.get("prices") or {}).get("usd") or (c.get("prices") or {}).get("usd_foil")
        rows.append((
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
        ))
    con.execute("DELETE FROM cards")
    con.executemany("INSERT OR REPLACE INTO cards VALUES (%s)" % ",".join("?" * 24), rows)
    con.commit()
    print("cards:", len(rows))


def load_tags(con):
    con.execute("DELETE FROM card_tags")
    for ours, slug in TAGS.items():
        url = "https://api.scryfall.com/cards/search"
        params = {"q": "otag:%s legal:commander" % slug, "unique": "cards"}
        n = 0
        page = net.get_json(url, params, cache_days=30)
        while page:
            con.executemany(
                "INSERT OR IGNORE INTO card_tags VALUES (?, ?)",
                [(c.get("oracle_id") or front_face(c).get("oracle_id"), ours) for c in page["data"]],
            )
            n += len(page["data"])
            page = net.get_json(page["next_page"], cache_days=30) if page.get("has_more") else None
        con.commit()
        print("tag %-20s %5d" % (ours, n))


if __name__ == "__main__":
    con = db.connect()
    if "--skip-bulk" not in sys.argv:
        load_bulk(con)
    if "--skip-tags" not in sys.argv:
        load_tags(con)
