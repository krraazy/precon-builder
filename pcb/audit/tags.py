"""What a card counts as, by the primer's counting rulebook (Part B). Code only.

A card's text is read line by line, reminder text stripped; Scryfall Tagger's tags only back it up. Every tag says why,
and how sure it is: "confirmed" (the player said so), "rule" (the text matched), "tagger" (only the community tag),
"uncertain" (worth asking the player). Uncertain tags are counted; pcb/audit/measure.py says when a result hangs on one.
tests/fixtures/primer_rulings.json holds the cards the primer rules on by name."""
import dataclasses
import json
import os
import re

from .. import roles
from ..net import DATA
from . import primer

OVERRIDES_PATH = os.path.join(DATA, "user", "card_tags.json")
KEYS = {"land", "tapland", "colorless_land", "ramp_early", "ramp_scaling", "ramp_explosive", "ca_engine",
        "ca_independent", "ca_rebuild", "targeted", "targeted_instant", "targeted_artench", "targeted_land",
        "targeted_graveyard", "targeted_catchall", "mass", "reset", "creature_wipe", "protection", "recursion",
        "mana_sink", "finisher", "closer", "closer_team", "proactive", "tutor", "extra_turn", "land_denial",
        "cheap_draw_ramp", "plan"}
PLAN_SIDE = {"ramp_explosive", "protection", "recursion", "mana_sink", "finisher", "closer"}
NOT_PLAN = {"ramp_early", "ramp_scaling", "ca_engine", "ca_independent", "ca_rebuild", "targeted", "mass"}
NUMBER = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "x": 2,
          "that many": 2, "ten": 10}
N = r"(a|an|one|two|three|four|five|six|seven|ten|x|that many|\d+)"
BASIC = r"(basic|land|plains|island|swamp|mountain|forest|desert|gate)"


@dataclasses.dataclass
class Tag:
    key: str
    why: str
    confidence: str
    weight: float = 1.0


# "Landfall — Whenever...", "• Buy Information — You lose...": the name before the dash isn't rules text. Exhaust
# abilities keep theirs, because it means "only once".
ABILITY_WORD = re.compile(r"^(• )?(?!Exhaust)[A-Z][\w',!/ -]{2,40} — (?=\S)")


class _Face:
    """One face's rules text as lines, the card's own name read as "this card"."""

    def __init__(self, name, text, type_line):
        text = re.sub(r"\([^)]*\)", "", text or "")
        for own in {name, name.split(",")[0]}:
            if len(own) > 2:
                text = re.sub(r"\b%s\b" % re.escape(own), "this card", text)
        self.lines = [ABILITY_WORD.sub(r"\1", ln.strip()) for ln in text.split("\n") if ln.strip()]
        self.type = type_line or ""
        self.instant = "Instant" in self.type or any(re.match(r"flash\b", ln, re.I) for ln in self.lines)
        self.spell = "Instant" in self.type or "Sorcery" in self.type
        self.modal = any(re.search(r"\bchoose (one|two|three|up to|any)", ln, re.I) for ln in self.lines)

    def bullets(self):
        return [ln for ln in self.lines if ln.startswith("•")]

    def again(self, line):
        """Does it happen again and again? A mode repeats when the line offering the modes does."""
        if line.startswith("•"):
            before = [ln for ln in self.lines[:self.lines.index(line)] if not ln.startswith("•")]
            return _repeats(line[1:].strip()) or bool(before) and _repeats(before[-1])
        return _repeats(line)


def _faces(card):
    types = (card.get("type_line") or "").split("//")
    texts = re.split(r"\n//\n", card.get("oracle_text") or "")
    names = card["name"].split("//")
    return [_Face((names[i] if i < len(names) else names[0]).strip(), texts[i] if i < len(texts) else "", t.strip())
            for i, t in enumerate(types)]


def _is_land(face):
    return "Land" in face.type


def _cost(line):
    """The activation cost of "cost: effect", or None. Quoted abilities and modes don't count."""
    m = re.match(r"^([^\"•.]*?):\s", line)
    return m.group(1) if m else None


def _mana(cost):
    total = 0
    for s in re.findall(r"\{([^}]+)\}", cost or ""):
        total += int(s) if s.isdigit() else 0 if s in ("T", "Q", "X", "E") else 1
    return total


def _repeats(line):
    """Does this ability happen again and again? Triggers and abilities that don't use up the card."""
    cost = _cost(line)
    if cost is not None:
        return not re.search(r"sacrifice this|exile this", cost, re.I)
    return bool(re.match(r"((when [^,.]* and )?whenever|at the beginning|once (each|during each) turn)", line, re.I) or
                re.search(r"\b(has|have) \"(whenever|at the beginning)", line, re.I))


# ------------------------------------------------------------------------------------------------------------ lands
def _land(card, faces):
    out, front = {}, faces[0]
    if _is_land(front):
        out["land"] = Tag("land", "a land", "rule")
        if any(re.match(r"this (land|card) enters tapped(?! unless)", ln, re.I) for ln in front.lines):
            out["tapland"] = Tag("tapland", "always enters tapped", "rule")
        fetches = any(re.search(r"search your library for .*" + BASIC, ln, re.I) and "target" not in ln
                      for ln in front.lines)
        if not set(card.get("produced_mana") or []) - {"C"} and not fetches:
            out["colorless_land"] = Tag("colorless_land", "makes no colored mana", "rule")
        return out
    for back in faces[1:]:
        text = " ".join(back.lines)
        if not _is_land(back):
            continue
        weights = primer.load()["skeleton"]["land_weights"]
        if re.search(r"you may pay 3 life", text, re.I):
            out["land"] = Tag("land", "its other side is a land you can pay 3 life to have untapped", "rule",
                              weights["pay_life"])
        elif re.search(r"enters tapped", text, re.I):
            out["land"] = Tag("land", "its other side is a land that enters tapped", "rule", weights["tapped"])
            out["tapland"] = Tag("tapland", "its land side always enters tapped", "rule")
    return out


# ------------------------------------------------------------------------------------------------------------- ramp
ADD = re.compile(r"\badds? (\{|" + N + r" mana|an amount of|an additional|mana equal)", re.I)
LAND_RAMP = re.compile(r"search your library for .*\b" + BASIC + r"s?\b.*onto the battlefield|"
                       r"put .*\bland cards?\b.*onto the battlefield|"
                       r"return .*\bland cards?\b.*to the battlefield|"
                       r"land card, (you may )?put it onto the battlefield", re.I)
EXTRA_LAND = re.compile(r"you may play (an|two|three|any number of) additional lands?", re.I)
TREASURE = re.compile(r"(?<!opponent )\bcreates?\b.*\btreasure tokens?", re.I)
GROWS = re.compile(r"for each|where x is|equal to|\bx mana", re.I)


def _ramp_line(line):
    if re.search(r"(its|that land's|that (creature|permanent|spell)'s) (controller|owner) (may search|creates|adds)",
                 line, re.I) and "tapped for mana" not in line.lower():
        return None
    cost = _cost(line) or ""
    if re.match(r"if you would create", line, re.I) or re.search(r"sacrifice (a|any number of) lands?", line, re.I) or \
            re.search(r"enchanted land has", line, re.I):
        return None  # doubles what you make, trades a land for a land, or only changes a land's color
    if _mana(cost) and re.search(r"\badd (one mana|\{[^}]\}(?!\{))", line, re.I) and not GROWS.search(line):
        return None  # pays one to make one
    made = re.search(r"\bcreates?\b[^\"]*\"[^\"]*\"", line, re.I)
    if made and ADD.search(made.group(0)):
        return "treasure" if _repeats(line) else None
    if ADD.search(line):
        return "mana"
    if LAND_RAMP.search(line):
        return "land"
    if TREASURE.search(line) and not re.search(r"(target|each) (opponent|player) creates", line, re.I):
        return "treasure"
    return None


def effective_mv(card):
    """What the card's ramp costs to use: its own cost, or its activation when that's higher (Wayfarer's Bauble)."""
    mv = card.get("cmc") or 0
    costs = [_mana(_cost(ln)) for f in _faces(card)[:1] for ln in f.lines if _ramp_line(ln) and _cost(ln)]
    return max(mv, min(costs)) if costs else mv


def _ramp(card, faces, tagger):
    front, land = faces[0], _is_land(faces[0])
    found = [(ln, _ramp_line(ln)) for ln in front.lines if _ramp_line(ln)]
    if any(re.match(r"as an additional cost.*sacrifice a land", ln, re.I) for ln in front.lines):
        found = []
    for ln, what in found:
        cost = _cost(ln) or ""
        add = ADD.search(ln)
        grows = bool(add and GROWS.search(ln[add.start():].split(".")[0]))
        if land and not grows and not (
                re.search(r"sacrifice (?!this)\w+", cost, re.I) and re.search(r"add \{.\}\{.\}", ln, re.I)):
            continue
        if grows and what == "mana":
            why = "its mana grows with your board"
        elif what == "mana" and re.search(r"sacrifice (?!this)\w+", cost, re.I):
            why = "it makes mana every time you sacrifice something"
        elif what == "mana" and re.search(r"tap (an|two|\w+) untapped", cost, re.I):
            why = "its mana grows with your board"
        elif what == "mana" and not land and (front.spell or re.search(r"sacrifice this", cost, re.I)):
            why = "a one-time burst of mana"
        elif what == "mana" and re.match(r"whenever", ln, re.I) and not re.search(r"tapped? .*for mana", ln, re.I):
            why = "it makes mana each time something happens"
        elif what == "treasure":
            why = "it keeps making Treasures" if front.again(ln) else "a burst of Treasures"
        else:
            continue
        single = what == "treasure" and not front.again(ln) and not re.search(
            r"creates? (two|three|four|five|x|that many|\d+|a number of)\b", ln, re.I)
        return {"ramp_explosive": Tag("ramp_explosive", "a single Treasure, once" if single else why,
                                      "uncertain" if single else "rule")}
    if land:
        return {}
    has_tag = tagger & {"ramp", "mana-rock", "mana-dork", "land-ramp"}
    if found:
        why, sure = ("makes mana" if found[0][1] == "mana" else "puts extra lands into play"), "rule"
    elif any(EXTRA_LAND.search(ln) for ln in front.lines):
        why, sure = "lets you play extra lands", "uncertain"
    elif has_tag and not front.lines:
        why, sure = "Scryfall's community tags call it ramp", "tagger"
    elif tagger & {"mana-rock", "mana-dork"}:
        why, sure = "Scryfall's community tags call it ramp, but its text doesn't say so plainly", "uncertain"
    else:
        return {}
    key = "ramp_early" if effective_mv(card) <= 2 else "ramp_scaling"
    return {key: Tag(key, "%s at %g mana" % (why, effective_mv(card)), sure)}


# --------------------------------------------------------------------------------------------------- card advantage
DRAW = re.compile(r"\b(?:you )?(?:may )?draws? " + N + r"(?: additional)? cards?\b|\bdraws? cards equal", re.I)
IMPULSE = re.compile(r"exile the top " + N + r"? ?cards? of your library.*you may (?:play|cast)", re.I)
INTO_HAND = re.compile(r"put " + N + r" of (?:them|those cards) into your hand", re.I)
RETURN = re.compile(r"return .*\bfrom your graveyard to (?:the battlefield|your hand)|"
                    r"\bcards? in (?:your|a) graveyard\b.*\breturn (?:it|them|that|those|the chosen)\b|"
                    r"return enchanted creature card to the battlefield|"
                    r"put .*\bfrom (?:your|a) graveyard onto the battlefield", re.I)
OWN_ENGINE = re.compile(r"you control|equipped creature|enchanted creature|you cast|you sacrifice|you attack|"
                        r"whenever you gain|deals? combat damage|another creature|creatures? dies?|enters under|"
                        r"sacrifice (?:a|an|another|two)", re.I)


def _count(word):
    w = (word or "a").lower()
    return int(w) if w.isdigit() else NUMBER.get(w, 1)


def _net_cards(line):
    """(cards this ability nets, what it says). 0 when it only filters."""
    if re.search(r"if you would draw|whenever you draw|if an opponent would draw", line, re.I) and not \
            re.search(r"whenever you draw[^,]*, .*\bdraw", line, re.I):
        return 0
    ours = re.search(r"one of your opponents, its controller may draw", line, re.I)
    line = re.sub(r"^(whenever|when|at) [^,]*, ", "", line, flags=re.I)
    if not ours and re.search(r"(target opponent|each opponent|that player|its controller|an opponent) (may )?draws?",
                              line, re.I) and not re.search(r"\byou (may )?draw", line, re.I):
        return 0
    if re.search(r"put this (card|artifact|creature|enchantment) on (the )?(top|bottom)", line, re.I):
        return 0
    got = 0
    for m in DRAW.finditer(line):
        before = line[:m.start()].lower()
        if re.search(r"whenever (you|an opponent|a player)\s*$", before):
            continue
        got += _count(m.group(1)) if m.group(1) else 5  # "cards equal to": built to be big
        if re.match(r" for each", line[m.end():], re.I):
            got += 1
    if re.search(r"put one (of those )?piles? into your hand|put one pile into your hand", line, re.I):
        got += 2
    m = IMPULSE.search(line)
    if m:
        got += _count(m.group(1))
    m = INTO_HAND.search(line)
    if m:
        got += _count(m.group(1))
    if not got and "search" not in line.lower() and "top" in line.lower() and \
            re.search(r"put (that|those|the revealed) cards? into your hand", line, re.I):
        got = 1
    m = re.search(r"search your library for up to " + N + r" [^.]*cards", line, re.I)
    if m and "battlefield" not in line and re.search(r"into your hand", line, re.I):
        got += _count(m.group(1))
    if not got:
        return 0
    lost = re.search(r"(?:discard|put) " + N + r" cards?(?: from your hand (?:on|into|back))?", line, re.I)
    if lost and lost.group(0).lower().startswith("put") and "from your hand" not in lost.group(0).lower():
        lost = None
    return got - (_count(lost.group(1)) if lost and not re.search(r"discard your hand", line, re.I) else 0)


def _cards(card, faces, tagger):
    face = faces[0]
    if card["name"] == "Sylvan Library":
        return {"ca_independent": Tag("ca_independent", "counts only if you'll pay the life to keep the cards",
                                      "uncertain")}
    for ln in face.lines:
        n = _net_cards(ln)
        repeats = face.again(ln)
        if n < (1 if repeats else 2):
            continue
        sac = any(re.match(r"as an additional cost.*sacrifice", x, re.I) for x in face.lines)
        what = "draws cards again and again" if repeats else "nets %s cards" % (n if n < 8 else "several")
        if (OWN_ENGINE.search(ln) or sac) and not re.search(r"opponent (casts|draws|controls)", ln, re.I):
            return {"ca_engine": Tag("ca_engine", what + " from what your deck does", "rule")}
        return {"ca_independent": Tag("ca_independent", what + " on its own", "rule")}
    for ln in face.lines:
        if RETURN.search(ln):
            many = re.search(r"(return|choose) (all|each|up to (two|three|four|x)|two|three|four|x) ", ln, re.I)
            if many or (_repeats(ln) and not re.search(r"return this card", ln, re.I)) or \
                    re.search(r"enters or attacks", ln, re.I):
                return {"ca_rebuild": Tag("ca_rebuild", "brings back more than one card", "rule")}
    if any(re.search(r"each player's draw step, .*draws|whenever a player [^,]*, that player draws", ln, re.I)
           for ln in face.lines):
        return {"ca_independent": Tag("ca_independent", "draws for you, and for everyone else", "uncertain")}
    if any(re.search(r"become the monarch|take the initiative", ln, re.I) for ln in face.lines):
        return {"ca_independent": Tag("ca_independent", "extra cards from the monarch or the initiative", "rule")}
    if "repeatable-draw" in tagger and not any(DRAW.search(ln) for ln in face.lines):
        return {"ca_independent": Tag("ca_independent", "Scryfall's community tags say it keeps drawing cards",
                                      "uncertain")}
    return {}


# ------------------------------------------------------------------------------------------------------- disruption
THEIRS = r"(?!s? you control)(?!s? you own)"
TARGETED = re.compile(
    r"\b(destroy|exile|return|counter|gain control of) (up to \w+ |any number of )?(other |another )?target "
    r"(?!.{0,60}\b(you control|you own|your graveyard)\b)|"
    r"\bcounter (up to one )?target [^.]*(spell|ability)|target [^.]*\bgets -\w+/-\w+|"
    r"damage [^.]*\bto (any target|up to \w+ target|(another )?target [^.]*(creature|planeswalker|permanent))|"
    r"damage [^.]*divided as you choose|"
    r"target (opponent|player) sacrifices|"
    r"(shuffles?|puts?) target [^.]*(library)|"
    r"owner of target [^.]*(shuffles|puts)|\bfights? (up to \w+ |another )?target|"
    r"exile target (player|opponent)'s graveyard|exile each [^.]*with the most votes", re.I)
OWN_ONLY = re.compile(r"target [^.,]*\b(you control|you own|your graveyard)\b", re.I)
MASS = [
    ("wipe", re.compile(r"(destroy|exile) (all|each) (other )?[^.]*(creature|nonland|permanent|artifact|enchantment|"
                        r"planeswalker)(?! cards?)|-\w+/-[1-9xy] counters? on each [^.]*creature|"
                        r"creatures that aren't [^.]* get -\w+/-[1-9xy]|\b(all|each|other)\b (other )?(non[\w-]+ )?creatures?[^.:]* gets? (twice )?-\w+/-[1-9xy]|"
                        r"damage [^.]*to each (other |attacking |opponent and each |player and each |non[\w-]+ )*"
                        r"(creature|nonland|permanent)|return (all|each) [^.]*to (their|its) owner[^.]*(hand|library)|"
                        r"sacrifices? (all (other )?(creatures|nonland|permanents)|the rest)|(destroy|exile) the rest|"
                        r"creatures (your opponents|you don't) control get -\w+/-[1-9xy]", re.I),
     "clears the table's boards"),
    ("edict", re.compile(r"each (other player|opponent|player) sacrifices", re.I), "makes every opponent sacrifice"),
    ("each", re.compile(r"for each (opponent|player)[^.]*target|target [^.]*each (opponent|player) controls", re.I),
     "answers a card from each opponent"),
    ("goad", re.compile(r"goad (all|each)|all creatures (attack|block) ", re.I), "turns opponents on each other"),
    ("fog", re.compile(r"prevent all (combat )?damage that would be dealt( this turn| by| to you|\.)", re.I),
     "stops a whole attack"),
    ("graveyards", re.compile(r"exile (all|each) (opponent's |player's )?(cards from all )?graveyards?|"
                              r"exile all cards from all graveyards|"
                              r"would be put into (a|an opponent's) graveyard[^.]*exile", re.I),
     "empties every opponent's graveyard"),
    ("tax", re.compile(r"can't attack (you|you or planeswalkers you control) unless|"
                       r"(spells|abilities)[^.]*(your opponents|players?)?[^.]*cost \{?\w+\}? more to (cast|activate)|"
                       r"(activated abilities of|players|your opponents|each opponent|each player|opponents)[^.]*can't|"
                       r"(creatures|lands|artifacts|permanents)[^.]*(your opponents|players) control enter[^.]* tapped|"
                       r"creatures entering( or dying)? [^.]*don't cause|would cost less than \w+ mana|"
                       r"if an opponent would (search|draw|create|cast)|control your opponents while|"
                       r"players skip their|(don't|doesn't) untap during (their|its) (controllers?'s?|controllers') untap", re.I),
     "slows opponents on their own turns"),
]
SILENCE = re.compile(r"opponents can't cast spells (this turn|during your turn)|"
                     r"during your turn, [^.]*opponents", re.I)
OWN_SIDE = re.compile(r"cost \{?\w+\}? more to cast\b.*\byou cast\b|^this spell|can't be (blocked|countered|regenerated|"
                      r"sacrificed|the target)|can't (gain|pay|have|win|lose)\b|can't block|(target|that) player can't", re.I)


def _mass(face):
    for line in face.lines:
        ln = re.sub(r"\bthis (artifact|enchantment|creature|planeswalker|permanent|land)\b", "this card", line,
                    flags=re.I)
        if SILENCE.search(ln) or re.search(r"destroy all lands|with the most votes", ln, re.I):
            continue
        for kind, rx, why in MASS:
            if not rx.search(ln) or kind == "tax" and OWN_SIDE.search(ln):
                continue
            if kind == "wipe" and re.search(r"all (cards from all )?graveyards", ln, re.I) and not ln.startswith("•"):
                continue
            hit = rx.search(ln)
            if kind == "wipe" and (re.match(r"s? you control", ln[hit.end():], re.I) or
                                   re.search(r"creatures you control", hit.group(0), re.I)):
                continue
            end = ln.find(".", hit.end())
            yield kind, line, why, ln[hit.start():end if end > 0 else None]


def _disruption(card, faces, tagger):
    out, face = {}, faces[0]
    if card["name"] == "Teferi's Protection":
        return {"mass": Tag("mass", "blanks a whole turn for every opponent", "rule")}
    mass = list(_mass(face))
    if mass:
        _, ln, why, _ = mass[0]
        modes = face.bullets()
        loyalty = re.match(r"[−-]\d+:", ln)
        sure = "uncertain" if loyalty or modes and ln in modes and sum(x in [m[1] for m in mass] for x in modes) < len(modes) \
            else "rule"
        out["mass"] = Tag("mass", why, sure)
        wipes = [x for k, _, _, x in mass if k == "wipe" and re.search(r"creature|nonland permanents?|"
                                                                       r"(all|each) (colored |other )?permanents?|"
                                                                    r"the rest|all other", x, re.I)
                 and not re.search(r"chosen this way", x, re.I)]
        if wipes:
            small = all(re.search(r"-1/-1|\b1 damage|(power|toughness|mana value) \w+ or (less|greater)|attacking|blocking|\btapped creatures|entered this turn", x) for x in wipes)
            conf = "uncertain" if small else sure
            out["reset"] = Tag("reset", "clears creatures off opponents' boards", conf)
            if not all(re.search(r"^return|\breturn (all|each)", x, re.I) for x in wipes):
                out["creature_wipe"] = Tag("creature_wipe", "kills creatures across the table", conf)
        return out

    hits = [ln for ln in face.lines if TARGETED.search(ln) and not re.match(r"tap target", ln, re.I)
            and not re.search(r"\btap (up to \w+ )?target", ln, re.I)
            and not (OWN_ONLY.search(ln) and not re.search(r"(don't|doesn't) control|opponent|\bfights?\b|any target|\bcounter |gets -|"
                                                           r"damage", ln, re.I))]
    if any(re.search(r"target [^.]*card[^.]*from your graveyard|target card from your graveyard", ln, re.I)
           for ln in hits):
        hits = [ln for ln in hits if "your graveyard" not in ln]
    hits = [ln for ln in hits if not re.search(r"exile [^.]*target .*return (it|that card|them|those cards) to the "
                                               r"battlefield", ln, re.I)]
    phasing = [ln for ln in face.lines if re.search(r"\btarget [^.]*\bphases? out", ln, re.I)
               and not re.search(r"target [^.]*you control[^.]*phases? out", ln, re.I)]
    sure, why = "rule", "answers one of their cards"
    if not hits and phasing:
        hits, sure, why = phasing, "uncertain", "can phase out one of their creatures, or save one of yours"
    if not hits:
        if tagger & {"spot-removal", "counterspell", "creature-removal", "artifact-removal", "enchantment-removal"} \
                and not any(OWN_ONLY.search(ln) for ln in face.lines):
            sure = "uncertain" if face.lines else "tagger"
            out["targeted"] = Tag("targeted", "Scryfall's community tags call it removal", sure)
            if face.instant:
                out["targeted_instant"] = Tag("targeted_instant", "instant speed", sure)
        return out
    text = " ".join(hits)
    modes = face.bullets()
    if any(re.match(r"overload", ln, re.I) for ln in face.lines):
        sure, why = "uncertain", "removal you can pay more for to hit the whole table; counted once, as removal"
    elif modes and any(h in modes for h in hits) and any(m not in hits for m in modes):
        sure, why = "uncertain", "removal is one of its modes"
    elif re.search(r"copies of that (creature|permanent)", " ".join(face.lines), re.I):
        sure, why = "uncertain", "it can kill their creature or copy yours"
    elif re.search(r"gain control of target", text, re.I):
        why = "takes one of their cards"
    out["targeted"] = Tag("targeted", why, sure)

    def detail(key, reason):
        out[key] = Tag(key, reason, sure)
    if face.instant or any(_cost(ln) is not None and not re.search(r"only as a sorcery|only any time you could cast a "
                                                                   r"sorcery", ln, re.I) for ln in hits):
        detail("targeted_instant", "instant speed")
    text = re.sub(r"\bthis (artifact|enchantment|creature|planeswalker|permanent|land)", "this card", text, flags=re.I)
    types = set(re.findall(r"artifact|enchantment|creature|planeswalker|permanent|land\b", text.lower()))
    nonland = re.search(r"nonland permanent", text, re.I)
    if types & {"artifact", "enchantment", "permanent"} and not re.search(r"nonartifact", text):
        detail("targeted_artench", "answers artifacts or enchantments")
    if re.search(r"target (nonbasic |basic )?lands?\b(?! cards?)|\bor (nonbasic )?land\b|target permanent", text, re.I) and not nonland and not \
            re.search(r"mana value \d+ or greater", text, re.I):
        detail("targeted_land", "answers a land")
    if re.search(r"from (a|a single|target player's|an opponent's) graveyard|graveyard", text, re.I) and \
            re.search(r"exile", text, re.I):
        detail("targeted_graveyard", "answers a graveyard")
    if not face.spell or not re.search(r"counter target", text, re.I):
        if ("permanent" in types or len(types - {"land"}) >= 3) and 3 <= (card.get("cmc") or 0) <= 4:
            detail("targeted_catchall", "answers almost any kind of permanent")
    return out


# -------------------------------------------------------------------------------------------- protection, recursion
SHIELD = r"(hexproof|shroud|indestructible|ward\b|protection from|phases? out)"
PROTECT = re.compile(r"((creatures?|permanents?|planeswalkers?|artifacts?|enchantments?|lands?|commanders?|\bothers?)"
                     r"[^.]*you control|\b\w+s you control|equipped creature|enchanted creature|^all creatures|"
                     r"target [^.]*(creature|permanent)|"
                     r"^you (have|gain)|all permanents you control)", re.I)


def _protection(card, faces):
    out, face = {}, faces[0]
    if card["name"] == "Teferi's Protection":
        return {"protection": Tag("protection", "phases your whole board out and locks your life total", "rule")}
    for ln in face.lines:
        if re.search(r"choose new targets for target", ln, re.I):
            out["protection"] = Tag("protection", "redirects what would hurt you", "rule")
        elif SILENCE.search(ln):
            out["protection"] = Tag("protection", "keeps opponents quiet on your turn", "rule")
        elif re.search(r"counter target (?!.*(activated|triggered) ability only)", ln, re.I) and "spell" in ln:
            out["protection"] = Tag("protection", "counters what would hurt you", "rule")
        elif re.search(r"target creature\. (it|that creature) phases out|you control phases? out", ln, re.I):
            out["protection"] = Tag("protection", "phases your side out of the way", "rule")
        elif re.search(r"\btarget [^.]*\bphases? out", ln, re.I):
            out["protection"] = Tag("protection", "can phase one of your creatures out of the way", "uncertain")
        elif PROTECT.search(ln) and re.search(r"\b(gains?|have|has|phases?)\b[^.]*" + SHIELD, ln, re.I) and not \
                re.search(r"(opponents?|don't) control[^.]*(lose|have)", ln, re.I):
            own = re.search(r"you control|equipped|enchanted|^you ", ln, re.I)
            out["protection"] = Tag("protection", "shields your side" if own else "can shield one of your creatures",
                                    "rule" if own or not re.search(r"phases out", ln, re.I) else "uncertain")
        elif re.search(r"exile (any number of |up to \w+ )?(other )?target [^.]*you control[^.]*(, then|\.) ?(then )?"
                       r"return", ln, re.I) and face.instant:
            out["protection"] = Tag("protection", "can blink your card out of the way of removal", "uncertain")
        elif re.search(r"prevent all [^.]*damage[^.]*creatures you control|regenerate (target|each)", ln, re.I):
            out["protection"] = Tag("protection", "keeps your creatures alive", "rule")
        if "protection" in out:
            break
    for ln in face.lines:
        if RETURN.search(ln) and not re.search(r"return this card", ln, re.I):
            out["recursion"] = Tag("recursion", "brings cards back from your graveyard", "rule")
        if re.search(r"put (there|into [^.]*graveyard) from the battlefield this turn|"
                     r"return [^.]*died this turn|"
                     r"enchanted [^.]*dies[^.]*return (that card|it)|"
                     r"gains? \"when this creature dies, return it", ln, re.I):
            out["recursion"] = Tag("recursion", "rebuilds your board after a wipe", "rule")
            out.setdefault("protection", Tag("protection", "insurance against a wipe", "uncertain"))
    return out


# ---------------------------------------------------------------------------------------------------------- closing
HURTS = re.compile(r"(each opponent|target opponent|target player|each player|that player|defending player)"
                   r"[^.]* loses? (\w+|half|life)|(damage)[^.]* to (each opponent|target opponent|target player|"
                   r"each player|that player|any target|target player or planeswalker)|"
                   r"an opponent [^.]*, (they|that player) loses? \w+ life|"
                   r"(opponent|player)s? loses? the game|you win the game", re.I)
REACH = re.compile(r"(creatures you control|equipped creature|enchanted creature|target creature|attacking creatures)"
                   r"[^.]*(trample|flying|menace|double strike|can't be blocked|shadow|fear\b|intimidate|horsemanship)",
                   re.I)
SCALING = re.compile(r"equal to|that much|for each|\bx\b|half|double", re.I)


def _closing(card, faces, removal, profile=None):
    out, face = {}, faces[0]

    def close(why, team, finish=None, sure="rule"):
        out.setdefault("closer", Tag("closer", why, sure))
        if team:
            out.setdefault("closer_team", Tag("closer_team", why, sure))
        if finish:
            out.setdefault("finisher", Tag("finisher", why, finish))
    for ln in face.lines:
        if re.search(r"you win the game|(opponent|player)s? loses? the game", ln, re.I) and not \
                re.search(r"can't (win|lose)|you lose the game", ln, re.I):
            close("wins the game outright", True, "rule")
        elif re.search(r"additional combat phase", ln, re.I):
            close("gives you another attack", True, "uncertain")
        elif re.search(r"creatures you control[^.]*get \+(x|\d+)/\+(x|\d+)", ln, re.I) and \
                re.search(r"trample|flying|double strike|can't be blocked", ln, re.I):
            big = re.search(r"\+x/\+x|\+[3-9]/", ln, re.I)
            close("makes your whole team big and hard to block", True, "rule" if big else "uncertain")
        elif REACH.search(ln) and not re.search(r"(don't|opponents?) control", ln, re.I):
            team = bool(re.search(r"creatures you control|attacking creatures", ln, re.I))
            close("helps your %s get through" % ("team" if team else "attacker"), team,
                  "uncertain" if team and re.search(r"double strike", ln, re.I) else None)
        elif HURTS.search(ln) and not re.search(r"target player draws", ln, re.I):
            spot = re.search(r"any target|target creature", ln, re.I)
            if spot and removal and not _repeats(ln):
                # A burn spell is removal. A burn deck (P2) counts it again when it can go to a player (primer A4).
                if profile == "P2" and re.search(r"any target", ln, re.I):
                    close("burn that can also hit a player", False)
                continue
            team = bool(re.search(r"each (opponent|player)|an opponent [^.]*, (they|that player)", ln, re.I))
            finish = None
            if SCALING.search(re.sub(r"you gain [^.]*(this way|that much life)", "", ln, flags=re.I)):
                finish = "rule" if team or re.search(r"(opponent|player) loses life equal", ln, re.I) else "uncertain"
            close("hurts opponents without attacking", team, finish)
    if any(re.search(r"(destroy|exile|return) (all|each) [^.]*(you don't|your opponents) control", ln, re.I)
           for ln in face.lines):
        close("clears the way for your team", True)
    return out


def _other(card, faces, tagger, got, profile=None):
    out, face, land = {}, faces[0], _is_land(faces[0])
    core = primer.load()
    for ln in face.lines:
        cost = _cost(ln)
        spend = _mana(cost) + 3 * ("{X}" in cost) if cost else 0
        # An ability that taps the card works once a turn, so it has to take real mana to count.
        if spend >= ((2 if land else 3) if "{T}" in (cost or "") else 1) and not ADD.search(ln) and not re.search(
                r"sacrifice|exile this|discard this|from your graveyard|exhaust", cost, re.I) and not \
                re.search(r"only once|monstrosity|adapt \d|becomes? an? artifact creature", ln, re.I):
            out["mana_sink"] = Tag("mana_sink", "an ability you can pay for again and again", "rule")
    if "{X}" in (card.get("mana_cost") or ""):
        out["mana_sink"] = Tag("mana_sink", "costs as much as you can spend", "rule")
    if card["name"].split(" //")[0] in core["game_changers"]["tutors"]:
        out["tutor"] = Tag("tutor", "on WotC's list of the strongest tutors", "rule")
    for ln in face.lines:
        m = re.search(r"search your library (?:and/or graveyard )?for ([^.]*)", ln, re.I)
        if m and not land and not re.search(r"\b(basic|lands?|plains|island|swamp|mountain|forest)\b",
                                            m.group(1).split(",")[0], re.I):
            out["tutor"] = Tag("tutor", "finds a card you choose", "rule")
            if re.match(r"(a|up to \w+|one) cards?\b", m.group(1), re.I):
                out["closer"] = Tag("closer", "can go find a card that wins", "uncertain")
    if "extra-turn" in tagger or any(re.search(r"takes? (an|two|x) extra turns?", ln, re.I) for ln in face.lines):
        out["extra_turn"] = Tag("extra_turn", "takes an extra turn", "rule")
    if "mass-land-denial" in tagger or any(re.search(r"destroy all lands", ln, re.I) for ln in face.lines):
        said = any(re.search(r"(destroy|exile|return) all [^.]*\blands\b|lands? [^.]*don't untap|nonbasic lands are|"
                             r"can't untap more than|skip their untap|each player sacrifices [^.]*\blands\b", ln, re.I)
                   and not re.match(r"[−-]\w+:", ln) for ln in face.lines)
        out["land_denial"] = Tag("land_denial", "keeps the table off its lands", "rule" if said else "uncertain")
    cycler = any(re.match(r"(basic )?(land|plains|island|swamp|mountain|forest)cycling \{[^}]\}$", ln, re.I)
                 for ln in face.lines)
    mv = card.get("cmc") or 0
    draws = any(DRAW.search(ln) and not re.search(r"whenever you draw|if you would draw", ln, re.I)
                for ln in face.lines)
    if cycler:
        out["cheap_draw_ramp"] = Tag("cheap_draw_ramp", "one mana turns it into a land", "rule")
    elif not land and mv <= 2 and ("ramp_early" in got or draws):
        out["cheap_draw_ramp"] = Tag("cheap_draw_ramp", "cheap draw or ramp, so you need fewer lands", "rule")
    if not land and 1 <= mv <= 2 and "{X}" not in (card.get("mana_cost") or "") and not {"targeted", "mass"} & set(got) and \
            ("Instant" not in face.type or profile == "P4" and draws):  # a spell deck's cantrip is a play (A4)
        out["proactive"] = Tag("proactive", "something to do on turn one or two", "rule")
    return out


# --------------------------------------------------------------------------------------------------- archetype jobs
DIES = re.compile(r"whenever [^.]*\b(dies|die|is put into a graveyard from the battlefield|you sacrifice)\b", re.I)


def _aristocrats(card, faces):
    out, face = {}, faces[0]
    creature = "Creature" in face.type

    def put(name, why, sure="rule"):
        out.setdefault("bucket:" + name, Tag("bucket:" + name, why, sure))
    for ln in face.lines:
        cost = _cost(ln) or ""
        if re.search(r"sacrifice (a|an|another|x|two|three|one or more|any number of) [^:]*(creature|permanent|token)",
                     cost, re.I):
            free = not _mana(cost) and "{T}" not in cost
            put("outlets", "sacrifices creatures %s" % ("for free" if free else "whenever you pay for it"))
        if DIES.search(ln) and not re.search(r"whenever (this creature|this card) dies|opponent controls dies|"
                                             r"you don't control dies", ln, re.I):
            if re.search(r"triggers an additional time", ln, re.I):
                put("enhancers", "makes death triggers happen again")
            else:
                put("payoffs", "rewards you when creatures die")
        elif re.search(r"(dying|dies)[^.]*triggers? an additional time", ln, re.I) or \
                re.search(r"twice that many[^.]*tokens|that many plus one[^.]*token", ln, re.I):
            put("enhancers", "multiplies your engine")
        if re.search(r"(?<!opponent )(?<!player )\bcreate\b[^.]*\bcreature tokens?", ln, re.I):
            put("bodies", "makes creatures to sacrifice")
        if creature and re.search(r"when(ever)? this (creature|card) dies|this card from your graveyard( to|\b)|"
                                  r"^(undying|persist|afterlife)\b", ln, re.I):
            put("bodies", "a creature that's happy to die")
    return out


BUCKETS = {"aristocrats": _aristocrats}


def _double_dips(face, got, profile):
    """What one kind of deck counts twice (primer A4). The other profiles' pairs hold for every deck and are already
    tagged: counterspells protect, rituals and burst ramp are plan cards, evasion closes, shields protect."""
    out = {}
    ramp = got.get("ramp_early") or got.get("ramp_scaling")
    if profile == "P3" and ramp and re.match(r"(puts extra lands|lets you play extra lands)", ramp.why):
        out["landfall"] = Tag("landfall", "land ramp that also sets off your landfall", ramp.confidence)
    if profile == "P5" and "protection" not in got and any(
            kind == "tax" and re.search(r"can't attack|more to (cast|activate)", hit, re.I) for kind, _, _, hit in _mass(face)):
        out["protection"] = Tag("protection", "slows what's aimed at you, so it protects your life total", "rule")
    return out


def tag(cdb, card, module=None, overrides=None, profile=None):
    """{key: Tag} for one card. `module` adds the archetype's own jobs; `overrides` {key: bool} is the player's word.
    `profile` (P1-P7) adds what that kind of deck counts twice (primer A4)."""
    faces, tagger = _faces(card), cdb.tags.get(card["oracle_id"], set())
    out = _land(card, faces)
    # Every half you can cast is read: adventures, split cards, spells on the back. A transformed side isn't cast.
    castable = [[f] for f in faces if f is faces[0] or f.spell]
    for half in castable:
        got = _ramp(card, half, tagger)
        if not _is_land(half[0]):
            got.update(_cards(card, half, tagger))
        got.update(_disruption(card, half, tagger))
        got.update(_protection(card, half))
        if not _is_land(half[0]):
            for k, t in _closing(card, half, "targeted" in got, profile).items():
                got.setdefault(k, t)
        got.update(_double_dips(half[0], got, profile))
        for k, t in got.items():
            if k not in out or out[k].confidence == "uncertain":
                out[k] = t
    for k, t in _other(card, faces, tagger, out, profile).items():
        out.setdefault(k, t)
    if profile == "P7" and "tutor" in out:
        out.setdefault("closer", Tag("closer", "can go find a combo piece", "rule"))
    if module and module["key"] in BUCKETS and "Basic" not in (card.get("type_line") or ""):
        out.update(BUCKETS[module["key"]](card, faces))
    landfall = out.pop("landfall", None)
    for k, yes in (overrides or {}).items():
        if yes:
            for detail in [x for x in out if x.startswith(k + "_")]:
                out[detail] = dataclasses.replace(out[detail], confidence="confirmed")
            out[k] = Tag(k, "you confirmed it", "confirmed", out[k].weight if k in out else 1.0)
        else:
            for gone in [x for x in out if x == k or k in ("targeted", "ramp", "closer") and x.startswith(k + "_")]:
                del out[gone]
            if k == "mass":
                out.pop("reset", None)
                out.pop("creature_wipe", None)
    if "plan" not in (overrides or {}):
        side = [k for k in out if k in PLAN_SIDE or k.startswith("bucket:")]
        if not side and landfall:
            out["plan"] = Tag("plan", landfall.why, landfall.confidence)
        elif side:
            out["plan"] = Tag("plan", out[side[0]].why, out[side[0]].confidence)
        elif not _is_land(faces[0]) and not NOT_PLAN & set(out):
            out["plan"] = Tag("plan", "a card for your theme, not upkeep", "rule")
    return out


def overrides_path(owner=None):
    """Where one person's card answers are kept: their own file, or the one-person file for "local"."""
    if owner in (None, "local"):
        return OVERRIDES_PATH
    if not re.match(r"^u[0-9a-f]{16}$", owner):
        raise ValueError("That account isn't valid.")
    return os.path.join(DATA, "user", "card_tags", owner + ".json")


class Overrides:
    """What the player confirmed about a card, kept for every deck: {oracle id: {"name", "tags": {key: bool}}}."""

    def __init__(self, path=None):
        self.path, self.data = path or OVERRIDES_PATH, {}
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as f:
                self.data = json.load(f)

    def get(self, oracle_id):
        return dict(self.data.get(oracle_id, {}).get("tags", {}))

    def set(self, card, key, value):
        jobs = {"bucket:" + b for m in primer.modules() for b in primer.load_module(m)["buckets"]}
        key = "bucket:" + key if "bucket:" + key in jobs else key
        if key not in KEYS | jobs:
            raise ValueError("I don't know a job called %r. Try one of: %s."
                             % (key, ", ".join(sorted(KEYS) + sorted(j[7:] for j in jobs))))
        mine = self.data.setdefault(card["oracle_id"], {"name": card["name"], "tags": {}})["tags"]
        if value is None:  # take the answer back
            mine.pop(key, None)
        else:
            mine[key] = bool(value)
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=1, ensure_ascii=False)
        os.replace(self.path + ".tmp", self.path)
