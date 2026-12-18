"""Why a suggested card belongs with this commander's world or story: checkable facts only, never a guess.

Two facts count, the two the retired builder's flavor check called strong (ideas/precon-suite, pcb/flavorfit.py):
the card was first printed in the commander's world, or its name or flavor text names the commander. Printings come
from data/arts.db (scripts/fetch_arts.py); without that file only a card's own name can say anything.

  notes(deck) -> note(card) -> "first printed in Zendikar Rising like Anowon" or ""
"""
import os
import re
import sqlite3

from ..net import DATA

ARTS_DB = os.path.join(DATA, "arts.db")


def short_name(card):
    name = (card.get("front_name") or card["name"]).split(" // ")[0]
    return name.split(",")[0]


def is_world(set_code, family, set_type):
    """Expansions are worlds; a Commander set is one only when it belongs to an expansion's family."""
    if set_type == "expansion":
        return True
    return set_type == "commander" and bool(family) and (family or "").upper() != (set_code or "").upper()


class Printings:
    """Each card's printings from data/arts.db, read one card at a time and kept. Empty but usable without it."""

    def __init__(self, path=None):
        self.path = path or ARTS_DB
        self.available = os.path.exists(self.path)
        self._rows = {}

    def rows(self, oid):
        if oid not in self._rows:
            got = []
            if self.available and oid:
                con = sqlite3.connect("file:%s?mode=ro" % self.path, uri=True)
                try:
                    got = con.execute("SELECT set_code, set_family, set_type, released_at, flavor_text FROM arts "
                                      "WHERE oracle_id=?", (oid,)).fetchall()
                finally:
                    con.close()
            self._rows[oid] = got
        return self._rows[oid]

    def origin(self, oid):
        """The card's world (a set family code): its very first printing, when that was in a world. Else None."""
        rows = self.rows(oid)
        if not rows:
            return None
        first = min(r[3] or "9999" for r in rows)
        worlds = [(r[3] or "9999", (r[1] or "").upper()) for r in rows if is_world(r[0], r[1], r[2])]
        if not worlds:
            return None
        when, family = min(worlds)
        return family if first >= when and family else None

    def flavor_texts(self, oid):
        return [r[4] for r in self.rows(oid) if r[4]]

    def world_name(self, family):
        """A set family's name ("Zendikar Rising") from its earliest expansion, else the code."""
        if not family or not self.available:
            return family
        con = sqlite3.connect("file:%s?mode=ro" % self.path, uri=True)
        try:
            row = con.execute("SELECT set_name FROM arts WHERE upper(set_family)=? AND set_type='expansion' "
                              "ORDER BY released_at LIMIT 1", (family.upper(),)).fetchone()
        finally:
            con.close()
        return row[0] if row and row[0] else family


def _word_in(word, text):
    return bool(word) and re.search(r"\b%s\b" % re.escape(word), text or "", re.I) is not None


def notes(deck, printings=None):
    """note(card) for this deck's first commander."""
    pr = printings or Printings()
    lead = deck.commanders[0]
    names = {c["name"] for c in deck.commanders}
    me = short_name(lead)
    world = pr.origin(lead.get("oracle_id"))
    world_name = pr.world_name(world) if world else None

    def note(card):
        why = []
        oid = card.get("oracle_id")
        if world and pr.origin(oid) == world:
            why.append("first printed in %s like %s" % (world_name, me))
        if card["name"] not in names:
            if _word_in(me, card["name"]):
                why.append("its name names %s" % me)
            elif any(_word_in(me, t) for t in pr.flavor_texts(oid)):
                why.append("its flavor text names %s" % me)
        return "; ".join(why)
    return note
