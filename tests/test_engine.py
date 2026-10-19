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

    def test_the_commanders_own_name_is_never_the_subject(self):
        """Short names, back faces and pronouns ("whenever it deals combat damage") are the commander itself."""
        for name in ("Omo, Queen of Vesuva", "Uro, Titan of Nature's Wrath", "Eddie Brock // Venom, Lethal Protector",
                     "Alrund, God of the Cosmos // Hakka, Whispering Raven", "Ivora, Insatiable Heir", "Human Torch",
                     "Keleth, Sunmane Familiar", "Tahngarth, First Mate"):  # your commander; an opponent's attack
            t = self.trig(name)
            self.assertTrue(t is None or t["subject"] not in ("omo", "uro", "venom", "hakka", "it", "he", "human",
                                                              "commander", "opponent"), (name, t))

    def test_attack_with_reads_past_counts_and_qualifiers(self):
        self.assertEqual(self.trig("Craig Boone, Novac Guard")["subject"], "creature")  # two or more creatures
        self.assertEqual(self.trig("Anim Pakal, Thousandth Moon")["subject"], "creature")  # non-Gnome creatures
        t = self.trig("Interceptor, Shadow's Hound")  # one or more legendary creatures
        self.assertEqual((t["subject"], t["qualifier"]), ("creature", "legendary"))
        self.assertTrue(self.fires("Rankle, Master of Pranks", "Interceptor, Shadow's Hound"))
        self.assertFalse(self.fires("Llanowar Elves", "Interceptor, Shadow's Hound"))
        self.assertIsNone(self.trig("W'Kabi, Shield of the Nation"))  # only "attack with your commander"

    def test_land_subjects_fire_on_lands_and_land_ramp(self):
        self.assertEqual(self.trig("Nissa, Worldsoul Speaker")["subject"], "land")
        self.assertTrue(self.fires("Cultivate", "Nissa, Worldsoul Speaker"))
        self.assertTrue(self.fires("Evolving Wilds", "Nissa, Worldsoul Speaker"))
        self.assertTrue(self.fires("Prismatic Vista", "Hazezon, Shaper of Sand") is False)
        self.assertTrue(self.fires("Ipnu Rivulet", "Hazezon, Shaper of Sand"))  # a Desert
        self.assertTrue(self.fires("Island", "Eluge, the Shoreless Sea"))

    def test_type_groups_and_unlisted_creature_types(self):
        t = self.trig("Olivia, Opulent Outlaw")
        self.assertEqual(t["subject"], "outlaw")
        self.assertTrue(self.fires("Thieves' Guild Enforcer", "Olivia, Opulent Outlaw"))  # a Rogue is an outlaw
        self.assertTrue(self.fires("Changeling Outcast", "Olivia, Opulent Outlaw"))
        self.assertEqual(self.trig("Hawkeye, Trick Shot")["subject"], "hero")  # Heroes, not "heroe"
        self.assertTrue(self.fires("Human Torch", "Hawkeye, Trick Shot"))
        self.assertTrue(self.fires("Changeling Outcast", "Hawkeye, Trick Shot"))
        self.assertTrue(self.fires("Orcish Bowmasters", "Sauron, the Dark Lord"))  # amass makes an Army

    def test_no_payoff_word_and_a_generic_subject_credits_no_job(self):
        jobs = [{"id": "counterspells", "name": "Counterspells"}, {"id": "banners", "name": "Banners"}]
        trig = self.trig("Adeline, Resplendent Cathar")  # "the number of creatures you control": no payoff word
        self.assertEqual(trig["outputs"], [])
        self.assertEqual(engine.trigger_jobs(jobs, trig), [])
        out = engine.credit_jobs([{"name": "Llanowar Elves", "card": helpers.card("Llanowar Elves"), "jobs": []}],
                                 jobs, trig)
        self.assertEqual(out[0]["jobs"], [])

    def test_triggers_on_creatures_that_hit_or_attack_you_are_not_yours(self):
        for name in ("Teysa, Envoy of Ghosts", "Thantis, the Warweaver", "Isperia, Supreme Judge"):
            self.assertIsNone(self.trig(name), name)

    def test_noncreature_permanents_of_the_type_count_where_the_trigger_counts(self):
        self.assertEqual(self.trig("Go-Shintai of Lost Wisdom")["subject"], "shrine")
        self.assertTrue(self.fires("Honden of Seeing Winds", "Go-Shintai of Lost Wisdom"))  # an enchantment Shrine
        self.assertFalse(self.fires("Knowledge Exploitation"))  # a Kindred Rogue sorcery still deals no damage

    def test_investigate_makes_no_creature(self):
        self.assertFalse(self.fires("Tamiyo's Journal", "Adeline, Resplendent Cathar"))
        self.assertTrue(self.fires("Tamiyo's Journal", "Teysa, Opulent Oligarch"))  # Clues are the subject there

    def test_partner_order_doesnt_change_the_trigger(self):
        a, r = helpers.card("Akiri, Line-Slinger"), helpers.card("Reyhan, Last of the Abzan")
        one = engine.read_trigger({"card": a, "partner": r, "mechanics": []})
        two = engine.read_trigger({"card": r, "partner": a, "mechanics": []})
        self.assertEqual((one["kind"], one["subject"]), (two["kind"], two["subject"]))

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

    def test_summary_gives_the_odds_of_one_in_the_opening_hand(self):
        r = helpers.precon("Anowon, the Ruin Thief")
        s = engine.trigger_summary(r["info"], r["deck"])
        self.assertEqual(s["opening"], engine.opening_odds(s["count"]))
        self.assertIn("%d%% to see one in your opening 7" % round(100 * s["opening"]), s["line"])
        self.assertNotIn("rarely shows up", s["line"])

    def test_opening_odds_follow_the_7x9_math(self):
        self.assertAlmostEqual(engine.opening_odds(7), 0.41, places=2)  # 7 copies in 99: about 41% in the first 7
        self.assertEqual(engine.opening_odds(0), 0.0)
        self.assertGreater(engine.opening_odds(30), 0.9)

    def test_fewer_than_seven_cards_says_the_theme_rarely_shows_up(self):
        self.assertIn("rarely shows up", engine.trigger_line("Whenever a land you control enters", 5))
        self.assertNotIn("rarely shows up", engine.trigger_line("Whenever a land you control enters", 7))

    def test_credit_adds_the_jobs_to_cards_that_fire(self):
        jobs = [{"id": "mill_payoffs", "name": "Mill payoffs"}]
        entries = [{"name": n, "card": helpers.card(n), "jobs": []} for n in ("Changeling Outcast", "Lightning Bolt")]
        out = engine.credit_jobs(entries, jobs, self.trig("Anowon, the Ruin Thief"))
        self.assertEqual([e["jobs"] for e in out], [["mill_payoffs"], []])
        self.assertIn("changeling", out[0]["fires"])
        self.assertEqual(entries[0]["jobs"], [])  # the input isn't changed


if __name__ == "__main__":
    unittest.main()
