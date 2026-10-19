"""pcb.web: what each card produces and consumes, the card-to-card edges, and the deck's web metrics. Offline."""
import unittest

from pcb import builder, web
from tests import helpers


def tags(name):
    return web.tags(helpers.cdb(), helpers.card(name))


class Tags(unittest.TestCase):
    def test_producers_and_consumers_read_from_the_card(self):
        cases = {
            "Viscera Seer": ({"creature_dies"}, {"creature_tokens"}),  # a sac outlet eats bodies, makes deaths
            "Blood Artist": ({"lifegain"}, {"creature_dies"}),
            "Goblin Instigator": ({"creature_tokens"}, {"etb"}),
            "Impact Tremors": (set(), {"creature_tokens"}),
            "Cultivate": ({"lands", "spells_cast"}, set()),
            "Lotus Cobra": ({"mana"}, {"lands"}),
            "Young Pyromancer": ({"creature_tokens"}, {"spells_cast"}),
            "Hardened Scales": (set(), {"plus_counters"}),
            "Ajani's Pridemate": ({"plus_counters"}, {"lifegain"}),
            "Soul Warden": ({"lifegain"}, {"creature_tokens"}),
            "Eternal Witness": (set(), {"graveyard", "etb"}),
            "Stitcher's Supplier": ({"graveyard"}, {"etb"}),
            "Ephemerate": ({"etb", "spells_cast"}, set()),
            "Mulldrifter": ({"cards_drawn"}, {"etb"}),
            "Sol Ring": ({"mana"}, set()),
            "Exsanguinate": ({"lifegain", "spells_cast"}, {"mana"}),
            "Bident of Thassa": ({"cards_drawn"}, {"combat"}),
            "Pawn of Ulamog": ({"creature_tokens"}, {"creature_dies"}),
            "Tireless Provisioner": ({"artifact_tokens"}, {"lands"}),
        }
        for name, (prod, cons) in cases.items():
            t = tags(name)
            self.assertLessEqual(prod, t["produces"], (name, "produces", t))
            self.assertLessEqual(cons, t["consumes"], (name, "consumes", t))

    def test_no_false_links_on_plain_cards(self):
        bolt = tags("Lightning Bolt")
        self.assertEqual(bolt["consumes"], frozenset())
        self.assertEqual(tags("Sol Ring")["consumes"], frozenset())

    def test_a_flyer_doesnt_feed_another_creatures_own_attack_trigger(self):
        rabble, selkie = tags("Goblin Rabblemaster"), tags("Cold-Eyed Selkie")  # "whenever this creature attacks"
        self.assertEqual(web.link(tags("Serra Angel"), rabble), {})
        self.assertEqual(web.link(selkie, tags("Bladegriff Prototype")), {})  # two such cards are no loop
        self.assertTrue(web.link(tags("Levitation"), rabble))  # a card that gives your creatures flying does
        self.assertTrue(web.link(tags("Serra Angel"), tags("Bident of Thassa")))  # any creature's damage: still

    def test_only_creature_deaths_count_as_deaths(self):
        for n in ("Harrow", "Evacuation", "Sunfall"):  # sacrifices a land; bounces; exiles
            self.assertNotIn("creature_dies", tags(n)["produces"], n)
        self.assertNotIn("creature_tokens", tags("Harrow")["consumes"])
        for n in ("Viscera Seer", "Wrath of God", "Bone Splinters"):
            self.assertIn("creature_dies", tags(n)["produces"], n)

    def test_a_cards_first_word_is_still_read(self):
        self.assertIn("artifact_tokens", tags("Treasure Vault")["produces"])
        self.assertIn("artifact_tokens", tags("Blood Fountain")["produces"])

    def test_graveyard_hate_is_anti_synergy_with_your_own_graveyard(self):
        self.assertIn("graveyard", tags("Rest in Peace")["hates"])


class Edges(unittest.TestCase):
    def test_a_feeds_b_when_a_makes_what_b_uses(self):
        self.assertIn("creature_dies", web.link(tags("Viscera Seer"), tags("Blood Artist")))
        self.assertEqual(web.link(tags("Blood Artist"), tags("Lightning Bolt")), {})

    def test_gain_grows_with_partners_and_diminishes_per_resource(self):
        seer, artist = tags("Viscera Seer"), tags("Blood Artist")
        one = web.gain(artist, [seer])
        three = web.gain(artist, [seer, tags("Carrion Feeder"), tags("Bone Splinters")])
        self.assertGreater(one, 0)
        self.assertGreater(three, one)
        self.assertLess(three, 3 * one)  # diminishing, so one package can't swallow the deck
        self.assertEqual(web.gain(tags("Lightning Bolt"), [seer]), 0)

    def test_a_loop_scores_more_than_a_one_way_link(self):
        pawn, seer = tags("Pawn of Ulamog"), tags("Viscera Seer")  # Seer makes deaths, Pawn makes bodies
        one_way = web.gain(tags("Blood Artist"), [seer])
        self.assertGreater(web.gain(pawn, [seer]), one_way)

    def test_anti_synergy_costs(self):
        self.assertLess(web.gain(tags("Rest in Peace"), [tags("Eternal Witness"), tags("Stitcher's Supplier")]), 0)


class Metrics(unittest.TestCase):
    def test_deck_metrics(self):
        r = helpers.precon("Anowon, the Ruin Thief")
        m = web.metrics(helpers.cdb(), r["deck"], r["info"])
        self.assertTrue(0 <= m["connected_share"] <= 1)
        self.assertTrue(0 <= m["hub_share"] <= 1)
        self.assertGreaterEqual(m["loops"], 0)
        self.assertGreater(m["edges"], 0)
        self.assertTrue(m["resources"])  # producers and consumers per resource, the deck's packages
        self.assertEqual(set(m["resources"][next(iter(m["resources"]))]), {"producers", "consumers"})


class Summary(unittest.TestCase):
    def test_the_deck_is_shown_next_to_wotcs_range(self):
        r = helpers.precon("Anowon, the Ruin Thief")
        s = web.summary(helpers.cdb(), r["deck"], r["info"])
        ref = web.reference()["metrics"]["connected_share"]
        self.assertEqual(s["range"], [ref["p25"], ref["p75"]])
        self.assertIn(s["flag"], ("low", "ok", "high"))
        self.assertIn("%d%%" % round(100 * s["connected_share"]), s["line"])
        self.assertIn("WotC precons", s["line"])
        self.assertTrue(all(p["label"] for p in s["packages"]))

    def test_each_package_is_compared_with_wotcs_ratio_for_its_own_resource(self):
        r = helpers.precon("Anowon, the Ruin Thief")
        s = web.summary(helpers.cdb(), r["deck"], r["info"])
        ratios = web.reference()["ratios"]
        for p in s["packages"]:
            self.assertEqual(p["ratio"], round(p["producers"] / p["consumers"], 2))
            ref = ratios.get(p["resource"])
            if ref and ref["n"] >= web.RATIO_MIN_PACKAGES:
                self.assertEqual(p["ratio_range"], [ref["p25"], ref["p75"]])
                self.assertIn(p["balance"], ("low", "ok", "high"))
            else:
                self.assertIsNone(p["balance"])
        self.assertTrue(s["balance_line"].startswith("Enablers per payoff"))


class Balance(unittest.TestCase):
    """Enablers (producers) per payoff (consumer) in a package, next to WotC's p25-p75 for that resource."""

    def test_wotc_measured_every_resource_with_enough_packages(self):
        ratios = web.reference()["ratios"]
        for r in ("creature_tokens", "combat", "mana", "graveyard", "team_combat"):
            self.assertGreaterEqual(ratios[r]["n"], web.RATIO_MIN_PACKAGES)
            self.assertLessEqual(ratios[r]["p25"], ratios[r]["median"])
            self.assertLessEqual(ratios[r]["median"], ratios[r]["p75"])

    def test_graveyard_and_combat_have_their_own_normal(self):
        g, c = web.balance("graveyard", 3, 9), web.balance("combat", 3, 9)
        self.assertEqual(g["flag"], "ok")   # WotC graveyard decks run more payoffs than enablers
        self.assertEqual(c["flag"], "low")  # a combat package with 3 enablers for 9 payoffs is short of enablers

    def test_too_few_payoffs_is_high(self):
        self.assertEqual(web.balance("creature_tokens", 12, 2)["flag"], "high")

    def test_a_resource_wotc_rarely_packages_gets_no_verdict(self):
        b = web.balance("etb", 2, 9)
        self.assertIsNone(b["flag"])
        self.assertIsNone(b["range"])
        self.assertEqual(b["ratio"], 0.22)

    def test_the_line_names_the_packages_outside_the_range(self):
        pk = [dict(resource="combat", label=web.RESOURCES["combat"], producers=3, consumers=9),
              dict(resource="graveyard", label=web.RESOURCES["graveyard"], producers=3, consumers=9)]
        for p in pk:
            b = web.balance(p["resource"], p["producers"], p["consumers"])
            p.update(ratio=b["ratio"], ratio_range=b["range"], balance=b["flag"])
        line = web.balance_line(pk)
        self.assertIn("attacks and combat damage 3 for 9 (WotC 2.5-5 per payoff)", line)
        self.assertIn("short of enablers", line)
        self.assertNotIn("graveyard 3 for 9", line)
        self.assertIn("1 of 2 inside WotC's range", line)
        self.assertNotIn("not compared", line)

    def test_the_line_names_packages_it_could_not_compare(self):
        pk = [dict(resource="etb", label=web.RESOURCES["etb"], producers=2, consumers=4),
              dict(resource="graveyard", label=web.RESOURCES["graveyard"], producers=3, consumers=9)]
        for p in pk:
            b = web.balance(p["resource"], p["producers"], p["consumers"])
            p.update(ratio=b["ratio"], ratio_range=b["range"], balance=b["flag"])
        self.assertIn("1 of 1 inside WotC's range; not compared (WotC built too few): enter-the-battlefield",
                      web.balance_line(pk))


class Building(unittest.TestCase):
    def setUp(self):
        r = helpers.precon("Anowon, the Ruin Thief")
        self.info, self.skel, self.pool = r["info"], r["skeleton"], r["pool"]

    def build(self, w):
        return builder.fill_deck(helpers.cdb(), helpers.model(), self.info, self.skel, self.pool, 2, web_weight=w)

    def test_the_default_is_the_backtested_weight(self):
        """Cold backtest 2026-10-19 (after the tag fixes): 0.03 has the best reprint recall (42.2%, holdout 45.6%) and
        lifts cold builds' median connected share 0.58 -> 0.64, inside WotC's 44-76%; heavier weights cost recall and
        over-connect."""
        self.assertEqual(builder.WEIGHTS["web"], 0.03)

    def test_no_weight_given_means_the_tuned_weight(self):
        default = builder.fill_deck(helpers.cdb(), helpers.model(), self.info, self.skel, self.pool, 2)
        self.assertEqual([e["name"] for e in default], [e["name"] for e in self.build(builder.WEIGHTS["web"])])

    def test_a_web_weight_makes_the_deck_more_connected(self):
        flat = web.metrics(helpers.cdb(), self.build(0.0), self.info)
        woven = web.metrics(helpers.cdb(), self.build(0.6), self.info)
        self.assertGreater(woven["connected_share"], flat["connected_share"])
        self.assertEqual(sum(e["qty"] for e in self.build(0.6)), sum(e["qty"] for e in self.build(0.0)))


if __name__ == "__main__":
    unittest.main()
