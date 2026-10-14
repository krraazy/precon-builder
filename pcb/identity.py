"""Step 1 of Design mode: read the commander as a designer would, before looking at any card.

One Claude call returns the Commander Identity Brief (mechanics, tone, lore, risks), three design directions (proven
engine / thematic / hybrid, the hybrid chosen unless its theme lacks support), the theme jobs the deck must staff, and
card-pool queries that pcb.discover runs on the local database. Every tone/lore claim carries a label: card-data
(printed on the card or in data we gave), model-recall (Claude's memory, unverified) or interpretation.
"""
import base64
import os
import re

from . import builder, claude, deckbrief, engine, net

CACHE_DIR = os.path.join(net.CACHE, "design")
LABELS = ["card-data", "model-recall", "interpretation"]
PIPELINES = ["interaction", "alternative", "flavor"]
CHECK_KEYS = ["uses_abilities", "pool_support", "distinctive", "gameplay_expression", "restrictions", "consistency"]
MAX_JOBS = 8
MAX_QUERIES = 12
MAX_COUNT = 30

SIGNAL_TEXT = {
    "ability": "The player is drawn to its ability.",
    "art": "The player is drawn to its art and overall vibe.",
    "lore": "The player is drawn to its character and lore.",
    "theme": "The player wants this theme: %s",
    "none": "The player gave no preference: choose a balanced direction.",
}

SYSTEM = """You are the creative lead on a Commander deck. Before anyone looks for cards, you read the commander \
and decide what the deck is about. A scorer and a curator will work from your jobs and your queries.

Work in this order.
1. Brief. What the commander rewards and enables (mechanical thesis), the verbs a player repeats, what starts the \
engine (enablers), what rewards it (payoffs), how resources circulate, natural secondary themes, and risks \
(dependencies, rules traps, play patterns that undermine it). Then identity: tone (the first impression from name, art \
and presentation), lore, and one creative interpretation of how card choices could express this commander.
Label every tone, lore and interpretation claim: "card-data" = printed on the card or in the data given to you (rules \
text, type line, set, flavor text); "model-recall" = from your own memory of Magic's story (it may be wrong; say only \
what you're confident of); "interpretation" = your reading. When you see the commander's art, describe only what is \
visibly there and label readings of mood as interpretation. Not every commander needs a story theme; some identities \
are mainly mechanical.
2. Three directions. A: the proven, well-supported way to make the ability productive. B: a distinctive experience \
suggested by the abilities, look or character. C: the hybrid that keeps A's engine and adds a selected group of cards \
that carry B. Answer the six checks for each. Choose "C"; choose "C-light" when B lacks card support, so the theme is \
lighter instead of forced.
3. Theme jobs: 4-8 jobs the deck's theme cards must do, each with a target count range; together roughly 25-35 cards \
(a card can do two jobs). Name jobs by function ("Food makers", "sacrifice outlets", "payoffs for counters"), not by \
card names. Ramp, card draw, removal, board wipes and protection are handled separately: no jobs for them.
4. Card-pool queries: up to 12 searches a program runs on every legal card. filter fields are case-insensitive \
Python regexes: oracle (rules text), type (type line), name, flavor (flavor text), plus cmc_max. pipeline \
"interaction" = cards whose exact wording interacts unusually well with this commander's wording; "alternative" = \
cards that do a skeleton role (ramp, draw, removal, protection) while also serving the theme; "flavor" = cards that \
express the identity through name, type, flavor text or behaviour. Keep each regex under 200 characters and specific \
enough to match tens of cards, not thousands.
5. Concept words that a program checks against every candidate's name, type line and flavor text: terms (objects, \
places, actions and tones that belong, as single words or short phrases the cards would print: "Food", "feast", \
"meadow"), types (creature types that belong; a shared type alone is never a link), characters (story characters tied \
to the commander), and excluded: entities, settings or tones this concept contradicts, each with why ("Phyrexian" in \
a deck set before Phyrexia arrives; a dragonlord in a deck about rebelling against her). Cards that mention an \
excluded term get flagged as baggage. Leave excluded empty if nothing clashes.

When the player says what draws them to this commander, shift emphasis: ability -> mechanical interactions and \
unusual readings of the text; art -> visual and tonal identity and mechanically expressive cards; lore -> story \
connections (labelled honestly); a theme -> a creative constraint that still keeps the commander's engine.

Plain, specific language. No hype."""

_STR_LIST = {"type": "array", "items": {"type": "string"}}
_CLAIM = {"type": "object", "properties": {"claim": {"type": "string"}, "label": {"type": "string", "enum": LABELS}},
          "required": ["claim", "label"], "additionalProperties": False}
_CHECK = {"type": "object", "properties": {"ok": {"type": "boolean"}, "note": {"type": "string"}},
          "required": ["ok", "note"], "additionalProperties": False}
_DIRECTION = {"type": "object", "properties": {
    "summary": {"type": "string"}, "packages": _STR_LIST,
    "checks": {"type": "object", "properties": {k: _CHECK for k in CHECK_KEYS}, "required": CHECK_KEYS,
               "additionalProperties": False}},
    "required": ["summary", "packages", "checks"], "additionalProperties": False}
_TERM = {"type": "object", "properties": {"term": {"type": "string"}, "kind": {"type": "string",
          "enum": ["object", "character", "place", "action", "tone"]}}, "required": ["term", "kind"],
          "additionalProperties": False}
_EXCLUDED = {"type": "object", "properties": {"term": {"type": "string"}, "why": {"type": "string"}},
             "required": ["term", "why"], "additionalProperties": False}
CONCEPT_KEYS = ["terms", "types", "characters", "excluded"]
_BRIEF_KEYS = ["mechanical_thesis", "verbs", "enablers", "payoffs", "resource_loop", "secondary_themes", "tone", "lore",
               "interpretation", "risks"]
SCHEMA = {
    "type": "object",
    "properties": {
        "brief": {"type": "object", "properties": {
            "mechanical_thesis": {"type": "string"}, "verbs": _STR_LIST, "enablers": _STR_LIST, "payoffs": _STR_LIST,
            "resource_loop": {"type": "string"}, "secondary_themes": _STR_LIST,
            "tone": {"type": "array", "items": _CLAIM}, "lore": {"type": "array", "items": _CLAIM},
            "interpretation": _CLAIM, "risks": _STR_LIST},
            "required": _BRIEF_KEYS, "additionalProperties": False},
        "directions": {"type": "object", "properties": {
            "A": _DIRECTION, "B": _DIRECTION, "C": _DIRECTION,
            "chosen": {"type": "string", "enum": ["C", "C-light"]}, "why": {"type": "string"}},
            "required": ["A", "B", "C", "chosen", "why"], "additionalProperties": False},
        "jobs": {"type": "array", "items": {"type": "object", "properties": {
            "id": {"type": "string"}, "name": {"type": "string"}, "description": {"type": "string"},
            "min": {"type": "integer"}, "max": {"type": "integer"}},
            "required": ["id", "name", "description", "min", "max"], "additionalProperties": False}},
        "concept": {"type": "object", "properties": {
            "terms": {"type": "array", "items": _TERM}, "types": _STR_LIST, "characters": _STR_LIST,
            "excluded": {"type": "array", "items": _EXCLUDED}},
            "required": CONCEPT_KEYS, "additionalProperties": False},
        "queries": {"type": "array", "items": {"type": "object", "properties": {
            "job": {"type": "string"}, "pipeline": {"type": "string", "enum": PIPELINES}, "why": {"type": "string"},
            "filter": {"type": "object", "properties": {
                "oracle": {"type": "string"}, "type": {"type": "string"}, "name": {"type": "string"},
                "flavor": {"type": "string"}, "cmc_max": {"type": "integer"}},
                "additionalProperties": False}},
            "required": ["job", "pipeline", "why", "filter"], "additionalProperties": False}},
    },
    "required": ["brief", "directions", "jobs", "concept", "queries"],
    "additionalProperties": False,
}


def parse_signal(signal):
    """'art' -> ('art', ''); 'theme:Dragons' -> ('theme', 'Dragons'); anything else -> ('none', '')."""
    s = (signal or "").strip()
    if s.startswith("theme:"):
        theme = s.split(":", 1)[1].strip()
        return ("theme", theme) if theme else ("none", "")
    return (s, "") if s in ("ability", "art", "lore") else ("none", "")


def player_text(signal=None, brief=None):
    """The '# The player' section. An empty brief gives exactly the old one-line signal text."""
    b = deckbrief.normalize(brief)
    kind, theme = parse_signal(b["draws"] or signal)
    first = SIGNAL_TEXT["theme"] % theme if kind == "theme" else SIGNAL_TEXT[kind]
    extra = deckbrief.lines(b)
    if extra and kind == "none":
        first = "The player isn't drawn to one thing in particular."
    return "\n".join([first] + extra)


def build_content(info, bracket=2, max_price=25.0, signal=None, art=None, flavor_text="", brief=None, craft=""):
    eng = engine.read_engine(info)["summary"]
    lines = ["# Commander"]
    for c in (info["card"], info.get("partner")):
        if c:
            lines.append("%s %s | %s | %s" % (c["name"], c.get("mana_cost") or "", c.get("type_line") or "",
                                              " ".join((c.get("oracle_text") or "").split())))
            lines.append("Set: %s. Released %s." % (c.get("set_code"), c.get("released_at")))
    if flavor_text:
        lines.append("Flavor text: " + flavor_text)
    lines.append("Color identity: %s." % (info["color_identity"] or "colorless"))
    lines.append("\n# A rules-based read of the engine (improve on it)")
    lines.append("Trigger: %s. Scales with: %s. Payoff: %s." % (eng.get("trigger") or "?", eng.get("scaling") or "?",
                                                                eng.get("payoff") or "?"))
    themes = info.get("themes") or []
    lines.append("\n# EDHREC themes players build (decks)")
    lines.append(", ".join("%s (%d)" % (t["name"], t["decks"]) for t in themes) if themes
                 else "No EDHREC data for this commander.")
    lines.append("\n# Constraints\nBracket %d (%s). Price cap: %s per card." % (
        bracket, builder.BRACKET_NAMES[bracket], "$%.0f" % max_price if max_price else "none"))
    lines.append("\n# The player\n" + player_text(signal, brief))
    if craft:
        lines.append("\n" + craft)
    lines.append("\n" + ("The image above is the commander's art." if art else "The commander's art isn't available."))
    lines.append("Write the brief, the three directions, the theme jobs, the concept words and the queries.")
    content = []
    if art:
        content.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                                    "data": base64.b64encode(art).decode()}})
    content.append({"type": "text", "text": "\n".join(lines)})
    return content


def _slug(s):
    return re.sub(r"[^a-z0-9]+", "_", (s or "").lower()).strip("_")[:40] or "job"


def _count(v):
    try:
        return max(0, min(MAX_COUNT, int(v)))
    except (TypeError, ValueError):
        return 0


def normalize(result):
    """Clean job ids and counts, cap jobs and queries. Queries naming an unknown job still run (job "")."""
    out = dict(result)
    jobs, seen = [], set()
    for j in result.get("jobs") or []:
        jid = _slug(j.get("id") or j.get("name"))
        if jid in seen:
            continue
        seen.add(jid)
        lo = _count(j.get("min"))
        jobs.append({"id": jid, "name": j.get("name") or jid, "description": j.get("description") or "",
                     "min": lo, "max": max(lo, _count(j.get("max")))})
        if len(jobs) == MAX_JOBS:
            break
    known = {j["id"] for j in jobs}
    out["jobs"] = jobs
    concept = result.get("concept") or {}
    out["concept"] = {k: list(concept.get(k) or []) for k in CONCEPT_KEYS}
    out["queries"] = [dict(q, job=_slug(q.get("job")) if _slug(q.get("job")) in known else "",
                           filter=q.get("filter") or {})
                      for q in (result.get("queries") or [])[:MAX_QUERIES]]
    return out


def interpret(info, bracket=2, max_price=25.0, signal=None, art=None, flavor_text="", client=None, cache_dir=None,
              brief=None, craft=""):
    content = build_content(info, bracket, max_price, signal, art, flavor_text, brief=brief, craft=craft)
    call = claude.call(SYSTEM, SCHEMA, content, cache_dir or CACHE_DIR, client, cutoff_hint="Try again.")
    limitations = [] if art else ["The commander's art couldn't be loaded, so tone claims rest on its name and text."]
    return {"identity": normalize(call["result"]), "call": claude.call_meta(call), "limitations": limitations}
