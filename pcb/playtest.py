"""The playtest's game engine (2026-10-19, spec docs/superpowers/specs/2026-10-19-playtest-design.md sections 8-10).

play() plays one seeded game of a compiled deck (pcb/simcards.py: one Sim per library position, plus the commanders)
against three modelled opponents and says what happened, turn by turn and card by card. Code only: no AI, no network,
no popularity input. Every number it uses is a hypothesis in data/playtest.json (data/playtest_model.json's fitted
values on top once calibrated), passed in as P.

How I play (spec s.8): my seat is drawn 0-3 (seat 0 skips its first draw). Keep 2-5 lands (a spell // land card
counts), else one free mulligan, then a London mulligan to 6. Each turn: untap, upkeep, draw, a land drop (the land
adding a color the hand needs; untapped when something castable needs the mana now, else a tapped one), then casts in
a fixed order: ramp while turn <= 6, the commander, bodies and token makers (biggest first; style "wide": token makers
first), engine permanents, one-shot draw when the hand is 3 or fewer or nothing else casts, the rest. Removal is held
for a blocker that would stop an attack, wipes for their rules, counterspells and protection for the opponents'
removal and wipes. Then {T} abilities on bodies that wouldn't deal more by attacking, planeswalkers' plus lines,
equipment and auras on the best evasive body they leave alive (one that pays off on its creature's death, Skullclamp,
only on a token it kills), combat (1 + up to 2 extra) against the opponent closest to dying, a second main phase
(casts, removal, mana sinks, Clues), end step, discard to 7. Identical tokens are one record with a count; a trigger
about a stack of them happens once per token.

The opponents (spec s.9) are rates, not decks: each card they see is removal or a wipe (WotC's counts, scaled by
kappa, the interaction scale), a creature (a blocker drawn from WotC's real creatures once P["blockers"] exists, else a
3/3 for 3) or nothing. A blocker enters once its owner can pay for it, one a turn, six at most; the table wears
blockers down. Removal is aimed at my best threat (or a noncreature engine, at WotC's share) a third of the time, more
when I'm clearly ahead; wipes come from turn 5 when I have 4+ bodies. Each opponent turn, the table's damage (the
mirror, P["mirror"][turn]) hits one random other player. I never die and nobody attacks me: my life only feeds
lifegain payoffs. An opponent is out at 0 life, 10 poison, 21 damage from one commander or a draw from an empty
library; the KO is mine when my deck caused at least half of what they lost on that axis.

What it can't play, by name: the stack and instant-speed tricks (held cards answer only removal and wipes aimed at
me), the opponents' threats and politics, sacrifice and other non-mana costs (those activations are skipped), copies,
theft, recursion, tutors, loyalty, blockers' abilities (only power, toughness and flying/reach), exact conditions (a
conditional trigger happens half the time, a conditional static holds from turn 6: hypotheses in data/playtest.json),
and "the chosen type" beyond one type: the commander's creature type with the most cards in the deck.

Randomness (spec s.8, s.12): independent streams random.Random(seed * 16 + k): 0 shuffles, 1 my choices, 2-4 the
opponents. The library is a permutation of deck positions and no tie is broken by name, so a swap that puts a new card
at the cut card's position leaves every game identical until that card is drawn. Never hash(), never the clock.

play(lib, cmdrs, P, seed, style="")   one game -> GameLog dict (keys below)
run(lib, cmdrs, P, seed_set, style="", n=None)   the games of seed set "A" / "B" / "C" / "D" (P["seeds"]: [base, games])
on_pace(ko1, end, pace), too_fast(end, bracket)   the user's pace rule and the bracket's floor (review.GAME_TURNS)
summarize(logs, pace=None)            pass share with a Wilson 95% interval, medians, shares, interaction received
pace_for(state_or_key, P=None)        the pace a deck is held to: the user's rule, or bracket 3/4's inferred one
target(P, state=None, override=None)  the share of games on pace a deck must reach: WotC's p25 deck's by default
target_words(P, override=None)        the target as the panel says it ("as good as 3 in 4 WotC precons (87% ...)")
signature(deck)                       a short hash of the decklist, to tell when a stored playtest is stale

P may also carry "pace_key" ("wotc", "b3", "b4"; default "wotc") and "bracket" (default 2) for a game's on_pace and
too_fast flags.

GameLog: {"seed", "ko1" (the turn my deck knocked out its first opponent, or None), "end" (the turn the last opponent
went out, any cause, or None by the turn cap), "on_pace", "too_fast", "seat", "mulligans", "outs" ([turn, cause, mine]
per opponent out), "ko_causes" (causes of my KOs: combat, drain, burn, commander, poison, mill), "received" ({"removal",
"wipes"} that resolved against me), "turns": one dict per round, "cards": {name: {"drawn" (turn it first reached my
hand, 0 = the opening hand), "cast", "turn_cast", "stuck" (my turns it ended in hand), "damage", "cards" (drawn by
it), "mana" (made by it), "tokens", "gone" (turn it left the battlefield)}} for the cards I saw}.
A round's dict: "t", "lands", "mana" (from lands, rocks and dorks), "spent" (of that), "hand" (at the end of my turn),
"spells", "castable", "color_blocked" (nonland cards in hand at the start of my main phase; affordable; affordable by
amount but not by colors), "drop" (a land played from hand), "blockers" (opponents' blockers as my turn starts),
"bodies", "power" (at the end of my turn), "damage" (all my damage and life loss to opponents), "combat" (combat
damage through), "blocked" (attacking power that was blocked), "milled", "fires" (my commanders' triggers and
activations), "cmdr_out", "drew" (cards drawn, the draw step included), "threats" (creatures and token makers cast),
"discarded", "cast" (names), "wiped", "removed", "lost_power" and "cmdr_removed" (to the opponents' removal and wipes
this round), "life".
"""
import collections
import hashlib
import math
import random
import statistics

from . import builder, review, simcards
from .simcards import (CHOSEN, DEATHTOUCH, DEFENDER, DOUBLE_STRIKE, EVERY_TYPE, FIRST_STRIKE, FLYING, HASTE,
                       HEXPROOF, INDESTRUCTIBLE, INFECT, LIFELINK, MENACE, NONTOKEN, ONCE, TRAMPLE, UNBLOCKABLE,
                       VIGILANCE)

EVASIVE = FLYING | UNBLOCKABLE | MENACE
_EMPTY = frozenset()
_C = frozenset("C")
_CREATURE = frozenset({"creature"})
_BASIC_NAMES = frozenset(builder.BASICS.values()) | {"Snow-Covered " + n for n in builder.BASICS.values()}
_POS = frozenset({"artifact", "enchantment", "land", "planeswalker", "instant", "sorcery", "battle", "creature",
                  "equipment", "aura", "vehicle", "treasure", "food", "clue"})
_COLOR_WORDS = {"white": "W", "blue": "U", "black": "B", "red": "R", "green": "G"}
_QUAL = frozenset({"token", "legendary", "noncreature", "nonland", "colorless", "multicolored"}) | set(_COLOR_WORDS)
_NOT_SUBJECT = {NONTOKEN, ONCE, CHOSEN, "hand", "opponent", "permanent", "spell", "card"}
_CAUSES = ("combat", "drain", "burn")  # my ways to take life, in the order ties go
_MODAL_PREF = ("removal", "draw", "tokens", "drain", "burn", "counters", "mill", "treasure", "land", "mana", "pump",
               "grant", "extra_combat", "gain", "poison")
_HELD = {"removal", "wipe", "burn", "counter", "protect"}
_COMBAT_ONLY = {"pump", "grant", "extra_combat", "anthem"}
_ENGINE = {"draw", "drain", "tokens", "mill", "burn", "counters", "treasure", "extra_combat", "poison", "gain"}
_OWN_WHENS = {"etb", "spell", "self_attack", "self_hit", "self_dies", "eq_attack", "eq_hit", "eq_dies"}
# per-card stats, a list while the game runs
DRAWN, CAST, TURN_CAST, STUCK, DAMAGE, CARDS, MANA, TOKENS, GONE = range(9)
_STAT_KEYS = ("drawn", "cast", "turn_cast", "stuck", "damage", "cards", "mana", "tokens", "gone")


# ------------------------------------------------------------------------------------------------ card plans
class _Plan:
    """What the engine reads from one Sim, once: its timing table, statics, {T} mana ability, activations and how it
    is cast. Shared by every game (read only). Also a matching entity (types, ctypes, legendary, colors) for cast and
    land triggers."""
    __slots__ = ("sim", "name", "land", "creature", "perm", "landface", "landlike", "fetch", "etapped", "cmc",
                 "generic", "pips", "x", "cost", "colors", "types", "ctypes", "legendary", "basic", "colorset", "when",
                 "statics", "mana", "acts", "loyal", "equip", "aura", "ramp", "tokens", "threat_ab", "held", "answer",
                 "answer_wipe", "rem", "wipe", "combat", "engine", "cls", "late", "rewards", "body")
    token = False
    cmdr = -1


def _int(amount):
    return amount if isinstance(amount, int) else 1


def _build(sim):
    p = _Plan()
    p.sim, p.name = sim, sim.name
    p.land, p.creature, p.perm = sim.land, sim.creature, sim.perm
    p.landface = _plan(sim.mdfc_land) if sim.mdfc_land is not None else None
    p.landlike = sim.land or sim.mdfc_land is not None
    p.fetch, p.etapped = sim.fetch, sim.etapped
    p.cmc, p.generic, p.pips, p.x = sim.cmc, sim.generic, dict(sim.pips), sim.x
    p.cost = sim.generic + sum(sim.pips.values())
    p.colors = frozenset(c for c in sim.pips if c != "C")
    p.types, p.ctypes, p.legendary = sim.types, sim.ctypes, sim.legendary
    p.basic = sim.land and sim.name in _BASIC_NAMES
    p.colorset = (sim.land_colors or _C) if sim.land else None
    p.body = sim.body
    when, modal, statics, acts, loyal = {}, {}, [], [], []
    mana = None
    for a in sim.abilities:
        w = a.when
        if w == "static":
            if a.effect in ("anthem", "grant", "reduce", "equip") or (a.effect == "land" and a.extra.get("extra_drop")):
                statics.append(a)
            continue
        if w == "act":
            c = a.extra["cost"]
            if c["sac"] or c["other"]:
                continue  # sacrifice and other non-mana costs aren't paid: the activation is skipped
            if c["loyalty"] is not None:
                loyal.append(a)
            elif a.effect == "mana":
                if c["tap"] and not (c["generic"] or c["pips"] or c["x"]):
                    if mana is None or _int(a.amount) > _int(mana.amount):
                        mana = a
            else:
                acts.append(a)
            continue
        if a.extra.get("modal") == "one":
            modal.setdefault(w, []).append(a)
        else:
            when.setdefault(w, []).append(a)
    for w, alts in modal.items():
        when.setdefault(w, []).append(tuple(alts) if len(alts) > 1 else alts[0])
    p.when = {w: tuple(v) for w, v in when.items()}
    p.statics, p.mana, p.acts, p.loyal = tuple(statics), mana, tuple(acts), tuple(loyal)
    p.equip = next((a for a in statics if a.effect == "equip"), None)
    p.aura = bool(p.equip and p.equip.extra.get("aura"))
    now = [a for a in sim.abilities if a.when in ("spell", "etb")]
    effs = {a.effect for a in sim.abilities}
    p.ramp = (mana is not None or any(a.effect in ("mana", "land", "treasure") for a in now)
              or any(a.effect == "reduce" or a.extra.get("extra_drop") for a in statics))
    p.tokens = "tokens" in effs
    p.threat_ab = bool(sim.abilities)
    spell = [a for a in sim.abilities if a.when == "spell"]
    spell_effs = {a.effect for a in spell}
    counters = [a for a in spell if a.effect == "counter" and a.extra.get("only") != "creature"]
    protect = [a for a in spell if a.effect == "protect"]
    p.answer = bool(counters or protect)
    p.answer_wipe = bool(counters or any(a.extra.get("team") for a in protect))
    p.wipe = next((a for a in now if a.effect == "wipe"), None)  # a wipe is never cast without its rule
    p.held = p.wipe is not None or (not sim.perm and bool(spell_effs) and spell_effs <= _HELD)
    p.rem = tuple(a for a in spell if a.effect in ("removal", "burn")) if p.held and p.wipe is None else ()
    p.combat = not sim.perm and bool(spell_effs) and spell_effs <= _COMBAT_ONLY
    p.engine = (sim.perm and not sim.creature and not sim.land
                and (bool(statics) or any(a.effect in _ENGINE for a in sim.abilities
                                          if a.when not in ("spell", "etb"))))
    p.rewards = any(a.when in ("attack", "hit", "self_attack", "self_hit") for a in sim.abilities)
    if sim.land or p.held:
        p.cls = p.late = None
    else:
        p.late = (2 if sim.creature or p.tokens else 3 if sim.perm and sim.abilities else
                  4 if not sim.perm and "draw" in spell_effs else 5)
        p.cls = 0 if p.ramp else p.late
    return p


_PLANS = {}


def _plan(sim):
    """A Sim's plan, cached by identity (the Sim is kept alive with it, so its id is never reused)."""
    hit = _PLANS.get(id(sim))
    if hit is not None and hit[0] is sim:
        return hit[1]
    if len(_PLANS) > 100000:
        _PLANS.clear()
    p = _build(sim)
    _PLANS[id(sim)] = (sim, p)
    return p


def _tribe(lib, cmdrs):
    """"The chosen type": the commanders' creature type with the most creature cards in the library (any creature
    type when the commanders have none); ties to the alphabetically first."""
    cands = {t for c in cmdrs for t in c.types if c.creature and t != EVERY_TYPE}
    counts = collections.Counter()
    for s in lib:
        if s.creature:
            for t in s.types:
                if t != EVERY_TYPE and (t in cands or not cands):
                    counts[t] += 1
    if not counts:
        return frozenset(sorted(cands)[:1])
    best = max(counts.values())
    return frozenset({min(t for t, n in counts.items() if n == best)})


def _deck(lib, cmdrs):
    return [_plan(s) for s in lib], [_plan(s) for s in cmdrs], _tribe(lib, cmdrs)


# ------------------------------------------------------------------------------------------------ matching
_MATCHERS = {}


def _matcher(subject, tribe):
    key = (subject, tribe)
    m = _MATCHERS.get(key)
    if m is None:
        s = set(subject)
        types = set(tribe) if CHOSEN in s else set()
        nontoken = NONTOKEN in s
        s -= _NOT_SUBJECT
        pos, quals = s & _POS, s & _QUAL
        types |= s - _POS - _QUAL
        m = (nontoken, frozenset(types), frozenset(pos), tuple(sorted(quals)))
        if len(_MATCHERS) > 20000:
            _MATCHERS.clear()
        _MATCHERS[key] = m
    return m


class _Theirs:
    """An opponent's creature as a trigger subject: a nontoken creature with no known types."""
    types, ctypes, token, legendary, colors = _EMPTY, _CREATURE, False, False, _EMPTY


_THEIRS = _Theirs()


# ------------------------------------------------------------------------------------------------ board
class _Body:
    """A creature on my battlefield; identical tokens stack as one record with a count (n)."""
    __slots__ = ("plan", "name", "n", "bp", "bt", "ctr", "kw0", "types", "ctypes", "token", "legendary", "colors",
                 "cmdr", "sick", "tapped", "eot_p", "eot_t", "eot_kw", "eq", "p", "t", "kw")

    def __init__(self, plan, name, n, bp, bt, kw0, types, ctypes, token, legendary=False, colors=_EMPTY, cmdr=-1):
        self.plan, self.name, self.n, self.bp, self.bt, self.kw0 = plan, name, n, bp, bt, kw0
        self.types, self.ctypes, self.token, self.legendary, self.colors, self.cmdr = (
            types, ctypes, token, legendary, colors, cmdr)
        self.ctr = self.eot_p = self.eot_t = self.eot_kw = 0
        self.sick, self.tapped, self.eq = True, False, []
        self.p, self.t, self.kw = bp, bt, kw0

    def copy1(self):
        b = _Body(self.plan, self.name, 1, self.bp, self.bt, self.kw0, self.types, self.ctypes, self.token,
                  self.legendary, self.colors, self.cmdr)
        b.ctr, b.eot_p, b.eot_t, b.eot_kw = self.ctr, self.eot_p, self.eot_t, self.eot_kw
        b.sick, b.tapped, b.p, b.t, b.kw = self.sick, self.tapped, self.p, self.t, self.kw
        return b


class _Perm:
    """A noncreature permanent on my battlefield (on: the body an equipment or aura is attached to)."""
    __slots__ = ("plan", "name", "on", "tapped", "used", "cmdr", "types", "ctypes", "legendary", "colors")
    token = False

    def __init__(self, plan, cmdr=-1):
        self.plan, self.name, self.on, self.tapped, self.used, self.cmdr = plan, plan.name, None, False, False, cmdr
        self.types, self.ctypes, self.legendary, self.colors = plan.types, plan.ctypes, plan.legendary, plan.colors


def _ukey(u):
    """Pay from the narrowest mana first; a creature's mana last (tapping it means it can't attack)."""
    return len(u[0]), isinstance(u[1], _Body)


def _first(u):
    return u[0] if type(u) is tuple else u


def _rank(b):
    """The best body for equipment, an aura or a one-target pump: evasive, nontoken, then power."""
    return bool(b.kw & EVASIVE), not b.token, b.p


# ------------------------------------------------------------------------------------------------ the game
class _Game:
    def __init__(self, deck, P, seed, style):
        plans, cplans, tribe = deck
        E, O = P["engine"], P["opponents"]
        self.P, self.seed, self.style = P, seed, style
        self.plans, self.cplans, self.tribe = plans, cplans, tribe
        self.rs = random.Random(seed * 16)
        self.rm = random.Random(seed * 16 + 1)
        self.ro = [random.Random(seed * 16 + 2 + k) for k in range(3)]
        self.max_turn = P["max_turn"]
        self.keep, self.hand_size, self.hand_max = E["keep_lands"], E["hand"], E["hand_max"]
        self.mdfc_below, self.ramp_until, self.draw_hand_max = E["mdfc_land_below"], E["ramp_until"], E["draw_hand_max"]
        self.trade_min, self.ow_blockers = E["trade_min_power"], E["one_sided_wipe_blockers"]
        self.sw_blockers, self.sw_power = E["wipe_blockers"], E["wipe_my_power_below"]
        self.max_extra, self.max_depth, self.cap = E["extra_combats"], E["depth"], E["bodies"]
        self.cond_p, self.cond_from, self.swarm, self.pump_max = (E["cond_p"], E["cond_static_from"], E["swarm"],
                                                                  E["pump_repeats"])
        k = P["kappa"]
        self.O = O
        self.p_rem = k * O["removal_per99"] / 99
        self.p_rw = self.p_rem + k * O["wipe_per99"] / 99
        self.p_rwc = self.p_rw + O["creature_per99"] / 99
        self.blocker_table = [tuple(b) for b in (P.get("blockers") or [E["default_blocker"]])]
        self.mirror = P.get("mirror") or []
        # me
        self.t = 0
        self.lands, self.bodies, self.perms, self.hand, self.lib, self.pool = [], [], [], [], [], []
        self.nb = self.treasure = self.clues = self.spent = self.drawn_turn = self.extra = self.open = 0
        self.drops = self.drops_static = self.depth = 0
        self.life = O["life"]
        self.zone, self.tax = [True] * len(cplans), [0] * len(cplans)
        self.idx, self.idx_dirty, self.dirty = {}, True, True
        self.anthems, self.grants, self.reducers = [], [], []
        self.once = set()
        self.in_main = self.mine = False
        self.floating = []
        self.attackers = None
        self.stats = {}
        self.over = False
        self.ko1 = self.end = None
        self.ko_causes, self.outs, self.turns = [], [], []
        self.received = {"removal": 0, "wipes": 0}
        self.cur = None
        # the opponents
        self.olife = [O["life"]] * 3
        self.ome = [[0, 0, 0] for _ in range(3)]  # life lost to my combat, drain, burn
        self.otab = [0] * 3                        # life lost to the table
        self.opois = [0] * 3
        self.ocmd = [[0] * len(cplans) for _ in range(3)]
        self.olib, self.omill, self.odrawn = [O["library"]] * 3, [0] * 3, [0] * 3
        self.orem, self.owipe = [0] * 3, [0] * 3
        self.opend, self.oboard = [[] for _ in range(3)], [[] for _ in range(3)]
        self.out = [None] * 3

    # ---------------------------------------------------------------- the game
    def play(self):
        self.seat = self.rm.randrange(4)
        self._opening()
        for o in range(3):
            for _ in range(self.hand_size):
                self._opp_card(o)
        seats = [s for s in range(4) if s != self.seat]
        for t in range(1, self.max_turn + 1):
            self.t = t
            self._new_round()
            for s in range(4):
                if s == self.seat:
                    self._my_turn(t == 1 and s == 0)
                else:
                    o = seats.index(s)
                    if self.out[o] is None:
                        self._opp_turn(o, t == 1 and s == 0)
                if self.over:
                    break
            self.turns.append(self.cur)
            if self.over:
                break
        return self._log()

    def _log(self):
        P = self.P
        pace = P["pace"][P.get("pace_key") or "wotc"]
        cards = {name: dict(zip(_STAT_KEYS, st)) for name, st in self.stats.items()}
        return {"seed": self.seed, "ko1": self.ko1, "end": self.end, "on_pace": on_pace(self.ko1, self.end, pace),
                "too_fast": too_fast(self.end, P.get("bracket") or 2), "seat": self.seat,
                "mulligans": self.mulligans, "outs": self.outs, "ko_causes": self.ko_causes,
                "received": dict(self.received), "turns": self.turns, "cards": cards}

    def _new_round(self):
        self._fresh()
        self.cur = {"t": self.t, "lands": len(self.lands), "mana": 0, "spent": 0, "hand": len(self.hand),
                    "spells": 0, "castable": 0, "color_blocked": 0, "drop": False, "blockers": 0,
                    "bodies": self.nb, "power": self._power(), "damage": 0, "combat": 0, "blocked": 0, "milled": 0,
                    "fires": 0, "cmdr_out": False, "drew": 0, "threats": 0, "discarded": 0, "cast": [],
                    "wiped": False, "removed": 0, "lost_power": 0, "cmdr_removed": 0, "life": self.life}

    def _stat(self, name):
        st = self.stats.get(name)
        if st is None:
            st = self.stats[name] = [None, 0, None, 0, 0, 0, 0, 0, None]
        return st

    def _opening(self):
        """Keep 2-5 lands; else one free mulligan, then a London mulligan to 6 (bottom the highest mana value spell,
        or a land when 5+ of the 7 are lands). Ties go to the card earlier in the hand, never to a name."""
        plans, lo, hi, size = self.plans, self.keep[0], self.keep[1], self.hand_size
        n = len(plans)
        for attempt in range(3):
            order = list(range(n))
            self.rs.shuffle(order)
            hand = order[:size]
            lands = sum(1 for i in hand if plans[i].landlike)
            if attempt < 2 and lo <= lands <= hi:
                break
        self.mulligans = attempt
        rest = order[size:]
        if attempt == 2 and hand:
            spells = [i for i in hand if not plans[i].landlike]
            if lands >= 5 or not spells:
                pick = next(i for i in hand if plans[i].landlike)
            else:
                pick = max(spells, key=lambda i: plans[i].cmc)
            self._stat(plans[pick].name)[DRAWN] = 0  # drawn into the seven, then put on the bottom
            hand.remove(pick)
            rest.append(pick)
        self.hand = [plans[i] for i in hand]
        for p in self.hand:
            st = self._stat(p.name)
            if st[DRAWN] is None:
                st[DRAWN] = 0
        self.lib = [plans[i] for i in reversed(rest)]  # the top of the library is the end of the list

    # ---------------------------------------------------------------- my turn
    def _my_turn(self, first):
        cur = self.cur
        self.mine = True
        for ln in self.lands:
            ln[1] = False
        for b in self.bodies:
            b.sick = b.tapped = False
        for pm in self.perms:
            pm.tapped = pm.used = False
        self.once.clear()
        self._merge_stacks()
        self.drawn_turn = self.spent = 0
        self._fresh()
        self.drops = 1 + self.drops_static
        cur["blockers"] = sum(len(bd) for bd in self.oboard)
        self._fire_simple("upkeep")
        if not first:
            self._draw(1, None)
        if self.over:
            return
        self._land_drop()
        self.in_main = True
        self._fresh()
        self.pool = self._pool()
        if self.floating:
            self.pool += self.floating
            self.pool.sort(key=_ukey)
            self.floating = []
        cur["mana"] = sum(1 for u in self.pool if u[1] != 0)
        self._measure()
        self._cast_loop(True)
        self._interact()
        self._activate()
        self._equip_all()
        self._pumps()
        if not self.over:
            self.extra = 0
            self._combat()
            n = 0
            while self.extra > 0 and n < self.max_extra and not self.over:
                self.extra -= 1
                n += 1
                for b in self.bodies:
                    b.tapped = False
                self._combat()
        if not self.over:
            self._land_drop()
            self._cast_loop(False)
            self._interact()
            self._sinks()
            self._equip_all()
        self.in_main = False
        if not self.over:
            self._fire_simple("end")
        self.mine = False
        if len(self.hand) > self.hand_max:
            self._discard(len(self.hand) - self.hand_max)
        for b in self.bodies:
            if b.eot_p or b.eot_t or b.eot_kw:
                b.eot_p = b.eot_t = b.eot_kw = 0
                self.dirty = True
        self.open = len(self.pool) + self.treasure
        self.pool = []
        cur["spent"] = self.spent
        cur["lands"], cur["hand"], cur["bodies"] = len(self.lands), len(self.hand), self.nb
        cur["power"] = self._power()
        cur["cmdr_out"] = cur["cmdr_out"] or any(x.cmdr >= 0 for x in self.bodies) or any(
            x.cmdr >= 0 for x in self.perms)
        cur["life"] = self.life
        for p in self.hand:
            if not p.land:
                self._stat(p.name)[STUCK] += 1

    def _measure(self):
        """At the start of my main phase: nonland cards in hand, how many the turn's mana pays for, and how many it
        pays for by amount but not by colors."""
        spells = castable = blocked = 0
        total = len(self.pool) + self.treasure
        for p in self.hand:
            if p.land:
                continue
            spells += 1
            g, pips = self._cost(p, None)
            if g + p.cost - p.generic > total:
                continue
            if self._pay(g, pips) is None:
                blocked += 1
            else:
                castable += 1
        cur = self.cur
        cur["spells"], cur["castable"], cur["color_blocked"] = spells, castable, blocked

    # ---------------------------------------------------------------- lands and mana
    def _land_drop(self):
        while self.drops > 0 and not self.over:
            lands = [p for p in self.hand if p.land]
            face = False
            if not lands and len(self.lands) < self.mdfc_below:
                lands = [p for p in self.hand if p.landface is not None]
                face = True
            if not lands:
                return
            missing = self._missing()
            needs_now = self._needs_untapped()

            def key(p):
                f = p.landface if face else p
                adds = (1 if missing else 0) if f.fetch else len(f.colorset & missing) if missing else 0
                tapped = f.etapped or f.fetch
                return -adds, (tapped if needs_now else not tapped)

            pick = min(lands, key=key)  # the first of the best: hand order breaks ties
            self.hand.remove(pick)
            self.drops -= 1
            self.cur["drop"] = True
            land = pick.landface if face else pick
            if land.fetch:
                self._land_in(land, True)
                for i in range(len(self.lands) - 1, -1, -1):  # sacrificed for a basic of a missing color, tapped
                    if self.lands[i][0] is land:
                        del self.lands[i]
                        break
                b = self._search_basic(missing)
                if b is not None:
                    self._land_in(b, True)
            else:
                self._land_in(land, land.etapped)

    def _missing(self):
        """Colors the hand and the commanders in the command zone need that no land or rock of mine makes."""
        need = set()
        for p in self.hand:
            if not p.land:
                need |= p.colors
        for i, c in enumerate(self.cplans):
            if self.zone[i]:
                need |= c.colors
        if not need:
            return _EMPTY
        have = set()
        for ln in self.lands:
            have |= ln[0].colorset
        for pm in self.perms:
            if pm.plan.mana is not None:
                have |= pm.plan.mana.extra.get("colors") or _C
        return frozenset(need - have)

    def _needs_untapped(self):
        """Something in hand (or a commander) costs exactly one more than the mana I have now."""
        have = sum(1 for ln in self.lands if not ln[1]) + sum(
            _int(pm.plan.mana.amount) for pm in self.perms if pm.plan.mana is not None)
        for p in self.hand:
            if not p.land and p.cost == have + 1:
                return True
        for i, c in enumerate(self.cplans):
            if self.zone[i] and c.cost + self.tax[i] == have + 1:
                return True
        return False

    def _search_basic(self, want):
        """The topmost basic land in my library that makes a wanted color (any basic when none does), removed."""
        lib = self.lib
        fallback = None
        for i in range(len(lib) - 1, -1, -1):
            p = lib[i]
            if p.basic:
                if not want or p.colorset & want:
                    del lib[i]
                    return p
                if fallback is None:
                    fallback = i
        if fallback is not None:
            return lib.pop(fallback)
        return None

    def _land_in(self, plan, tapped):
        self.lands.append([plan, tapped])
        if not tapped and self.in_main:
            self.pool.append((plan.colorset, None))
            self.pool.sort(key=_ukey)
            self.cur["mana"] += 1
        self.dirty = True  # land counts can size things
        self._fire_simple("landfall")

    def _pool(self):
        """One color set per mana unit I can make this turn: untapped lands, rocks, dorks without summoning
        sickness. A unit is (colors, source): None for a land or rock, the body for a dork, 0 for floating mana."""
        units = [(ln[0].colorset, None) for ln in self.lands if not ln[1]]
        for pm in self.perms:
            m = pm.plan.mana
            if m is not None and not pm.tapped:
                k = self._amt(m.amount)
                units += [(m.extra.get("colors") or _C, None)] * k
                self._stat(pm.name)[MANA] += k
        for b in self.bodies:
            m = b.plan.mana if b.plan is not None else None
            if m is not None and not b.tapped and (not b.sick or b.kw & HASTE):
                k = self._amt(m.amount)
                units += [(m.extra.get("colors") or _C, b)] * k
                self._stat(b.name)[MANA] += k
        units.sort(key=_ukey)
        return units

    def _cost(self, plan, ci):
        g = plan.generic
        if self.reducers:
            g = max(0, g - self._reduction(plan))
        if ci is not None:
            g += self.tax[ci]
        return g, plan.pips

    def _reduction(self, plan):
        r = 0
        for a in self.reducers:
            if a.extra.get("cond") and self.t < self.cond_from:
                continue
            if self._fits(a.subject, plan, False):
                r += self._amt(a.amount)  # a count too: Magnus the Red, {1} less for each creature token
        return r

    def _pay(self, generic, pips, treasure=True):
        """(rest of the pool, Treasures left, units used) or None. Colored pips take the narrowest source that makes
        the color (a Treasure when none does), generic takes what's left, then Treasures."""
        rest = self.pool[:]
        tr = self.treasure if treasure else 0
        used = []
        for col, n in pips.items():
            for _ in range(n):
                for i, u in enumerate(rest):
                    if col in u[0]:
                        used.append(u)
                        del rest[i]
                        break
                else:
                    if tr <= 0:
                        return None
                    tr -= 1
        if generic > len(rest) + tr:
            return None
        use = min(generic, len(rest))
        used += rest[:use]
        tr -= generic - use
        return rest[use:], (tr if treasure else self.treasure), used

    def _commit(self, paid, spend_all=False):
        rest, tr, used = paid
        if spend_all:
            used, rest = used + rest, []
        self.pool, self.treasure = rest, tr
        for u in used:
            if u[1] != 0:
                self.spent += 1
                if u[1] is not None:
                    u[1].tapped = True

    # ---------------------------------------------------------------- casting
    def _cast_loop(self, precombat):
        while not self.over and (self._cast_one(precombat, False) or self._cast_one(precombat, True)):
            pass

    def _cast_one(self, precombat, last_resort):
        """Cast the first card the priority order allows and the mana pays for. A draw spell waits until the hand is
        small or nothing else casts (last_resort)."""
        t, wide = self.t, self.style == "wide"
        opts = []
        ready = None
        if self.bodies and any(p.aura for p in self.hand):
            self._fresh()  # before the loop: a death in _fresh can draw or discard
        for i, p in enumerate(self.hand):
            cls = p.cls
            if cls is None:
                continue
            if cls == 0 and t > self.ramp_until:
                cls = p.late
            if cls == 4 and not last_resort and len(self.hand) > self.draw_hand_max:
                continue
            if p.aura and (not self.bodies or self._equip_target(p) is None):
                continue  # an aura needs a body it leaves alive (+2/-1 on an X/1 would kill it)
            if p.combat:
                if ready is None:
                    ready = precombat and any(not b.sick or b.kw & HASTE for b in self.bodies)
                if not ready:
                    continue
            opts.append(((cls, 0 if wide and p.tokens else 1, -p.cmc, i), p, None))
        for ci, c in enumerate(self.cplans):
            if self.zone[ci]:
                opts.append(((1, 1, -c.cmc, -1 - ci), c, ci))
        if not opts:
            return False
        opts.sort(key=lambda o: o[0])
        for _, p, ci in opts:
            g, pips = self._cost(p, ci)
            paid = self._pay(g, pips)
            if paid is None:
                continue
            if p.x:
                xval = len(paid[0])
                if xval < 1:
                    continue
                self._commit(paid, spend_all=True)
            else:
                xval = 0
                self._commit(paid)
            self._cast(p, ci, xval)
            return True
        return False

    def _cast(self, plan, ci, xval):
        t, cur = self.t, self.cur
        cur["cast"].append(plan.name)
        st = self._stat(plan.name)
        st[CAST] += 1
        if st[TURN_CAST] is None:
            st[TURN_CAST] = t
        if plan.creature or plan.tokens:
            cur["threats"] += 1
        if ci is None:
            self.hand.remove(plan)
        else:
            self.zone[ci] = False
            self.tax[ci] += 2
        lst = self._idx().get("cast")
        if lst:
            for src, u in lst:
                a = _first(u)
                if self._fits(a.subject, plan, False):
                    self._run(u, src)
        if plan.creature:
            sim = plan.sim
            b = _Body(plan, plan.name, 1, sim.power, sim.tough, sim.kw, plan.types, plan.ctypes, False,
                      plan.legendary, plan.colors, -1 if ci is None else ci)
            self._enter_body(b, xval)
        elif plan.perm:
            self._enter_perm(_Perm(plan, -1 if ci is None else ci), xval)
        else:
            for u in plan.when.get("spell", ()):
                self._run(u, plan, xval=xval)

    def _enter_body(self, b, xval=0):
        self.bodies.append(b)
        self.nb += b.n
        self.dirty = True
        if b.plan is not None:
            self.idx_dirty = True
            for u in b.plan.when.get("etb", ()):
                self._run(u, b, body=b, xval=xval)
        self._enters(b, b.n, True)

    def _enter_perm(self, pm, xval=0):
        plan = pm.plan
        self.perms.append(pm)
        self.idx_dirty = self.dirty = True
        if self.in_main and plan.mana is not None:  # a rock taps the turn it comes in
            k = self._amt(plan.mana.amount)
            self.pool += [(plan.mana.extra.get("colors") or _C, None)] * k
            self.pool.sort(key=_ukey)
            self._stat(pm.name)[MANA] += k
            self.cur["mana"] += k
        if plan.aura and self.bodies:
            self._fresh()
            b = self._equip_target(plan)
            if b is not None:
                self._attach(pm, b)
        for u in plan.when.get("etb", ()):
            self._run(u, pm, xval=xval)
        self._enters(pm, 1, False)

    def _attach(self, pm, b):
        if b.n > 1:
            b = self._split(b)
        pm.on = b
        b.eq.append(pm)
        self.dirty = True

    def _split(self, b):
        one = b.copy1()
        b.n -= 1
        self.bodies.append(one)
        return one

    def _merge_stacks(self):
        seen, keep = {}, []
        for b in self.bodies:
            if b.token and not b.eq:
                key = (b.name, b.bp, b.bt, b.kw0, b.types, b.ctr)
                prev = seen.get(key)
                if prev is not None:
                    prev.n += b.n
                    continue
                seen[key] = b
            keep.append(b)
        if len(keep) != len(self.bodies):
            self.bodies = keep
            self.dirty = True

    # ---------------------------------------------------------------- held interaction, abilities, equipment
    def _interact(self):
        """Removal on a blocker that would stop an attack (burn to the face only when it's lethal); wipes by their
        rule; then activated removal on my permanents."""
        held = [p for p in self.hand if p.held and (p.rem or p.wipe is not None)]
        if not held or self._target() is None:
            held = []
        for p in sorted(held, key=lambda p: p.cost):
            if self.over or p not in self.hand:
                continue
            if not (self._wipe_ok(p.wipe) if p.wipe is not None else any(self._useful(a) for a in p.rem)):
                continue
            g, pips = self._cost(p, None)
            paid = self._pay(g, pips)
            if paid is not None:
                self._commit(paid)
                self._cast(p, None, 0)
        for src in self.bodies + self.perms:
            if self.over or src.plan is None:
                continue
            for a in src.plan.acts:
                if a.effect in ("removal", "burn") and self._useful(a):
                    self._activate_one(src, a)

    def _wipe_ok(self, a):
        o = self._target()
        if o is None:
            return False
        if a.extra.get("one_sided"):
            return len(self.oboard[o]) >= self.ow_blockers
        return (sum(len(bd) for bd in self.oboard) >= self.sw_blockers and self._power() < self.sw_power)

    def _useful(self, a):
        o = self._target()
        if o is None:
            return False
        if a.effect == "burn":
            n = self._amt(a.amount)
            return (any(self.out[k] is None and self.olife[k] <= n for k in range(3))
                    or self._stopper(o, n) is not None)
        dmg = a.extra.get("dmg")
        if a.extra.get("fight"):
            dmg = max((b.p for b in self.bodies), default=0)
        return self._stopper(o, None if dmg is None else self._amt(dmg)) is not None

    def _activate_one(self, src, a, xval=None):
        """Pay for and use one activated ability (mana from the pool only; X = all of it). True if used."""
        c = a.extra["cost"]
        if c["tap"] and (src.tapped or isinstance(src, _Body) and src.sick and not src.kw & HASTE):
            return False
        paid = self._pay(c["generic"], c["pips"], treasure=False)
        if paid is None:
            return False
        x = len(paid[0]) if c["x"] else 0
        if c["x"] and x < 1:
            return False
        self._commit(paid, spend_all=bool(c["x"]))
        if c["tap"]:
            src.tapped = True
        self._run(a, src, body=src if isinstance(src, _Body) else None, xval=x)
        return True

    def _value(self, a, xval=0):
        """What an activation is worth, in damage-like points, to choose between it and attacking."""
        e, n = a.effect, self._amt(a.amount, 0, xval)
        living = sum(1 for x in self.out if x is None)
        if e == "tokens":  # bodies that stay: they attack again next turn
            return 2 * n * max(1, self._amt(a.extra["p"], 0, xval))
        if e == "draw":
            return n if a.extra.get("clue") else 2 * n
        if e in ("drain", "mill"):
            k = n * (living if a.extra.get("who") == "each" else 1)
            return k if e == "drain" else k / 2
        if e in ("burn", "counters", "treasure", "poison"):
            return n
        if e == "land":
            return 2 * n if self.t <= self.ramp_until else n / 2
        if e == "gain":
            return n / 10
        if e == "removal":
            return 3 if self._useful(a) else 0
        if e == "extra_combat":
            return 3
        return 0

    def _activate(self):
        """Main phase 1: {T} abilities on bodies that wouldn't deal more by attacking, and planeswalkers' plus
        lines (one a turn)."""
        o = self._target()
        board = self.oboard[o] if o is not None else []
        for b in list(self.bodies):
            pl = b.plan
            if self.over or pl is None or not pl.acts or b.tapped or b.n == 0 or (b.sick and not b.kw & HASTE):
                continue
            best = None
            for a in pl.acts:
                if a.extra["cost"]["tap"] and a.effect not in ("removal", "burn"):
                    v = self._value(a, len(self.pool) if a.extra["cost"]["x"] else 0)
                    if v > 0 and (best is None or v > best[0]):
                        best = (v, a)
            if best is None:
                continue
            attack = b.p * b.n if o is not None and b.p > 0 and self._should_attack(b, board) else 0
            if best[0] >= attack:
                self._activate_one(b, best[1])
        for pm in list(self.perms):
            if self.over or not pm.plan.loyal or pm.used:
                continue
            pm.used = True
            a = max(pm.plan.loyal, key=lambda a: self._value(a))  # the first of the best
            self._run(a, pm)

    def _pumps(self):
        """Main phase 1, before combat: mana left over on repeatable one-turn pumps ("{1}{R}: Dragons you control get
        +1/+0") when a body they pump is about to attack, up to pump_repeats times each."""
        if not self.pool or self.over:
            return
        self._fresh()
        ready = [b for b in self.bodies if not b.tapped and (not b.sick or b.kw & HASTE) and b.p > 0
                 and not b.kw & DEFENDER]
        if not ready:
            return
        for src in self.bodies + self.perms:
            if src.plan is None:
                continue
            for a in src.plan.acts:
                c = a.extra["cost"]
                if a.effect != "pump" or c["tap"] or c["x"] or not self._amt(a.amount):
                    continue
                scope = a.extra.get("scope")
                if isinstance(scope, frozenset):
                    if not any(self._fits(scope, b, True) for b in ready):
                        continue
                elif scope in ("self", "it") and src not in ready:
                    continue
                for _ in range(self.pump_max):
                    if not self._activate_one(src, a):
                        break

    def _sinks(self):
        """Main phase 2: the rest of the pool (never Treasures) on activated abilities, best value per mana first,
        each once a turn; then Clues at {2} each."""
        cands = []
        for i, src in enumerate(self.bodies + self.perms):
            if src.plan is None:
                continue
            for a in src.plan.acts:
                if a.effect in ("removal", "burn"):
                    continue
                c = a.extra["cost"]
                v = self._value(a, max(0, len(self.pool) - c["generic"]) if c["x"] else 0)
                if v > 0:
                    cands.append((-v / max(1, c["generic"] + sum(c["pips"].values())), i, src, a))
        cands.sort(key=lambda c: (c[0], c[1]))
        for _, _, src, a in cands:
            if self.over or not self.pool:
                break
            self._activate_one(src, a)
        while self.clues and len(self.pool) >= 2 and not self.over:
            self._commit(self._pay(2, {}, treasure=False))
            self.clues -= 1
            self._draw(1, None)

    def _equip_all(self):
        """Unattached equipment goes on the body _equip_target picks, paying its equip cost (the legendary-only cost
        only for a legendary body)."""
        for pm in list(self.perms):  # an equipped token can die here (Skullclamp) and take an aura with it
            eq = pm.plan.equip
            if (eq is None or pm.on is not None or pm.plan.aura or not self.bodies or self.over
                    or pm not in self.perms):
                continue
            ex = eq.extra
            self._fresh()
            tgt = self._equip_target(pm.plan)
            if tgt is None:
                continue
            cost = eq.amount
            if ex.get("legendary") and not tgt.legendary:
                cost = ex.get("any_cost")
                if cost is None:
                    tgt, cost = self._equip_target(pm.plan, [b for b in self.bodies if b.legendary]), eq.amount
                    if tgt is None:
                        continue
            paid = self._pay(cost or 0, {}, treasure=False)
            if paid is None:
                continue
            self._commit(paid)
            self._attach(pm, tgt)

    def _equip_target(self, plan, bodies=None):
        """The body an equipment or aura goes on (from bodies, all of mine by default; the caller has run _fresh):
        the best one (_rank) that its toughness change leaves alive, never one it would kill, the commander included.
        One that shrinks its creature and pays off when that creature dies (Skullclamp: +1/-1, draw two) goes only on
        a token it kills, the smallest first, and waits while there's none: on a body that lives it would only be
        +1/-1. A body's toughness here leaves out this turn's pumps, which wear off at the end of the turn. None when
        no body fits."""
        pool = self.bodies if bodies is None else [b for b in bodies if b in self.bodies]
        dt = self._amt(plan.equip.extra["t"])
        if dt >= 0:
            return max(pool, key=_rank, default=None)
        if "eq_dies" in plan.when:
            fodder = [b for b in pool if b.token and b.t - b.eot_t + dt <= 0]
            return min(fodder, key=lambda b: b.p, default=None)
        return max((b for b in pool if b.t - b.eot_t + dt > 0), key=_rank, default=None)

    def _best_body(self, bodies=None):
        """My best body for a one-target pump (_rank). None when none is left (a body at toughness 0 dies in
        _fresh)."""
        self._fresh()
        live = [b for b in bodies if b in self.bodies] if bodies else None
        pick = live or self.bodies
        return max(pick, key=_rank) if pick else None

    # ---------------------------------------------------------------- abilities
    def _run(self, u, src, body=None, dmg=0, opp=None, xval=0, times=1):
        """Resolve one ability (or pick one of a "choose one" set), counting my commanders' triggers."""
        if self.depth >= self.max_depth or self.over:
            return
        a = self._choose(u) if type(u) is tuple else u
        if a.extra.get("cond") and self.rm.random() >= self.cond_p:
            return
        if src.cmdr >= 0 and a.when not in ("etb", "spell"):
            self.cur["fires"] += 1
        self.depth += 1
        self._apply(a, src, body, dmg, opp, xval, times)
        self.depth -= 1

    def _choose(self, alts):
        for e in _MODAL_PREF:
            for a in alts:
                if a.effect == e and (e != "removal" or self._useful(a)):
                    return a
        return alts[0]

    def _amt(self, amount, dmg=0, xval=0):
        if type(amount) is int:
            return amount
        if amount == "x":
            return xval
        if amount[0] == "count":
            return self._count(amount[1]) * (amount[2] if len(amount) > 2 else 1)
        if amount[0] == "damage":
            return dmg
        return 1

    def _count(self, subj):
        if not subj:
            return self.nb
        if "hand" in subj:
            return len(self.hand)
        if "opponent" in subj:
            return sum(1 for x in self.out if x is None)
        m = _matcher(subj, self.tribe)
        if m[2] == {"land"} and not m[1]:
            return len(self.lands)
        n = 0
        for b in self.bodies:
            if self._match(m, b, False):
                n += b.n
        for pm in self.perms:
            if self._match(m, pm, False):
                n += 1
        return n

    def _fits(self, subject, ent, creature_only):
        if not subject:
            return not creature_only or "creature" in ent.ctypes
        return self._match(_matcher(subject, self.tribe), ent, creature_only)

    @staticmethod
    def _match(m, ent, creature_only):
        nontoken, ts, pos, quals = m
        if nontoken and ent.token:
            return False
        if ts and not ts & ent.types and EVERY_TYPE not in ent.types:
            return False
        if pos:
            if not pos & ent.ctypes and not pos & ent.types:
                return False
        elif creature_only and "creature" not in ent.ctypes:
            return False
        for q in quals:
            if q == "token":
                ok = ent.token
            elif q == "legendary":
                ok = ent.legendary
            elif q == "noncreature":
                ok = "creature" not in ent.ctypes
            elif q == "nonland":
                ok = "land" not in ent.ctypes
            elif q == "colorless":
                ok = not ent.colors
            elif q == "multicolored":
                ok = len(ent.colors) >= 2
            else:
                ok = _COLOR_WORDS[q] in ent.colors
            if not ok:
                return False
        return True

    def _apply(self, a, src, body, dmg, opp, xval, times):
        e = a.effect
        ex = a.extra
        if e in ("pump", "anthem", "grant", "counters"):
            self._boost(a, src, body, xval, times)
            return
        n = self._amt(a.amount, dmg, xval) * times
        if e == "draw":
            if ex.get("clue"):
                self.clues += n
                return
            self._draw(n, src.name)
            if ex.get("discard"):
                self._discard(ex["discard"] * times)
        elif e == "tokens":
            self._tokens(a, src, n, xval)
        elif e == "drain":
            for o in self._victims(ex, opp):
                self._hurt(o, n, 1, src.name)
        elif e == "mill":
            for o in self._victims(ex, opp):
                self._mill(o, n)
        elif e == "burn":
            self._burn(n, src.name, opp)
        elif e == "gain":
            self._gain(n)
        elif e == "treasure":
            self.treasure += n
            self._stat(src.name)[MANA] += n
        elif e == "mana":
            if n > 0 and (self.in_main or self.mine):
                unit = [(ex.get("colors") or _C, 0)] * n
                if self.in_main:
                    self.pool += unit
                    self.pool.sort(key=_ukey)
                else:
                    self.floating += unit  # made in my upkeep: there for the main phase
                self._stat(src.name)[MANA] += n
        elif e == "land":
            self._land_effect(ex, n)
        elif e == "removal":
            self._removal(ex, n, opp)
        elif e == "wipe":
            self._my_wipe(ex, dmg, xval)
        elif e == "poison":
            o = self._victim(opp)
            if o is not None:
                self.opois[o] += n
                self._check(o)
        elif e == "extra_combat":
            self.extra = min(self.extra + n, self.max_extra)

    def _victim(self, opp):
        return opp if opp is not None and self.out[opp] is None else self._target()

    def _victims(self, ex, opp):
        if ex.get("who") == "each":
            return [o for o in range(3) if self.out[o] is None]
        o = self._victim(opp)
        return [] if o is None else [o]

    def _boost(self, a, src, body, xval, times):
        """Counters (they stay), one-turn pumps and keyword grants: on the card itself, the creature the trigger is
        about, the team (a subject) or my best body (a target). times: the trigger happened that many times at once (a
        stack of n tokens entered or attacked), so counters and pumps come n times; but when they go on the stack the
        trigger is about, each of its n gets them once (they're per member already). Grants come once."""
        e, ex = a.effect, a.extra
        scope = ex.get("scope")
        if isinstance(scope, frozenset) or e == "counters" and scope == "team":
            subj = scope if isinstance(scope, frozenset) else ex.get("subject") or _EMPTY
            other = ex.get("other")
            tgts = [b for b in self.bodies if not (other and b is src) and self._fits(subj, b, True)]
        elif scope in ("self", "it"):
            b = src if scope == "self" and isinstance(src, _Body) else body if isinstance(body, _Body) else (
                src if isinstance(src, _Body) else None)
            tgts = [b] if b is not None and b in self.bodies else []
            if b is body:
                times = 1
        else:
            if not self.bodies:
                return
            att = [b for b in self.attackers or () if b in self.bodies]
            b = self._best_body(att or None)
            if b is None:
                return
            tgts = [self._split(b) if b.n > 1 else b]
        if not tgts:
            return
        self.dirty = True
        if e == "counters":
            n = self._amt(a.amount, 0, xval) * times
            for b in tgts:
                b.ctr += n
        elif e == "grant":
            for b in tgts:
                b.eot_kw |= a.amount
        else:
            p, t = self._amt(a.amount, 0, xval) * times, self._amt(ex.get("t", 0), 0, xval) * times
            for b in tgts:
                b.eot_p += p
                b.eot_t += t

    def _tokens(self, a, src, n, xval):
        ex = a.extra
        p, t = self._amt(ex["p"], 0, xval), self._amt(ex["t"], 0, xval)
        if ex.get("amass"):
            army = next((b for b in self.bodies if b.token and "army" in b.types), None)
            if army is not None:
                army.ctr += p
                self.dirty = True
                return
            n = 1
        n = min(n, self.cap - self.nb)
        if n <= 0:
            return
        self._stat(src.name)[TOKENS] += n
        b = _Body(None, src.name, n, p, t, ex["kw"], ex["types"], _CREATURE, True)
        b.tapped = bool(ex.get("tapped"))
        if ex.get("attach") and isinstance(src, _Perm) and src.on is None:
            src.on = b  # living weapon: the germ carries the equipment that made it
            b.eq.append(src)
        self._enter_body(b)
        if ex.get("attacking") and self.attackers is not None and b in self.bodies:
            b.tapped = True
            self.attackers.append(b)

    def _land_effect(self, ex, n):
        if ex.get("extra_drop"):
            self.drops += n
            return
        if ex.get("from_hand"):
            land = next((p for p in self.hand if p.land), None)
            if land is not None:
                self.hand.remove(land)
                self._land_in(land, land.etapped)
            return
        want = self._missing()
        for _ in range(n):
            b = self._search_basic(want)
            if b is not None:
                self._land_in(b, True)
        for _ in range(ex.get("hand") or 0):
            b = self._search_basic(want)
            if b is not None:
                self.hand.append(b)
                st = self._stat(b.name)
                if st[DRAWN] is None:
                    st[DRAWN] = self.t

    def _draw(self, n, src):
        for _ in range(n):
            if not self.lib:
                return
            p = self.lib.pop()
            self.hand.append(p)
            self.drawn_turn += 1
            self.cur["drew"] += 1
            st = self._stat(p.name)
            if st[DRAWN] is None:
                st[DRAWN] = self.t
            if src:
                self._stat(src)[CARDS] += 1
            lst = self._idx().get("on_draw")
            if lst:
                for s, u in lst:
                    nth = _first(u).extra.get("nth")
                    if not nth or nth == self.drawn_turn:
                        self._run(u, s, body=s if isinstance(s, _Body) else None)

    def _discard(self, k):
        """Lands first, then the cheapest spells; hand order breaks ties."""
        if k <= 0:
            return
        order = sorted(range(len(self.hand)), key=lambda i: (not self.hand[i].land, self.hand[i].cmc, i))
        drop = set(order[:k])
        self.hand = [p for i, p in enumerate(self.hand) if i not in drop]
        self.cur["discarded"] += min(k, len(order))

    def _gain(self, n):
        if n <= 0:
            return
        self.life += n
        self._fire_simple("on_gain")

    # ---------------------------------------------------------------- events
    def _idx(self):
        if self.idx_dirty:
            self._reindex()
        return self.idx

    def _reindex(self):
        """Every triggered ability on my battlefield by its timing, and the statics (anthems, grants, cost
        reducers, extra land drops). The card's own timings (etb, spell, self_*, eq_*) fire from the card."""
        idx, anthems, grants, reducers = {}, [], [], []
        drops = 0
        for src in self.bodies + self.perms:
            pl = src.plan
            if pl is None:
                continue
            for w, units in pl.when.items():
                if w in _OWN_WHENS:
                    continue
                lst = idx.get(w)
                if lst is None:
                    lst = idx[w] = []
                for u in units:
                    lst.append((src, u))
            for a in pl.statics:
                e = a.effect
                if e == "anthem":
                    anthems.append((src, a))
                elif e == "grant":
                    grants.append((src, a))
                elif e == "reduce":
                    reducers.append(a)
                elif e == "land":
                    drops += _int(a.amount)
        self.idx, self.anthems, self.grants, self.reducers, self.drops_static = idx, anthems, grants, reducers, drops
        self.idx_dirty = False
        self.dirty = True

    def _fresh(self):
        """Effective power, toughness and keywords of every body (printed + counters + equipment + statics + this
        turn's pumps); a body at toughness 0 or less dies."""
        for _ in range(4):
            if self.idx_dirty:
                self._reindex()
            if not self.dirty:
                return
            self.dirty = False
            for b in self.bodies:
                pl = b.plan
                if pl is not None and pl.sim.pt_dyn:
                    base, subj = pl.sim.pt_dyn
                    bp = bt = base + self._count(subj)
                else:
                    bp, bt = b.bp, b.bt
                p, t, kw = bp + b.ctr + b.eot_p, bt + b.ctr + b.eot_t, b.kw0 | b.eot_kw
                for pm in b.eq:
                    ex = pm.plan.equip.extra
                    p += self._amt(ex["p"])
                    t += self._amt(ex["t"])
                    kw |= ex["kw"]
                b.p, b.t, b.kw = p, t, kw
            for src, a in self.anthems:
                ex = a.extra
                if ex.get("cond") and self.t < self.cond_from:
                    continue
                pa, ta = self._amt(a.amount), self._amt(ex.get("t", 0))
                for b in self._static_targets(src, ex):
                    b.p += pa
                    b.t += ta
            for src, a in self.grants:
                ex = a.extra
                if ex.get("cond") and self.t < self.cond_from:
                    continue
                for b in self._static_targets(src, ex):
                    b.kw |= a.amount
            dead = [b for b in self.bodies if b.t <= 0]
            for b in dead:
                if b in self.bodies:
                    self._kill(b)

    def _static_targets(self, src, ex):
        scope = ex.get("scope")
        if isinstance(scope, frozenset):
            other = ex.get("other")
            return [b for b in self.bodies if not (other and b is src) and self._fits(scope, b, True)]
        return [src] if isinstance(src, _Body) else []

    def _fire_simple(self, when, each_only=False):
        lst = self._idx().get(when)
        if not lst:
            return
        for src, u in lst:
            if self.over:
                return
            if each_only and not _first(u).extra.get("each"):
                continue
            self._run(u, src, body=src if isinstance(src, _Body) else None)

    def _enters(self, ent, times, creature):
        """Others' (and its own) "whenever ... enters" for one of my permanents entering; times = a token stack."""
        lst = self._idx().get("enters")
        if not lst:
            return
        for src, u in lst:
            a = _first(u)
            ex = a.extra
            if ex.get("whose") == "theirs" or src is ent and ex.get("other") and not ex.get("incl_self"):
                continue
            if creature:
                if not self._fits(a.subject, ent, True):
                    continue
            else:  # a noncreature permanent: only a subject that names a card type it has ("an artifact")
                m = _matcher(a.subject, self.tribe) if a.subject else None
                if m is None or not m[2] or not self._match(m, ent, False):
                    continue
            n = times
            if ONCE in a.subject:
                if id(src) in self.once:
                    continue
                self.once.add(id(src))
                n = 1
            self._run(u, src, body=ent if creature else None, times=n)

    def _their_event(self, when, n):
        """An opponent's creature entering or dying (n of them): my triggers that watch theirs or any."""
        lst = self._idx().get(when)
        if not lst or n <= 0:
            return
        for src, u in lst:
            a = _first(u)
            if a.extra.get("whose", "any") == "mine" or not self._fits(a.subject, _THEIRS, True):
                continue
            k = n
            if ONCE in a.subject:
                if id(src) in self.once:
                    continue
                self.once.add(id(src))
                k = 1
            self._run(u, src, times=k)

    def _kill(self, b, k=None):
        """k of a body's stack die (all by default): dies triggers look back at it, the commander goes home,
        equipment falls off, auras go with it."""
        k = b.n if k is None else min(k, b.n)
        if k <= 0:
            return
        fired = []
        for src, u in self._idx().get("dies", ()):
            a = _first(u)
            ex = a.extra
            if ex.get("whose") == "theirs" or src is b and ex.get("other") and not ex.get("incl_self"):
                continue
            if not self._fits(a.subject, b, True):
                continue
            n = k
            if ONCE in a.subject:
                if id(src) in self.once:
                    continue
                self.once.add(id(src))
                n = 1
            fired.append((src, u, n))
        b.n -= k
        self.nb -= k
        self.dirty = True
        eqd = []
        if b.n == 0:
            self.bodies.remove(b)
            if b.plan is not None:
                self.idx_dirty = True
                self._stat(b.name)[GONE] = self.t
            for pm in b.eq:
                pm.on = None
                eqd += [(pm, u) for u in pm.plan.when.get("eq_dies", ())]
                if pm.plan.aura:
                    self._remove_perm(pm)
            b.eq = []
            if b.cmdr >= 0:
                self.zone[b.cmdr] = True
        for src, u, n in fired:
            self._run(u, src, body=b, times=n)
        if b.plan is not None:
            for u in b.plan.when.get("self_dies", ()):
                self._run(u, b, body=b)
        for pm, u in eqd:
            self._run(u, pm, body=b)

    def _remove_perm(self, pm):
        if pm not in self.perms:
            return
        self.perms.remove(pm)
        if pm.on is not None:
            if pm in pm.on.eq:
                pm.on.eq.remove(pm)
            pm.on = None
        self.idx_dirty = self.dirty = True
        self._stat(pm.name)[GONE] = self.t
        if pm.cmdr >= 0:
            self.zone[pm.cmdr] = True

    # ---------------------------------------------------------------- hurting opponents
    def _hurt(self, o, n, cause, name):
        if n <= 0 or self.out[o] is not None:
            return
        self.olife[o] -= n
        self.ome[o][cause] += n
        self.cur["damage"] += n
        self._stat(name)[DAMAGE] += n
        self._check(o)

    def _mill(self, o, n):
        k = min(n, self.olib[o])
        if k > 0:
            self.olib[o] -= k
            self.omill[o] += k
            self.cur["milled"] += k

    def _burn(self, n, name, opp):
        """Burn to the face when it's lethal, else on a blocker that would stop an attack, else to the target."""
        if n <= 0:
            return
        o = self._victim(opp)
        if o is None:
            return
        lethal = [k for k in range(3) if self.out[k] is None and self.olife[k] <= n]
        if lethal:
            self._hurt(o if o in lethal else lethal[0], n, 2, name)
            return
        i = self._stopper(o, n)
        if i is not None:
            self.oboard[o].pop(i)
            self._their_event("dies", 1)
        else:
            self._hurt(o, n, 2, name)

    def _stopper(self, o, dmg):
        """The biggest blocker of opponent o that the damage kills (None = any) and that would stop one of my
        attacks: it can block one of my bodies and kills it or survives it."""
        board = self.oboard[o]
        if not board:
            return None
        self._fresh()
        mine = [b for b in self.bodies if b.p > 0 and not b.kw & DEFENDER]
        best = None
        for i, x in enumerate(board):
            if dmg is not None and x[1] > dmg:
                continue
            for b in mine:
                k = b.kw
                if k & UNBLOCKABLE or (k & FLYING and not x[2]):
                    continue
                if x[0] >= b.t or x[1] > b.p:
                    if best is None or x[0] + x[1] > board[best][0] + board[best][1]:
                        best = i
                    break
        return best

    def _removal(self, ex, n, opp):
        dmg = ex.get("dmg")
        if ex.get("fight"):
            self._fresh()
            dmg = max((b.p for b in self.bodies), default=0)
            if dmg <= 0:
                return
        elif dmg is not None:
            dmg = self._amt(dmg)
        for _ in range(n):
            pick = self._removal_target(dmg, ex.get("edict"), opp)
            if pick is None:
                return
            o, i = pick
            x = self.oboard[o].pop(i)
            if ex.get("bounce"):
                self.opend[o].append(x)  # back to their hand: it comes back when they can pay again
            else:
                self._their_event("dies", 1)

    def _removal_target(self, dmg, edict, opp):
        o = self._victim(opp)
        order = ([o] if o is not None else []) + [k for k in range(3) if k != o and self.out[k] is None]
        for k in order:
            board = self.oboard[k]
            if not board:
                continue
            if edict:
                return k, min(range(len(board)), key=lambda i: board[i][0] + board[i][1])
            i = self._stopper(k, dmg) if k == o else None
            if i is None:
                killable = [j for j in range(len(board)) if dmg is None or board[j][1] <= dmg]
                if killable:
                    i = max(killable, key=lambda j: board[j][0] + board[j][1])
            if i is not None:
                return k, i
        return None

    def _my_wipe(self, ex, dmg, xval):
        """My own wipe: every opponent's blocker it kills; mine too unless it's one-sided."""
        cut = ex.get("dmg")
        cut = None if cut is None else self._amt(cut, dmg, xval)
        theirs = 0
        for k in range(3):
            board = self.oboard[k]
            keep = [x for x in board if cut is not None and x[1] > cut]
            theirs += len(board) - len(keep)
            self.oboard[k] = keep
        if not ex.get("one_sided"):
            self._fresh()
            for b in [b for b in self.bodies if not b.kw & INDESTRUCTIBLE and (cut is None or b.t <= cut)]:
                if b in self.bodies:
                    self._kill(b)
        self._their_event("dies", theirs)

    def _check(self, o):
        if self.out[o] is not None:
            return
        if self.opois[o] >= 10:
            self._ko(o, "poison", True)
        elif self.ocmd[o] and max(self.ocmd[o]) >= 21:
            self._ko(o, "commander", True)
        elif self.olife[o] <= 0:
            me = self.ome[o]
            lost = sum(me)
            if 2 * lost >= lost + self.otab[o]:
                self._ko(o, _CAUSES[max(range(3), key=lambda i: me[i])], True)
            else:
                self._ko(o, "table", False)

    def _ko(self, o, cause, mine):
        t = self.t
        self.out[o] = t
        self.outs.append([t, cause, mine])
        self.oboard[o], self.opend[o] = [], []
        if mine:
            self.ko_causes.append(cause)
            if self.ko1 is None:
                self.ko1 = t
        if all(x is not None for x in self.out):
            self.over = True
            self.end = t

    # ---------------------------------------------------------------- combat
    def _target(self):
        """The living opponent with the fewest turns to kill (life, poison, commander damage, library), ties to
        fewer blockers, then seat order."""
        self._fresh()
        power = infect = 0
        for b in self.bodies:
            if b.p > 0 and not b.kw & DEFENDER:
                d = b.p * b.n * (2 if b.kw & DOUBLE_STRIKE else 1)
                if b.kw & INFECT:
                    infect += d
                else:
                    power += d
        best = None
        for o in range(3):
            if self.out[o] is not None:
                continue
            turns = self.olife[o] / max(1, power)
            if infect:
                turns = min(turns, (10 - self.opois[o]) / infect)
            for b in self.bodies:
                if b.cmdr >= 0 and b.p > 0:
                    turns = min(turns, (21 - self.ocmd[o][b.cmdr]) / b.p)
            if self.omill[o] and self.t > 1:
                turns = min(turns, self.olib[o] / (self.omill[o] / (self.t - 1)))
            key = (turns, len(self.oboard[o]))
            if best is None or key < best[0]:
                best = (key, o)
        return best[1] if best else None

    def _should_attack(self, b, board):
        """Evasive against these blockers, survives the best one, or trades up."""
        k = b.kw
        if k & UNBLOCKABLE:
            return True
        able = [x for x in board if not k & FLYING or x[2]]
        if not able or k & MENACE and len(able) < 2 or k & INDESTRUCTIBLE:
            return True
        if b.t > max(x[0] for x in able):
            return True
        big = max(able, key=lambda x: x[0] + x[1])
        return (b.p >= big[1] or bool(k & DEATHTOUCH)) and (b.token or b.plan is None or b.plan.cmc <= big[3])

    def _combat(self):
        self._fresh()
        self._fire_simple("begin_combat")
        if self.over:
            return
        o = self._target()
        if o is None:
            return
        self._fresh()
        board = self.oboard[o]
        ready = [b for b in self.bodies if not b.tapped and (not b.sick or b.kw & HASTE) and not b.kw & DEFENDER
                 and b.p > 0]
        if not ready:
            return
        total = sum(b.p * b.n * (2 if b.kw & DOUBLE_STRIKE else 1) for b in ready)
        lethal = total >= self.olife[o]
        rewards = any(b.cmdr >= 0 and b.plan is not None and b.plan.rewards for b in self.bodies)
        att = [b for b in ready if lethal or not board or rewards and b.token or self._should_attack(b, board)]
        swarm = [b for b in ready if b.token and b not in att]
        if swarm and sum(b.n for b in swarm) >= self.swarm * len(board):
            att += swarm  # more tokens than their blockers can stop: most get through
        if not att:
            return
        for b in att:
            if not b.kw & VIGILANCE:
                b.tapped = True
        self.attackers = att
        self._attack_triggers(att, o)
        self.attackers = None
        if self.over or self.out[o] is not None:
            return
        self._fresh()
        att = [b for b in att if b.n > 0 and b in self.bodies and b.p > 0]
        units = []
        for b in att:
            units += [b] * b.n
        units.sort(key=lambda b: -b.p)
        blocks = self._blocks(units, o)
        self._damage(units, blocks, o)

    def _attack_triggers(self, att, o):
        for b in list(att):
            if b.plan is not None:
                for u in b.plan.when.get("self_attack", ()):
                    self._run(u, b, body=b, opp=o)
            for pm in list(b.eq):
                for u in pm.plan.when.get("eq_attack", ()):
                    self._run(u, pm, body=b, opp=o)
        for src, u in self._idx().get("attack", ()):
            if self.over:
                return
            a = _first(u)
            ex = a.extra
            match = [b for b in att if not (ex.get("other") and b is src) and self._fits(a.subject, b, True)]
            if not match:
                continue
            if ex.get("batch"):
                if sum(b.n for b in match) >= ex.get("min", 1):
                    self._run(u, src, opp=o)
            else:
                for b in match:
                    self._run(u, src, body=b, opp=o, times=b.n)

    def _blocks(self, units, o):
        """The opponent blocks greedily: a blocker that kills the attacker and survives first, a trade only against
        power 3+, chumps only when what's unblocked is lethal. Flying needs flying or reach, menace two blockers."""
        free = list(self.oboard[o])
        blocks = [None] * len(units)
        if not free:
            return blocks
        size = lambda x: x[0] + x[1]  # noqa: E731
        for i, b in enumerate(units):
            k = b.kw
            if not free or k & (UNBLOCKABLE | MENACE):
                continue
            can = [x for x in free if not k & FLYING or x[2]]
            if not can:
                continue
            mortal = not k & INDESTRUCTIBLE
            first = k & (FIRST_STRIKE | DOUBLE_STRIKE)
            kill = [x for x in can if mortal and x[0] >= b.t and x[1] > b.p and not k & DEATHTOUCH
                    and not (first and b.p >= x[1])]
            pick = min(kill, key=size) if kill else None
            if pick is None and mortal and b.p >= self.trade_min:
                trade = [x for x in can if x[0] >= b.t]
                pick = min(trade, key=size) if trade else None
            if pick is not None:
                free.remove(pick)
                blocks[i] = [pick]
        while free:
            life = poison = 0
            cmd = [0] * len(self.cplans)
            for i, b in enumerate(units):
                if blocks[i] is None:
                    d = b.p * (2 if b.kw & DOUBLE_STRIKE else 1)
                    if b.kw & INFECT:
                        poison += d
                    else:
                        life += d
                        if b.cmdr >= 0:
                            cmd[b.cmdr] += d
            if not (life >= self.olife[o] or poison >= 10 - self.opois[o]
                    or any(c and c >= 21 - self.ocmd[o][j] for j, c in enumerate(cmd))):
                break
            chumped = False
            for i, b in enumerate(units):
                k = b.kw
                if blocks[i] is not None or k & UNBLOCKABLE:
                    continue
                can = [x for x in free if not k & FLYING or x[2]]
                need = 2 if k & MENACE else 1
                if len(can) >= need:
                    pick = sorted(can, key=size)[:need]
                    for x in pick:
                        free.remove(x)
                    blocks[i] = pick
                    chumped = True
                    break
            if not chumped:
                break
        return blocks

    def _damage(self, units, blocks, o):
        hits = {}        # body -> [members that connected, damage]
        dead_mine = {}   # body -> members that died
        dead_theirs = []
        blocked = 0
        for i, b in enumerate(units):
            k = b.kw
            mult = 2 if k & DOUBLE_STRIKE else 1
            bl = blocks[i]
            if bl is None:
                h = hits.setdefault(b, [0, 0])
                h[0] += 1
                h[1] += b.p * mult
                continue
            blocked += b.p
            x = bl[0]
            kills = b.p >= x[1] or (k & DEATHTOUCH and b.p > 0)
            back = sum(y[0] for y in bl)
            if k & (FIRST_STRIKE | DOUBLE_STRIKE) and kills:
                back -= x[0]  # it dies before it deals damage
            if kills:
                dead_theirs.append(x)
            if back >= b.t and not k & INDESTRUCTIBLE:
                dead_mine[b] = dead_mine.get(b, 0) + 1
            if k & TRAMPLE and kills:
                over = b.p - (1 if k & DEATHTOUCH else x[1])
                if over > 0:
                    h = hits.setdefault(b, [0, 0])
                    h[0] += 1
                    h[1] += over
        cur = self.cur
        cur["blocked"] += blocked
        for b, (cnt, d) in hits.items():
            if d <= 0 or self.out[o] is not None:
                continue
            cur["combat"] += d
            if b.kw & INFECT:
                self.opois[o] += d
                self._stat(b.name)[DAMAGE] += d
                self._check(o)
            else:
                if b.cmdr >= 0:
                    self.ocmd[o][b.cmdr] += d
                self._hurt(o, d, 0, b.name)
                self._check(o)
            if b.kw & LIFELINK:
                self._gain(d)
        board = self.oboard[o]
        gone = 0
        for x in dead_theirs:
            if x in board:
                board.remove(x)
                gone += 1
        # combat damage triggers
        for b, (cnt, d) in hits.items():
            if b.plan is not None:
                for u in b.plan.when.get("self_hit", ()):
                    self._run(u, b, body=b, dmg=d, opp=o)
            for pm in list(b.eq):
                for u in pm.plan.when.get("eq_hit", ()):
                    self._run(u, pm, body=b, dmg=d, opp=o)
        lst = self._idx().get("hit")
        if lst and hits:
            for src, u in lst:
                if self.over:
                    break
                a = _first(u)
                ex = a.extra
                match = [(b, c, d) for b, (c, d) in hits.items()
                         if not (ex.get("other") and b is src) and self._fits(a.subject, b, True)]
                if not match:
                    continue
                if ex.get("batch"):
                    if sum(c for _, c, _ in match) >= ex.get("min", 1):
                        self._run(u, src, dmg=sum(d for _, _, d in match), opp=o)
                else:
                    for b, c, d in match:
                        self._run(u, src, body=b, dmg=d // c, opp=o, times=c)
        self._their_event("dies", gone)
        for b, n in dead_mine.items():
            if b in self.bodies:
                self._kill(b, n)

    # ---------------------------------------------------------------- the opponents
    def _opp_card(self, o):
        r = self.ro[o].random()
        if r < self.p_rem:
            self.orem[o] += 1
        elif r < self.p_rw:
            self.owipe[o] += 1
        elif r < self.p_rwc:
            tbl = self.blocker_table
            self.opend[o].append(tbl[self.ro[o].randrange(len(tbl))])

    def _mirror(self, t):
        m = self.mirror
        if not m:
            return 0
        return m[t] if t < len(m) else m[-1]

    def _opp_turn(self, o, first):
        r, O, t = self.ro[o], self.O, self.t
        self.drawn_turn = 0
        self._fire_simple("upkeep", each_only=True)
        if not first:
            if self.olib[o] <= 0:  # a draw from an empty library; mine when I milled at least half of it
                mine = self.omill[o] >= self.odrawn[o]
                self._ko(o, "mill" if mine else "table", mine)
                return
            self.olib[o] -= 1
            self.odrawn[o] += 1
            self._opp_card(o)
        if r.random() < O["extra_card_p"] and self.olib[o] > 0:
            self.olib[o] -= 1
            self.odrawn[o] += 1
            self._opp_card(o)
        board = self.oboard[o]
        if len(board) < O["board_cap"]:
            pend = self.opend[o]
            for _ in range(O["blockers_per_turn"]):
                i = next((i for i, c in enumerate(pend) if c[3] <= t), None)
                if i is None or len(board) >= O["board_cap"]:
                    break
                board.append(pend.pop(i))
                self._their_event("enters", 1)
        wiped = False
        if self.owipe[o] and t >= O["wipe_from_turn"] and self.nb >= O["wipe_min_bodies"]:
            if r.random() < O["wipe_p"]:
                self.owipe[o] -= 1
                wiped = True
                self._opp_wipe()
        if not wiped and self.orem[o] and not self.over:
            self._opp_removal(o, r)
        for k in range(3):
            if self.out[k] is None and r.random() < O["blocker_attrition"] and self.oboard[k]:
                self.oboard[k].pop(r.randrange(len(self.oboard[k])))
                self._their_event("dies", 1)
        m = self._mirror(t)
        if m > 0 and not self.over:
            others = [k for k in range(3) if k != o and self.out[k] is None] + [-1]
            k = others[r.randrange(len(others))]
            d = int(m) + (1 if r.random() < m - int(m) else 0)
            if k < 0:
                self.life -= d
            elif d:
                self.olife[k] -= d
                self.otab[k] += d
                self._check(k)
        if not self.over:
            self._fire_simple("end", each_only=True)

    def _threat(self):
        """My best creature to remove: power, +4 for a commander with abilities, +2 for a body with abilities;
        hexproof skipped."""
        best, score = None, None
        for b in self.bodies:
            if b.kw & HEXPROOF:
                continue
            s = b.p + (4 if b.cmdr >= 0 and b.plan.threat_ab else 0) + (2 if b.plan is not None and b.plan.threat_ab
                                                                       else 0)
            if score is None or s > score:
                best, score = b, s
        return best

    def _engine(self):
        best = None
        for pm in self.perms:
            if pm.plan.engine and (best is None or pm.plan.cmc > best.plan.cmc):
                best = pm
        return best

    def _answer(self, wipe):
        """A held counterspell or protection card stops it, if its mana was left up."""
        for p in self.hand:
            if (p.answer_wipe if wipe else p.answer) and p.cost <= self.open:
                self.hand.remove(p)
                self.open -= p.cost
                st = self._stat(p.name)
                st[CAST] += 1
                if st[TURN_CAST] is None:
                    st[TURN_CAST] = self.t
                self.cur["cast"].append(p.name)
                return True
        return False

    def _opp_removal(self, o, r):
        O = self.O
        self._fresh()
        alive = [k for k in range(3) if self.out[k] is None]
        mine = sum(b.p * b.n for b in self.bodies if b.p > 0)
        avg = sum(sum(x[0] for x in self.oboard[k]) for k in alive) / len(alive)
        leader = mine > O["leader_ratio"] * avg and mine >= O["leader_min_power"]
        body, eng = self._threat(), self._engine()
        target = None
        if (body is not None or eng is not None) and r.random() < (O["target_me_leader"] if leader else
                                                                     O["target_me"]):
            # WotC's share of removal that hits artifacts or enchantments goes to my best engine when I have one;
            # the rest needs a creature
            nc = r.random() < O["noncreature_removal_share"]
            target = eng if nc and eng is not None else body
        if target is not None:
            self.orem[o] -= 1
            if self._answer(False):
                return
            self.received["removal"] += 1
            cur = self.cur
            cur["removed"] += 1
            if isinstance(target, _Body):
                cur["lost_power"] += max(0, target.p)
                if target.cmdr >= 0:
                    cur["cmdr_removed"] += 1
                self._kill(target, 1)
            else:
                if target.cmdr >= 0:
                    cur["cmdr_removed"] += 1
                self._remove_perm(target)
            return
        if r.random() < O["spend_elsewhere"]:
            self.orem[o] -= 1
            if r.random() < O["elsewhere_kills_blocker"]:
                others = [k for k in alive if k != o and self.oboard[k]]
                if others:
                    bd = self.oboard[others[r.randrange(len(others))]]
                    bd.pop(max(range(len(bd)), key=lambda i: bd[i][0] + bd[i][1]))
                    self._their_event("dies", 1)

    def _opp_wipe(self):
        """Every creature that isn't indestructible dies, the opponents' blockers too."""
        if self._answer(True):
            return
        self.received["wipes"] += 1
        cur = self.cur
        cur["wiped"] = True
        self._fresh()
        dying = [b for b in self.bodies if not b.kw & INDESTRUCTIBLE]
        cur["lost_power"] += sum(max(0, b.p) * b.n for b in dying)
        cur["cmdr_removed"] += sum(1 for b in dying if b.cmdr >= 0)
        theirs = sum(len(bd) for bd in self.oboard)
        self.oboard = [[] for _ in range(3)]
        for b in dying:
            if b in self.bodies:
                self._kill(b)
        self._their_event("dies", theirs)

    def _power(self):
        self._fresh()
        return sum(b.p * b.n for b in self.bodies if b.p > 0)


# ------------------------------------------------------------------------------------------------ public
def play(lib, cmdrs, P, seed, style=""):
    """One seeded game of a compiled deck (library positions and commanders from simcards.compile_deck) under the
    numbers in P (simcards.params()). style "wide" casts token makers before other bodies."""
    return _Game(_deck(lib, cmdrs), P, seed, style).play()


def run(lib, cmdrs, P, seed_set, style="", n=None):
    """The games of one seed set: game i uses seed base + i (P["seeds"][seed_set] = [base, games]); n caps them."""
    base, count = P["seeds"][seed_set]
    deck = _deck(lib, cmdrs)
    return [_Game(deck, P, base + i, style).play() for i in range(count if n is None else n)]


def on_pace(ko1, end, pace):
    """The user's rule: one opponent out by my deck by turn ko_by, or the game over inside the end window; a game
    over between the two (turn 9 at bracket 2) counts too (spec s.18 call 1)."""
    if ko1 is not None and ko1 <= pace["ko_by"]:
        return True
    if end is None:
        return False
    lo, hi = pace["end"]
    return lo <= end <= hi or bool(pace.get("end9_on_pace")) and pace["ko_by"] < end < lo


def too_fast(end, bracket):
    """The table cleared before the bracket's shortest satisfying game (review.GAME_TURNS: 8 at bracket 2)."""
    return end is not None and end < review.GAME_TURNS.get(bracket, 8)


def wilson(k, n, z=1.96):
    """The Wilson 95% interval of k successes in n."""
    if not n:
        return 0.0, 1.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def summarize(logs, pace=None):
    """A deck's numbers over its games. Turn medians and the mean end count a game that never ended (or never got a
    KO) as turn 21, one past the cap. pace: the shares' ko_by and end window (WotC's, the user's rule, by default)."""
    P = simcards.params() if pace is None else None
    pace = pace or P["pace"]["wotc"]
    cap = (P["max_turn"] if P else 20) + 1
    n = len(logs)
    if not n:
        return {"games": 0}
    passed = sum(1 for g in logs if g["on_pace"])
    lo, hi = wilson(passed, n)
    ko1 = [g["ko1"] if g["ko1"] is not None else cap for g in logs]
    end = [g["end"] if g["end"] is not None else cap for g in logs]
    w_lo, w_hi = pace["end"]
    causes = collections.Counter(c for g in logs for c in g["ko_causes"])
    share = lambda k: round(k / n, 4)  # noqa: E731
    return {"games": n, "pass_share": share(passed), "interval": [round(lo, 4), round(hi, 4)],
            "ko1_median": statistics.median(ko1), "end_median": statistics.median(end),
            "mean_end": round(statistics.mean(end), 3),
            "ko_by8_share": share(sum(1 for g in logs if g["ko1"] is not None and g["ko1"] <= pace["ko_by"])),
            "end_window_share": share(sum(1 for g in logs if g["end"] is not None and w_lo <= g["end"] <= w_hi)),
            "never_share": share(sum(1 for g in logs if g["end"] is None)),
            "too_fast_share": share(sum(1 for g in logs if g["too_fast"])),
            "received_per_game": {k: round(sum(g["received"][k] for g in logs) / n, 3) for k in ("removal", "wipes")},
            "causes": dict(sorted(causes.items(), key=lambda kv: (-kv[1], kv[0])))}


def pace_for(state_or_key, P=None):
    """The pace a deck is held to, with its key: "wotc" (the user's rule) unless the deck is tuned or built for
    bracket 3 or 4, then that profile's inferred pace (spec s.10)."""
    P = P or simcards.params()
    if isinstance(state_or_key, str):
        key = state_or_key
    else:
        tuned = state_or_key.get("tuned")
        b = tuned["bracket"] if tuned else state_or_key.get("bracket") or 2
        key = "b%d" % min(b, 4) if b >= 3 else "wotc"
    return dict(P["pace"][key], key=key)


def target(P=None, state=None, override=None):
    """The share of games on pace a deck must reach (spec s.10; the user's decision, 2026-10-20): the player's own
    number for this run when given (override), else P["default_target"]: a number is used as it is, "wotc_p25" (any
    "wotc_pNN") is that WotC deck's pass share from the model file's reference, and P["target_fallback"] (0.87) stands
    in when there's no model. state: the deck being tested; the default doesn't depend on it today (bracket 3-4 and
    tuned decks are report only, so their target never drives a swap)."""
    if override is not None:
        return float(override)
    P = P or simcards.params()
    d = P.get("default_target", "wotc_p25")
    if not isinstance(d, str):
        return float(d)
    key = d[len("wotc_"):] if d.startswith("wotc_") else d
    v = ((P.get("reference") or {}).get("pass_share") or {}).get(key)
    return float(v) if v is not None else float(P.get("target_fallback", 0.87))


def target_words(P=None, override=None):
    """The target as the panel says it: "as good as 3 in 4 WotC precons (87% of games)", or the player's own number."""
    t = target(P, override=override)
    if override is not None:
        return "%.0f%% of games (your target)" % (100 * t)
    d = (P or simcards.params()).get("default_target", "wotc_p25")
    if d == "wotc_p25":
        return "as good as 3 in 4 WotC precons (%.0f%% of games)" % (100 * t)
    return "%.0f%% of games" % (100 * t)


def signature(deck):
    """A short hash of the decklist (name x qty, order ignored): a stored playtest whose signature differs from the
    current deck's is stale."""
    rows = sorted("%s x %d" % (e["name"], e.get("qty") or 1) for e in deck)
    return hashlib.sha1("\n".join(rows).encode("utf-8")).hexdigest()[:12]
