"""Steps 3-5 of Design mode: score candidates, assemble the draft, curate it.

  score_candidates  Claude scores every candidate 0-5 on Mechanics, Theme, Role, Distinctiveness; code computes
                    total = 8 x (0.40M + 0.35T + 0.15R + 0.10D). No popularity term: EDHREC figures are evidence.
  assemble          the precon skeleton (lands, role counts, curve) filled by design score, then job balancing
  curate            Claude compares cards per job, proposes swaps and writes the reasons; code validates every
                    swap (legality, bracket, role floor) and writes the confidence report
"""
import os

from . import builder, claude, designer, net

CACHE_DIR = os.path.join(net.CACHE, "design")
WEIGHTS = {"M": 0.40, "T": 0.35, "R": 0.15, "D": 0.10}
EVIDENCE = ["rules", "gameplay", "name", "flavor_text", "art", "lore", "set"]
_card_line = designer._card_line

SCORE_SYSTEM = """You score candidate cards for one Commander deck. You get the deck's identity, its chosen \
direction and its theme jobs. Score every candidate on four 0-5 integer scales as part of THIS deck's concept, not as \
a universal ranking.

M Mechanical contribution: 5 essential, or an exceptional interaction with the commander; 4 strong support with good \
synergy or redundancy; 3 useful, does a needed job; 2 marginal, or a clearly better alternative exists; 1 contributes \
little to the plan; 0 can't do its job here.
T Thematic resonance: 5 defining, makes the fantasy recognizable or creates a signature interaction; 4 clearly \
reinforces it through behaviour, imagery, name or lore; 3 fits the mood; 2 a weak link that needs explaining; \
1 generic; 0 undermines the identity. A mechanical interaction can be an excellent thematic expression. A shared \
creature type, color or broad archetype alone is not a thematic link: score it 1-2 unless something else connects.
R Role and consistency: fills a needed theme job or skeleton role (ramp, card draw, removal, protection), helps the \
curve, adds useful redundancy. Don't reward a role that is already oversupplied.
D Distinctiveness: an interesting or less obvious expression of the concept. Never reward obscurity by itself; an \
unusual card must still do something worthwhile.

EDHREC figures show how established a card is with this commander. Use them to support or question a synergy claim, \
never as a reason by themselves; a low-inclusion card is not worse for being rare.

jobs: the theme job ids this card performs (none is fine). evidence: what the thematic link rests on: rules (its rules \
text), gameplay (how it plays in this deck), name, flavor_text, art (only the commander's art, which was seen in an \
earlier step; you have not seen these cards' art), lore (story knowledge: say so in the reason), set. reason: one \
short sentence on what the card does for this deck. Score every candidate exactly once, by its exact name."""

SCORE_SCHEMA = {
    "type": "object",
    "properties": {"scores": {"type": "array", "items": {"type": "object", "properties": {
        "name": {"type": "string"}, "M": {"type": "integer"}, "T": {"type": "integer"}, "R": {"type": "integer"},
        "D": {"type": "integer"}, "jobs": {"type": "array", "items": {"type": "string"}},
        "evidence": {"type": "array", "items": {"type": "string", "enum": EVIDENCE}}, "reason": {"type": "string"}},
        "required": ["name", "M", "T", "R", "D", "jobs", "evidence", "reason"], "additionalProperties": False}}},
    "required": ["scores"],
    "additionalProperties": False,
}


def total(m, t, r, d):
    return round(8 * (WEIGHTS["M"] * m + WEIGHTS["T"] * t + WEIGHTS["R"] * r + WEIGHTS["D"] * d), 2)


def _clamp(v):
    try:
        return max(0, min(5, int(v)))
    except (TypeError, ValueError):
        return 0


def _edhrec(e):
    if e.get("incl_best") or e.get("lift"):
        return "EDHREC: in %d%% of decks, lift %.1f" % (round(100 * e["incl_best"]), e["lift"])
    return "EDHREC: no data"


def _identity_lines(brief):
    b, d = brief["brief"], brief["directions"]
    return ["Mechanical thesis: " + b["mechanical_thesis"],
            "Interpretation: %s [%s]" % (b["interpretation"]["claim"], b["interpretation"]["label"]),
            "Chosen direction (%s): %s Packages: %s." % (d["chosen"], d["C"]["summary"], "; ".join(d["C"]["packages"])),
            "Tone: " + "; ".join(c["claim"] for c in b.get("tone") or [])]


def score_prompt(brief, candidates, taste_summary=""):
    lines = ["# Deck identity"] + _identity_lines(brief)
    lines.append("\n# Theme jobs (id: name, target count: what it means)")
    lines += ["%s: %s, %d-%d: %s" % (j["id"], j["name"], j["min"], j["max"], j["description"]) for j in brief["jobs"]]
    lines.append("Skeleton roles are filled separately: ramp, card draw, removal, board wipes, protection.")
    lines.append("\n# Candidates (card | roles | found by | EDHREC evidence)")
    for e in candidates:
        found = ", ".join(dict.fromkeys(p["name"] for p in e.get("pipelines") or [])) or "-"
        lines.append("%s | roles %s | found by %s | %s" % (_card_line(e["card"]), ",".join(sorted(e["roles"])),
                                                           found, _edhrec(e)))
    if taste_summary:
        lines.append("\n# This player's taste (from their past swaps and votes)\n" + taste_summary)
    lines.append("\nScore every candidate.")
    return "\n".join(lines)


def score_candidates(brief, candidates, taste_summary="", client=None, cache_dir=None):
    prompt = score_prompt(brief, candidates, taste_summary)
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
        m, t, r, d = (_clamp(s.get(k)) for k in ("M", "T", "R", "D"))
        scored.append(dict(e, M=m, T=t, R=r, D=d, total=total(m, t, r, d),
                           jobs=[j for j in s.get("jobs") or [] if j in job_ids],
                           evidence=[x for x in s.get("evidence") or [] if x in EVIDENCE],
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
DESIGN_KEYS = ("jobs", "M", "T", "R", "D", "total", "pipelines", "reason")


def design_pool(scored, base_pool):
    """Scored cards at total/10 (0-4, the scale fill_deck's curve and creature nudges expect) + the precon pool's
    lands and staples, which keep their precon scores. Unscored nonland cards are left out on purpose."""
    pool = [dict(e, score=e["total"] / 10) for e in scored]
    have = {e["name"] for e in pool}
    pool += [e for e in base_pool if e["name"] not in have and (e["primary"] == "land" or e["staple_rate"] >= STAPLE)]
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
    ranked = sorted((e for e in pool if "total" in e and e["primary"] != "land"), key=lambda e: -e["total"])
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
                                  {cand["name"]: cand}), replaced=old["name"])
            moves.append({"job": j["id"], "add": cand["name"], "cut": old["name"]})
            moved = True
            break
        if not moved:
            break
    return deck, moves


def assemble(cdb, model, info, skel, scored, base_pool, jobs, bracket=2, max_price=25.0, check_combos=True):
    pool = design_pool(scored, base_pool)
    deck = builder.fill_deck(cdb, model, info, skel, pool, bracket)
    combos = None
    if check_combos:
        deck, combos = builder.enforce_combos(cdb, model, info, skel, deck, pool, bracket)
    by_name = {e["name"]: e for e in pool}
    deck = [_carry(d, by_name) for d in deck]
    deck, moves = balance_jobs(cdb, info, deck, pool, jobs, bracket, max_price)
    return deck, pool, combos, moves
