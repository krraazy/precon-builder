"""An audit as plain text, in plain words: the verdict, what to look at, the curve, the turn plan, then every category
with its cards and mana values."""
import textwrap

from . import primer
from .measure import card_mv

GROUPS = [("lands", "Lands"), ("ramp", "Ramp"), ("cards", "Card advantage"), ("targeted", "Removal"),
          ("mass", "Table-wide effects"), ("plan", "The plan"), ("curve", "Curve details"), ("limits", "Deck rules")]
SAID = {"ON": "on target", "LOW": "too few", "HIGH": "too many", "VIOLATION": "breaks a rule", "NOT MEASURED": "not checked"}
# Categories the primer gives no mana value target for; the screen says so instead of making one up.
NO_MV_TARGET = {"ramp_explosive", "ca_engine", "ca_independent", "ca_rebuild", "plan", "recursion", "mana_sinks",
                "finishers", "closers", "bucket:payoffs", "bucket:enhancers"}
SAID_CURVE = {"avg_mv": {"LOW": "lower than the target", "HIGH": "higher than the target"}}
ASK = {"targeted": "removal", "mass": "a table-wide effect", "reset": "a full reset", "protection": "protection",
       "closer": "a way to close the game", "finisher": "a card that wins the game", "ramp_early": "fast ramp",
       "ramp_scaling": "scaling ramp", "ramp_explosive": "burst ramp", "ca_engine": "card advantage",
       "land_denial": "denying everyone's lands", "ca_independent": "card advantage", "ca_rebuild": "card advantage", "creature_wipe": "a creature wipe"}


def wrap(text, indent=0, hang=0):
    return textwrap.fill(text, 100, initial_indent=" " * indent, subsequent_indent=" " * (indent + hang),
                         break_long_words=False, break_on_hyphens=False)


def _names(audit):
    """A card's name, with the name it was written under when that's a different one."""
    out = {}
    for e in audit.deck.entries:
        own = e.card["name"]
        faces = {p.strip().lower() for p in own.split("//")} | {own.lower()}
        if e.written.lower() not in faces and "/" not in e.written:
            from .names import fold
            if fold(e.written) != fold(own):
                out[own] = "%s (written as %s)" % (own, e.written)
    return out


def _spread(m):
    cells = ["%d at %s" % (n, "six or more" if mv == 6 else mv) for mv, n in m.by_mv.items() if n]
    return "Mana values: %s." % ", ".join(cells) if cells else ""


def _metric(m, names):
    value = "none" if m.value is None else "%g%s" % (m.value, m.target.unit)
    if m.status == "NOT MEASURED" or m.key == "two_card_combos" and m.value is None:
        return [wrap("%s: not checked. %s" % (m.label, m.note), 2, 2)]
    aim = primer.aim(m.target)
    said = SAID_CURVE.get(m.key, SAID)[m.status] if m.status in SAID_CURVE.get(m.key, SAID) else SAID[m.status]
    head = "%s: %s" % (m.label, value) + (", aim for %s (%s)" % (aim, said) if aim != "no target" else "")
    if m.key == "two_mv_peak":
        head = "%s: %s" % (m.label, "yes" if m.status == "ON" else "no")
    out = [wrap(head, 2, 2)]
    if m.group not in ("limits", "curve") and m.by_mv:
        goal = "Target: %s." % m.target.mv if m.target.mv else \
            "No mana value target in the primer." if m.key in NO_MV_TARGET else ""
        if any(m.by_mv.values()):
            out.append(wrap(("%s %s" % (_spread(m), goal)).strip(), 4))
    if m.note:
        out.append(wrap(m.note, 4))
    if m.odds:
        out.append(wrap("Odds: %s." % m.odds, 4))
    if m.cards:
        out.append(wrap("; ".join("%s" % names.get(n, n) for n, _ in m.cards), 4))
    return out


def render(audit):
    a, names = audit, _names(audit)
    metrics = {m.key: m for m in a.metrics}
    lead = " and ".join(c["name"] for c in a.deck.commanders)
    kind = primer.load_module(a.dials.module)["name"] + ", " if a.dials.module else ""
    out = [a.result.verdict.capitalize(), "%s (%sBracket %d). Primer v%s." % (lead, kind, a.dials.bracket,
                                                                              a.primer_version), ""]
    if a.result.provisional:
        out += [wrap("This could change: a few counts depend on cards only you can settle. See Cards to confirm."), ""]
    if a.result.findings:
        out.append("What to look at")
        for i, f in enumerate(a.result.findings, 1):
            out.append(wrap("%d. %s %s" % (i, f.text, f.failure_mode), 2, 3).rstrip())
        out.append("")

    ideal, have = primer.curve(a.dials), dict.fromkeys(range(1, 7), 0)
    for e in a.deck.entries:
        if "Land" not in e.card["type_line"].split("//")[0]:
            have[int(min(6, max(1, card_mv(e.card))))] += e.qty
    out += ["Mana curve (your deck beside the ideal for a %d-mana commander)" % a.dials.commander_mv]
    for mv in ideal:
        out.append("  %-2s %-24s %2d   ideal %2d" % ("6+" if mv == 6 else mv, "#" * min(24, have[mv]), have[mv], ideal[mv]))
    out += ["", "How it should play out"]
    out += ["  %s: %s" % (t, what) for t, what in primer.turn_plan(a.dials)]
    for group, title in GROUPS:
        out += ["", title]
        for m in a.metrics:
            if m.group == group:
                out += _metric(m, names)
    ask = [(n, t) for n, ts in a.tagged.items() for k, t in ts.items() if t.confidence == "uncertain" and k in ASK]
    if ask:
        out += ["", "Cards to confirm"]
        for n in dict.fromkeys(n for n, _ in ask):
            jobs = [(ASK[t.key], t.why) for c, t in ask if c == n]
            decides = " This one changes a result." if n in a.result.provisional else ""
            out.append(wrap("%s: does it count as %s? Why I ask: %s.%s"
                            % (names.get(n, n), " or ".join(dict.fromkeys(j for j, _ in jobs)), jobs[0][1], decides), 2, 2))
        card, t = next((c, t) for c, t in ask)
        out.append(wrap('To settle one, add --confirm "%s:%s=no" (or =yes). I\'ll remember it for every deck.'
                        % (card, t.key), 2, 2))
    out += ["", "Not measured (needs real games or your judgment)"]
    out += ["  " + m.label for m in a.metrics if m.group == "unmeasured"]
    return "\n".join(out) + "\n"
