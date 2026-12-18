"""pcb.forgeread: Forge's card scripts read into the simulator's Ability records. Every script here is synthetic,
written in Forge's format for the test; no Forge file is copied. Offline."""
import unittest
from unittest import mock

from pcb import forgeread, simcards
from pcb.simcards import FLYING, HASTE, MENACE, TRAMPLE
from tests import helpers

E = frozenset()


def cdb():
    return helpers.cdb()


class Parse(unittest.TestCase):
    SCRIPT = ("Name:Test Card\nManaCost:2 G\nTypes:Legendary Creature Elf Druid\nPT:2/3\nK:Flying\n"
              "T:Mode$ Phase | Phase$ Upkeep | ValidPlayer$ You | TriggerZones$ Battlefield | Execute$ TrigDraw | "
              "TriggerDescription$ At the beginning of your upkeep, draw a card.\n"
              "SVar:TrigDraw:DB$ Draw | Defined$ You | NumCards$ 1\n"
              "A:AB$ Mana | Cost$ T | Produced$ G | SpellDescription$ Add {G}.\n"
              "SVar:X:Count$Valid Elf.YouCtrl\n"
              "Oracle:Flying\nAt the beginning of your upkeep, draw a card.\n{T}: Add {G}.\n")

    def test_a_script_splits_into_roots_and_svars(self):
        s = forgeread.parse(self.SCRIPT)
        self.assertEqual((s.name, s.types, s.pt), ("Test Card", ["Legendary", "Creature", "Elf", "Druid"], "2/3"))
        self.assertEqual(s.keywords, ["Flying"])
        self.assertEqual([k for k, _ in s.roots], ["T", "A"])
        self.assertEqual(s.roots[0][1]["Mode"], "Phase")
        self.assertEqual(s.roots[0][1]["Execute"], "TrigDraw")
        self.assertEqual(s.roots[1][1]["AB"], "Mana")
        self.assertEqual(s.svars["TrigDraw"]["DB"], "Draw")
        self.assertEqual(s.svars["X"], "Count$Valid Elf.YouCtrl")

    def test_params_split_on_pipes(self):
        self.assertEqual(forgeread.params("AB$ Draw | Cost$ 2 T | NumCards$ 3"), {"AB": "Draw", "Cost": "2 T",
                                                                                  "NumCards": "3"})
        self.assertEqual(forgeread.params("Mode$ Continuous | Affected$ Creature.YouCtrl | AddPower$ 1")["Affected"],
                         "Creature.YouCtrl")


class Selectors(unittest.TestCase):
    def sel(self, text, keep=()):
        return forgeread.selector(cdb(), text, keep)

    def test_a_typed_selector(self):
        s = self.sel("Creature.Pirate+Other+YouCtrl")
        self.assertEqual((s.subject, s.whose, s.other, s.self_), (frozenset({"pirate"}), "mine", True, False))
        self.assertEqual(s.unmapped, ())

    def test_self_and_others_in_one_list(self):
        s = self.sel("Card.Self,Dinosaur.YouCtrl+Other")
        self.assertTrue(s.incl_self)
        self.assertEqual(s.subject, frozenset({"dinosaur"}))

    def test_alternatives_union_their_heads(self):
        s = self.sel("Mutant.YouCtrl,Ninja.YouCtrl,Turtle.YouCtrl")
        self.assertEqual(s.subject, frozenset({"mutant", "ninja", "turtle"}))
        self.assertEqual(s.whose, "mine")

    def test_an_unmappable_restriction_is_named(self):
        s = self.sel("Card.nonCreature+cmcGE3")
        self.assertEqual(s.subject, frozenset({"noncreature"}))
        self.assertEqual(s.unmapped, ("cmcGE3",))

    def test_attacking_is_ignorable(self):
        s = self.sel("Creature.attacking+YouCtrl+token")
        self.assertEqual(s.subject, frozenset({"token"}))
        self.assertEqual(s.ignorable, ("attacking",))
        self.assertEqual(s.unmapped, ())

    def test_card_words_groups_and_markers(self):
        self.assertEqual(self.sel("Card.Outlaw+YouCtrl").subject, frozenset({"assassin", "mercenary", "pirate",
                                                                             "rogue", "warlock"}))
        self.assertEqual(self.sel("Creature.YouCtrl+!token").subject, frozenset({simcards.NONTOKEN}))
        self.assertEqual(self.sel("Creature.OppCtrl").whose, "theirs")
        self.assertEqual(self.sel("Creature.Other").whose, "any")
        self.assertEqual(self.sel("Artifact.YouCtrl").subject, frozenset({"artifact"}))
        self.assertEqual(self.sel("Land").subject, frozenset({"land"}))
        self.assertEqual(self.sel("Creature", keep={"creature"}).subject, frozenset({"creature"}))
        self.assertEqual(self.sel("Creature.ChosenType+YouCtrl").subject, frozenset({simcards.CHOSEN}))
        self.assertEqual(self.sel("Card.EquippedBy").unmapped, ("EquippedBy",))
        self.assertTrue(self.sel("Card.Self").self_)


class Costs(unittest.TestCase):
    def cost(self, text, ci="RG"):
        return forgeread.cost(text, ci)

    def test_mana_tap_and_a_sacrifice(self):
        c = self.cost("2 T Sac<1/Creature.Other/another creature>")
        self.assertEqual((c["generic"], c["tap"], c["sac"], c["other"]), (2, True, False, False))
        self.assertEqual(c["sac_what"], (1, E))

    def test_pips_hybrid_and_x(self):
        c = self.cost("1 G G X")
        self.assertEqual((c["generic"], c["pips"], c["x"]), (1, {"G": 2}, True))
        self.assertEqual(self.cost("WB", "WU")["pips"], {"W": 1})
        self.assertEqual(self.cost("C")["pips"], {"C": 1})

    def test_the_new_parts(self):
        self.assertEqual(self.cost("T PayEnergy<3>")["energy"], 3)
        self.assertEqual(self.cost("PayLife<2>")["life"], 2)
        self.assertEqual(self.cost("1 Discard<1/Card>")["discard"], 1)
        self.assertEqual(self.cost("SubCounter<2/CHARGE>")["ctr"], (2, "charge"))
        self.assertEqual(self.cost("1 T Sac<1/Land>")["sac_what"], (1, frozenset({"land"})))
        self.assertEqual(self.cost("3 Sac<2/Treasure>")["sac_what"], (2, frozenset({"treasure"})))

    def test_loyalty_and_the_unpayable(self):
        self.assertEqual(self.cost("AddCounter<1/LOYALTY>")["loyalty"], 1)
        self.assertTrue(self.cost("SubCounter<3/LOYALTY>")["other"])
        self.assertTrue(self.cost("Sac<1/CARDNAME>")["sac"])
        self.assertTrue(self.cost("T ExileFromGrave<1/Creature>")["other"])
        self.assertTrue(self.cost("Discard<0/Hand>")["other"])
        self.assertTrue(self.cost("Q")["other"])
        self.assertFalse(self.cost("2 T")["other"])


class Amounts(unittest.TestCase):
    def amount(self, text, svars=None, x_ok=False):
        s = forgeread.Script("T", [], None, [], [], svars or {})
        return forgeread.amount(cdb(), s, text, x_ok)

    def test_numbers_and_x(self):
        self.assertEqual(self.amount("4"), (4, True))
        self.assertEqual(self.amount("+1"), (1, True))
        self.assertEqual(self.amount("X", {"X": "Count$xPaid"}, x_ok=True), ("x", True))
        self.assertEqual(self.amount("X", {"X": "Count$xPaid"}), (1, False))
        self.assertEqual(self.amount("X", {"X": "Number$3"}), (3, True))

    def test_counts_of_what_you_control(self):
        self.assertEqual(self.amount("X", {"X": "Count$Valid Goblin.YouCtrl"}), (("count", frozenset({"goblin"})), True))
        self.assertEqual(self.amount("Count$Valid Land.YouCtrl"), (("count", frozenset({"land"})), True))
        self.assertEqual(self.amount("Count$ValidHand Card.YouOwn"), (("count", frozenset({"hand"})), True))
        self.assertEqual(self.amount("PlayerCountOpponents$Amount"), (("count", frozenset({"opponent"})), True))
        self.assertEqual(self.amount("Count$Valid Creature.token+YouCtrl"), (("count", frozenset({"token"})), True))
        self.assertEqual(self.amount("Count$Valid Creature.attacking+equipped"), (1, False))  # not a count it has

    def test_damage_stats_and_counters(self):
        self.assertEqual(self.amount("X", {"X": "TriggerCount$DamageAmount"}), (("damage",), True))
        self.assertEqual(self.amount("Count$CardPower"), (("stat", "power", "self"), True))
        self.assertEqual(self.amount("TriggeredCard$CardToughness"), (("stat", "toughness", "it"), True))
        self.assertEqual(self.amount("Count$CardCounters.TIME"), (("ctr", "time"), True))
        self.assertEqual(self.amount("Count$CardCounters.P1P1"), (("ctr", "p1p1"), True))

    def test_the_rest_is_a_floor(self):
        self.assertEqual(self.amount("Sacrificed$CardPower"), (1, False))
        self.assertEqual(self.amount("X", {"X": "Count$Valid Creature.YouCtrl/Plus.1"}), (1, False))
        self.assertEqual(self.amount("Remembered$Amount"), (1, False))
        self.assertEqual(self.amount("X"), (1, False))  # an SVar the script lacks


class Conditions(unittest.TestCase):
    def cond(self, line, svars=None, prefix=""):
        s = forgeread.Script("T", [], None, [], [], svars or {})
        return forgeread.condition(cdb(), s, forgeread.params(line), prefix)

    def test_a_count_check(self):
        c, ok, text = self.cond("Mode$ Phase | CheckSVar$ X | SVarCompare$ GE6", {"X": "Count$Valid Human.YouCtrl"})
        self.assertEqual((c, ok), (("count", frozenset({"human"}), "GE", 6), True))

    def test_compare_defaults_to_ge1(self):
        c, ok, _ = self.cond("Mode$ Phase | CheckSVar$ X", {"X": "Count$Valid Elf.YouCtrl"})
        self.assertEqual((c, ok), (("count", frozenset({"elf"}), "GE", 1), True))

    def test_is_present(self):
        c, ok, _ = self.cond("Mode$ Phase | IsPresent$ Creature.Zombie+YouCtrl | PresentCompare$ GE3")
        self.assertEqual((c, ok), (("count", frozenset({"zombie"}), "GE", 3), True))

    def test_my_turn_and_cast_counts(self):
        self.assertEqual(self.cond("Mode$ Continuous | Condition$ PlayerTurn")[0], ("my_turn",))
        self.assertEqual(self.cond("Mode$ SpellCast | ActivatorThisTurnCast$ EQ2")[0], ("cast", E, "EQ", 2))
        c = self.cond("Mode$ Phase | CheckSVar$ X", {"X": "Count$ThisTurnCast_Card.nonCreature+YouCtrl"})
        self.assertEqual(c[0], ("cast", frozenset({"noncreature"}), "GE", 1))
        c = self.cond("Mode$ Phase | CheckSVar$ X", {"X": "Count$ThisTurnEntered_Battlefield_Creature.Human+StrictlyOther+YouCtrl"})
        self.assertEqual(c[0], ("entered", frozenset({"human"}), "GE", 1, "other"))  # StrictlyOther: not itself

    def test_the_condition_prefix_and_self_checks(self):
        c, ok, _ = self.cond("DB$ Draw | ConditionCheckSVar$ X | ConditionSVarCompare$ GE6",
                             {"X": "Count$Valid Human.YouCtrl"}, prefix="Condition")
        self.assertEqual((c, ok), (("count", frozenset({"human"}), "GE", 6), True))
        c, ok, _ = self.cond("DB$ Token | ConditionDefined$ Self | ConditionPresent$ Creature.powerGE7", prefix="Condition")
        self.assertEqual((c, ok), (("power", "GE", 7), True))
        c, ok, _ = self.cond("DB$ Draw | ConditionCheckSVar$ X | ConditionSVarCompare$ GE3",
                             {"X": "PlayerCountRegisteredOpponents$HighestLifeLostThisTurn"}, prefix="Condition")
        self.assertEqual((c, ok), (("opp_lost", "GE", 3), True))
        c, ok, _ = self.cond("Mode$ Attacks | CheckSVar$ Y | SVarCompare$ GE3", {"Y": "Count$LifeYouGainedThisTurn"})
        self.assertEqual((c, ok), (("gained", "GE", 3), True))
        c, ok, _ = self.cond("Mode$ Continuous | Affected$ Card.counters_GE2_CHARGE | AffectedDefined$ Self")
        self.assertEqual((c, ok), (("ctr", "charge", "GE", 2), True))
        c, ok, _ = self.cond("DB$ Draw | ConditionCheckSVar$ TriggeredSpellAbility$CardPower | ConditionSVarCompare$ GE4", prefix="Condition")
        self.assertEqual((c, ok), (("stat_it", "power", "GE", 4), True))

    def test_the_unevaluable(self):
        c, ok, text = self.cond("Mode$ Phase | Metalcraft$ True")
        self.assertEqual((c, ok, text), (None, False, "Metalcraft"))
        c, ok, text = self.cond("Mode$ Phase | CheckSVar$ X | SVarCompare$ GE1", {"X": "Count$ResolvedThisTurn"})
        self.assertEqual((c, ok), (None, False))
        self.assertIn("ResolvedThisTurn", text)
        self.assertEqual(self.cond("Mode$ Phase | Phase$ Upkeep"), (None, True, ""))


if __name__ == "__main__":
    unittest.main()


# ---------------------------------------------------------------------------------------------------- units
INFO = {"color_identity": "GW", "card": {"name": "Test Card"}, "partner": None}
CARD = {"name": "Test Card", "type_line": "Legendary Creature — Halfling Peasant", "oracle_text": ""}
FOOD = "Name:Food Token\nManaCost:no cost\nTypes:Artifact Food\nA:AB$ GainLife | Cost$ 2 T Sac<1/CARDNAME/this token> | LifeAmount$ 3\n"
SOLDIER = "Name:Soldier Token\nManaCost:no cost\nColors:red,white\nTypes:Creature Soldier\nPT:1/1\nK:Haste\n"
TOKENS = {"c_a_food_sac": FOOD, "rw_1_1_soldier_haste": SOLDIER, "c_a_treasure_sac": "Name:Treasure Token\nTypes:Artifact Treasure\n"}


def units(text, card=CARD, info=INFO):
    with mock.patch.object(forgeread, "token_script", lambda stem: TOKENS.get(stem)):
        return forgeread.translate(cdb(), card, "Name:Test Card\nManaCost:1 G W\nTypes:Legendary Creature Halfling\nPT:2/4\n" + text, info)


def one(text, **kw):
    us = units(text, **kw)
    assert len(us) == 1, us
    return us[0]


def ab(u, i=0):
    a = u.abilities[i]
    return a.when, a.subject, a.effect, a.amount, {k: v for k, v in a.extra.items() if k != "by"}


class Triggers(unittest.TestCase):
    def test_etb_mill_self(self):
        u = one("T:Mode$ ChangesZone | Origin$ Any | Destination$ Battlefield | ValidCard$ Card.Self | Execute$ TrigMill | "
                "TriggerDescription$ When CARDNAME enters, mill four cards.\nSVar:TrigMill:DB$ Mill | NumCards$ 4 | Defined$ You\n")
        self.assertEqual(ab(u), ("etb", E, "mill", 4, {"who": "self"}))
        self.assertTrue(u.complete)
        self.assertEqual(u.abilities[0].extra["by"], "forge")
        self.assertEqual(u.description, "when cardname enters, mill four cards.")

    def test_begin_combat_food(self):
        u = one("T:Mode$ Phase | Phase$ BeginCombat | ValidPlayer$ You | TriggerZones$ Battlefield | Execute$ TrigToken | "
                "TriggerDescription$ At the beginning of combat on your turn, create a Food token.\n"
                "SVar:TrigToken:DB$ Token | TokenScript$ c_a_food_sac\n")
        self.assertEqual(ab(u), ("begin_combat", E, "food", 1, {}))
        self.assertTrue(u.complete)

    def test_whenever_you_attack_loots(self):
        u = one("T:Mode$ AttackersDeclared | AttackingPlayer$ You | Execute$ TrigDraw | TriggerZones$ Battlefield | "
                "TriggerDescription$ Whenever you attack, draw a card, then discard a card.\n"
                "SVar:TrigDraw:DB$ Draw | SubAbility$ DBDiscard\nSVar:DBDiscard:DB$ Discard | Defined$ You | NumCards$ 1 | Mode$ TgtChoose\n")
        self.assertEqual(ab(u), ("attack", E, "draw", 1, {"batch": True, "min": 1, "whose": "mine", "other": False,
                                                           "discard": 1}))
        self.assertEqual(len(u.abilities), 1)

    def test_one_or_more_rogues_hit_mill_per_damage(self):
        u = one("T:Mode$ DamageDoneOnce | CombatDamage$ True | ValidSource$ Rogue.YouCtrl | ValidTarget$ Player | TriggerZones$ Battlefield | "
                "Execute$ TrigMill | TriggerDescription$ Whenever one or more Rogues you control deal combat damage to a player, that player mills a card for each 1 damage dealt to them.\n"
                "SVar:TrigMill:DB$ Mill | Defined$ TriggeredTarget | NumCards$ X\nSVar:X:TriggerCount$DamageAmount\n")
        self.assertEqual(ab(u), ("hit", frozenset({"rogue"}), "mill", ("damage",), {"batch": True, "min": 1,
                                                                                    "whose": "mine", "other": False,
                                                                                    "who": "one"}))

    def test_an_unmappable_restriction_is_a_condition_and_incomplete(self):
        u = one("T:Mode$ SpellCast | ValidCard$ Card.nonCreature+cmcGE3 | ValidActivatingPlayer$ You | TriggerZones$ Battlefield | "
                "Execute$ TrigDmg | TriggerDescription$ Whenever you cast a noncreature spell with mana value 3 or greater, CARDNAME deals 2 damage to each opponent.\n"
                "SVar:TrigDmg:DB$ DamageAll | ValidPlayers$ Opponent | NumDmg$ 2\n")
        w, s, e, n, ex = ab(u)
        self.assertEqual((w, s, e, n), ("cast", frozenset({"noncreature"}), "drain", 2))
        self.assertEqual((ex["who"], ex["cond"], ex["cond_text"]), ("each", True, "cmcGE3"))
        self.assertFalse(u.complete)

    def test_another_faerie_dies_draw_and_lose_life(self):
        u = one("T:Mode$ ChangesZone | ValidCard$ Faerie.Other+YouCtrl | Origin$ Battlefield | Destination$ Graveyard | Execute$ TrigDraw | "
                "TriggerZones$ Battlefield | TriggerDescription$ Whenever another Faerie you control dies, you draw a card and you lose 1 life.\n"
                "SVar:TrigDraw:DB$ Draw | Defined$ You | NumCards$ 1 | SubAbility$ DBLoseLife\nSVar:DBLoseLife:DB$ LoseLife | Defined$ You | LifeAmount$ 1\n")
        self.assertEqual(ab(u, 0), ("dies", frozenset({"faerie"}), "draw", 1, {"whose": "mine", "other": True}))
        self.assertEqual(ab(u, 1), ("dies", frozenset({"faerie"}), "lose", 1, {"whose": "mine", "other": True}))
        self.assertTrue(u.complete)

    def test_self_and_others_entering(self):
        u = one("T:Mode$ ChangesZone | Origin$ Any | Destination$ Battlefield | ValidCard$ Card.Self,Dinosaur.YouCtrl+Other | "
                "Execute$ TrigDraw | TriggerDescription$ Whenever CARDNAME or another Dinosaur you control enters, draw a card.\n"
                "SVar:TrigDraw:DB$ Draw\n")
        self.assertEqual(ab(u), ("enters", frozenset({"dinosaur"}), "draw", 1, {"whose": "mine", "other": True,
                                                                                "incl_self": True}))

    def test_a_trigger_with_a_cost(self):
        u = one("T:Mode$ Attacks | ValidCard$ Card.Self | Execute$ TrigDraw | TriggerDescription$ Whenever CARDNAME attacks, you may sacrifice a land. If you do, draw a card.\n"
                "SVar:TrigDraw:AB$ Draw | Cost$ Sac<1/Land>\n")
        w, s, e, n, ex = ab(u)
        self.assertEqual((w, e, n), ("self_attack", "draw", 1))
        self.assertEqual(ex["cost"]["sac_what"], (1, frozenset({"land"})))
        self.assertTrue(u.complete)

    def test_a_check_svar_becomes_an_if(self):
        u = one("T:Mode$ Phase | Phase$ BeginCombat | ValidPlayer$ You | CheckSVar$ HumanEntered | TriggerZones$ Battlefield | Execute$ TrigToken | "
                "TriggerDescription$ At the beginning of combat on your turn, if another Human entered the battlefield under your control this turn, create two Soldier tokens. Then if you control six or more Humans, draw a card.\n"
                "SVar:TrigToken:DB$ Token | TokenAmount$ 2 | TokenScript$ rw_1_1_soldier_haste | TokenOwner$ You | SubAbility$ DBDraw\n"
                "SVar:DBDraw:DB$ Draw | ConditionCheckSVar$ X | ConditionSVarCompare$ GE6\n"
                "SVar:X:Count$Valid Human.YouCtrl\nSVar:HumanEntered:Count$ThisTurnEntered_Battlefield_Creature.Human+StrictlyOther+YouCtrl\n")
        w, s, e, n, ex = ab(u, 0)
        self.assertEqual((w, e, n), ("begin_combat", "tokens", 2))
        self.assertEqual((ex["p"], ex["t"], ex["kw"], ex["types"]), (1, 1, HASTE, frozenset({"soldier"})))
        self.assertEqual(ex["if"], ("entered", frozenset({"human"}), "GE", 1, "other"))
        w, s, e, n, ex = ab(u, 1)
        self.assertEqual((e, n, ex["if"]), ("draw", 1, ("all", ("entered", frozenset({"human"}), "GE", 1, "other"),
                                                      ("count", frozenset({"human"}), "GE", 6))))
        self.assertTrue(u.complete)

    def test_once_each_turn_and_each_players_phase(self):
        u = one("T:Mode$ Sacrificed | ValidPlayer$ You | ValidCard$ Creature | TriggerZones$ Battlefield | Execute$ TrigDraw | ActivationLimit$ 1 | "
                "TriggerDescription$ Whenever you sacrifice a creature, draw a card. This ability triggers only once each turn.\nSVar:TrigDraw:DB$ Draw\n")
        self.assertEqual(ab(u), ("sac", frozenset({simcards.ONCE}), "draw", 1, {"whose": "mine", "other": False}))
        u = one("T:Mode$ Phase | Phase$ End of Turn | TriggerZones$ Battlefield | Execute$ TrigDraw | TriggerDescription$ At the beginning of each end step, draw a card.\nSVar:TrigDraw:DB$ Draw\n")
        self.assertEqual(ab(u), ("end", E, "draw", 1, {"each": True}))

    def test_the_unread_modes_and_zones(self):
        u = one("T:Mode$ TurnFaceUp | ValidCard$ Card.Self | Execute$ TrigToken | TriggerDescription$ When CARDNAME is turned face up, create a token.\nSVar:TrigToken:DB$ Token | TokenScript$ rw_1_1_soldier_haste\n")
        self.assertEqual((u.abilities, u.complete), ([], False))
        self.assertIn("TurnFaceUp", " ".join(u.notes))
        u = one("T:Mode$ AttackersDeclared | AttackingPlayer$ You | TriggerZones$ Command | Execute$ TrigDraw | TriggerDescription$ Eminence.\nSVar:TrigDraw:DB$ Draw\n")
        self.assertEqual((u.abilities, u.complete), ([], False))


class Effects(unittest.TestCase):
    def act(self, line, extra=""):
        return one("A:" + line + "\n" + extra)

    def test_a_tap_mana_ability(self):
        u = self.act("AB$ Mana | Cost$ T | Produced$ C | Amount$ 2 | SpellDescription$ Add {C}{C}.")
        w, s, e, n, ex = ab(u)
        self.assertEqual((w, e, n, ex["colors"], ex["cost"]["tap"]), ("act", "mana", 2, frozenset("C"), True))

    def test_a_sacrifice_cost_with_an_unknown_amount(self):
        u = self.act("AB$ GainLife | Cost$ 2 T Sac<1/Creature.Other/another creature> | Defined$ You | LifeAmount$ X | SpellDescription$ You gain X life.",
                     "SVar:X:Sacrificed$CardPower\n")
        w, s, e, n, ex = ab(u)
        self.assertEqual((w, e, n, ex["approx"], ex["cost"]["sac_what"]), ("act", "gain", 1, True, (1, E)))
        self.assertFalse(u.complete)

    def test_damage_by_target(self):
        u = self.act("SP$ DealDamage | ValidTgts$ Any | NumDmg$ 3 | SpellDescription$ CARDNAME deals 3 damage to any target.",
                     )
        self.assertEqual(ab(u), ("spell", E, "burn", 3, {"creature": True}))
        u = self.act("SP$ DealDamage | ValidTgts$ Creature | NumDmg$ 4 | SpellDescription$ CARDNAME deals 4 damage to target creature.")
        self.assertEqual(ab(u), ("spell", E, "removal", 1, {"dmg": 4}))
        u = self.act("SP$ DealDamage | Defined$ Player.Opponent | NumDmg$ 1 | SpellDescription$ CARDNAME deals 1 damage to each opponent.")
        self.assertEqual(ab(u), ("spell", E, "drain", 1, {"who": "each"}))

    def test_removal_wipes_and_their_sides(self):
        u = self.act("SP$ Destroy | ValidTgts$ Permanent | SpellDescription$ Destroy target permanent.")
        self.assertEqual(ab(u), ("spell", E, "removal", 1, {"dmg": None, "any": True}))
        u = self.act("SP$ ChangeZone | ValidTgts$ Creature | Origin$ Battlefield | Destination$ Hand | SpellDescription$ Return target creature to its owner's hand.")
        self.assertEqual(ab(u), ("spell", E, "removal", 1, {"dmg": None, "any": False, "bounce": True}))
        u = self.act("SP$ DestroyAll | ValidCards$ Creature.YouDontCtrl | SpellDescription$ Destroy all creatures you don't control.")
        self.assertEqual(ab(u), ("spell", E, "wipe", 1, {"one_sided": True, "dmg": None}))
        u = self.act("SP$ DestroyAll | ValidCards$ Artifact | SpellDescription$ Destroy all artifacts.")
        self.assertEqual((u.abilities, u.complete), ([], False))
        u = self.act("SP$ Sacrifice | Defined$ Player.Opponent | SacValid$ Creature | SpellDescription$ Each opponent sacrifices a creature.")
        self.assertEqual(ab(u), ("spell", E, "removal", 1, {"dmg": None, "edict": True}))

    def test_land_searches(self):
        u = self.act("SP$ ChangeZone | Origin$ Library | Destination$ Battlefield | ChangeType$ Land.Basic | Tapped$ True | ChangeNum$ 1 | SpellDescription$ Search your library for a basic land card, put it onto the battlefield tapped.")
        self.assertEqual(ab(u), ("spell", E, "land", 1, {"hand": 0}))
        u = self.act("SP$ ChangeZone | Origin$ Library | Destination$ Library | ChangeType$ Land.Basic | ChangeNum$ 2 | RememberChanged$ True | SubAbility$ DB1 | SpellDescription$ Search your library for up to two basic land cards, put one onto the battlefield tapped and the other into your hand.",
                     "SVar:DB1:DB$ ChangeZone | Origin$ Library | Destination$ Battlefield | ChangeType$ Land.IsRemembered | ChangeNum$ 1 | Tapped$ True | SubAbility$ DB2\n"
                     "SVar:DB2:DB$ ChangeZone | Origin$ Library | Destination$ Hand | ChangeType$ Land.IsRemembered | SubAbility$ DBCleanup\nSVar:DBCleanup:DB$ Cleanup | ClearRemembered$ True\n")
        self.assertEqual(ab(u), ("spell", E, "land", 1, {"hand": 1}))
        self.assertTrue(u.complete)
        u = self.act("SP$ ChangeZone | Origin$ Library | Destination$ Hand | ChangeType$ Creature | SpellDescription$ Search your library for a creature card.")
        self.assertEqual((u.abilities, u.complete), ([], False))

    def test_counters_pumps_and_who_gets_them(self):
        u = self.act("AB$ PutCounter | Cost$ 1 G | Defined$ Self | CounterType$ P1P1 | CounterNum$ 2 | SpellDescription$ Put two +1/+1 counters on CARDNAME.")
        self.assertEqual(ab(u)[2:], ("counters", 2, {"scope": "self", "kind": "p1p1", "cost": ab(u)[4]["cost"]}))
        u = self.act("AB$ PutCounter | Cost$ T | Defined$ You | CounterType$ ENERGY | CounterNum$ 2 | SpellDescription$ You get {E}{E}.")
        self.assertEqual(ab(u)[2:4], ("energy", 2))
        u = self.act("AB$ PutCounter | Cost$ T | Defined$ Self | CounterType$ CHARGE | CounterNum$ 1 | SpellDescription$ Put a charge counter on CARDNAME.")
        self.assertEqual(ab(u)[2:4] + (ab(u)[4]["kind"],), ("counters", 1, "charge"))
        u = self.act("SP$ PumpAll | ValidCards$ Zombie.YouCtrl | NumAtt$ +1 | NumDef$ +1 | KW$ Menace | SpellDescription$ Zombies you control get +1/+1 and gain menace until end of turn.")
        self.assertEqual(ab(u, 0), ("spell", E, "pump", 1, {"t": 1, "scope": frozenset({"zombie"}), "other": False}))
        self.assertEqual(ab(u, 1), ("spell", E, "grant", MENACE, {"scope": frozenset({"zombie"}), "eot": True, "other": False}))
        u = self.act("SP$ Pump | ValidTgts$ Creature | NumAtt$ -3 | NumDef$ -3 | IsCurse$ True | SpellDescription$ Target creature gets -3/-3 until end of turn.")
        self.assertEqual(ab(u), ("spell", E, "removal", 1, {"dmg": 3}))

    def test_tokens_and_their_kinds(self):
        u = self.act("AB$ Token | Cost$ T | TokenAmount$ X | TokenScript$ rw_1_1_soldier_haste | TokenOwner$ You | TokenTapped$ True | TokenAttacking$ True | SpellDescription$ Create X 1/1 Soldier tokens tapped and attacking.",
                     "SVar:X:Count$Valid Goblin.YouCtrl\n")
        w, s, e, n, ex = ab(u)
        self.assertEqual((e, n, ex["tapped"], ex["attacking"], ex["kw"]), ("tokens", ("count", frozenset({"goblin"})), True, True, HASTE))
        u = self.act("SP$ Token | TokenScript$ c_a_treasure_sac | TokenAmount$ 2 | SpellDescription$ Create two Treasure tokens.")
        self.assertEqual(ab(u)[2:4], ("treasure", 2))
        u = self.act("SP$ Token | TokenScript$ no_such_token | SpellDescription$ Create a Junk token.")
        self.assertEqual((u.abilities, u.complete), ([], False))
        u = self.act("SP$ Destroy | ValidTgts$ Permanent | SubAbility$ DBToken | SpellDescription$ Destroy target permanent. Its controller creates a token.",
                     "SVar:DBToken:DB$ Token | TokenScript$ rw_1_1_soldier_haste | TokenOwner$ TargetedController\n")
        self.assertEqual(ab(u, 1)[2:4] + (ab(u, 1)[4]["owner"],), ("tokens", 1, "target"))

    def test_noops_and_the_unread(self):
        u = self.act("SP$ Scry | ScryNum$ 2 | SubAbility$ DBDraw | SpellDescription$ Scry 2, then draw a card.", "SVar:DBDraw:DB$ Draw\n")
        self.assertEqual((u.noops, ab(u)[2], u.complete), (["scry 2"], "draw", True))
        u = self.act("SP$ WinsGame | Defined$ You | SpellDescription$ You win the game.")
        self.assertEqual((u.abilities, u.complete), ([], False))
        self.assertIn("WinsGame", " ".join(u.notes))
        u = self.act("SP$ Counter | TargetType$ Spell | ValidTgts$ Card.nonCreature | SpellDescription$ Counter target noncreature spell.")
        self.assertEqual(ab(u), ("spell", E, "counter", 1, {"only": "noncreature"}))

    def test_impulse_with_a_duration(self):
        u = self.act("AB$ Dig | Cost$ T | DigNum$ 1 | ChangeNum$ All | DestinationZone$ Exile | RememberChanged$ True | SubAbility$ DBEffect | SpellDescription$ Exile the top card of your library. Until your next end step, you may play it.",
                     "SVar:DBEffect:DB$ Effect | StaticAbilities$ STPlay | RememberObjects$ Remembered | Duration$ UntilYourNextEndStep | SubAbility$ DBCleanup | ForgetOnMoved$ Exile\n"
                     "SVar:STPlay:Mode$ Continuous | MayPlay$ True | Affected$ Card.IsRemembered | AffectedZone$ Exile\nSVar:DBCleanup:DB$ Cleanup | ClearRemembered$ True\n")
        w, s, e, n, ex = ab(u)
        self.assertEqual((w, e, n, ex["impulse"], ex["until"]), ("act", "draw", 1, True, "next_turn"))
        self.assertTrue(u.complete)
        u = self.act("SP$ Dig | DigNum$ 4 | ChangeNum$ 1 | SpellDescription$ Look at the top four cards of your library. Put one into your hand and the rest on the bottom.")
        self.assertEqual(ab(u), ("spell", E, "draw", 1, {"impulse": True}))

    def test_a_charm_is_modal(self):
        u = self.act("SP$ Charm | Choices$ DBDraw,DBDmg | CharmNum$ 1 | SpellDescription$ Choose one —",
                     "SVar:DBDraw:DB$ Draw | NumCards$ 2 | SpellDescription$ Draw two cards.\nSVar:DBDmg:DB$ DealDamage | ValidTgts$ Any | NumDmg$ 3 | SpellDescription$ CARDNAME deals 3 damage to any target.\n")
        self.assertEqual([a.effect for a in u.abilities], ["draw", "burn"])
        self.assertTrue(all(a.extra["modal"] == "one" for a in u.abilities))
        self.assertEqual([c.description for c in u.choices], ["draw two cards.", "cardname deals 3 damage to any target."])

    def test_a_planeswalker_minus_stays_unread(self):
        u = self.act("AB$ Draw | Cost$ SubCounter<3/LOYALTY> | Planeswalker$ True | NumCards$ 2 | SpellDescription$ Draw two cards.")
        self.assertEqual((u.abilities, u.complete), ([], False))
        u = self.act("AB$ Draw | Cost$ AddCounter<1/LOYALTY> | Planeswalker$ True | NumCards$ 1 | SpellDescription$ Draw a card.")
        self.assertEqual(ab(u)[4]["cost"]["loyalty"], 1)


class Statics(unittest.TestCase):
    def st(self, line, extra=""):
        return one("S:" + line + "\n" + extra)

    def test_an_anthem_and_a_grant(self):
        u = self.st("Mode$ Continuous | Affected$ Creature.Faerie+Other+YouCtrl | AddPower$ 1 | AddToughness$ 1 | Description$ Other Faerie creatures you control get +1/+1.")
        self.assertEqual(ab(u), ("static", E, "anthem", 1, {"t": 1, "scope": frozenset({"faerie"}), "other": True}))
        u = self.st("Mode$ Continuous | Affected$ Creature.Artifact+YouCtrl | AddKeyword$ Trample | Description$ Artifact creatures you control have trample.")
        self.assertEqual(ab(u), ("static", E, "grant", TRAMPLE, {"scope": frozenset({"artifact"}), "eot": False, "other": False}))
        u = self.st("Mode$ Continuous | Affected$ Creature.attacking+YouCtrl+token | AddKeyword$ Double Strike | Description$ Attacking tokens you control have double strike.")
        self.assertEqual(ab(u)[4]["ignored"], ("attacking",))
        self.assertTrue(u.complete)

    def test_self_statics_and_conditions(self):
        u = self.st("Mode$ Continuous | AffectedDefined$ Self | AddPower$ X | Description$ CARDNAME gets +X/+0.", "SVar:X:Count$Valid Creature.YouCtrl+Other\n")
        self.assertEqual(ab(u), ("static", E, "anthem", ("count", E), {"t": 0, "scope": "self", "other": False}))
        u = self.st("Mode$ Continuous | Affected$ Creature.YouCtrl | Condition$ PlayerTurn | AddPower$ 2 | Description$ During your turn, creatures you control get +2/+0.")
        self.assertEqual(ab(u)[4]["if"], ("my_turn",))

    def test_equipment_bonus(self):
        u = self.st("Mode$ Continuous | AffectedDefined$ Equipped | Affected$ Creature | AddPower$ 1 | AddToughness$ -1 | Description$ Equipped creature gets +1/-1.")
        self.assertEqual(ab(u), ("static", E, "equip_bonus", 0, {"p": 1, "t": -1, "kw": 0, "aura": False}))
        u = self.st("Mode$ Continuous | AffectedDefined$ Enchanted | Affected$ Creature | AddKeyword$ Flying & Haste | Description$ Enchanted creature has flying and haste.")
        self.assertEqual(ab(u)[4], {"p": 0, "t": 0, "kw": FLYING | HASTE, "aura": True})

    def test_cost_reducers(self):
        u = self.st("Mode$ ReduceCost | ValidCard$ Creature.Elf | Type$ Spell | Activator$ You | Amount$ 1 | Description$ Elf spells you cast cost {1} less to cast.")
        self.assertEqual(ab(u), ("static", frozenset({"elf"}), "reduce", 1, {}))
        u = self.st("Mode$ ReduceCost | ValidCard$ Food.YouCtrl | Type$ Ability | Amount$ 1 | AffectedZone$ Battlefield | Description$ Activated abilities of Foods you control cost {1} less to activate.")
        self.assertEqual(ab(u), ("static", frozenset({"food"}), "reduce", 1, {"kind": "ability"}))
        u = self.st("Mode$ ReduceCost | ValidCard$ Card.Self | Type$ Spell | Amount$ 2 | Description$ This spell costs {2} less.")
        self.assertEqual((u.abilities, u.noops, u.complete), ([], ["its own cost break"], True))

    def test_the_unread_statics(self):
        for line in ("Mode$ Continuous | Affected$ Card.Enchantment+YouOwn | AffectedZone$ Hand | AddKeyword$ Miracle:4 | Description$ x",
                     "Mode$ Continuous | Affected$ Artifact.YouCtrl | AddType$ Creature | Description$ x",
                     "Mode$ CantBlockBy | ValidAttacker$ Card.Self | ValidBlocker$ Creature.powerLE2 | Description$ x",
                     "Mode$ Panharmonicon | Description$ x"):
            u = self.st(line)
            self.assertEqual((u.abilities, u.complete), ([], False), line)
        u = self.st("Mode$ Continuous | Affected$ You | SetMaxHandSize$ Unlimited | Description$ You have no maximum hand size.")
        self.assertEqual((u.abilities, u.complete, u.noops), ([], True, ["no maximum hand size"]))
        u = self.st("Mode$ CantBlock | ValidCard$ Card.Self | Description$ CARDNAME can't block.")
        self.assertEqual(ab(u)[2:4], ("self_kw", simcards.CANT_BLOCK))


class Attach(unittest.TestCase):
    def test_a_description_attaches_to_one_line(self):
        us = units("T:Mode$ ChangesZone | Origin$ Any | Destination$ Battlefield | ValidCard$ Card.Self | Execute$ TrigT | TriggerDescription$ Whenever CARDNAME enters or attacks, create a Treasure token.\n"
                   "T:Mode$ Attacks | ValidCard$ Card.Self | Execute$ TrigT | Secondary$ True | TriggerDescription$ Whenever CARDNAME enters or attacks, create a Treasure token.\n"
                   "SVar:TrigT:DB$ Token | TokenScript$ c_a_treasure_sac\n")
        lines = ["flying", "whenever cardname enters or attacks, create a treasure token."]
        attached, unmatched = forgeread.attach(us, lines)
        self.assertEqual(list(attached), [1])
        self.assertEqual(sorted(a.when for u in attached[1] for a in u.abilities), ["etb", "self_attack"])
        self.assertEqual(unmatched, [])

    def test_containment_and_overlap(self):
        us = units("A:SP$ ChangeZone | ValidTgts$ Creature | Origin$ Battlefield | Destination$ Exile | SubAbility$ DBGain | SpellDescription$ Exile target creature.\n"
                   "SVar:DBGain:DB$ GainLife | Defined$ TargetedController | LifeAmount$ X | SpellDescription$ Its controller gains life equal to its power.\nSVar:X:Targeted$CardPower\n")
        attached, unmatched = forgeread.attach(us, ["exile target creature. its controller gains life equal to its power."])
        self.assertEqual(list(attached), [0])
        self.assertEqual(unmatched, [])
        self.assertEqual(us[0].noops, ["an opponent's life gain"])
        self.assertTrue(us[0].complete)

    def test_an_unmatched_unit(self):
        us = units("T:Mode$ Phase | Phase$ Upkeep | ValidPlayer$ You | Execute$ TrigDraw | TriggerDescription$ Something entirely different happens here now.\nSVar:TrigDraw:DB$ Draw\n")
        attached, unmatched = forgeread.attach(us, ["flying", "at the beginning of your upkeep, draw a card."])
        self.assertEqual((attached, len(unmatched)), ({}, 1))

    def test_a_charm_attaches_its_choices_to_the_bullets(self):
        us = units("A:SP$ Charm | Choices$ DBDraw,DBDmg | CharmNum$ 1 | SpellDescription$ Choose one —\n"
                   "SVar:DBDraw:DB$ Draw | NumCards$ 2 | SpellDescription$ Draw two cards.\nSVar:DBDmg:DB$ DealDamage | ValidTgts$ Any | NumDmg$ 3 | SpellDescription$ CARDNAME deals 3 damage to any target.\n")
        attached, unmatched = forgeread.attach(us, ["choose one —", "• draw two cards.", "• cardname deals 3 damage to any target."])
        self.assertEqual(sorted(attached), [0, 1, 2])
        self.assertEqual([a.effect for a in attached[1][0].abilities], ["draw"])
        self.assertEqual([a.effect for a in attached[2][0].abilities], ["burn"])
        self.assertEqual(attached[0][0].abilities, [])

    def test_normalize(self):
        self.assertEqual(forgeread.normalize("When CARDNAME enters, mill four cards. (Reminder.)"), "when cardname enters, mill four cards.")
        self.assertEqual(forgeread.normalize("Whenever NICKNAME attacks,  draw   a card."), "whenever cardname attacks, draw a card.")


class Review(unittest.TestCase):
    def test_words_are_a_stable_comparison_form(self):
        A = simcards.Ability
        a = A("hit", frozenset({"rogue"}), "mill", ("damage",), {"who": "one", "batch": True, "by": "forge"})
        b = A("hit", frozenset({"rogue"}), "mill", ("damage",), {"who": "one", "batch": True})
        self.assertEqual(forgeread.words(a), forgeread.words(b))
        self.assertEqual(forgeread.words(a), "hit mill damage who=one of rogue")
        self.assertEqual(forgeread.words(A("act", E, "tokens", ("count", frozenset({"goblin"})), {"p": 1, "t": 1})),
                         "act tokens count:goblin p=1 t=1")
        self.assertFalse(forgeread.differ([a], [b]))
        self.assertTrue(forgeread.differ([a], [A("cast", E, "draw", 1, {"who": "opponent"})]))
        self.assertTrue(forgeread.differ([A("cast", E, "draw", 1, {"who": "opponent"})], [A("cast", E, "draw", 1, {})]))

    def test_review_writes_one_json_line_and_dedupes(self):
        import json, os, tempfile
        A = simcards.Ability
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "sub", "reader_review.jsonl")
            with mock.patch.object(forgeread, "REVIEW_PATH", path):
                forgeread._REVIEWED.clear()
                forgeread.review({"name": "Card"}, "a line", [A("cast", E, "draw", 1, {"who": "opponent"})], [A("cast", E, "draw", 1, {})], "disagree")
                forgeread.review({"name": "Card"}, "a line", [A("cast", E, "draw", 1, {"who": "opponent"})], [A("cast", E, "draw", 1, {})], "disagree")
                forgeread.review({"name": "Card"}, "other", [A("etb", E, "mill", 4, {"who": "self"})], None, "unmatched")
                with open(path) as f:
                    rows = [json.loads(ln) for ln in f]
            forgeread._REVIEWED.clear()
        self.assertEqual(len(rows), 2)
        self.assertEqual((rows[0]["card"], rows[0]["line"], rows[0]["kept"], rows[0]["kind"]), ("Card", "a line", "forge", "disagree"))
        self.assertEqual(rows[0]["forge"], ["cast draw 1 who=opponent"])
        self.assertEqual(rows[0]["regex"], ["cast draw 1"])
        self.assertEqual((rows[1]["kind"], rows[1]["regex"]), ("unmatched", None))


class AttachCosts(unittest.TestCase):
    def test_an_activation_matches_the_text_after_its_cost(self):
        us = units("A:AB$ Draw | Cost$ 1 T Sac<1/CARDNAME> | NumCards$ 1 | SpellDescription$ Draw a card.\n")
        attached, unmatched = forgeread.attach(us, ["{t}: add {c}.", "{1}, {t}, sacrifice cardname: draw a card."])
        self.assertEqual((list(attached), unmatched), ([1], []))

    def test_an_empty_or_unread_unit_is_dropped_quietly(self):
        us = units("A:SP$ Charm | Choices$ DBA,DBB | CharmNum$ 1\nSVar:DBA:DB$ Draw | SpellDescription$ Draw a card.\nSVar:DBB:DB$ Mill | NumCards$ 2 | SpellDescription$ Mill two cards.\n"
                   "T:Mode$ TurnFaceUp | ValidCard$ Card.Self | Execute$ TrigDraw | TriggerDescription$ When CARDNAME is turned face up, something.\nSVar:TrigDraw:DB$ Draw\n")
        attached, unmatched = forgeread.attach(us, ["choose one —", "• draw a card.", "• mill two cards."])
        self.assertEqual(sorted(attached), [0, 1, 2])
        self.assertEqual(unmatched, [])


class GraveyardMappings(unittest.TestCase):
    """FORGE_VERSION 2 (slice 2, spec table 5): the graveyard lines."""

    def test_put_into_your_graveyard_from_anywhere(self):
        u = one("T:Mode$ ChangesZone | Origin$ Any | Destination$ Graveyard | ValidCard$ Desert.!token+YouOwn | TriggerZones$ Battlefield | Execute$ TrigToken | TriggerDescription$ Whenever a Desert card is put into your graveyard from anywhere, create a token.\n"
                "SVar:TrigToken:DB$ Token | TokenScript$ rw_1_1_soldier_haste\n")
        w, s, e, n, ex = ab(u)
        self.assertEqual((w, s, e, ex["from"], ex["whose"]), ("to_grave", frozenset({"desert", simcards.NONTOKEN}), "tokens", "any", "mine"))

    def test_from_anywhere_other_than_the_battlefield_any_graveyard(self):
        u = one("T:Mode$ ChangesZone | Origin$ Hand,Graveyard,Exile,Stack,Library,Command | Destination$ Graveyard | ValidCard$ Creature.Other | TriggerZones$ Battlefield | Execute$ TrigDmg | TriggerDescription$ Whenever a creature card is put into a graveyard from anywhere other than the battlefield, CARDNAME deals 1 damage to each opponent.\n"
                "SVar:TrigDmg:DB$ DealDamage | Defined$ Player.Opponent | NumDmg$ 1\n")
        w, s, e, n, ex = ab(u)
        self.assertEqual((w, s, e, ex["from"], ex["whose"]), ("to_grave", frozenset({"creature"}), "drain", "not_battlefield", "any"))

    def test_cards_leave_your_graveyard(self):
        u = one("T:Mode$ ChangesZoneAll | ValidCards$ Card.YouOwn | Origin$ Graveyard | Destination$ Any | TriggerZones$ Battlefield | Execute$ TrigToken | TriggerDescription$ Whenever one or more cards leave your graveyard, create a token.\n"
                "SVar:TrigToken:DB$ Token | TokenScript$ rw_1_1_soldier_haste\n")
        self.assertEqual(ab(u)[0:3] + (ab(u)[4].get("batch"),), ("leaves_grave", E, "tokens", True))

    def test_returns_to_the_battlefield_and_to_hand(self):
        u = one("T:Mode$ Phase | Phase$ BeginCombat | ValidPlayer$ You | TriggerZones$ Battlefield | Execute$ TrigReturn | TriggerDescription$ At the beginning of combat on your turn, you may return target Pirate creature card from your graveyard to the battlefield. It gains haste until end of turn.\n"
                "SVar:TrigReturn:DB$ ChangeZone | Origin$ Graveyard | Destination$ Battlefield | ValidTgts$ Pirate.YouOwn | Optional$ True | SubAbility$ DBPump | RememberChanged$ True\n"
                "SVar:DBPump:DB$ Pump | KW$ Haste | Defined$ Remembered\n")
        self.assertEqual(ab(u, 0), ("begin_combat", E, "return", 1, {"what": frozenset({"pirate"}), "to": "battlefield", "tapped": False, "any_grave": False}))
        self.assertEqual(ab(u, 1), ("begin_combat", E, "grant", HASTE, {"scope": "returned", "eot": True, "other": False}))
        self.assertTrue(u.complete)
        u = one("T:Mode$ Attacks | ValidCard$ Card.Self | Execute$ TrigMill | TriggerDescription$ Whenever CARDNAME attacks, mill three cards. Then you may return a land card from your graveyard to the battlefield tapped.\n"
                "SVar:TrigMill:DB$ Mill | Defined$ You | NumCards$ 3 | SubAbility$ DBReturn\n"
                "SVar:DBReturn:DB$ ChangeZone | ChangeType$ Land.YouOwn | Origin$ Graveyard | Destination$ Battlefield | Hidden$ True | ChangeNum$ 1 | Tapped$ True\n")
        self.assertEqual(ab(u, 1), ("self_attack", E, "return", 1, {"what": frozenset({"land"}), "to": "battlefield", "tapped": True, "any_grave": False}))
        u = one("T:Mode$ ChangesZone | Origin$ Any | Destination$ Battlefield | ValidCard$ Card.Self | Execute$ TrigMill | TriggerDescription$ When CARDNAME enters, mill five cards, then return an Aura or Equipment card from your graveyard to your hand.\n"
                "SVar:TrigMill:DB$ Mill | NumCards$ 5 | Defined$ You | SubAbility$ DBChangeZone\n"
                "SVar:DBChangeZone:DB$ ChangeZone | Origin$ Graveyard | Destination$ Hand | Mandatory$ True | ChangeType$ Aura.YouOwn,Equipment.YouOwn | Hidden$ True\n")
        self.assertEqual(ab(u, 1), ("etb", E, "return", 1, {"what": frozenset({"aura", "equipment"}), "to": "hand", "tapped": False, "any_grave": False}))

    def test_power_caps_any_graveyard_and_exile(self):
        u = one("A:SP$ ChangeZone | Origin$ Graveyard | Destination$ Battlefield | ValidTgts$ Creature | SpellDescription$ Return target creature card from a graveyard to the battlefield.\n")
        self.assertEqual(ab(u)[4]["any_grave"], True)
        u = one("A:SP$ ChangeZone | Origin$ Graveyard | Destination$ Battlefield | ValidTgts$ Creature.YouOwn+powerLE3 | Tapped$ True | SpellDescription$ Return target creature card with power 3 or less from your graveyard to the battlefield tapped.\n")
        self.assertEqual((ab(u)[4]["max_power"], ab(u)[4]["tapped"], u.complete), (3, True, True))
        u = one("A:SP$ ChangeZone | Origin$ Graveyard | Destination$ Exile | ValidTgts$ Card | SpellDescription$ Exile target card from a graveyard.\n")
        self.assertEqual((u.abilities, u.noops, u.complete), ([], ["graveyard exile"], True))

    def test_graveyard_counts_threshold_and_delirium(self):
        u = one("T:Mode$ Phase | Phase$ End of Turn | ValidPlayer$ You | TriggerZones$ Battlefield | Execute$ TrigDrain | TriggerDescription$ At the beginning of your end step, each opponent loses X life, where X is the number of creature cards in your graveyard.\n"
                "SVar:TrigDrain:DB$ LoseLife | Defined$ Player.Opponent | LifeAmount$ X\nSVar:X:Count$ValidGraveyard Creature.YouOwn\n")
        self.assertEqual(ab(u)[3], ("grave", frozenset({"creature"})))
        u = one("T:Mode$ Phase | Phase$ Upkeep | ValidPlayer$ You | Threshold$ True | TriggerZones$ Battlefield | Execute$ TrigDraw | TriggerDescription$ Threshold — At the beginning of your upkeep, if seven or more cards are in your graveyard, draw a card.\nSVar:TrigDraw:DB$ Draw\n")
        self.assertEqual((ab(u)[4]["if"], u.complete), (("grave", E, "GE", 7), True))
        u = one("T:Mode$ Phase | Phase$ End of Turn | ValidPlayer$ You | Delirium$ True | TriggerZones$ Battlefield | Execute$ TrigDraw | TriggerDescription$ Delirium — At the beginning of your end step, if there are four or more card types among cards in your graveyard, draw a card.\nSVar:TrigDraw:DB$ Draw\n")
        self.assertEqual((ab(u)[4]["if"], u.complete), (("grave_types", "GE", 4), True))
        self.assertEqual(forgeread.FORGE_VERSION, 3)


class PilotFixes(unittest.TestCase):
    """FORGE_VERSION 3: two translator gaps the cheat-sheet pilot's disagreements showed (spec s.7)."""

    def test_investigate_that_many_times_reads_num(self):
        u = one("T:Mode$ DamageDone | ValidSource$ Card.Self | ValidTarget$ Player | Execute$ TrigInvestigate | CombatDamage$ True | "
                "TriggerDescription$ Whenever NICKNAME deals combat damage to a player, investigate that many times.\n"
                "SVar:TrigInvestigate:DB$ Investigate | Num$ X | Defined$ You\nSVar:X:TriggerCount$DamageAmount\n")
        w, s, e, n, ex = ab(u)
        self.assertEqual((w, e, n, ex.get("clue")), ("self_hit", "draw", ("damage",), True))
        self.assertTrue(u.complete)

    def test_you_and_target_opponent_each_draw(self):
        u = one("A:SP$ Draw | NumCards$ 3 | ValidTgts$ Opponent | Defined$ TargetedAndYou | SpellDescription$ You and target opponent each draw three cards.\n")
        got = sorted(((a.effect, a.amount, a.extra.get("who") or "") for a in u.abilities))
        self.assertEqual(got, [("draw", 3, ""), ("draw", 3, "opponent")])
        u = one("A:SP$ Draw | NumCards$ 2 | Defined$ You & Opponent | SpellDescription$ You and each opponent draw two cards.\n")
        self.assertEqual(sorted(a.extra.get("who") or "" for a in u.abilities), ["", "opponent"])
