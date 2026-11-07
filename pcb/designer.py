"""Claude as the deck designer.

After the builder has made a deck (proven + engine + spice), one Claude call plays the WotC lead designer:
  - names the deck and writes a short primer (pitch, how to play, key interactions, upgrade path)
  - breaks down the commander's engine in its own words
  - proposes up to N swaps for the theme slots: engine and spice picks, including cards the builder never saw
  - writes a designer-voice reason for every nonland card

Nothing Claude says touches the deck unchecked: apply_design() validates every swap (real card, commander-legal,
color identity, bracket rules, price cap, singleton, theme slots only) and reports what it rejected and why.
Optional: without the anthropic SDK or an API key the app works as before and hides the designer.
"""
import os

from . import builder, claude, creative, net, roles

MODEL, EFFORT, PRICE_PER_MTOK = claude.MODEL, claude.EFFORT, claude.PRICE_PER_MTOK
CACHE_DIR = os.path.join(net.CACHE, "designer")
LEVERS = ["enable", "grow", "cash_in", "second_axis", "legendary", "flavor"]
DesignerError = claude.ClaudeError  # kept: app.py and tests catch designer.DesignerError
cost_usd = claude.cost_usd
parse_result = claude.parse_result


# ------------------------------------------------------------------------------------------ setup
def load_env(path):
    """Read KEY=VALUE lines from a .env file into os.environ (never overriding what's already set)."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip().removeprefix("export ").strip()
            os.environ.setdefault(key, value.strip().strip("'\""))


def available():
    """(ok, reason) - whether the designer can run here."""
    if claude.backend() == "subscription":
        return claude.cli_ready()
    try:
        import anthropic  # noqa: F401
    except ImportError:
        pip = r".venv\Scripts\pip" if os.name == "nt" else ".venv/bin/pip"
        return False, "The anthropic SDK isn't installed: python3 -m venv .venv && %s install anthropic" % pip
    if not (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
        return False, "No API key: put ANTHROPIC_API_KEY=... in .env in the project folder, then restart the app."
    return True, None


# ------------------------------------------------------------------------------------------ prompt
SYSTEM = """You are the lead designer of a Wizards of the Coast Commander precon. A rules-driven builder has \
already made a 100-card deck: its skeleton (lands, ramp, card draw, removal, wipes, protection) matches real \
precons and is fixed. Your job is the part data can't do: make the deck creative, flavorful and coherent while \
keeping it effective at its power bracket.

How you think about a commander: every commander is an engine of trigger -> a number it scales with -> a payoff. \
Good picks pull one of these levers: enable the trigger, grow the number, cash in the payoff, add a second way to win, \
or exploit something about the commander itself (it's legendary, its creature types, its plane and story). \
Example of the bar: for Anowon, the Ruin Thief, Blackblade Reforged equips to a legendary for 3 and adds +1/+1 per land, \
so Anowon mills ten or more cards a hit; Quietus Spike's life loss isn't damage and adds no mill, but it turns the deck \
into a two-clock threat. Look for picks like these: specific, surprising, and mechanically real. Popular staples are \
already in the deck; don't propose a card just because it is popular.

Rules for changes:
- Only cut cards marked [cuttable] (theme slots). Never cut lands or role cards.
- Every added card must be a real Magic card, spelled exactly as its English Oracle name, legal in Commander, \
inside the commander's color identity, and obey the bracket rules and price cap given. Don't add a card already in \
the deck. Add theme cards: no lands and no board wipes. A theme card that also draws, ramps or interacts is fine \
(Ninja of the Deep Hours in a Rogue deck). Tutors only within the bracket's limit.
- kind "engine" = a card chosen for how its rules text pushes the engine. kind "spice" = a surprise or flavor pick; \
it must still do something for the deck, or say plainly that it's a flavor pick (lever "flavor").
- You may use fewer changes than allowed. Prefer the shortlist, but your own ideas are welcome.
- Don't create a 2-card infinite combo the bracket bans (see the bracket line).

Writing:
- notes: one entry for every nonland card in the final deck (after your changes). Each "why" is one or two short \
sentences in a designer's voice: what the card does for THIS deck and how it connects to the engine or another card. \
Use concrete numbers where they help ("with 9 lands, Anowon swings for 11 and mills 11"). Don't quote EDHREC \
percentages. "label" is one or two words: enabler, amplifier, payoff, second clock, ramp, card draw, interaction, \
board wipe, protection, finisher, value engine, flavor...
- concept: an evocative deck name like a real precon, a two-sentence pitch, how to play and win, 3-5 key \
interactions naming real cards in the deck, and 3-5 upgrade ideas.
- Plain, specific language. No hype."""

SCHEMA = {
    "type": "object",
    "properties": {
        "concept": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "pitch": {"type": "string"},
                "how_to_play": {"type": "string"},
                "key_interactions": {"type": "array", "items": {"type": "string"}},
                "upgrade_path": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["name", "pitch", "how_to_play", "key_interactions", "upgrade_path"],
            "additionalProperties": False,
        },
        "engine": {
            "type": "object",
            "properties": {
                "trigger": {"type": "string"},
                "scaling": {"type": "string"},
                "payoff": {"type": "string"},
                "levers": {"type": "array", "items": {
                    "type": "object",
                    "properties": {"lever": {"type": "string", "enum": LEVERS}, "idea": {"type": "string"}},
                    "required": ["lever", "idea"], "additionalProperties": False}},
            },
            "required": ["trigger", "scaling", "payoff", "levers"],
            "additionalProperties": False,
        },
        "changes": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "cut": {"type": "string"},
                "add": {"type": "string"},
                "kind": {"type": "string", "enum": ["engine", "spice"]},
                "lever": {"type": "string", "enum": LEVERS},
                "why": {"type": "string"},
            },
            "required": ["cut", "add", "kind", "lever", "why"], "additionalProperties": False}},
        "notes": {"type": "array", "items": {
            "type": "object",
            "properties": {"name": {"type": "string"}, "label": {"type": "string"}, "why": {"type": "string"}},
            "required": ["name", "label", "why"], "additionalProperties": False}},
    },
    "required": ["concept", "engine", "changes", "notes"],
    "additionalProperties": False,
}


def _oracle(card):
    return " ".join((card.get("oracle_text") or "").split())


def _card_line(card):
    return "%s %s | %s | %s" % (card["name"], card.get("mana_cost") or "", card.get("type_line") or "", _oracle(card))


def cuttable(cdb, deck):
    """Names of cards Claude may cut: theme slots whose primary role is synergy, never the player's pet cards or the
    cards the player swapped in by hand (tag "pick": a retry of a failed designer pass must not undo them)."""
    return {d["name"] for d in deck if d["slot"] == "synergy" and not d.get("pet") and d.get("tag") != "pick"
            and roles.primary_role(cdb.roles(d["card"])) == "synergy"}


def budget_for(level):
    _, n_engine, n_spice = creative.LEVELS[level]
    return n_engine + n_spice


def shortlist(info, deck, pool, n=60, taste=None):
    """Candidates the builder likes for creative slots, not already in the deck: engine fits, hidden gems, flavor."""
    used = {d["name"] for d in deck}
    cands = [e for e in pool if e["name"] not in used and e["primary"] == "synergy"]
    if cands and "levers" not in cands[0]:
        return []
    picks = []
    for key in (lambda e: creative.engine_score(e, taste), lambda e: creative.spice_score(e, info, taste),
                lambda e: e["lift"] or None):
        ranked = sorted((e for e in cands if key(e) is not None), key=lambda e: -key(e))
        picks += [e for e in ranked[:n // 3] if e not in picks]
    return picks[:n]


def build_prompt(cdb, state, memory=""):
    info, deck = state["info"], state["deck"]
    level = state["creativity"]
    bracket = state["bracket"]
    rules = builder.BRACKET_RULES[bracket]
    eng = state.get("engine") or {}
    cut_ok = cuttable(cdb, deck)
    lines = ["# Commander"]
    for c in (info["card"], info.get("partner")):
        if c:
            lines.append(_card_line(c))
    lines.append("Color identity: %s. Set: %s." % (info["color_identity"] or "colorless", info["card"].get("set_code")))
    lines.append("\n# Brief")
    lines.append("Theme: %s." % (state.get("theme") or "none chosen"))
    lines.append("Bracket %d (%s): %s Game Changers allowed, mass land denial %s, extra turns %s, 2-card infinite combos %s."
                 % (bracket, builder.BRACKET_NAMES[bracket], "no" if rules["max_gc"] == 0 else rules["max_gc"],
                    "allowed" if rules["mld"] else "banned", "allowed" if rules["extra_turns"] else "banned",
                    builder.COMBO_RULE[bracket]))
    lines.append("Price cap: %s per card." % ("$%.0f" % state["max_price"] if state.get("max_price") else "none"))
    name, n_engine, n_spice = creative.LEVELS[level]
    have = sum(1 for d in deck if d.get("tag") in ("engine", "spice"))
    lines.append("Creativity: %s. The deck may hold at most %d engine/spice cards in total (roughly %d engine, %d spice) "
                 "and has %d now. Cutting an engine or spice card swaps one for another; cutting a proven card adds "
                 "one, so it only works while there is room. Up to %d changes."
                 % (name, budget_for(level), n_engine, n_spice, have, budget_for(level)))
    s = eng.get("summary") or {}
    lines.append("\n# The builder's rules-text read of the engine (improve on it)")
    lines.append("Trigger: %s. Scales with: %s. Payoff: %s." % (s.get("trigger") or "?", s.get("scaling") or "?",
                                                                s.get("payoff") or "?"))
    if memory:
        lines.append("\n" + memory)
    lines.append("\n# Current deck (tag | role | card). [cuttable] = theme slot you may cut")
    for d in sorted(deck, key=lambda d: (d["slot"] == "land", d["slot"], d["card"].get("cmc") or 0, d["name"])):
        if "Basic" in (d["card"].get("type_line") or ""):
            lines.append("land | %dx %s" % (d["qty"], d["name"]))
            continue
        mark = " [cuttable]" if d["name"] in cut_ok else ""
        lines.append("%s | %s | %s%s" % (d.get("tag", "proven"), d["slot"], _card_line(d["card"]), mark))
    sl = shortlist(info, deck, state["pool"])
    if sl:
        lines.append("\n# Shortlist: legal, in-budget theme cards the builder found but didn't play")
        for e in sl:
            lines.append("%s | lift %.1f, in %d%% of decks, $%.2f" % (_card_line(e["card"]), e["lift"],
                                                                    100 * e["incl_best"], e["card"].get("price_usd") or 0))
    lines.append("\nDesign the deck. Return the concept, your engine breakdown, your changes, and a note for every "
                 "nonland card in the final deck.")
    return "\n".join(lines)


# ------------------------------------------------------------------------------------------ calling Claude
def _cache_path(prompt):
    return claude.cache_path(CACHE_DIR, SYSTEM, SCHEMA, prompt)


def call_claude(prompt, client=None):
    """One structured-output call. Returns {"result", "usage", "cost_usd", "seconds", "cached", "model"}."""
    return claude.call(SYSTEM, SCHEMA, prompt, CACHE_DIR, client,
                       refusal_hint="The deck stays as the builder made it.",
                       cutoff_hint="Try again with a lower creativity level.")


# ------------------------------------------------------------------------------------------ applying
def why_not(cdb, card, info, bracket, max_price, deck, allow_wipe=False):
    """Reason a proposed add is illegal for this deck, or None. allow_wipe: the add replaces a wipe (a wipe for a
    wipe keeps the skeleton's count)."""
    if card is None:
        return "not a real card name"
    if card["name"] in {d["name"] for d in deck}:
        return "already in the deck"
    if not card["legal_commander"]:
        return "not legal in Commander"
    if card["oracle_id"] in builder.commander_ids(info):
        return "it's the commander"
    if not set(card["color_identity"] or "") <= set(info["color_identity"]):
        return "outside the color identity (%s)" % (card["color_identity"] or "colorless")
    if roles.is_land(card):
        return "lands stay with the mana base"
    rules = builder.BRACKET_RULES[bracket]
    gcs = sum(1 for d in deck if d["card"].get("game_changer"))
    if card["game_changer"] and gcs >= rules["max_gc"]:
        return "a Game Changer, over the bracket %d limit" % bracket
    if card.get("reserved"):
        return "on the Reserved List"
    tags = cdb.tags.get(card["oracle_id"], set())
    if "mass-land-denial" in tags and not rules["mld"]:
        return "mass land denial is banned at this bracket"
    if "extra-turn" in tags and not rules["extra_turns"]:
        return "extra turns are banned at this bracket"
    if max_price and (card["price_usd"] or 0) > max_price:
        return "costs $%.2f, over the $%.0f cap" % (card["price_usd"], max_price)
    role = roles.primary_role(cdb.roles(card))
    if role == "wipe" and not allow_wipe:
        return "a board wipe, and the wipe count is part of the fixed skeleton"
    if _is_tutor(cdb, card) and sum(1 for d in deck if _is_tutor(cdb, d["card"])) >= rules["max_tutors"]:
        return "a tutor, and bracket %d allows %d" % (bracket, rules["max_tutors"])
    return None


NEVER = "on the player's never-play list from the questionnaire"


def never_set(cdb, state):
    """Exact names of the questionnaire's never-play cards (they also leave the pool, but Claude can name any card)."""
    found = (_lookup(cdb, n) for n in ((state.get("deck_brief") or {}).get("never") or []))
    return {c["name"] for c in found if c}


def _is_tutor(cdb, card):
    tags = cdb.tags.get(card.get("oracle_id"), set())
    return "tutor" in tags and "land-ramp" not in tags  # land fetching isn't restricted by any bracket


def _lookup(cdb, name):
    name = (name or "").strip()
    return cdb.by_name.get(name.lower()) or cdb.by_name.get(name.split(" // ")[0].lower())


def apply_design(cdb, state, result):
    """Validate Claude's changes and notes against the deck. Returns (deck, applied, rejected)."""
    info, bracket = state["info"], state["bracket"]
    deck = [dict(d) for d in state["deck"]]
    budget = budget_for(state["creativity"])
    pool = {e["name"]: e for e in state["pool"]}
    cut_ok = cuttable(cdb, deck)
    never = never_set(cdb, state)
    applied, rejected = [], []
    for ch in result.get("changes") or []:
        add_name, cut_name = ch.get("add", ""), ch.get("cut", "")
        if len(applied) >= budget:
            rejected.append(dict(ch, reason="over the %d-change budget for this creativity level" % budget))
            continue
        cut = _lookup(cdb, cut_name)
        cut_name = cut["name"] if cut else cut_name
        if cut_name not in cut_ok or cut_name not in {d["name"] for d in deck}:
            rejected.append(dict(ch, reason="%s isn't a theme slot that can be cut" % cut_name))
            continue
        creative_now = sum(1 for d in deck if d.get("tag") in ("engine", "spice"))
        cut_tag = next(d.get("tag", "proven") for d in deck if d["name"] == cut_name)
        if cut_tag not in ("engine", "spice") and creative_now >= budget:
            rejected.append(dict(ch, reason="the deck already has %d engine/spice cards, the limit at this level; "
                                            "cutting a proven card would add one more" % budget))
            continue
        card = _lookup(cdb, add_name)
        reason = NEVER if card and card["name"] in never else why_not(cdb, card, info, bracket,
                                                                      state.get("max_price"), deck)
        if reason:
            rejected.append(dict(ch, reason=reason))
            continue
        i = next(i for i, d in enumerate(deck) if d["name"] == cut_name)
        e = pool.get(card["name"])
        lever = ch.get("lever") if ch.get("lever") in LEVERS else None
        deck[i] = {"name": card["name"], "qty": 1, "slot": "synergy", "card": card,
                   "score": round(e["score"], 2) if e else 0.0, "why": ch.get("why") or "designer pick",
                   "tag": ch.get("kind") if ch.get("kind") in ("engine", "spice") else "spice",
                   "lever": lever if lever != "flavor" else None, "replaced": cut_name, "designer": True}
        deck[i]["label"] = creative.label_for(deck[i]) if deck[i]["lever"] else "flavor"
        cut_ok.discard(cut_name)
        applied.append({"cut": cut_name, "add": card["name"], "kind": deck[i]["tag"], "why": deck[i]["why"]})
    notes = {}
    for n in result.get("notes") or []:
        c = _lookup(cdb, n.get("name"))
        notes[c["name"] if c else n.get("name")] = n
    for d in deck:
        n = notes.get(d["name"])
        if n and "Basic" not in (d["card"].get("type_line") or ""):
            d["why"] = n["why"] or d["why"]
            d["label"] = (n.get("label") or d.get("label") or "").lower()[:24]
            d["designer"] = True
    return deck, applied, rejected


def design(cdb, state, memory="", client=None):
    """Full pass: prompt -> Claude -> validated deck. Returns a dict for the API (deck not serialized)."""
    prompt = build_prompt(cdb, state, memory)
    call = call_claude(prompt, client)
    deck, applied, rejected = apply_design(cdb, state, call["result"])
    r = call["result"]
    return {"deck": deck, "concept": r.get("concept"), "engine": r.get("engine"), "applied": applied,
            "rejected": rejected, "usage": call["usage"], "cost_usd": call["cost_usd"],
            "seconds": call.get("seconds"), "cached": call["cached"], "model": call.get("model", MODEL),
            "billing": call.get("billing") or "api"}
