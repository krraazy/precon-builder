#!/usr/bin/env python3
"""Calibrate pcb.flavor_eval against the hand-audited official precons.

For each of the 11 decks in tests/fixtures/official_concepts.json, score every hand-audited card with
flavor_eval.resonance() (using the flavor text of the printing that shipped in the product) and compare with the
researchers' strength labels (strong=3, moderate=2, weak=1, none=0) by Spearman rank correlation. Then compare the
deck-level averages with the researchers' 1-5 ratings.

    python3 scripts/calibrate_flavor.py                 # current weights
    python3 scripts/calibrate_flavor.py --fit           # coordinate search on 8 decks, report the 3 held out
    python3 scripts/calibrate_flavor.py --write         # also write docs/research/CALIBRATION.md

Offline (uses data/precon.db, data/arts.db and the printing cache from scripts/build_flavor_audit.py).
Caveat: researchers' labels were not calibrated against each other, so this is a sanity check, not ground truth.
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pcb import builder, flavor_eval as fe, net  # noqa: E402

FIXTURE = os.path.join(ROOT, "tests", "fixtures", "official_concepts.json")
AUDIT = os.path.join(ROOT, "docs", "research", "PRECON_FLAVOR_AUDIT.json")
PRINTING_CACHE = os.path.join(net.CACHE, "research", "printings.json")
OUT = os.path.join(ROOT, "docs", "research", "CALIBRATION.md")
LEVEL = {"strong": 3, "moderate": 2, "weak": 1, "none": 0}
HELD_OUT = ["TurtlePower_TMC", "TemurRoar_TDC", "MultiverseReforged_FRC"]  # one top, one bottom, one odd case
GRID = [0, 0.5, 1, 1.5, 2, 3, 4]


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(a, b):
    if len(a) < 3:
        return float("nan")
    ra, rb = ranks(a), ranks(b)
    n = len(a)
    ma, mb = sum(ra) / n, sum(rb) / n
    cov = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    va = sum((x - ma) ** 2 for x in ra) ** 0.5
    vb = sum((y - mb) ** 2 for y in rb) ** 0.5
    return cov / (va * vb) if va and vb else float("nan")


def evidence():
    """[(deck_id, label, channels, n_baggage)] for every hand-audited card, computed once."""
    with open(FIXTURE) as f:
        decks = {d["deck_id"]: d for d in json.load(f)["decks"]}
    with open(AUDIT) as f:
        rows = [r for r in json.load(f)["cards"] if r.get("audit_depth") == "manual" and r.get("deck_id") in decks]
    cache = {}
    if os.path.exists(PRINTING_CACHE):
        with open(PRINTING_CACHE) as f:
            cache = json.load(f)
    cdb = builder.CardDB()
    printings = fe.Printings()
    out, skipped = [], []
    for r in rows:
        if r.get("strength") not in LEVEL:
            skipped.append((r["deck_id"], r["card"], "no strength label"))
            continue
        card = cdb.find(r["card"])
        if not card:
            skipped.append((r["deck_id"], r["card"], "not in card DB"))
            continue
        d = decks[r["deck_id"]]["concept"]
        concept = fe.make_concept(d["commander"], d.get("sets", []), d.get("families", []), d.get("terms", []),
                                  d.get("types", []), d.get("excluded", []), characters=d.get("characters", []))
        p = r.get("printing") or {}
        product = cache.get("%s|%s" % (p.get("set"), p.get("number"))) if p.get("set") else None
        res = fe.resonance(card, concept, printing=product, printings=printings)
        out.append((r["deck_id"], LEVEL[r["strength"]], [c["channel"] for c in res["channels"]], len(res["baggage"])))
    return decks, out, skipped


def score(chs, nbag, w):
    return sum(w[c] for c in chs) + w["baggage"] * nbag


def correlate(ev, w, deck_ids=None):
    pick = [e for e in ev if deck_ids is None or e[0] in deck_ids]
    return spearman([score(c, b, w) for _, _, c, b in pick], [lab for _, lab, _, _ in pick])


def fit(ev, train):
    w = dict(fe.PROPOSED_WEIGHTS)
    best = correlate(ev, w, train)
    for _ in range(3):
        for ch in fe.CHANNELS:
            for v in GRID:
                trial = dict(w, **{ch: v})
                s = correlate(ev, trial, train)
                if s > best + 1e-4:
                    best, w = s, trial
    return w, best


def report(decks, ev, skipped, w, title):
    lines = ["## %s" % title, "", "| Deck | Cards | Spearman (card score vs label) | Mean score | Share with a channel | "
             "Research rating |", "|---|---|---|---|---|---|"]
    deck_rows = []
    for deck_id in decks:
        pick = [e for e in ev if e[0] == deck_id]
        if not pick:
            continue
        s = correlate(ev, w, {deck_id})
        mean = sum(score(c, b, w) for _, _, c, b in pick) / len(pick)
        cov = sum(1 for _, _, c, _ in pick if c) / len(pick)
        rating = decks[deck_id]["research_rating"]
        deck_rows.append((deck_id, mean, cov, rating))
        lines.append("| %s | %d | %.2f | %.2f | %.0f%% | %s |" % (deck_id, len(pick), s, mean, 100 * cov, rating))
    lines += ["", "- Pooled card-level Spearman: **%.2f** over %d cards (%d skipped)." %
              (correlate(ev, w), len(ev), len(skipped)),
              "- Deck-level Spearman, mean score vs research rating: **%.2f**; share-with-channel vs rating: **%.2f**." %
              (spearman([r[1] for r in deck_rows], [r[3] for r in deck_rows]),
               spearman([r[2] for r in deck_rows], [r[3] for r in deck_rows])),
              "- Weights: %s" % ", ".join("%s %g" % kv for kv in w.items()), ""]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fit", action="store_true")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    decks, ev, skipped = evidence()
    parts = ["# Flavor evaluator calibration", "",
             "Generated by `scripts/calibrate_flavor.py`. Card labels are the researchers' strong/moderate/weak/none "
             "(3/2/1/0) from the hand audit; ratings are their 1-5 deck scores. Both were given by six researchers "
             "without cross-calibration, so treat correlations as a sanity check.", "",
             report(decks, ev, skipped, fe.PROPOSED_WEIGHTS, "Proposed weights (methodology §4)"),
             report(decks, ev, skipped, fe.WEIGHTS, "Current weights (pcb/flavor_eval.py)")]
    if a.fit:
        train = set(decks) - set(HELD_OUT)
        w, s = fit(ev, train)
        parts.append(report(decks, ev, skipped, w, "Fitted weights (coordinate search on %d decks)" % len(train)))
        parts.append("- Train Spearman %.2f; **held-out** (%s) Spearman %.2f with fitted weights vs %.2f with "
                     "proposed weights.\n" % (s, ", ".join(HELD_OUT), correlate(ev, w, set(HELD_OUT)),
                                               correlate(ev, fe.PROPOSED_WEIGHTS, set(HELD_OUT))))
    if skipped:
        parts.append("Skipped rows: " + "; ".join("%s / %s (%s)" % x for x in skipped[:20]) + "\n")
    text = "\n".join(parts)
    print(text)
    if a.write:
        with open(OUT, "w") as f:
            f.write(text)
        print("wrote", OUT)


if __name__ == "__main__":
    main()
