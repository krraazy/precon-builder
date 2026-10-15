"""Steps 3-5 of Design mode: score candidates, assemble the draft, curate it.

  score_candidates  Claude scores every candidate 0-5 on Mechanics, Theme, Experience, Role; code computes
                    total = 8 x (0.35M + 0.30T + 0.20E + 0.15R). No popularity term: EDHREC figures are evidence.
  assemble          the precon skeleton: lands and role slots (ramp, draw, removal...) are the Precon builder's own
                    picks; theme slots are filled by design score, then job balancing
  curate            Claude compares cards per job, proposes swaps and writes the reasons; code validates every
                    swap (legality, bracket, role floor) and writes the confidence report
"""
import collections
import os
import re

from . import builder, claude, designer, directions, edhrec, engine, net

CACHE_DIR = os.path.join(net.CACHE, "design")
WEIGHTS = {"M": 0.35, "T": 0.30, "E": 0.20, "R": 0.15}  # spec I: E replaced D, which mostly tracked obscurity
PURPOSES = ["mechanical", "thematic", "experiential", "role"]
MAX_LINKS = 3  # per scored card (hypothesis)
EVIDENCE = ["rules", "gameplay", "name", "flavor_text", "art", "lore", "set"]
_card_line = designer._card_line

SCORE_RUBRIC = """M Mechanical contribution: 5 essential, or an exceptional interaction with the commander; 4 strong \
support with good synergy or redundancy; 3 useful, does a needed job; 2 marginal, or a clearly better alternative \
exists; 1 contributes little to the plan; 0 can't do its job here.
T Thematic resonance: 5 defining, makes the fantasy recognizable or creates a signature interaction; 4 clearly \
reinforces it through behaviour, imagery, name or lore; 3 fits the mood; 2 a weak link that needs explaining; \
1 generic; 0 undermines the identity. A mechanical interaction can be an excellent thematic expression. A shared \
creature type, color or broad archetype alone is not a thematic link: score it 1-2 unless something else connects.
E Experiential contribution: what the card adds to playing the deck. 5 memorable moments or real decisions most games \
(a choice of modes, a payoff that changes how you play, an interaction players remember); 4 adds real decisions or \
flexibility; 3 plays fine, with some choices; 2 rote but serviceable; 1 dull or awkward to use; 0 makes games worse \
(slow, repetitive, unfun). Never reward obscurity or unfamiliarity by itself; an unusual card earns E only by what it \
does in play.
R Role and consistency: fills a needed theme job or skeleton role (ramp, card draw, removal, protection), helps the \
curve, adds useful redundancy. Don't reward a role that is already oversupplied.
purpose: the card's main reason to be in THIS deck: mechanical, thematic, experiential or role. A card doesn't need \
to score high on everything, but it needs a defensible purpose: a generic staple or a weak look-alike doesn't have \
one."""

SCORE_SYSTEM = """You score candidate cards for one Commander deck. You get the deck's identity, its chosen \
direction and its theme jobs. Score every candidate on four 0-5 integer scales as part of THIS deck's concept, not as \
a universal ranking, and name its purpose.

""" + SCORE_RUBRIC + """

EDHREC figures show how established a card is with this commander. Use them to support or question a synergy claim, \
never as a reason by themselves; a low-inclusion card is not worse for being rare.

jobs: the theme job ids this card performs (none is fine). evidence: what the thematic link rests on: rules (its rules \
text), gameplay (how it plays in this deck), name, flavor_text, art (only the commander's art, which was seen in an \
earlier step; you have not seen these cards' art), lore (story knowledge: say so in the reason), set. reason: one \
short sentence on what the card does for this deck. links: up to 3 exact names of OTHER candidates in this list that \
this card directly works with (it needs that card to work, or that card makes it clearly better); not the commander, \
whose fit M already covers; [] is fine. Links are your claim; code doesn't verify them. Score every candidate exactly \
once, by its exact name.

Some lines carry "string match:" evidence: code found one of the concept's words printed on the card. name and \
flavor_text are the word in the name or flavor text, speaker is a story character quoted in the flavor text, direct \
means it names the commander, type is a creature type, rules_keyword is the word somewhere in the rules text (a \
keyword hit, not a mechanical metaphor). These are real but shallow: you still judge T. "world: first printed in X" \
means the card debuted in the commander's world; like a shared creature type, it is not a theme link on its own. \
"BAGGAGE:" means the card names something this concept excludes; give it T 0-1 unless your reason says plainly why \
it still fits. "Pool depth" is how many legal cards each job's searches reach across the whole pool."""

SCORE_SCHEMA = {
    "type": "object",
    "properties": {"scores": {"type": "array", "items": {"type": "object", "properties": {
        "name": {"type": "string"}, "M": {"type": "integer"}, "T": {"type": "integer"}, "E": {"type": "integer"},
        "R": {"type": "integer"}, "purpose": {"type": "string", "enum": PURPOSES},
        "jobs": {"type": "array", "items": {"type": "string"}}, "links": {"type": "array", "items": {"type": "string"}},
        "evidence": {"type": "array", "items": {"type": "string", "enum": EVIDENCE}}, "reason": {"type": "string"}},
        "required": ["name", "M", "T", "E", "R", "purpose", "jobs", "links", "evidence", "reason"],
        "additionalProperties": False}}},
    "required": ["scores"],
    "additionalProperties": False,
}


def total(m, t, e, r):
    return round(8 * (WEIGHTS["M"] * m + WEIGHTS["T"] * t + WEIGHTS["E"] * e + WEIGHTS["R"] * r), 2)


def _clamp(v):
    try:
        return max(0, min(5, int(v)))
    except (TypeError, ValueError):
        return 0


GATE_PENALTY = 10  # a gate-failing scored card's pool score drops by this: it fills a theme slot only if too few pass


def defensible(s):
    """The defensible-purpose gate (spec J) on M/T/E: M >= 2; and max(M, T, E) >= 4 or two of them >= 3; and generic
    filler (T <= 1 and E <= 2) only when M is 5. None when the scores predate E (rev 3) and can't be judged."""
    if not s or "M" not in s or "E" not in s:
        return None
    m, t, e = s["M"], s.get("T", 0), s["E"]
    if m < 2 or (t <= 1 and e <= 2 and m < 5):
        return False
    return max(m, t, e) >= 4 or sum(x >= 3 for x in (m, t, e)) >= 2


def add_scores(card, by_pool, claimed=None):
    """The scores an add is judged by. The scorer's, when the pool has them: a later pass can't re-rate a card the
    scorer already rated. Otherwise Claude's own claim on the change, clamped and marked self_scored. None when
    there are neither."""
    e = (by_pool or {}).get(card["name"]) or {}
    if "M" in e:
        return dict({k: e[k] for k in ("M", "T", "E", "R") if k in e}, purpose=e.get("purpose") or "",
                    self_scored=False)
    if claimed and all(k in claimed for k in ("M", "T", "E", "R")):
        m, t, x, r = (_clamp(claimed.get(k)) for k in ("M", "T", "E", "R"))
        return {"M": m, "T": t, "E": x, "R": r, "total": total(m, t, x, r), "self_scored": True,
                "purpose": claimed.get("purpose") if claimed.get("purpose") in PURPOSES else ""}
    return None


def purpose_floor(scores):
    """Why an add fails the purpose gate, or None. Scores that predate E (old builds) aren't judged."""
    if scores is None:
        return "it has no scores, so its purpose can't be checked"
    if defensible(scores) is False:
        return "fails the purpose gate: M%d T%d E%d" % (scores["M"], scores.get("T", 0), scores["E"])
    return None


def attach_self_scores(entry, scores):
    """Copy Claude's own scores onto a new deck entry when the scorer never rated the card (self_scored)."""
    if scores and scores.get("self_scored"):
        entry.update({k: scores[k] for k in ("M", "T", "E", "R", "total", "purpose")}, self_scored=True)
    return entry


def purpose_misses(deck):
    """Theme-slot cards whose scores fail the purpose gate: in the deck only because too few candidates passed."""
    return [d["name"] for d in deck if d["slot"] == "synergy" and not d.get("pet") and defensible(d) is False]


def mark_purpose(deck):
    """purpose_ok: false on exactly the purpose_misses cards. Re-run after pets, combo reverts and the reopen."""
    miss = set(purpose_misses(deck))
    return [dict({k: v for k, v in d.items() if k != "purpose_ok"},
                 **({"purpose_ok": False} if d["name"] in miss else {})) for d in deck]


def _edhrec(e):
    if e.get("incl_best") or e.get("lift"):
        return "EDHREC: in %d%% of decks, lift %.1f" % (round(100 * e["incl_best"]), e["lift"])
    return "EDHREC: no data"


CONFIRMS = {"name": {"name"}, "flavor_text": {"flavor_text", "speaker", "direct"}, "set": {"world"},
            "rules": {"rules_keyword"}, "art": {"art_tag"}}  # model evidence label -> code evidence that confirms it


def _grounding(e):
    parts = []
    if e.get("verified"):
        parts.append("string match: " + ", ".join("%s=%s" % (c["channel"], c["match"]) for c in e["verified"]))
    if e.get("world"):
        parts.append("world: first printed in %s" % e["world"])
    if e.get("baggage"):
        parts.append("BAGGAGE: " + ", ".join("%s (%s)" % (b["term"], b["where"]) for b in e["baggage"]))
    return "".join(" | " + p for p in parts)


def _identity_lines(brief):
    b, d = brief["brief"], brief["directions"]
    ch = directions.chosen(d)
    return ["Mechanical thesis: " + b["mechanical_thesis"],
            "Interpretation: %s [%s]" % (b["interpretation"]["claim"], b["interpretation"]["label"]),
            "Chosen direction (%s): %s Packages: %s." % (d.get("chosen") or directions.chosen_letter(d),
                                                         ch.get("summary") or "",
                                                         "; ".join(directions.package_names(ch))),
            "Tone: " + "; ".join(c["claim"] for c in b.get("tone") or [])]


def score_prompt(brief, candidates, memory=""):
    lines = ["# Deck identity"] + _identity_lines(brief)
    lines.append("\n# Theme jobs (id: name, target count: what it means)")
    lines += ["%s: %s, %d-%d: %s" % (j["id"], j["name"], j["min"], j["max"], j["description"]) for j in brief["jobs"]]
    lines.append("Skeleton roles are filled separately: ramp, card draw, removal, board wipes, protection.")
    depth = (brief.get("depth") or {}).get("jobs")
    if depth:
        lines.append("Pool depth per job (legal cards its searches reach): "
                     + ", ".join("%s: %d" % kv for kv in sorted(depth.items())))
    lines.append("\n# Candidates (card | roles | found by | EDHREC evidence | code-verified evidence)")
    for e in candidates:
        found = ", ".join(dict.fromkeys(p["name"] for p in e.get("pipelines") or [])) or "-"
        lines.append("%s | roles %s | found by %s | %s%s" % (_card_line(e["card"]), ",".join(sorted(e["roles"])),
                                                             found, _edhrec(e), _grounding(e)))
    if memory:
        lines.append("\n" + memory)
    lines.append("\nScore every candidate.")
    return "\n".join(lines)


def score_candidates(brief, candidates, memory="", client=None, cache_dir=None):
    prompt = score_prompt(brief, candidates, memory)
    call = claude.call(SCORE_SYSTEM, SCORE_SCHEMA, prompt, cache_dir or CACHE_DIR, client, cutoff_hint="Try again.")
    by_name = {}
    for e in candidates:
        by_name.setdefault(e["name"].lower(), e)
        by_name.setdefault((e["card"].get("front_name") or e["name"]).lower(), e)
    job_ids = {j["id"] for j in brief["jobs"]}
    scored, seen, unknown = [], set(), []
    for s in call["result"].get("scores") or []:
        e = by_name.get((s.get("name") or "").strip().lower())
        if e is None:
            unknown.append(s.get("name") or "?")
            continue
        if e["name"] in seen:
            continue
        seen.add(e["name"])
        m, t, x, r = (_clamp(s.get(k)) for k in ("M", "T", "E", "R"))
        links = []
        for n in s.get("links") or []:
            hit = by_name.get(str(n or "").strip().lower())
            if hit and hit["name"] != e["name"] and hit["name"] not in links:
                links.append(hit["name"])
        evidence = [x for x in s.get("evidence") or [] if x in EVIDENCE]
        channels = {c["channel"] for c in e.get("verified") or []} | ({"world"} if e.get("world") else set())
        scored.append(dict(e, M=m, T=t, E=x, R=r, total=total(m, t, x, r),
                           purpose=s.get("purpose") if s.get("purpose") in PURPOSES else "", links=links[:MAX_LINKS],
                           jobs=[j for j in s.get("jobs") or [] if j in job_ids], evidence=evidence,
                           confirmed=[x for x in evidence if CONFIRMS.get(x, set()) & channels],
                           verified=e.get("verified") or [], baggage=e.get("baggage") or [], world=e.get("world"),
                           reason=s.get("reason") or ""))
    limitations = []
    if unknown:
        limitations.append("The scorer named %d cards that weren't candidates (ignored): %s."
                           % (len(unknown), ", ".join(unknown[:5])))
    missing = len(candidates) - len(scored)
    if missing:
        limitations.append("%d candidates got no score, so Design mode can't play them." % missing)
    return {"scored": scored, "call": claude.call_meta(call), "limitations": limitations}


# ------------------------------------------------------------------------------------------ assembly
STAPLE = 0.5  # same bar as fill_deck's WotC auto-includes (Sol Ring, Arcane Signet, Command Tower)
DESIGN_KEYS = ("jobs", "M", "T", "E", "R", "total", "purpose", "pipelines", "reason", "verified", "baggage", "confirmed",
               "world")


# A role slot needs a card whose own rules text does the job. Scryfall's tags alone aren't enough: the first judge run
# found ramp slots holding cost reducers and Treasure-on-hit creatures. Reminder text is stripped first.
ROLE_RX = {
    "ramp": re.compile(r"\badd \{|\badd (one|two|three|x|that much) mana|\badd mana|search your library for "
                       r"(a|an|up to \w+|\w+) (basic )?lands?|"
                       r"put (a|up to \w+|\w+) land cards? [^.]*onto the battlefield|"
                       r"search your library for [^.]*\b(land|forest|plains|island|swamp|mountain)s? cards?\b[^.]*"
                       r"onto the battlefield", re.I),
    "draw": re.compile(r"\bdraws? (a|an|one|two|three|four|five|x|that many|\w+) (additional )?cards?|"
                       r"\bdraws? cards? equal", re.I),
    "removal": re.compile(r"(destroy|exile)( up to \w+| any number of| two| three)? (other )?target|counter target|"
                          r"deals? [^.]* damage to (any target|target creature|target player or planeswalker|each creature)|"
                          r"(target|each) (player|opponent) sacrifices|fights? (target|another|up to)|"
                          r"return (target|up to \w+ target) (nonland )?(permanent|creature)s? to (its|their) owner|"
                          r"owner of target [^.]*shuffles it into (their|its owner's) library|"
                          r"\b(enchanted|target) (creature|permanent|artifact or creature)\b[^.]*\bloses all "
                          r"(other )?(card types and )?abilities", re.I),
    "wipe": re.compile(r"(destroy|exile) (all|each) (other )?(creatures|nonland permanents|artifacts|enchantments|"
                       r"permanents)|all (other )?creatures get -\d+/-\d+|each (player|opponent) sacrifices|"
                       r"deals? \w+ damage to each creature", re.I),
    "protection": re.compile(r"\b(gains?|ha(ve|s)) ((\w+( \w+)?|\"[^\"]*\"), )*(\w+( \w+)?,? and )?"
                             r"(hexproof|indestructible|shroud|protection|ward)|can't be (the )?"
                             r"target|phase out|regenerate", re.I),
    "tutor": re.compile(r"search your library for (a|an|up to \w+) (?!basic land)[^.]*card", re.I),
}
REMINDER_RX = re.compile(r"\([^)]*\)")
BASE_M = 3  # assumed mechanics score of an unscored Precon pick


def performs(cdb, card, role):
    """Does this card actually do the role: tagged for it AND its own rules text (no reminder text) says so."""
    if role not in cdb.roles(card):
        return False
    rx = ROLE_RX.get(role)
    return bool(rx and rx.search(REMINDER_RX.sub("", card.get("oracle_text") or "")))


def precon_roles(cdb, model, info, skel, base_pool, bracket=2):
    """Names the Precon builder puts in the skeleton's role slots on this pool. The first judge run showed why
    Design mode borrows them: scored by theme, role slots filled up with theme cards that are only tagged ramp or
    removal (cost reducers, Treasure-on-hit creatures), and every deck read as short on ramp and answers."""
    return {d["name"] for d in builder.fill_deck(cdb, model, info, skel, base_pool, bracket)
            if d["slot"] in builder.ROLE_SLOTS}


def design_pool(scored, base_pool, role_names=()):
    """The pool fill_deck assembles from. Role slots: only the Precon builder's role picks (role_names) are
    role-primary, so fill_deck puts exactly those there. Theme slots: scored cards at total/10 (0-4, the scale
    fill_deck's curve and creature nudges expect); one that also ramps or draws is marked a theme card, so it
    competes for a theme slot instead of a ramp slot. Plus the precon pool's lands. Unscored theme cards stay out.
    A gate-failing scored card (spec J) sits GATE_PENALTY lower, so it fills a theme slot only when too few cards
    pass."""
    role_names = set(role_names)
    by_scored = {e["name"]: e for e in scored}
    pool = [dict(by_scored.get(e["name"], e), primary=e["primary"], score=e["score"])
            for e in base_pool if e["name"] in role_names]
    pool += [dict(e, score=e["total"] / 10 - (GATE_PENALTY if defensible(e) is False else 0),
                  primary="synergy" if e["primary"] in builder.ROLE_SLOTS else e["primary"])
             for e in scored if e["name"] not in role_names]
    pool += [e for e in base_pool if e["primary"] == "land" and e["name"] not in by_scored]
    return sorted(pool, key=lambda e: -e["score"])


def _carry(d, by_name):
    e = by_name.get(d["name"])
    if not e or "total" not in e:
        return dict(d, tag="proven")
    return dict(d, tag="design", why=e["reason"] or d["why"], **{k: e[k] for k in DESIGN_KEYS})


def job_counts(deck, jobs):
    counts = {j["id"]: 0 for j in jobs}
    for d in deck:
        for j in d.get("jobs") or []:
            if j in counts:
                counts[j] += 1
    return counts


def balance_jobs(cdb, info, deck, pool, jobs, bracket=2, max_price=25.0):
    """While a job is under its minimum, swap its best unplayed candidate in for the lowest-total theme card that
    holds no job at or under its own minimum. Each move raises a short job and lowers none below its minimum."""
    deck = [dict(d) for d in deck]
    ranked = sorted((e for e in pool if "total" in e and e["primary"] != "land" and defensible(e) is not False),
                    key=lambda e: -e["total"])
    moves = []
    for _ in range(60):
        counts = job_counts(deck, jobs)
        protected = {j["id"] for j in jobs if counts[j["id"]] <= j["min"]}
        moved = False
        for j in (j for j in jobs if counts[j["id"]] < j["min"]):
            victims = [i for i, d in enumerate(deck) if d["slot"] == "synergy" and "total" in d
                       and not set(d.get("jobs") or []) & protected]
            if not victims:
                continue
            i = min(victims, key=lambda i: deck[i]["total"])
            rest = deck[:i] + deck[i + 1:]
            used = {d["name"] for d in deck}
            cand = next((e for e in ranked if j["id"] in e["jobs"] and e["name"] not in used
                         and designer.why_not(cdb, e["card"], info, bracket, max_price, rest) is None), None)
            if not cand:
                continue
            old = deck[i]
            deck[i] = dict(_carry({"name": cand["name"], "qty": 1, "slot": "synergy", "card": cand["card"],
                                   "score": round(cand["score"], 2), "why": cand["reason"]},
                                  {cand["name"]: cand}), replaced=old["name"], _was=old)
            moves.append({"job": j["id"], "add": cand["name"], "cut": old["name"]})
            moved = True
            break
        if not moved:
            break
    return deck, moves


# Bodies. A commander whose own text counts attackers, entering creatures or the creatures you control needs many of
# them. The held-out judge's clear function loss was Drana at 24 creatures, and on the dev builds nothing after
# fill_deck kept the count (upgrade_roles alone took Krenko from 29 to 23). Bodies, not creatures: WotC's Neyali deck
# runs 16 creatures and 18 token makers.
BODY_FLOOR = 33  # hypothesis: median creatures + creature-token makers of the 75 modern WotC decks; tune on dev only
BODY_RX = re.compile(r"create[^.]*?\bcreature tokens?\b|create[^.]*?\b\d+/\d+ [^.]*?tokens?\b|"
                     r"token that's a copy of [^.]*creature|"
                     r"\bamass\b|\bincubate\b|\bfabricate\b|\bpopulate\b|\bmyriad\b|\bembalm\b|\beternalize\b", re.I)
BODY_WHY = {"attack": "it rewards creatures that attack or connect", "enters": "it triggers when creatures enter",
            "count": "it counts the creatures you control"}


def is_body(card):
    """A creature card, or a noncreature card that puts creature tokens onto the battlefield (reminder text
    stripped)."""
    front = (card.get("type_line") or "").split("//")[0]
    if "Creature" in front:
        return True
    return "Land" not in front and bool(BODY_RX.search(REMINDER_RX.sub("", card.get("oracle_text") or "")))


def bodies(deck):
    return sum(1 for d in deck if d["slot"] != "land" and is_body(d["card"]))


def body_floor(info):
    """{"n", "why"} when the commander's own text needs many creatures (engine.needs_bodies), else None."""
    kinds = engine.needs_bodies(info)
    if not kinds or not BODY_FLOOR:
        return None
    return {"n": BODY_FLOOR, "why": " and ".join(BODY_WHY[k] for k in kinds)}


def body_refusal(floor, deck, old, card):
    """Why swapping old for card is refused at the bodies floor (curation, the reopen, Design revisions), or None."""
    if floor and is_body(old["card"]) and not is_body(card) and bodies(deck) <= floor["n"]:
        return "the deck needs %d bodies (creatures and creature-token makers) because %s, and has %d" % (
            floor["n"], floor["why"], bodies(deck))
    return None


def body_line(floor, deck):
    """The prompt line for a deck with a bodies floor. Prompts get it only then, so every other commander's prompts
    stay byte-identical and their cached builds hold."""
    return ("# Bodies (creatures and creature-token makers, marked [body] in the deck): %d, floor %d, because %s. The "
            "commander doesn't count. At the floor, a change that cuts a body for a non-body is refused."
            % (bodies(deck), floor["n"], floor["why"]))


def body_tag(floor, card):
    """" [body]" on a deck line when there's a floor and the card counts: a creature-token maker isn't obvious."""
    return " [body]" if floor and is_body(card) else ""


def top_up_bodies(cdb, info, deck, pool, jobs, bracket=2, max_price=25.0):
    """While a commander that needs bodies has fewer than the floor, swap the lowest-total theme card that isn't a body
    for the best unplayed scored body that passes the purpose gate. Never a role slot, a staple, a pet or a card
    holding a job at or under its minimum."""
    floor = body_floor(info)
    if not floor:
        return deck, []
    deck = [dict(d) for d in deck]
    by_pool = {e["name"]: e for e in pool}
    ranked = sorted((e for e in pool if "total" in e and e["primary"] != "land" and defensible(e) is not False
                     and is_body(e["card"])), key=lambda e: -e["total"])
    moves = []
    while bodies(deck) < floor["n"]:
        counts = job_counts(deck, jobs)
        protected = {j["id"] for j in jobs if counts[j["id"]] <= j["min"]}
        victims = [i for i, d in enumerate(deck) if d["slot"] == "synergy" and "total" in d and not is_body(d["card"])
                   and not d.get("pet") and by_pool.get(d["name"], {}).get("staple_rate", 0) < STAPLE
                   and not set(d.get("jobs") or []) & protected]
        if not victims:
            break
        i = min(victims, key=lambda i: deck[i]["total"])
        rest = deck[:i] + deck[i + 1:]
        used = {d["name"] for d in deck}
        cand = next((e for e in ranked if e["name"] not in used
                     and designer.why_not(cdb, e["card"], info, bracket, max_price, rest) is None), None)
        if not cand:
            break
        old = deck[i]
        deck[i] = dict(_carry({"name": cand["name"], "qty": 1, "slot": "synergy", "card": cand["card"],
                               "score": round(cand["score"], 2), "why": cand["reason"]}, {cand["name"]: cand}),
                       replaced=old["name"], _was=old)
        moves.append({"job": "bodies", "add": cand["name"], "cut": old["name"],
                      "why": "the deck needs %d bodies because %s" % (floor["n"], floor["why"])})
    return deck, moves


def assemble(cdb, model, info, skel, scored, base_pool, jobs, bracket=2, max_price=25.0, check_combos=True):
    pool = design_pool(scored, base_pool, precon_roles(cdb, model, info, skel, base_pool, bracket))
    deck = builder.fill_deck(cdb, model, info, skel, pool, bracket)
    combos = None
    if check_combos:
        deck, combos = builder.enforce_combos(cdb, model, info, skel, deck, pool, bracket)
    by_name = {e["name"]: e for e in pool}
    deck = [_carry(d, by_name) for d in deck]
    deck, upgrades = upgrade_roles(cdb, info, deck, pool, bracket, max_price, base_pool)
    deck, moves = balance_jobs(cdb, info, deck, pool, jobs, bracket, max_price)
    deck, tops = top_up_bodies(cdb, info, deck, pool, jobs, bracket, max_price)
    return mark_purpose(deck), pool, combos, upgrades + moves + tops


def upgrade_roles(cdb, info, deck, pool, bracket=2, max_price=25.0, base_pool=()):
    """Functions are protected, cards aren't. For each role slot (staples and pets stay):
      - a card that doesn't actually do its job (performs) is replaced by the best card that does;
      - otherwise the slot's card gives way to a scored card that does the same job, is at least as strong
        (M >= the card's M and >= BASE_M) and fits the theme better (higher T).
    A replacement already sitting in a theme slot moves into the role slot, and the freed theme slot takes the best
    unplayed scored theme card (or the displaced role card, as a fallback). Replaced entries keep "_was"."""
    deck = [dict(d) for d in deck]
    by_pool = {e["name"]: e for e in pool}
    scored = sorted((e for e in pool if "total" in e and e.get("primary") != "land"),
                    key=lambda e: (-e["T"], -e["M"], -e["total"]))
    names = {e["name"] for e in pool}
    proven = sorted([e for e in pool if "total" not in e and e.get("primary") != "land"]
                    + [e for e in base_pool if e["name"] not in names and e.get("primary") != "land"],
                    key=lambda e: -e["score"])
    upgrades = []

    def legal(e, without, slot):
        return designer.why_not(cdb, e["card"], info, bracket, max_price, without, allow_wipe=slot == "wipe") is None

    def entry(e, slot, old):
        return dict(_carry({"name": e["name"], "qty": 1, "slot": slot, "card": e["card"],
                            "score": round(e["score"], 2), "why": e.get("reason") or "; ".join(e.get("why") or [])},
                           {e["name"]: e}), replaced=old["name"], _was=old)

    for i in range(len(deck)):
        d = deck[i]
        slot = d["slot"]
        if slot not in builder.ROLE_SLOTS or d.get("pet") or by_pool.get(d["name"], {}).get("staple_rate", 0) >= STAPLE:
            continue
        broken = not performs(cdb, d["card"], slot)
        base_m, base_t = d.get("M", BASE_M), d.get("T", 1)
        in_deck = {x["name"]: k for k, x in enumerate(deck)}
        rest = deck[:i] + deck[i + 1:]
        cand = None
        for e in scored:
            j = in_deck.get(e["name"])
            if j is not None and deck[j]["slot"] != "synergy":
                continue
            if e["M"] < BASE_M or not (broken or (e["T"] > base_t and e["M"] >= base_m)):
                continue
            if performs(cdb, e["card"], slot) and (j is not None or legal(e, rest, slot)):
                cand = e
                break
        if cand is None and broken:  # nothing scored does the job: best proven card that does
            cand = next((e for e in proven if e["name"] not in in_deck and performs(cdb, e["card"], slot)
                         and legal(e, rest, slot)), None)
        if cand is None:
            continue
        j = in_deck.get(cand["name"])
        deck[i] = entry(cand, slot, d)
        if j is not None:  # it was a theme card: refill its theme slot
            used = {x["name"] for x in deck}
            others = deck[:j] + deck[j + 1:]
            fill = next((e for e in sorted(scored, key=lambda e: -e["total"]) if e["name"] not in used
                         and defensible(e) is not False and legal(e, others, "synergy")), None)
            deck[j] = entry(fill, "synergy", deck[j]) if fill else dict(d, slot="synergy")
        upgrades.append({"job": slot, "add": cand["name"], "cut": d["name"],
                         "why": "%s didn't do the %s job" % (d["name"], slot) if broken else "better fit, same job"})
    return deck, upgrades


# ------------------------------------------------------------------------------------------ curation
MAX_CHANGES = 15
PER_JOB = 6
NOTE = "Theorycrafted; not playtested or simulated."
DIMENSIONS = ["identity", "expression", "experience", "cohesion", "distinctiveness"]  # the self-check, as the judge's

CURATE_SYSTEM = """You are the lead designer finishing a Commander deck. Earlier steps read the commander, chose a \
direction, found and scored candidates, and assembled a draft on a proven skeleton (lands, ramp, card draw, removal, \
wipes, protection). Your job: make the card choices thoughtful and the deck recognizably itself, without weakening it.

How to choose. For each theme job and each contested role, compare the mechanically strongest candidate, the most \
thematically resonant one and the best balanced one. Prefer the more resonant card when its functional cost is \
acceptable. Keep the strongest when the thematic card would compromise a critical function or the deck already has \
enough thematic expression. Pick an unusual card only when its distinctive contribution is worth its real cost, never \
just because it is unusual. EDHREC popularity is not a reason by itself. Keep every essential in the creative brief \
alive in the final deck. Cohesion means cards that connect (relationships, packages), not the share of on-theme cards. \
The twist package (marked twist under Packages) expresses the commander through cards outside its own creature types \
and keyword: put its strongest cards among the signature picks and in relationships.

Rules for changes (each one is checked by code; illegal ones are rejected):
- Cut any nonland card except those marked [staple]. If the cut card fills a skeleton role (its slot is ramp, draw, \
removal, protection, tutor or wipe), the added card must perform that same role: a theme card that also ramps may \
replace a ramp card; a card that doesn't ramp may not.
- Every added card must be a real Magic card spelled exactly as its English Oracle name, legal in Commander, inside \
the color identity, within the bracket rules and price cap, and not already in the deck. No lands and no board wipes \
as adds. No 2-card infinite combos at brackets 1-3. At most 15 changes; fewer is fine.
- Score every card you add on the scoring rubric (M, T, E, R and its purpose). Code checks those scores for a \
defensible purpose; when the scorer already rated the card, its scores are used instead of yours, so score honestly.

Writing (plain, specific, no hype; don't quote EDHREC percentages):
- identity: a deck name like a real precon, the design identity (how the interpretation connects to the commander), \
the core gameplay loop, and how the plan wins.
- selections: one per theme job and per contested role: the function to preserve, strongest, most_thematic, \
balanced, chosen, why, and the tradeoff in cost, reliability, interaction or power.
- signature: 8-12 of the most important inclusions in the FINAL deck: role, purpose (mechanical, thematic, \
experiential or role: why it is in THIS deck), concept_link, and over (the plausible alternative it beat, or ""). For \
any card without a real theme link, staple or not, write concept_link "mechanical only" and explain its mechanical \
purpose honestly; never invent flavor.
- alternatives: 3-6 meaningful substitutions, each marked stronger, more_flavorful or balanced, with instead_of and \
an honest tradeoff.
- creative_check: one answer per dimension about the final deck, ok false when it falls short: identity (is the \
concept clear and specific to this commander?), expression (do the cards mechanically express the fantasy?), \
experience (does it play well: real decisions, memorable signature interactions, flexibility, satisfying games?), \
cohesion (do the cards connect into one plan and one theme, judged on the whole deck and not on the share of on-theme \
cards?), distinctiveness (choices a player wouldn't find alone that still do something; did popularity displace \
better fits?). This is your self-check; an ok false makes code reopen the deck once.
- relationships: the cards in the FINAL deck that work together, by package id from the Packages section: 2-3 cards \
each; the commander counts as a deck card, so name it exactly when it is part of the interaction; type rules (their \
rules text interacts: quote, for each card, the exact words of its rules text that make it work, copied as printed), \
synergy (they help each other without a direct rules interaction) or theme (a story or tone link). Code checks every \
quote word for word; a paraphrase, or a card left unquoted, is recorded as inferred. Cover every package, and tie each \
theme card to at least one other card where you honestly can.
- closing_paths: primary and backup: how the deck wins, the deck cards each path needs (the commander counts), what \
must be true for it (depends_on) and what stops it (vulnerable_to). Code checks only that the cards are in the deck, \
so don't overstate.
- essentials: for each essential in the creative brief: kept, changed or lost, and why.
- notes: one for every nonland card in the final deck: a one-or-two-word label (enabler, payoff, ramp, interaction, \
protection, finisher, value engine, flavor...), its purpose (mechanical, thematic, experiential or role) and one or \
two sentences on what it does for THIS deck.
- kept_despite_baggage: cards marked [BAGGAGE: term] name something the concept excludes. Swap each for an \
equivalent, or keep it and list it here with the reason it still belongs.
- custom_gaps: up to 3 places where no real card captures what the concept needs (a job still under its target, or a \
signature moment nothing prints). For each: the job id (or ""), what's missing, and a playtest-card idea. These are \
labelled CUSTOM in the app: they are not real cards and never take a deck slot. Leave empty if real cards cover it.
- If the chosen direction ends in "-light" (for example "C-light") because code found a job's card pool too thin, \
keep the original concept alive anyway: in the deck name, in 2-3 signature picks, and say so in identity."""
CURATE_SYSTEM += "\n\nThe scoring rubric for cards you add:\n" + SCORE_RUBRIC

_STR = {"type": "string"}
_LIST = {"type": "array", "items": _STR}
_PURPOSE = {"type": "string", "enum": PURPOSES}
_PATH = {"type": "object", "properties": {"how": _STR, "cards": _LIST, "depends_on": _LIST, "vulnerable_to": _LIST},
         "required": ["how", "cards", "depends_on", "vulnerable_to"], "additionalProperties": False}
CURATE_SCHEMA = {
    "type": "object",
    "properties": {
        "identity": {"type": "object", "properties": {"name": _STR, "design_identity": _STR, "core_loop": _STR,
                                                      "win_plan": _STR},
                     "required": ["name", "design_identity", "core_loop", "win_plan"], "additionalProperties": False},
        "changes": {"type": "array", "items": {"type": "object", "properties": {
            "cut": _STR, "add": _STR, "job": _STR, "why": _STR, "M": {"type": "integer"}, "T": {"type": "integer"},
            "E": {"type": "integer"}, "R": {"type": "integer"}, "purpose": {"type": "string", "enum": PURPOSES}},
            "required": ["cut", "add", "job", "why", "M", "T", "E", "R", "purpose"], "additionalProperties": False}},
        "selections": {"type": "array", "items": {"type": "object", "properties": {
            k: _STR for k in ("job", "function", "strongest", "most_thematic", "balanced", "chosen", "why", "tradeoff")},
            "required": ["job", "function", "strongest", "most_thematic", "balanced", "chosen", "why", "tradeoff"],
            "additionalProperties": False}},
        "signature": {"type": "array", "items": {"type": "object", "properties": {
            "name": _STR, "role": _STR, "purpose": _PURPOSE, "concept_link": _STR, "over": _STR},
            "required": ["name", "role", "purpose", "concept_link", "over"], "additionalProperties": False}},
        "alternatives": {"type": "array", "items": {"type": "object", "properties": {
            "name": _STR, "kind": {"type": "string", "enum": ["stronger", "more_flavorful", "balanced"]},
            "instead_of": _STR, "tradeoff": _STR},
            "required": ["name", "kind", "instead_of", "tradeoff"], "additionalProperties": False}},
        "creative_check": {"type": "array", "items": {"type": "object", "properties": {
            "dimension": {"type": "string", "enum": DIMENSIONS}, "answer": _STR, "ok": {"type": "boolean"}},
            "required": ["dimension", "answer", "ok"], "additionalProperties": False}},
        "relationships": {"type": "array", "items": {"type": "object", "properties": {
            "cards": _LIST, "package": _STR, "type": {"type": "string", "enum": ["rules", "synergy", "theme"]},
            "how": _STR, "quotes": {"type": "array", "items": {"type": "object", "properties": {
                "card": _STR, "text": _STR}, "required": ["card", "text"], "additionalProperties": False}}},
            "required": ["cards", "package", "type", "how", "quotes"], "additionalProperties": False}},
        "closing_paths": {"type": "object", "properties": {"primary": _PATH, "backup": _PATH},
                          "required": ["primary", "backup"], "additionalProperties": False},
        "essentials": {"type": "array", "items": {"type": "object", "properties": {
            "id": _STR, "status": {"type": "string", "enum": ["kept", "changed", "lost"]}, "why": _STR},
            "required": ["id", "status", "why"], "additionalProperties": False}},
        "notes": {"type": "array", "items": {"type": "object", "properties": {
            "name": _STR, "label": _STR, "purpose": _PURPOSE, "why": _STR},
            "required": ["name", "label", "purpose", "why"], "additionalProperties": False}},
        "kept_despite_baggage": {"type": "array", "items": {"type": "object", "properties": {"name": _STR, "why": _STR},
                                                            "required": ["name", "why"], "additionalProperties": False}},
        "custom_gaps": {"type": "array", "items": {"type": "object", "properties": {
            "job": _STR, "missing": _STR, "idea": _STR},
            "required": ["job", "missing", "idea"], "additionalProperties": False}},
    },
    "required": ["identity", "changes", "selections", "signature", "alternatives", "creative_check", "notes",
                 "kept_despite_baggage", "custom_gaps", "relationships", "closing_paths", "essentials"],
    "additionalProperties": False,
}


def _scores(e):
    return "%d/%d/%d/%d %.0f" % (e["M"], e["T"], e["E"], e["R"], e["total"]) if "total" in e else "unscored"


def curate_prompt(cdb, info, brief, skel, deck, pool, bracket, max_price, memory="", view=None):
    rules = builder.BRACKET_RULES[bracket]
    by_name = {e["name"]: e for e in pool}
    counts = job_counts(deck, brief["jobs"])
    slots = collections.Counter(d["slot"] for d in deck)
    lines = ["# Commander"]
    for c in (info["card"], info.get("partner")):
        if c:
            lines.append(_card_line(c))
    lines.append("Color identity: %s. Bracket %d (%s): Game Changers %s, tutors up to %s, 2-card infinite combos %s. "
                 "Price cap: %s per card." % (
                     info["color_identity"] or "colorless", bracket, builder.BRACKET_NAMES[bracket],
                     rules["max_gc"] if rules["max_gc"] < 99 else "any",
                     rules["max_tutors"] if rules["max_tutors"] < 99 else "any",
                     "allowed" if rules["two_card_combos"] else "banned",
                     "$%.0f" % max_price if max_price else "none"))
    lines.append("\n# Identity (from step 1)")
    lines += _identity_lines(brief)
    if brief["brief"].get("risks"):
        lines.append("Risks: " + "; ".join(brief["brief"]["risks"]))
    cb = directions.creative_brief(brief)
    lines.append("\n# Creative brief (keep it alive)")
    lines.append("Promise: %s Metaphor: %s Not the predictable list: %s" % (cb["promise"], cb["metaphor"],
                                                                           cb["distinction"]))
    lines += ["Essential %s (%s%s): %s" % (e["id"], e["kind"], ", package " + e["package"] if e["package"] else "",
                                           e["what"]) for e in cb["essentials"]]
    lines += ["Intended interaction: %s%s" % (i["how"], " (%s)" % ", ".join(i["cards"]) if i["cards"] else "")
              for i in cb["interactions"]]
    lines.append("Win path from step 1: %s Needs: %s." % (cb["win_path"]["how"] or "-",
                                                         ", ".join(cb["win_path"]["needs"]) or "-"))
    lines.append("\n# Theme jobs (id | name | have | target | what it means)")
    lines += ["%s | %s | %d | %d-%d | %s" % (j["id"], j["name"], counts[j["id"]], j["min"], j["max"], j["description"])
              for j in brief["jobs"]]
    if view:
        lines.append("\n# Packages (id | name | essential or optional, twist | loop | jobs: part have/target | cards "
                     "in the draft)")
        for p in view["packages"]:
            kind = ("essential" if p["essential"] else "optional") + (", twist" if p["twist"] else "")
            lines.append("%s | %s | %s | %s | %s | %s" % (
                p["id"], p["name"], kind, p["loop"] or "-",
                ", ".join("%s %s %d/%d" % (j["id"], j["part"], j["have"], j["min"]) for j in p["jobs"]) or "-",
                ", ".join(p["cards"]) or "-"))
        if view["isolated"]:
            lines.append("Theme cards tied to nothing yet (no relationship and no scorer link to a deck card; links "
                         "are name-only and unverified): " + ", ".join(view["isolated"]))
    lines.append("\n# Skeleton roles (have/target): " + ", ".join("%s %d/%d" % (r, slots[r], skel[r])
                                                                  for r in builder.ROLE_SLOTS))
    floor = body_floor(info)
    if floor:
        lines.append("\n" + body_line(floor, deck))
    lines.append("\n# Draft deck (slot | jobs | M/T/E/R total | card). [staple] = WotC auto-include: keep it")
    for d in sorted(deck, key=lambda d: (d["slot"] == "land", d["slot"], d["card"].get("cmc") or 0, d["name"])):
        if "Basic" in (d["card"].get("type_line") or ""):
            lines.append("land | %dx %s" % (d["qty"], d["name"]))
            continue
        staple = " [staple]" if by_name.get(d["name"], {}).get("staple_rate", 0) >= STAPLE else ""
        bag = " [BAGGAGE: %s]" % ", ".join(b["term"] for b in d["baggage"]) if d.get("baggage") else ""
        lines.append("%s | %s | %s | %s%s%s%s" % (d["slot"], ",".join(d.get("jobs") or []) or "-", _scores(d),
                                                  _card_line(d["card"]), staple, bag, body_tag(floor, d["card"])))
    used = {d["name"] for d in deck}
    unplayed = sorted((e for e in pool if e["name"] not in used and "total" in e), key=lambda e: -e["total"])
    lines.append("\n# Best unplayed candidates by job (card | M/T/E/R total | scorer's reason)")
    for j in brief["jobs"]:
        cands = [e for e in unplayed if j["id"] in e["jobs"]][:PER_JOB]
        if cands:
            lines.append("## " + j["id"])
            lines += ["%s | %s | %s%s" % (_card_line(e["card"]), _scores(e), e["reason"], _grounding(e))
                      for e in cands]
    comp = [e for e in unplayed if e["jobs"] and set(e["roles"]) & set(builder.ROLE_SLOTS)][:8]
    if comp:
        lines.append("\n# Role compressors: unplayed cards that do a theme job AND a skeleton role")
        lines += ["%s | roles %s | jobs %s | total %.0f" % (
            _card_line(e["card"]), ",".join(sorted(set(e["roles"]) & set(builder.ROLE_SLOTS))), ",".join(e["jobs"]),
            e["total"]) for e in comp]
    if memory:
        lines.append("\n" + memory)
    lines.append("\nCurate the deck. Return identity, changes, selections, signature, alternatives, creative_check, "
                 "relationships, closing_paths, essentials and a note for every nonland card in the final deck.")
    return "\n".join(lines)


def curate(cdb, info, brief, skel, deck, pool, bracket, max_price, memory="", client=None, cache_dir=None,
           view=None):
    prompt = curate_prompt(cdb, info, brief, skel, deck, pool, bracket, max_price, memory, view)
    call = claude.call(CURATE_SYSTEM, CURATE_SCHEMA, prompt, cache_dir or CACHE_DIR, client,
                       refusal_hint="The draft stays as code built it.", cutoff_hint="Try again.")
    return {"result": call["result"], "call": claude.call_meta(call)}


def role_floor(cdb, old, card, by_pool=None, claimed=None, gate=False):
    """A slot keeps its function. Role slots: the add must actually do the job (performs) and, when both are scored,
    be at least as strong mechanically as the card it replaces. Theme slots, with gate=True (Design builds): the add
    needs a defensible purpose (spec J), judged on add_scores: the pool's scores, else Claude's claim."""
    slot = old["slot"]
    if slot == "synergy":
        return purpose_floor(add_scores(card, by_pool, claimed)) if gate else None
    if slot not in builder.ROLE_SLOTS:
        return None
    if not performs(cdb, card, slot):
        return "the deck needs this %s slot, and %s doesn't fill that role" % (slot, card["name"])
    old_m = BASE_M if old.get("self_scored") else old.get("M", BASE_M)  # Claude's own claim isn't the bar
    new_m = (by_pool or {}).get(card["name"], {}).get("M")
    if new_m is not None and new_m < old_m:
        return "%s is weaker at the %s job (mechanics %d vs %d)" % (card["name"], slot, new_m, old_m)
    return None


def apply_changes(cdb, info, deck, pool, result, jobs, bracket, max_price, never=(), max_changes=MAX_CHANGES):
    deck = [dict(d) for d in deck]
    by_pool = {e["name"]: e for e in pool}
    job_ids = {j["id"] for j in jobs}
    floor = body_floor(info)
    applied, rejected, added, cuts = [], [], set(), set()
    for ch in result.get("changes") or []:
        if len(applied) >= max_changes:
            rejected.append(dict(ch, reason="over the %d-change limit" % max_changes))
            continue
        cut = designer._lookup(cdb, ch.get("cut"))
        cut_name = cut["name"] if cut else ch.get("cut")
        if cut_name in added:  # a chain (A->B, then B->C) would hide A's cut from later checks and reverts
            rejected.append(dict(ch, reason="%s was added earlier in this batch; cut the original card instead"
                                 % cut_name))
            continue
        i = next((k for k, d in enumerate(deck) if d["name"] == cut_name), None)
        if i is None:
            rejected.append(dict(ch, reason="%s isn't in the deck" % cut_name))
            continue
        old = deck[i]
        if old["slot"] == "land":
            rejected.append(dict(ch, reason="lands stay with the mana base"))
            continue
        if old.get("pet"):
            rejected.append(dict(ch, reason="%s is the player's pet card and stays" % old["name"]))
            continue
        if by_pool.get(old["name"], {}).get("staple_rate", 0) >= STAPLE:
            rejected.append(dict(ch, reason="%s is a WotC auto-include and stays" % old["name"]))
            continue
        card = designer._lookup(cdb, ch.get("add"))
        reason = designer.NEVER if card and card["name"] in never else None
        if card and card["name"] in cuts:  # undoing that cut later would put a second copy in the deck
            reason = "%s was cut earlier in this batch" % card["name"]
        reason = reason or designer.why_not(cdb, card, info, bracket, max_price, deck[:i] + deck[i + 1:],
                                            allow_wipe=old["slot"] == "wipe")
        reason = reason or role_floor(cdb, old, card, by_pool, claimed=ch, gate=True)
        reason = reason or body_refusal(floor, deck, old, card)
        if reason:
            rejected.append(dict(ch, reason=reason))
            continue
        e = by_pool.get(card["name"]) or {}
        new = {"name": card["name"], "qty": 1, "slot": old["slot"], "card": card,
               "score": round(e.get("score", 0.0), 2), "why": ch.get("why") or "designer pick", "tag": "design",
               "replaced": old["name"], "designer": True, "_was": old}
        new.update({k: e[k] for k in DESIGN_KEYS if k in e})
        attach_self_scores(new, add_scores(card, by_pool, ch))
        if ch.get("job") in job_ids:
            new["jobs"] = sorted(set(new.get("jobs") or []) | {ch["job"]})
        deck[i] = new
        added.add(card["name"])
        cuts.add(old["name"])
        applied.append({"cut": old["name"], "add": card["name"], "job": ch.get("job") or "", "why": new["why"]})
    return deck, applied, rejected


def apply_notes(cdb, deck, result):
    notes = {}
    for n in result.get("notes") or []:
        c = designer._lookup(cdb, n.get("name"))
        notes[c["name"] if c else n.get("name")] = n
    out = []
    for d in deck:
        n = notes.get(d["name"])
        if n and "Basic" not in (d["card"].get("type_line") or ""):
            d = dict(d, why=n.get("why") or d["why"], label=(n.get("label") or d.get("label") or "").lower()[:24],
                     designer=True)
            if n.get("purpose") in PURPOSES:  # curation's stated purpose (spec K); revise notes carry none
                d["purpose"] = n["purpose"]
        out.append(d)
    return out


MAX_CUSTOM = 3


def custom_gaps(result, jobs):
    """Curation's custom-card ideas, capped, each tied to a known job id or none. Marked custom: never a deck slot."""
    ids = {j["id"] for j in jobs}
    return [{"job": g.get("job") if g.get("job") in ids else "", "missing": g.get("missing") or "",
             "idea": g.get("idea") or "", "custom": True} for g in (result.get("custom_gaps") or [])[:MAX_CUSTOM]]


def keep_signature(cdb, deck, signature):
    """(kept, dropped names): signature picks must be in the final deck; a rejected or reverted swap can leave one
    named that never made it."""
    names = {d["name"] for d in deck}
    kept, dropped = [], []
    for s in signature:
        c = designer._lookup(cdb, s.get("name"))
        name = c["name"] if c else s.get("name")
        if name in names:
            kept.append(dict(s, name=name))
        else:
            dropped.append(name)
    return kept, dropped


def flag_rejected(deck, rejected, concept, selections):
    """Claude writes its prose before code checks its swaps. Mark selection rows whose chosen card didn't make the
    deck, and add a caveat for each rejected card the concept text still names. Returns (concept, selections)."""
    names = {d["name"] for d in deck}
    why = {}
    for r in rejected:
        n = r.get("add")
        if n and n not in names:
            why.setdefault(n, r["reason"])
    rows = []
    for s in selections:  # "chosen" is often a list of cards ("Shadowspear, Campsite Cuisine, ...")
        hits = [n for n in why if n in (s.get("chosen") or "")]
        rows.append(dict(s, rejected="; ".join("%s: %s" % (n, why[n]) for n in hits)) if hits else s)
    concept = dict(concept or {})
    text = " ".join(str(concept.get(k) or "") for k in ("design_identity", "core_loop", "win_plan"))
    concept["caveats"] = ["Mentions %s, which isn't in the deck: %s." % (n, r) for n, r in why.items() if n in text]
    return concept, rows


def refill_from(cdb, info, pool, bracket, max_price, never=()):
    """A refill(slot, rest, skip) for revert_combos: the best-scoring unplayed pool card, not named in skip (the adds
    being reverted), that is legal next to rest and does the slot's role (a role slot) or has a defensible purpose (a
    theme slot). None if nothing fits."""
    ranked = sorted((e for e in pool if e.get("primary") != "land" and e["name"] not in never),
                    key=lambda e: -e.get("score", 0))

    def refill(slot, rest, skip=()):
        used = {d["name"] for d in rest} | set(skip)
        for e in ranked:
            if e["name"] in used or (slot in builder.ROLE_SLOTS and not performs(cdb, e["card"], slot)):
                continue
            if slot == "synergy" and defensible(e) is False:
                continue
            if designer.why_not(cdb, e["card"], info, bracket, max_price, rest, allow_wipe=slot == "wipe") is None:
                return _carry({"name": e["name"], "qty": 1, "slot": slot, "card": e["card"],
                               "score": round(e.get("score", 0.0), 2),
                               "why": e.get("reason") or "; ".join(e.get("why") or [])}, {e["name"]: e})
        return None
    return refill


def revert_combos(info, deck, bracket, combos, refill=None):
    """Undo curation and job-balancing adds (entries with "_was") that complete a 2-card infinite the bracket bans.
    Commander is singleton: when the card an add replaced is still in the deck elsewhere (upgrade_roles moved it into a
    role slot), the slot takes refill(slot, rest, skip) instead. Returns (deck, combos, rejected)."""
    if builder.BRACKET_RULES[bracket]["two_card_combos"]:
        return deck, combos, []
    found = builder.find_combos(info, deck)
    if found is None:
        return deck, [c for c in combos or [] if c["cards"]] + [builder.COMBO_CHECK_SKIPPED], []
    added = {d["name"]: d for d in deck if d.get("_was")}
    bad = {n for c in found if c["size"] <= 2 and c["infinite"] for n in c["cards"] if n in added}
    if not bad:
        return deck, found, []
    rejected = [{"add": n, "cut": added[n]["_was"]["name"], "reason": "completes a 2-card infinite combo"}
                for n in sorted(bad)]
    out = list(deck)
    for k, d in enumerate(deck):
        if d["name"] not in bad:
            continue
        others = {x["name"] for m, x in enumerate(out) if m != k}
        back = d["_was"]
        while back["name"] in others and back.get("_was"):
            back = back["_was"]
        if back["name"] in others and refill:  # never the add being reverted, or another one
            back = refill(d["slot"], out[:k] + out[k + 1:], bad) or back
        out[k] = back
    deck = out
    again = builder.find_combos(info, deck)
    if again is None:  # Spellbook went down mid-check: keep what we know, minus the combos just undone
        again = [c for c in found if not set(c["cards"]) & bad] + [builder.COMBO_CHECK_SKIPPED]
    return deck, again, rejected


def report(cdb, model, info, skel, deck, bracket, brief, combos, rejected, limitations, calls, kept=None):
    rep = builder.validate(cdb, model, info, skel, deck, bracket)
    issues = list(rep["issues"])
    if combos and not builder.BRACKET_RULES[bracket]["two_card_combos"]:
        issues += ["2-card combo in deck: " + " + ".join(c["cards"])
                   for c in combos if c["cards"] and c["size"] <= 2 and c["infinite"]]
    slots = collections.Counter(d["slot"] for d in deck)
    counts = job_counts(deck, brief["jobs"])
    b = brief["brief"]
    claims = [c for c in (b.get("tone") or []) + (b.get("lore") or []) + [b.get("interpretation") or {}]
              if c.get("claim")]
    if combos is None:
        combo_check = "not run"
    elif any(not c["cards"] for c in combos):
        combo_check = "skipped (Commander Spellbook unreachable)"
    else:
        combo_check = "checked with Commander Spellbook"
    return {"total": rep["total"], "issues": issues, "legal": not issues,
            "roles": [{"role": r, "have": slots[r], "target": skel[r]} for r in builder.ROLE_SLOTS],
            "jobs": [{"id": j["id"], "name": j["name"], "have": counts[j["id"]], "min": j["min"], "max": j["max"]}
                     for j in brief["jobs"]],
            "combo_check": combo_check, "rejected": rejected, "limitations": limitations,
            "baggage": [{"name": d["name"], "term": b["term"], "where": b["where"],
                         "kept_why": {k["name"]: k["why"] for k in kept or []}.get(d["name"])}
                        for d in deck for b in d.get("baggage") or []],
            "depth": brief.get("depth"),
            "claims": len(claims), "recall_claims": sum(1 for c in claims if c.get("label") == "model-recall"),
            "edhrec_date": net.cached_at(edhrec.BASE + "commanders/%s.json" % info["slug"]),
            "calls": {k: {"cost_usd": v["cost_usd"], "seconds": v.get("seconds"), "cached": v["cached"],
                          "billing": v.get("billing") or "api"} for k, v in calls.items()},
            "billing": "subscription" if any(v.get("billing") == "subscription" for v in calls.values()) else "api",
            "cost_usd": round(sum(v["cost_usd"] for v in calls.values() if not v["cached"]), 4),
            "note": NOTE}
