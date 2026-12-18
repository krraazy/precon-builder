"""Cheat sheets: per-card scripts written by Claude in the simulator's own schema (slice 2, spec
docs/superpowers/specs/2026-10-21-graveyard-pilot-cheatsheets-design.md section 7; the research's step 4).

A sheet says, line by line of a card's Oracle text, what the card does in the words pcb/simcards.py already has
(when / subject / effect / amount / extra), what is read but not modelled (noops) and what it can't say (unread).
Written once, offline, through the Batch API with the API key in .env (never the subscription CLI), validated in
code (validate: unknown whens, effects, amounts, subject words and line indexes are dropped and listed), cached on
disk by hash(Oracle text, SCHEMA_VERSION, model, PROMPT_VERSION), and read at play time by the `claude` reader in
simcards.compile_card from the live directory only (LIVE, empty until a pilot's numbers are accepted and its sheets
promoted; PILOT holds a pilot run's sheets per model). Nothing calls a model at play time. No sheet carries a value,
grade or priority number: it says what a card does, never how good it is.

system_prompt(cdb)                  the schema in words, with four worked examples
schema()                            the JSON schema the model answers in (every field required; extras as key/value pairs)
request(cdb, card, model, effort)   one Batch API request ({"custom_id", "params"})
validate(cdb, card, sheet)          (abilities, noops [(line, words)], unread {lines}, errors [str])
run_batch(client, requests, ...)    {custom_id: {"sheet", "usage", "error", "model"}}
cost_usd(usage, model)              at Batch API prices
sheet_key / live_key / save_live / save_pilot / cached
agreement(forge, claude)            (exact, effect_only) over two readings of one line
"""
import datetime
import hashlib
import json
import os
import re
import time

from . import claude, net, simcards
from .simcards import CHOSEN, EFFECTS, KEYWORDS, NONTOKEN, ONCE, WHENS, Ability

PROMPT_VERSION = 2  # 2: modal bullets, monarch, the +1/+1 counter name, costs on triggers, keyword lists by comma
SCHEMA_VERSION = simcards.PARSER_VERSION
MODELS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5"}
EFFORT = "medium"
MAX_TOKENS = 6000
CACHE = os.path.join(net.CACHE, "cheatsheets")
LIVE = os.path.join(CACHE, "live")
PILOT = os.path.join(CACHE, "pilot")
# Batch API prices per million tokens (half the list prices): input, output, cache read
PRICES = {"claude-haiku-5-5": (0.05, 0.25, 0.005), "claude-sonnet-5-5": (1.0, 5.0, 0.10), "claude-opus-5-5": (2.0, 10.0, 0.10)}
_MARKERS = {"nontoken": NONTOKEN, "once": ONCE, "chosen": CHOSEN}
_EXTRA_WORDS = {"creature", "hand", "opponent", "blood", "land"}
_BOOLS = {"other", "incl_self", "batch", "cond", "tapped", "attacking", "any", "bounce", "edict", "fight", "one_sided",
          "clue", "impulse", "monarch", "extra_drop", "from_hand", "each", "team", "approx", "amass", "any_grave"}
_STRS = {"who": {"self", "one", "each", "all", "opponent"}, "until": {"turn", "next_turn", "ever"}, "to": {"battlefield", "hand"},
         "from": {"any", "not_battlefield"}, "whose": {"mine", "theirs", "any"}, "only": {"creature", "noncreature"},
         "kind": None, "cond_text": None, "modal": {"one", "any"}}
_KW_ALIASES = {"unblockable": simcards.UNBLOCKABLE, "can't be blocked": simcards.UNBLOCKABLE, "cant be blocked": simcards.UNBLOCKABLE,
               "shroud": simcards.HEXPROOF}


def _kw_bits(value):
    """Keyword bits from a comma list ("flying, double strike") or a list; unknown words are ignored."""
    words = value if isinstance(value, (list, tuple)) else str(value or "").split(",")
    bits = 0
    for w in words:
        w = str(w).strip().lower()
        bits |= KEYWORDS.get(w, _KW_ALIASES.get(w, 0))
    return bits
_INTS = {"nth", "hand", "min", "discard", "max_power", "max_cmc"}
_AMOUNTS = {"t", "p", "dmg"}
_WORD_LISTS = {"subject", "types", "what", "ignored"}
_CMPS = ("EQ", "GE", "GT", "LE", "LT", "NE")
_COND_SUBJECT = {"count", "cast", "entered", "grave"}
_COND_PLAIN = {"hand", "life", "lands", "power", "opp_lost", "gained", "grave_types"}


# ---------------------------------------------------------------------------------------------------- the prompt
EXAMPLES = [
    ("Sol Ring", ["{t}: add {c}{c}."],
     {"abilities": [{"line": 0, "when": "act", "subject": [], "effect": "mana", "amount": "2",
                     "extra": [{"key": "colors", "value": "C"}, {"key": "cost.tap", "value": "true"}]}],
      "noops": [], "unread": []}),
    ("Blood Artist", ["whenever cardname or another creature dies, target player loses 1 life and you gain 1 life."],
     {"abilities": [{"line": 0, "when": "dies", "subject": [], "effect": "drain", "amount": "1",
                     "extra": [{"key": "who", "value": "one"}, {"key": "whose", "value": "any"}, {"key": "incl_self", "value": "true"}]},
                    {"line": 0, "when": "dies", "subject": [], "effect": "gain", "amount": "1",
                     "extra": [{"key": "whose", "value": "any"}, {"key": "incl_self", "value": "true"}]}],
      "noops": [], "unread": []}),
    ("Mulldrifter", ["flying", "when cardname enters, draw two cards.", "evoke {2}{u}"],
     {"abilities": [{"line": 1, "when": "etb", "subject": [], "effect": "draw", "amount": "2", "extra": []}],
      "noops": [], "unread": []}),
    ("Anowon, the Ruin Thief", ["other rogues you control get +1/+1.",
                                "whenever one or more rogues you control deal combat damage to a player, that player mills a card for each 1 damage dealt to them. if the player mills at least one creature card this way, you draw a card."],
     {"abilities": [{"line": 0, "when": "static", "subject": [], "effect": "anthem", "amount": "1",
                     "extra": [{"key": "t", "value": "1"}, {"key": "scope", "value": "rogue"}, {"key": "other", "value": "true"}]},
                    {"line": 1, "when": "hit", "subject": ["rogue"], "effect": "mill", "amount": "damage",
                     "extra": [{"key": "who", "value": "one"}, {"key": "batch", "value": "true"}, {"key": "whose", "value": "mine"}]},
                    {"line": 1, "when": "hit", "subject": ["rogue"], "effect": "draw", "amount": "1",
                     "extra": [{"key": "batch", "value": "true"}, {"key": "whose", "value": "mine"}, {"key": "cond", "value": "true"},
                               {"key": "cond_text", "value": "if the player mills at least one creature card"}]}],
      "noops": [], "unread": []}),
]

WHEN_DOC = {
    "spell": "an instant or sorcery as it resolves", "etb": "when this card enters (or when you cast it)",
    "static": "always, while this permanent is out (anthem, grant, reduce, equip only)", "act": "an activated ability (give extra cost.*)",
    "self_attack": "whenever this creature attacks", "self_hit": "whenever this creature deals combat damage to a player",
    "self_dies": "when this creature dies", "attack": "whenever a creature of the subject you control attacks (batch=true for 'one or more' / 'whenever you attack')",
    "hit": "whenever a creature of the subject deals combat damage to a player (batch=true for 'one or more')",
    "eq_attack": "whenever the equipped or enchanted creature attacks", "eq_hit": "... deals combat damage to a player", "eq_dies": "... dies",
    "enters": "whenever another creature of the subject enters (whose=mine/theirs/any, other=true for 'another', incl_self=true for 'this or another')",
    "dies": "whenever a creature of the subject dies (whose, other, incl_self as for enters)",
    "upkeep": "at the beginning of your upkeep (each=true for 'each upkeep')", "end": "at the beginning of your end step (each=true for 'each end step')",
    "begin_combat": "at the beginning of combat on your turn", "cast": "whenever you cast a spell of the subject (subject may hold 'creature', 'noncreature', 'artifact'...)",
    "landfall": "whenever a land enters under your control", "on_draw": "whenever you draw a card (nth=2 for 'your second card each turn')",
    "on_gain": "whenever you gain life", "sac": "whenever you sacrifice a permanent of the subject",
    "to_grave": "whenever a card of the subject is put into your graveyard (from=any, or not_battlefield)", "leaves_grave": "whenever one or more cards leave your graveyard",
}
EFFECT_DOC = {
    "mana": "adds mana: amount = how much; colors = letters like WUBRG, C for colorless, or any",
    "land": "puts basic lands from your library onto the battlefield: amount; hand=N for lands that go to hand; from_hand=true; extra_drop=true for an extra land drop",
    "treasure": "makes Treasure tokens (amount)", "food": "makes Food tokens", "blood": "makes Blood tokens",
    "tokens": "makes creature tokens: amount, p, t (power/toughness as amounts), types (creature types), keywords (flying,haste...), tapped, attacking; amass=true for amass",
    "draw": "draws cards: amount; clue=true for investigate; impulse=true (+until=turn/next_turn/ever) for exile-and-may-play; discard=N for 'then discard N'; who=opponent when the opponent draws (two abilities when both of you draw); monarch=true with when=end for 'you become the monarch'",
    "drain": "an opponent loses life or takes noncombat damage: amount; who=one or each", "burn": "damage to any target: amount",
    "gain": "you gain life", "lose": "you lose life", "mill": "mills: amount; who=self (you), one, each, all",
    "poison": "poison counters to an opponent (amount; who=each)", "counters": "counters: kind=p1p1 for +1/+1 (the default), or charge, time, oil, loyalty...; scope=self, it (the creature the trigger is about), target, or team (+subject). The amount form for 'the number of +1/+1 counters on this' is ctr:p1p1",
    "energy": "you get energy", "anthem": "a lasting +X/+Y to creatures of the scope (static only): amount=X, t=Y, scope = a creature type list or self, other=true for 'other'",
    "pump": "+X/+Y until end of turn: amount=X, t=Y, scope as anthem or target/it/self", "grant": "gives keywords: amount = keyword list; scope; eot=true until end of turn",
    "equip": "(not for sheets: equipment bonuses are read from the card's own equip lines)", "reduce": "spells of the subject cost N less (amount); kind=ability for activated abilities of the subject",
    "removal": "destroys/exiles/bounces/shrinks one creature or permanent of an opponent's: amount=1; dmg=N for damage-based; any=true if it can hit noncreature permanents; bounce, edict, fight",
    "wipe": "destroys every creature (amount=1; one_sided=true if only opponents'; dmg=N for damage-based)", "counter": "counters a spell (only=creature/noncreature)",
    "protect": "hexproof/indestructible for a turn (team=true for your whole board)", "extra_combat": "an additional combat phase",
    "discard": "discards cards: amount; who=one/each for opponents", "tap": "taps opposing blockers: amount",
    "return": "returns cards from the graveyard: amount; what=card words; to=battlefield/hand; tapped=true; any_grave=true if from any graveyard",
}


def _types_words(cdb):
    forms = simcards._type_forms(cdb)
    return sorted(set(forms.values()))


def system_prompt(cdb):
    """The schema in words: the whens, the effects and their extras, the amount forms, the subject words, the
    cost keys, the conditions, the rules, and four worked examples. Stable text: it is cached across a batch."""
    lines = ["You turn one Magic card's rules text into a small script for a deterministic Commander playtest simulator.",
             "The simulator has a fixed vocabulary. Say ONLY what it can say. Each ability is one JSON object with:",
             "  line: the 0-based index of the Oracle line it comes from (given below, one line per paragraph)",
             "  when: one of " + ", ".join('"%s"' % w for w in WHENS),
             "  subject: creature types / card words that narrow the trigger (lower case; [] = any creature)",
             "  effect: one of " + ", ".join('"%s"' % e for e in EFFECTS),
             "  amount: a string: an integer; \"x\" (an X in the cost); \"count:goblin\" (the number of Goblins you control; "
             "count:hand = cards in hand; count:opponent = opponents; count:goblin*2 = two per Goblin); \"damage\" (per point of combat damage "
             "dealt); \"stat:power:self\" / \"stat:toughness:it\" (this card's, or the creature the trigger is about); \"ctr:time\" (this card's "
             "counters of a kind); \"grave:creature\" (cards of that kind in your graveyard)",
             "  extra: a list of {key, value} pairs, values as strings (\"true\"/\"false\", numbers, comma lists like \"flying,haste\")",
             "", "When each `when` fires:"]
    lines += ["  %s: %s" % (w, WHEN_DOC.get(w, "")) for w in WHENS]
    lines += ["", "What each `effect` does and the extras it takes:"]
    lines += ["  %s: %s" % (e, EFFECT_DOC.get(e, "")) for e in EFFECTS]
    lines += ["", "Other extras: cond=true when a clause you can't express gates the effect (then cond_text=the clause); "
              "if=a condition the simulator evaluates, as a string: count:human:GE:6 (you control 6 or more Humans), cast::EQ:2 "
              "(your second spell this turn), entered:human:GE:1, hand:GE:7, life:LE:10, lands:GE:7, grave::GE:7, grave_types:GE:4, "
              "ctr:charge:GE:2, power:GE:7, opp_lost:GE:3, gained:GE:3, my_turn; several joined with ' and '. "
              "Costs on an activated ability (or a 'you may pay... if you do' trigger): cost.tap=true, cost.generic=2, cost.pips=GG, "
              "cost.x=true, cost.sac=1:creature (sacrifice one creature; 1:land; 2:treasure), cost.energy=3, cost.life=2, cost.discard=1.",
              "Subject and scope words: creature types from the game (lower case), plus " + ", ".join(sorted(simcards._CARD_WORDS | _EXTRA_WORDS)) +
              ", nontoken, once (triggers only once each turn), chosen (the chosen type). Keyword lists (grant amounts, token keywords) "
              "are comma-separated: \"flying, double strike\". A bullet line under 'Choose one —' takes modal=one (modal=any under "
              "'choose one or more' / 'any number'). A trigger that says 'you may pay {2} / {E}{E} / sacrifice a creature. When you do, ...' "
              "takes the payment as cost.* on its effects, not cond.",
              "", "Rules:",
              "  1. Never invent an amount. If the text scales by something you can't count, give the printed floor and add approx=true.",
              "  2. A line (or part of a line) the vocabulary cannot say goes in `unread` (its line index). Lines made only of keywords "
              "(flying, trample, equip {1}, evoke, cycling...) are read elsewhere: leave them out of all three lists.",
              "  3. Something read but with no effect in this model (scry, surveil, an opponent gaining life, shuffling) is a noop: {line, words}.",
              "  4. The opponents are played by the same simulator; 'target player' for a draw means you, for a loss of life means an opponent.",
              "  5. Never rate, grade or rank the card. Say what it does, not how good it is.",
              "", "Examples:"]
    for name, card_lines, sheet in EXAMPLES:
        lines.append("Card: %s" % name)
        for i, ln in enumerate(card_lines):
            lines.append("  %d: %s" % (i, ln))
        lines.append("Answer: " + json.dumps(sheet, separators=(",", ":")))
    return "\n".join(lines)


def schema():
    pair = {"type": "object", "properties": {"key": {"type": "string"}, "value": {"type": "string"}},
            "required": ["key", "value"], "additionalProperties": False}
    ability = {"type": "object",
               "properties": {"line": {"type": "integer"}, "when": {"type": "string"}, "subject": {"type": "array", "items": {"type": "string"}},
                              "effect": {"type": "string"}, "amount": {"type": "string"}, "extra": {"type": "array", "items": pair}},
               "required": ["line", "when", "subject", "effect", "amount", "extra"], "additionalProperties": False}
    noop = {"type": "object", "properties": {"line": {"type": "integer"}, "words": {"type": "string"}},
            "required": ["line", "words"], "additionalProperties": False}
    return {"type": "object",
            "properties": {"abilities": {"type": "array", "items": ability}, "noops": {"type": "array", "items": noop},
                           "unread": {"type": "array", "items": {"type": "integer"}}},
            "required": ["abilities", "noops", "unread"], "additionalProperties": False}


def card_lines(card):
    return simcards._front_text(card).split("\n")


def user_content(card):
    front = (card.get("type_line") or "").split("//")[0].strip()
    head = ["Card: %s" % card["name"], "Type: %s" % front, "Mana cost: %s" % (card.get("mana_cost") or "")]
    if card.get("power") is not None and "Creature" in front:
        head.append("Power/toughness: %s/%s" % (card.get("power"), card.get("toughness")))
    head.append("Oracle lines:")
    head += ["  %d: %s" % (i, ln) for i, ln in enumerate(card_lines(card)) if ln.strip()]
    head.append("Answer with the JSON script.")
    return "\n".join(head)


def sheet_key(card, model):
    body = "|".join([card.get("oracle_text") or "", str(SCHEMA_VERSION), MODELS.get(model, model), str(PROMPT_VERSION)])
    return hashlib.sha256(body.encode()).hexdigest()[:32]


def live_key(card):
    body = "|".join([card.get("oracle_text") or "", str(SCHEMA_VERSION), str(PROMPT_VERSION)])
    return hashlib.sha256(body.encode()).hexdigest()[:32]


def request(cdb, card, model, effort=EFFORT):
    """One Batch API request: the shared system prompt under a cache breakpoint, the card as the user turn, the JSON
    schema as the output format, one fixed effort."""
    return {"custom_id": sheet_key(card, model),
            "params": {"model": MODELS.get(model, model), "max_tokens": MAX_TOKENS,
                       "system": [{"type": "text", "text": system_prompt(cdb), "cache_control": {"type": "ephemeral"}}],
                       "messages": [{"role": "user", "content": user_content(card)}],
                       "output_config": {"effort": effort, "format": {"type": "json_schema", "schema": schema()}}}}


# ---------------------------------------------------------------------------------------------------- validation
def _words(cdb, value):
    """A subject / scope / what list (a list, or a comma string) as the schema's frozenset, or None on an unknown word."""
    if isinstance(value, str):
        value = [w for w in re.split(r"[,\s]+", value) if w]
    if not isinstance(value, (list, tuple)):
        return None
    forms = simcards._type_forms(cdb)
    out = set()
    for w in value:
        w = str(w).strip().lower()
        if not w:
            continue
        if w in _MARKERS:
            out.add(_MARKERS[w])
        elif w in forms:
            out.add(forms[w])
        elif w in simcards._CARD_WORDS or w in _EXTRA_WORDS:
            out.add(w)
        elif w in {t.lower() for ts in [simcards.engine._GROUPS.get(w, [])] for t in ts}:
            out.add(w)
        elif w in simcards.engine._GROUPS:
            out |= {t.lower() for t in simcards.engine._GROUPS[w]}
        else:
            return None
    return frozenset(out)


def _amount(cdb, value, x_ok=True):
    """The schema's amount from the sheet's form (a string in the prompt's grammar, an int, or a dict in tests)."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, dict):
        if "count" in value:
            s = _words(cdb, value["count"])
            if s is None:
                return None
            return ("count", s, value["per"]) if value.get("per") else ("count", s)
        if "stat" in value:
            return ("stat", value["stat"], value.get("of", "self")) if value["stat"] in ("power", "toughness") and value.get("of", "self") in ("self", "it") else None
        if "ctr" in value:
            return ("ctr", str(value["ctr"]).lower())
        if "grave" in value:
            s = _words(cdb, value["grave"])
            return ("grave", s) if s is not None else None
        return None
    text = str(value).strip().lower()
    if re.fullmatch(r"[+-]?\d+", text):
        return int(text)
    if text == "x":
        return "x"
    if text == "damage":
        return ("damage",)
    m = re.fullmatch(r"count:([a-z ,'\-]*)(?:\*(\d+))?", text)
    if m:
        s = _words(cdb, m.group(1))
        if s is None:
            return None
        return ("count", s, int(m.group(2))) if m.group(2) else ("count", s)
    m = re.fullmatch(r"stat:(power|toughness):(self|it)", text)
    if m:
        return ("stat", m.group(1), m.group(2))
    m = re.fullmatch(r"ctr:([a-z0-9+/]+)", text)
    if m:
        return ("ctr", m.group(1))
    m = re.fullmatch(r"grave:([a-z ,'\-]*)", text)
    if m:
        s = _words(cdb, m.group(1))
        return ("grave", s) if s is not None else None
    return None


def _bool(v):
    return str(v).strip().lower() in ("true", "1", "yes")


def _cond(cdb, value):
    """A condition from "count:human:GE:6" (or a list / tuple), "a and b" joined; None when it can't be read."""
    if isinstance(value, (list, tuple)):
        if not value:
            return None
        k = str(value[0])
        if k == "all":
            parts = [_cond(cdb, v) for v in value[1:]]
            return None if any(p is None for p in parts) else ("all",) + tuple(parts)
        if k in _COND_SUBJECT and len(value) >= 4:
            s = _words(cdb, value[1])
            if s is None or value[2] not in _CMPS:
                return None
            out = (k, s, value[2], int(value[3]))
            return out + (("other",) if len(value) > 4 and value[4] == "other" else ())
        if k in _COND_PLAIN and len(value) == 3 and value[1] in _CMPS:
            return (k, value[1], int(value[2]))
        if k == "ctr" and len(value) == 4 and value[2] in _CMPS:
            return ("ctr", str(value[1]).lower(), value[2], int(value[3]))
        if k == "stat_it" and len(value) == 4 and value[2] in _CMPS:
            return ("stat_it", value[1], value[2], int(value[3]))
        if k == "my_turn":
            return ("my_turn",)
        return None
    text = str(value).strip()
    if " and " in text:
        parts = [_cond(cdb, p) for p in text.split(" and ")]
        return None if any(p is None for p in parts) else ("all",) + tuple(parts)
    bits = text.split(":")
    k = bits[0].lower()
    try:
        if k == "my_turn":
            return ("my_turn",)
        if k in _COND_SUBJECT and len(bits) == 4:
            s = _words(cdb, bits[1])
            return (k, s, bits[2].upper(), int(bits[3])) if s is not None and bits[2].upper() in _CMPS else None
        if k in _COND_PLAIN and len(bits) == 3:
            return (k, bits[1].upper(), int(bits[2])) if bits[1].upper() in _CMPS else None
        if k == "ctr" and len(bits) == 4:
            return ("ctr", bits[1].lower(), bits[2].upper(), int(bits[3])) if bits[2].upper() in _CMPS else None
        if k == "stat_it" and len(bits) == 4:
            return ("stat_it", bits[1], bits[2].upper(), int(bits[3])) if bits[2].upper() in _CMPS else None
    except ValueError:
        return None
    return None


def _cost(cdb, value):
    """The schema's cost dict from a dict ({"tap": True, "sac_what": {"n", "what"}}) or the prompt's cost.* keys."""
    c = {"tap": False, "generic": 0, "pips": {}, "x": False, "sac": False, "other": False, "loyalty": None}
    if not isinstance(value, dict):
        return c
    c["tap"] = _bool(value.get("tap", False))
    try:
        c["generic"] = int(value.get("generic", 0) or 0)
    except (TypeError, ValueError):
        pass
    pips = value.get("pips") or {}
    if isinstance(pips, str):
        pips = {ch: pips.upper().count(ch) for ch in "WUBRGC" if ch in pips.upper()}
    if isinstance(pips, dict):
        c["pips"] = {k.upper(): int(v) for k, v in pips.items() if k.upper() in "WUBRGC" and str(v).isdigit()}
    c["x"] = _bool(value.get("x", False))
    sac = value.get("sac_what") if "sac_what" in value else value.get("sac")
    if isinstance(sac, dict):
        s = _words(cdb, sac.get("what", []))
        if s is not None and str(sac.get("n", 1)).isdigit():
            c["sac_what"] = (int(sac.get("n", 1)), s - {"creature"} if s == frozenset({"creature"}) else s)
    elif isinstance(sac, str) and sac:
        m = re.fullmatch(r"(\d+):([a-z ,'\-]*)", sac.strip().lower())
        if m:
            s = _words(cdb, m.group(2))
            if s is not None:
                c["sac_what"] = (int(m.group(1)), s - {"creature"} if s == frozenset({"creature"}) else s)
        elif _bool(sac):
            c["sac"] = True
    for k in ("energy", "life", "discard"):
        if k in value and str(value[k]).isdigit():
            c[k] = int(value[k])
    if "ctr" in value:
        v = value["ctr"]
        if isinstance(v, (list, tuple)) and len(v) == 2:
            c["ctr"] = (int(v[0]), str(v[1]).lower())
        elif isinstance(v, str) and ":" in v:
            n, kind = v.split(":", 1)
            if n.isdigit():
                c["ctr"] = (int(n), kind.lower())
    return c


def _extra_dict(extra):
    """The sheet's extra as a dict: the model answers with [{key, value}] pairs (cost.* keys nest into cost)."""
    if isinstance(extra, dict):
        return dict(extra)
    out = {}
    if isinstance(extra, list):
        for pair in extra:
            if not isinstance(pair, dict) or "key" not in pair:
                continue
            k, v = str(pair["key"]).strip(), pair.get("value", "")
            if k.startswith("cost."):
                out.setdefault("cost", {})[k[5:]] = v
            else:
                out[k] = v
    return out


def _extras(cdb, effect, when, raw, x_ok):
    """The schema's extra dict for one ability: whitelisted keys, coerced; unknown keys and values dropped."""
    ex = {}
    raw = _extra_dict(raw)
    for k, v in raw.items():
        if k in _BOOLS:
            if _bool(v):
                ex[k] = True
        elif k in _STRS:
            allowed = _STRS[k]
            v = str(v).strip().lower() if k != "cond_text" else str(v)
            if allowed is None or v in allowed:
                ex[k] = v
        elif k in _INTS:
            if str(v).lstrip("-").isdigit():
                ex[k] = int(v)
        elif k in _AMOUNTS:
            a = _amount(cdb, v, x_ok)
            if a is not None:
                ex[k] = a
        elif k == "scope":
            if isinstance(v, str) and v.strip().lower() in ("self", "it", "target", "team", "returned"):
                ex["scope"] = v.strip().lower()
            else:
                s = _words(cdb, v)
                if s is not None:
                    ex["scope"] = s
        elif k in _WORD_LISTS:
            s = _words(cdb, v)
            if s is not None:
                ex[k] = s
        elif k in ("keywords", "kw"):
            ex["kw"] = _kw_bits(v)
        elif k == "colors":
            cols = frozenset(ch for ch in str(v).upper() if ch in "WUBRGC") if not isinstance(v, (list, tuple)) else frozenset(str(x).upper()[:1] for x in v if str(x))
            if "ANY" in str(v).upper():
                cols = frozenset()
            ex["colors"] = cols
        elif k == "if":
            c = _cond(cdb, v)
            if c is not None:
                ex["if"] = c
        elif k == "cost":
            ex["cost"] = _cost(cdb, v)
    if effect == "tokens":
        ex.setdefault("p", 1)
        ex.setdefault("t", 1)
        ex.setdefault("kw", 0)
        ex.setdefault("types", frozenset())
        ex.setdefault("tapped", False)
        ex.setdefault("attacking", False)
    if effect in ("anthem", "pump"):
        ex.setdefault("t", 0)
        ex.setdefault("scope", frozenset())
        ex.setdefault("other", False)
        if effect == "pump" and isinstance(ex["scope"], frozenset) is False and ex["scope"] == "team":
            ex["scope"] = ex.pop("subject", frozenset())
        if isinstance(ex.get("scope"), str) and ex["scope"] == "team":
            ex["scope"] = ex.pop("subject", frozenset())
    if effect == "grant":
        ex.setdefault("scope", frozenset())
        ex.setdefault("eot", when != "static")
        ex.setdefault("other", False)
        if ex.get("scope") == "team":
            ex["scope"] = ex.pop("subject", frozenset())
    if effect == "counters":
        ex.setdefault("scope", "self")
        ex.setdefault("kind", "p1p1")
        if isinstance(ex["scope"], frozenset):
            ex["subject"], ex["scope"] = ex["scope"], "team"
    if effect == "removal":
        ex.setdefault("dmg", None)
    if effect == "wipe":
        ex.setdefault("one_sided", False)
        ex.setdefault("dmg", None)
    if effect == "mana":
        ex.setdefault("colors", frozenset())
    if effect == "return":
        ex.setdefault("what", frozenset())
        ex.setdefault("to", "battlefield")
    if effect == "drain":
        ex.setdefault("who", "one")
    if effect == "land":
        ex.setdefault("hand", 0)
    if when == "act":
        ex.setdefault("cost", _cost(cdb, {}))
    return ex


def validate(cdb, card, sheet):
    """(abilities, noops [(line, words)], unread {line}, errors [str]) from one sheet: an ability with an unknown
    when, effect, amount, subject word or line index is dropped and its reason listed; the rest is kept with
    extra["by"] = "claude". A line that lost an ability is added to unread (the regex may still read it)."""
    errors, abilities, noops, unread = [], [], [], set()
    if not isinstance(sheet, dict):
        return [], [], set(), ["the sheet isn't an object"]
    lines = card_lines(card)
    n = len(lines)
    raw_abilities = sheet.get("abilities")
    if not isinstance(raw_abilities, list):
        return [], [], set(), ["abilities isn't a list"]
    x_ok = "{X}" in (card.get("mana_cost") or "")
    for i, a in enumerate(raw_abilities):
        if not isinstance(a, dict):
            errors.append("ability %d isn't an object" % i)
            continue
        line = a.get("line")
        if not isinstance(line, int) or not 0 <= line < n:
            errors.append("ability %d: line %r out of range" % (i, line))
            continue
        when, effect = str(a.get("when", "")).strip(), str(a.get("effect", "")).strip()
        if when not in WHENS:
            errors.append("ability %d: unknown when %r" % (i, when))
            unread.add(line)
            continue
        if effect not in EFFECTS or effect == "equip":
            errors.append("ability %d: unknown effect %r" % (i, effect))
            unread.add(line)
            continue
        subject = _words(cdb, a.get("subject", []))
        if subject is None:
            errors.append("ability %d: unknown subject word in %r" % (i, a.get("subject")))
            unread.add(line)
            continue
        if effect == "grant":  # the amount is the keyword list ("flying, double strike"), as bits
            raw_amt = a.get("amount")
            amount = _kw_bits(raw_amt)
            if not amount:
                errors.append("ability %d: a grant with no known keyword %r" % (i, raw_amt))
                unread.add(line)
                continue
        else:
            amount = _amount(cdb, a.get("amount", 1), x_ok)
            if amount is None:
                errors.append("ability %d: unreadable amount %r" % (i, a.get("amount")))
                unread.add(line)
                continue
        ex = _extras(cdb, effect, when, a.get("extra", []), x_ok)
        ex["by"] = "claude"
        ex["line"] = line
        abilities.append(Ability(when, subject, effect, amount, ex))
    for i, nop in enumerate(sheet.get("noops") or []):
        if isinstance(nop, dict) and isinstance(nop.get("line"), int) and 0 <= nop["line"] < n and nop.get("words"):
            noops.append((nop["line"], str(nop["words"])))
        else:
            errors.append("noop %d malformed" % i)
    for u in sheet.get("unread") or []:
        if isinstance(u, int) and 0 <= u < n:
            unread.add(u)
    return abilities, noops, unread, errors


# ---------------------------------------------------------------------------------------------------- the batch
def run_batch(client, requests, poll=30, log=print):
    """Send the requests as one Message Batch and wait for it: {custom_id: {"sheet" (the parsed JSON or None),
    "usage", "error" (None, or why), "model", "stop_reason"}}. Results arrive in any order: keyed by custom_id."""
    batches = getattr(getattr(client, "messages", None), "batches", None)
    if batches is None:
        raise claude.ClaudeError("This client has no Batch API (anthropic.Anthropic().messages.batches).")
    try:
        batch = batches.create(requests=requests)
        log("batch %s: %d requests" % (batch.id, len(requests)))
        while True:
            batch = batches.retrieve(batch.id)
            if batch.processing_status == "ended":
                break
            counts = getattr(batch, "request_counts", None)
            log("  %s: %s processing" % (batch.processing_status, getattr(counts, "processing", "?")))
            time.sleep(poll)
        rows = list(batches.results(batch.id))
    except claude.ClaudeError:
        raise
    except Exception as e:  # the SDK's typed errors, or a fake's
        name = type(e).__name__
        if name == "AuthenticationError":
            raise claude.ClaudeError("Anthropic rejected the API key. Check ANTHROPIC_API_KEY in .env.")
        if name == "RateLimitError":
            raise claude.ClaudeError("Rate limited by the Anthropic API. Try again in a minute.")
        if name in ("APIStatusError", "BadRequestError", "PermissionDeniedError", "NotFoundError"):
            raise claude.ClaudeError("Anthropic API error: %s" % getattr(e, "message", e))
        if name == "APIConnectionError":
            raise claude.ClaudeError("Couldn't reach the Anthropic API. Check the internet connection.")
        raise
    out = {}
    for row in rows:
        r = row.result
        if r.type == "succeeded":
            msg = r.message
            text = next((b.text for b in msg.content if getattr(b, "type", "") == "text"), "")
            try:
                sheet = json.loads(text)
                err = None
            except ValueError:
                sheet, err = None, "the answer wasn't valid JSON"
            u = getattr(msg, "usage", None)
            usage = {k: getattr(u, k, 0) or 0 for k in claude.USAGE_KEYS}
            out[row.custom_id] = {"sheet": sheet, "usage": usage, "error": err, "model": getattr(msg, "model", None),
                                  "stop_reason": getattr(msg, "stop_reason", None)}
        else:
            etype = getattr(getattr(r, "error", None), "type", "")
            out[row.custom_id] = {"sheet": None, "usage": {}, "error": "%s: %s" % (r.type, etype), "model": None, "stop_reason": None}
    return out


def cost_usd(usage, model):
    inp, outp, cached = PRICES.get(model, PRICES["claude-opus-5-5"])
    return round((usage.get("input_tokens", 0) * inp + usage.get("output_tokens", 0) * outp
                  + usage.get("cache_read_input_tokens", 0) * cached
                  + usage.get("cache_creation_input_tokens", 0) * inp * 1.25) / 1e6, 5)


# ---------------------------------------------------------------------------------------------------- the cache
def save_pilot(card, model, record):
    d = os.path.join(PILOT, model)
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, sheet_key(card, model) + ".json")
    with open(path, "w") as f:
        json.dump(dict(record, card=card["name"], model=MODELS.get(model, model), schema_version=SCHEMA_VERSION,
                       prompt_version=PROMPT_VERSION, date=datetime.date.today().isoformat()), f, ensure_ascii=False, indent=1)
    return path


def save_live(card, sheet, model):
    os.makedirs(LIVE, exist_ok=True)
    path = os.path.join(LIVE, live_key(card) + ".json")
    with open(path, "w") as f:
        json.dump({"card": card["name"], "model": MODELS.get(model, model), "schema_version": SCHEMA_VERSION,
                   "prompt_version": PROMPT_VERSION, "sheet": sheet}, f, ensure_ascii=False, indent=1)
    return path


def cached(card):
    """The live sheet for a card (any model's), or None."""
    path = os.path.join(LIVE, live_key(card) + ".json")
    if not os.path.exists(path):
        return None
    try:
        with open(path) as f:
            return json.load(f).get("sheet")
    except (OSError, ValueError):
        return None


def lines_for(cdb, card):
    """{"abilities": {line: [Ability]}, "noops": {line: [words]}, "unread": {line}} from the live sheet, or None."""
    sheet = cached(card)
    if sheet is None:
        return None
    abilities, noops, unread, errors = validate(cdb, card, sheet)
    by = {}
    for a in abilities:
        by.setdefault(a.extra["line"], []).append(a._replace(extra={k: v for k, v in a.extra.items() if k != "line"}))
    nb = {}
    for line, words in noops:
        nb.setdefault(line, []).append(words)
    return {"abilities": by, "noops": nb, "unread": unread}


def _loose(a):
    """An ability without the cond flag and the read-but-ignorable extras: the two readers mark restrictions
    differently (Forge ignores a wipe's "nonenchantment", Claude flags it with cond)."""
    return a._replace(extra={k: v for k, v in a.extra.items() if k not in ("cond", "cond_text", "tapped", "whose", "incl_self", "other")})


def agreement(forge, claude_abilities):
    """(exact, effect_only, loose) between two readings of one line: the same sorted comparison words; at least
    the same effect names; the same words once cond and the ignorable extras are dropped."""
    from . import forgeread
    f = sorted(forgeread.words(a) for a in forge)
    c = sorted(forgeread.words(a) for a in claude_abilities)
    exact = bool(f) and f == c
    effects = sorted(a.effect for a in forge) == sorted(a.effect for a in claude_abilities) and bool(forge)
    loose = bool(f) and sorted(forgeread.words(_loose(a)) for a in forge) == sorted(forgeread.words(_loose(a)) for a in claude_abilities)
    return exact, effects, loose
