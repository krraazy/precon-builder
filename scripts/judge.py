#!/usr/bin/env python3
"""Blind panel judge for Design mode (docs/superpowers/specs/2026-10-14-concepts-packages-design.md, sections F, H).

RETIRED 2026-10-15: unused, kept for reference. The user is the only judge of deck quality and tests decks on the
server; nothing in the build, the gate or any acceptance step runs this script or reads its results.

For each panel commander: build a Design-mode deck and a Precon Level-2 deck with the Claude designer, strip every
explanation, and ask a separate Claude call to score both 1-5 on function and synergy (the functional benchmark) and
five creative dimensions: identity, expression, experience, cohesion, distinctiveness. The judge sees the commander's
art (one image, the same for both decks) and the two lists, nothing else.

Held out by default (audit P3, docs/audits/2026-10-14-design-audit.md): the panel is drawn at random from popular
commanders that appear nowhere in the repo's code, tests, fixtures or docs and lead no precon in the card DB, so the
system is never judged on commanders it was developed or tuned on. The first held-out run's commanders are named in
docs/evals, so they're never drawn again. The first draw is frozen in data/judge/held-out-panel.json (even a run
without --yes freezes it); delete the file to draw again. With --baseline the panel is that summary's commanders.
Each pair is judged --samples times with the deck order swapped between samples; scores are averaged and the spread
reported. A commander counts as a creative win only if Design is better on average across the five creative
dimensions AND no worse than half a point on any of them; ties are not wins. Summaries are committed under
docs/evals/.

--compare A B --commander NAME judges two decklist files ("1 Sol Ring" or "1 Sol Ring (FIC) 359" lines) on the same
rubric: current vs revised Design mode, or either vs EDHREC's average deck.

    .venv/bin/python scripts/judge.py --yes [--samples 3] [--panel held-out|dev] [--only "<commander>"] [--baseline F]
    .venv/bin/python scripts/judge.py --yes --compare A.txt B.txt --commander "<commander>" [--samples 4]

Known bias: the judge is the same model family as the designer. The user's own ratings break ties.
"""
import argparse
import base64
import json
import os
import random
import re
import statistics
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pcb import builder, claude, db, designer, designmode, engine, net, roles  # noqa: E402

# The first two runs' panel. Every one of these was used during development (prompt examples, test fixtures,
# debugging, tuning decks), so it's kept only for comparison with those runs: --panel dev.
DEV_PANEL = ["Ygra, Eater of All", "Anowon, the Ruin Thief", "Krenko, Mob Boss", "Kenrith, the Returned King",
             "Gyome, Master Chef", "Tifa Lockhart", "Hashaton, Scarab's Fist", "The Wise Mothman"]
DIMS = ["function", "synergy", "identity", "expression", "experience", "cohesion", "distinctiveness"]
CREATIVE = ["identity", "expression", "experience", "cohesion", "distinctiveness"]
# Earlier seeds' panels are seen: "held-out 2026-10-14" (the first run) and "judge-v2 2026-10-14" (its results led to
# the bodies floor, docs/superpowers/specs/2026-10-15-bodies-floor-proposal.md).
PANEL_SEED = "judge-v2 2026-10-15"
PANEL_MIN_BODIES = 3  # commanders whose text needs many creatures are 11% of the pool: a random 8 often holds none
MAX_RANK = 2500  # popular enough to have real EDHREC data
EST_PER_COMMANDER = 1.8
OUT_DIR = os.path.join(net.DATA, "judge")
EVAL_DIR = os.path.join(net.ROOT, "docs", "evals")
CACHE_DIR = os.path.join(net.CACHE, "judge")
PANEL_FILE = os.path.join(OUT_DIR, "held-out-panel.json")
REPO_SOURCES = ("pcb", "tests", "docs", "scripts", "web", "README.md", "CLAUDE.md")
LINE_RX = re.compile(r"^\s*(\d+)\s+(.+?)(?:\s+\([A-Za-z0-9]+\)\s+\S+)?\s*$")

SYSTEM = """You judge two Commander decklists built for the same commander at the same power level (Bracket 2). \
You see the commander's art when it's available, and the two lists; nothing else. Score each deck 1-5 on: function \
(mana, curve, interaction, card flow: can it execute its plan and win), synergy (cards work with the commander and \
with each other), identity (the deck is clearly about THIS commander; its concept is clear and specific to it), \
expression (the cards mechanically express the commander's fantasy in how the deck plays, not only in names), \
experience (the play experience: meaningful decisions, memorable signature interactions, flexibility, satisfying \
games), cohesion (one plan and one theme across the whole deck; few cards that feel random), distinctiveness \
(meaningful choices a player wouldn't find alone that still do something, including fit with the art and atmosphere \
where relevant). Judge the whole deck, not the share of on-theme cards: a card off the theme belongs when it makes \
the deck play better. Be strict and use the whole scale."""

SCHEMA = {"type": "object", "properties": {"decks": {"type": "array", "items": {"type": "object", "properties": dict(
    {"deck": {"type": "string", "enum": ["1", "2"]}, "notes": {"type": "string"}},
    **{d: {"type": "integer"} for d in DIMS}), "required": ["deck"] + DIMS + ["notes"],
    "additionalProperties": False}}},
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


def needs_bodies(cdb, name):
    """engine.needs_bodies from the card's own text (no EDHREC fetch): does Design mode give it a bodies floor?"""
    card = cdb.by_name[name.lower()]
    tribes = builder.text_tribes(cdb, (card["oracle_text"] or "").replace(card["name"], ""))
    return bool(engine.needs_bodies({"card": card, "mechanics": ["tribal:" + t for t in tribes]}))


def held_out_panel(cdb, n=8, seed=PANEL_SEED, min_bodies=PANEL_MIN_BODIES):
    """n commanders never used in development: not named anywhere in the repo, not leading any precon, not on the
    dev panel. Drawn at random (repeatable seed), the first min_bodies from commanders whose text needs many
    creatures (needs_bodies), at most two per color count while the other counts still have candidates, then topped
    up from the rest: the more the repo names, the fewer multicolor ones are left. Returns (names, notes)."""
    text, precon = repo_text(), precon_commanders(db.connect())
    pool = sorted(c["name"] for c in cdb.by_id.values()
                  if c["can_be_commander"] and c["legal_commander"] and (c["edhrec_rank"] or 99999) <= MAX_RANK)
    clean = [nm for nm in pool if nm not in precon and nm not in DEV_PANEL and nm.lower() not in text
             and nm.split(",")[0].lower() not in text]
    random.Random(seed).shuffle(clean)
    hungry = [nm for nm in clean if needs_bodies(cdb, nm)] if min_bodies else []
    picks, per_count = [], {}
    for names, limit in ((hungry, min_bodies), (clean, n)):
        for nm in names:
            if len(picks) >= limit:
                break
            k = len(cdb.by_name[nm.lower()]["color_identity"] or "")
            if nm not in picks and per_count.get(k, 0) < 2:
                picks.append(nm)
                per_count[k] = per_count.get(k, 0) + 1
    picks += [nm for nm in clean if nm not in picks][:n - len(picks)]
    return picks, {"seed": seed, "max_edhrec_rank": MAX_RANK, "candidates": len(pool),
                   "excluded": len(pool) - len(clean), "sources": list(REPO_SOURCES), "min_bodies": min_bodies,
                   "bodies": sum(1 for nm in picks if needs_bodies(cdb, nm))}


def frozen_panel(cdb, path=PANEL_FILE, seed=PANEL_SEED):
    """The held-out panel, drawn once and then reused, so the before and after runs judge the same commanders even
    after new docs name them (a fresh draw would exclude them). Delete the file to draw again."""
    try:
        with open(path) as f:
            saved = json.load(f)
        if saved.get("seed") == seed:
            return saved["panel"], dict(saved["notes"], frozen=path)
    except (OSError, ValueError, KeyError):
        pass
    panel, notes = held_out_panel(cdb, seed=seed)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump({"seed": seed, "panel": panel, "notes": notes}, f, indent=2)
    return panel, dict(notes, frozen=path)


def choose_panel(cdb, a, base=None):
    """(label, names, notes). With --baseline the panel is that summary's commanders: the after-run must judge the
    same commanders as the run it's checked against, even if the freeze file is gone."""
    if base:
        if base.get("rubric") != CREATIVE:
            raise SystemExit("%s isn't a judge v2 summary (another rubric), so it can't be a baseline." % a.baseline)
        if base.get("samples") not in (None, a.samples):
            raise SystemExit("--samples %d doesn't match the baseline's %d, so the runs can't be compared."
                             % (a.samples, base["samples"]))
        names = [r["commander"] for r in base["rows"]]
        if a.only and sorted(a.only) != sorted(names):
            raise SystemExit("--only doesn't match the baseline's commanders: " + ", ".join(names))
        return base.get("panel", "held-out"), names, dict(base.get("panel_notes") or {}, baseline=a.baseline)
    if a.only:
        return "custom", a.only, {}
    if a.panel == "dev":
        return "dev", DEV_PANEL, {}
    names, notes = frozen_panel(cdb)
    return "held-out", names, notes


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


def read_decklist(cdb, path, commander_names):
    """[{name, qty, card}] from a "1 Sol Ring" or "1 Sol Ring (FIC) 359" file. Comment (#) and blank lines are
    skipped and the commander's own lines dropped. Unknown names raise ValueError listing them."""
    skip = {n.lower() for n in commander_names}
    entries, unknown = [], []
    with open(path) as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            m = LINE_RX.match(line)
            card = designer._lookup(cdb, m.group(2)) if m else None
            if card is None:
                unknown.append(m.group(2) if m else line)
            elif card["name"].lower() not in skip:
                entries.append({"name": card["name"], "qty": int(m.group(1)), "card": card})
    if unknown:
        raise ValueError("%s: unknown card lines: %s" % (path, "; ".join(unknown[:10])))
    return entries


def blind_texts(texts, seed, sample=0):
    """(prompt body, {"1": side, "2": side}) for two named decklists. The order is random per seed and flips on odd
    samples."""
    order = sorted(texts)
    random.Random(seed).shuffle(order)
    if sample % 2:
        order.reverse()
    body = "\n\n".join("# Deck %d\n%s" % (i + 1, texts[k]) for i, k in enumerate(order))
    return body, {str(i + 1): k for i, k in enumerate(order)}


def blind_pair(design_text, precon_text, seed, sample=0):
    return blind_texts({"design": design_text, "precon": precon_text}, seed, sample)


def content_for(body, sample, art=None):
    """The judge's user content: the commander's art (if any), then the sample number and both lists. The sample
    number keeps samples 0 and 2 (same order, same body) apart in the cache."""
    note = "The image above is the commander's art." if art else "The commander's art isn't available."
    blocks = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                           "data": base64.b64encode(art).decode()}}] if art else []
    return blocks + [{"type": "text", "text": "# Sample %d\n%s\n\n%s" % (sample + 1, note, body)}]


def unblind(result, key):
    out = {}
    for d in result.get("decks") or []:
        if d.get("deck") in key:
            out[key[d["deck"]]] = dict({k: d[k] for k in DIMS}, notes=d.get("notes", ""))
    return out


def judge_pair(texts, seed, samples=3, art=None, client=None, cache_dir=CACHE_DIR):
    """Blind-judge two decklists `samples` times, the order flipping between samples. Returns (samples, cost)."""
    out, spent = [], 0.0
    for s in range(samples):
        body, key = blind_texts(texts, seed, s)
        call = claude.call(SYSTEM, SCHEMA, content_for(body, s, art), cache_dir, client)
        spent += 0.0 if call["cached"] else call["cost_usd"]
        out.append(unblind(call["result"], key))
    return out, spent


def average(samples, sides=("design", "precon")):
    """Mean score per side and dimension across samples, and the spread (population stdev) of first-minus-second
    side per dimension. Samples missing a side are skipped."""
    a, b = sides
    ok = [s for s in samples if a in s and b in s]
    means = {side: {d: round(statistics.mean(s[side][d] for s in ok), 2) for d in DIMS} for side in sides}
    spread = {d: round(statistics.pstdev([s[a][d] - s[b][d] for s in ok]), 2) if len(ok) > 1 else 0.0 for d in DIMS}
    return means, spread


def creative_win(a, b):
    diffs = [a[d] - b[d] for d in CREATIVE]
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


def against_baseline(v, base, names):
    """The spec's no-regression check against an earlier summary on the same panel and rubric: the function gap may
    drop by at most 0.25 and the creative wins by at most 1. names are the commanders this run scored; a run that
    scored a different set (a skipped commander, the API cap) isn't comparable, so it is never ok."""
    bv = base["verdict"]
    drop = round(bv["function_gap"] - v["function_gap"], 2)
    fewer = bv["creative_wins"] - v["creative_wins"]
    same = sorted(names) == sorted(r["commander"] for r in base["rows"]) and v["commanders"] == bv["commanders"]
    return {"function_drop": drop, "fewer_wins": fewer, "same_panel": same, "ok": same and drop <= 0.25 and fewer <= 1}


def precon_deck(cdb, model, name):
    res = builder.build(cdb, model, name, bracket=2, max_price=25.0, creativity=2)
    out = designer.design(cdb, dict(res, max_price=25.0), "")
    return res["info"], out["deck"], 0.0 if out["cached"] else out["cost_usd"]


def _sha():
    """HEAD's short sha, plus "+dirty" when pcb/ or web/ has uncommitted changes. Read when a run starts."""
    sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                         cwd=net.ROOT).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--", "pcb", "web"], capture_output=True, text=True,
                           cwd=net.ROOT).stdout.strip()
    return sha + ("+dirty" if dirty else "")


def _ready():
    designer.load_env(os.path.join(net.ROOT, ".env"))
    ok, why = designer.available()
    if not ok:
        raise SystemExit(why)


def compare(cdb, a):
    """--compare A B --commander NAME: blind-judge two decklist files on the same rubric."""
    code = _sha()
    if not a.commander:
        raise SystemExit("--compare needs --commander")
    cmd = designer._lookup(cdb, a.commander)
    if cmd is None:
        raise SystemExit("Unknown commander: %s" % a.commander)
    info = {"names": [cmd["name"]], "card": cmd}
    try:
        decks = {side: read_decklist(cdb, path, info["names"]) for side, path in zip(("a", "b"), a.compare)}
    except (OSError, ValueError) as e:
        raise SystemExit(str(e))
    texts = {side: decklist(info, deck) for side, deck in decks.items()}
    for side, path in zip(("a", "b"), a.compare):
        print("Deck %s: %s (%d cards)" % (side, path, sum(e["qty"] for e in decks[side])))
    n = a.samples + a.samples % 2  # an even count, so each deck is shown first equally often
    print("About %d Opus calls (%d samples: an even number, so each deck is shown first equally often)." % (n, n))
    if not a.yes:
        raise SystemExit("Re-run with --yes to run it.")
    _ready()
    samples, spent = judge_pair(texts, cmd["name"], n, designmode._art(info, net.cached_image))
    means, spread = average(samples, ("a", "b"))
    result = {"commander": cmd["name"], "a": a.compare[0], "b": a.compare[1], "samples": n,
              "scores": means, "spread": spread, "a_creative_win": creative_win(means["a"], means["b"]),
              "b_creative_win": creative_win(means["b"], means["a"]),
              "function_diff": round(means["a"]["function"] - means["b"]["function"], 2), "rows": samples,
              "code": code, "spent_usd": round(spent, 2)}
    for side in ("a", "b"):
        print("   %s       " % side + " ".join("%s %.2f" % (d, means[side][d]) for d in DIMS))
    print("   spread  " + " ".join("%s %.2f" % (d, spread[d]) for d in DIMS))
    print("Creative win: %s. Function a minus b: %+.2f." % (
        "a" if result["a_creative_win"] else "b" if result["b_creative_win"] else "neither", result["function_diff"]))
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, "compare-%s.json" % time.strftime("%Y%m%d-%H%M%S"))
    with open(path, "w") as f:
        json.dump(result, f, indent=2)
    print("Saved " + path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--yes", action="store_true", help="actually run it")
    ap.add_argument("--samples", type=int, default=3)
    ap.add_argument("--panel", choices=["held-out", "dev"], default="held-out")
    ap.add_argument("--max-usd", type=float, default=15.0, help="API backend only")
    ap.add_argument("--only", action="append", help="judge just this commander (repeatable)")
    ap.add_argument("--baseline", help="an earlier docs/evals summary to check for regressions against")
    ap.add_argument("--compare", nargs=2, metavar=("DECK_A", "DECK_B"), help="judge two decklist files instead")
    ap.add_argument("--commander", help="the commander both --compare decks are for")
    a = ap.parse_args()
    code = _sha()
    cdb, model = builder.CardDB(), builder.load_model()
    if a.compare:
        return compare(cdb, a)
    base = None
    if a.baseline:
        with open(a.baseline) as f:
            base = json.load(f)
    label, panel, notes = choose_panel(cdb, a, base)
    print("Panel (%s): %s" % (label, ", ".join(panel)))
    if claude.backend() == "subscription":
        print("On your Claude plan: about %d to %d Opus calls (a Design reopen adds one; a cached Precon designer "
              "call saves one); counts toward its usage limits." % (len(panel) * (4 + a.samples),
                                                                    len(panel) * (5 + a.samples)))
    else:
        print("Estimated $%.0f (cap $%.0f)." % (EST_PER_COMMANDER * len(panel), a.max_usd))
    if not a.yes:
        raise SystemExit("Re-run with --yes to run it.")
    _ready()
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
        samples, cost = judge_pair({"design": dtext, "precon": ptext}, name, a.samples,
                                   designmode._art(st["info"], net.cached_image))
        spent += cost
        means, spread = average(samples)
        row = {"commander": name, "scores": means, "spread": spread, "samples": samples,
               "decklists": {"design": dtext, "precon": ptext}}
        rows.append(row)
        print("   design  " + " ".join("%s %.2f" % (d, means["design"][d]) for d in DIMS))
        print("   precon  " + " ".join("%s %.2f" % (d, means["precon"][d]) for d in DIMS))
        print("   spread  " + " ".join("%s %.2f" % (d, spread[d]) for d in DIMS))
    v = verdict(rows)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    summary = {"code": code, "panel": label, "panel_notes": notes, "samples": a.samples, "rubric": CREATIVE,
               "verdict": v, "rows": [{k: r[k] for k in ("commander", "scores", "spread")} for r in rows]}
    if base:
        summary["against_baseline"] = against_baseline(v, base, [r["commander"] for r in rows])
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
    if base:
        b = summary["against_baseline"]
        print("Against the baseline: function gap dropped %+.2f, %d fewer creative wins: %s"
              % (b["function_drop"], b["fewer_wins"],
                 "OK" if b["ok"] else "NOT COMPARABLE (the panel differs)" if not b["same_panel"] else "REGRESSION"))


if __name__ == "__main__":
    main()
