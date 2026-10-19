"""Per-deck review files for the player, who is the only judge of deck quality (2026-10-15). Plain code, no AI.

render()  the review as Markdown: the brief on top, counts next to WotC's ranges, the rule checks, then the decklist
          grouped as lands, ramp, draw, removal, wipes, theme, twist, big moments and flavor anchors.
write()   data/user/reviews/<date>-<commander>-<id>.md, rewritten on every save, plus <...>-feedback.md next to it: a
          blank form for the player's notes (date, commander, what's wrong, "WotC would never" cards, missing cards).
          The form is written once and never overwritten, and no code reads it: patterns across the notes are
          looked for only when the player asks.
"""
import os
import re
import time

from . import builder, creative, designbrief, engine, net, revisions, rules, salt, web

ROOT = os.path.join(net.DATA, "user", "reviews")
GROUPS = ["Lands", "Ramp", "Card draw", "Removal", "Board wipes", "Theme", "Twist", "Big moments", "Flavor anchors"]
_BY_KIND = {"lands": "Lands", "ramp": "Ramp", "draw": "Card draw", "removal": "Removal", "wipe": "Board wipes"}
_BY_LABEL = {"twist": "Twist", "big moment": "Big moments", "flavor anchor": "Flavor anchors"}
WHY_CHARS = 160
CLAIM_LABELS = {"card-data": "on the card", "model-recall": "from memory, unverified",
                "interpretation": "interpretation", "player": "yours"}


def _num(v):
    return ("%d" % v) if float(v).is_integer() else ("%s" % v)


def group(cdb, e):
    """The decklist group of a deck entry: the design brief's picks first, then the card's counted role."""
    if e.get("pet") and e.get("label") in _BY_LABEL:
        return _BY_LABEL[e["label"]]
    return _BY_KIND.get(rules.kind(cdb, e), "Theme")


def _mode(state):
    if state.get("mode") == "design":
        return "Design mode"
    level = state.get("creativity") or 0
    return "Precon mode · Level %d (%s)" % (level, creative.LEVELS.get(level, ("?",))[0])


def _brief(state):
    dm = state.get("design_mode") or {}
    if state.get("mode") == "design":
        b = dm.get("design_brief")
        if not b:
            return ["This build has no design brief (built before 2026-10-15)."]
        out = ["Design brief%s:" % (" (edited by you)" if dm.get("brief_edited") else "")]
        out.append("- Main plan: " + (b["main_plan"] or "-"))
        if b["twists"]:
            out += ["- Twist: %s%s%s" % (t["how"], " Story: " + t["story"]["claim"] if t["story"]["claim"] else "",
                                          " Cards: %s." % ", ".join(t["cards"]) if t["cards"] else "")
                    for t in b["twists"]]
        else:
            out.append("- Twist: none; the main plan is the only way to win.")
        out += ["- Big moment: %s — %s" % (m["card"], m["why"] or "-") for m in b["big_moments"]]
        out += ["- Flavor anchor: %s — %s (%s)" % (a["card"], a["lore"]["claim"] or "-",
                                                    CLAIM_LABELS.get(a["lore"]["label"], a["lore"]["label"]))
                for a in b["anchors"]]
        out += ["- Not in the deck: %s (%s): %s" % (r["card"], r["label"], r["why"]) for r in dm.get("brief_refused") or []]
        return out
    out = ["Precon mode has no design brief."]
    s = (state.get("engine") or {}).get("summary") or {}
    if any(s.values()):
        out.append("- Engine (read from the rules text): %s → %s → %s" % (s.get("trigger") or "?",
                                                                       s.get("scaling") or "?",
                                                                       s.get("payoff") or "?"))
    if state.get("theme"):
        out.append("- Theme: " + state["theme"])
    concept = (state.get("design") or {}).get("concept") or {}
    if concept.get("pitch"):
        out.append("- Claude designer's pitch: " + concept["pitch"])
    return out


def render(cdb, model, state, ident=None, date=None):
    info, deck, bracket = state["info"], state["deck"], state["bracket"]
    lines = ["# %s" % revisions.deck_name(state),
             "Commander: %s" % " + ".join(info["names"]),
             "%s · bracket %d (%s)%s · %s" % (_mode(state), bracket, builder.BRACKET_NAMES[bracket],
                                              " · id " + ident if ident else "", date or time.strftime("%Y-%m-%d")),
             "", "## Brief"]
    lines += _brief(state)
    tuned = state.get("tuned")
    prof = rules.state_profile(state)
    if tuned:
        lines.append("- Tuned to bracket %d: %s. Target ranges: %s." % (tuned["bracket"], prof["label"], prof["source"]))
    trig = engine.trigger_summary(info, deck)
    if trig:
        lines.append("- " + trig["line"] + ".")
    w = web.summary(cdb, deck, info)
    lines.append("- " + w["line"] + ".")
    lines.append("- " + w["balance_line"] + ".")
    if salt.line(deck):
        lines.append("- " + salt.line(deck) + ".")

    lines += ["", "## Counts next to %s" % ("the tuned target" if prof else "WotC's range"),
              "Lands by slot, the rest by each card's primary role: the way WotC's ranges were measured "
              "(modern precons, 25th-75th percentile)%s." % (
                  "; the role rows and avg mana value use the tuned target (%s), creatures and the web WotC's"
                  % prof["source"] if prof else ""), "",
              "| | This deck | %s | %s | |" % (("Target", "Middle") if prof else ("WotC p25–p75", "WotC median")),
              "|---|---|---|---|---|"]
    have = rules.counts(cdb, deck)
    for role, (lo, hi, med) in rules.ranges(model, prof).items():
        v = have[role]
        lines.append("| %s | %d | %d–%d | %s | %s |" % (rules.LABELS[role], v, lo, hi, med,
                                                        "ok" if lo <= v <= hi else "low" if v < lo else "high"))
    rep = builder.validate(cdb, model, info, state["skel"], deck, bracket, prof)
    for row in rep["comparison"]:
        if row["metric"] in ("Creatures", "Avg mana value"):
            lines.append("| %s | %s | %s–%s | %s | %s |" % (row["metric"], _num(row["value"]),
                                                            _num(row["precon_range"][0]),
                                                            _num(row["precon_range"][1]),
                                                            _num(row["precon_median"]), row["flag"]))
    ref = (web.reference().get("metrics") or {})
    if w["range"]:
        lo, hi = w["range"]
        lines.append("| Cards linked to 2+ others | %d%% | %d–%d%% | %d%% | %s |" % (
            round(100 * w["connected_share"]), round(100 * lo), round(100 * hi),
            round(100 * ref["connected_share"]["median"]), w["flag"]))
    if ref.get("packages"):
        n = len(w["packages"])
        p = ref["packages"]
        lines.append("| Packages | %d | %s–%s | %s | %s |" % (n, _num(p["p25"]), _num(p["p75"]), _num(p["median"]),
                                                          "ok" if p["p25"] <= n <= p["p75"] else
                                                          "low" if n < p["p25"] else "high"))
    ratios = web.reference().get("ratios") or {}
    for pk in w["packages"]:
        have = "%d for %d (%s)" % (pk["producers"], pk["consumers"], _num(pk["ratio"]))
        if pk["balance"] is None:
            n = (ratios.get(pk["resource"]) or {}).get("n", 0)
            lines.append("| Enablers per payoff: %s | %s | WotC built it %d time%s: no range | | |" % (
                pk["label"], have, n, "" if n == 1 else "s"))
        else:
            lo, hi = pk["ratio_range"]
            lines.append("| Enablers per payoff: %s | %s | %s–%s | %s | %s |" % (
                pk["label"], have, _num(lo), _num(hi), _num(ratios[pk["resource"]]["median"]),
                {"ok": "ok", "low": "low (short of enablers)", "high": "high (short of payoffs)"}[pk["balance"]]))
    floor = rules.body_floor(cdb, info)
    if floor:
        n = rules.bodies(deck)
        lines.append("| Bodies | %d | floor %d | | %s |" % (n, floor["n"], "ok" if n >= floor["n"] else
                                                              "low (a warning: WotC ran %d)" % floor["wotc"]
                                                              if floor["warn_only"] else "low"))

    lines += ["", "## Rule checks"]
    warnings = rules.check(cdb, model, info, deck, bracket, state.get("combos"), prof)
    lines += ["- ⚠ " + w["detail"] for w in warnings] or ["All rule checks pass."]
    fixed = (state.get("rules") or {}).get("fixed") or []
    if fixed:
        lines.append("")
        lines.append("Fixed by rule during the build:")
        lines += ["- %s: %s%s%s" % (f["detail"], f["cut"] or "", " → " if f["cut"] and f["add"] else "",
                                    f["add"] or "") for f in fixed]

    if tuned:
        lines += ["", "## Tuning", "Ordered swaps from the deck as built (mana, then card draw and interaction, then the "
                  "engine, then Game Changers), then the counts:"]
        lines += ["- Stage %d (%s): %s%s%s — %s" % (s["stage"], s["stage_name"], s["cut"] or "", " → " if s["cut"] and
                                                    s["add"] else "", s["add"] or "", s["why"]) for s in tuned["swaps"]]
    lines += ["", "## Decklist", "Commander: " + " + ".join(info["names"])]
    by_group = {g: [] for g in GROUPS}
    for e in sorted(deck, key=lambda e: (e["card"].get("cmc") or 0, e["name"])):
        by_group[group(cdb, e)].append(e)
    for g in GROUPS:
        cards = by_group[g]
        lines += ["", "### %s (%d)" % (g, sum(e["qty"] for e in cards))]
        if not cards:
            lines.append("none")
        for e in cards:
            notes = [x for x in ("your pet card" if e.get("pet") and e.get("label") == "pet card" else "",
                                 "rule fix" if e.get("rule_fix") else "") if x]
            why = " ".join((e.get("why") or "").split())
            why = why[:WHY_CHARS] + ("…" if len(why) > WHY_CHARS else "")
            tail = " — ".join(x for x in ("(%s)" % ", ".join(notes) if notes else "", why) if x)
            lines.append("- %d %s%s" % (e["qty"], e["name"], " — " + tail if tail else ""))
    return "\n".join(lines) + "\n"


# WotC's expected shortest satisfying game per bracket (Commander Brackets update, 2025-10-21)
GAME_TURNS = {1: 9, 2: 8, 3: 6, 4: 4, 5: 1}


def _feedback(state, review_name, date):
    turns = GAME_TURNS.get(state.get("bracket") or 2, 8)
    return "\n".join([
        "# Feedback: %s" % revisions.deck_name(state),
        "Date: %s" % date,
        "Commander: %s" % " + ".join(state["info"]["names"]),
        "Review: %s (%s)" % (review_name, _mode(state)),
        "",
        "Your notes on this deck. No code reads this file; Claude looks across these notes only when you ask.",
        "", "## What's wrong", "", "",
        "## “WotC would never” cards", "", "",
        "## Missing cards", "", "",
        "## Playtest log",
        "One row per game. WotC expects a bracket %d game to last at least %d turns%s; the turn it ended is the best "
        "test of the bracket." % (state.get("bracket") or 2, turns,
                                   "" if turns > 1 else " (cEDH: any turn)"),
        "", "| Date | Pod (brackets) | Turn it ended | How it ended (who won, with what) | Interactions that fired | "
            "Fun (1-5) | Notes |",
        "|---|---|---|---|---|---|---|", "| | | | | | | |", "",
        "## Anything else", "", ""])


def slug(state):
    return re.sub(r"[^a-z0-9]+", "-", " ".join(state["info"]["names"]).lower()).strip("-")[:60] or "deck"


def find(root, ident):
    """The review and feedback paths already written for this id (any date), or None."""
    tail = "-%s.md" % re.sub(r"[^A-Za-z0-9]+", "", ident or "deck")
    hits = sorted(n for n in (os.listdir(root) if os.path.isdir(root) else []) if n.endswith(tail))
    if not hits:
        return None
    base = os.path.join(root, hits[-1][:-3])
    return {"review": base + ".md", "feedback": base + "-feedback.md"}


def write(cdb, model, state, ident, root=None, date=None):
    """Write the review (always) and the feedback form (only if it isn't there yet). Returns both paths. A revision
    saved again on a later day (the designer pass re-saves the original) keeps its first files, so notes never split."""
    root = root or ROOT
    date = date or time.strftime("%Y-%m-%d")
    os.makedirs(root, exist_ok=True)
    base = os.path.join(root, "%s-%s-%s" % (date, slug(state), re.sub(r"[^A-Za-z0-9]+", "", ident or "deck")))
    paths = find(root, ident) or {"review": base + ".md", "feedback": base + "-feedback.md"}  # same id, same files
    with open(paths["review"], "w") as f:
        f.write(render(cdb, model, state, ident, date))
    if not os.path.exists(paths["feedback"]):
        with open(paths["feedback"], "w") as f:
            f.write(_feedback(state, os.path.basename(paths["review"]), date))
    return paths
