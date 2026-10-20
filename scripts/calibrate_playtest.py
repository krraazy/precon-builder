#!/usr/bin/env python3
"""Calibrate the playtest simulator on WotC's modern precons -> data/playtest_model.json (spec
docs/superpowers/specs/2026-10-19-playtest-design.md section 11).

The simulator's opponents are rates scaled by one number, kappa (the interaction scale), and the table's damage (the
mirror) is what WotC's own precons deal in this same engine. Both are fitted here, together, on WotC's modern (2023+)
standard precons, from one assumption: a pod of WotC precons with a normal amount of interaction ends its games in the
middle of the user's window, turn 12.5. Code only: no AI, no network (the card DB only), no popularity input.

1. Load the decks (pcb/wotcdecks.py) and compile them; decks whose distinct spells the parser reads under 80%
   (parsed, partial or a vanilla body) are listed and left out of the fit, the checks and the references (3-5): their
   numbers would be the parser's, not the deck's.
2. The opponents' blocker table (every creature in all the decks: card data, not a parser read) and the share of
   WotC's removal that can hit an artifact or enchantment (Tagger tags).
3. For each kappa, iterate the mirror to its fixed point: play every deck against the current mirror and set mirror[t]
   to the median damage those games dealt on turn t (interpolated inside whole points, statistics.median_grouped, so
   it moves smoothly with kappa instead of jumping a point), until no turn moves by 0.2 (at most 4 rounds; 8 for the
   first kappa, which starts from no table damage). The same seeds every round and every kappa, so the numbers move
   only with the inputs. Pick the kappa whose median, across decks, of each deck's median end turn (interpolated the
   same way: whole-turn medians step 12 -> 13 -> 14 and never land on 12.5) is closest to 12.5, ties to the larger
   kappa. The default grid goes coarse (0.30-1.20 by 0.15), then by 0.05 within 0.10 of the best.
4. Checks, each recorded with its number (any failure means uncalibrated: the playtest reports, the loop swaps
   nothing): at least 50 decks kept; a refit on the 2023-24 releases puts the 2025-26 decks' median end at 12.5 +- 1;
   two halves of the reference games rank the decks' pass shares alike (Spearman >= 0.85); kappa x0.75 and x1.25 rank
   the decks' mean end alike (>= 0.85, both with kappa*'s mirror: the band varies the interaction, not the table); at
   most 5% of WotC's games end before turn 8.
5. Reference distributions at kappa*, on seed set C (1000 games a deck, like a playtest's reported number): p10 / p25
   / p50 / p75 / p90 across the decks of each deck's pass share, mean end and median first KO, and each deck's own
   numbers (a playtest's WotC percentile; its p25 deck's pass share is the default target, spec s.10). From the same
   games, the diagnosis references (pcb/diagnose.py): the percentiles of each deck's median of every diagnosis measure
   (the board holes' cut-offs read p25 / p50 of these; WotC's line for creatures, power and the trigger's fires is the
   p25), then of each deck's symptom rate, the share of its games showing each hole (WotC's line for the rest is the
   p75). A hole's references count only the decks it can happen in (diagnose.applies and measure_applies: a trigger the
   compiler read to sit idle, two colors to get wrong).
6. Certify each hole (spec s.11.6, revised 2026-10-20): make a change that should create it in every kept deck,
   position by position so the games stay paired, and play both on the same seeds (--cert-games, twice --games by
   default). PERTURBATIONS names each change. A hole is certified when the change lowers the pass share or raises the
   mean end by more than 2 paired standard errors in at least 80% of the decks; the hole is among the top 2 holes past
   WotC's line on the changed deck, without the target gate (does the why point at the right hole?), in at least 70%
   of the changed decks; and the full rule, target gate included, fires it on at most 10% of the unchanged ones. Only
   the 99 change; the commander stays. No recovery has no fair change (a deck can't be made to rebuild slower without
   taking its creatures, which is few bodies): it's reported "seen, not acted on".

What it can't know: the user's own games (no code reads the feedback files). --kappa X writes a hand-chosen kappa
with source "user playtests <date>" and refits only the mirror and the references around it; --show REV_ID prints a
saved deck's simulated numbers, so the user can put them next to the turn a real game ended.

    python3 scripts/calibrate_playtest.py                  # about 10 minutes of CPU
    python3 scripts/calibrate_playtest.py --kappa 0.55     # the user's playtests say so
    python3 scripts/calibrate_playtest.py --show 0123456789ab
"""
import argparse
import collections
import datetime
import json
import os
import re
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pcb import builder, db, diagnose, playtest, revisions, simcards, web, wotcdecks  # noqa: E402
from pcb.simcards import FLYING, MENACE, TRAMPLE, UNBLOCKABLE  # noqa: E402

MODEL_VERSION = 1
TARGET_END = 12.5            # the middle of the user's 10-15 window
COARSE = [0.30, 0.45, 0.60, 0.75, 0.90, 1.05, 1.20]
FINE_STEP, FINE_REACH, GRID_RANGE = 0.05, 0.10, (0.30, 1.20)
MIRROR_TOL, MIRROR_ROUNDS = 0.2, 4
MIN_COVERAGE, MIN_DECKS = 0.80, 50
HOLDOUT_FROM, HOLDOUT_TOL = "2025", 1.0   # fit on releases before 2025, check the ones from 2025 on
SPEARMAN_MIN, TOO_FAST_MAX, BAND = 0.85, 0.05, (0.75, 1.25)
FIT_SEEDS = 7000             # the fit's and the band's games: no playtest seed set (A 1000, B 2000, D 3000, C 5000)
CERT_SEEDS = 9000            # the certification's games, unchanged and changed decks alike
CERT = {"moved": 0.80, "named": 0.70, "false_alarm": 0.10, "se": 2.0}
BASICS = frozenset(builder.BASICS.values()) | frozenset("Snow-Covered " + n for n in builder.BASICS.values())
EVASION = FLYING | MENACE | UNBLOCKABLE | TRAMPLE
COLOR_ORDER = "WUBRGC"
PCTS = ("p10", "p25", "p50", "p75", "p90")
ASSUMPTION = ("A pod of WotC precons with a normal amount of interaction ends its games on turn 12.5, the middle of "
              "the user's 10-15 window: kappa is the interaction scale at which WotC's median modern precon does.")


# ---------------------------------------------------------------------------------------------------- numbers
def pcts(values):
    """p10 / p25 / p50 / p75 / p90 (statistics.quantiles, exclusive, like analyze_precons), kept inside the data."""
    v = sorted(x for x in values if x is not None)
    if len(v) < 2:
        return {k: (v[0] if v else None) for k in PCTS}
    d, q = statistics.quantiles(v, n=10), statistics.quantiles(v, n=4)
    raw = (d[0], q[0], statistics.median(v), q[2], d[8])
    return {k: round(min(max(x, v[0]), v[-1]), 4) for k, x in zip(PCTS, raw)}


def spearman(a, b):
    try:
        return round(statistics.correlation(a, b, method="ranked"), 4)
    except (statistics.StatisticsError, ValueError):  # fewer than 2 decks, or every deck the same
        return None


def mirror_of(dmg):
    """mirror[t] = the median damage dealt on turn t, over the games that reached it (index 0 unused; a turn no game
    reached keeps the turn before's value)."""
    out, last = [0.0], 0.0
    for t in range(1, len(dmg)):
        if dmg[t]:
            last = round(max(0.0, statistics.median_grouped(dmg[t])), 2)
        out.append(last)
    return out


def grid_of(text):
    """--grid: "0.5,1.0" or "0.30..1.20" (by 0.05) or "0.30..1.20:0.15"."""
    if not text:
        return None
    m = re.fullmatch(r"\s*([\d.]+)\s*\.\.\s*([\d.]+)\s*(?::\s*([\d.]+))?\s*", text)
    if m:
        lo, hi, step = float(m.group(1)), float(m.group(2)), float(m.group(3) or FINE_STEP)
        return [round(lo + i * step, 3) for i in range(int(round((hi - lo) / step)) + 1)]
    return [round(float(x), 3) for x in text.split(",") if x.strip()]


# ---------------------------------------------------------------------------------------------------- games
def base_params():
    """data/playtest.json alone, the hypotheses: the model file being rewritten never feeds its own fit."""
    with open(simcards.PATH) as f:
        P = json.load(f)
    P["calibrated"] = False
    return P


def compile_decks(cdb, decks):
    rows = []
    for d in decks:
        lib, cmdrs = simcards.compile_deck(cdb, d["deck"], d["info"])
        rows.append({"name": d["name"], "release_date": d["release_date"], "lib": lib, "cmdrs": cmdrs,
                     "coverage": round(simcards.coverage(lib)["share"], 3),
                     "state": {"deck": d["deck"], "info": d["info"], "bracket": 2}})
    return rows


def end_mid(logs, cap):
    """A deck's median end turn, interpolated inside whole turns (statistics.median_grouped; a game never over counts
    as turn cap). A plain median of whole turns is lumpy: across WotC's decks it moves 12 -> 13 -> 13 -> 14 as kappa
    grows, never landing on 12.5, and "closest, ties to the larger" then picks the top of a plateau."""
    return round(statistics.median_grouped([g["end"] if g["end"] is not None else cap for g in logs]), 3)


def sweep(rows, P, n, base=FIT_SEEDS):
    """Each deck's n games with seeds base + i: ([its summary, plus "end_mid"], damage dealt per turn over every
    game)."""
    P = dict(P, seeds=dict(P["seeds"], fit=[base, n]))
    pace = P["pace"]["wotc"]
    per, dmg = [], [[] for _ in range(P["max_turn"] + 1)]
    for r in rows:
        logs = playtest.run(r["lib"], r["cmdrs"], P, "fit")
        for g in logs:
            for t in g["turns"]:
                dmg[t["t"]].append(t["damage"])
        per.append(dict(playtest.summarize(logs, pace), end_mid=end_mid(logs, P["max_turn"] + 1)))
    return per, dmg


def game_end(per):
    """The fit's number: the median across decks of each deck's (interpolated) median end turn."""
    return round(statistics.median(s["end_mid"] for s in per), 3)


def fixed_point(rows, P, kappa, mirror, n, rounds=MIRROR_ROUNDS):
    """The mirror at this kappa: play, re-measure, repeat until no turn moves by MIRROR_TOL. Returns the mirror the
    last games were played with and those games' summaries."""
    P = dict(P, kappa=kappa)
    for i in range(1, rounds + 1):
        per, dmg = sweep(rows, dict(P, mirror=mirror), n)
        new = mirror_of(dmg)
        change = max(abs(a - b) for a, b in zip(new, mirror))
        if change < MIRROR_TOL or i == rounds:
            return {"kappa": kappa, "mirror": mirror, "per": per, "change": round(change, 3), "rounds": i,
                    "converged": change < MIRROR_TOL, "end": game_end(per)}
        mirror = new


def pick(results):
    """The kappa whose median game end is closest to 12.5; ties to the larger kappa."""
    return min(results.values(), key=lambda r: (abs(r["end"] - TARGET_END), -r["kappa"]))


def fit(rows, P, grid, n, say, warm=None):
    """(best, {kappa: result}) over the grid, or coarse then fine when grid is None. Each kappa's mirror starts from
    the nearest kappa already fitted (warm: another fit's mirrors), else from no table damage: that cold start gets
    twice the rounds, since every later kappa starts from it."""
    results = {}

    def at(k):
        known = dict(warm or {})
        known.update({x: r["mirror"] for x, r in results.items()})
        start = known[min(known, key=lambda x: (abs(x - k), x))] if known else [0.0] * (P["max_turn"] + 1)
        c0 = time.process_time()
        r = results[k] = fixed_point(rows, P, k, start, n, MIRROR_ROUNDS * (1 if known else 2))
        say("  kappa %.2f: median game end %.2f, WotC median on pace %.0f%% (%d mirror rounds, last change %.2f; "
            "%.0f s CPU)" % (k, r["end"], 100 * statistics.median(s["pass_share"] for s in r["per"]), r["rounds"],
                             r["change"], time.process_time() - c0))

    if grid:
        for k in grid:
            at(k)
    else:
        for k in COARSE:
            at(k)
        best = pick(results)["kappa"]
        steps = int(round(FINE_REACH / FINE_STEP))
        for i in list(range(-steps, 0)) + list(range(1, steps + 1)):
            k = round(best + i * FINE_STEP, 2)
            if GRID_RANGE[0] <= k <= GRID_RANGE[1] and k not in results:
                at(k)
    return pick(results), results


def holdout(kept, P, grid, n, say, warm):
    """Refit on the releases before 2025 and play the ones from 2025 on at that kappa and mirror."""
    old = [r for r in kept if r["release_date"] < HOLDOUT_FROM]
    new = [r for r in kept if r["release_date"] >= HOLDOUT_FROM]
    if not old or not new:
        return {"value": None, "ok": False, "note": "needs kept decks from both before and after %s" % HOLDOUT_FROM}
    say("Holdout: refit on %d decks released before %s" % (len(old), HOLDOUT_FROM))
    best, _ = fit(old, P, grid, n, say, warm)
    per, _ = sweep(new, dict(P, kappa=best["kappa"], mirror=best["mirror"]), n)
    v = game_end(per)
    return {"value": v, "ok": abs(v - TARGET_END) <= HOLDOUT_TOL, "kappa": best["kappa"], "fit_decks": len(old),
            "decks": len(new), "target": [TARGET_END - HOLDOUT_TOL, TARGET_END + HOLDOUT_TOL]}


def reference(rows, P, n):
    """Seed set C at kappa*: each deck's numbers, the two halves' pass shares, and the share of games over too fast.
    A row with a diagnosis context ("ctx") also keeps each game's diagnosis measures (row["games"]: [(on pace,
    measures)]) for diagnosis_reference."""
    pace = P["pace"]["wotc"]
    decks, halves, fast, games = [], ([], []), 0, 0
    for r in rows:
        logs = playtest.run(r["lib"], r["cmdrs"], P, "C", n=n)
        if "ctx" in r:
            r["games"] = [(g["on_pace"], diagnose.measures(g, r["ctx"])) for g in logs]
        s = playtest.summarize(logs, pace)
        h = len(logs) // 2
        halves[0].append(playtest.summarize(logs[:h], pace)["pass_share"])
        halves[1].append(playtest.summarize(logs[h:], pace)["pass_share"])
        fast += sum(1 for g in logs if g["too_fast"])
        games += len(logs)
        decks.append({"name": r["name"], "release_date": r["release_date"], "pass_share": s["pass_share"],
                      "mean_end": s["mean_end"], "ko1_median": s["ko1_median"], "end_median": s["end_median"],
                      "received_per_game": s["received_per_game"]})
    return decks, halves, round(fast / games, 4) if games else None


def band(rows, P, best, n):
    out, ends = {}, []
    for key, f in zip(("low", "high"), BAND):
        k = round(best["kappa"] * f, 4)
        per, _ = sweep(rows, dict(P, kappa=k, mirror=best["mirror"]), n)
        ends.append([s["mean_end"] for s in per])
        out[key] = {"kappa": k, "pass_share": pcts(s["pass_share"] for s in per),
                    "mean_end": pcts(s["mean_end"] for s in per)}
    return out, spearman(*ends)


# ---------------------------------------------------------------------------------------------------- diagnosis
def diagnosis_reference(rows, P):
    """(measures, symptoms): p10-p90 across the decks of each deck's median of each diagnosis measure, then of each
    deck's share of games showing each hole, with the board holes' cut-offs read from those measures. A hole (and its
    measures) counts only the decks it applies to. Each row's ctx gets the new cut-offs (the certification reads them).
    A deck's median is interpolated inside whole numbers (statistics.median_grouped, as for the fit's end turns):
    WotC's decks have 4 or 5 creatures on turn 8, so whole-number medians put the p25 deck at exactly 4, and "4 or
    fewer" is half of a typical deck's games; interpolated, the p25 deck's number says where inside 4 its games sit."""
    meds = collections.defaultdict(list)
    for r in rows:
        ms = [m for _, m in r["games"]]
        for k in ms[0] if ms else ():
            if diagnose.measure_applies(k, r["ctx"]):  # a trigger's fires only in decks whose trigger was read
                meds[k].append(statistics.median_grouped([m[k] for m in ms]))
    measures = {k: pcts(v) for k, v in sorted(meds.items())}
    cut = diagnose.cutoffs(dict(P, reference=dict(P.get("reference") or {}, measures=measures)))
    rates = collections.defaultdict(list)
    for r in rows:
        ctx = r["ctx"]
        ctx["cut"] = cut
        seen = collections.Counter()
        for _, m in r["games"]:
            seen.update(k for k, v in diagnose.symptoms(m, ctx).items() if v)
        for k in diagnose.KEYS:
            if diagnose.applies(k, ctx) and r["games"]:
                rates[k].append(seen[k] / len(r["games"]))
    return measures, {k: pcts(rates[k]) for k in diagnose.KEYS}


def _copy(sim, **over):
    s = simcards.Sim()
    for k in simcards.Sim.__slots__:
        setattr(s, k, getattr(sim, k))
    for k, v in over.items():
        setattr(s, k, v)
    return s


def _blank(name, cmc, generic, pips):
    """A card that does nothing for its cost: the changes' dead card (a sorcery with no rules text read)."""
    s = simcards.Sim()
    s.name, s.cmc, s.generic, s.pips, s.x = name, cmc, generic, dict(pips), False
    s.land, s.land_colors, s.etapped, s.fetch, s.mdfc_land = False, frozenset(), False, False, None
    s.creature, s.power, s.tough, s.pt_est, s.kw, s.types = False, 0, 0, False, 0, frozenset()
    s.abilities, s.role, s.fires, s.quality, s.unparsed = (), "synergy", False, "parsed", ()
    s.is_cmdr, s.legendary, s.perm, s.ctypes, s.body, s.pt_dyn = False, False, False, frozenset({"sorcery"}), False, None
    return s


def _blank_of(sim):
    return _blank("Blank " + sim.name, sim.cmc, sim.generic, sim.pips)


def _cantrip_of(sim):
    """The card turned into a sorcery that draws one card, at its own cost (only what it does changes)."""
    s = _blank("Cantrip " + sim.name, sim.cmc, sim.generic, sim.pips)
    s.abilities, s.role = (simcards.Ability("spell", frozenset(), "draw", 1, {}),), "draw"
    return s


def _spread(idx, k):
    """k of these positions, evenly spaced (all of them when there are k or fewer)."""
    return list(idx) if len(idx) <= k else [idx[i * len(idx) // k] for i in range(k)]


def _put(lib, changes):
    """The library with these positions changed, every other position the same card; None when nothing changes."""
    return [changes.get(i, s) for i, s in enumerate(lib)] if changes else None


def _basics(lib):
    """({color: the first basic land of that color}, {color: how many basics})."""
    first, n = {}, collections.Counter()
    for s in lib:
        if s.land and s.name in BASICS and len(s.land_colors) == 1:
            c = next(iter(s.land_colors))
            n[c] += 1
            first.setdefault(c, s)
    return first, n


def _mana(lib, ctx):
    blank = _blank("Blank 4-drop", 4, 4, {})
    return _put(lib, {i: blank for i in _spread([i for i, s in enumerate(lib) if s.land], 6)})


def _colors(lib, ctx):
    first, n = _basics(lib)
    if len(n) < 2:
        return None
    a, b = sorted(n, key=lambda c: (-n[c], COLOR_ORDER.index(c)))[:2]
    return _put(lib, {i: first[a] for i, s in enumerate(lib)
                      if s.land and s.name in BASICS and s.land_colors == frozenset(b)})


def _flood(lib, ctx):
    first, n = _basics(lib)
    if not n:
        return None
    basic = first[min(n, key=lambda c: (-n[c], COLOR_ORDER.index(c)))]
    return _put(lib, {i: basic for i in _spread([i for i, s in enumerate(lib) if not s.land], 6)})


def _clunky(lib, ctx):
    cheap = [i for i, s in enumerate(lib) if not s.land and s.mdfc_land is None and not s.x and s.cmc <= 3]
    return _put(lib, {i: _copy(lib[i], cmc=6, generic=max(0, 6 - sum(lib[i].pips.values())))
                      for i in _spread(cheap, 6)})


def _bodies(lib, ctx):
    return _put(lib, {i: _blank_of(lib[i]) for i in [i for i, s in enumerate(lib) if s.creature][::2]})


def _small_board(lib, ctx):
    out = {}
    for i, s in enumerate(lib):
        abil = tuple(a._replace(extra=dict(a.extra, p=a.extra["p"] // 2))
                     if a.effect == "tokens" and isinstance(a.extra.get("p"), int) else a for a in s.abilities)
        if s.creature or abil != s.abilities:
            out[i] = _copy(s, power=s.power // 2 if s.creature else s.power, abilities=abil)
    return _put(lib, out)


def _is_threat(s):
    """What the engine counts as a threat cast: a creature or a token maker (playtest.py's "threats")."""
    return s.creature or any(a.effect == "tokens" for a in s.abilities)


def _too_much_draw(lib, ctx):
    return _put(lib, {i: _cantrip_of(lib[i]) for i in _spread([i for i, s in enumerate(lib) if _is_threat(s)], 6)})


def _out_of_gas(lib, ctx):
    return _put(lib, {i: _blank_of(s) for i, s in enumerate(lib) if s.role == "draw"})


def stranded_resource(lib, ctx):
    """(resource, payoff positions, producer positions) for the stranded change, or None. The resource is the deck's
    biggest web resource (most producers + consumers among the 99, web.metrics' order) of those a payoff can sit
    stranded on (diagnose.STRANDED) with a permanent payoff in the 99. Creature tokens are left out: any creature
    feeds their payoffs (diagnose reads it so), so taking their producers is taking the creatures, the bodies change.
    Producers that are also payoffs for it stay, as payoffs."""
    tags = lambda s: ctx["web"].get(s.name) or web.EMPTY  # noqa: E731
    best = None
    for rank, r in enumerate(diagnose.STRANDED):
        if r == "creature_tokens":
            continue
        cons = [i for i, s in enumerate(lib) if not s.land and r in tags(s)["consumes"]]
        pay = [i for i in cons if lib[i].perm]
        prod = [i for i, s in enumerate(lib) if not s.land and r in tags(s)["produces"] and i not in pay]
        if pay and prod and (best is None or (len(prod) + len(cons), -rank) > best[0]):
            best = ((len(prod) + len(cons), -rank), r, pay, prod)
    return best[1:] if best else None


def _stranded(lib, ctx):
    found = stranded_resource(lib, ctx)
    return _put(lib, {i: _blank_of(lib[i]) for i in found[2]}) if found else None


def _strategy(lib, ctx):
    if not diagnose.applies("trigger_idle", ctx):  # trigger decks only, and only a trigger the compiler read
        return None
    return _put(lib, {i: _blank_of(s) for i, s in enumerate(lib) if s.fires})


def _closing(lib, ctx):
    out = {}
    for i, s in enumerate(lib):
        abil = []
        for a in s.abilities:
            if a.effect == "anthem":
                continue
            if a.effect == "grant" and isinstance(a.amount, int) and a.amount & EVASION:
                if not a.amount & ~EVASION:
                    continue
                a = a._replace(amount=a.amount & ~EVASION)
            if a.effect in ("tokens", "equip") and a.extra.get("kw", 0) & EVASION:
                a = a._replace(extra=dict(a.extra, kw=a.extra["kw"] & ~EVASION))
            abil.append(a)
        abil = tuple(abil)
        if s.kw & EVASION or abil != s.abilities:
            out[i] = _copy(s, kw=s.kw & ~EVASION, abilities=abil)
    return _put(lib, out)


# spec s.11.6: kind -> (the change, the holes it should create, what it does)
PERTURBATIONS = {
    "mana": (_mana, ("screw",), "6 lands become blank 4-drops"),
    "colors": (_colors, ("colors",), "the second color's basics become the first color's"),
    "flood": (_flood, ("flood",), "6 spells become basics"),
    "clunky": (_clunky, ("clunky",), "6 spells of mana value 3 or less cost 6"),
    "too_much_draw": (_too_much_draw, ("too_much_draw",), "6 creatures or token makers become draw-1 sorceries"),
    "out_of_gas": (_out_of_gas, ("out_of_gas",), "the draw cards become blanks"),
    "bodies": (_bodies, ("few_bodies",), "half the creatures become blanks"),
    "small_board": (_small_board, ("small_board",), "creatures and creature tokens at half power"),
    "strategy": (_strategy, ("trigger_idle",), "the cards that fire the commander's trigger become blanks"),
    "stranded": (_stranded, ("stranded",), "the producers of the deck's biggest web resource become blanks"),
    "closing": (_closing, ("walled", "no_reach"), "evasion, trample and anthems removed"),
}


def perturb(kind, lib, ctx):
    """The library with PERTURBATIONS[kind]'s change, or None when it doesn't apply (one color, no trigger)."""
    return PERTURBATIONS[kind][0](lib, ctx)


def moved(d):
    """The change hurt: pass share lower, or mean end later, by more than 2 paired standard errors."""
    return -d["pass"] > CERT["se"] * d["pass_se"] or d["end"] > CERT["se"] * d["end_se"]


def certify_hole(moved, named, alarm, decks):
    """Spec s.11.6's three counts, as shares of the decks the change applied to."""
    return {"ok": bool(decks) and moved >= CERT["moved"] and named >= CERT["named"] and alarm <= CERT["false_alarm"],
            "decks": decks, "moved": round(moved, 3), "named": round(named, 3), "false_alarm": round(alarm, 3)}


def certify(rows, P, n, say):
    """{hole: {"ok", "decks", "moved", "named", "false_alarm", "perturbation"}} for every hole: each change played
    against the same deck unchanged, n games on the certification seeds. False alarms are the full rule on the
    unchanged deck (below the target: WotC's p25 deck's pass share from P's reference); naming is the holes past WotC's
    line on the changed deck, without the target gate."""
    P = dict(P, seeds=dict(P["seeds"], cert=[CERT_SEEDS, n]))
    cap = P["max_turn"] + 1
    target = playtest.target(P)
    tally = {k: collections.Counter() for _, keys, _ in PERTURBATIONS.values() for k in keys}
    for r in rows:
        ctx, base, fired = dict(r["ctx"], target=target, pass_share=None), None, set()
        for kind, (change, keys, _) in PERTURBATIONS.items():
            lib = change(r["lib"], ctx)
            if lib is None:
                continue
            if base is None:
                base = playtest.run(r["lib"], r["cmdrs"], P, "cert")
                fired = {h["key"] for h in diagnose.holes(base, ctx, P)}
            logs = playtest.run(lib, r["cmdrs"], P, "cert")
            hurt = moved(diagnose.paired(base, logs, cap))
            top = [h["key"] for h in diagnose.holes(logs, ctx, P, target_gate=False)[:2]]
            for k in keys:
                tally[k].update(decks=1, moved=hurt, named=k in top, alarm=k in fired)
    out = {}
    for kind, (_, keys, label) in PERTURBATIONS.items():
        for k in keys:
            t = tally[k]
            d = t["decks"]
            out[k] = dict(certify_hole(t["moved"] / d if d else 0.0, t["named"] / d if d else 0.0,
                                       t["alarm"] / d if d else 0.0, d), perturbation=label)
            say("  %-13s %s: %d decks; hurt %.0f%%, named in the top 2 %.0f%%, fires unchanged %.0f%% -> %s"
                % (k, label, d, 100 * out[k]["moved"], 100 * out[k]["named"], 100 * out[k]["false_alarm"],
                   "certified" if out[k]["ok"] else "not certified"))
    for k in diagnose.KEYS:
        out.setdefault(k, {"ok": False, "decks": 0,
                           "note": "spec s.11.6 has no fair change that creates it: seen, not acted on"})
    return {k: out[k] for k in diagnose.KEYS}


# ---------------------------------------------------------------------------------------------------- main
def calibrate(a, say):
    con = db.connect()
    try:
        cdb = builder.CardDB(con)
        decks = wotcdecks.load(cdb, con)
    finally:
        con.close()
    if a.decks and a.decks < len(decks):  # an even spread over the release dates, so the holdout has both eras
        n = a.decks
        decks = [decks[i] for i in sorted({round(j * (len(decks) - 1) / max(1, n - 1)) for j in range(n)})]
    rows = compile_decks(cdb, decks)
    kept = [r for r in rows if r["coverage"] >= MIN_COVERAGE]
    precon_model = builder.load_model()
    excluded = [r for r in rows if r["coverage"] < MIN_COVERAGE]
    say("WotC's %d modern precons: %d kept, %d under %d%% read%s" % (
        len(rows), len(kept), len(excluded), 100 * MIN_COVERAGE,
        (": " + ", ".join("%s %.0f%%" % (r["name"], 100 * r["coverage"]) for r in excluded)) if excluded else ""))
    P = base_params()
    P["blockers"] = wotcdecks.blockers(decks)
    share = wotcdecks.noncreature_removal_share(cdb, decks)
    P["opponents"]["noncreature_removal_share"] = share
    ref_n = a.ref_games or P["seeds"]["C"][1]
    today = datetime.date.today().isoformat()
    checks = {"decks_kept": {"value": len(kept), "ok": len(kept) >= MIN_DECKS, "min": MIN_DECKS}}

    if a.kappa is not None:
        source = "user playtests %s" % today
        say("kappa set by hand: %.2f (mirror refitted at it)" % a.kappa)
        best, results = fit(kept, P, [round(a.kappa, 3)], a.games, say)
        checks["holdout_end"] = {"value": None, "ok": True, "note": "kappa set by hand: nothing refitted"}
    else:
        source = ("scripts/calibrate_playtest.py: kappa fitted on WotC's %d modern precons (2023+) so their median "
                  "game ends on turn %s" % (len(kept), TARGET_END))
        say("Fitting kappa and the mirror (%d games a deck)" % a.games)
        best, results = fit(kept, P, grid_of(a.grid), a.games, say)
        checks["holdout_end"] = holdout(kept, P, grid_of(a.grid), a.games, say,
                                        {k: r["mirror"] for k, r in results.items()})
    P.update(kappa=best["kappa"], mirror=best["mirror"])
    for r in kept:
        r["ctx"] = diagnose.context(cdb, precon_model, r["state"], r["lib"], P)
    say("kappa* %.2f; reference run: %d games a deck on seed set C" % (best["kappa"], ref_n))
    ref, halves, fast = reference(kept, P, ref_n)
    measures, symptoms = diagnosis_reference(kept, P)
    for r in kept:
        r.pop("games", None)
    cert_n = a.cert_games or 2 * a.games
    say("Certifying the holes: %d games a deck, each change against the same deck unchanged" % cert_n)
    certified = certify(kept, dict(P, reference={"measures": measures, "symptoms": symptoms,
                                                  "pass_share": pcts(d["pass_share"] for d in ref)}), cert_n, say)
    rho = spearman(*halves)
    checks["seed_stability"] = {"value": rho, "ok": rho is not None and rho >= SPEARMAN_MIN, "min": SPEARMAN_MIN}
    bands, rho_k = band(kept, P, best, a.games)
    checks["kappa_band"] = {"value": rho_k, "ok": rho_k is not None and rho_k >= SPEARMAN_MIN, "min": SPEARMAN_MIN}
    checks["too_fast"] = {"value": fast, "ok": fast is not None and fast <= TOO_FAST_MAX, "max": TOO_FAST_MAX}

    received = {k: round(statistics.median(d["received_per_game"][k] for d in ref), 3) if ref else None
                for k in ("removal", "wipes")}
    return {
        "about": "Fitted by scripts/calibrate_playtest.py (spec s.11): kappa and the mirror win over "
                 "data/playtest.json's hypotheses; the references are WotC's own precons under the same model.",
        "version": MODEL_VERSION, "parser_version": simcards.PARSER_VERSION, "date": today, "source": source,
        "assumption": ASSUMPTION,
        "kappa": best["kappa"], "mirror": best["mirror"],
        "blockers": P["blockers"], "noncreature_removal_share": share,
        "reference": {"games": ref_n, "seed_set": "C", "decks_n": len(ref),
                      "pass_share": pcts(d["pass_share"] for d in ref), "mean_end": pcts(d["mean_end"] for d in ref),
                      "ko1_median": pcts(d["ko1_median"] for d in ref),
                      "end_median": pcts(d["end_median"] for d in ref), "received_per_game": received,
                      "decks": ref, "measures": measures, "symptoms": symptoms},
        "checks": checks, "calibrated": all(c["ok"] for c in checks.values()), "certified": certified,
        "excluded": [r["name"] for r in excluded],
        "calibration": {"fit_games": a.games, "fit_seeds": FIT_SEEDS, "target_end": TARGET_END,
                        "mirror_rounds": MIRROR_ROUNDS, "mirror_tolerance": MIRROR_TOL, "min_coverage": MIN_COVERAGE,
                        "decks": len(rows), "coverage": {r["name"]: r["coverage"] for r in rows},
                        "grid": [{"kappa": k, "end": r["end"], "rounds": r["rounds"], "change": r["change"],
                                  "converged": r["converged"],
                                  "pass_share_p50": statistics.median(s["pass_share"] for s in r["per"])}
                                 for k, r in sorted(results.items())],
                        "band": bands, "cert_games": cert_n, "cert_seeds": CERT_SEEDS,
                        "certify": {k: CERT[k] for k in ("moved", "named", "false_alarm", "se")}},
    }


def dump(model, path):
    """JSON with one line per number list (the mirror, each blocker), so the file reads and diffs."""
    text = re.sub(r"\[\s*(-?[\d.]+(?:\s*,\s*-?[\d.]+)*)\s*\]",
                  lambda m: "[" + ", ".join(x.strip() for x in m.group(1).split(",")) + "]",
                  json.dumps(model, indent=1))
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        f.write(text + "\n")
    os.replace(tmp, path)


def summary(m, say):
    ref, c = m["reference"], m["checks"]
    say("")
    say("kappa* %.2f (%s)" % (m["kappa"], m["source"]))
    say("  mirror (table damage a turn, turns 1-20): %s" % " ".join("%g" % x for x in m["mirror"][1:]))
    say("  blockers: %d WotC creatures; removal that can hit an artifact or enchantment: %.0f%%"
        % (len(m["blockers"]), 100 * m["noncreature_removal_share"]))
    for k, label in (("pass_share", "on pace"), ("mean_end", "mean end"), ("ko1_median", "first KO"),
                     ("end_median", "game end")):
        say("  WotC %-9s p10 %-6s p25 %-6s p50 %-6s p75 %-6s p90 %s" % ((label,) + tuple(ref[k][p] for p in PCTS)))
    say("  interaction received a game (median deck): %s removal, %s wipes"
        % (ref["received_per_game"]["removal"], ref["received_per_game"]["wipes"]))
    meas = ref.get("measures") or {}
    if meas.get("bodies_t8") and meas.get("power_t8"):
        say("  WotC on turn 8 (each deck's median): creatures p25 %s p50 %s, power p25 %s p50 %s"
            % (meas["bodies_t8"]["p25"], meas["bodies_t8"]["p50"], meas["power_t8"]["p25"], meas["power_t8"]["p50"]))
    cert = m.get("certified") or {}
    if cert:
        say("  holes certified: %s" % (", ".join(k for k, v in cert.items() if v["ok"]) or "none"))
        say("  not certified (seen, not acted on): %s" % (", ".join(k for k, v in cert.items() if not v["ok"])
                                                          or "none"))
    for k, v in c.items():
        say("  check %-15s %-8s %s" % (k, v["value"], "ok" if v["ok"] else "FAILED"))
    say("  %s" % ("calibrated" if m["calibrated"] else "UNCALIBRATED: the playtest reports, the loop swaps nothing"))
    P = base_params()
    say("  target: %s (data/playtest.json default_target %s, spec s.10)"
        % (playtest.target_words(dict(P, reference=ref)), P["default_target"]))


def show(rev_id, say):
    """A saved deck's simulated numbers under the committed model, for the user's own playtest notes."""
    con = db.connect()
    try:
        cdb = builder.CardDB(con)
    finally:
        con.close()
    st = revisions.Store().load_revision(cdb, rev_id)
    P = simcards.params()
    pace = playtest.pace_for(st, P)
    P.update(pace_key=pace["key"], bracket=(st.get("tuned") or {}).get("bracket") or st.get("bracket") or 2)
    lib, cmdrs = simcards.compile_deck(cdb, st["deck"], st["info"])
    style = (st.get("deck_brief") or {}).get("style") or ""
    s = playtest.summarize(playtest.run(lib, cmdrs, P, "C", style=style), pace)
    cov = simcards.coverage(lib)
    lo, hi = pace["end"]
    say("%s (revision %s): %s simulated games, pace: one opponent out by turn %d or the game over on turns %d-%d"
        % (" + ".join(st["info"]["names"]), rev_id, format(s["games"], ","), pace["ko_by"], lo, hi))
    say("  on pace in %.0f%% of games (simulated; 95%% interval %.0f-%.0f%%)"
        % (100 * s["pass_share"], 100 * s["interval"][0], 100 * s["interval"][1]))
    say("  first KO turn %g, game over turn %g (medians, simulated); mean end turn %.1f"
        % (s["ko1_median"], s["end_median"], s["mean_end"]))
    say("  KO by turn %d in %.0f%%, game over on turns %d-%d in %.0f%%, never over by turn 20 in %.0f%% (simulated)"
        % (pace["ko_by"], 100 * s["ko_by8_share"], lo, hi, 100 * s["end_window_share"], 100 * s["never_share"]))
    say("  interaction received a game (simulated): %s removal, %s wipes; my KOs by %s"
        % (s["received_per_game"]["removal"], s["received_per_game"]["wipes"],
           ", ".join("%s %d" % kv for kv in s["causes"].items()) or "nothing"))
    say("  read %d of %d spells%s" % (cov["read"], cov["total"],
                                      "; unread: " + ", ".join(cov["unread"]) if cov["unread"] else ""))
    ref = (P.get("reference") or {}).get("pass_share") or {}
    if ref.get("p50") is not None:
        say("  WotC's precons under the same model: %.0f%% on pace at the median (p25 %.0f%%, p75 %.0f%%)"
            % (100 * ref["p50"], 100 * ref["p25"], 100 * ref["p75"]))
    say("  model: kappa %s, %s" % (P["kappa"], "calibrated" if P["calibrated"] else "uncalibrated (report only)"))
    return s


def main(argv=None):
    ap = argparse.ArgumentParser(description="Calibrate the playtest on WotC's modern precons.")
    ap.add_argument("--games", type=int, default=100, help="games a deck while fitting kappa and the mirror")
    ap.add_argument("--ref-games", type=int, default=None, help="games a deck for the references (seed set C's 1000)")
    ap.add_argument("--cert-games", type=int, default=None, help="games a deck for each certification change "
                                                                 "(default: twice --games)")
    ap.add_argument("--grid", default=None, help='kappas to try: "0.5,1.0" or "0.30..1.20[:step]" '
                                                 "(default: by 0.15, then by 0.05 near the best)")
    ap.add_argument("--decks", type=int, default=None, help="use N decks spread over the release dates (tests)")
    ap.add_argument("--out", default=simcards.MODEL_PATH)
    ap.add_argument("--show", metavar="REV_ID", help="print a saved deck's simulated numbers and stop")
    ap.add_argument("--kappa", type=float, default=None, help="a hand-chosen kappa (from the user's playtests)")
    a = ap.parse_args(argv)

    def say(line):
        print(line, flush=True)

    if a.show:
        return show(a.show, say)
    c0 = time.process_time()
    model = calibrate(a, say)
    dump(model, a.out)
    summary(model, say)
    say("-> %s (%.0f s CPU)" % (a.out, time.process_time() - c0))
    return model


if __name__ == "__main__":
    main()
