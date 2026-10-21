#!/usr/bin/env python3
"""Lines read and cards whose play changed, per deck, with the Forge reader on against off (spec
docs/superpowers/specs/2026-10-21-forge-reader-design.md section 11), plus the list of cards both readers leave
unread: the input of the later Claude cheat-sheet pass.

Compiles every nonland card of WotC's 75 modern precons twice (readers ("regex",) and ("forge", "regex")), then
every Commander-legal nonland card in the card DB the same way (built decks draw from the whole pool: the translator
reads any card on demand), and writes
    docs/research/2026-10-21-forge-reader-report.md   the numbers (no Forge text)
    data/user/reader_unread.json                      the precon pool's cards with an unread line
    data/user/reader_unread_all.json                  the whole pool's, the later Claude pass's input
both as {"count", "cards": [{"name", "quality", "unread": [...]}]}.
"Play changed" = the ability multiset differs between the two compiles (role defaults and noops excluded, the reader
tag ignored); "lines read" counts the Oracle lines Forge owned, the regex alone read, and the lines left listed.

    python3 scripts/reader_report.py [--out docs/research/....md] [--unread data/user/reader_unread.json]
"""
import argparse
import collections
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pcb import builder, db, forgeread, net, simcards, wotcdecks  # noqa: E402

REPORT = os.path.join(net.ROOT, "docs", "research", "2026-10-21-forge-reader-report.md")
UNREAD = os.path.join(net.DATA, "user", "reader_unread.json")
UNREAD_ALL = os.path.join(net.DATA, "user", "reader_unread_all.json")
NEUTRAL = "Isamaru, Hound of Konda"  # a commander with no text: the whole pool compiles against a five-color identity
TIERS = os.path.join(net.ROOT, "tests", "fixtures", "forge_tiers_2026-10-21.json")
QUALITIES = ("parsed", "partial", "vanilla", "unmodelled")
BASELINE = {"parsed": 25.3, "partial": 35.6, "vanilla": 26.2, "unmodelled": 12.9}  # 2026-10-20, 3,111 pool cards


def play_words(sim):
    return sorted(forgeread.words(a) for a in simcards.flat(sim.abilities) if not a.extra.get("default"))


def lines_of(cdb, card, info, sim):
    """(forge, regex, unread) line counts for one card under the default readers."""
    raws = [ln for ln in simcards._front_text(card).split("\n") if ln.strip()]
    by_line = simcards._forge_units(cdb, card, info, simcards._front_text(card).split("\n"))
    owned = sum(1 for us in by_line.values() if any(u.abilities or u.noops for u in us))
    unread = len(sim.unparsed)
    return owned, max(0, len(raws) - owned - unread), unread


def measure(cdb, decks, tiers=None):
    """The comparison over the decks: pool and per-deck quality counts under each reader set, lines, changed cards,
    the commanders, and the unread list."""
    tiers = tiers or {}
    pool = {}
    out_decks, cmdrs = [], []
    for d in decks:
        info = d["info"]
        q = {"regex": collections.Counter(), "forge": collections.Counter()}
        changed = 0
        lines = [0, 0, 0]
        names = set()
        for e in d["deck"]:
            card = e["card"]
            if "Land" in (card.get("type_line") or "").split("//")[0] or card["name"] in names:
                continue
            names.add(card["name"])
            a = simcards.compile_card(cdb, card, info, readers=("regex",))
            b = simcards.compile_card(cdb, card, info)
            q["regex"][a.quality] += 1
            q["forge"][b.quality] += 1
            diff = play_words(a) != play_words(b)
            changed += diff
            ln = lines_of(cdb, card, info, b)
            for i in range(3):
                lines[i] += ln[i]
            if card["name"] not in pool:
                pool[card["name"]] = {"regex": a.quality, "forge": b.quality, "changed": diff, "reader": b.reader,
                                      "noop_only": b.quality == "parsed" and bool(b.noops) and b.reader == "forge"
                                      and not any(x.extra.get("by") == "forge" for x in b.abilities),
                                      "unread": list(b.unparsed), "lines": ln}
        out_decks.append({"name": d["name"], "cards": len(names), "regex": dict(q["regex"]), "forge": dict(q["forge"]),
                          "changed": changed, "lines": {"forge": lines[0], "regex": lines[1], "unread": lines[2]}})
        for c in (info["card"], info.get("partner")):
            if not c:
                continue
            a = simcards.compile_card(cdb, c, info, readers=("regex",))
            b = simcards.compile_card(cdb, c, info)
            cmdrs.append({"name": c["name"], "deck": d["name"], "tier": tiers.get(c["name"], "?"), "regex": a.quality,
                          "forge": b.quality, "reader": b.reader, "changed": play_words(a) != play_words(b),
                          "unread": len(b.unparsed)})
    n = len(pool)
    pq = {k: collections.Counter(v[k] for v in pool.values()) for k in ("regex", "forge")}
    unread = [{"name": k, "quality": v["forge"], "unread": v["unread"]} for k, v in sorted(pool.items())
              if v["forge"] == "unmodelled" or v["unread"]]
    return {"date": datetime.date.today().isoformat(), "forge_version": forgeread.FORGE_VERSION,
            "parser_version": simcards.PARSER_VERSION, "pin": forgeread.pin()["commit"] if os.path.exists(forgeread.PIN_PATH) else None,
            "pool": {"n": n, "regex": dict(pq["regex"]), "forge": dict(pq["forge"]),
                     "changed": sum(1 for v in pool.values() if v["changed"]),
                     "noop_only": sum(1 for v in pool.values() if v["noop_only"]),
                     "readers": dict(collections.Counter(v["reader"] for v in pool.values())),
                     "lines": {"forge": sum(v["lines"][0] for v in pool.values()),
                               "regex": sum(v["lines"][1] for v in pool.values()),
                               "unread": sum(v["lines"][2] for v in pool.values())}},
            "decks": out_decks, "commanders": cmdrs, "unread": unread}


def neutral_info(cdb):
    card = cdb.find(NEUTRAL) or next(iter(cdb.by_id.values()))
    return {"card": card, "partner": None, "names": [card["name"]], "color_identity": "WUBRG", "mechanics": [],
            "tribe": None}


def measure_all(cdb, cards=None):
    """Every Commander-legal nonland card (or the given ones) under both reader sets, against a five-color identity:
    quality counts, who read them, cards whose play changed, cards with no Forge script, and the unread list."""
    info = neutral_info(cdb)
    cards = cards if cards is not None else [c for c in cdb.by_id.values() if c.get("legal_commander")]
    q = {"regex": collections.Counter(), "forge": collections.Counter()}
    readers = collections.Counter()
    changed = no_script = 0
    unread = []
    for c in cards:
        if "Land" in (c.get("type_line") or "").split("//")[0]:
            continue
        a = simcards.compile_card(cdb, c, info, readers=("regex",))
        b = simcards.compile_card(cdb, c, info)
        q["regex"][a.quality] += 1
        q["forge"][b.quality] += 1
        readers[b.reader] += 1
        changed += play_words(a) != play_words(b)
        if forgeread.available() and forgeread.script_for(c) is None:
            no_script += 1
        if b.quality == "unmodelled" or b.unparsed:
            unread.append({"name": c["name"], "quality": b.quality, "unread": list(b.unparsed)})
    unread.sort(key=lambda r: r["name"])
    n = sum(q["regex"].values())
    return {"n": n, "regex": dict(q["regex"]), "forge": dict(q["forge"]), "readers": dict(readers), "changed": changed,
            "no_script": no_script, "unread": unread}


def pct(n, d):
    return "%.1f%%" % (100.0 * n / d) if d else "-"


def markdown(m):
    P = m["pool"]
    n = P["n"]
    out = ["# The Forge reader, measured: lines read and cards whose play changed (%s)" % m["date"], "",
           "Written by `scripts/reader_report.py` (spec docs/superpowers/specs/2026-10-21-forge-reader-design.md "
           "section 11). Readers compared: the regex alone against Forge first, the regex second "
           "(`simcards.READERS`). Forge pin `%s`, FORGE_VERSION %d, PARSER_VERSION %d. Numbers only: no Forge text." % (
               m["pin"], m["forge_version"], m["parser_version"]), "",
           "## The pool: %d distinct nonland cards of the 75 modern precons" % n, "",
           "| quality | 2026-10-20 measurement | regex alone (now) | Forge + regex |", "|---|---|---|---|"]
    for q in QUALITIES:
        out.append("| %s | %.1f%% | %d (%s) | %d (%s) |" % (q, BASELINE[q], P["regex"].get(q, 0), pct(P["regex"].get(q, 0), n),
                                                            P["forge"].get(q, 0), pct(P["forge"].get(q, 0), n)))
    read_r = n - P["regex"].get("unmodelled", 0)
    read_f = n - P["forge"].get("unmodelled", 0)
    out += ["", "Read (parsed, partial or vanilla): %d (%s) -> %d (%s). Cards whose play changed (the ability multiset "
            "differs, role defaults and noops excluded): **%d (%s)**. Cards parsed only because every remaining line "
            "is a noop (scry, surveil, an opponent's life gain): %d. Who read the cards: %s." % (
                read_r, pct(read_r, n), read_f, pct(read_f, n), P["changed"], pct(P["changed"], n), P["noop_only"],
                ", ".join("%s %d" % kv for kv in sorted(P["readers"].items()))),
            "", "Oracle lines (nonland cards, front faces): Forge owned %d, the regex alone read %d, listed unread "
            "(nothing read, or read only in part) %d." % (P["lines"]["forge"], P["lines"]["regex"], P["lines"]["unread"]), ""]
    cm = m["commanders"]
    out += ["## The %d commanders" % len(cm), "",
            "Tiers from the 2026-10-21 addendum (today / step1 / beyond: tests/fixtures/forge_tiers_2026-10-21.json).", "",
            "| tier | commanders | Forge read at least one line | play changed | parsed before | parsed after |", "|---|---|---|---|---|---|"]
    for tier in ("today", "step1", "beyond"):
        rows = [c for c in cm if c["tier"] == tier]
        out.append("| %s | %d | %d | %d | %d | %d |" % (tier, len(rows), sum(1 for c in rows if c["reader"] in ("forge", "both")),
                                                       sum(1 for c in rows if c["changed"]),
                                                       sum(1 for c in rows if c["regex"] == "parsed"),
                                                       sum(1 for c in rows if c["forge"] == "parsed")))
    out.append("| all | %d | %d | %d | %d | %d |" % (len(cm), sum(1 for c in cm if c["reader"] in ("forge", "both")),
                                                    sum(1 for c in cm if c["changed"]), sum(1 for c in cm if c["regex"] == "parsed"),
                                                    sum(1 for c in cm if c["forge"] == "parsed")))
    out += ["", "| commander | tier | regex | Forge + regex | reader | play changed | lines still unread |", "|---|---|---|---|---|---|---|"]
    for c in sorted(cm, key=lambda c: (c["tier"], c["name"])):
        out.append("| %s | %s | %s | %s | %s | %s | %d |" % (c["name"], c["tier"], c["regex"], c["forge"], c["reader"],
                                                            "yes" if c["changed"] else "", c["unread"]))
    out += ["", "## Per deck", "", "| deck | cards | parsed (regex -> Forge) | unmodelled (regex -> Forge) | play changed | lines Forge / regex / unread |",
            "|---|---|---|---|---|---|"]
    for d in m["decks"]:
        out.append("| %s | %d | %d -> %d | %d -> %d | %d | %d / %d / %d |" % (
            d["name"], d["cards"], d["regex"].get("parsed", 0), d["forge"].get("parsed", 0),
            d["regex"].get("unmodelled", 0), d["forge"].get("unmodelled", 0), d["changed"],
            d["lines"]["forge"], d["lines"]["regex"], d["lines"]["unread"]))
    out += ["", "## The unread list (precon pool)", "",
            "%d pool cards keep at least one unread line under both readers (or read nothing at all): "
            "`data/user/reader_unread.json` holds them with their lines." % len(m["unread"]), ""]
    A = m.get("all")
    if A:
        n = A["n"]
        out += ["## The whole Commander-legal pool: %d nonland cards (against a five-color identity)" % n, "",
                "| quality | regex alone | Forge + regex |", "|---|---|---|"]
        for qn in QUALITIES:
            out.append("| %s | %d (%s) | %d (%s) |" % (qn, A["regex"].get(qn, 0), pct(A["regex"].get(qn, 0), n),
                                                       A["forge"].get(qn, 0), pct(A["forge"].get(qn, 0), n)))
        read_r, read_f = n - A["regex"].get("unmodelled", 0), n - A["forge"].get("unmodelled", 0)
        out += ["", "Read: %d (%s) -> %d (%s). Cards whose play changed: **%d (%s)**. Who read them: %s. Cards with no "
                "Forge script: %d. Cards with an unread line under both readers: **%d** (`data/user/reader_unread_all.json`, "
                "the later Claude pass's input)." % (read_r, pct(read_r, n), read_f, pct(read_f, n), A["changed"],
                                                       pct(A["changed"], n), ", ".join("%s %d" % kv for kv in sorted(A["readers"].items())),
                                                       A["no_script"], len(A["unread"])), ""]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Measure the Forge reader against the regex on WotC's precons.")
    ap.add_argument("--out", default=REPORT)
    ap.add_argument("--unread", default=UNREAD)
    ap.add_argument("--decks", type=int, default=None, help="only the first N decks (tests)")
    ap.add_argument("--unread-all", default=UNREAD_ALL)
    ap.add_argument("--no-all", action="store_true", help="skip the whole-pool pass (about a minute)")
    a = ap.parse_args(argv)
    cdb = builder.CardDB()
    con = db.connect()
    decks = wotcdecks.load(cdb, con)
    if a.decks:
        decks = decks[:a.decks]
    tiers = {}
    if os.path.exists(TIERS):
        with open(TIERS) as f:
            tiers = {r[1]: r[3] for r in json.load(f)["rows"]}
    m = measure(cdb, decks, tiers)
    if not a.no_all:
        m["all"] = measure_all(cdb)
        os.makedirs(os.path.dirname(a.unread_all), exist_ok=True)
        with open(a.unread_all, "w") as f:
            json.dump({"date": m["date"], "count": len(m["all"]["unread"]), "cards": m["all"]["unread"]}, f, indent=0,
                      ensure_ascii=False)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as f:
        f.write(markdown(m) + "\n")
    os.makedirs(os.path.dirname(a.unread), exist_ok=True)
    with open(a.unread, "w") as f:
        json.dump({"date": m["date"], "count": len(m["unread"]), "cards": m["unread"]}, f, indent=1, ensure_ascii=False)
    P = m["pool"]
    print("pool %d: regex %s | forge %s | changed %d | unread list %d -> %s" % (
        P["n"], dict(P["regex"]), dict(P["forge"]), P["changed"], len(m["unread"]), a.out))
    if m.get("all"):
        A = m["all"]
        print("whole pool %d: regex %s | forge %s | changed %d | no script %d | unread list %d" % (
            A["n"], A["regex"], A["forge"], A["changed"], A["no_script"], len(A["unread"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
