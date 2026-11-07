"""Plain rule checks on a finished deck, fixed in code before the player sees it. No Claude and no quality score:
the player is the only judge of deck quality (2026-10-15).

check()    what breaks a rule: 100 cards, singleton, color identity, Game Changers and tutors for the bracket, 2-card
           infinite combos (when Commander Spellbook answered), and the five role counts (lands, ramp, draw, removal,
           wipes) against the 25th-75th percentile of WotC's modern precons, in both directions. Counted the way
           builder.validate counts them: lands by slot, the rest by each nonland card's primary role.
enforce()  swaps cards until the deck passes, then checks again; what it can't fix stays a warning.
           - A legality fix replaces the card with the best card of the same primary role, so no count moves.
           - Too many of a role: plain role cards go first (the generic rock in a role slot, not a card that holds a
             theme job, matches the commander's text or fires its trigger), each replaced by the best card that
             isn't a land, ramp, draw, removal or wipe.
           - Too few: the best card of that role (a basic for lands) replaces the weakest theme card whose own
             role isn't counted, so no other count moves.
           - Bodies: a commander whose own text grows with creatures (engine.needs_bodies) gets a floor of bodies
             (creatures plus cards that make creature tokens for you), the 25th percentile of WotC's modern precons
             for such commanders (29). Under it, the best body replaces the weakest non-body theme card, unless one
             of the commander's own WotC precons ran fewer: then it's a warning, not a swap.
           Pets, brief picks and cards the player swapped in (tag "pick") and the commander are never cut; WotC
           staples go last. Cards a fix adds go through Commander Spellbook again at the end.
"""
import collections
import functools
import json
import math
import os
import re
import statistics

from . import builder, db, engine, net, roles

PROFILES_PATH = os.path.join(net.DATA, "profiles.json")

RANGED = ["lands", "wipe", "removal", "ramp", "draw"]  # fix order: the role priority, lands first
LABELS = {"lands": "Lands", "ramp": "Ramp", "draw": "Card draw", "removal": "Removal", "wipe": "Board wipes"}
_MODEL_KEYS = {"lands": "lands", "ramp": "primary_ramp", "draw": "primary_draw", "removal": "primary_removal",
               "wipe": "primary_wipe"}
STAPLE = 0.5  # the WotC auto-include bar (fill_deck, curate.STAPLE)
MAX_FIXES = 40
IN_VALIDATE = ("100 cards", "singleton", "color identity", "Game Changers")  # builder.validate's issues say these
CARRY = ("jobs", "M", "T", "E", "R", "total", "purpose", "purpose_ok", "pipelines", "reason", "verified", "baggage",
         "confirmed", "world")


REMINDER_RX = re.compile(r"\([^)]*\)")
# "create" and not "creates": a token for you, not the one Beast Within gives its controller. The keywords make the
# token in their reminder text, which is stripped (Kaldra Compleat has none at all).
BODY_RX = re.compile(r"\bcreate\b[^.]*?\bcreature tokens?\b|\bcreate\b[^.]*?\b\d+/\d+ [^.]*?tokens?\b|"
                     r"token that's a copy of [^.]*creature|\bfor mirrodin!|"
                     r"\b(?:amass|incubate|fabricate|populate|myriad|embalm|eternalize|living weapon|job select)\b",
                     re.I)


def is_body(card):
    """A creature, or a nonland card that makes a creature token for you."""
    front = (card.get("type_line") or "").split("//")[0]
    if "Creature" in front:
        return True
    if "Land" in front:
        return False
    return bool(BODY_RX.search(REMINDER_RX.sub("", card.get("oracle_text") or "")))


def bodies(deck):
    return sum(e["qty"] for e in deck if e["slot"] != "land" and is_body(e["card"]))


def _standard(p):
    """A deck analyze_precons calls standard: no MTGO, collector duplicate, anthology, starter or Secret Lair."""
    return not (p["set_code"] in ("TD0", "CMA", "CM2", "SCD", "FDC", "SLD") or "MTGO" in p["name"]
                or "Collector" in p["name"])


@functools.lru_cache(maxsize=4)
def _wotc(cdb):
    """[(commanders, bodies, modern)] for every standard WotC precon; bodies counted on nonland cards."""
    con = db.connect()
    out = []
    for p in con.execute("SELECT deck_id, name, set_code, release_date, commanders FROM precons").fetchall():
        if not _standard(p):
            continue
        n = 0
        for r in con.execute("SELECT qty, board, oracle_id FROM precon_cards WHERE deck_id=?", (p["deck_id"],)):
            card = cdb.by_id.get(r["oracle_id"])
            if r["board"] == "commander" or not card or primary(cdb, card) == "land":
                continue
            n += r["qty"] if is_body(card) else 0
        out.append((tuple(json.loads(p["commanders"] or "[]")), n, (p["release_date"] or "")[:4] >= "2023"))
    con.close()
    return out


def _needs(cdb, card, partner=None):
    """engine.needs_bodies with the tribes analyze_commander would find."""
    text = " ".join([card.get("oracle_text") or "", (partner or {}).get("oracle_text") or ""])
    tribes = builder.text_tribes(cdb, text.replace(card["name"], ""))
    return engine.needs_bodies({"card": card, "partner": partner, "mechanics": ["tribal:" + t for t in tribes]})


@functools.lru_cache(maxsize=4)
def body_floor_n(cdb):
    """The 25th percentile of bodies in WotC's modern precons whose commander needs bodies."""
    counts = []
    for cmdrs, n, modern in _wotc(cdb):
        face = cdb.find(cmdrs[0]) if modern and cmdrs else None
        partner = cdb.find(cmdrs[1]) if face and len(cmdrs) > 1 else None
        if face and _needs(cdb, face, partner):
            counts.append(n)
    return int(round(statistics.quantiles(counts, n=4)[0]))  # exclusive, as analyze_precons.summarize


def wotc_bodies(cdb, names):
    """Bodies in each standard WotC precon led by one of these commanders."""
    names = set(names)
    return [n for cmdrs, n, _ in _wotc(cdb) if names & set(cmdrs)]


def body_floor(cdb, info):
    """None when the commander's text doesn't grow with creatures. Otherwise {"n", "kinds", "wotc", "warn_only"}:
    wotc is the fewest bodies one of its own WotC precons ran (None without one); below n, the floor only warns."""
    kinds = engine.needs_bodies(info)
    if not kinds:
        return None
    n = body_floor_n(cdb)
    own = wotc_bodies(cdb, info.get("names") or [info["card"]["name"]])
    low = min(own) if own else None
    return {"n": n, "kinds": kinds, "wotc": low, "warn_only": low is not None and low < n}


def body_line(cdb, info, deck):
    """The floor as one line for the sidebar and the CLI, or None when the commander has none."""
    floor = body_floor(cdb, info)
    if not floor:
        return None
    return ("Bodies %d; floor %d (the 25th percentile of WotC's modern precons whose commander needs creatures: %s)%s"
            % (bodies(deck), floor["n"], ", ".join(floor["kinds"]),
               "; WotC's own precon ran %d, so only a warning" % floor["wotc"] if floor["warn_only"] else ""))


def _body_detail(have, floor):
    out = ("Bodies %d (creatures and cards that make creature tokens for you) is under the floor of %d, the 25th "
           "percentile of WotC's modern precons whose commander needs creatures (%s)"
           % (have, floor["n"], ", ".join(floor["kinds"])))
    if floor["warn_only"]:
        out += ". WotC's own precon for this commander ran %d, so this is a warning, not a swap" % floor["wotc"]
    return out + "."


@functools.lru_cache(maxsize=1)
def _profiles():
    with open(PROFILES_PATH, encoding="utf-8") as f:
        return json.load(f)


def profile(key):
    """A target profile from data/profiles.json: "wotc" (the measured precon ranges), "b3" or "b4" (tuned)."""
    return _profiles()[key]


def state_profile(state):
    """The target a built deck is held to: its tuned profile once Tune ran on it, else None (WotC's ranges)."""
    t = state.get("tuned")
    return profile("b%d" % t["bracket"]) if t else None


def _range_name(profile):
    return "the %s range" % profile["label"] if profile and profile.get("ranges") else "WotC's range"


def ranges(model, profile=None):
    """{role: (low, high, median)}: a tuned profile's ranges, else WotC's modern p25-p75 as whole cards."""
    if profile and profile.get("ranges"):
        r = profile["ranges"]
        return {k: (r[k][0], r[k][1], (r[k][0] + r[k][1]) / 2) for k in _MODEL_KEYS}
    era = model["by_era"]["modern_2023_plus"]
    return {k: (math.ceil(era[m]["p25"] - 0.01), math.floor(era[m]["p75"] + 0.01), era[m]["median"])
            for k, m in _MODEL_KEYS.items()}


def is_basic(card):
    return "Basic" in (card.get("type_line") or "")


def is_tutor(cdb, card):
    """builder.validate's tutor: tagged tutor, and not a land fetcher (Cultivate is tagged tutor too)."""
    tags = cdb.tags.get(card.get("oracle_id"), set())
    return "tutor" in tags and "land-ramp" not in tags


def primary(cdb, card):
    if "oracle_id" not in card:  # a basic land built by builder._basics
        return "land" if is_basic(card) else "synergy"
    return roles.primary_role(cdb.roles(card))


def kind(cdb, e):
    """What a deck entry counts as: "lands" by slot, otherwise its card's primary role."""
    return "lands" if e["slot"] == "land" else primary(cdb, e["card"])


def counts(cdb, deck):
    out = collections.Counter()
    for e in deck:
        out[kind(cdb, e)] += e["qty"]
    return out


def total(info, deck):
    return 1 + (1 if info.get("partner") else 0) + sum(e["qty"] for e in deck)


def _cmd_names(info):
    return set(info.get("names") or []) | {c["name"] for c in (info.get("card"), info.get("partner")) if c}


def _bad_combos(info, deck, bracket, combos):
    if builder.BRACKET_RULES[bracket]["two_card_combos"]:
        return []
    have = {e["name"] for e in deck} | _cmd_names(info)
    return [c for c in combos or [] if builder.banned_combo(c, bracket) and set(c["cards"]) <= have]


def check(cdb, model, info, deck, bracket=2, combos=None, profile=None):
    """Every rule the deck breaks, as [{"rule", "detail"}]. Empty when it passes."""
    rules = builder.BRACKET_RULES[bracket]
    out = []
    n = total(info, deck)
    if n != 100:
        out.append({"rule": "100 cards", "detail": "The deck has %d cards, not 100." % n})
    names = collections.Counter()
    for e in deck:
        if not is_basic(e["card"]):
            names[e["name"]] += e["qty"]
    dupes = sorted(k for k, v in names.items() if v > 1)
    if dupes:
        out.append({"rule": "singleton", "detail": "More than one copy: %s." % ", ".join(dupes)})
    ci = set(info["color_identity"])
    off = [e["name"] for e in deck if not set(e["card"].get("color_identity") or "") <= ci]
    if off:
        out.append({"rule": "color identity", "detail": "Outside the commander's colors: %s." % ", ".join(off)})
    gcs = [e["name"] for e in deck if e["card"].get("game_changer")]
    if len(gcs) > rules["max_gc"]:
        out.append({"rule": "Game Changers", "detail": "%d Game Changers; bracket %d allows %d: %s."
                    % (len(gcs), bracket, rules["max_gc"], ", ".join(gcs))})
    tutors = [e["name"] for e in deck if e["slot"] != "land" and is_tutor(cdb, e["card"])]
    if len(tutors) > rules["max_tutors"]:
        out.append({"rule": "tutors", "detail": "%d tutors; at most %d: %s."
                    % (len(tutors), rules["max_tutors"], ", ".join(tutors))})
    for c in _bad_combos(info, deck, bracket, combos):
        out.append({"rule": "2-card combo", "detail": "2-card infinite combo: %s." % " + ".join(c["cards"])})
    floor = body_floor(cdb, info)
    if floor and bodies(deck) < floor["n"]:
        out.append({"rule": "bodies", "detail": _body_detail(bodies(deck), floor)})
    have = counts(cdb, deck)
    for role, (lo, hi, med) in ranges(model, profile).items():
        v = have[role]
        if not lo <= v <= hi:
            out.append({"rule": role, "detail": "%s %d is %s %s %d-%d (median %s)."
                        % (LABELS[role], v, "below" if v < lo else "above", _range_name(profile), lo, hi, med)})
    return out


def enforce(cdb, model, info, deck, candidates, bracket=2, max_price=None, never=(), keep=(), jobs=None, combos=None,
            recheck=None, stale=False, profile=None):
    """Fix what check() finds. candidates: pool entries ({name, card, score, ...}), best first: the first legal one
    is used (Precon passes its pool by score; Design mode passes Claude-scored, gate-passing cards first, so a fix
    never prefers an unscored EDHREC favourite). A role the pool has no legal card for comes from the whole card
    database, ranked by plain facts (WotC precon appearances, then EDHREC rank). jobs: Design mode's theme jobs; a
    card holding a job at or under its minimum is cut last. recheck(deck): asks Commander Spellbook again (None when it
    can't): after a combo fix, at the end if any fix added a card, and first when stale (cards went in after the last
    answer, e.g. pets). Returns (deck, fixes, warnings, combos)."""
    deck = [dict(e) for e in deck]
    rules = builder.BRACKET_RULES[bracket]
    cmd = _cmd_names(info)
    never = set(never)
    by_name, pool = {}, []
    text_hit = {c["name"] for c in candidates if c.get("text_match")}  # the precon pool: matches the commander's text
    trig = engine.read_trigger(info)
    # The cards the player cut by hand (a pick's "replaced") never come back through a rule fix.
    never |= {e["replaced"] for e in deck if e.get("tag") == "pick" and not e.get("pet") and e.get("replaced")}
    never |= {n for e in deck for n in e.get("cut_by_hand") or []}  # every cut in a chain of swaps on one slot
    for c in candidates:
        if c["name"] not in by_name and c["name"] not in cmd and c["name"] not in never:
            by_name[c["name"]] = c
            pool.append(c)
    rng = ranges(model, profile)
    db_pool = []  # filled on first need: every legal card, for a role the candidate pool lacks
    fixes = []

    def players(e):
        """The player's cards (pets, brief picks, cards swapped in by hand) and the commander: never cut."""
        return bool(e.get("pet") or e.get("forced")) or e.get("tag") == "pick" or e["name"] in cmd

    def protected(e):
        """players(), plus keep: what the caller protects (Design mode's concept cards)."""
        return players(e) or e["name"] in keep

    def staple(e):
        return (by_name.get(e["name"]) or {}).get("staple_rate", 0) >= STAPLE

    def strength(e):
        return e.get("score") or 0

    def plain(e):
        """A role card placed for its role alone: in a role slot, holding no theme job, not matching the
        commander's text and not firing its trigger."""
        return e["slot"] in builder.ROLE_SLOTS and not e.get("jobs") and e["name"] not in text_hit \
            and not engine.fires(e["card"], trig)[0]

    def legal_add(c, banned=()):
        card = c["card"]
        if c["name"] in banned or any(e["name"] == c["name"] for e in deck) or is_basic(card):
            return False
        if not builder.card_allowed(cdb, card, info, bracket, max_price):
            return False
        if card.get("game_changer") and sum(1 for e in deck if e["card"].get("game_changer")) >= rules["max_gc"]:
            return False
        if is_tutor(cdb, card) and sum(1 for e in deck if e["slot"] != "land" and is_tutor(cdb, e["card"])) \
                >= rules["max_tutors"]:
            return False
        return True

    def best(want, banned=()):
        """The best legal candidate whose primary role passes want(role)."""
        return next((c for c in pool if want(primary(cdb, c["card"])) and legal_add(c, banned)), None)

    def best_anywhere(role, banned=()):
        """best() for one counted role, then the card database: every card allowed here (colors, bracket, price),
        most WotC precon appearances first, then EDHREC rank. No popularity score, no AI."""
        hit = best(lambda r: r == role, banned)
        if hit or role in ("land", "lands"):
            return hit
        if not db_pool:
            seen = set(by_name) | cmd | never
            for card in cdb.by_id.values():
                if card["name"] not in seen and builder.card_allowed(cdb, card, info, bracket, max_price):
                    db_pool.append(card)
            db_pool.sort(key=lambda c: (-cdb.precon_appearances.get(c["oracle_id"], 0),
                                        c.get("edhrec_rank") or 10 ** 6))
        for card in db_pool:
            c = {"name": card["name"], "card": card, "score": 0,
                 "why": ["from the card database (the candidate pool had no %s card left)" % role,
                         "in %d WotC precons" % cdb.precon_appearances.get(card["oracle_id"], 0)]}
            if primary(cdb, card) == role and legal_add(c, banned):
                return c
        return None

    def unranged(role):
        return role not in RANGED and role != "land"

    def new_entry(c, slot, rule):
        e = {"name": c["name"], "qty": 1, "slot": slot, "card": c["card"], "score": round(c.get("score") or 0, 2),
             "why": "Rule fix (%s): %s" % (rule, "; ".join(c.get("why") or []) if isinstance(c.get("why"), list)
                                          else c.get("reason") or c.get("why") or "best legal card for the slot"),
             "rule_fix": rule}
        if "total" in c:
            e.update({k: c[k] for k in CARRY if k in c}, tag="design")
        return e

    def basic_entry(rule):
        add = builder._basics([e for e in deck if e["slot"] != "land"], info["color_identity"] or "C", 1, info)[0]
        for e in deck:
            if e["name"] == add["name"]:
                e["qty"] += 1
                return e["name"]
        deck.append(dict(add, why="Rule fix (%s): basic land" % rule, rule_fix=rule))
        return add["name"]

    def remove(i):
        e = deck[i]
        if e["qty"] > 1:
            deck[i] = dict(e, qty=e["qty"] - 1)
        else:
            deck.pop(i)
        return e

    def swap(i, add, slot, rule, detail):
        """Cut deck[i] (one copy) and add a candidate (or a basic when add is "basic")."""
        cut = remove(i)
        if add == "basic":
            name = basic_entry(rule)
        else:
            deck.insert(min(i, len(deck)), dict(new_entry(add, slot, rule), replaced=cut["name"]))
            name = add["name"]
        fixes.append({"rule": rule, "detail": detail, "cut": cut["name"], "add": name})

    def like_for_like(i, rule, detail, banned=()):
        """Replace deck[i] with the best legal card of the same primary role. Without one, a card that changes no
        count, if this card's role stays inside WotC's range without it. False when neither exists."""
        e = deck[i]
        if e["slot"] == "land":
            add = next((c for c in pool if primary(cdb, c["card"]) == "land" and legal_add(c, banned)), None)
            swap(i, add or "basic", "land", rule, detail)
            return True
        role = primary(cdb, e["card"])
        spare = unranged(role) or counts(cdb, deck)[role] - 1 >= rng[role][0]
        add = best_anywhere(role, banned) if role in RANGED else best(lambda r: r == role, banned)
        add = add or (best(unranged, banned) if spare else None)
        if not add:
            return False
        same = primary(cdb, add["card"]) == role and e["slot"] in builder.ROLE_SLOTS + ["synergy"]
        swap(i, add, e["slot"] if same else "synergy", rule, detail)
        return True

    # 1. Legality: duplicates, color identity, Game Changers, tutors.
    ci = set(info["color_identity"])
    seen = set()
    for e in list(deck):
        if is_basic(e["card"]):
            continue
        if e["qty"] > 1:
            e["qty"] = 1
            fixes.append({"rule": "singleton", "detail": "kept one copy of %s" % e["name"], "cut": e["name"],
                          "add": ""})
        dup = e["name"] in seen
        seen.add(e["name"])
        bad = "singleton" if dup else ("color identity" if not set(e["card"].get("color_identity") or "") <= ci
                                       else None)
        if bad and not (protected(e) and not dup):
            i = next(k for k, d in enumerate(deck) if d is e)
            like_for_like(i, bad, "%s: %s" % (bad, e["name"]))
    for rule, test, limit in (("Game Changers", lambda d: d["card"].get("game_changer"), rules["max_gc"]),
                              ("tutors", lambda d: d["slot"] != "land" and is_tutor(cdb, d["card"]),
                               rules["max_tutors"])):
        offenders = sorted((d for d in deck if test(d)), key=lambda d: (not protected(d), -strength(d)))
        for d in offenders[limit:]:
            if protected(d):
                continue
            i = next(k for k, x in enumerate(deck) if x is d)
            like_for_like(i, rule, "%s over the bracket's limit: %s" % (rule, d["name"]))

    # 2. 2-card infinite combos: cut the weakest piece that isn't the commander or a pet (a card a rule fix added
    # goes first), ask again. Runs once more at the end, since later fixes add cards too.
    banned = set()
    asked = [0]  # fixes before this index were in the deck Commander Spellbook last saw

    def ask():
        nonlocal combos
        found = recheck(deck)
        asked[0] = len(fixes)
        if found is not None:
            combos = found
        elif builder.COMBO_CHECK_SKIPPED not in (combos or []):  # say the new cards went unchecked
            combos = list(combos or []) + [builder.COMBO_CHECK_SKIPPED]
        return found

    def fix_combos():
        for _ in range(3):
            bad = _bad_combos(info, deck, bracket, combos)
            if not bad:
                return
            banned.update(n for c in bad for n in c["cards"])
            moved = False
            for c in bad:
                pieces = [i for i, e in enumerate(deck) if e["name"] in c["cards"] and not protected(e)]
                if not pieces:  # the code's concept protection (keep) gives way; the player's cards never do
                    pieces = [i for i, e in enumerate(deck) if e["name"] in c["cards"] and not players(e)]
                if pieces and all(n in {e["name"] for e in deck} | cmd for n in c["cards"]):
                    i = min(pieces, key=lambda i: (not deck[i].get("rule_fix"), strength(deck[i])))
                    moved = like_for_like(i, "2-card combo", "2-card infinite combo: %s" % " + ".join(c["cards"]),
                                          banned) or moved
            if not moved or not recheck or ask() is None:
                return
    if recheck and stale and not rules["two_card_combos"]:
        ask()
    elif recheck and not rules["two_card_combos"] and any(f["add"] for f in fixes):
        ask()  # step 1's legality swaps added cards Commander Spellbook hasn't seen
    fix_combos()

    # 3. 100 cards.
    while total(info, deck) < 100:
        add = None if counts(cdb, deck)["lands"] < rng["lands"][0] else best(unranged)
        if add:
            deck.append(new_entry(add, "synergy", "100 cards"))
        else:
            basic_entry("100 cards")
        fixes.append({"rule": "100 cards", "detail": "the deck was short", "cut": "",
                      "add": add["name"] if add else "basic land"})
    while total(info, deck) > 100:
        i = _victim(cdb, deck, protected, staple, strength, jobs)
        if i is None:
            break
        fixes.append({"rule": "100 cards", "detail": "the deck was long", "cut": remove(i)["name"], "add": ""})

    # 4. Role counts inside WotC's p25-p75, both directions.
    stuck = set()
    for _ in range(MAX_FIXES):
        have = counts(cdb, deck)
        out = [r for r in RANGED if r not in stuck and not rng[r][0] <= have[r] <= rng[r][1]]
        if not out:
            break
        role = out[0]
        lo, hi, _med = rng[role]
        detail = "%s %d %s %s %d-%d" % (LABELS[role], have[role], "below" if have[role] < lo else "above",
                                        _range_name(profile), lo, hi)
        if have[role] > hi:
            mine = [i for i, e in enumerate(deck) if kind(cdb, e) == role and not protected(e)]
            if role == "lands":
                order = lambda i: (staple(deck[i]), not is_basic(deck[i]["card"]), -deck[i]["qty"], strength(deck[i]))
            else:
                order = lambda i: (staple(deck[i]), not plain(deck[i]), strength(deck[i]))
            add = best(unranged)
            if not mine or not add:
                stuck.add(role)
                continue
            swap(min(mine, key=order), add, "synergy", role, detail)
        else:
            i = _victim(cdb, deck, protected, staple, strength, jobs)
            add = "basic" if role == "lands" else best_anywhere(role)
            if i is None or not add:
                stuck.add(role)
                continue
            swap(i, add, "land" if role == "lands" else role, role, detail)

    # 5. Bodies, for a commander whose text grows with creatures. Each swap is a non-body theme card out and a
    # body in, neither of them a counted role, so no range moves.
    floor = body_floor(cdb, info)
    while floor and not floor["warn_only"] and bodies(deck) < floor["n"]:
        i = _victim(cdb, deck, protected, staple, strength, jobs, lambda e: not is_body(e["card"]))
        add = next((c for c in pool if is_body(c["card"]) and unranged(primary(cdb, c["card"])) and legal_add(c)),
                   None) if i is not None else None
        if not add:
            break
        swap(i, add, "synergy", "bodies", _body_detail(bodies(deck), floor))

    # 6. Cards the steps above added haven't been through Commander Spellbook yet.
    if recheck and not rules["two_card_combos"] and any(f["add"] for f in fixes[asked[0]:]):
        if ask() is not None:
            fix_combos()
    return deck, fixes, check(cdb, model, info, deck, bracket, combos, profile), combos


def _victim(cdb, deck, protected, staple, strength, jobs, also=None):
    """The weakest theme card whose own role isn't counted, so cutting it moves no range. Cards holding a theme job
    at or under its minimum go last. also(entry) narrows the choice further."""
    held = collections.Counter(j for e in deck for j in e.get("jobs") or [])
    thin = {j["id"] for j in jobs or [] if held[j["id"]] <= j.get("min", 0)}
    cands = [i for i, e in enumerate(deck) if e["slot"] == "synergy" and not protected(e) and not staple(e)
             and kind(cdb, e) not in RANGED and (also is None or also(e))]
    if not cands:
        return None
    return min(cands, key=lambda i: (bool(set(deck[i].get("jobs") or []) & thin), strength(deck[i])))
