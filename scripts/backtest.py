"""Backtest (and tune) the builder against real WotC precons.

For each modern precon we rebuild a deck from its face commander and compare it with what WotC shipped:
  reprint recall  - share of the precon's reprinted (non-new) nonbasic cards our deck also picked
  all recall      - same, over every nonbasic card (new cards are only findable via EDHREC usage)
  skeleton error  - mean absolute difference in lands / ramp / draw / removal / wipes / creatures

CAVEAT: EDHREC pages for precon commanders are full of people playing the stock precon, so recall is
optimistic (data leakage). Use it to compare weight settings against each other, not as an absolute grade.

Usage:
  python3 scripts/backtest.py [--since 2023] [--limit 40]
  python3 scripts/backtest.py --tune 30          # random search over WEIGHTS, train/holdout split
"""
import argparse
import collections
import json
import os
import random
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pcb import builder, db, net, roles  # noqa: E402

BASIC_NAMES = {"Plains", "Island", "Swamp", "Mountain", "Forest", "Wastes"}
SKELETON_KEYS = ["land", "ramp", "draw", "removal", "wipe"]


def test_decks(con, since, limit):
    rows = con.execute(
        "SELECT * FROM precons WHERE release_date >= ? AND set_code NOT IN ('TD0','CMA','CM2','SCD','SLD','FDC') "
        "AND name NOT LIKE '%Collector%' ORDER BY release_date DESC", (since,)).fetchall()
    decks = []
    for p in rows:
        cmdrs = json.loads(p["commanders"])
        if len(cmdrs) != 1:
            continue
        cards = con.execute("SELECT name, is_reprint, oracle_id FROM precon_cards WHERE deck_id=? AND board='main'",
                            (p["deck_id"],)).fetchall()
        decks.append({"deck_id": p["deck_id"], "name": p["name"], "commander": cmdrs[0],
                      "actual": {r["name"] for r in cards if r["name"] not in BASIC_NAMES},
                      "reprints": {r["name"] for r in cards if r["is_reprint"] and r["name"] not in BASIC_NAMES},
                      "oids": [r["oracle_id"] for r in cards]})
    return decks[:limit] if limit else decks


def prepare(cdb, model, d, bracket=2, cold=False):
    """Everything that doesn't depend on weights: commander analysis, skeleton, raw candidate pool.

    cold=True ignores the commander's own EDHREC page (leaky for precon commanders) and builds from
    similar commanders instead, excluding every legend that ships in the same precon."""
    info = builder.analyze_commander(cdb, d["commander"])
    theme = info["themes"][0]["slug"] if info["themes"] and not cold else None
    if cold:
        info["themes"] = []
    builder.resolve_theme(cdb, info, theme)
    skel = builder.make_skeleton(model, info, theme)
    pool = builder.candidate_pool(cdb, model, info, theme, bracket, cold=cold, exclude=d["actual"])
    return {"info": info, "skel": skel, "pool": pool, "theme": theme}


def actual_skeleton(cdb, d):
    c = collections.Counter()
    for oid in d["oids"]:
        card = cdb.by_id.get(oid)
        if not card:
            continue
        c[roles.primary_role(cdb.roles(card))] += 1
        if "Creature" in (card["type_line"] or "").split("//")[0]:
            c["creatures"] += 1
    return c


def evaluate(cdb, model, d, prep, weights, bracket=2):
    builder.score_pool(prep["pool"], weights)
    deck = builder.fill_deck(cdb, model, prep["info"], prep["skel"], prep["pool"], bracket)
    built = {e["name"] for e in deck if e["name"] not in BASIC_NAMES}
    got = collections.Counter()
    for e in deck:
        if e["name"] in BASIC_NAMES:
            got["land"] += e["qty"]
            continue
        got[roles.primary_role(cdb.roles(e["card"]))] += 1
        if "Creature" in (e["card"].get("type_line") or "").split("//")[0]:
            got["creatures"] += 1
    act = d.setdefault("_skel", actual_skeleton(cdb, d))
    err = statistics.mean(abs(got[k] - act[k]) for k in SKELETON_KEYS + ["creatures"])
    return {"reprint_recall": len(built & d["reprints"]) / max(1, len(d["reprints"])),
            "all_recall": len(built & d["actual"]) / max(1, len(d["actual"])),
            "skeleton_err": err, "theme": prep["theme"] or ", ".join(prep["info"].get("proxies", []))}


def run(cdb, model, decks, preps, weights):
    res = [evaluate(cdb, model, d, preps[d["deck_id"]], weights) for d in decks]
    return {k: statistics.mean(r[k] for r in res) for k in ("reprint_recall", "all_recall", "skeleton_err")}, res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2023-01-01")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--tune", type=int, default=0, help="random-search iterations")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--cold", action="store_true", help="leak-free mode: build from similar commanders only")
    a = ap.parse_args()

    con = db.connect()
    model = builder.load_model()
    cdb = builder.CardDB(con)
    decks = test_decks(con, a.since, a.limit)
    print("backtesting on %d precons" % len(decks))
    preps = {}
    for d in list(decks):
        try:
            preps[d["deck_id"]] = prepare(cdb, model, d, cold=a.cold)
        except ValueError as e:
            print("  skip %s: %s" % (d["name"], e))
            decks.remove(d)

    base, rows = run(cdb, model, decks, preps, builder.WEIGHTS)
    lines = ["| Precon | Commander | Theme / proxies | Reprint recall | All recall | Skeleton err |", "|---|---|---|---|---|---|"]
    for d, r in zip(decks, rows):
        lines.append("| %s | %s | %s | %.0f%% | %.0f%% | %.1f |" % (d["name"], d["commander"], r["theme"],
                                                                 100 * r["reprint_recall"], 100 * r["all_recall"],
                                                                 r["skeleton_err"]))
    print("\n".join(lines))
    print("\nBASELINE  reprint recall %.1f%%  all recall %.1f%%  skeleton err %.2f"
          % (100 * base["reprint_recall"], 100 * base["all_recall"], base["skeleton_err"]))

    out = {"baseline": base, "weights": builder.WEIGHTS}
    if a.tune:
        rnd = random.Random(a.seed)
        train = [d for i, d in enumerate(decks) if i % 3]
        hold = [d for i, d in enumerate(decks) if not i % 3]
        best_w = dict(builder.WEIGHTS)
        best = run(cdb, model, train, preps, best_w)[0]["reprint_recall"]
        for it in range(a.tune):
            w = {k: max(0.0, v * rnd.uniform(0.6, 1.5)) if rnd.random() < 0.5 else v for k, v in best_w.items()}
            score = run(cdb, model, train, preps, w)[0]["reprint_recall"]
            if score > best:
                best, best_w = score, w
                print("  iter %2d: train reprint recall %.1f%%" % (it, 100 * score))
        h_base = run(cdb, model, hold, preps, builder.WEIGHTS)[0]
        h_best = run(cdb, model, hold, preps, best_w)[0]
        print("\nHOLDOUT  baseline %.1f%% -> tuned %.1f%% reprint recall"
              % (100 * h_base["reprint_recall"], 100 * h_best["reprint_recall"]))
        out.update({"tuned_weights": {k: round(v, 3) for k, v in best_w.items()},
                    "holdout_baseline": h_base, "holdout_tuned": h_best})
    name = "backtest_cold.md" if a.cold else "backtest.md"
    with open(os.path.join(os.path.dirname(net.DATA), "reports", name), "w") as f:
        f.write("# Backtest vs real precons (%s)\n\n" % ("cold start" if a.cold else "own EDHREC page") + "\n".join(lines) + "\n\n```json\n" + json.dumps(out, indent=1) + "\n```\n")


if __name__ == "__main__":
    main()
