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


RISK = {  # where the group's sentence would miss the point
    "taplands": "You'll often play a turn behind.",
    "avg_mv": "A curve this cheap can run out of things to do late in the game.",
    "tutors": "You'll find your key cards less often than the table expects.",
    "two_job": "Without cards that do two jobs, everything the deck needs won't fit in 100 cards.",
    "colorless_lands": "You'll have lands but not the colors you need.",
    "color_sources": "You'll hold your commander without the colors to cast it.",
    "ca_cheap": "Your card draw will compete with everything else you want to cast.",
    "targeted_instant": "You can only answer threats on your own turn.",
    "targeted_cheap": "Answering a threat will cost you most of a turn.",
    "targeted_artench": "An artifact or enchantment engine can run away with the game.",
    "targeted_land": "You can't stop a land that's winning the game.",
    "targeted_graveyard": "A graveyard deck gets to do whatever it wants.",
    "resets_cheap": "You can't start the game over until late.",
    "protection_cheap": "You can't protect your board and cast something in the same turn.",
    "setup_cheap": "Your engine won't be in place before the first board wipes.",
    "finishers": "You can build a great board and still not win.",
    "closers": "You can build a great board and still not win.",
    "closers_team": "One good blocker can hold off your whole board.",
}


RISK_TOO_MANY = {
    "two_mana_rocks": "Beside a commander this cheap, a two-mana rock is slower than another land or a one-mana play.",
    "tutors": "The deck may find its best cards more often than the table expects.",
    "share_0_2": "Cheap cards run out of steam in a long game.",
    "crowded": "Too many cards compete for the same turn.",
    "creature_wipes": "You'll often be wiping your own board too.",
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
    if m.key in ("two_mv_peak", "crowded"):
        said = "%s: %s" % ("Two mana isn't your tallest bar" if m.key == "two_mv_peak" else m.label, m.note)
        said += "" if said.endswith(".") else "."
    modes = primer.load_module(dials.module)["failure_modes"] if dials.module else {}
    risk = (RISK_LOW if m.status == "LOW" else RISK_HIGH).get(m.group, "")
    if m.key in RISK and (m.status == "LOW" or m.key in ("taplands", "colorless_lands")):
        risk = RISK[m.key]
    if m.status == "HIGH" and m.key in RISK_TOO_MANY:
        risk = RISK_TOO_MANY[m.key]
    if m.status == "LOW" and m.key in modes:
        risk = modes[m.key]["text"]
    if m.status == "VIOLATION":
        kind = "violation"
        if m.key == "size":
            said = "Your deck has %d cards. It needs exactly 100." % m.value
        else:
            said = "%s: %s." % (m.label, ", ".join(n for n, _ in m.cards) or _number(m))
            if m.target.hi:
                said += " That's %s, and the limit is %g." % (_number(m), m.target.hi)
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
    if kind != "intentional" and _still_accepted(m, kept):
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
        if m.key == "size" and deck.unresolved and m.value + sum(u.qty for u in deck.unresolved) == 100:
            continue  # the missing cards are the ones I couldn't read
        if m.status in ("LOW", "HIGH", "VIOLATION"):
            found.append(_finding(m, dials, deck, accepted.get(m.key)))
        elif m.status == "NOT MEASURED" and m.group == "limits":
            found.append(Finding("watch", m, m.note, "Check for two-card combos before you play."))
    found.sort(key=lambda f: ORDER.index(f.kind))
    kinds = {f.kind for f in found}
    verdict = NOT if kinds & BLOCKS else BY_YOU if "accepted" in kinds else WATCH if kinds else SIGNED
    return Result(verdict, list(dict.fromkeys(n for m in metrics for n in m.depends_on)), found)
