"""The playtest's swap loop (2026-10-20, spec docs/superpowers/specs/2026-10-19-playtest-design.md section 14): fix
the top hole with a flavor-first swap, test the same games again, repeat; then the rule checks and a net check that
can undo everything. Built like tune.tune, on the state's pool. Code only: no AI, no network (the card DB and the
cached pages), every game seeded.

run() plays the deck's report games (seed set C, the only numbers shown), diagnoses it (pcb/diagnose.py on set A,
the deck's pass share from the confirm set B) and, unless it is report only (the model uncalibrated, the deck built
for bracket 3-4 or tuned, fix False), loops: stop when set B passes the target; take the top certified hole past
WotC's line (pace and closing holes, walled and no reach, wait for the Forge cross-check, spec s.20); for its first two
victims (flavor carriers, WotC staples, want matches and Design cards at a job minimum last, then build score) walk
the flavor tiers (pcb/flavorfit.py: T1 strong flavor, T2 shares a kin signal with the victim, T3 no flavor; with
draws lore or art a carrier is replaced from T1 only), up to 4 candidates a tier that do the hole's job (want matches
and the style first) and keep every counted role inside its range and the bodies floor; test each on set A, paired by
library position, rank the ones whose symptom drops by their mean-end gain and confirm the best of the tier on set B
(confirmed(): mean end lower by more than 2 paired SE, 3 for a carrier; pass share not lower by more than 1 SE; the
symptom lower; too fast no higher than before or 10%); the first tier with a confirmed candidate wins. Caps: 8 swaps,
8 rounds, 3 per hole, 2 victims, the time budget; two rounds without a swap stop it. Then rules.enforce (its fixes are
"Counts" swaps) and the net check on set D (net_ok(): neither number worse by more than 1 SE and one better by more
than 2, else every swap is undone and the record says so). Every swap carries a finding from counts.

Never cut: pets and forced cards, tags pick / tuned / playtest, the commander, the caller's keep (Design mode's
concept cards: design_keep), interaction the questionnaire likes (flavorfit.liked), cards the compiler couldn't read
or whose trigger line it couldn't read. Never add: never-play cards, cut_by_hand names, a pick's replaced card, this
run's cuts, avoid-word matches, illegal or over-limit cards.

run(cdb, model, state, target=None, fix=True, keep=(), recheck=None, progress=None, P=None) -> record (keys below)
design_keep(state)     Design mode's concept cards (signature picks, quoted relationships, interactions, the primary
                       closing path); empty for a Precon build
improves(symptom_before, symptom_after) -> bool   (set A: a candidate is ranked only when the symptom dropped)
confirmed(d, mult, R, symptom_before, symptom_after, fast_before, fast_after, fast_max) -> bool   (set B)
net_ok(d, R) -> bool   (set D)

The record: {"target", "version", "parser_version", "signature" (of the final deck), "pace", "before" / "after"
(playtest.summarize on set C), "wotc" ({p25, p50, p75, percentile}, None for bracket 3-4), "band" ({"low", "high"}:
the pass share at kappa x0.75 and x1.25), "holes" (diagnose.holes on the original deck, acted_on as the loop saw
it), "swaps" ([{"round", "hole", "category", "cut", "add", "finding", "flavor_note", "why", "tier", "tried" (the
candidates tested on set A for that hole so far)}], round "Counts" for rule fixes), "unfilled" ([{"key", "question", "reason", "tried"}]), "stopped", "reverted", "coverage",
"low_confidence", "honesty" ([str], the spec s.17 line first), "seconds", "opponents", "deck"}. New deck entries:
{name, qty 1, slot, card, score, why "Playtest (<question>): <finding>", tag "playtest", replaced, playtest_round,
finding, flavor_note, impact}.
"""
import collections
import time

from . import (builder, deckbrief, designer, diagnose, engine, flavorfit, impact, playtest, reopen, rules, simcards,
               tune, web, wotcdecks)

VERSION = 1
EVASIVE_KW = simcards.FLYING | simcards.MENACE | simcards.UNBLOCKABLE | simcards.TRAMPLE
HONESTY = ("A code model of your deck against three average opponents. Your own games are the real test; log them "
           "on the feedback form.")
REPORT_ONLY_HOLES = {"walled", "no_reach"}  # until the model file carries a passing forge_check (spec s.20)
ROLE_SLOTS = ("ramp", "draw", "removal", "wipe")
_TRIGGER_WORDS = ("when ", "whenever ", "at the beginning")


def design_keep(state):
    """Design mode's concept cards, never cut: the signature picks, every card of a quoted relationship or an
    intended interaction (reopen.signature_cards) and the primary closing path. Empty for a Precon build."""
    dm = state.get("design_mode") or {}
    if state.get("mode") != "design":
        return set()
    sig = [s["name"] for s in dm.get("signature") or []]
    closing = ((dm.get("closing_paths") or {}).get("primary") or {}).get("cards") or []
    return set(sig) | reopen.signature_cards(dm.get("relationships") or [], sig, dm.get("creative_brief")) | set(closing)


def confirmed(d, mult, R, symptom_before, symptom_after, fast_before, fast_after, fast_max):
    """Spec s.14 step 5 on the confirm set: mean end lower by more than mult paired SE, pass share not lower by
    more than guard_se SE, the hole's symptom lower, the too-fast share no higher than before or fast_max."""
    return (-d["end"] > mult * d["end_se"] and d["pass"] >= -R["guard_se"] * d["pass_se"]
            and symptom_after < symptom_before and fast_after <= max(fast_before, fast_max))


def improves(symptom_before, symptom_after):
    """Spec s.14 step 5 on the select set: only candidates whose hole symptom rate dropped are ranked."""
    return symptom_after < symptom_before


def net_ok(d, R):
    """Spec s.14's net check on set D: neither the pass share nor the mean end worse by more than net_worse_se
    paired SE, and at least one better by more than net_better_se."""
    worse = d["pass"] < -R["net_worse_se"] * d["pass_se"] or d["end"] > R["net_worse_se"] * d["end_se"]
    better = d["pass"] > R["net_better_se"] * d["pass_se"] or -d["end"] > R["net_better_se"] * d["end_se"]
    return not worse and better


def _produced(card):
    """The colors a land makes: its produced_mana, or, for the builder's basic stubs (no Scryfall fields), the
    basic's own color from its name."""
    pm = card.get("produced_mana")
    if pm is not None:
        return set(pm)
    name = (card.get("name") or "").replace("Snow-Covered ", "")
    return {c for c, n in builder.BASICS.items() if n == name}


def _unread_trigger(sim):
    """A card whose trigger line the compiler couldn't read: it would only look useless because the test can't
    read it."""
    return any(ln.strip().lower().startswith(_TRIGGER_WORDS) for ln in sim.unparsed or ())


def _effect_words(sim):
    """A card's modelled effect in plain words, for the finding."""
    out = []
    if sim.land:
        out.append("a land")
    if sim.creature:
        kws = [k for k, bit in (("flying", simcards.FLYING), ("menace", simcards.MENACE),
                                ("unblockable", simcards.UNBLOCKABLE), ("trample", simcards.TRAMPLE),
                                ("haste", simcards.HASTE)) if sim.kw & bit]
        out.append("a %d/%d%s" % (sim.power, sim.tough, " " + ", ".join(kws) if kws else ""))
    for a in sim.abilities:
        e = a.effect
        if e == "tokens" and isinstance(a.extra.get("p"), int):
            out.append("makes %s %d/%d tokens" % (a.amount if isinstance(a.amount, int) else "some",
                                                  a.extra["p"], a.extra["t"]))
        elif e == "draw":
            out.append("draws %s" % (a.amount if isinstance(a.amount, int) else "cards"))
        elif e == "mana" and a.when != "act":
            out.append("adds mana")
        elif e == "mana":
            out.append("adds %s mana" % (a.amount if isinstance(a.amount, int) else ""))
        elif e == "land":
            out.append("ramps a land")
        elif e == "anthem":
            out.append("an anthem")
        elif e == "drain":
            out.append("drains")
        elif e in ("removal", "wipe", "counter", "protect"):
            out.append(e if e != "counter" else "a counterspell")
        if len(out) >= 3:
            break
    return ", ".join(dict.fromkeys(out)) or "a theme card the model reads as %s" % sim.quality


class _Loop:
    def __init__(self, cdb, model, state, target, fix, keep, recheck, progress, P):
        self.t0 = time.perf_counter()
        self.cdb, self.model, self.state = cdb, model, state
        P = dict(P or simcards.params())
        if "pod_source" not in P or P["pod_source"] is None:
            try:
                P["pod_source"] = wotcdecks.pods(cdb)
            except Exception:  # no deck source: the rate fallback, and the report says so
                P["pod_source"] = None
        self.P, self.R, self.D = P, P["reslot"], P["diagnosis"]
        self.pace = playtest.pace_for(state, P)
        self.bracket = (state.get("tuned") or {}).get("bracket") or state.get("bracket") or 2
        P.update(pace_key=self.pace["key"], bracket=self.bracket)
        self.cap = P["max_turn"] + 1
        self.info = state["info"]
        self.deck0 = [dict(e) for e in state["deck"]]
        self.pool = [e for e in (state.get("pool") or []) if e.get("card")]
        self.by_pool = {e["name"]: e for e in self.pool}
        self.style = deckbrief.normalize(state.get("deck_brief"))["style"]
        self.prof = rules.state_profile(state)
        self.ranges = rules.ranges(model, self.prof)
        self.max_price = state.get("max_price", 25.0)
        self.limits = builder.BRACKET_RULES[self.bracket]
        self.trig = engine.read_trigger(self.info)
        self.cmd = {c["name"] for c in (self.info.get("card"), self.info.get("partner")) if c}
        self.keep = set(keep) | design_keep(state)
        self.fix, self.recheck, self.say = fix, recheck, progress or (lambda stage, msg: None)
        self.target_override = target
        self.lib0, self.cmdrs = simcards.compile_deck(cdb, self.deck0, self.info)
        self.cov = simcards.coverage(self.lib0)
        self.low = self.cov["share"] < self.D["low_coverage"]
        self.unread = set(self.cov["unread"])
        self.fctx = flavorfit.context(cdb, state)
        self.brief = self.fctx["brief"]
        self.never = designer.never_set(cdb, state)
        self.never |= {e["replaced"] for e in self.deck0 if e.get("tag") == "pick" and not e.get("pet")
                       and e.get("replaced")}
        self.never |= {n for e in self.deck0 for n in e.get("cut_by_hand") or []}
        self.floor = rules.body_floor(cdb, self.info)
        self.swaps, self.cuts, self.adds, self.unfilled = [], set(), set(), []
        self.tried = {}
        self.fits = {}

    # ---------------------------------------------------------------- helpers
    def over_budget(self):
        return time.perf_counter() - self.t0 > self.R["budget_seconds"]

    def games(self, lib, seed_set):
        return playtest.run(lib, self.cmdrs, self.P, seed_set, self.style)

    def summary(self, logs):
        return playtest.summarize(logs, self.pace)

    def context(self, deck, lib):
        return diagnose.context(self.cdb, self.model, dict(self.state, deck=deck), lib, self.P,
                                self.target_override)

    def sim(self, card):
        return simcards.compile_card(self.cdb, card, self.info, self.trig)

    def fit(self, entry):
        f = self.fits.get(entry["name"])
        if f is None:
            f = self.fits[entry["name"]] = flavorfit.fit(self.cdb, entry["card"], self.fctx, entry)
        return f

    def mine(self, e):
        """Never cut (the module docstring)."""
        if e.get("pet") or e.get("forced") or e.get("tag") in ("pick", "tuned", "playtest"):
            return True
        if e["name"] in self.cmd or e["name"] in self.keep or e["name"] in self.unread:
            return True
        if flavorfit.liked(self.cdb, e["card"], self.brief):
            return True
        return e["slot"] != "land" and _unread_trigger(self.sim(e["card"]))

    def staple(self, e):
        return (self.by_pool.get(e["name"]) or {}).get("staple_rate", 0) >= rules.STAPLE

    def at_min_job(self, e, deck):
        jobs = e.get("jobs") or []
        if not jobs:
            return False
        held = collections.Counter(j for d in deck for j in d.get("jobs") or [])
        mins = {j["id"]: j.get("min", 0) for j in (((self.state.get("design_mode") or {}).get("identity") or {})
                                                     .get("jobs") or [])}
        return any(held[j] <= mins.get(j, 0) for j in jobs)

    def victim_key(self, e, deck):
        return (flavorfit.carries(e, self.fctx), self.staple(e), self.fit(e)["want"], self.at_min_job(e, deck),
                e.get("score") or 0)

    def legal(self, c, deck):
        card = c["card"]
        if c["name"] in self.never or c["name"] in self.cuts or c["name"] in self.cmd:
            return False
        if any(d["name"] == c["name"] for d in deck) or rules.is_basic(card):
            return False
        if not builder.card_allowed(self.cdb, card, self.info, self.bracket, self.max_price):
            return False
        if card.get("game_changer") and sum(1 for d in deck if d["card"].get("game_changer")) >= self.limits["max_gc"]:
            return False
        if rules.is_tutor(self.cdb, card) and sum(1 for d in deck if d["slot"] != "land"
                                                  and rules.is_tutor(self.cdb, d["card"])) >= self.limits["max_tutors"]:
            return False
        return not self.fit(c)["avoid"]

    def counts_ok(self, victim, add, deck):
        """Every counted role inside its range after the swap (a count already outside, in a deck the player edited,
        may not move further out) and the bodies floor."""
        have = rules.counts(self.cdb, deck)
        after = collections.Counter(have)
        after[rules.kind(self.cdb, victim)] -= 1
        role = rules.primary(self.cdb, add["card"])
        after["lands" if role == "land" else role] += 1
        for r in rules.RANGED:
            lo, hi, _ = self.ranges[r]
            if lo <= after[r] <= hi:
                continue
            out = lambda n: max(lo - n, n - hi, 0)  # noqa: E731  how far outside the range
            if out(after[r]) > out(have[r]):
                return False
        if self.floor and not self.floor["warn_only"]:
            n = rules.bodies(deck) - (1 if rules.is_body(victim["card"]) else 0) + (
                1 if rules.is_body(add["card"]) else 0)
            if n < self.floor["n"] and n < rules.bodies(deck):
                return False
        return True

    def role(self, card):
        return rules.primary(self.cdb, card)

    def unranged(self, card):
        return self.role(card) not in rules.RANGED + ["land"]

    def fires(self, card):
        return engine.fires(card, self.trig)[0]

    # ---------------------------------------------------------------- victims and candidates per hole
    def short_color(self, deck):
        """The identity color with the fewest land sources per colored pip."""
        pips, sources = collections.Counter(), collections.Counter()
        for e in deck:
            if e["slot"] == "land":
                for c in _produced(e["card"]):
                    sources[c] += e["qty"]
            else:
                for c in (e["card"].get("mana_cost") or ""):
                    if c in "WUBRG":
                        pips[c] += 1
        colors = [c for c in (self.info.get("color_identity") or "") if pips[c]]
        if not colors:
            return None
        return min(colors, key=lambda c: (sources[c] / pips[c], c))

    def plans(self, h, deck):
        """[(victims, candidates, reason-if-empty)] for a hole: the first plan with both is tried. Victims are deck
        indices ordered weakest first; candidates pool entries that do the job, legal and count-safe."""
        key, cdb = h["key"], self.cdb
        have, rng = rules.counts(cdb, deck), self.ranges
        theme = lambda i: deck[i]["slot"] == "synergy" and rules.kind(cdb, deck[i]) not in rules.RANGED  # noqa: E731
        free = [i for i, e in enumerate(deck) if not self.mine(e)]
        ordered = lambda idx: sorted(idx, key=lambda i: self.victim_key(deck[i], deck))  # noqa: E731
        bodies = lambda c: rules.is_body(c["card"]) and self.unranged(c["card"])  # noqa: E731
        pool = [c for c in self.pool if self.legal(c, deck)]
        out = []
        if key == "screw":
            if have["lands"] < rng["lands"][1]:
                lands = [c for c in pool if self.role(c["card"]) == "land" and not tune.always_tapped(c["card"])
                         and tune.land_fits(c["card"], c["card"], self.info.get("color_identity"))]
                out.append((ordered(i for i in free if theme(i)), lands, "no untapped land fits"))
            if have["ramp"] < rng["ramp"][1]:
                out.append((ordered(i for i in free if theme(i)),
                            [c for c in pool if self.role(c["card"]) == "ramp" and (c["card"].get("cmc") or 0) <= 2],
                            "no cheap ramp card"))
            out.append((ordered(i for i in free if rules.kind(cdb, deck[i]) == "ramp"
                                and (deck[i]["card"].get("cmc") or 0) >= 3),
                        [c for c in pool if self.role(c["card"]) == "ramp" and (c["card"].get("cmc") or 0) <= 2],
                        "lands already at WotC's maximum of %d and ramp at %d" % (rng["lands"][1], rng["ramp"][1])))
        elif key == "colors":
            short = self.short_color(deck)
            if short:
                lands = [i for i in free if deck[i]["slot"] == "land" and short not in _produced(deck[i]["card"])]
                adds = [c for c in pool if self.role(c["card"]) == "land" and short in _produced(c["card"])]
                out.append((sorted(lands, key=lambda i: (-deck[i]["qty"], deck[i].get("score") or 0)), adds,
                            "no land makes the short color"))
        elif key == "flood":
            if have["lands"] > rng["lands"][0]:
                basics = [i for i in free if deck[i]["slot"] == "land" and rules.is_basic(deck[i]["card"])]
                out.append((sorted(basics, key=lambda i: -deck[i]["qty"]),
                            [c for c in pool if bodies(c) or self.sink(c)], "no threat or mana sink"))
            if have["ramp"] > rng["ramp"][0]:
                ramp = [i for i in free if rules.kind(cdb, deck[i]) == "ramp" and not deck[i].get("jobs")
                        and not self.fires(deck[i]["card"])]
                out.append((sorted(ramp, key=lambda i: (-(deck[i]["card"].get("cmc") or 0), deck[i].get("score") or 0)),
                            [c for c in pool if bodies(c)], "no threat"))
            if not out:
                out.append(([], [], "lands at WotC's minimum of %d and ramp at %d" % (rng["lands"][0], rng["ramp"][0])))
        elif key == "clunky":
            heavy = [i for i in free if theme(i) and (deck[i]["card"].get("cmc") or 0) >= 6]
            out.append((ordered(heavy), [c for c in pool if self.unranged(c["card"])
                                         and (c["card"].get("cmc") or 0) <= 3], "no cheap theme card"))
        elif key == "too_much_draw":
            plain = [i for i in free if rules.kind(cdb, deck[i]) == "draw" and not deck[i].get("jobs")
                     and not self.fires(deck[i]["card"])]
            if have["draw"] > rng["draw"][0]:
                out.append((ordered(plain), [c for c in pool if bodies(c)], "no threat"))
            out.append((ordered(plain), [c for c in pool if self.role(c["card"]) == "draw"
                                         and rules.is_body(c["card"])], "no creature that draws"))
        elif key == "out_of_gas":
            if have["draw"] < rng["draw"][1]:
                draw = [c for c in pool if self.role(c["card"]) == "draw"]
                draw.sort(key=lambda c: not (self.repeat_draw(c) if self.style == "grind" else rules.is_body(c["card"])))
                out.append((ordered(i for i in free if theme(i)), draw, "no draw card"))
            else:
                out.append(([], [], "card draw already at WotC's maximum of %d" % rng["draw"][1]))
        elif key == "few_bodies":
            out.append((ordered(i for i in free if theme(i) and not rules.is_body(deck[i]["card"])),
                        [c for c in pool if bodies(c)], "no body"))
        elif key == "small_board":
            if self.style == "wide":
                out.append((ordered(i for i in free if theme(i) and not rules.is_body(deck[i]["card"])),
                            [c for c in pool if self.unranged(c["card"]) and self.anthem(c)], "no anthem"))
            weak = [i for i in free if theme(i) and "Creature" in (deck[i]["card"].get("type_line") or "")
                    and not self.fires(deck[i]["card"])]
            weak.sort(key=lambda i: (self.power_per_mana(deck[i]["card"]), deck[i].get("score") or 0))
            out.append((weak, [c for c in pool if bodies(c) and self.big(c)], "no body with power 4 or more"))
        elif key == "no_recovery":
            victims = ordered(i for i in free if theme(i))
            cands = []
            if "counters" in self.brief["interaction"] and have["removal"] < rng["removal"][1]:
                cands += [c for c in pool if "counterspell" in cdb.tags.get(c["card"].get("oracle_id"), set())]
            cands += [c for c in pool if self.unranged(c["card"]) and self.resilient(c)]
            out.append((victims, cands, "no protection, recursion or repeating token maker"))
        elif key == "trigger_idle":
            victims = ordered(i for i in free if theme(i) and not self.fires(deck[i]["card"]))
            firers = [c for c in pool if self.unranged(c["card"]) and self.fires(c["card"])]
            firers.sort(key=lambda c: not self.evasive(c))
            out.append((victims, firers, "no card that fires the trigger"))
        elif key == "stranded":
            d = h.get("detail") or {}
            victims = [i for i in free if deck[i]["name"] == d.get("payoff") and theme(i)]
            res = d.get("resource")
            woven = collections.Counter(web.signature(web.tags(cdb, e["card"])) for e in deck if e["slot"] != "land")
            prods = [c for c in pool if self.unranged(c["card"]) and res in web.tags(cdb, c["card"])["produces"]]
            prods.sort(key=lambda c: -web.gain(web.tags(cdb, c["card"]), woven))
            out.append((victims, prods, "no producer of %s" % (res or "the resource")))
        else:
            out.append(([], [], "pace and closing holes wait for the Forge cross-check (spec s.20)"))
        return out

    def sink(self, c):
        return any(a.when == "act" and (a.extra["cost"]["generic"] or a.extra["cost"]["pips"] or a.extra["cost"]["x"])
                   for a in self.sim(c["card"]).abilities)

    def anthem(self, c):
        return any(a.effect == "anthem" for a in self.sim(c["card"]).abilities)

    def big(self, c):
        s = self.sim(c["card"])
        return s.creature and s.power >= max(4, s.cmc + 1) or any(
            a.effect == "tokens" and isinstance(a.extra.get("p"), int) and a.extra["p"] >= 4 for a in s.abilities)

    def power_per_mana(self, card):
        s = self.sim(card)
        return (s.power if s.creature else 0) / max(1, s.cmc)

    def repeat_draw(self, c):
        return any(a.effect == "draw" and a.when not in ("spell", "etb") for a in self.sim(c["card"]).abilities)

    def resilient(self, c):
        s = self.sim(c["card"])
        effs = {a.effect for a in s.abilities}
        if "protect" in effs:
            return True
        if self.style == "wide" and any(a.effect == "tokens" and a.when not in ("spell", "etb") for a in s.abilities):
            return True
        if any(a.effect == "equip" and a.extra.get("kw", 0) & (simcards.HASTE | simcards.HEXPROOF)
               for a in s.abilities):
            return True
        return "recursion" in self.cdb.tags.get(c["card"].get("oracle_id"), set()) and self.style == "grind"

    def evasive(self, c):
        s = self.sim(c["card"])
        return bool(s.kw & EVASIVE_KW) or any(l["lever"] == "enable" for l in engine.card_levers(c["card"], self.fctx["eng"]))

    def tier(self, c, victim_fit):
        f = self.fit(c)
        if f["strong"]:
            return 1
        if f["kin"] and (set(f["kin"]) & set(victim_fit["kin"]) or not victim_fit["kin"]):
            return 2
        return 3

    def swapped(self, deck, vi, c, rnd, h):
        """The deck with deck[vi] (one copy) replaced by candidate c at the same positions."""
        victim = deck[vi]
        role = self.role(c["card"])
        slot = "land" if role == "land" else role if role in ROLE_SLOTS else "synergy"
        new = {"name": c["name"], "qty": 1, "slot": slot, "card": c["card"], "score": round(c.get("score") or 0, 2),
               "why": "", "tag": "playtest", "replaced": victim["name"], "playtest_round": rnd, "finding": "",
               "flavor_note": "", "impact": []}
        out = [dict(e) for e in deck]
        if victim["qty"] > 1:
            out[vi] = dict(victim, qty=victim["qty"] - 1)
            out.insert(vi + 1, new)
        else:
            out[vi] = new
        return out, new

    def cut_words(self, h, victim):
        key = h["key"]
        if key == "colors":
            return "a land that doesn't make the short color"
        if key == "flood":
            return "a basic land" if rules.is_basic(victim["card"]) else "the plain highest-cost ramp card"
        if key == "clunky":
            return "a %d-cost theme card" % int(victim["card"].get("cmc") or 0)
        if key == "too_much_draw":
            return "the plain weakest draw card"
        if key == "few_bodies":
            return "the weakest theme card that isn't a body"
        if key == "small_board":
            return "the lowest power for its cost among the creatures that fire nothing"
        if key == "trigger_idle":
            return "the weakest theme card that doesn't fire %s's trigger" % self.fctx["me"]
        if key == "stranded":
            return "a stranded payoff"
        if key == "screw" and rules.kind(self.cdb, victim) == "ramp":
            return "a ramp card costing %d" % int(victim["card"].get("cmc") or 0)
        return "the weakest theme card"

    # ---------------------------------------------------------------- one round
    def fix_hole(self, h, deck, lib, ctx, logs_A, logs_B, rnd):
        """(deck2, lib2, logs_A2, logs_B2, swap, entry) for the first confirmed candidate, else None."""
        key, R = h["key"], self.R
        tried = self.tried.setdefault(key, {"tried": [], "best": None, "last": [], "reason": ""})
        tried["last"], tried["reason"] = [], ""
        sym_A = diagnose.rates(logs_A, ctx)[key]
        sym_B = diagnose.rates(logs_B, ctx)[key]
        sB = self.summary(logs_B)
        for victims, cands, reason in self.plans(h, deck):
            if not victims or not cands:
                tried["reason"] = tried["reason"] or reason if cands or not victims else "no victim left to cut"
            for vi in victims[:R["victims"]]:
                victim = deck[vi]
                v_fit = self.fit(victim)
                carries = flavorfit.carries(victim, self.fctx)
                tiers = (1,) if carries and self.fctx["draws"] in ("lore", "art") else (1, 2, 3)
                usable = [c for c in cands if self.counts_ok(victim, c, deck)]
                for t in tiers:
                    tc = [c for c in usable if self.tier(c, v_fit) == t]
                    tc.sort(key=lambda c: (not self.fit(c)["want"], flavorfit.style_key(self.sim(c["card"]), self.style),
                                           -(c.get("score") or 0), c["name"]))
                    scored = []
                    for c in tc[:R["candidates_per_tier"]]:
                        if self.over_budget():
                            return None
                        deck2, entry = self.swapped(deck, vi, c, rnd, h)
                        lib2, _ = simcards.compile_deck(self.cdb, deck2, self.info)
                        ctx2 = self.context(deck2, lib2)
                        logs_A2 = self.games(lib2, "A")
                        d = diagnose.paired(logs_A, logs_A2, self.cap)
                        tried["tried"].append(c["name"])
                        tried["last"].append(c["name"])
                        if tried["best"] is None or -d["end"] > tried["best"]:
                            tried["best"] = round(-d["end"], 3)
                        sym_A2 = diagnose.rates(logs_A2, ctx2)[key]
                        if improves(sym_A, sym_A2):
                            scored.append((d["end"], c["name"], c, deck2, lib2, ctx2, logs_A2, entry))
                    if not scored:
                        continue
                    scored.sort(key=lambda x: (x[0], x[1]))
                    dA_end, _, c, deck2, lib2, ctx2, logs_A2, entry = scored[0]
                    self.say("playtest-confirm", "confirming %s for %s" % (c["name"], victim["name"]))
                    logs_B2 = self.games(lib2, "B")
                    dB = diagnose.paired(logs_B, logs_B2, self.cap)
                    sB2 = self.summary(logs_B2)
                    sym_B2 = diagnose.rates(logs_B2, ctx2)[key]
                    mult = R["flavor_se"] if carries else R["confirm_se"]
                    if not confirmed(dB, mult, R, sym_B, sym_B2, sB["too_fast_share"], sB2["too_fast_share"],
                                     self.P["too_fast_max"]):
                        continue
                    f = self.fit(c)
                    if t == 1:
                        note = flavorfit.why(f)
                    elif t == 2:
                        shared = sorted(set(f["kin"]) & set(v_fit["kin"])) or f["kin"]
                        note = "shares %s with %s: %s" % (", ".join(k.replace("_", " ") for k in shared),
                                                           victim["name"], flavorfit.why(f))
                    else:
                        note = ("no card that does this job fits the deck's flavor; took %s, the best for the deck"
                                % c["name"])
                    sA, sA2 = self.summary(logs_A), self.summary(logs_A2)
                    effect = _effect_words(self.sim(c["card"]))
                    finding = ("%s Cut %s (%s) for %s (%s). %s. Same games again: %d%% -> %d%% on pace."
                               % (h["finding"], victim["name"], self.cut_words(h, victim), c["name"], effect, note,
                                  round(100 * sA["pass_share"]), round(100 * sA2["pass_share"])))
                    why = "%s; %s" % (effect, note)
                    entry.update(why="Playtest (%s): %s" % (h["question"], finding), finding=finding,
                                 flavor_note=note, impact=self.impact(deck, deck2))
                    swap = {"round": rnd, "hole": key, "category": h["category"], "cut": victim["name"],
                            "add": c["name"], "finding": finding, "flavor_note": note, "why": why, "tier": t,
                            "tried": list(tried["tried"])}
                    return deck2, lib2, logs_A2, logs_B2, swap, entry
        return None

    def impact(self, before, after):
        skel = self.state.get("skel")
        if not skel:
            return []
        a = impact.stats(self.cdb, self.model, self.info, skel, before, self.bracket, self.prof)
        b = impact.stats(self.cdb, self.model, self.info, skel, after, self.bracket, self.prof)
        return impact.notes(a, b, self.bracket)

    # ---------------------------------------------------------------- the run
    def run(self):
        P, R = self.P, self.R
        state = self.state
        self.say("playtest-baseline", "playing %s games against WotC precons (simulated)" % format(P["seeds"]["C"][1], ","))
        before = self.summary(self.games(self.lib0, "C"))
        ctx0 = self.context(self.deck0, self.lib0)
        tgt = ctx0["target"]
        logs_A = self.games(self.lib0, "A")
        stopped = None
        if not P.get("calibrated"):
            stopped = "uncalibrated"
        elif self.bracket >= 3 and not state.get("tuned"):
            stopped = "bracket %d: report only" % self.bracket
        elif state.get("tuned"):
            stopped = "tuned: report only"
        elif not self.fix:
            stopped = "report only"
        deck, lib = self.deck0, self.lib0
        holes_found = None
        reverted = False
        if stopped is None:
            logs_B = self.games(self.lib0, "B")
            exhausted, per_hole, stall, rnd = {}, collections.Counter(), 0, 0
            while True:
                sB = self.summary(logs_B)
                if sB["pass_share"] >= tgt:
                    stopped = "passed"
                    break
                if sum(1 for s in self.swaps) >= R["max_swaps"]:
                    stopped = "%d swaps, the cap" % R["max_swaps"]
                    break
                if rnd >= R["max_rounds"]:
                    stopped = "%d rounds, the cap" % R["max_rounds"]
                    break
                if self.over_budget():
                    stopped = "out of time (%d s)" % R["budget_seconds"]
                    break
                rnd += 1
                ctx = self.context(deck, lib)
                ctx["pass_share"] = sB["pass_share"]
                hs = self.holes(logs_A, ctx)
                if holes_found is None:
                    holes_found = hs
                cands = [h for h in hs if h["acted_on"] and h["key"] not in exhausted
                         and per_hole[h["key"]] < R["per_hole"]]
                if not cands:
                    stopped = "no hole left to fix" if hs else "no hole past WotC's line"
                    break
                h = cands[0]
                self.say("playtest-round", "round %d: %s" % (rnd, h["question"]))
                got = self.fix_hole(h, deck, lib, ctx, logs_A, logs_B, rnd)
                if got is None:
                    if self.over_budget():
                        stopped = "out of time (%d s)" % R["budget_seconds"]
                        break
                    exhausted[h["key"]] = self.tried.get(h["key"]) or {"tried": [], "best": None, "last": [],
                                                                        "reason": "no victim or candidate"}
                    stall += 1
                    if stall >= R["stall_rounds"]:
                        stopped = "stopped improving"
                        break
                    continue
                deck, lib, logs_A, logs_B, swap, entry = got
                self.swaps.append(swap)
                self.cuts.add(swap["cut"])
                self.adds.add(swap["add"])
                per_hole[h["key"]] += 1
                stall = 0
            for h in (holes_found or []):
                if h["key"] in exhausted or (h["acted_on"] and per_hole[h["key"]] == 0 and h["key"] not in exhausted
                                             and stopped not in ("passed",)):
                    t = exhausted.get(h["key"]) or self.tried.get(h["key"]) or {"tried": [], "best": None,
                                                                                "last": [], "reason": ""}
                    if h["key"] in exhausted:
                        if t.get("last"):
                            reason = ("tried %s; the best gain was %.2f turns of mean end, not confirmed"
                                      % (", ".join(t["last"][:6]), t["best"]))
                        else:
                            reason = t.get("reason") or "no victim or candidate"
                        self.unfilled.append({"key": h["key"], "question": h["question"], "reason": reason,
                                              "tried": t["tried"]})
        else:
            ctx0["pass_share"] = before["pass_share"]
            holes_found = self.holes(logs_A, ctx0)
        for h in (holes_found or []):
            if any(u["key"] == h["key"] for u in self.unfilled):
                continue
            if h["key"] in REPORT_ONLY_HOLES and not (P.get("forge_check") or {}).get("ok"):
                reason = "pace and closing holes wait for the Forge cross-check (spec s.20)"
            elif not h["certified"]:
                reason = "seen, not certified"
            elif not P.get("calibrated"):
                reason = "the model is uncalibrated: report only"
            elif self.low and h["category"] not in ("mana", "cards"):
                reason = "the simulator can't read %d of this deck's cards" % len(self.unread)
            elif stopped and stopped != "passed" and not any(s["hole"] == h["key"] for s in self.swaps):
                reason = stopped
            else:
                continue
            self.unfilled.append({"key": h["key"], "question": h["question"], "reason": reason, "tried": []})
        # the rule checks and the net check
        if self.swaps:
            self.say("playtest-confirm", "rule checks and the net check")
            protect = (self.keep | self.adds | {e["name"] for e in deck if e.get("tag") in ("tuned", "playtest")}
                       | {e["name"] for e in deck if flavorfit.liked(self.cdb, e["card"], self.brief)})
            avoid = {c["name"] for c in self.pool if self.fit(c)["avoid"]}  # the rule fixes never add one either
            deck, fixes, _warnings, _ = rules.enforce(self.cdb, self.model, self.info, deck, self.pool, self.bracket,
                                                      self.max_price, self.never | self.cuts | avoid, keep=protect,
                                                      recheck=self.recheck, stale=True, profile=self.prof)
            for f in fixes:
                self.swaps.append({"round": "Counts", "hole": "", "category": "", "cut": f["cut"], "add": f["add"],
                                   "finding": f["detail"], "flavor_note": "", "why": f["detail"], "tier": None})
            lib, _ = simcards.compile_deck(self.cdb, deck, self.info)
            d = diagnose.paired(self.games(self.lib0, "D"), self.games(lib, "D"), self.cap)
            if not net_ok(d, R):
                deck, lib, reverted = self.deck0, self.lib0, True
                stopped = "%s; undone by the net check (pass %+.1f points, mean end %+.2f turns on fresh games)" % (
                    stopped, 100 * d["pass"], d["end"])
        self.say("playtest-report", "the report games (simulated)")
        after = self.summary(self.games(lib, "C")) if deck is not self.deck0 else before
        band = {}
        for key, f in (("low", 0.75), ("high", 1.25)):
            Pk = dict(P, kappa=round(P["kappa"] * f, 4))
            band[key] = playtest.summarize(playtest.run(lib, self.cmdrs, Pk, "C", self.style), self.pace)["pass_share"]
        ref = P.get("reference") or {}
        wotc = None
        if self.bracket < 3 and ref.get("pass_share"):
            shares = [d["pass_share"] for d in ref.get("decks") or []]
            wotc = {k: ref["pass_share"].get(k) for k in ("p25", "p50", "p75")}
            wotc["percentile"] = (round(100 * sum(1 for s in shares if s <= after["pass_share"]) / len(shares))
                                  if shares else None)
        honesty = [HONESTY]
        if P.get("pod_source"):
            honesty.append("Opponents: three of WotC's modern precons, drawn per game and piloted by the same code, "
                           "aiming their removal at your seat like at any other (kappa %s)." % P["kappa"])
            if ref.get("length_median") is not None:
                honesty.append("A pod of WotC precons in this model plays to a median of %g rounds; Playgroup.gg's "
                               "real four-player games, all brackets mixed, to 9." % ref["length_median"])
        else:
            honesty.append("Opponents modelled as rates (no deck source).")
        if not P.get("calibrated"):
            honesty.append("The model is uncalibrated (a calibration check failed): report only, no swap.")
        else:
            honesty.append("Swaps only for the holes the calibration certified (the diagnosis finds them when they "
                           "are planted in WotC's own decks).")
        honesty.append("Read %d of %d spells%s." % (self.cov["read"], self.cov["total"],
                                                   "; unread: " + ", ".join(self.cov["unread"]) if self.cov["unread"]
                                                   else ""))
        if self.low:
            honesty.append("Low confidence: over a quarter of the deck unread, so only mana and cards fixes run.")
        if self.fctx["note"]:
            honesty.append(self.fctx["note"].capitalize() + ".")
        honesty.append("Not modelled: politics beyond goad, the stack and instant-speed tricks, 3+-card combos, "
                       "copy and theft, exact X values, loyalty.")
        return {"target": tgt, "version": VERSION, "parser_version": simcards.PARSER_VERSION,
                "signature": playtest.signature(deck), "pace": self.pace, "before": before, "after": after,
                "wotc": wotc, "band": band, "holes": holes_found or [], "swaps": self.swaps, "unfilled": self.unfilled,
                "stopped": stopped, "reverted": reverted, "coverage": self.cov, "low_confidence": self.low,
                "honesty": honesty, "seconds": round(time.perf_counter() - self.t0, 2),
                "opponents": "decks" if P.get("pod_source") else "rates", "deck": deck}

    def holes(self, logs, ctx):
        """diagnose.holes with the loop's own report-only rule for pace and closing holes."""
        out = []
        forge = (self.P.get("forge_check") or {}).get("ok")
        for h in diagnose.holes(logs, ctx, self.P):
            h = dict(h)
            if h["key"] in REPORT_ONLY_HOLES and not forge:
                h["acted_on"] = False
            out.append(h)
        return out


def run(cdb, model, state, target=None, fix=True, keep=(), recheck=None, progress=None, P=None):
    """The playtest and its swap loop on a built deck (the module docstring). target: the player's own share for
    this run (else WotC's p25 deck's); fix False: report only; keep: names never cut (the app passes Design mode's
    concept cards too); recheck: rules.enforce's Commander Spellbook check; progress(stage, message); P:
    simcards.params() by default (the pod source is loaded when missing)."""
    return _Loop(cdb, model, state, target, fix, keep, recheck, progress, P).run()
