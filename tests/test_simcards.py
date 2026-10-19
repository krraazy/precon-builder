"""pcb.simcards: the card compiler the playtest simulator reads (mana, bodies, abilities with timing and amounts),
and data/playtest.json's hypotheses. Offline: the Anowon precon's EDHREC pages are cached."""
import json
import os
import tempfile
import unittest
from unittest import mock

from pcb import simcards
from tests import helpers

ANOWON_INFO = helpers.precon_state()["info"]


def sim(name, info=None):
    return simcards.compile_card(helpers.cdb(), helpers.card(name), info or ANOWON_INFO)


def info_for(*names, tribe=None):
    cards = [helpers.card(n) for n in names]
    ci = "".join(c for c in "WUBRG" if any(c in (x["color_identity"] or "") for x in cards))
    return {"card": cards[0], "partner": cards[1] if len(cards) > 1 else None, "names": [c["name"] for c in cards],
            "color_identity": ci, "mechanics": [], "tribe": tribe}


def effects(s, effect):
    return [a for a in s.abilities if a.effect == effect]


class Lands(unittest.TestCase):
    def test_a_builder_basic_stub_makes_its_color(self):
        s = simcards.compile_card(helpers.cdb(), {"name": "Island", "type_line": "Basic Land", "cmc": 0,
                                                  "game_changer": 0}, ANOWON_INFO)
        self.assertTrue(s.land); self.assertEqual(s.land_colors, frozenset("U")); self.assertFalse(s.etapped)

    def test_tapped_dual_and_identity_lands(self):
        self.assertTrue(sim("Dimir Guildgate").etapped)
        self.assertEqual(sim("Command Tower").land_colors, frozenset("UB"))
        self.assertTrue(sim("Evolving Wilds").fetch)

    def test_a_spell_land_mdfc_has_a_land_face(self):
        s = sim("Glasspool Mimic // Glasspool Shore")
        self.assertTrue(s.mdfc_land and s.creature and not s.land)

    def test_the_land_face_makes_mana_and_counts_for_the_opening_hand(self):
        s = sim("Glasspool Mimic // Glasspool Shore")
        self.assertTrue(s.mdfc_land.land and s.mdfc_land.etapped)
        self.assertEqual(s.mdfc_land.land_colors, frozenset("U"))
        self.assertTrue(simcards.land_like(s))
        self.assertFalse(simcards.land_like(sim("Sol Ring")))

    def test_conditional_tapped_lands_use_either_rule(self):
        self.assertTrue(sim("Choked Estuary").etapped)      # roles.land_kind says tapped, tune.always_tapped doesn't
        self.assertFalse(sim("Drowned Catacomb").etapped)   # enters tapped unless...: usually untapped

    def test_colors_outside_the_identity_are_dropped(self):
        krenko = info_for("Krenko, Mob Boss", tribe="Goblin")
        self.assertEqual(sim("Command Tower", krenko).land_colors, frozenset("R"))
        self.assertEqual(sim("Dimir Guildgate", krenko).land_colors, frozenset())


class Mana(unittest.TestCase):
    def test_amounts_not_just_colors(self):
        self.assertEqual([a.amount for a in sim("Sol Ring").abilities if a.effect == "mana"], [2])
        self.assertTrue(any(a.effect == "mana" for a in sim("Arcane Signet").abilities))

    def test_a_cost_reducer_never_makes_mana(self):
        horn = sim("Herald's Horn")
        self.assertFalse(any(a.effect == "mana" for a in horn.abilities))
        self.assertTrue(any(a.effect == "reduce" and a.amount == 1 for a in horn.abilities))

    def test_one_tap_one_mana_ability(self):
        (talisman,) = effects(sim("Talisman of Dominance"), "mana")  # two {T} lines are one choice a turn
        self.assertEqual((talisman.amount, talisman.extra["colors"]), (1, frozenset("CUB")))
        self.assertEqual(effects(sim("Arcane Signet"), "mana")[0].extra["colors"], frozenset("UB"))

    def test_a_filter_nets_its_activation_cost(self):
        (signet,) = effects(sim("Dimir Signet"), "mana")
        self.assertEqual(signet.amount, 1)

    def test_a_role_tag_alone_never_makes_mana(self):
        self.assertFalse(effects(sim("Treasure Nabber"), "mana"))  # tagged ramp; its text adds no mana


class Bodies(unittest.TestCase):
    def test_power_toughness_and_keywords(self):
        s = sim("Serra Angel")
        self.assertEqual((s.power, s.tough), (4, 4))
        self.assertTrue(s.kw & simcards.FLYING and s.kw & simcards.VIGILANCE)

    def test_star_power_is_estimated_and_flagged(self):
        s = sim("Nighthawk Scavenger")
        self.assertTrue(s.pt_est and s.power >= 1)

    def test_tokens_are_vanilla(self):
        rabble = sim("Goblin Rabblemaster")
        tok = next(a for a in rabble.abilities if a.effect == "tokens")
        self.assertEqual((tok.when, tok.amount), ("begin_combat", 1))
        self.assertEqual(tok.extra["p"], 1); self.assertTrue(tok.extra["kw"] & simcards.HASTE)
        self.assertNotIn("abilities", tok.extra)

    def test_keywords_come_from_a_whitelist_and_the_text(self):
        self.assertEqual(sim("Mulldrifter").kw, simcards.FLYING)  # Scryfall lists Evoke too
        outcast = sim("Changeling Outcast")
        self.assertTrue(outcast.kw & simcards.UNBLOCKABLE and outcast.kw & simcards.CANT_BLOCK)
        self.assertIn(simcards.EVERY_TYPE, outcast.types)
        self.assertTrue(sim("Looter il-Kor").kw & simcards.UNBLOCKABLE)  # shadow
        self.assertTrue(sim("Ichor Rats").kw & simcards.INFECT)
        self.assertEqual(sim("Serra Angel").types, frozenset({"angel"}))
        self.assertEqual(sim("Giant Solifuge").kw, simcards.TRAMPLE | simcards.HASTE | simcards.HEXPROOF)  # shroud

    def test_a_keyword_only_named_elsewhere_isnt_the_cards_own(self):
        self.assertFalse(sim("Celebr-8000").kw & simcards.FLYING)  # Scryfall lists Flying: a die roll grants it


class Effects(unittest.TestCase):
    def test_amounts_and_timing(self):
        artist = sim("Blood Artist")
        self.assertTrue(any(a.when == "dies" and a.effect == "drain" and a.amount == 1 for a in artist.abilities))
        self.assertTrue(any(a.when == "etb" and a.effect == "draw" and a.amount == 2 for a in sim("Mulldrifter").abilities))
        self.assertTrue(any(a.effect == "land" for a in sim("Cultivate").abilities))
        self.assertTrue(any(a.when == "enters" and a.effect == "drain" for a in sim("Impact Tremors").abilities))

    def test_the_commander_compiles_its_own_engine(self):
        anowon = simcards.compile_card(helpers.cdb(), ANOWON_INFO["card"], ANOWON_INFO)
        self.assertTrue(any(a.effect == "anthem" for a in anowon.abilities))
        self.assertTrue(any(a.effect == "mill" and a.amount == ("damage",) for a in anowon.abilities))
        krenko = helpers.card("Krenko, Mob Boss")
        k = simcards.compile_card(helpers.cdb(), krenko, {"card": krenko, "partner": None, "names": [krenko["name"]],
                                                          "color_identity": "R", "mechanics": [], "tribe": "Goblin"})
        self.assertTrue(any(a.when == "act" and a.effect == "tokens" and a.amount == ("count", frozenset({"goblin"}))
                            for a in k.abilities))

    def test_who_a_drain_hits(self):
        self.assertEqual(effects(sim("Blood Artist"), "drain")[0].extra["who"], "one")      # target player
        self.assertEqual(effects(sim("Zulaport Cutthroat"), "drain")[0].extra["who"], "each")
        self.assertTrue(effects(sim("Zulaport Cutthroat"), "gain"))

    def test_tokens_anthems_and_equipment(self):
        (out,) = effects(sim("Hordeling Outburst"), "tokens")
        self.assertEqual((out.when, out.amount, out.extra["p"], out.extra["types"]), ("spell", 3, 1,
                                                                                     frozenset({"goblin"})))
        (anthem,) = effects(sim("Glorious Anthem"), "anthem")
        self.assertEqual((anthem.when, anthem.amount, anthem.extra["t"], anthem.extra["scope"]),
                         ("static", 1, 1, frozenset()))
        (boots,) = effects(sim("Swiftfoot Boots"), "equip")
        self.assertEqual(boots.amount, 1)
        self.assertEqual(boots.extra["kw"], simcards.HEXPROOF | simcards.HASTE)

    def test_interaction(self):
        self.assertTrue(effects(sim("Counterspell"), "counter"))
        (wrath,) = effects(sim("Wrath of God"), "wipe")
        self.assertFalse(wrath.extra["one_sided"])
        self.assertTrue(effects(sim("In Garruk's Wake"), "wipe")[0].extra["one_sided"])
        self.assertFalse(effects(sim("Vandalblast"), "wipe"))  # artifacts only: no creature wipe
        (bolt,) = effects(sim("Lightning Bolt"), "burn")
        self.assertEqual((bolt.amount, bolt.extra["creature"]), (3, True))
        self.assertTrue(effects(sim("Murder"), "removal"))
        self.assertTrue(effects(sim("Heroic Intervention"), "protect")[0].extra["team"])

    def test_one_turn_pumps_and_shields(self):
        overrun = sim("Overrun")
        self.assertEqual([(a.effect, a.amount) for a in overrun.abilities], [("pump", 3), ("grant", simcards.TRAMPLE)])
        self.assertTrue(effects(overrun, "grant")[0].extra["eot"])
        self.assertFalse(effects(sim("Heroic Intervention"), "grant"))  # a shield is "protect", not a keyword

    def test_land_drops_and_clues(self):
        self.assertEqual([(a.when, a.effect, a.extra["extra_drop"]) for a in sim("Exploration").abilities],
                         [("static", "land", True)])
        self.assertEqual([a.effect for a in sim("Explore").abilities], ["land", "draw"])
        self.assertTrue(any(a.when == "etb" and a.effect == "draw" and a.extra.get("clue")
                            for a in sim("Thraben Inspector").abilities))

    def test_subject_markers(self):
        lath = simcards.compile_card(helpers.cdb(), helpers.card("Lathliss, Dragon Queen"),
                                     info_for("Lathliss, Dragon Queen", tribe="Dragon"))
        (enters,) = [a for a in lath.abilities if a.when == "enters"]
        self.assertEqual(enters.subject, frozenset({"dragon", simcards.NONTOKEN}))
        warmaster = sim("Elvish Warmaster")
        self.assertIn(simcards.ONCE, next(a for a in warmaster.abilities if a.when == "enters").subject)
        self.assertIn(simcards.CHOSEN, effects(sim("Obelisk of Urd"), "anthem")[0].extra["scope"])

    def test_planeswalker_plus_lines_are_activations(self):
        chandra = simcards.compile_card(helpers.cdb(), helpers.card("Chandra, Torch of Defiance"),
                                        info_for("Krenko, Mob Boss", tribe="Goblin"))
        mana = effects(chandra, "mana")
        self.assertEqual([(a.when, a.amount, a.extra["cost"]["loyalty"]) for a in mana], [("act", 2, 1)])
        self.assertTrue(any(ln.startswith("−3:") for ln in chandra.unparsed))  # minus lines aren't modelled

    def test_triggered_and_activated_lines(self):
        self.assertTrue(any(a.when == "hit" and a.effect == "treasure" and a.extra["batch"]
                            for a in sim("Prosperous Thief").abilities))
        self.assertTrue(any(a.when == "attack" and a.effect == "draw" and a.extra["min"] == 2
                            for a in sim("Military Intelligence").abilities))
        self.assertTrue(any(a.when == "self_hit" and a.effect == "draw" for a in sim("Looter il-Kor").abilities))
        self.assertTrue(any(a.when == "self_dies" and a.effect == "draw" for a in sim("Solemn Simulacrum").abilities))
        self.assertTrue(any(a.when == "etb" and a.effect == "land" for a in sim("Solemn Simulacrum").abilities))
        self.assertTrue(any(a.when == "dies" and simcards.ONCE in a.subject
                            for a in sim("Morbid Opportunist").abilities))


class Quality(unittest.TestCase):
    def test_unread_lines_are_kept_and_labelled(self):
        nabber = sim("Treasure Nabber")
        self.assertEqual(nabber.quality, "vanilla")
        self.assertEqual(len(nabber.unparsed), 1)
        pilferer = sim("Ghostly Pilferer")  # "becomes untapped" and "an opponent casts" aren't read
        self.assertEqual(pilferer.quality, "partial")
        self.assertTrue(any(ln.startswith("whenever cardname becomes untapped") for ln in pilferer.unparsed))
        self.assertEqual(sim("Serra Angel").quality, "parsed")
        self.assertEqual(sim("Sol Ring").quality, "parsed")

    def test_role_defaults_need_the_text_to_do_the_job(self):
        moon = sim("Imprisoned in the Moon")  # "enchanted permanent is a colorless land": unread, but it removes
        self.assertTrue(any(a.effect == "removal" and a.extra.get("default") for a in moon.abilities))
        rebirth = sim("Malakir Rebirth // Malakir Mire")  # tagged ramp for its land face, which is played as a land
        self.assertTrue(rebirth.mdfc_land)
        self.assertFalse(any(a.extra.get("default") and a.effect in ("land", "mana") for a in rebirth.abilities))
        bolt = sim("Lightning Bolt")  # burn to any target already does the removal job
        self.assertFalse(any(a.extra.get("default") for a in bolt.abilities))


class Deck(unittest.TestCase):
    def test_compile_deck_expands_basics_into_99_stable_positions(self):
        st = helpers.precon_state()
        lib, cmdrs = simcards.compile_deck(helpers.cdb(), st["deck"], st["info"])
        self.assertEqual(len(lib), 99); self.assertEqual([c.name for c in cmdrs], [st["info"]["card"]["name"]])
        again, _ = simcards.compile_deck(helpers.cdb(), st["deck"], st["info"])
        self.assertEqual([s.name for s in lib], [s.name for s in again])

    def test_coverage_reads_most_of_a_built_deck(self):
        st = helpers.precon_state()
        lib, _ = simcards.compile_deck(helpers.cdb(), st["deck"], st["info"])
        cov = simcards.coverage(lib)
        self.assertGreaterEqual(cov["share"], 0.85)
        self.assertEqual(cov["total"], len({s.name for s in lib if not s.land}))

    def test_basics_and_mdfcs_are_land_drops(self):
        st = helpers.precon_state()
        lib, _ = simcards.compile_deck(helpers.cdb(), st["deck"], st["info"])
        lands = sum(e["qty"] for e in st["deck"] if e["slot"] == "land")
        mdfcs = sum(e["qty"] for e in st["deck"] if e["slot"] != "land"
                    and "Land" in (e["card"].get("type_line") or "").split("//")[-1])
        self.assertEqual(sum(1 for s in lib if s.land), lands)
        self.assertEqual(sum(1 for s in lib if simcards.land_like(s)), lands + mdfcs)
        self.assertTrue(all(s.land_colors for s in lib if s.land and s.name in ("Island", "Swamp")))

    def test_the_commander_is_marked_and_the_library_is_not(self):
        st = helpers.precon_state()
        lib, (anowon,) = simcards.compile_deck(helpers.cdb(), st["deck"], st["info"])
        self.assertTrue(anowon.is_cmdr and anowon.legendary and anowon.fires)
        self.assertFalse(any(s.is_cmdr for s in lib))

    def test_partners_both_compile(self):
        info = info_for("Tymna the Weaver", "Thrasios, Triton Hero")
        lib, cmdrs = simcards.compile_deck(helpers.cdb(), [], info)
        self.assertEqual(lib, [])
        self.assertEqual([c.name for c in cmdrs], ["Tymna the Weaver", "Thrasios, Triton Hero"])
        self.assertTrue(all(c.is_cmdr for c in cmdrs))

    def test_compiled_cards_are_cached_per_commander(self):
        a, b = sim("Command Tower"), sim("Command Tower")
        self.assertIs(a, b)
        self.assertIsNot(a, sim("Command Tower", info_for("Krenko, Mob Boss", tribe="Goblin")))


class Params(unittest.TestCase):
    def tearDown(self):
        simcards.params(reload=True)

    def test_the_hypotheses_file(self):
        with mock.patch.object(simcards, "MODEL_PATH", "/nonexistent/playtest_model.json"):
            p = simcards.params(reload=True)
        self.assertEqual(p["default_target"], 0.60)
        self.assertEqual(p["seeds"]["C"], [5000, 1000])
        self.assertTrue(p["pace"]["wotc"]["end9_on_pace"])
        self.assertFalse(p["calibrated"])  # no model file: report only
        p["opponents"]["life"] = 1  # callers get a copy
        self.assertEqual(simcards.params()["opponents"]["life"], 40)

    def test_fitted_values_win(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "playtest_model.json")
            with open(path, "w") as f:
                json.dump({"version": 3, "kappa": 0.7, "mirror": [0.5] * 21, "noncreature_removal_share": 0.3,
                           "calibrated": True}, f)
            with mock.patch.object(simcards, "MODEL_PATH", path):
                p = simcards.params(reload=True)
        self.assertEqual((p["kappa"], p["mirror"][0], p["calibrated"]), (0.7, 0.5, True))
        self.assertEqual(p["opponents"]["noncreature_removal_share"], 0.3)
        self.assertEqual((p["version"], p["model_version"]), (1, 3))


if __name__ == "__main__":
    unittest.main()
