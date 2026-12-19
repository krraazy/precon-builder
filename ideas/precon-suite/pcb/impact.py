"""Swap impact: what a change does to the numbers a precon is judged by. Pure code: no Claude, no network.

stats()  the deck's comparison rows (from builder.validate), curve, Game Changers and tutors
notes()  short notes for the stats a change pushed out of the precon range, to its edge, or past a bracket rule
Neutral changes get no notes, so a note always means something moved.
"""
import collections

from . import builder

TOL = 0.01  # builder.validate's range tolerance
CURVE_SLACK = 2  # a curve bucket this far from the precon target is worth a note
NO_EDGE = {"Avg mana value"}  # moves on almost every swap: only note it leaving the range


def curve(skel, deck):
    """Nonland cards per mana value (7 = 7+), with the precon target scaled to this deck's nonland count."""
    counts = collections.Counter(min(int(e["card"].get("cmc") or 0), 7) for e in deck if e["slot"] != "land")
    scale = (skel["slots"] - skel["lands"]) / (sum(skel["curve"].values()) or 1)
    return [{"mv": k, "count": counts[k], "target": round(skel["curve"].get(k, 0) * scale, 1)} for k in range(8)]


def stats(cdb, model, info, skel, deck, bracket, profile=None):
    rep = builder.validate(cdb, model, info, skel, deck, bracket, profile)
    return {"rows": {r["metric"]: r for r in rep["comparison"]}, "curve": curve(skel, deck),
            "game_changers": len(rep["game_changers"]), "tutors": rep["tutors"]}


def _num(v):
    return ("%.2f" % v).rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


def _out(v, lo, hi):
    """How far v sits outside [lo, hi] (0 inside)."""
    return max(lo - TOL - v, v - hi - TOL, 0)


def notes(before, after, bracket):
    out = []
    for metric, a in after["rows"].items():
        b = before["rows"].get(metric)
        if not b or a["value"] == b["value"]:
            continue
        lo, hi = a["precon_range"]
        moved = "%s %s → %s" % (metric, _num(b["value"]), _num(a["value"]))
        rng = "%s %s–%s" % ("target" if a.get("tuned") else "precons", _num(lo), _num(hi))
        if _out(a["value"], lo, hi) > _out(b["value"], lo, hi):
            side = "below" if a["value"] < lo else "above"
            out.append({"text": "%s, %s the range (%s)" % (moved, side, rng), "level": "warn"})
        elif _out(a["value"], lo, hi) == 0 and metric not in NO_EDGE:
            if a["value"] < b["value"] and a["value"] - lo < 1:
                out.append({"text": "%s, at the low end (%s)" % (moved, rng), "level": "info"})
            elif a["value"] > b["value"] and hi - a["value"] < 1:
                out.append({"text": "%s, at the high end (%s)" % (moved, rng), "level": "info"})
    for ca, cb in zip(after["curve"], before["curve"]):
        if ca["count"] == cb["count"]:
            continue
        far, was = abs(ca["count"] - ca["target"]), abs(cb["count"] - cb["target"])
        if far > was and far >= CURVE_SLACK:
            label = "7+" if ca["mv"] == 7 else str(ca["mv"])
            out.append({"text": "%s-drops %d → %d (precon ≈ %s)" % (label, cb["count"], ca["count"],
                                                                    _num(ca["target"])), "level": "info"})
    rules = builder.BRACKET_RULES[bracket]
    for key, label, limit in (("game_changers", "Game Changers", rules["max_gc"]),
                              ("tutors", "Non-land tutors", rules["max_tutors"])):
        if after[key] > before[key] and after[key] > limit:
            out.append({"text": "%s %d → %d; bracket %d allows %d" % (label, before[key], after[key], bracket, limit),
                        "level": "warn"})
    return out


def combo_notes(before, after, bracket):
    """Combos the change completed (from Commander Spellbook results before and after)."""
    seen = {frozenset(c["cards"]) for c in before or []}
    banned = not builder.BRACKET_RULES[bracket]["two_card_combos"]
    out = []
    for c in after or []:
        if not c["cards"] or frozenset(c["cards"]) in seen:
            continue
        cards = " + ".join(c["cards"])
        if banned and builder.banned_combo(c, bracket):
            out.append({"text": "Completes a 2-card combo (%s); bracket %d doesn't allow it." % (cards, bracket),
                        "level": "warn"})
        else:
            out.append({"text": "Completes a combo: %s → %s" % (cards, (c["produces"] or ["?"])[0]), "level": "info"})
    return out
