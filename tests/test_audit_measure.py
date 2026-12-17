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

    def test_hybrid_costs_take_either_color(self):
        tagged = {"Forest": t("land"), "Plains": t("land")}
        m = run([("Forest", 10), ("Plains", 10)], tagged, commander="Rhys the Redeemed")[0]["color_sources"]
        self.assertEqual((m.value, m.target.lo, m.status), (20, 19, "ON"))
        self.assertIn("green or white", m.note)
        self.assertEqual(run([("Forest", 10)], tagged, commander="Rhys the Redeemed")[0]["color_sources"].status, "LOW")

    def test_split_cards_cost_their_cheaper_half(self):
        m = run([("Dusk // Dawn", 1), ("Fire // Ice", 1)], {"Dusk // Dawn": t("mass", "reset"),
                                                           "Fire // Ice": t("targeted")})[0]
        self.assertEqual((m["cap_6"].value, m["resets_cheap"].value, m["targeted_cheap"].value), (0, 1, 100))

    def test_big_commanders_count_every_card_from_six_up_to_their_cost(self):
        tagged = {n: t("plan") for n in ("Wurmcoil Engine", "Sun Titan", "Craterhoof Behemoth")}
        m = run([(n, 1) for n in tagged], tagged, commander="Elesh Norn, Grand Cenobite")[0]["commander_mv_cap"]
        self.assertEqual(m.value, 2)

    def test_cost_limits_inside_categories(self):
        three, four = "Phyrexian Arena", "Wrath of God"
        m = run([(three, 1), (four, 1), ("Sol Ring", 1), ("Sun Titan", 1)],
                {three: t("ca_engine", "reset", "bucket:bodies", "targeted"),
                 four: t("ca_engine", "reset", "bucket:bodies", "targeted"),
                 "Sun Titan": t("reset"), "Sol Ring": t("targeted")}, module="aristocrats")[0]
        self.assertEqual((m["ca_cheap"].value, m["ca_big"].value), (1, 1))
        self.assertEqual((m["resets"].value, m["resets_cheap"].value), (3, 2))
        self.assertEqual((m["setup_cheap"].value, m["targeted_cheap"].value, m["share_0_2"].value), (50, 33, 25))

    def test_winning_cards_are_ways_to_close_but_not_always_for_the_team(self):
        m = run([("Sol Ring", 1), ("Skullclamp", 1)], {"Sol Ring": t("finisher"),
                                                       "Skullclamp": t("closer", "closer_team")})[0]
        self.assertEqual((m["closers"].value, m["closers_team"].value, m["finishers"].value), (2, 1, 1))

    def test_one_settled_job_does_not_keep_a_card_in_question(self):
        both = dict(t("targeted", sure="confirmed"), **t("closer", sure="uncertain"))
        m = run([(s, 1) for s in SPELLS[:10]], dict({s: t("targeted") for s in SPELLS[1:10]}, **{SPELLS[0]: both}))[0]
        self.assertEqual(m["targeted"].depends_on, [])

    def test_recursion_shares_protections_slots(self):
        # Primer B1 "Protection & recursion", B6 "recursion shares these slots". The cheap share is the shields' own.
        m = run([("Swiftfoot Boots", 1), ("Eternal Witness", 1), ("Sun Titan", 1), ("Sol Ring", 1)],
                {"Swiftfoot Boots": t("protection", "plan"), "Eternal Witness": t("recursion", "plan"),
                 "Sun Titan": t("ca_rebuild", "recursion", "plan"), "Sol Ring": t("ramp_early")})[0]
        self.assertEqual((m["protection"].value, m["recursion"].value, m["protection_cheap"].value), (3, 2, 100))
        self.assertEqual(m["protection"].label, "Protection and recursion")

    def test_two_mana_rocks(self):
        # A rock is an artifact that makes mana at two; a dork, land ramp and Sol Ring aren't.
        rock = lambda why: {"ramp_early": Tag("ramp_early", why, "rule")}
        tagged = {"Arcane Signet": rock("makes mana at 2 mana"), "Mind Stone": rock("makes mana at 2 mana"),
                  "Wayfarer's Bauble": rock("puts extra lands into play at 2 mana"),
                  "Sol Ring": rock("makes mana at 1 mana"), "Priest of Forgotten Gods": rock("makes mana at 2 mana")}
        cards = [(n, 1) for n in tagged]
        cheap = run(cards, tagged, commander="Tymna the Weaver")[0]["two_mana_rocks"]
        self.assertEqual((cheap.value, cheap.status, [n for n, _ in cheap.cards]), (2, "HIGH", ["Arcane Signet", "Mind Stone"]))
        self.assertEqual(run(cards, tagged)[0]["two_mana_rocks"].status, "ON")  # Teysa costs four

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
