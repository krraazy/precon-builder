"""The design brief: what the player reads and edits before Design mode picks any card (2026-10-15).

main_plan    one sentence. The common WotC shape: the commander's engine makes a resource, 1-3 converters turn it
             into a win, 2-4 amplifiers make more of it.
twists       0-2 alternate wins tied to the commander's story that reuse main-plan pieces, each {how, story, reuses,
             cards}. Zero is fine: about a quarter of WotC precons have none.
big_moments  2-3 cards for the memorable turns, each {card, why}.
anchors      flavor anchors: cards that tie the deck to the story (plane, allies, enemies, relics), each {card, lore}.

Identity call 1 writes one per direction; code takes the chosen direction's after grading. The player's edits are
cleaned in code (real cards only, caps). The cards it names go in the deck like pet cards, and the scoring, curation
and reopen prompts see the brief. Not a score of anything: the player judges the deck.
"""
from . import designer, directions

MAX_TWISTS, MAX_TWIST_CARDS, MAX_MOMENTS, MAX_ANCHORS = 2, 3, 3, 5
MAX_TEXT = 400
LABELS = ("card-data", "model-recall", "interpretation", "player")


def empty():
    return {"main_plan": "", "twists": [], "big_moments": [], "anchors": []}


def _text(v):
    return " ".join(v.split())[:MAX_TEXT] if isinstance(v, str) else ""


def _claim(v):
    """A labelled claim; plain text (the player's edit) is labelled "player"."""
    if isinstance(v, dict):
        label = v.get("label") if v.get("label") in LABELS else "player"
        return {"claim": _text(v.get("claim")), "label": label}
    return {"claim": _text(v), "label": "player"}


def _list(v):
    return v if isinstance(v, list) else []


def _exact(cdb, name):
    """A card whose full or front-face name is exactly name (a lookup also accepts "Front // anything")."""
    c = designer._lookup(cdb, name)
    low = name.lower()
    return bool(c) and low in {c["name"].lower(), c["name"].split(" // ")[0].lower(), (c.get("front_name") or "").lower()}


def _rejoin(pieces, cdb, whole=False):
    """Card names from pieces split on commas: the longest run of pieces that is exactly a card's name is one name
    ("Drana", "Liberator of Malakir" -> "Drana, Liberator of Malakir"). whole (a list, one name per entry): an entry
    that is a card by itself stays one card. Without cdb, the pieces as they are."""
    pieces = [_text(x) for x in pieces if _text(x)]
    if cdb is None:
        return pieces
    out, i = [], 0
    while i < len(pieces):
        if whole and designer._lookup(cdb, pieces[i]):
            out.append(pieces[i])
            i += 1
            continue
        for j in range(len(pieces), i + 1, -1):
            if _exact(cdb, ", ".join(pieces[i:j])):
                out.append(", ".join(pieces[i:j]))
                i = j
                break
        else:
            out.append(pieces[i])  # a card on its own, or card() notes it
            i += 1
    return out


def normalize(raw, cdb=None):
    """(brief, notes): text trimmed, caps applied, each card looked up (with cdb) and named exactly as the card
    database names it; unknown cards are dropped and noted, a repeated card is kept once."""
    raw = raw if isinstance(raw, dict) else {}
    notes, seen = [], set()

    def card(name, where):
        name = _text(name)
        if not name:
            return None
        if cdb is None:
            return name
        c = designer._lookup(cdb, name)
        if c is None:
            notes.append("%s “%s” isn't a card name I know; dropped." % (where, name))
            return None
        return c["name"]

    def entry(x, where, text_key):
        """A {card, text_key} entry; a bare card name (a hand-edited brief) is accepted, anything else is noted."""
        if isinstance(x, str):
            x = {"card": x}
        if not isinstance(x, dict):
            notes.append("%s %r isn't a card entry; dropped." % (where, x))
            return None, None
        return card(x.get("card"), where), x.get(text_key)

    out = empty()
    out["main_plan"] = _text(raw.get("main_plan"))
    for t in _list(raw.get("twists")):
        if not isinstance(t, dict) or not _text(t.get("how")):
            if t:
                notes.append("A twist with no “how” (how it wins) was dropped.")
            continue
        if len(out["twists"]) == MAX_TWISTS:
            notes.append("Only %d twists are kept; “%s” was dropped." % (MAX_TWISTS, _text(t.get("how"))))
            continue
        cards = t.get("cards")
        whole = not isinstance(cards, str)
        cards = cards.split(",") if isinstance(cards, str) else [x for x in _list(cards) if isinstance(x, str)]
        names = [card(n, "Twist card") for n in _rejoin(cards, cdb, whole)]
        names = [n for n in names if n][:MAX_TWIST_CARDS]  # the cap counts real cards
        out["twists"].append({"how": _text(t.get("how")), "story": _claim(t.get("story")),
                              "reuses": [_text(x) for x in _list(t.get("reuses")) if _text(x)],
                              "cards": list(dict.fromkeys(n for n in names if n))})
    for m in _list(raw.get("big_moments")):
        n, why = entry(m, "Big moment", "why")
        if n and n not in seen and len(out["big_moments"]) < MAX_MOMENTS:
            seen.add(n)
            out["big_moments"].append({"card": n, "why": _text(why)})
    seen = set()
    for a in _list(raw.get("anchors")):
        n, lore = entry(a, "Flavor anchor", "lore")
        if n and n not in seen and len(out["anchors"]) < MAX_ANCHORS:
            seen.add(n)
            out["anchors"].append({"card": n, "lore": _claim(lore)})
    return out, notes


def from_identity(brief):
    """The chosen direction's brief from call 1, cleaned (no card lookup: drop_unknown_cards already ran)."""
    d = directions.chosen((brief or {}).get("directions") or {})
    return normalize({k: d.get(k) for k in empty()})[0]


def picks(b):
    """The cards the brief puts in the deck, once each: [{"name", "label", "why"}]."""
    out, seen = [], set()

    def add(name, label, why):
        if name and name not in seen:
            seen.add(name)
            out.append({"name": name, "label": label, "why": why})
    for m in b.get("big_moments") or []:
        add(m["card"], "big moment", "Big moment: " + (m["why"] or "a memorable turn"))
    for t in b.get("twists") or []:
        for n in t["cards"]:
            add(n, "twist", "Twist: " + t["how"])
    for a in b.get("anchors") or []:
        add(a["card"], "flavor anchor", "Flavor anchor: " + (a["lore"]["claim"] or "ties the deck to the story"))
    return out


def lines(b):
    """Prompt lines for the scorer, the curator and the reopen. None for an empty brief."""
    if not b or b == empty():
        return []
    out = ["Main plan: " + (b["main_plan"] or "-")]
    if b["twists"]:
        out += ["Twist (an alternate win that reuses main-plan pieces): %s Story: %s%s%s" % (
            t["how"], t["story"]["claim"] or "-", " Reuses: %s." % ", ".join(t["reuses"]) if t["reuses"] else "",
            " Cards: %s." % ", ".join(t["cards"]) if t["cards"] else "") for t in b["twists"]]
    else:
        out.append("No twist: the main plan is the only way to win.")
    out += ["Big moment: %s (%s)" % (m["card"], m["why"] or "-") for m in b["big_moments"]]
    out += ["Flavor anchor: %s (%s [%s])" % (a["card"], a["lore"]["claim"] or "-", a["lore"]["label"])
            for a in b["anchors"]]
    return out
