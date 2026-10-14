#!/usr/bin/env python3
"""Blind panel judge for Design mode (docs/superpowers/specs/2026-10-13-design-mode-design.md, Testing).

For each panel commander: build a Design-mode deck and a Precon Level-2 deck with the Claude designer, strip every
explanation, and ask a separate Claude call to score both 1-5 on function, synergy, flavor, surprise and coherence.

Held out by default (audit P3, docs/audits/2026-10-14-design-audit.md): the panel is drawn at random from popular
commanders that appear nowhere in the repo's code, tests, fixtures or docs and lead no precon in the card DB, so the
system is never judged on commanders it was developed or tuned on. Each pair is judged --samples times with the deck
order swapped between samples; scores are averaged and the spread reported. A commander counts as a creative win
only if Design is better on average across flavor, surprise and coherence AND no worse than half a point on any of
them; ties are not wins. Summaries are committed under docs/evals/.

    .venv/bin/python scripts/judge.py --yes [--samples 3] [--panel held-out|dev] [--only "<commander>"]

Known bias: the judge is the same model family as the designer. The user's own ratings break ties.
"""
import argparse
import json
import os
import random
import statistics
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pcb import builder, claude, db, designer, designmode, net, roles  # noqa: E402

# The first two runs' panel. Every one of these was used during development (prompt examples, test fixtures,
# debugging, tuning decks), so it's kept only for comparison with those runs: --panel dev.
DEV_PANEL = ["Ygra, Eater of All", "Anowon, the Ruin Thief", "Krenko, Mob Boss", "Kenrith, the Returned King",
             "Gyome, Master Chef", "Tifa Lockhart", "Hashaton, Scarab's Fist", "The Wise Mothman"]
DIMS = ["function", "synergy", "flavor", "surprise", "coherence"]
CREATIVE = ["flavor", "surprise", "coherence"]
PANEL_SEED = "held-out 2026-10-14"
MAX_RANK = 2500  # popular enough to have real EDHREC data
EST_PER_COMMANDER = 1.8
OUT_DIR = os.path.join(net.DATA, "judge")
EVAL_DIR = os.path.join(net.ROOT, "docs", "evals")
CACHE_DIR = os.path.join(net.CACHE, "judge")
REPO_SOURCES = ("pcb", "tests", "docs", "scripts", "web", "README.md", "CLAUDE.md")

SYSTEM = """You judge two Commander decklists built for the same commander at the same power level (Bracket 2). \
Score each deck 1-5 on: function (mana, curve, interaction, card flow: can it execute its plan and win), synergy \
(cards work with the commander and with each other), flavor (the deck expresses the commander's identity and \
character in how it plays, not only in names), surprise (interesting choices a player wouldn't find alone that still \
do something), coherence (one clear plan; few cards that feel random). You see only the lists. Be strict and use the \
whole scale."""

SCHEMA = {"type": "object", "properties": {"decks": {"type": "array", "items": {"type": "object", "properties": dict(
    {"deck": {"type": "string", "enum": ["1", "2"]}, "notes": {"type": "string"}},
    **{d: {"type": "integer"} for d in DIMS}), "required": ["deck"] + DIMS + ["notes"], "additionalProperties": False}}},
    "required": ["decks"], "additionalProperties": False}


def repo_text():
    """Lower-cased text of everything a developer wrote or read while building the system."""
    parts = []
    for src in REPO_SOURCES:
        path = os.path.join(net.ROOT, src)
        files = [path] if os.path.isfile(path) else [os.path.join(r, f) for r, _, fs in os.walk(path) for f in fs]
        for f in files:
            if f.endswith((".py", ".md", ".json", ".js", ".html", ".csv", ".txt")):
                with open(f, encoding="utf-8", errors="ignore") as fh:
                    parts.append(fh.read().lower())
    return "\n".join(parts)


def precon_commanders(con):
    names = set()
    for cmdrs, display in con.execute("SELECT commanders, display_commanders FROM precons"):
        for raw in (cmdrs, display):
            names |= set(json.loads(raw or "[]"))
    return names


def held_out_panel(cdb, n=8, seed=PANEL_SEED):
    """n commanders never used in development: not named anywhere in the repo, not leading any precon, not on the
    dev panel. Drawn at random (repeatable seed) with at most two per color count. Returns (names, notes)."""
    text, precon = repo_text(), precon_commanders(db.connect())
    pool = sorted(c["name"] for c in cdb.by_id.values()
                  if c["can_be_commander"] and c["legal_commander"] and (c["edhrec_rank"] or 99999) <= MAX_RANK)
    clean = [nm for nm in pool if nm not in precon and nm not in DEV_PANEL and nm.lower() not in text
             and nm.split(",")[0].lower() not in text]
    random.Random(seed).shuffle(clean)
    picks, per_count = [], {}
    for nm in clean:
        k = len(cdb.by_name[nm.lower()]["color_identity"] or "")
        if per_count.get(k, 0) < 2:
            picks.append(nm)
            per_count[k] = per_count.get(k, 0) + 1
        if len(picks) == n:
            break
    return picks, {"seed": seed, "max_edhrec_rank": MAX_RANK, "candidates": len(pool),
                   "excluded": len(pool) - len(clean), "sources": list(REPO_SOURCES)}


def decklist(info, deck):
    """Plain list grouped by card type: no slots, tags, scores or reasons."""
    groups = {}
    for e in deck:
        tl = e["card"].get("type_line") or ""
        t = "Land" if "Basic" in tl or not tl else roles.primary_type(e["card"])
        groups.setdefault(t, []).append((e["name"], e["qty"]))
    lines = ["Commander: " + " + ".join(info["names"])]
    for t in sorted(groups):
        lines.append("\n%s (%d)" % (t, sum(q for _, q in groups[t])))
        lines += ["%d %s" % (q, n) for n, q in sorted(groups[t])]
    return "\n".join(lines)


def blind_pair(design_text, precon_text, seed, sample=0):
    """(prompt body, {"1": "design"|"precon", "2": ...}). The order is random per seed and flips on odd samples."""
    order = ["design", "precon"]
    random.Random(seed).shuffle(order)
    if sample % 2:
        order.reverse()
    texts = {"design": design_text, "precon": precon_text}
    body = "\n\n".join("# Deck %d\n%s" % (i + 1, texts[k]) for i, k in enumerate(order))
    return body, {str(i + 1): k for i, k in enumerate(order)}


def unblind(result, key):
    out = {}
    for d in result.get("decks") or []:
        if d.get("deck") in key:
            out[key[d["deck"]]] = dict({k: d[k] for k in DIMS}, notes=d.get("notes", ""))
    return out


def average(samples):
    """Mean score per side and dimension across samples, and the spread (population stdev) of design-minus-precon
    per dimension. Samples missing a side are skipped."""
    ok = [s for s in samples if "design" in s and "precon" in s]
    means = {side: {d: round(statistics.mean(s[side][d] for s in ok), 2) for d in DIMS} for side in ("design", "precon")}
    spread = {d: round(statistics.pstdev([s["design"][d] - s["precon"][d] for s in ok]), 2) if len(ok) > 1 else 0.0
              for d in DIMS}
    return means, spread


def creative_win(design, precon):
    diffs = [design[d] - precon[d] for d in CREATIVE]
    return statistics.mean(diffs) > 0 and min(diffs) >= -0.5


def verdict(rows):
    """Pass = creative wins on >= 6/8 of the panel (ties aren't wins) and mean function no more than 0.5 below
    Precon's. rows[i]["scores"] holds each side's (mean) scores."""
    scored = [r for r in rows if "design" in r["scores"] and "precon" in r["scores"]]
    wins = sum(1 for r in scored if creative_win(r["scores"]["design"], r["scores"]["precon"]))
    need = -(-6 * len(scored) // 8)  # ceil(6/8 of the panel)

    def mean(k):
        return sum(r["scores"][k]["function"] for r in scored) / max(1, len(scored))
    gap = round(mean("design") - mean("precon"), 2) if scored else 0.0
    return {"commanders": len(scored), "creative_wins": wins, "needed": need, "function_gap": gap,
            "pass": bool(scored) and wins >= need and gap >= -0.5}


def precon_deck(cdb, model, name):
    res = builder.build(cdb, model, name, bracket=2, max_price=25.0, creativity=2)
    out = designer.design(cdb, dict(res, max_price=25.0), "")
    return res["info"], out["deck"], 0.0 if out["cached"] else out["cost_usd"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--yes", action="store_true", help="actually run it")
    ap.add_argument("--samples", type=int, default=3)
    ap.add_argument("--panel", choices=["held-out", "dev"], default="held-out")
    ap.add_argument("--max-usd", type=float, default=15.0, help="API backend only")
    ap.add_argument("--only", action="append", help="judge just this commander (repeatable)")
    a = ap.parse_args()
    cdb, model = builder.CardDB(), builder.load_model()
    notes = {}
    if a.only:
        panel = a.only
    elif a.panel == "dev":
        panel = DEV_PANEL
    else:
        panel, notes = held_out_panel(cdb)
    print("Panel (%s): %s" % ("custom" if a.only else a.panel, ", ".join(panel)))
    if claude.backend() == "subscription":
        print("On your Claude plan: about %d Opus calls; counts toward its usage limits." % (len(panel) * (4 + a.samples)))
    else:
        print("Estimated $%.0f (cap $%.0f)." % (EST_PER_COMMANDER * len(panel), a.max_usd))
    if not a.yes:
        raise SystemExit("Re-run with --yes to run it.")
    designer.load_env(os.path.join(net.ROOT, ".env"))
    ok, why = designer.available()
    if not ok:
        raise SystemExit(why)
    spent, rows = 0.0, []
    for name in panel:
        if claude.backend() != "subscription" and spent + EST_PER_COMMANDER > a.max_usd:
            print("Stopping: the next commander could pass the $%.0f cap." % a.max_usd)
            break
        print("== " + name)
        st = designmode.run(cdb, model, name, bracket=2, max_price=25.0, progress=lambda s, m: print("   " + m))
        spent += st["design_mode"]["report"]["cost_usd"]
        pinfo, pdeck, pcost = precon_deck(cdb, model, name)
        spent += pcost
        dtext, ptext = decklist(st["info"], st["deck"]), decklist(pinfo, pdeck)
        samples = []
        for s in range(a.samples):
            body, key = blind_pair(dtext, ptext, seed=name, sample=s)
            call = claude.call(SYSTEM, SCHEMA, "# Sample %d\n%s" % (s + 1, body), CACHE_DIR)
            spent += 0.0 if call["cached"] else call["cost_usd"]
            samples.append(unblind(call["result"], key))
        means, spread = average(samples)
        row = {"commander": name, "scores": means, "spread": spread, "samples": samples,
               "decklists": {"design": dtext, "precon": ptext}}
        rows.append(row)
        print("   design  " + " ".join("%s %.2f" % (d, means["design"][d]) for d in DIMS))
        print("   precon  " + " ".join("%s %.2f" % (d, means["precon"][d]) for d in DIMS))
        print("   spread  " + " ".join("%s %.2f" % (d, spread[d]) for d in DIMS))
    v = verdict(rows)
    sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                         cwd=net.ROOT).stdout.strip()
    stamp = time.strftime("%Y%m%d-%H%M%S")
    summary = {"code": sha, "panel": "custom" if a.only else a.panel, "panel_notes": notes, "samples": a.samples,
               "verdict": v, "rows": [{k: r[k] for k in ("commander", "scores", "spread")} for r in rows]}
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, stamp + ".json"), "w") as f:
        json.dump(dict(summary, rows=rows, spent_usd=round(spent, 2)), f, indent=2)
    os.makedirs(EVAL_DIR, exist_ok=True)
    path = os.path.join(EVAL_DIR, "judge-%s.json" % stamp)
    with open(path, "w") as f:
        json.dump(summary, f, indent=2)
    print("\nCreative wins %d/%d (need %d), function gap %+.2f: %s. Summary: %s"
          % (v["creative_wins"], v["commanders"], v["needed"], v["function_gap"], "PASS" if v["pass"] else "FAIL",
             path))


if __name__ == "__main__":
    main()
