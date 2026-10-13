#!/usr/bin/env python3
"""Proof of concept: evaluate a commander's candidate directions for flavor and pool support BEFORE building a deck.

    python3 scripts/demo_flavor_first.py [directions.json] [--prefer balanced|mechanics|flavor] [--art-tags]

Steps (methodology CP0-CP4, docs/research/FLAVOR_DESIGN_METHODOLOGY.md):
  CP0  read the commander: rules-text engine (pcb.engine) + EDHREC top cards as evidence
  CP2  the directions file: mechanics-first / flavor-first / hybrid, each with a fantasy, verbs, throughline and
       queries (in production Design mode's identity call writes these; the example file is hand-written)
  CP3  grade each direction: measured pool depth per job, baggage share, distinctness from the EDHREC top 60,
       commander synergy (engine levers in the job samples), plus the file's judgement fields
  CP4  recommend a direction, and say what each one trades away
No Claude calls, no deck is built. --art-tags adds Scryfall art-tag hits (network, cached).
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pcb import builder, engine, flavor_eval as fe  # noqa: E402

DEFAULT = os.path.join(ROOT, "docs", "research", "examples", "anowon_directions.json")


def depth_points(d):
    """Pool depth 0-2 per job (TMNT dropped typal for a thin pool): <10 thin, 10-24 workable, 25+ deep."""
    return 0 if d < 10 else 1 if d < 25 else 2


def grade(cdb, model, info, eng, direction, bracket, max_price, edhrec_top, art=False):
    c = direction["concept"]
    concept = fe.make_concept(info["names"][0], c.get("sets", []), c.get("families", []), c.get("terms", []),
                              c.get("types", []), c.get("excluded", []))
    g = fe.grade_direction(cdb, info, direction["queries"], bracket, max_price, concept=concept,
                           edhrec_top=edhrec_top)
    jobs = g["jobs"]
    pool_pts = min(depth_points(j["depth"]) for j in jobs.values()) if jobs else 0
    sample_cards = [cdb.find(n) for j in jobs.values() for n in j["sample"]]
    synergy = sum(1 for card in sample_cards if card and engine.card_levers(card, eng))
    syn_pts = 0 if synergy < 3 else 1 if synergy < 8 else 2
    dist_pts = 0 if g["distinct_share"] < 0.5 else 1 if g["distinct_share"] < 0.85 else 2
    bag_pts = 2 if g["baggage_share"] < 0.02 else 1 if g["baggage_share"] < 0.08 else 0
    judged = direction.get("judgement", {})
    points = {"metaphor_fit (judged)": judged.get("metaphor_fit", 1), "pool_depth": pool_pts,
              "commander_synergy": syn_pts, "play_clarity (judged)": judged.get("play_clarity", 1),
              "distinctiveness": dist_pts, "baggage_risk": bag_pts}
    art_hits = {}
    if art:
        for t in c.get("terms", [])[:4]:
            tag = t.lower().replace(" ", "-")
            try:
                art_hits[tag] = len(fe.art_tag_hits(tag, info["color_identity"]))
            except ValueError:
                pass
    return {"points": points, "total": sum(points.values()), "grade": g, "synergy_cards": synergy,
            "art_hits": art_hits}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?", default=DEFAULT)
    ap.add_argument("--art-tags", action="store_true")
    ap.add_argument("--prefer", choices=["balanced", "mechanics", "flavor"], default="balanced",
                    help="what draws the player to the commander; breaks ties (default balanced = hybrid first)")
    a = ap.parse_args()
    with open(a.file) as f:
        spec = json.load(f)
    cdb, model = builder.CardDB(), builder.load_model()
    info = builder.analyze_commander(cdb, spec["commander"])
    builder.resolve_theme(cdb, info, None)
    eng = engine.read_engine(info)
    pool = builder.candidate_pool(cdb, model, info, None, spec["bracket"], spec["max_price"])
    top60 = [e["name"] for e in sorted(pool, key=lambda e: -e["incl_best"])[:60]]
    s = eng["summary"]
    print("# %s" % info["names"][0])
    print("CP0 engine: %s -> %s -> %s" % (s["trigger"], s["scaling"], s["payoff"]))
    print("    EDHREC: %d decks, top themes: %s\n" % (info["num_decks"], ", ".join(t["name"] for t in info["themes"][:4])))
    results = []
    for d in spec["directions"]:
        r = grade(cdb, model, info, eng, d, spec["bracket"], spec["max_price"], top60, a.art_tags)
        results.append((d, r))
        print("## %s. %s (%s)" % (d["id"], d["fantasy"], d["kind"]))
        print("   verbs: %s | throughline: %s" % ("; ".join(d["verbs"]), d["throughline"]))
        for job, j in r["grade"]["jobs"].items():
            print("   job %-18s depth %4d  e.g. %s" % (job, j["depth"], ", ".join(j["sample"][:4])))
        g = r["grade"]
        print("   pool %d legal cards, %.0f%% outside the EDHREC top 60, baggage %.1f%%, %d sample cards push "
              "the engine" % (g["pool_depth"], 100 * g["distinct_share"], 100 * g["baggage_share"],
                              r["synergy_cards"]))
        if r["art_hits"]:
            print("   art tags (Scryfall, community): %s" % ", ".join("%s %d" % kv for kv in r["art_hits"].items()))
        print("   CP3 grade %d/12: %s" % (r["total"], ", ".join("%s %d" % kv for kv in r["points"].items())))
        for lim in g["limitations"]:
            print("   limitation: " + lim)
        print()
    order = {"balanced": ["hybrid", "flavor-first", "mechanics-first"],
             "mechanics": ["mechanics-first", "hybrid", "flavor-first"],
             "flavor": ["flavor-first", "hybrid", "mechanics-first"]}[a.prefer]
    rank = lambda x: (-x[1]["total"], order.index(x[0]["kind"]) if x[0]["kind"] in order else 9)  # noqa: E731
    best = min(results, key=rank)
    tied = [d["id"] for d, r in results if r["total"] == best[1]["total"]]
    print("CP4 recommendation: %s (%s, %d/12)%s." % (
        best[0]["id"], best[0]["kind"], best[1]["total"],
        ", tied with %s; the '%s' preference breaks the tie" % ("/".join(t for t in tied if t != best[0]["id"]), a.prefer)
        if len(tied) > 1 else ""))
    for d, r in results:
        if d is best[0]:
            continue
        low = min(r["points"].values())
        weak = [k for k, v in r["points"].items() if v == low]
        print("   %s (%d/12) is weakest on: %s" % (d["id"], r["total"], ", ".join(weak)))
    print("\nNo deck was built. Design mode would now write the brief and jobs for the chosen direction (CP4) and "
          "fill the skeleton with two-axis scores (CP5-CP6), then flavor_eval.audit_deck checks the result (CP7).")


if __name__ == "__main__":
    main()
