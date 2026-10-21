"""pcb.simcards: the card compiler the playtest simulator reads (mana, bodies, abilities with timing and amounts),
and data/playtest.json's hypotheses. Offline: the Anowon precon's EDHREC pages are cached."""
import json
import os
import tempfile
import unittest
from unittest import mock

from pcb import forgeread, simcards
from tests import helpers

ANOWON_INFO = helpers.precon_state()["info"]


def sim(name, info=None, readers=("regex",)):
    """The regex reader's reading (the classes below document the regex; the Forge reader has its own tests: Readers
    here, tests/test_forgeread.py and tests/test_simcards_cards.py)."""
    return simcards.compile_card(helpers.cdb(), helpers.card(name), info or ANOWON_INFO, readers=readers)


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
        anowon = simcards.compile_card(helpers.cdb(), ANOWON_INFO["card"], ANOWON_INFO, readers=("regex",))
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

    def test_a_zero_toughness_copy_creature_is_unmodelled(self):
        for name in ("Clone", "Phantasmal Image", "Spark Double", "Phyrexian Metamorph"):
            self.assertEqual(sim(name).quality, "unmodelled", name)  # a 0/0 body would die on entry
        mimic = sim("Glasspool Mimic // Glasspool Shore")
        self.assertEqual(mimic.quality, "unmodelled")
        self.assertTrue(simcards.land_like(mimic))  # its land face still plays
        self.assertEqual(simcards.coverage([mimic, sim("Clone"), sim("Serra Angel")])["unread"],
                         ["Glasspool Mimic // Glasspool Shore", "Clone"])

    def test_a_zero_toughness_body_that_sizes_itself_is_read(self):
        self.assertEqual(sim("Walking Ballista").quality, "parsed")  # enters with X +1/+1 counters
        self.assertNotEqual(sim("Hangarback Walker").quality, "unmodelled")
        self.assertEqual(sim("Golgari Grave-Troll").quality, "partial")  # a counter for each creature card: a floor


class Counts(unittest.TestCase):
    """A count is how many of something you control, the cards in your hand, or the opponents left. Any other scaling
    phrase (counters on a card, votes, cards discarded, the greatest power, an opponent's hand) keeps its flat amount,
    flagged approx, and its line goes on the unread list: it must never read as "creatures you control"."""

    def test_counters_votes_and_discards_are_not_a_creature_count(self):
        for name in ("Everflowing Chalice", "Hangarback Walker", "Gyre Sage", "Black Market", "Windfall",
                     "Jeska's Will"):
            s = sim(name)
            self.assertFalse([a for a in s.abilities if isinstance(a.amount, tuple) and a.amount[0] == "count"], name)
            self.assertTrue([a for a in s.abilities if a.extra.get("approx") and a.amount == 1], name)
            self.assertEqual(s.quality, "partial", name)

    def test_the_line_with_the_unread_amount_is_listed(self):
        self.assertTrue(any(ln.startswith("when cardname dies, create") for ln in sim("Hangarback Walker").unparsed))
        self.assertTrue(any(ln.startswith("{t}: add {c} for each charge counter")
                            for ln in sim("Everflowing Chalice").unparsed))
        self.assertTrue(any("target opponent's hand" in ln for ln in sim("Jeska's Will").unparsed))

    def test_real_counts_still_read(self):
        self.assertEqual(effects(sim("Collective Unconscious"), "draw")[0].amount, ("count", frozenset()))
        self.assertEqual(effects(sim("Elvish Archdruid"), "mana")[0].amount, ("count", frozenset({"elf"})))
        self.assertEqual(effects(sim("Inner Fire"), "mana")[0].amount, ("count", frozenset({"hand"})))
        self.assertEqual(effects(sim("Swordsman's Steel"), "draw")[0].amount, ("count", frozenset({"equipment"})))
        self.assertEqual(sim("Collective Unconscious").quality, "parsed")

    def test_opponents_and_a_leading_for_each(self):
        self.assertEqual(effects(sim("Chittering Witch"), "tokens")[0].amount, ("count", frozenset({"opponent"})))
        self.assertEqual(effects(sim("Brass's Bounty"), "treasure")[0].amount, ("count", frozenset({"land"})))
        self.assertEqual(effects(sim("Gerrard's Wisdom"), "gain")[0].amount, ("count", frozenset({"hand"}), 2))

    def test_a_count_of_the_chosen_type(self):
        (melody,) = effects(sim("Distant Melody"), "draw")  # "for each permanent you control of that type"
        self.assertEqual(melody.amount, ("count", frozenset({simcards.CHOSEN})))
        self.assertEqual(sim("Distant Melody").quality, "parsed")

    def test_that_many_after_combat_damage_is_the_damage_dealt(self):
        self.assertEqual(effects(sim("Professor Hulk"), "draw")[0].amount, ("damage",))
        self.assertEqual(effects(sim("Falcon and Redwing"), "tokens")[0].amount, ("damage",))
        self.assertEqual(sim("Professor Hulk").quality, "parsed")
        self.assertTrue(effects(sim("Niv-Mizzet, Ghost Counsel"), "draw")[0].extra["approx"])  # life gained: a floor

    def test_a_star_body_needs_a_real_count(self):
        self.assertEqual(sim("Ulvenwald Hydra").pt_dyn, (0, frozenset({"land"})))
        self.assertEqual(sim("Psychosis Crawler").pt_dyn, (0, frozenset({"hand"})))
        djinn = sim("Haughty Djinn")  # instant and sorcery cards in your graveyard: estimated, never a creature count
        self.assertTrue(djinn.pt_est)
        self.assertIsNone(djinn.pt_dyn)


class Scaling(unittest.TestCase):
    """A pump, an anthem or an equipment that grows "for each X you control" or by "+X/+X where X is the number of X
    you control" reads as a count; one whose X can't be read is a flagged floor on an unread line."""

    def test_equipment_and_auras_that_grow(self):
        lands = ("count", frozenset({"land"}))
        (blade,) = effects(sim("Blackblade Reforged"), "equip")
        self.assertEqual((blade.extra["p"], blade.extra["t"]), (lands, lands))
        self.assertEqual(sim("Blackblade Reforged").quality, "parsed")
        self.assertEqual(effects(sim("Kemba's Banner"), "equip")[0].extra["p"], ("count", frozenset()))
        self.assertEqual(effects(sim("Nettlecyst"), "equip")[0].extra["p"],
                         ("count", frozenset({"artifact", "enchantment"})))
        (armor,) = effects(sim("Ethereal Armor"), "equip")
        self.assertEqual(armor.extra["p"], ("count", frozenset({"enchantment"})))
        self.assertTrue(armor.extra["kw"] & simcards.FIRST_STRIKE)
        self.assertEqual(effects(sim("Swordsman's Steel"), "equip")[0].extra["p"],
                         ("count", frozenset({"equipment"}), 2))

    def test_the_legendary_equip_cost_isnt_overwritten(self):
        (blade,) = effects(sim("Blackblade Reforged"), "equip")  # Anowon is legendary: {3}, not {7}
        self.assertEqual((blade.amount, blade.extra["legendary"], blade.extra["any_cost"]), (3, True, 7))
        (boots,) = effects(sim("Swiftfoot Boots"), "equip")
        self.assertEqual((boots.amount, boots.extra["legendary"], boots.extra["any_cost"]), (1, False, 1))

    def test_team_pumps_that_scale(self):
        everyone = ("count", frozenset())
        hoof = sim("Craterhoof Behemoth")
        (pump,) = effects(hoof, "pump")  # "gain trample and get +X/+X ... where X is the number of creatures"
        self.assertEqual((pump.when, pump.amount, pump.extra["t"]), ("etb", everyone, everyone))
        self.assertTrue(effects(hoof, "grant")[0].extra["eot"])
        self.assertEqual(hoof.quality, "parsed")
        self.assertEqual(effects(sim("Moonshaker Cavalry"), "pump")[0].amount, everyone)
        self.assertEqual(effects(sim("Heroes' Podium"), "anthem")[0].amount, ("count", frozenset({"legendary"})))
        lands = ("count", frozenset({"land"}))
        (bronto,) = effects(sim("Rampaging Brontodon"), "pump")  # "+1/+1 until end of turn for each land"
        self.assertEqual((bronto.amount, bronto.extra["t"]), (lands, lands))

    def test_a_wipe_whose_damage_it_cant_read(self):
        for name in ("Chain Reaction", "Deluge of Doom"):  # X = creatures on the battlefield / card types
            s = sim(name)
            (wipe,) = effects(s, "wipe")
            self.assertEqual((wipe.extra["dmg"], wipe.extra.get("approx")), (1, True), name)
            self.assertEqual(s.quality, "partial", name)
        (act,) = effects(sim("Blasphemous Act"), "wipe")
        self.assertEqual(act.extra["dmg"], 13)
        self.assertNotIn("approx", act.extra)

    def test_a_one_target_pump_is_not_a_team_pump(self):
        (guile,) = effects(sim("Ranger's Guile"), "pump")  # "target creature you control gets +1/+1"
        self.assertEqual((guile.amount, guile.extra["scope"]), (1, "target"))
        self.assertEqual([a.extra["scope"] for a in effects(sim("Xenagos, God of Revels"), "pump")], ["target"])
        self.assertEqual(effects(sim("Craterhoof Behemoth"), "pump")[0].extra["scope"], frozenset())
        (bobble,) = effects(sim("Endurance Bobblehead"), "pump")  # "up to X target creatures": one is a floor
        self.assertEqual((bobble.extra["scope"], bobble.extra.get("approx")), ("target", True))

    def test_a_scaling_clause_it_cant_read_is_a_flagged_floor(self):
        for name, effect in (("Ancestral Mask", "equip"), ("Krenko, Tin Street Kingpin", "tokens"),
                             ("Overwhelming Stampede", "pump"), ("High Sentinels of Arashin", "anthem"),
                             ("Shared Animosity", "pump"), ("Gray Merchant of Asphodel", "drain")):
            s = sim(name)
            self.assertTrue(effects(s, effect), name)
            self.assertTrue(all(a.extra.get("approx") for a in effects(s, effect)), name)
            self.assertEqual(s.quality, "partial", name)
            self.assertTrue(s.unparsed, name)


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
        self.assertEqual(p["default_target"], "wotc_p25")  # WotC's p25 deck, resolved by playtest.target
        self.assertEqual(p["seeds"]["C"], [5000, 1000])
        self.assertTrue(p["pace"]["wotc"]["end9_on_pace"])
        self.assertFalse(p["calibrated"])  # no model file: report only
        p["opponents"]["life"] = 1  # callers get a copy
        self.assertEqual(simcards.params()["opponents"]["life"], 40)

    def test_fitted_values_win(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "playtest_model.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"version": 3, "kappa": 0.7, "mirror": [0.5] * 21, "noncreature_removal_share": 0.3,
                           "calibrated": True}, f)
            with mock.patch.object(simcards, "MODEL_PATH", path):
                p = simcards.params(reload=True)
        self.assertEqual((p["kappa"], p["mirror"][0], p["calibrated"]), (0.7, 0.5, True))
        self.assertEqual(p["opponents"]["noncreature_removal_share"], 0.3)
        self.assertEqual((p["version"], p["model_version"]), (1, 3))


class Describe(unittest.TestCase):
    """simcards.describe: what the simulator understood a card to do, in plain words, with its unread lines (the
    web app's card-read list, so the player can check the sim)."""

    def test_a_parsed_creature_and_a_rock(self):
        d = simcards.describe(sim("Serra Angel"))
        self.assertEqual((d["name"], d["quality"]), ("Serra Angel", "parsed"))
        self.assertIn("4/4", d["body"])
        self.assertIn("flying", d["body"])
        self.assertEqual(d["unread"], [])
        ring = simcards.describe(sim("Sol Ring"))
        self.assertTrue(any("2 mana" in r for r in ring["reads"]), ring["reads"])

    def test_timing_and_amount_in_words(self):
        d = simcards.describe(sim("Blood Artist"))
        self.assertTrue(any("dies" in r and "drain" in r.lower() and "1" in r for r in d["reads"]), d["reads"])
        d = simcards.describe(sim("Mulldrifter"))
        self.assertTrue(any("enters" in r and "draw" in r and "2" in r for r in d["reads"]), d["reads"])

    def test_a_land_and_an_unmodelled_card(self):
        d = simcards.describe(sim("Command Tower"))
        self.assertEqual((d["quality"], d["read"], d["reads"]), ("land", True, []))
        self.assertIn("BU", d["body"])  # the deck's identity, in WUBRG order
        s = simcards.compile_card(helpers.cdb(), helpers.card("Stolen Identity"), ANOWON_INFO, readers=("regex",))
        d = simcards.describe(s)
        self.assertEqual(d["quality"], s.quality)
        self.assertEqual(d["unread"], list(s.unparsed))
        self.assertIs(d["read"], s.quality in simcards.READ)


def forge_ok():
    return forgeread.available() and forgeread.script_for(helpers.card("Sol Ring")) is not None


class Readers(unittest.TestCase):
    """compile_card's reader order: Forge first, the regex second, line by line; disagreements logged, Forge kept
    (spec section 9). The real-card cases need the checkout (scripts/fetch_forge.py)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "reader_review.jsonl")
        self.patch = mock.patch.object(forgeread, "REVIEW_PATH", self.path)
        self.patch.start()
        forgeread._REVIEWED.clear()
        simcards._CACHE.clear()  # another test may have compiled the same card, and logged it elsewhere

    def tearDown(self):
        self.patch.stop()
        forgeread._REVIEWED.clear()
        self.tmp.cleanup()

    def lines(self):
        if not os.path.exists(self.path):
            return []
        with open(self.path) as f:
            return [json.loads(ln) for ln in f if ln.strip()]

    def test_the_default_readers_are_forge_then_regex(self):
        self.assertEqual(simcards.READERS, ("forge", "claude", "regex"))

    def test_regex_only_is_the_old_reading(self):
        s = sim("Sol Ring", readers=("regex",))
        self.assertEqual((s.reader, [a.amount for a in s.abilities]), ("regex", [2]))
        self.assertTrue(all("by" not in a.extra for a in s.abilities))
        self.assertEqual(s.noops, ())

    @unittest.skipUnless(forge_ok(), "data/raw/forge is not checked out")
    def test_forge_reads_sams_food(self):
        info = info_for("Sam, Loyal Attendant", "Frodo, Adventurous Hobbit")
        s = sim("Sam, Loyal Attendant", info, readers=simcards.READERS)
        food = [a for a in s.abilities if a.effect == "food"]
        self.assertEqual([(a.when, a.amount, a.extra.get("by")) for a in food], [("begin_combat", 1, "forge")])
        self.assertTrue(any(a.effect == "reduce" and a.extra.get("kind") == "ability" for a in s.abilities))
        self.assertEqual((s.reader, s.quality, s.unparsed), ("forge", "parsed", ()))
        d = simcards.describe(s)
        self.assertEqual(d["reader"], "forge")
        self.assertTrue(any("Food" in r and "(forge)" in r for r in d["reads"]), d["reads"])

    @unittest.skipUnless(forge_ok(), "data/raw/forge is not checked out")
    def test_a_card_forge_cannot_read_is_the_regex_reading(self):
        a = sim("Stolen Identity", readers=("regex",))
        b = sim("Stolen Identity", readers=simcards.READERS)
        self.assertEqual((a.quality, a.abilities, a.unparsed), (b.quality, b.abilities, b.unparsed))
        self.assertEqual(b.reader, a.reader)

    @unittest.skipUnless(forge_ok(), "data/raw/forge is not checked out")
    def test_both_readers_on_one_line_keep_forge_and_log(self):
        s = sim("Ms. Bumbleflower", info_for("Ms. Bumbleflower"), readers=simcards.READERS)
        draws = [a for a in s.abilities if a.effect == "draw" and a.when == "cast"]
        self.assertTrue(any(a.extra.get("who") == "opponent" for a in draws), draws)  # the regex read "I draw"
        rows = self.lines()
        self.assertTrue(rows and all(r["kept"] == "forge" for r in rows), rows)
        self.assertEqual(rows[0]["card"], "Ms. Bumbleflower")
        self.assertIn("forge", rows[0])
        self.assertIn("regex", rows[0])

    @unittest.skipUnless(forge_ok(), "data/raw/forge is not checked out")
    def test_the_review_log_dedupes(self):
        info = info_for("Ms. Bumbleflower")
        simcards._CACHE.clear()
        sim("Ms. Bumbleflower", info, readers=simcards.READERS)
        n = len(self.lines())
        simcards._CACHE.clear()
        sim("Ms. Bumbleflower", info, readers=simcards.READERS)
        self.assertEqual(len(self.lines()), n)
        forgeread._REVIEWED.clear()  # a new process: the file itself dedupes
        simcards._CACHE.clear()
        sim("Ms. Bumbleflower", info, readers=simcards.READERS)
        self.assertEqual(len(self.lines()), n)

    @unittest.skipUnless(forge_ok(), "data/raw/forge is not checked out")
    def test_a_noop_line_is_read_and_listed_as_not_modelled(self):
        s = sim("Swords to Plowshares", readers=simcards.READERS)
        self.assertEqual((s.quality, s.noops), ("parsed", ("an opponent's life gain",)))
        self.assertIn("not modelled: an opponent's life gain", simcards.describe(s)["reads"])

    def test_describe_renders_the_new_forms(self):
        A = simcards.Ability
        w = simcards._ability_words
        self.assertEqual(w(A("sac", frozenset(), "draw", 1, {"by": "forge"})), "whenever you sacrifice a permanent: draws 1 (forge)")
        self.assertIn("makes 1 Food", w(A("begin_combat", frozenset(), "food", 1, {})))
        self.assertIn("if you control 6 or more humans", w(A("end", frozenset(), "draw", 1, {"if": ("count", frozenset({"human"}), "GE", 6)})))
        self.assertIn("if you cast 2 spells this turn", w(A("cast", frozenset(), "draw", 2, {"if": ("cast", frozenset(), "EQ", 2)})))
        self.assertIn("on your turn", w(A("static", frozenset(), "anthem", 2, {"t": 0, "scope": frozenset(), "if": ("my_turn",)})))
        self.assertIn("the opponent draws", w(A("cast", frozenset(), "draw", 1, {"who": "opponent"})))
        self.assertIn("mills 4 of your own", w(A("etb", frozenset(), "mill", 4, {"who": "self"})))
        self.assertIn("this card's power", w(A("cast", frozenset(), "drain", ("stat", "power", "self"), {"who": "each"})))
        self.assertIn("time counters on it", w(A("static", frozenset(), "anthem", ("ctr", "time"), {"t": ("ctr", "time"), "scope": "self"})))
        self.assertIn("2 charge counter", w(A("act", frozenset(), "counters", 2, {"kind": "charge", "scope": "self", "cost": {"tap": True, "generic": 0, "pips": {}, "x": False, "sac": False, "other": False, "loyalty": None}})))
        self.assertIn("sacrifice a land", w(A("etb", frozenset(), "draw", 1, {"cost": {"tap": False, "generic": 0, "pips": {}, "x": False, "sac": False, "other": False, "loyalty": None, "sac_what": (1, frozenset({"land"}))}})))
        self.assertIn("{E}x3", w(A("act", frozenset(), "draw", 1, {"cost": {"tap": True, "generic": 0, "pips": {}, "x": False, "sac": False, "other": False, "loyalty": None, "energy": 3}})))
        self.assertIn("until your next end step", w(A("act", frozenset(), "draw", 1, {"impulse": True, "until": "next_turn", "cost": {"tap": True, "generic": 0, "pips": {}, "x": False, "sac": False, "other": False, "loyalty": None}})))
        self.assertIn("(conditional: half the time, cmcGE3)", w(A("cast", frozenset(), "drain", 2, {"who": "each", "cond": True, "cond_text": "cmcGE3"})))


if __name__ == "__main__":
    unittest.main()
