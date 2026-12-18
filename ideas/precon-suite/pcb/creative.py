"""Proven / Engine / Spice: make the deck creative without breaking it.

The tuned builder fills every slot with Proven cards (EDHREC + WotC reprint habits). This pass then swaps the
weakest *synergy* slots for:
  Engine  cards whose rules text pushes the commander's engine (pcb.engine), popularity ignored
  Spice   hidden gems and flavor: high EDHREC lift, cards from the commander's own set, its creature types

Lands, ramp, draw, removal, wipes and protection never move, so the skeleton (and the deck's floor) stays put.
"""
from . import engine as eng_mod
from . import roles

# level -> (name, engine slots, spice slots)
LEVELS = {
    0: ("Safe precon", 0, 0),
    1: ("Tuned", 4, 2),
    2: ("Creative", 7, 5),
    3: ("Wild brew", 10, 8),
}
DEFAULT_LEVEL = 2
MIN_PROVEN_SYNERGY = 4  # always keep a few of the best proven theme cards
TASTE_WEIGHT = 2.5  # taste.affinity is in (-1, 1): one swap nudges (+0.8), a clear pattern can pull a card in

LABELS = {"ramp": "ramp", "draw": "card draw", "removal": "interaction", "wipe": "board wipe",
          "protection": "protection", "tutor": "tutor", "land": "land"}


def _is_creature(card):
    return "Creature" in (card.get("type_line") or "").split("//")[0]


def _evidence(e):
    """Enough signal that the card is real Commander material, not a random common that happens to match a regex."""
    return e["incl_best"] > 0 or e["lift"] > 0 or (e["card"].get("edhrec_rank") or 99999) < 15000


def _flavor(e, info):
    """Shares the commander's world: printed in the commander's set, or shares one of its creature types."""
    c, me = e["card"], info["card"]
    reasons = []
    if c.get("set_code") and c.get("set_code") == me.get("set_code"):
        reasons.append("from the same set as %s, so it shares its world and story" % eng_mod.short_name(me))
    my_types = set(((me.get("type_line") or "").split("—") + [""])[1].split()) - {"Human"}
    its_types = set(((c.get("type_line") or "").split("—") + [""])[1].split())
    shared = my_types & its_types
    if shared and _is_creature(c):
        reasons.append("a fellow %s" % "/".join(sorted(shared)))
    return reasons


LEVER_WEIGHT = {"enable": 1.2, "grow": 1.2, "cash_in": 1.0, "second_axis": 1.0, "legendary": 0.6}


def engine_score(e, taste=None):
    kinds = {h["lever"] for h in e["levers"]}
    if not kinds or not _evidence(e):
        return None
    s = sum(LEVER_WEIGHT[k] for k in kinds) + min(e["lift"], 20) / 10
    if taste:
        s += TASTE_WEIGHT * taste.affinity(e["name"])
    return s


def spice_score(e, info, taste=None):
    if not _evidence(e):
        return None
    flavor = _flavor(e, info)
    hidden = e["lift"] >= 2 and e["incl_best"] < 0.3  # unusually common here, but most decks skip it
    if not (hidden or flavor or e["levers"]):
        return None
    s = min(e["lift"], 20) / 5 * (1 - e["incl_best"]) + 1.0 * bool(flavor) + 0.6 * len(e["levers"])
    if taste:
        s += TASTE_WEIGHT * taste.affinity(e["name"])
    return s


def spice_reason(e, info):
    parts = []
    if e["levers"]:
        parts.append(e["levers"][0]["reason"])
    if e["lift"] >= 2 and e["incl_best"] < 0.3:
        parts.append("a hidden gem: %.0fx likelier in these decks than in others that could run it, yet only %d%% "
                     "play it" % (e["lift"], 100 * e["incl_best"]))
    parts += _flavor(e, info)
    text = "; ".join(parts) or "a surprise pick"
    return text[0].upper() + text[1:]


def label_for(entry):
    if entry.get("tag") in ("engine", "spice") and entry.get("lever"):
        return {"enable": "enabler", "grow": "amplifier", "cash_in": "payoff", "second_axis": "second clock",
                "legendary": "commander buddy"}[entry["lever"]]
    slot = entry["slot"]
    if slot in LABELS:
        return LABELS[slot]
    return "creature" if _is_creature(entry["card"]) else "synergy"


def annotate_pool(pool, engine):
    """Attach engine lever hits to every pool entry (cheap: regex over ~500 cards)."""
    for e in pool:
        e["levers"] = eng_mod.card_levers(e["card"], engine)
    return pool


def _pick_victim(deck, newcomer, primary):
    """Weakest proven synergy card, preferring one like the newcomer (creature for creature, similar mana value).

    Only cards whose primary role is synergy can go: a Murder parked in an overflow synergy slot still counts as
    removal, and cutting it would quietly shrink the skeleton."""
    cands = [i for i, d in enumerate(deck) if d["slot"] == "synergy" and d.get("tag", "proven") == "proven"
             and primary.get(d["name"]) == "synergy"]
    if len(cands) <= MIN_PROVEN_SYNERGY:
        return None
    cands.sort(key=lambda i: deck[i]["score"])
    cands = cands[:len(cands) - MIN_PROVEN_SYNERGY]
    want_creature = _is_creature(newcomer["card"])
    mv = newcomer["card"].get("cmc") or 0

    def fit(i):  # keep proven cards that already push the engine (Sanguine Bond in a life-gain deck)
        c = deck[i]["card"]
        return (bool(deck[i].get("lever")), _is_creature(c) != want_creature, abs((c.get("cmc") or 0) - mv) > 1,
                deck[i]["score"])

    return min(cands[:8], key=fit)


def apply_creativity(info, deck, pool, engine, level, taste=None, max_gc=0):
    """Tag every card and swap weak synergy slots for engine and spice picks. Returns a new deck list.

    max_gc is the bracket's Game Changer limit; picks never push the deck past it. Level 0 changes nothing but tags."""
    deck = [dict(d, tag=d.get("tag", "proven")) for d in deck]
    annotate_pool(pool, engine)
    by_name = {e["name"]: e for e in pool}
    for d in deck:  # proven cards that also push the engine get the designer reason up front
        e = by_name.get(d["name"])
        if level and e and e["levers"] and d["slot"] != "land":
            d["lever"] = e["levers"][0]["lever"]
            d["why"] = "%s. %s" % (e["levers"][0]["reason"], d["why"][0].upper() + d["why"][1:])
        d["label"] = label_for(d)

    _, n_engine, n_spice = LEVELS.get(level, LEVELS[DEFAULT_LEVEL])
    if not n_engine and not n_spice:
        return deck
    used = {d["name"] for d in deck}
    synergy = [e for e in pool if e["primary"] == "synergy" and e["name"] not in used]

    primary = {e["name"]: e["primary"] for e in pool}

    def place(e, tag, lever, why):
        gcs = sum(1 for d in deck if d["card"].get("game_changer"))
        if e["card"].get("game_changer") and gcs >= max_gc:
            return False
        i = _pick_victim(deck, e, primary)
        if i is None:
            return False
        old = deck[i]
        deck[i] = {"name": e["name"], "qty": 1, "slot": "synergy", "card": e["card"], "score": round(e["score"], 2),
                   "why": why, "tag": tag, "lever": lever, "replaced": old["name"]}
        deck[i]["label"] = label_for(deck[i])
        used.add(e["name"])
        return True

    # Engine picks: first the best card for each lever the engine has (so a second clock or a payoff isn't crowded
    # out by ten evasive bodies), then the best remaining by score.
    ranked = [(s, e) for s, e in sorted(((engine_score(e, taste), e) for e in synergy), key=lambda x: -(x[0] or -1))
              if s is not None]
    order = []
    for lever in ("enable", "grow", "cash_in", "second_axis", "legendary"):
        best = next((e for _, e in ranked if lever in {h["lever"] for h in e["levers"]} and e not in order), None)
        if best:
            order.append(best)
    order += [e for _, e in ranked if e not in order]
    placed = 0
    for e in order:
        if placed >= n_engine:
            break
        if e["name"] in used:
            continue
        if place(e, "engine", e["levers"][0]["lever"], "; ".join(x["reason"] for x in e["levers"][:2])):
            placed += 1

    ranked = sorted(((spice_score(e, info, taste), e) for e in synergy if e["name"] not in used),
                    key=lambda x: -(x[0] or -1))
    placed = 0
    for s, e in ranked:
        if placed >= n_spice or s is None:
            break
        if e["name"] in used:
            continue
        lever = e["levers"][0]["lever"] if e["levers"] else None
        if place(e, "spice", lever, spice_reason(e, info)):
            placed += 1
    return deck


def revert(deck, names, pool):
    """Undo engine/spice picks by name (e.g. one that completed a banned combo), restoring the card it replaced."""
    by_name = {e["name"]: e for e in pool}
    out = []
    for d in deck:
        if d["name"] in names and d.get("replaced") and d["replaced"] in by_name:
            e = by_name[d["replaced"]]
            d = {"name": e["name"], "qty": 1, "slot": "synergy", "card": e["card"], "score": round(e["score"], 2),
                 "why": "; ".join(e["why"]) or "fills the synergy slot", "tag": "proven"}
            d["label"] = label_for(d)
        out.append(d)
    return out


def creature_count(deck):
    return sum(1 for d in deck if d["slot"] != "land" and _is_creature(d["card"]))


def role_counts(cdb, deck):
    out = {}
    for d in deck:
        if d["slot"] == "land":
            continue
        r = roles.primary_role(cdb.roles(d["card"]))
        out[r] = out.get(r, 0) + 1
    return out


def parse_level(value):
    try:
        v = int(value)
    except (TypeError, ValueError):
        return DEFAULT_LEVEL
    return v if v in LEVELS else DEFAULT_LEVEL

