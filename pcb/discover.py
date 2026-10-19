"""Step 2 of Design mode: gather candidates through seven independent pipelines so no single source writes the deck.

  A Proven      EDHREC inclusion          D Interaction  Claude's rules-text queries on every legal card
  B Association EDHREC lift               E Alternatives role cards, theme-matching ones (role compressors) first
  C Themes      EDHREC theme subpages     F Flavor       Claude's flavor queries + the commander's set family
  G Resilience  only when the deck is built around one type (main_types): cards that protect it and wipes that
                spare it, on top of the cap

Each card remembers every pipeline that found it. EDHREC numbers ride along as evidence for the scorer (pcb.curate);
nothing here produces a score, and edhrec_rank only orders query matches so the most-played come first.
"""
import itertools
import os
import re
import sqlite3

from . import builder, directions, edhrec, net, roles

ARTS_DB = os.path.join(net.DATA, "arts.db")
CAP = 220
PER_QUERY = 15
QUOTA = {"A": 50, "B": 40, "C": 30, "F": 30}
E_ROLES = {"ramp": 12, "draw": 12, "removal": 12, "protection": 6, "wipe": 6}
ORDER = ["A", "B", "C", "D", "E", "F", "G"]
NAMES = {"A": "proven", "B": "association", "C": "theme", "D": "interaction", "E": "alternative", "F": "flavor",
         "G": "resilience"}
G_QUOTA = 10
# Share of the nonland candidates that makes a deck "built around" a type. WotC's 2023+ precons run artifacts at a
# median 19% (p90 43%) and enchantments at 8% (p90 21%). Hypotheses: tune on dev commanders only.
MAIN_TYPE_SHARE = {"artifact": 1 / 3, "enchantment": 1 / 4}
# Subtypes the builder's tribal: tag can pick up that no "choose a creature type" card can name (Ygra -> tribal:Food)
NOT_CREATURE_TYPES = {"Food", "Treasure", "Clue", "Equipment", "Vehicle", "Blood", "Gold", "Map", "Powerstone",
                      "Incubator", "Junk", "Aura", "Saga", "Class", "Role", "Shrine", "Cartouche", "Curse"}
SHIELD = r"(?:indestructible|hexproof|shroud|protection from|can't be destroyed)"
EVERY_PERMANENT = re.compile(r"\b(?:other )?(?:nonland )?permanents you control\b[^.]{0,30}?\b(?:have|gain)\b"
                             r"[^.]{0,40}indestructible", re.I)
NOT_CHOSEN_TYPE = re.compile(r"creatures? (?:that )?(?:isn't|aren't) (?:of )?the chosen (?:creature )?type", re.I)
FIELDS = ("oracle", "type", "name", "flavor")
MAX_REGEX = 200
# A quantified group that itself contains + or * ("(\w+\s?)+") can backtrack for minutes on one card.
NESTED = re.compile(r"\((?:\?:)?[^()]*[+*][^()]*\)[+*{]")


# Watermarks that mark an event, a product, a mechanic or the set itself, not a story group
NOT_FACTIONS = {"set", "wotc", "planeswalker", "dci", "fnm", "arena", "grandprix", "conspiracy", "foretell", "colorpie",
                "judgeacademy", "magicfest", "protour", "junior", "mtg", "herospath"}
FACTION_WORDS = {"firenation": "Fire Nation", "earthkingdom": "Earth Kingdom", "watertribe": "Water Tribe",
                 "airnomads": "Air Nomads", "leagueofdastardlydoom": "League of Dastardly Doom",
                 "orderofthewidget": "Order of the Widget", "agentsofsneak": "Agents of S.N.E.A.K.",
                 "crossbreedlabs": "Crossbreed Labs", "goblinexplosioneers": "Goblin Explosioneers",
                 "cutiemark": "Cutie Mark"}


def faction_label(mark):
    return FACTION_WORDS.get(mark) or mark.title()


class FlavorIndex:
    """Flavor text, each card's world and its faction watermarks from data/arts.db (scripts/fetch_arts.py); empty but
    usable without it.

    A card's world is the set family of its first printing in an expansion, or in a Commander set that belongs to an
    expansion (ZNC -> ZNR). Core sets, masters, Secret Lair, promos and standalone Commander products (C15) are not
    worlds, so a reprint product never becomes a commander's home and Sol Ring belongs to no world."""

    def __init__(self, path=ARTS_DB):
        self.available = os.path.exists(path)
        self.flavor, self.family_of_set, self.families = {}, {}, {}
        self._origin, self._world_members, self._factions = {}, {}, {}
        if not self.available:
            return
        con = sqlite3.connect(path)
        first = {}
        try:
            if "watermark" in {r[1] for r in con.execute("PRAGMA table_info(arts)")}:  # arts.db built 2026-10-19 on
                for oid, mark in con.execute("SELECT oracle_id, watermark FROM arts WHERE watermark IS NOT NULL"):
                    if oid and mark not in NOT_FACTIONS:
                        self._factions.setdefault(oid, set()).add(mark)
            for oid, text, set_code, fam, set_type, released in con.execute(
                    "SELECT oracle_id, flavor_text, set_code, set_family, set_type, released_at FROM arts"):
                if text:
                    self.flavor.setdefault(oid, set()).add(text)
                if set_code and fam:
                    self.family_of_set[set_code.upper()] = fam.upper()
                    self.families.setdefault(fam.upper(), set()).add(oid)
                if not oid:
                    continue
                when = released or "9999"
                if oid not in first or when < first[oid][0]:
                    first[oid] = (when, set_code, fam, set_type)
                if is_world(set_code, fam, set_type) and (oid not in self._origin or when < self._origin[oid][0]):
                    self._origin[oid] = (when, (fam or "").upper())
        finally:
            con.close()
        # a world only if the card's very first printing was in one (a later Commander reprint doesn't count)
        self._origin = {oid: w for oid, (when, w) in self._origin.items() if first[oid][0] >= when}
        for oid, w in self._origin.items():
            self._world_members.setdefault(w, set()).add(oid)

    def origin(self, oid):
        """The card's world (a set family code), or None."""
        return self._origin.get(oid)

    def factions(self, oid):
        """The card's faction watermarks across its printings (orzhov, abzan, phyrexian, firenation...)."""
        return set(self._factions.get(oid) or ())

    def world_members(self, family):
        return self._world_members.get((family or "").upper(), set())

    def flavor_text(self, oid):
        return " / ".join(sorted(self.flavor.get(oid, ())))


def is_world(set_code, family, set_type):
    """Expansions are worlds; a Commander set is one only when it belongs to an expansion's family."""
    if set_type == "expansion":
        return True
    return set_type == "commander" and bool(family) and (family or "").upper() != (set_code or "").upper()


def compile_filter(f):
    """{"oracle": regex, ...} -> (compiled filter, None) or (None, reason it was skipped)."""
    out = {}
    for k in FIELDS:
        pat = (f or {}).get(k)
        if not pat:
            continue
        if len(pat) > MAX_REGEX:
            return None, "%s regex is over %d characters" % (k, MAX_REGEX)
        if NESTED.search(pat):
            return None, "%s regex has nested repetition, which can hang the search" % k
        try:
            out[k] = re.compile(pat, re.I)
        except re.error as e:
            return None, "%s regex doesn't compile (%s)" % (k, e)
    if not out:
        return None, "no regex given"
    cmc = (f or {}).get("cmc_max")
    out["cmc_max"] = cmc if isinstance(cmc, int) else None
    return out, None


def matches(card, filt, flavor):
    if filt.get("cmc_max") is not None and (card.get("cmc") or 0) > filt["cmc_max"]:
        return False
    fields = {"oracle": card.get("oracle_text") or "", "type": card.get("type_line") or "", "name": card["name"],
              "flavor": flavor.flavor_text(card["oracle_id"])}
    return all(rx.search(fields[k]) for k, rx in filt.items() if k in FIELDS)


def new_entry(cdb, card):
    """A pool entry for a card EDHREC never showed us, shaped like builder.candidate_pool's entries."""
    r = cdb.roles(card)
    return {"card": card, "name": card["name"], "bracket_incl": 0.0, "all_incl": 0.0, "theme_incl": 0.0,
            "synergy": 0.0, "theme_synergy": 0.0, "text_match": 0, "why": [], "lift": 0.0, "incl_best": 0.0,
            "roles": r, "primary": roles.primary_role(r), "staple_rate": 0.0, "low_data": False,
            "in_precons": 1 if cdb.precon_appearances.get(card["oracle_id"]) else 0, "score": 0.0}


def _interleave(lists):
    out, seen = [], set()
    for row in itertools.zip_longest(*lists):
        for item in row:
            if item and item[0]["name"] not in seen:
                seen.add(item[0]["name"])
                out.append(item)
    return out


def merge(lists, cap=CAP):
    """Round-robin by rank across pipelines (A1, B1, ... F1, A2, ...) up to the cap, so each gets a fair share.
    Every card keeps every pipeline that found it, even ones whose turn came after the card was taken."""
    prov = {}
    for k in ORDER:
        for e, detail in lists.get(k, []):
            prov.setdefault(e["name"], []).append({"pipeline": k, "name": NAMES[k], "detail": detail})
    out, seen = [], set()
    for row in itertools.zip_longest(*(lists.get(k, []) for k in ORDER)):
        for item in row:
            if item and item[0]["name"] not in seen and len(out) < cap:
                seen.add(item[0]["name"])
                out.append(dict(item[0], pipelines=prov[item[0]["name"]]))
    return out


def _front(card):
    return (card.get("type_line") or "").split("//")[0]


def main_types(info, candidates):
    """What the deck is built around, as [(word, why)]: artifact or enchantment when its share of the nonland
    candidates reaches MAIN_TYPE_SHARE, and each creature type the commander's tribal: mechanics name. Creatures in
    general never count: creature decks already get mass creature protection from pipelines A, B and E."""
    cards = [e["card"] for e in candidates if "Land" not in _front(e["card"])]
    out = []
    for t, share in MAIN_TYPE_SHARE.items():
        n = sum(t.capitalize() in _front(c) for c in cards)
        if cards and n / len(cards) >= share:
            out.append((t, "%d%% of the candidates are %ss" % (round(100 * n / len(cards)), t)))
    for m in info.get("mechanics") or []:
        tribe = m.split(":", 1)[1] if m.startswith("tribal:") else ""
        if tribe and tribe not in NOT_CREATURE_TYPES:
            out.append((tribe, "the commander's creature type"))
    return out


def _plural(word):
    w = re.escape(word)
    return "%ss|%sves" % (w, re.escape(word[:-1])) if word.lower().endswith("f") else w + "s"


def resilience(cdb, info, legal, entry, candidates):
    """Pipeline G: when the deck is built around one type (main_types), the legal cards that protect it ("artifacts
    you control have indestructible"), wipes that spare it ("each nonartifact creature", "creatures that aren't of the
    chosen type") and, for artifact and enchantment decks, cards that make every permanent you control indestructible.
    Indestructible turns the deck's own destroy and damage wipes one-sided (Darksteel Forge with Blasphemous Act).
    Each list in legal's order (EDHREC rank), interleaved, up to G_QUOTA. Returns ([(entry, detail)], main types)."""
    mains = main_types(info, candidates)
    if not mains:
        return [], mains
    rules = [(word, why, word not in MAIN_TYPE_SHARE,
              re.compile(r"\b(?:other )?(?:%s|%s creatures) you control\b[^.]{0,30}?\b(?:have|has|gain|gains)\b"
                         r"[^.]{0,40}%s" % (_plural(word), re.escape(word), SHIELD), re.I),
              re.compile(r"\b(?:all|each) non-?%s\b" % re.escape(word), re.I)) for word, why in mains]
    protect, spare = [], []
    for c in legal:
        text = c.get("oracle_text") or ""
        wipe = "wipe" in cdb.roles(c)
        for word, why, tribe, protects, spares in rules:
            if protects.search(text):
                protect.append((entry(c), "protects %ss (%s)" % (word, why)))
                break
            if wipe and (spares.search(text) or (tribe and NOT_CHOSEN_TYPE.search(text))):
                spare.append((entry(c), "a wipe that spares %ss (%s)" % (word, why)))
                break
    every = []
    if any(word in MAIN_TYPE_SHARE for word, _ in mains):  # a one-type deck: indestructible for everything, last
        every = [(entry(c), "makes every permanent you control indestructible") for c in legal
                 if EVERY_PERMANENT.search(c.get("oracle_text") or "")]
    return _interleave([protect, spare, every])[:G_QUOTA], mains


def _theme_pipeline(info, brief, entry, eligible, fetch_theme, limitations):
    d = directions.chosen(brief.get("directions"))
    text = " ".join([d.get("summary") or ""] + directions.package_names(d)
                    + ((brief.get("brief") or {}).get("secondary_themes") or [])).lower()
    themes = info.get("themes") or []
    picks = [t for t in themes if t["name"].lower() in text or t["slug"].replace("-", " ") in text][:2]
    if not picks:
        if themes:
            limitations.append("No EDHREC theme matched the chosen direction, so the theme pipeline found nothing.")
        return []
    lists = []
    for t in picks:
        page = fetch_theme(info["slug"], t["slug"])
        if not page:
            limitations.append("EDHREC theme page %r didn't load." % t["name"])
            continue
        hits = []
        for v in sorted(page["cards"].values(), key=lambda v: -(v.get("inclusion") or 0)):
            c = eligible(v["name"])
            if c:
                hits.append((entry(c), "%d%% of %s decks" % (round(100 * (v.get("inclusion") or 0)), t["name"])))
        lists.append(hits)
    return _interleave(lists)[:QUOTA["C"]]


def discover(cdb, model, info, brief, bracket=2, max_price=25.0, flavor=None, base_pool=None, fetch_theme=None):
    flavor = flavor if flavor is not None else FlavorIndex()
    fetch_theme = fetch_theme or edhrec.commander_page
    limitations = []
    base = base_pool if base_pool is not None else builder.candidate_pool(cdb, model, info, None, bracket, max_price)
    by_name = {e["name"]: e for e in base}

    def entry(card):
        return by_name.get(card["name"]) or new_entry(cdb, card)

    def allowed(card):
        return card is not None and not roles.is_land(card) and builder.card_allowed(cdb, card, info, bracket,
                                                                                      max_price)

    def eligible(name):
        c = cdb.by_name.get((name or "").lower())
        return c if allowed(c) else None

    legal = sorted((c for c in cdb.by_id.values() if allowed(c)), key=lambda c: c.get("edhrec_rank") or 99999)

    compiled = {p: [] for p in ("interaction", "alternative", "flavor")}
    for q in brief.get("queries") or []:
        filt, err = compile_filter(q.get("filter"))
        if err:
            limitations.append("Skipped a %s query (%s): %s" % (q.get("pipeline"), q.get("why") or "no reason", err))
            continue
        if "flavor" in filt and not flavor.available:
            limitations.append("No data/arts.db, so a flavor-text query matched nothing (%s)." % (q.get("why") or ""))
        compiled.setdefault(q.get("pipeline"), []).append((q, filt))

    def run(q, filt, cards):
        hits = []
        for c in cards:
            if matches(c, filt, flavor):
                hits.append((entry(c), "query: %s" % (q.get("why") or q.get("job") or "")))
                if len(hits) == PER_QUERY:
                    break
        return hits

    nonland = [e for e in base if e["primary"] != "land"]
    lists = {"A": [(e, "in %d%% of decks" % round(100 * e["incl_best"]))
                   for e in sorted(nonland, key=lambda e: -e["incl_best"]) if e["incl_best"] > 0][:QUOTA["A"]]}
    in_a = {e["name"] for e, _ in lists["A"]}
    lists["B"] = [(e, "lift %.1f" % e["lift"]) for e in sorted(nonland, key=lambda e: -e["lift"])
                  if e["lift"] > 0 and e["name"] not in in_a][:QUOTA["B"]]
    lists["C"] = _theme_pipeline(info, brief, entry, eligible, fetch_theme, limitations)
    lists["D"] = _interleave([run(q, f, legal) for q, f in compiled["interaction"]])

    theme_filters = [f for _, f in compiled["interaction"] + compiled["alternative"]]
    per_role = []
    for role, n in E_ROLES.items():
        cards = [c for c in legal if role in cdb.roles(c)]
        comp = [c for c in cards if any(matches(c, f, flavor) for f in theme_filters)]
        comp_ids = {c["oracle_id"] for c in comp}
        picked = (comp + [c for c in cards if c["oracle_id"] not in comp_ids])[:n]
        per_role.append([(entry(c), "%s that also fits the theme" % role if c["oracle_id"] in comp_ids
                          else "%s option" % role) for c in picked])
    lists["E"] = _interleave(per_role)

    world = flavor.origin(info["card"]["oracle_id"]) if flavor.available else None
    if world:  # cards first printed in the commander's world (one definition, shared with grounding)
        members = flavor.world_members(world)
        family = [c for c in legal if c["oracle_id"] in members]
    else:  # no arts.db: the card DB's own set, as before
        world = (info["card"].get("set_code") or "").upper()
        family = [c for c in legal if (c.get("set_code") or "").upper() == world] if flavor.available is False else []
    lists["F"] = _interleave([run(q, f, legal) for q, f in compiled["flavor"]]
                             + [[(entry(c), "from the commander's world (%s)" % world)
                                 for c in family[:QUOTA["F"]]]])[:QUOTA["F"]]

    candidates = merge(lists)
    lists["G"], _ = resilience(cdb, info, legal, entry, candidates)
    if lists["G"]:  # on top of the cap and after it: every other card keeps its place, G adds to their provenance
        every = {e["name"]: e for e in merge(lists, cap=sum(len(v) for v in lists.values()))}  # uncapped
        have = {e["name"] for e in candidates}
        candidates = [every[e["name"]] for e in candidates] + [every[e["name"]] for e, _ in lists["G"]
                                                               if e["name"] not in have]
    return {"candidates": candidates, "limitations": limitations, "base_pool": base,
            "counts": {k: len(lists.get(k, [])) for k in ORDER}}
