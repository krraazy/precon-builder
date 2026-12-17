"""Swap ideas (pcb/audit/fixes.py). Every idea is proved by auditing the changed deck."""
import unittest

from pcb import audit
from pcb.audit import fixes, names
from tests import helpers
from tests.test_audit_cli import run

TEYSA = """Commander
1 Teysa Karlov

Deck
1 Sol Ring
1 Arcane Signet
1 Orzhov Signet
1 Talisman of Hierarchy
1 Mind Stone
1 Wayfarer's Bauble
1 Solemn Simulacrum
1 Pitiless Plunderer
1 Ashnod's Altar
1 Phyrexian Altar
1 Viscera Seer
1 Carrion Feeder
1 Blood Artist
1 Zulaport Cutthroat
1 Cruel Celebrant
1 Skullclamp
1 Bitterblossom
1 Ophiomancer
1 Grave Pact
1 Dictate of Erebos
1 Swords to Plowshares
1 Path to Exile
1 Anguished Unmaking
1 Vindicate
1 Despark
1 Mortify
1 Saw in Half
1 Wrath of God
1 Toxic Deluge
1 Night's Whisper
1 Sign in Blood
1 Read the Bones
1 Phyrexian Arena
1 Village Rites
1 Deadly Dispute
1 Sun Titan
1 Massacre Wurm
1 Grave Titan
1 Elesh Norn, Grand Cenobite
1 Temple of Silence
1 Command Tower
1 Bojuka Bog
"""


def pool(*cards):
    return [helpers.card(c) for c in cards]


POOL = ["Fellwar Stone", "Generous Gift", "Flawless Maneuver", "Boros Charm", "Cultivate", "Plaguecrafter", "Marionette Master",
        "Selfless Spirit", "Dark Confidant", "Esper Sentinel", "Priest of Forgotten Gods", "Caves of Koilos",
        "Reanimate", "Disenchant", "Doomed Traveler", "Hunted Witness", "Teferi's Protection", "Sol Ring"]


def bench(text=None, combos=(), size=100, accepted=None, **k):
    text = text or TEYSA
    have = 1 + sum(int(ln.split()[0]) for ln in text.split("Deck\n")[1].splitlines() if ln.strip())
    left = size - have
    text += "%d Swamp\n%d Plains\n" % (left // 2, left - left // 2)
    a = run(text, combos=combos, accepted=accepted, **k)
    return fixes.Bench(helpers.cdb(), a, pool(*POOL), combos=list(combos))


def value(b, idea, key):
    deck = fixes.apply(b.audit.deck, idea["cut"], helpers.card(idea["add"]) if idea["add"] else None)
    a = audit.check(helpers.cdb(), deck, b.audit.dials, combos=[])
    return a, a.metric(key).value


class Apply(unittest.TestCase):
    def deck(self):
        return names.read(helpers.cdb(), "Commander\n1 Teysa Karlov\n\n1 Sol Ring\n20 Swamp\n20 Plains\n")

    def test_a_basic_changes_by_one(self):
        d = fixes.apply(self.deck(), "Swamp", helpers.card("Plains"))
        self.assertEqual({e.card["name"]: e.qty for e in d.entries}, {"Sol Ring": 1, "Swamp": 19, "Plains": 21})

    def test_the_old_deck_is_untouched(self):
        d = self.deck()
        fixes.apply(d, "Sol Ring", helpers.card("Mind Stone"))
        self.assertEqual([e.card["name"] for e in d.entries], ["Sol Ring", "Swamp", "Plains"])

    def test_missing_card(self):
        with self.assertRaisesRegex(ValueError, "isn't in the deck"):
            fixes.apply(self.deck(), "Mind Stone", None)


class ForFinding(unittest.TestCase):
    def test_too_few_moves_toward_the_target(self):
        b = bench()
        before = b.audit.metric("protection")
        self.assertEqual(before.status, "LOW")
        ideas = b.for_finding("protection")
        self.assertTrue(ideas)
        for i in ideas:
            self.assertGreater(value(b, i, "protection")[1], before.value)

    def test_too_many_moves_down(self):
        b = bench(bracket=2)  # three burst ramp cards, where this bracket wants about two
        self.assertEqual(b.audit.metric("ramp_explosive").status, "HIGH")
        ideas = b.for_finding("ramp_explosive")
        self.assertTrue(ideas)
        for i in ideas:
            self.assertLess(value(b, i, "ramp_explosive")[1], b.audit.metric("ramp_explosive").value)

    def test_a_clean_idea_makes_nothing_worse(self):
        b = bench()
        clean = [i for m in b.audit.metrics if m.status in ("LOW", "HIGH") for i in b.for_finding(m.key, 3) if i["clean"]]
        self.assertTrue(clean)
        base = fixes.gaps(b.audit.metrics)
        for i in clean[:12]:
            a, _ = value(b, i, "ramp")
            after = fixes.gaps(a.metrics)
            self.assertEqual([k for k in after if after[k] > base.get(k, 0) + 1e-9], [], i)

    def test_never_off_color_or_a_second_copy(self):
        b = bench()
        adds = {i["add"] for m in b.audit.metrics if m.status in ("LOW", "HIGH") for i in b.for_finding(m.key)}
        self.assertFalse(adds & {"Boros Charm", "Cultivate", "Sol Ring", "Teysa Karlov"})

    def test_never_breaks_a_rule(self):
        b = bench()
        b.pool = pool("Mox Diamond", "Chrome Mox", "Fellwar Stone")
        self.assertEqual({i["add"] for i in b.for_finding("ramp") if i["add"] not in ("Swamp", "Plains")}, {"Fellwar Stone"})

    def test_what_changes_is_spelled_out(self):
        i = bench().for_finding("protection")[0]
        e = next(e for e in i["effects"] if e["label"] == "Protection and recursion")
        self.assertLess(float(e["before"]), float(e["after"]))
        self.assertEqual(e["change"], "better")
        self.assertIn("mana", i["curve"])

    def test_a_short_deck_gets_additions(self):
        ideas = bench(size=98).for_finding("size")
        self.assertTrue(ideas)
        self.assertTrue(all(i["cut"] is None and i["add"] for i in ideas))

    def test_a_long_deck_gets_cuts(self):
        ideas = bench(size=103).for_finding("size")
        self.assertTrue(ideas)
        self.assertTrue(all(i["add"] is None and i["cut"] for i in ideas))

    def test_a_combo_is_broken(self):
        pair = {"cards": ["Pitiless Plunderer", "Viscera Seer"], "size": 2, "infinite": True, "produces": [],
                "requires": [], "bracket_tag": None}
        ideas = bench(combos=[pair]).for_finding("two_card_combos")
        self.assertTrue(ideas)
        self.assertTrue({i["cut"] for i in ideas} <= {"Pitiless Plunderer", "Viscera Seer"})

    def test_nothing_to_offer(self):
        b = bench()
        b.pool = []
        self.assertEqual([i for i in b.for_finding("protection") if i["add"] not in ("Swamp", "Plains", None)], [])


class NewCombos(unittest.TestCase):
    """An idea that completes a banned two-card combo is never offered, and never called harmless (review, 2026-12-16)."""

    def pair(self, *cards):
        return {"cards": list(cards), "size": 2, "infinite": True, "produces": [], "requires": [], "bracket_tag": None}

    def asked(self, b, found):
        seen = []

        def find(info, deck):
            names = {e["name"] for e in deck}
            seen.append(names)
            return None if found is None else [c for c in found if set(c["cards"]) <= names | {"Teysa Karlov"}]
        b.find_combos = find
        return seen

    def test_dropped(self):
        b = bench()
        first = b.for_finding("protection")[0]["add"]
        seen = self.asked(b, [self.pair(first, "Viscera Seer")])
        ideas = b.for_finding("protection")
        self.assertTrue(ideas)
        self.assertNotIn(first, [i["add"] for i in ideas])
        self.assertEqual(len(seen), 1)  # one question for the whole list

    def test_a_typed_card_says_so(self):
        b = bench()
        self.asked(b, [self.pair("Grave Pact", "Viscera Seer"), self.pair("Selfless Spirit", "Viscera Seer")])
        i = b.change("Mind Stone", helpers.card("Selfless Spirit"))
        self.assertFalse(i["clean"])
        self.assertIn(("two_card_combos", "worse"), [(e["key"], e["change"]) for e in i["effects"]])

    def test_unchecked_is_marked(self):
        b = bench()
        self.asked(b, None)
        self.assertTrue(all(i["combos_checked"] is False for i in b.for_finding("protection")))


class WrongSize(unittest.TestCase):
    def test_a_short_deck_is_filled_not_swapped(self):
        self.assertEqual({i["cut"] for i in bench(size=97).for_finding("protection")}, {None})

    def test_a_long_deck_is_trimmed(self):
        ideas = bench(size=103, bracket=2).for_finding("ramp_explosive")
        self.assertTrue(ideas)
        self.assertEqual({i["add"] for i in ideas}, {None})


class ForCard(unittest.TestCase):
    def test_replacements_for_one_card(self):
        ideas = bench().for_card("Mind Stone")
        self.assertTrue(ideas)
        self.assertEqual({i["cut"] for i in ideas}, {"Mind Stone"})
        self.assertIn("Fellwar Stone", [i["add"] for i in ideas])

    def test_the_commander_stays(self):
        with self.assertRaisesRegex(ValueError, "commander"):
            bench().for_card("Teysa Karlov")


class Pool(unittest.TestCase):
    def test_the_database_fills_in_when_edhrec_is_down(self):
        a = run()
        got = fixes.database_pool(helpers.cdb(), a.deck)
        self.assertGreater(len(got), 200)
        self.assertTrue(all(c["price_usd"] is not None and c["price_usd"] <= 25 for c in got))
        self.assertTrue(all(set(c["color_identity"]) <= set("WB") and c["legal_commander"] for c in got))
