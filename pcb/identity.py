"""Step 1 of Design mode: read the commander as a designer would, before looking at any card.

One Claude call returns the Commander Identity Brief (mechanics, tone, lore, risks), three design directions (proven
engine / thematic / hybrid), each with its creative brief (promise, metaphor, distinction from the predictable deck,
packages, essentials, intended interactions, win path) and its design brief (main plan, 0-2 twists, big moments, flavor
anchors: pcb/designbrief.py, which the player edits before any card is picked), a ranking of the three, the theme
jobs the directions must staff, and card-pool queries that pcb.discover runs on the local database. Code grades the
directions against the pool and picks (grounding.grade_directions). Every tone/lore claim carries a label: card-data
(printed on the card or in data we gave), model-recall (Claude's memory, unverified) or interpretation.
"""
import base64
import copy
import os
import re

from . import builder, claude, deckbrief, designbrief, designer, directions, engine, net

CACHE_DIR = os.path.join(net.CACHE, "design")
LABELS = ["card-data", "model-recall", "interpretation"]
PIPELINES = ["interaction", "alternative", "flavor"]
CHECK_KEYS = ["uses_abilities", "pool_support", "distinctive", "gameplay_expression", "restrictions", "consistency"]
PARTS = ["enabler", "payoff", "win", "support"]
ESSENTIAL_KINDS = ["package", "interaction", "tone"]
MAX_JOBS = 8  # per direction
MAX_TOTAL_JOBS = 14
MAX_QUERIES = 20
MAX_COUNT = 30
MAX_ESSENTIALS = 4
MAX_INTERACTIONS = 4

SIGNAL_TEXT = {
    "ability": "The player is drawn to its ability.",
    "art": "The player is drawn to its art and overall vibe.",
    "lore": "The player is drawn to its character and lore.",
    "theme": "The player wants this theme: %s",
    "none": "The player gave no preference: choose a balanced direction.",
}

SYSTEM = """You are the creative lead on a Commander deck. Before anyone looks for cards, you read the commander \
and decide what the deck is about. A scorer and a curator will work from your jobs and your queries. The goal is the \
best complete Commander experience: thematic expression, mechanical synergy and enjoyable play together, not the most \
flavor or the most efficiency.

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
that carry B. For each direction write: summary; promise (the experience a player should have, one sentence); \
metaphor (the central gameplay metaphor); distinction (name the predictable deck for this commander, its own \
creature-type or keyword pile or EDHREC's average, and say what this direction does instead); packages (2-5 groups of \
cards that feed each other: id, name, loop = one sentence on how they feed each other, essential = true when the \
direction stops being itself without it); essentials (2-4 elements that must survive the build: id, what, kind package / \
interaction / tone, and the id of the package it lives in, or ""); interactions (2-4 intended signature \
interactions, described by how they work; name example cards only when you are sure they exist); win_path (how this \
direction wins, in one or two sentences, and needs: the ids of the jobs it depends on, exactly as you write them in \
step 3, or "commander" when the commander's own engine is the threat; there is no fixed finisher count). Then the \
design brief the player reads and edits before any card is picked: main_plan (one sentence; the common WotC shape is \
the commander's engine makes a resource, 1-3 converters turn it into a win, 2-4 amplifiers make more of it); twists \
(0-2 alternate wins tied to the commander's story that reuse main-plan pieces: how it wins, story = why it fits the \
commander's story as a labelled claim, reuses = the ids of the packages it reuses, cards = up to 3 cards it adds; \
about a quarter of WotC precons have none, so leave it empty when nothing fits the story); big_moments (2-3 cards \
that make the memorable turns, with why); anchors (flavor anchors: cards that tie the deck to the commander's story, \
plane, allies, enemies or relics, each with its lore reason as a labelled claim). Every card you name there goes in \
the deck: name only cards you are sure exist, legal for this deck. Answer the six checks for each direction. Then rank all three, best first: the most distinctive reading that still works. Code counts each \
direction's legal cards and takes the first feasible one in your ranking, so rank honestly; C is not a default.
3. Theme jobs: the jobs each direction's theme cards must do, each with a target count range; per direction 4-8 jobs \
that together want roughly 25-35 cards (a card can do two jobs). Write each job once and list every direction that \
uses it (directions), the id of its package exactly as in step 2, and its part: enabler (starts the engine), payoff \
(rewards it), win (closes the game), support (anything else). Name jobs by function ("Food makers", "sacrifice \
outlets", "payoffs for counters"), not by card names. Ramp, card draw, removal, board wipes and protection are handled \
separately: no jobs for them.
4. Card-pool queries: up to 20 searches a program runs on every legal card. filter fields are case-insensitive \
Python regexes: oracle (rules text), type (type line), name, flavor (flavor text), plus cmc_max. pipeline \
"interaction" = cards whose exact wording interacts unusually well with this commander's wording; "alternative" = \
cards that do a skeleton role (ramp, draw, removal, protection) while also serving the theme; "flavor" = cards that \
express the identity through name, type, flavor text or behaviour. Keep each regex under 200 characters and specific \
enough to match tens of cards, not thousands. Give every direction's jobs at least one query each, so code can count \
their pools.
5. Concept words that a program checks against every candidate's name, type line and flavor text: terms (objects, \
places, actions and tones that belong, as single words or short phrases the cards would print: "Food", "feast", \
"meadow"), types (creature types that belong; a shared type alone is never a link), characters (story characters tied \
to the commander), and excluded: entities, settings or tones this concept contradicts, each with why ("Phyrexian" in \
a deck set before Phyrexia arrives; a dragonlord in a deck about rebelling against her). Cards that mention an \
excluded term get flagged as baggage. An enemy that belongs to the commander's story is an anchor, not excluded. \
Leave excluded empty if nothing clashes.

When the player says what draws them to this commander, shift emphasis: ability -> mechanical interactions and \
unusual readings of the text; art -> visual and tonal identity and mechanically expressive cards; lore -> story \
connections (labelled honestly); a theme -> a creative constraint that still keeps the commander's engine.

Plain, specific language. No hype."""

_S = {"type": "string"}
_STR_LIST = {"type": "array", "items": {"type": "string"}}
_CLAIM = {"type": "object", "properties": {"claim": {"type": "string"}, "label": {"type": "string", "enum": LABELS}},
          "required": ["claim", "label"], "additionalProperties": False}
_CHECK = {"type": "object", "properties": {"ok": {"type": "boolean"}, "note": {"type": "string"}},
          "required": ["ok", "note"], "additionalProperties": False}
_PACKAGE = {"type": "object", "properties": {"id": _S, "name": _S, "loop": _S, "essential": {"type": "boolean"}},
            "required": ["id", "name", "loop", "essential"], "additionalProperties": False}
_ESSENTIAL = {"type": "object", "properties": {"id": _S, "what": _S, "kind": {"type": "string", "enum": ESSENTIAL_KINDS},
                                               "package": _S},
              "required": ["id", "what", "kind", "package"], "additionalProperties": False}
_INTERACTION = {"type": "object", "properties": {"how": _S, "cards": _STR_LIST}, "required": ["how", "cards"],
                "additionalProperties": False}
_WIN_PATH = {"type": "object", "properties": {"how": _S, "needs": _STR_LIST}, "required": ["how", "needs"],
             "additionalProperties": False}
_TWIST = {"type": "object", "properties": {"how": _S, "story": _CLAIM, "reuses": _STR_LIST, "cards": _STR_LIST},
          "required": ["how", "story", "reuses", "cards"], "additionalProperties": False}
_MOMENT = {"type": "object", "properties": {"card": _S, "why": _S}, "required": ["card", "why"],
           "additionalProperties": False}
_ANCHOR = {"type": "object", "properties": {"card": _S, "lore": _CLAIM}, "required": ["card", "lore"],
           "additionalProperties": False}
_DIRECTION_KEYS = ["summary", "promise", "metaphor", "distinction", "packages", "essentials", "interactions",
                   "win_path", "checks", "main_plan", "twists", "big_moments", "anchors"]
_DIRECTION = {"type": "object", "properties": {
    "summary": _S, "promise": _S, "metaphor": _S, "distinction": _S, "main_plan": _S,
    "twists": {"type": "array", "items": _TWIST}, "big_moments": {"type": "array", "items": _MOMENT},
    "anchors": {"type": "array", "items": _ANCHOR},
    "packages": {"type": "array", "items": _PACKAGE}, "essentials": {"type": "array", "items": _ESSENTIAL},
    "interactions": {"type": "array", "items": _INTERACTION}, "win_path": _WIN_PATH,
    "checks": {"type": "object", "properties": {k: _CHECK for k in CHECK_KEYS}, "required": CHECK_KEYS,
               "additionalProperties": False}},
    "required": _DIRECTION_KEYS, "additionalProperties": False}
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
            "ranking": {"type": "array", "items": {"type": "string", "enum": list(directions.LETTERS)}},
            "why": {"type": "string"}},
            "required": ["A", "B", "C", "ranking", "why"], "additionalProperties": False},
        "jobs": {"type": "array", "items": {"type": "object", "properties": {
            "id": {"type": "string"}, "name": {"type": "string"}, "description": {"type": "string"},
            "min": {"type": "integer"}, "max": {"type": "integer"},
            "directions": {"type": "array", "items": {"type": "string", "enum": list(directions.LETTERS)}},
            "package": {"type": "string"}, "part": {"type": "string", "enum": PARTS}},
            "required": ["id", "name", "description", "min", "max", "directions", "package", "part"],
            "additionalProperties": False}},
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


def _letters(v):
    return [x for x in dict.fromkeys(v or []) if x in directions.LETTERS]


def _clean_direction(d):
    """One direction: packages as {id, name, loop, essential} (an old string package becomes an optional one),
    essentials tied only to this direction's packages (a package an essential names becomes essential), kinds and
    counts capped, win_path needs slugged, the design brief cleaned (designbrief.normalize, no card lookup yet)."""
    d = dict(d or {})
    pkgs, seen = [], set()
    for p in d.get("packages") or []:
        p = {"name": p} if isinstance(p, str) else dict(p)
        pid = _slug(p.get("id") or p.get("name"))
        if pid in seen:
            continue
        seen.add(pid)
        pkgs.append({"id": pid, "name": p.get("name") or pid, "loop": p.get("loop") or "",
                     "essential": bool(p.get("essential"))})
    names = {_slug(p["name"]): p["id"] for p in pkgs}  # an essential may name its package by display name
    ess = []
    for e in (d.get("essentials") or [])[:MAX_ESSENTIALS]:
        pid = _slug(e.get("package")) if e.get("package") else ""
        ess.append({"id": _slug(e.get("id") or e.get("what")), "what": e.get("what") or "",
                    "kind": e.get("kind") if e.get("kind") in ESSENTIAL_KINDS else "tone",
                    "package": pid if pid in seen else names.get(pid, "")})
    named = {e["package"] for e in ess if e["package"]}
    for p in pkgs:  # an essential that lives in a package makes that package essential
        p["essential"] = p["essential"] or p["id"] in named
    d["packages"], d["essentials"] = pkgs, ess
    d["interactions"] = [{"how": i.get("how") or "", "cards": [str(c) for c in i.get("cards") or []]}
                         for i in (d.get("interactions") or [])[:MAX_INTERACTIONS]]
    w = d.get("win_path") or {}
    d["win_path"] = {"how": w.get("how") or "",
                     "needs": list(dict.fromkeys("commander" if str(n).strip().lower() == "commander" else _slug(n)
                                                 for n in w.get("needs") or []))}
    for k in ("summary", "promise", "metaphor", "distinction"):
        d[k] = d.get(k) or ""
    d.update(designbrief.normalize({k: d.get(k) for k in designbrief.empty()})[0])
    for t in d["twists"]:  # reuses names this direction's packages
        t["reuses"] = [x for x in (_slug(r) for r in t["reuses"]) if x in seen]
    return d


def normalize(result):
    """Clean call 1's answer without touching it. Directions: each cleaned (_clean_direction), a full ranking
    (unknown or repeated letters dropped, missing ones appended C, B, A) and a provisional chosen (the top of the
    ranking) until grading picks. Jobs: ids slugged and deduplicated; directions (none listed means all three); a
    package given by id or display name resolves to the id and is cleared when none of the job's directions has it;
    an unknown part becomes support; essential comes from the package; at most MAX_JOBS per direction and
    MAX_TOTAL_JOBS in all. Win-path needs and query jobs that name a job (by id or display name) are mapped to its
    id. Queries naming an unknown job still run (job "")."""
    out = copy.deepcopy(result)
    dirs = out.get("directions") or {}
    for k in directions.LETTERS:
        dirs[k] = _clean_direction(dirs.get(k))
    ranking = _letters(dirs.get("ranking"))
    dirs["ranking"] = ranking + [k for k in ("C", "B", "A") if k not in ranking]
    dirs["chosen"] = dirs.get("chosen") or dirs["ranking"][0]
    dirs["why"] = dirs.get("why") or ""
    out["directions"] = dirs
    essential = {(k, p["id"]) for k in directions.LETTERS for p in dirs[k]["packages"] if p["essential"]}
    known_pkgs = {k: {p["id"] for p in dirs[k]["packages"]} for k in directions.LETTERS}
    pkg_ref = {p["id"]: p["id"] for k in directions.LETTERS for p in dirs[k]["packages"]}
    for k in directions.LETTERS:  # a package named by its display name resolves to its id; ids win
        for p in dirs[k]["packages"]:
            pkg_ref.setdefault(_slug(p["name"]), p["id"])
    jobs, seen, per = [], set(), dict.fromkeys(directions.LETTERS, 0)
    for j in result.get("jobs") or []:
        jid = _slug(j.get("id") or j.get("name"))
        if jid in seen or len(jobs) == MAX_TOTAL_JOBS:
            continue
        letters = [k for k in (_letters(j.get("directions")) or list(directions.LETTERS)) if per[k] < MAX_JOBS]
        if not letters:
            continue
        seen.add(jid)
        for k in letters:
            per[k] += 1
        lo = _count(j.get("min"))
        pkg = pkg_ref.get(_slug(j.get("package")), "") if j.get("package") else ""
        if not any(pkg in known_pkgs[k] for k in letters):
            pkg = ""  # a package none of the job's directions has
        jobs.append({"id": jid, "name": j.get("name") or jid, "description": j.get("description") or "",
                     "min": lo, "max": max(lo, _count(j.get("max"))), "directions": letters, "package": pkg,
                     "part": j.get("part") if j.get("part") in PARTS else "support",
                     "essential": any((k, pkg) in essential for k in letters)})
    by_name = {_slug(j["name"]): j["id"] for j in jobs}
    by_name.update({j["id"]: j["id"] for j in jobs})
    for k in directions.LETTERS:
        w = dirs[k]["win_path"]
        w["needs"] = list(dict.fromkeys(by_name.get(n, n) for n in w["needs"]))
    out["jobs"] = jobs
    concept = result.get("concept") or {}
    out["concept"] = {k: list(concept.get(k) or []) for k in CONCEPT_KEYS}
    out["queries"] = [dict(q, job=by_name.get(_slug(q.get("job")), ""), filter=q.get("filter") or {})
                      for q in (out.get("queries") or [])[:MAX_QUERIES]]
    return out


def drop_unknown_cards(cdb, brief):
    """Example cards in the directions' interactions and design briefs must be real: unknown names are dropped and
    listed, so no invented card reaches a prompt, the deck or the report. Offline (designer._lookup). Returns (brief,
    limitations)."""
    out, gone = copy.deepcopy(brief), []
    for k in directions.LETTERS:
        d = out["directions"].get(k) or {}
        for i in d.get("interactions") or []:
            found = [designer._lookup(cdb, n) for n in i["cards"]]
            gone += [n for n, c in zip(i["cards"], found) if c is None]
            i["cards"] = [c["name"] for c in found if c]
        if any(d.get(x) for x in designbrief.empty()):
            clean, notes = designbrief.normalize({x: d.get(x) for x in designbrief.empty()}, cdb)
            d.update(clean)
            gone += [n.split("“", 1)[1].split("”", 1)[0] for n in notes if "isn't a card name I know" in n]
    if not gone:
        return out, []
    return out, ["Call 1 named cards that don't exist (dropped): %s." % ", ".join(dict.fromkeys(gone))]


def interpret(info, bracket=2, max_price=25.0, signal=None, art=None, flavor_text="", client=None, cache_dir=None,
              brief=None, craft=""):
    content = build_content(info, bracket, max_price, signal, art, flavor_text, brief=brief, craft=craft)
    call = claude.call(SYSTEM, SCHEMA, content, cache_dir or CACHE_DIR, client, cutoff_hint="Try again.")
    limitations = [] if art else ["The commander's art couldn't be loaded, so tone claims rest on its name and text."]
    return {"identity": normalize(call["result"]), "call": claude.call_meta(call), "limitations": limitations}
