"""Why a deck misses the pace (2026-10-19, spec docs/superpowers/specs/2026-10-19-playtest-design.md section 13).

holes() reads a deck's simulated games (pcb/playtest.py GameLogs) and answers the user's questions ("am I drawing too
much? why don't I have enough creatures? why isn't my board big enough or my strategy working?") as holes in five
categories: mana, cards, board, strategy, closing. Code only: counts from the games, no AI, no popularity input.

Each failing game is put down to the first symptom it shows in a fixed why-chain (HOLES, in order: mana, then cards,
board, strategy, closing), so a game with too few lands and too few creatures counts as too few lands. A hole fires
only when all three gates pass (spec s.13):
  (a) it's the first symptom in at least max(5% of all games, 20% of the failing ones);
  (b) failing games show it at least 1.5x as often as games on pace (a symptom as common in good games explains
      nothing);
  (c) the deck shows it in more of its games than WotC's p75 precon does (data/playtest_model.json: worse than 3 in 4
      WotC decks under the same model).
The per-game cut-offs are hypotheses in data/playtest.json ("diagnosis"); the ones that say "wotc" read WotC's
reference percentiles of per-deck medians (interpolated inside whole numbers; low is bad for bodies and power, so those
use p25 or the median). A wall is power that didn't connect, blocked or kept home: the engine never makes an attack
its blockers would eat, so blocked power alone almost never shows one. Each hole
carries a finding in plain words built from counts only ("In 20 of the 30 simulated games that missed the pace, ...
(games on pace: 2 of 70).") and the kind of card the reslot loop cuts and adds for it.

A hole is acted on only when the calibration certified it (a perturbation that should create it does, on WotC's
decks: scripts/calibrate_playtest.py), the model is calibrated, and, when the parser read under 75% of the deck, only
for mana and cards holes. The others are reported "seen, not acted on".

What it can't see, by name: the board itself (only counts per round, and when each card was first cast and last left
the battlefield, so a card cast twice is on the battlefield from its first cast to its last exit), the opponents'
decks, and what the player would have done differently. Being wiped or losing creatures is never a hole by itself;
only a board that doesn't come back is. The last round of a game that ended may have ended before my turn, so hand
counts (colors, flood, clunky, out of gas, missed drops) leave it out.

HOLES                      the 13 holes in why-chain order: {key, category, question, symptom(log, ctx), measure,
                           cut, add}
context(cdb, model, state, lib, P=None)   what the symptoms read about the deck (ctx)
measures(log, ctx)         one game's numbers (the references store each deck's median of each)
symptoms(m, ctx)           {hole key: bool} from one game's measures
applies(key, ctx)          whether a deck can show the hole (a trigger the compiler read to sit idle, two colors to
                           get wrong)
rates(logs, ctx)           {hole key: share of the games showing it}
holes(logs, ctx, P)        the holes that fire, most failing games first
paired(before, after)      paired differences on the same seeds: pass share and mean end, with standard errors
"""
import collections
import math
import statistics

from . import engine, rules, simcards, web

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


def context(cdb, model, state, lib, P=None):
    """What the symptoms and findings read about a deck: its entries and commander info, the commander's trigger
    (engine.read_trigger) and whether the compiler read it (trig_read: a triggered or activated ability of the
    commanders', the only kind the engine counts firing), each card's web tags and Sim by name (the commanders
    included), the parser's coverage, the role counts and the ranges they're held to, the questionnaire's style, the
    commander names and the cut-offs.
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
            "cmdrs": [c["name"] for c in cmdrs], "commander": engine.short_name(info["card"]), "cut": cutoffs(P)}


# ---------------------------------------------------------------------------------------------------- measures
def _window(rounds, span):
    lo, hi = span
    return [r for r in rounds if lo <= r["t"] <= hi]


def _stranded(log, ctx):
    """(rounds in the window with a stranded payoff, Counter of (resource, payoff) over those rounds). A payoff is a
    permanent of mine on the battlefield that consumes one of STRANDED; it's stranded on a turn when no card of mine
    that makes that resource is on the battlefield or cast that turn (any creature counts for creature_tokens: every
    creature entering feeds "whenever a creature enters")."""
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
        made = set()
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
    color_turns, flood_turns, clunky_turns, extra_draws and threats (cast by the draw turn), empty_turns (no spell
    in hand), bodies_tN and power_tN, big_losses / unrecovered / cmdr_removed / late_recasts (recovery),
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
         "flood_turns": sum(1 for r in _window(hand, F["turns"])
                            if r["mana"] - r["spent"] >= F["unspent"] and r["castable"] == 0)}
    cmdrs = set(ctx["cmdrs"])
    m["clunky_turns"] = sum(1 for r in _window(hand, K["turns"])
                            if r["spells"] >= K["spells"] and r["castable"] == 0 and not cmdrs & set(r["cast"]))
    early = _window(turns, (1, T["by_turn"]))
    steps = len(early) - (1 if log["seat"] == 0 and early and early[0]["t"] == 1 else 0)  # seat 0 skips its first
    m["extra_draws"] = sum(r["drew"] for r in early) - steps
    m["threats"] = sum(r["threats"] for r in early)
    m["empty_turns"] = sum(1 for r in _window(hand, cut["out_of_gas"]["turns"]) if r["spells"] == 0)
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
    "out_of_gas": lambda m, x: m["empty_turns"] >= x["cut"]["out_of_gas"]["min_turns"] and not _flood(m, x),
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


def _symptom(key):
    def check(log, ctx):
        return bool(_SYMPTOMS[key](measures(log, ctx), ctx))
    check.__name__ = "symptom_" + key
    return check


# ---------------------------------------------------------------------------------------------------- the holes
def _hole(key, category, question, measure, cut, add):
    return {"key": key, "category": category, "question": question, "symptom": _symptom(key), "measure": measure,
            "cut": cut, "add": add}


# The why-chain (spec s.13's table, in its order). measure: the per-game number the symptom reads (the board ones at
# the turns in data/playtest.json). cut / add: the kind of card the reslot loop takes out and puts in for it.
HOLES = [
    _hole("screw", "mana", "Am I stuck on lands?", "lands_t4", "weakest_theme", "land_or_cheap_ramp"),
    _hole("colors", "mana", "Wrong colors?", "color_turns", "off_color_land", "color_land"),
    _hole("flood", "mana", "Flooding, or too much ramp?", "flood_turns", "basic_or_ramp", "threat_or_sink"),
    _hole("clunky", "cards", "Hand full of cards I can't cast yet?", "clunky_turns", "expensive_theme",
          "cheap_same_job"),
    _hole("too_much_draw", "cards", "Drawing too much, too few threats?", "extra_draws", "plain_draw", "threat"),
    _hole("out_of_gas", "cards", "Running out of gas?", "empty_turns", "weakest_theme", "draw"),
    _hole("few_bodies", "board", "Not enough creatures?", "bodies_t8", "non_body_theme", "body"),
    _hole("small_board", "board", "Board too small to pressure?", "power_t8", "low_power_creature",
          "big_body_or_anthem"),
    _hole("no_recovery", "board", "Does my board come back?", "unrecovered", "weakest_theme", "resilience"),
    _hole("trigger_idle", "strategy", "Is my commander's trigger firing?", "fire_turns", "non_firing_theme",
          "firer"),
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
        return ("you had %d+ mana left over and nothing to cast on %d+ of turns %s"
                % (c["unspent"], c["min_turns"], span(c)))
    if key == "clunky":
        return ("you held %d+ spells and could cast none of them on %d+ of turns %s"
                % (c["spells"], c["min_turns"], span(c)))
    if key == "too_much_draw":
        return ("you drew %d+ extra cards by turn %d but cast %d or fewer creatures or token makers"
                % (c["extra_cards"], c["by_turn"], c["max_threats"]))
    if key == "out_of_gas":
        return "you started %d+ of turns %s with no spell in hand" % (c["min_turns"], span(c))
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
        return ("blockers stopped (or kept home) as much of your power as got through on turns %s, with %d+ power on "
                "the board on turn %d" % (span(c), math.ceil(c["n"]), c["power_turn"]))
    if key == "no_reach":
        return ("you had %d+ power on the board on turn %d but knocked nobody out by turn %d"
                % (math.ceil(c["n"]), c["power_turn"], c["ko_after"]))
    return key


def finding(key, ctx, a, nf, b, np_, detail=None):
    """Spec s.14's first sentence, from counts only."""
    return ("In %d of the %d simulated games that missed the pace, %s (games on pace: %d of %d)."
            % (a, nf, _words(key, ctx, detail), b, np_))


def _read(logs, ctx):
    return [(g, symptoms(measures(g, ctx), ctx)) for g in logs]


def rates(logs, ctx):
    """{hole key: the share of the games that show it} (a deck's symptom rate: gate (c) and the references)."""
    rows = _read(logs, ctx)
    n = len(rows) or 1
    return {k: sum(1 for _, s in rows if s[k]) / n for k in KEYS}


def holes(logs, ctx, P):
    """The holes that fire on these games (all three gates), most failing games first (ties in why-chain order):
    [{"key", "category", "question", "failing" (failing games put down to it first), "nf", "np", "with_failing" /
    "with_passing" (games showing it), "failing_rate", "passing_rate", "rate" (all games), "wotc_rate" (WotC's p75
    deck: gate c), "wotc_median", "certified", "acted_on", "finding", "measure", "cut", "add", "detail"}].
    detail: for stranded, the resource and payoff most often stranded; else None."""
    D = P["diagnosis"]
    rows = _read(logs, ctx)
    n = len(rows)
    fail = [(g, s) for g, s in rows if not g["on_pace"]]
    nf, np_ = len(fail), n - len(fail)
    if not nf:
        return []
    first = collections.Counter(next((k for k in KEYS if s[k]), None) for _, s in fail)
    ref = (P.get("reference") or {}).get("symptoms") or {}
    cert = P.get("certified") or {}
    low = ctx["coverage"]["share"] < D["low_coverage"]
    out = []
    for i, h in enumerate(HOLES):
        k = h["key"]
        a = sum(1 for _, s in fail if s[k])
        b = sum(1 for g, s in rows if g["on_pace"] and s[k])
        fr, pr = a / nf, (b / np_ if np_ else 0.0)
        wotc = ref.get(k) or {}
        if first[k] < max(D["gate_all"] * n, D["gate_failing"] * nf):  # (a)
            continue
        if not fr or fr < D["gate_lift"] * pr:                          # (b)
            continue
        if wotc.get("p75") is None or (a + b) / n <= wotc["p75"]:      # (c)
            continue
        detail = None
        if k == "stranded":
            seen = collections.Counter()
            for g, s in fail:
                if s[k]:
                    seen.update(_stranded(g, ctx)[1])
            if seen:
                (res, payoff), _ = min(seen.items(), key=lambda kv: (-kv[1], kv[0]))
                detail = {"resource": res, "payoff": payoff}
        certified = bool((cert.get(k) or {}).get("ok"))
        out.append((-first[k], i, {
            "key": k, "category": h["category"], "question": h["question"], "failing": first[k], "nf": nf,
            "np": np_, "with_failing": a, "with_passing": b, "failing_rate": fr, "passing_rate": pr,
            "rate": (a + b) / n, "wotc_rate": wotc["p75"], "wotc_median": wotc.get("p50"), "certified": certified,
            "acted_on": bool(certified and P.get("calibrated") and (not low or h["category"] in ("mana", "cards"))),
            "finding": finding(k, ctx, a, nf, b, np_, detail), "measure": _measure_name(h, ctx), "cut": h["cut"],
            "add": h["add"], "detail": detail}))
    return [h for _, _, h in sorted(out, key=lambda x: (x[0], x[1]))]


# ---------------------------------------------------------------------------------------------------- comparing
def paired(before, after, cap=21):
    """The same seeds played by two decks (game i of each): mean change in on-pace (after - before, so negative is
    worse) and in end turn (a game never over counts as cap, so positive is slower), each with its paired standard
    error (stdev of the per-game differences / sqrt(n))."""
    n = min(len(before), len(after))
    dp = [int(b["on_pace"]) - int(a["on_pace"]) for a, b in zip(before[:n], after[:n])]
    de = [(b["end"] if b["end"] is not None else cap) - (a["end"] if a["end"] is not None else cap)
          for a, b in zip(before[:n], after[:n])]

    def se(d):
        return statistics.stdev(d) / math.sqrt(len(d)) if len(d) > 1 else 0.0

    return {"n": n, "pass": statistics.mean(dp) if n else 0.0, "pass_se": se(dp),
            "end": statistics.mean(de) if n else 0.0, "end_se": se(de)}
