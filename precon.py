#!/usr/bin/env python3
"""One Shot on the command line: check any Commander decklist against the primer.

    python3 precon.py --audit deck.txt --bracket 3 --role core_engine

Code only: no AI, and nothing is fetched except the Commander Spellbook combo check. The deck builder this file used
to run is kept in ideas/precon-suite.
"""
import argparse
import re
import sys

ROLES = {"1": "accelerator", "2": "payoff", "3": "core_engine"}


def ask(prompt, default=None, auto=False):
    if auto:
        return default
    try:
        v = input("%s%s: " % (prompt, " [%s]" % default if default not in (None, "") else "")).strip()
    except EOFError:
        v = ""
    return v or default


def audit_cli(a):
    """precon.py --audit FILE: the primer's checks on any decklist, as plain text."""
    from pcb import audit, cardfeed
    from pcb.audit import names, primer, report, tags
    try:
        if a.audit == "-":
            text = sys.stdin.read()
        else:
            with open(a.audit, encoding="utf-8-sig") as f:
                text = f.read()
    except (OSError, UnicodeDecodeError):
        sys.exit("I can't find or read %s." % a.audit)
    cdb = cardfeed.Feed().open()  # the daily copy when there is one
    try:
        known = tags.Overrides(tags.OVERRIDES_PATH)
        for c in a.confirm:
            m = re.match(r"(.+?):((?:bucket:)?\w+)=(yes|no)$", c.strip(), re.I)
            if not m:
                raise ValueError('--confirm looks like "Saw in Half:targeted=no".')
            card, job, yes = m.groups()
            found = names.lookup(cdb, card)
            if not found:
                raise ValueError("I don't know a card called %r." % card)
            known.set(found, job, yes.lower() == "yes")
        overlap = {}
        for o in a.overlap:
            job, _, n = o.partition("=")
            if not n.isdigit():
                raise ValueError('--overlap looks like "card_advantage=1".')
            overlap[job] = int(n)
        role = a.role
        usual = primer.load_module(a.module).get("dependence") if a.module else None
        if not role and a.yes and not usual:
            raise ValueError("Add --role: accelerator, payoff or core_engine.")
        if not role and not a.yes:
            print("Does the deck still win if the commander dies 2-3 times?\n"
                  "  1. Yes, it only speeds the deck up.\n  2. I cast it last, to win.\n  3. No, the deck needs it in play.")
            role = ROLES.get(ask("Pick 1, 2 or 3", {v: k for k, v in ROLES.items()}.get(usual, "1"), False))
            if not role:
                raise ValueError("Pick 1, 2 or 3.")
        kept = {k: reason for k, _, reason in (x.partition("=") for x in a.accept)}
        done = audit.run(cdb, text, 3 if a.bracket is None else a.bracket, a.profile, role, a.module, a.ladder, overlap,
                         [c for c in (a.commander, a.partner) if c], known, kept)
    except ValueError as e:
        sys.exit(str(e))
    print(report.render(done))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("commander", nargs="?", help="the commander, when the list doesn't name it")
    ap.add_argument("--partner")
    ap.add_argument("--bracket", type=int)
    ap.add_argument("--yes", action="store_true", help="accept defaults, no prompts")
    ap.add_argument("--audit", metavar="FILE",
                    help="the decklist to check against the primer (- reads it from the terminal)")
    ap.add_argument("--role", choices=["accelerator", "payoff", "core_engine"],
                    help="the deck still wins without the commander (accelerator), casts it last to win (payoff), "
                         "or needs it in play (core_engine)")
    ap.add_argument("--module", help="the deck's archetype, e.g. aristocrats")
    ap.add_argument("--profile", help="how the deck wins: P1 value over time (default), P2 fast attacks or burn, P3 big mana, P4 spells, "
                         "P5 control, P6 one big attacker, P7 combo")
    ap.add_argument("--ladder", choices=["A", "B"], default="A",
                    help="B plays two-mana rocks with a commander that costs three or less")
    ap.add_argument("--overlap", action="append", default=[], metavar="JOB=N",
                    help="a job the commander does every turn, e.g. card_advantage=1")
    ap.add_argument("--confirm", action="append", default=[], metavar="CARD:JOB=yes|no",
                    help="settle what a card counts as, for every deck from now on")
    ap.add_argument("--accept", action="append", default=[], metavar="LINE=REASON",
                    help="keep a finding on purpose, e.g. targeted=flavor")
    a = ap.parse_args()
    if not a.audit:
        ap.error("give a decklist with --audit FILE. Building decks moved to ideas/precon-suite.")
    return audit_cli(a)


if __name__ == "__main__":
    main()
