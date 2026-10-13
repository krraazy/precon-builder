#!/usr/bin/env python3
"""Blind panel judge for Design mode (docs/superpowers/specs/2026-10-13-design-mode-design.md, Testing).

For each panel commander: build a Design-mode deck and a Precon Level-2 deck with the Claude designer, strip every
explanation, shuffle the pair, and ask a separate Claude call to score both 1-5 on function, synergy, flavor, surprise
and coherence. It costs money: it prints an estimate and needs --yes. Results go to data/judge/<timestamp>.json.

    .venv/bin/python scripts/judge.py --yes [--max-usd 15] [--only "Ygra, Eater of All"]

Known bias: the judge is the same model family as the designer. The user's own ratings break ties.
"""
import argparse
import json
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pcb import builder, claude, designer, designmode, net, roles  # noqa: E402

PANEL = ["Ygra, Eater of All", "Anowon, the Ruin Thief", "Krenko, Mob Boss", "Kenrith, the Returned King",
         "Gyome, Master Chef", "Tifa Lockhart", "Hashaton, Scarab's Fist", "The Wise Mothman"]
DIMS = ["function", "synergy", "flavor", "surprise", "coherence"]
CREATIVE = ["flavor", "surprise", "coherence"]
EST_PER_COMMANDER = 1.8
OUT_DIR = os.path.join(net.DATA, "judge")
CACHE_DIR = os.path.join(net.CACHE, "judge")

SYSTEM = """You judge two Commander decklists built for the same commander at the same power level (Bracket 2). \
Score each deck 1-5 on: function (mana, curve, interaction, card flow: can it execute its plan and win), synergy \
(cards work with the commander and with each other), flavor (the deck expresses the commander's identity and \
character in how it plays, not only in names), surprise (interesting choices a player wouldn't find alone that still \
do something), coherence (one clear plan; few cards that feel random). You see only the lists. Be strict and use the \
whole scale; a typical retail precon is a 3."""

SCHEMA = {"type": "object", "properties": {"decks": {"type": "array", "items": {"type": "object", "properties": dict(
    {"deck": {"type": "string", "enum": ["1", "2"]}, "notes": {"type": "string"}},
    **{d: {"type": "integer"} for d in DIMS}), "required": ["deck"] + DIMS + ["notes"], "additionalProperties": False}}},
    "required": ["decks"], "additionalProperties": False}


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


def blind_pair(design_text, precon_text, seed):
    """(prompt body, {"1": "design"|"precon", "2": ...}); order is random but repeatable per seed."""
    order = ["design", "precon"]
    random.Random(seed).shuffle(order)
    texts = {"design": design_text, "precon": precon_text}
    body = "\n\n".join("# Deck %d\n%s" % (i + 1, texts[k]) for i, k in enumerate(order))
    return body, {str(i + 1): k for i, k in enumerate(order)}


def unblind(result, key):
    out = {}
    for d in result.get("decks") or []:
        if d.get("deck") in key:
            out[key[d["deck"]]] = dict({k: d[k] for k in DIMS}, notes=d.get("notes", ""))
    return out


def verdict(rows):
    """Pass = Design >= Precon on flavor, surprise and coherence for >= 6/8 of the panel, and mean function no more
    than 0.5 below Precon's."""
    scored = [r for r in rows if "design" in r["scores"] and "precon" in r["scores"]]
    wins = sum(1 for r in scored if all(r["scores"]["design"][d] >= r["scores"]["precon"][d] for d in CREATIVE))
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
    ap.add_argument("--yes", action="store_true", help="actually spend money")
    ap.add_argument("--max-usd", type=float, default=15.0)
    ap.add_argument("--only", action="append", help="judge just this commander (repeatable)")
    a = ap.parse_args()
    panel = a.only or PANEL
    if claude.backend() == "subscription":
        print("Panel: %d commanders on your Claude plan (about 25 Opus calls; counts toward its usage limits)."
              % len(panel))
    else:
        print("Panel: %d commanders, estimated $%.0f (cap $%.0f)." % (len(panel), EST_PER_COMMANDER * len(panel),
                                                                     a.max_usd))
    if not a.yes:
        raise SystemExit("Re-run with --yes to run it.")
    designer.load_env(os.path.join(net.ROOT, ".env"))
    ok, why = designer.available()
    if not ok:
        raise SystemExit(why)
    cdb, model = builder.CardDB(), builder.load_model()
    spent, rows = 0.0, []
    for name in panel:
        if spent + EST_PER_COMMANDER > a.max_usd:
            print("Stopping: the next commander could pass the $%.0f cap." % a.max_usd)
            break
        print("== " + name)
        st = designmode.run(cdb, model, name, bracket=2, max_price=25.0, progress=lambda s, m: print("   " + m))
        spent += st["design_mode"]["report"]["cost_usd"]
        pinfo, pdeck, pcost = precon_deck(cdb, model, name)
        spent += pcost
        body, key = blind_pair(decklist(st["info"], st["deck"]), decklist(pinfo, pdeck), seed=name)
        call = claude.call(SYSTEM, SCHEMA, body, CACHE_DIR)
        spent += 0.0 if call["cached"] else call["cost_usd"]
        row = {"commander": name, "key": key, "scores": unblind(call["result"], key)}
        rows.append(row)
        s = row["scores"]
        if "design" in s and "precon" in s:
            print("   design  " + " ".join("%s %d" % (d, s["design"][d]) for d in DIMS))
            print("   precon  " + " ".join("%s %d" % (d, s["precon"][d]) for d in DIMS))
        print("   spent so far: $%.2f" % spent)
    v = verdict(rows)
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, time.strftime("%Y%m%d-%H%M%S") + ".json")
    with open(path, "w") as f:
        json.dump({"rows": rows, "verdict": v, "spent_usd": round(spent, 2)}, f, indent=2)
    print("\nCreative wins %d/%d (need %d), function gap %+.2f: %s. Spent $%.2f. Saved %s"
          % (v["creative_wins"], v["commanders"], v["needed"], v["function_gap"], "PASS" if v["pass"] else "FAIL",
             spent, path))


if __name__ == "__main__":
    main()
