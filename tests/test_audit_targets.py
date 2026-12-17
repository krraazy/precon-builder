"""The target sheet: the primer's dials turned into one number range per checklist line."""
import unittest

from pcb.audit import primer


def dials(**k):
    return primer.Dials(**dict(dict(commander_mv=4, green=False, bracket=3), **k))


def sheet(avg=3.0, cheap=10, **k):
    return primer.targets(dials(**k), avg, cheap)


def span(t):
    return (t.lo, t.hi)


class Targets(unittest.TestCase):
    def test_default_is_the_base_skeleton(self):
        s = sheet()
        want = {"ramp": (10, 12), "ramp_early": (8, None), "ramp_scaling": (2, 4), "ramp_explosive": (3, 4),
                "card_advantage": (12, None), "targeted": (10, 12), "mass": (6, 6), "resets": (2, 4),
                "protection": (4, 6), "closers": (7, 8), "tutors": (1, 3), "share_0_2": (43, 49),
                "cap_5": (None, 7), "commander_mv_cap": (None, 7), "ca_cheap": (7, 9)}
        self.assertEqual({k: span(s[k]) for k in want}, want)
        self.assertEqual(set(primer.CHECKLIST) - set(s), set())

    def test_every_dial_combination_gives_a_whole_sheet(self):
        for p in ("P1", "P2", "P3", "P4", "P5", "P6", "P7"):
            for b in (1, 2, 3, 4):
                for mv in (0, 2, 3, 4, 5, 6, 9):
                    for green in (True, False):
                        s = sheet(profile=p, bracket=b, commander_mv=mv, green=green)
                        for t in s.values():
                            if t.lo is not None and t.hi is not None:
                                self.assertLessEqual(t.lo, t.hi, (p, b, mv, t.key))
                            if t.lo is not None and t.floor is not None:
                                self.assertGreaterEqual(t.lo, t.floor, (p, b, mv, t.key))

    def test_lands_drop_only_with_cheap_spells(self):
        self.assertEqual([sheet(cheap=c)["lands"].lo for c in (10, 13, 14, 15, 20)], [38, 38, 37, 36.5, 36.5])

    def test_bracket_shifts_add_to_the_profile(self):
        self.assertEqual(span(sheet(bracket=4)["targeted"]), (13, 15))
        self.assertEqual(span(sheet(bracket=2)["protection"]), (3, 5))
        self.assertEqual(span(sheet(bracket=1, profile="P2")["protection"]), (2, 3))  # 4-6, -2, -1, never below 2
        self.assertEqual(span(sheet(bracket=1)["resets"]), (2, 4))  # resets don't scale
        self.assertEqual(span(sheet(bracket=2)["ramp_explosive"]), (1, 3))  # "about 2"
        self.assertEqual(span(sheet(bracket=2, profile="P3")["ramp_explosive"]), (2, 5))
        self.assertEqual(span(sheet(bracket=1)["avg_mv"]), (3.0, 3.4))
        self.assertEqual(span(sheet(bracket=4)["share_0_2"]), (48, 54))
        self.assertEqual([sheet(bracket=b)["cap_6"].hi for b in (1, 2, 3, 4)], [7, 6, 5, 4])
        self.assertEqual([sheet(bracket=b)["mass"].lo for b in (1, 2, 3, 4)], [4, 5, 6, 7])

    def test_instant_speed_takes_the_stricter_rule(self):
        self.assertEqual([sheet(bracket=b)["targeted_instant"].lo for b in (1, 2, 3, 4)], [50, 60, 60, 75])
        self.assertEqual([sheet(bracket=b, profile="P4")["targeted_instant"].lo for b in (1, 4)], [80, 80])
        self.assertEqual(sheet(bracket=4, profile="P2")["targeted_instant"].lo, 75)
        self.assertEqual(span(sheet(bracket=4)["closers"]), (9, 11))

    def test_role_and_overlap(self):
        self.assertEqual(span(sheet(role="core_engine")["protection"]), (10, 12))
        s = sheet(overlap={"card_advantage": 2})
        self.assertEqual((s["card_advantage"].lo, span(s["protection"])), (10, (6, 8)))

    def test_cheap_nongreen_commander_skips_two_mana_rocks(self):
        s = sheet(commander_mv=3, cheap=8)
        self.assertEqual((s["ramp"].lo, s["ramp_early"].lo, s["lands"].lo), (None, None, 38.5))
        self.assertIsNone(sheet(commander_mv=3, overlap={"ramp": 1})["ramp"].lo)
        steps = [sheet(commander_mv=2, profile="P2", avg=2.4, cheap=c)["lands"].lo for c in (12, 13, 14, 15)]
        self.assertEqual(steps, [35.5, 35, 35, 34.5])  # the land formula, no jump
        self.assertEqual(span(sheet(commander_mv=3, ladder="B")["ramp"]), (8, 10))

    def test_the_commander_cap_replaces_the_cap_at_its_cost(self):
        s = sheet(commander_mv=5)
        self.assertEqual((span(s["commander_mv_cap"]), span(s["cap_5"])), ((None, 3), (None, None)))

    def test_aristocrats(self):
        s = sheet(module="aristocrats")
        self.assertEqual(span(s["ca_engine"]), (6, 7))
        self.assertEqual((s["bucket:bodies"].lo, s["bucket:bodies"].floor), (15, 12))
        self.assertEqual(span(s["bucket:enhancers"]), (None, 2))

    def test_only_explosive_ramp_is_power(self):
        # A3 labels explosive ramp POWER; the bracket notes say tutors aren't limited by bracket.
        self.assertEqual({k for k, t in sheet().items() if t.power}, {"ramp_explosive"})

    def test_every_shortage_blocks(self):
        # A5 (v3.1): any LOW leak blocks. A cheap curve, few tutors and few two-job cards are no exception.
        self.assertEqual({k for k, t in sheet().items() if not t.low_blocks}, set())

    def test_two_mana_rocks_beside_a_cheap_commander(self):
        # A1: commander of three or less, green or Option A: no 2-MV rocks. Option B and bigger commanders may.
        self.assertEqual(span(sheet(commander_mv=3)["two_mana_rocks"]), (None, 0))
        self.assertEqual(span(sheet(commander_mv=2, green=True)["two_mana_rocks"]), (None, 0))
        self.assertEqual(span(sheet(commander_mv=3, ladder="B")["two_mana_rocks"]), (None, None))
        self.assertEqual(span(sheet(commander_mv=4)["two_mana_rocks"]), (None, None))

    def test_land_cut_is_for_an_average_of_three(self):
        # B2: 37 with 14 cheap spells and 36.5 with 15 "at average MV 3.0"; at 2.8 about 13 are enough.
        self.assertEqual([sheet(avg=3.4, cheap=c)["lands"].lo for c in (15, 20)], [38, 36.5])
        self.assertEqual(sheet(avg=2.8, cheap=13)["lands"].lo, 36.5)

    def test_other_profiles_follow_the_formula_down_to_their_floor(self):
        self.assertEqual(sheet(profile="P3", avg=3.5, cheap=8)["lands"].lo, 39)
        self.assertEqual(sheet(profile="P3", avg=3.5, cheap=15)["lands"].lo, 38)
        self.assertEqual(sheet(profile="P3", avg=3.3, cheap=30)["lands"].lo, 37)

    def test_turbo_combo_keeps_32_lands_for_bracket_four(self):
        # A2: "32, B4 only". Below it the lowest floor of the other profiles (34) stands in.
        low, high = sheet(profile="P7", bracket=3, avg=2.3, cheap=20), sheet(profile="P7", bracket=4, avg=2.3, cheap=20)
        self.assertEqual((low["lands"].lo, low["lands"].floor, high["lands"].lo, high["lands"].floor), (34, 34, 32, 32))
        self.assertIn("Bracket 4 only", " ".join(low["lands"].why))

    def test_overlap_moves_only_the_slots_it_cut(self):
        # A1: card advantage 12, floor 10. A commander worth 2 cuts 2; targeted 10 has floor 9, so only 1 moves.
        self.assertEqual(span(sheet(overlap={"targeted": 2})["protection"]), (5, 7))
        with self.assertRaises(ValueError):
            sheet(overlap={"card_advantage": 3})

    def test_curve_follows_the_commander(self):
        self.assertEqual(primer.curve(dials(commander_mv=4)), {1: 9, 2: 18, 3: 15, 4: 7, 5: 5, 6: 5})
        self.assertEqual(primer.curve(dials(commander_mv=5))[5], 3)

    def test_turn_plan(self):
        turns = lambda **k: [t for t, _ in primer.turn_plan(dials(**k))]
        self.assertEqual(turns(commander_mv=4), ["Turn 2", "Turn 3"])
        self.assertEqual(turns(commander_mv=3), ["Turn 3", "Turn 4"])
        self.assertEqual(turns(commander_mv=3, green=True), ["Turn 1", "Turn 2"])
        self.assertEqual(turns(commander_mv=7), ["Turn 2", "Turn 3", "Turn 4"])

    def test_labels_are_plain(self):
        for t in sheet(module="aristocrats").values():
            self.assertNotRegex(t.label + " " + t.mv, r"(?i)\b(MV|CA|P[1-7]|B[1-4]|dial|explosive|leak|tag)\b")

    def test_mana_value_target_per_category(self):
        s = sheet(module="aristocrats")
        for k in ("ramp", "ramp_early", "ramp_scaling", "card_advantage", "targeted", "mass", "resets", "protection",
                  "bucket:bodies", "bucket:outlets"):
            self.assertTrue(s[k].mv, k)
        self.assertEqual(s["finishers"].mv, "")
        self.assertEqual(span(s["setup_cheap"]), (75, None))

    def test_why_names_each_dial(self):
        self.assertTrue(any("B4" in w for w in sheet(bracket=4)["targeted"].why))

    def test_bracket_five_has_nothing_to_audit(self):
        with self.assertRaisesRegex(ValueError, "Bracket 5"):
            sheet(bracket=5)

    def test_unknown_dials_are_refused(self):
        for bad in (dict(profile="P9"), dict(role="boss"), dict(module="nope"), dict(ladder="C"),
                    dict(overlap={"lands": 1})):
            with self.assertRaises(ValueError, msg=bad):
                sheet(**bad)


if __name__ == "__main__":
    unittest.main()
