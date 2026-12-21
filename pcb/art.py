"""Card art: every artwork a card was printed with, a best-fit pick for each card in a deck, and the player's own picks.

Data lives in data/arts.db (gitignored), built by scripts/fetch_arts.py from Scryfall's unique-artwork bulk file and
the exact printings WotC shipped in each precon (MTGJSON). Without it the picker still works, one card at a time,
straight from the Scryfall API; only the whole-deck auto-pick needs the index.

We never look at the images, so a pick never claims to know what an art shows. Every reason is a checkable fact:
the printing WotC used in this commander's precon, the set or universe it was printed in, the artist, the flavor text.
"""
import json
import os
import re
import sqlite3
import threading

from . import net

PATH = os.path.join(net.DATA, "arts.db")
SCRYFALL = "https://api.scryfall.com"

SCHEMA = """
CREATE TABLE IF NOT EXISTS arts (
    scryfall_id TEXT PRIMARY KEY,
    oracle_id TEXT,
    illustration_id TEXT,
    name TEXT,
    set_code TEXT,
    set_name TEXT,
    set_type TEXT,
    set_family TEXT,               -- root of the set's parent chain: FIC -> FIN, so a whole universe matches
    collector_number TEXT,
    released_at TEXT,
    artist TEXT,
    frame TEXT,
    frame_effects TEXT,            -- json list
    border_color TEXT,
    full_art INTEGER,
    promo INTEGER,
    flavor_text TEXT,
    flavor_name TEXT,
    highres INTEGER,
    image TEXT,                    -- Scryfall 'normal' image of the front face
    watermark TEXT                 -- guild / clan / faction mark (Scryfall), last so older rows still line up
);
CREATE INDEX IF NOT EXISTS arts_oracle ON arts(oracle_id);

CREATE TABLE IF NOT EXISTS precon_arts (
    deck_id TEXT,
    precon TEXT,
    commanders TEXT,               -- json list
    board TEXT,                    -- commander | main
    oracle_id TEXT,
    illustration_id TEXT,
    set_code TEXT,
    collector_number TEXT,
    PRIMARY KEY (deck_id, oracle_id, illustration_id)
);
CREATE INDEX IF NOT EXISTS precon_arts_oracle ON precon_arts(oracle_id);
"""

# Printings we never offer: not paper, not English, oversized, gold/silver borders (World Championship decks,
# Collectors' Edition, Un-sets), or products that aren't real cards.
SKIP_SET_TYPES = {"memorabilia", "token", "minigame", "alchemy", "treasure_chest", "vanguard"}
SKIP_LAYOUTS = {"art_series", "token", "double_faced_token", "emblem", "vanguard", "scheme", "planar"}
# Grab-bag sets: sharing one with the commander says nothing about the art (any Secret Lair drop is "SLD").
GRAB_BAG_SET_TYPES = {"box", "promo", "masterpiece", "spellbook", "from_the_vault", "premium_deck", "duel_deck"}
# Creature types too generic to count as a flavor match when they turn up in flavor text.
GENERIC_TYPES = {"Human", "Ally", "Warrior", "Soldier", "Wizard", "Cleric", "Rogue", "Advisor", "Noble", "Citizen",
                 "Peasant", "Scout", "Druid", "Shaman", "Knight", "Monk", "Pilot", "Artificer", "Assassin", "Mercenary",
                 "Berserker", "Archer", "Warlock", "Bard", "Performer", "Detective", "Employee", "Coward"}

WEIGHTS = {
    "yours": 100,      # the player picked this art for this card before
    "precon": 40,      # WotC printed this art in a precon led by this commander
    "same_set": 12,    # same set as the commander's art
    "family": 8,       # same universe / block as the commander's art (FIN and FIC, etc.)
    "artist": 5,       # same artist as the commander's art
    "your_artist": 1,  # per earlier pick of this artist, capped at 3
    "flavor": 3,       # flavor text or flavor name mentions the commander or its tribe
    "frame": 2,        # same frame era as the commander's art
    "border": 1,       # borderless next to a borderless commander, etc.
    "highres": 1,
    "funny": -3,       # Un-set printings: fine for basics, odd elsewhere
    "recency": 2,      # spread over 1993 -> now; WotC reprints in the current frame
}


# ------------------------------------------------------------------------------------------ Scryfall -> rows
def eligible(c):
    return (c.get("lang", "en") == "en" and not c.get("digital") and "paper" in (c.get("games") or ["paper"])
            and not c.get("oversized") and c.get("border_color") not in ("gold", "silver")
            and c.get("set_type") not in SKIP_SET_TYPES and c.get("layout") not in SKIP_LAYOUTS
            and bool(_illustration(c)) and bool(_image(c)))


def _face(c):
    return (c.get("card_faces") or [c])[0]


def _illustration(c):
    return c.get("illustration_id") or _face(c).get("illustration_id")


def _image(c):
    uris = c.get("image_uris") or _face(c).get("image_uris") or {}
    return net.card_image(uris)


def row_from_scryfall(c, families):
    face = _face(c)
    return (c["id"], c.get("oracle_id") or face.get("oracle_id"), _illustration(c), c["name"], c["set"].upper(),
            c.get("set_name"), c.get("set_type"), families.get(c["set"], c["set"]).upper(), c.get("collector_number"),
            c.get("released_at"), c.get("artist") or face.get("artist"), c.get("frame"),
            json.dumps(c.get("frame_effects") or []), c.get("border_color"), 1 if c.get("full_art") else 0,
            1 if c.get("promo") else 0, c.get("flavor_text") or face.get("flavor_text"),
            c.get("flavor_name") or face.get("flavor_name"), 1 if c.get("highres_image") else 0, _image(c),
            c.get("watermark") or face.get("watermark"))


COLUMNS = ["scryfall_id", "oracle_id", "illustration_id", "name", "set_code", "set_name", "set_type", "set_family",
           "collector_number", "released_at", "artist", "frame", "frame_effects", "border_color", "full_art", "promo",
           "flavor_text", "flavor_name", "highres", "image", "watermark"]


def set_families(sets):
    """Scryfall /sets list -> {code: root ancestor code}. FIC's parent is FIN, so both map to fin."""
    parent = {s["code"]: s.get("parent_set_code") for s in sets}
    out = {}
    for code in parent:
        root, seen = code, set()
        while parent.get(root) and root not in seen:
            seen.add(root)
            root = parent[root]
        out[code] = root
    return out


def printing(row):
    """DB row or tuple -> the dict the ranker and the UI use."""
    p = dict(zip(COLUMNS, row)) if not isinstance(row, sqlite3.Row) else dict(row)
    p["frame_effects"] = json.loads(p["frame_effects"]) if p.get("frame_effects") else []
    return p


def badges(p):
    b = []
    if p.get("border_color") == "borderless":
        b.append("borderless")
    effects = set(p.get("frame_effects") or [])
    if "showcase" in effects:
        b.append("showcase")
    if "extendedart" in effects:
        b.append("extended art")
    if p.get("full_art") and "borderless" not in b:
        b.append("full art")
    if p.get("frame") in ("1993", "1997"):
        b.append("retro frame")
    if p.get("set_type") == "funny":
        b.append("Un-set")
    return b


# ------------------------------------------------------------------------------------------ the index
class ArtIndex:
    """Read-only view of data/arts.db. A fresh connection per call keeps it safe under the threaded server."""

    def __init__(self, path=PATH):
        self.path = path
        self._count = None

    def _con(self):
        con = sqlite3.connect("file:%s?mode=ro" % self.path, uri=True)
        con.row_factory = sqlite3.Row
        return con

    def count(self):
        if not self._count:  # re-check while empty: scripts/fetch_arts.py may finish while the app runs
            try:
                con = self._con()
                self._count = con.execute("SELECT COUNT(*) FROM arts").fetchone()[0]
                con.close()
            except sqlite3.Error:
                self._count = 0
        return self._count

    def available(self):
        return self.count() > 0

    def printings(self, oracle_id):
        if not self.available() or not oracle_id:
            return []
        con = self._con()
        try:
            return [printing(r) for r in con.execute("SELECT * FROM arts WHERE oracle_id=?", (oracle_id,))]
        finally:
            con.close()

    def precon_arts(self, commander_names):
        """{oracle_id: {illustration_id: {precon, set_code, collector_number}}} for every precon led by one of these
        commanders, plus the set codes the commander itself was printed in for those precons."""
        out, home = {}, set()
        if not self.available():
            return out, home
        con = self._con()
        try:
            for r in con.execute("SELECT * FROM precon_arts"):
                cmdrs = json.loads(r["commanders"] or "[]")
                if not any(n in cmdrs for n in commander_names):
                    continue
                out.setdefault(r["oracle_id"], {})[r["illustration_id"]] = {
                    "precon": r["precon"], "set_code": (r["set_code"] or "").upper(),
                    "collector_number": r["collector_number"]}
                if r["board"] == "commander" and r["set_code"]:
                    home.add(r["set_code"].upper())
        finally:
            con.close()
        return out, home


_LIVE_LOCK = threading.Lock()


def live_printings(oracle_id):
    """One card's artworks straight from the Scryfall API (cached 30 days). Used when data/arts.db is missing."""
    with _LIVE_LOCK:  # net._throttle isn't thread-safe; the picker is one card at a time anyway
        sets = net.get_json(SCRYFALL + "/sets", cache_days=30)
        families = set_families(sets["data"]) if sets else {}
        page = net.get_json(SCRYFALL + "/cards/search",
                            {"q": "oracleid:%s" % oracle_id, "unique": "art", "order": "released", "dir": "desc"},
                            cache_days=30)
        out = []
        while page:
            out += [printing(row_from_scryfall(c, families)) for c in page["data"] if eligible(c)]
            page = net.get_json(page["next_page"], cache_days=30) if page.get("has_more") else None
    return out


# ------------------------------------------------------------------------------------------ ranking
def short_name(name):
    words = [w for w in re.split(r"[ ,]+", name.split(" // ")[0]) if w and w not in ("The", "A", "An")]
    return re.sub(r"'s$", "", words[0]) if words else name


def flavor_words(info):
    """Words whose appearance in flavor text ties a printing to this commander: its name and its tribe."""
    words = set()
    for c in (info.get("card"), info.get("partner")):
        if not c:
            continue
        n = short_name(c["name"])
        if len(n) >= 3:
            words.add(n)
        tl = (c.get("type_line") or "").split("//")[0]
        if "—" in tl:
            words |= {w for w in tl.split("—")[1].split() if w not in GENERIC_TYPES}
    for m in info.get("mechanics") or []:
        if m.startswith("tribal:"):
            words.add(m.split(":", 1)[1])
    return sorted(words)


def make_context(info, commander_art=None, precon=None, home_sets=(), yours=None, artists=None):
    """Everything the ranker needs about this deck. commander_art = the printing the commander is shown with."""
    a = commander_art or {}
    own = a.get("set_code") or info["card"].get("set_code")  # the commander's shown printing, else its default one
    return {"commander": short_name(info["card"]["name"]), "anchor": commander_art,
            "home_sets": {s.upper() for s in home_sets} | ({own.upper()} if own else set()),
            "home_families": {a["set_family"]} if a.get("set_family") else set(),
            "precon": precon or {}, "yours": yours or {}, "artists": artists or {},
            "words": flavor_words(info)}


def score(p, ctx, oracle_id=None, card_name=None):
    """(score, reasons). Reasons are plain facts about the printing, strongest first."""
    w, s, why = WEIGHTS, 0.0, []
    anchor = ctx.get("anchor") or {}
    if card_name and ctx["yours"].get(card_name) == p["illustration_id"]:
        s += w["yours"]
        why.append("Your pick from an earlier deck")
    precon = ctx["precon"].get(oracle_id or p.get("oracle_id")) or {}
    if p["illustration_id"] in precon:
        s += w["precon"]
        why.append("The art WotC printed in %s" % precon[p["illustration_id"]]["precon"])
    grab_bag = p.get("set_type") in GRAB_BAG_SET_TYPES
    if not grab_bag and p["set_code"] in ctx["home_sets"]:
        s += w["same_set"]
        why.append("Printed in %s, the commander's set" % p["set_name"])
    elif not grab_bag and p.get("set_family") in ctx["home_families"]:
        s += w["family"]
        why.append("From the same universe as the commander (%s)" % p["set_name"])
    if anchor.get("artist") and p.get("artist") == anchor["artist"] and anchor.get("scryfall_id") != p["scryfall_id"]:
        s += w["artist"]
        why.append("Same artist as %s (%s)" % (ctx["commander"], p["artist"]))
    n = min(3, ctx["artists"].get(p.get("artist"), 0))
    if n:
        s += w["your_artist"] * n
        why.append("You've picked %s's art before" % p["artist"])
    text = " ".join(x for x in (p.get("flavor_text"), p.get("flavor_name")) if x)
    hit = next((x for x in ctx["words"] if re.search(r"\b%ss?\b" % re.escape(x), text, re.I)), None) if text else None
    if hit:
        s += w["flavor"]
        why.append("Flavor text mentions %s" % hit)
    if anchor:
        if p.get("frame") == anchor.get("frame"):
            s += w["frame"]
        if p.get("border_color") == anchor.get("border_color"):
            s += w["border"]
    if p.get("highres"):
        s += w["highres"]
    if p.get("set_type") == "funny":
        s += w["funny"]
    year = int((p.get("released_at") or "1993")[:4])
    s += w["recency"] * max(0, min(1, (year - 1993) / 33))
    return s, why


def rank(printings, ctx, oracle_id=None, card_name=None):
    """Best fit first; ties go to the newer printing."""
    scored = []
    for p in printings:
        sc, why = score(p, ctx, oracle_id, card_name)
        p = dict(p, score=round(sc, 2), reasons=why or ["Newest high-quality printing"])
        pp = (ctx["precon"].get(oracle_id or p.get("oracle_id")) or {}).get(p["illustration_id"])
        if pp and pp["set_code"] and pp["collector_number"]:
            # Same art, but name the precon's own printing (Sol Ring ZNC 120, not the From the Vault foil that
            # Scryfall's unique-artwork file happens to list), so an import gets the printing the deck shipped with.
            p.update(set_code=pp["set_code"], collector_number=pp["collector_number"], set_name=pp["precon"])
        scored.append(p)
    scored.sort(key=lambda p: p["scryfall_id"])
    scored.sort(key=lambda p: p.get("released_at") or "", reverse=True)
    scored.sort(key=lambda p: -p["score"])  # stable: equal scores stay newest first
    return scored


def pick(printings, ctx, oracle_id=None, card_name=None):
    ranked = rank(printings, ctx, oracle_id, card_name)
    return ranked[0] if ranked else None


# ------------------------------------------------------------------------------------------ whole deck
def commanders(info):
    """[(deck name, card)]: the names the decklist prints (front face) paired with their cards."""
    return list(zip(info["names"], [c for c in (info["card"], info.get("partner")) if c]))


def pick_deck(index, info, cards, chosen=None, taste=None):
    """Auto-pick art for the commander(s) and every card. cards = [(name, oracle_id)].

    chosen = {name: printing} the player already set; those are kept and the commander's anchors the rest.
    Returns {name: printing-with-reasons}; just `chosen` if the index isn't built."""
    chosen = chosen or {}
    if not index.available():
        return dict(chosen)
    yours = taste.art_picks() if taste else {}
    artists = taste.artist_counts() if taste else {}
    cmdrs = commanders(info)
    precon, home = index.precon_arts(set(info["names"]) | {c["name"] for _, c in cmdrs})
    out = {}
    base = make_context(info, None, precon, home, yours, artists)
    for name, c in cmdrs:
        out[name] = chosen.get(name) or pick(index.printings(c["oracle_id"]), base, c["oracle_id"], name)
    anchor = out.get(info["names"][0])
    ctx = make_context(info, anchor, precon, home, yours, artists)
    for name, oid in cards:
        if name in out:
            continue
        out[name] = chosen.get(name) or pick(index.printings(oid), ctx, oid, name)
    return {k: v for k, v in out.items() if v}


def public(p, best_id=None, current_id=None):
    """What the browser gets for one printing."""
    return {"id": p["scryfall_id"], "illustration_id": p["illustration_id"], "set": p["set_code"],
            "set_name": p.get("set_name"), "number": p.get("collector_number"),
            "year": (p.get("released_at") or "")[:4], "artist": p.get("artist"), "image": p.get("image"),
            "badges": badges(p), "reasons": p.get("reasons") or [], "score": p.get("score"),
            "best": p["scryfall_id"] == best_id, "current": p["scryfall_id"] == current_id}
