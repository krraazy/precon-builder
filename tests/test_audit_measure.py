"""pcb/audit/measure.py: tags and targets -> one measured line per checklist entry. The tags are given by hand here,
so these tests don't depend on how cards are read."""
import unittest

from pcb.audit import measure, names, primer
from pcb.audit.tags import Tag
from tests import helpers

SPELLS = ["Counterspell", "Negate", "Swan Song", "Arcane Denial", "Pongify", "Reality Shift", "Krosan Grip",
          "Beast Within", "Generous Gift", "Chaos Warp", "Mortify", "Despark", "Vindicate", "Putrefy"]


def deck(entries, commander="Teysa Karlov"):
    return names.Deck([helpers.card(commander)], [names.Entry(helpers.card(n), q, n) for n, q in entries], [])


def t(*keys, sure="rule", **weights):
    return {k: Tag(k, "because " + k, sure, weights.get(k, 1.0)) for k in keys}


def run(entries, tagged, commander="Teysa Karlov", module=None, **k):
    d = deck(entries, commander)
    c = d.commanders[0]
    dials = primer.Dials(commander_mv=int(c["cmc"]), green="G" in c["color_identity"], bracket=k.pop("bracket", 3),
                         module=module, **k)
    tagged = {helpers.card(n)["name"]: v for n, v in tagged.items()}
    targets = primer.targets(dials, *measure.stats(d, tagged))
    return {m.key: m for m in measure.measure(d, tagged, targets, dials)}, targets


def targeted(n, uncertain=0):
    tagged = {s: t("targeted", sure="uncertain" if i < uncertain else "rule") for i, s in enumerate(SPELLS[:n])}
    return run([(s, 1) for s in SPELLS[:n]], tagged)[0]["targeted"]


class Measure(unittest.TestCase):
    def test_every_checklist_line_is_measured_in_order(self):
        for module in (None, "aristocrats"):
            got, targets = run([("Sol Ring", 1)], {"Sol Ring": t("ramp_early")}, module=module)
            self.assertEqual(list(got), list(targets))

    def test_count_lists_its_cards(self):
        m = targeted(2)
        self.assertEqual((m.value, m.cards), (2, [("Counterspell", "because targeted"), ("Negate", "because targeted")]))

    def test_status_edges(self):
        self.assertEqual([targeted(n).status for n in (9, 10, 12, 13)], ["LOW", "ON", "ON", "HIGH"])

    def test_effective_lands_and_basics_by_quantity(self):
        lands = [("Swamp", 20), ("Plains", 16)]
        tagged = {"Swamp": t("land"), "Plains": t("land"), "Witch Enchanter": t("land", "targeted", land=0.75),
                  "Sink into Stupor": t("land", land=0.40)}
        self.assertEqual(run(lands, tagged)[0]["lands"].value, 36)
        self.assertEqual(run(lands + [("Witch Enchanter", 1)], tagged)[0]["lands"].value, 36.75)
        self.assertEqual(run(lands + [("Sink into Stupor", 1)], tagged)[0]["lands"].value, 36.4)

    def test_uncertain_cards_that_decide_the_status(self):
        close, safe = targeted(10, uncertain=1), targeted(11, uncertain=1)
        self.assertEqual((close.status, close.depends_on), ("ON", ["Counterspell"]))
        self.assertEqual((safe.status, safe.depends_on), ("ON", []))

    def test_percentages_use_their_own_base(self):
        m = run([(s, 1) for s in SPELLS[:4]] + [("Sol Ring", 1)],
                {SPELLS[0]: t("targeted", "targeted_instant"), SPELLS[1]: t("targeted", "targeted_instant"),
                 SPELLS[2]: t("targeted", "targeted_instant"), SPELLS[3]: t("targeted"), "Sol Ring": t("ramp_early")})[0]
        self.assertEqual((m["targeted_instant"].value, m["targeted_instant"].status), (75, "ON"))
        self.assertEqual(m["targeted_cheap"].value, 100)

    def test_empty_category_is_zero_not_a_crash(self):
        m = run([("Swamp", 1)], {"Swamp": t("land")})[0]
        self.assertEqual((m["targeted_instant"].value, m["avg_mv"].value, m["share_0_2"].value), (0, 0, 0))

    def test_spread_per_category(self):
        m = run([("Sol Ring", 1), ("Arcane Signet", 1), ("Mind Stone", 1), ("Wayfarer's Bauble", 1),
                 ("The Great Henge", 1)],
                {"Sol Ring": t("ramp_early"), "Arcane Signet": t("ramp_early"), "Mind Stone": t("ramp_early"),
                 "Wayfarer's Bauble": t("ramp_early"), "The Great Henge": t("ramp_scaling")})[0]
        self.assertEqual(m["ramp"].by_mv, {1: 1, 2: 3, 3: 0, 4: 0, 5: 0, 6: 1})  # the Bauble costs 2 to use
        self.assertEqual(m["ramp_early"].by_mv, {1: 1, 2: 3, 3: 0, 4: 0, 5: 0, 6: 0})

    def test_unmeasured(self):
        m = run([("Sol Ring", 1)], {"Sol Ring": t("ramp_early")})[0]
        for k in ("goldfish_t7", "stress_1", "stress_5"):
            self.assertEqual((m[k].status, m[k].value), ("NOT MEASURED", None))

    def test_color_sources_judge_the_commander_only(self):
        tagged = {n: t("land") for n in ("Plains", "Swamp")}
        tagged["Grand Abolisher"] = t("protection", "plan")
        m = run([("Plains", 16), ("Swamp", 16), ("Grand Abolisher", 1)], tagged)[0]["color_sources"]
        self.assertEqual((m.value, m.target.lo, m.status), (16, 16, "ON"))
        self.assertIn("Grand Abolisher", m.note)
        short = run([("Plains", 15), ("Swamp", 20)], tagged)[0]["color_sources"]
        self.assertEqual((short.value, short.status), (15, "LOW"))
        self.assertIn("white", short.note)

    def test_fetch_lands_and_rocks_are_color_sources(self):
        tagged = {"Plains": t("land"), "Swamp": t("land"), "Evolving Wilds": t("land"), "Marsh Flats": t("land"),
                  "Arcane Signet": t("ramp_early")}
        m = run([("Plains", 13), ("Swamp", 13), ("Evolving Wilds", 1), ("Marsh Flats", 1), ("Arcane Signet", 1)], tagged)
        self.assertEqual(m[0]["color_sources"].value, 16)

    def test_a_colorless_commander_needs_no_colors(self):
        m = run([("Wastes", 38)], {"Wastes": t("land")}, commander="Kozilek, the Great Distortion")[0]
        self.assertEqual(m["color_sources"].status, "ON")

    def test_colorless_land_limit_follows_the_colors(self):
        tagged = {"Wasteland": t("land", "colorless_land")}
        self.assertEqual(run([("Wasteland", 5)], tagged)[0]["colorless_lands"].status, "HIGH")
        self.assertEqual(run([("Wasteland", 5)], tagged, commander="Lathliss, Dragon Queen")[0]["colorless_lands"].status,
                         "ON")

    def test_more_than_two_spell_lands_ask_for_another_land(self):
        tagged = {"Swamp": t("land"), "Witch Enchanter": t("land", land=0.75)}
        self.assertEqual(run([("Swamp", 36), ("Witch Enchanter", 2)], tagged)[0]["real_lands_for_mdfcs"].status, "ON")
        self.assertEqual(run([("Swamp", 35), ("Witch Enchanter", 3)], tagged)[0]["real_lands_for_mdfcs"].status, "LOW")
        self.assertEqual(run([("Swamp", 36), ("Witch Enchanter", 3)], tagged)[0]["real_lands_for_mdfcs"].status, "ON")

    def test_curve_lines(self):
        tagged = {n: t("plan") for n in ("Sol Ring", "Arcane Signet", "Phyrexian Arena", "Wrath of God")}
        m = run([("Sol Ring", 1), ("Arcane Signet", 2), ("Phyrexian Arena", 18), ("Wrath of God", 8)], tagged)[0]
        self.assertEqual((m["two_mv_peak"].value, m["two_mv_peak"].status), (16, "HIGH"))
        self.assertEqual((m["crowded"].value, m["crowded"].status), (1, "HIGH"))  # threes: 18 against 15
        self.assertIn("three mana: 18", m["crowded"].note)
        self.assertEqual((m["commander_mv_cap"].value, m["commander_mv_cap"].status), (8, "HIGH"))
        self.assertEqual(m["mv_3_4"].value, 26)

    def test_odds_for_targeted(self):
        self.assertEqual(targeted(12).odds, "80.8% to hold one by turn 5")

    def test_the_commander_counts_only_as_a_plan_card(self):
        m = run([("Sol Ring", 1)], {"Sol Ring": t("ramp_early")})[0]
        self.assertEqual((m["plan"].value, m["plan"].cards), (1, [("Teysa Karlov", "your commander")]))

    def test_two_job_cards(self):
        m = run([("Swamp", 98), ("Counterspell", 1)],
                {"Swamp": t("land"), "Counterspell": t("targeted", "protection", "plan")})[0]
        self.assertEqual((m["two_job"].value, m["two_job"].cards), (1, [("Counterspell", "removal and plan")]))


if __name__ == "__main__":
    unittest.main()
