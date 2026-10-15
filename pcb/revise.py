"""Revise a finished deck from the player's comment: one structured Claude call, at most 8 validated swaps.

The prompt is fully determined by the deck, the comment, the comments that led to this revision, and memory (deck
reasons + craft lessons). No randomness and no timestamps, so the same comment on the same revision is a cache hit
(claude.call caches by prompt hash). Code checks every swap (designer.why_not, curate.role_floor, pets, staples,
lands) and writes the impact notes; Claude never states a stat.
"""
import collections
import os

from . import builder, claude, curate, designer, engine, impact, net, roles

CACHE_DIR = os.path.join(net.CACHE, "revise")
MAX_CHANGES = 8
SHORTLIST = 60
PER_GROUP = 6
MAX_COMMENT = 1000
MAX_LEARNED = 5

SYSTEM = """You are the lead designer revising a finished Commander precon after the player's feedback. The deck \
already matches real WotC precons: its skeleton (lands, ramp, card draw, removal, board wipes, protection) and its \
numbers are the foundation. Answer the player's comment with the smallest set of swaps that does what they asked, \
and keep everything else the same.

Rules:
- At most 8 swaps. Fewer is better when fewer answers the comment. If the comment asks for something these rules \
forbid, say so in the reply and make no swap for it.
- Only cut cards listed in the deck. Never cut a card marked [keep], and never cut a land.
- A card in a skeleton role slot (ramp, draw, removal, wipe, protection, tutor) may only be replaced by a card that \
does the same role. Theme slots (synergy) may take any theme card.
- Every added card must be a real Magic card, spelled exactly as its English Oracle name, legal in Commander, inside \
the color identity, within the bracket rules and price cap, not already in the deck, and not a land or board wipe. \
Prefer the shortlist; your own ideas are allowed and are checked the same way.
- Keep the numbers in the precon range where you can. If a swap the player asked for pushes one out (less removal, \
a heavier curve), make it anyway and say so in its "why".
- Respect the player's notes for this deck and their craft lessons; they never override these rules.
- Don't create 2-card infinite combos at brackets 1-3.
- Score every card you add (M, T, E, R and its purpose) on the rubric at the end. In Design decks code checks those \
scores for a defensible purpose, and the deck scorer's own scores win when it already rated the card, so score \
honestly.

Writing:
- reply: one short paragraph to the player: what you changed and why, and anything you didn't do.
- changes: each "why" is one or two sentences on what the new card does for this deck.
- learned: what the comment says about the player's preferences, as short statements ("Wants fewer counterspells in \
this deck", "Prefers cheap interaction"). Use scope "craft" only for lessons about building any good precon that \
name no mechanic, creature type, theme or card; everything else is "deck". Empty if the comment only asks for a \
change.
Plain, specific language. No hype."""
SYSTEM += "\n\nThe scoring rubric for cards you add:\n" + curate.SCORE_RUBRIC

_STR = {"type": "string"}
SCHEMA = {
    "type": "object",
    "properties": {
        "reply": _STR,
        "changes": {"type": "array", "items": {"type": "object", "properties": {
            "cut": _STR, "add": _STR, "why": _STR, "M": {"type": "integer"}, "T": {"type": "integer"},
            "E": {"type": "integer"}, "R": {"type": "integer"}, "purpose": {"type": "string", "enum": curate.PURPOSES}},
            "required": ["cut", "add", "why", "M", "T", "E", "R", "purpose"], "additionalProperties": False}},
        "learned": {"type": "array", "items": {"type": "object", "properties": {
            "text": _STR, "scope": {"type": "string", "enum": ["craft", "deck"]}},
            "required": ["text", "scope"], "additionalProperties": False}},
    },
    "required": ["reply", "changes", "learned"],
    "additionalProperties": False,
}


def _rank(e):
    return e["total"] if "total" in e else e.get("score", 0)


def shortlist(state):
    """Unplayed nonland pool cards: the best few per theme job (or per role), then the best overall. Stable order.
    In Design builds, cards that fail the purpose gate are left out."""
    used = {d["name"] for d in state["deck"]}
    gate = state.get("mode") == "design"  # a Design add needs a defensible purpose: don't offer one that has none
    cands = sorted((e for e in state["pool"] if e["name"] not in used and e.get("primary") != "land"
                    and not (gate and curate.defensible(e) is False)),
                   key=lambda e: (-_rank(e), e["name"]))
    groups = collections.defaultdict(list)
    for e in cands:
        for g in (e.get("jobs") or [e.get("primary") or "synergy"]):
            groups[g].append(e)
    picks, seen = [], set()
    for g in sorted(groups):
        for e in groups[g][:PER_GROUP]:
            if e["name"] not in seen:
                picks.append(e)
                seen.add(e["name"])
    picks += [e for e in cands if e["name"] not in seen]
    return sorted(picks[:SHORTLIST], key=lambda e: (-_rank(e), e["name"]))


def _keep(by_pool, d):
    return d.get("pet") or by_pool.get(d["name"], {}).get("staple_rate", 0) >= curate.STAPLE


def _limit(n):
    return n if n < 99 else "any"


def build_prompt(cdb, model, state, comment, memory="", earlier=()):
    info, bracket, max_price = state["info"], state["bracket"], state.get("max_price")
    rules = builder.BRACKET_RULES[bracket]
    by_pool = {e["name"]: e for e in state["pool"]}
    lines = ["# Commander"]
    for c in (info["card"], info.get("partner")):
        if c:
            lines.append(designer._card_line(c))
    lines.append("Color identity: %s. Bracket %d (%s): Game Changers %s, tutors up to %s, 2-card infinite combos %s. "
                 "Price cap: %s per card." % (
                     info["color_identity"] or "colorless", bracket, builder.BRACKET_NAMES[bracket],
                     _limit(rules["max_gc"]), _limit(rules["max_tutors"]),
                     "allowed" if rules["two_card_combos"] else "banned",
                     "$%.0f" % max_price if max_price else "none"))
    s = (state.get("engine") or engine.read_engine(info)).get("summary") or {}
    lines.append("Engine (rules-based read): trigger %s; scales with %s; payoff %s." % (
        s.get("trigger") or "?", s.get("scaling") or "?", s.get("payoff") or "?"))
    lands = sum(d["qty"] for d in state["deck"] if d["slot"] == "land")
    floor = curate.body_floor(info) if state.get("mode") == "design" else None
    lines.append("\n# Current deck (slot | role | tag | card). [keep] = pet card or WotC staple: don't cut")
    lines.append("%d lands (fixed)." % lands)
    for d in sorted((d for d in state["deck"] if d["slot"] != "land"),
                    key=lambda d: (d["slot"], d["card"].get("cmc") or 0, d["name"])):
        lines.append("%s | %s | %s | %s%s%s" % (d["slot"], roles.primary_role(cdb.roles(d["card"])), d.get("tag", "proven"),
                                                designer._card_line(d["card"]), " [keep]" if _keep(by_pool, d) else "",
                                                curate.body_tag(floor, d["card"])))
    st = impact.stats(cdb, model, info, state["skel"], state["deck"], bracket)
    lines.append("\n# The numbers vs real precons")
    lines += ["%s %s (precons %s–%s)" % (m, impact._num(r["value"]), impact._num(r["precon_range"][0]),
                                         impact._num(r["precon_range"][1])) for m, r in st["rows"].items()]
    lines.append("Curve (mana value: count, precon ≈ target): " + ", ".join(
        "%s: %d (≈%s)" % ("7+" if c["mv"] == 7 else c["mv"], c["count"], impact._num(c["target"])) for c in st["curve"]))
    lines.append("Game Changers %d (bracket allows %s); non-land tutors %d (allows %s)." % (
        st["game_changers"], _limit(rules["max_gc"]), st["tutors"], _limit(rules["max_tutors"])))
    if floor:
        lines.append("\n" + curate.body_line(floor, state["deck"]))
    if memory:
        lines.append("\n" + memory)
    if earlier:
        lines.append("\n# Earlier comments on this deck (oldest first)")
        lines += ["- " + c for c in earlier]
    lines.append("\n# Shortlist: legal unplayed cards from this deck's pool (card | role | score)")
    for e in shortlist(state):
        extra = " | %s" % e["reason"] if e.get("reason") else ""
        lines.append("%s | %s | %s%s" % (designer._card_line(e["card"]), e.get("primary") or "synergy",
                                         impact._num(round(float(_rank(e)), 2)), extra))
    lines.append("\n# The player's comment\n" + comment)
    lines.append("\nRevise the deck: up to %d swaps that answer the comment, a reply, and what you learned." % MAX_CHANGES)
    return "\n".join(lines)


def apply(cdb, model, state, result):
    """Validate Claude's swaps against the deck. Returns (deck, applied, rejected)."""
    info, bracket, max_price = state["info"], state["bracket"], state.get("max_price")
    design = state.get("mode") == "design"  # the purpose gate is Design-only; Precon revisions validate as before
    floor = curate.body_floor(info) if design else None  # so is the bodies floor
    deck = [{k: v for k, v in d.items() if k != "_was"} for d in state["deck"]]  # only this revise's adds revert
    by_pool = {e["name"]: e for e in state["pool"]}
    never = designer.never_set(cdb, state)
    applied, rejected, cuts = [], [], set()
    for ch in result.get("changes") or []:
        if len(applied) >= MAX_CHANGES:
            rejected.append(dict(ch, reason="over the %d-swap limit" % MAX_CHANGES))
            continue
        cut = designer._lookup(cdb, ch.get("cut"))
        cut_name = cut["name"] if cut else (ch.get("cut") or "")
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
        if by_pool.get(old["name"], {}).get("staple_rate", 0) >= curate.STAPLE:
            rejected.append(dict(ch, reason="%s is a WotC auto-include and stays" % old["name"]))
            continue
        card = designer._lookup(cdb, ch.get("add"))
        reason = designer.NEVER if card and card["name"] in never else None
        if card and card["name"] in cuts:  # reverting that cut later would put a second copy in the deck
            reason = "%s was cut earlier in this batch" % card["name"]
        reason = reason or designer.why_not(cdb, card, info, bracket, max_price, deck[:i] + deck[i + 1:],
                                            allow_wipe=old["slot"] == "wipe")
        reason = reason or curate.role_floor(cdb, old, card, by_pool, claimed=ch, gate=design)
        reason = reason or curate.body_refusal(floor, deck, old, card)
        if reason:
            rejected.append(dict(ch, reason=reason))
            continue
        before = impact.stats(cdb, model, info, state["skel"], deck, bracket)
        e = by_pool.get(card["name"]) or {}
        new = {"name": card["name"], "qty": 1, "slot": old["slot"], "card": card,
               "score": round(e.get("score", 0.0), 2), "why": ch.get("why") or "revised for your comment",
               "tag": "design", "replaced": old["name"], "designer": True, "_was": old}
        new.update({k: e[k] for k in curate.DESIGN_KEYS if k in e})
        if design:
            curate.attach_self_scores(new, curate.add_scores(card, by_pool, ch))
        deck[i] = new
        cuts.add(old["name"])
        new["impact"] = impact.notes(before, impact.stats(cdb, model, info, state["skel"], deck, bracket), bracket)
        applied.append({"cut": old["name"], "add": card["name"], "why": new["why"], "impact": new["impact"],
                        "self_scored": bool(new.get("self_scored"))})
    return deck, applied, rejected


def revise(cdb, model, state, comment, memory="", earlier=(), client=None, cache_dir=None, check_combos=True):
    comment = " ".join((comment or "").split())[:MAX_COMMENT]
    if not comment:
        raise ValueError("Write a comment first: what would you change?")
    prompt = build_prompt(cdb, model, state, comment, memory, list(earlier))
    call = claude.call(SYSTEM, SCHEMA, prompt, cache_dir or CACHE_DIR, client,
                       refusal_hint="The deck is unchanged.", cutoff_hint="Try a shorter comment.")
    r = call["result"]
    deck, applied, rejected = apply(cdb, model, state, r)
    combos = state.get("combos") or []
    if check_combos and applied:
        if builder.BRACKET_RULES[state["bracket"]]["two_card_combos"]:
            combos = builder.find_combos(state["info"], deck) or combos
        else:
            deck, combos, reverted = curate.revert_combos(state["info"], deck, state["bracket"], combos)
            rejected += reverted
            gone = {x["add"] for x in reverted}
            applied = [a for a in applied if a["add"] not in gone]
    learned = [x for x in r.get("learned") or [] if (x.get("text") or "").strip()][:MAX_LEARNED]
    return {"deck": deck, "combos": combos, "reply": r.get("reply") or "", "applied": applied, "rejected": rejected,
            "learned": learned, "self_scored": sum(1 for a in applied if a.get("self_scored")),
            "call": claude.call_meta(call)}
