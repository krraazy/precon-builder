"""Swap ideas for an audited deck. Code only: an idea is shown after auditing the deck it would make, so what the page
promises is what the audit will say. Ideas that make no other number worse come first; the rest say what they cost."""
import dataclasses

from .. import audit as audits
from .. import pool
from . import flavor
from . import measure, names, primer, tags
from .report import SAID, SAID_CURVE

BASICS = {"W": "Plains", "U": "Island", "B": "Swamp", "R": "Mountain", "G": "Forest"}
MAX_PRICE = 25  # the app's default; a card the player types in has no limit
TRIES = 260  # audited decks per question: about a second
# Jobs that say a replacement does the same work; the finer ones only break ties.
MAIN_JOBS = {"land", "ramp_early", "ramp_scaling", "ramp_explosive", "ca_engine", "ca_independent", "ca_rebuild",
             "targeted", "mass", "protection", "recursion", "finisher", "closer"}
UNSAID = {"two_mv_peak": "Cards your two-mana pile is short of the tallest", "crowded": "Costs with too many cards"}
SHOWN = {"lands", "ramp", "cards", "targeted", "mass", "plan", "limits", "curve"}


def apply(deck, cut, add):
    """The deck with one copy of `cut` (a name, or None) out and `add` (a card, or None) in. The old deck is untouched."""
    entries, found = [], cut is None
    for e in deck.entries:
        if not found and e.card["name"] == cut:
            found = True
            if e.qty > 1:
                entries.append(dataclasses.replace(e, qty=e.qty - 1))
            elif add:
                entries.append(None)  # the new card takes this place
        else:
            entries.append(e)
    if not found:
        raise ValueError("%s isn't in the deck any more." % cut)
    if add:
        same = next((i for i, e in enumerate(entries) if e and e.card["name"] == add["name"]), None)
        if same is not None:
            entries[same] = dataclasses.replace(entries[same], qty=entries[same].qty + 1)
        else:
            new = names.Entry(add, 1, add["name"])
            entries = [new if e is None else e for e in entries] if None in entries else entries + [new]
    return names.Deck(deck.commanders, [e for e in entries if e], deck.unresolved)


def gaps(metrics):
    """{key: how far outside its range}, for every number that's off."""
    out = {}
    for m in metrics:
        if m.value is None or m.status in ("ON", "NOT MEASURED"):
            continue
        t = m.target
        out[m.key] = (t.lo - m.value if t.lo is not None and m.value < t.lo else
                      m.value - t.hi if t.hi is not None and m.value > t.hi else 1)
    return out


def colors(deck):
    return {c for k in deck.commanders for c in k["color_identity"]}


def playable(card, deck):
    return primer.legal(card) and set(card["color_identity"]) <= colors(deck)


def affordable(card):
    """No price often means rare and dear, so a card without one isn't suggested."""
    return card["price_usd"] is not None and card["price_usd"] <= MAX_PRICE


class Pool(list):
    """Cards in order of preference. `loved`: the names that come from the commander's own EDHREC pages."""
    loved = frozenset()


SURE = {"rule": "read from its text", "tagger": "from Scryfall's community tags", "confirmed": "your own answer",
        "uncertain": "the audit isn't sure: answer it on the audit's Cards tab"}


def database_pool(cdb, deck, n=1500):
    """The most played cards in the deck's colors, from the card database alone."""
    got = [c for c in cdb.by_id.values() if playable(c, deck) and "Basic" not in (c["type_line"] or "")
           and affordable(c) and (c["edhrec_rank"] or 99999) < 9000]
    return sorted(got, key=lambda c: c["edhrec_rank"])[:n]


def commander_pool(cdb, model, deck, bracket):
    """Cards for this commander, the ones its players and the builder rate best first, then the card database's.
    EDHREC's pages are cached; without them the database is enough."""
    lead, partner = deck.commanders[0]["name"], deck.commanders[1]["name"] if len(deck.commanders) > 1 else None
    try:
        info = pool.analyze_commander(cdb, lead, partner)
        first = [e["card"] for e in pool.candidate_pool(cdb, model, info, None, bracket, MAX_PRICE)
                 if affordable(e["card"])]
    except Exception as e:  # no page, no network: ideas still work
        print("  audit: no commander page for %s (%s)" % (lead, e))
        first = []
    seen = {c["name"] for c in first}
    out = Pool(first + [c for c in database_pool(cdb, deck) if c["name"] not in seen])
    out.loved = frozenset(seen)
    return out


def flavor_notes(cdb, deck):
    """flavor(card) -> why it belongs with this commander's world or story, or "". Facts only (pcb/audit/flavor.py)."""
    try:
        return flavor.notes(deck)
    except Exception as e:
        print("  audit: no flavor notes (%s)" % e)
        return lambda card: ""


class Bench:
    """Tries changes on one audited deck. pool: cards in order of preference. flavor(card) -> why it belongs, or ""."""

    def __init__(self, cdb, audit, pool, combos=None, overrides=None, flavor=None, tagged=None,
                 find_combos=None):
        self.cdb, self.audit, self.pool, self.combos = cdb, audit, pool, combos
        self.overrides, self.flavor = overrides or tags.Overrides(), flavor or (lambda card: "")
        self.tagged = dict(audit.tagged) if tagged is None else dict(tagged, **audit.tagged)
        self.find_combos = find_combos  # pool.find_combos, or None to trust `combos`
        self.base, self.tries, self.order = gaps(audit.metrics), 0, {}
        self.cards = {}  # every card tried
        self.loved, self.whys = getattr(pool, "loved", frozenset()), {}  # whys: {number: {name: why it counts}}
        self.rank = {c["name"]: i for i, c in reversed(list(enumerate(pool)))}
        self.have = {c["name"] for c in audit.deck.commanders} | {e.card["name"] for e in audit.deck.entries}

    # ------------------------------------------------------------------------------------------------ one change
    def _tags(self, card):
        if card["name"] not in self.tagged:
            module = primer.load_module(self.audit.dials.module) if self.audit.dials.module else None
            self.tagged[card["name"]] = tags.tag(self.cdb, card, module, self.overrides.get(card["oracle_id"]),
                                                  self.audit.dials.profile)
        return self.tagged[card["name"]]

    def _audit(self, cut, add):
        self.tries += 1
        deck = apply(self.audit.deck, cut, add)
        left = {c["name"] for c in deck.commanders} | {e.card["name"] for e in deck.entries}
        combos = None if self.combos is None else [c for c in self.combos if set(c["cards"]) <= left]
        return audits.check(self.cdb, deck, self.audit.dials, self.overrides, combos=combos, tagged=self.tagged)

    def _idea(self, cut, add, key=None, rules=True):
        """The change with everything it does, or None when it doesn't help `key`."""
        if add:
            self.cards[add["name"]] = add
        after = self._audit(cut, add)
        now = gaps(after.metrics)
        if key and now.get(key, 0) >= self.base.get(key, 0) - 1e-9:
            return None
        worse = [k for k in now if now[k] > self.base.get(k, 0) + 1e-9]
        if rules and any(m.key in worse and m.status == "VIOLATION" for m in after.metrics if m.key != "size"):
            return None  # never offer a card that breaks a rule
        better = [k for k in self.base if now.get(k, 0) < self.base[k] - 1e-9]
        effects, old = [], {m.key: m for m in self.audit.metrics}
        for m in after.metrics:
            o = old.get(m.key)
            if not o or m.group not in SHOWN or m.value is None or o.value is None or \
                    m.key in UNSAID and m.key not in worse:
                continue
            if m.value != o.value or m.key in worse or m.key in better:
                change = "worse" if m.key in worse else "better" if m.key in better else "same"
                effects.append({"key": m.key, "label": UNSAID.get(m.key, m.label), "before": "%g%s" % (o.value, o.target.unit),
                                "after": "%g%s" % (m.value, m.target.unit), "change": change,
                                "said": SAID_CURVE.get(m.key, SAID).get(m.status, SAID[m.status]),
                                "aim": primer.aim(m.target)})
        order = {"worse": 1, "better": 0, "same": 2}
        effects.sort(key=lambda e: (e["key"] != key, order[e["change"]]))
        return {"cut": cut, "add": add["name"] if add else None, "effects": effects,
                "curve": self._curve_note(cut, add), "clean": not worse, "helps": len(better),
                "flavor": self.flavor(add) if add else "", "price": add.get("price_usd") if add else None,
                "combos_checked": self.combos is not None}

    def _checked(self, ideas, key=None, rules=True):
        """The ideas again, after asking Commander Spellbook once what all their new cards combine with. The ones that
        complete a banned combo are gone; without an answer they're marked as not checked."""
        adds = {i["add"]: self.cards[i["add"]] for i in ideas if i["add"]}
        if not self.find_combos or not adds:
            return ideas
        lead = self.audit.deck.commanders
        deck = [e.card for e in self.audit.deck.entries] + [c for n, c in adds.items() if n not in self.have]
        found = self.find_combos({"card": lead[0], "partner": lead[1] if len(lead) > 1 else None},
                                 [{"name": c["name"], "card": c} for c in deck])
        if found is None:
            return [dict(i, combos_checked=False) for i in ideas]
        self.combos = found
        again = [self._idea(i["cut"], adds.get(i["add"]), key, rules) for i in ideas]
        return [i for i in again if i]

    def _card(self, name):
        for c in self.audit.deck.commanders:
            if c["name"] == name:
                raise ValueError("%s is your commander, so it stays." % name)
        card = next((e.card for e in self.audit.deck.entries if e.card["name"] == name), None)
        if not card:
            raise ValueError("%s isn't in the deck any more." % name)
        return card

    def _curve_note(self, cut, add):
        cost = lambda c: None if "Land" in c["type_line"].split("//")[0] else int(min(6, max(1, measure.card_mv(c))))
        out, into = cost(self._card(cut)) if cut else None, cost(add) if add else None
        if out == into:
            return "Your mana curve stays the same." if out else ""
        said = lambda n: "%s mana" % ("6 or more" if n == 6 else n)
        parts = ["one fewer card at " + said(out)] if out else []
        parts += ["one more at " + said(into) if out else "one more card at " + said(into)] if into else []
        return ("Curve: %s." % ", ".join(parts))

    # ------------------------------------------------------------------------------------------------ what to try
    def _adds(self):
        """Cards that could go in, best first: the pool without the deck, then the basics for the deck's colors."""
        out = [c for c in self.pool if c["name"] not in self.have and playable(c, self.audit.deck)]
        return out + [self.cdb.by_name[BASICS[c].lower()] for c in "WUBRG" if c in colors(self.audit.deck)]

    def _members(self, cards):
        """{number: the names among `cards` it would count}, from the audit's own counting."""
        deck = names.Deck(self.audit.deck.commanders, [names.Entry(c, 1, c["name"]) for c in cards], [])
        tagged = {c["name"]: self._tags(c) for c in cards + deck.commanders}
        targets = primer.targets(self.audit.dials, *measure.stats(deck, tagged))
        got = measure._compute(deck, tagged, targets, self.audit.dials)
        for k, row in got.items():
            self.whys.setdefault(k, {}).update(dict(row[2]))
        return {k: {n for n, _ in row[2]} for k, row in got.items()}

    def sources(self, name, key=None):
        """Where an idea comes from, in plain lines: how much the card is played (EDHREC), what the audit counts it as
        for this number and how it knows (its text, Scryfall's community tags or the player's own answer), and
        Scryfall's tags for it. Facts about the card: nothing is graded."""
        card = self.cards.get(name) or self.cdb.by_name.get(name.lower())
        if not card:
            return []
        lead = " and ".join(c["name"] for c in self.audit.deck.commanders)
        out = ["EDHREC: played in %s decks." % lead if name in self.loved else
               "EDHREC: number %d of all cards by how many Commander decks play it." % card["edhrec_rank"]
               if card.get("edhrec_rank") else "EDHREC has no play count for it."]
        why = self.whys.get(key, {}).get(name)
        if why:
            sure = next((t.confidence for t in self._tags(card).values() if t.why == why), None)
            label = next((m.label for m in self.audit.metrics if m.key == key), key)
            out.append("Counts for %s: %s (%s)." % (label, why, SURE.get(sure, "read from its text")))
        said = sorted(self.cdb.tags.get(card["oracle_id"], ()))
        if said:
            out.append("Scryfall's tags: %s." % ", ".join(said[:5]))
        return out

    def _alike(self, card, other):
        """How much of `card`'s work `other` does."""
        mine, theirs = set(self._tags(card)), set(self._tags(other))
        return 3 * len(mine & theirs & MAIN_JOBS) + 3 * len({k for k in mine & theirs if k.startswith("bucket:")}) + \
            len(mine & theirs) - 2 * ("land" in mine) * ("land" not in theirs) * 10

    def _cuts(self):
        """The deck's cards, the ones it misses least first: what the numbers would look like without each."""
        out = []
        for e in self.audit.deck.entries:
            now = gaps(self._audit(e.card["name"], None).metrics)
            cost = sum(max(0, now.get(k, 0) - self.base.get(k, 0)) / self._size(k) for k in now if k != "size")
            gain = sum(max(0, self.base[k] - now.get(k, 0)) / self._size(k) for k in self.base if k != "size")
            # Between cards the numbers rate alike, keep the ones that fit this commander: its archetype's parts,
            # its story, and what its players run.
            mine = any(k.startswith("bucket:") for k in self._tags(e.card))
            loved = 1 - min(1, self.rank.get(e.card["name"], 9999) / 150)
            out.append((cost - gain + 0.3 * mine + 0.3 * bool(self.flavor(e.card)) + 0.4 * loved, e.card["name"]))
        return [n for _, n in sorted(out)]

    def _size(self, key):
        t = next((m.target for m in self.audit.metrics if m.key == key), None)
        return max(1, (t.lo or t.hi or 1) if t else 1)

    def _pick(self, ideas, n):
        """The n best, and no card more than twice so the choices differ."""
        ideas.sort(key=lambda i: (not i["clean"], self.order.get(i["add"], 0) - bool(i["flavor"])))
        out, seen = [], {}
        for i in ideas:
            pair = [x for x in (i["cut"], i["add"]) if x]
            if i["add"] and i["cut"] and seen.get(("add", i["add"])) or any(seen.get(x, 0) >= 2 for x in pair):
                continue
            for x in pair:
                seen[x] = seen.get(x, 0) + 1
            seen[("add", i["add"])] = True
            out.append(i)
        return out[:n]

    def _helpful(self, adds, skip=()):
        """`adds`, with the cards that fill the most short numbers first."""
        short = [m.key for m in self.audit.metrics if m.status == "LOW" and m.key not in skip]
        member = self._members(adds)
        score = {c["name"]: sum(c["name"] in member.get(k, ()) for k in short) for c in adds}
        self.order = {c["name"]: self.rank.get(c["name"], 0) / 150 - score[c["name"]] for c in adds}
        return sorted(adds, key=lambda c: self.order[c["name"]]), member

    def for_finding(self, key, n=6):
        """Ideas for one number, best first. More than n are tried so the combo check can drop some."""
        return [dict(i, why=self.sources(i["add"], key) if i["add"] else [])
                for i in self._checked(self._for_finding(key, n + 4), key)[:n]]

    def _for_finding(self, key, n):
        metric = self.audit.metric(key)
        if metric.value is None:
            return []
        self.tries = 0
        if key == "size":
            return self._resize(metric.value, n)
        low, size = metric.status == "LOW", self.audit.metric("size").value
        adds, member = self._helpful(self._adds(), {key})
        ideas = []
        if low:
            wanted = [c for c in adds if c["name"] in member.get(key, ())]
            if size < 100:  # room for a card: nothing has to leave
                return self._pick([i for i in (self._idea(None, c, key) for c in wanted[:24]) if i], n)
            cuts = [c for c in self._cuts() if c not in {x for x, _ in metric.cards}] if wanted else []
            for add in wanted[:24]:
                best = None
                for cut in cuts[:14]:
                    idea = self._idea(cut, add, key)
                    if idea and (best is None or idea["clean"]):
                        best = idea
                    if best and best["clean"] or self.tries > TRIES:
                        break
                ideas += [best] if best else []
                cuts = cuts[1:] + cuts[:1]  # so the ideas don't all cut the same card
                if self.tries > TRIES or sum(i["clean"] for i in ideas) >= 2 * n:
                    break
            return self._pick(ideas, n)
        if size > 100:  # a card too many: nothing has to come in
            return self._pick([i for i in (self._idea(c, None, key) for c in self._behind(metric)[:24]) if i], n)
        for cut in self._behind(metric)[:12]:
            card, best = self._card(cut), []
            near = sorted(adds, key=lambda c: -self._alike(card, c))
            rest = [c for c in near if c["name"] not in member.get(key, ()) or metric.group == "curve"]
            for add in list(dict.fromkeys(c["name"] for pair in zip(adds[:8], rest[:8]) for c in pair)):
                idea = self._idea(cut, next(c for c in adds if c["name"] == add), key)
                best += [idea] if idea else []
                if sum(i["clean"] for i in best) >= 2 or self.tries > TRIES:
                    break
            ideas += best
            if self.tries > TRIES:
                break
        return self._pick(ideas, n)

    def _behind(self, metric):
        """The deck's cards that make this number too big."""
        have = {e.card["name"]: e.card for e in self.audit.deck.entries}
        if metric.key == "two_card_combos":
            return [n for n in dict.fromkeys(n for c in self.combos or [] if c.get("size") == 2 for n in c["cards"]) if n in have]
        if metric.key == "lands":
            return [n for n, c in have.items() if "Land" in c["type_line"].split("//")[0]]
        if metric.key in ("avg_mv", "two_mv_peak"):
            return sorted((n for n, c in have.items() if "Land" not in c["type_line"]),
                          key=lambda n: -measure.card_mv(have[n]))
        return [n for n, _ in metric.cards if n in have]

    def _resize(self, size, n):
        if size < 100:
            return self._pick([i for i in (self._idea(None, c, "size") for c in self._helpful(self._adds())[0][:20]) if i], n)
        return self._pick([i for i in (self._idea(c, None, "size") for c in self._cuts()[:20]) if i], n)

    def change(self, cut, add):
        """What one change the player typed would do, rules and all."""
        return self._checked([self._idea(cut, add, rules=False)], rules=False)[0]

    def for_card(self, name, key=None, n=8):
        """Replacements for one card the player picked."""
        card = self._card(name)
        self.tries = 0
        adds, _ = self._helpful(self._adds())
        near = sorted(adds, key=lambda c: -self._alike(card, c))
        ideas = [self._idea(name, c, key) for c in list({c["name"]: c for c in near[:18] + adds[:8]}.values())]
        ideas = [i for i in ideas if i]
        alike = {c["name"]: i for i, c in enumerate(near)}
        ideas.sort(key=lambda i: (not i["clean"], alike[i["add"]]))
        return self._checked(ideas[:n + 4], key)[:n]
