"""The pre-build questionnaire: cleaning answers, never-cards and pet cards."""
import unittest

from pcb import curate, deckbrief, designer, roles
from tests import helpers


class Normalize(unittest.TestCase):
    def test_garbage_becomes_an_empty_brief(self):
        b = deckbrief.normalize({"draws": "money", "style": 5, "interaction": ["removal", "nukes"], "want": "  x  y ",
                                 "pets": ["Sol Ring", "", 7], "never": "Cyclonic Rift"})
        self.assertEqual(b, {"draws": "", "style": "", "interaction": ["removal"], "want": "x y", "avoid": "",
                             "pets": ["Sol Ring"], "never": []})
        self.assertTrue(deckbrief.is_empty(deckbrief.normalize(None)))
        self.assertFalse(deckbrief.is_empty(b))

    def test_limits(self):
        b = deckbrief.normalize({"want": "w" * 900, "pets": ["Card %d" % i for i in range(30)]})
        self.assertEqual(len(b["want"]), deckbrief.MAX_TEXT)
        self.assertEqual(len(b["pets"]), deckbrief.MAX_PETS)

    def test_lines(self):
        b = deckbrief.normalize({"draws": "art", "style": "wide", "interaction": ["removal", "politics"],
                                 "want": "theft", "avoid": "stax", "pets": ["Sol Ring"], "never": ["Cyclonic Rift"]})
        self.assertEqual(deckbrief.lines(b, with_draws=True), [
            "Drawn to its art or vibe.", "Play style: go wide.", "Likes to interact with: removal, politics.",
            "Wants: theft", "Avoid: stax", "Pet cards (they stay in the deck): Sol Ring.", "Never play: Cyclonic Rift."])
        self.assertNotIn("Drawn to its art or vibe.", deckbrief.lines(b))
        self.assertEqual(deckbrief.lines(deckbrief.normalize({})), [])


class PetsAndNevers(unittest.TestCase):
    def setUp(self):
        self.cdb, self.st = helpers.cdb(), helpers.precon_state()

    def pets(self, *names):
        b = deckbrief.normalize({"pets": list(names)})
        return deckbrief.force_pets(self.cdb, self.st["info"], self.st["deck"], self.st["pool"], b, 2, 25.0)

    def legal_pet(self):
        used = {e["name"] for e in self.st["deck"]}
        return next(e["name"] for e in self.st["pool"] if e["name"] not in used and e["primary"] == "synergy"
                    and designer.why_not(self.cdb, e["card"], self.st["info"], 2, 25.0, self.st["deck"]) is None)

    def unplayed_land(self):
        used = {e["name"] for e in self.st["deck"]}
        return next(c["name"] for c in self.cdb.by_id.values() if roles.is_land(c) and c["legal_commander"]
                    and "Basic" not in c["type_line"] and set(c["color_identity"] or "") <= set("UB")
                    and c["name"] not in used)

    def test_never_names_resolves_and_reports_unknowns(self):
        names, notes = deckbrief.never_names(self.cdb, deckbrief.normalize({"never": ["sol ring", "Not A Real Card"]}))
        self.assertEqual(names, {"Sol Ring"})
        self.assertEqual(notes, ["Never-play card “Not A Real Card” isn't a card name I know; ignored."])

    def test_legal_pet_replaces_the_weakest_theme_slot(self):
        pet = self.legal_pet()
        deck, notes = self.pets(pet)
        self.assertEqual(notes, [])
        self.assertEqual(len(deck), len(self.st["deck"]))
        row = next(e for e in deck if e["name"] == pet)
        self.assertTrue(row["pet"])
        self.assertEqual((row["slot"], row["tag"]), ("synergy", "pick"))
        cut = row["replaced"]
        cands = [e for e in self.st["deck"] if e["name"] in designer.cuttable(self.cdb, self.st["deck"])]
        self.assertEqual(cut, min(cands, key=lambda e: e["score"])["name"])

    def test_illegal_unknown_and_land_pets_leave_notes_and_a_full_deck(self):
        deck, notes = self.pets("Lightning Bolt", "Not A Real Card", self.unplayed_land())
        self.assertEqual([e["name"] for e in deck], [e["name"] for e in self.st["deck"]])
        self.assertEqual(len(notes), 3)
        self.assertIn("outside the color identity", notes[0])
        self.assertIn("isn't a card name I know", notes[1])
        self.assertIn("lands stay with the mana base", notes[2])

    def test_pets_are_never_cuttable(self):
        pet = self.legal_pet()
        deck, _ = self.pets(pet)
        self.assertNotIn(pet, designer.cuttable(self.cdb, deck))
        result = {"changes": [{"cut": pet, "add": "Thieves' Guild Enforcer", "why": "x"}]}
        _, applied, rejected = curate.apply_changes(self.cdb, self.st["info"], deck, self.st["pool"], result, [], 2, 25.0)
        self.assertEqual(applied, [])
        self.assertIn("pet card", rejected[0]["reason"])


    def test_claude_passes_refuse_never_cards(self):
        pet = self.legal_pet()
        cut = next(e["name"] for e in self.st["deck"] if e["name"] in designer.cuttable(self.cdb, self.st["deck"]))
        result = {"changes": [{"cut": cut, "add": pet, "kind": "engine", "lever": "enable", "why": "x"}], "notes": []}
        _, applied, rejected = curate.apply_changes(self.cdb, self.st["info"], self.st["deck"], self.st["pool"],
                                                    result, [], 2, 25.0, never={pet})
        self.assertEqual(applied, [])
        self.assertIn("never-play", rejected[0]["reason"])
        state = dict(self.st, creativity=2, deck_brief={"never": [pet]})
        _, applied, rejected = designer.apply_design(self.cdb, state, result)
        self.assertEqual(applied, [])
        self.assertIn("never-play", rejected[0]["reason"])


if __name__ == "__main__":
    unittest.main()


class BriefPicks(unittest.TestCase):
    """force_cards for the design brief's picks: big moments, twist cards and flavor anchors."""
    def setUp(self):
        self.cdb = helpers.cdb()
        self.st = helpers.precon_state()

    def force(self, names, never=()):
        picks = [{"name": n, "label": "big moment", "why": "Big moment: x"} for n in names]
        return deckbrief.force_cards(self.cdb, self.st["info"], self.st["deck"], self.st["pool"], picks, 2, 25.0,
                                     never=never, lands_and_wipes=True)

    def test_a_never_play_card_is_skipped_with_a_note(self):
        deck, notes, refused = self.force(["Drana, Liberator of Malakir"], never={"Drana, Liberator of Malakir"})
        self.assertNotIn("Drana, Liberator of Malakir", {d["name"] for d in deck})
        self.assertIn("never-play", notes[0])
        self.assertEqual(refused[0]["card"], "Drana, Liberator of Malakir")

    def test_a_board_wipe_and_a_land_can_be_picked(self):
        lands = sum(d["qty"] for d in self.st["deck"] if d["slot"] == "land")
        deck, notes, refused = self.force(["Crux of Fate", "Crypt of Agadeem"])
        by = {d["name"]: d for d in deck}
        self.assertEqual((notes, refused), ([], []))
        self.assertTrue(by["Crux of Fate"]["pet"] and by["Crypt of Agadeem"]["pet"])
        self.assertEqual(by["Crypt of Agadeem"]["slot"], "land")
        self.assertEqual(sum(d["qty"] for d in deck if d["slot"] == "land"), lands)  # it took a basic's place
        self.assertEqual(sum(d["qty"] for d in deck), sum(d["qty"] for d in self.st["deck"]))

    def test_the_commander_named_as_a_pick_is_already_there(self):
        deck, notes, refused = self.force(["Anowon, the Ruin Thief"])
        self.assertEqual((notes, refused), ([], []))
        self.assertEqual([d["name"] for d in deck], [d["name"] for d in self.st["deck"]])
