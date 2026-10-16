"""pcb.designbrief: the brief the player reads and edits before Design mode picks cards. Offline."""
import unittest

from pcb import designbrief
from tests import helpers

RAW = {"main_plan": "  Rogues connect, every hit mills, and milled creatures refill the hand.  ",
       "twists": [{"how": "Deck them with a huge mill turn.", "story": {"claim": "Anowon loots ruins.",
                                                                        "label": "model-recall"},
                   "reuses": ["rogues"], "cards": ["Maddening Cacophony", "Not A Real Card"]}],
       "big_moments": [{"card": "Thieves' Guild Enforcer", "why": "deathtouch and a mill engine"},
                       {"card": "thieves' guild enforcer", "why": "the same card twice"}],
       "anchors": [{"card": "Nissa, Vastwood Seer", "lore": {"claim": "Zendikar's protector.",
                                                              "label": "model-recall"}}]}


class Normalize(unittest.TestCase):
    def test_cleans_text_finds_real_cards_and_lists_the_rest(self):
        b, notes = designbrief.normalize(RAW, helpers.cdb())
        self.assertEqual(b["main_plan"], "Rogues connect, every hit mills, and milled creatures refill the hand.")
        self.assertEqual(b["twists"][0]["cards"], ["Maddening Cacophony"])
        self.assertEqual([m["card"] for m in b["big_moments"]], ["Thieves' Guild Enforcer"])  # one copy
        self.assertEqual(b["anchors"][0]["lore"], {"claim": "Zendikar's protector.", "label": "model-recall"})
        self.assertTrue(any("Not A Real Card" in n for n in notes))

    def test_zero_twists_is_fine_and_caps_hold(self):
        many = dict(RAW, twists=[], big_moments=[{"card": n, "why": "w"} for n in
                                                 ("Sol Ring", "Arcane Signet", "Mind Stone", "Fellwar Stone")],
                    anchors=[{"card": "Sol Ring", "lore": "a plain string reason"}] * 9)
        b, _ = designbrief.normalize(many, helpers.cdb())
        self.assertEqual(b["twists"], [])
        self.assertEqual(len(b["big_moments"]), designbrief.MAX_MOMENTS)
        self.assertEqual(b["anchors"][0]["lore"], {"claim": "a plain string reason", "label": "player"})
        self.assertLessEqual(len(b["anchors"]), designbrief.MAX_ANCHORS)

    def test_hand_written_shapes_from_the_cli_are_accepted_or_noted(self):
        b, notes = designbrief.normalize({"main_plan": "p", "big_moments": ["Sol Ring", 7],
                                          "anchors": ["Guul Draz Assassin"],
                                          "twists": [{"how": "Mill them out.", "cards": "Maddening Cacophony, Sol Ring"},
                                                     {"how": "", "cards": ["Mind Stone"]}]}, helpers.cdb())
        self.assertEqual([m["card"] for m in b["big_moments"]], ["Sol Ring"])
        self.assertEqual(b["anchors"][0]["card"], "Guul Draz Assassin")
        self.assertEqual(b["twists"][0]["cards"], ["Maddening Cacophony", "Sol Ring"])
        self.assertEqual(len(b["twists"]), 1)
        self.assertTrue(any("twist" in n.lower() and "how" in n for n in notes), notes)
        self.assertTrue(any("7" in n for n in notes), notes)

    def test_names_with_commas_survive_splitting(self):
        raw = {"twists": [{"how": "x", "cards": "Drana, Liberator of Malakir, Maddening Cacophony, Sol Ring"}]}
        b, notes = designbrief.normalize(raw, helpers.cdb())
        self.assertEqual(b["twists"][0]["cards"], ["Drana, Liberator of Malakir", "Maddening Cacophony", "Sol Ring"])
        frag = {"twists": [{"how": "x", "cards": ["Drana", "Liberator of Malakir", "Mind Stone"]}]}
        b, notes = designbrief.normalize(frag, helpers.cdb())  # pieces of one name, as an old editor sent them
        self.assertEqual(b["twists"][0]["cards"], ["Drana, Liberator of Malakir", "Mind Stone"])
        self.assertEqual(notes, [])

    def test_a_double_faced_card_never_swallows_the_next_card(self):
        for cards in ("Brazen Borrower // Petty Theft, Maddening Cacophony, Mind Stone",
                      ["Brazen Borrower // Petty Theft", "Maddening Cacophony", "Mind Stone"],
                      ["Brazen Borrower", "Maddening Cacophony", "Mind Stone"]):
            b, notes = designbrief.normalize({"twists": [{"how": "x", "cards": cards}]}, helpers.cdb())
            self.assertEqual(b["twists"][0]["cards"], ["Brazen Borrower // Petty Theft", "Maddening Cacophony",
                                                       "Mind Stone"], cards)

    def test_two_cards_in_two_fields_stay_two_cards(self):
        b, _ = designbrief.normalize({"twists": [{"how": "x", "cards": ["Dack Fayden", "Helping Hand"]}]},
                                     helpers.cdb())
        self.assertEqual(b["twists"][0]["cards"], ["Dack Fayden", "Helping Hand"])

    def test_garbage_gives_an_empty_brief(self):
        b, notes = designbrief.normalize("nope", helpers.cdb())
        self.assertEqual(b, designbrief.empty())
        self.assertEqual(notes, [])


class FromIdentity(unittest.TestCase):
    def test_takes_the_chosen_directions_brief(self):
        ident = {"directions": {"chosen": "B", "A": {"main_plan": "A plan"}, "B": dict(RAW, main_plan="B plan"),
                                "C": {}}}
        b = designbrief.from_identity(ident)
        self.assertEqual(b["main_plan"], "B plan")
        self.assertEqual(b["big_moments"][0]["card"], "Thieves' Guild Enforcer")

    def test_an_old_build_has_an_empty_brief(self):
        self.assertEqual(designbrief.from_identity({"directions": {"C": {"summary": "s"}}}), designbrief.empty())


class Uses(unittest.TestCase):
    def test_picks_are_moments_then_twist_cards_then_anchors_once_each(self):
        b, _ = designbrief.normalize(dict(RAW, anchors=RAW["anchors"] + [{"card": "Thieves' Guild Enforcer",
                                                                         "lore": "x"}]), helpers.cdb())
        picks = designbrief.picks(b)
        self.assertEqual([(p["name"], p["label"]) for p in picks],
                         [("Thieves' Guild Enforcer", "big moment"), ("Maddening Cacophony", "twist"),
                          ("Nissa, Vastwood Seer // Nissa, Sage Animist", "flavor anchor")])
        self.assertTrue(all(p["why"] for p in picks))

    def test_prompt_lines_say_everything_and_nothing_when_empty(self):
        b, _ = designbrief.normalize(RAW, helpers.cdb())
        text = "\n".join(designbrief.lines(b))
        for s in ("Main plan", "Twist", "Big moment", "Flavor anchor", "Maddening Cacophony"):
            self.assertIn(s, text)
        self.assertIn("No twist", "\n".join(designbrief.lines(dict(b, twists=[]))))
        self.assertEqual(designbrief.lines(designbrief.empty()), [])


if __name__ == "__main__":
    unittest.main()
