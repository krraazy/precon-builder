"""What the player tells us, in two scopes (docs/superpowers/specs/2026-10-13-revisions-memory-design.md):

  deck memory   the questionnaire plus the reasons given while tuning ONE build. Never read by another build.
  craft memory  lessons about building any good precon. A craft reason becomes a lesson once the same reason shows
                up for two different commanders. Lessons never name a card, creature type or mechanic.

Stored at data/user/memory.json (gitignored). Only the "why" reasons go into prompts; reasons Claude read from a
comment are shown in the drawer and can promote craft lessons, but the comments themselves travel with the
revision (pcb/revisions.py), which keeps a repeated comment a cache hit.
"""
import functools
import json
import os
import re
import threading
import time
import uuid

from . import deckbrief, net, roles

PATH = os.path.join(net.DATA, "user", "memory.json")
KINDS = {"wipe": "board wipes", "removal": "removal", "ramp": "ramp", "draw": "card draw", "protection": "protection",
         "tutor": "tutors"}
KIND_NAMES = set(KINDS.values()) | {"counterspells"}
CHIPS = {  # id: (label, scope, lesson text); {cut}/{add} filled per swap
    "cheaper": ("Cheaper", "craft", "Prefers the cheaper card when the job is the same"),
    "bigger": ("Want a bigger threat", "craft", "Wants fewer, bigger threats"),
    "stronger": ("Stronger", "craft", "Takes raw power over a weaker on-theme card"),
    "flavor": ("Better flavor", "deck", "Better flavor: {add} over {cut}"),
    "theme": ("Fits the theme better", "deck", "Fits the theme better: {add} over {cut}"),
    "testing": ("Just testing", None, None),
}
MECHANIC_WORDS = {
    "token", "tokens", "equipment", "equip", "aura", "auras", "voltron", "lifegain", "mill", "milling", "graveyard",
    "reanimate", "reanimation", "sacrifice", "aristocrats", "artifact", "artifacts", "enchantment", "enchantments",
    "spellslinger", "tribal", "typal", "landfall", "blink", "flicker", "proliferate", "+1/+1", "-1/-1", "energy",
    "treasure", "treasures", "clue", "clues", "food", "flying", "trample", "deathtouch", "lifelink", "haste",
    "vigilance", "menace", "ninjutsu", "cascade", "storm", "convoke", "infect", "poison", "dragons",
    "vehicles", "vehicle", "saga", "sagas", "dungeon", "venture", "monarch", "initiative", "dredge", "flashback",
}
STOP = {"a", "an", "the", "i", "me", "my", "really", "just", "please", "more", "some"}
NOT_TYPES = {"time", "lord", "book", "sand", "eye", "qu"}  # pieces of two-word types ("Time Lord"), ordinary words
MAX_LEARNED = 5
REASON_KEYS = ("id", "source", "commander", "build_id", "cut", "add", "text", "scope", "key")


def card_kind(cdb, card):
    """A swap-chip word for what a card does: 'counterspells', 'removal', ... or None for theme cards."""
    if roles.is_land(card):
        return None
    if "counterspell" in cdb.tags.get(card.get("oracle_id"), set()):
        return "counterspells"
    return KINDS.get(roles.primary_role(cdb.roles(card)))


def chips_for(cdb, cut_card, add_card):
    out = []
    old, new = card_kind(cdb, cut_card), card_kind(cdb, add_card)
    if old and new and old != new:
        out.append({"id": "role:%s:%s" % (new, old), "label": "Prefer %s over %s" % (new, old), "scope": "craft"})
    diff = (add_card.get("cmc") or 0) - (cut_card.get("cmc") or 0)
    if diff < 0:
        out.append({"id": "cheaper", "label": CHIPS["cheaper"][0], "scope": "craft"})
    elif diff >= 2:
        out.append({"id": "bigger", "label": CHIPS["bigger"][0], "scope": "craft"})
    out += [{"id": k, "label": CHIPS[k][0], "scope": CHIPS[k][1]} for k in ("stronger", "flavor", "theme", "testing")]
    return out


def normalize(text):
    words = re.findall(r"[a-z0-9+/-]+", (text or "").lower())
    return " ".join(w for w in words if w not in STOP)


@functools.lru_cache(maxsize=4)
def _creature_types(cdb):
    types = set()
    for c in cdb.by_id.values():  # legal cards only: Un-cards have type lines like "Creature — The Biggest, ..."
        line = (c.get("type_line") or "").split("//")[0]
        if c.get("legal_commander") and "Creature" in line and "—" in line:
            types |= {t.lower() for t in line.split("—", 1)[1].split()}
    return types - NOT_TYPES


def lint_craft(cdb, text):
    """Why `text` can't be a craft lesson (it names a card, creature type or mechanic), or None if it can."""
    words = re.findall(r"[A-Za-z0-9+/'-]+", text or "")
    low = [w.lower() for w in words]
    for w in low:
        if w in MECHANIC_WORDS:
            return "names a mechanic (%s)" % w
        forms = {w, w[:-1] if w.endswith("s") else w, w[:-3] + "f" if w.endswith("ves") else w}
        if forms & _creature_types(cdb):
            return "names a creature type (%s)" % w
    for n in range(6, 0, -1):
        for i in range(len(words) - n + 1):
            phrase = " ".join(low[i:i + n])
            if phrase not in cdb.by_name:
                continue
            if n > 1 or (i > 0 and words[i][:1].isupper()):  # one-word names count only when capitalized mid-text
                return "names a card (%s)" % cdb.by_name[phrase]["name"]
    return None


class Memory:
    def __init__(self, path=PATH):
        self.path = path
        self.lock = threading.Lock()
        self.data = {"reasons": [], "dismissed": []}
        if os.path.exists(path):
            try:
                with open(path) as f:
                    loaded = json.load(f)
                reasons, dismissed = loaded.get("reasons"), loaded.get("dismissed")
                # hand edits that drop keys or change types lose that entry, not the whole memory
                self.data = {"reasons": [r for r in reasons if isinstance(r, dict) and all(k in r for k in REASON_KEYS)]
                             if isinstance(reasons, list) else [],
                             "dismissed": [k for k in dismissed if isinstance(k, str)] if isinstance(dismissed, list)
                             else []}
            except (OSError, ValueError, AttributeError):
                bad = "%s.bad-%d" % (path, time.time())
                os.replace(path, bad)  # keep the damaged file for the player; start clean
                print("  memory.json was unreadable; moved it to %s and started empty" % bad)

    def _save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp = "%s.%d.tmp" % (self.path, os.getpid())
        with open(tmp, "w") as f:
            json.dump(self.data, f, indent=1)
        os.replace(tmp, self.path)

    def _add(self, **reason):
        reason.update(id="r" + uuid.uuid4().hex[:10], created=round(time.time(), 3))
        with self.lock:
            self.data["reasons"].append(reason)
            self._save()
        return reason

    def add_why(self, commander, build_id, cut, add, chip=None, text=None):
        """A reason the player gave for one swap. 'testing' (or nothing) saves nothing."""
        if chip == "testing" or not (chip or (text or "").strip()):
            return None
        if chip:
            if chip.startswith("role:"):
                parts = chip.split(":")
                if len(parts) != 3 or parts[1] not in KIND_NAMES or parts[2] not in KIND_NAMES or parts[1] == parts[2]:
                    raise ValueError("Unknown reason.")
                scope, lesson = "craft", "Prefers %s over %s" % (parts[1], parts[2])
            elif chip in CHIPS:
                _, scope, template = CHIPS[chip]
                lesson = template.format(cut=cut, add=add)
            else:
                raise ValueError("Unknown reason.")
            key = chip
        else:
            scope, lesson = "deck", " ".join(text.split())[:200]
            key = normalize(lesson)
        return self._add(source="why", commander=commander, build_id=build_id, cut=cut, add=add, chip=chip,
                         text=lesson, scope=scope, key=key)

    def add_learned(self, cdb, commander, build_id, items):
        """Preferences Claude read from a comment. A craft one that names a card/type/mechanic stays deck-only."""
        out = []
        for it in (items or [])[:MAX_LEARNED]:
            text = " ".join((it.get("text") or "").split())[:200]
            if not text:
                continue
            scope = "craft" if it.get("scope") == "craft" and lint_craft(cdb, text) is None else "deck"
            out.append(self._add(source="comment", commander=commander, build_id=build_id, cut=None, add=None,
                                 chip=None, text=text, scope=scope, key=normalize(text)))
        return out

    def delete_reason(self, reason_id):
        with self.lock:
            n = len(self.data["reasons"])
            self.data["reasons"] = [r for r in self.data["reasons"] if r["id"] != reason_id]
            if len(self.data["reasons"]) == n:
                return False
            self._save()
            return True

    def dismiss(self, key):
        with self.lock:
            if key not in self.data["dismissed"]:
                self.data["dismissed"].append(key)
                self._save()

    def craft_lessons(self):
        by_key = {}
        for r in self.data["reasons"]:
            if r["scope"] != "craft" or r["key"] in self.data["dismissed"]:
                continue
            g = by_key.setdefault(r["key"], {"key": r["key"], "text": r["text"], "commanders": []})
            g["text"] = r["text"]  # latest wording wins
            if r["commander"] not in g["commanders"]:
                g["commanders"].append(r["commander"])
        return [g for g in by_key.values() if len(g["commanders"]) >= 2]

    def deck_reasons(self, build_id):
        return [r for r in self.data["reasons"] if r["build_id"] == build_id]

    def deck_block(self, build_id, brief):
        lines = deckbrief.lines(brief, with_draws=True)
        whys = [r for r in self.deck_reasons(build_id) if r["source"] == "why"]
        if whys:
            lines.append("Why they changed cards in this deck:")
            lines += ["- %s (cut %s for %s)" % (r["text"], r["cut"], r["add"]) for r in whys]
        return "\n".join(["# The player, for this deck"] + lines) if lines else ""

    def craft_block(self):
        lessons = self.craft_lessons()
        if not lessons:
            return ""
        return "\n".join(["# Craft lessons from this player (all their decks; refine choices within the precon "
                          "skeleton, never override it)"] + ["- " + l["text"] for l in lessons])

    def prompt_block(self, build_id, brief):
        return "\n\n".join(b for b in (self.deck_block(build_id, brief), self.craft_block()) if b)
