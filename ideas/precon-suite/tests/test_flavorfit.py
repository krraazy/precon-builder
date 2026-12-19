"""pcb.flavorfit: flavor fit for the reslot loop (spec s.15): strong signals make a flavor carrier, kin signals only
rank, the questionnaire steers. Offline: the flavor index is stubbed, the Anowon build is cached."""
import copy
import unittest

from pcb import deckbrief, discover, flavor_eval, flavorfit, simcards
from tests import helpers

NOFLAVOR = discover.FlavorIndex("/nonexistent")
NOPRINTINGS = flavor_eval.Printings("/nonexistent")


class FakeFlavor:
    """A flavor index that knows one world for every card."""
    available = True

    def __init__(self, world="ZNR"):
        self.world = world

    def origin(self, oid):
        return self.world

    def flavor_text(self, oid):
        return ""

    def factions(self, oid):
        return set()


def ctx_of(state=None, flavor=NOFLAVOR, **over):
    st = state or helpers.precon_state()
    st.update(over)
    return flavorfit.context(helpers.cdb(), st, flavor=flavor, printings=NOPRINTINGS)


def fit(name, ctx, entry=None):
    return flavorfit.fit(helpers.cdb(), helpers.card(name), ctx, entry=entry)


class Kin(unittest.TestCase):
    def test_a_rogue_that_fires_anowon_has_kin_but_is_not_a_carrier(self):
        f = fit("Thieves' Guild Enforcer", ctx_of())
        self.assertIn("fires", f["kin"])
        self.assertIn("shares_type", f["kin"])
        self.assertFalse(f["strong"])
        self.assertEqual(f["signals"], [])
        self.assertTrue(any("fires Anowon" in r for r in f["reasons"]), f["reasons"])
        self.assertTrue(any("Rogue" in r for r in f["reasons"]), f["reasons"])
        self.assertGreater(f["score"], 0)
        self.assertEqual(f["baggage"], [])

    def test_a_card_with_nothing_scores_nothing(self):
        f = fit("Sol Ring", ctx_of())
        self.assertEqual((f["kin"], f["signals"], f["strong"], f["score"]), ([], [], False, 0.0))
        self.assertEqual(flavorfit.why(f), "")

    def test_the_theme_pattern_is_kin(self):
        f = fit("Maddening Cacophony", ctx_of())  # "each opponent mills": Anowon's mechanics
        self.assertIn("theme", f["kin"])


class Strong(unittest.TestCase):
    def test_the_commanders_world_is_strong_when_the_index_knows_it(self):
        f = fit("Thieves' Guild Enforcer", ctx_of(flavor=FakeFlavor("ZNR")))
        self.assertTrue(f["strong"])
        self.assertIn("world", f["signals"])
        self.assertTrue(any("first printed in" in r and "Anowon" in r for r in f["reasons"]), f["reasons"])

    def test_without_arts_db_the_note_says_so_and_world_never_appears(self):
        ctx = ctx_of()
        self.assertFalse(ctx["flavor_data"])
        self.assertIsNone(ctx["world"])
        self.assertIn("data/arts.db missing", ctx["note"])
        self.assertNotIn("no flavor", ctx["note"])
        for name in ("Thieves' Guild Enforcer", "Sol Ring", "Murder"):
            f = fit(name, ctx)
            self.assertNotIn("world", f["signals"] + f["kin"])
        self.assertIsNone(ctx_of(flavor=FakeFlavor("ZNR"))["note"])

    def test_the_commanders_name_counts_through_the_shown_printing_only(self):
        pinned = ctx_of(arts={"Sol Ring": {"flavor_text": "Anowon wore it into the ruin."}})
        f = fit("Sol Ring", pinned)
        self.assertTrue(f["strong"])
        self.assertIn("names_commander", f["signals"])
        other = ctx_of(arts={"Sol Ring": {"flavor_text": "A ring of plain power."}})
        self.assertFalse(fit("Sol Ring", other)["strong"])

    def test_a_design_concept_word_counts_through_the_shown_printing_only(self):
        st = copy.deepcopy(helpers.design_state())
        self.assertIsNotNone(ctx_of(st)["concept"])
        st["arts"] = {"Sol Ring": {"flavor_text": "Lost in the ruin."}}  # "ruin": a concept term (FAKE_IDENTITY)
        f = fit("Sol Ring", ctx_of(st))
        self.assertTrue(f["strong"])
        self.assertIn("concept_flavor", f["signals"])
        st["arts"] = {"Sol Ring": {"flavor_text": "A plain ring."}}
        self.assertFalse(fit("Sol Ring", ctx_of(st))["strong"])  # some other printing's "ruin" never counts

    def test_baggage_is_the_concepts_excluded_terms(self):
        st = copy.deepcopy(helpers.design_state())  # excluded: Phyrexian
        f = fit("Phyrexian Rager", ctx_of(st))
        self.assertTrue(f["baggage"])
        self.assertLess(f["score"], 0)

    def test_draws_lore_multiplies_strong_weights_only(self):
        arts = {"Sol Ring": {"flavor_text": "Anowon's ring."}}
        plain = ctx_of(arts=arts)
        lore = ctx_of(arts=arts, deck_brief={"draws": "lore"})
        self.assertAlmostEqual(fit("Sol Ring", lore)["score"], 1.5 * fit("Sol Ring", plain)["score"])
        self.assertEqual(fit("Thieves' Guild Enforcer", lore)["score"], fit("Thieves' Guild Enforcer", plain)["score"])

    def test_draws_art_counts_a_shown_printing_from_the_commanders_set(self):
        arts = {"Anowon, the Ruin Thief": {"set_code": "ZNC"}, "Sol Ring": {"set_code": "ZNC"},
                "Murder": {"set_code": "M12"}}
        ctx = ctx_of(arts=arts, deck_brief={"draws": "art"})
        self.assertIn("printing", fit("Sol Ring", ctx)["kin"])
        self.assertNotIn("printing", fit("Murder", ctx)["kin"])
        self.assertNotIn("printing", fit("Sol Ring", ctx_of(arts=arts))["kin"])  # only when art draws the player

    def test_wotcs_own_precon_is_kin_for_uncommon_cards(self):
        # Zendikar Rising's "Sneak Attack" precon (Anowon): its own Rogues count, Sol Ring (in 172 precons) doesn't,
        # and a Rogue WotC never put in it (Thieves' Guild Enforcer) doesn't either
        ctx = ctx_of()
        self.assertEqual(len(ctx["wotc"]), 71)
        f = fit("Enigma Thief", ctx)
        self.assertIn("wotc_precon", f["kin"])
        self.assertTrue(any("own precon" in r for r in f["reasons"]))
        self.assertNotIn("wotc_precon", fit("Sol Ring", ctx)["kin"])
        self.assertNotIn("wotc_precon", fit("Thieves' Guild Enforcer", ctx)["kin"])


class Questionnaire(unittest.TestCase):
    def test_words_keep_four_letter_words_without_stopwords_or_plurals(self):
        self.assertEqual(flavorfit.words("No counterspells, the Rogues and some ninjas please"),
                         frozenset({"counterspell", "rogue", "ninja"}))
        self.assertEqual(flavorfit.words(""), frozenset())

    def test_matches_on_word_boundaries_over_name_type_and_text(self):
        self.assertTrue(flavorfit.matches(helpers.card("Counterspell"), flavorfit.words("counterspell")))
        self.assertFalse(flavorfit.matches(helpers.card("Sol Ring"), flavorfit.words("counterspell")))
        self.assertTrue(flavorfit.matches(helpers.card("Thieves' Guild Enforcer"), flavorfit.words("rogues")))
        self.assertTrue(flavorfit.matches(helpers.card("Sol Ring"), flavorfit.words("ring")))
        self.assertFalse(flavorfit.matches(helpers.card("Sol Ring"), flavorfit.words("spellbook")))
        self.assertFalse(flavorfit.matches(helpers.card("Murder"), flavorfit.words("murderer")))

    def test_want_and_avoid_words_mark_the_fit(self):
        ctx = ctx_of(deck_brief={"want": "more Rogues", "avoid": "counterspells"})
        self.assertEqual((ctx["want"], ctx["avoid"]), (frozenset({"rogue"}), frozenset({"counterspell"})))
        self.assertTrue(fit("Thieves' Guild Enforcer", ctx)["want"])
        self.assertTrue(fit("Counterspell", ctx)["avoid"])
        self.assertFalse(fit("Sol Ring", ctx)["want"] or fit("Sol Ring", ctx)["avoid"])

    def test_liked_interaction(self):
        cdb = helpers.cdb()
        counters = deckbrief.normalize({"interaction": ["counters"]})
        self.assertTrue(flavorfit.liked(cdb, helpers.card("Counterspell"), counters))
        self.assertFalse(flavorfit.liked(cdb, helpers.card("Murder"), counters))
        self.assertTrue(flavorfit.liked(cdb, helpers.card("Murder"), deckbrief.normalize({"interaction": ["removal"]})))
        self.assertTrue(flavorfit.liked(cdb, helpers.card("Disrupt Decorum"),
                                        deckbrief.normalize({"interaction": ["politics"]})))  # goad
        self.assertFalse(flavorfit.liked(cdb, helpers.card("Murder"), deckbrief.normalize({})))


class Style(unittest.TestCase):
    def sim(self, name):
        return simcards.compile_card(helpers.cdb(), helpers.card(name), helpers.precon_state()["info"])

    def test_style_key_orders_adds_by_the_questionnaires_style(self):
        tokens, angel, arena, bear = (self.sim(n) for n in ("Krenko's Command", "Serra Angel", "Phyrexian Arena",
                                                              "Grizzly Bears"))
        self.assertLess(flavorfit.style_key(tokens, "wide"), flavorfit.style_key(angel, "wide"))
        self.assertLess(flavorfit.style_key(angel, "big"), flavorfit.style_key(tokens, "big"))
        self.assertLess(flavorfit.style_key(arena, "grind"), flavorfit.style_key(angel, "grind"))
        self.assertLess(flavorfit.style_key(angel, ""), flavorfit.style_key(bear, ""))  # blank: the bigger body


class Carries(unittest.TestCase):
    def test_labels_from_the_design_brief_carry_flavor(self):
        st = copy.deepcopy(helpers.design_state())
        ctx = ctx_of(st)
        self.assertEqual(ctx["labels"].get("Thieves' Guild Enforcer"), "big moment")
        entry = {"name": "Thieves' Guild Enforcer", "card": helpers.card("Thieves' Guild Enforcer"), "tag": "proven"}
        self.assertTrue(flavorfit.carries(entry, ctx))

    def test_spice_sharing_a_type_carries_and_plain_kin_does_not(self):
        ctx = ctx_of()
        rogue = helpers.card("Thieves' Guild Enforcer")
        self.assertTrue(flavorfit.carries({"name": rogue["name"], "card": rogue, "tag": "spice"}, ctx))
        self.assertFalse(flavorfit.carries({"name": rogue["name"], "card": rogue, "tag": "proven"}, ctx))
        ring = helpers.card("Sol Ring")
        self.assertFalse(flavorfit.carries({"name": "Sol Ring", "card": ring, "tag": "spice"}, ctx))

    def test_a_strong_card_carries(self):
        ctx = ctx_of(arts={"Sol Ring": {"flavor_text": "Anowon's ring."}})
        self.assertTrue(flavorfit.carries({"name": "Sol Ring", "card": helpers.card("Sol Ring"), "tag": "proven"}, ctx))


class Why(unittest.TestCase):
    def test_why_joins_the_reasons(self):
        self.assertEqual(flavorfit.why({"reasons": ["first printed in Zendikar Rising like Anowon",
                                                    "a Rogue, so it fires Anowon"]}),
                         "first printed in Zendikar Rising like Anowon; a Rogue, so it fires Anowon")
        self.assertEqual(flavorfit.why({"reasons": []}), "")


if __name__ == "__main__":
    unittest.main()
