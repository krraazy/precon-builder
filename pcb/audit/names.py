"""Decklist text -> cards. Exact names only: the card's own name, its front face, or a name it was reprinted under
(data/card_names.json, from scripts/fetch_names.py). Anything else is reported as unread, with close names to pick
from, and never guessed: one misread card makes every count after it wrong."""
import dataclasses
import difflib
import functools
import json
import os
import re
import unicodedata

from .. import printings as printed
from ..net import DATA

NAMES_PATH = os.path.join(DATA, "card_names.json")
QTY = re.compile(r"^(\d{1,3})\s*x?\s+(.+)$", re.I)
SET_SUFFIX = re.compile(r"\s+\([A-Za-z0-9]{2,6}\)(\s+\S+)?$")
EXTRAS = re.compile(r"\s*(\*[^*]*\*|\[[^\]]*\]|\^[^^]*\^)|\s+#.*$")
COMMANDER_MARK = re.compile(r"\*CMDR\*|\[[^\]]*\bcommander\b[^\]]*\]|#!commander", re.I)
OUTSIDE_MARK = re.compile(r"^SB:|\[[^\]]*\b(sideboard|maybeboard)\b[^\]]*\]", re.I)
OUTSIDE = {"sideboard", "maybeboard", "companion", "considering", "tokens", "acquireboard", "wishlist", "stickers", "attractions"}
BESIDE = {"sideboard", "maybeboard", "considering"}  # the piles a hand-built deck keeps as its Considering pile
DECK = {"deck", "main", "mainboard", "main deck", "maindeck", "creatures", "creature", "lands", "land",
        "artifacts", "artifact", "enchantments", "enchantment", "instants", "instant", "sorceries", "sorcery",
        "planeswalkers", "planeswalker", "battles", "battle", "spells", "about", "decklist",
        "ramp", "draw", "card draw", "card advantage", "removal", "interaction", "protection", "wipes", "board wipes",
        "boardwipes", "recursion", "tutors", "tutor", "payoffs", "enablers", "engine", "synergy", "finishers",
        "win conditions", "wincons", "combo", "counterspells", "utility", "other", "basics", "equipment", "auras"}


@dataclasses.dataclass
class Entry:
    card: dict
    qty: int
    written: str


@dataclasses.dataclass
class Unresolved:
    line: str
    qty: int
    suggestions: list


@dataclasses.dataclass
class Deck:
    commanders: list
    entries: list
    unresolved: list
    printings: dict = dataclasses.field(default_factory=dict)  # oracle_id -> the printing the list names, first one
    beside: list = dataclasses.field(default_factory=list)  # cards the list keeps beside the deck (BESIDE): never audited


class NoCommander(ValueError):
    pass


def can_pair(a, b):
    """May these two lead a deck together? Partner, Partner with, Friends forever, a Background, a Doctor's companion."""
    def text(c):
        return re.sub(r"\([^)]*\)", "", c.get("oracle_text") or "")

    def one_way(x, y):
        named = re.search(r"partner with ([^\n(]+)", text(x), re.I)
        return bool(named) and named.group(1).strip().lower() == (y["front_name"] or y["name"]).lower() or \
            "choose a background" in text(x).lower() and "Background" in y["type_line"] or \
            "doctor's companion" in text(x).lower() and "Time Lord Doctor" in y["type_line"]
    if one_way(a, b) or one_way(b, a):
        return True
    for kind in (r"^partner\s*$", r"^partner—.+$", r"^friends forever\s*$"):
        m, n = (re.search(kind, text(c), re.I | re.M) for c in (a, b))
        if m and n and m.group(0).strip().lower() == n.group(0).strip().lower():
            return True
    return False


def fold(name):
    """Lower case, plain quotes, no accents, one spelling of the double-faced separator."""
    s = unicodedata.normalize("NFKD", name.replace("’", "'").replace("‘", "'"))
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r"\s+", " ", re.sub(r"\s*/{1,2}\s*", " // ", s)).strip()


@functools.lru_cache(maxsize=2)
def _index(cdb):
    with open(NAMES_PATH, encoding="utf-8") as f:
        printed = json.load(f)
    index = {fold(n): cdb.by_id[oid] for n, oid in printed.items() if oid in cdb.by_id}
    index.update((fold(n), c) for n, c in cdb.by_name.items())
    return index


def lookup(cdb, name):
    key = fold(name)
    sides = key.split(" // ")
    card, front = _index(cdb).get(key), _index(cdb).get(sides[0])
    if card or len(sides) < 2 or not front:
        return card
    # The same name on both sides (reversible printings), or a meld card written with what it becomes.
    melds = re.search(r"\bmelds?\b", front.get("oracle_text") or "", re.I)
    return front if len(set(sides)) == 1 or melds else None


def suggest(cdb, name):
    out = []
    for hit in difflib.get_close_matches(fold(name), _index(cdb), n=3, cutoff=0.75):
        card = _index(cdb)[hit]["name"]
        if card not in out:
            out.append(card)
    return out


def _heading(line):
    """The section a line without a card opens: commander, outside, deck, or None when it isn't a known heading."""
    word = re.sub(r"[\[\]#:/]|\(?\d+\)?", " ", line).strip().lower()
    if word in ("commander", "commanders"):
        return "commander"
    if word.replace(" ", "") in OUTSIDE:
        return "outside"
    if word in DECK or line.startswith(("#", "//")) or re.search(r"\(\d+\)\s*$", line):
        return "deck"
    return None


def _clean(text):
    return SET_SUFFIX.sub("", EXTRAS.sub("", text).strip()).strip()


def printing(text):
    """The printing a line names after the card ("Sol Ring (C21) 263 *F* [Ramp]" -> C21 263), or None."""
    return printed.split(EXTRAS.sub("", text or "").strip())[1]


def _listed_first(entries):
    """This app's exports (and others) put the commander first, unmarked. Believe it only when the first card, or the
    first two, can lead a deck and their colors cover every card in the list."""
    for n in (2, 1):
        lead = entries[:n]
        if n == 2 and not (len(lead) == 2 and can_pair(lead[0].card, lead[1].card)):
            continue
        colors = {c for e in lead for c in e.card["color_identity"]}
        if len(lead) == n and all(e.qty == 1 and (n == 2 or e.card["can_be_commander"]) for e in lead) and \
                all(set(e.card["color_identity"]) <= colors for e in entries):
            return [e.card for e in lead]
    return []


def _unknown(cdb, name):
    close = suggest(cdb, name)
    return NoCommander("I don't know a card called %r.%s"
                       % (name, " Did you mean %s?" % " or ".join(close) if close else ""))


def read(cdb, text, commanders=()):
    """Parse a pasted decklist (Moxfield, Archidekt, plain text). `commanders` names them when the list doesn't."""
    section, deck, wanted, misread, pile = "deck", Deck([], [], []), [], [], ""
    lines = [ln.strip().lstrip("-•").strip() for ln in text.splitlines()]
    numbered = 2 * sum(bool(QTY.match(ln)) for ln in lines) > sum(bool(ln) for ln in lines)
    for line in lines:
        if not line:
            section = "deck" if section == "commander" else section
            continue
        m = QTY.match(re.sub(r"^SB:\s*", "", line, flags=re.I))
        qty, rest = (int(m.group(1)), m.group(2)) if m else (1, line)
        name = rest if lookup(cdb, rest) else _clean(rest)
        card = lookup(cdb, name)
        if not m and not card:
            opens = _heading(line)
            if opens:
                section, pile = opens, re.sub(r"[\[\]#:/ ]|\(?\d+\)?", "", line).lower()
            elif section == "commander":
                misread.append(name)
            elif not re.match(r"total\b", line, re.I) and section != "outside":
                close = suggest(cdb, name)
                if close or not numbered:  # in a numbered list, a line with no number and no near match is a heading
                    deck.unresolved.append(Unresolved(line, qty, close))
                else:
                    section = "deck"
            continue
        if section == "outside" or OUTSIDE_MARK.search(line):
            if card and (OUTSIDE_MARK.search(line) or pile in BESIDE):
                deck.beside.append(Entry(card, qty, name))
            continue
        leads = section == "commander" or COMMANDER_MARK.search(line)
        if leads and card and section == "commander" and deck.commanders and not can_pair(deck.commanders[0], card):
            section, leads = "deck", False  # no blank line after the commander: the deck has started
        if not card:
            misread.append(name) if leads and not deck.commanders else \
                deck.unresolved.append(Unresolved(line, qty, suggest(cdb, name)))
        else:
            if name != rest and printing(rest):
                deck.printings.setdefault(card["oracle_id"], printing(rest))
            if leads:
                deck.commanders.append(card)
            else:
                deck.entries.append(Entry(card, qty, name))
    for name in commanders:
        card = lookup(cdb, name)
        if not card:
            raise _unknown(cdb, name)
        wanted.append(card)
    if wanted:
        deck.commanders = wanted + [c for c in deck.commanders if len(wanted) == 1 and can_pair(wanted[0], c)][:1]
        wanted = deck.commanders
        ids = {c["oracle_id"] for c in wanted}
        deck.entries = [e for e in deck.entries if e.card["oracle_id"] not in ids]
    if misread and not deck.commanders:
        raise _unknown(cdb, misread[0])
    if not deck.commanders:
        deck.commanders = _listed_first(deck.entries)
        deck.entries = deck.entries[len(deck.commanders):]
    if not deck.commanders:
        raise NoCommander("Which card is the commander? Put it under a line that says Commander, or name it.")
    return deck
