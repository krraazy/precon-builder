"""The pre-build questionnaire: what the player wants from THIS deck. Every answer is optional and starts blank.

Code enforces the hard parts for free (never-cards leave the pool, pet cards go in); Claude gets the rest as text.
A blank brief changes nothing, so Level 0 and every cached prompt stay as they were.
"""
from . import curate, designer

DRAWS = {"ability": "its ability", "art": "its art or vibe", "lore": "its character or lore"}
STYLES = {"wide": "go wide", "big": "big threats", "grind": "grind for value", "combo": "combo-ish"}
INTERACTION = {"removal": "removal", "counters": "counterspells", "wipes": "board wipes", "politics": "politics"}
MAX_TEXT, MAX_NAME, MAX_PETS, MAX_NEVER = 300, 150, 10, 20


def _text(v, n):
    return " ".join(v.split())[:n] if isinstance(v, str) else ""


def _names(v, n):
    out = []
    for x in v if isinstance(v, list) else []:
        x = _text(x, MAX_NAME)
        if x and x not in out:
            out.append(x)
    return out[:n]


def normalize(raw):
    raw = raw if isinstance(raw, dict) else {}
    inter = raw.get("interaction") if isinstance(raw.get("interaction"), list) else []
    return {"draws": raw.get("draws") if raw.get("draws") in DRAWS else "",
            "style": raw.get("style") if raw.get("style") in STYLES else "",
            "interaction": [k for k in INTERACTION if k in inter],
            "want": _text(raw.get("want"), MAX_TEXT), "avoid": _text(raw.get("avoid"), MAX_TEXT),
            "pets": _names(raw.get("pets"), MAX_PETS), "never": _names(raw.get("never"), MAX_NEVER)}


def is_empty(b):
    return not any(normalize(b).values())


def lines(b, with_draws=False):
    b = normalize(b)
    out = []
    if with_draws and b["draws"]:
        out.append("Drawn to %s." % DRAWS[b["draws"]])
    if b["style"]:
        out.append("Play style: %s." % STYLES[b["style"]])
    if b["interaction"]:
        out.append("Likes to interact with: %s." % ", ".join(INTERACTION[k] for k in b["interaction"]))
    if b["want"]:
        out.append("Wants: %s" % b["want"])
    if b["avoid"]:
        out.append("Avoid: %s" % b["avoid"])
    if b["pets"]:
        out.append("Pet cards (they stay in the deck): %s." % ", ".join(b["pets"]))
    if b["never"]:
        out.append("Never play: %s." % ", ".join(b["never"]))
    return out


def never_names(cdb, b):
    names, notes = set(), []
    for n in normalize(b)["never"]:
        card = designer._lookup(cdb, n)
        if card:
            names.add(card["name"])
        else:
            notes.append("Never-play card “%s” isn't a card name I know; ignored." % n)
    return names, notes


def force_pets(cdb, info, deck, pool, b, bracket, max_price):
    """Put each legal pet card in the deck, replacing the weakest theme slot. Returns (deck, notes)."""
    return force_cards(cdb, info, deck, pool, [{"name": n, "label": "pet card",
                                                "why": "Your pet card, from the questionnaire."}
                                               for n in normalize(b)["pets"]], bracket, max_price)


def force_cards(cdb, info, deck, pool, picks, bracket, max_price):
    """Put each legal card of picks ({name, label, why}) in the deck, replacing the weakest theme slot, and mark it
    pet: nothing later cuts it (curation, the reopen, revisions, the rule checks). A card already in the deck is
    only marked. Returns (deck, notes)."""
    deck = [dict(d) for d in deck]
    by_pool = {e["name"]: e for e in pool}
    notes = []
    for p in picks:
        what = p["label"][:1].upper() + p["label"][1:]
        card = designer._lookup(cdb, p["name"])
        if card is None:
            notes.append("%s “%s” isn't a card name I know; skipped." % (what, p["name"]))
            continue
        if card["name"] in {d["name"] for d in deck}:
            d = next(d for d in deck if d["name"] == card["name"])
            if not d.get("pet") and p["label"] != "pet card":  # a pet already in the deck keeps its own reason
                d.update(label=p["label"], why=p["why"], tag="pick")
            d["pet"] = True
            continue
        reason = designer.why_not(cdb, card, info, bracket, max_price, deck)
        if reason:
            notes.append("%s %s can't go in: %s." % (what, card["name"], reason))
            continue
        cut_ok = designer.cuttable(cdb, deck)
        victims = [i for i, d in enumerate(deck) if d["name"] in cut_ok]
        if not victims:
            notes.append("%s %s: no theme slot left to swap out." % (what, card["name"]))
            continue
        i = min(victims, key=lambda k: deck[k]["score"])
        e = by_pool.get(card["name"]) or {}
        new = {"name": card["name"], "qty": 1, "slot": "synergy", "card": card,
               "score": round(e.get("score", 0.0), 2), "why": p["why"],
               "tag": "pick", "label": p["label"], "replaced": deck[i]["name"], "pet": True}
        new.update({k: e[k] for k in curate.DESIGN_KEYS if k in e})
        deck[i] = new
    return deck, notes
