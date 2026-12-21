"""An audit as the web page draws it (web/audit.js): plain words, every number with its cards, its spread over the mana
values and the primer's mana value target. Nothing is counted here; measure.py did that."""
import dataclasses

from .. import odds, roles
from . import fixes, measure, primer, signoff
from .names import fold
from .report import ASK, NO_MV_TARGET, SAID, SAID_CURVE

NO_TARGET = "No mana value target in the primer."
CATEGORIES = [  # key, title, what it's for, the main number, its subcategories in order
    ("ramp", "Ramp", "Gets your commander and your big turns out early.", "ramp",
     ["ramp_early", "ramp_scaling", "two_mana_rocks", "ramp_explosive"]),
    ("cards", "Card advantage", "Keeps your hand full after the first few turns.", "card_advantage",
     ["ca_engine", "ca_independent", "ca_rebuild"]),
    ("targeted", "Removal", "Answers the one card that would beat you.", "targeted",
     ["targeted_instant", "targeted_artench", "targeted_land", "targeted_graveyard", "targeted_catchall"]),
    ("mass", "Table-wide effects", "Starts the game over when someone gets too far ahead.", "mass",
     ["resets", "creature_wipes"]),
    ("plan", "The plan", "What your deck is trying to do, and how it wins.", "plan",
     ["protection", "recursion", "mana_sinks", "finishers", "closers", "closers_team", "two_job"]),
    ("lands", "Lands", "Lets you cast your cards on time.", "lands",
     ["taplands", "colorless_lands", "color_sources", "real_lands_for_mdfcs"]),
]
ZONES = {  # the part of the spread a mana value target covers: (from, to, the number that measures it)
    "ramp": [(1, 2, "ramp_early"), (3, 6, "ramp_scaling")],
    "card_advantage": [(1, 3, "ca_cheap"), (4, 6, "ca_big")],
    "targeted": [(1, 2, "targeted_cheap")],
    "resets": [(1, 4, "resets_cheap")],
    "protection": [(1, 3, "protection_cheap")],
}
JOBS = {  # what a card can count as, in the words the player answers to
    "ramp_early": "Fast ramp", "ramp_scaling": "Scaling ramp", "ramp_explosive": "Burst ramp",
    "ca_engine": "Card advantage from your engine", "ca_independent": "Card advantage that works on its own",
    "ca_rebuild": "Card advantage that rebuilds after a wipe", "targeted": "Removal",
    "targeted_artench": "Answers artifacts and enchantments", "targeted_land": "Answers lands",
    "targeted_graveyard": "Answers graveyards", "mass": "Table-wide effect", "reset": "Full reset",
    "creature_wipe": "Creature wipe", "protection": "Protection", "recursion": "Recursion",
    "mana_sink": "Use for extra mana", "finisher": "Wins the game", "closer": "Way to close the game",
    "closer_team": "Closes with your whole team", "proactive": "Early play", "tutor": "Tutor",
    "extra_turn": "Extra turn", "land_denial": "Denies everyone's lands", "plan": "Part of the plan",
}
WINS = {  # how the deck wins (primer A2), as the settings name it
    "P1": "an engine or a theme", "P2": "fast attackers or burn", "P3": "big mana and big spells",
    "P4": "lots of instants and sorceries", "P5": "control or mill", "P6": "one big attacker", "P7": "a combo",
}
ROLE = {"accelerator": "Your commander speeds the deck up", "payoff": "Your commander is the finisher",
        "core_engine": "The deck needs your commander in play"}
TESTS = [  # the primer's stress tests (B10): key, the question to play through, the numbers that help answer it
    ("stress_1", "Can you race with evasion, stall, or reset only their side?", ["closers_team", "mass", "resets"]),
    ("stress_2", "Can you rebuild in one or two turns, from recursion or from draw that needs no board?",
     ["ca_rebuild", "recursion", "ca_independent"]),
    ("stress_3", "Each recast costs two more. Does the rest of the deck still work and win?",
     ["ramp", "ca_independent", "finishers"]),
    ("stress_4", "On turns 10 to 15, do the cards you draw off the top still do something?",
     ["mana_sinks", "real_lands_for_mdfcs"]),
    ("stress_5", "Recursion can't fetch it. Do about seven cards do the same job?", ["ca_engine", "closers"]),
    ("goldfish_t7", "Play to the end of turn 7 with realistic combat. Could you win now, or with the right draw next turn?",
     ["proactive", "ramp_early", "closers"]),
]
COMPARE = ["game_changers", "fast_mana", "two_card_combos", "extra_turns", "land_denial", "tutors", "ramp_explosive"]
GROUP = {"accepted": "kept", "watch": "look", "intentional": "look"}


def _number(m):
    if m.value is None:
        return "not checked" if m.status == "NOT MEASURED" else "any"
    return "%g%s" % (m.value, m.target.unit)


def _said(m):
    return SAID_CURVE.get(m.key, SAID).get(m.status, SAID[m.status])


def _zones(key, metrics):
    spans = [(1, 3, "setup_cheap")] if key.startswith("bucket:") else ZONES.get(key, [])
    out = []
    for lo, hi, by in spans:
        m = metrics.get(by)
        if not m or key.startswith("bucket:") and not _is_setup(key, metrics):
            continue
        aim = primer.aim(m.target)
        out.append({"key": by, "from": lo, "to": hi, "span": "%d to %d mana" % (lo, hi) if hi < 6 else "%d mana or more" % lo,
                    "have": _number(m), "aim": aim, "status": m.status if aim != "no target" else "NONE",
                    "said": _said(m) if aim != "no target" else "",
                    "label": m.label})
    return out


def _is_setup(key, metrics):
    """Does the target for cheap setup cards cover this archetype part?"""
    return bool(metrics[key].target.mv)


def _why(target):
    """Where a target comes from, one plain sentence each."""
    out = []
    for w in target.why:
        kind, _, what = w.rpartition(" ")
        if kind == "Primer":
            continue
        out.append("The deck wins with %s" % WINS[what] if kind == "profile" else "Bracket %s" % what[1:] if kind == "bracket"
                   else ROLE[what] if kind == "commander role" else w[0].upper() + w[1:])
    if target.floor is not None:
        out.append("Never below %g%s" % (target.floor, target.unit))
    return out


def _row(m, metrics):
    aim = primer.aim(m.target)
    value, said = _number(m), _said(m) if aim != "no target" or m.status != "ON" else ""
    if m.key == "two_mv_peak":
        value, aim = "yes" if m.status == "ON" else "no", "yes"
        said = "on target" if m.status == "ON" else "not yet"
    spells = m.group not in ("limits", "curve", "lands") and m.key != "two_job"
    return {"key": m.key, "label": m.label, "value": value, "aim": aim, "status": m.status, "said": said,
            "gap": round(fixes.gaps([m]).get(m.key, 0), 2), "why": _why(m.target),
            "by_mv": [m.by_mv.get(i, 0) for i in range(1, 7)] if spells else [],
            "mv_target": (m.target.mv + "." if m.target.mv else NO_TARGET) if spells else "",
            "zones": _zones(m.key, metrics), "odds": m.odds or "", "note": m.note, "ask": m.depends_on,
            "cards": [{"name": n, "why": why} for n, why in m.cards]}


def lines(audit, keys):
    """A few of the audit's lines in short, for a screen beside the audit (Game Logs pairs them with what the logs show)."""
    out = []
    for m in audit.metrics:
        if m.key in keys and m.value is not None and primer.aim(m.target) != "no target":
            out.append({"key": m.key, "label": m.label, "value": _number(m), "aim": primer.aim(m.target), "said": _said(m)})
    return sorted(out, key=lambda r: list(keys).index(r["key"]))


def _cards(audit):
    labels, named = dict(JOBS), dict(JOBS)  # named: every archetype's jobs too, for answers given in another deck
    for mod in primer.modules():
        jobs = {"bucket:" + k: b["label"] for k, b in primer.load_module(mod)["buckets"].items()}
        named.update(jobs)
        labels.update(jobs if mod == audit.dials.module else {})
    from .measure import card_mv
    out = {}
    for c, qty, written in [(c, 1, c["name"]) for c in audit.deck.commanders] + \
            [(e.card, e.qty, e.written) for e in audit.deck.entries]:
        own = {fold(p) for p in c["name"].split(" // ")} | {fold(c["name"])}
        out[c["name"]] = {
            "name": c["name"], "qty": qty + (out.get(c["name"]) or {"qty": 0})["qty"], "mv": card_mv(c),
            "cost": c.get("mana_cost") or "", "image": c.get("image"), "artist": c.get("artist"),
            "text": c.get("oracle_text") or "",
            "type": roles.primary_type(c) if "Land" not in c["type_line"].split("//")[0] else "Land",
            "type_line": c["type_line"], "price": c.get("price_usd"),
            "pt": "%s/%s" % (c["power"], c["toughness"]) if c.get("power") not in (None, "") else None,
            "written": written if fold(written) not in own and "/" not in written else "",
            "jobs": [{"key": k, "label": labels[k], "why": t.why, "sure": t.confidence != "uncertain"}
                     for k, t in audit.tagged[c["name"]].items() if k in labels]}
    return out, labels, named


def _curve(audit, metrics):
    from .measure import card_mv
    ideal, piles = primer.curve(audit.dials), {i: [] for i in range(1, 7)}
    for e in audit.deck.entries:
        if "Land" not in e.card["type_line"].split("//")[0]:
            piles[int(min(6, max(1, card_mv(e.card))))] += [e.card["name"]] * e.qty
    notes = [_row(m, metrics) for m in audit.metrics if m.group == "curve"]
    own, gap = min(6, audit.dials.commander_mv), primer.load()["skeleton"]["crowded"]["over"]
    full = {i: metrics["commander_mv_cap"].status == "HIGH" if i == own else len(piles[i]) - ideal[i] >= gap for i in piles}
    lands = metrics.get("lands")
    return {"commander_mv": audit.dials.commander_mv, "notes": notes,
            # Plain counting from the land count, for the Curve tab: never a target, never part of the verdict.
            "odds": odds.lands(lands.value, sum(e.qty for e in audit.deck.entries)) if lands and lands.value is not None else None,
            "piles": [{"mv": i, "crowded": full[i], "label": "6+" if i == 6 else str(i), "have": len(piles[i]), "ideal": ideal[i],
                       "cards": sorted(piles[i])} for i in piles]}


def _brackets(audit):
    """What each bracket allows, to compare: {key: [{aim, over, short} for brackets 1 to 4]}."""
    out, value = {k: [] for k in COMPARE}, {m.key: m.value for m in audit.metrics}
    for b in (1, 2, 3, 4):
        sheet = primer.targets(dataclasses.replace(audit.dials, bracket=b), value["avg_mv"] or 0, 0)
        most = measure.allowed(b)
        for k in COMPARE:
            t = primer.Target(k, "", "limits", None, most[k]) if k in most else sheet[k]
            v = value[k]
            out[k].append({"aim": primer.aim(t), "over": v is not None and t.hi is not None and v > t.hi,
                           "short": v is not None and t.lo is not None and v < t.lo})
    return out


def _tests(audit, answers):
    label = {m.key: m.label for m in audit.metrics}
    blank = {"result": None, "note": ""}
    return [dict(blank, key=k, title=label[k], question=q, numbers=near, **answers.get(k, {})) for k, q, near in TESTS]


def _also(rows):
    """Numbers that only show as part of another row's spread, as rows of their own."""
    return [z["key"] for r in rows for z in r["zones"]]


def _finding(f, audit, kept):
    m = f.metric
    out = {"kind": f.kind, "group": GROUP.get(f.kind, "fix"), "key": m.key if m else "", "text": f.text,
           "risk": f.failure_mode, "can_keep": bool(m) and m.key not in signoff.MUST_FIX and m.value is not None
           and f.kind != "accepted", "can_fix": bool(m) and m.value is not None, "reason": "",
           "ask": m.depends_on if m else [], "line": "", "suggestions": []}
    if f.kind == "accepted":
        out["reason"] = kept[m.key].reason
    if f.kind == "unresolved":
        u = next(u for u in audit.deck.unresolved if '"%s"' % u.line in f.text)
        out.update(line=u.line, suggestions=u.suggestions)
    return out


def _verdict(result, findings):
    fix, look, kept = ([f for f in findings if f["group"] == g] for g in ("fix", "look", "kept"))
    things = lambda n: "%d thing%s" % (n, "" if n == 1 else "s")
    if result.verdict == signoff.NOT:
        head, state = "Not signed off yet. %s need%s a fix or your okay." % (things(len(fix)).capitalize(),
                                                                          "s" if len(fix) == 1 else ""), "no"
    elif result.verdict == signoff.BY_YOU:
        head, state = "Signed off by you. You kept %s on purpose." % things(len(kept)), "you"
    elif result.verdict == signoff.WATCH:
        head, state = "Signed off, with %s to keep an eye on." % things(len(look)), "watch"
    else:
        head, state = "Signed off. Every number is where it should be.", "yes"
    return {"state": state, "headline": head, "could_change": result.provisional}


def payload(audit, answers=None):
    """answers: the player's stress test results, {key: {result, note}}."""
    metrics = {m.key: m for m in audit.metrics}
    row = lambda k: _row(metrics[k], metrics)
    cards, labels, named = _cards(audit)
    findings = [_finding(f, audit, audit.kept) for f in audit.result.findings]
    module = primer.load_module(audit.dials.module) if audit.dials.module else None
    confirm = []
    for name, c in cards.items():
        ask = [dict(j, ask=ASK[j["key"]]) for j in c["jobs"] if not j["sure"] and j["key"] in ASK]
        if ask:
            confirm.append({"name": name, "decides": name in audit.result.provisional, "jobs": ask})
    d = audit.dials

    def category(k, title, about, main, subs):
        out = {"key": k, "title": title, "about": about, "main": row(main), "subs": [row(s) for s in subs]}
        shown = [main] + subs
        return dict(out, also=[row(z) for z in dict.fromkeys(_also([out["main"]] + out["subs"])) if z not in shown])
    parts = [row("bucket:" + k) for k in module["buckets"]] if module else []
    return {
        "commanders": [c["name"] for c in audit.deck.commanders], "verdict": _verdict(audit.result, findings),
        "findings": findings, "curve": _curve(audit, metrics),
        "turns": [{"turn": t, "do": what} for t, what in primer.turn_plan(d)],
        "archetype": {"name": module["name"], "engine": module["engine"],
                      "parts": parts, "also": [row(z) for z in dict.fromkeys(_also(parts))]} if module else None,
        "categories": [category(*c) for c in CATEGORIES],
        "brackets": _brackets(audit), "tests": _tests(audit, answers or {}),
        "rules": [_row(m, metrics) for m in audit.metrics if m.group == "limits"],
        "unmeasured": [m.label for m in audit.metrics if m.group == "unmeasured"],
        "confirm": sorted(confirm, key=lambda c: not c["decides"]), "cards": cards, "job_names": named, "jobs_here": sorted(labels),
        "primer": audit.primer_version,
        "settings": {"bracket": d.bracket, "role": d.role, "module": d.module, "profile": d.profile, "ladder": d.ladder,
                     "overlap": d.overlap}}
