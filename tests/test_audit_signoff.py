"""Hard limits (measure.hard_limits) and the verdict (signoff.sign_off)."""
import unittest

from pcb.audit import measure, names, primer, signoff
from pcb.audit.measure import Metric
from pcb.audit.signoff import Accepted
from pcb.audit.tags import Tag
from tests import helpers


def deck(entries=(), commanders=("Teysa Karlov",), fill="Swamp"):
    d = names.Deck([helpers.card(c) for c in commanders],
                   [names.Entry(helpers.card(n), q, n) for n, q in entries], [])
    rest = 100 - len(commanders) - sum(q for _, q in entries)
    if fill and rest > 0:
        d.entries.append(names.Entry(helpers.card(fill), rest, fill))
    return d


def limits(d, bracket=3, combos=(), tagged=None):
    return {m.key: m for m in measure.hard_limits(d, tagged or {}, bracket, None if combos is None else list(combos))}


def combo(*cards, infinite=True, tag=None):
    return {"cards": list(cards), "size": len(cards), "infinite": infinite, "produces": [], "bracket_tag": tag}


class HardLimits(unittest.TestCase):
    def broken(self, *a, **k):
        return {key for key, m in limits(*a, **k).items() if m.status == "VIOLATION"}

    def test_a_legal_deck(self):
        self.assertEqual(self.broken(deck()), set())

    def test_size(self):
        self.assertEqual(self.broken(deck([("Swamp", 98)], fill=None)), {"size"})
        self.assertEqual(self.broken(deck(commanders=("Thrasios, Triton Hero", "Tymna the Weaver"))), set())

    def test_singleton(self):
        self.assertEqual(self.broken(deck([("Sol Ring", 2)])), {"singleton"})
        self.assertEqual(self.broken(deck([("Sol Ring", 1), ("Sol Ring", 1)])), {"singleton"})
        self.assertEqual(self.broken(deck([("Teysa Karlov", 1)])), {"singleton"})
        self.assertEqual(self.broken(deck([("Relentless Rats", 30)])), set())
        self.assertEqual(self.broken(deck([("Nazgûl", 9)])), set())
        self.assertEqual(self.broken(deck([("Nazgûl", 10)])), {"singleton"})

    def test_color_identity(self):
        self.assertEqual(self.broken(deck([("Counterspell", 1)])), {"color_identity"})

    def test_legality_uses_wotcs_latest_list(self):
        self.assertEqual(self.broken(deck([("Griselbrand", 1)])), set())  # unbanned 2026-12-14; the card data is older
        self.assertEqual(self.broken(deck([("Black Lotus", 1)])), {"legality"})
        self.assertEqual(self.broken(deck(commanders=("Blood Artist",))), {"legality"})

    def test_two_commanders_must_be_partners(self):
        self.assertEqual(self.broken(deck(commanders=("Teysa Karlov", "Karlov of the Ghost Council"))), {"legality"})

    def test_pairs_that_may_lead_together(self):
        for pair, legal in ((("Wilson, Refined Grizzly", "Raised by Giants"), True),
                            (("Pir, Imaginative Rascal", "Toothy, Imaginary Friend"), True),
                            (("Thrasios, Triton Hero", "Pir, Imaginative Rascal"), False),
                            (("Wilson, Refined Grizzly", "Thrasios, Triton Hero"), False),
                            (("Raised by Giants",), False)):
            self.assertEqual("legality" not in self.broken(deck(commanders=pair, fill="Forest")), legal, pair)

    def test_game_changers(self):
        four = [("Demonic Tutor", 1), ("Vampiric Tutor", 1), ("Necropotence", 1), ("Smothering Tithe", 1)]
        self.assertEqual(self.broken(deck(four[:3])), set())
        self.assertEqual(self.broken(deck(four)), {"game_changers"})
        self.assertEqual(self.broken(deck(four), bracket=4), set())
        self.assertEqual(self.broken(deck(four[:1]), bracket=2), {"game_changers"})

    def test_a_commander_can_be_a_game_changer(self):
        self.assertEqual(self.broken(deck(commanders=("Tergrid, God of Fright",)), bracket=2), {"game_changers"})

    def test_fast_mana(self):
        fast = [("Mana Vault", 1), ("Chrome Mox", 1), ("Grim Monolith", 1), ("Mox Diamond", 1)]
        self.assertEqual(self.broken(deck(fast[:1])), {"fast_mana"})
        self.assertEqual(self.broken(deck(fast[:3]), bracket=4), set())
        self.assertEqual(self.broken(deck(fast), bracket=4), {"fast_mana"})

    def test_two_card_combos(self):
        self.assertEqual(self.broken(deck(), combos=[combo("A", "B", tag="S")]), {"two_card_combos"})
        self.assertEqual(self.broken(deck(), combos=[combo("Teysa Karlov", "B")]), {"two_card_combos"})
        self.assertEqual(self.broken(deck(), combos=[combo("A", "B", "C")]), set())
        self.assertEqual(self.broken(deck(), combos=[combo("A", "B", infinite=False)]), set())
        self.assertEqual(self.broken(deck(), combos=[combo("A", "B")], bracket=4), set())

    def test_a_pair_that_needs_a_third_card_is_not_a_two_card_combo(self):
        c = dict(combo("Nim Deathmantle", "Ashnod's Altar"), requires=["Creature with Persist or Undying"])
        self.assertEqual(self.broken(deck(), combos=[c]), set())

    def test_unchecked_combos_say_so(self):
        self.assertEqual(limits(deck(), combos=None)["two_card_combos"].status, "NOT MEASURED")
        four = limits(deck(), combos=None, bracket=4)["two_card_combos"]
        self.assertEqual((four.status, four.value), ("ON", None))

    def test_extra_turns_and_land_denial(self):
        d = deck([("Phyrexian Arena", 1), ("Night's Whisper", 1)])
        one = {"Phyrexian Arena": {"extra_turn": Tag("extra_turn", "x", "rule")}}
        two = dict(one, **{"Night's Whisper": {"extra_turn": Tag("extra_turn", "x", "rule")}})
        self.assertEqual(self.broken(d, tagged=one), set())
        self.assertEqual(self.broken(d, tagged=two), {"extra_turns"})
        self.assertEqual(self.broken(d, tagged=two, bracket=4), set())
        denial = {"Phyrexian Arena": {"land_denial": Tag("land_denial", "x", "rule")}}
        self.assertEqual(self.broken(d, tagged=denial, bracket=4), {"land_denial"})
        maybe = {"Phyrexian Arena": {"land_denial": Tag("land_denial", "x", "uncertain")}}
        m = limits(d, tagged=maybe)["land_denial"]
        self.assertEqual((m.status, m.depends_on), ("ON", ["Phyrexian Arena"]))


TARGETS = primer.targets(primer.Dials(4, False, 3, module="aristocrats"), 3.0, 10)


def metric(key, value, status=None, **k):
    t = TARGETS[key]
    return Metric(key, t.label, t.group, value, t, status or measure.status(value, t), **k)


def limit(key, value, hi=0, status="VIOLATION"):
    t = primer.Target(key, key, "limits", None, hi)
    return Metric(key, key, "limits", value, t, status)


def sign(*metrics, accepted=None, unresolved=(), bracket=3, module=None, commander="Teysa Karlov"):
    d = deck(commanders=(commander,))
    d.unresolved = [names.Unresolved(u, 1, []) for u in unresolved]
    return signoff.sign_off(d, list(metrics), primer.Dials(4, False, bracket, module=module), accepted or {})


class SignOff(unittest.TestCase):
    def test_clean(self):
        r = sign(metric("targeted", 11))
        self.assertEqual((r.verdict, r.findings), ("SIGNED OFF", []))

    def test_low_above_its_floor_blocks(self):
        r = sign(metric("lands", 37))
        self.assertEqual((r.verdict, r.findings[0].kind), ("NOT SIGNED OFF", "low"))
        self.assertIn("37", r.findings[0].text)
        self.assertIn("38", r.findings[0].text)
        self.assertTrue(r.findings[0].failure_mode)

    def test_explosive_over_the_dial_is_an_up_shift(self):
        r = sign(metric("ramp_explosive", 5))
        self.assertEqual((r.verdict, r.findings[0].kind), ("NOT SIGNED OFF", "up_shift"))

    def test_no_up_shift_at_bracket_four(self):
        r = sign(metric("ramp_explosive", 7), bracket=4)
        self.assertEqual((r.verdict, r.findings[0].kind), ("SIGNED OFF WITH WATCH ITEMS", "watch"))

    def test_other_high_is_a_watch_item(self):
        r = sign(metric("targeted", 14))
        self.assertEqual((r.verdict, r.findings[0].kind), ("SIGNED OFF WITH WATCH ITEMS", "watch"))

    def test_a_cheap_curve_blocks_like_any_shortage(self):
        r = sign(metric("avg_mv", 2.5))
        self.assertEqual((r.verdict, r.findings[0].kind), ("NOT SIGNED OFF", "low"))
        self.assertIn("late in the game", r.findings[0].failure_mode)
        self.assertEqual(sign(metric("two_job", 3)).verdict, "NOT SIGNED OFF")
        self.assertEqual(sign(metric("tutors", 0)).verdict, "NOT SIGNED OFF")

    def test_too_many_tutors_is_a_watch_item_not_an_up_shift(self):
        r = sign(metric("tutors", 5))
        self.assertEqual((r.verdict, r.findings[0].kind), ("SIGNED OFF WITH WATCH ITEMS", "watch"))

    def test_unresolved_blocks(self):
        r = sign(metric("targeted", 11), unresolved=["1 Viscera Sear"])
        self.assertEqual((r.verdict, r.findings[0].kind), ("NOT SIGNED OFF", "unresolved"))

    def test_module_deviation_is_intentional(self):
        low = metric("protection", 2)
        self.assertEqual(sign(low, module="aristocrats").verdict, "NOT SIGNED OFF")  # Teysa is white and black
        r = sign(low, module="aristocrats", commander="Yahenni, Undying Partisan")
        self.assertEqual((r.verdict, r.findings[0].kind), ("SIGNED OFF WITH WATCH ITEMS", "intentional"))
        self.assertEqual(sign(metric("bucket:outlets", 7), module="aristocrats",
                              commander="Yahenni, Undying Partisan").verdict, "NOT SIGNED OFF")

    def test_unchecked_combos_cannot_sign_off_clean(self):
        r = sign(metric("targeted", 11), limit("two_card_combos", None, status="NOT MEASURED"))
        self.assertEqual(r.verdict, "SIGNED OFF WITH WATCH ITEMS")

    def test_goldfish_and_stress_tests_do_not_change_the_verdict(self):
        self.assertEqual(sign(metric("goldfish_t7", None, "NOT MEASURED")).verdict, "SIGNED OFF")

    def test_provisional_names_the_cards(self):
        r = sign(metric("targeted", 10, depends_on=["Saw in Half"]), metric("mass", 6, depends_on=["Saw in Half"]))
        self.assertEqual((r.verdict, r.provisional), ("SIGNED OFF", ["Saw in Half"]))

    def test_accepted_low_signs_off(self):
        m = metric("targeted", 8)
        r = sign(m, accepted={"targeted": Accepted(8, "flavor")})
        self.assertEqual((r.verdict, r.findings[0].kind, m.status), ("SIGNED OFF BY YOU", "accepted", "LOW"))
        self.assertIn("flavor", r.findings[0].text)

    def test_acceptance_lapses_when_worse(self):
        kept = {"targeted": Accepted(8, ""), "ramp_explosive": Accepted(5, "")}
        self.assertEqual(sign(metric("targeted", 7), accepted=kept).verdict, "NOT SIGNED OFF")
        self.assertEqual(sign(metric("targeted", 9), accepted=kept).verdict, "SIGNED OFF BY YOU")
        self.assertEqual(sign(metric("ramp_explosive", 6), accepted=kept).verdict, "NOT SIGNED OFF")
        self.assertEqual(sign(metric("targeted", 11), accepted=kept).verdict, "SIGNED OFF")

    def test_bracket_rule_accepted_as_house_rule(self):
        r = sign(limit("game_changers", 4, 3), accepted={"game_changers": Accepted(4, "table is fine")})
        self.assertEqual(r.verdict, "SIGNED OFF BY YOU")
        self.assertIn("Tell your table", r.findings[0].text)

    def test_too_many_can_be_kept_too(self):
        r = sign(metric("taplands", 6), accepted={"taplands": Accepted(6, "flavor")})
        self.assertEqual((r.verdict, r.findings[0].kind), ("SIGNED OFF BY YOU", "accepted"))
        self.assertIn("flavor", r.findings[0].text)

    def test_an_unread_card_explains_a_short_deck(self):
        r = sign(limit("size", 99, 100), unresolved=["1 Foo"])
        self.assertEqual([f.kind for f in r.findings], ["unresolved"])
        r = sign(limit("size", 98, 100), unresolved=["1 Foo"])
        self.assertEqual([f.kind for f in r.findings], ["violation", "unresolved"])

    def test_legality_cannot_be_accepted(self):
        for key in ("size", "singleton", "color_identity", "legality"):
            r = sign(limit(key, 1), accepted={key: Accepted(1, "x")})
            self.assertEqual((r.verdict, r.findings[0].kind), ("NOT SIGNED OFF", "violation"), key)
        r = sign(unresolved=["1 Foo"], accepted={"unresolved": Accepted(1, "x")})
        self.assertEqual(r.verdict, "NOT SIGNED OFF")

    def test_one_open_blocker_still_blocks(self):
        r = sign(metric("targeted", 8), metric("ramp", 8), accepted={"targeted": Accepted(8, "")})
        self.assertEqual(r.verdict, "NOT SIGNED OFF")

    def test_too_many_cheap_cards_is_not_called_slow(self):
        for m in (metric("share_0_2", 60), metric("crowded", 1, note="two mana: 23, ideal 18")):
            self.assertNotIn("one spell a turn", sign(m).findings[0].failure_mode)

    def test_order(self):
        r = sign(metric("mass", 7), metric("lands", 36), metric("ramp_explosive", 5), metric("ramp", 8),
                 limit("game_changers", 4, 3), unresolved=["1 Foo"], accepted={"ramp": Accepted(8, "")})
        self.assertEqual([f.kind for f in r.findings],
                         ["violation", "unresolved", "up_shift", "low", "watch", "accepted"])


if __name__ == "__main__":
    unittest.main()
