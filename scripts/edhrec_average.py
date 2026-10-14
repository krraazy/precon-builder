#!/usr/bin/env python3
"""EDHREC's average deck for a commander, as a decklist file for judge.py --compare. One network fetch (cached 14
days). The list is EDHREC's and unvalidated: it can break bracket or price rules, and the file's header says so.

    .venv/bin/python scripts/edhrec_average.py "<commander>" [--bracket 2] --out data/judge/compare/<name>-edhrec.txt
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pcb import builder, designer, edhrec  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("commander")
    ap.add_argument("--bracket", type=int, default=2, choices=sorted(edhrec.BRACKET_SLUGS))
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cdb = builder.CardDB()
    cmd = designer._lookup(cdb, a.commander)
    if cmd is None:
        raise SystemExit("Unknown commander: %s" % a.commander)
    deck = edhrec.average_deck(edhrec.commander_slug(cmd["name"]), a.bracket)
    if not deck:
        raise SystemExit("EDHREC gave no average deck for %s at bracket %d (missing page or an unknown page shape)."
                         % (cmd["name"], a.bracket))
    lines, unknown, gcs, pricey = [], [], [], []
    for name, qty in sorted(deck.items()):
        card = designer._lookup(cdb, name)
        if card is None:
            unknown.append(name)
            continue
        if card["name"] == cmd["name"]:
            continue
        lines.append("%d %s" % (qty, card["name"]))
        if card.get("game_changer"):
            gcs.append(card["name"])
        if (card.get("price_usd") or 0) > 25:
            pricey.append(card["name"])
    head = ["# EDHREC average deck for %s, bracket %d (%s), fetched %s. Unvalidated."
            % (cmd["name"], a.bracket, edhrec.BRACKET_SLUGS[a.bracket], time.strftime("%Y-%m-%d")),
            "# %d cards besides the commander." % sum(int(x.split(" ", 1)[0]) for x in lines)]
    if gcs:
        head.append("# Game Changers (bracket 2 allows none): " + ", ".join(gcs))
    if pricey:
        head.append("# Over $25: " + ", ".join(pricey))
    if unknown:
        head.append("# Not in the card DB, left out: " + ", ".join(unknown))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w") as f:
        f.write("\n".join(head + ["1 " + cmd["name"]] + lines) + "\n")
    print("\n".join(head))
    print("Saved " + a.out)


if __name__ == "__main__":
    main()
