"""Forge's card scripts as the playtest's first reader (2026-10-21, spec
docs/superpowers/specs/2026-10-21-forge-reader-design.md).

Forge (github.com/Card-Forge/forge, GPL-3.0) ships one plain-text script per card: `Name:` / `Types:` / `PT:` lines,
`K:` keywords, `T:` triggers (Mode$ ... | Execute$ SVar), `A:` abilities (AB$ / SP$ ApiType | Cost$ ... | params),
`S:` statics, `R:` replacements and `SVar:name:value` sub-abilities and amounts. This module reads those fields into
the simulator's own Ability records (pcb/simcards.py) where the mapping is clean, and leaves everything else unread,
exactly as the regex reader does. Nothing here executes a script: the files are untrusted data, opened read-only,
their paths checked to stay inside the checkout.

The checkout (scripts/fetch_forge.py) lives under data/raw/forge/repo (gitignored) at the commit data/forge_pin.json
names; no Forge text and nothing derived from it is ever committed. Tests use synthetic scripts written here.

available()                     the checkout is there (both res dirs)
pin()                           data/forge_pin.json
index(reload=False)             {"cards": {name lower: relpath}, "tokens": {stem: relpath}}, cached in
                                data/cache/forge_index.json by the pin's commit
build_index(root)               the same, read from a tree (the Name: line of every script)
read_script(relpath)            a script's text, or None (missing, or outside the checkout)
script_for(card)                the card's script by name, then by its front face
token_script(stem)              a token script by its TokenScript$ name
"""
import json
import os

from . import net

FORGE_VERSION = 3  # bump when the mapping tables change what a card compiles to (with simcards.PARSER_VERSION)
# 2: the graveyard (slice 2, docs/superpowers/specs/2026-10-21-graveyard-pilot-cheatsheets-design.md s.5)
ROOT = os.path.join(net.DATA, "raw", "forge", "repo")
PIN_PATH = os.path.join(net.DATA, "forge_pin.json")
INDEX_PATH = os.path.join(net.CACHE, "forge_index.json")
CARDS_DIR = "forge-gui/res/cardsfolder"
TOKENS_DIR = "forge-gui/res/tokenscripts"
_INDEX = {}


# ---------------------------------------------------------------------------------------------------- the checkout
def pin():
    with open(PIN_PATH) as f:
        return json.load(f)


def available():
    return os.path.isdir(os.path.join(ROOT, CARDS_DIR)) and os.path.isdir(os.path.join(ROOT, TOKENS_DIR))


def _inside(relpath):
    """The absolute path of a script inside the checkout, or None when the path escapes it."""
    root = os.path.realpath(ROOT)
    p = os.path.realpath(os.path.join(root, relpath))
    if p == root or not p.startswith(root + os.sep):
        return None
    return p


def _name_line(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        for ln in f:
            if ln.startswith("Name:"):
                return ln[5:].strip()
            if not ln.startswith(("#", "﻿")):
                break
    return None


def build_index(root):
    """{"cards": {name lower: relpath}, "tokens": {file stem: relpath}} from the Name: line of every script."""
    cards = {}
    base = os.path.join(root, CARDS_DIR)
    for dp, dn, fns in os.walk(base):
        dn.sort()
        for fn in sorted(fns):
            if not fn.endswith(".txt"):
                continue
            p = os.path.join(dp, fn)
            name = _name_line(p)
            if name:
                cards.setdefault(name.lower(), os.path.relpath(p, root).replace(os.sep, "/"))
    tokens = {}
    tbase = os.path.join(root, TOKENS_DIR)
    if os.path.isdir(tbase):
        for fn in sorted(os.listdir(tbase)):
            if fn.endswith(".txt"):
                tokens[fn[:-4]] = TOKENS_DIR + "/" + fn
    return {"cards": cards, "tokens": tokens}


def index(reload=False):
    """The index for the pinned commit, from data/cache/forge_index.json when it was built for that commit."""
    if reload or "idx" not in _INDEX:
        commit = pin()["commit"]
        idx = None
        if os.path.exists(INDEX_PATH) and not reload:
            try:
                with open(INDEX_PATH) as f:
                    cached = json.load(f)
                if cached.get("commit") == commit and "cards" in cached and "tokens" in cached:
                    idx = {"cards": cached["cards"], "tokens": cached["tokens"]}
            except (OSError, ValueError):
                idx = None
        if idx is None:
            idx = build_index(ROOT) if available() else {"cards": {}, "tokens": {}}
            if available():
                os.makedirs(os.path.dirname(INDEX_PATH), exist_ok=True)
                tmp = INDEX_PATH + ".tmp"
                with open(tmp, "w") as f:
                    json.dump(dict(idx, commit=commit), f)
                os.replace(tmp, INDEX_PATH)
        _INDEX["idx"] = idx
    return _INDEX["idx"]


def read_script(relpath):
    """The text of one script inside the checkout, or None."""
    p = _inside(relpath)
    if p is None or not os.path.isfile(p):
        return None
    with open(p, encoding="utf-8", errors="replace") as f:
        return f.read()


def script_for(card):
    """A card's Forge script by its name, else by its front face ("Murderous Rider // Swift End")."""
    name = (card.get("name") or "").strip().lower()
    cards = index()["cards"]
    rel = cards.get(name)
    if rel is None and " // " in name:
        rel = cards.get(name.split(" // ")[0].strip())
    if rel is None:
        front = (card.get("front_name") or "").strip().lower()
        rel = cards.get(front) if front else None
    return read_script(rel) if rel else None


def token_script(stem):
    rel = index()["tokens"].get(stem)
    return read_script(rel) if rel else None


# ---------------------------------------------------------------------------------------------------- parsing
import collections  # noqa: E402
import re  # noqa: E402

from . import engine, simcards  # noqa: E402
from .simcards import CHOSEN, NONTOKEN  # noqa: E402

Script = collections.namedtuple("Script", "name types pt keywords roots svars")
Sel = collections.namedtuple("Sel", "subject whose other self_ incl_self heads unmapped ignorable")
_ABILITY_START = ("AB$", "SP$", "DB$", "ST$", "Mode$")
_CMP = re.compile(r"^(EQ|GE|GT|LE|LT|NE)(\d+)$")
CMP_WORDS = {"EQ": "exactly", "GE": "or more", "GT": "more than", "LE": "or fewer", "LT": "fewer than", "NE": "not"}


def params(line):
    """{"Key": "value"} from "AB$ Draw | Cost$ T | NumCards$ 2" (the first part names the ability kind)."""
    out = {}
    for part in line.split(" | "):
        part = part.strip()
        if "$" not in part:
            continue
        k, _, v = part.partition("$")
        out[k.strip()] = v.strip()
    return out


def parse(text):
    """One script's fields: the front face only (a split or adventure card's ALTERNATE section is dropped)."""
    name, types, pt, keywords, roots, svars = "", [], None, [], [], {}
    for raw in text.splitlines():
        ln = raw.strip().lstrip("﻿")
        if ln == "ALTERNATE":
            break
        if not ln or ln.startswith("#"):
            continue
        key, _, val = ln.partition(":")
        if key == "Name":
            name = val.strip()
        elif key == "Types":
            types = val.split()
        elif key == "PT":
            pt = val.strip()
        elif key == "K":
            keywords.append(val.strip())
        elif key in ("A", "T", "S", "R"):
            roots.append((key, params(val)))
        elif key == "SVar":
            svname, _, svval = val.partition(":")
            svval = svval.strip()
            svars[svname.strip()] = params(svval) if svval.startswith(_ABILITY_START) else svval
    return Script(name, types, pt, keywords, roots, svars)


# ---------------------------------------------------------------------------------------------------- selectors
_HEAD_WORDS = {"Artifact": "artifact", "Enchantment": "enchantment", "Land": "land", "Planeswalker": "planeswalker",
               "Instant": "instant", "Sorcery": "sorcery", "Equipment": "equipment", "Aura": "aura", "Battle": "battle",
               "Vehicle": "vehicle", "Treasure": "treasure", "Food": "food", "Clue": "clue", "Blood": "blood",
               # land types (a card's subtypes are in Sim.types for every card type)
               "Desert": "desert", "Plains": "plains", "Island": "island", "Swamp": "swamp", "Mountain": "mountain",
               "Forest": "forest", "Gate": "gate", "Saga": "saga"}
_NO_WORD_HEADS = {"Card", "Permanent", "Spell", "Any", "Player", "Opponent", "You", "Creature", "SpellAbility",
                  "Ability", "Emblem"}
_MINE = {"YouCtrl", "YouOwn"}
_THEIRS = {"OppCtrl", "YouDontCtrl", "OppOwn"}
_QUAL_WORDS = {"token": "token", "nonCreature": "noncreature", "nonLand": "nonland", "Legendary": "legendary",
               "Colorless": "colorless", "Multicolor": "multicolored", "MultiColor": "multicolored",
               "White": "white", "Blue": "blue", "Black": "black", "Red": "red", "Green": "green"}
_IGNORABLE = {"attacking"}


def _type_word(cdb, word):
    """The lower-case creature type (or group) a Forge type word names, else None."""
    low = word.lower()
    forms = simcards._type_forms(cdb)
    if low in forms:
        return {forms[low]}
    if low in engine._GROUPS:
        return {t.lower() for t in engine._GROUPS[low]}
    return None


def selector(cdb, text, keep=()):
    """A Forge selector ("Creature.Pirate+Other+YouCtrl", alternatives by comma) as a Sel: the schema's subject
    words, whose (mine / theirs / any), other, self_, incl_self (Card.Self next to other alternatives), the heads,
    the restriction words it could not read (unmapped) and the ones it may ignore (ignorable)."""
    subject, heads, unmapped, ignorable = set(), [], set(), set()
    whose, other, self_, incl_self = None, False, False, False
    alts = [a.strip() for a in (text or "").split(",") if a.strip()]
    # "Artificer,Artifact": an OR the schema can't say (its subject words AND together), so a creature-type
    # alternative next to a card-type one is dropped and named in ignorable (the ability fires on the card type)
    if len(alts) > 1 and cdb is not None:
        kinds = [("type" if _type_word(cdb, a.partition(".")[0]) else "card" if a.partition(".")[0] in _HEAD_WORDS
                  else "") for a in alts]
        if "type" in kinds and "card" in kinds:
            ignorable |= {a.partition(".")[0] for a, k in zip(alts, kinds) if k == "type"}
            alts = [a for a, k in zip(alts, kinds) if k != "type"]
    for alt in alts:
        head, _, rest = alt.partition(".")
        rs = [r for r in rest.split("+") if r] if rest else []
        heads.append(head)
        if head == "Card" and rs in (["Self"], ["StrictlySelf"]):
            if len(alts) > 1:
                incl_self = True
            else:
                self_ = True
            continue
        if head in _HEAD_WORDS:
            subject.add(_HEAD_WORDS[head])
        elif head == "Creature" and "creature" in keep:
            subject.add("creature")
        elif head in _NO_WORD_HEADS:
            pass
        else:
            t = _type_word(cdb, head) if cdb is not None else None
            if t:
                subject |= t
            else:
                unmapped.add(head)
        for r in rs:
            if r in _MINE:
                whose = whose or "mine"
            elif r in _THEIRS:
                whose = whose or "theirs"
            elif r in ("Other", "StrictlyOther"):
                other = True
            elif r in ("Self", "StrictlySelf"):
                self_ = True
            elif r in ("!token", "nonToken"):
                subject.add(NONTOKEN)
            elif r in _QUAL_WORDS:
                subject.add(_QUAL_WORDS[r])
            elif r == "ChosenType":
                subject.add(CHOSEN)
            elif r in _HEAD_WORDS:
                subject.add(_HEAD_WORDS[r])
            elif r == "Creature":
                if "creature" in keep:
                    subject.add("creature")
            elif r in _IGNORABLE:
                ignorable.add(r)
            else:
                t = _type_word(cdb, r) if cdb is not None else None
                if t:
                    subject |= t
                else:
                    unmapped.add(r)
    return Sel(frozenset(subject), whose or "any", other, self_, incl_self, tuple(heads), tuple(sorted(unmapped)),
               tuple(sorted(ignorable)))


# ---------------------------------------------------------------------------------------------------- costs
_PART = re.compile(r"^([A-Za-z]+)<([^/>]*)(?:/([^/>]*))?(?:/([^>]*))?>$")


def cost(text, ci, cdb=None):
    """A Forge Cost$ as the schema's cost dict {tap, generic, pips, x, sac, other, loyalty} plus, when present,
    sac_what (n, subject), ctr (n, kind), energy, life, discard. Anything it can't pay for the pilot is other."""
    c = {"tap": False, "generic": 0, "pips": {}, "x": False, "sac": False, "other": False, "loyalty": None}
    for part in re.findall(r"[^\s<]+<[^>]*>|\S+", text or ""):  # a <...> part keeps its spaces
        if part == "T":
            c["tap"] = True
        elif part.isdigit():
            c["generic"] += int(part)
        elif part == "X":
            c["x"] = True
        elif part == "S":
            c["generic"] += 1
        elif re.fullmatch(r"[WUBRGC]", part):
            c["pips"][part] = c["pips"].get(part, 0) + 1
        elif re.fullmatch(r"[WUBRG]{2}|P[WUBRG]|2/[WUBRG]", part):
            opts = [p for p in part if p in "WUBRG"]
            col = next((p for p in opts if p in (ci or "")), opts[0])
            c["pips"][col] = c["pips"].get(col, 0) + 1
        else:
            m = _PART.match(part)
            kind, n, what = (m.group(1), m.group(2), m.group(3)) if m else (part, "", None)
            num = int(n) if n.isdigit() else None
            if kind == "Sac" and what in ("CARDNAME", "NICKNAME"):
                c["sac"] = True
            elif kind == "Sac" and num:
                sel = selector(cdb, what or "Card")
                if sel.unmapped or sel.self_:
                    c["other"] = True
                else:
                    c["sac_what"] = (num, sel.subject - {NONTOKEN})
            elif kind == "AddCounter" and what == "LOYALTY" and num:
                c["loyalty"] = num
            elif kind == "SubCounter" and num and what and what != "LOYALTY":
                c["ctr"] = (num, what.lower())
            elif kind == "PayEnergy" and num:
                c["energy"] = num
            elif kind == "PayLife" and num:
                c["life"] = num
            elif kind == "Discard" and num and what in ("Card", "Card.YouOwn"):
                c["discard"] = num
            else:
                c["other"] = True
    return c


# ---------------------------------------------------------------------------------------------------- amounts
_STAT_HEADS = {"CardPower": "power", "CardToughness": "toughness"}


def _resolve(script, text):
    """An SVar name's value (strings only, up to three hops), else the text itself."""
    for _ in range(3):
        v = script.svars.get(text)
        if isinstance(v, str):
            text = v
        else:
            break
    return text


def _count_sel(cdb, sel_text):
    """("count", subject) for a selector of what I control, else None (the regex's strictness: no unread words)."""
    sel = selector(cdb, sel_text)
    if sel.whose != "mine" or sel.unmapped or sel.ignorable or sel.self_:
        return None
    return ("count", sel.subject - {NONTOKEN})


def amount(cdb, script, text, x_ok):
    """(amount, exact) for a Forge amount: an int, "x" (Count$xPaid when the cost has X), ("count", subject),
    ("damage",), ("stat", "power"|"toughness", "self"|"it"), ("ctr", kind). Anything else is a floor of 1 with exact
    False, so the caller flags approx and lists the line (spec 7.9)."""
    text = (text or "").strip()
    if re.fullmatch(r"[+-]?\d+", text):
        return int(text), True
    text = _resolve(script, text)
    if re.fullmatch(r"[+-]?\d+", text):
        return int(text), True
    m = re.fullmatch(r"Number\$(\d+)", text)
    if m:
        return int(m.group(1)), True
    if text == "Count$xPaid":
        return ("x", True) if x_ok else (1, False)
    m = re.fullmatch(r"Count\$Valid (.+)", text)
    if m and "/" not in m.group(1):
        c = _count_sel(cdb, m.group(1))
        return (c, True) if c else (1, False)
    if re.fullmatch(r"Count\$ValidHand Card\.YouOwn|Count\$InYourHand", text):
        return ("count", frozenset({"hand"})), True
    if text in ("PlayerCountOpponents$Amount", "Count$OppsAlive", "Count$Opponents"):
        return ("count", frozenset({"opponent"})), True
    if text == "TriggerCount$DamageAmount":
        return ("damage",), True
    m = re.fullmatch(r"Count\$(CardPower|CardToughness)", text)
    if m:
        return ("stat", _STAT_HEADS[m.group(1)], "self"), True
    m = re.fullmatch(r"TriggeredCard(?:LKICopy)?\$(CardPower|CardToughness)", text)
    if m:
        return ("stat", _STAT_HEADS[m.group(1)], "it"), True
    m = re.fullmatch(r"Count\$CardCounters\.(\w+)", text)
    if m:
        return ("ctr", m.group(1).lower()), True
    m = re.fullmatch(r"Count\$ValidGraveyard (.+)", text)
    if m and "/" not in m.group(1):
        sel = selector(cdb, m.group(1), keep={"creature"})
        if sel.whose == "mine" and not sel.unmapped and not sel.ignorable:
            return ("grave", sel.subject - {NONTOKEN}), True
        return 1, False
    return 1, False


# ---------------------------------------------------------------------------------------------------- conditions
_UNEVALUABLE_FLAGS = ("Metalcraft", "Hellbent", "Activation", "Descend", "Corrupted",
                      "Lifelink", "Bloodthirst", "Morbid", "Monstrous", "Renowned", "ValidSA", "TargetsValid")


def _cmp(text):
    m = _CMP.match((text or "GE1").strip())
    return (m.group(1), int(m.group(2))) if m else None


def _svar_cond(cdb, value, cmp, n):
    """A condition tuple for a Count$ value compared with n, or None when the engine can't evaluate it."""
    m = re.fullmatch(r"Count\$Valid (.+)", value)
    if m and "/" not in m.group(1):
        c = _count_sel(cdb, m.group(1))
        return ("count", c[1], cmp, n) if c else None
    if re.fullmatch(r"Count\$ValidHand Card\.YouOwn|Count\$InYourHand", value):
        return ("hand", cmp, n)
    if value == "Count$YourLifeTotal":
        return ("life", cmp, n)
    m = re.fullmatch(r"Count\$ThisTurnCast_(.+)", value)
    if m:
        sel = selector(cdb, m.group(1), keep={"creature"})
        if sel.unmapped or sel.ignorable:
            return None
        return ("cast", sel.subject - {NONTOKEN}, cmp, n)
    m = re.fullmatch(r"Count\$ThisTurnEntered_Battlefield_(.+)", value)
    if m:
        sel = selector(cdb, m.group(1))
        if sel.unmapped or sel.ignorable or sel.whose != "mine":
            return None
        return ("entered", sel.subject - {NONTOKEN}, cmp, n) + (("other",) if sel.other else ())
    if value in ("PlayerCountRegisteredOpponents$HighestLifeLostThisTurn",
                 "PlayerCountDefinedRegistered$HighestLifeLostThisTurn", "Count$LifeOppsLostThisTurn"):
        return ("opp_lost", cmp, n)
    if value == "Count$LifeYouGainedThisTurn":
        return ("gained", cmp, n)
    m = re.fullmatch(r"Count\$CardCounters\.(\w+)", value)
    if m:
        return ("ctr", m.group(1).lower(), cmp, n)
    if value == "Count$CardPower":
        return ("power", cmp, n)
    m = re.fullmatch(r"Count\$ValidGraveyard (.+)", value)
    if m and "/" not in m.group(1):
        sel = selector(cdb, m.group(1), keep={"creature"})
        if sel.whose == "mine" and not sel.unmapped and not sel.ignorable:
            return ("grave", sel.subject - {NONTOKEN}, cmp, n)
        return None
    m = re.fullmatch(r"Triggered(?:SpellAbility|Card)(?:LKICopy)?\$(CardPower|CardToughness)", value)
    if m:
        return ("stat_it", _STAT_HEADS[m.group(1)], cmp, n)
    return None


def _present_cond(cdb, sel_text, cmp, n, on_self):
    """IsPresent / ConditionPresent as a condition: a count of what I control, or a check on this card."""
    if on_self:
        m = re.fullmatch(r"(?:Creature|Card)\.powerGE(\d+)", sel_text or "")
        if m:
            return ("power", "GE", int(m.group(1)))
        m = re.fullmatch(r"Card\.counters_GE(\d+)_(\w+)", sel_text or "")
        if m:
            return ("ctr", m.group(2).lower(), "GE", int(m.group(1)))
        return None
    c = _count_sel(cdb, sel_text)
    return ("count", c[1], cmp, n) if c else None


def condition(cdb, script, p, prefix=""):
    """(cond, evaluable, text) for the restriction or condition fields of a trigger, static or effect (spec 7.8).
    prefix "" reads CheckSVar / SVarCompare, IsPresent / PresentCompare, Condition$ PlayerTurn and
    ActivatorThisTurnCast; "Condition" reads ConditionCheckSVar / ConditionSVarCompare and ConditionDefined /
    ConditionPresent / ConditionCompare. No condition: (None, True, ""); an unevaluable one: (None, False, words)."""
    conds, texts, ok = [], [], True
    for flag in _UNEVALUABLE_FLAGS:
        if flag in p and flag != "Activation":
            texts.append(flag)
            ok = False
        elif flag == "Activation" and "Activation" in p:
            texts.append(p["Activation"])
            ok = False
    sv = p.get(prefix + "CheckSVar")
    if sv:
        cmp = _cmp(p.get(prefix + "SVarCompare"))
        value = _resolve(script, sv)
        c = _svar_cond(cdb, value, *cmp) if cmp else None
        texts.append(value if value != sv else sv)
        if c:
            conds.append(c)
        else:
            ok = False
    present_key = "IsPresent" if not prefix else prefix + "Present"
    if present_key in p:
        cmp = _cmp(p.get("PresentCompare" if not prefix else prefix + "Compare"))
        on_self = p.get(prefix + "Defined", "") in ("Self", "Card.Self") if prefix else "Self" in p[present_key]
        c = _present_cond(cdb, p[present_key], *(cmp or ("GE", 1)), on_self=on_self) if cmp else None
        texts.append(p[present_key])
        if c:
            conds.append(c)
        else:
            ok = False
    if not prefix:
        if p.get("Threshold") == "True":
            conds.append(("grave", frozenset(), "GE", 7))
            texts.append("Threshold")
        if p.get("Delirium") == "True":
            conds.append(("grave_types", "GE", 4))
            texts.append("Delirium")
        if p.get("Condition") == "PlayerTurn":
            conds.append(("my_turn",))
            texts.append("PlayerTurn")
        elif p.get("Condition"):
            texts.append(p["Condition"])
            ok = False
        if "ActivatorThisTurnCast" in p:
            cmp = _cmp(p["ActivatorThisTurnCast"])
            texts.append("ActivatorThisTurnCast " + p["ActivatorThisTurnCast"])
            if cmp:
                conds.append(("cast", frozenset(), cmp[0], cmp[1]))
            else:
                ok = False
        if p.get("AffectedDefined") == "Self" and "Affected" in p:
            m = re.fullmatch(r"Card\.counters_GE(\d+)_(\w+)", p["Affected"])
            if m:
                conds.append(("ctr", m.group(2).lower(), "GE", int(m.group(1))))
                texts.append(p["Affected"])
    if not ok:
        return None, False, " ".join(texts)
    if not conds:
        return None, True, ""
    cond = conds[0] if len(conds) == 1 else ("all",) + tuple(conds)
    return cond, True, " ".join(texts)


# ---------------------------------------------------------------------------------------------------- units
Unit = collections.namedtuple("Unit", "abilities noops complete description kind notes choices")
_PLAYER_HEADS = {"Player", "Opponent"}
_ONE_PLAYER = {"TargetedController", "TriggeredCardController", "TriggeredTarget", "TriggeredPlayer",
               "TriggeredDefendingPlayer", "TargetedPlayer", "Targeted", "TriggeredSourceController",
               "RememberedController", "TriggeredCardOwner"}
_IT = ("TriggeredCard", "TriggeredAttacker", "TriggeredSource", "TriggeredNewCard")
KW_BITS = {"Flying": simcards.FLYING, "Menace": simcards.MENACE, "Trample": simcards.TRAMPLE, "Haste": simcards.HASTE,
           "Deathtouch": simcards.DEATHTOUCH, "Lifelink": simcards.LIFELINK, "Double Strike": simcards.DOUBLE_STRIKE,
           "First Strike": simcards.FIRST_STRIKE, "Vigilance": simcards.VIGILANCE, "Defender": simcards.DEFENDER,
           "Reach": simcards.REACH, "Hexproof": simcards.HEXPROOF, "Shroud": simcards.HEXPROOF,
           "Indestructible": simcards.INDESTRUCTIBLE, "Infect": simcards.INFECT, "Shadow": simcards.UNBLOCKABLE,
           "Horsemanship": simcards.UNBLOCKABLE, "Fear": simcards.MENACE, "Intimidate": simcards.MENACE,
           "Skulk": simcards.MENACE, "Unblockable": simcards.UNBLOCKABLE}
_SHIELD = simcards.HEXPROOF | simcards.INDESTRUCTIBLE
_NOOP_WORDS = {"Scry": ("scry", "ScryNum"), "Surveil": ("surveil", "Amount"), "Shuffle": ("shuffle", None),
               "Reveal": ("reveal", None), "RevealHand": ("look at a hand", None), "PeekAndReveal": ("look at the top card", None),
               "RearrangeTopOfLibrary": ("rearrange the top of the library", None), "ChooseType": ("choose a type", None),
               "ChooseColor": ("choose a color", None), "ChooseGeneric": ("make a choice", None),
               "ChooseNumber": ("choose a number", None)}
_SILENT_NOOPS = {"Cleanup", "StoreSVar", "ChangeZoneResolve", "ChangeZoneResolveAll", "BlankLine"}
_UPKEEP = {"Upkeep", "Main1", "BeginMain1", "Main 1"}
_END = {"End of Turn", "End Of Turn", "EndOfTurn", "EOT", "End of turn"}
_LAND_HEADS = {"Land", "Plains", "Island", "Swamp", "Mountain", "Forest"}
_UNTIL = {"UntilTheEndOfYourNextTurn": "next_turn", "UntilYourNextEndStep": "next_turn", "UntilYourNextTurn": "next_turn",
          "Permanent": "ever", "UntilEndOfYourNextTurn": "next_turn"}
_MAX_DEPTH = 12


class _Ctx:
    def __init__(self, cdb, card, script, info):
        self.cdb, self.card, self.script, self.info = cdb, card, script, info
        self.ci = info.get("color_identity") or ""
        self.perm = not ({"Instant", "Sorcery"} & set(script.types))
        self.x_card = "{X}" in (card.get("mana_cost") or "")


def _new_state(extra):
    return {"abilities": [], "noops": [], "ok": True, "notes": [], "descs": [], "depth": 0, "remembered": None,
            "prev": None, "extra": extra, "impulse": False}


def _add(st, whens, subject, effect, amount, ex, exact=True):
    for w in whens:
        e = dict(st["extra"], **ex)
        e["by"] = "forge"
        if not exact:
            e["approx"] = True
        st["abilities"].append(simcards.Ability(w, subject, effect, amount, e))
    if not exact:
        st["ok"] = False


def _unread(st, why):
    st["ok"] = False
    st["notes"].append("unread: " + why)


def _noop(st, words):
    if words:
        st["noops"].append(words)


def _amt(ctx, node, key, default, x_ok):
    return amount(ctx.cdb, ctx.script, node.get(key, str(default)), x_ok)


def _heads(text):
    return {t.strip().split(".")[0] for t in (text or "").split(",") if t.strip()}


def _players(node, default):
    """Who a player effect hits: "self" / "one" / "each" / "all" / None (a card target, or a player it can't name)."""
    tg = node.get("ValidTgts")
    if tg:
        return "one" if _heads(tg) <= _PLAYER_HEADS else None
    d = node.get("Defined", default)
    if d is None:
        return None
    if d == "You":
        return "self"
    if d.split(".")[0] == "Opponent" or d.startswith("Player.Opponent"):
        return "each"
    if d == "Player":
        return "all"
    if d in _ONE_PLAYER:
        return "one"
    return None


def _scope(ctx, node, st, default="Self"):
    """(scope, sel) for a card effect: "self" / "it" / "target" / ("team", sel) / None."""
    tg = node.get("ValidTgts")
    if tg:
        return "target", selector(ctx.cdb, tg)
    d = node.get("Defined", default)
    if d in ("Self", "Card.Self"):
        return "self", None
    if d.startswith(_IT):
        return "it", None
    if d == "Remembered":
        return st["remembered"], None  # None after a step the engine didn't read: nothing is remembered
    if d in ("Targeted", "ParentTarget") or d.startswith("Targeted."):
        return "target", None
    if d.startswith("Valid "):
        sel = selector(ctx.cdb, d[6:])
        return ("team", sel), sel
    return None, None


def _kw(text, st):
    bits = 0
    for w in (text or "").split(" & "):
        w = w.strip()
        if not w:
            continue
        if w in KW_BITS:
            bits |= KW_BITS[w]
        else:
            _unread(st, "keyword " + w)
    return bits


def _colors(ctx, produced):
    """(colors, shards) of a Produced$: "B G" is one of each (a Signet: two mana), "Combo B G" one of either,
    "Any" / "Combo ColorIdentity" one of any color in the identity."""
    words = (produced or "").split()
    combo = "Combo" in words
    words = [w for w in words if w != "Combo"]
    if not words or "Any" in words or "ColorIdentity" in words:
        return frozenset(ctx.ci or "C"), 1
    cols = frozenset(w for w in words if w in "WUBRGC" and len(w) == 1)
    return (cols or frozenset(ctx.ci or "C")), (1 if combo else max(1, len(words)))


# ---------------------------------------------------------------------------------------------------- effects
def _effect(ctx, api, node, whens, subject, st, x_ok):
    cdb, script = ctx.cdb, ctx.script
    if api in _SILENT_NOOPS:
        return
    if api in _NOOP_WORDS:
        word, key = _NOOP_WORDS[api]
        n = node.get(key) if key else None
        _noop(st, word + (" " + n if n else ""))
        return
    if api == "Draw":
        who = _players(node, "You")
        if _heads(node.get("ValidTgts", "")) == {"Player"}:
            who = "self"  # "target player draws": the caster targets themself
        n, exact = _amt(ctx, node, "NumCards", 1, x_ok)
        defined = node.get("Defined", "")
        if defined == "TargetedAndYou" or (" & " in defined and "You" in defined.split(" & ")):
            # "you and target opponent each draw": both (FORGE_VERSION 3; the pilot's Secret Rendezvous)
            _add(st, whens, subject, "draw", n, {}, exact)
            _add(st, whens, subject, "draw", n, {"who": "opponent"}, exact)
            st["prev"] = None
            return
        if who == "self":
            _add(st, whens, subject, "draw", n, {}, exact)
        elif who in ("one", "each"):
            _add(st, whens, subject, "draw", n, {"who": "opponent"} if who == "one" else {"who": "opponent", "each": True}, exact)
        elif who == "all":
            _add(st, whens, subject, "draw", n, {"who": "all"}, exact)
        else:
            _unread(st, "Draw for " + str(node.get("Defined")))
        st["prev"] = "draw" if who == "self" else None
        return
    if api == "Discard":
        who = _players(node, "You")
        n, exact = _amt(ctx, node, "NumCards", 1, x_ok)
        if node.get("Mode") == "Hand":
            _unread(st, "Discard hand")
        elif who == "self" and st["prev"] == "draw" and st["abilities"] and st["abilities"][-1].effect == "draw":
            a = st["abilities"][-1]
            st["abilities"][-1] = a._replace(extra=dict(a.extra, discard=n))
            if not exact:
                st["ok"] = False
        elif who == "self":
            _add(st, whens, subject, "discard", n, {}, exact)
        elif who in ("one", "each"):
            _add(st, whens, subject, "discard", n, {"who": who}, exact)
        else:
            _unread(st, "Discard for " + str(node.get("Defined")))
        st["prev"] = None
        return
    st["prev"] = None
    if api == "Mill":
        who = _players(node, "You")
        n, exact = _amt(ctx, node, "NumCards", 1, x_ok)
        if who is None:
            _unread(st, "Mill for " + str(node.get("Defined")))
        else:
            _add(st, whens, subject, "mill", n, {"who": who}, exact)
        return
    if api == "DealDamage":
        n, exact = _amt(ctx, node, "NumDmg", 1, x_ok)
        tg = node.get("ValidTgts")
        if tg:
            heads = _heads(tg)
            if "Any" in heads or "DividedAsYouChoose" in node:
                _add(st, whens, subject, "burn", n, {"creature": True}, exact)
            elif heads <= _PLAYER_HEADS | {"Planeswalker", "Battle"}:
                _add(st, whens, subject, "drain", n, {"who": "one"}, exact)
            elif heads & {"Creature", "Permanent"} or selector(cdb, tg).subject - {NONTOKEN}:
                _add(st, whens, subject, "removal", 1, {"dmg": n}, exact)
            else:
                _unread(st, "DealDamage to " + tg)
            return
        who = _players(node, None)
        if who in ("each", "one"):
            _add(st, whens, subject, "drain", n, {"who": who}, exact)
        else:
            _unread(st, "DealDamage to " + str(node.get("Defined")))
        return
    if api == "DamageAll":
        n, exact = _amt(ctx, node, "NumDmg", 1, x_ok)
        done = False
        vp = node.get("ValidPlayers")
        if vp:
            if _heads(vp) <= {"Opponent"} or vp.startswith("Player.Opponent"):
                _add(st, whens, subject, "drain", n, {"who": "each"}, exact)
                done = True
            else:
                _unread(st, "DamageAll players " + vp)
        vc = node.get("ValidCards")
        if vc:
            sel = selector(cdb, vc)
            if _heads(vc) & {"Creature", "Permanent"}:
                _add(st, whens, subject, "wipe", 1, {"one_sided": sel.whose == "theirs", "dmg": n}, exact)
                done = True
            else:
                _unread(st, "DamageAll cards " + vc)
        if not done and not vp and not vc:
            _unread(st, "DamageAll")
        return
    if api == "LoseLife":
        n, exact = _amt(ctx, node, "LifeAmount", 1, x_ok)
        who = _players(node, "You")
        if who == "self":
            _add(st, whens, subject, "lose", n, {}, exact)
        elif who in ("each", "one"):
            _add(st, whens, subject, "drain", n, {"who": who}, exact)
        elif who == "all":
            _add(st, whens, subject, "drain", n, {"who": "each"}, exact)
            _add(st, whens, subject, "lose", n, {}, exact)
        else:
            _unread(st, "LoseLife for " + str(node.get("Defined")))
        return
    if api == "GainLife":
        n, exact = _amt(ctx, node, "LifeAmount", 1, x_ok)
        if _players(node, "You") == "self":
            _add(st, whens, subject, "gain", n, {}, exact)
        else:
            _noop(st, "an opponent's life gain")
        return
    if api == "Mana":
        if "RestrictValid" in node:
            _unread(st, "Mana with a spending restriction")
            return
        cols, shards = _colors(ctx, node.get("Produced"))
        n, exact = _amt(ctx, node, "Amount", shards, x_ok)
        _add(st, whens, subject, "mana", n, {"colors": cols}, exact)
        return
    if api == "Token":
        _token(ctx, node, whens, subject, st, x_ok)
        return
    if api == "Investigate":
        n, exact = _amt(ctx, node, "Amount" if "Amount" in node else "Num", 1, x_ok)
        _add(st, whens, subject, "draw", n, {"clue": True}, exact)
        return
    if api == "Amass":
        n, exact = _amt(ctx, node, "Num", 1, x_ok)
        _add(st, whens, subject, "tokens", 1, {"p": n, "t": n, "kw": 0, "types": frozenset({"army"}), "tapped": False,
                                               "attacking": False, "amass": True}, exact)
        return
    if api in ("PutCounter", "PutCounterAll"):
        _counter(ctx, api, node, whens, subject, st, x_ok)
        return
    if api in ("Pump", "PumpAll"):
        _pump(ctx, api, node, whens, subject, st, x_ok)
        return
    if api == "Destroy":
        tg = node.get("ValidTgts")
        if not tg:
            _unread(st, "Destroy " + str(node.get("Defined")))
            return
        sel, heads = selector(cdb, tg), _heads(tg)
        if sel.whose == "mine" or not (heads & {"Creature", "Permanent"} or sel.subject - {NONTOKEN} - set(_HEAD_WORDS.values())):
            _unread(st, "Destroy " + tg)
            return
        _add(st, whens, subject, "removal", 1, {"dmg": None, "any": "Permanent" in heads or bool(heads & set(_HEAD_WORDS))})
        return
    if api == "DestroyAll":
        vc = node.get("ValidCards", "")
        sel, heads = selector(cdb, vc), _heads(vc)
        if heads & {"Creature", "Permanent"}:
            _add(st, whens, subject, "wipe", 1, {"one_sided": sel.whose == "theirs", "dmg": None})
        else:
            _unread(st, "DestroyAll " + vc)
        return
    if api == "ChangeZone":
        _zone(ctx, node, whens, subject, st, x_ok)
        return
    if api == "ChangeZoneAll":
        ct = node.get("ChangeType", "")
        sel, heads = selector(cdb, ct), _heads(ct)
        if node.get("Origin") == "Battlefield" and node.get("Destination") in ("Exile", "Hand", "Library", "Graveyard") \
                and heads & {"Creature", "Permanent"}:
            _add(st, whens, subject, "wipe", 1, {"one_sided": sel.whose == "theirs", "dmg": None})
        else:
            _unread(st, "ChangeZoneAll %s -> %s %s" % (node.get("Origin"), node.get("Destination"), ct))
        return
    if api == "Sacrifice":
        sv = node.get("SacValid", "Card.Self")
        who = _players(node, "You")
        if who in ("each", "one") and _heads(sv) & {"Creature", "Permanent"}:
            _add(st, whens, subject, "removal", 1, {"dmg": None, "edict": True})
        else:
            _unread(st, "Sacrifice " + sv)
        return
    if api == "Counter":
        if node.get("TargetType", "Spell") != "Spell":
            _unread(st, "Counter an ability")
            return
        tg = node.get("ValidTgts", "Card")
        only = "noncreature" if "nonCreature" in tg else "creature" if _heads(tg) == {"Creature"} else None
        _add(st, whens, subject, "counter", 1, {"only": only})
        return
    if api == "Dig":
        _dig(ctx, node, whens, subject, st, x_ok)
        return
    if api == "Effect":
        _effect_card(ctx, node, whens, subject, st)
        return
    if api == "BecomeMonarch":
        _add(st, ("end",), frozenset(), "draw", 1, {"monarch": True})
        return
    if api == "Poison":
        n, exact = _amt(ctx, node, "Num", 1, x_ok)
        who = _players(node, None)
        if who == "one":
            _add(st, whens, subject, "poison", n, {}, exact)
        elif who == "each":
            _add(st, whens, subject, "poison", n, {"who": "each"}, exact)
        else:
            _unread(st, "Poison for " + str(node.get("Defined")))
        return
    if api == "Tap":
        tg = node.get("ValidTgts", "")
        sel = selector(cdb, tg)
        if _heads(tg) & {"Creature", "Permanent"} and sel.whose != "mine":
            n = node.get("TargetMax", "1")
            _add(st, whens, subject, "tap", int(n) if n.isdigit() else 1, {})
        else:
            _unread(st, "Tap " + tg)
        return
    if api == "Fight":
        _add(st, whens, subject, "removal", 1, {"dmg": None, "fight": True})
        return
    if api == "Attach":
        if "SP" in node:
            return  # an aura attaching as it resolves: the engine does that itself
        _unread(st, "Attach")
        return
    if api == "ImmediateTrigger":
        c = cost(node.get("Cost", ""), ctx.ci, cdb) if node.get("Cost") else None
        ex = dict(st["extra"])
        if c:
            if c["other"] or c["sac"]:
                _unread(st, "a trigger cost it can't pay: " + node.get("Cost", ""))
                return
            ex["cost"] = c
        nxt = script.svars.get(node.get("Execute", ""))
        if not isinstance(nxt, dict):
            _unread(st, "ImmediateTrigger without its ability")
            return
        if node.get("TriggerDescription"):
            st["descs"].append(node["TriggerDescription"])
        old = st["extra"]
        st["extra"] = ex
        _walk(ctx, nxt, whens, subject, st, x_ok or bool(c and c["x"]))
        st["extra"] = old
        return
    _unread(st, api or "an ability with no ApiType")


def _token(ctx, node, whens, subject, st, x_ok):
    if "AttachedTo" in node:
        _unread(st, "Token attached to something")
        return
    owner = node.get("TokenOwner", "You")
    owner_kind = "self" if owner == "You" else "target" if owner in _ONE_PLAYER | {"Opponent"} else None
    if owner_kind is None:
        _unread(st, "Token for " + owner)
        return
    n, exact = _amt(ctx, node, "TokenAmount", 1, x_ok)
    for stem in (node.get("TokenScript") or "").split(","):
        stem = stem.strip()
        text = token_script(stem) if stem else None
        if not text:
            _unread(st, "token " + (stem or "?"))
            continue
        tok = parse(text)
        types = set(tok.types)
        if "Creature" in types:
            p, t = (tok.pt or "0/0").split("/")
            pa, p_ok = _amt(ctx, node, "TokenPower", p if p.lstrip("-").isdigit() else "1", x_ok)
            ta, t_ok = _amt(ctx, node, "TokenToughness", t if t.lstrip("-").isdigit() else "1", x_ok)
            kw = 0
            for k in tok.keywords:
                kw |= KW_BITS.get(k.split(":")[0], 0)
            ctypes = frozenset(w.lower() for w in tok.types if w not in ("Creature", "Artifact", "Enchantment",
                                                                           "Legendary", "Token", "Snow"))
            ex = {"p": pa, "t": ta, "kw": kw, "types": ctypes, "tapped": node.get("TokenTapped") == "True",
                  "attacking": node.get("TokenAttacking") == "True"}
            if owner_kind == "target":
                ex["owner"] = "target"
            _add(st, whens, subject, "tokens", n, ex, exact and p_ok and t_ok)
            if node.get("RememberTokens") == "True":
                st["remembered"] = "token"
            continue
        if owner_kind == "target":
            _unread(st, "an opponent's " + stem)
            continue
        if types & {"Treasure", "Gold"}:
            _add(st, whens, subject, "treasure", n, {}, exact)
        elif "Food" in types:
            _add(st, whens, subject, "food", n, {}, exact)
        elif "Clue" in types:
            _add(st, whens, subject, "draw", n, {"clue": True}, exact)
        elif "Blood" in types:
            _add(st, whens, subject, "blood", n, {}, exact)
        else:
            _unread(st, "token " + stem)


def _counter(ctx, api, node, whens, subject, st, x_ok):
    kind = (node.get("CounterType") or "P1P1").lower()
    n, exact = _amt(ctx, node, "CounterNum", 1, x_ok)
    if api == "PutCounterAll":
        sel = selector(ctx.cdb, node.get("ValidCards", ""))
        if sel.whose != "mine" or sel.unmapped or kind != "p1p1":
            _unread(st, "PutCounterAll " + node.get("ValidCards", ""))
            return
        _add(st, whens, subject, "counters", n, {"scope": "team", "subject": sel.subject - {NONTOKEN}, "kind": kind}, exact)
        return
    if node.get("Defined") == "You":
        if kind == "energy":
            _add(st, whens, subject, "energy", n, {}, exact)
        else:
            _unread(st, "a player's " + kind + " counters")
        return
    if kind == "m1m1":
        scope, sel = _scope(ctx, node, st)
        if scope == "target":
            _add(st, whens, subject, "removal", 1, {"dmg": n}, exact)
        else:
            _unread(st, "-1/-1 counters on " + str(node.get("Defined")))
        return
    if st["remembered"] == "token" and node.get("Defined") == "Remembered" and kind == "p1p1":
        for i in range(len(st["abilities"]) - 1, -1, -1):
            a = st["abilities"][i]
            if a.effect == "tokens":
                st["abilities"][i] = a._replace(extra=dict(a.extra, ctr=n))
                break
        if not exact:
            st["ok"] = False
        return
    for part in (node.get("Defined") or "Self").split(" & "):
        scope, sel = _scope(ctx, dict(node, Defined=part.strip()) if "ValidTgts" not in node else node, st)
        if scope is None:
            _unread(st, "counters on " + part)
            continue
        ex = {"scope": scope if not isinstance(scope, tuple) else "team", "kind": kind}
        if isinstance(scope, tuple):
            ex["subject"] = scope[1].subject - {NONTOKEN}
        elif scope == "target" and sel is not None and sel.unmapped:
            ex["cond"] = True
            ex["cond_text"] = " ".join(sel.unmapped)
            st["ok"] = False
        _add(st, whens, subject, "counters", n, ex, exact)
        if "ValidTgts" in node:
            break


def _pump(ctx, api, node, whens, subject, st, x_ok):
    att, a_ok = _amt(ctx, node, "NumAtt", 0, x_ok)
    deff, d_ok = _amt(ctx, node, "NumDef", 0, x_ok)
    exact = a_ok and d_ok
    if node.get("Duration") == "Permanent" or "PumpZone" in node:
        _unread(st, api + " with a duration the engine lacks")
        return
    if api == "PumpAll":
        sel = selector(ctx.cdb, node.get("ValidCards", ""))
        if sel.whose == "mine" and not sel.unmapped:
            scope, other = sel.subject - {NONTOKEN}, sel.other
        elif sel.whose == "theirs" and isinstance(deff, int) and deff < 0:
            _add(st, whens, subject, "wipe", 1, {"one_sided": True, "dmg": -deff}, exact)
            return
        else:
            _unread(st, "PumpAll " + node.get("ValidCards", ""))
            return
    else:
        scope, sel = _scope(ctx, node, st)
        other = False
        if scope is None:
            _unread(st, "Pump on " + str(node.get("Defined")))
            return
        if isinstance(scope, tuple):
            scope, other = scope[1].subject - {NONTOKEN}, scope[1].other
        negative = (isinstance(att, int) and att < 0) or (isinstance(deff, int) and deff < 0) or node.get("IsCurse") == "True"
        if negative:
            if scope == "target" and isinstance(deff, int) and deff < 0:
                _add(st, whens, subject, "removal", 1, {"dmg": -deff}, exact)
            else:
                _unread(st, "a negative pump on " + str(scope))
            return
    bits = _kw(node.get("KW"), st)
    if att or deff:
        _add(st, whens, subject, "pump", att, {"t": deff, "scope": scope, "other": other}, exact)
    if bits & _SHIELD and not bits & ~_SHIELD and not (att or deff):
        _add(st, whens, subject, "protect", 1, {"team": isinstance(scope, frozenset)})
        return
    bits &= ~_SHIELD
    if bits:
        _add(st, whens, subject, "grant", bits, {"scope": scope, "eot": True, "other": other})


def _zone(ctx, node, whens, subject, st, x_ok):
    origin, dest = node.get("Origin", "Any"), node.get("Destination", "Any")
    tg = node.get("ValidTgts")
    if "Defined" in node and node["Defined"] in ("Self", "Card.Self"):
        _unread(st, "ChangeZone of itself")
        return
    if origin == "Battlefield" and tg:
        sel, heads = selector(ctx.cdb, tg), _heads(tg)
        if sel.whose == "mine" or not (heads & {"Creature", "Permanent"} or sel.subject - {NONTOKEN} - set(_HEAD_WORDS.values())):
            _unread(st, "ChangeZone %s from the battlefield" % tg)
            return
        ex = {"dmg": None, "any": "Permanent" in heads or bool(heads & set(_HEAD_WORDS))}
        if dest == "Hand":
            ex["bounce"] = True
        elif dest not in ("Exile", "Library", "Graveyard"):
            _unread(st, "ChangeZone to " + dest)
            return
        _add(st, whens, subject, "removal", 1, ex)
        return
    ct = node.get("ChangeType", "")
    heads = _heads(ct)
    land = bool(heads) and heads <= _LAND_HEADS
    n, exact = _amt(ctx, node, "ChangeNum", 1, x_ok)
    if origin == "Graveyard":
        if dest == "Exile":
            _noop(st, "graveyard exile")
            return
        if dest not in ("Battlefield", "Hand"):
            _unread(st, "ChangeZone Graveyard -> " + dest)
            return
        what = tg or ct
        caps = {}
        for key, rx in (("max_power", r"\+?powerLE(\d+)"), ("max_cmc", r"\+?cmcLE(\d+)")):
            m = re.search(rx, what)
            if m:
                caps[key] = int(m.group(1))
                what = what.replace(m.group(0), "")
        if node.get("Defined", "").startswith("TriggeredCard"):
            what = ""  # the card the trigger is about: the best fit of its kind comes back
        sel = selector(ctx.cdb, what or "Card", keep={"creature"})
        if sel.unmapped or sel.self_:
            _unread(st, "ChangeZone from the graveyard: " + (what or node.get("Defined", "")))
            return
        if dest == "Hand" and sel.whose != "mine":
            _unread(st, "a return to hand from another graveyard")
            return
        ex = {"what": sel.subject - {NONTOKEN}, "to": "battlefield" if dest == "Battlefield" else "hand",
              "tapped": node.get("Tapped") == "True", "any_grave": sel.whose != "mine"}
        ex.update(caps)
        _add(st, whens, subject, "return", n, ex, exact)
        if node.get("RememberChanged") == "True":
            st["remembered"] = "returned"  # "it gains haste": the card the return just brought back
        return
    if origin == "Library" and dest == "Library" and land:
        return  # the search step of a Cultivate chain: the sub-abilities say where the lands go
    if origin == "Library" and dest == "Battlefield" and land:
        _add(st, whens, subject, "land", n, {"hand": 0}, exact)
        return
    if origin == "Library" and dest == "Hand" and land:
        prev = st["abilities"][-1] if st["abilities"] else None
        if prev is not None and prev.effect == "land" and not prev.extra.get("from_hand") and isinstance(n, int):
            st["abilities"][-1] = prev._replace(extra=dict(prev.extra, hand=prev.extra.get("hand", 0) + n))
        else:
            _add(st, whens, subject, "land", 0, {"hand": n if isinstance(n, int) else 1}, exact)
        return
    if origin == "Hand" and dest == "Battlefield" and land:
        _add(st, whens, subject, "land", 1, {"from_hand": True})
        return
    _unread(st, "ChangeZone %s -> %s %s" % (origin, dest, ct or tg or node.get("Defined", "")))


def _dig(ctx, node, whens, subject, st, x_ok):
    if _players(node, "You") != "self" or node.get("SourceZone", "Library") != "Library":
        _unread(st, "Dig in another library")
        return
    dig_n = node.get("DigNum", "1")
    k = node.get("ChangeNum", "1")
    if k in ("All", "Any"):
        k = dig_n
    n, exact = amount(ctx.cdb, ctx.script, k, x_ok)
    dest = node.get("DestinationZone", "Hand")
    if dest == "Hand":
        _add(st, whens, subject, "draw", n, {"impulse": True}, exact)
        return
    if dest == "Exile":
        until = _may_play(ctx, node)
        if until:
            st["impulse"] = True
            _add(st, whens, subject, "draw", n, {"impulse": True, "until": until}, exact)
        else:
            _add(st, whens, subject, "mill", n, {"who": "self"}, exact)
        return
    if dest in ("Graveyard", "Library"):
        _noop(st, "look at the top %s card(s)" % dig_n)
        return
    _unread(st, "Dig to " + dest)


def _may_play(ctx, node):
    """The impulse template: the Dig's next node is an Effect whose static has MayPlay; its duration word."""
    nxt = ctx.script.svars.get(node.get("SubAbility", ""))
    if not isinstance(nxt, dict) or (nxt.get("DB") or nxt.get("AB")) != "Effect":
        return None
    for name in (nxt.get("StaticAbilities") or "").split(","):
        sa = ctx.script.svars.get(name.strip())
        if isinstance(sa, dict) and sa.get("MayPlay") == "True":
            return _UNTIL.get(nxt.get("Duration", ""), "turn")
    return None


def _effect_card(ctx, node, whens, subject, st):
    if st["impulse"]:
        st["impulse"] = False
        return
    for name in (node.get("StaticAbilities") or "").split(","):
        sa = ctx.script.svars.get(name.strip())
        if not isinstance(sa, dict):
            _unread(st, "Effect without its static")
            continue
        mode = sa.get("Mode")
        if mode == "Continuous" and sa.get("Affected") == "You" and "AdjustLandPlays" in sa:
            n = sa["AdjustLandPlays"]
            _add(st, whens, subject, "land", int(n) if n.isdigit() else 1, {"extra_drop": True})
        elif mode == "CantBlockBy" and sa.get("ValidAttacker") == "Card.IsRemembered" and "ValidBlocker" not in sa \
                and node.get("RememberObjects") == "Targeted":
            _add(st, whens, subject, "grant", simcards.UNBLOCKABLE, {"scope": "target", "eot": True, "other": False})
        else:
            _unread(st, "Effect " + str(mode))
    if not node.get("StaticAbilities"):
        _unread(st, "Effect with nothing the engine plays")


def _walk(ctx, node, whens, subject, st, x_ok):
    """Follow a chain of sub-abilities from node, adding what each maps to."""
    seen = set()
    while isinstance(node, dict) and st["depth"] < _MAX_DEPTH and id(node) not in seen:
        seen.add(id(node))
        st["depth"] += 1
        api = node.get("DB") or node.get("AB") or node.get("SP") or node.get("ST")
        if node.get("SpellDescription"):
            st["descs"].append(node["SpellDescription"])
        old = st["extra"]
        ex = dict(old)
        cond, ok, text = condition(ctx.cdb, ctx.script, node, "Condition")
        if cond:
            ex["if"] = _and(old.get("if"), cond)
        if not ok:
            ex["cond"], ex["cond_text"] = True, text
            st["ok"] = False
        st["extra"] = ex
        if api == "Charm":
            _charm(ctx, node, whens, subject, st, x_ok)
        else:
            _effect(ctx, api, node, whens, subject, st, x_ok)
        st["extra"] = old
        nxt = node.get("SubAbility")
        if not nxt:
            break
        node = ctx.script.svars.get(nxt)
        if node is None:
            _unread(st, "a missing sub-ability " + nxt)


def _and(a, b):
    if a is None:
        return b
    if b is None:
        return a
    parts = (a[1:] if a[0] == "all" else (a,)) + (b[1:] if b[0] == "all" else (b,))
    return ("all",) + tuple(parts)


def _charm(ctx, node, whens, subject, st, x_ok):
    names = [c.strip() for c in (node.get("Choices") or "").split(",") if c.strip()]
    num = node.get("CharmNum", "1")
    kind = "one" if num.isdigit() and int(num) < len(names) else "any"
    choices = []
    for name in names:
        sub = ctx.script.svars.get(name)
        if not isinstance(sub, dict):
            _unread(st, "a missing choice " + name)
            continue
        sst = _new_state(st["extra"])
        _walk(ctx, sub, whens, subject, sst, x_ok)
        abilities = [a._replace(extra=dict(a.extra, modal=kind)) for a in sst["abilities"]]
        desc = normalize(" ".join(sst["descs"]), ctx.card)
        choices.append(Unit(abilities, sst["noops"], sst["ok"], desc, "choice", sst["notes"], []))
        st["abilities"] += abilities
        st["noops"] += sst["noops"]
        st["notes"] += sst["notes"]
        st["ok"] = st["ok"] and sst["ok"]
    st["choices"] = choices


# ---------------------------------------------------------------------------------------------------- triggers
def _timing(ctx, p):
    """(whens, subject, extra, sel) for a trigger's mode, or None when the engine has no such moment."""
    cdb, mode = ctx.cdb, p.get("Mode")
    if mode == "ChangesZone":
        dest, origin = p.get("Destination", "Any"), p.get("Origin", "Any")
        sel = selector(cdb, p.get("ValidCard", "Card"))
        if dest == "Battlefield":
            if sel.self_ and not sel.incl_self and len(sel.heads) == 1:
                return ("etb",), frozenset(), {}, sel
            if "land" in sel.subject and sel.whose != "theirs" and not sel.unmapped:
                return ("landfall",), frozenset(), {}, sel
            ex = {"whose": sel.whose, "other": sel.other}
            if sel.incl_self:
                ex["incl_self"] = True
            return ("enters",), sel.subject, ex, sel
        if dest == "Graveyard" and origin == "Battlefield":
            if sel.self_ and not sel.incl_self and len(sel.heads) == 1:
                return ("self_dies",), frozenset(), {}, sel
            if sel.unmapped and set(sel.unmapped) <= {"EquippedBy", "EnchantedBy"}:
                return ("eq_dies",), frozenset(), {}, sel._replace(unmapped=())
            ex = {"whose": sel.whose, "other": sel.other}
            if sel.incl_self:
                ex["incl_self"] = True
            return ("dies",), sel.subject, ex, sel
        if dest == "Graveyard" and not sel.self_:  # from anywhere (Any), or from anywhere but the battlefield
            origins = {o.strip() for o in origin.split(",")}
            sel = selector(cdb, p.get("ValidCard", "Card"), keep={"creature"})
            if origins == {"Any"}:
                frm = "any"
            elif "Battlefield" not in origins:
                frm = "not_battlefield"
            else:
                return None
            return ("to_grave",), sel.subject, {"from": frm, "whose": sel.whose}, sel
        return None
    if mode == "ChangesZoneAll":
        sel = selector(cdb, p.get("ValidCards", "Card"))
        if p.get("Origin") == "Graveyard" and sel.whose == "mine" and not sel.unmapped:
            return ("leaves_grave",), sel.subject, {"batch": True, "min": 1}, sel
        return None
    if mode == "Phase":
        phase, vp = p.get("Phase", ""), p.get("ValidPlayer")
        if vp not in (None, "You", "Player"):
            return None
        if phase in _UPKEEP:
            return ("upkeep",), frozenset(), {"each": vp != "You"}, None
        if phase in _END:
            return ("end",), frozenset(), {"each": vp != "You"}, None
        if phase == "BeginCombat" and vp == "You":
            return ("begin_combat",), frozenset(), {}, None
        return None
    if mode == "Attacks":
        sel = selector(cdb, p.get("ValidCard", "Card"))
        if sel.self_ and len(sel.heads) == 1:
            return ("self_attack",), frozenset(), {}, sel
        if sel.unmapped and set(sel.unmapped) <= {"EquippedBy", "EnchantedBy"}:
            return ("eq_attack",), frozenset(), {}, sel._replace(unmapped=())
        return ("attack",), sel.subject, {"whose": sel.whose, "other": sel.other}, sel
    if mode in ("AttackersDeclared", "AttackersDeclaredOneTarget"):
        if p.get("AttackingPlayer", "You") != "You":
            return None
        sel = selector(cdb, p.get("ValidAttackers", "Card.YouCtrl"))
        return ("attack",), sel.subject, {"batch": True, "min": 1, "whose": "mine", "other": False}, sel
    if mode in ("DamageDone", "DamageDoneOnce"):
        if not _heads(p.get("ValidTarget", "")) <= _PLAYER_HEADS | {"Planeswalker"} or not p.get("ValidTarget"):
            return None
        if p.get("CombatDamage") == "False":
            return None
        sel = selector(cdb, p.get("ValidSource", "Card.Self"))
        batch = {"batch": True, "min": 1} if mode == "DamageDoneOnce" else {}
        if sel.self_ and len(sel.heads) == 1:
            return ("self_hit",), frozenset(), dict(batch), sel
        if sel.unmapped and set(sel.unmapped) <= {"EquippedBy", "EnchantedBy"}:
            return ("eq_hit",), frozenset(), dict(batch), sel._replace(unmapped=())
        return ("hit",), sel.subject, dict(batch, whose=sel.whose, other=sel.other), sel
    if mode == "SpellCast":
        if p.get("ValidActivatingPlayer", "You") != "You":
            return None
        sel = selector(cdb, p.get("ValidCard", "Card"), keep={"creature"})
        if sel.self_ and len(sel.heads) == 1:
            return ("etb",), frozenset(), {}, sel  # a cast trigger resolves before the spell: the same turn's effect
        return ("cast",), sel.subject, {"whose": "mine", "other": sel.other}, sel
    if mode == "Drawn":
        sel = selector(cdb, p.get("ValidCard", "Card"))
        if sel.whose != "mine":
            return None
        ex = {}
        if p.get("Number", "").isdigit():
            ex["nth"] = int(p["Number"])
        return ("on_draw",), frozenset(), ex, sel._replace(unmapped=())
    if mode == "LifeGained":
        if p.get("ValidPlayer", "You") != "You":
            return None
        return ("on_gain",), frozenset(), {}, None
    if mode == "Sacrificed":
        if p.get("ValidPlayer", "You") != "You":
            return None
        sel = selector(cdb, p.get("ValidCard", "Card"))
        return ("sac",), sel.subject, {"whose": "mine", "other": False}, sel
    if mode == "LandPlayed":
        sel = selector(cdb, p.get("ValidCard", "Land"))
        if sel.whose == "theirs":
            return None
        return ("landfall",), frozenset(), {}, sel
    return None


def _trigger_unit(ctx, p):
    desc = normalize(p.get("TriggerDescription", ""), ctx.card)
    notes = []
    if p.get("TriggerZones") not in (None, "Battlefield"):
        return Unit([], [], False, desc, "T", ["unread: trigger zone " + p["TriggerZones"]], [])
    timed = _timing(ctx, p)
    if timed is None:
        return Unit([], [], False, desc, "T", ["unread: trigger mode %s" % p.get("Mode")], [])
    whens, subject, extra, sel = timed
    extra = dict(extra)
    ok = True
    if sel is not None and sel.unmapped:
        extra["cond"], extra["cond_text"] = True, " ".join(sel.unmapped)
        ok = False
    if sel is not None and sel.ignorable:
        extra["ignored"] = sel.ignorable
    cond, c_ok, text = condition(ctx.cdb, ctx.script, p, "")
    if cond:
        extra["if"] = cond
    if not c_ok:
        extra["cond"] = True
        extra["cond_text"] = (extra.get("cond_text", "") + " " + text).strip()
        ok = False
    if any(p.get(k) for k in ("ActivationLimit", "ResolvedLimit", "FirstTime")):
        subject = subject | {simcards.ONCE}
    exe = ctx.script.svars.get(p.get("Execute", ""))
    if not isinstance(exe, dict):
        return Unit([], [], False, desc, "T", ["unread: a trigger without its ability"], [])
    x_ok = ctx.x_card  # a permanent's X is the X paid for it: its triggers may read it
    if "AB" in exe and exe.get("Cost"):
        c = cost(exe["Cost"], ctx.ci, ctx.cdb)
        if c["other"] or c["sac"]:
            return Unit([], [], False, desc, "T", ["unread: a trigger cost it can't pay: " + exe["Cost"]], [])
        extra["cost"] = c
        x_ok = x_ok or c["x"]
    st = _new_state(extra)
    _walk(ctx, exe, whens, subject, st, x_ok)
    return Unit(st["abilities"], st["noops"], ok and st["ok"], desc, "T", notes + st["notes"], st.get("choices", []))


def _ability_unit(ctx, p):
    descs = [p.get("SpellDescription", "")]
    if "AB" in p:
        c = cost(p.get("Cost", ""), ctx.ci, ctx.cdb)
        if c["other"] and "SubCounter<" in p.get("Cost", "") and "LOYALTY" in p.get("Cost", ""):
            return Unit([], [], False, normalize(descs[0], ctx.card), "A", ["unread: a planeswalker minus line"], [])
        whens, extra, x_ok = ("act",), {"cost": c}, c["x"]
    else:
        if ctx.perm and (p.get("SP") == "Attach" or p.get("SP") == "Pump" and not any(k in p for k in ("NumAtt", "NumDef", "KW"))):
            return Unit([], [], True, normalize(descs[0], ctx.card), "A", [], [])
        whens, extra, x_ok = ("spell",), {}, ctx.x_card
    st = _new_state(extra)
    _walk(ctx, p, whens, frozenset(), st, x_ok)
    desc = normalize(" ".join(descs + st["descs"][1:]), ctx.card) if st["descs"] else normalize(descs[0], ctx.card)
    return Unit(st["abilities"], st["noops"], st["ok"], desc, "A", st["notes"], st.get("choices", []))


# ---------------------------------------------------------------------------------------------------- statics
def _static_unit(ctx, p):
    desc = normalize(p.get("Description", ""), ctx.card)
    mode = p.get("Mode")
    cdb = ctx.cdb
    E = frozenset()
    if mode == "ReduceCost":
        vc = p.get("ValidCard", "")
        if vc in ("Card.Self", "Self"):
            return Unit([], ["its own cost break"], True, desc, "S", [], [])
        sel = selector(cdb, vc, keep={"creature"})
        if sel.unmapped or sel.ignorable:
            return Unit([], [], False, desc, "S", ["unread: ReduceCost " + vc], [])
        n, exact = amount(cdb, ctx.script, p.get("Amount", "1"), False)
        subject = sel.subject - {NONTOKEN}
        if len(subject) > 1:
            subject -= {"creature"}  # "Elf spells": the regex's reading; the type word says it is a creature
        ex = {"by": "forge"}
        if p.get("Type") == "Ability":
            if sel.whose != "mine":
                return Unit([], [], False, desc, "S", ["unread: ReduceCost abilities " + vc], [])
            ex["kind"] = "ability"
        elif p.get("Type", "Spell") != "Spell":
            return Unit([], [], False, desc, "S", ["unread: ReduceCost " + p.get("Type", "")], [])
        cond, ok, text = condition(cdb, ctx.script, p, "")
        if cond:
            ex["if"] = cond
        if not ok:
            ex["cond"], ex["cond_text"] = True, text
        if not exact:
            ex["approx"] = True
        return Unit([simcards.Ability("static", subject, "reduce", n, ex)], [], ok and exact, desc, "S", [], [])
    if mode == "CantBlock" and p.get("ValidCard") in ("Card.Self", "Self"):
        return Unit([simcards.Ability("static", E, "self_kw", simcards.CANT_BLOCK, {"by": "forge"})], [], True, desc, "S", [], [])
    if mode != "Continuous":
        return Unit([], [], False, desc, "S", ["unread: static mode %s" % mode], [])
    if p.get("AffectedZone") not in (None, "Battlefield") or p.get("EffectZone") not in (None, "Battlefield"):
        return Unit([], [], False, desc, "S", ["unread: a static outside the battlefield"], [])
    if p.get("Affected") == "You":
        if "SetMaxHandSize" in p:
            return Unit([], ["no maximum hand size"], True, desc, "S", [], [])
        if "AdjustLandPlays" in p:
            n = p["AdjustLandPlays"]
            return Unit([simcards.Ability("static", E, "land", int(n) if n.isdigit() else 1, {"extra_drop": True, "by": "forge"})],
                        [], True, desc, "S", [], [])
        return Unit([], [], False, desc, "S", ["unread: a static on you"], [])
    if "MayLookAt" in p and not any(k in p for k in ("AddPower", "AddToughness", "AddKeyword")):
        return Unit([], ["may look at the top card"], True, desc, "S", [], [])
    unread_keys = [k for k in ("AddType", "SetPower", "SetToughness", "AddTrigger", "AddAbility", "AddStaticAbility",
                               "MayPlay", "RemoveType", "AddAllCreatureTypes", "AddSVar", "AddReplacementEffects",
                               "RemoveAllAbilities", "SetColor", "AddColor") if k in p]
    if unread_keys:
        return Unit([], [], False, desc, "S", ["unread: static " + " ".join(unread_keys)], [])
    st = _new_state({})
    cond, ok, text = condition(cdb, ctx.script, p, "")
    base = {}
    if cond:
        base["if"] = cond
    if not ok:
        base["cond"], base["cond_text"] = True, text
    att, a_ok = amount(cdb, ctx.script, p.get("AddPower", "0"), False)
    deff, d_ok = amount(cdb, ctx.script, p.get("AddToughness", "0"), False)
    exact = a_ok and d_ok
    ad = p.get("AffectedDefined")
    if ad in ("Equipped", "Enchanted"):
        bits = _kw(p.get("AddKeyword"), st)
        ex = dict(base, p=att, t=deff, kw=bits, aura=ad == "Enchanted", by="forge")
        if not exact:
            ex["approx"] = True
        return Unit([simcards.Ability("static", E, "equip_bonus", 0, ex)], [], ok and exact and st["ok"], desc, "S", st["notes"], [])
    if ad == "Self" or p.get("Affected") in ("Card.Self", "Self") or (ad and ad.startswith("Self")):
        scope, other, ignored = "self", False, ()
    else:
        sel = selector(cdb, p.get("Affected", ""))
        if sel.whose != "mine" or sel.unmapped or sel.self_:
            return Unit([], [], False, desc, "S", ["unread: static for " + p.get("Affected", "")], [])
        scope, other, ignored = sel.subject - {NONTOKEN}, sel.other, sel.ignorable
    if ignored:
        base["ignored"] = ignored
    abilities = []
    if att or deff:
        ex = dict(base, t=deff, scope=scope, other=other, by="forge")
        if not exact:
            ex["approx"] = True
        abilities.append(simcards.Ability("static", E, "anthem", att, ex))
    bits = _kw(p.get("AddKeyword"), st)
    if bits:
        abilities.append(simcards.Ability("static", E, "grant", bits, dict(base, scope=scope, eot=False, other=other, by="forge")))
    if not abilities and not p.get("AddKeyword"):
        return Unit([], [], False, desc, "S", ["unread: a static with nothing the engine plays"], [])
    return Unit(abilities, [], ok and exact and st["ok"], desc, "S", st["notes"], [])


# ---------------------------------------------------------------------------------------------------- the card
def translate(cdb, card, text, info):
    """Every root line of a card's Forge script as a Unit (spec 7.1): abilities in the schema (extra["by"] =
    "forge"), noop words, whether the unit was read completely, its normalized description, its kind (T / A / S /
    R), notes on what stayed unread, and a Charm's choices as sub-units."""
    script = parse(text)
    ctx = _Ctx(cdb, card, script, info)
    units = []
    for kind, p in script.roots:
        if kind == "T":
            u = _trigger_unit(ctx, p)
        elif kind == "A":
            u = _ability_unit(ctx, p)
        elif kind == "S":
            u = _static_unit(ctx, p)
        else:
            u = Unit([], [], False, normalize(p.get("Description", ""), ctx.card), "R", ["unread: a replacement effect"], [])
        if u.abilities and any("by" not in a.extra for a in u.abilities):
            u = u._replace(abilities=[a._replace(extra=dict(a.extra, by="forge")) for a in u.abilities])
        units.append(u)
    return units


def normalize(desc, card=None):
    """A Forge description the way web._text writes an Oracle line: CARDNAME / NICKNAME and the card's own names as
    "cardname", lower case, reminder text dropped, spaces collapsed."""
    s = desc or ""
    s = re.sub(r"\b(?:CARDNAME|NICKNAME)\b", "cardname", s)
    if card:
        names = {card.get("name") or "", card.get("front_name") or ""}
        if "Legendary" in (card.get("type_line") or ""):
            names |= {engine.short_name(card), (card.get("name") or "").split()[0] if card.get("name") else ""}
        for n in sorted((n for n in names if len(n) >= 4), key=len, reverse=True):
            s = re.sub(r"\b%s\b" % re.escape(n), "cardname", s)
    s = re.sub(r"\([^)]*\)", "", s)
    s = re.sub(r"\s+", " ", s).strip().lower()
    return re.sub(r" ([,.;:])", r"\1", s)


def _key(s):
    return re.sub(r"[^a-z0-9 ]", "", s).strip()


def _match(desc, keys):
    """The index of the Oracle line a description belongs to: equal, then containment (12+ characters), then the best
    word overlap at Jaccard 0.5 or more; None when nothing fits."""
    k = _key(desc)
    if not k:
        return None
    for i, key in enumerate(keys):
        if key == k:
            return i
    best = None
    for i, key in enumerate(keys):
        if len(k) >= 12 and len(key) >= 12 and (k in key or key in k):
            score = min(len(k), len(key))
            if best is None or score > best[0]:
                best = (score, i)
    if best:
        return best[1]
    words = set(k.split())
    for i, key in enumerate(keys):
        other = set(key.split())
        if not words or not other:
            continue
        j = len(words & other) / len(words | other)
        if j >= 0.5 and (best is None or j > best[0]):
            best = (j, i)
    return best[1] if best else None


def _after_cost(ln):
    """The effect text of an activation line ("{1}, {t}, sacrifice cardname: draw a card." -> "draw a card."), else
    None: Forge describes an activated ability without its cost."""
    i = ln.find(": ")
    if i <= 0 or not _COST_START.match(ln):
        return None
    return ln[i + 2:]


_COST_START = re.compile(r"^(?:\{|tap |untap |sacrifice |discard |pay |remove |exile |return |put |collect |[+\u2212-]?\d+:)")


def _place(desc, keys, keys2):
    i = _match(desc, keys)
    if i is None:
        k = _key(desc)
        for j, key in enumerate(keys2):
            if key and key == k:
                return j
    return i


def attach(units, lines):
    """({line index: [units]}, [unmatched units]) for a card's units against its Oracle lines (the front face's
    lines, as compile_card reads them). A unit matches its line whole, or an activation line's text after the cost.
    A Charm's header unit attaches to its header line with no abilities; each choice attaches to its bullet line
    with its own. A unit that read nothing and matches nothing is dropped quietly; one that read something and
    matches nothing is returned as unmatched (never added blind)."""
    norm = [normalize(ln) for ln in lines]
    keys = [_key(n) for n in norm]
    keys2 = [_key(_after_cost(n) or "") for n in norm]
    attached, unmatched = {}, []

    def miss(u):
        if u.abilities or u.noops:
            unmatched.append(u)

    for u in units:
        if u.choices:
            i = _place(u.description, keys, keys2)
            if i is None and not _key(u.description):
                i = next((j for j, k in enumerate(keys) if k.startswith("choose ")), None)
            if i is not None:
                attached.setdefault(i, []).append(u._replace(abilities=[], noops=[], choices=[]))
            for c in u.choices:
                j = _place(c.description, keys, keys2)
                if j is None:
                    miss(c)
                else:
                    attached.setdefault(j, []).append(c)
            continue
        i = _place(u.description, keys, keys2)
        if i is None:
            miss(u)
        else:
            attached.setdefault(i, []).append(u)
    return attached, unmatched


# ---------------------------------------------------------------------------------------------------- review
REVIEW_PATH = os.path.join(net.DATA, "user", "reader_review.jsonl")
_REVIEWED = set()
_REVIEW_KEYS = ("who", "scope", "dmg", "p", "t", "one_sided", "bounce", "edict", "clue", "impulse", "until", "cond", "kind",
                "discard", "monarch", "owner", "team", "fight", "any", "each", "nth", "extra_drop", "from_hand",
                "hand", "amass", "eot", "modal", "what", "to", "from", "tapped", "any_grave", "max_power", "max_cmc")
# not "batch": both readers derive it from the same words


def _val(v):
    if isinstance(v, frozenset):
        return " ".join(sorted(map(str, v)))
    if isinstance(v, tuple):
        return ":".join(_val(x) for x in v)
    return str(v)


def _amount_str(a):
    if isinstance(a, tuple):
        return ":".join(_val(x) for x in a)
    return str(a)


def words(a):
    """One ability as a stable comparison string: when, effect, amount, the extras that change play, the subject.
    Who read it (extra["by"]) is left out, so the two readers can be compared."""
    ex = a.extra or {}
    bits = [a.when, a.effect, _amount_str(a.amount)]
    for k in _REVIEW_KEYS:
        v = ex.get(k)
        if k == "kind" and v == "p1p1":
            continue  # the default kind
        if v not in (None, False, 0, frozenset()) or (k == "p" and v == 0 and a.effect == "tokens"):
            bits.append("%s=%s" % (k, _val(v)))
    if ex.get("if"):
        bits.append("if=" + _val(ex["if"]))
    if a.subject:
        bits.append("of " + _val(a.subject))
    return " ".join(bits)


def differ(forge, regex):
    return sorted(words(a) for a in forge) != sorted(words(a) for a in regex)


def _load_reviewed():
    if _REVIEWED or not os.path.exists(REVIEW_PATH):
        return
    try:
        with open(REVIEW_PATH) as f:
            for ln in f:
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                _REVIEWED.add((r.get("card"), r.get("line"), tuple(r.get("forge") or ()), tuple(r.get("regex") or ()), r.get("kind")))
    except OSError:
        pass


def review(card, line, forge, regex, kind, kept="forge"):
    """Append one JSON line to data/user/reader_review.jsonl: a line both readers read differently (kind
    "disagree", Forge's reading kept) or a Forge unit whose description matched no Oracle line ("unmatched").
    Deduplicated by (card, line, both readings, kind) in this process and against the file. Nothing reads it back:
    it is the owner's review list."""
    f_words = sorted(words(a) for a in (forge or ()))
    r_words = sorted(words(a) for a in regex) if regex is not None else None
    name = card.get("name") if isinstance(card, dict) else str(card)
    _load_reviewed()
    key = (name, line, tuple(f_words), tuple(r_words or ()), kind)
    if key in _REVIEWED:
        return
    _REVIEWED.add(key)
    row = {"date": __import__("datetime").date.today().isoformat(), "card": name, "line": line, "kind": kind,
           "forge": f_words, "regex": r_words, "kept": kept}
    try:
        os.makedirs(os.path.dirname(REVIEW_PATH), exist_ok=True)
        with open(REVIEW_PATH, "a") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    except OSError:
        pass
