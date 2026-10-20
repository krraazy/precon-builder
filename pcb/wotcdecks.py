"""WotC's own precons as decks the playtest simulator can play (2026-10-19, spec
docs/superpowers/specs/2026-10-19-playtest-design.md section 11). scripts/calibrate_playtest.py fits the simulator's
interaction scale and table damage on them, and they are the "next to WotC" numbers every playtest shows.

load() reads one era's standard products from data/precon.db (the same filter as scripts/analyze_precons.py and
rules._standard: no MTGO decks, collector duplicates, anthologies, starters or Secret Lair), with the basics WotC
shipped as real cards, and builds each commander's info offline: builder.analyze_commander's shape (card, partner,
names, color identity, mechanics from builder.MECHANICS, the creature types the commander's text names from
builder.text_tribes, the commander's mana value) without its EDHREC pages. blockers() is the opponents' creature table
(spec s.9); noncreature_removal_share() is how much of WotC's removal can hit an artifact or enchantment, from Tagger
tags.

What it can't know, offline: the themes EDHREC names for a commander (themes stay empty, so no theme picks a tribe:
"tribe" is None and the typal reads come from the commander's own text), and the printing WotC shipped (an entry is
the card, not the printing).

load(cdb, con, era="modern_2023_plus")   [{"deck_id", "name", "release_date", "info", "deck"}], oldest first
pods(cdb, con=None, era=...)             the same decks compiled once (+ "lib", "cmdrs"): the simulator's opponents
                                         (spec s.9, 2026-10-20); cached per card DB
sample_pod(decks, exclude_commander, rng, n=3)   n distinct decks drawn with rng, never one led by that commander
blockers(decks)                          [[power, toughness, flying or reach (1/0), mana value]] per creature (the
                                         superseded rate model's table; no longer stored in the model file)
noncreature_removal_share(cdb, decks)    removal tagged artifact- or enchantment-removal / all removal (by copies)
"""
import json
import re

from . import builder, rules

ERAS = {"classic_2011_2019": (0, 2019), "expansion_2020_2022": (2020, 2022), "modern_2023_plus": (2023, 9999)}
WUBRG = "WUBRG"


def _commander(cdb, con, deck_id, name):
    """A commander by its name, else by the deck's commander row (never the network: CardDB.find would ask
    Scryfall for a name it doesn't know)."""
    card = cdb.by_name.get(name.strip().lower())
    if card:
        return card
    row = con.execute("SELECT oracle_id FROM precon_cards WHERE deck_id=? AND board='commander' AND name=?",
                      (deck_id, name)).fetchone()
    return cdb.by_id.get(row[0]) if row else None


def info_for(cdb, card, partner=None):
    """analyze_commander's info without EDHREC: the mechanics and typal reads come from the commanders' own text."""
    ci = set(card["color_identity"] or "") | set((partner or {}).get("color_identity") or "")
    text = " ".join([card["oracle_text"] or "", (partner or {}).get("oracle_text") or ""])
    mechanics = [m for m, (pat, _) in builder.MECHANICS.items() if re.search(pat, text, re.I)]
    for t in builder.text_tribes(cdb, text.replace(card["name"], "")):
        mechanics.insert(0, "tribal:" + t)
    names = [card["front_name"] or card["name"]] + ([partner["front_name"] or partner["name"]] if partner else [])
    return {"card": card, "partner": partner, "names": names, "color_identity": "".join(c for c in WUBRG if c in ci),
            "mechanics": mechanics, "tribe": None, "themes": [],
            "commander_cmc": max(card["cmc"] or 0, (partner or {}).get("cmc") or 0)}


def load(cdb, con, era="modern_2023_plus"):
    """One era's standard WotC precons, oldest first (ties by deck id), each {"deck_id", "name", "release_date",
    "info", "deck"}; deck entries {name, qty, slot ("land" for a land front face, else "synergy"), card} in name
    order, so a deck's library positions never move between runs."""
    first, last = ERAS[era]
    out = []
    for p in con.execute("SELECT * FROM precons ORDER BY release_date, deck_id").fetchall():
        if not rules._standard(p) or not first <= int(p["release_date"][:4]) <= last:
            continue
        names = json.loads(p["commanders"] or "[]")
        cmdrs = [_commander(cdb, con, p["deck_id"], n) for n in names[:2]]
        if not cmdrs or not cmdrs[0]:
            continue
        deck = []
        for r in con.execute("SELECT qty, oracle_id FROM precon_cards WHERE deck_id=? AND board='main' ORDER BY name",
                             (p["deck_id"],)):
            card = cdb.by_id.get(r["oracle_id"])
            if not card:
                continue
            land = "Land" in (card["type_line"] or "").split("//")[0]
            deck.append({"name": card["name"], "qty": r["qty"], "slot": "land" if land else "synergy", "card": card})
        out.append({"deck_id": p["deck_id"], "name": p["name"], "release_date": p["release_date"],
                    "info": info_for(cdb, cmdrs[0], cmdrs[1] if len(cmdrs) > 1 else None), "deck": deck})
    return out


def _flies_or_reaches(card):
    """Flying or reach on the front face's own keyword line ("Flying, vigilance": every comma part a short keyword),
    not a keyword it gives others (Scryfall's keyword list mixes those in) or one only its back face has (Delver of
    Secrets)."""
    front = (card.get("oracle_text") or "").split("\n//\n")[0]
    for ln in front.lower().split("\n"):
        parts = [p.strip() for p in ln.rstrip(".").split(",")]
        if any(p in ("flying", "reach") for p in parts) and all(len(p.split()) <= 3 for p in parts):
            return True
    return False


def blockers(decks):
    """The opponents' creature table (spec s.9): one row per creature copy in the decks' main boards, in deck and
    entry order: [power, toughness, 1 if it flies or has reach else 0, mana value]. Front faces with printed numbers
    only (a "*" or X creature's size isn't on the card; a 0-toughness copy creature would die on entry)."""
    rows = []
    for d in decks:
        for e in d["deck"]:
            c = e["card"]
            if "Creature" not in (c["type_line"] or "").split("//")[0]:
                continue
            try:
                p, t = int(c["power"]), int(c["toughness"])
            except (TypeError, ValueError):
                continue
            if t < 1:
                continue
            rows += [[p, t, int(_flies_or_reaches(c)), int(c["cmc"] or 0)]] * (e.get("qty") or 1)
    return rows


NONCREATURE_TAGS = {"artifact-removal", "enchantment-removal"}


def noncreature_removal_share(cdb, decks):
    """Of the copies of WotC's removal (primary role removal, counted like the rules), the share Tagger tags as able
    to hit an artifact or an enchantment: the opponents aim that share at my best noncreature engine (spec s.9)."""
    total = nc = 0
    for d in decks:
        for e in d["deck"]:
            c = e["card"]
            if e["slot"] == "land" or rules.primary(cdb, c) != "removal":
                continue
            q = e.get("qty") or 1
            total += q
            if cdb.tags.get(c["oracle_id"], set()) & NONCREATURE_TAGS:
                nc += q
    return round(nc / total, 4) if total else 0.0


_PODS = {}


def pods(cdb, con=None, era="modern_2023_plus"):
    """load()'s decks with each one compiled for the simulator ("lib": the 99 library positions, "cmdrs"), once per
    card DB and era (about a second); the playtest's opponents (spec s.9, 2026-10-20). Opens the DB itself when no
    connection is given."""
    key = (id(cdb), era)
    if key not in _PODS:
        from . import db, simcards
        own = con is None
        if own:
            con = db.connect()
        try:
            decks = load(cdb, con, era)
        finally:
            if own:
                con.close()
        for d in decks:
            d["lib"], d["cmdrs"] = simcards.compile_deck(cdb, d["deck"], d["info"])
        _PODS.clear()
        _PODS[key] = decks
    return _PODS[key]


def sample_pod(decks, exclude_commander, rng, n=3):
    """n distinct decks drawn with rng (a seeded random.Random: the same seed gives the same pod), never one led by
    the excluded commander (a name or names: a deck is out when any of its commanders' names matches, front name or
    full name)."""
    names = {exclude_commander} if isinstance(exclude_commander, str) else set(exclude_commander or ())
    pool = []
    for d in decks:
        info = d["info"]
        own = set(info["names"]) | {c["name"] for c in (info["card"], info.get("partner")) if c}
        if not own & names:
            pool.append(d)
    return rng.sample(pool, n)
