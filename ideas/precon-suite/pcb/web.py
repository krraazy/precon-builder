"""The card web: what each card produces and consumes, and how the cards in a deck feed each other (2026-10-19).

The commander-centred scores (EDHREC synergy, engine levers, the trigger reader) only ask "does this card fit the
commander?": a star. A deck feels like a web when its cards also feed each other: a sac outlet makes deaths that
Blood Artist drains with, a Pawn of Ulamog makes bodies the outlet eats. Code only: rules over each card's own text
(reminder text stripped) plus Scryfall Tagger tags. No popularity input, no AI.

tags(cdb, card)        {"produces", "consumes", "hates"}: resources from the vocabulary below
link(a, b)             {resource: weight} where a produces what b consumes
gain(c, deck)          what adding c adds to a deck: edges to the cards already there, diminishing per resource so one
                       package can't swallow the deck, a bonus for loops (a feeds b and b feeds a), minus anti-synergy
metrics(cdb, deck, info)  connected share, loops, hub share, edges, packages: the same numbers for WotC's precons in
                       data/web_model.json (scripts/analyze_web.py), so a deck is compared with real ones
"""
import collections
import functools
import json
import os
import re

from . import engine, net

MODEL_PATH = os.path.join(net.DATA, "web_model.json")

RESOURCES = {
    "creature_tokens": "bodies (creature tokens and creatures entering)",
    "artifact_tokens": "Treasure, Clue, Food and other artifact tokens",
    "creature_dies": "creatures dying",
    "etb": "enter-the-battlefield triggers (blink)",
    "graveyard": "cards in your graveyard",
    "plus_counters": "+1/+1 counters",
    "spells_cast": "instants and sorceries cast",
    "cards_drawn": "cards drawn",
    "lifegain": "life gained",
    "lands": "lands entering (landfall)",
    "mana": "extra mana (X spells)",
    "combat": "attacks and combat damage",
    "team_combat": "evasion, pumps and extra combats for your whole team",
}
WEIGHT = dict.fromkeys(RESOURCES, 1.0)
WEIGHT.update(mana=0.5, combat=0.75, team_combat=0.75)  # generic: every rock feeds every X spell, every flyer every Bident
DECAY = 0.6  # the k-th partner through one resource adds DECAY**(k-1)
LOOP = 0.5   # per partner that also feeds this card back, up to MAX_LOOPS
MAX_LOOPS = 3
ANTI = 1.0   # per card a hate card works against, up to 3

_COUNT = r"(?:a|an|one|two|three|four|five|six|seven|eight|nine|ten|x|\d+|that many|half)"
_SELF = r"(?:this creature|this permanent|this enchantment|this artifact|cardname|it)"
_PRODUCES = {
    "creature_tokens": r"\bcreate\b[^.]*\bcreature tokens?\b|\b(?:amass|fabricate|populate|myriad|embalm|eternalize|"
                       r"encore|living weapon|job select)\b|\bfor mirrodin!",
    "artifact_tokens": r"\bcreate\b[^.]*\b(?:treasure|clue|food|blood|map|powerstone|gold|junk|incubator|artifact)\b"
                       r"[^.]*\btokens?\b|\b(?:investigate|incubate)\b",
    "creature_dies": r"\bsacrifice (?:a|another|one or more|two|three|x) (?:other )?(?:nontoken )?(?:\w+ )?creatures?\b"
                     r"|\bdestroy all creatures\b|\beach creature gets -",
    "etb": r"\bexile (?:target|another target|up to \w+ target|each)[^.]*\bcreatures? you (?:control|own)\b[^.]*"
           r"(?:,|\.)? (?:then )?return (?:it|that card|those cards|them|each)[^.]*\bto the battlefield",
    "graveyard": r"(?:^|[.\n:]\s*|,\s*|then |and )mill %s cards?\b|\byou mill\b|\b(?:surveil|dredge)\b|"
                 r"\bdraw %s cards?, then discard|\bdiscard %s cards?(?:, then draw|:)|"
                 r"\bput (?:it|them|that card|those cards|the rest) into your graveyard" % (_COUNT, _COUNT, _COUNT),
    "plus_counters": r"\bput %s (?:\w+ )?\+1/\+1 counters?|enters with %s (?:additional )?\+1/\+1 counters?|"
                     r"\b(?:proliferate|modular|evolve|graft|adapt|outlast|bolster|support|backup|training|mentor)\b"
                     % (_COUNT, _COUNT),
    "cards_drawn": r"\bdraws? %s (?:additional )?cards?\b" % _COUNT,
    "lifegain": r"\byou gain (?:\d+|x|that much|life equal)|\blifelink\b",
    "lands": r"\bput [^.]*\blands? cards?\b[^.]*onto the battlefield|\bsearch your library for [^.]*\bland cards?\b[^.]*"
             r"onto the battlefield|\bplay (?:an|two|up to \w+) additional lands?\b",
    "mana": r"\badd \{[wubrgc]\}|\badd (?:one|two|three|x) mana\b",
    "combat": r"\bcreatures you control (?:get|gain|have)[^.]*(?:flying|menace|trample|haste|can't be blocked|"
              r"double strike|\+\d)|\badditional combat phase\b",
}
_PRODUCES["team_combat"] = _PRODUCES["combat"]  # a flyer only helps itself; a card that gives the team flying helps all
_CONSUMES = {
    "creature_tokens": r"\bwhenever (?:a|another|one or more) (?:other )?(?:nontoken )?(?:\w+ )?creatures? "
                       r"(?:you control )?enters?\b|\bfor each creature you control\b|\bnumber of creatures you control\b"
                       r"|\bconvoke\b|\bcreature tokens you control\b|\btokens you control get\b",
    "artifact_tokens": r"\bsacrifice (?:an|another|two|three|x|one or more) (?:other )?artifacts?\b|\bsacrifice (?:a|an) "
                       r"(?:treasure|food|clue|blood|map)\b|\bfor each artifact you control\b|\bnumber of artifacts you "
                       r"control\b|\bwhenever (?:an|another|one or more) (?:other )?(?:nontoken )?artifacts? (?:you control"
                       r" )?enters?\b|\b(?:improvise|affinity for artifacts|metalcraft)\b|\bartifacts you control get\b",
    "creature_dies": r"\bwhenever (?:%s or )?(?:a|another|one or more|each)? ?(?:other )?(?:nontoken )?(?:\w+ )?"
                     r"creatures?(?: you control| an opponent controls)? (?:dies|die|is put into a graveyard from the "
                     r"battlefield)|\bmorbid\b|\bif a creature died this turn\b" % _SELF,
    "graveyard": r"\bfrom your graveyard\b|\bcards? in your graveyard\b|\b(?:flashback|escape|delve|unearth|disturb|"
                 r"jump-start|aftermath|retrace|threshold|delirium|undergrowth)\b",
    "plus_counters": r"\bwith (?:a|an|one or more) \+1/\+1 counters? on (?:it|them)\b|\bfor each \+1/\+1 counter\b|"
                     r"\+1/\+1 counters? (?:would be|are|is) put\b|\bproliferate\b|\bdouble the number of \+1/\+1\b|"
                     r"\bremove %s \+1/\+1 counters?\b|\bcreatures? you control with (?:a )?\+1/\+1" % _COUNT,
    "spells_cast": r"\b(?:magecraft|prowess|storm)\b|\bwhenever you cast (?:an?|your (?:first|second)) ?(?:instant|"
                   r"sorcery|noncreature)[^.]*\bspell|\bwhenever you cast or copy\b|\binstant and sorcery spells you "
                   r"cast\b",
    "cards_drawn": r"\bwhenever you draw\b|\bfor each card you(?:'ve)? drawn\b|\bwhenever a player draws\b|"
                   r"\bdraw your second card\b",
    "lifegain": r"\bwhenever you gain life\b|\bfor each 1 life you gained\b|\bif you(?:'ve)? gained (?:\d+ or more )?"
                r"life this turn\b|\blife you(?:'ve)? gained\b",
    "lands": r"\bwhenever a land (?:card )?(?:you control )?enters\b",
    "combat": r"\bwhenever (?:a|another|one or more) (?:other )?(?:\w+ )?creatures? (?:you control )?(?:attacks?|deals? "
              r"combat damage)|\bwhenever (?:equipped|enchanted) creature (?:attacks|deals combat damage)|"
              r"\bwhenever you attack\b|\b(?:ninjutsu|exalted|raid)\b",
    # its own attack trigger: another flyer doesn't help it, a card that gives the team evasion does
    "team_combat": r"\bwhenever %s (?:attacks|deals combat damage)|\b(?:battle cry|melee)\b" % _SELF,
}
_HATES = {
    "graveyard": r"\bexile all (?:cards from all )?graveyards\b|\bwould be put into a graveyard from anywhere, exile it"
                 r" instead\b|\bcards in graveyards can't\b",
}
_TAG_PRODUCES = {"sacrifice-outlet": "creature_dies", "board-wipe": "creature_dies", "blink": "etb",
                 "draw": "cards_drawn", "lifegain": "lifegain", "land-ramp": "lands", "mana-rock": "mana",
                 "mana-dork": "mana", "evasion": "combat", "extra-combat": "team_combat"}
_TAG_CONSUMES = {"sacrifice-outlet": "creature_tokens", "anthem": "creature_tokens", "reanimate": "graveyard",
                 "landfall": "lands"}
# Tagger's sacrifice-outlet and board-wipe tags also cover sacrificing a land (Harrow) and wipes that exile or bounce
# (Sunfall, Evacuation): only creatures dying count as deaths, and only a creature sacrifice eats bodies.
_SAC_RX = re.compile(r"\bsacrifices? (?:a|an|another|one or more|two|three|x|any number of|up to \w+) (?:other )?"
                     r"(?:nontoken )?(?:untapped )?([\w-]+)")
_NOT_BODIES = {"land", "lands", "artifact", "artifacts", "enchantment", "enchantments", "treasure", "treasures", "food",
               "foods", "clue", "clues", "blood", "map", "forest", "island", "swamp", "mountain", "plains", "snow",
               "basic", "nonbasic"}
_DEATHS_RX = re.compile(r"\b(?:destroy|sacrifices?)\b[^.]*\bcreatures?\b|\bcreatures?\b[^.]{0,40}\bgets? -(?:\d|x)|"
                        r"\bdamage to each\b[^.]*\bcreature")
_PRODUCES_RX = {k: re.compile(v) for k, v in _PRODUCES.items()}
_CONSUMES_RX = {k: re.compile(v) for k, v in _CONSUMES.items()}
_HATES_RX = {k: re.compile(v) for k, v in _HATES.items()}
_ETB_RX = re.compile(r"\bwhen(?:ever)? %s enters\b|\bwhen(?:ever)? %s enters or\b" % (_SELF, _SELF))
_CACHE = {}
EMPTY = {"produces": frozenset(), "consumes": frozenset(), "hates": frozenset()}


def _text(card):
    """Rules text, lowercased, reminder text dropped, the card's own name as "cardname". Unlike engine._commander_text,
    a nonlegendary card's first word isn't a nickname: Treasure Vault's "Treasure tokens" stay Treasure tokens."""
    text = card.get("oracle_text") or ""
    full = card.get("front_name") or card["name"]
    names = {card["name"], full}
    if "Legendary" in (card.get("type_line") or ""):
        names |= {engine.short_name(card), full.split()[0]}
    for n in sorted(names, key=len, reverse=True):
        if len(n) >= 4:
            text = re.sub(r"\b%s\b" % re.escape(n), "CARDNAME", text)
    text = re.sub(r"\bthis creature\b", "CARDNAME", text, flags=re.I)
    return re.sub(r"\([^)]*\)", "", text).lower()


def tags(cdb, card):
    """{"produces", "consumes", "hates"}: frozensets of resource names. Cached per card."""
    oid = card.get("oracle_id")
    if not oid:
        return EMPTY
    key = (id(cdb), oid)
    if key in _CACHE:
        return _CACHE[key]
    text = _text(card)
    front = (card.get("type_line") or "").split("//")[0]
    tagset = set(cdb.tags.get(oid, set()))
    sacs = _SAC_RX.findall(text)
    if sacs and all(w in _NOT_BODIES for w in sacs):
        tagset.discard("sacrifice-outlet")
    if not _DEATHS_RX.search(text):
        tagset.discard("board-wipe")
    prod = {r for r, rx in _PRODUCES_RX.items() if rx.search(text)} | {r for t, r in _TAG_PRODUCES.items() if t in tagset}
    cons = {r for r, rx in _CONSUMES_RX.items() if rx.search(text)} | {r for t, r in _TAG_CONSUMES.items() if t in tagset}
    if "extra-combat" in tagset:  # an extra combat helps every attack trigger, the team's and a creature's own
        prod |= {"combat", "team_combat"}
    if re.search(r"\b(?:Instant|Sorcery)\b", front):
        prod.add("spells_cast")
    if "Creature" in front and _ETB_RX.search(text):
        cons.add("etb")  # its own enter trigger: blink makes it fire again
    if "{X}" in (card.get("mana_cost") or "") or re.search(r"\{x\}[^:\n]*:", text):
        cons.add("mana")
    if "Land" in front:
        prod.discard("lands")  # a land entering is every land; only ramp that puts extra lands down counts
    hates = {r for r, rx in _HATES_RX.items() if rx.search(text)}
    out = {"produces": frozenset(prod), "consumes": frozenset(cons), "hates": frozenset(hates)}
    _CACHE[key] = out
    return out


def link(a, b):
    """{resource: weight} for each resource a produces and b consumes (a feeds b)."""
    return {r: WEIGHT[r] for r in a["produces"] & b["consumes"]}


def signature(t):
    return t["produces"], t["consumes"], t["hates"]


def gain(c, deck):
    """What adding card tags c to a deck adds to its web. deck: a list of card tags, or a Counter of their
    signature() (fill_deck keeps one: cards with the same tags are counted once, times how many there are)."""
    groups = deck if isinstance(deck, collections.Counter) else collections.Counter(signature(x) for x in deck)
    cp, cc, ch = c["produces"], c["consumes"], c["hates"]
    per = collections.Counter()
    loops = anti = 0
    for (xp, xc, xh), m in groups.items():
        out, back = cp & xc, xp & cc
        if out or back:
            for r in out | back:
                per[r] += m
            if out and back:
                loops += m
        if ch:
            anti += m * len(ch & (xc | xp))
        if xh:
            anti += m * len(xh & (cc | cp))
    score = sum(WEIGHT[r] * (1 - DECAY ** k) / (1 - DECAY) for r, k in per.items())
    return score + LOOP * min(loops, MAX_LOOPS) - ANTI * min(anti, 3)


def _nodes(cdb, deck, info):
    cmdrs = [c for c in (info.get("card"), info.get("partner")) if c]
    cards = [(e["name"], tags(cdb, e["card"]), False) for e in deck if e["slot"] != "land"]
    return cards + [(c["name"], tags(cdb, c), True) for c in cmdrs]


def metrics(cdb, deck, info):
    """The deck's web, nonland cards plus the commander:
      connected_share  share of nonland cards (not the commander) linked to 2+ other such cards
      loops            pairs of cards that feed each other both ways
      hub_share        share of all edges that touch the commander (a star is near 1)
      edges            directed edges (one per pair and resource)
      resources        {resource: {"producers", "consumers"}} among the 99
      packages         resources with 2+ producers and 2+ consumers among the 99, most cards first"""
    nodes = _nodes(cdb, deck, info)
    edges = hub = loops = 0
    neighbours = {i: set() for i, n in enumerate(nodes) if not n[2]}
    for i, (_, a, ca) in enumerate(nodes):
        for j in range(i + 1, len(nodes)):
            _, b, cb = nodes[j]
            out, back = len(link(a, b)), len(link(b, a))
            edges += out + back
            if ca or cb:
                hub += out + back
            elif out or back:
                neighbours[i].add(j)
                neighbours[j].add(i)
                loops += bool(out and back)
    cards = [n for n in nodes if not n[2]]
    resources = {}
    for _, t, _ in cards:
        for r in t["produces"]:
            resources.setdefault(r, {"producers": 0, "consumers": 0})["producers"] += 1
        for r in t["consumes"]:
            resources.setdefault(r, {"producers": 0, "consumers": 0})["consumers"] += 1
    packages = sorted((r for r, v in resources.items() if v["producers"] >= 2 and v["consumers"] >= 2),
                      key=lambda r: -(resources[r]["producers"] + resources[r]["consumers"]))
    return {"connected_share": round(sum(1 for i in neighbours if len(neighbours[i]) >= 2) / max(1, len(cards)), 3),
            "loops": loops, "hub_share": round(hub / edges, 3) if edges else 0.0, "edges": edges,
            "resources": resources, "packages": packages}


@functools.lru_cache(maxsize=1)
def reference():
    """WotC's modern precons measured the same way (scripts/analyze_web.py), or {} before that's been run."""
    try:
        with open(MODEL_PATH, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


RATIO_MIN_PACKAGES = 10  # a resource WotC packaged fewer times than this gets no verdict (a hypothesis)


def balance(resource, producers, consumers):
    """Enablers (producers) per payoff (consumer) in one package, next to WotC's p25-p75 for the same resource
    (data/web_model.json "ratios"). Each resource has its own normal: graveyard packages run ~0.4, combat ~3.6.
    flag: low = short of enablers, high = short of payoffs, None = WotC packaged it too rarely to compare."""
    ratio = round(producers / consumers, 2) if consumers else None
    ref = (reference().get("ratios") or {}).get(resource)
    if ratio is None or not ref or ref["n"] < RATIO_MIN_PACKAGES:
        return {"ratio": ratio, "range": None, "flag": None}
    lo, hi = ref["p25"], ref["p75"]
    return {"ratio": ratio, "range": [lo, hi], "flag": "ok" if lo <= ratio <= hi else "low" if ratio < lo else "high"}


def balance_line(packages):
    """One line for summary()'s packages: how many sit inside WotC's enabler/payoff range, and the ones that don't."""
    judged = [p for p in packages if p["balance"] is not None]
    if not judged:
        return "Enablers per payoff: %s" % ("no packages" if not packages else
                                            "no package WotC built often enough to compare")
    off = ["%s %d for %d (WotC %g-%g per payoff), short of %s" % (
        p["label"], p["producers"], p["consumers"], p["ratio_range"][0], p["ratio_range"][1],
        "enablers" if p["balance"] == "low" else "payoffs") for p in judged if p["balance"] != "ok"]
    unjudged = [p["label"] for p in packages if p["balance"] is None]
    return "Enablers per payoff: %d of %d inside WotC's range%s%s" % (
        len(judged) - len(off), len(judged), "; " + "; ".join(off) if off else "",
        "; not compared (WotC built too few): " + ", ".join(unjudged) if unjudged else "")


def summary(cdb, deck, info):
    """The web for the sidebar, the review and the CLI: the deck's numbers next to WotC's p25-p75, its packages
    (resources with 2+ producers and 2+ consumers) with labels and their enabler/payoff balance, and one line for
    each. The balance is a report, never a fix or a warning: 42% of WotC's own modern packages sit outside their
    resource's p25-p75, and 62 of the 75 decks have at least one that does (measured 2026-10-19)."""
    m = metrics(cdb, deck, info)
    ref = (reference().get("metrics") or {}).get("connected_share")
    lo, hi = (ref["p25"], ref["p75"]) if ref else (None, None)
    v = m["connected_share"]
    flag = "ok" if ref is None or lo <= v <= hi else "low" if v < lo else "high"
    packages = []
    for r in m["packages"]:
        pc = m["resources"][r]
        b = balance(r, pc["producers"], pc["consumers"])
        packages.append({"resource": r, "label": RESOURCES[r], "producers": pc["producers"], "consumers": pc["consumers"],
                         "ratio": b["ratio"], "ratio_range": b["range"], "balance": b["flag"]})
    line = "Web: %d%% of cards feed or use 2+ others%s; %d loop%s; %d package%s%s" % (
        round(100 * v), " (WotC precons %d-%d%%)" % (round(100 * lo), round(100 * hi)) if ref else "",
        m["loops"], "" if m["loops"] == 1 else "s", len(packages), "" if len(packages) == 1 else "s",
        ": " + ", ".join(p["label"] for p in packages[:4]) if packages else "")
    return dict(m, packages=packages, range=[lo, hi] if ref else None, flag=flag, line=line,
                balance_line=balance_line(packages))
