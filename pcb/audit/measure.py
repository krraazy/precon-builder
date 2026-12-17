"""Measure a tagged deck against its target sheet: one Metric per checklist line, each listing the cards behind it."""
import collections
import dataclasses
import re

from . import names, primer
from .tags import effective_mv

COLORS = {"W": "white", "U": "blue", "B": "black", "R": "red", "G": "green"}
BASICS = {"plains": "W", "island": "U", "swamp": "B", "mountain": "R", "forest": "G"}
COST_WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six or more"}
CA = ("ca_engine", "ca_independent", "ca_rebuild")
JOBS = [("land", "land", ("land",)), ("ramp", "ramp", ("ramp_early", "ramp_scaling")), ("cards", "card advantage", CA),
        ("targeted", "removal", ("targeted",)), ("mass", "table-wide effect", ("mass",)), ("plan", "plan", ("plan",))]


@dataclasses.dataclass
class Metric:
    """status: ON, LOW, HIGH, VIOLATION or NOT MEASURED. depends_on: cards the player should confirm, because the
    status would change without them. by_mv: the counted spells at each cost, 1 to 6 (free ones under 1, 6 = six up)."""
    key: str
    label: str
    group: str
    value: float
    target: primer.Target
    status: str
    cards: list = dataclasses.field(default_factory=list)
    depends_on: list = dataclasses.field(default_factory=list)
    odds: str = None
    note: str = ""
    by_mv: dict = dataclasses.field(default_factory=dict)


@dataclasses.dataclass
class _Item:
    name: str
    qty: int
    card: dict
    mv: float
    tags: dict

    def has(self, *keys):
        return next((self.tags[k] for k in keys if k in self.tags), None)

    @property
    def spell(self):
        """Counted on the curve: everything but a card that's only a land. A spell-land is both."""
        return "Land" not in self.card["type_line"].split("//")[0]


def card_mv(card):
    """What a card costs to play. Split cards and Rooms are listed at both halves added up; you pay for one."""
    types, costs = card["type_line"].split("//"), (card.get("mana_cost") or "").split("//")
    if len(types) == 2 == len(costs) and all(re.search(r"Instant|Sorcery|Room", t) for t in types) and \
            "Adventure" not in card["type_line"]:
        return min(sum(int(s) if s.isdigit() else 0 if s == "X" else 1 for s in re.findall(r"\{([^}]+)\}", c))
                   for c in costs)
    return card.get("cmc") or 0


def _items(deck, tagged):
    return [_Item(e.card["name"], e.qty, e.card, card_mv(e.card), tagged.get(e.card["name"], {}))
            for e in deck.entries]


def _total(items):
    return sum(i.qty for i in items)


def _average(items):
    spells = [i for i in items if i.spell]
    return round(sum(i.mv * i.qty for i in spells) / _total(spells), 2) if spells else 0


def stats(deck, tagged):
    """(average mana value of the spells, cheap draw and ramp): what the land target depends on."""
    items = _items(deck, tagged)
    return _average(items), _total([i for i in items if i.has("cheap_draw_ramp")])


def status(value, t):
    if t.lo is not None and value < t.lo:
        return "LOW"
    return "HIGH" if t.hi is not None and value > t.hi else "ON"


def _spread(items, ramp=False):
    out = dict.fromkeys(range(1, 7), 0)
    for i in items:
        if i.spell:
            out[int(min(6, max(1, effective_mv(i.card) if ramp else i.mv)))] += i.qty
    return out


# --------------------------------------------------------------------------------------------------- color sources
def _fetches(card, colors):
    """Colors a land can go and get: any for "a basic land", else the named types."""
    m = re.search(r"search your library for ([^.]*)", card.get("oracle_text") or "", re.I)
    if not m or "opponent" in (card.get("oracle_text") or "").lower():
        return set()
    named = {c for w, c in BASICS.items() if w in m.group(1).lower()}
    return named or (set(colors) if "basic land" in m.group(1).lower() else set())


def _needs(cost):
    """[(colors, sources wanted)] to cast this cost on time, from the primer's table. {W/B} takes either color."""
    symbols = re.findall(r"\{([^}]+)\}", (cost or "").split("//")[0])
    table, out = primer.load()["color_sources"], []
    for s in dict.fromkeys(symbols):
        colors = s.split("/")
        if not all(c in COLORS for c in colors):
            continue  # generic, or a color you can pay for with life or other mana
        pips = min(4, symbols.count(s))
        rest = sum(int(x) if x.isdigit() else 0 if x == "X" else 1 for x in symbols) - symbols.count(s)
        rows = [table.get((str(r) if r else "") + "C" * pips) for r in range(max(0, rest), -1, -1)]
        out.append((tuple(colors), next(r["sources"] for r in rows if r)))
    return out


def _color_sources(items, deck, target):
    identity = [c for c in "WUBRG" if any(c in k["color_identity"] for k in deck.commanders)]
    cards, made = [], []
    for i in items:
        if not i.has("land", "ramp_early", "ramp_scaling"):
            continue
        makes = set(i.card.get("produced_mana") or []) & set(identity)
        if i.has("land"):
            makes |= _fetches(i.card, identity) & set(identity)
        if makes:
            made.append((makes, i.qty))
            cards.append((i.name, "makes " + ", ".join(COLORS[c] for c in "WUBRG" if c in makes)))
    have = lambda colors: sum(q for makes, q in made if makes & set(colors))
    said = lambda colors: " or ".join(COLORS[c] for c in colors)
    rows = [(have(c) - n, c, n) for k in deck.commanders for c, n in _needs(k.get("mana_cost"))]
    if not rows:
        return None, dataclasses.replace(target, lo=None, hi=None), cards, "Your commander needs no colors."
    _, worst, need = min(rows)
    notes = ["%s %d of %d" % (said(c), have(c), n) for _, c, n in sorted(rows, key=lambda r: r[1])]
    short = sorted({(have(c) - n, i.name) for i in items if i.spell for c, n in _needs(i.card.get("mana_cost"))
                    if have(c) < n})
    note = "For your commander: %s." % ", ".join(dict.fromkeys(notes))
    if short:
        note += " Hardest to cast on time: %s." % ", ".join(dict.fromkeys(n for _, n in short[:4]))
    return have(worst), dataclasses.replace(target, lo=need, hi=None), cards, note


# ------------------------------------------------------------------------------------------------------- the sheet
def _compute(deck, tagged, targets, dials):
    """{key: (value, target, cards, note, counted items, every card the number rests on)}"""
    items = _items(deck, tagged)
    spells = [i for i in items if i.spell]
    out = {}

    def put(key, value, cards=(), note="", counted=(), target=None, rests=()):
        if key in targets:
            out[key] = (value, target or targets[key], list(cards), note, list(counted),
                        {n for n, _ in cards} | {i.name for i in rests})

    def count(key, *keys, where=lambda i: True):
        got = [i for i in items if i.has(*keys) and where(i)]
        put(key, _total(got), [(i.name, i.has(*keys).why) for i in got], counted=got)
        return got

    def share(key, base, where, why):
        got = [i for i in base if where(i)]
        put(key, round(100 * _total(got) / _total(base)) if base else 0, [(i.name, why) for i in got], counted=got,
            rests=base)

    lands = [i for i in items if i.has("land")]
    put("lands", round(sum(i.qty * i.has("land").weight for i in lands), 2),
        [(i.name if i.qty == 1 else "%d %s" % (i.qty, i.name), i.has("land").why) for i in lands], counted=lands)
    both = [i for i in lands if i.spell]
    t = targets["real_lands_for_mdfcs"]
    enough = _total(both) <= primer.load()["skeleton"]["mdfc"]["more_than"]
    put("real_lands_for_mdfcs", _total(lands), [(i.name, i.has("land").why) for i in both],
        "You run %d spell-lands." % _total(both), target=dataclasses.replace(t, lo=None) if enough else t)
    count("taplands", "tapland")
    colors = len({c for k in deck.commanders for c in k["color_identity"]})
    limits = primer.load()["skeleton"]["colorless_lands"]
    cap = None if colors < 2 else limits["two_colors"] if colors == 2 else limits["three_colors"]
    got = [i for i in items if i.has("colorless_land")]
    put("colorless_lands", _total(got), [(i.name, i.has("colorless_land").why) for i in got],
        target=dataclasses.replace(targets["colorless_lands"], hi=cap))
    value, target, cards, note = _color_sources(items, deck, targets["color_sources"])
    put("color_sources", value, cards, note, target=target)

    count("ramp", "ramp_early", "ramp_scaling")
    for k in ("ramp_early", "ramp_scaling", "ramp_explosive", *CA, "mass", "plan", "recursion", "proactive",
              "targeted_artench", "targeted_land", "targeted_graveyard", "targeted_catchall"):
        count(k, k)
    # A mana rock at two mana: an artifact that makes mana itself. Land ramp on an artifact isn't a rock.
    rocks = [i for i in items if i.has("ramp_early", "ramp_scaling") and "Artifact" in i.card["type_line"].split("//")[0]
             and effective_mv(i.card) == 2 and not i.has("ramp_early", "ramp_scaling").why.startswith("puts extra lands")]
    put("two_mana_rocks", _total(rocks), [(i.name, i.has("ramp_early", "ramp_scaling").why) for i in rocks], counted=rocks)
    count("card_advantage", *CA)
    count("ca_cheap", *CA, where=lambda i: i.mv <= 3)
    count("ca_big", *CA, where=lambda i: i.mv >= 4)
    removal = count("targeted", "targeted")
    share("targeted_instant", removal, lambda i: i.has("targeted_instant"), "instant speed")
    share("targeted_cheap", removal, lambda i: i.mv <= 2, "two mana or less")
    count("resets", "reset")
    count("creature_wipes", "creature_wipe")
    count("resets_cheap", "reset", where=lambda i: i.mv <= 4)
    # Recursion shares protection's slots (primer B1, B6). The share at three mana or less is the shields' own.
    count("protection", "protection", "recursion")
    shields = [i for i in items if i.has("protection")]
    share("protection_cheap", shields, lambda i: i.mv <= primer.load()["skeleton"]["protection_cheap"]["max_mv"],
          "three mana or less")
    count("mana_sinks", "mana_sink")
    count("finishers", "finisher")
    count("closers", "closer", "finisher")
    count("closers_team", "closer_team")
    count("tutors", "tutor")
    value, target, cards, note, counted, rests = out["plan"]
    leaders = [(c["name"], "your commander") for c in deck.commanders[:1]]
    out["plan"] = (value + len(leaders), target, leaders + cards, note, counted, rests)

    setup = []
    if dials.module:
        for name, b in primer.load_module(dials.module)["buckets"].items():
            got = count("bucket:" + name, "bucket:" + name)
            setup += [i for i in got if b["part"] == "setup" and i not in setup]
    share("setup_cheap", setup, lambda i: i.mv <= 3, "three mana or less")

    jobs = {i.name: [word for _, word, keys in JOBS if i.has(*keys)] for i in items}
    put("two_job", max(0, sum(i.qty * len(jobs[i.name]) for i in items) - _total(items)),
        [(i.name, " and ".join(jobs[i.name])) for i in items if len(jobs[i.name]) > 1])

    put("avg_mv", _average(items))
    share("share_0_2", spells, lambda i: i.mv <= 2, "two mana or less")
    at = collections.Counter()
    for i in spells:
        at[int(min(6, i.mv))] += i.qty
    cost = lambda *mvs: [i for i in spells if int(min(6, i.mv)) in mvs]
    for k, mvs in (("mv_3_4", (3, 4)), ("cap_4", (4,)), ("cap_5", (5,)), ("cap_6", (6,))):
        put(k, _total(cost(*mvs)), [(i.name, "%g mana" % i.mv) for i in cost(*mvs)], counted=cost(*mvs))
    # Beside a commander of six or more, the limit covers everything from six mana up to its cost.
    same = [i for i in spells if min(6, dials.commander_mv) <= i.mv <= dials.commander_mv]
    put("commander_mv_cap", _total(same), [(i.name, "%g mana" % i.mv) for i in same], counted=same)
    tallest = max((1, 3, 4, 5, 6), key=lambda m: at[m])
    over = max(0, at[tallest] - at[2])
    put("two_mv_peak", over, note="Two mana: %d cards. %s mana: %d." % (at[2], COST_WORDS[tallest].capitalize(),
                                                                       at[tallest]))
    ideal, gap = primer.curve(dials), primer.load()["skeleton"]["crowded"]["over"]
    full = [m for m in ideal if at[m] - ideal[m] >= gap and m != min(6, dials.commander_mv)]
    put("crowded", len(full), [(i.name, "%g mana" % i.mv) for i in cost(*full)],
        "; ".join("%s mana: %d, ideal %d" % (COST_WORDS[m], at[m], ideal[m]) for m in full))
    return out


def _odds(key, n, dials):
    b = "B%d" % dials.bracket
    if key == "targeted":
        turn = primer.load()["skeleton"]["answer_turn"][b]
    elif key in ("ramp_early", "proactive"):
        turn = 2
    else:
        return None
    return "%.1f%% to hold one by turn %d" % (100 * primer.odds(min(int(n), 99), 7 + turn), turn)


def measure(deck, tagged, targets, dials):
    """Every checklist line, in order. Uncertain tags count; depends_on says when a status hangs on them."""
    firm = {n: {k: t for k, t in ts.items() if t.confidence != "uncertain"} for n, ts in tagged.items()}
    every, sure = _compute(deck, tagged, targets, dials), _compute(deck, firm, targets, dials)
    out = []
    for key, target in targets.items():
        if target.group == "unmeasured":
            out.append(Metric(key, target.label, target.group, None, target, "NOT MEASURED",
                              note="Needs real games or a person's judgment."))
            continue
        value, t, cards, note, counted, rests = every[key]
        now = "ON" if value is None else status(value, t)
        before = sure[key]
        then = "ON" if before[0] is None else status(before[0], before[1])
        ask = sorted(rests - before[5]) if then != now else []
        out.append(Metric(key, t.label, t.group, value, t, now, cards, ask, _odds(key, value or 0, dials), note,
                          _spread(counted, ramp=key.startswith("ramp")) if counted and key != "lands" else {}))
    return out



# ------------------------------------------------------------------------------------------------------ hard limits
def _any_number(card):
    """How many copies the card itself allows: no limit, "up to seven", or one."""
    if "Basic" in card["type_line"]:
        return None
    text = card.get("oracle_text") or ""
    if re.search(r"a deck can have any number of cards named", text, re.I):
        return None
    m = re.search(r"a deck can have up to (\w+) cards named", text, re.I)
    return {"seven": 7, "nine": 9}.get(m.group(1).lower(), 1) if m else 1


def allowed(bracket):
    """The most a bracket allows of each restricted kind of card, {key: count}; None = no limit."""
    rules, b = primer.load()["brackets"], "B%d" % bracket
    return {"game_changers": rules["game_changers"][b], "fast_mana": rules["fast_mana"][b],
            "two_card_combos": None if rules["two_card_combos"][b] else 0, "extra_turns": None if rules["extra_turns"][b] else 1,
            "land_denial": None if rules["land_denial"][b] else 0}


def hard_limits(deck, tagged, bracket, combos):
    """Deck legality and the bracket's restrictions. combos: builder.find_combos' answer, None when it had none."""
    most, changers = allowed(bracket), primer.load()["game_changers"]
    qty = collections.Counter(c["name"] for c in deck.commanders)
    cards = {c["name"]: c for c in deck.commanders}
    for e in deck.entries:
        qty[e.card["name"]] += e.qty
        cards[e.card["name"]] = e.card
    out = []

    def put(key, label, value, hi, found, note="", lo=None):
        t = primer.Target(key, label, "limits", lo, hi)
        out.append(Metric(key, label, "limits", value, t, "ON" if status(value, t) == "ON" else "VIOLATION",
                          found, note=note))
    put("size", "Cards in the deck", sum(qty.values()), 100, [], lo=100)
    extra = [(n, "%d copies" % q) for n, q in qty.items() if _any_number(cards[n]) and q > _any_number(cards[n])]
    put("singleton", "Cards with too many copies", len(extra), 0, extra)
    identity = {c for k in deck.commanders for c in k["color_identity"]}
    off = [(n, "outside your commander's colors") for n, c in cards.items() if set(c["color_identity"]) - identity]
    put("color_identity", "Cards outside your colors", len(off), 0, off)
    bad = [(n, "not legal in Commander") for n, c in cards.items() if not primer.legal(c)]
    paired = len(deck.commanders) == 2 and names.can_pair(*deck.commanders)
    if not paired:
        bad += [(c["name"], "can't be a commander") for c in deck.commanders if not c["can_be_commander"]]
    if len(deck.commanders) > 1 and not paired:
        bad.append((" and ".join(c["name"] for c in deck.commanders), "can't lead a deck together"))
    put("legality", "Cards that aren't legal", len(bad), 0, bad)

    kind = {n: k for k, ns in changers.items() for n in ns}
    kind.update({n.split(" //")[0]: "new" for n, c in cards.items()  # named by WotC since the primer was written
                 if c.get("live") and c["game_changer"] and n.split(" //")[0] not in kind})
    strong = [(n, kind[n.split(" //")[0]]) for n in cards if n.split(" //")[0] in kind]
    put("game_changers", "Game Changers", len(strong), most["game_changers"],
        [(n, "on WotC's Game Changers list") for n, _ in strong])
    fast = [(n, "permanent fast mana") for n, k in strong if k == "fast_mana"]
    put("fast_mana", "Fast mana Game Changers", len(fast), most["fast_mana"], fast)
    pairs = [c for c in combos or [] if c.get("size") == 2 and c.get("infinite") and c.get("cards")
             and not c.get("requires")]  # a pair that also needs "a creature with persist" takes three cards
    put("two_card_combos", "Two-card combos", len(pairs), most["two_card_combos"],
        [(" + ".join(c["cards"]), "a two-card combo") for c in pairs])
    if combos is None:
        out[-1].status, out[-1].value = "ON" if most["two_card_combos"] is None else "NOT MEASURED", None
        out[-1].note = "Commander Spellbook didn't answer, so two-card combos weren't checked."
    for key, label, tag in (("extra_turns", "Extra-turn cards", "extra_turn"),
                            ("land_denial", "Cards that deny everyone's lands", "land_denial")):
        have = [(n, tagged[n][tag].why) for n in cards if tag in tagged.get(n, {})
                and tagged[n][tag].confidence != "uncertain"]
        put(key, label, len(have), most[key], have)
        # A maybe isn't a broken rule: the player settles those cards.
        maybe = [n for n in cards if tag in tagged.get(n, {}) and tagged[n][tag].confidence == "uncertain"]
        if most[key] is not None and len(have) + len(maybe) > most[key]:
            out[-1].depends_on = maybe
    return out
