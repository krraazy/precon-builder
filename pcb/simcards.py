"""The card compiler for the playtest simulator (2026-10-19, spec docs/superpowers/specs/2026-10-19-playtest-design.md
section 7).

The simulator (pcb/playtest.py) needs what no existing function gives: how much mana a card makes, when each of its
abilities happens, what it does and how much. compile_card reads a card once per deck into a Sim record, from facts
the repo already reads: web._text (lower-cased, reminder text dropped, the card's own name as "cardname"), the land
rules (tune.always_tapped, roles.land_kind), builder.BASICS for the builder's basic-land stubs, engine.read_trigger /
fires for the commander's trigger, curate.performs for role defaults, rules.primary and rules.is_body. Code only: no
popularity input, no AI.

What it reads, one rules line at a time (the front face only; a spell // land card keeps its land face):
  cost       generic, colored pips (hybrid -> the first color in the deck's identity), X, mana value
  lands      the colors it makes inside the identity ("any color" = the identity), enters tapped (either rule),
             fetches (they put a basic in, tapped)
  body       power/toughness ("*" read as "the number of X you control" or cards in hand where it can, else
             estimated and flagged), keywords from a whitelist (Scryfall's list mixes in action words), creature types
             (changeling = all)
  abilities  Ability(when, subject, effect, amount, extra): WHENS and EFFECTS below say what each field can hold
  quality    parsed (every line read, every amount included) / partial / vanilla (a body, its ability lines unread) /
             unmodelled (nothing read, or a 0/0 whose size is unread: a copy creature would die on entry); the unread
             lines are kept for the report

Amounts are read strictly (_count): a count is only ever how many of something you control, the cards in your hand
or the opponents. A "for each" or an X this can't read (counters on a card, votes, cards discarded, the greatest
power) keeps the printed amount as a floor, flagged extra["approx"], and its line goes on the unread list, so the card
is partial: never read as "creatures you control", never labelled parsed.

What it can't read, by name (the playtest says so, and the reslot loop never cuts a card it couldn't read): copies
and theft, tutors, recursion, replacement effects ("mill that many plus four"), the stack, planeswalker minus
abilities and loyalty, abilities granted inside quotes, most keyword actions (ninjutsu, prowl, cycling...), exact
conditions (an "if" or "as long as" is only flagged: extra["cond"]). Tokens are vanilla records (p, t, keywords,
types): they never inherit their maker's abilities (a prototype that let them tripled Krenko's board).

A compiled Sim is shared through the cache: the simulator reads it and never changes it.

compile_card(cdb, card, info, trig=None)  one card -> Sim, cached per (card, commanders)
compile_deck(cdb, deck, info)             (library positions, commanders): qty expanded in deck order, so a swap
                                          keeps every other card's position
coverage(sims)                            how many of the distinct nonland cards were read
describe(sim)                             what the simulator understood the card to do, in plain words, with the
                                          lines it couldn't read (the web app's card-read list)
land_like(sim)                            a land drop: a land, or a spell // land card's land face
params(reload=False)                      data/playtest.json with data/playtest_model.json's fitted values on top
"""
import collections
import copy
import json
import os
import re

from . import builder, curate, engine, net, roles, rules, tune, web

PARSER_VERSION = 2  # bump when what a card compiles to changes: the calibration (data/playtest_model.json) is stale
PATH = os.path.join(net.DATA, "playtest.json")
MODEL_PATH = os.path.join(net.DATA, "playtest_model.json")

Ability = collections.namedtuple("Ability", "when subject effect amount extra")

# when: what makes the ability happen. "act" = activated (extra["cost"]); planeswalkers' plus lines are activations
# with a loyalty cost, used once a turn.
WHENS = ("spell", "etb", "static", "act", "self_attack", "self_hit", "self_dies", "attack", "hit", "eq_attack",
         "eq_hit", "eq_dies", "enters", "dies", "upkeep", "end", "begin_combat", "cast", "landfall", "on_draw",
         "on_gain")
# effect -> amount: an int, "x" (all the mana left), ("count", subject) (how many of those you control; "hand" =
# cards in hand, "opponent" = opponents left), ("count", subject, n) (n per thing counted: "two life for each card
# in your hand") or ("damage",) (per point of combat damage dealt: Anowon's mill, "draw that many cards"). The same
# forms hold a token's p/t ("an X/X token"), a pump's or anthem's extra["t"] and an equipment's extra["p"] / ["t"].
# extra["approx"]: the amount is a floor; the "for each" or X behind it couldn't be read. A removal's extra["any"]: it
# can hit any permanent (the text says "permanent"), so an opponent may aim it at a noncreature engine (2026-10-20).
EFFECTS = ("mana", "land", "treasure", "tokens", "draw", "drain", "burn", "gain", "mill", "poison", "counters",
           "anthem", "pump", "grant", "equip", "reduce", "removal", "wipe", "counter", "protect", "extra_combat")
STATIC_EFFECTS = {"anthem", "grant", "reduce", "equip"}  # what a permanent's untriggered line can do

# Keyword bits (Sim.kw, token and equipment keywords).
(FLYING, MENACE, UNBLOCKABLE, TRAMPLE, HASTE, DEATHTOUCH, LIFELINK, DOUBLE_STRIKE, FIRST_STRIKE, VIGILANCE, DEFENDER,
 REACH, HEXPROOF, INDESTRUCTIBLE, INFECT, CANT_BLOCK) = (1 << i for i in range(16))
KEYWORDS = {"flying": FLYING, "menace": MENACE, "trample": TRAMPLE, "haste": HASTE, "deathtouch": DEATHTOUCH,
            "lifelink": LIFELINK, "double strike": DOUBLE_STRIKE, "first strike": FIRST_STRIKE, "vigilance": VIGILANCE,
            "defender": DEFENDER, "reach": REACH, "hexproof": HEXPROOF, "shroud": HEXPROOF,
            "indestructible": INDESTRUCTIBLE, "infect": INFECT,
            # evasion nobody in a pod answers reliably: shadow and horsemanship get through, the rest need two blockers
            "shadow": UNBLOCKABLE, "horsemanship": UNBLOCKABLE, "fear": MENACE, "intimidate": MENACE,
            "skulk": MENACE}
# Keyword lines read as nothing: they change nothing this model plays out (cast timing, targeting taxes, colors,
# deck-building rules), or ignoring them only makes the card cost more (convoke, improvise, delve), never faster.
HARMLESS = {"flash", "ward", "changeling", "partner", "partner with", "enchant", "choose a background",
            "friends forever", "doctor's companion", "equip", "toxic", "devoid", "split second", "protection",
            "convoke", "improvise", "delve", "living weapon", "for mirrodin!", "job select"}
# Keywords whose token is reminder text: the token they make for you, attached to the equipment that made it.
ATTACHED_TOKENS = {"living weapon": (0, 0, frozenset({"phyrexian", "germ"})),
                   "for mirrodin!": (2, 2, frozenset({"rebel"})), "job select": (1, 1, frozenset({"hero"}))}

# Subject markers (inside Ability.subject, next to creature-type words).
NONTOKEN = "!token"   # "nontoken": Lathliss doesn't trigger on her own Dragon tokens
ONCE = "!once"        # "This ability triggers only once each turn"
CHOSEN = "@tribe"     # "the chosen type" / "that type": the commander's creature types
EVERY_TYPE = "*"      # in Sim.types: a changeling is every creature type

QUALITIES = ("parsed", "partial", "vanilla", "unmodelled")
READ = ("parsed", "partial", "vanilla")


class Sim:
    """One card as the simulator sees it. land_colors: the colors a land (or the land face) makes; mdfc_land: the
    land face of a spell // land card (a Sim), else None; kw: keyword bits; types: creature types (lower case, plus
    EVERY_TYPE); ctypes: card types; abilities: a tuple of Ability; role: rules.primary; fires: it fires the
    commander's trigger (engine.fires); quality: one of QUALITIES; unparsed: the lines it couldn't read; body:
    rules.is_body; pt_dyn: (base, subject) when power and toughness are "the number of X you control" (subject
    {"hand"}: cards in hand)."""
    __slots__ = ("name", "cmc", "generic", "pips", "x", "land", "land_colors", "etapped", "fetch", "mdfc_land",
                 "creature", "power", "tough", "pt_est", "kw", "types", "abilities", "role", "fires", "quality",
                 "unparsed", "is_cmdr", "legendary", "perm", "ctypes", "body", "pt_dyn")

    def __repr__(self):
        return "<Sim %s %s %s>" % (self.name, self.quality, list(self.abilities))


# ------------------------------------------------------------------------------------------------ words and amounts
_NUMS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
         "nine": 9, "ten": 10}
N = r"(a|an|one|two|three|four|five|six|seven|eight|nine|ten|x|\d+|that many)"
_CARD_WORDS = {"artifact", "enchantment", "land", "planeswalker", "instant", "sorcery", "battle", "equipment", "aura",
               "vehicle", "treasure", "food", "clue", "token", "legendary", "noncreature", "nonland", "white", "blue",
               "black", "red", "green", "colorless", "multicolored"}
_TYPE_FORMS = {}  # id(cdb) -> {plural or singular form: creature type, lower case}


def _type_forms(cdb):
    key = id(cdb)
    if key not in _TYPE_FORMS:
        forms = {}
        for t, n in cdb.creature_types.items():
            if n >= 5 and t.lower() not in engine._NOT_TRIBES:  # builder.text_tribes' cut: real tribes, not oddities
                for f in engine._forms(t):
                    forms.setdefault(f, t.lower())
        _TYPE_FORMS.clear()
        _TYPE_FORMS[key] = forms
    return _TYPE_FORMS[key]


def _subject(cdb, phrase, keep=()):
    """Known words of a subject phrase: creature types (any form), card-type and color words, plus the markers.
    Everything else (articles, "you control", "with power 4") is dropped, so an empty set means any creature.
    keep: extra words that count here ("creature" for spells, "opponent" / "hand" for counts)."""
    phrase = phrase or ""
    out = set()
    if "nontoken" in phrase:
        out.add(NONTOKEN)
    if "chosen type" in phrase or "of that type" in phrase:
        out.add(CHOSEN)
    forms = _type_forms(cdb)
    for w in re.findall(r"[a-z][a-z'-]*", phrase):
        if w in forms:
            out.add(forms[w])
        elif w in engine._GROUPS:
            out |= {t.lower() for t in engine._GROUPS[w]}
        else:
            s = engine._singular(w)
            if s in _CARD_WORDS or s in keep or w in keep:
                out.add(s if s in _CARD_WORDS or s in keep else w)
    return frozenset(out)


def _amount(cdb, word, x_ok, sentence):
    """(amount, exact) for an amount word: an int, "x" (an X spell's own X: everything left) or ("count", subject).
    "x" and "a number of" read their "where x is" / "equal to" clause in the sentence through _count. Anything this
    can't read ("that many", "equal to its power", "where x is your devotion to black") is (1, False): a floor that
    the caller flags approx, and its line goes on the unread list."""
    word = (word or "a").strip()
    if word.isdigit():
        return int(word), True
    if word in _NUMS:
        return _NUMS[word], True
    if word in ("x", "a number of"):
        m = re.search(r"\bwhere x is ([^.,;]+)", sentence) or re.search(r"\bequal to ([^.,;]+)", sentence)
        if m:
            c = _count(cdb, m.group(1))
            return (c, True) if c else (1, False)
        if x_ok:
            return "x", True
    return 1, False


_COUNT_WORDS = {"creature", "creatures", "other", "nontoken", "and", "or"}  # allowed in a counted subject, read as any
_COUNT_REST = re.compile(r"(?: (?:and (?:has|have|gains?|gets?|is|are)|until|this turn)\b.*)?$")  # what may follow


def _count(cdb, phrase):
    """("count", subject) when a scaling phrase counts what you control ("goblins you control": every word a creature
    type, a card-type or color word), the cards in your hand ({"hand"}) or the opponents ({"opponent"}); else None.
    Strict on purpose: counters on a card, votes, cards discarded, the greatest power, an opponent's hand or "creatures
    with defender" would otherwise all read as "creatures you control"."""
    p = re.sub(r"^(?:the (?:total )?number of |each )", "", phrase.strip())
    chosen = bool(re.search(r" of (?:the chosen|that) type\b", p))  # "permanent you control of that type"
    p = re.sub(r" of (?:the chosen|that) type\b", "", p)
    for rx, subject in ((r"cards? in your hand", "hand"), (r"(?:your )?opponents?(?: you have)?", "opponent")):
        m = re.match(rx, p)
        if m and _COUNT_REST.match(p, m.end()):
            return ("count", frozenset({subject}))
    m = re.match(r"([a-z' /-]+?) you control", p)
    if not m or not _COUNT_REST.match(p, m.end()):
        return None
    forms = _type_forms(cdb)
    ok = _COUNT_WORDS | ({"permanent", "permanents"} if chosen else set())  # a permanent of a creature type
    for w in re.findall(r"[a-z][a-z'-]*", m.group(1)):
        if not (w in forms or w in engine._GROUPS or w in ok or engine._singular(w) in _CARD_WORDS):
            return None
    return ("count", (_subject(cdb, m.group(1)) - {NONTOKEN}) | ({CHOSEN} if chosen else set()))


def _times(count, n):
    """A count that gives n per thing counted ("two life for each card in your hand"): ("count", subject, n)."""
    return count if n == 1 else count + (n,)


_EACH_TAIL = re.compile(r"[^.,;]*?\bfor each ([^.,;]+)")


def _each(body, at, end):
    """The "for each" phrase that scales the effect matched at body[at:end], or None: after it in the same clause
    ("+1/+1 until end of turn for each land you control", "a card for each creature you control") or leading its
    sentence ("for each land you control, create a treasure token")."""
    m = _EACH_TAIL.match(body, end)
    if m:
        return m.group(1)
    i = body.rfind(". ", 0, at)
    m = re.match(r"(?:then )?for each ([^.,;]+), ", body[i + 2 if i >= 0 else 0:at])
    return m.group(1) if m else None


def _kw_bits(text):
    bits = 0
    for k, b in KEYWORDS.items():
        if re.search(r"\b%s\b" % k, text):
            bits |= b
    if re.search(r"can't be blocked\b(?! except)", text):
        bits |= UNBLOCKABLE
    return bits


def _pips(cost, ci):
    """(generic, {color: n}, x) from a mana cost. Hybrid -> the first of its colors in the identity; Phyrexian and
    two-brid count as that color."""
    generic, pips, x = 0, {}, False
    for sym in re.findall(r"\{([^}]+)\}", cost or ""):
        s = sym.upper()
        if s.isdigit():
            generic += int(s)
        elif s == "X":
            x = True
        elif "/" in s:
            opts = [p for p in s.split("/") if p in "WUBRG"]
            col = next((p for p in opts if p in ci), opts[0] if opts else None)
            if col:
                pips[col] = pips.get(col, 0) + 1
            else:
                generic += 1
        elif s in "WUBRGC":
            pips[s] = pips.get(s, 0) + 1
    return generic, pips, x


# ---------------------------------------------------------------------------------------------------- timing
SUBJ = r"(?P<s>(?:[a-z'-]+,? (?:and |or )?){0,5}?)"
_DEAL = (r"deals? (?:combat )?damage to (?:a player|an opponent|one or more (?:players|opponents)|"
         r"a player or (?:planeswalker|battle))")
TIMING = [(w, re.compile(rx)) for w, rx in [
    ("etb+self_attack", r"^whenever cardname enters or attacks\b[^,]*,"),
    ("etb+self_dies", r"^when(?:ever)? cardname enters or dies\b[^,]*,"),
    ("etb", r"^when(?:ever)? cardname enters\b[^,]*,"),
    ("etb", r"^when you cast cardname\b[^,]*,"),  # a cast trigger resolves before the spell: the same turn's effect
    ("self_attack", r"^whenever cardname attacks\b[^,]*,"),
    ("self_hit", r"^whenever cardname " + _DEAL + r"\b[^,]*,"),
    ("self_dies", r"^when(?:ever)? cardname dies\b[^,]*,"),
    ("eq_hit", r"^whenever (?:equipped|enchanted) creature " + _DEAL + r"\b[^,]*,"),
    ("eq_attack", r"^whenever (?:equipped|enchanted) creature attacks\b[^,]*,"),
    ("eq_dies", r"^when(?:ever)? (?:equipped|enchanted) creature dies\b[^,]*,"),
    ("hit/batch", r"^whenever one or more " + SUBJ + r"(?:creatures? )?you control (?:with [^,]*? )?deal combat "
                  r"damage to (?:a player|an opponent|one or more (?:players|opponents))\b[^,]*,"),
    ("hit", r"^whenever (?:a|an|another) " + SUBJ + r"(?:creature )?you control (?:with [^,]*? )?deals combat damage "
            r"to (?:a player|an opponent)\b[^,]*,"),
    ("attack/batch", r"^whenever you attack\b[^,]*,"),
    ("attack/batch", r"^whenever one or more " + SUBJ + r"(?:creatures? )?you control attack\b[^,]*,"),
    ("attack", r"^whenever (?:a|an|another) " + SUBJ + r"(?:creature )?you control attacks\b[^,]*,"),
    ("enters/self", r"^whenever cardname or another " + SUBJ + r"(?:creatures? )?(?:you control )?enters\b[^,]*,"),
    ("landfall", r"^whenever (?:a|one or more) lands? (?:you control )?enters?\b[^,]*,"),
    ("enters", r"^whenever (?:a|an|another|one or more) " + SUBJ + r"(?:creatures? |creature tokens? )?"
               r"(?:you control |under your control )?enters?\b[^,]*,"),
    ("dies/self", r"^whenever cardname or another " + SUBJ + r"(?:creatures? )?(?:you control )?dies\b[^,]*,"),
    ("dies", r"^whenever (?:a|an|another|one or more) " + SUBJ + r"(?:creatures? |creature tokens? )?"
             r"(?:you control |an opponent controls |your opponents control )?dies?\b[^,]*,"),
    ("upkeep", r"^at the beginning of (?:your|each)(?: player's)? upkeep\b[^,]*,"),
    ("upkeep", r"^at the beginning of (?:your |each of your )?(?:first|precombat) main phases?\b[^,]*,"),
    ("end", r"^at the beginning of (?:your|each|the)(?: player's)? end step\b[^,]*,"),
    ("begin_combat", r"^at the beginning of combat on your turn\b[^,]*,"),
    ("cast", r"^whenever you cast (?:a|an|another|your first|your second) " + SUBJ + r"spells?\b[^,]*,"),
    ("on_draw", r"^whenever you draw (?:a card|your (?P<nth>first|second|third) card each turn)\b[^,]*,"),
    ("on_gain", r"^whenever you gain life\b[^,]*,"),
]]
_TRIGGER_START = re.compile(r"^(?:when|whenever|at the beginning|at end)\b")
_NTH = {"first": 1, "second": 2, "third": 3}


def _timing(cdb, ln):
    """(whens, subject, timing extras, body) for a triggered line, or None."""
    for w, rx in TIMING:
        m = rx.match(ln)
        if not m:
            continue
        head = m.group(0)
        kind, _, flag = w.partition("/")
        extra = {}
        if flag == "batch":
            extra["batch"] = True
            two = re.search(r"\b(two|three) or more\b", head)
            extra["min"] = _NUMS[two.group(1)] if two else 1
        if flag == "self":
            extra["incl_self"] = True
        if kind in ("enters", "dies", "attack", "hit", "cast"):
            extra["whose"] = ("mine" if re.search(r"\byou control\b|\bunder your control\b|^whenever you", head)
                              else "theirs" if "opponent" in head else "any")
            extra["other"] = bool(re.search(r"\b(?:another|other)\b", head))
        if kind == "on_draw" and m.group("nth"):
            extra["nth"] = _NTH[m.group("nth")]
        groups = m.groupdict()
        subj = _subject(cdb, (groups.get("s") or "") + (" nontoken" if "nontoken" in head else "") +
                        (" chosen type" if "chosen type" in head else ""), keep={"creature"} if kind == "cast" else ())
        if kind == "upkeep" or kind == "end":
            extra["each"] = "each" in head
        if "only once each turn" in ln:
            subj |= {ONCE}
        return tuple(kind.split("+")), subj, extra, ln[m.end():].strip()
    return None


_COST_START = re.compile(r"^(?:\{|tap |untap |sacrifice |discard |pay |remove |exile |return |put |collect )")


def _activation(ln, ci):
    """(cost dict, body) for an activated line ("{1}, {T}: ...", a planeswalker's "+1: ..."), else None."""
    m = re.match(r"^([+−-]?)(\d+|x): (.*)$", ln)
    if m:
        if m.group(1) in ("−", "-"):
            return "minus", None  # minus abilities aren't modelled (spec s.7): the line stays unread
        return {"tap": False, "generic": 0, "pips": {}, "x": False, "sac": False, "other": False,
                "loyalty": int(m.group(2)) if m.group(2).isdigit() else 0}, m.group(3)
    i = ln.find(": ")
    if i <= 0:
        return None
    cost = ln[:i]
    if "." in cost or '"' in cost or not _COST_START.match(cost):
        return None
    generic, pips, x = _pips(re.sub(r"\{[tq]\}", "", cost), ci)
    words = re.sub(r"\{[^}]+\}", "", cost).strip(" ,")
    return {"tap": "{t}" in cost, "generic": generic, "pips": pips, "x": x,
            "sac": bool(re.search(r"\bsacrifice cardname\b", cost)),
            "other": bool(words and not re.fullmatch(r"(?:sacrifice cardname)?", words)), "loyalty": None}, ln[i + 2:]


# ---------------------------------------------------------------------------------------------------- effects
NOISE = [re.compile(rx) for rx in [
    r"^as cardname enters, choose (?:a|an) (?:creature type|color|player|opponent|card type)\.$",
    r"^choose (?:a|an) (?:creature type|color|opponent)\.$",
    r"^you have no maximum hand size\.$",
    r"^cardname costs \{\d+\} less to cast\b.*$",  # its own cost break: a discount the model doesn't need
    r"^(?:other )?[a-z ]*creatures you control attack each combat if able\.$",
    r"^cardname (?:attacks|blocks) each combat if able\.$",
    r"^cardname can block only creatures with flying\.$",  # opponents never attack me: blocking doesn't matter
    r"^cardname can block an additional creature each combat\.$",
    r"^cardname can't be countered\.$",
    r"^exile cardname\.$",
    r"^you may look at the top card of your library any time\.$",
    r"^cardname enters tapped\.$",  # it couldn't attack that turn anyway; a rock comes online a turn late
]]
STATIC_SELF = [(re.compile(rx), bits) for rx, bits in [
    (r"^cardname can't block and can't be blocked\.$", CANT_BLOCK | UNBLOCKABLE),
    (r"^cardname can't be blocked\.$", UNBLOCKABLE),
    (r"^cardname can't block\.$", CANT_BLOCK),
    (r"^cardname can't be blocked except by two or more creatures\.$", MENACE),
]]
_PT_LINE = re.compile(r"^cardname's power(?: and toughness)? (?:is|are each) equal to\b")
_MODAL = re.compile(r"(?:^|, )choose (?:one|two|one or both|one or more|any number)(?: of them)?(?: —$|\. "
                    r"if you control a commander as you cast cardname, you may choose both instead\.$)")
_ABILITY_WORD = re.compile(r"^(?!(?:[ivx]+(?:, )?)+ — )[a-z][a-z' -]+ — (?=\S)")
_COND = re.compile(r"\b(?:if|as long as|unless|only if)\b")
_TEAM = r"(?P<other>(?:each )?other )?" + SUBJ + r"(?:creatures? |creature tokens? )?you control "

_LAND_WORD = r"(?:land|plains|island|swamp|mountain|forest)"
RX = {k: re.compile(v) for k, v in {
    "mana": r"\badd ((?:\{[wubrgc]\})+)((?: or (?:\{[wubrgc]\})+)*)(?: for each ([^.,]+))?",
    "mana_any": r"\badd (one|two|three|x|that much) mana(?: of any (?:one )?(?:color|type)| in any combination)",
    "land": r"\bsearch your library for (?:up to )?" + N + r" (?:basic )?" + _LAND_WORD + r"(?:,? (?:or )?(?:basic )?" +
            _LAND_WORD + r")*s? cards?[^.]*?onto the battlefield",
    "land_drop": r"\byou may play (?:an|two) additional lands?(?: on each of your turns| this turn)",
    "land_hand": r"\bput (?:a|up to \w+) land cards? from your hand onto the battlefield",
    "treasure": r"\bcreate " + N + r" (?:tapped )?treasure tokens?",
    "tokens": r"\bcreate (a number of|" + N[1:-1] + r") (tapped )?(?:and attacking )?(\d+|x)/(\d+|x) ([^.]*?)"
              r"creature tokens?([^.]*)",
    "amass": r"\bamass (?:[a-z]+ )?(\d+|x)\b",
    "draw": r"\bdraws? " + N + r" (?:additional )?cards?([^.]*)",
    "draw_equal": r"\bdraws? cards equal to (?:the number of )?([^.,;]+)",
    "impulse": r"\blook at the top (?:\w+ )?cards? of your library[^.]*(?:\.[^.]*)?\bput (?:one|a card|one of them|"
               r"that card|it|those cards|a [a-z ]+ card)(?: from among them)? into your hand|\bexile the top (?:card|\w+ cards) "
               r"of your library\. (?:until [^.]*, )?you may (?:play|cast) (?:it|that card|them|those cards)",
    "drain_each": r"\beach opponent loses " + N + r" life|\bdeals? " + N + r" damage to each opponent|"
                  r"\beach player loses " + N + r" life",
    "drain_one": r"\b(?:target (?:player|opponent)|that player|defending player|the defending player|that opponent) "
                 r"loses " + N + r" life|\bdeals? " + N + r" damage to (?:target player|target opponent|that player|"
                 r"defending player|target player or planeswalker|target opponent or planeswalker)\b",
    "burn": r"\bdeals? " + N + r" damage (?:to any target|divided as you choose among (?:one, two, or three|any number "
            r"of) targets)",
    "gain": r"\byou gain " + N + r" life",
    "mill_damage": r"\bmills? (?:a card|that many cards) for each (?:1 )?damage",
    "mill": r"\b(each opponent|target player|target opponent|that player|each player|defending player|up to one target "
            r"player|any number of target players) mills? " + N + r" cards?",
    "mill_equal": r"\b(each opponent|target player|target opponent|that player|each player) mills? cards equal to "
                  r"(?:the number of )?([^.,;]+)",
    "poison": r"\bgets? " + N + r" poison counters?",
    "counters_enter": r"(?:each other |other )?" + SUBJ + r"(?:creatures? )?you control enters? with (?:(" + N[1:-1] +
                      r") )?(?:additional )?\+1/\+1 counters? on it",
    "counters_self_enter": r"\bcardname enters with " + N + r" \+1/\+1 counters? on it",
    "counters": r"\bput " + N + r" \+1/\+1 counters? on (target creature(?: you control)?|each (?:other )?" + SUBJ +
                r"(?:creature )?you control|cardname|it|that creature|each of up to \w+ target creatures)",
    "anthem": r"\b" + _TEAM + r"(?P<chosen>of the chosen type )?(?:gains? [a-z ,]+? and )?gets? "
              r"\+(?P<p>\d+|x)/\+(?P<t>\d+|x)",
    "self_pump": r"\b(?P<who>cardname|it|that creature) gets \+(?P<p>\d+|x)/\+(?P<t>\d+|x)",
    "grant": r"\b" + _TEAM + r"(?:get [^.]*? and )?(?:have|gain) (?P<k>[a-z ,]+)",
    "team_unblockable": r"\bcreatures you control can't be blocked",
    "evade": r"\b(?P<who>cardname|target creature(?: you control)?|it|that creature) can't be blocked this turn",
    "equip_bonus": r"\b(?P<who>equipped|enchanted) creature gets \+(?P<p>\d+|x)/(?P<t>[+-](?:\d+|x))",
    "equip_kw": r"\b(equipped|enchanted) creature (?:gets [^.]*? and )?(?:has|gains) ([a-z ,]+)",
    "reduce": r"\b" + SUBJ + r"spells? (?:you cast )?(?P<chosen>of the chosen type )?costs? \{(?P<n>\d+)\} less",
    "counter": r"\bcounter target (?:(?P<k>[a-z]+(?: or [a-z]+)?) )?spell\b",
    "wipe": r"\b(?:destroy|exile) all (?:other )?(?:nonland permanents|creatures|artifacts, creatures|"
            r"nontoken creatures|attacking creatures|non-[a-z]+ creatures)|\ball (?:other )?creatures get "
            r"-(\d+|x)/-(\d+|x)|\breturn all (?:attacking |other |nonland |nontoken )?(?:creatures|permanents|"
            r"nonland permanents)|\bdeals? " + N + r" damage to each (?:other )?creature|\bcreatures your opponents "
            r"control get -(\d+|x)/-(\d+|x)",
    "removal": r"\b(?:destroy|exile) (?:up to (?:one|two|\w+) )?(?:another |other )?target (?:[a-z, -]+? )?"
               r"(?:creature|permanent|nonland permanent)s?\b(?! cards?)(?! you control)",
    "bounce": r"\breturn (?:up to one )?target (?:[a-z ]+ )?(?:nonland permanent|creature|permanent)\b(?! cards?)"
              r"(?! you control)[^.]*?to (?:its|their) owner's hand",
    "damage_creature": r"\bdeals? " + N + r" damage to (?:target creature|another target creature|target attacking "
                       r"creature|target creature or planeswalker|target creature an opponent controls)",
    "shrink": r"\btarget creature (?:an opponent controls |you don't control )?gets -(\d+|x)/-(\d+|x)|\bput " + N +
              r" -1/-1 counters? on target creature",
    "shuffle": r"\bthe owner of target (?:[a-z ]+ )?permanent shuffles it into",
    "fight": r"\b(?:fights?|deals damage equal to its power to) (?:target|up to one target|another target)",
    "edict": r"\b(?:each|target) (?:opponent|player) sacrifices (?:a|an|one) (?:nontoken )?(?:creature|attacking creature|"
             r"nonland permanent|creature or planeswalker)",
    "protect_team": r"\b(?:creatures|permanents|other permanents) you control (?:get [^.]*? and )?gain [a-z ,]*?"
                    r"(?:hexproof|indestructible|shroud|protection)|\bpermanents you control phase out",
    "protect_one": r"\btarget (?:creature|permanent|legendary creature)(?: or [a-z]+)? you control gains? [a-z ,]*?"
                   r"(?:hexproof|indestructible|shroud|protection)",
    "extra_combat": r"\badditional combat phase",
    "monarch": r"\byou become the monarch",
    "investigate": r"\binvestigate(?: (twice)| (\w+) times)?\b",
}.items()}
_ONE_SIDED = re.compile(r"^[^.]*?(?:you don't control|your opponents control|opponents control|they control)|"
                        r"attacking creatures")


_SCALED = {"mana", "land", "treasure", "tokens", "draw", "drain", "burn", "gain", "mill", "poison", "counters",
           "anthem", "pump", "reduce"}  # amounts a "for each" can scale


def _plus(a, b):
    """Two equipment bonuses on one card: (sum, exact). Ints add; a count next to a flat bonus keeps the count only."""
    if isinstance(a, int) and isinstance(b, int):
        return a + b, True
    if a == 0:
        return b, True
    if b == 0:
        return a, True
    return a, False


def _effects(cdb, body, when, subj, ci, x_ok, equip):
    """([(when, subject, effect, amount, extra)], equipped, exact) read from one line's body. equip collects equipment
    and aura bits for the card (one "equip" ability at the end); equipped: this line added to it; exact: False when an
    equipment bonus on this line grows by something it couldn't read (an ability's own floor is extra["approx"])."""
    out = []
    found = set()
    eq_exact = True

    def add(effect, amount, extra=None, w=None, s=None, m=None, end=None, exact=True, each=True):
        """each: look for a "for each" that scales an int amount (False where the caller read it already). A scaling
        clause that can't be read leaves the amount as a floor, flagged approx."""
        at = m.start() if m else 0
        ex = dict(extra or {})
        if _COND.search(_sentence(body, at)):
            ex["cond"] = True  # "if", "as long as", "unless": it happens only sometimes
        if each and exact and m is not None and effect in _SCALED and isinstance(amount, int):
            phrase = _each(body, at, m.end() if end is None else end)
            if phrase:
                c = _count(cdb, phrase)
                amount, exact = (_times(c, amount), True) if c else (amount, False)
        if not exact:
            ex["approx"] = True
        out.append((w or when, subj if s is None else s, effect, amount, ex))
        found.add(effect)

    def amt(word, m):
        if word in ("that many", "that much") and when in ("hit", "self_hit", "eq_hit"):
            return ("damage",), True  # "deals combat damage to a player, ... draw that many cards": per point dealt
        return _amount(cdb, word, x_ok, _sentence(body, m.start()))

    def pt(m):
        """(p, t, exact) of a "+P/+T" match: an X read from its clause, or both scaled by a "for each" after it."""
        sentence = _sentence(body, m.start())
        vals, exact = [], True
        for g in ("p", "t"):
            v = m.group(g).lstrip("+")
            if v.lstrip("-") == "x":
                a, ok = _amount(cdb, "x", x_ok, sentence) if v == "x" else (0, False)
            else:
                a, ok = int(v), True
            vals.append(a)
            exact = exact and ok
        phrase = _each(body, m.start(), m.end()) if all(isinstance(a, int) for a in vals) else None
        if phrase:
            c = _count(cdb, phrase)
            if c:
                vals = [_times(c, a) if a else 0 for a in vals]
            else:
                exact = False
        return vals[0], vals[1], exact

    for m in RX["mana"].finditer(body):
        first = m.group(1)
        n = first.count("{")
        cols = frozenset(c.upper() for c in re.findall(r"\{([wubrgc])\}", first + (m.group(2) or "")))
        amount, exact = n, True
        if m.group(3):
            c = _count(cdb, m.group(3))
            amount, exact = (_times(c, n), True) if c else (n, False)
        add("mana", amount, {"colors": cols}, m=m, exact=exact, each=not m.group(3))
    for m in RX["mana_any"].finditer(body):
        amount, exact = amt(m.group(1), m)
        add("mana", amount, {"colors": frozenset(ci or "C")}, m=m, exact=exact)
    for m in RX["land"].finditer(body):
        hand = "into your hand" in body[m.start():]
        amount, exact = (1, True) if hand else amt(m.group(1), m)
        add("land", amount, {"hand": 1 if hand else 0}, m=m, exact=exact)
    for m in RX["land_hand"].finditer(body):
        add("land", 1, {"from_hand": True}, m=m)
    for m in RX["land_drop"].finditer(body):  # Explore, Exploration: one more land drop (a turn, or every turn)
        add("land", 1, {"extra_drop": True}, m=m)
    for m in RX["treasure"].finditer(body):
        amount, exact = amt(m.group(1), m)
        add("treasure", amount, m=m, exact=exact)
    for m in RX["tokens"].finditer(body):
        n, tapped, p, t, desc, rest = m.groups()
        amount, exact = amt(n, m)
        (pa, p_ok), (ta, t_ok) = (amt(v, m) for v in (p, t))  # an X/X token reads its X like an amount
        types = frozenset(w for w in re.findall(r"[a-z]+", desc) if w not in _TOKEN_FILLER)
        add("tokens", amount, {"p": pa, "t": ta, "kw": _kw_bits(desc + " " + (rest or "").split(".")[0]),
                               "types": types, "tapped": bool(tapped) or "tapped and attacking" in (rest or ""),
                               "attacking": "attacking" in (rest or "")},
            m=m, end=m.start(6), exact=exact and p_ok and t_ok)
    for m in RX["amass"].finditer(body):
        n, exact = amt(m.group(1), m)
        add("tokens", 1, {"p": n, "t": n, "kw": 0, "types": frozenset({"army"}), "tapped": False,
                          "attacking": False, "amass": True}, m=m, exact=exact, each=False)
    for m in RX["draw"].finditer(body):
        rest = m.group(2) or ""
        amount, exact = amt(m.group(1), m)
        ex = {}
        loot = re.match(r",? then discard " + N + r" cards?", rest)
        if loot:
            ex["discard"] = _amount(cdb, loot.group(1), False, "")[0]
        add("draw", amount, ex, m=m, end=m.start(2), exact=exact)
    for m in RX["draw_equal"].finditer(body):
        c = _count(cdb, m.group(1))
        add("draw", c or 1, m=m, exact=bool(c), each=False)
    if "draw" not in found:
        for m in RX["impulse"].finditer(body):
            add("draw", 1, {"impulse": True}, m=m)
    for m in RX["investigate"].finditer(body):
        amount, exact = (2, True) if m.group(1) == "twice" else amt(m.group(2), m) if m.group(2) else (1, True)
        add("draw", amount, {"clue": True}, m=m, exact=exact)  # a Clue: {2} to draw
    for m in RX["monarch"].finditer(body):  # a card at each of my end steps while I keep it: the model never attacks me
        add("draw", 1, {"monarch": True}, w="end", s=frozenset(), m=m)
    for m in RX["drain_each"].finditer(body):
        amount, exact = amt(next(g for g in m.groups() if g), m)
        add("drain", amount, {"who": "each"}, m=m, exact=exact)
    for m in RX["drain_one"].finditer(body):
        amount, exact = amt(next(g for g in m.groups() if g), m)
        add("drain", amount, {"who": "one"}, m=m, exact=exact)
    for m in RX["burn"].finditer(body):
        amount, exact = amt(m.group(1), m)
        add("burn", amount, {"creature": True}, m=m, exact=exact)
    for m in RX["gain"].finditer(body):
        amount, exact = amt(m.group(1), m)
        add("gain", amount, m=m, exact=exact)
    for m in RX["mill_damage"].finditer(body):
        add("mill", ("damage",), {"who": "one"}, m=m)
    if "mill" not in found:
        for m in RX["mill"].finditer(body):
            amount, exact = amt(m.group(2), m)
            add("mill", amount, {"who": "each" if m.group(1).startswith("each") else "one"}, m=m, exact=exact)
        for m in RX["mill_equal"].finditer(body):
            c = _count(cdb, m.group(2))
            add("mill", c or 1, {"who": "each" if m.group(1).startswith("each") else "one"}, m=m, exact=bool(c),
                each=False)
    for m in RX["poison"].finditer(body):
        amount, exact = amt(m.group(1), m)
        add("poison", amount, m=m, exact=exact)
    for m in RX["counters_enter"].finditer(body):
        amount, exact = amt(m.group(2), m)
        add("counters", amount, {"scope": "it", "other": "other" in m.group(0)}, w="enters",
            s=_subject(cdb, m.group("s")), m=m, exact=exact)
    for m in RX["counters_self_enter"].finditer(body):
        amount, exact = amt(m.group(1), m)
        add("counters", amount, {"scope": "self"}, w="etb", s=frozenset(), m=m, exact=exact)
    if "counters" not in found:
        for m in RX["counters"].finditer(body):
            who = m.group(2)
            scope = ("team" if who.startswith("each") and "target" not in who else
                     "self" if who in ("cardname", "it", "that creature") else "target")
            amount, exact = amt(m.group(1), m)
            add("counters", amount, {"scope": scope, "subject": _subject(cdb, m.group("s"))}, m=m, exact=exact)
    for m in RX["anthem"].finditer(body):
        scope = ("target" if "target" in (m.group("s") or "") else  # "target creature you control gets": one creature
                 _subject(cdb, (m.group("s") or "") + (" chosen type" if m.group("chosen") else "")))
        eot = when == "spell" or "until end of turn" in _sentence(body, m.start())  # a spell's pump never lasts
        p, t, exact = pt(m)
        if scope == "target" and re.search(r"\b(?:x|two|three|four|five|\d+) target", m.group("s")):
            exact = False  # "up to X target creatures": read as one, a floor
        add("pump" if eot else "anthem", p, {"t": t, "scope": scope, "other": bool(m.group("other"))}, m=m,
            exact=exact, each=False)
    if not found & {"anthem", "pump"}:
        for m in RX["self_pump"].finditer(body):
            eot = when == "spell" or "until end of turn" in _sentence(body, m.start())
            p, t, exact = pt(m)
            add("pump" if eot else "anthem", p, {"t": t, "scope": "self" if m.group("who") == "cardname" else "it",
                                                 "other": False}, m=m, exact=exact, each=False)
    for m in RX["grant"].finditer(body):
        eot = "until end of turn" in _sentence(body, m.start())
        bits = _kw_bits(m.group("k").split(" until end of turn")[0])
        if eot:
            bits &= ~(HEXPROOF | INDESTRUCTIBLE)  # a one-turn shield is "protect" (below), not a keyword to attack with
        if bits:
            add("grant", bits, {"scope": _subject(cdb, m.group("s")), "eot": eot, "other": bool(m.group("other"))},
                m=m)
    for m in RX["team_unblockable"].finditer(body):
        add("grant", UNBLOCKABLE, {"scope": frozenset(), "eot": "this turn" in body[m.start():], "other": False}, m=m)
    for m in RX["evade"].finditer(body):
        add("grant", UNBLOCKABLE, {"scope": "self" if m.group("who") == "cardname" else
                                   "it" if m.group("who") in ("it", "that creature") else "target", "eot": True,
                                   "other": False}, m=m)
    for m in RX["equip_bonus"].finditer(body):
        p, t, exact = pt(m)
        equip["p"], p_ok = _plus(equip["p"], p)
        equip["t"], t_ok = _plus(equip["t"], t)
        if not (exact and p_ok and t_ok):
            equip["approx"], eq_exact = True, False
        equip["aura"] = equip["aura"] or m.group("who") == "enchanted"
        found.add("equip")
    for m in RX["equip_kw"].finditer(body):
        bits = _kw_bits(m.group(2).split('"')[0])
        if bits:
            equip["kw"] |= bits
            equip["aura"] = equip["aura"] or m.group(1) == "enchanted"
            found.add("equip")
    for m in RX["reduce"].finditer(body):
        s = _subject(cdb, (m.group("s") or "") + (" chosen type" if m.group("chosen") else ""), keep={"creature"})
        add("reduce", int(m.group("n")), {}, s=s, m=m)
    for m in RX["counter"].finditer(body):
        add("counter", 1, {"only": m.group("k")}, m=m)
    for m in RX["wipe"].finditer(body):
        dmg = next((g for g in m.groups() if g), None)
        dmg, exact = amt(dmg, m) if dmg else (None, True)  # "x damage to each creature, where x is...": a floor
        add("wipe", 1, {"one_sided": bool(_ONE_SIDED.search(body[m.start():])), "dmg": dmg}, m=m, exact=exact)
    if "wipe" not in found:
        three = 3 if "for each opponent" in body else 1
        for m in RX["removal"].finditer(body):
            add("removal", three, {"dmg": None, "any": "permanent" in m.group(0)}, m=m)
        for m in RX["bounce"].finditer(body):
            add("removal", three, {"dmg": None, "bounce": True, "any": "permanent" in m.group(0)}, m=m)
        for m in RX["damage_creature"].finditer(body):
            dmg, exact = amt(m.group(1), m)
            add("removal", 1, {"dmg": dmg}, m=m, exact=exact)
        for m in RX["shrink"].finditer(body):
            dmg, exact = amt(m.group(2) or m.group(3), m)
            add("removal", 1, {"dmg": dmg}, m=m, exact=exact)
        for m in RX["shuffle"].finditer(body):
            add("removal", 1, {"dmg": None, "any": "permanent" in m.group(0)}, m=m)
        for m in RX["fight"].finditer(body):
            add("removal", 1, {"dmg": None, "fight": True}, m=m)
        for m in RX["edict"].finditer(body):
            add("removal", 1, {"dmg": None, "edict": True}, m=m)
    for m in RX["protect_team"].finditer(body):
        add("protect", 1, {"team": True}, m=m)
    if "protect" not in found:
        for m in RX["protect_one"].finditer(body):
            add("protect", 1, {"team": False}, m=m)
    for m in RX["extra_combat"].finditer(body):
        add("extra_combat", 1, m=m)
    return out, "equip" in found, eq_exact


def _sentence(body, at):
    """The sentence of body that holds position at."""
    i = body.rfind(". ", 0, at)
    j = body.find(". ", at)
    return body[i + 2 if i >= 0 else 0:j + 1 if j >= 0 else len(body)]


_TOKEN_FILLER = {"and", "artifact", "legendary", "snow", "colorless", "white", "blue", "black", "red", "green",
                 "enchantment", "with", "that", "are", "is", "a", "an", "tapped", "attacking"}


def _keyword_line(ln, kws):
    """[(keyword, part)] for a line made only of keywords ("flying, vigilance", "equip {1}", "toxic 2", "ward—pay 3
    life"), else None. A keyword with words after it ("protection from red") must be one of the card's own Scryfall
    keywords, so "flying creatures you control get +1/+1" isn't a keyword line."""
    names = sorted(kws | set(KEYWORDS) | HARMLESS, key=len, reverse=True)
    out = []
    for part in re.split(r", |; ", ln.rstrip(".")):
        part = part.strip()
        k = next((n for n in names if part == n or n in kws and re.match(re.escape(n) + r"(?: |\{|—)", part)), None)
        if not k:
            return None
        out.append((k, part))
    return out


# ---------------------------------------------------------------------------------------------------- compile
_CACHE = {}
_TRIGS = {}
_CACHE_MAX = 60000


def _cmdr_key(info):
    return tuple(sorted(c["name"] for c in (info["card"], info.get("partner")) if c))


def _trig(info):
    key = (_cmdr_key(info), tuple(info.get("mechanics") or ()), info.get("tribe"))
    if key not in _TRIGS:
        _TRIGS[key] = engine.read_trigger(info)
    return _TRIGS[key]


def _trig_key(trig):
    return trig and (trig["kind"], trig["subject"], tuple(trig["types"]), trig["qualifier"], trig["also_creatures"])


def compile_card(cdb, card, info, trig=None):
    """One card as the simulator sees it, cached per (card, commanders): the colors a land makes and whether it fires
    the commander's trigger depend on the commanders. trig: engine.read_trigger(info), read once per commander when
    not given."""
    trig = trig if trig is not None else _trig(info)
    key = (id(cdb), card.get("oracle_id") or card["name"], _cmdr_key(info), info.get("color_identity") or "",
           _trig_key(trig))
    hit = _CACHE.get(key)
    if hit is not None:
        return hit
    if len(_CACHE) > _CACHE_MAX:
        _CACHE.clear()
    s = _compile(cdb, card, info, trig)
    _CACHE[key] = s
    return s


def _blank(name):
    s = Sim()
    s.name, s.cmc, s.generic, s.pips, s.x = name, 0, 0, {}, False
    s.land, s.land_colors, s.etapped, s.fetch, s.mdfc_land = False, frozenset(), False, False, None
    s.creature, s.power, s.tough, s.pt_est, s.kw, s.types, s.ctypes = False, 0, 0, False, 0, frozenset(), frozenset()
    s.abilities, s.role, s.fires, s.quality, s.unparsed = (), "synergy", False, "parsed", ()
    s.is_cmdr, s.legendary, s.perm, s.body, s.pt_dyn = False, False, True, False, None
    return s


def _land_colors(card, text, ci):
    produced = set(card.get("produced_mana") or [])
    if "any color" in text or "any type" in text or produced >= set("WUBRG"):
        produced = set(ci)
    return frozenset(produced & (set(ci) | {"C"}))


def _compile(cdb, card, info, trig):
    ci = info.get("color_identity") or ""
    s = _blank(card["name"])
    cmdr_ids = {c.get("oracle_id") or c["name"] for c in (info["card"], info.get("partner")) if c}
    s.is_cmdr = (card.get("oracle_id") or card["name"]) in cmdr_ids
    if "oracle_id" not in card:  # a basic land built by builder._basics: no rules text, mapped by name
        color = {v: k for k, v in builder.BASICS.items()}.get(card["name"], "C")
        s.land, s.land_colors, s.role, s.ctypes = True, frozenset(color), "land", frozenset({"land"})
        return s
    tl = card.get("type_line") or ""
    front = tl.split("//")[0]
    s.cmc = int(card.get("cmc") or 0)
    s.generic, s.pips, s.x = _pips((card.get("mana_cost") or "").split(" // ")[0], ci)
    s.legendary = "Legendary" in front
    s.ctypes = frozenset(t.lower() for t in roles.card_types(card))
    s.land = "Land" in front
    s.role = rules.primary(cdb, card)
    s.body = rules.is_body(card)
    s.fires = bool(trig and engine.fires(card, trig)[0])
    faces = re.sub(r"\bthis (?:artifact|enchantment|land|equipment|aura|vehicle|planeswalker|spell|permanent|saga)\b",
                   "cardname", web._text(card)).split("\n//\n")
    text = faces[0]
    if s.land:
        s.etapped = tune.always_tapped(card) or roles.land_kind(card) == "tapped"
        s.fetch = bool(re.search(r"search your library for (?:a|an|up to \w+) basic land|search your library for "
                                 r"an? (?:plains|island|swamp|mountain|forest)", text))
        s.land_colors = frozenset(ci or "C") if s.fetch else _land_colors(card, text, ci)
        return s
    back = tl.split("//")[1] if "//" in tl else ""
    if "Land" in back and len(faces) > 1 and "transform" not in text:  # spell // land MDFC (not a transforming card)
        land = _blank(card["name"])
        land_card = {"type_line": back.strip(), "oracle_text": (card.get("oracle_text") or "").split("\n//\n")[-1]}
        land.land, land.role, land.ctypes = True, "land", frozenset({"land"})
        land.etapped = tune.always_tapped(land_card) or roles.land_kind(land_card) == "tapped"
        cols = frozenset(c.upper() for c in re.findall(r"\{([wubrgc])\}", faces[-1]))
        land.land_colors = frozenset(cols & (set(ci) | {"C"})) if cols else _land_colors(card, faces[-1], ci)
        s.mdfc_land = land
    s.perm = not re.search(r"\b(?:Instant|Sorcery)\b", front)
    s.creature = "Creature" in front
    s.types = frozenset(w.lower() for w in (front.split("—")[1].split() if "—" in front else []))
    kws = {k.lower() for k in card.get("keywords") or []}
    if "changeling" in kws:
        s.types |= {EVERY_TYPE}
    if s.creature:
        try:
            s.power, s.tough = int(card.get("power")), int(card.get("toughness"))
        except (TypeError, ValueError):
            s.pt_est = True
            m = re.search(r"power (?:and toughness )?(?:is|are each) equal to (1 plus )?the number of ", text)
            c = m and _count(cdb, re.split(r"[.,;\n]", text[m.end():])[0])
            if c:
                s.pt_dyn = (1 if m.group(1) else 0, c[1])
            p, t = str(card.get("power") or ""), str(card.get("toughness") or "")
            s.power = int(p) if p.isdigit() else max(1, s.cmc - 1)
            s.tough = int(t) if t.isdigit() else max(1, s.cmc)
    abilities, unread = [], []
    equip = {"p": 0, "t": 0, "kw": 0, "costs": [], "aura": False, "approx": False}
    modal = None  # (whens, subject, extras, kind) of the last "choose one —" header, for its bullet lines
    for raw in text.split("\n"):
        ln = _ABILITY_WORD.sub("", raw.strip())
        if not ln:
            continue
        if ln.startswith("•"):
            if modal is None:
                unread.append(raw.strip())
                continue
            whens, subj, extra, kind = modal
            got, read, exact = _line_effects(cdb, ln[1:].strip(), whens, subj, extra, ci, s, equip)
            for a in got:
                a.extra["modal"] = kind  # "one": the simulator picks one bullet; "any": each bullet happens
            abilities += got
            if not (read and exact):
                unread.append(raw.strip())
            continue
        modal = None
        if any(rx.match(ln) for rx in NOISE):
            continue
        if s.pt_est and _PT_LINE.match(ln):
            continue  # the "*" power line: read as the estimate (pt_est says so) or as pt_dyn
        bits = next((b for rx, b in STATIC_SELF if rx.match(ln)), None)
        if bits is not None:
            s.kw |= bits
            continue
        kw_parts = _keyword_line(ln, kws)
        if kw_parts is not None and all(k in KEYWORDS or k in HARMLESS for k, _ in kw_parts):
            for k, part in kw_parts:  # the card's own keyword lines: Scryfall's list also names keywords it grants
                s.kw |= KEYWORDS.get(k, 0)
                if k == "equip":  # "equip {7}", "equip legendary creature {3}": every cost, the cheapest usable wins
                    cost = re.search(r"\{(\d+)\}", part)
                    who = re.match(r"equip ([a-z ]+?) ?\{", part)
                    equip["costs"].append((int(cost.group(1)) if cost else 0, who.group(1) if who else ""))
                elif k == "toxic":
                    n = re.search(r"\d+", part)
                    abilities.append(Ability("self_hit", frozenset(), "poison", int(n.group(0)) if n else 1, {}))
                elif k in ATTACHED_TOKENS:
                    p, t, types = ATTACHED_TOKENS[k]
                    abilities.append(Ability("etb", frozenset(), "tokens", 1, {
                        "p": p, "t": t, "kw": 0, "types": types, "tapped": False, "attacking": False, "attach": True}))
            continue
        # anything else (ninjutsu, prowl, cycling, "investigate."): the effect reader below, unread if it reads nothing
        timed = _timing(cdb, ln)
        if timed:
            whens, subj, extra, body = timed
        else:
            act = _activation(ln, ci)
            if act and act[0] == "minus":
                unread.append(raw.strip())
                continue
            if act:
                cost, body = act
                whens, subj, extra = ("act",), frozenset(), {"cost": cost}
            elif _TRIGGER_START.match(ln):
                unread.append(raw.strip())  # a trigger this model doesn't play ("whenever an opponent draws")
                continue
            else:
                whens, subj, extra, body = ("static" if s.perm else "spell",), frozenset(), {}, ln
        body = re.sub(r"^choose a creature type\. ", "", body)
        if _MODAL.search(body):
            # "any": each bullet happens ("choose both" when a commander is out, as it nearly always is)
            modal = (whens, subj, extra, "one" if re.search(r"choose (?:one|two) —", body) else "any")
            continue
        got, read, exact = _line_effects(cdb, body, whens, subj, extra, ci, s, equip)
        abilities += got
        if not (read and exact):
            unread.append(raw.strip())  # nothing read, or an amount read only as a floor (extra["approx"])
        elif '"' in body:
            unread.append(body[body.index('"'):])  # an ability granted inside quotes isn't modelled
    if equip["p"] or equip["t"] or equip["kw"] or equip["costs"]:
        cost, legendary, any_cost = _equip_cost(equip["costs"], info)
        ex = {"p": equip["p"], "t": equip["t"], "kw": equip["kw"], "aura": equip["aura"] and cost is None,
              "legendary": legendary, "any_cost": any_cost}
        if equip["approx"]:
            ex["approx"] = True
        abilities.append(Ability("static", frozenset(), "equip", cost or 0, ex))
    abilities = _merge_tap_mana(abilities)
    read_any = bool(abilities)
    abilities += _role_defaults(cdb, card, s, abilities, ci)
    s.abilities = tuple(abilities)
    s.unparsed = tuple(unread)
    if not unread:
        s.quality = "parsed" if (abilities or s.creature or s.kw) else "unmodelled"
    elif read_any:
        s.quality = "partial"
    elif s.creature:
        s.quality = "vanilla"
    else:
        s.quality = "partial" if abilities else "unmodelled"
    sized = s.pt_dyn or any(a.effect in ("counters", "anthem") and a.extra.get("scope") == "self" for a in abilities)
    if s.creature and s.tough <= 0 and not sized:
        s.quality = "unmodelled"  # a 0/0 whose size is unread (a copy creature): as read, it would die on entry
    return s


def _equip_cost(costs, info):
    """(cost, legendary, any_cost) from a card's equip lines [(n, restriction)]: the cheapest one this deck can use.
    "Equip legendary creature {3}" counts when the commander is legendary; legendary: that cost only equips a
    legendary creature; any_cost: the unrestricted cost (None without one). No equip line: (None, False, None)."""
    if not costs:
        return None, False, None
    general = [n for n, who in costs if not who]
    any_cost = min(general) if general else None
    legend = [n for n, who in costs if who == "legendary creature"]
    if legend and "Legendary" in (info["card"].get("type_line") or "") and (any_cost is None or min(legend) < any_cost):
        return min(legend), True, any_cost
    if any_cost is not None:
        return any_cost, False, any_cost
    n, who = min(costs)  # only a restricted equip ("equip Knight {1}"): read as the card's cost
    return n, who == "legendary creature", None


def _line_effects(cdb, body, whens, subj, extra, ci, s, equip):
    """(abilities, read, exact) for one line's body under its timing. read: something on the line was modelled (an
    ability, or an equipment bonus that goes into the card's one "equip" ability). exact: every amount on it was read;
    False when one is only a floor (a "for each" or an X it couldn't read), so the caller lists the line as unread."""
    x_ok = s.x or bool(extra.get("cost") and extra["cost"].get("x"))
    out, equipped, exact = [], False, True
    for when in whens:
        got, eq, eq_exact = _effects(cdb, body, when, subj, ci, x_ok, equip)
        equipped = equipped or eq
        exact = exact and eq_exact
        for w, sj, effect, amount, ex in got:
            if w == "static" and effect not in STATIC_EFFECTS and not ex.get("extra_drop"):
                continue  # a one-shot effect on a permanent's untriggered line: not something it does by itself
            if w == "spell" and effect in ("anthem", "reduce"):
                continue
            ab_extra = dict(extra, **ex)
            if effect == "mana" and extra.get("cost"):
                cost = extra["cost"]
                if isinstance(amount, int) and cost["generic"] and not cost["x"]:
                    amount = max(0, amount - cost["generic"])  # a filter: {1}, {T}: add {U}{B} nets one
                    ab_extra["cost"] = dict(cost, generic=0)
            out.append(Ability(w, sj, effect, amount, ab_extra))
    return out, bool(out) or equipped, exact and not any(a.extra.get("approx") for a in out)


def _merge_tap_mana(abilities):
    """A permanent with several "{T}: Add" lines picks one a turn: one ability with the most mana and every color."""
    taps = [a for a in abilities if a.effect == "mana" and a.when == "act" and isinstance(a.amount, int)
            and a.extra["cost"]["tap"] and not (a.extra["cost"]["generic"] or a.extra["cost"]["pips"]
                                                or a.extra["cost"]["sac"] or a.extra["cost"]["other"])
            and a.extra["cost"]["loyalty"] is None]
    if len(taps) < 2:
        return abilities
    best = max(taps, key=lambda a: a.amount)
    merged = best._replace(extra=dict(best.extra, colors=frozenset().union(*(a.extra["colors"] for a in taps))))
    out = []
    for a in abilities:
        if a is best:
            out.append(merged)
        elif not any(a is t for t in taps):
            out.append(a)
    return out


_FAMILY = {"removal": {"removal", "counter", "wipe", "burn"}, "wipe": {"wipe"}, "draw": {"draw"},
           "ramp": {"mana", "land", "treasure", "reduce"}}


def _role_defaults(cdb, card, s, abilities, ci):
    """What a card does when its text wasn't read but its own rules text does the job (curate.performs: a Tagger tag
    AND the text): removal removes one blocker, a wipe (only one that mentions creatures) clears the board, draw draws
    one, ramp is one more mana. Never from a tag alone: Treasure Nabber and cost reducers stay off the mana list."""
    effs = {a.effect for a in abilities}
    raw = curate.REMINDER_RX.sub("", card.get("oracle_text") or "").lower()
    out = []
    one_shot = "spell" if not s.perm else "etb"
    for role, family in _FAMILY.items():
        if effs & family or not curate.performs(cdb, card, role):
            continue
        if role == "ramp" and s.mdfc_land:
            continue  # its "add {B}" is the land face, already played as a land
        if role in ("removal", "wipe") and not re.search(r"\bcreatures?\b|\bpermanents?\b", raw):
            continue  # Vandalblast: artifacts only, no blocker dies
        if role == "removal":
            out.append(Ability(one_shot, frozenset(), "removal", 1,
                               {"dmg": None, "default": True, "any": bool(re.search(r"\bpermanents?\b", raw))}))
        elif role == "wipe":
            out.append(Ability(one_shot, frozenset(), "wipe", 1, {"one_sided": False, "dmg": None, "default": True}))
        elif role == "draw":
            out.append(Ability(one_shot, frozenset(), "draw", 1, {"default": True}))
        elif s.perm:
            cost = {"tap": True, "generic": 0, "pips": {}, "x": False, "sac": False, "other": False, "loyalty": None}
            out.append(Ability("act", frozenset(), "mana", 1, {"colors": frozenset(ci or "C"), "cost": cost,
                                                              "default": True}))
        else:
            out.append(Ability("spell", frozenset(), "land", 1, {"hand": 0, "default": True}))
    return out


def compile_deck(cdb, deck, info):
    """(library, commanders): one Sim per library position, quantities expanded in deck order then copy index (a
    swap puts the new card where the old one was, so every other position stays the same), and the commander(s)."""
    trig = _trig(info)
    lib = []
    for e in deck:
        sim = compile_card(cdb, e["card"], info, trig)
        lib += [sim] * (e.get("qty") or 1)
    cmdrs = [compile_card(cdb, c, info, trig) for c in (info["card"], info.get("partner")) if c]
    return lib, cmdrs


def land_like(sim):
    """A land drop for the opening-hand rule and the land step: a land, or a spell // land card's land face."""
    return sim.land or sim.mdfc_land is not None


def coverage(sims):
    """{"read", "total", "share", "unread": [names]} over the distinct nonland cards: read = parsed, partial or
    vanilla (a body the model plays even when its other lines are unread)."""
    seen = {}
    for s in sims:
        if not s.land and s.name not in seen:
            seen[s.name] = s.quality
    unread = [n for n, q in seen.items() if q not in READ]
    total = len(seen)
    return {"read": total - len(unread), "total": total, "share": (total - len(unread)) / total if total else 1.0,
            "unread": unread}


# ---------------------------------------------------------------------------------------------------- in words
WHEN_WORDS = {"spell": "when cast", "etb": "when it enters", "static": "always", "act": "activated",
              "self_attack": "when it attacks", "self_hit": "when it deals combat damage to a player",
              "self_dies": "when it dies", "attack": "whenever a creature attacks",
              "hit": "whenever a creature deals combat damage to a player",
              "eq_attack": "when the equipped creature attacks",
              "eq_hit": "when the equipped creature deals combat damage", "eq_dies": "when the equipped creature dies",
              "enters": "whenever a creature enters", "dies": "whenever a creature dies", "upkeep": "each upkeep",
              "end": "each end step", "begin_combat": "at the beginning of combat",
              "cast": "whenever you cast a spell", "landfall": "landfall", "on_draw": "when you draw a card",
              "on_gain": "when you gain life"}
EFFECT_WORDS = {"mana": "adds %s mana", "land": "puts %s land(s) onto the battlefield", "treasure": "makes %s Treasure",
                "tokens": "makes %s token(s)", "draw": "draws %s", "drain": "drains %s", "burn": "deals %s damage",
                "gain": "gains %s life", "mill": "mills %s", "poison": "%s poison", "counters": "%s +1/+1 counter(s)",
                "anthem": "anthem +%s", "pump": "pump +%s", "grant": "grants a keyword", "equip": "equipment",
                "reduce": "spells cost %s less", "removal": "removes a creature", "wipe": "wipes the board",
                "counter": "counters a spell", "protect": "protects", "extra_combat": "%s extra combat(s)"}
_MARKERS = {NONTOKEN: "nontoken", ONCE: "once a turn", CHOSEN: "the chosen type"}


def _amount_words(a):
    if isinstance(a, int):
        return str(a)
    if a == "x":
        return "X"
    if isinstance(a, tuple) and a and a[0] == "count":
        subj = " ".join(sorted(_MARKERS.get(w, w) for w in a[1])) or "creatures"
        per = " x %d" % a[2] if len(a) > 2 else ""
        return "the number of %s you control%s" % (subj, per)
    if isinstance(a, tuple) and a and a[0] == "damage":
        return "that much (per damage dealt)"
    return "1"


def _ability_words(a):
    w = WHEN_WORDS.get(a.when, a.when)
    subj = " ".join(sorted(_MARKERS.get(x, x) for x in a.subject))
    if subj and a.when in ("attack", "hit", "enters", "dies", "cast"):
        w = w.replace("a creature", "a %s" % subj).replace("a spell", "a %s spell" % subj)
    e = EFFECT_WORDS.get(a.effect, a.effect)
    words = e % _amount_words(a.amount) if "%s" in e else e
    ex = a.extra or {}
    if a.effect == "tokens" and isinstance(ex.get("p"), int):
        words += " (%s/%s)" % (ex["p"], ex["t"])
    if a.effect in ("anthem", "pump") and ex.get("t") is not None:
        words += "/+%s" % _amount_words(ex["t"])
    if a.effect == "equip":
        words += " +%s/+%s" % (_amount_words(ex.get("p", 0)), _amount_words(ex.get("t", 0)))
    if a.effect == "drain" and ex.get("who") == "each":
        words += " from each opponent"
    if a.effect == "wipe" and ex.get("one_sided"):
        words += " (theirs only)"
    if ex.get("cond"):
        words += " (conditional: half the time)"
    if ex.get("approx"):
        words += " (at least)"
    if ex.get("default"):
        words += " (from its role tag, text unread)"
    if a.when == "act":
        c = ex.get("cost") or {}
        cost = ("{T}" if c.get("tap") else "") + "".join("{%s}" % k * n for k, n in (c.get("pips") or {}).items())
        if c.get("generic"):
            cost = "{%d}" % c["generic"] + cost
        if c.get("x"):
            cost = "{X}" + cost
        if c.get("loyalty") is not None:
            cost = "[+%s]" % c["loyalty"]
        w = "%s%s" % (w, " " + cost if cost else "")
    return "%s: %s" % (w, words)


def describe(sim):
    """{"name", "quality" (a land's is "land"), "read" (the playtest plays it: parsed, partial or vanilla), "body"
    (P/T and keywords, or a land's colors), "reads": [plain words per ability], "unread": [the lines it couldn't
    read]}: what the simulator understood the card to do."""
    body = ""
    if sim.land:
        quality = "land"
        body = "makes %s%s%s" % ("".join(sorted(sim.land_colors)) or "colorless", ", enters tapped" if sim.etapped
                                 else "", ", fetches a basic" if sim.fetch else "")
    else:
        quality = sim.quality
        if sim.creature:
            kws = [k for k, bit in KEYWORDS.items() if sim.kw & bit and k not in ("shroud", "shadow", "horsemanship",
                                                                                 "fear", "intimidate", "skulk")]
            body = "%s/%s%s%s" % (sim.power, sim.tough, " (estimated)" if sim.pt_est else "",
                                  " " + ", ".join(sorted(set(kws))) if kws else "")
        if sim.mdfc_land is not None:
            body = (body + "; " if body else "") + "a land face: " + describe(sim.mdfc_land)["body"]
    return {"name": sim.name, "quality": quality, "read": sim.land or sim.quality in READ, "body": body,
            "reads": [_ability_words(a) for a in sim.abilities], "unread": list(sim.unparsed or ())}


# ---------------------------------------------------------------------------------------------------- params
_PARAMS = {}


def _merge(base, over):
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _merge(base[k], v)
        else:
            base[k] = v
    return base


def params(reload=False):
    """The playtest's numbers: data/playtest.json (hand-set hypotheses) with data/playtest_model.json's fitted values
    on top when that file exists (kappa, the mirror, blockers, references...; its noncreature removal share goes to
    opponents, its version to model_version). calibrated is False without the model file: report only. A copy, so a
    caller's changes never leak into the next run."""
    if reload or "p" not in _PARAMS:
        with open(PATH, encoding="utf-8") as f:
            p = json.load(f)
        p["calibrated"] = False
        if os.path.exists(MODEL_PATH):
            with open(MODEL_PATH, encoding="utf-8") as f:
                model = json.load(f)
            model = dict(model)
            if "version" in model:
                p["model_version"] = model.pop("version")
            if "noncreature_removal_share" in model:
                p["opponents"]["noncreature_removal_share"] = model.pop("noncreature_removal_share")
            _merge(p, model)
        _PARAMS["p"] = p
    return copy.deepcopy(_PARAMS["p"])
