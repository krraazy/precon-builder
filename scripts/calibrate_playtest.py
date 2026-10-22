#!/usr/bin/env python3
"""Calibrate the playtest simulator on WotC's modern precons -> data/playtest_model.json (spec
docs/superpowers/specs/2026-10-19-playtest-design.md section 11, revised 2026-10-20).

The opponents are WotC's own precons piloted by the engine (spec s.9), so the only fitted number is kappa: how much
they aim their removal at the deck under test against each other. It is fitted on WotC's modern (2023+) standard
precons against Playgroup.gg's measured four-player game lengths (data/playtest.json "playgroup": 284,950
single-winner games, median 9 rounds). Code only: no AI, no network (the card DB only), no popularity input.

1. Load the decks (pcb/wotcdecks.pods: every modern precon compiled once; they are also the pods every game draws
   three opponents from). Decks whose distinct spells the parser reads under 80% (parsed, partial or a vanilla body)
   are listed and left out as the deck under test (the fit, the checks and the references 3-5): their numbers would
   be the parser's, not the deck's. They still play as opponents, as they do in the app.
2. The share of WotC's removal that can hit an artifact or enchantment (Tagger tags): the rate fallback's number.
3. kappa: 1.0 from data/playtest.json by symmetry (2026-10-20: my seat weighed like any other seat; see "Why the
   committed model skips the fit" below). With --histogram, as a diagnostic: for each kappa on the grid (0.00-1.50 by
   0.10, then by 0.05 around the best), play every kept deck against
   WotC-only pods with the table playing on after the deck's own death (P["play_out"]), and bucket the whole game's
   length (game_end: one seat left; the cap counts as 14+) like Playgroup: 6 or fewer rounds, 7-9, 10-13, 14 or
   more. Pick the kappa whose buckets are closest to Playgroup's (the sum of absolute differences against the
   published histogram with its 2.7% round-1 games taken out), ties to the larger kappa. When every grid point is
   within FIT_TOL points of the best, the fit is flat (the histogram can't tell kappa apart): kappa falls back to
   data/playtest.json's hand-set value and the kappa_fit check fails. The same seeds every kappa.
4. Checks, each recorded with its number. Gates (any failure means uncalibrated: the playtest reports, the loop
   swaps nothing): at least 50 decks kept; kappa's status (symmetric by default; a fit, when --histogram asks for
   one, isn't flat; a refit on the 2023-24 releases then puts the 2025-26 decks' buckets within 8 points each of the
   refit's own); two halves of the reference games rank the decks' pass shares alike (Spearman >= 0.85); kappa x0.75
   and x1.25 rank the decks' mean end alike (>= 0.85); at most 5% of WotC's games are won before turn 8. Context,
   recorded and shown but not a gate (2026-10-20): the pooled share of games over by round 6 against Playgroup's
   8-25% and the pooled median game length against 8-10; the game-ending KO causes against Playgroup's for combat
   and non-combat damage (combo and alternative wins have no engine counterpart and are left out). Playgroup's
   shape is the all-bracket mix and no pilot rule gets precon pods to end by round 6, so those two say how far a
   bracket-2 pod sits from the mix; whether the loop may act is decided hole by hole by the certification (6).
5. Reference distributions at kappa*, on seed set C (1000 games a deck, like a playtest's reported number, the
   table stopping at the deck's own death as a playtest does): p10 / p25 / p50 / p75 / p90 across the decks of each
   deck's pass share, mean end, median first KO and death share, and each deck's own numbers (a playtest's WotC
   percentile; its p25 deck's pass share is the default target, spec s.10). From the same games, the diagnosis
   references (pcb/diagnose.py): the percentiles of each deck's median of every diagnosis measure (the board holes'
   cut-offs read p25 / p50 of these; WotC's line for creatures, power and the trigger's fires is the p25), then of
   each deck's symptom rate, the share of its games showing each hole (WotC's line for the rest is the p75). A
   hole's references count only the decks it can happen in (diagnose.applies and measure_applies).
6. Certify each hole (spec s.11.6): make a change that should create it in every kept deck, position by position so
   the games stay paired, and play both on the same seeds (and so the same pods; --cert-games, twice --games by
   default). PERTURBATIONS names each change. A hole is certified when the change lowers the pass share or raises the
   mean end by more than 2 paired standard errors in at least 80% of the decks; the hole is among the top 2 holes past
   WotC's line on the changed deck, without the target gate (does the why point at the right hole?), in at least 70%
   of the changed decks; and the full rule, target gate included, names it in the top 2 on at most 10% of the
   unchanged ones (the top 2 since 2026-10-22, the user's decision; any firing counted before). Only
   the 99 change; the commander stays. No recovery has no fair change: it's reported "seen, not acted on".

What it can't know: the user's own games (no code reads the feedback files). --kappa X writes a hand-chosen kappa
with source "user playtests <date>" and plays the references at it; --no-histogram skips the fit and keeps the
hand-set kappa (the kappa_fit check then reads "skipped" or "hand-set" with a note, not "fitted"); --show REV_ID prints
a saved deck's simulated numbers, so the user can put them next to the turn a real game ended.

Why the committed model skips the fit (2026-10-20): kappa weighs only the deck under test's seat as a removal target,
so the whole table's length histogram can vary with kappa only through that one seat's immunity. Once the pilots
conceded decided boards (data/playtest.json concede_turns) that was enough to break the flat fit, and it picked kappa
0.00: the opponents would never remove the deck under test's permanents. That is no calibration; the symmetric prior
(1.0, my seat like any other) is the only defensible value for piloted tables, so the default keeps it and the
model says so; --histogram runs the fit as a diagnostic.

    python3 scripts/calibrate_playtest.py                  # about 35 minutes of CPU (kappa by symmetry, 500 cert games)
    python3 scripts/calibrate_playtest.py --histogram      # plus the kappa fit as a diagnostic (about 20 more)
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

MODEL_VERSION = 2
BUCKETS = ("<=6", "7-9", "10-13", ">=14")
COARSE = [round(0.1 * i, 2) for i in range(16)]   # 0.00 .. 1.50
FINE_STEP, FINE_REACH, GRID_RANGE = 0.05, 0.05, (0.0, 1.5)
FIT_TOL = 2.0                # distance points: the pooled buckets' noise at the fit's game count; closer is a tie
MIN_COVERAGE, MIN_DECKS = 0.80, 50
HOLDOUT_FROM, HOLDOUT_POINTS = "2025", 8   # fit on releases before 2025, check the ones from 2025 on, by bucket
SPEARMAN_MIN, TOO_FAST_MAX, BAND = 0.85, 0.05, (0.75, 1.25)
SHAPE_LE6, SHAPE_MEDIAN = (8.0, 25.0), (8, 10)
FIT_SEEDS = 7000             # the fit's and the band's games: no playtest seed set (A 1000, B 2000, D 3000, C 5000)
CERT_SEEDS = 9000            # the certification's games, unchanged and changed decks alike
CERT_GAMES = 500             # games a deck per certification change (200 left few_bodies, small_board and screw flipping)
CERT = {"moved": 0.80, "named": 0.70, "false_alarm": 0.10, "se": 2.0}
BASICS = frozenset(builder.BASICS.values()) | frozenset("Snow-Covered " + n for n in builder.BASICS.values())
EVASION = FLYING | MENACE | UNBLOCKABLE | TRAMPLE
COLOR_ORDER = "WUBRGC"
PCTS = ("p10", "p25", "p50", "p75", "p90")
NONCOMBAT = {"drain": "noncombat", "burn": "noncombat"}
ASSUMPTION = ("Interaction (kappa: how much the opponents aim their removal at the deck under test against each "
              "other) is set so that a pod of WotC precons ends its games like Playgroup.gg's real four-player games "
              "(median 9 rounds): the kappa whose whole-game length histogram over WotC-only pods is closest to "
              "Playgroup's.")
PODS = "WotC's modern precons, drawn per game, never the deck's own commander"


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


def buckets(ends, cap=21):
    """Playgroup's four length buckets, in percent of the games: a game not over (None) counts as the cap."""
    c = collections.Counter()
    for e in ends:
        e = cap if e is None else e
        c["<=6" if e <= 6 else "7-9" if e <= 9 else "10-13" if e <= 13 else ">=14"] += 1
    n = len(ends)
    return {k: round(100.0 * c[k] / n, 1) if n else 0.0 for k in BUCKETS}


def distance(b, target):
    """The sum of absolute bucket differences, in points."""
    return round(sum(abs(b[k] - target[k]) for k in BUCKETS), 2)


def pick(results):
    """The kappa whose buckets are closest to Playgroup's; ties to the larger kappa."""
    return min(results.values(), key=lambda r: (r["distance"], -r["kappa"]))


def flat(results, tol=FIT_TOL):
    """Every grid point within tol of the best: the histogram can't tell the kappas apart."""
    d = [r["distance"] for r in results.values()]
    return len(d) > 1 and max(d) - min(d) <= tol


def length_shape(b, median):
    """Spec s.11.4: the pooled share over by round 6 inside SHAPE_LE6 and the pooled median game length inside
    SHAPE_MEDIAN."""
    le6 = b.get("<=6")
    ok = (le6 is not None and SHAPE_LE6[0] <= le6 <= SHAPE_LE6[1]
          and median is not None and SHAPE_MEDIAN[0] <= median <= SHAPE_MEDIAN[1])
    return {"value": {"<=6": le6, "median": median}, "ok": bool(ok),
            "want": {"<=6": list(SHAPE_LE6), "median": list(SHAPE_MEDIAN)}}


CONTEXT_NOTE = ("context, not a gate (2026-10-20): Playgroup's shape is the all-bracket mix (cEDH and combo games "
                "included) and no pilot rule gets a pod of WotC precons to end by round 6, so this comparison is "
                "reported next to the numbers and does not decide whether the loop may act; the holes' own "
                "certification does.")


def calibrated(checks):
    """Spec s.11.4 as revised 2026-10-20: every gating check passes (decks kept, the kappa status, seed stability,
    the kappa band, too fast, the holdout where one ran); the length-shape and KO-cause comparisons with Playgroup are
    context. The loop then acts on the holes the certification passed, and on nothing else."""
    return all(c["ok"] for c in checks.values() if c.get("gates", True))


def ko_target(PG):
    """Playgroup's game-ending causes over the ones the engine can produce, renormalised to 100."""
    pub = PG["published"]
    keys = PG["compared"]
    tot = sum(pub[k] for k in keys)
    return {k: round(100.0 * pub[k] / tot, 1) for k in keys}


def ko_shares(logs):
    """How the whole games ended, in percent over the compared causes (drain and burn are non-combat damage); a game
    not over, or nobody's ("decked"), is left out. {} when no game ended."""
    c = collections.Counter()
    for g in logs:
        cause = g.get("game_end_cause")
        if cause in ("combat", "commander", "mill", "poison"):
            c[cause] += 1
        elif cause in NONCOMBAT:
            c["noncombat"] += 1
    n = sum(c.values())
    if not n:
        return {}
    return {k: round(100.0 * c[k] / n, 1) for k in ("combat", "noncombat", "commander", "mill", "poison")}


def ko_check(shares, target, within=10.0):
    """Spec s.11.4: combat and non-combat damage within `within` points of Playgroup's."""
    if not shares:
        return {"value": None, "ok": False, "within": within}
    diff = {k: round(shares.get(k, 0.0) - target[k], 1) for k in ("combat", "noncombat")}
    return {"value": diff, "ok": all(abs(d) <= within for d in diff.values()), "within": within}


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
        if "lib" in d:
            lib, cmdrs = d["lib"], d["cmdrs"]
        else:
            lib, cmdrs = simcards.compile_deck(cdb, d["deck"], d["info"])
        rows.append({"name": d["name"], "release_date": d["release_date"], "lib": lib, "cmdrs": cmdrs,
                     "coverage": round(simcards.coverage(lib)["share"], 3),
                     "state": {"deck": d["deck"], "info": d["info"], "bracket": 2}})
    return rows


def sweep(rows, P, n, base=FIT_SEEDS):
    """Each deck's n games with seeds base + i (P as given: the fit passes play_out so the whole game is played):
    (its summaries, every game's whole-game end turn, how the whole games ended)."""
    P = dict(P, seeds=dict(P["seeds"], fit=[base, n]))
    pace = P["pace"]["wotc"]
    per, ends, causes = [], [], collections.Counter()
    for r in rows:
        logs = playtest.run(r["lib"], r["cmdrs"], P, "fit")
        ends += [g["game_end"] for g in logs]
        causes.update(g["game_end_cause"] for g in logs)
        per.append(playtest.summarize(logs, pace))
    return per, ends, causes


def at_kappa(rows, P, kappa, n):
    """One kappa's result: the whole-game buckets, their distance to Playgroup's target, the pooled median length,
    the game-ending causes and the decks' summaries."""
    PG = P["playgroup"]
    cap = P["max_turn"] + 1
    per, ends, causes = sweep(rows, dict(P, kappa=kappa, play_out=True), n)
    b = buckets(ends, cap)
    logs = [{"game_end_cause": c} for c, k in causes.items() for _ in range(k)]
    return {"kappa": kappa, "buckets": b, "distance": distance(b, PG["length_buckets"]["target"]),
            "median": statistics.median(cap if e is None else e for e in ends) if ends else None,
            "ko": ko_shares(logs), "per": per, "games": len(ends)}


def fit(rows, P, grid, n, say):
    """(best, {kappa: result}) over the grid, or coarse then fine around the best when grid is None. A flat fit
    (every point within FIT_TOL of the best) returns the hand-set kappa (P["kappa"]) played, flagged "flat"."""
    results = {}

    def at(k):
        c0 = time.process_time()
        r = results[k] = at_kappa(rows, P, k, n)
        say("  kappa %.2f: whole games %s (distance %.1f, median %s), WotC median on pace %.0f%% (%.0f s CPU)"
            % (k, " ".join("%s %.1f%%" % kv for kv in r["buckets"].items()), r["distance"], r["median"],
               100 * statistics.median(s["pass_share"] for s in r["per"]), time.process_time() - c0))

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
    best = pick(results)
    if flat(results):
        k = round(float(P["kappa"]), 3)
        say("  the fit is flat (every kappa within %.1f points of the best): kappa falls back to data/playtest.json's "
            "%.2f" % (FIT_TOL, k))
        best = dict(results[k] if k in results else at_kappa(rows, P, k, n), flat=True)
    return best, results


def holdout(kept, P, grid, n, say):
    """Refit on the releases before 2025 and play the ones from 2025 on at that kappa: every bucket within
    HOLDOUT_POINTS of the refit's own."""
    old = [r for r in kept if r["release_date"] < HOLDOUT_FROM]
    new = [r for r in kept if r["release_date"] >= HOLDOUT_FROM]
    if not old or not new:
        return {"value": None, "ok": False, "note": "needs kept decks from both before and after %s" % HOLDOUT_FROM}
    say("Holdout: refit on %d decks released before %s" % (len(old), HOLDOUT_FROM))
    best, _ = fit(old, P, grid, n, say)
    _, ends, _ = sweep(new, dict(P, kappa=best["kappa"], play_out=True), n)
    b = buckets(ends, P.get("max_turn", 20) + 1)
    worst = round(max(abs(b[k] - best["buckets"][k]) for k in BUCKETS), 1)
    return {"value": worst, "ok": worst <= HOLDOUT_POINTS, "kappa": best["kappa"], "fit_decks": len(old),
            "decks": len(new), "max_points": HOLDOUT_POINTS, "buckets": best["buckets"], "holdout_buckets": b}


def reference(rows, P, n):
    """Seed set C at kappa* (a playtest's own setting: the table stops at the deck's death): each deck's numbers,
    the two halves' pass shares, the share of games won too fast, and the pooled my-seat length buckets. A row with
    a diagnosis context ("ctx") also keeps each game's diagnosis measures (row["games"]: [(on pace, measures)]) for
    diagnosis_reference."""
    pace = P["pace"]["wotc"]
    cap = P["max_turn"] + 1
    decks, halves, fast, games, ends = [], ([], []), 0, 0, []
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
        ends += [g["end"] for g in logs]
        decks.append({"name": r["name"], "release_date": r["release_date"], "pass_share": s["pass_share"],
                      "mean_end": s["mean_end"], "ko1_median": s["ko1_median"], "end_median": s["end_median"],
                      "died_share": s["died_share"], "died_median": s["died_median"],
                      "received_per_game": s["received_per_game"], "causes": s["causes"]})
    return decks, halves, round(fast / games, 4) if games else None, buckets(ends, cap)


def band(rows, P, best, n):
    out, ends = {}, []
    for key, f in zip(("low", "high"), BAND):
        k = round(best["kappa"] * f, 4)
        per, _, _ = sweep(rows, dict(P, kappa=k), n)
        ends.append([s["mean_end"] for s in per])
        out[key] = {"kappa": k, "pass_share": pcts(s["pass_share"] for s in per),
                    "mean_end": pcts(s["mean_end"] for s in per)}
    return out, spearman(*ends)


# ---------------------------------------------------------------------------------------------------- diagnosis
def diagnosis_reference(rows, P):
    """(measures, symptoms): p10-p90 across the decks of each deck's median of each diagnosis measure, then of each
    deck's share of games showing each hole, with the board holes' cut-offs read from those measures. A hole (and its
    measures) counts only the decks it applies to. Each row's ctx gets the new cut-offs (the certification reads them).
    A deck's median is interpolated inside whole numbers (statistics.median_grouped): WotC's decks have 4 or 5
    creatures on turn 8, so whole-number medians put the p25 deck at exactly 4, and "4 or fewer" is half of a typical
    deck's games; interpolated, the p25 deck's number says where inside 4 its games sit."""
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
    """The commander's trigger idles while the bodies stay (2026-10-20: blanking every firer, 28-43 cards, planted
    few bodies, not an idle trigger). For a trigger about a creature type (Knights, Faeries, outlaws) each creature
    that fires it keeps its cost, power and toughness and loses the trigger's types (and so the trigger, and any
    anthem for that type); each other firer (a token maker of the type) becomes a blank. A trigger about any
    creature or token can't idle without changing the commander (only the 99 change): None, as for a trigger the
    compiler didn't read. Tokens a kept creature makes may still carry the type: a small leak, left as is."""
    trig = ctx.get("trig") or {}
    if not diagnose.applies("trigger_idle", ctx) or not trig.get("types"):
        return None
    gone = frozenset(t.lower() for t in trig["types"]) | {simcards.EVERY_TYPE}
    return _put(lib, {i: _copy(s, types=s.types - gone, fires=False) if s.creature else _blank_of(s)
                      for i, s in enumerate(lib) if s.fires})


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
    "strategy": (_strategy, ("trigger_idle",), "the creatures that fire the commander's trigger lose its creature "
                                                "type (the bodies stay), other firers become blanks; typed triggers only"),
    "stranded": (_stranded, ("stranded",), "the producers of the deck's biggest web resource become blanks"),
    "closing": (_closing, ("walled", "no_reach"), "evasion, trample and anthems removed"),
}


# Why a hole can't certify under this engine, as measured 2026-10-20 (scratch certification over the 66 kept decks,
# 200 games a deck; the model file's own numbers sit next to each note). Written into "certified" for the holes that
# fail, so the panel's "seen, not acted on" has a reason.
CERT_NOTES = {
    "colors": "WotC's mana bases are rich in dual lands: with the second colour's basics made the first's, 12+ "
              "sources of the colour remain and the engine finds the change mild (hurt 22-28%; a one-colour mana "
              "base hurts 94% of decks and shows the symptom in 88% of their games). The symptom follows the "
              "change, past WotC's line in about half the decks.",
    "flood": "six extra basics don't hurt the engine: the pilot is mana-bound through turn 10 (1.3 spells cast a "
             "turn with 3.5 castable in hand), so the pass share doesn't move. The symptom, lands stuck in hand, "
             "marks the change in 7 of 10 decks.",
    "clunky": "the symptom marks the change in about 7 of 10 decks; naming sits near 50% because its line is wide "
              "(WotC's decks show it in 32-50% of games), so a deck a few points past it is outranked by a rarer "
              "symptom that happens to show (too much draw, stranded).",
    "too_much_draw": "in the engine six creatures made into cantrips read as few bodies: the draw spells wait for a "
                     "small hand (+0.3 cards by turn 8) while the threats fall, and no symptom tried tells the two "
                     "apart. Its WotC line is near zero (p75 about 1.6% of games): on the arcsine-root scale (s.18 "
                     "item 19) it still ranks above a planted few bodies on 29 of 66 decks, and its own naming didn't "
                     "move (48 -> 47%).",
    "out_of_gas": "the engine's hand runs dry after turn 10: topdecking on turns 5-10 marks the change in half the "
                  "decks (a later window reaches 56%), and six extra basics show it almost as often (fewer spells "
                  "drawn). Named 42% on the arcsine-root scale (47% in raw rate, s.18 item 19): few bodies, a median "
                  "hole whose units the scale doesn't touch, outranks it on 14 decks.",
    "few_bodies": "its false alarms are the rule's own base rate: a WotC deck in the bottom quarter on both pass "
                  "share and creatures on turn 8 fires the hole by the rule (6-7 of 66 decks against the 10% bar). "
                  "The too-much-draw symptom outranks it on 29 of 66 decks whose thin board left some draw (named "
                  "76% on the arcsine-root scale, s.18 item 19; 74% in raw rate).",
    "small_board": "a third of WotC's decks keep a median board above WotC's p25 deck after halving (they started at "
                   "twice the line), so by the rule they have no small board; the rest name it.",
    "trigger_idle": "3 decks with a typed trigger (Knights, Faeries, outlaws): too few to certify. The other three "
                    "trigger decks' subject is any creature, which can't idle without changing the commander.",
    "stranded": "the change blanks the producers of the deck's biggest web resource, whose payoffs often feed "
                "themselves (13 of 20 counter payoffs in Call for Backup) or are cast in a fifth of games: the deck "
                "rate moves 16% -> 18% against WotC's 22-27% line.",
    "walled": "the engine's defender blocks only to kill and survive, to trade against power 3+ or to chump against "
              "lethal, so attackers connect with or without evasion (12% less combat damage; the change hurts "
              "through later clears). No per-game symptom marks it in more than half of WotC's decks.",
    "no_reach": "as walled: evasion removed shows as later clears spread thin across games; a board on turn 8 with "
                "no KO by turn 15 marks the change in 4 of 10 decks at best.",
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
    against the same deck unchanged, n games on the certification seeds (the same pods). False alarms are the full
    rule on the unchanged deck (below the target: WotC's p25 deck's pass share from P's reference) naming the hole
    in its top 2, as the naming check counts (spec s.11.6, 2026-10-22); naming is the holes past WotC's line on the
    changed deck, without the target gate."""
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
                fired = {h["key"] for h in diagnose.holes(base, ctx, P)[:2]}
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
            if not out[k]["ok"] and k in CERT_NOTES:
                out[k]["note"] = CERT_NOTES[k]
            say("  %-13s %s: %d decks; hurt %.0f%%, named in the top 2 %.0f%%, in the top 2 unchanged %.0f%% -> %s"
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
        decks = wotcdecks.pods(cdb, con)
    finally:
        con.close()
    pods = decks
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
    P["pod_source"] = pods
    share = wotcdecks.noncreature_removal_share(cdb, decks)
    P["opponents"]["noncreature_removal_share"] = share
    PG = P["playgroup"]
    ref_n = a.ref_games or P["seeds"]["C"][1]
    today = datetime.date.today().isoformat()
    checks = {"decks_kept": {"value": len(kept), "ok": len(kept) >= MIN_DECKS, "min": MIN_DECKS}}

    fit_mode = "fitted"
    if a.kappa is not None:
        fit_source = "user playtests %s" % today
        say("kappa set by hand: %.2f (the references played at it)" % a.kappa)
        best, results = fit(kept, P, [round(a.kappa, 3)], a.games, say)
        best, fit_mode = dict(best, flat=False), "hand-set"
        checks["holdout_buckets"] = {"value": None, "ok": True, "note": "kappa set by hand: nothing refitted"}
    elif not a.histogram:
        fit_source = "data/playtest.json kappa %s by symmetry (my seat weighed like any other seat; not fitted)" % P["kappa"]
        say("kappa %.2f from data/playtest.json, by symmetry (no histogram fit; --histogram runs it as a diagnostic)"
            % P["kappa"])
        best, results = fit(kept, P, [round(float(P["kappa"]), 3)], a.games, say)
        best, fit_mode = dict(best, flat=False), "symmetric"
        checks["holdout_buckets"] = {"value": None, "ok": True, "note": "kappa not fitted: nothing to hold out"}
    else:
        fit_source = ("scripts/calibrate_playtest.py: kappa fitted on WotC's %d modern precons (2023+) in WotC-only "
                      "pods so their whole-game length histogram is closest to Playgroup.gg's four-player games"
                      % len(kept))
        say("Fitting kappa to Playgroup's length histogram (%d games a deck, whole games): target %s"
            % (a.games, " ".join("%s %.1f%%" % kv for kv in PG["length_buckets"]["target"].items())))
        best, results = fit(kept, P, grid_of(a.grid), a.games, say)
        checks["holdout_buckets"] = holdout(kept, P, grid_of(a.grid), a.games, say)
    checks["kappa_fit"] = {"value": "flat" if best.get("flat") else fit_mode, "ok": not best.get("flat"),
                           "tolerance": FIT_TOL,
                           "spread": (round(max(r["distance"] for r in results.values())
                                            - min(r["distance"] for r in results.values()), 2) if results else None)}
    if fit_mode != "fitted":
        checks["kappa_fit"]["note"] = ("kappa was not fitted: %s. The whole-table length histogram can tell kappas apart "
                                       "only by making one seat (the deck under test) immune to removal, which is no "
                                       "calibration (2026-10-20: with the concession rule the fit picked 0.00 that way)."
                                       % ("set by hand from the user's playtests" if fit_mode == "hand-set" else
                                          "data/playtest.json's value by symmetry, my seat weighed like any other seat"))
    P["kappa"] = best["kappa"]
    for r in kept:
        r["ctx"] = diagnose.context(cdb, precon_model, r["state"], r["lib"], P)
    say("kappa* %.2f; reference run: %d games a deck on seed set C" % (best["kappa"], ref_n))
    ref, halves, fast, my_buckets = reference(kept, P, ref_n)
    measures, symptoms = diagnosis_reference(kept, P)
    for r in kept:
        r.pop("games", None)
    cert_n = a.cert_games
    say("Certifying the holes: %d games a deck, each change against the same deck unchanged" % cert_n)
    certified = certify(kept, dict(P, reference={"measures": measures, "symptoms": symptoms,
                                                  "pass_share": pcts(d["pass_share"] for d in ref)}), cert_n, say)
    rho = spearman(*halves)
    checks["seed_stability"] = {"value": rho, "ok": rho is not None and rho >= SPEARMAN_MIN, "min": SPEARMAN_MIN}
    bands, rho_k = band(kept, P, best, a.games)
    checks["kappa_band"] = {"value": rho_k, "ok": rho_k is not None and rho_k >= SPEARMAN_MIN, "min": SPEARMAN_MIN}
    checks["too_fast"] = {"value": fast, "ok": fast is not None and fast <= TOO_FAST_MAX, "max": TOO_FAST_MAX}
    checks["length_shape"] = dict(length_shape(best["buckets"], best["median"]), gates=False, note=CONTEXT_NOTE)
    target = ko_target(PG["ko_causes"])
    checks["ko_causes"] = dict(ko_check(best["ko"], target, PG["ko_causes"]["within_points"]), gates=False,
                               note=CONTEXT_NOTE)

    received = {k: round(statistics.median(d["received_per_game"][k] for d in ref), 3) if ref else None
                for k in ("removal", "wipes")}
    return {
        "about": "Fitted by scripts/calibrate_playtest.py (spec s.11): kappa wins over data/playtest.json's "
                 "hypothesis; the references are WotC's own precons under the same model, against WotC pods.",
        "version": MODEL_VERSION, "parser_version": simcards.PARSER_VERSION, "date": today,
        "source": {"fit": fit_source,
                   "playgroup": {k: {kk: vv for kk, vv in PG[k].items() if kk in ("source", "read", "computed",
                                                                                 "updated", "games", "casts", "wipes")}
                                 for k in ("length_buckets", "ko_causes", "timing", "wipe")}},
        "assumption": ASSUMPTION,
        "kappa": best["kappa"], "noncreature_removal_share": share,
        "reference": {"games": ref_n, "seed_set": "C", "decks_n": len(ref),
                      "pass_share": pcts(d["pass_share"] for d in ref), "mean_end": pcts(d["mean_end"] for d in ref),
                      "ko1_median": pcts(d["ko1_median"] for d in ref),
                      "end_median": pcts(d["end_median"] for d in ref),
                      "died_share": pcts(d["died_share"] for d in ref), "received_per_game": received,
                      "length_buckets": best["buckets"], "length_median": best["median"],
                      "my_end_buckets": my_buckets,
                      "playgroup_buckets": PG["length_buckets"]["target"],
                      "ko_causes": best["ko"], "playgroup_ko_causes": target,
                      "decks": ref, "measures": measures, "symptoms": symptoms},
        "checks": checks, "calibrated": calibrated(checks), "certified": certified,
        "excluded": [r["name"] for r in excluded],
        "calibration": {"fit_games": a.games, "fit_seeds": FIT_SEEDS, "fit_tolerance": FIT_TOL,
                        "min_coverage": MIN_COVERAGE, "decks": len(rows), "pods": PODS,
                        "coverage": {r["name"]: r["coverage"] for r in rows},
                        "grid": [{"kappa": k, "distance": r["distance"], "buckets": r["buckets"],
                                  "median": r["median"], "ko": r["ko"],
                                  "pass_share_p50": statistics.median(s["pass_share"] for s in r["per"])}
                                 for k, r in sorted(results.items())],
                        "band": bands, "cert_games": cert_n, "cert_seeds": CERT_SEEDS,
                        "certify": {k: CERT[k] for k in ("moved", "named", "false_alarm", "se")}},
    }


def dump(model, path):
    """JSON with one line per number list, so the file reads and diffs."""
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
    say("kappa* %.2f (%s)" % (m["kappa"], m["source"]["fit"]))
    say("  whole games (WotC pods): %s" % " ".join("%s %.1f%%" % kv for kv in ref["length_buckets"].items()))
    say("  Playgroup's games:       %s (median 9)" % " ".join("%s %.1f%%" % kv for kv in ref["playgroup_buckets"].items()))
    say("  pooled median game length %s; from the deck's own seat (set C): %s"
        % (ref["length_median"], " ".join("%s %.1f%%" % kv for kv in ref["my_end_buckets"].items())))
    say("  game-ending KO causes: %s" % (" ".join("%s %.1f%%" % kv for kv in ref["ko_causes"].items()) or "none"))
    say("  Playgroup's:           %s" % " ".join("%s %.1f%%" % kv for kv in ref["playgroup_ko_causes"].items()))
    say("  removal that can hit an artifact or enchantment: %.0f%%" % (100 * m["noncreature_removal_share"]))
    for k, label in (("pass_share", "on pace"), ("mean_end", "mean end"), ("ko1_median", "first KO"),
                     ("end_median", "game end"), ("died_share", "died")):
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
        say("  check %-16s %-28s %s%s" % (k, json.dumps(v["value"]), "ok" if v["ok"] else "FAILED",
                                          "" if v.get("gates", True) else " (context, not a gate)"))
    say("  %s" % ("calibrated: the loop acts on the certified holes" if m["calibrated"]
                  else "UNCALIBRATED: the playtest reports, the loop swaps nothing"))
    P = base_params()
    say("  target: %s (data/playtest.json default_target %s, spec s.10)"
        % (playtest.target_words(dict(P, reference=ref)), P["default_target"]))


def show(rev_id, say):
    """A saved deck's simulated numbers under the committed model, for the user's own playtest notes."""
    con = db.connect()
    try:
        cdb = builder.CardDB(con)
        pods = wotcdecks.pods(cdb, con)
    finally:
        con.close()
    st = revisions.Store().load_revision(cdb, rev_id)
    P = simcards.params()
    P["pod_source"] = pods
    pace = playtest.pace_for(st, P)
    P.update(pace_key=pace["key"], bracket=(st.get("tuned") or {}).get("bracket") or st.get("bracket") or 2)
    lib, cmdrs = simcards.compile_deck(cdb, st["deck"], st["info"])
    style = (st.get("deck_brief") or {}).get("style") or ""
    s = playtest.summarize(playtest.run(lib, cmdrs, P, "C", style=style), pace)
    cov = simcards.coverage(lib)
    lo, hi = pace["end"]
    say("%s (revision %s): %s simulated games against WotC precons, pace: one opponent out by turn %d or the game "
        "over on turns %d-%d" % (" + ".join(st["info"]["names"]), rev_id, format(s["games"], ","), pace["ko_by"],
                                 lo, hi))
    say("  on pace in %.0f%% of games (simulated; 95%% interval %.0f-%.0f%%)"
        % (100 * s["pass_share"], 100 * s["interval"][0], 100 * s["interval"][1]))
    say("  first KO turn %g, game over turn %g (medians, simulated); mean end turn %.1f; I died in %.0f%% of games%s"
        % (s["ko1_median"], s["end_median"], s["mean_end"], 100 * s["died_share"],
           " (median turn %g)" % s["died_median"] if s["died_median"] is not None else ""))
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
    ap.add_argument("--games", type=int, default=100, help="games a deck while fitting kappa")
    ap.add_argument("--ref-games", type=int, default=None, help="games a deck for the references (seed set C's 1000)")
    ap.add_argument("--cert-games", type=int, default=CERT_GAMES,
                    help="games a deck for each certification change (default %d: at 200 the holes at the bars "
                         "flipped between runs)" % CERT_GAMES)
    ap.add_argument("--grid", default=None, help='kappas to try: "0.5,1.0" or "0.00..1.50[:step]" '
                                                 "(default: by 0.10, then by 0.05 next to the best)")
    ap.add_argument("--decks", type=int, default=None, help="use N decks spread over the release dates (tests)")
    ap.add_argument("--out", default=simcards.MODEL_PATH)
    ap.add_argument("--show", metavar="REV_ID", help="print a saved deck's simulated numbers and stop")
    ap.add_argument("--kappa", type=float, default=None, help="a hand-chosen kappa (from the user's playtests)")
    ap.add_argument("--histogram", action=argparse.BooleanOptionalAction, default=False,
                    help="also fit kappa to Playgroup's game-length histogram (a diagnostic since 2026-10-20: the "
                         "default keeps data/playtest.json's kappa, my seat weighed like any other seat)")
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
