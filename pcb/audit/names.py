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

from ..net import DATA

NAMES_PATH = os.path.join(DATA, "card_names.json")
QTY = re.compile(r"^(\d{1,3})\s*x?\s+(.+)$", re.I)
SET_SUFFIX = re.compile(r"\s+\([A-Za-z0-9]{2,6}\)(\s+\S+)?$")
EXTRAS = re.compile(r"\s*(\*[^*]*\*|\[[^\]]*\]|\^[^^]*\^)|\s+#.*$")
COMMANDER_MARK = re.compile(r"\*CMDR\*|\[[^\]]*\bcommander\b[^\]]*\]|#!commander", re.I)
OUTSIDE_MARK = re.compile(r"^SB:|\[[^\]]*\b(sideboard|maybeboard)\b[^\]]*\]", re.I)
HEADING = re.compile(r"^(?:#+|//)?\s*([A-Za-z][A-Za-z &/'-]*?)\s*(?:\(\d+\)|:)?\s*$")
OUTSIDE = {"sideboard", "maybeboard", "considering", "tokens", "acquireboard", "wishlist", "stickers", "attractions"}
DECK = {"deck", "main", "mainboard", "main deck", "maindeck", "companion", "creatures", "creature", "lands", "land",
        "artifacts", "artifact", "enchantments", "enchantment", "instants", "instant", "sorceries", "sorcery",
        "planeswalkers", "planeswalker", "battles", "battle", "spells", "about", "decklist"}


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


class NoCommander(ValueError):
    pass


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
    return _index(cdb).get(fold(name))


def suggest(cdb, name):
    out = []
    for hit in difflib.get_close_matches(fold(name), _index(cdb), n=3, cutoff=0.75):
        card = _index(cdb)[hit]["name"]
        if card not in out:
            out.append(card)
    return out


def _clean(text):
    return SET_SUFFIX.sub("", EXTRAS.sub("", text).strip()).strip()


def _listed_first(entries):
    """This app's exports (and others) put the commander first, unmarked. Believe it only when the first card, or the
    first two, can lead a deck and their colors cover every card in the list."""
    for n in (1, 2):
        lead = entries[:n]
        colors = {c for e in lead for c in e.card["color_identity"]}
        if len(lead) == n and all(e.qty == 1 and e.card["can_be_commander"] for e in lead) and \
                all(set(e.card["color_identity"]) <= colors for e in entries):
            return [e.card for e in lead]
    return []


def read(cdb, text, commanders=()):
    """Parse a pasted decklist (Moxfield, Archidekt, plain text). `commanders` names them when the list doesn't."""
    section, deck, wanted = "deck", Deck([], [], []), []
    for raw in text.splitlines():
        line = raw.strip().lstrip("-•").strip()
        if not line:
            section = "deck" if section == "commander" else section
            continue
        m = QTY.match(re.sub(r"^SB:\s*", "", line, flags=re.I))
        qty, rest = (int(m.group(1)), m.group(2)) if m else (1, line)
        name = rest if lookup(cdb, rest) else _clean(rest)
        card = lookup(cdb, name)
        if not m and not card:
            h = HEADING.match(line)
            word = h.group(1).lower() if h else ""
            if word in ("commander", "commanders"):
                section = "commander"
            elif word in OUTSIDE:
                section = "outside"
            elif word in DECK or line.startswith(("#", "//")) or re.search(r"\(\d+\)\s*$", line):
                section = "deck"
            elif not re.match(r"total\b", line, re.I):
                if section != "outside":
                    deck.unresolved.append(Unresolved(line, qty, suggest(cdb, name)))
            continue
        if section == "outside" or OUTSIDE_MARK.search(line):
            continue
        if not card:
            deck.unresolved.append(Unresolved(line, qty, suggest(cdb, name)))
        elif section == "commander" or COMMANDER_MARK.search(line):
            deck.commanders.append(card)
        else:
            deck.entries.append(Entry(card, qty, name))
    for name in commanders:
        card = lookup(cdb, name)
        if not card:
            close = suggest(cdb, name)
            raise NoCommander("I don't know a card called %r.%s"
                              % (name, " Did you mean %s?" % " or ".join(close) if close else ""))
        wanted.append(card)
    if wanted:
        deck.commanders = wanted
        ids = {c["oracle_id"] for c in wanted}
        deck.entries = [e for e in deck.entries if e.card["oracle_id"] not in ids]
    if not deck.commanders:
        deck.commanders = _listed_first(deck.entries)
        deck.entries = deck.entries[len(deck.commanders):]
    if not deck.commanders:
        raise NoCommander("Which card is the commander? Put it under a line that says Commander, or name it.")
    return deck
