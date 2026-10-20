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
   numbers (a playtest's WotC percentile). The diagnosis measures, symptom rates and certified holes are written by
   the diagnosis step (pcb/diagnose.py); they stay empty here.

What it can't know: the user's own games (no code reads the feedback files). --kappa X writes a hand-chosen kappa
with source "user playtests <date>" and refits only the mirror and the references around it; --show REV_ID prints a
saved deck's simulated numbers, so the user can put them next to the turn a real game ended.

    python3 scripts/calibrate_playtest.py                  # about 7 minutes of CPU
    python3 scripts/calibrate_playtest.py --kappa 0.55     # the user's playtests say so
    python3 scripts/calibrate_playtest.py --show 0123456789ab
"""
import argparse
import datetime
import json
import os
import re
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pcb import builder, db, playtest, revisions, simcards, wotcdecks  # noqa: E402

MODEL_VERSION = 1
TARGET_END = 12.5            # the middle of the user's 10-15 window
COARSE = [0.30, 0.45, 0.60, 0.75, 0.90, 1.05, 1.20]
FINE_STEP, FINE_REACH, GRID_RANGE = 0.05, 0.10, (0.30, 1.20)
MIRROR_TOL, MIRROR_ROUNDS = 0.2, 4
MIN_COVERAGE, MIN_DECKS = 0.80, 50
HOLDOUT_FROM, HOLDOUT_TOL = "2025", 1.0   # fit on releases before 2025, check the ones from 2025 on
SPEARMAN_MIN, TOO_FAST_MAX, BAND = 0.85, 0.05, (0.75, 1.25)
FIT_SEEDS = 7000             # the fit's and the band's games: no playtest seed set (A 1000, B 2000, D 3000, C 5000)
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
                     "coverage": round(simcards.coverage(lib)["share"], 3)})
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
    """Seed set C at kappa*: each deck's numbers, the two halves' pass shares, and the share of games over too fast."""
    pace = P["pace"]["wotc"]
    decks, halves, fast, games = [], ([], []), 0, 0
    for r in rows:
        logs = playtest.run(r["lib"], r["cmdrs"], P, "C", n=n)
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
    say("kappa* %.2f; reference run: %d games a deck on seed set C" % (best["kappa"], ref_n))
    ref, halves, fast = reference(kept, P, ref_n)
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
                      "decks": ref, "measures": {}, "symptoms": {}},
        "checks": checks, "calibrated": all(c["ok"] for c in checks.values()), "certified": {},
        "excluded": [r["name"] for r in excluded],
        "calibration": {"fit_games": a.games, "fit_seeds": FIT_SEEDS, "target_end": TARGET_END,
                        "mirror_rounds": MIRROR_ROUNDS, "mirror_tolerance": MIRROR_TOL, "min_coverage": MIN_COVERAGE,
                        "decks": len(rows), "coverage": {r["name"]: r["coverage"] for r in rows},
                        "grid": [{"kappa": k, "end": r["end"], "rounds": r["rounds"], "change": r["change"],
                                  "converged": r["converged"],
                                  "pass_share_p50": statistics.median(s["pass_share"] for s in r["per"])}
                                 for k, r in sorted(results.items())],
                        "band": bands},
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
    for k, v in c.items():
        say("  check %-15s %-8s %s" % (k, v["value"], "ok" if v["ok"] else "FAILED"))
    say("  %s" % ("calibrated" if m["calibrated"] else "UNCALIBRATED: the playtest reports, the loop swaps nothing"))
    med = ref["pass_share"]["p50"]
    if med is not None and not 0.50 <= med <= 0.70:
        say("  WotC's median pass share is %.0f%%, outside 50-70%%: the default 60%% target goes back to the user "
            "(spec s.10)" % (100 * med))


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
