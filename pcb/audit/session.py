"""One saved audit and what the player does to it. State is plain JSON (pcb/audit/store.py); the audit itself is always
worked out again from the cards."""
from .. import audit as audits
from .. import printings
from . import fixes, names, page, primer, signoff, tags

KEEP_UNDO = 50


def _freeze(deck):
    return {"commanders": [c["oracle_id"] for c in deck.commanders],
            "cards": [{"id": e.card["oracle_id"], "qty": e.qty, "written": e.written} for e in deck.entries],
            "unread": [{"line": u.line, "qty": u.qty, "close": u.suggestions} for u in deck.unresolved]}


def _present(cdb, state):
    """Cards can leave the database or change id when it updates: find them by name, or ask the player again."""
    cards, unread = [], list(state["unread"])
    for c in state["cards"]:
        card = cdb.by_id.get(c["id"]) or names.lookup(cdb, c["written"])
        if card:
            cards.append(names.Entry(card, c["qty"], c["written"]))
        else:
            unread.append({"line": "%d %s" % (c["qty"], c["written"]), "qty": c["qty"], "close": names.suggest(cdb, c["written"])})
    return cards, unread


def deck(cdb, state):
    lead = [cdb.by_id.get(i) for i in state["commanders"]]
    if not all(lead):
        raise ValueError("This deck's commander isn't in the card data any more. Paste the list again.")
    cards, unread = _present(cdb, state)
    return names.Deck(lead, cards, [names.Unresolved(u["line"], u["qty"], u["close"]) for u in unread])


def settings(body):
    """The player's answers, checked. Raises ValueError with a message fit for the page."""
    try:
        bracket = int(body.get("bracket") or 0)
    except (TypeError, ValueError):
        bracket = 0
    if bracket not in (1, 2, 3, 4):
        raise ValueError("Pick a bracket from 1 to 4. Bracket 5 has no limits to audit.")
    module = body.get("module") or None
    mod = primer.load_module(module) if module else {}
    role = body.get("role") or mod.get("dependence")
    if not role:
        raise ValueError("Does the deck still win if the commander dies two or three times? Pick an answer.")
    overlap = body.get("overlap") if isinstance(body.get("overlap"), dict) else {}
    out = {"bracket": bracket, "module": module, "role": role, "profile": body.get("profile") or mod.get("profile", "P1"),
           "ladder": body.get("ladder") or "A", "overlap": {k: int(bool(v)) for k, v in overlap.items() if v}}
    primer._check(primer.Dials(4, False, bracket, out["profile"], role, module, out["ladder"], out["overlap"]))
    return out


def start(cdb, text, commander, chosen, name=None):
    got = names.read(cdb, text, [commander] if commander else ())
    if not got.entries and not got.unresolved:
        raise ValueError("I only found a commander. Paste the whole decklist.")
    return dict(_freeze(got), name=name or " and ".join(c["name"] for c in got.commanders), settings=chosen,
                accepted={}, history=[], combos=None, printings=dict(got.printings))


def printing(state, card):
    """The printing the pasted list named for this card (its art is shown and in the list), or None."""
    p = (state.get("printings") or {}).get(card["oracle_id"])
    return printings.make(p.get("set"), p.get("number")) if isinstance(p, dict) else None


def dials(state, d):
    s = state["settings"]
    return primer.Dials(int(max(c["cmc"] or 0 for c in d.commanders)), any("G" in c["color_identity"] for c in d.commanders),
                        s["bracket"], s["profile"], s["role"], s["module"], s["ladder"], dict(s["overlap"]))


def check(cdb, state, accepted=None, known=None):
    """`known`: the card answers of whoever owns the deck (tags.Overrides); the one-person file when none is given."""
    d = deck(cdb, state)
    kept = {k: signoff.Accepted(a["value"], a.get("reason") or "") for k, a in state["accepted"].items()}
    return audits.check(cdb, d, dials(state, d), known or tags.Overrides(tags.OVERRIDES_PATH), dict(kept, **(accepted or {})),
                        state["combos"])


def change(cdb, state, cut, add):
    """Swap, add or cut one card, remembering the deck before it. `add` is a name the player clicked or typed."""
    if not cut and not add:
        raise ValueError("Pick a card to change.")
    card = None
    if add:
        card = names.lookup(cdb, add)
        if not card:
            close = names.suggest(cdb, add)
            raise ValueError("I don't know a card called %s.%s" % (add, " Did you mean %s?" % " or ".join(close) if close else ""))
    old = deck(cdb, state)
    new = fixes.apply(old, cut or None, card)
    _remember(state, {"cut": cut or None, "add": card["name"] if card else None})
    state.update(_freeze(new))


def _remember(state, what):
    state["history"] = (state["history"] + [dict({k: state[k] for k in ("commanders", "cards", "unread")}, change=what)])[-KEEP_UNDO:]


def undo(state):
    if not state["history"]:
        raise ValueError("Nothing to undo.")
    last = state["history"].pop()
    state.update({k: last[k] for k in ("commanders", "cards", "unread")})


def settle_line(cdb, state, line, name):
    """An unread line becomes the card the player meant, or goes away."""
    state.update(_freeze(deck(cdb, state)))  # cards the data lost are unread lines now
    unread = next((u for u in state["unread"] if u["line"] == line), None)
    if not unread:
        raise ValueError("That line is already settled.")
    d = deck(cdb, state)
    card = names.lookup(cdb, name) if name else None
    if name and not card:
        close = names.suggest(cdb, name)
        raise ValueError("I don't know a card called %s.%s" % (name, " Did you mean %s?" % " or ".join(close) if close else ""))
    _remember(state, {"cut": None, "add": card["name"] if card else None})
    d.unresolved.remove(next(u for u in d.unresolved if u.line == line))
    if card and names.printing(line):  # the line's printing goes with the card the player says it meant
        state["printings"] = dict(state.get("printings") or {}, **{card["oracle_id"]: names.printing(line)})
    for _ in range(unread["qty"] if card else 0):
        d = fixes.apply(d, None, card)
    state.update(_freeze(d))


def note_test(state, key, result, note):
    """How one of the primer's stress tests went. It never changes the verdict."""
    if key not in {k for k, _, _ in page.TESTS}:
        raise ValueError("That test isn't part of this audit.")
    if result not in (None, "holds", "fails"):
        raise ValueError("Pick whether it holds up or falls apart.")
    tests = dict(state.get("tests") or {})
    tests[key] = {"result": result, "note": str(note or "")[:500]}
    state["tests"] = tests


def decklist(cdb, state):
    d = deck(cdb, state)

    def line(qty, card):
        return "%d %s%s" % (qty, card["name"], printings.written(printing(state, card)))
    return "\n".join(["Commander"] + [line(1, c) for c in d.commanders] + ["", "Deck"] +
                     [line(e.qty, e.card) for e in d.entries])
