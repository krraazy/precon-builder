#!/usr/bin/env python3
"""Measure the card web (pcb/web.py) on WotC's modern precons -> data/web_model.json.

Same decks as analyze_precons.py's modern era (standard products released 2023 or later): each deck's connected
share, loops, hub share, edges and package count, summarized as p25 / median / p75 (statistics.quantiles, exclusive,
like analyze_precons). Per resource, the producer:consumer ratio of every package that uses it (enablers per
payoff: graveyard packages run near 0.4, combat near 3.6, so one pooled range would mislabel both). The app compares
every deck it builds with these numbers. Offline: the card DB only.

    python3 scripts/analyze_web.py
"""
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pcb import builder, db, net, web  # noqa: E402
import analyze_precons as ap  # noqa: E402

OUT = os.path.join(net.DATA, "web_model.json")
KEYS = ["connected_share", "loops", "hub_share", "edges", "packages"]


def deck_web(cdb, con, p):
    cmdrs = json.loads(p["commanders"] or "[]")
    face = cdb.find(cmdrs[0]) if cmdrs else None
    if not face:
        return None
    partner = cdb.find(cmdrs[1]) if len(cmdrs) > 1 else None
    deck = []
    for r in con.execute("SELECT qty, board, oracle_id FROM precon_cards WHERE deck_id=?", (p["deck_id"],)):
        card = cdb.by_id.get(r["oracle_id"])
        if r["board"] != "main" or not card:
            continue
        land = "Land" in (card.get("type_line") or "").split("//")[0]
        deck.append({"name": card["name"], "qty": r["qty"], "slot": "land" if land else "synergy", "card": card})
    m = web.metrics(cdb, deck, {"card": face, "partner": partner})
    ratios = {r: m["resources"][r]["producers"] / m["resources"][r]["consumers"] for r in m["packages"]}
    return dict(m, packages=len(m["packages"]), ratios=ratios)


def main():
    cdb, con = builder.CardDB(), db.connect()
    rows = []
    for p in con.execute("SELECT * FROM precons ORDER BY release_date").fetchall():
        if ap.category(p) != "standard" or ap.era(p["release_date"]) != "modern_2023_plus":
            continue
        m = deck_web(cdb, con, p)
        if m:
            rows.append(dict(m, deck=p["name"]))
    summary = {}
    for k in KEYS:
        v = sorted(r[k] for r in rows)
        q = statistics.quantiles(v, n=4)
        summary[k] = {"p25": round(q[0], 3), "median": round(statistics.median(v), 3), "p75": round(q[2], 3),
                      "min": v[0], "max": v[-1]}
    ratios = {}
    for r in web.RESOURCES:
        v = sorted(row["ratios"][r] for row in rows if r in row["ratios"])
        if len(v) >= 2:
            q = statistics.quantiles(v, n=4)
            ratios[r] = {"n": len(v), "p25": round(q[0], 2), "median": round(statistics.median(v), 2),
                         "p75": round(q[2], 2)}
    out = {"generated_from": len(rows), "era": "modern_2023_plus", "metrics": summary, "ratios": ratios,
           "decks": [{k: r[k] for k in ["deck"] + KEYS} for r in rows]}
    with open(OUT, "w") as f:
        json.dump(out, f, indent=1)
    print("%d decks -> %s" % (len(rows), OUT))
    for k in KEYS:
        print("  %-16s p25 %-6s median %-6s p75 %s" % (k, summary[k]["p25"], summary[k]["median"], summary[k]["p75"]))
    print("  enablers per payoff, by resource (packages):")
    for r, v in sorted(ratios.items(), key=lambda kv: -kv[1]["n"]):
        print("    %-16s n %-3d p25 %-5s median %-5s p75 %s" % (r, v["n"], v["p25"], v["median"], v["p75"]))


if __name__ == "__main__":
    main()
