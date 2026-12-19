"""The playtest's game engine (2026-10-19, spec docs/superpowers/specs/2026-10-19-playtest-design.md sections 8-10;
the opponents revised 2026-10-20, s.9 and s.20).

play() plays one seeded four-player game: my compiled deck (pcb/simcards.py: one Sim per library position, plus the
commanders) in one seat, three opponents in the others, and says what happened to me, turn by turn and card by card.
Code only: no AI, no network, no popularity input. Every number it uses is a hypothesis in data/playtest.json
(data/playtest_model.json's fitted values on top once calibrated), passed in as P.

How a seat plays (spec s.8; the same code pilots every seat, no seat is smarter): my seat is drawn 0-3; every seat
draws on its first turn (CR 103.8c: in a multiplayer game nobody skips the first draw; Playgroup's turn-order page
says the same; P["engine"]["first_player_skips_draw"] true restores the two-player rule). Keep 2-5 lands (a spell // land card counts), else one free mulligan, then a London mulligan to 6.
Each turn: untap, upkeep, draw, a land drop (the land adding a color the hand needs; untapped when something castable
needs the mana now, else a tapped one), then casts in a fixed order: ramp while turn <= 6, the commander, bodies and
token makers (biggest first; style "wide": token makers first), engine permanents, one-shot draw when the hand is 3
or fewer or nothing else casts, the rest. My removal is held for a blocker that would stop an attack, my wipes for
their rules (one-sided: the target has 2+ blockers; symmetric: 7+ blockers on the table and my power under 6);
counterspells and protection answer removal and wipes aimed at me, if their mana was left up. Then {T} abilities on
bodies that wouldn't deal more by attacking, planeswalkers' plus lines, equipment and auras on the best evasive body
they leave alive (one that pays off on its creature's death, Skullclamp, only on a token it kills), combat (1 + up to
2 extra) against the player closest to dying by the damage my attackers would connect for under its own blocks
(life, poison, commander damage, library; ties to lower life, fewer blockers; H1a), a second main phase, end step,
discard to 7. Who attacks: every body that is evasive, survives the best blocker or trades up (spec s.8), tokens
that outnumber the blockers, and (H1b) the rest when the damage they add is worth the board they cost under the
blocks foreseen (engine.attack_exchange). The defender blocks greedily (kill and survive, trade only against power
3+, chump only against lethal). Identical tokens are one record with a count; a trigger about a stack of them
happens once per token.

The opponents (spec s.9) are real decks: three of WotC's modern precons drawn per game from P["pod_source"]
(pcb/wotcdecks.pods, compiled once; never the deck under test's own commander; the pod comes from the game's seed, so
the same seed is the same game), each piloted by this same code with its own library, hand, mana, board, life and
commander tax. They attack, block, remove, wipe and drain each other and me with their own cards, and answer removal
and wipes with held counters like I do. Their interaction timing follows Playgroup.gg's measured curves
(P["playgroup"]["timing"]): on round t a held removal spell is cast with the removal curve's likelihood (one roll a
turn, at most one removal spell a turn) when a target worth it exists, aimed at the biggest threat on the table
(power, +4 for a commander with abilities, +2 for a body with abilities; a noncreature engine when the spell can hit
any permanent), where kappa, the one fitted number, weighs my seat against the others as the target (1.0: like any
other seat; 0: never me); a held wipe is cast with the wipe curve times wipe_base times the width multiplier of the
widest opposing board (1.0x / 1.3x / 2.5x at 0-1 / 2 / 3+ creatures), never before Playgroup's round 5, never on an
empty table, never a symmetric wipe when the caster's own board is the biggest. The table concedes (H2, P["concede_turns"]) at
the start of a round to a seat whose attackers would kill every other seat within that many swings when the others
together could not kill it as fast and none holds a wipe. I can die: at 0 life, 10 poison, 21
from one commander or a draw from an empty library my game ends there (died = that turn, end None); with P["play_out"]
the table plays on until one seat is left (game_end, game_end_cause: the calibration's length histogram). A KO is
mine when my deck caused at least half of what that seat lost on that axis (commander damage: my commander; poison:
I dealt the most).

Without a pod source (P["pod_source"] None: no DB) the opponents are the superseded rate model, kept as the fallback
and labelled so: each card they see is removal or a wipe (WotC's counts, scaled by kappa), a creature (a blocker from
P["blockers"] when a caller gives a table, else a 3/3 for 3) or nothing; a blocker enters once its owner can pay for
it, one a turn, six at most; the table wears blockers down; removal is aimed at my best threat (or a noncreature
engine, at WotC's share) a third of the time, more when I'm clearly ahead; wipes come from turn 5 when I have 4+
bodies; each opponent turn the table's damage (P["mirror"][turn], empty by default) hits one random other player, me
included (so I can die there too).

What it can't play, by name: the stack and instant-speed tricks (held cards answer only removal and wipes), politics,
sacrifice and other non-mana costs (those activations are skipped), copies, theft, recursion, tutors, loyalty, exact
conditions (a conditional trigger happens half the time, a conditional static holds from turn 6: hypotheses in
data/playtest.json), and "the chosen type" beyond one type: the commander's creature type with the most cards in the
deck. An opponent's blockers are its real bodies (power, toughness, flying or reach, mana value); their abilities
work for them, not against my attackers beyond blocking.

Randomness (spec s.8, s.12): independent streams random.Random(seed * 16 + k): 0 shuffles my library, 1 my choices,
2-4 the opponents' libraries (the rate model's one stream each), 5-7 their choices, 8 the pod draw. The library is a
permutation of deck positions and no tie is broken by name, so a swap that puts a new card at the cut card's position
leaves every game identical until that card is drawn. Never hash(), never the clock.

play(lib, cmdrs, P, seed, style="", pod=None)   one game -> GameLog dict (keys below); pod: three opponent decks
                                                 ((lib, cmdrs) or pods() entries), else drawn from P["pod_source"],
                                                 else the rate model
run(lib, cmdrs, P, seed_set, style="", n=None)   the games of seed set "A" / "B" / "C" / "D" (P["seeds"]: [base, games])
on_pace(ko1, end, pace), too_fast(end, bracket)   the user's pace rule and the bracket's floor (review.GAME_TURNS)
summarize(logs, pace=None)            pass share with a Wilson 95% interval, medians, shares, deaths, interaction
clear_turn(g, cap=21)                 the turn the deck cleared the table, or the cap: the quality measures' end
pace_for(state_or_key, P=None)        the pace a deck is held to: the user's rule, or bracket 3/4's inferred one
target(P, state=None, override=None)  the share of games on pace a deck must reach: WotC's p25 deck's by default
target_words(P, override=None)        the target as the panel says it ("as good as 3 in 4 WotC precons (87% ...)")
signature(deck)                       a short hash of the decklist, to tell when a stored playtest is stale

P may also carry "pace_key" ("wotc", "b3", "b4"; default "wotc") and "bracket" (default 2) for a game's on_pace and
too_fast flags, "pod_source" (pcb/wotcdecks.pods() output) and "play_out" (above).

GameLog: {"seed", "ko1" (the turn my deck knocked out its first opponent, or None), "end" (the turn the last opponent
went out, any cause, or the turn I died when pace.death_in_window_counts is true: the user's literal reading of the
pace rule, 2026-10-20, so a game over on turns 10-15 is on pace whoever won it; false leaves a game I died in with no
end, so that only a KO by turn 8 counts; None by the turn cap), "died" (the turn I went out, or None), "game_end"
(the turn one seat was left, or None: unknown when I died without play_out, or the cap), "game_end_cause",
"opponents" (the three decks' names, None for the rate model), "on_pace", "too_fast" (never when I died), "seat",
"mulligans", "outs" ([turn, cause, mine] per opponent out, in order), "out_turns" (per opponent), "ko_causes" (causes
of my KOs: combat, drain, burn, commander, poison, mill; a life KO is labelled by its finishing blow, what the
winning table records, P["ko_cause"] "blow", or by the axis that took most of the life with "majority"), "received" ({"removal", "wipes"} that resolved against
me), "turns": one dict per round, "cards": {name: {"drawn" (turn it first reached my hand, 0 = the opening hand),
"cast", "turn_cast", "stuck" (my turns it ended in hand), "damage", "cards" (drawn by it), "mana" (made by it),
"tokens", "gone" (turn it left the battlefield)}} for the cards I saw}.
A round's dict: "t", "lands", "mana" (from lands, rocks and dorks), "spent" (of that), "hand" (at the end of my turn),
"spells", "castable", "color_blocked" (nonland cards in hand at the start of my main phase; affordable; affordable by
amount but not by colors), "drop" (a land played from hand), "blockers" (opponents' creatures as my turn starts),
"bodies", "power" (at the end of my turn), "damage" (all my damage and life loss to opponents), "combat" (combat
damage through), "blocked" (attacking power that was blocked), "milled", "fires" (my commanders' triggers and
activations), "cmdr_out", "drew" (cards drawn, the draw step included), "threats" (creatures and token makers cast),
"discarded", "cast" (names), "wiped", "removed", "lost_power" and "cmdr_removed" (to the opponents' removal and wipes
this round), "life", "hand_lands" (lands in hand at the end of my turn), "deaths" (my creatures that died this round,
any cause), "table" (per opponent, at the end of the round: {"life", "bodies", "power", "cast": names it
cast this round}).
"""
import collections
import hashlib
import math
import random
import statistics

from . import builder, simcards, wotcdecks
from .simcards import (CHOSEN, DEATHTOUCH, DEFENDER, DOUBLE_STRIKE, EVERY_TYPE, FIRST_STRIKE, FLYING, HASTE,
                       HEXPROOF, INDESTRUCTIBLE, INFECT, LIFELINK, MENACE, NONTOKEN, ONCE, REACH, TRAMPLE,
                       UNBLOCKABLE, VIGILANCE)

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
_CAUSES = ("combat", "drain", "burn")  # ways to take life, in the order ties go
_CMP = {"EQ": lambda a, b: a == b, "GE": lambda a, b: a >= b, "GT": lambda a, b: a > b, "LE": lambda a, b: a <= b,
        "LT": lambda a, b: a < b, "NE": lambda a, b: a != b}
_MODAL_PREF = ("removal", "draw", "tokens", "drain", "burn", "counters", "mill", "treasure", "land", "mana", "pump",
               "grant", "extra_combat", "gain", "poison")
_HELD = {"removal", "wipe", "burn", "counter", "protect"}
_COMBAT_ONLY = {"pump", "grant", "extra_combat", "anthem"}
_ENGINE = {"draw", "drain", "tokens", "mill", "burn", "counters", "treasure", "extra_combat", "poison", "gain"}
_OWN_WHENS = {"etb", "spell", "self_attack", "self_hit", "self_dies", "eq_attack", "eq_hit", "eq_dies"}
# per-card stats, a list while the game runs
DRAWN, CAST, TURN_CAST, STUCK, DAMAGE, CARDS, MANA, TOKENS, GONE = range(9)
_STAT_KEYS = ("drawn", "cast", "turn_cast", "stuck", "damage", "cards", "mana", "tokens", "gone")
_SIZE = lambda x: x[0] + x[1]  # noqa: E731  a blocker unit's size: [power, toughness, flies or reaches, mana value, body]


# ------------------------------------------------------------------------------------------------ card plans
class _Plan:
    """What the engine reads from one Sim, once: its timing table, statics, {T} mana ability, activations and how it
    is cast. Shared by every game (read only). Also a matching entity (types, ctypes, legendary, colors) for cast and
    land triggers."""
    __slots__ = ("sim", "name", "land", "creature", "perm", "landface", "landlike", "fetch", "etapped", "cmc",
                 "generic", "pips", "x", "cost", "colors", "types", "ctypes", "legendary", "basic", "colorset", "when",
                 "statics", "mana", "acts", "loyal", "equip", "aura", "ramp", "tokens", "threat_ab", "held", "counter",
                 "protect", "protect_team", "rem", "wipe", "combat", "engine", "cls", "late", "rewards", "body",
                 "returns", "needs_grave")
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
    effs = {a.effect for a in simcards.flat(sim.abilities)}
    p.ramp = (mana is not None or any(a.effect in ("mana", "land", "treasure") for a in now)
              or any(a.effect == "reduce" or a.extra.get("extra_drop") for a in statics))
    p.tokens = "tokens" in effs
    p.threat_ab = bool(sim.abilities)
    spell = [a for a in sim.abilities if a.when == "spell"]
    spell_effs = {a.effect for a in spell}
    counters = [a for a in spell if a.effect == "counter" and a.extra.get("only") != "creature"]
    protect = [a for a in spell if a.effect == "protect"]
    p.counter = bool(counters)
    p.protect = bool(protect)
    p.protect_team = any(a.extra.get("team") for a in protect)
    p.wipe = next((a for a in now if a.effect == "wipe"), None)  # a wipe is never cast without its rule
    p.held = p.wipe is not None or (not sim.perm and bool(spell_effs) and spell_effs <= _HELD)
    p.rem = tuple(a for a in spell if a.effect in ("removal", "burn")) if p.held and p.wipe is None else ()
    p.combat = not sim.perm and bool(spell_effs) and spell_effs <= _COMBAT_ONLY
    p.engine = (sim.perm and not sim.creature and not sim.land
                and (bool(statics) or any(a.effect in _ENGINE for a in simcards.flat(sim.abilities)
                                          if a.when not in ("spell", "etb"))))
    p.rewards = any(a.when in ("attack", "hit", "self_attack", "self_hit") for a in sim.abilities)
    p.returns = tuple(a for a in spell if a.effect == "return")
    p.needs_grave = bool(spell) and all(a.effect == "return" for a in spell)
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
    """An opponent's creature as a trigger subject when nothing more is known (the rate model's blockers): a nontoken
    creature with no types."""
    types, ctypes, token, legendary, colors = _EMPTY, _CREATURE, False, False, _EMPTY


class _Ent:
    """A counted artifact token (Treasure, Food, Clue, Blood) or a land as a trigger subject."""
    legendary, colors = False, _EMPTY

    def __init__(self, kind, token=True):
        self.types = frozenset({kind}) if token else _EMPTY
        self.ctypes = frozenset({"artifact", kind}) if token else frozenset({"land"})
        self.token = token


_THEIRS = _Theirs()
_TOKEN_ENTS = {k: _Ent(k) for k in ("treasure", "food", "clue", "blood")}
_LAND_ENT = _Ent("land", token=False)


# ------------------------------------------------------------------------------------------------ board
class _Body:
    """A creature on a battlefield; identical tokens stack as one record with a count (n)."""
    __slots__ = ("plan", "name", "n", "bp", "bt", "ctr", "kw0", "types", "ctypes", "token", "legendary", "colors",
                 "cmdr", "sick", "tapped", "eot_p", "eot_t", "eot_kw", "eq", "p", "t", "kw", "ctrs", "frozen")

    def __init__(self, plan, name, n, bp, bt, kw0, types, ctypes, token, legendary=False, colors=_EMPTY, cmdr=-1):
        self.plan, self.name, self.n, self.bp, self.bt, self.kw0 = plan, name, n, bp, bt, kw0
        self.types, self.ctypes, self.token, self.legendary, self.colors, self.cmdr = (
            types, ctypes, token, legendary, colors, cmdr)
        self.ctr = self.eot_p = self.eot_t = self.eot_kw = 0
        self.sick, self.tapped, self.eq = True, False, []
        self.p, self.t, self.kw = bp, bt, kw0
        self.ctrs = {}        # counters other than +1/+1, kind -> n (charge, time, oil, ...; 2026-10-21)
        self.frozen = False   # tapped by an effect this turn: it can't block until its controller untaps

    def copy1(self):
        b = _Body(self.plan, self.name, 1, self.bp, self.bt, self.kw0, self.types, self.ctypes, self.token,
                  self.legendary, self.colors, self.cmdr)
        b.ctr, b.eot_p, b.eot_t, b.eot_kw = self.ctr, self.eot_p, self.eot_t, self.eot_kw
        b.sick, b.tapped, b.p, b.t, b.kw = self.sick, self.tapped, self.p, self.t, self.kw
        b.ctrs, b.frozen = dict(self.ctrs), self.frozen
        return b


class _Perm:
    """A noncreature permanent on a battlefield (on: the body an equipment or aura is attached to)."""
    __slots__ = ("plan", "name", "on", "tapped", "used", "cmdr", "types", "ctypes", "legendary", "colors", "ctrs")
    token = False

    def __init__(self, plan, cmdr=-1):
        self.plan, self.name, self.on, self.tapped, self.used, self.cmdr = plan, plan.name, None, False, False, cmdr
        self.types, self.ctypes, self.legendary, self.colors = plan.types, plan.ctypes, plan.legendary, plan.colors
        self.ctrs = {}


def _ukey(u):
    """Pay from the narrowest mana first; a creature's mana last (tapping it means it can't attack)."""
    return len(u[0]), isinstance(u[1], _Body)


def _first(u):
    return u[0] if type(u) is tuple else u


def _rank(b):
    """The best body for equipment, an aura or a one-target pump: evasive, nontoken, then power."""
    return bool(b.kw & EVASIVE), not b.token, b.p


def _curve(heights, t):
    """A Playgroup timing curve's likelihood on round t: the bar height in percent of the peak, the last past the
    list's end (round 12 and later)."""
    return heights[min(t, len(heights)) - 1] / 100.0


def _mult(table, n):
    """Playgroup's wipe multiplier for the widest opposing board: n creatures."""
    return table["3+"] if n >= 3 else table["2"] if n == 2 else table["0-1"]


# ------------------------------------------------------------------------------------------------ a seat
class _Seat:
    """One pilot: my seat, or an opponent's precon played by the same code. k: the seat index (turn order)."""
    pilot = True

    def __init__(self, table, k, deck, style, rs, rm, name=None, log=False):
        plans, cplans, tribe = deck
        P = table.P
        E, O = P["engine"], P["opponents"]
        self.table, self.k, self.P, self.style, self.name, self.is_me = table, k, P, style, name, log
        self.plans, self.cplans, self.tribe = plans, cplans, tribe
        self.rs, self.rm = rs, rm
        self.keep, self.hand_size, self.hand_max = E["keep_lands"], E["hand"], E["hand_max"]
        self.mdfc_below, self.ramp_until, self.draw_hand_max = E["mdfc_land_below"], E["ramp_until"], E["draw_hand_max"]
        self.trade_min, self.ow_blockers = E["trade_min_power"], E["one_sided_wipe_blockers"]
        self.sw_blockers, self.sw_power = E["wipe_blockers"], E["wipe_my_power_below"]
        self.max_extra, self.cap = E["extra_combats"], E["bodies"]
        self.cond_p, self.cond_from, self.swarm, self.pump_max = (E["cond_p"], E["cond_static_from"], E["swarm"],
                                                                  E["pump_repeats"])
        self.target_by_through = bool(E.get("target_by_through", True))
        # H5-H9 (2026-10-21, the Forge reader slice): artifact tokens and non-mana costs
        self.food_life_below, self.blood_land_floor = E.get("food_life_below", 30), E.get("blood_land_floor", 7)
        self.sac_land_keep, self.pay_life_floor = E.get("sac_land_keep", 7), E.get("pay_life_floor", 20)
        self.discard_cost_hand_min = E.get("discard_cost_hand_min", 4)
        self.reserve = bool(E.get("reserve_when_lethal", True))  # H10b
        self.exchange = E.get("attack_exchange")          # None: the per-body rule alone, as the build did
        self.poison_weight = E.get("poison_weight", 4)    # a poison counter is a tenth of a life total, a point of damage a fortieth
        self.O = O
        self.t = 0
        self.lands, self.bodies, self.perms, self.hand, self.lib, self.pool = [], [], [], [], [], []
        self.nb = self.treasure = self.clues = self.spent = self.drawn_turn = self.extra = self.open = 0
        # 2026-10-21 (Forge reader slice): Food and Blood by count like Treasure, energy as a pool, this turn's casts,
        # entries, life gained and lost (the condition evaluator), impulse cards' expiry turns
        self.food = self.blood = self.energy = self.gained_turn = self.lost_turn = 0
        self.cast_turn, self.entered_turn, self.impulse = [], [], {}
        self.grave = []          # slice 2: nontoken cards (plans) that died, were milled, discarded or resolved
        self.it = None           # the card a return just brought back, for "it" in the same trigger
        self.drops = self.drops_static = 0
        self.zone, self.tax = [True] * len(cplans), [0] * len(cplans)
        self.idx, self.idx_dirty, self.dirty = {}, True, True
        self.anthems, self.grants, self.reducers = [], [], []
        self.once = set()
        self.in_main = self.mine = False
        self.floating = []
        self.attackers = None
        self.aim = None          # a piloted opponent's chosen (victim, entity) for the removal it is casting
        self.roll = None         # this turn's interaction rolls (t, removal, wipe) and what was cast
        self.stats = {}
        self._dummy = [None, 0, None, 0, 0, 0, 0, 0, None]
        self.cur = None
        self.mulligans = 0
        # life and what I lost to whom (the KO's attribution, spec s.8)
        self.life, self.pois = O["life"], 0
        self.lost, self.pois_by, self.mill_by, self.cmd = {}, {}, {}, {}
        self.blow = 0            # the axis of the last life I lost (_CAUSES): the finishing blow when it kills
        self.drawn_n = 0
        self.out = None
        self.opps = []           # the other seats, set by the table
        # my log
        self.ko1 = self.end = self.died = None
        self.ko_causes, self.outs, self.turns = [], [], []
        self.received = {"removal": 0, "wipes": 0}

    @property
    def over(self):
        return self.table.over

    @property
    def lib_n(self):
        return len(self.lib)

    # ---------------------------------------------------------------- the opponents' view of this seat
    def units(self):
        """My creatures as blocker units [power, toughness, flies or reaches (1/0), mana value, body], one per
        member of a stack; none once I'm out."""
        if self.out is not None:
            return []
        self._fresh()
        out = []
        for b in self.bodies:
            if b.n > 0 and not b.frozen and not b.tapped:  # H10: a tapped creature (an attacker) can't block
                u = [b.p, b.t, 1 if b.kw & (FLYING | REACH) else 0, b.plan.cmc if b.plan is not None else 0, b]
                out += [u] * b.n
        return out

    def swing_powers(self):
        """The powers of my creatures that could attack on my next turn (they untap), one per stack member."""
        if self.out is not None:
            return []
        self._fresh()
        return [b.p for b in self.bodies for _ in range(b.n) if b.p > 0 and not b.kw & DEFENDER]

    def freeze(self, n):
        """A tap effect from another seat: my n biggest unfrozen blockers can't block until my untap step."""
        self._fresh()
        cands = sorted((b for b in self.bodies if b.n > 0 and not b.frozen), key=lambda b: -(b.p + b.t))
        for b in cands[:n]:
            b.frozen = True

    def nb_units(self):
        return self.nb if self.out is None else 0

    def power(self):
        return self._power() if self.out is None else 0

    def best_threat(self, dmg, any_perm):
        """(score, entity) of my permanent an opponent's removal would take (spec s.9): power, +4 for a commander
        with abilities, +2 for a body with abilities, hexproof skipped, only what the damage kills; a noncreature
        engine (mana value + engine_score) when the spell can hit any permanent. None when nothing."""
        if self.out is not None:
            return None
        self._fresh()
        best = None
        for b in self.bodies:
            if b.n <= 0 or b.kw & HEXPROOF or (dmg is not None and b.t > dmg):
                continue
            pl = b.plan
            s = b.p + (4 if b.cmdr >= 0 and pl is not None and pl.threat_ab else 0) + (
                2 if pl is not None and pl.threat_ab else 0)
            if best is None or s > best[0]:
                best = (s, b)
        if any_perm:
            bonus = self.O["engine_score"]
            for pm in self.perms:
                if pm.plan.engine or pm.cmdr >= 0:
                    s = pm.plan.cmc + bonus + (4 if pm.cmdr >= 0 else 0)
                    if best is None or s > best[0]:
                        best = (s, pm)
        return best

    def kill_unit(self, u):
        self._kill(u[4], 1)

    def take_removal(self, ent, by, bounce=False):
        """An opponent's removal resolving on one of my permanents (a unit or the entity): answered by a held counter
        or protection if its mana is up, else it leaves (bounce: back to my hand). True when it resolved."""
        if isinstance(ent, list):
            ent = ent[4]
        if ent is None or self.out is not None:
            return False
        body = isinstance(ent, _Body)
        if (ent not in self.bodies or ent.n <= 0) if body else ent not in self.perms:
            return False
        if self._answer("removal"):
            return False
        self.received["removal"] += 1
        cur = self.cur
        cur["removed"] += 1
        if body:
            cur["lost_power"] += max(0, ent.p)
            if ent.cmdr >= 0:
                cur["cmdr_removed"] += 1
            if bounce:
                self._leave(ent, 1, bounce=True)
            else:
                self._kill(ent, 1)
        else:
            if ent.cmdr >= 0:
                cur["cmdr_removed"] += 1
            self._remove_perm(ent, bounce=bounce)
        return True

    def edict(self, by):
        """An opponent's edict: my smallest creature goes (a counter answers it; protection doesn't)."""
        if self.out is not None or not self.bodies or self._answer("edict"):
            return
        self._fresh()
        b = min(self.bodies, key=lambda b: (b.p + b.t, not b.token))
        self.received["removal"] += 1
        self.cur["removed"] += 1
        self.cur["lost_power"] += max(0, b.p)
        if b.cmdr >= 0:
            self.cur["cmdr_removed"] += 1
        self._kill(b, 1)

    def take_wipe(self, cut, by):
        """An opponent's wipe resolving against my board (not countered, not protected): every creature it kills
        (toughness <= cut, or all when cut is None) that isn't indestructible."""
        if self.out is not None:
            return
        self.received["wipes"] += 1
        cur = self.cur
        cur["wiped"] = True
        self._fresh()
        dying = [b for b in self.bodies if not b.kw & INDESTRUCTIBLE and (cut is None or b.t <= cut)]
        cur["lost_power"] += sum(max(0, b.p) * b.n for b in dying)
        cur["cmdr_removed"] += sum(1 for b in dying if b.cmdr >= 0)
        for b in dying:
            if b in self.bodies:
                self._kill(b)

    def hurt(self, n, cause, by):
        """Life lost to seat by (None: the rate model's table), on one of the three axes (_CAUSES); the last one is
        the finishing blow when it kills (H3a)."""
        if n <= 0 or self.out is not None:
            return
        self.life -= n
        self.lost_turn += n
        lost = self.lost.get(by)
        if lost is None:
            lost = self.lost[by] = [0, 0, 0]
        lost[cause] += n
        self.blow = cause
        self.check()

    def poison(self, n, by):
        if n <= 0 or self.out is not None:
            return
        self.pois += n
        self.pois_by[by] = self.pois_by.get(by, 0) + n
        self.check()

    def mill(self, n, by):
        """n cards off the top of my library (the end of the list) into my graveyard; how many went."""
        k = min(n, len(self.lib))
        if k > 0:
            gone = self.lib[-k:]
            del self.lib[-k:]
            self.mill_by[by] = self.mill_by.get(by, 0) + k
            for p in reversed(gone):
                self._to_grave(p, "library")
        return k

    def check(self):
        _check(self)

    # ---------------------------------------------------------------- the game
    def setup(self):
        self._opening()

    def new_round(self):
        self._new_round()

    def turn(self, first):
        self._my_turn(first)

    def log(self, table):
        P = self.P
        pace = P["pace"][P.get("pace_key") or "wotc"]
        cards = {name: dict(zip(_STAT_KEYS, st)) for name, st in self.stats.items()}
        end = self.end
        if self.died is not None and not pace.get("death_in_window_counts"):
            end = None  # the last opponent never went out from my seat: the game didn't end, it ended for me
        return {"seed": table.seed, "ko1": self.ko1, "end": end, "died": self.died,
                "game_end": table.game_end, "game_end_cause": table.game_end_cause, "opponents": table.names,
                "on_pace": on_pace(self.ko1, end, pace),
                "too_fast": self.died is None and too_fast(end, P.get("bracket") or 2), "seat": self.k,
                "mulligans": self.mulligans, "outs": self.outs, "out_turns": [v.out for v in self.opps],
                "ko_causes": self.ko_causes, "received": dict(self.received), "turns": self.turns, "cards": cards}

    def _new_round(self):
        self._fresh()
        self.it = None
        self.cur = {"t": self.t, "lands": len(self.lands), "mana": 0, "spent": 0, "hand": len(self.hand),
                    "spells": 0, "castable": 0, "color_blocked": 0, "drop": False, "blockers": 0,
                    "bodies": self.nb, "power": self._power(), "damage": 0, "combat": 0, "blocked": 0, "milled": 0,
                    "fires": 0, "cmdr_out": False, "drew": 0, "threats": 0, "discarded": 0, "cast": [],
                    "wiped": False, "removed": 0, "lost_power": 0, "cmdr_removed": 0, "life": self.life,
                    "hand_lands": 0, "deaths": 0}

    def _stat(self, name):
        if not self.is_me:
            return self._dummy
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
        self.cast_turn, self.entered_turn, self.gained_turn = [], [], 0
        for v in self.table.seats:
            v.lost_turn = 0
        for ln in self.lands:
            ln[1] = False
        for b in self.bodies:
            b.sick = b.tapped = b.frozen = False
        for pm in self.perms:
            pm.tapped = pm.used = False
        self.once.clear()
        self._merge_stacks()
        self.drawn_turn = self.spent = 0
        self.roll = None
        self._fresh()
        self.drops = 1 + self.drops_static
        cur["blockers"] = sum(v.nb_units() for v in self.opps)
        self._fire_simple("upkeep")
        if not first:
            self._draw(1, None)
        if self.over or self.out is not None:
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
        if not self.is_me:
            self._interact_curve()  # an opponent answers the table before developing, when the curve fires
        self._cast_loop(True)
        self._interact()
        self._activate()
        self._equip_all()
        self._pumps()
        if not self.over and self.out is None:
            self.extra = 0
            self._combat()
            n = 0
            while self.extra > 0 and n < self.max_extra and not self.over and self.out is None:
                self.extra -= 1
                n += 1
                for b in self.bodies:
                    b.tapped = False
                self._combat()
        if not self.over and self.out is None:
            self._land_drop()
            self._cast_loop(False)
            self._interact()
            self._sinks()
            self._equip_all()
        self.in_main = False
        if not self.over and self.out is None:
            self._fire_simple("end")
        self._expire_impulse()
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
        cur["hand_lands"] = sum(1 for p in self.hand if p.land)
        cur["power"] = self._power()
        cur["cmdr_out"] = cur["cmdr_out"] or any(x.cmdr >= 0 for x in self.bodies) or any(
            x.cmdr >= 0 for x in self.perms)
        cur["life"] = self.life
        if self.is_me:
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
            if a.extra.get("if") is not None and not self._holds(a.extra["if"], None, None):
                continue
            if a.extra.get("kind") == "ability":
                continue  # a discount on activated abilities (Sam's Foods), not on spells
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
        spent_tr = self.treasure - tr
        self.pool, self.treasure = rest, tr
        for _ in range(max(0, spent_tr)):
            self._sac_fire(_TOKEN_ENTS["treasure"])
        for u in used:
            if u[1] != 0:
                self.spent += 1
                if u[1] is not None:
                    u[1].tapped = True

    # ---------------------------------------------------------------- casting
    def _cast_loop(self, precombat):
        while not self.over and self.out is None and (self._cast_one(precombat, False)
                                                      or self._cast_one(precombat, True)):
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
            if p.needs_grave and not any(self._grave_pick(a.extra) for a in p.returns):
                continue  # a return spell waits for something to return
            if p.combat:
                if ready is None:
                    ready = precombat and any(not b.sick or b.kw & HASTE for b in self.bodies)
                if not ready:
                    continue
            soon = 0 if self.impulse and self.impulse.get(id(p), t + 1) <= t else 1  # use it or lose it
            opts.append(((soon, cls, 0 if wide and p.tokens else 1, -p.cmc, i), p, None))
        for ci, c in enumerate(self.cplans):
            if self.zone[ci]:
                opts.append(((1, 1, 1, -c.cmc, -1 - ci), c, ci))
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
        self.cast_turn.append(plan)
        lst = self._idx().get("cast")
        if lst:
            for src, u in lst:
                a = _first(u)
                if self._fits(a.subject, plan, False) and self._once_ok(src, a):
                    self._run(u, src, body=plan)  # body: the spell, for "if that spell's power is 4 or greater"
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
            self._to_grave(plan, "stack")

    def _enter_body(self, b, xval=0):
        self.bodies.append(b)
        self.entered_turn.append(b)
        self.nb += b.n
        self.dirty = True
        if b.plan is not None:
            self.idx_dirty = True
            for u in b.plan.when.get("etb", ()):
                self._run(u, b, body=b, xval=xval)
        self._enters(b, b.n, True)
        self.table.others_event(self, "enters", b.n, b)

    def _enter_perm(self, pm, xval=0):
        plan = pm.plan
        self.perms.append(pm)
        self.entered_turn.append(pm)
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
                key = (b.name, b.bp, b.bt, b.kw0, b.types, b.ctr, tuple(sorted(b.ctrs.items())), b.frozen)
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
        """My seat: removal on a blocker that would stop an attack (burn to the face only when it's lethal), wipes
        by their rule; then activated removal on my permanents. An opponent's held cards go by the curve instead."""
        if self.is_me:
            held = [p for p in self.hand if p.held and (p.rem or p.wipe is not None)]
            if not held or self._target() is None:
                held = []
            for p in sorted(held, key=lambda p: p.cost):
                if self.over or p not in self.hand:
                    continue
                g, pips = self._cost(p, None)
                paid = self._pay(g, pips)
                if paid is None:
                    continue
                xval = len(paid[0]) if p.x else 0  # H3b: X is what's left after the cost
                if p.x and xval < 1:
                    continue
                if not (self._wipe_ok(p.wipe) if p.wipe is not None else any(self._useful(a, xval) for a in p.rem)):
                    continue
                self._commit(paid, spend_all=bool(p.x))
                self._cast(p, None, xval)
        else:
            self._interact_curve()
        for src in self.bodies + self.perms:
            if self.over or src.plan is None:
                continue
            for a in src.plan.acts:
                if a.effect not in ("removal", "burn"):
                    continue
                c = a.extra["cost"]
                xval = max(0, len(self.pool) - c["generic"] - sum(c["pips"].values())) if c["x"] else 0
                if c["x"] and xval < 1:
                    continue
                if (self._useful(a, xval) if self.is_me else
                        self._aim_ex(a.effect, a.extra, a.amount, xval) is not None):
                    self._activate_one(src, a)

    def _interact_curve(self):
        """A piloted opponent's held removal and wipes (spec s.9, revised 2026-10-20): one roll a turn each against
        Playgroup's timing curve; at most one removal spell and one wipe a turn. Removal goes to the biggest threat
        on the table (best_threat), my seat weighed by kappa; a wipe needs the wipe curve times wipe_base times the
        widest opposing board's multiplier, never before Playgroup's round 5, never on an empty table, and never a
        symmetric wipe while this seat's own board is the biggest."""
        PG, O, t = self.P["playgroup"], self.O, self.t
        held = [p for p in self.hand if p.held and (p.rem or p.wipe is not None)]
        if not held or not any(v.out is None for v in self.opps):
            return
        roll = self.roll
        if roll is None:
            roll = self.roll = [self.rm.random(), self.rm.random(), False, False]
        for p in sorted(held, key=lambda p: p.cost):
            if self.over or self.out is not None or p not in self.hand:
                continue
            if p.wipe is not None:
                if roll[3] or t < PG["wipe"]["from_round"]:
                    continue
                living = [v for v in self.opps if v.out is None]
                widest = max((v.nb_units() for v in living), default=0)
                if widest == 0:
                    continue
                pr = _curve(PG["timing"]["wipe"], t) * O["wipe_base"] * _mult(PG["wipe"]["multiplier"], widest)
                if roll[1] >= pr:
                    continue
                if (not p.wipe.extra.get("one_sided") and O["wipe_behind_only"]
                        and self._power() >= max(v.power() for v in living)):
                    continue
                g, pips = self._cost(p, None)
                paid = self._pay(g, pips)
                if paid is None:
                    continue
                self._commit(paid)
                roll[3] = True
                self._cast(p, None, 0)
            else:
                if roll[2] or roll[0] >= _curve(PG["timing"]["removal"], t):
                    continue
                g, pips = self._cost(p, None)
                paid = self._pay(g, pips)
                if paid is None:
                    continue
                xval = len(paid[0]) if p.x else 0  # H3b: X is what's left after the cost
                if p.x and xval < 1:
                    continue
                aim = self._aim(p.rem, xval)
                if aim is None:
                    continue
                self._commit(paid, spend_all=bool(p.x))
                roll[2] = True
                self.aim = aim
                self._cast(p, None, xval)
                self.aim = None

    def _aim(self, abilities, xval=0):
        a = abilities[0]
        return self._aim_ex(a.effect, a.extra, a.amount, xval)

    def _aim_ex(self, effect, ex, amount, xval=0):
        """Where a piloted opponent's removal or burn goes: (victim, entity) by the threat scores of the living
        seats, my seat's weighed by kappa, drawn in proportion; burn goes to the face when that's lethal; an edict
        names the victim only. None when no seat has a threat worth threat_min (the spell stays held, the trigger
        does nothing). xval: an X spell's X (H3b)."""
        burn = effect == "burn"
        n = self._amt(amount, 0, xval) if burn else None
        if burn:
            dmg = n
        elif ex.get("fight"):
            self._fresh()
            dmg = max((b.p for b in self.bodies), default=0)
            if dmg <= 0:
                return None
        else:
            dmg = None if ex.get("dmg") is None else self._amt(ex["dmg"])
        kappa, me, edict = self.P["kappa"], self.table.me, bool(ex.get("edict"))
        cands, total = [], 0.0
        for v in self.opps:
            if v.out is not None:
                continue
            if burn and v.life <= n:
                return v, None
            best = v.best_threat(None if edict else dmg, bool(ex.get("any")) and not edict)
            if best is None or best[0] < self.O["threat_min"]:
                continue
            w = best[0] * (kappa if v is me else 1.0)
            if w > 0:
                cands.append((w, v, None if edict else best[1]))
                total += w
        if not cands:
            return None
        r = self.rm.random() * total
        for w, v, ent in cands:
            r -= w
            if r < 0:
                return v, ent
        return cands[-1][1], cands[-1][2]

    def _wipe_ok(self, a):
        o = self._target()
        if o is None:
            return False
        if a.extra.get("one_sided"):
            return o.nb_units() >= self.ow_blockers
        return (sum(v.nb_units() for v in self.opps) >= self.sw_blockers and self._power() < self.sw_power)

    def _useful(self, a, xval=0):
        o = self._target()
        if o is None:
            return False
        if a.effect == "burn":
            n = self._amt(a.amount, 0, xval)
            return (any(v.out is None and v.life <= n for v in self.opps)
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
        x = self._pay_cost(c, src)
        if x is None:
            return False
        if c["tap"]:
            src.tapped = True
        self._run(a, src, body=src if isinstance(src, _Body) else None, xval=x)
        return True

    def _pay_cost(self, c, src):
        """Pay an activation's or a trigger's cost in full, or nothing (spec 2026-10-21 s.10.2-10.3): mana from the
        pool during my turn (never at my upkeep, before it is built) or from the mana left up (open) on another
        seat's turn, colors ignored there as _answer does; a sacrifice from tokens (creature tokens for a creature
        subject, the smallest stack first; Treasure, Food, Clue, Blood for an artifact or token subject; a land only
        while sac_land_keep remain), never a nontoken creature or the commander; counters of a kind from the source;
        energy from the pool; life while pay_life_floor remains; a discard from discard_cost_hand_min cards. Checks
        everything first, then pays. Returns X (0 without one), or None when it can't."""
        generic, pips = c.get("generic", 0), c.get("pips") or {}
        mana = None
        x = 0
        if generic or pips or c.get("x"):
            if self.mine and self.pool:
                paid = self._pay(generic, pips, treasure=False)
                if paid is None:
                    return None
                x = len(paid[0]) if c.get("x") else 0
                if c.get("x") and x < 1:
                    return None
                mana = ("pool", paid)
            elif not self.mine:
                k = generic + sum(pips.values())
                if c.get("x") or k > self.open:
                    return None
                mana = ("open", k)
            else:
                return None
        sac = []
        if c.get("sac_what"):
            n, subject = c["sac_what"]
            sac = self._sac_payers(n, subject)
            if sac is None:
                return None
        if c.get("ctr"):
            n, kind = c["ctr"]
            if _ctrs(src, kind) < n:
                return None
        if c.get("energy") and self.energy < c["energy"]:
            return None
        if c.get("life") and self.life - c["life"] < self.pay_life_floor:
            return None
        if c.get("discard") and len(self.hand) < self.discard_cost_hand_min:
            return None
        if mana is not None:
            if mana[0] == "pool":
                self._commit(mana[1], spend_all=bool(c.get("x")))
            else:
                self.open -= mana[1]
        for what in sac:
            self._sacrifice(what)
        if c.get("ctr"):
            n, kind = c["ctr"]
            if kind == "p1p1":
                src.ctr -= n
                self.dirty = True
            else:
                src.ctrs[kind] = src.ctrs.get(kind, 0) - n
        if c.get("energy"):
            self.energy -= c["energy"]
        if c.get("life"):
            self.hurt(c["life"], 1, self.k)
        if c.get("discard"):
            self._discard(c["discard"])
        return x

    def _sac_payers(self, n, subject):
        """What pays a sacrifice of n permanents of the subject, or None: creature tokens (smallest stack first),
        then the counted artifact tokens, then lands above sac_land_keep."""
        out = []
        m = _matcher(subject, self.tribe) if subject else None
        creature_ok = not m or not m[2] or "creature" in m[2]
        if creature_ok:
            self._fresh()
            for b in sorted((b for b in self.bodies if b.token and b.n > 0 and (m is None or self._match(m, b, False))),
                            key=lambda b: (b.p + b.t, b.p)):
                for _ in range(b.n):
                    if len(out) < n:
                        out.append(b)
        words = set(subject) - {NONTOKEN, ONCE, CHOSEN}
        artifact_ok = not words or words <= {"artifact", "token", "treasure", "food", "clue", "blood"}
        if len(out) < n and artifact_ok and NONTOKEN not in subject:
            counts = {"treasure": self.treasure, "food": self.food, "clue": self.clues, "blood": self.blood}
            kinds = [k for k in ("clue", "food", "blood", "treasure") if not words & {"treasure", "food", "clue", "blood"}
                     or k in words]
            for k in kinds:
                for _ in range(counts[k]):
                    if len(out) < n:
                        out.append(k)
        if len(out) < n and (not words or "land" in words) and subject and "land" in subject:
            spare = len(self.lands) - self.sac_land_keep
            for _ in range(max(0, spare)):
                if len(out) < n:
                    out.append("land")
        return out if len(out) >= n else None

    def _sacrifice(self, what):
        """Sacrifice one permanent: a creature token (one of its stack dies), a counted artifact token, or a land;
        then "whenever you sacrifice" triggers."""
        if isinstance(what, _Body):
            self._kill(what, 1)
            self._sac_fire(what)
        elif what == "land":
            if self.lands:
                land = self.lands.pop()
                self._sac_fire(_LAND_ENT)
                self._to_grave(land[0], "battlefield")
        else:
            if what == "clue":
                self.clues -= 1
            elif what == "food":
                self.food -= 1
            elif what == "blood":
                self.blood -= 1
            elif what == "treasure":
                self.treasure -= 1
            self._sac_fire(_TOKEN_ENTS[what])

    def _to_grave(self, plan, origin):
        """A nontoken card reaches my graveyard from origin ("battlefield", "library", "hand", "stack"): my
        "whenever a card is put into your graveyard" triggers (from "any", or "not_battlefield" when the origin
        isn't the battlefield), then the other seats' "any graveyard" ones for cards not from the battlefield (their
        deaths reach them as "dies" already)."""
        self.grave.append(plan)
        lst = self._idx().get("to_grave")
        if lst and self.out is None:
            for src, u in lst:
                a = _first(u)
                ex = a.extra
                if ex.get("from") == "not_battlefield" and origin == "battlefield":
                    continue
                if ex.get("whose", "mine") == "theirs" or not self._fits(a.subject, plan, False):
                    continue
                if not self._once_ok(src, a):
                    continue
                self._run(u, src, body=plan)
        if origin != "battlefield":
            self.table.others_event(self, "to_grave", 1, plan)

    def _grave_fits(self, plan, ex, to):
        subject = ex.get("what") or _EMPTY
        if not self._fits(subject, plan, False):
            return False
        if plan.land and "land" not in subject:
            return False
        if to == "battlefield" and not plan.perm:
            return False
        if ex.get("max_power") is not None and (not plan.creature or plan.sim.power > ex["max_power"]):
            return False
        if ex.get("max_cmc") is not None and plan.cmc > ex["max_cmc"]:
            return False
        return True

    def _grave_pick(self, ex):
        """(seat, plan) a return effect would bring back, or None: from my graveyard (any seat's when any_grave, mine
        first), the biggest creature by power then mana value for the battlefield, else the dearest permanent; the
        dearest nonland card for hand, or a land when the subject names lands. Ties: the earliest arrival."""
        to = ex.get("to", "battlefield")
        seats = [self] + ([v for v in self.opps if v.out is None and hasattr(v, "grave")] if ex.get("any_grave") else [])
        for seat in seats:
            cands = [p for p in seat.grave if self._grave_fits(p, ex, to)]
            if not cands:
                continue
            if to == "battlefield":
                creatures = [p for p in cands if p.creature]
                if creatures:
                    return seat, max(creatures, key=lambda p: (p.sim.power, p.cmc, -seat.grave.index(p)))
                return seat, max(cands, key=lambda p: (p.cmc, -seat.grave.index(p)))
            return seat, max(cands, key=lambda p: (not p.land, p.cmc, -seat.grave.index(p)))
        return None

    def _return(self, a, src, n, xval):
        ex = a.extra
        moved = 0
        for _ in range(n):
            pick = self._grave_pick(ex)
            if pick is None:
                break
            seat, plan = pick
            seat.grave.remove(plan)
            if seat is self:
                moved += 1
            st = self._stat(plan.name)
            if ex.get("to", "battlefield") == "hand":
                self.hand.append(plan)
                if st[DRAWN] is None:
                    st[DRAWN] = self.t
                continue
            if plan.land:
                self._land_in(plan, bool(ex.get("tapped", True)))
                continue
            if plan.creature:
                sim = plan.sim
                b = _Body(plan, plan.name, 1, sim.power, sim.tough, sim.kw, plan.types, plan.ctypes, False,
                          plan.legendary, plan.colors, -1)
                b.tapped = bool(ex.get("tapped"))
                self.it = b
                self._enter_body(b, xval)
            else:
                pm = _Perm(plan, -1)
                pm.tapped = bool(ex.get("tapped"))
                self._enter_perm(pm, xval)
        if moved:
            self._fire_simple("leaves_grave")

    def _sac_fire(self, ent):
        lst = self._idx().get("sac")
        if not lst or self.out is not None:
            return
        for src, u in lst:
            a = _first(u)
            if not self._fits(a.subject, ent, False):
                continue
            if ONCE in a.subject:
                if id(src) in self.once:
                    continue
                self.once.add(id(src))
            self._run(u, src)

    def _ability_discount(self, kinds):
        """Cost reducers on activated abilities of permanents of these kinds (Sam: Foods' abilities cost {1} less)."""
        r = 0
        for a in self.reducers:
            if a.extra.get("kind") == "ability" and (not a.subject or a.subject & kinds):
                r += _int(a.amount)
        return r

    def _value(self, a, xval=0):
        """What an activation is worth, in damage-like points, to choose between it and attacking."""
        if a.effect == "multi":
            return sum(self._value(part, xval) for part in a.extra["parts"])
        e, n = a.effect, self._amt(a.amount, 0, xval)
        living = sum(1 for v in self.opps if v.out is None)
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
        if e == "return":
            pick = self._grave_pick(a.extra)
            if pick is None:
                return 0
            return 2 * max(1, pick[1].sim.power) if a.extra.get("to", "battlefield") == "battlefield" and pick[1].creature else 2
        return 0

    def _activate(self):
        """Main phase 1: {T} abilities on bodies that wouldn't deal more by attacking, and planeswalkers' plus
        lines (one a turn)."""
        o = self._target()
        board = o.units() if o is not None else []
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
        clue_cost = max(0, 2 - self._ability_discount({"clue"}))
        while self.clues and len(self.pool) >= clue_cost and not self.over:
            self._commit(self._pay(clue_cost, {}, treasure=False))
            self._sacrifice("clue")
            self._draw(1, None)
        food_cost = max(0, 2 - self._ability_discount({"food"}))  # H5: gain 3 while life <= food_life_below
        while self.food and self.life <= self.food_life_below and len(self.pool) >= food_cost and not self.over:
            self._commit(self._pay(food_cost, {}, treasure=False))
            self._sacrifice("food")
            self._gain(3)
        blood_cost = max(0, 1 - self._ability_discount({"blood"}))  # H6: a dead land in hand, {1} spare
        while (self.blood and len(self.lands) >= self.blood_land_floor and any(p.land for p in self.hand)
               and len(self.pool) >= blood_cost and not self.over):
            self._commit(self._pay(blood_cost, {}, treasure=False))
            land = next(p for p in self.hand if p.land)
            self.hand.remove(land)
            self.cur["discarded"] += 1
            self._to_grave(land, "hand")
            self._sacrifice("blood")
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
        T = self.table
        if T.depth >= T.max_depth or self.over or self.out is not None:
            return
        a = self._choose(u) if type(u) is tuple else u
        cond = a.extra.get("if")
        if cond is not None and not self._holds(cond, src, body):
            return  # a condition the engine evaluates (spec 2026-10-21 s.7.8); "cond" below is the half-the-time fallback
        if a.extra.get("cond") and self.rm.random() >= self.cond_p:
            return
        cost = a.extra.get("cost")
        if cost is not None and a.when != "act":  # "you may pay {2} / sacrifice a land. If you do, ...": paid or skipped
            x = self._pay_cost(cost, src)
            if x is None:
                return
            if cost.get("x"):
                xval = x
        if src.cmdr >= 0 and a.when not in ("etb", "spell"):
            self.cur["fires"] += 1
        T.depth += 1
        self._apply(a, src, body, dmg, opp, xval, times)
        T.depth -= 1

    def _choose(self, alts):
        for e in _MODAL_PREF:
            for a in alts:
                if a.effect == e and (e != "removal" or self._useful(a)):
                    return a
        return alts[0]

    def _amt(self, amount, dmg=0, xval=0, src=None, body=None):
        if type(amount) is int:
            return amount
        if amount == "x":
            return xval
        if amount[0] == "count":
            return self._count(amount[1]) * (amount[2] if len(amount) > 2 else 1)
        if amount[0] == "damage":
            return dmg
        if amount[0] == "stat":  # ("stat", "power" | "toughness", "self" | "it"): this card's, or the body it is about
            ent = src if amount[2] == "self" else (body if body is not None else src)
            if isinstance(ent, _Body):
                self._fresh()  # counters just put on it count
            return _stat(ent, amount[1])
        if amount[0] == "ctr":  # ("ctr", kind): this card's counters of that kind (+1/+1 included)
            return _ctrs(src, amount[1])
        if amount[0] == "grave":  # ("grave", subject): cards in my graveyard that fit
            return sum(1 for p in self.grave if self._fits(amount[1], p, False))
        return 1

    def _holds(self, c, src, body):
        """A condition the translator read (spec 2026-10-21 s.7.8) against the game: a count of what I control, my
        turn, this turn's casts or entries, cards in hand, life, lands, this card's counters or power, the spell's
        own power, the most life an opponent lost this turn, the life I gained. Anything else is the cond_p coin."""
        k = c[0]
        if k == "all":
            return all(self._holds(x, src, body) for x in c[1:])
        if k == "my_turn":
            return self.mine
        if k == "count":
            v, cmp, n = self._count(c[1]), c[2], c[3]
        elif k == "cast":
            v, cmp, n = sum(1 for p in self.cast_turn if self._fits(c[1], p, False)), c[2], c[3]
        elif k == "entered":
            other = len(c) > 4 and c[4] == "other"
            v, cmp, n = sum(getattr(e, "n", 1) for e in self.entered_turn
                            if not (other and e is src) and self._fits(c[1], e, False)), c[2], c[3]
        elif k == "ctr":
            v, cmp, n = _ctrs(src, c[1]), c[2], c[3]
        elif k == "stat_it":
            v, cmp, n = _stat(body if body is not None else src, c[1]), c[2], c[3]
        elif k == "hand":
            v, cmp, n = len(self.hand), c[1], c[2]
        elif k == "life":
            v, cmp, n = self.life, c[1], c[2]
        elif k == "lands":
            v, cmp, n = len(self.lands), c[1], c[2]
        elif k == "power":
            v, cmp, n = _stat(src, "power"), c[1], c[2]
        elif k == "opp_lost":
            v, cmp, n = max((o.lost_turn for o in self.opps if o.out is None), default=0), c[1], c[2]
        elif k == "gained":
            v, cmp, n = self.gained_turn, c[1], c[2]
        elif k == "grave":
            v, cmp, n = sum(1 for p in self.grave if self._fits(c[1], p, False)), c[2], c[3]
        elif k == "grave_types":
            types = set()
            for p in self.grave:
                types |= p.ctypes | ({"land"} if p.land else set())
            v, cmp, n = len(types & {"land", "creature", "artifact", "enchantment", "instant", "sorcery",
                                     "planeswalker", "battle"}), c[1], c[2]
        else:
            return self.rm.random() < self.cond_p
        return _CMP[cmp](v, n)

    def _count(self, subj):
        if not subj:
            return self.nb
        if "hand" in subj:
            return len(self.hand)
        if "opponent" in subj:
            return sum(1 for v in self.opps if v.out is None)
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
        if not m[0]:  # the counted artifact tokens (Treasure, Food, Clue, Blood) for a subject they fit
            counts = {"treasure": self.treasure, "food": self.food, "clue": self.clues, "blood": self.blood}
            types, pos, quals = m[1], m[2], set(m[3])
            if types <= {"blood"} and not quals - {"token"}:
                if types:
                    n += self.blood
                elif pos & {"treasure", "food", "clue"}:
                    n += sum(counts[k] for k in pos if k in counts)
                elif (pos == {"artifact"} or (not pos and "token" in quals)):
                    n += sum(counts.values())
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
        if e == "multi":  # one activation with several effects (Forge chains, "draw two, then mill a card")
            for part in ex["parts"]:
                self._apply(part, src, body, dmg, opp, xval, times)
            return
        n = self._amt(a.amount, dmg, xval, src, body) * times
        if e == "energy":
            self.energy += n
            return
        if e == "draw":
            if ex.get("clue"):
                self.clues += n
                return
            who = ex.get("who")
            if who in ("opponent", "all"):
                for o in (self._victims(ex if who == "opponent" else {"who": "each"}, opp)):
                    if hasattr(o, "_draw"):
                        o._draw(n, None)
                if who == "opponent":
                    return
            until = ex.get("until") if ex.get("impulse") else None
            if until and until != "ever":  # exiled, playable for a while (spec 2026-10-21 s.10.6)
                before = len(self.hand)
                self._draw(n, src.name, quiet=True)
                if until == "turn" and not self.mine:
                    del self.hand[before:]  # "this turn" on another seat's turn: never castable here
                else:
                    expiry = self.t if until == "turn" else self.t + 1
                    for p in self.hand[before:]:
                        self.impulse[id(p)] = expiry
            else:
                self._draw(n, src.name)
            if ex.get("discard"):
                self._discard(self._amt(ex["discard"], dmg, xval, src, body) * times)
        elif e == "tokens":
            self._tokens(a, src, n, xval)
        elif e == "drain":
            for o in self._victims(ex, opp):
                self._hurt(o, n, 1, src.name)
        elif e == "mill":
            who = ex.get("who")
            if who in ("self", "all"):
                self.mill(n, self.k)
                if who == "self":
                    return
            for o in self._victims({"who": "each"} if who == "all" else ex, opp):
                self._mill(o, n)
        elif e == "food":
            self.food += n
        elif e == "blood":
            self.blood += n
        elif e == "lose":
            self.hurt(n, 1, self.k)  # life I lose to my own card: a drain from myself (the KO tables need a payer)
        elif e == "discard":
            if ex.get("who") in ("one", "each"):
                for o in self._victims(ex, opp):
                    if hasattr(o, "_discard"):
                        o._discard(n)
            else:
                self._discard(n)
        elif e == "tap":
            o = self._victim(opp)
            if o is not None:
                o.freeze(n)
        elif e == "return":
            self._return(a, src, n, xval)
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
                o.poison(n, self.k)
        elif e == "extra_combat":
            self.extra = min(self.extra + n, self.max_extra)

    def _victim(self, opp):
        return opp if opp is not None and opp.out is None else self._target()

    def _victims(self, ex, opp):
        if ex.get("who") == "each":
            return [v for v in self.opps if v.out is None]
        o = self._victim(opp)
        return [] if o is None else [o]

    def _boost(self, a, src, body, xval, times):
        """Counters (they stay), one-turn pumps and keyword grants: on the card itself, the creature the trigger is
        about, the team (a subject) or my best body (a target). times: the trigger happened that many times at once (a
        stack of n tokens entered or attacked), so counters and pumps come n times; but when they go on the stack the
        trigger is about, each of its n gets them once (they're per member already). Grants come once."""
        e, ex = a.effect, a.extra
        scope = ex.get("scope")
        kind = ex.get("kind", "p1p1") if e == "counters" else None
        if kind not in (None, "p1p1") and scope == "self" and isinstance(src, _Perm):
            src.ctrs[kind] = src.ctrs.get(kind, 0) + self._amt(a.amount, 0, xval, src, body) * times
            self.dirty = True
            return
        if isinstance(scope, frozenset) or e == "counters" and scope == "team":
            subj = scope if isinstance(scope, frozenset) else ex.get("subject") or _EMPTY
            other = ex.get("other")
            tgts = [b for b in self.bodies if not (other and b is src) and self._fits(subj, b, True)]
        elif scope in ("self", "it", "returned"):
            if scope == "returned":  # the card a return in this trigger brought back ("it gains haste")
                b = self.it
            else:
                b = src if scope == "self" and isinstance(src, _Body) else body if isinstance(body, _Body) else (
                    src if isinstance(src, _Body) else None)
            tgts = [b] if b is not None and b in self.bodies else []
            if b is body or scope == "returned":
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
            n = self._amt(a.amount, 0, xval, src, body) * times
            for b in tgts:
                if kind == "p1p1":
                    b.ctr += n
                else:
                    b.ctrs[kind] = b.ctrs.get(kind, 0) + n
        elif e == "grant":
            for b in tgts:
                b.eot_kw |= a.amount
        else:
            p, t = (self._amt(a.amount, 0, xval, src, body) * times,
                    self._amt(ex.get("t", 0), 0, xval, src, body) * times)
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
        if ex.get("ctr"):  # it enters with +1/+1 counters (Gimbal's Gremlin)
            b.ctr = self._amt(ex["ctr"], 0, xval, src)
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

    def _expire_impulse(self):
        """My end step: cards exiled with "may play" whose time is up leave the hand (not a discard, not stuck)."""
        if not self.impulse:
            return
        t = self.t
        gone = [p for p in self.hand if self.impulse.get(id(p), t + 99) <= t]
        if gone:
            self.hand = [p for p in self.hand if self.impulse.get(id(p), t + 99) > t]
        self.impulse = {k: v for k, v in self.impulse.items() if v > t}

    def _draw(self, n, src, quiet=False):
        """quiet: an exile-and-play, not a draw: "whenever you draw" doesn't fire."""
        for _ in range(n):
            if self.out is not None:
                return
            if not self.lib:
                self.table.decked(self)  # a draw from an empty library: out
                return
            p = self.lib.pop()
            self.hand.append(p)
            self.drawn_turn += 1
            self.drawn_n += 1
            self.cur["drew"] += 1
            st = self._stat(p.name)
            if st[DRAWN] is None:
                st[DRAWN] = self.t
            if src:
                self._stat(src)[CARDS] += 1
            lst = None if quiet else self._idx().get("on_draw")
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
        gone = [p for i, p in enumerate(self.hand) if i in drop]
        self.hand = [p for i, p in enumerate(self.hand) if i not in drop]
        self.cur["discarded"] += min(k, len(order))
        for p in gone:
            self._to_grave(p, "hand")

    def _gain(self, n):
        if n <= 0:
            return
        self.life += n
        self.gained_turn += n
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
                    p += self._amt(ex["p"], src=pm)
                    t += self._amt(ex["t"], src=pm)
                    kw |= ex["kw"]
                b.p, b.t, b.kw = p, t, kw
            for src, a in self.anthems:
                ex = a.extra
                if ex.get("cond") and self.t < self.cond_from:
                    continue
                if ex.get("if") is not None and not self._holds(ex["if"], src, None):
                    continue
                pa, ta = self._amt(a.amount, src=src), self._amt(ex.get("t", 0), src=src)
                for b in self._static_targets(src, ex):
                    b.p += pa
                    b.t += ta
            for src, a in self.grants:
                ex = a.extra
                if ex.get("cond") and self.t < self.cond_from:
                    continue
                if ex.get("if") is not None and not self._holds(ex["if"], src, None):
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

    def _once_ok(self, src, a):
        """"This ability triggers only once each turn" (the ONCE marker): the first time this turn, and not again."""
        if ONCE not in a.subject:
            return True
        if id(src) in self.once:
            return False
        self.once.add(id(src))
        return True

    def _fire_simple(self, when, each_only=False):
        lst = self._idx().get(when)
        if not lst:
            return
        for src, u in lst:
            if self.over or self.out is not None:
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

    def _their_event(self, when, n, ent=_THEIRS):
        """Another seat's creature entering or dying (n of them): my triggers that watch theirs or any."""
        lst = self._idx().get(when)
        if not lst or n <= 0 or self.out is not None:
            return
        for src, u in lst:
            a = _first(u)
            if a.extra.get("whose", "any") == "mine" or not self._fits(a.subject, ent, True):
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
        equipment falls off, auras go with it; the other seats' triggers that watch my creatures dying fire."""
        k = b.n if k is None else min(k, b.n)
        if k <= 0:
            return
        self.cur["deaths"] += k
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
        eqd = self._leave(b, k)
        for src, u, n in fired:
            self._run(u, src, body=b, times=n)
        if b.plan is not None:
            for u in b.plan.when.get("self_dies", ()):
                self._run(u, b, body=b)
        for pm, u in eqd:
            self._run(u, pm, body=b)
        self.table.others_event(self, "dies", k, b)

    def _leave(self, b, k, bounce=False):
        """k of a body's stack leave the battlefield (no triggers): the commander goes home, a bounced card back to
        hand, equipment falls off, auras go. Returns the equipment "dies" lines to run."""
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
            elif bounce and not b.token and b.plan is not None:
                self.hand.append(b.plan)
            elif not b.token and b.plan is not None:
                self._to_grave(b.plan, "battlefield")
        return eqd

    def _remove_perm(self, pm, bounce=False):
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
        elif bounce:
            self.hand.append(pm.plan)
        else:
            self._to_grave(pm.plan, "battlefield")

    # ---------------------------------------------------------------- hurting the other seats
    def _hurt(self, v, n, cause, name):
        if n <= 0 or v.out is not None:
            return
        v.hurt(n, cause, self.k)
        self.cur["damage"] += n
        self._stat(name)[DAMAGE] += n

    def _mill(self, v, n):
        k = v.mill(n, self.k)
        if k > 0:
            self.cur["milled"] += k

    def _burn(self, n, name, opp):
        """Burn to the face when it's lethal, else on a blocker that would stop an attack, else to the target; an
        opponent's aimed burn goes where _aim said."""
        if n <= 0:
            return
        aim = self.aim
        if aim is None and not self.is_me:
            aim = self._aim_ex("burn", {}, n)  # an opponent's burn, from a trigger or an activation: the same rule
            if aim is None:
                return
        if aim is not None:
            v, ent = aim
            self.aim = None
            if ent is None:
                self._hurt(v, n, 2, name)
            else:
                v.take_removal(ent, self.k)
            return
        o = self._victim(opp)
        if o is None:
            return
        lethal = [v for v in self.opps if v.out is None and v.life <= n]
        if lethal:
            self._hurt(o if o in lethal else lethal[0], n, 2, name)
            return
        u = self._stopper(o, n)
        if u is not None:
            o.take_removal(u, self.k)
        else:
            self._hurt(o, n, 2, name)

    def _stopper(self, v, dmg):
        """The biggest blocker of seat v that the damage kills (None = any) and that would stop one of my attacks:
        it can block one of my bodies and kills it or survives it. A unit, or None."""
        board = v.units()
        if not board:
            return None
        self._fresh()
        mine = [b for b in self.bodies if b.p > 0 and not b.kw & DEFENDER]
        best = None
        for x in board:
            if dmg is not None and x[1] > dmg:
                continue
            for b in mine:
                k = b.kw
                if k & UNBLOCKABLE or (k & FLYING and not x[2]):
                    continue
                if x[0] >= b.t or x[1] > b.p:
                    if best is None or x[0] + x[1] > best[0] + best[1]:
                        best = x
                    break
        return best

    def _removal(self, ex, n, opp):
        if not self.is_me:  # an opponent's removal, cast, triggered or activated: the kappa-weighted threat
            for _ in range(n):
                aim = self.aim if self.aim is not None else self._aim_ex("removal", ex, 1)
                self.aim = None
                if aim is None:
                    return
                v, ent = aim
                if ex.get("edict"):
                    v.edict(self.k)
                elif ent is not None:
                    v.take_removal(ent, self.k, bounce=bool(ex.get("bounce")))
            return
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
            v, u = pick
            if ex.get("edict"):
                v.edict(self.k)
            else:
                v.take_removal(u, self.k, bounce=bool(ex.get("bounce")))

    def _removal_target(self, dmg, edict, opp):
        o = self._victim(opp)
        order = ([o] if o is not None else []) + [v for v in self.opps if v is not o and v.out is None]
        for v in order:
            board = v.units()
            if not board:
                continue
            if edict:
                return v, min(board, key=_SIZE)
            u = self._stopper(v, dmg) if v is o else None
            if u is None:
                killable = [x for x in board if dmg is None or x[1] <= dmg]
                if killable:
                    u = max(killable, key=_SIZE)
            if u is not None:
                return v, u
        return None

    def _my_wipe(self, ex, dmg, xval):
        """My wipe: every other seat's creatures it kills (a held counter at the table stops it; a held team
        protection spares that seat), mine too unless it's one-sided."""
        cut = ex.get("dmg")
        cut = None if cut is None else self._amt(cut, dmg, xval)
        countered, spared = self.table.answers(self)
        if countered:
            return
        for v in self.opps:
            if v.out is None and v not in spared:
                v.take_wipe(cut, self.k)
        if not ex.get("one_sided"):
            self._fresh()
            for b in [b for b in self.bodies if not b.kw & INDESTRUCTIBLE and (cut is None or b.t <= cut)]:
                if b in self.bodies:
                    self._kill(b)

    def _answer(self, kind):
        """A held counterspell ("counter") or protection card ("protect") stops it, if its mana was left up: a
        counter stops anything, protection stops removal (one target) or, team-wide, a wipe; nothing but a counter
        stops an edict. None when nothing answers."""
        for p in self.hand:
            if p.counter:
                a = "counter"
            elif p.protect and (p.protect_team if kind == "wipe" else kind == "removal"):
                a = "protect"
            else:
                continue
            if p.cost <= self.open:
                self.hand.remove(p)
                self.open -= p.cost
                st = self._stat(p.name)
                st[CAST] += 1
                if st[TURN_CAST] is None:
                    st[TURN_CAST] = self.t
                self.cur["cast"].append(p.name)
                self._to_grave(p, "stack")
                return a
        return None

    # ---------------------------------------------------------------- combat
    def _attack_units(self, ready_only=False):
        """My attack-capable bodies as combat units (one per member of a stack, biggest first: the order _blocks
        reads): power above 0, no defender; ready_only leaves out tapped and summoning-sick ones."""
        units = []
        for b in self.bodies:
            if b.p <= 0 or b.kw & DEFENDER:
                continue
            if ready_only and (b.tapped or b.sick and not b.kw & HASTE):
                continue
            units += [b] * b.n
        units.sort(key=lambda b: -b.p)
        return units

    def _forecast(self, units, v):
        """What these attackers (biggest first) would do against seat v under its own block rule (_blocks is
        deterministic, so a pilot foresees the blocks exactly): [life damage through, poison through, power of mine
        that dies, power of its blockers that die, the attackers that die without killing their blocker]. Double
        strike hits twice, first strike before the blocker hits back, deathtouch kills; trample's overflow, pumps and
        tricks are left out (H1a and H1b, data/playtest.json)."""
        out = [0, 0, 0, 0, []]
        if not units:
            return out
        for b, bl in zip(units, self._blocks(units, v)):
            k = b.kw
            if bl is None:
                out[1 if k & INFECT else 0] += b.p * (2 if k & DOUBLE_STRIKE else 1)
                continue
            x = bl[0]
            kills = b.p >= x[1] or (k & DEATHTOUCH and b.p > 0)
            back = sum(y[0] for y in bl)
            if k & (FIRST_STRIKE | DOUBLE_STRIKE) and kills:
                back -= x[0]
            if kills:
                out[3] += x[0]
            if back >= b.t and not k & INDESTRUCTIBLE:
                out[2] += b.p
                if not kills:
                    out[4].append(b)
        return out

    def _through(self, units, v):
        """(life damage, poison) these attackers would connect for against seat v: what a player counts as "my clock"
        on a seat (H1a)."""
        f = self._forecast(units, v)
        return f[0], f[1]

    def _target(self):
        """The living seat with the fewest turns to kill (life, poison, commander damage, library), ties to lower
        life, fewer blockers, then seat order. The clock counts the damage my attackers would connect for under that
        seat's own blocks (H1a, engine.target_by_through); with the flag off, raw power, as the build did."""
        self._fresh()
        by_through = self.target_by_through
        units = self._attack_units()
        if by_through:
            raw = infect = 0
        else:
            raw = sum(b.p * (2 if b.kw & DOUBLE_STRIKE else 1) for b in units if not b.kw & INFECT)
            infect = sum(b.p * (2 if b.kw & DOUBLE_STRIKE else 1) for b in units if b.kw & INFECT)
        best = None
        for v in self.opps:
            if v.out is not None:
                continue
            if by_through:
                life_d, pois_d = self._through(units, v)
                turns = v.life / life_d if life_d > 0 else math.inf
                if pois_d:
                    turns = min(turns, (10 - v.pois) / pois_d)
            else:
                turns = v.life / max(1, raw)
                if infect:
                    turns = min(turns, (10 - v.pois) / infect)
            for b in self.bodies:
                if b.cmdr >= 0 and b.p > 0:
                    turns = min(turns, (21 - v.cmd.get((self.k, b.cmdr), 0)) / b.p)
            milled = v.mill_by.get(self.k, 0)
            if milled and self.t > 1:
                turns = min(turns, v.lib_n / (milled / (self.t - 1)))
            key = (turns, v.life, v.nb_units(), v.k)
            if best is None or key < best[0]:
                best = (key, v)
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
        big = max(able, key=_SIZE)
        return (b.p >= big[1] or bool(k & DEATHTOUCH)) and (b.token or b.plan is None or b.plan.cmc <= big[3])

    def _combat(self):
        self._fresh()
        self._fire_simple("begin_combat")
        if self.over or self.out is not None:
            return
        o = self._target()
        if o is None:
            return
        self._fresh()
        board = o.units()
        ready = [b for b in self.bodies if not b.tapped and (not b.sick or b.kw & HASTE) and not b.kw & DEFENDER
                 and b.p > 0]
        if not ready:
            return
        if self.reserve:
            ready = self._reserve(ready, o)
            if not ready:
                return
        total = sum(b.p * b.n * (2 if b.kw & DOUBLE_STRIKE else 1) for b in ready)
        lethal = total >= o.life
        rewards = any(b.cmdr >= 0 and b.plan is not None and b.plan.rewards for b in self.bodies)
        att = [b for b in ready if lethal or not board or rewards and b.token or self._should_attack(b, board)]
        swarm = [b for b in ready if b.token and b not in att]
        if swarm and sum(b.n for b in swarm) >= self.swarm * len(board):
            att += swarm  # more tokens than their blockers can stop: most get through
        if self.exchange is not None and len(att) < len(ready):
            att = self._join(att, [b for b in ready if b not in att], o)
        if not att:
            return
        for b in att:
            if not b.kw & VIGILANCE:
                b.tapped = True
        self.attackers = att
        self._attack_triggers(att, o)
        self.attackers = None
        if self.over or self.out is not None or o.out is not None:
            return
        self._fresh()
        att = [b for b in att if b.n > 0 and b in self.bodies and b.p > 0]
        units = []
        for b in att:
            units += [b] * b.n
        units.sort(key=lambda b: -b.p)
        blocks = self._blocks(units, o)
        self._damage(units, blocks, o)

    def _reserve(self, ready, o):
        """H10b: when an opponent's whole board could deal my life or more next turn, keep the biggest-toughness
        ready bodies home, each absorbing the largest remaining attacker, until the unblocked power is under my life.
        Vigilance bodies attack and still block, so they absorb first. The rest of ready attacks. A target the whole
        attack would kill (power against its life, blocks aside) doesn't count: it won't swing back."""
        total = sum(b.p * b.n * (2 if b.kw & DOUBLE_STRIKE else 1) for b in ready)
        threats = [v for v in self.opps if v.out is None and not (v is o and total >= v.life)]
        worst = max((sorted(v.swing_powers(), reverse=True) for v in threats), key=sum, default=[])
        if sum(worst) < self.life:
            return ready
        incoming = list(worst)
        for b in self.bodies:
            if b.kw & VIGILANCE and b.n > 0:
                for _ in range(b.n):
                    if incoming:
                        incoming.pop(0)
        keep = []
        for b in sorted((b for b in ready if not b.kw & VIGILANCE), key=lambda b: (-b.t, b.p)):
            if sum(incoming) < self.life or not incoming:
                break
            keep.append(b)
            for _ in range(b.n):
                if incoming:
                    incoming.pop(0)
        return [b for b in ready if b not in keep]

    def _join(self, att, extra, o):
        """H1b (data/playtest.json engine.attack_exchange): the attackers the per-body rule left home join the attack
        on seat o when, under o's own blocks foreseen exactly (_forecast), the damage they add is worth the board they
        cost: gain = extra life damage through (+ poison_weight per extra poison counter), cost = the extra power of
        mine that dies minus the extra power of its blockers that die; they join when gain >= exchange x cost and
        something is gained (damage through, or a board edge). A second look drops the ones that would just die
        without killing their blocker and asks again; the per-body attackers go either way."""
        safe = self._forecast(self._units_of(att), o)
        cand = extra
        for _ in range(2):
            f = self._forecast(self._units_of(att + cand), o)
            gain = (f[0] - safe[0]) + self.poison_weight * (f[1] - safe[1])
            cost = (f[2] - safe[2]) - (f[3] - safe[3])
            if (gain > 0 or cost < 0) and gain >= self.exchange * cost:
                return att + cand
            losers = {id(b) for b in f[4]}
            kept = [b for b in cand if id(b) not in losers]
            if not kept or len(kept) == len(cand):
                return att
            cand = kept
        return att

    @staticmethod
    def _units_of(bodies):
        units = []
        for b in bodies:
            units += [b] * b.n
        units.sort(key=lambda b: -b.p)
        return units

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
            if not match or not self._once_ok(src, a):
                continue
            if ex.get("batch"):
                if sum(b.n for b in match) >= ex.get("min", 1):
                    self._run(u, src, opp=o)
            else:
                for b in match:
                    self._run(u, src, body=b, opp=o, times=b.n)

    def _blocks(self, units, v):
        """The defender blocks greedily: a blocker that kills the attacker and survives first, a trade only against
        power 3+, chumps only when what's unblocked is lethal. Flying needs flying or reach, menace two blockers."""
        free = v.units()
        blocks = [None] * len(units)
        if not free:
            return blocks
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
            pick = min(kill, key=_SIZE) if kill else None
            if pick is None and mortal and b.p >= self.trade_min:
                trade = [x for x in can if x[0] >= b.t]
                pick = min(trade, key=_SIZE) if trade else None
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
            if not (life >= v.life or poison >= 10 - v.pois
                    or any(c and c >= 21 - v.cmd.get((self.k, j), 0) for j, c in enumerate(cmd))):
                break
            chumped = False
            for i, b in enumerate(units):
                k = b.kw
                if blocks[i] is not None or k & UNBLOCKABLE:
                    continue
                can = [x for x in free if not k & FLYING or x[2]]
                need = 2 if k & MENACE else 1
                if len(can) >= need:
                    pick = sorted(can, key=_SIZE)[:need]
                    for x in pick:
                        free.remove(x)
                    blocks[i] = pick
                    chumped = True
                    break
            if not chumped:
                break
        return blocks

    def _damage(self, units, blocks, v):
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
            if d <= 0 or v.out is not None:
                continue
            cur["combat"] += d
            if b.kw & INFECT:
                v.poison(d, self.k)
                self._stat(b.name)[DAMAGE] += d
            else:
                if b.cmdr >= 0:
                    key = (self.k, b.cmdr)
                    v.cmd[key] = v.cmd.get(key, 0) + d
                self._hurt(v, d, 0, b.name)
            if b.kw & LIFELINK:
                self._gain(d)
        for x in dead_theirs:
            if v.out is None:
                v.kill_unit(x)
        # combat damage triggers
        for b, (cnt, d) in hits.items():
            if b.plan is not None:
                for u in b.plan.when.get("self_hit", ()):
                    self._run(u, b, body=b, dmg=d, opp=v)
            for pm in list(b.eq):
                for u in pm.plan.when.get("eq_hit", ()):
                    self._run(u, pm, body=b, dmg=d, opp=v)
        lst = self._idx().get("hit")
        if lst and hits:
            for src, u in lst:
                if self.over or self.out is not None:
                    break
                a = _first(u)
                ex = a.extra
                match = [(b, c, d) for b, (c, d) in hits.items()
                         if not (ex.get("other") and b is src) and self._fits(a.subject, b, True)]
                if not match:
                    continue
                if ex.get("batch"):
                    if sum(c for _, c, _ in match) >= ex.get("min", 1):
                        self._run(u, src, dmg=sum(d for _, _, d in match), opp=v)
                else:
                    for b, c, d in match:
                        self._run(u, src, body=b, dmg=d // c, opp=v, times=c)
        for b, n in dead_mine.items():
            if b in self.bodies:
                self._kill(b, n)

    # ---------------------------------------------------------------- the rate model's view of me
    def _threat(self):
        """My best creature to remove (the rate model's rule): power, +4 for a commander with abilities, +2 for a
        body with abilities; hexproof skipped."""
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

    def _power(self):
        self._fresh()
        return sum(b.p * b.n for b in self.bodies if b.p > 0)


# ------------------------------------------------------------------------------------------------ the rate model
def _stat(ent, what):
    """A body's power or toughness (a plan's printed one; 0 for a noncreature permanent or nothing)."""
    if isinstance(ent, _Body):
        return ent.p if what == "power" else ent.t
    sim = getattr(ent, "sim", None)
    if sim is not None and getattr(sim, "creature", False):
        return sim.power if what == "power" else sim.tough
    return 0


def _ctrs(ent, kind):
    if ent is None:
        return 0
    if kind == "p1p1":
        return getattr(ent, "ctr", 0)
    return getattr(ent, "ctrs", {}).get(kind, 0)


class _Rate:
    """One opponent of the superseded rate model (the no-DB fallback): the cards it sees are removal, a wipe or a
    blocker by WotC's rates, kappa-scaled where they are interaction; it never answers anything."""
    lost_turn = 0
    pilot = False
    name = None

    def __init__(self, table, k, o, rng):
        P = table.P
        O, E = P["opponents"], P["engine"]
        self.table, self.k, self.o, self.rng, self.O = table, k, o, rng, O
        kappa = P["kappa"]
        self.p_rem = kappa * O["removal_per99"] / 99
        self.p_rw = self.p_rem + kappa * O["wipe_per99"] / 99
        self.p_rwc = self.p_rw + O["creature_per99"] / 99
        self.tbl = [list(b) + [None] for b in (P.get("blockers") or [E["default_blocker"]])]
        self.hand_size = E["hand"]
        self.t = 0
        self.life, self.pois, self.lib_n, self.drawn_n = O["life"], 0, O["library"], 0
        self.lost, self.pois_by, self.mill_by, self.cmd = {}, {}, {}, {}
        self.blow = 0
        self.out = None
        self.board, self.pend, self.rem, self.wipe = [], [], 0, 0
        self.frozen = []  # blockers a tap effect froze until my next turn
        self.cur = {"cast": []}
        self.opps = []

    def setup(self):
        for _ in range(self.hand_size):
            self._card()

    def new_round(self):
        pass

    def _card(self):
        r = self.rng.random()
        if r < self.p_rem:
            self.rem += 1
        elif r < self.p_rw:
            self.wipe += 1
        elif r < self.p_rwc:
            self.pend.append(list(self.tbl[self.rng.randrange(len(self.tbl))]))

    # the other seats' view
    def units(self):
        if self.out is not None:
            return []
        return [u for u in self.board if u not in self.frozen]  # a copy: a block takes from the attacker's list

    def swing_powers(self):
        return [u[0] for u in self.board if u[0] > 0] if self.out is None else []

    def freeze(self, n):
        """A tap effect: my n biggest blockers can't block until my next turn."""
        for u in sorted((u for u in self.board if u not in self.frozen), key=_SIZE, reverse=True)[:n]:
            self.frozen.append(u)

    def nb_units(self):
        return len(self.board) if self.out is None else 0

    def power(self):
        return sum(x[0] for x in self.board) if self.out is None else 0

    def best_threat(self, dmg, any_perm):
        best = None
        for x in self.units():
            if (dmg is None or x[1] <= dmg) and (best is None or x[0] > best[0]):
                best = (x[0], x)
        return best

    def kill_unit(self, u):
        if u in self.board:
            self.board.remove(u)
            self.table.others_event(self, "dies", 1)

    def take_removal(self, ent, by, bounce=False):
        if ent not in self.board:
            return False
        self.board.remove(ent)
        if bounce:
            self.pend.append(ent)  # back to their hand: it comes back when they can pay again
        else:
            self.table.others_event(self, "dies", 1)
        return True

    def edict(self, by):
        if self.board:
            self.kill_unit(min(self.board, key=_SIZE))

    def take_wipe(self, cut, by):
        keep = [x for x in self.board if cut is not None and x[1] > cut]
        n = len(self.board) - len(keep)
        self.board = keep
        self.table.others_event(self, "dies", n)

    def hurt(self, n, cause, by):
        if n <= 0 or self.out is not None:
            return
        self.life -= n
        self.lost_turn += n
        lost = self.lost.get(by)
        if lost is None:
            lost = self.lost[by] = [0, 0, 0]
        lost[cause] += n
        self.blow = cause
        self.check()

    def poison(self, n, by):
        if n <= 0 or self.out is not None:
            return
        self.pois += n
        self.pois_by[by] = self.pois_by.get(by, 0) + n
        self.check()

    def mill(self, n, by):
        k = min(n, self.lib_n)
        if k > 0:
            self.lib_n -= k
            self.mill_by[by] = self.mill_by.get(by, 0) + k
        return k

    def check(self):
        _check(self)

    def _answer(self, kind):
        return None

    # its turn (the old spec s.9 rules)
    def turn(self, first):
        T, r, O, t = self.table, self.rng, self.O, self.table.t
        me = T.me
        self.frozen = []  # my untap step
        T.each_event(self, "upkeep")
        if not first:
            if self.lib_n <= 0:
                T.decked(self)
                return
            self.lib_n -= 1
            self.drawn_n += 1
            self._card()
        if r.random() < O["extra_card_p"] and self.lib_n > 0:
            self.lib_n -= 1
            self.drawn_n += 1
            self._card()
        board = self.board
        if len(board) < O["board_cap"]:
            pend = self.pend
            for _ in range(O["blockers_per_turn"]):
                i = next((i for i, c in enumerate(pend) if c[3] <= t), None)
                if i is None or len(board) >= O["board_cap"]:
                    break
                board.append(pend.pop(i))
                T.others_event(self, "enters", 1)
        wiped = False
        if self.wipe and t >= O["wipe_from_turn"] and me.out is None and me.nb >= O["wipe_min_bodies"]:
            if r.random() < O["wipe_p"]:
                self.wipe -= 1
                wiped = True
                self._wipe()
        if not wiped and self.rem and not T.over:
            self._removal()
        for v in T.rates:
            if v.out is None and r.random() < O["blocker_attrition"] and v.board:
                v.board.pop(r.randrange(len(v.board)))
                T.others_event(v, "dies", 1)
        m = T.mirror(t)
        if m > 0 and not T.over:
            others = [v for v in T.rates if v is not self and v.out is None] + ([me] if me.out is None else [])
            if others:
                v = others[r.randrange(len(others))]
                d = int(m) + (1 if r.random() < m - int(m) else 0)
                if d:
                    v.hurt(d, 0, None)
        if not T.over:
            T.each_event(self, "end")

    def _removal(self):
        """Removal at my best threat (or a noncreature engine, at WotC's share) a third of the time, more when I'm
        clearly ahead; else spent elsewhere, half the time on another opponent's blocker."""
        T, r, O = self.table, self.rng, self.O
        me = T.me
        alive = [v for v in T.rates if v.out is None]
        avg = sum(v.power() for v in alive) / len(alive) if alive else 0
        target = None
        if me.out is None:
            me._fresh()
            mine = me._power()
            leader = mine > O["leader_ratio"] * avg and mine >= O["leader_min_power"]
            body, eng = me._threat(), me._engine()
            if (body is not None or eng is not None) and r.random() < (O["target_me_leader"] if leader else
                                                                         O["target_me"]):
                nc = r.random() < O["noncreature_removal_share"]
                target = eng if nc and eng is not None else body
        if target is not None:
            self.rem -= 1
            me.take_removal(target, self.k)
            return
        if r.random() < O["spend_elsewhere"]:
            self.rem -= 1
            if r.random() < O["elsewhere_kills_blocker"]:
                others = [v for v in alive if v is not self and v.board]
                if others:
                    v = others[r.randrange(len(others))]
                    v.kill_unit(max(v.board, key=_SIZE))

    def _wipe(self):
        """Every creature that isn't indestructible dies, the opponents' blockers too, unless an answer stops it."""
        T = self.table
        countered, spared = T.answers(self)
        if countered:
            return
        me = T.me
        if me.out is None and me not in spared:
            me.take_wipe(None, self.k)
        for v in T.rates:
            v.take_wipe(None, self.k)


# ------------------------------------------------------------------------------------------------ the table
def _check(s):
    """A seat at 10 poison, 21 from one commander or 0 life is out, with the cause and who did it: the one who dealt
    the most on that axis; a KO is mine when my deck caused at least half of what it lost there (spec s.8). A life
    KO's cause is the finishing blow's axis (combat, drain or burn: what the winning table records, H3a,
    P["ko_cause"] "blow"), or with "majority" the axis that took most of the life, as the build labelled it."""
    if s.out is not None:
        return
    T = s.table
    me_k = T.me.k
    if s.pois >= 10:
        by = max(s.pois_by, key=lambda k: s.pois_by[k])
        T.eliminate(s, "poison", by, by == me_k)
    elif s.cmd and max(s.cmd.values()) >= 21:
        by = max(s.cmd, key=lambda kc: s.cmd[kc])[0]
        T.eliminate(s, "commander", by, by == me_k)
    elif s.life <= 0:
        tot = sum(sum(v) for v in s.lost.values())
        mine = me_k in s.lost and 2 * sum(s.lost[me_k]) >= tot
        by = me_k if mine else max(s.lost, key=lambda k: sum(s.lost[k]))
        if by is None:
            cause = "table"
        elif T.blow_cause:
            cause = _CAUSES[s.blow]
        else:
            cause = _CAUSES[max(range(3), key=lambda i: s.lost[by][i])]
        T.eliminate(s, cause, by, mine)


class _Table:
    """One game: four seats in turn order, the round loop, and what happens between seats (triggers that watch
    other players, answers, eliminations)."""

    def __init__(self, deck, P, seed, style, pod):
        self.P, self.seed = P, seed
        self.max_turn, self.play_out, self.max_depth = P["max_turn"], bool(P.get("play_out")), P["engine"]["depth"]
        self.mirror_tbl = P.get("mirror") or []
        self.t, self.depth, self.over = 0, 0, False
        self.skip_first = bool(P["engine"].get("first_player_skips_draw"))  # two-player rule; off in a pod (CR 103.8c)
        self.blow_cause = P.get("ko_cause", "blow") != "majority"             # H3a: a life KO's cause is the finishing blow
        self.concede_n = P.get("concede_turns")                                # H2: None plays every last point
        self.game_end = self.game_end_cause = None
        rm = random.Random(seed * 16 + 1)
        me_k = rm.randrange(4)
        me = _Seat(self, me_k, deck, style, random.Random(seed * 16), rm, log=True)
        seats = [None] * 4
        seats[me_k] = me
        others = [k for k in range(4) if k != me_k]
        if pod:
            for o, (k, (odeck, name)) in enumerate(zip(others, pod)):
                seats[k] = _Seat(self, k, odeck, "", random.Random(seed * 16 + 2 + o),
                                 random.Random(seed * 16 + 5 + o), name=name)
            self.names = [seats[k].name for k in others]
            self.rates = []
        else:
            for o, k in enumerate(others):
                seats[k] = _Rate(self, k, o, random.Random(seed * 16 + 2 + o))
            self.names = None
            self.rates = [seats[k] for k in others]
        self.me, self.seats = me, seats
        for s in seats:
            s.opps = [x for x in seats if x is not s]

    def play(self):
        me = self.me
        for s in self.seats:
            s.setup()
        for t in range(1, self.max_turn + 1):
            self.t = t
            for s in self.seats:
                s.t = t
                s.new_round()
            if not self.over:
                self._concede()
            for s in self.seats:
                if s.out is None:
                    s.turn(self.skip_first and t == 1 and s.k == 0)
                if self.over:
                    break
            if me.out is None or me.out == t:
                me.cur["table"] = [{"life": v.life, "bodies": v.nb_units(), "power": v.power(),
                                    "cast": v.cur["cast"]} for v in me.opps]
                me.turns.append(me.cur)
            if self.over:
                break
        return me.log(self)

    def _concede(self):
        """H2 (P["concede_turns"] = N): at the start of a round the table concedes to a seat that has the game
        decided: its attackers would kill every other living seat within N of its attacks (life, or poison; under each
        seat's own blocks, _forecast), the others together could not kill it within N turns, and none of them holds a
        wipe (the one card that undoes a board: "anyone have anything?"). The others go out that round, the leader's
        KOs, by combat (poison when that is the clock that kills). Piloted tables only; None plays every last point,
        as the build did."""
        N = self.concede_n
        if N is None or self.rates:
            return
        living = [s for s in self.seats if s.out is None]
        if len(living) < 2:
            return
        for s in living:
            s._fresh()
        for L in living:
            others = [v for v in living if v is not L]
            if any(p.wipe is not None for v in others for p in v.hand):
                continue
            units = L._attack_units()
            if not units:
                continue
            cause = "combat"
            for v in others:
                life_d, pois_d = L._through(units, v)
                if N * life_d >= v.life:
                    continue
                if pois_d and N * pois_d >= 10 - v.pois:
                    cause = "poison"
                    continue
                break
            else:
                back_life = back_pois = 0
                for v in others:
                    ld, pd = v._through(v._attack_units(), L)
                    back_life += ld
                    back_pois += pd
                if N * back_life >= L.life or (back_pois and N * back_pois >= 10 - L.pois):
                    continue
                me = self.me
                for v in sorted(others, key=lambda v: v is me):  # my own concession last: it may end the game
                    if v.out is None:
                        self.eliminate(v, cause, L.k, L is me)
                return

    def mirror(self, t):
        m = self.mirror_tbl
        if not m:
            return 0
        return m[t] if t < len(m) else m[-1]

    def others_event(self, actor, when, n, ent=_THEIRS):
        """actor's creatures entering or dying (n of them): every other pilot's triggers that watch other players."""
        for s in self.seats:
            if s is not actor and s.pilot and s.out is None:
                s._their_event(when, n, ent)

    def each_event(self, actor, when):
        """actor's upkeep or end step: the other pilots' "each player's" triggers."""
        for s in self.seats:
            if s is not actor and s.pilot and s.out is None:
                s._fire_simple(when, each_only=True)

    def answers(self, caster):
        """The other living seats' answers to caster's wipe: (countered, the seats a team protection spared)."""
        spared = set()
        for v in caster.opps:
            if v.out is None:
                a = v._answer("wipe")
                if a == "counter":
                    return True, spared
                if a == "protect":
                    spared.add(v)
        return False, spared

    def decked(self, s):
        """s draws from an empty library: out. Mill when the seat that milled it most milled at least as many cards
        as it drew (mine when that's me), else nobody's ("decked")."""
        by = max(s.mill_by, key=lambda k: s.mill_by[k]) if s.mill_by else None
        milled = s.mill_by.get(by, 0) if by is not None else 0
        cause = "mill" if by is not None and milled >= s.drawn_n else "decked"
        self.eliminate(s, cause, by, cause == "mill" and by == self.me.k)

    def eliminate(self, s, cause, by, mine):
        t = self.t
        s.out = t
        me = self.me
        if s is me:
            me.died = t
            if me.end is None:
                me.end = t
            if not self.play_out:
                self.over = True
        else:
            me.outs.append([t, cause, mine])
            if mine:
                me.ko_causes.append(cause)
                if me.ko1 is None:
                    me.ko1 = t
            if me.end is None and all(v.out is not None for v in me.opps):
                me.end = t
        if sum(1 for x in self.seats if x.out is None) <= 1:
            self.over = True
            self.game_end, self.game_end_cause = t, cause


# ------------------------------------------------------------------------------------------------ public
def _pod_entries(pod):
    """The opponents as (deck plans, name): pods() entries (their plans cached on the entry) or (lib, cmdrs)."""
    out = []
    for e in pod:
        if isinstance(e, dict):
            d = e.get("_deck")
            if d is None:
                d = e["_deck"] = _deck(e["lib"], e["cmdrs"])
            name = e.get("name") or " + ".join(c.name for c in e["cmdrs"])
        else:
            lib, cmdrs = e[0], e[1]
            d, name = _deck(lib, cmdrs), " + ".join(c.name for c in cmdrs)
        out.append((d, name))
    return out


def _draw_pod(src, cmdrs, seed):
    """The game's pod from its seed (stream 8): three of the source decks, never one led by my commander."""
    names = set()
    for c in cmdrs:
        names.add(c.name)
        names.add(c.name.split(" // ")[0])
    return wotcdecks.sample_pod(src, names, random.Random(seed * 16 + 8))


def play(lib, cmdrs, P, seed, style="", pod=None):
    """One seeded game of a compiled deck (library positions and commanders from simcards.compile_deck) under the
    numbers in P (simcards.params()). style "wide" casts token makers before other bodies. pod: the three opponent
    decks; by default drawn from P["pod_source"] (pcb/wotcdecks.pods()), and without one the rate model plays."""
    if pod is None and P.get("pod_source"):
        pod = _draw_pod(P["pod_source"], cmdrs, seed)
    return _Table(_deck(lib, cmdrs), P, seed, style, _pod_entries(pod) if pod else None).play()


def run(lib, cmdrs, P, seed_set, style="", n=None):
    """The games of one seed set: game i uses seed base + i (P["seeds"][seed_set] = [base, games]); n caps them."""
    base, count = P["seeds"][seed_set]
    deck = _deck(lib, cmdrs)
    src = P.get("pod_source")
    out = []
    for i in range(count if n is None else n):
        seed = base + i
        pod = _pod_entries(_draw_pod(src, cmdrs, seed)) if src else None
        out.append(_Table(deck, P, seed, style, pod).play())
    return out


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
    from . import review  # imported here: review reads this module for its Playtest section
    return end is not None and end < review.GAME_TURNS.get(bracket, 8)


def clear_turn(g, cap=21):
    """The turn the deck cleared the table, for the quality measures (mean end, the paired comparisons, the loop's
    acceptance, the certification): a game the deck didn't win counts at the cap, whether it ran out of turns or the
    deck died. The pace rule is separate: under pace.death_in_window_counts a death inside the window is on pace (the
    user's literal reading), but no measure of "better" ever rewards dying sooner (2026-10-20)."""
    return g["end"] if g["end"] is not None and g.get("died") is None else cap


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
    """A deck's numbers over its games. Turn medians and the mean end count a game the deck didn't win (never ended,
    or it died) as turn 21, one past the cap (clear_turn); ko1 likewise when there was no KO. pace: the shares' ko_by
    and end window (WotC's, the user's rule, by default); on_pace itself comes from the game log, where a death in the
    window counts under the user's literal reading. died_share: the games I went out of; died_median: the turn, over
    those games (None when I never died)."""
    P = simcards.params() if pace is None else None
    pace = pace or P["pace"]["wotc"]
    cap = (P["max_turn"] if P else 20) + 1
    n = len(logs)
    if not n:
        return {"games": 0}
    passed = sum(1 for g in logs if g["on_pace"])
    lo, hi = wilson(passed, n)
    ko1 = [g["ko1"] if g["ko1"] is not None else cap for g in logs]
    end = [clear_turn(g, cap) for g in logs]
    died = [g["died"] for g in logs if g.get("died") is not None]
    w_lo, w_hi = pace["end"]
    causes = collections.Counter(c for g in logs for c in g["ko_causes"])
    share = lambda k: round(k / n, 4)  # noqa: E731
    return {"games": n, "pass_share": share(passed), "interval": [round(lo, 4), round(hi, 4)],
            "ko1_median": statistics.median(ko1), "end_median": statistics.median(end),
            "mean_end": round(statistics.mean(end), 3),
            "ko_by8_share": share(sum(1 for g in logs if g["ko1"] is not None and g["ko1"] <= pace["ko_by"])),
            "end_window_share": share(sum(1 for g in logs if g["end"] is not None and w_lo <= g["end"] <= w_hi)),
            "never_share": share(sum(1 for g in logs if g["end"] is None)),
            "cleared_share": share(sum(1 for g in logs if g["end"] is not None and g.get("died") is None)),
            "too_fast_share": share(sum(1 for g in logs if g["too_fast"])),
            "died_share": share(len(died)), "died_median": statistics.median(died) if died else None,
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
