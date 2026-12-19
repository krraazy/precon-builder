"""Tuned mode: a WotC-style deck tuned to bracket 3 or 4 by ordered, explained swaps (research note 2026-10-19).

Experts upgrade a precon in this order, keeping its theme: fix the mana, then card draw and interaction, then double
down on the engine, then (only if the bracket allows) Game Changers. tune() does the same from the deck it's given:

  stage 1  Mana             lands that always enter tapped -> better untapped lands
  stage 2  Draw and interaction   the weakest role cards -> stronger ones of the same role
  stage 3  Engine           the weakest theme cards -> cards that score higher with the web counted more
                            (the profile's web_weight)
  stage 4  Game Changers    up to the bracket's limit, each for the weakest card of its own role

"Stronger" is the candidate pool's score at the target bracket (EDHREC's bracket-3 or bracket-4 decks for this
commander, builder.candidate_pool), never an AI grade. Each stage is capped by the profile (data/profiles.json).
Then rules.enforce fixes the counts to the tuned profile's ranges, keeping every stage's swaps. Pets, the player's
picks, the cards the player cut by hand (they never come back), the caller's keep (Design mode's concept cards) and
the commander stay.
"""
import collections
import re

from . import builder, rules, web

STAGES = {1: "Mana", 2: "Card draw and interaction", 3: "Engine", 4: "Game Changers"}
MARGIN = 0.25  # a swap must beat the card it replaces by this much score
_TAPPED = re.compile(r"(?:^|\n)this land enters tapped\.", re.I)  # its own line: no "if you control", "unless"


def always_tapped(card):
    """A land that always enters tapped ("This land enters tapped." as a line of its own)."""
    return "Land" in (card.get("type_line") or "").split("//")[0] and bool(_TAPPED.search(card.get("oracle_text") or ""))


def land_fits(cut, add, ci):
    """The mana stage's replacement makes at least as many of the deck's colors as the land it replaces, and isn't a
    fixer in a deck of one color or none (Command Tower does nothing there, builder._is_fixer)."""
    colors = set(ci or "") - {"C"}
    if len(colors) <= 1 and builder._is_fixer(add):
        return False
    made = lambda c: len(set(c.get("produced_mana") or []) & colors)  # noqa: E731
    return made(add) >= made(cut)


def tune(cdb, model, info, deck, bracket, max_price=25.0, theme=None, pool=None, never=(), recheck=None, combos=None,
         keep=()):
    """Returns (deck, swaps [{stage, stage_name, cut, add, why}], warnings). pool: the candidate pool at the target
    bracket (built here when left out: one EDHREC page, cached). keep: names no stage cuts."""
    if bracket not in (3, 4):
        raise ValueError("Tuned mode targets bracket 3 or 4; bracket 2 is the WotC deck itself.")
    prof = rules.profile("b%d" % bracket)
    if pool is None:
        pool = builder.candidate_pool(cdb, model, info, theme, bracket, max_price)
    never = set(never)
    never |= {e["replaced"] for e in deck if e.get("tag") == "pick" and not e.get("pet") and e.get("replaced")}
    never |= {n for e in deck for n in e.get("cut_by_hand") or []}  # the player's cuts never come back
    keep = set(keep)
    pool = [e for e in pool if e["name"] not in never]
    by = {e["name"]: e for e in pool}
    deck = [dict(e) for e in deck]
    limits = builder.BRACKET_RULES[bracket]
    cmd = {c["name"] for c in (info.get("card"), info.get("partner")) if c}
    ci = info.get("color_identity") or ""
    swaps, cuts = [], set()  # a card one stage cut never comes back in a later one
    woven = collections.Counter(web.signature(web.tags(cdb, c)) for c in (info.get("card"), info.get("partner")) if c)
    for e in deck:
        if e["slot"] != "land":
            woven[web.signature(web.tags(cdb, e["card"]))] += e["qty"]

    def score(e):
        return (by.get(e["name"]) or {}).get("score", e.get("score") or 0)

    def mine(e):
        """Never cut: the player's cards, the caller's keep, the commander, a card an earlier stage put in, and a
        card the playtest's loop put in (spec s.16)."""
        return (bool(e.get("pet") or e.get("forced")) or e.get("tag") in ("pick", "tuned", "playtest")
                or e["name"] in cmd | keep)

    def legal(c):
        card = c["card"]
        if c["name"] in cuts or any(d["name"] == c["name"] for d in deck) \
                or not builder.card_allowed(cdb, card, info, bracket, max_price):
            return False
        if card.get("game_changer") and sum(1 for d in deck if d["card"].get("game_changer")) >= limits["max_gc"]:
            return False
        if rules.is_tutor(cdb, card) and sum(1 for d in deck if d["slot"] != "land" and rules.is_tutor(cdb, d["card"])) \
                >= limits["max_tutors"]:
            return False
        return True

    def swap(i, add, stage, why):
        cut = deck[i]
        if cut["slot"] != "land":
            woven[web.signature(web.tags(cdb, cut["card"]))] -= 1
        new = {"name": add["name"], "qty": 1, "slot": cut["slot"], "card": add["card"], "score": round(score(add), 2),
               "why": "Tuned, stage %d (%s): %s" % (stage, STAGES[stage], why), "tag": "tuned", "replaced": cut["name"],
               "tune_stage": stage}
        if cut["slot"] != "land":
            woven[web.signature(web.tags(cdb, add["card"]))] += 1
        if cut["qty"] > 1:  # a basic land: one copy goes
            deck[i] = dict(cut, qty=cut["qty"] - 1)
            deck.append(new)
        else:
            deck[i] = new
        if not rules.is_basic(cut["card"]):
            cuts.add(cut["name"])
        swaps.append({"stage": stage, "stage_name": STAGES[stage], "cut": cut["name"], "add": add["name"], "why": why})

    def cap(stage):
        return int((prof.get("swaps") or {}).get(str(stage), 0))

    # Stage 1: lands that always enter tapped, lowest-scored first, for better untapped lands.
    tapped = sorted((i for i, d in enumerate(deck) if d["slot"] == "land" and not mine(d) and always_tapped(d["card"])),
                    key=lambda i: score(deck[i]))
    lands = [e for e in pool if e["primary"] == "land" and not always_tapped(e["card"])]
    for i in tapped[:cap(1)]:
        cut = deck[i]
        add = next((e for e in lands if legal(e) and land_fits(cut["card"], e["card"], ci)
                    and score(e) >= score(cut) + MARGIN), None)
        if add:
            swap(i, add, 1, "%s always enters tapped; %s doesn't, and more %s decks play it"
                 % (cut["name"], add["name"], builder.BRACKET_NAMES[bracket]))

    w = prof.get("web_weight", 0.03)

    def web_gain(e, exclude=False):
        t = web.tags(cdb, e["card"])
        others = woven.copy()
        if exclude:
            others[web.signature(t)] -= 1
        return web.gain(t, +others)

    def theme_value(e, exclude=False):
        return score(e) + w * web_gain(e, exclude)
    # Stage 2: the weakest card draw and interaction (by score and web together) for stronger cards of the same role.
    n = 0
    for role in ("removal", "draw", "removal", "draw", "wipe", "removal", "draw"):
        if n >= cap(2):
            break
        slots = sorted((i for i, d in enumerate(deck) if d["slot"] == role and not mine(d)
                        and rules.primary(cdb, d["card"]) == role), key=lambda i: theme_value(deck[i], True))
        if not slots:
            continue
        i = slots[0]
        cands = [e for e in pool if rules.primary(cdb, e["card"]) == role and legal(e) and not e["card"].get("game_changer")]
        bonus = lambda e: 0.3 if role in ("removal", "wipe") and "Instant" in (e["card"].get("type_line") or "") else 0  # noqa: E731
        add = max(cands, key=lambda e: score(e) + bonus(e), default=None)
        if add and score(add) + bonus(add) >= score(deck[i]) + MARGIN:
            swap(i, add, 2, "a stronger %s card at bracket %d (%s over %s)" % (role, bracket, add["name"],
                                                                               deck[i]["name"]))
            n += 1

    # Stage 3: the engine. Theme cards are weighed by their score plus what they add to the web (theme_value).
    for _ in range(cap(3)):  # theme cards whose own role isn't counted, so no count moves
        slots = [i for i, d in enumerate(deck) if d["slot"] == "synergy" and not mine(d)
                 and rules.kind(cdb, d) not in rules.RANGED]
        if not slots:
            break
        i = min(slots, key=lambda i: theme_value(deck[i], exclude=True))
        floor = web_gain(deck[i], exclude=True)  # the engine stage never thins the web
        cands = [e for e in pool if rules.primary(cdb, e["card"]) not in rules.RANGED + ["land"] and legal(e)
                 and not e["card"].get("game_changer") and web_gain(e) >= floor]
        add = max(cands, key=theme_value, default=None)
        if not add or theme_value(add) < theme_value(deck[i], exclude=True) + MARGIN:
            break
        swap(i, add, 3, "feeds the engine better than %s (score and web together)" % deck[i]["name"])

    # Stage 4: Game Changers, as many as the bracket allows, each for the weakest card of its own role.
    gcs = [e for e in pool if e["card"].get("game_changer")]
    for add in gcs[:cap(4)]:
        if not legal(add):
            continue
        role = rules.primary(cdb, add["card"])
        slots = [i for i, d in enumerate(deck) if d["slot"] != "land" and not mine(d) and not d["card"].get("game_changer")
                 and rules.primary(cdb, d["card"]) == role]
        if not slots:
            continue
        i = min(slots, key=lambda i: theme_value(deck[i], True))  # the weakest by score and web: keep the engine
        if score(add) >= score(deck[i]) + MARGIN:
            swap(i, add, 4, "a Game Changer bracket %d allows (%s), over %s"
                 % (bracket, "no limit" if limits["max_gc"] >= 99 else "%d at most" % limits["max_gc"],
                    deck[i]["name"]))

    # Then the counts: the tuned profile's ranges, the bracket's rules, combos. The stages' adds stay and their cuts
    # stay out, so the count fix never undoes a stage.
    added = {s["add"] for s in swaps}
    deck, fixes, warnings, _ = rules.enforce(cdb, model, info, deck, pool, bracket, max_price, never | cuts,
                                             keep=keep | added, combos=combos, recheck=recheck, profile=prof)
    for f in fixes:
        swaps.append({"stage": 5, "stage_name": "Counts", "cut": f["cut"], "add": f["add"], "why": f["detail"]})
    return deck, swaps, warnings
