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


if __name__ == "__main__":
    unittest.main()
