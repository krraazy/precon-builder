"""Why a deck misses the pace (2026-10-19, spec docs/superpowers/specs/2026-10-19-playtest-design.md section 13).

holes() reads a deck's simulated games (pcb/playtest.py GameLogs) and answers the user's questions ("am I drawing too
much? why don't I have enough creatures? why isn't my board big enough or my strategy working?") as holes in five
categories: mana, cards, board, strategy, closing. Code only: counts from the games, no AI, no popularity input.

The deck against WotC, not only its lost games (spec s.13, the user's decision 2026-10-20): even a weak deck misses
the pace in only 10-15% of games, too few to diagnose from lost games alone. A hole fires when both hold:
  1. the deck is below its target (playtest.target: WotC's p25 deck's pass share unless the player set one), and
  2. its own number for the hole is worse than 3 in 4 WotC precons (data/playtest_model.json, the same model): its
     share of games showing the symptom is above WotC's p75 deck, or, where low is bad (creatures and power on turn
     8, the trigger's fires), its median of that measure is below WotC's p25 deck. Those three read the median only:
     a deck whose median board is fine has no thin board, however often a game showed one.
Holes rank by how far past WotC's line the deck sits, in WotC's p25-p75 spreads (never less than the deck's own
sampling noise). A rate is measured on the arcsine-root scale, asin(sqrt(p)), where that noise is the same at every
rate (1 / (2 sqrt n)): in raw rate the spread of a symptom WotC barely shows (too much draw: its p75 deck 1.6% of
games) was a percentage point, so a deck showing it in 5% of games outranked a planted few bodies (s.18 item 19,
2026-10-20). Each lost game is still
put down to the first symptom it shows in a fixed why-chain (HOLES, in order: mana, then cards, board, strategy,
closing; "failing"). The old lift rule (a hole rarer in lost games than in games on pace was dropped as noise) went
on 2026-10-20: under the literal pace rule "lost" games are early deaths and stalls, and a planted small board,
idle trigger or stranded payoff is rarer in the stalls (the deck stalls in the games its board came together), so the
rule dropped the very hole it was looking at (small board in 12 of 66 WotC decks, the idle trigger in 4 of 6, walled
10, no reach 11, stranded 15). The per-game cut-offs are hypotheses in data/playtest.json ("diagnosis"); the ones that say
"wotc" read WotC's reference percentiles of per-deck medians (interpolated inside whole numbers). Flood is lands stuck in
hand (2026-10-20: the old "3+ mana unspent and nothing to cast" showed in 0.9% of WotC's games, the engine spends
its mana; six extra basics put 2+ lands in hand on 2+ of turns 6-10 in 71% of WotC's decks, no other change does).
Clunky counts the spells in hand the turn's mana doesn't pay for, colors aside (2026-10-20: "2+ spells, none castable"
needed a whole hand of unaffordable cards and showed in 6% of WotC's games; 3+ uncastable spells on 2+ of turns 2-6
shows in 42%, and six cheap spells made to cost 6 put 79% of WotC's decks past the p75 line, mana screw 62%, the rest
the base rate). Out of gas is topdecking: at most one spell in hand at the start of the main phase, with no lands
waiting either (a hand of lands is flood), on 2+ of turns 5-10 (2026-10-20: "no spell in hand" showed in 0.2% of
WotC's games, the pilot holds what it can't afford; the new one shows in 4%, and blanking the draw cards puts 50% of
WotC's decks past the line, six extra basics 45%, the rest the base rate: not certifiable, the engine's hand runs
dry after turn 10). A wall is power that
didn't connect, blocked or kept home: the engine never makes an attack its blockers would eat, so blocked power alone
almost never shows one. The closing holes ask for "a board": power on turn 8 at or above WotC's p25 deck, the line
small_board reads (2026-10-20: the p50 line made half of WotC's decks unable to show either hole), and no reach is no
KO of my deck's by the end of the pace window, turn 15 (the old "by turn 10" held in 90% of games, so the symptom
only measured board size and fell under its own change). Neither certifies: with evasion, trample and anthems
removed, WotC's decks lose 12% of their combat damage and clear the table later (hurt 88%), but the engine's defender
blocks only to kill and survive, to trade against power 3+ or to chump against lethal, so most attackers connect
with or without evasion and no per-game symptom marks the change in more than half of WotC's decks (best: a board on
turn 8 and the table not cleared by turn 15, 47%). Each hole carries a finding in plain words built from counts only ("In 20 of the 30 simulated
games that missed the pace, ... (games on pace: 2 of 70). Across all 100 games it happened in 22% of games; WotC
precons: 10% (3 in 4 do better).") and the kind of card the reslot loop cuts and adds for it.

A hole is acted on only when the calibration certified it (a perturbation that should create it does, on WotC's
decks: scripts/calibrate_playtest.py), the model is calibrated, and, when the parser read under 75% of the deck, only
for mana and cards holes. The others are reported "seen, not acted on".

What it can't see, by name: the board itself (only counts per round, and when each card was first cast and last left
the battlefield, so a card cast twice is on the battlefield from its first cast to its last exit), the opponents'
decks, and what the player would have done differently. Being wiped or losing creatures is never a hole by itself;
only a board that doesn't come back is. The last round of a game that ended may have ended before my turn, so hand
counts (colors, flood, clunky, out of gas, missed drops) leave it out.

HOLES                      the 13 holes in why-chain order: {key, category, question, symptom(log, ctx), measure,
                           cut, add, low_is_bad}
context(cdb, model, state, lib, P=None, target=None)   what the symptoms read about the deck (ctx), with its target
measures(log, ctx)         one game's numbers (the references store each deck's median of each)
symptoms(m, ctx)           {hole key: bool} from one game's measures
applies(key, ctx)          whether a deck can show the hole (a trigger the compiler read to sit idle, two colors to
                           get wrong); measure_applies(name, ctx) the same for a measure's WotC reference
rates(logs, ctx)           {hole key: share of the games showing it}
holes(logs, ctx, P, target_gate=True)   the holes that fire, furthest past WotC's line first (target_gate=False:
                           the holes past the line whatever the pass share, the calibration's naming check)
paired(before, after)      paired differences on the same seeds: pass share and mean end, with standard errors
"""
import collections
import math
import statistics

from . import engine, playtest, rules, simcards, web

CATEGORIES = ("mana", "cards", "board", "strategy", "closing")
# Payoffs that can sit stranded: resources a deck makes on purpose. Mana, combat, landfall, card draw and blink are
# fed by every land, attack, draw step and creature, so a payoff for them is never short of a producer.
STRANDED = ("creature_tokens", "artifact_tokens", "creature_dies", "plus_counters", "lifegain", "spells_cast")
_RES_WORDS = {"creature_tokens": "creatures or creature tokens", "artifact_tokens": "artifact tokens",
              "creature_dies": "deaths (a sacrifice outlet or a wipe)", "plus_counters": "+1/+1 counters",
              "lifegain": "life gain", "spells_cast": "instants and sorceries"}


# ---------------------------------------------------------------------------------------------------- context
def cutoffs(P):
    """The per-game cut-offs (data/playtest.json "diagnosis"), with each "wotc" one resolved to its number from the
    reference (None before calibration: that symptom then never shows), and the turn cap a game that never got a KO
    counts as."""
    D = P["diagnosis"]
    meas = (P.get("reference") or {}).get("measures") or {}
    cut = {k: dict(v) for k, v in D.items() if isinstance(v, dict)}
    cut["few_bodies"]["measure"] = "bodies_t%d" % D["few_bodies"]["turn"]
    cut["small_board"]["measure"] = "power_t%d" % D["small_board"]["turn"]
    for key in ("walled", "no_reach"):
        cut[key]["measure"] = "power_t%d" % D[key]["power_turn"]
    for key in ("few_bodies", "small_board", "walled", "no_reach"):
        cut[key]["n"] = (meas.get(cut[key]["measure"]) or {}).get(cut[key]["wotc"])
    cut["cap"] = P["max_turn"] + 1
    return cut


def context(cdb, model, state, lib, P=None, target=None):
    """What the symptoms and findings read about a deck: its entries and commander info, the commander's trigger
    (engine.read_trigger) and whether the compiler read it (trig_read: a triggered or activated ability of the
    commanders', the only kind the engine counts firing), each card's web tags and Sim by name (the commanders
    included), the parser's coverage, the role counts and the ranges they're held to, the questionnaire's style, the
    commander names, the cut-offs, the target (playtest.target: target is the player's own number, if any) and
    pass_share (None: holes() reads the games' own share; a caller that measured it on other games sets it).
    model: data/precon_model.json (rules.ranges); P: simcards.params() by default."""
    P = P or simcards.params()
    deck, info = state["deck"], state["info"]
    cmdrs = [c for c in (info["card"], info.get("partner")) if c]
    sims = {s.name: s for s in lib}
    tags = {e["name"]: web.tags(cdb, e["card"]) for e in deck}
    for c in cmdrs:
        sims[c["name"]] = simcards.compile_card(cdb, c, info)
        tags[c["name"]] = web.tags(cdb, c)
    # the engine counts a commander's trigger only when the compiler read one (a triggered or activated ability)
    counted = any(a.when not in ("static", "etb", "spell") for c in cmdrs for a in sims[c["name"]].abilities)
    return {"deck": deck, "info": info, "trig": engine.read_trigger(info), "trig_read": counted, "web": tags,
            "sims": sims,
            "coverage": simcards.coverage(lib), "counts": rules.counts(cdb, deck),
            "ranges": rules.ranges(model, rules.state_profile(state)),
            "style": (state.get("deck_brief") or {}).get("style") or "",
            "cmdrs": [c["name"] for c in cmdrs], "commander": engine.short_name(info["card"]), "cut": cutoffs(P),
            "target": playtest.target(P, state, target), "pass_share": None}


# ---------------------------------------------------------------------------------------------------- measures
def _window(rounds, span):
    lo, hi = span
    return [r for r in rounds if lo <= r["t"] <= hi]


def _stranded(log, ctx):
    """(rounds in the window with a stranded payoff, Counter of (resource, payoff) over those rounds). A payoff is a
    permanent of mine on the battlefield that consumes one of STRANDED; it's stranded on a turn when no card of mine
    that makes that resource is on the battlefield or cast that turn (any creature counts for creature_tokens: every
    creature entering feeds "whenever a creature enters"; a round in which my creatures died, in combat or to the
    opponents' removal, feeds creature_dies: 2026-10-20, before that Skullclamp sat "stranded" in half of a deck's
    games while its creatures died in combat)."""
    cards, tags, sims = log["cards"], ctx["web"], ctx["sims"]
    on, cast = [], {}
    for name, st in cards.items():
        tc = st.get("turn_cast")
        if tc is None:
            continue
        cast.setdefault(tc, []).append(name)
        sim = sims.get(name)
        if sim is not None and sim.perm:
            on.append((name, tc, st.get("gone")))
    payoffs = [(n, a, b, [r for r in STRANDED if r in (tags.get(n) or web.EMPTY)["consumes"]]) for n, a, b in on]
    payoffs = [p for p in payoffs if p[3]]
    seen = collections.Counter()
    turns = 0
    if not payoffs:
        return turns, seen
    for r in _window(log["turns"], ctx["cut"]["stranded"]["turns"]):
        t = r["t"]
        live = [n for n, a, b in on if a <= t and (b is None or b > t)] + cast.get(t, [])
        made = {"creature_dies"} if r.get("deaths") else set()
        for n in live:
            tg = tags.get(n) or web.EMPTY
            made |= tg["produces"]
            sim = sims.get(n)
            if sim is not None and sim.creature:
                made.add("creature_tokens")
        hit = False
        for n, a, b, res in payoffs:
            if a <= t and (b is None or b > t):
                for res_ in res:
                    if res_ not in made:
                        seen[(res_, n)] += 1
                        hit = True
        turns += hit
    return turns, seen


def measures(log, ctx):
    """One game's numbers, at the cut-offs' turns and windows (ctx["cut"]): lands_tN and missed_drops (screw),
    color_turns, flood_turns, clunky_turns, extra_draws and threats (cast by the draw turn), empty_turns
    (topdecking), bodies_tN and power_tN, big_losses / unrecovered / cmdr_removed / late_recasts (recovery),
    cmdr_out_turns and fire_turns (the commander's trigger), stranded_turns, blocked / stopped / through (attacking
    power blocked; my board's power that didn't connect, blocked or kept home; combat damage through), ko1 (the cap
    when there's no KO). A turn the game didn't reach reads as the last round played."""
    cut = ctx["cut"]
    turns = log["turns"]
    by_t = {r["t"]: r for r in turns}
    hand = turns[:-1] if log.get("end") is not None else turns

    def at(t):
        return by_t.get(t) or turns[-1]

    S, F, K, T = cut["screw"], cut["flood"], cut["clunky"], cut["too_much_draw"]
    m = {"lands_t%d" % S["turn"]: at(S["turn"])["lands"],
         "missed_drops": sum(1 for r in _window(hand, S["turns"]) if not r["drop"]),
         "color_turns": sum(1 for r in _window(hand, cut["colors"]["turns"]) if r["color_blocked"]),
         "flood_turns": sum(1 for r in _window(hand, F["turns"]) if r.get("hand_lands", 0) >= F["lands_in_hand"])}
    cmdrs = set(ctx["cmdrs"])
    m["clunky_turns"] = sum(1 for r in _window(hand, K["turns"])
                            if r["spells"] - r["castable"] - r["color_blocked"] >= K["uncastable"]
                            and not cmdrs & set(r["cast"]))
    early = _window(turns, (1, T["by_turn"]))
    steps = len(early) - (1 if log["seat"] == 0 and early and early[0]["t"] == 1 else 0)  # seat 0 skips its first
    m["extra_draws"] = sum(r["drew"] for r in early) - steps
    m["threats"] = sum(r["threats"] for r in early)
    O = cut["out_of_gas"]
    m["empty_turns"] = sum(1 for r in _window(hand, O["turns"])
                           if r["spells"] <= O["max_spells"] and r.get("hand_lands", 0) < F["lands_in_hand"])
    m[cut["few_bodies"]["measure"]] = at(cut["few_bodies"]["turn"])["bodies"]
    for key, turn in (("small_board", "turn"), ("walled", "power_turn"), ("no_reach", "power_turn")):
        m[cut[key]["measure"]] = at(cut[key][turn])["power"]
    # recovery: a wipe, or removal that took big_loss of my power, and the board two rounds later
    R = cut["no_recovery"]
    power = {r["t"]: r["power"] for r in turns}
    big = unrecovered = 0
    for r in turns:
        if not (r["wiped"] or r["lost_power"] > 0):
            continue
        t = r["t"]
        before = max(power.get(t - 1, 0), r["power"])  # the event came before or after my turn this round
        if before <= 0 or not (r["wiped"] or r["lost_power"] >= R["big_loss"] * before):
            continue
        big += 1
        later = power.get(t + R["rounds"])
        if later is not None and later < R["share"] * before:
            unrecovered += 1
    m["big_losses"], m["unrecovered"] = big, unrecovered
    m["cmdr_removed"] = sum(r["cmdr_removed"] for r in turns)
    m["late_recasts"] = sum(1 for r in turns if r["cmdr_removed"] and r["t"] + 1 in by_t
                            and not any(by_t[u]["cmdr_out"] for u in range(r["t"] + 1, r["t"] + R["late_turns"])
                                        if u in by_t))
    G = cut["trigger_idle"]
    win = _window(turns, G["turns"])
    m["cmdr_out_turns"] = sum(1 for r in win if r["cmdr_out"])
    m["fire_turns"] = sum(1 for r in win if r["cmdr_out"] and r["fires"])
    m["stranded_turns"] = _stranded(log, ctx)[0]
    # walls: the engine never makes an attack its blockers would eat, so a wall shows as power that stays home as
    # well as power blocked. stopped = my board's power from my previous turn that didn't connect; rounds with a wipe
    # or a removal leave both sums (that power went to the graveyard, not into a wall)
    win = [r for r in _window(turns, cut["walled"]["turns"]) if not (r["wiped"] or r["lost_power"])]
    m["blocked"] = sum(r["blocked"] for r in win)
    m["through"] = sum(r["combat"] for r in win)
    m["stopped"] = max(0, sum(power.get(r["t"] - 1, 0) for r in win) - m["through"])
    m["ko1"] = log["ko1"] if log["ko1"] is not None else cut["cap"]
    return m


# ---------------------------------------------------------------------------------------------------- symptoms
def _ge(m, c, key):
    return c[key]["n"] is not None and m[c[key]["measure"]] >= c[key]["n"]


def _few_bodies(m, ctx):
    c = ctx["cut"]["few_bodies"]
    return c["n"] is not None and m[c["measure"]] <= c["n"]


def _walled(m, ctx):
    return m["stopped"] > 0 and m["stopped"] >= m["through"] and _ge(m, ctx["cut"], "walled")


def _flood(m, ctx):
    return m["flood_turns"] >= ctx["cut"]["flood"]["min_turns"]


_SYMPTOMS = {
    "screw": lambda m, x: (m["lands_t%d" % x["cut"]["screw"]["turn"]] <= x["cut"]["screw"]["max_lands"]
                           or m["missed_drops"] >= x["cut"]["screw"]["missed_drops"]),
    "colors": lambda m, x: m["color_turns"] >= x["cut"]["colors"]["min_turns"],
    "flood": _flood,
    "clunky": lambda m, x: m["clunky_turns"] >= x["cut"]["clunky"]["min_turns"],
    "too_much_draw": lambda m, x: (m["extra_draws"] >= x["cut"]["too_much_draw"]["extra_cards"]
                                   and m["threats"] <= x["cut"]["too_much_draw"]["max_threats"]),
    "out_of_gas": lambda m, x: m["empty_turns"] >= x["cut"]["out_of_gas"]["min_turns"],
    "few_bodies": _few_bodies,
    "small_board": lambda m, x: (x["cut"]["small_board"]["n"] is not None and not _few_bodies(m, x)
                                 and m[x["cut"]["small_board"]["measure"]] < x["cut"]["small_board"]["n"]),
    "no_recovery": lambda m, x: (m["unrecovered"] >= 1 or (m["cmdr_removed"] >= x["cut"]["no_recovery"]["cmdr_removed"]
                                                           and m["late_recasts"] >= 1)),
    "trigger_idle": lambda m, x: (applies("trigger_idle", x)
                                  and m["cmdr_out_turns"] >= x["cut"]["trigger_idle"]["min_out"]
                                  and m["fire_turns"] <= x["cut"]["trigger_idle"]["max_fires"]),
    "stranded": lambda m, x: m["stranded_turns"] >= x["cut"]["stranded"]["min_turns"],
    "walled": _walled,
    "no_reach": lambda m, x: (_ge(m, x["cut"], "no_reach") and not _walled(m, x)
                              and m["ko1"] > x["cut"]["no_reach"]["ko_after"]),
}


def symptoms(m, ctx):
    """{hole key: True when this game's measures show it}, in why-chain order."""
    return {h["key"]: bool(_SYMPTOMS[h["key"]](m, ctx)) for h in HOLES}


def applies(key, ctx):
    """Whether this deck can show the hole at all: a commander's trigger that isn't there can't sit idle, and one
    color can't be the wrong one. WotC's references for a hole count only the decks it applies to."""
    if key == "trigger_idle":  # an unread trigger never counts as firing: it would look idle in every game
        return ctx["trig"] is not None and ctx["trig_read"]
    if key == "colors":
        return len(ctx["info"].get("color_identity") or "") >= 2
    return True


# Measures that only mean something for the decks a hole applies to (a deck whose trigger wasn't read fires 0 times in
# every game): WotC's reference for them counts only those decks.
_MEASURE_HOLE = {"fire_turns": "trigger_idle", "cmdr_out_turns": "trigger_idle", "color_turns": "colors"}


def measure_applies(name, ctx):
    """Whether this deck's median of a measure belongs in WotC's reference for it."""
    key = _MEASURE_HOLE.get(name)
    return key is None or applies(key, ctx)


def _symptom(key):
    def check(log, ctx):
        return bool(_SYMPTOMS[key](measures(log, ctx), ctx))
    check.__name__ = "symptom_" + key
    return check


# ---------------------------------------------------------------------------------------------------- the holes
def _hole(key, category, question, measure, cut, add, low_is_bad=False):
    return {"key": key, "category": category, "question": question, "symptom": _symptom(key), "measure": measure,
            "cut": cut, "add": add, "low_is_bad": low_is_bad}


# The why-chain (spec s.13's table, in its order). measure: the per-game number the symptom reads (the board ones at
# the turns in data/playtest.json). cut / add: the kind of card the reslot loop takes out and puts in for it.
# low_is_bad: WotC's line is the p25 deck's median of the measure, not the p75 deck's symptom rate.
HOLES = [
    _hole("screw", "mana", "Am I stuck on lands?", "lands_t4", "weakest_theme", "land_or_cheap_ramp"),
    _hole("colors", "mana", "Wrong colors?", "color_turns", "off_color_land", "color_land"),
    _hole("flood", "mana", "Flooding, or too much ramp?", "flood_turns", "basic_or_ramp", "threat_or_sink"),
    _hole("clunky", "cards", "Hand full of cards I can't cast yet?", "clunky_turns", "expensive_theme",
          "cheap_same_job"),
    _hole("too_much_draw", "cards", "Drawing too much, too few threats?", "extra_draws", "plain_draw", "threat"),
    _hole("out_of_gas", "cards", "Running out of gas?", "empty_turns", "weakest_theme", "draw"),
    _hole("few_bodies", "board", "Not enough creatures?", "bodies_t8", "non_body_theme", "body", low_is_bad=True),
    _hole("small_board", "board", "Board too small to pressure?", "power_t8", "low_power_creature",
          "big_body_or_anthem", low_is_bad=True),
    _hole("no_recovery", "board", "Does my board come back?", "unrecovered", "weakest_theme", "resilience"),
    _hole("trigger_idle", "strategy", "Is my commander's trigger firing?", "fire_turns", "non_firing_theme",
          "firer", low_is_bad=True),
    _hole("stranded", "strategy", "Payoffs without their enablers?", "stranded_turns", "stranded_payoff",
          "producer"),
    _hole("walled", "closing", "A board but walled?", "stopped", "non_evasive_body", "evasion"),
    _hole("no_reach", "closing", "A board but no kill?", "ko1", "weakest_theme", "closer"),
]
KEYS = [h["key"] for h in HOLES]


def _measure_name(h, ctx):
    """The hole's measure at the configured turn (lands_t4, bodies_t8, power_t8 by default)."""
    c = ctx["cut"]
    if h["key"] == "screw":
        return "lands_t%d" % c["screw"]["turn"]
    if h["key"] in ("few_bodies", "small_board"):
        return c[h["key"]]["measure"]
    return h["measure"]


def _floor(x):
    return "%d" % math.floor(x)


def _words(key, ctx, detail):
    """The symptom in plain words with its number, for the finding sentence."""
    c = ctx["cut"][key] if key in ctx["cut"] else {}
    span = lambda s: "%d-%d" % tuple(s["turns"])  # noqa: E731
    if key == "screw":
        return ("you had %d or fewer lands on turn %d or missed %d+ land drops on turns %s"
                % (c["max_lands"], c["turn"], c["missed_drops"], span(c)))
    if key == "colors":
        return "a spell you had the mana for waited on its colors on %d+ of turns %s" % (c["min_turns"], span(c))
    if key == "flood":
        return "you ended %d+ of turns %s holding %d+ lands" % (c["min_turns"], span(c), c["lands_in_hand"])
    if key == "clunky":
        return ("you held %d+ spells you couldn't cast yet (colors aside) on %d+ of turns %s"
                % (c["uncastable"], c["min_turns"], span(c)))
    if key == "too_much_draw":
        return ("you drew %d+ extra cards by turn %d but cast %d or fewer creatures or token makers"
                % (c["extra_cards"], c["by_turn"], c["max_threats"]))
    if key == "out_of_gas":
        return ("you were topdecking on %d+ of turns %s: %d spell in hand at most, and no lands waiting to be played"
                % (c["min_turns"], span(c), c["max_spells"]))
    if key == "few_bodies":
        return "you had %s or fewer creatures on turn %d" % (_floor(c["n"]), c["turn"])
    if key == "small_board":
        return "your creatures had under %d power in all on turn %d" % (math.ceil(c["n"]), c["turn"])
    if key == "no_recovery":
        return ("your board didn't come back: %d turns after a wipe or a big removal it had under %d%% of its power, "
                "or your commander was removed %d+ times and came back late"
                % (c["rounds"], round(100 * c["share"]), c["cmdr_removed"]))
    if key == "trigger_idle":
        return ("%s was out on %d+ of turns %s but its trigger happened on %d or fewer of them"
                % (ctx["commander"], c["min_out"], span(c), c["max_fires"]))
    if key == "stranded":
        if detail:
            return ("%s sat on the battlefield %d+ turns with nothing of yours making %s"
                    % (detail["payoff"], c["min_turns"], _RES_WORDS[detail["resource"]]))
        return "a payoff sat on the battlefield %d+ turns with nothing of yours feeding it" % c["min_turns"]
    if key == "walled":
        return ("blockers stopped (or kept home) as much of your power as got through on turns %s, with a board on "
                "turn %d (%d+ power, WotC's p25 deck)" % (span(c), c["power_turn"], math.ceil(c["n"])))
    if key == "no_reach":
        return ("you had a board on turn %d (%d+ power, WotC's p25 deck) but knocked nobody out by turn %d"
                % (c["power_turn"], math.ceil(c["n"]), c["ko_after"]))
    return key


def _pct(x):
    """A share in plain words: whole percents, one decimal under 10% (WotC's p75 deck runs out of gas in 0.6%)."""
    v = 100 * x
    return "%d%%" % round(v) if v >= 10 or v == round(v) else "%.1f%%" % v


def _wotc_words(key, ctx, w):
    """The finding's second sentence: the deck's number next to WotC's line."""
    if w["kind"] == "rate":
        return ("Across all %d games it happened in %s of games; WotC precons: %s (3 in 4 do better)."
                % (w["n"], _pct(w["value"]), _pct(w["line"])))
    c = ctx["cut"][key]
    if key == "few_bodies":
        what = "your median was %.1f creatures on turn %d" % (w["value"], c["turn"])
    elif key == "small_board":
        what = "your median was %.1f power on turn %d" % (w["value"], c["turn"])
    else:
        what = ("%s's trigger happened on a median %.1f of turns %d-%d"
                % (ctx["commander"], w["value"], c["turns"][0], c["turns"][1]))
    return "Across all %d games %s; WotC precons: %.1f (3 in 4 do better)." % (w["n"], what, w["line"])


def finding(key, ctx, a, nf, b, np_, detail=None, wotc=None):
    """Spec s.14's first sentence, from counts only, then (wotc: holes()' line for the hole, with the game count n)
    spec s.13's comparison with WotC."""
    if nf:
        out = ("In %d of the %d simulated games that missed the pace, %s (games on pace: %d of %d)."
               % (a, nf, _words(key, ctx, detail), b, np_))
    else:
        out = "None of the %d simulated games missed the pace." % np_
    return out + (" " + _wotc_words(key, ctx, wotc) if wotc else "")


def _read(logs, ctx):
    return [(g, m, symptoms(m, ctx)) for g in logs for m in (measures(g, ctx),)]


def rates(logs, ctx):
    """{hole key: the share of the games that show it} (a deck's symptom rate: WotC's line and the references)."""
    rows = _read(logs, ctx)
    n = len(rows) or 1
    return {k: sum(1 for _, _, s in rows if s[k]) / n for k in KEYS}


def _median(rows, name):
    vals = [m[name] for _, m, _ in rows]
    noise = 1.2533 * statistics.pstdev(vals) / math.sqrt(len(vals))  # the standard error of a median
    return statistics.median_grouped(vals), noise


def _asr(p):
    """The arcsine-root scale, asin(sqrt(p)): a rate's sampling noise on it is 1 / (2 sqrt n) whatever the rate."""
    return math.asin(math.sqrt(min(max(p, 0.0), 1.0)))


def _line(h, rows, ctx, P, rate):
    """Where the deck sits against WotC's line for this hole: {"kind" ("rate" or "median"), "measure", "value",
    "line", "distance" (past the line, in WotC's p25-p75 spreads)}, or None when it isn't past the line (or there's no
    reference: before calibration, nothing fires). The spread is never less than the deck's own sampling noise. A
    rate's distance is measured on the arcsine-root scale (spec s.18 item 19), so a symptom WotC barely shows (too
    much draw: its p75 deck 1.6% of games) no longer ranks first the moment it shows; a median's stays in its own
    units."""
    ref = P.get("reference") or {}
    n = len(rows)
    if not h["low_is_bad"]:
        w = (ref.get("symptoms") or {}).get(h["key"]) or {}
        line, lo = w.get("p75"), w.get("p25")
        if line is None or lo is None or rate <= line:
            return None
        return {"kind": "rate", "measure": h["measure"], "value": rate, "line": line,
                "distance": (_asr(rate) - _asr(line)) / max(_asr(line) - _asr(lo), 1 / (2 * math.sqrt(n)))}
    meas = ref.get("measures") or {}
    name = ctx["cut"][h["key"]]["measure"] if h["key"] in ("few_bodies", "small_board") else h["measure"]
    w = meas.get(name) or {}
    line, hi = w.get("p25"), w.get("p75")
    if line is None or hi is None:
        return None
    if h["key"] == "small_board":  # a small board on a thin board is few bodies (spec s.13: bodies fine)
        bodies = (meas.get(ctx["cut"]["few_bodies"]["measure"]) or {}).get("p25")
        if bodies is None or _median(rows, ctx["cut"]["few_bodies"]["measure"])[0] < bodies:
            return None
    value, noise = _median(rows, name)
    if value >= line:
        return None
    return {"kind": "median", "measure": name, "value": value, "line": line,
            "distance": (line - value) / max(hi - line, noise, 1 / n)}


def holes(logs, ctx, P, target_gate=True):
    """The holes that fire on these games (spec s.13): the deck is below its target (ctx["target"]; its pass share is
    ctx["pass_share"] when set, else these games') and past WotC's line for the hole. Furthest past WotC's line first
    (ties in why-chain order): [{"key", "category", "question", "failing" (lost games put down to it first), "nf", "np", "with_failing" /
    "with_passing" (games showing it), "failing_rate", "passing_rate", "rate" (all games), "line_kind" ("rate" or
    "median"), "value" (the deck's number on WotC's line: its rate or its median), "wotc_line", "distance",
    "wotc_rate" (WotC's p75 deck's rate), "wotc_median" (its median deck's), "certified", "acted_on", "finding",
    "measure", "cut", "add", "detail"}]. detail: for stranded, the resource and payoff most often stranded; else None.
    target_gate=False skips rule 1: the calibration's naming check asks only whether the why points at the right
    hole."""
    D = P["diagnosis"]
    rows = _read(logs, ctx)
    n = len(rows)
    if not n:
        return []
    share = ctx.get("pass_share")
    if share is None:
        share = sum(1 for g, _, _ in rows if g["on_pace"]) / n
    target = ctx.get("target")
    if target is None:
        target = playtest.target(P)
    if target_gate and share >= target:
        return []
    fail = [(g, m, s) for g, m, s in rows if not g["on_pace"]]
    nf, np_ = len(fail), n - len(fail)
    first = collections.Counter(next((k for k in KEYS if s[k]), None) for _, _, s in fail)
    sym = (P.get("reference") or {}).get("symptoms") or {}
    cert = P.get("certified") or {}
    low = ctx["coverage"]["share"] < D["low_coverage"]
    out = []
    for i, h in enumerate(HOLES):
        k = h["key"]
        if not applies(k, ctx):
            continue
        a = sum(1 for _, _, s in fail if s[k])
        b = sum(1 for g, _, s in rows if g["on_pace"] and s[k])
        fr, pr = (a / nf if nf else 0.0), (b / np_ if np_ else 0.0)
        line = _line(h, rows, ctx, P, (a + b) / n)
        if line is None:
            continue
        detail = None
        if k == "stranded":
            seen = collections.Counter()
            for g, _, s in fail or rows:
                if s[k]:
                    seen.update(_stranded(g, ctx)[1])
            if seen:
                (res, payoff), _ = min(seen.items(), key=lambda kv: (-kv[1], kv[0]))
                detail = {"resource": res, "payoff": payoff}
        certified = bool((cert.get(k) or {}).get("ok"))
        wotc = sym.get(k) or {}
        out.append((-line["distance"], i, {
            "key": k, "category": h["category"], "question": h["question"], "failing": first[k], "nf": nf,
            "np": np_, "with_failing": a, "with_passing": b, "failing_rate": fr, "passing_rate": pr,
            "rate": (a + b) / n, "line_kind": line["kind"], "value": line["value"], "wotc_line": line["line"],
            "distance": line["distance"], "wotc_rate": wotc.get("p75"), "wotc_median": wotc.get("p50"),
            "certified": certified,
            "acted_on": bool(certified and P.get("calibrated") and (not low or h["category"] in ("mana", "cards"))),
            "finding": finding(k, ctx, a, nf, b, np_, detail, dict(line, n=n)), "measure": _measure_name(h, ctx),
            "cut": h["cut"], "add": h["add"], "detail": detail}))
    return [h for _, _, h in sorted(out, key=lambda x: (x[0], x[1]))]


# ---------------------------------------------------------------------------------------------------- comparing
def paired(before, after, cap=21):
    """The same seeds played by two decks (game i of each): mean change in on-pace (after - before, so negative is
    worse) and in the turn the deck cleared the table (playtest.clear_turn: a game it didn't win, by the cap or by
    dying, counts as cap, so positive is worse and dying sooner never reads as better), each with its paired standard
    error (stdev of the per-game differences / sqrt(n))."""
    n = min(len(before), len(after))
    dp = [int(b["on_pace"]) - int(a["on_pace"]) for a, b in zip(before[:n], after[:n])]
    de = [playtest.clear_turn(b, cap) - playtest.clear_turn(a, cap) for a, b in zip(before[:n], after[:n])]

    def se(d):
        return statistics.stdev(d) / math.sqrt(len(d)) if len(d) > 1 else 0.0

    return {"n": n, "pass": statistics.mean(dp) if n else 0.0, "pass_se": se(dp),
            "end": statistics.mean(de) if n else 0.0, "end_se": se(de)}
