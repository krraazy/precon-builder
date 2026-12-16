"""The verdict (primer A5), and the player's last word: any target or bracket rule can be kept on purpose; an illegal
deck or a card nobody could read can't."""
import dataclasses

from . import primer
from .measure import Metric

SIGNED, WATCH, NOT, BY_YOU = "SIGNED OFF", "SIGNED OFF WITH WATCH ITEMS", "NOT SIGNED OFF", "SIGNED OFF BY YOU"
ORDER = ["violation", "unresolved", "up_shift", "low", "watch", "intentional", "accepted"]
BLOCKS = {"violation", "unresolved", "up_shift", "low"}
MUST_FIX = {"size", "singleton", "color_identity", "legality"}
RISK_LOW = {  # what goes wrong, by group; the primer's stress tests in plain words
    "lands": "You'll miss land drops and sit with cards you can't cast.",
    "ramp": "You'll cast your commander late, after the table is set up.",
    "cards": "When the first hand runs out, or a wipe hits, you'll have nothing left to play.",
    "targeted": "Someone lands a game-winning card and nobody at your seat can answer it.",
    "mass": "One player fills the board and you can't start the game over.",
    "plan": "The deck does its job less often, and losing one key card hurts more.",
    "curve": "You'll have little to do in the first turns and fall behind.",
}
RISK_HIGH = {
    "lands": "You may draw lands when you need spells.",
    "ramp": "Late in the game these draws do little.",
    "cards": "You'll draw cards instead of affecting the game.",
    "targeted": "You'll answer threats without building your own.",
    "mass": "You'll often be wiping your own board too.",
    "plan": "These cards push out the lands, ramp, and answers that let the plan happen.",
    "curve": "You'll cast one spell a turn while others cast two.",
    "limits": "The deck may play stronger than the table expects.",
}


@dataclasses.dataclass
class Accepted:
    """A finding the player keeps on purpose, at the value they saw."""
    value: float
    reason: str = ""


@dataclasses.dataclass
class Finding:
    kind: str
    metric: Metric
    text: str
    failure_mode: str = ""


@dataclasses.dataclass
class Result:
    verdict: str
    provisional: list
    findings: list


def _number(m):
    return "%g%s" % (m.value, m.target.unit)


def _still_accepted(m, kept):
    if kept is None or m.key in MUST_FIX:
        return False
    return m.value >= kept.value if m.status == "LOW" else m.value <= kept.value


def _intentional(m, dials, deck):
    """Does the archetype's own list of deviations cover this one?"""
    modes = primer.load_module(dials.module)["failure_modes"] if dials.module else {}
    when = (modes.get(m.key) or {}).get("intentional")
    colors = "".join(sorted({c for k in deck.commanders for c in k["color_identity"]}))
    return bool(when) and m.status == "LOW" and colors == when["colors"]


def _finding(m, dials, deck, kept):
    said = "%s: you have %s, aim for %s." % (m.label, _number(m), primer.aim(m.target))
    modes = primer.load_module(dials.module)["failure_modes"] if dials.module else {}
    risk = (RISK_LOW if m.status == "LOW" else RISK_HIGH).get(m.group, "")
    if m.status == "LOW" and m.key in modes:
        risk = modes[m.key]["text"]
    if m.status == "VIOLATION":
        kind = "violation"
        said = "%s: %s, and the limit is %s." % (m.label, _number(m), "%g" % m.target.hi)
        risk = "The deck isn't legal yet." if m.key in MUST_FIX else \
            "This breaks a Bracket %d rule. Cut it, or play in a higher bracket." % dials.bracket
    elif m.status == "HIGH":
        kind = "up_shift" if m.target.power and dials.bracket <= 3 else "watch"
        if kind == "up_shift":
            risk = "The deck may play stronger than Bracket %d expects." % dials.bracket
    elif _intentional(m, dials, deck):
        kind = "intentional"
    else:
        kind = "low" if m.target.low_blocks else "watch"
        if kind == "watch":
            risk = ""
    if kind in BLOCKS and _still_accepted(m, kept):
        said += " Kept on purpose%s." % (": " + kept.reason if kept.reason else "")
        if kind == "violation":
            said += " Tell your table before you play."
        kind = "accepted"
    return Finding(kind, m, said, risk)


def sign_off(deck, metrics, dials, accepted=None):
    accepted, found = accepted or {}, []
    for u in deck.unresolved:
        hint = " Did you mean %s?" % " or ".join(u.suggestions) if u.suggestions else ""
        found.append(Finding("unresolved", None, "I couldn't read \"%s\".%s" % (u.line, hint),
                             "Every count is off until this card is known."))
    for m in metrics:
        if m.status in ("LOW", "HIGH", "VIOLATION"):
            found.append(_finding(m, dials, deck, accepted.get(m.key)))
        elif m.status == "NOT MEASURED" and m.group == "limits":
            found.append(Finding("watch", m, m.note, "Check for two-card combos before you play."))
    found.sort(key=lambda f: ORDER.index(f.kind))
    kinds = {f.kind for f in found}
    verdict = NOT if kinds & BLOCKS else BY_YOU if "accepted" in kinds else WATCH if kinds else SIGNED
    return Result(verdict, list(dict.fromkeys(n for m in metrics for n in m.depends_on)), found)
