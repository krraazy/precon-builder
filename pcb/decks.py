"""Decks built by hand: data/user/decks/<id>.json, and the page the deck screen draws.

The player decides everything: which cards, how many, what they are tagged. Nothing here picks, suggests or scores a
card. The code only looks cards up, counts (cards, mana values, types, colors, price) and says what breaks the
format's own rules (100 cards, one of each, the commander's colors, legal cards). Whether a deck is any good is the
audit's business (pcb/audit), which the player runs when they want it.
"""
import os
import re
import time

from . import net, odds, printings, roles
from .audit import imports, names, primer, store
from .net import DATA

ROOT = os.path.join(DATA, "user", "decks")
REQUIRED = ("id", "name", "commanders", "cards", "updated")
MAX_CARDS = 400  # different cards in one deck: room for a maybe pile, not for a collection
MAX_TAGS, MAX_TAG_LEN, MAX_NAME_LEN = 12, 30, 80
MAX_PINS, MAX_PIN_LEN = 12, 400  # notes pinned from Game Logs
MAX_STEPS = 20  # changes that can be undone, kept with the deck
KEPT = ("name", "commanders", "cards", "maybe", "unread", "printings")  # what a change can touch, and Undo puts back
BOARDS = ("deck", "maybe")  # the deck itself, and the Considering pile beside it (never counted, never audited)
CURVE_KINDS = ("Creature", "Instant", "Sorcery", "Artifact", "Enchantment")  # the rest of a curve bar is "Other"
COLORS = "WUBRG"
TYPES = ("Creature", "Planeswalker", "Battle", "Instant", "Sorcery", "Artifact", "Enchantment", "Land", "Other")
ANY_NUMBER = re.compile(r"a deck can have (any number of|up to (\w+)) cards named", re.I)
UP_TO = {"seven": 7, "nine": 9}


def Store(root=ROOT):
    return store.Store(root, REQUIRED, "deck")


# ------------------------------------------------------------------------------------------ changes
def _text(value, limit, what):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("%s can't be empty." % what)
    return re.sub(r"\s+", " ", value).strip()[:limit]


def clean_tags(tags):
    """The player's own words, as typed: trimmed, no doubles (case aside), at most MAX_TAGS."""
    if not isinstance(tags, list):
        raise ValueError("Tags must be a list.")
    out = []
    for t in tags:
        t = re.sub(r"\s+", " ", t).strip()[:MAX_TAG_LEN] if isinstance(t, str) else ""
        if t and t.lower() not in [x.lower() for x in out]:
            out.append(t)
    return out[:MAX_TAGS]


def _qty(value):
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 99:
        raise ValueError("A count is a whole number from 0 to 99.")
    return value


def _card(cdb, name):
    card = names.lookup(cdb, name) if isinstance(name, str) else None
    if not card:
        close = names.suggest(cdb, name) if isinstance(name, str) else []
        raise ValueError("I don't know a card called %s.%s" % (name, " Did you mean %s?" % " or ".join(close) if close else ""))
    return card


def _board(state, board="deck"):
    if board not in BOARDS:
        raise ValueError("A card is in the deck or in the Considering pile.")
    return state["cards"] if board == "deck" else state.setdefault("maybe", [])


def _row(state, name, board="deck"):
    for row in _board(state, board):
        if row["name"].lower() == (name or "").lower():
            return row
    return None


def _where(state, name):
    """The pile a card is in: (board, row), or (None, None)."""
    for board in BOARDS:
        row = _row(state, name, board)
        if row:
            return board, row
    return None, None


def _leads(state, card):
    return card["name"] in state["commanders"]


def add(cdb, state, name, qty=1, tags=None, board="deck"):
    """Put a card in the deck (or the Considering pile), or more copies of one that is there. The commander isn't
    added to its own deck, and a card is in one pile at a time."""
    card, qty = _card(cdb, name), _qty(qty) or 1
    rows = _board(state, board)
    if _leads(state, card):
        raise ValueError("%s is already the commander." % card["name"])
    if board == "maybe" and _row(state, card["name"]):
        raise ValueError("%s is already in the deck." % card["name"])
    if board == "deck" and _row(state, card["name"], "maybe"):
        return move(state, card["name"], "deck")  # the card they were considering goes in
    row = _row(state, card["name"], board)
    if row:
        row["qty"] = min(99, row["qty"] + qty)
    else:
        if len(state["cards"]) + len(state.get("maybe") or []) >= MAX_CARDS:
            raise ValueError("That's more different cards than one deck can hold here (%d)." % MAX_CARDS)
        row = {"name": card["name"], "qty": qty, "tags": []}
        rows.append(row)
    if tags is not None:
        row["tags"] = clean_tags(tags)
    return state


def set_qty(state, name, qty):
    board, row = _where(state, name)
    if not row:
        raise ValueError("%s isn't in the deck." % name)
    if _qty(qty) == 0:
        _board(state, board).remove(row)
    else:
        row["qty"] = qty
    return state


def remove(state, name):
    return set_qty(state, name, 0)


def move(state, name, to):
    """A card goes from the deck to the Considering pile or back, with its copies and its tags."""
    board, row = _where(state, name)
    if not row:
        raise ValueError("%s isn't in the deck." % name)
    rows = _board(state, to)
    if board != to:
        _board(state, board).remove(row)
        rows.append(row)
    return state


def set_tags(state, name, tags):
    row = _where(state, name)[1]
    if not row:
        raise ValueError("%s isn't in the deck." % name)
    row["tags"] = clean_tags(tags)
    return state


def set_printing(cdb, state, name, chosen=None):
    """The art the player picked for a card of this deck (a printing: set and collector number), or None for the
    usual art again."""
    card = _card(cdb, name)
    if not _leads(state, card) and not _where(state, card["name"])[1]:
        raise ValueError("%s isn't in the deck." % card["name"])
    picks = state.setdefault("printings", {})
    if chosen is None:
        picks.pop(card["name"], None)
        return state
    p = printings.make(chosen.get("set"), chosen.get("number")) if isinstance(chosen, dict) else None
    if not p:
        raise ValueError("That isn't a printing: it takes a set code and a collector number.")
    picks[card["name"]] = p
    return state


# ------------------------------------------------------------------------------------------ undo
def snapshot(state):
    """What a change may touch, copied: taken before the change, kept when it changed something."""
    return {k: [dict(r) if isinstance(r, dict) else r for r in state[k]] if isinstance(state.get(k), list)
            else dict(state[k]) if isinstance(state.get(k), dict) else state.get(k) for k in KEPT}


def remember(state, before):
    """Call after a change, with the snapshot from before it: the change can now be undone, and there is nothing
    left to redo."""
    if before != snapshot(state):
        state["past"] = ((state.get("past") or []) + [before])[-MAX_STEPS:]
        state["future"] = []
    return state


def _step(state, back):
    took, gave = ("past", "future") if back else ("future", "past")
    if not state.get(took):
        raise ValueError("There is nothing to %s." % ("undo" if back else "redo"))
    now = snapshot(state)
    state.update(state[took].pop())
    state[gave] = ((state.get(gave) or []) + [now])[-MAX_STEPS:]
    return state


def undo(state):
    return _step(state, True)


def redo(state):
    return _step(state, False)


def pin(state, text, source="Game Logs"):
    """A note the player pinned from another screen (Game Logs > By deck), kept with the deck for the builder's side
    panel. The player asked for each one; nothing pins by itself, and a pin never changes a card."""
    text = _text(text, MAX_PIN_LEN, "A pinned note")
    pins = [p for p in state.get("pins") or [] if p["text"] != text]
    pins.append({"id": "p%d" % (max([int(p["id"][1:]) for p in state.get("pins") or []] or [0]) + 1), "text": text,
                 "source": _text(source, 40, "A pinned note's source"), "at": time.time()})
    state["pins"] = pins[-MAX_PINS:]
    return state


def unpin(state, pin_id):
    state["pins"] = [p for p in state.get("pins") or [] if p["id"] != pin_id]
    return state


def rename(state, name):
    state["name"] = _text(name, MAX_NAME_LEN, "A deck's name")
    return state


def set_commanders(cdb, state, wanted):
    """None, one, or two that may lead together. A new commander leaves the 99; the old one isn't kept."""
    if not isinstance(wanted, list) or len(wanted) > 2:
        raise ValueError("A deck has one commander, or two that can pair.")
    cards = [_card(cdb, n) for n in wanted]
    for c in cards:
        if not c["can_be_commander"]:
            raise ValueError("%s can't be a commander." % c["name"])
    if len(cards) == 2 and (cards[0]["oracle_id"] == cards[1]["oracle_id"] or not names.can_pair(cards[0], cards[1])):
        raise ValueError("%s and %s can't lead a deck together." % (cards[0]["name"], cards[1]["name"]))
    state["commanders"] = [c["name"] for c in cards]
    state["cards"] = [r for r in state["cards"] if r["name"] not in state["commanders"]]
    state["maybe"] = [r for r in state.get("maybe") or [] if r["name"] not in state["commanders"]]
    return state


def _loose(cdb, text):
    """A list with no commander in it: every line that names a card, the rest handed back."""
    deck = names.Deck([], [], [])
    for line in (ln.strip().lstrip("-•").strip() for ln in text.splitlines()):
        m = names.QTY.match(line)
        qty, rest = (int(m.group(1)), m.group(2)) if m else (1, line)
        card = names.lookup(cdb, rest)
        if not card and names.lookup(cdb, names._clean(rest)):
            card = names.lookup(cdb, names._clean(rest))
            if names.printing(rest):
                deck.printings.setdefault(card["oracle_id"], names.printing(rest))
        if card:
            deck.entries.append(names.Entry(card, qty, rest))
        elif m:
            deck.unresolved.append(names.Unresolved(line, qty, names.suggest(cdb, rest)))
    return deck


def read(cdb, text, commanders=(), lead=True):
    """A pasted list, CSV export or Archidekt link -> (its name or None, names.Deck). A list that names no commander
    is fine here: a deck in progress may not have one yet."""
    title, text = imports.read(text)
    if not lead:
        return title, _loose(cdb, text)
    try:
        return title, names.read(cdb, text, commanders)
    except names.NoCommander:
        return title, _loose(cdb, text)


def printing(state, name):
    """The printing the player's list named for this card (its art is shown and exported), or None."""
    p = (state.get("printings") or {}).get(name)
    return printings.make(p.get("set"), p.get("number")) if isinstance(p, dict) else None


def _keep_printings(state, deck):
    """Each card keeps the printing its newest list named. Cards no longer in the deck lose theirs."""
    named = {c["oracle_id"]: c["name"] for c in deck.commanders + [e.card for e in deck.entries + deck.beside]}
    chosen = dict(state.get("printings") or {})
    chosen.update((named[oid], p) for oid, p in deck.printings.items() if oid in named)
    here = set(state["commanders"]) | {r["name"] for r in state["cards"] + (state.get("maybe") or [])}
    state["printings"] = {n: p for n, p in chosen.items() if n in here}


def merge(cdb, state, deck):
    """Add a read list to the deck. Lines that weren't read are kept, so the player can fix them."""
    for board, entries in (("deck", deck.entries), ("maybe", deck.beside)):
        for e in entries:
            # A card is in one pile: what the deck already runs isn't also set beside it, and the other way round.
            if not _leads(state, e.card) and _where(state, e.card["name"])[0] in (None, board):
                add(cdb, state, e.card["name"], max(1, min(99, e.qty)), board=board)
    _keep_printings(state, deck)
    known = {u["line"] for u in state.setdefault("unread", [])}
    state["unread"] += [{"line": u.line[:120], "suggestions": list(u.suggestions)[:3]} for u in deck.unresolved
                        if u.line[:120] not in known][:60 - len(known)]
    return state


def new(cdb, name=None, commanders=(), text=None):
    state = {"name": "", "commanders": [], "cards": [], "maybe": [], "unread": []}
    title = None
    if text and text.strip():
        title, deck = read(cdb, text, [c for c in commanders if c])
        state["commanders"] = [c["name"] for c in deck.commanders]
        merge(cdb, state, deck)
    elif commanders:
        set_commanders(cdb, state, [c for c in commanders if c])
    state["name"] = _text(name or title or (state["commanders"][0] if state["commanders"] else "Untitled deck"),
                          MAX_NAME_LEN, "A deck's name")
    return state


def settle(cdb, state, line, name=None):
    """An unread line: name the card it meant (it goes in), or drop the line."""
    rows = state.get("unread") or []
    hit = next((u for u in rows if u["line"] == line), None)
    if not hit:
        raise ValueError("That line is already gone.")
    if name:
        m = names.QTY.match(line)
        add(cdb, state, name, min(99, int(m.group(1))) if m else 1)
        if names.printing(line):  # the line's printing goes with the card the player says it meant
            state.setdefault("printings", {})[_card(cdb, name)["name"]] = names.printing(line)
    rows.remove(hit)
    return state


# ------------------------------------------------------------------------------------------ the page
def _limit(card):
    """How many copies the rules allow: any number of a basic land, or what the card itself says."""
    if "Basic" in (card.get("type_line") or "").split("—")[0]:
        return None
    m = ANY_NUMBER.search(card.get("oracle_text") or "")
    if m:
        return UP_TO.get((m.group(2) or "").lower()) if m.group(2) else None
    return 1


def _face(card, art=None):
    """One card as the builder shows it. art: printings.picked(), the printings the player's lists named."""
    pt = "%s/%s" % (card["power"], card["toughness"]) if card.get("power") not in (None, "") else None
    pick = (art or {}).get(card["name"]) or {}
    return {"name": card["name"], "mana_cost": card.get("mana_cost") or "", "mv": int(card.get("cmc") or 0),
            "type_line": card.get("type_line") or "", "type": roles.primary_type(card),
            "ci": card.get("color_identity") or "", "image": pick.get("image") or card.get("image"),
            "artist": pick.get("artist") if pick.get("image") else card.get("artist"),
            "oracle_text": card.get("oracle_text") or "", "price": card.get("price_usd"), "pt": pt,
            "scryfall_uri": card.get("scryfall_uri"), "can_lead": bool(card.get("can_be_commander"))}


def _kind(card):
    kind = roles.primary_type(card)
    return kind if kind in CURVE_KINDS else "Other"


def _missing(name):
    return {"name": name, "mana_cost": "", "mv": 0, "type_line": "", "type": "Other", "ci": "", "image": None, "artist": None,
            "oracle_text": "", "price": None, "pt": None, "scryfall_uri": None, "can_lead": False}


def _plural(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


def _listed(items, n=4):
    return ", ".join(items[:n]) + (" and %d more" % (len(items) - n) if len(items) > n else "")


def _sources(card):
    made = card.get("produced_mana") or []
    return [c for c in COLORS if c in made]


def chosen(cdb, state, lead_only=False):
    """[(card, printing)] for every card in the deck whose list named a printing: what printings.images looks up."""
    out = []
    for name in list(state["commanders"]) + ([] if lead_only else [r["name"] for r in state["cards"] + (state.get("maybe") or [])]):
        p, card = printing(state, name), names.lookup(cdb, name)
        if p and card:
            out.append((card, p))
    return out


def page(cdb, state, art=None):
    """Everything the deck screen shows. Counted here so the screen counts nothing. `art`: {card name: image} for the
    printings the player's lists named (printings.images); every other card shows its usual art."""
    leads = [names.lookup(cdb, n) for n in state["commanders"]]
    leads = [c for c in leads if c]
    identity = "".join(c for c in COLORS if any(c in (x.get("color_identity") or "") for x in leads))
    cards, total, price, priced = [], sum(1 for _ in leads), 0.0, True
    curve, types = [0] * 8, {t: 0 for t in TYPES}
    kinds = [{k: 0 for k in CURVE_KINDS + ("Other",)} for _ in range(8)]
    values = []  # every nonland card's mana value, one per copy
    pips, sources = {c: 0 for c in COLORS}, {c: 0 for c in COLORS}
    mv_sum = mv_n = 0
    off, many, banned, unknown = [], [], [], []
    for c in leads:
        price += c.get("price_usd") or 0
        types[roles.primary_type(c)] += 1
        curve[min(7, int(c.get("cmc") or 0))] += 1
        kinds[min(7, int(c.get("cmc") or 0))][_kind(c)] += 1
        values.append(c.get("cmc") or 0)
        mv_sum, mv_n = mv_sum + (c.get("cmc") or 0), mv_n + 1
        for col in COLORS:
            pips[col] += (c.get("mana_cost") or "").count(col)
        if not primer.legal(c):
            banned.append(c["name"])
    for row in state["cards"]:
        c = names.lookup(cdb, row["name"])
        qty = row["qty"]
        total += qty
        if not c:
            unknown.append(row["name"])
            cards.append(dict(_missing(row["name"]), qty=qty, tags=row.get("tags") or [], flags=["unknown"]))
            continue
        flags = []
        kind = roles.primary_type(c)
        types[kind] += qty
        for col in _sources(c):
            sources[col] += qty
        if kind != "Land":
            curve[min(7, int(c.get("cmc") or 0))] += qty
            kinds[min(7, int(c.get("cmc") or 0))][_kind(c)] += qty
            values += [c.get("cmc") or 0] * qty
            mv_sum, mv_n = mv_sum + (c.get("cmc") or 0) * qty, mv_n + qty
        for col in COLORS:
            pips[col] += (c.get("mana_cost") or "").count(col) * qty
        if c.get("price_usd") is None:
            priced = priced and kind == "Land" and "Basic" in c["type_line"]
        price += (c.get("price_usd") or 0) * qty
        if leads and any(col not in identity for col in (c.get("color_identity") or "")):
            off.append(c["name"])
            flags.append("colors")
        limit = _limit(c)
        if limit is not None and qty > limit:
            many.append(c["name"])
            flags.append("copies")
        if not primer.legal(c):
            banned.append(c["name"])
            flags.append("banned")
        cards.append(dict(_face(c, art), qty=qty, tags=row.get("tags") or [], flags=flags))
    notes = []
    if not leads:
        notes.append({"key": "commander", "text": "No commander yet. Pick one and the deck's colors are checked."})
    if total != 100:
        notes.append({"key": "count", "text": "%s. A Commander deck is exactly 100 with the commander%s."
                      % (_plural(total, "card"), ": %d to %s" % (abs(100 - total), "add" if total < 100 else "cut"))})
    if off:
        notes.append({"key": "colors", "text": "Outside the commander's colors: %s." % _listed(off)})
    if many:
        notes.append({"key": "copies", "text": "More than one copy: %s." % _listed(many)})
    if banned:
        notes.append({"key": "banned", "text": "Not legal in Commander: %s." % _listed(banned)})
    if unknown:
        notes.append({"key": "unknown", "text": "Not in the card list any more: %s." % _listed(unknown)})
    beside = []
    for row in state.get("maybe") or []:
        c = names.lookup(cdb, row["name"])
        beside.append(dict(_face(c, art) if c else _missing(row["name"]), qty=row["qty"], tags=row.get("tags") or [],
                           flags=[] if c else ["unknown"]))
    tags = sorted({t for r in state["cards"] + (state.get("maybe") or []) for t in r.get("tags") or []}, key=str.lower)
    values.sort()
    library = total - len(leads)
    return {
        "id": state["id"], "name": state["name"], "updated": state["updated"],
        "commanders": [_face(c, art) for c in leads], "colors": identity, "cards": cards, "considering": beside,
        "printings": {n: p for n, p in (state.get("printings") or {}).items() if printing(state, n)},
        "tags": tags, "can_undo": bool(state.get("past")), "can_redo": bool(state.get("future")),
        "stats": {"cards": total, "price": round(price, 2), "priced": priced,
                  "avg_mv": round(mv_sum / mv_n, 2) if mv_n else None,
                  "curve": [{"mv": i, "count": n} for i, n in enumerate(curve)],
                  "curve_kinds": [dict(kinds[i], mv=i) for i in range(8)],
                  "lands": types["Land"], "nonlands": len(values),
                  "median_mv": values[len(values) // 2] if values else None,
                  "total_mv": int(sum(values)),
                  "odds": odds.lands(types["Land"], library),
                  "types": [{"type": t, "count": types[t]} for t in TYPES if types[t]],
                  "colors": [{"color": c, "pips": pips[c], "sources": sources[c]} for c in COLORS
                             if pips[c] or (sources[c] and c in (identity or COLORS))]},
        "notes": notes, "unread": state.get("unread") or [], "decklist": decklist(state),
        "pins": state.get("pins") or [],
    }


def decklist(state):
    """The deck as text every site reads, and the audit too. A card whose list named a printing is written with it
    ("1 Sol Ring (C21) 263"), so Moxfield, Archidekt and the audit show the same art."""
    def line(qty, name):
        return "%d %s%s" % (qty, name, printings.written(printing(state, name)))
    rows = [line(r["qty"], r["name"]) for r in state["cards"]]
    lead = ["Commander"] + [line(1, n) for n in state["commanders"]] + ["", "Deck"] if state["commanders"] else []
    return "\n".join(lead + rows)


def summary(cdb, state, art=None):
    """One deck in My Decks: its tile shows the commander's art (the printing the player's list named, when it did),
    the name, the commander, colors and card count."""
    lead = [names.lookup(cdb, n) for n in state["commanders"]]
    lead = [c for c in lead if c]
    face = _face(lead[0], art) if lead else {}
    image = face.get("image")
    return {"id": state["id"], "name": state["name"], "updated": state["updated"],
            "created": state.get("created") or state["updated"],
            "commanders": [c["name"] for c in lead], "image": image, "art": net.art_image(image), "artist": face.get("artist"),
            "colors": "".join(c for c in COLORS if any(c in (x.get("color_identity") or "") for x in lead)),
            "cards": len(lead) + sum(r["qty"] for r in state["cards"])}
