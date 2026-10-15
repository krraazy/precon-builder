import unittest

from pcb import builder, engine
from tests import helpers


def read(name, theme=None):
    info = builder.analyze_commander(helpers.cdb(), name)
    builder.resolve_theme(helpers.cdb(), info, theme)
    return engine.read_engine(info)


def levers(card_name, eng):
    return {h["lever"]: h["reason"] for h in engine.card_levers(helpers.card(card_name), eng)}


class ReadEngine(unittest.TestCase):
    def test_anowon(self):
        eng = read("Anowon, the Ruin Thief")
        self.assertEqual((eng["subject"], eng["tribe"]), ("tribe", "Rogue"))
        self.assertIn("combat_damage", eng["triggers"])
        self.assertIn("damage", eng["scalers"])
        self.assertIn("mill", eng["outputs"])
        self.assertEqual(eng["summary"]["trigger"], "Rogues deal combat damage to a player")

    def test_hapatra_counters(self):
        eng = read("Hapatra, Vizier of Poisons")
        self.assertEqual(eng["subject"], "self")
        self.assertEqual(eng["counter"], "-1/-1")
        self.assertIn("tokens", eng["outputs"])

    def test_short_name_in_text_means_self(self):
        eng = read("Rhys the Exiled")  # "Whenever Rhys attacks, you gain 1 life for each Elf you control."
        self.assertEqual(eng["subject"], "self")
        self.assertEqual(eng["summary"]["trigger"], "Rhys the Exiled attacks")
        self.assertEqual(eng["summary"]["scaling"], "how many Elves you control")
        self.assertNotIn("enable", levers("Serra Angel", eng))  # evasion doesn't matter to an attack trigger

    def test_putting_counters_is_not_a_counter_trigger(self):
        eng = read("Edgar Markov")  # "Whenever Edgar attacks, put a +1/+1 counter on each Vampire you control."
        self.assertNotIn("counters", eng["triggers"])
        self.assertIn("plus_counters", eng["outputs"])

    def test_text_with_no_engine(self):
        info = builder.analyze_commander(helpers.cdb(), "Isamaru, Hound of Konda")  # vanilla 2/2
        eng = engine.read_engine(info)
        self.assertEqual((eng["triggers"], eng["scalers"], eng["outputs"]), ([], [], []))
        self.assertEqual(levers("Sol Ring", eng), {})


class CardLevers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.anowon = read("Anowon, the Ruin Thief")

    def test_blackblade_grows_and_is_cheap_on_a_legend(self):
        hits = levers("Blackblade Reforged", self.anowon)
        self.assertIn("grow", hits)
        self.assertIn("lands", hits["grow"])
        self.assertEqual(hits["legendary"], "Equips to Anowon (legendary) for just 3")

    def test_quietus_spike_is_a_second_clock(self):
        self.assertIn("second_axis", levers("Quietus Spike", self.anowon))

    def test_only_rogues_enable_anowon(self):
        self.assertIn("enable", levers("Changeling Outcast", self.anowon))   # changeling = a Rogue
        self.assertNotIn("enable", levers("Serra Angel", self.anowon))       # flies, but isn't a Rogue

    def test_graveyard_theft_cashes_in_mill(self):
        self.assertIn("cash_in", levers("Mnemonic Betrayal", self.anowon))
        self.assertIn("cash_in", levers("Diluvian Primordial", self.anowon))

    def test_lands_have_no_levers(self):
        self.assertEqual(engine.card_levers(helpers.card("Rogue's Passage"), self.anowon), [])


def text_info(name):
    """The parts of analyze_commander that needs_bodies reads, without an EDHREC fetch."""
    card = helpers.card(name)
    tribes = builder.text_tribes(helpers.cdb(), (card["oracle_text"] or "").replace(card["name"], ""))
    return {"card": card, "partner": None, "mechanics": ["tribal:" + t for t in tribes]}


class NeedsBodies(unittest.TestCase):
    def test_attack_enter_and_count_engines(self):
        cases = {"Adeline, Resplendent Cathar": ["attack", "count"],  # whenever you attack; number of creatures
                 "Old Gnawbone": ["attack"],                 # whenever a creature you control deals combat damage
                 "Anowon, the Ruin Thief": ["attack"],       # one or more Rogues you control deal combat damage
                 "Purphoros, God of the Forge": ["enters"],  # whenever another creature you control enters
                 "Krenko, Mob Boss": ["count"]}              # X is the number of Goblins you control
        for name, kinds in cases.items():
            self.assertEqual(engine.needs_bodies(text_info(name)), kinds, name)

    def test_engines_that_dont_grow_with_creatures(self):
        for name in ("Ygra, Eater of All", "Kenrith, the Returned King", "Kozilek, Butcher of Truth",
                     "Chatterfang, Squirrel General", "Isamaru, Hound of Konda",
                     "Aurelia, the Warleader"):  # her attack trigger is her own
            self.assertEqual(engine.needs_bodies(text_info(name)), [], name)

    def test_tribes_match_analyze_commander(self):
        self.assertEqual(text_info("Krenko, Mob Boss")["mechanics"], ["tribal:Goblin"])


class Trigger(unittest.TestCase):
    """What fires the commander's ability, read from its own text; cards that fire it count for its theme."""
    def trig(self, name):
        return engine.read_trigger(text_info(name))

    def test_subjects(self):
        cases = {"Anowon, the Ruin Thief": ("combat_damage", "rogue", "Rogue", ["mill"]),
                 "Krenko, Mob Boss": ("count", "goblin", "Goblin", ["token"]),
                 "Ygra, Eater of All": ("dies", "food", None, ["counter"]),
                 "Chatterfang, Squirrel General": ("created", "token", None, ["token"]),
                 "Brudiclad, Telchor Engineer": ("copies", "token", None, ["token"])}
        for name, want in cases.items():
            t = self.trig(name)
            self.assertEqual((t["kind"], t["subject"], t["tribe"], t["outputs"]), want, name)
        self.assertTrue(self.trig("Ygra, Eater of All")["also_creatures"])  # other creatures are Food
        self.assertIsNone(engine.read_trigger(text_info("Isamaru, Hound of Konda")))

    def fires(self, card, commander="Anowon, the Ruin Thief"):
        return engine.fires(helpers.card(card), self.trig(commander))[0]

    def test_rogues_and_changelings_fire_anowon(self):
        for n in ("Thieves' Guild Enforcer", "Changeling Outcast", "Rankle, Master of Pranks", "Oona, Queen of the Fae"):
            self.assertTrue(self.fires(n), n)
        for n in ("Knowledge Exploitation",  # a Kindred Rogue sorcery never deals combat damage
                  "Tribute to Horobi",  # the opponent creates the Rogue tokens
                  "Nameless Inversion",  # loses all creature types
                  "Lightning Bolt", "Beast Within", "Rogue's Passage"):
            self.assertFalse(self.fires(n), n)

    def test_other_subjects(self):
        self.assertTrue(self.fires("Goblin Instigator", "Krenko, Mob Boss"))
        self.assertTrue(self.fires("Beetleback Chief", "Krenko, Mob Boss"))
        self.assertFalse(self.fires("Llanowar Elves", "Krenko, Mob Boss"))
        self.assertTrue(self.fires("Gilded Goose", "Ygra, Eater of All"))  # makes Food
        self.assertTrue(self.fires("Llanowar Elves", "Ygra, Eater of All"))  # a creature is Food under Ygra
        self.assertTrue(self.fires("Academy Manufactor", "Chatterfang, Squirrel General"))
        self.assertTrue(self.fires("Hordeling Outburst", "Brudiclad, Telchor Engineer"))
        self.assertFalse(self.fires("Sol Ring", "Chatterfang, Squirrel General"))

    def test_whenever_you_attack_and_plural_tribes(self):
        cases = {"Varina, Lich Queen": ("attacks", "zombie", "Zombie"),  # whenever you attack with ... Zombies
                 "Adeline, Resplendent Cathar": ("count", "creature", None),
                 "Alela, Cunning Conqueror": ("combat_damage", "faerie", "Faerie"),  # Faeries, not "faery"
                 "Wilhelt, the Rotcleaver": ("dies", "zombie", "Zombie")}
        for name, want in cases.items():
            t = self.trig(name)
            self.assertEqual((t["kind"], t["subject"], t["tribe"]), want, name)
        self.assertTrue(self.fires("Gravecrawler", "Varina, Lich Queen"))
        self.assertTrue(self.fires("Faerie Mastermind", "Alela, Cunning Conqueror"))
        self.assertTrue(self.fires("Gravecrawler", "Wilhelt, the Rotcleaver"))
        self.assertTrue(self.fires("Llanowar Elves", "Adeline, Resplendent Cathar"))

    def test_a_plain_whenever_you_attack_is_any_creature(self):
        t = engine.read_trigger({"card": dict(helpers.card("Isamaru, Hound of Konda"),
                                              oracle_text="Whenever you attack, draw a card."), "partner": None,
                                 "mechanics": []})
        self.assertEqual((t["kind"], t["subject"]), ("attacks", "creature"))
        self.assertEqual(t["outputs"], ["draw"])

    def test_job_credit_needs_whole_words_and_a_specific_subject(self):
        trig = {"subject": "creature", "tribe": None, "outputs": ["counter", "draw"]}
        jobs = [{"id": "counterspells", "name": "Counterspells"}, {"id": "evasive_creatures", "name": "Evasive creatures"},
                {"id": "card_draw", "name": "Card draw"}, {"id": "counters_matter", "name": "+1/+1 counters"}]
        self.assertEqual(engine.trigger_jobs(jobs, trig), ["card_draw", "counters_matter"])

    def test_jobs_named_for_the_subject_or_the_payoff_get_the_credit(self):
        jobs = [{"id": "mill_payoffs", "name": "Mill payoffs"}, {"id": "rogue_bodies", "name": "Rogue bodies"},
                {"id": "evasion", "name": "Evasion"}]
        self.assertEqual(engine.trigger_jobs(jobs, self.trig("Anowon, the Ruin Thief")),
                         ["mill_payoffs", "rogue_bodies"])

    def test_summary_counts_the_deck(self):
        r = helpers.precon("Anowon, the Ruin Thief")
        s = engine.trigger_summary(r["info"], r["deck"])
        self.assertEqual(s["subject"], "rogue")
        self.assertGreaterEqual(s["count"], 20)
        self.assertTrue(all(c["why"] for c in s["cards"]))

    def test_credit_adds_the_jobs_to_cards_that_fire(self):
        jobs = [{"id": "mill_payoffs", "name": "Mill payoffs"}]
        entries = [{"name": n, "card": helpers.card(n), "jobs": []} for n in ("Changeling Outcast", "Lightning Bolt")]
        out = engine.credit_jobs(entries, jobs, self.trig("Anowon, the Ruin Thief"))
        self.assertEqual([e["jobs"] for e in out], [["mill_payoffs"], []])
        self.assertIn("changeling", out[0]["fires"])
        self.assertEqual(entries[0]["jobs"], [])  # the input isn't changed


if __name__ == "__main__":
    unittest.main()
