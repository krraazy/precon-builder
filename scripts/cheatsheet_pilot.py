#!/usr/bin/env python3
"""The cheat-sheet pilot (slice 2, spec docs/superpowers/specs/2026-10-21-graveyard-pilot-cheatsheets-design.md s.7):
one Batch API run per model over 100 precon-pool cards Forge reads completely (known answers) and 100 cards both
readers leave unread (keyword-only cards left out), then the numbers: schema-valid share, exact and effect-only
agreement with Forge per line (first-try accuracy), lines Claude claims to read on the unread cards, cost.

Sheets go to data/cache/cheatsheets/pilot/<model>/ (never live). Needs ANTHROPIC_API_KEY in .env; never the CLI.

    python3 scripts/cheatsheet_pilot.py --model haiku --dry-run      # the requests and a token estimate, no network
    python3 scripts/cheatsheet_pilot.py --model haiku                # the run (cents)
    python3 scripts/cheatsheet_pilot.py --model sonnet               # (under a dollar)
    python3 scripts/cheatsheet_pilot.py --report                     # rewrite the markdown from the saved summaries
"""
import argparse
import collections
import datetime
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pcb import builder, cheatsheet, claude, db, designer, forgeread, net, simcards, wotcdecks  # noqa: E402

REPORT = os.path.join(net.ROOT, "docs", "research", "2026-10-21-cheatsheet-pilot.md")
UNREAD = os.path.join(net.DATA, "user", "reader_unread.json")
SEED = 2026


def keyword_only(card, lines):
    """Every unread line is a keyword line (the schema can't say it: the right answer is "unread")."""
    kws = {k.lower() for k in card.get("keywords") or []}
    for ln in lines:
        ln = ln.strip().lower()
        if simcards._keyword_line(ln, kws) is not None:
            continue
        first = ln.split(" ")[0].split("—")[0].rstrip(".,")
        if first in kws:
            continue
        return False
    return True


def known_cards(cdb, decks, n, seed=SEED):
    """n precon-pool cards Forge reads completely: every line read by Forge, nothing listed, no cond or approx."""
    cands = {}
    for d in decks:
        info = d["info"]
        for e in d["deck"]:
            c = e["card"]
            if c["name"] in cands or "Land" in (c.get("type_line") or "").split("//")[0]:
                continue
            s = simcards.compile_card(cdb, c, info)
            fa = [a for a in s.abilities if a.extra.get("by") == "forge"]
            if (s.reader == "forge" and fa and not s.unparsed and not any(a.extra.get("cond") or a.extra.get("approx") for a in fa)
                    and forgeread.script_for(c)):
                cands[c["name"]] = (c, info)
    names = sorted(cands)
    random.Random(seed).shuffle(names)
    return [cands[k] for k in names[:n]]


def unread_cards(cdb, decks, n, seed=SEED, path=UNREAD):
    """n cards from the precon pool's unread list whose unread lines aren't all keyword lines."""
    with open(path) as f:
        rows = json.load(f)["cards"]
    infos = {}
    for d in decks:
        for e in d["deck"]:
            infos.setdefault(e["card"]["name"], d["info"])
    cands, skipped = [], 0
    for r in rows:
        c = cdb.find(r["name"])
        if not c or c["name"] not in infos:
            continue
        if keyword_only(c, r["unread"]):
            skipped += 1
            continue
        cands.append((c, infos[c["name"]]))
    cands.sort(key=lambda ci: ci[0]["name"])
    random.Random(seed).shuffle(cands)
    return cands[:n], skipped


def forge_by_line(cdb, card, info):
    raws = simcards._front_text(card).split("\n")
    by = simcards._forge_units(cdb, card, info, raws)
    out = {}
    for i, us in by.items():
        got = [a for u in us for a in u.abilities if a.effect not in ("equip_bonus", "self_kw")]
        if got or any(u.noops for u in us):
            out[i] = got
    return out


def measure(cdb, cards, results, model, known):
    """Per card: schema-valid, lines compared with Forge (exact / effect-only), lines claimed, cost."""
    rows = []
    for c, info in cards:
        rec = results.get(cheatsheet.sheet_key(c, model))
        row = {"name": c["name"], "valid": False, "errors": [], "lines": 0, "exact": 0, "effect": 0, "claimed": 0,
               "cost": 0.0, "disagree": []}
        if rec is None or rec.get("sheet") is None:
            row["errors"] = [rec["error"] if rec else "no result"]
            rows.append(row)
            continue
        row["cost"] = cheatsheet.cost_usd(rec["usage"], cheatsheet.MODELS[model])
        abilities, noops, unread, errors = cheatsheet.validate(cdb, c, rec["sheet"])
        row["valid"] = not errors
        row["errors"] = errors
        by = {}
        for a in abilities:
            by.setdefault(a.extra["line"], []).append(a)
        row["claimed"] = len(by)
        if known:
            fb = forge_by_line(cdb, c, info)
            lines = simcards._front_text(c).split("\n")
            for i, forge_abilities in fb.items():
                if not forge_abilities:
                    continue
                row["lines"] += 1
                exact, effect = cheatsheet.agreement(forge_abilities, by.get(i, []))
                row["exact"] += exact
                row["effect"] += effect
                if not exact:
                    row["disagree"].append({"line": lines[i][:90], "forge": sorted(forgeread.words(a) for a in forge_abilities),
                                            "claude": sorted(forgeread.words(a) for a in by.get(i, []))})
        rows.append(row)
    return rows


def summarize(rows, known):
    n = len(rows)
    valid = sum(1 for r in rows if r["valid"])
    out = {"cards": n, "valid": valid, "cost": round(sum(r["cost"] for r in rows), 4)}
    if known:
        lines = sum(r["lines"] for r in rows)
        out.update({"lines": lines, "exact": sum(r["exact"] for r in rows), "effect": sum(r["effect"] for r in rows),
                    "cards_exact": sum(1 for r in rows if r["lines"] and r["exact"] == r["lines"])})
    else:
        out.update({"claimed_cards": sum(1 for r in rows if r["claimed"]), "claimed_lines": sum(r["claimed"] for r in rows)})
    return out


def pct(a, b):
    return "%.0f%%" % (100.0 * a / b) if b else "-"


def markdown(summaries):
    out = ["# The cheat-sheet pilot: first-try accuracy against Forge (%s)" % datetime.date.today().isoformat(), "",
           "Written by `scripts/cheatsheet_pilot.py` (spec docs/superpowers/specs/2026-10-21-graveyard-pilot-cheatsheets-design.md "
           "s.7). One Batch API run per model, effort %s, prompt version %d, schema version %d. Known cards: precon-pool cards "
           "Forge reads completely (no cond, no approx); unread cards: from data/user/reader_unread.json, keyword-only cards left "
           "out. Exact = the same comparison words as Forge on a line; effect-only = the same effect names. Numbers only." % (
               cheatsheet.EFFORT, cheatsheet.PROMPT_VERSION, cheatsheet.SCHEMA_VERSION), ""]
    out += ["| model | known cards | schema-valid | lines Forge read | exact | effect-only | cards fully exact | unread cards | valid | cards with a reading | lines claimed | cost (USD) |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for model, s in sorted(summaries.items()):
        k, u = s["known"], s["unread"]
        out.append("| %s | %d | %s | %d | %d (%s) | %d (%s) | %d (%s) | %d | %s | %d (%s) | %d | %.3f |" % (
            cheatsheet.MODELS[model], k["cards"], pct(k["valid"], k["cards"]), k["lines"], k["exact"], pct(k["exact"], k["lines"]),
            k["effect"], pct(k["effect"], k["lines"]), k["cards_exact"], pct(k["cards_exact"], k["cards"]),
            u["cards"], pct(u["valid"], u["cards"]), u["claimed_cards"], pct(u["claimed_cards"], u["cards"]), u["claimed_lines"],
            k["cost"] + u["cost"]))
    for model, s in sorted(summaries.items()):
        out += ["", "## %s: disagreements with Forge on the known cards (first 40)" % cheatsheet.MODELS[model], "",
                "Keyword-only cards skipped from the unread sample: %d. Usage: %s." % (s.get("skipped", 0), json.dumps(s.get("usage", {}))), ""]
        shown = 0
        for r in s["rows_known"]:
            for d in r["disagree"]:
                if shown >= 40:
                    break
                out.append("- **%s**: `%s` | Forge: %s | Claude: %s" % (r["name"], d["line"], "; ".join(d["forge"]) or "-", "; ".join(d["claude"]) or "-"))
                shown += 1
        bad = [r for r in s["rows_known"] + s["rows_unread"] if not r["valid"]]
        if bad:
            out += ["", "Invalid sheets (%d): " % len(bad) + ", ".join("%s (%s)" % (r["name"], "; ".join(r["errors"])[:80]) for r in bad[:20])]
    return "\n".join(out) + "\n"


def summary_path(model):
    return os.path.join(cheatsheet.PILOT, model, "summary.json")


def main(argv=None):
    ap = argparse.ArgumentParser(description="The cheat-sheet pilot batch and its numbers.")
    ap.add_argument("--model", default="haiku", choices=sorted(cheatsheet.MODELS))
    ap.add_argument("--known", type=int, default=100)
    ap.add_argument("--unread", type=int, default=100)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--dry-run", action="store_true", help="build the requests and estimate tokens; no network")
    ap.add_argument("--report", action="store_true", help="only rewrite the markdown from the saved summaries")
    ap.add_argument("--out", default=REPORT)
    ap.add_argument("--poll", type=int, default=30)
    a = ap.parse_args(argv)
    if a.report:
        summaries = {}
        for m in cheatsheet.MODELS:
            if os.path.exists(summary_path(m)):
                with open(summary_path(m)) as f:
                    summaries[m] = json.load(f)
        with open(a.out, "w") as f:
            f.write(markdown(summaries))
        print("report ->", a.out)
        return 0
    cdb = builder.CardDB()
    con = db.connect()
    decks = wotcdecks.load(cdb, con)
    known = known_cards(cdb, decks, a.known, a.seed)
    unread, skipped = unread_cards(cdb, decks, a.unread, a.seed)
    cards = known + unread
    requests = [cheatsheet.request(cdb, c, a.model) for c, _ in cards]
    system_tokens = len(cheatsheet.system_prompt(cdb)) // 4
    user_tokens = sum(len(r["params"]["messages"][0]["content"]) for r in requests) // 4
    print("%s: %d known + %d unread cards (%d keyword-only skipped); system prompt ~%d tokens (cached), user ~%d tokens in all" % (
        a.model, len(known), len(unread), skipped, system_tokens, user_tokens))
    d = os.path.join(cheatsheet.PILOT, a.model)
    os.makedirs(d, exist_ok=True)
    if a.dry_run:
        with open(os.path.join(d, "requests.json"), "w") as f:
            json.dump({"cards": [c["name"] for c, _ in cards], "requests": requests}, f, indent=1, ensure_ascii=False)
        inp, outp, cached_p = cheatsheet.PRICES[cheatsheet.MODELS[a.model]]
        est = (system_tokens * inp * 1.25 + user_tokens * inp + len(cards) * system_tokens * cached_p + len(cards) * 700 * outp) / 1e6
        print("dry run: requests at %s; estimated cost about $%.3f (700 output tokens a card assumed)" % (os.path.join(d, "requests.json"), est))
        return 0
    designer.load_env(os.path.join(net.ROOT, ".env"))
    if not (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
        print("No API key: put ANTHROPIC_API_KEY=... in .env (never paste it here). Nothing was sent.")
        return 2
    import anthropic
    client = anthropic.Anthropic(max_retries=2)
    try:
        results = cheatsheet.run_batch(client, requests, poll=a.poll)
    except claude.ClaudeError as e:
        print("Batch failed:", e)
        return 1
    usage = collections.Counter()
    for c, _ in cards:
        rec = results.get(cheatsheet.sheet_key(c, a.model))
        if rec is not None:
            cheatsheet.save_pilot(c, a.model, rec)
            usage.update(rec.get("usage") or {})
    rows_known = measure(cdb, known, results, a.model, True)
    rows_unread = measure(cdb, unread, results, a.model, False)
    summary = {"model": cheatsheet.MODELS[a.model], "effort": cheatsheet.EFFORT, "date": datetime.date.today().isoformat(),
               "known": summarize(rows_known, True), "unread": summarize(rows_unread, False), "skipped": skipped,
               "usage": dict(usage), "cost": round(cheatsheet.cost_usd(dict(usage), cheatsheet.MODELS[a.model]), 4),
               "rows_known": rows_known, "rows_unread": rows_unread}
    with open(summary_path(a.model), "w") as f:
        json.dump(summary, f, indent=1, ensure_ascii=False)
    print("known: %s | unread: %s | cost $%.3f" % (json.dumps(summary["known"]), json.dumps(summary["unread"]), summary["cost"]))
    return main(["--report", "--out", a.out])


if __name__ == "__main__":
    sys.exit(main())
