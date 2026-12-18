"""Read a commander as an engine, then find cards that push it.

Every engine is   trigger  ->  a number it scales with  ->  a payoff.
Anowon: Rogues deal combat damage -> the damage dealt -> that player mills that many cards.

A card can push the engine through one of five levers:
  enable       make the trigger happen (evasion so Rogues connect, a sac outlet for a death trigger...)
  grow         make the number bigger (pump, double strike, equipment)
  cash_in      turn the payoff into more value (cast the milled cards, anthems for the tokens...)
  second_axis  a different way to win alongside the main one (life loss next to mill)
  legendary    cheap or better because the commander is legendary (Blackblade Reforged)

Rules text only: no popularity. That is the point; EDHREC already covers popularity.
"""
import math
import re

LEVER_LABELS = {
    "enable": "Enable the trigger",
    "grow": "Grow the number",
    "cash_in": "Cash in the payoff",
    "second_axis": "Second way to win",
    "legendary": "Legendary bonus",
}

EVASION = ("Flying", "Menace", "Shadow", "Fear", "Intimidate", "Skulk", "Horsemanship", "Ninjutsu")
_EVASION_RX = r"flying|menace|shadow|fear|intimidate|skulk|horsemanship|can't be blocked"
_GRANT_RX = re.compile(r"(creatures you control|equipped creature|enchanted creature|target creature|attacking creatures|"
                       r"\w+s you control)[^.]*\b(gains?|gets?|has|have)\b[^.]*\b(%s)" % _EVASION_RX, re.I)
_PUMP_RX = re.compile(r"(equipped|enchanted) creature gets \+|creatures you control get \+|\w+s you control get \+|"
                      r"double strike|deals? double|twice that much damage|\+1/\+1 for each", re.I)


def short_name(card):
    name = (card.get("front_name") or card["name"]).split(" // ")[0]
    return name.split(",")[0]


def _commander_text(card):
    """Rules text with every way the card refers to itself ("Rhys the Exiled", "Rhys", "this creature") as CARDNAME."""
    text = card.get("oracle_text") or ""
    full = card.get("front_name") or card["name"]
    names = sorted({card["name"], full, short_name(card), full.split()[0]}, key=len, reverse=True)
    for n in names:
        if len(n) >= 4:
            text = re.sub(r"\b%s\b" % re.escape(n), "CARDNAME", text)
    text = re.sub(r"\bthis creature\b", "CARDNAME", text, flags=re.I)
    return re.sub(r"\([^)]*\)", "", text)  # drop reminder text


def _plural(word):
    word = word.title()
    if word.endswith("f"):
        return word[:-1] + "ves"
    return word if word.endswith("s") else word + "s"


def _plural_forms(tribe):
    return {tribe.lower(), tribe.lower() + "s", tribe.lower()[:-1] + "ves" if tribe.endswith("f") else tribe.lower()}


# --------------------------------------------------------------------------------------------- reading
def read_engine(info):
    """Engine breakdown for a commander (and partner). Empty facets mean the text didn't say."""
    cards = [c for c in (info["card"], info.get("partner")) if c]
    text = " ".join(_commander_text(c) for c in cards)
    tribes = [m.split(":", 1)[1] for m in info.get("mechanics", []) if m.startswith("tribal:")]
    if info.get("tribe") and info["tribe"] not in tribes:
        tribes.append(info["tribe"])
    eng = {"commander": short_name(info["card"]), "subject": "any", "tribe": None,
           "triggers": [], "scalers": [], "outputs": [], "legendary": True}

    # Who has to do the thing? ("one or more Rogues you control deal combat damage" -> only Rogues count)
    m = re.search(r"whenever (?:one or more )?(?:other )?(\w+?) you control deals? combat damage", text, re.I)
    if m:
        word = m.group(1).lower()
        hit = next((t for t in tribes if word in _plural_forms(t)), None)
        eng["subject"], eng["tribe"] = ("tribe", hit) if hit else ("any", None)
    elif re.search(r"whenever CARDNAME (deals combat damage|attacks)", text, re.I):
        eng["subject"] = "self"

    t = text.lower()
    if re.search(r"deals? combat damage to (a player|an opponent|one or more)", t):
        eng["triggers"].append("combat_damage")
    if re.search(r"whenever [^.]*\battacks\b", t):
        eng["triggers"].append("attacks")
    if re.search(r"whenever you cast", t):
        eng["triggers"].append("cast")
    if re.search(r"whenever (?:another |a |an |one or more )?(?:nontoken )?[\w ]*?enters", t):
        eng["triggers"].append("enters")
    if re.search(r"\bdies\b|whenever you sacrifice", t):
        eng["triggers"].append("dies")
    cm = re.search(r"whenever (?:you put|one or more) (?:one or more )?([+-]1/[+-]1) counters?", t)
    if cm:
        eng["triggers"].append("counters")
        eng["counter"] = cm.group(1)
    if re.search(r"whenever you gain life", t):
        eng["triggers"].append("lifegain")
    if re.search(r"whenever you draw", t):
        eng["triggers"].append("draw")
    if re.search(r"landfall|whenever a land (?:you control )?enters", t):
        eng["triggers"].append("landfall")

    if re.search(r"for each 1 damage|equal to (?:the )?(?:amount of )?damage|that much damage|for each damage", t):
        eng["scalers"].append("damage")
    if re.search(r"equal to (?:its|their|that creature's|cardname's) power|total power|greatest power", t):
        eng["scalers"].append("power")
    pm = re.search(r"for each (\w+) you control", t)
    if pm and pm.group(1) not in ("land", "card", "artifact", "enchantment"):
        eng["scalers"].append("count")
        eng["count_of"] = pm.group(1)

    if re.search(r"(that player|target player|each opponent|target opponent|defending player) mills", t):
        eng["outputs"].append("mill")
    elif re.search(r"\bmills?\b", t):
        eng["outputs"].append("self_mill")
    if re.search(r"create [^.]*tokens?", t):
        eng["outputs"].append("tokens")
    if re.search(r"you draw|draw (a|two|that many) cards?", t):
        eng["outputs"].append("draw")
    if re.search(r"you gain (\d+|x|\w+) life", t):
        eng["outputs"].append("lifegain")
    if re.search(r"(each opponent|that player|target opponent|defending player) loses", t):
        eng["outputs"].append("drain")
    if re.search(r"\+1/\+1 counters?", t):
        eng["outputs"].append("plus_counters")
    if re.search(r"treasure", t):
        eng["outputs"].append("treasure")

    eng["levers"] = _lever_ideas(eng)
    eng["summary"] = _summary(eng)
    return eng


def needs_bodies(info):
    """What in the commander's own rules text grows with how many creatures you have, in this order:
      attack  creatures other than the commander attack or connect ("whenever you attack", "each attacking creature")
      enters  another creature (or one of its tribe) enters
      count   it counts the creatures (or its tribe) you control
    Empty when nothing does. A trigger on the commander alone ("whenever CARDNAME attacks") doesn't count."""
    cards = [c for c in (info["card"], info.get("partner")) if c]
    text = " ".join(_commander_text(c) for c in cards).lower()
    tribes = [m.split(":", 1)[1] for m in info.get("mechanics", []) if m.startswith("tribal:")]
    who = "|".join(["creatures?", "tokens?"] + sorted({f for t in tribes for f in _plural_forms(t)}))
    subj = r"(?:one or more |a |an |another |each )?(?:other )?(?:nontoken )?(?:attacking )?(?:%s)" % who
    kinds = []
    if re.search(r"whenever you attack|whenever %s(?: you control)? attacks?\b|each attacking creature|"
                 r"attacking creatures you control|whenever %s you control deals? combat damage|"
                 r"for each attacking creature|number of attacking creatures" % (subj, subj), text):
        kinds.append("attack")
    if re.search(r"whenever %s(?: you control)? enters?\b|whenever %s enters? (?:the battlefield )?under your control"
                 % (subj, subj), text):
        kinds.append("enters")
    if re.search(r"(?:for each|number of) (?:other )?(?:%s) you control" % who, text):
        kinds.append("count")
    return kinds


OUTPUT_PHRASES = {"mill": "the mill", "self_mill": "your graveyard", "tokens": "the tokens", "draw": "the card draw",
                  "lifegain": "the life you gain", "drain": "the drain", "plus_counters": "the counters",
                  "treasure": "the Treasure"}
TRIGGER_PHRASES = {"combat_damage": "%s deal combat damage to a player", "attacks": "%s attack",
                   "cast": "you cast spells", "enters": "creatures enter", "dies": "creatures die",
                   "counters": "counters go on creatures", "lifegain": "you gain life", "draw": "you draw",
                   "landfall": "lands enter"}
SCALER_PHRASES = {"damage": "the damage dealt", "power": "power", "count": "how many %s you control"}


def _who(eng):
    if eng["subject"] == "tribe":
        return eng["tribe"] + "s"
    if eng["subject"] == "self":
        return eng["commander"]
    return "your creatures"


def _summary(eng):
    def phrase(k):
        p = TRIGGER_PHRASES[k]
        if "%s" not in p:
            return p
        p = p % _who(eng)
        return p.replace(" deal ", " deals ").replace(" attack", " attacks") if eng["subject"] == "self" else p

    trig = "; ".join(phrase(k) for k in eng["triggers"])
    scal = ", ".join(SCALER_PHRASES[k] % _plural(eng.get("count_of", "creature")) if "%s" in SCALER_PHRASES[k]
                     else SCALER_PHRASES[k] for k in eng["scalers"])
    outp = ", ".join(OUTPUT_PHRASES[k] for k in eng["outputs"])
    return {"trigger": trig or None, "scaling": scal or None, "payoff": outp or None}


def _lever_ideas(eng):
    ideas = []
    if "combat_damage" in eng["triggers"]:
        ideas.append(("enable", "evasion (flying, menace, can't be blocked) so %s connect" % _who(eng)))
    if "attacks" in eng["triggers"]:
        ideas.append(("enable", "extra combats and haste"))
    if "cast" in eng["triggers"]:
        ideas.append(("enable", "cost reducers, so you cast more per turn"))
    if "enters" in eng["triggers"]:
        ideas.append(("enable", "flicker effects re-use enter triggers"))
    if "dies" in eng["triggers"]:
        ideas.append(("enable", "free sacrifice outlets"))
    if "counters" in eng["triggers"]:
        ideas.append(("enable", "more ways to place %s counters, plus proliferate" % eng.get("counter", "")))
    if "lifegain" in eng["triggers"]:
        ideas.append(("enable", "lifelink and repeatable life gain"))
    if "draw" in eng["triggers"]:
        ideas.append(("enable", "extra card draw"))
    if "landfall" in eng["triggers"]:
        ideas.append(("enable", "extra land drops and fetch effects"))
    if {"damage", "power"} & set(eng["scalers"]):
        ideas.append(("grow", "pump, equipment and double strike make the hit bigger"))
    if "count" in eng["scalers"]:
        ideas.append(("grow", "token makers raise the count"))
    if "mill" in eng["outputs"]:
        ideas.append(("grow", "extra mill effects stack with the trigger"))
        ideas.append(("cash_in", "cast or steal cards from opponents' graveyards"))
        ideas.append(("second_axis", "life loss or poison as a second clock"))
    if "self_mill" in eng["outputs"]:
        ideas.append(("cash_in", "flashback, escape and reanimation use what you mill"))
    if "tokens" in eng["outputs"]:
        ideas.append(("cash_in", "anthems and sacrifice payoffs turn tokens into damage or value"))
    if "draw" in eng["outputs"]:
        ideas.append(("cash_in", "draw-trigger payoffs"))
    if "lifegain" in eng["outputs"]:
        ideas.append(("cash_in", "life-gain payoffs"))
    if "drain" in eng["outputs"]:
        ideas.append(("cash_in", "payoffs for opponents losing life"))
        ideas.append(("second_axis", "mill as a second clock"))
    if "plus_counters" in eng["outputs"]:
        ideas.append(("cash_in", "payoffs for creatures with +1/+1 counters"))
    if "treasure" in eng["outputs"]:
        ideas.append(("cash_in", "artifact-sacrifice payoffs"))
    ideas.append(("legendary", "cards that are cheaper or better with a legendary creature"))
    return [{"lever": k, "label": LEVER_LABELS[k], "idea": v} for k, v in ideas]


# --------------------------------------------------------------------------------------------- matching
def _is_creature(card):
    return "Creature" in (card.get("type_line") or "").split("//")[0]


def _subject_fits(card, eng):
    """Would this creature itself fire the commander's trigger?"""
    if eng["subject"] == "any":
        return True
    if eng["subject"] == "tribe":
        return eng["tribe"] in (card.get("type_line") or "") or "Changeling" in (card.get("keywords") or [])
    return False  # only the commander triggers it


def card_levers(card, eng):
    """[{lever, reason}] for one card against an engine read; at most one hit per lever, strongest reason first."""
    if "Land" in (card.get("type_line") or "").split("//")[0]:
        return []
    text = (card.get("oracle_text") or "")
    low = text.lower()
    me = eng["commander"]
    hits = {}

    def hit(lever, reason):
        hits.setdefault(lever, reason)

    if "combat_damage" in eng["triggers"]:  # attack triggers fire whether or not the attacker gets through
        kws = [k for k in EVASION if k in (card.get("keywords") or [])]
        if _is_creature(card) and _subject_fits(card, eng) and (kws or "can't be blocked" in low):
            hit("enable", "%s %s, so it gets %s's trigger through"
                % ("Evasive " + eng["tribe"] if eng["subject"] == "tribe" else "Evasive",
                   "(%s)" % ", ".join(k.lower() for k in kws) if kws else "(can't be blocked)", me))
        elif _GRANT_RX.search(text) and (eng["subject"] != "self" or not _is_creature(card)
                                         or re.search(r"(equipped|enchanted|target) creature", low)):
            hit("enable", "Hands out evasion, so %s connect and %s's trigger fires" % (_who(eng), me))
        elif "Ninjutsu" in (card.get("keywords") or []) and _subject_fits(card, eng):
            hit("enable", "Ninjutsu sneaks it in unblocked, firing %s's trigger" % me)
    if "attacks" in eng["triggers"] and re.search(r"additional combat phase", low):
        hit("enable", "An extra combat means %s's attack trigger fires again" % me)
    if "cast" in eng["triggers"] and re.search(r"spells?[^.]*cost \{\d\} less|costs? \{\d\} less", low):
        hit("enable", "Makes spells cheaper, so you cast more of them each turn")
    if "enters" in eng["triggers"] and re.search(r"exile [^.]*(then )?return [^.]*to the battlefield", low):
        hit("enable", "Flickers a creature to fire %s's enter trigger again" % me)
    if "dies" in eng["triggers"] and re.search(r"sacrifice (a|another) (creature|\w+): ", low):
        hit("enable", "A free sacrifice outlet: turns on %s's death trigger whenever you want" % me)
    if "counters" in eng["triggers"]:
        kind = eng.get("counter", "+1/+1")
        if "proliferate" in low:
            hit("enable", "Proliferate adds more %s counters, firing %s again" % (kind, me))
        elif re.search(r"put (a|an|one|two|three|x|\w+) %s counters?" % re.escape(kind), low):
            hit("enable", "Puts %s counters out, which fires %s" % (kind, me))
    if "lifegain" in eng["triggers"] and ("Lifelink" in (card.get("keywords") or []) or re.search(r"gain \d+ life", low)):
        hit("enable", "Life gain that fires %s" % me)
    if "landfall" in eng["triggers"] and re.search(r"additional land|play lands from", low):
        hit("enable", "Extra land drops mean extra landfall triggers")

    if {"damage", "power"} & set(eng["scalers"]) and _PUMP_RX.search(text):
        what = OUTPUT_PHRASES.get(next(iter(eng["outputs"]), ""), "the payoff")
        if re.search(r"\+1/\+1 for each land", low):
            hit("grow", "Grows with your lands: with 10 lands that's +10 damage, and %s grows with it" % what)
        elif "double strike" in low:
            hit("grow", "Double strike doubles the damage, so %s doubles too" % what)
        else:
            hit("grow", "Makes the hit bigger, so %s grows with it" % what)
    if "count" in eng["scalers"] and re.search(r"create [^.]*tokens?", low):
        hit("grow", "Makes more bodies for %s to count" % me)

    outs = eng["outputs"]
    if "mill" in outs:
        if re.search(r"(target player|each opponent|target opponent|that player|each player) mills", low):
            hit("grow", "More mill on top of %s's trigger" % me)
        if re.search(r"(an opponent's|opponents'|each opponent's|that player's|target opponent's|target player's|"
                     r"any|all) graveyards?|(cast|play) [^.]*(you don't own|an opponent owns)", low):
            hit("cash_in", "Turns the cards %s mills into your resources" % me)
        if (re.search(r"loses (half|\w+) (of )?(their |his or her )?life|poison counter", low)
                or {"Infect", "Toxic"} & set(card.get("keywords") or [])) and "combat damage" in low:
            hit("second_axis", "A second clock: life loss isn't damage, so it adds no mill, but it races their "
                               "life total while %s races their library" % me)
    if "self_mill" in outs and re.search(r"from your graveyard|flashback|escape|unearth", low):
        hit("cash_in", "Uses what %s puts in your graveyard" % me)
    if "tokens" in outs and re.search(r"creatures you control get \+|sacrifice (a|another) creature|"
                                      r"whenever (a|another) creature (you control )?dies", low):
        hit("cash_in", "Turns %s's tokens into damage or value" % me)
    if "draw" in outs and "whenever you draw" in low:
        hit("cash_in", "Pays you again for every card %s draws" % me)
    if "lifegain" in outs and "whenever you gain life" in low:
        hit("cash_in", "Pays off the life %s gains" % me)
    if "drain" in outs:
        if re.search(r"whenever an opponent loses life", low):
            hit("cash_in", "Pays off every point %s drains" % me)
        if re.search(r"(target player|each opponent|target opponent) mills", low):
            hit("second_axis", "A second clock: mill races their library while %s drains their life" % me)
    if "plus_counters" in outs and re.search(r"with (a )?\+1/\+1 counters? on it|for each \+1/\+1 counter", low):
        hit("cash_in", "Rewards the +1/+1 counters %s hands out" % me)
    if "treasure" in outs and re.search(r"sacrifice an artifact|whenever you sacrifice", low):
        hit("cash_in", "Turns %s's Treasure into value" % me)

    if eng.get("legendary"):
        lm = re.search(r"equip legendary creature \{(\d+)\}", low)
        if lm:
            hit("legendary", "Equips to %s (legendary) for just %s" % (me, lm.group(1)))
        elif re.search(r"(?<!non)legendary creature|if you control a legendary|historic", low):
            hit("legendary", "Better with a legendary creature, and %s is one" % me)

    order = ["enable", "grow", "cash_in", "second_axis", "legendary"]
    return [{"lever": k, "reason": hits[k]} for k in order if k in hits]


# --------------------------------------------------------------------------------------------- the trigger
# What fires the commander's ability, read from its own text, and which cards fire it. A card that fires the trigger
# counts for the commander's theme: under Anowon every Rogue and changeling is a mill source, whatever its own text
# says. Code only, no popularity and no AI.
_LEAD = r"(?:one or more |a |an |another |each )?(?:other )?(?:nontoken )?"
_TRIGGERS = [
    ("combat_damage", r"whenever %s(\w+?)(?: you control)? deals? combat damage" % _LEAD),
    ("attacks", r"whenever you attack with ([^,.;]+)"),  # before the general pattern, which reads "you"
    ("attacks", r"whenever you (attack)\b(?! with)"),
    ("attacks", r"whenever %s(\w+?)(?: you control)? attacks?\b" % _LEAD),
    ("enters", r"whenever %s(\w+?)(?: you control)? enters?\b" % _LEAD),
    ("dies", r"whenever %s(\w+?)(?: you control)? (?:dies|die|is put into a graveyard from the battlefield|are put "
             r"into a graveyard from the battlefield)" % _LEAD),
    ("count", r"(?:for each|the number of) (?:other )?(\w+?) you control"),
    ("created", r"if one or more (\w+?) would be created"),
    ("copies", r"each other (\w+?) you control becomes a copy"),
]
_OUTPUTS = [("mill", r"\bmills?\b"), ("token", r"\btokens?\b"), ("draw", r"\bdraws?\b"),
            ("counter", r"\bcounters?\b"), ("life", r"\blife\b"), ("treasure", r"\btreasures?\b"),
            ("copy", r"\bcop(?:y|ies)\b")]
_TOKEN_KEYWORDS = r"\b(?:amass|incubate|fabricate|populate|myriad|embalm|eternalize|encore|investigate|living weapon|" \
                  r"job select)\b|\bfor mirrodin!"
# The ones whose token is a creature (a Clue or an unflipped Incubator isn't).
_CREATURE_TOKEN_KEYWORDS = r"\b(?:amass|fabricate|populate|myriad|embalm|eternalize|encore|living weapon|job select)\b" \
                           r"|\bfor mirrodin!"
_REMINDER = re.compile(r"\([^)]*\)")
# Subjects that aren't creature types. Artifact types a few creatures also carry (Gingerbrute is a Food Golem) are
# never a tribe here.
_NOT_TRIBES = {"food", "treasure", "clue", "equipment", "vehicle", "blood", "gold", "powerstone", "map", "incubator",
               "junk", "shard"}
_CARD_TYPES = _NOT_TRIBES | {"artifact", "enchantment", "aura", "planeswalker", "permanent", "battle", "saga", "spell",
                             "card", "nonland"}
_LANDS = {"land", "plains", "island", "swamp", "mountain", "forest", "desert", "gate", "cave", "town", "sphere",
          "locus", "lair", "mine", "tower"}
_GROUPS = {"outlaw": ["Assassin", "Mercenary", "Pirate", "Rogue", "Warlock"]}  # rules-defined batches of types
_PRONOUNS = {"cardname", "you", "he", "she", "it", "they"}
_NOT_OWN = {"opponent", "player", "commander", "your"}  # other players' cards, or the commander itself
_COUNTS = {"one", "two", "three", "four", "five", "six", "seven", "or", "more", "a", "an", "other", "another", "each",
           "nontoken", "untapped", "attacking"}


def _singular(word):
    """For words that aren't a known tribe (tribes match by their own forms first): tokens, creatures, Food."""
    w = word.lower()
    if w.endswith("ves"):
        return w[:-3] + "f"
    if w.endswith(("xes", "ches", "shes", "sses", "oes")):
        return w[:-2]
    if w.endswith("ies") and len(w) > 4:
        return w[:-3] + "y"
    if w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def _forms(word):
    w = word.lower()
    out = {w, w + "s"}
    if w.endswith("f"):
        out.add(w[:-1] + "ves")
    if w.endswith("y"):
        out.add(w[:-1] + "ies")
    if w.endswith(("x", "s", "ch", "sh", "o")):
        out.add(w + "es")
    return out


def _self_words(cards):
    """Every word of the commander's names, all faces ("Omo", "Venom", "Hakka"): "whenever Omo enters" is itself."""
    names = [n for c in cards for n in (c.get("name") or "").split(" // ")]
    return {w for n in names for w in re.findall(r"[a-z]+", n.lower())}


def _attack_with(phrase):
    """'two or more creatures', 'one or more non-Gnome creatures', 'one or more legendary creatures': (word,
    qualifier); the word is None for 'your commander'."""
    words = [w for w in re.findall(r"[a-z][a-z'-]*", phrase.lower())]
    qualifier = "legendary" if "legendary" in words else None
    rest = [w for w in words if w not in _COUNTS and w != "legendary" and not w.startswith("non")]
    if not rest or rest[0] in _NOT_OWN:
        return None, None
    return rest[0], qualifier


def read_trigger(info):
    """The commander's first trigger whose subject is the player's own cards, not the commander itself or another
    player: {"kind", "subject" (singular, lowercase: a creature type or group, "creature", "token", a land type or a
    card type such as "food"), "tribe" (the creature type or group, title case, or None), "types" (the creature types
    that count: the tribe, or a group's members), "qualifier" ("legendary" or None), "phrase", "outputs" (payoff words
    in the same sentence: mill, token, draw, counter, life, treasure, copy), "also_creatures" (the commander makes other
    creatures that type, as Ygra makes them Food)}. None if there is none."""
    # Partners in name order, so the order they were typed in never changes which trigger is read.
    cards = sorted((c for c in (info["card"], info.get("partner")) if c), key=lambda c: c["name"])
    text = " ".join(_commander_text(c) for c in cards)
    low = text.lower()
    tribes = [m.split(":", 1)[1] for m in info.get("mechanics", []) if m.startswith("tribal:")]
    if info.get("tribe") and info["tribe"] not in tribes:
        tribes.append(info["tribe"])
    selfs = _self_words(cards)
    hits = []
    for i, (kind, rx) in enumerate(_TRIGGERS):
        for m in re.finditer(rx, low):
            word, qualifier = _attack_with(m.group(1)) if i == 1 else (m.group(1), None)
            if word is None or word in _PRONOUNS or _singular(word) in _NOT_OWN:
                continue
            if word in selfs and m.group(0).startswith("whenever " + word):  # "whenever Omo enters": no article
                continue
            if kind in ("combat_damage", "attacks") and re.match(r"\s*(?:to\s+)?you\b", low[m.end():]):
                continue  # "deals combat damage to you", "attacks you": an opponent's creature

            hits.append((m.start(), i, kind, m, word, qualifier))
            break
    if not hits:
        return None
    _, _, kind, m, word, qualifier = min(hits, key=lambda h: (h[0], h[1]))  # earliest; ties: order in _TRIGGERS
    tribe = next((t for t in tribes if word in _forms(t) and t.lower() not in _NOT_TRIBES), None)
    if word == "attack":
        subject = "creature"
    elif tribe:
        subject = tribe.lower()
    else:
        subject = _singular(word)
        if subject not in _CARD_TYPES | _LANDS | {"creature", "token"}:
            tribe = subject.title()  # a creature type text_tribes skipped (Human, Hero) or a group (outlaw)
    start = max(low.rfind(".", 0, m.start()), low.rfind("\n", 0, m.start())) + 1
    ends = [i for i in (low.find(".", m.end()), low.find("\n", m.end())) if i >= 0]
    rest = low[start:m.start()] + " " + low[m.end():min(ends) if ends else len(low)]
    outputs = sorted((x.start(), name) for name, rx in _OUTPUTS for x in [re.search(rx, rest)] if x)
    also = bool(re.search(r"other creatures (?:you control )?are [^.]*\b(?:%s)\b" % "|".join(_forms(subject)), low))
    return {"kind": kind, "subject": subject, "tribe": tribe,
            "types": _GROUPS.get(subject, [tribe] if tribe else []), "qualifier": qualifier,
            "phrase": text[m.start():m.end()], "outputs": [name for _, name in outputs], "also_creatures": also}


def _creature_subtypes(card, permanents=False):
    """Subtypes on every face whose main type is Creature (a Kindred spell never deals combat damage); with
    permanents, any permanent face too (an enchantment Shrine is a "Shrine you control"), never an instant or sorcery."""
    out = set()
    for face in (card.get("type_line") or "").split("//"):
        main, _, sub = face.partition("—")
        if "Creature" in main or (permanents and not re.search(r"\b(?:Instant|Sorcery)\b", main)):
            out |= set(sub.split())
    return out


def _any_creature(card):
    return any("Creature" in f.partition("—")[0] for f in (card.get("type_line") or "").split("//"))


def _every_type(card, text):
    return _any_creature(card) and ("Changeling" in (card.get("keywords") or [])
                                    or re.search(r"is every creature type|has all creature types", text, re.I))


def _makes_token(text, word=None, creature=True):
    """Its own text creates a token for you ("create", not "creates": that one goes to another player)."""
    for m in re.finditer(r"\bcreate\b[^.]*", text, re.I):
        s = m.group(0)
        if not re.search(r"creature tokens?" if creature else r"\btokens?\b", s, re.I):
            continue
        if word is None or re.search(r"\b(?:%s)\b" % "|".join(_forms(word)), s, re.I) \
                or (creature and re.search(r"changeling", s, re.I)):
            return True
    return False


def _grants_type(text, word):
    return bool(re.search(r"\b(?:is|are|becomes?)\b[^.]*\b(?:%s)\b[^.]*in addition to (?:its|their) other "
                          r"(?:creature )?types" % "|".join(_forms(word)), text, re.I)
                or re.search(r"(?:creatures you control|equipped creature|enchanted creature)[^.]*\b(?:is|are)\b"
                             r"[^.]*every creature type|(?<!loses )(?<!lose )all creature types", text, re.I))


_LAND_RAMP = re.compile(r"\bput[^.]*\blands?\b[^.]*onto the battlefield|\blands? cards?\b[^.]*onto the battlefield|"
                        r"\bplay (?:an|up to \w+) additional lands?\b", re.I)


def fires(card, trig):
    """(True, why) when the card itself makes the commander's trigger happen, else (False, None)."""
    if not trig:
        return False, None
    front = (card.get("type_line") or "").split("//")[0]
    text = _REMINDER.sub("", card.get("oracle_text") or "")
    s = trig["subject"]
    if s in _LANDS:  # landfall and land counts: lands of that type, and (any land) cards that put lands into play
        if "Land" in front and (s == "land" or re.search(r"\b%s\b" % s, front, re.I)):
            return True, "is a land" if s == "land" else "is %s %s" % ("an" if s[0] in "aeiou" else "a", s.title())
        if s == "land" and _LAND_RAMP.search(text):
            return True, "puts lands onto the battlefield"
        return False, None
    if "Land" in front and not _any_creature(card):
        return False, None
    if trig.get("qualifier") == "legendary" and "Legendary" not in front:
        return False, None
    types = trig.get("types") or ([trig["tribe"]] if trig.get("tribe") else [])
    if types:
        subtypes = _creature_subtypes(card, permanents=trig["kind"] not in ("combat_damage", "attacks"))
        hit = next((t for t in types if t in subtypes), None)
        if hit:
            return True, "is a %s" % hit
        if _every_type(card, text):
            return True, "changeling (every creature type)"
        hit = next((t for t in types if _makes_token(text, t)), None)
        if hit:
            return True, "makes %s (or changeling) creature tokens" % hit
        if "Army" in types and re.search(r"\bamass\b", text, re.I):
            return True, "amasses an Army"
        hit = next((t for t in types if _grants_type(text, t)), None)
        if hit:
            return True, "makes creatures %s" % _plural(hit)
        return False, None
    if s == "creature":
        if _any_creature(card):
            return True, "a creature"
        if _makes_token(text) or re.search(_CREATURE_TOKEN_KEYWORDS, text, re.I):
            return True, "makes creature tokens"
        return False, None
    if s == "token":
        if _makes_token(text, creature=False) or re.search(_TOKEN_KEYWORDS, text, re.I):
            return True, "makes tokens"
        return False, None
    if s == "permanent":
        if re.search(r"\b(?:Artifact|Creature|Enchantment|Planeswalker|Battle)\b", front):
            return True, "a permanent"
        if _makes_token(text, creature=False):
            return True, "makes tokens"
        return False, None
    if trig.get("also_creatures") and _any_creature(card):
        return True, "a creature, so a %s under the commander" % s.title()
    if re.search(r"\b%s\b" % re.escape(s), front, re.I):
        return True, "is %s %s" % ("an" if s[0] in "aeiou" else "a", s.title())
    if _makes_token(text, s, creature=False) or (s == "clue" and re.search(r"\binvestigate\b", text, re.I)):
        return True, "makes %s tokens" % s.title()
    return False, None


def trigger_jobs(jobs, trig):
    """Ids of the jobs named for the trigger's subject or its payoff ("rogue_bodies", "mill_payoffs")."""
    if not trig:
        return []
    words = {f for o in trig["outputs"] for f in _forms(o)}
    if trig["subject"] != "creature":  # "creature" is in too many job names ("evasive creatures") to mean the trigger
        words |= _forms(trig["subject"])
    if not words:  # an empty alternation would match every job
        return []
    rx = re.compile(r"\b(?:%s)\b" % "|".join(map(re.escape, sorted(words))))
    return [j["id"] for j in jobs if rx.search(("%s %s" % (j["id"], j.get("name") or "")).lower().replace("_", " "))]


THEME_FLOOR = 7  # the 7x9 rule of thumb: 7 of 99 is ~41% to see one in the opening hand. WotC's 16 modern precons
#                with a readable trigger run 11-43 cards that fire it (median 32), so this only catches thin decks.


def opening_odds(k, library=99, hand=7):
    """Chance at least one of k cards in the library is in the opening hand (hypergeometric, no mulligan)."""
    k = max(0, min(k, library))
    return 1 - math.comb(library - k, hand) / math.comb(library, hand)


def trigger_line(phrase, count):
    line = "Theme by trigger: %d cards fire \u201c%s\u201d (%d%% to see one in your opening 7)" % (
        count, phrase, round(100 * opening_odds(count)))
    if count < THEME_FLOOR:
        line += "; under %d cards a theme rarely shows up (7x9 rule of thumb)" % THEME_FLOOR
    return line


def trigger_summary(info, deck):
    """{"phrase", "subject", "count", "cards": [{"name", "why"}], "opening", "line"} for the deck's nonland cards
    that fire the commander's trigger, or None when the commander has no such trigger. opening = the odds one of them
    is in the opening hand."""
    trig = read_trigger(info)
    if not trig:
        return None
    cards = []
    for e in deck:
        ok, why = fires(e["card"], trig) if e["slot"] != "land" else (False, None)
        if ok:
            cards.append({"name": e["name"], "why": why})
    return {"phrase": trig["phrase"], "subject": trig["subject"], "count": len(cards), "cards": cards,
            "opening": opening_odds(len(cards)), "line": trigger_line(trig["phrase"], len(cards))}


def credit_jobs(entries, jobs, trig):
    """Copies of the entries; one that fires the trigger gains the trigger's jobs and "fires" (why)."""
    ids = trigger_jobs(jobs, trig)
    out = []
    for e in entries:
        ok, why = fires(e["card"], trig) if e.get("card") else (False, None)
        if ok:
            out.append(dict(e, jobs=list(dict.fromkeys(list(e.get("jobs") or []) + ids)), fires=why))
        else:
            out.append(dict(e))
    return out
