"""The primer as data: data/primer/core.json plus one module per archetype. The human document is docs/primer/;
tests/test_audit_primer.py keeps the two in step (every number quotes its line)."""
import dataclasses
import functools
import json
import math
import os

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data", "primer")


def _read(*path):
    with open(os.path.join(DATA, *path), encoding="utf-8") as f:
        return json.load(f)


@functools.lru_cache(maxsize=None)
def load():
    return _read("core.json")


def legal(card):
    """Commander-legal today? Daily card data (pcb/cardfeed.py) says so itself; the shipped cards are older than the
    primer's own note of what changed."""
    if card.get("live"):
        return bool(card["legal_commander"])
    return bool(load()["legality_changes"].get(card["name"], card["legal_commander"]))


def modules():
    return sorted(f[:-5] for f in os.listdir(os.path.join(DATA, "modules")) if f.endswith(".json"))


@functools.lru_cache(maxsize=None)
def load_module(key):
    if key not in modules():
        raise ValueError("No archetype called %r yet. Available: %s." % (key, ", ".join(modules())))
    return _read("modules", key + ".json")


def odds(k, n, deck=99):
    """Chance that at least one of k cards is among the first n seen (Core B9)."""
    return 1 - math.comb(deck - k, n) / math.comb(deck, n)


# ------------------------------------------------------------------------------------------------ the target sheet
@dataclasses.dataclass
class Dials:
    """What the audit is asked to aim at. role: how much the deck depends on its commander (primer A1).
    overlap: categories the commander does by itself every turn cycle, {"card_advantage": 1}."""
    commander_mv: int
    green: bool
    bracket: int
    profile: str = "P1"
    role: str = "accelerator"
    module: str = None
    ladder: str = "A"
    overlap: dict = dataclasses.field(default_factory=dict)


@dataclasses.dataclass
class Target:
    """lo / hi: the range to aim for, None = open. floor: no dial goes below it. power: too many makes the deck
    stronger than its bracket. low_blocks: whether being under `lo` holds up the sign-off."""
    key: str
    label: str
    group: str
    lo: float = None
    hi: float = None
    floor: float = None
    power: bool = False
    why: list = dataclasses.field(default_factory=list)
    mv: str = ""
    unit: str = ""
    low_blocks: bool = True


LINES = [  # key, group, label
    ("lands", "lands", "Lands"),
    ("real_lands_for_mdfcs", "lands", "Lands when you run spell-lands"),
    ("taplands", "lands", "Lands that enter tapped"),
    ("colorless_lands", "lands", "Lands that make no color"),
    ("color_sources", "lands", "Colors for your commander"),
    ("ramp", "ramp", "Ramp"),
    ("ramp_early", "ramp", "Fast ramp"),
    ("ramp_scaling", "ramp", "Scaling ramp"),
    ("two_mana_rocks", "ramp", "Two-mana rocks"),
    ("ramp_explosive", "ramp", "Burst ramp"),
    ("card_advantage", "cards", "Card advantage"),
    ("ca_engine", "cards", "Card advantage from your engine"),
    ("ca_independent", "cards", "Card advantage that works on its own"),
    ("ca_rebuild", "cards", "Card advantage that rebuilds after a wipe"),
    ("ca_cheap", "cards", "Card advantage at three mana or less"),
    ("ca_big", "cards", "Card advantage at four mana and up"),
    ("targeted", "targeted", "Removal"),
    ("targeted_instant", "targeted", "Removal at instant speed"),
    ("targeted_cheap", "targeted", "Removal at one or two mana"),
    ("targeted_artench", "targeted", "Answers to artifacts and enchantments"),
    ("targeted_land", "targeted", "Answers to lands"),
    ("targeted_graveyard", "targeted", "Answers to graveyards"),
    ("targeted_catchall", "targeted", "Catch-alls at three or four mana"),
    ("mass", "mass", "Table-wide effects"),
    ("resets", "mass", "Full resets"),
    ("creature_wipes", "mass", "Creature wipes"),
    ("resets_cheap", "mass", "Full resets at four mana or less"),
    ("plan", "plan", "Cards for the plan"),
    ("protection", "plan", "Protection and recursion"),
    ("protection_cheap", "plan", "Protection at three mana or less"),
    ("recursion", "plan", "Recursion"),
    ("mana_sinks", "plan", "Uses for extra mana"),
    ("finishers", "plan", "Cards that win the game"),
    ("closers", "plan", "Ways to close the game"),
    ("closers_team", "plan", "Ways to close that help your whole team"),
    ("two_job", "plan", "Cards that do two jobs"),
    ("avg_mv", "curve", "Average mana value"),
    ("share_0_2", "curve", "Cards at two mana or less"),
    ("mv_3_4", "curve", "Cards at three and four mana"),
    ("cap_4", "curve", "Four-mana cards"),
    ("cap_5", "curve", "Five-mana cards"),
    ("cap_6", "curve", "Cards at six mana and up"),
    ("commander_mv_cap", "curve", "Cards at your commander's cost"),
    ("two_mv_peak", "curve", "Two mana is your tallest bar"),
    ("crowded", "curve", "Crowded costs"),
    ("proactive", "curve", "Early plays for turns one and two"),
    ("tutors", "limits", "Tutors"),
    ("goldfish_t7", "unmeasured", "How fast the deck wins with nobody stopping it"),
    ("stress_1", "unmeasured", "Opponents go wide and you don't draw a wipe"),
    ("stress_2", "unmeasured", "Your protection is countered and a wipe resolves"),
    ("stress_3", "unmeasured", "Your commander dies two or three times"),
    ("stress_4", "unmeasured", "Your card draw never shows up"),
    ("stress_5", "unmeasured", "Your best engine card is exiled"),
]
CHECKLIST = [k for k, _, _ in LINES]
PERCENT = {"targeted_instant", "targeted_cheap", "protection_cheap", "share_0_2", "setup_cheap"}
# Too many makes the deck stronger than its bracket (A3's POWER row). Tutors have a range per bracket, but WotC doesn't
# limit them (primer, Bracket notes), so too many is something to watch, not a deck playing above its bracket.
POWER = {"ramp_explosive"}
LOW_IS_FINE = set()  # primer A5 (v3.1): any shortage holds up the sign-off until it's fixed, explained or kept
MAX_OVERLAP = 2  # A1: the commander counts as 1 card of a category, 2 if it does the job twice a turn cycle
LOWEST_LAND_FLOOR = "the lowest floor any other profile has"
OVERLAP = ("card_advantage", "ramp", "targeted")


def _check(d):
    if d.bracket == 5:
        raise ValueError("Bracket 5 has no limits to audit.")
    for value, known, what in ((d.bracket, (1, 2, 3, 4), "bracket"), (d.profile, load()["profiles"]["ramp"], "profile"),
                               (d.role, load()["commander"]["roles"], "role"), (d.ladder, ("A", "B"), "ladder")):
        if value not in known or value == "src":
            raise ValueError("There's no %s %r. Pick one of: %s."
                             % (what, value, ", ".join(str(k) for k in known if k != "src")))
    for k, n in d.overlap.items():
        if k not in OVERLAP:
            raise ValueError("The commander can cover %s, not %r." % (", ".join(OVERLAP), k))
        if not 1 <= n <= MAX_OVERLAP:
            raise ValueError("A commander counts as 1 card of a job, or 2 if it does it twice a turn. Not %r." % n)


def _ladder(d):
    ladders = load()["commander"]["ladders"]
    if d.commander_mv <= 3:
        return ladders["low_green" if d.green else "low_" + d.ladder]
    return ladders[{4: "four", 5: "five"}.get(d.commander_mv, "six")]


def _commander_cap(d):
    caps = dict(load()["commander"]["ladders"]["low_green"]["caps"], **_ladder(d)["caps"])
    cap = caps.get(str(min(d.commander_mv, 6)))
    return cap[1] if cap else None


def _span(v):
    if isinstance(v, dict):
        return [v["about"] - 1, v["about"] + 1]
    return list(v) if isinstance(v, list) else [v, v]


def _add(span, shift):
    return [None if v is None else round(v + s, 2) for v, s in zip(span, shift if isinstance(shift, list) else [shift] * 2)]


def _formula(avg_mv, cheap):
    """Karsten's land count for this curve, rounded down to the half land (primer B2)."""
    f = load()["skeleton"]["formula"]
    return math.floor((f["base"] + f["per_mv"] * avg_mv - f["per_cheap"] * cheap) * 2) / 2


def _land_floor(d):
    """The profile's floor. P7's 32 is for Bracket 4 only; the primer gives no P7 floor below it, so the lowest
    floor of the other profiles stands in."""
    floors = load()["floors"]["lands"]
    if d.profile == "P7" and d.bracket < 4:
        return min(v for k, v in floors.items() if k not in ("P7", "src"))
    return floors[d.profile]


def _lands(d, avg_mv, cheap):
    sk = load()["skeleton"]
    base, floor = load()["profiles"]["lands"][d.profile], _land_floor(d)
    steps, f = sk["lands_by_cheap"]["steps"], sk["formula"]
    if d.commander_mv <= 3 and not d.green and d.ladder == "A":
        base = _formula(avg_mv, cheap)
    elif d.profile == "P1":
        # The steps are written for an average of 3.0: a heavier curve needs more cheap spells for the same cut.
        worth = cheap - (avg_mv - 3.0) * f["per_mv"] / f["per_cheap"]
        base = [n for c, n in steps if worth >= c or c == steps[0][0]][-1]
    else:
        # The profile's number is the formula at its usual curve; this deck's own curve can only lower it.
        base = min(base, _formula(avg_mv, cheap))
    return max(base, floor), floor


def targets(d, avg_mv, cheap):
    """The target sheet (primer run order step 2): profile, bracket, commander, module, then the floors.
    avg_mv and cheap (draw and ramp at two mana or less) come from the deck: the land count depends on them."""
    _check(d)
    core, b, p = load(), "B%d" % d.bracket, d.profile
    prof, br, sk, floors = core["profiles"], core["brackets"], core["skeleton"], core["floors"]
    module = load_module(d.module) if d.module else None
    span, why = {}, {k: ["Primer %s" % core["version"]] for k in CHECKLIST}
    for k in prof:
        if k in why:
            span[k] = _span(prof[k][p])
            why[k].append("profile %s" % p)

    def shift(key, by, reason):
        if any(by) if isinstance(by, list) else by:
            span[key] = _add(span[key], by)
            why[key].append(reason)

    # fixed lines
    lo, land_floor = _lands(d, avg_mv, cheap)
    span["lands"] = [lo, lo + sk["formula"]["margin"]]
    span["real_lands_for_mdfcs"] = [math.ceil(lo) + 1, None]
    span["taplands"] = [None, sk["taplands"]["max"]]
    span["creature_wipes"] = [None, sk["creature_wipes"]["range"][1]]
    span["targeted_graveyard"] = sk["graveyard"]["range"]
    span["targeted_land"] = sk["land_destruction"]["range"]
    span["finishers"] = sk["finishers"]["range"]
    span["mana_sinks"] = sk["mana_sinks"]["range"]
    span["protection_cheap"] = [sk["protection_cheap"]["share"], None]
    span["crowded"] = span["two_mv_peak"] = [None, 0]
    if d.commander_mv <= 3 and (d.green or d.ladder == "A"):
        span["two_mana_rocks"] = [None, 0]
        why["two_mana_rocks"].append("beside a commander that costs three or less, ramp is one-mana ramp and lands")

    # bracket
    base3 = br["closers"]["B3"]
    shift("targeted", br["targeted_shift"][b], "bracket %s" % b)
    shift("mass", br["mass_shift"][b], "bracket %s" % b)
    shift("closers", [x - y for x, y in zip(br["closers"][b], base3)], "bracket %s" % b)
    shift("avg_mv", br["avg_mv_shift"][b], "bracket %s" % b)
    shift("share_0_2", br["share_0_2_shift"][b], "bracket %s" % b)
    shift("cap_6", br["cap_6_shift"][b], "bracket %s" % b)
    more = [x - y for x, y in zip(prof["ramp_explosive"][p], prof["ramp_explosive"]["P1"])]
    span["ramp_explosive"] = [max(0, v) for v in _add(_span(br["ramp_explosive"][b]), more)]
    why["ramp_explosive"].append("bracket %s" % b)
    inst = br["targeted_instant"][b]
    span["targeted_instant"] = [inst if p == "P1" else max(inst, span["targeted_instant"][0]), None]
    why["targeted_instant"].append("bracket %s" % b)
    span["tutors"] = list(br["tutors"][b])
    why["tutors"].append("bracket %s" % b)
    span["mass"] = [max(v, span["resets"][0]) for v in span["mass"]]

    # commander
    span["protection"] = _add(_add(core["commander"]["roles"][d.role]["protection"], prof["protection_shift"][p]),
                              br["protection_shift"][b])
    why["protection"] += ["commander role %s" % d.role, "profile %s" % p, "bracket %s" % b]
    if d.commander_mv <= 3 and not d.green:
        if d.ladder == "A":
            for k in ("ramp", "ramp_early", "ramp_scaling"):
                span[k] = [None, None]
                why[k].append("a cheap commander comes down off lands, so ramp is only Sol Ring and one-mana ramp")
        else:
            span["ramp"] = list(core["commander"]["low_B_ramp"]["range"])
            span["ramp_early"] = [min(span["ramp_early"][0], span["ramp"][0]), None]
            why["ramp"].append("the turn plan for a cheap commander with two-mana rocks")
    span["commander_mv_cap"] = [None, _commander_cap(d)]
    if "cap_%d" % min(d.commander_mv, 6) in span and d.commander_mv < 6:
        span["cap_%d" % d.commander_mv] = [None, None]
        why["cap_%d" % d.commander_mv].append("the limit at your commander's cost applies instead")
    if d.commander_mv == 2:
        span["two_mv_peak"] = [None, None]
        span["share_0_2"] = [None, None]
    for k, n in d.overlap.items():
        floor = core["commander"]["overlap_floors"][k]
        before = span[k]
        span[k] = [None if v is None else max(floor, v - n) for v in span[k]]
        if span[k] == [None, None]:
            continue
        # Only the slots that were really cut move to protection: the floor can stop the cut short.
        moved = min(b - a for b, a in zip(before, span[k]) if b is not None)
        span["protection"] = _add(span["protection"], moved)
        for x in (k, "protection"):
            why[x].append("your commander does this job every turn")

    # module
    labels, groups = {k: t for k, _, t in LINES}, {k: g for k, g, _ in LINES}
    if module:
        for k, o in module["overrides"].items():
            if k == "ramp_explosive" and d.bracket != 3 or k == "closers" and d.bracket != 3 or k == "mass" and d.bracket != 3:
                continue  # the module states its Bracket 3 number; the bracket's own shift stays
            span[k] = list(o["range"])
            why.setdefault(k, ["Primer %s" % core["version"]]).append(module["name"])
        labels["setup_cheap"], groups["setup_cheap"] = "Setup cards at three mana or less", "plan"
        for name, bk in module["buckets"].items():
            k = "bucket:" + name
            span[k] = [bk.get("target"), bk.get("max")]
            labels[k], groups[k], why[k] = bk["label"], "plan", [module["name"]]

    # floors
    floor = {k: f.get(p, f.get("all")) for k, f in floors.items()}
    floor["lands"] = land_floor
    if p == "P7" and d.bracket < 4:
        why["lands"].append("the 32-land floor is for Bracket 4 only, so %s applies" % LOWEST_LAND_FLOOR)
    floor.update({"bucket:" + n: bk["floor"] for n, bk in (module or {"buckets": {}})["buckets"].items() if "floor" in bk})
    floor.update({k: core["commander"]["overlap_floors"][k] for k in d.overlap if span[k] != [None, None]})
    if span["ramp_early"][0] is None:
        floor.pop("ramp_early")
    for k, f in floor.items():
        span[k] = [f if span[k][0] is None else max(f, span[k][0]), None if span[k][1] is None else max(f, span[k][1])]

    mid = lambda k: (span[k][0] or 0) if span[k][1] is None else ((span[k][0] or 0) + span[k][1]) / 2
    need = sum(mid(k) for k in ("ramp", "card_advantage", "targeted", "mass", "plan")) + span["lands"][0]
    span["two_job"] = [max(0, math.floor(need - sk["two_job"]["deck"])), None]

    mv = _mana_value_targets(span, module)
    order = CHECKLIST[:CHECKLIST.index("avg_mv")] + [k for k in labels if k not in CHECKLIST] + \
        CHECKLIST[CHECKLIST.index("avg_mv"):]
    return {k: Target(k, labels[k], groups[k], *(span.get(k) or [None, None]), floor=floor.get(k), power=k in POWER,
                      why=why[k], mv=mv.get(k, ""), unit="%" if k in PERCENT else "", low_blocks=k not in LOW_IS_FINE)
            for k in order}


def aim(t):
    """The range in words: "10 to 12", "8 or more", "up to 7"."""
    n = lambda v: ("%g" % v) + t.unit
    if t.lo is None and t.hi is None:
        return "no target"
    if t.hi is None:
        return n(t.lo) + " or more"
    if t.lo is None:
        return "up to " + n(t.hi) if t.hi else "none"
    return n(t.lo) if t.lo == t.hi else "%g to %s" % (t.lo, n(t.hi))


def _mana_value_targets(span, module):
    t = lambda k, unit="": aim(Target(k, "", "", *span[k], unit=unit))
    about = lambda k: "about %g" % ((span[k][0] + span[k][1]) / 2)
    out = {"ramp_early": "All at one or two mana", "ramp_scaling": "All at three mana or more",
           "card_advantage": "%s at three mana or less, %s at four or more"
                             % (about("ca_cheap").capitalize(), about("ca_big")),
           "targeted": "%s at one or two mana, and %s catch-alls at three or four"
                       % (t("targeted_cheap", "%"), t("targeted_catchall")),
           "protection": "%s at three mana or less" % t("protection_cheap", "%")}
    if span["ramp_early"][0] is None:
        out["ramp"] = "One mana, like Sol Ring"
    else:
        out["ramp"] = "%s at one or two mana, %s at three or more" % (t("ramp_early"), t("ramp_scaling"))
    out["mass"] = out["resets"] = "%s full reset%s at four mana or less" % (
        t("resets_cheap"), "" if span["resets_cheap"][0] == 1 else "s")
    for name, bk in (module or {"buckets": {}})["buckets"].items():
        if bk["part"] == "setup":
            out["bucket:" + name] = "%s at three mana or less" % t("setup_cheap", "%")
    return out


def curve(d):
    """Ideal spells at each cost, 1 to 6 (6 = six and up): the primer's baseline, with the commander's own cost and
    the profile's caps as ceilings."""
    out = {int(k): n for k, n in load()["skeleton"]["curve"]["spells"].items()}
    prof, b = load()["profiles"], "B%d" % d.bracket
    for mv in (4, 5, 6):
        cap = prof["cap_%d" % mv][d.profile][1] + (load()["brackets"]["cap_6_shift"][b] if mv == 6 else 0)
        out[mv] = min(out[mv], max(0, cap))
    cap = _commander_cap(d)
    if cap and d.commander_mv < 6:
        out[d.commander_mv] = min(out[d.commander_mv], cap)
    return out


def turn_plan(d):
    """The first turns, as [(turn, what to do)]."""
    plan = _ladder(d)["plan"]
    if d.commander_mv <= 3 and (not d.green and d.ladder == "A" or d.commander_mv < 3):
        turn = max(1, d.commander_mv)
        return [("Turn %d" % turn, "Cast your commander."), ("Turn %d" % (turn + 1), "From here, cast two spells a turn.")]
    return [("Turn " + t, what) for t, what in plan.items()]
