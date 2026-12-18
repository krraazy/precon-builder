"""Flavor evaluation for commander-first decks: checkable evidence, not opinions.

What the research (docs/research/PRECON_RESEARCH.md) says a card can carry a concept through, and what this module
checks in card data:
  rules         the card's rules text uses one of the concept's actions or objects (a mechanical metaphor proxy)
  direct        name or flavor text names the commander
  speaker       the flavor text is spoken by the commander or one of the concept's characters
  name          the card's name contains a concept term
  flavor_text   some printing's flavor text mentions a concept term
  type          the type line contains a type that belongs to the concept (never a link on its own)
  home_setting  the card was first printed in the commander's home setting
  art_tag       Scryfall's (community-curated) art tags show a concept subject
and baggage: the card names, types or quotes something the concept contradicts (Phyrexian Mites in a world without
Phyrexia, Atarka in a deck about rebelling against her).

Also: pool depth per job before a direction is chosen (grade_direction), the chance the deck's key cards show up
(consistency), and a deck-level audit (audit_deck). Pure code: no Claude calls; network only for art tags.

Weights: PROPOSED_WEIGHTS are the methodology's proposals (FLAVOR_DESIGN_METHODOLOGY.md §4). WEIGHTS are those
refit by scripts/calibrate_flavor.py --fit against 833 hand-audited cards from 11 official precons (held-out rank
correlation 0.62 -> 0.69; see docs/research/CALIBRATION.md). The fit says: a first printing in the home setting is the
strongest signal, a shared creature type alone is weak, and a keyword in rules text is only a proxy for a real
mechanical metaphor (which needs judgment). art_tag had no data in the fit and keeps its proposed weight.
"""
import functools
import math
import os
import re
import sqlite3

from . import builder, net, roles

ARTS_DB = os.path.join(net.DATA, "arts.db")

PROPOSED_WEIGHTS = {
    "rules": 3.0, "direct": 3.0, "speaker": 2.0, "name": 1.0, "flavor_text": 1.0, "type": 2.0,
    "home_setting": 2.0, "art_tag": 1.5, "baggage": -2.0,
}
WEIGHTS = {  # calibrated 2026-10-13, scripts/calibrate_flavor.py --fit
    "rules": 1.0, "direct": 1.5, "speaker": 1.0, "name": 2.0, "flavor_text": 1.5, "type": 0.5,
    "home_setting": 4.0, "art_tag": 1.5, "baggage": -2.0,
}
CHANNELS = list(WEIGHTS)[:-1]
MAX_REGEX = 200
SPEAKER_RX = re.compile(r"[—–]\s*([^\n—–]{2,80}?)\s*$")


# ------------------------------------------------------------------------------------------ concept
def make_concept(commander, sets=(), families=(), terms=(), types=(), excluded=(), art_tags=(), characters=()):
    """The concept shape the evaluator works on. Terms may be strings or {term, kind} dicts."""
    def norm(xs, key):
        return [x if isinstance(x, dict) else {key: x} for x in xs]
    return {"commander": commander, "setting": {"sets": [s.upper() for s in sets],
                                                "families": [f.upper() for f in families]},
            "terms": norm(terms, "term"), "types": list(types), "excluded": norm(excluded, "term"),
            "art_tags": list(art_tags), "characters": list(characters)}


def _term_rx(term):
    """Word-boundary, case-insensitive, tolerant of plurals ("Dragon" matches "Dragons", "pizza" matches "pizzas")."""
    t = re.escape(term.strip())
    return re.compile(r"(?<![\w'])%s(?:s|es)?(?![\w'])" % t, re.I)


@functools.lru_cache(maxsize=4096)
def _rx(term):
    return _term_rx(term)


def _short(name):
    return (name or "").split(" // ")[0].split(",")[0].strip()


# ------------------------------------------------------------------------------------------ printings
class Printings:
    """Flavor text and first-printing setting per card, from data/arts.db (scripts/fetch_arts.py). Optional."""

    def __init__(self, path=ARTS_DB):
        self.path = path
        self.ok = os.path.exists(path)
        self._flavor, self._origin = {}, {}

    def _load(self, oracle_id):
        if oracle_id in self._flavor:
            return
        flavors, origin = [], None
        if self.ok and oracle_id:
            con = sqlite3.connect("file:%s?mode=ro" % self.path, uri=True)
            try:
                rows = con.execute("SELECT set_code, set_family, released_at, flavor_text FROM arts "
                                   "WHERE oracle_id=? ORDER BY released_at", (oracle_id,)).fetchall()
            finally:
                con.close()
            flavors = [r[3] for r in rows if r[3]]
            if rows:
                origin = {"set": (rows[0][0] or "").upper(), "family": (rows[0][1] or "").upper()}
        self._flavor[oracle_id], self._origin[oracle_id] = flavors, origin

    def flavor_texts(self, oracle_id):
        self._load(oracle_id)
        return self._flavor[oracle_id]

    def origin(self, oracle_id):
        self._load(oracle_id)
        return self._origin[oracle_id]


# ------------------------------------------------------------------------------------------ per card
def resonance(card, concept, printing=None, art_hits=None, printings=None):
    """Code-verified thematic evidence for one card. `printing` (optional) pins the flavor text to one printing, e.g.
    the art the deck will export; otherwise every printing's flavor text counts. Returns channels, baggage and score."""
    name = card.get("name") or ""
    tl = card.get("type_line") or ""
    oracle = card.get("oracle_text") or ""
    printings = printings or Printings()
    if printing is not None:
        flavors = [printing.get("flavor_text")] if printing.get("flavor_text") else []
    else:
        flavors = printings.flavor_texts(card.get("oracle_id"))
    speakers = [m.group(1).strip() for f in flavors for m in [SPEAKER_RX.search(f.strip())] if m]
    channels, seen = [], set()

    def hit(channel, match):
        if channel not in seen:
            seen.add(channel)
            channels.append({"channel": channel, "match": match})

    cmdr = _short(concept.get("commander"))
    people = [cmdr] + list(concept.get("characters") or [])
    for p in people:
        if not p or p == name:
            continue
        if _rx(p).search(name) or any(_rx(p).search(f) for f in flavors):
            if p == cmdr:
                hit("direct", p)
        if any(_rx(p).search(s) for s in speakers):
            hit("speaker", p)
    for t in concept.get("terms") or []:
        term = t["term"]
        rx = _rx(term)
        if rx.search(name):
            hit("name", term)
        if rx.search(oracle.replace(name, "")):
            hit("rules", term)
        if any(rx.search(f) for f in flavors):
            hit("flavor_text", term)
    for ty in concept.get("types") or []:
        if _rx(ty).search(tl.split("—", 1)[-1] if "—" in tl else tl):
            hit("type", ty)
            break
    setting = concept.get("setting") or {}
    origin = printings.origin(card.get("oracle_id"))
    if origin and (origin["set"] in setting.get("sets", []) or origin["family"] in setting.get("families", [])):
        hit("home_setting", origin["set"])
    for tag, names in (art_hits or {}).items():
        if name in names:
            hit("art_tag", tag)
            break

    baggage = []
    for x in concept.get("excluded") or []:
        rx = _rx(x["term"])
        for where, text in (("name", name), ("type", tl), ("speaker", " / ".join(speakers)),
                            ("flavor_text", " / ".join(flavors)), ("rules", oracle)):
            if text and rx.search(text):
                baggage.append({"term": x["term"], "where": where, "why": x.get("why")})
                break
    score = sum(WEIGHTS[c["channel"]] for c in channels) + WEIGHTS["baggage"] * len(baggage)
    return {"channels": channels, "baggage": baggage, "score": round(score, 2)}


# ------------------------------------------------------------------------------------------ directions
def compile_filter(f):
    """Design mode's query filter {oracle?, type?, name?, flavor?: regex, cmc_max?} -> predicate, or raise ValueError."""
    parts = {}
    for key in ("oracle", "type", "name", "flavor"):
        if f.get(key):
            if len(f[key]) > MAX_REGEX:
                raise ValueError("regex over %d chars" % MAX_REGEX)
            try:
                parts[key] = re.compile(f[key], re.I)
            except re.error as e:
                raise ValueError("bad regex %r: %s" % (f[key], e))
    if not parts:
        raise ValueError("filter has no regex")
    cmc_max = f.get("cmc_max")
    return parts, cmc_max


def _matches(card, parts, cmc_max, printings):
    if cmc_max is not None and (card.get("cmc") or 0) > cmc_max:
        return False
    if "oracle" in parts and not parts["oracle"].search(card.get("oracle_text") or ""):
        return False
    if "type" in parts and not parts["type"].search(card.get("type_line") or ""):
        return False
    if "name" in parts and not parts["name"].search(card.get("name") or ""):
        return False
    if "flavor" in parts and not any(parts["flavor"].search(t) for t in printings.flavor_texts(card["oracle_id"])):
        return False
    return True


def grade_direction(cdb, info, queries, bracket=2, max_price=25.0, concept=None, edhrec_top=None, sample=8,
                    printings=None, front=30):
    """Measured pool depth for a direction BEFORE it is chosen (method CP3). queries: [{job, filter, ...}].
    Returns per-job depth and sample, baggage share over the pool, and distinct share: of the `front` most-played
    cards in the pool (the ones a builder reaches for first), how many are outside the EDHREC top list."""
    printings = printings or Printings()
    limitations = [] if printings.ok else ["data/arts.db missing: flavor filters and home setting are off"]
    jobs, everyone = {}, {}
    compiled = []
    for q in queries:
        try:
            compiled.append((q.get("job") or "theme", *compile_filter(q.get("filter") or {})))
        except ValueError as e:
            limitations.append("query for %s skipped: %s" % (q.get("job"), e))
    if not compiled:
        return {"jobs": {}, "pool_depth": 0, "baggage_share": 0.0, "distinct_share": 0.0,
                "limitations": limitations}
    for card in cdb.by_id.values():
        if roles.is_land(card) or not builder.card_allowed(cdb, card, info, bracket, max_price):
            continue
        for job, parts, cmc_max in compiled:
            if _matches(card, parts, cmc_max, printings):
                jobs.setdefault(job, []).append(card)
                everyone[card["oracle_id"]] = card
    out = {}
    for job, cards in jobs.items():
        cards.sort(key=lambda c: c.get("edhrec_rank") or 99999)
        out[job] = {"depth": len(cards), "sample": [c["name"] for c in cards[:sample]]}
    for q in queries:
        out.setdefault(q.get("job") or "theme", {"depth": 0, "sample": []})
    pool = list(everyone.values())
    bag = sum(1 for c in pool if concept and resonance(c, concept, printings=printings)["baggage"])
    top = set(edhrec_top or [])
    lead = sorted(pool, key=lambda c: c.get("edhrec_rank") or 99999)[:front]
    distinct = sum(1 for c in lead if c["name"] not in top)
    return {"jobs": out, "pool_depth": len(pool),
            "baggage_share": round(bag / len(pool), 3) if pool and concept else 0.0,
            "distinct_share": round(distinct / len(lead), 3) if lead else 0.0, "limitations": limitations}


# ------------------------------------------------------------------------------------------ deck
def consistency(deck, key_names, seen=10, library=99):
    """P(at least one key card among the first `seen` cards of a `library`-card deck): hypergeometric, no mulligans.
    seen=10 = opening hand plus three draws on the play. The commander starts in the command zone, so it isn't counted."""
    keys = {n for n in key_names}
    k = sum(e.get("qty", 1) for e in deck if e["name"] in keys)
    k = min(k, library)
    if k <= 0:
        return 0.0
    return round(1 - math.comb(library - k, seen) / math.comb(library, seen), 3)


def audit_deck(deck, concept, key_names, edhrec_top=None, coverage_target=0.6, t_scores=None, printings=None,
               art_hits=None, consistency_floor=0.6):
    """Deck-level flavor audit (method CP7). deck: entries with name, qty, slot, card (fill_deck shape).
    t_scores (optional): {name: 0-5 thematic score from a scorer}; a card counts as on-concept with T >= 3 or at least
    one code-verified channel. Returns metrics plus pass/reasons; nothing here can veto legality checks."""
    printings = printings or Printings()
    rows, baggage = [], []
    for e in deck:
        c = e.get("card") or {}
        if e.get("slot") == "land" or "Basic" in (c.get("type_line") or ""):
            continue
        r = resonance(c, concept, printings=printings, art_hits=art_hits)
        t = (t_scores or {}).get(e["name"])
        on = bool(r["channels"]) or (t is not None and t >= 3)
        rows.append({"name": e["name"], "on_concept": on, "channels": [x["channel"] for x in r["channels"]],
                     "score": r["score"], "t": t})
        baggage += [dict(b, card=e["name"]) for b in r["baggage"]]
    n = len(rows) or 1
    coverage = round(sum(r["on_concept"] for r in rows) / n, 3)
    top = set(edhrec_top or [])
    distinct = round(sum(1 for r in rows if r["name"] not in top) / n, 3) if top else None
    cons = consistency(deck, key_names)
    reasons = []
    if coverage < coverage_target - 0.15:
        reasons.append("coverage %.0f%% is more than 15 points under the %.0f%% target" % (100 * coverage,
                                                                                         100 * coverage_target))
    if cons < consistency_floor:
        reasons.append("key cards show up in the first 10 cards only %.0f%% of games" % (100 * cons))
    if baggage:
        reasons.append("%d card(s) carry baggage: %s" % (len(baggage), ", ".join(sorted({b["card"] for b in baggage}))))
    return {"coverage": coverage, "coverage_target": coverage_target, "consistency": cons, "baggage": baggage,
            "distinct_share": distinct, "cards": rows, "pass": not reasons, "reasons": reasons,
            "rubric_inputs": {"coverage": coverage, "consistency": cons, "baggage": len(baggage),
                              "distinct_share": distinct, "mean_resonance": round(sum(r["score"] for r in rows) / n, 2)}}


# ------------------------------------------------------------------------------------------ art tags
TAG_RX = re.compile(r"^[a-z0-9][a-z0-9-]{0,40}$")


def art_tag_hits(tag, color_identity="WUBRG", cache_days=30, max_pages=6):
    """Names of cards whose art Scryfall's taggers tagged `tag` (community-curated), within a color identity.
    Network on first use, cached under data/cache. Returns an empty set on failure."""
    tag = tag.strip().lower()
    if not TAG_RX.match(tag):
        raise ValueError("art tag must be lowercase letters, digits and dashes: %r" % tag)
    q = "art:%s id<=%s game:paper" % (tag, color_identity or "C")
    page = net.get_json("https://api.scryfall.com/cards/search", {"q": q, "unique": "cards"}, cache_days=cache_days)
    names = set()
    for _ in range(max_pages):
        if not page:
            break
        names |= {c["name"] for c in page.get("data", [])}
        page = net.get_json(page["next_page"], cache_days=cache_days) if page.get("has_more") else None
    return names
