"""pcb/audit/names.py: decklist text -> cards, exactly or not at all."""
import unittest
from unittest import mock

from pcb import net
from pcb.audit import names
from tests import helpers

HEAD = "Commander\n1 Teysa Karlov\n\nDeck\n"


def read(text, **k):
    return names.read(helpers.cdb(), text, **k)


class Names(unittest.TestCase):
    def setUp(self):
        for fn in ("get_json", "post_json"):
            p = mock.patch.object(net, fn, side_effect=AssertionError("the audit must not look names up online"))
            p.start()
            self.addCleanup(p.stop)

    def test_reskins(self):
        d = read(HEAD + "1 Barrow-Downs (LTC) 358\n1 Croft Manor")
        self.assertEqual([e.card["name"] for e in d.entries], ["Bojuka Bog", "Command Tower"])
        self.assertEqual(d.entries[0].written, "Barrow-Downs")

    def test_line_formats(self):
        for line in ("1 Sol Ring", "1x Sol Ring", "Sol Ring", "1 Sol Ring (FIC) 359 *F*", "1x Sol Ring [Ramp]",
                     "1 Sol Ring #ramp", "1 sol ring", "- 1 Sol Ring", "1x Sol Ring (fic) 359 [Ramp] ^Have,#37d67a^"):
            self.assertEqual([(e.card["name"], e.qty) for e in read(HEAD + line).entries], [("Sol Ring", 1)], line)

    def test_the_printing_each_line_names(self):
        d = read("Commander\n1 Teysa Karlov (RNA) 212 *F*\n\nDeck\n1 Sol Ring (FIC) 359 *F* [Ramp]\n"
                 "1x Arcane Signet (plst) ELD-331 ^Have,#37d67a^\n1 Barrow-Downs (LTC) 358 #Land\n1 Mind Stone\n"
                 "1 Fellwar Stone (C21)\n1 Sol Ring (C21) 263\n")
        got = {c["name"]: d.printings.get(c["oracle_id"]) for c in d.commanders + [e.card for e in d.entries]}
        self.assertEqual(got, {"Teysa Karlov": {"set": "RNA", "number": "212"},
                               "Sol Ring": {"set": "FIC", "number": "359"},  # the first one listed
                               "Arcane Signet": {"set": "PLST", "number": "ELD-331"},
                               "Bojuka Bog": {"set": "LTC", "number": "358"},  # a reskin's own printing
                               "Mind Stone": None, "Fellwar Stone": None})  # a set alone names no printing

    def test_double_faced_spellings(self):
        full = "Witch Enchanter // Witch-Blessed Meadow"
        for s in (full, full.replace("//", "/"), "Witch Enchanter"):
            self.assertEqual(read(HEAD + "1 " + s).entries[0].card["name"], full, s)

    def test_names_with_numbers_and_accents_and_curly_quotes(self):
        d = read(HEAD + "1 Troll of Khazad-dum\n1 Ashnod’s Altar\n1 1996 World Champion")
        self.assertEqual([e.card["name"] for e in d.entries][:2], ["Troll of Khazad-dûm", "Ashnod's Altar"])
        self.assertEqual(len(d.entries) + len(d.unresolved), 3)

    def test_sideboard_and_maybeboard_are_ignored(self):
        d = read(HEAD + "1 Sol Ring\n\nSideboard\n1 Opt\n\nMaybeboard (2)\n1 Ponder\nSB: 1 Duress")
        self.assertEqual([e.card["name"] for e in d.entries], ["Sol Ring"])
        self.assertEqual(d.unresolved, [])

    def test_category_headings_are_not_cards(self):
        d = read("Commander (1)\n1 Teysa Karlov\n\nCreatures (1)\n1 Blood Artist\n\n## Lands\n12 Swamp\n// notes\nTotal: 14")
        self.assertEqual([(e.card["name"], e.qty) for e in d.entries], [("Blood Artist", 1), ("Swamp", 12)])
        self.assertEqual(d.unresolved, [])

    def test_typo_is_unresolved_with_suggestions(self):
        d = read(HEAD + "1 Viscera Sear")
        self.assertEqual(d.entries, [])
        self.assertIn("Viscera Seer", d.unresolved[0].suggestions)

    def test_commander_marker_argument_and_absence(self):
        self.assertEqual(read("1 Teysa Karlov *CMDR*\n1 Sol Ring").commanders[0]["name"], "Teysa Karlov")
        self.assertEqual(read("1x Teysa Karlov [Commander{top}]\n1 Sol Ring").commanders[0]["name"], "Teysa Karlov")
        d = read("1 Teysa Karlov\n1 Sol Ring", commanders=["Teysa Karlov"])
        self.assertEqual((len(d.commanders), len(d.entries)), (1, 1))
        with self.assertRaises(names.NoCommander):
            read("1 Sol Ring")

    def test_this_apps_own_export_lists_the_commander_first(self):
        d = read("1 Teysa Karlov (RNA) 212\n1 Sol Ring\n12 Swamp")
        self.assertEqual((d.commanders[0]["name"], len(d.entries)), ("Teysa Karlov", 2))
        two = read("1 Thrasios, Triton Hero\n1 Tymna the Weaver\n1 Sol Ring\n1 Mortify")
        self.assertEqual([c["name"] for c in two.commanders], ["Thrasios, Triton Hero", "Tymna the Weaver"])

    def test_a_first_card_that_cannot_lead_the_list_is_not_assumed(self):
        for text in ("1 Teysa Karlov\n1 Counterspell", "1 Blood Artist\n1 Teysa Karlov", "4 Teysa Karlov\n1 Swamp"):
            with self.assertRaises(names.NoCommander):
                read(text)

    def test_unreadable_commander_is_an_error(self):
        with self.assertRaises(names.NoCommander) as e:
            read("1 Sol Ring", commanders=["Teysa Karlof"])
        self.assertIn("Teysa Karlov", str(e.exception))

    def test_partners(self):
        d = read("Commander\n1 Thrasios, Triton Hero\n1 Tymna the Weaver\n\nDeck\n1 Sol Ring")
        self.assertEqual(len(d.commanders), 2)

    def test_misspelled_commander_is_never_replaced(self):
        for text in ("Commander\n1 Teysa Karlof\n\nDeck\n1 Karlov of the Ghost Council\n1 Sol Ring",
                     "1 Teysa Karlof *CMDR*\n1 Karlov of the Ghost Council"):
            with self.assertRaises(names.NoCommander) as e:
                read(text)
            self.assertIn("Teysa Karlov", str(e.exception))

    def test_other_spellings_of_the_extra_boards(self):
        for h in ("Maybe Board (3)", "Side board", "Sideboard 3", "[Sideboard]", "SIDEBOARD:", "Companion"):
            d = read(HEAD + "1 Sol Ring\n\n" + h + "\n1 Opt")
            self.assertEqual([e.card["name"] for e in d.entries], ["Sol Ring"], h)
            self.assertEqual(d.unresolved, [], h)

    def test_plain_category_headings(self):
        d = read(HEAD + "Ramp\n1 Sol Ring\nCard Draw\n1 Skullclamp\nMy Pet Cards\n1 Opt\n1 Ponder\n1 Duress")
        self.assertEqual((len(d.entries), d.unresolved), (5, []))

    def test_no_blank_line_after_the_commander(self):
        d = read("Commander\n1 Teysa Karlov\n1 Sol Ring\n1 Karlov of the Ghost Council\n12 Swamp")
        self.assertEqual(([c["name"] for c in d.commanders], len(d.entries)), (["Teysa Karlov"], 3))

    def test_naming_one_commander_keeps_a_marked_partner(self):
        d = read("Commander\n1 Thrasios, Triton Hero\n1 Tymna the Weaver\n\n1 Sol Ring",
                 commanders=["Tymna the Weaver"])
        self.assertEqual({c["name"] for c in d.commanders}, {"Thrasios, Triton Hero", "Tymna the Weaver"})

    def test_background_listed_first_with_its_commander(self):
        d = read("1 Wilson, Refined Grizzly\n1 Raised by Giants\n1 Sol Ring")
        self.assertEqual(len(d.commanders), 2)

    def test_the_same_name_on_both_sides(self):
        self.assertEqual(read(HEAD + "1 Sol Ring // Sol Ring").entries[0].card["name"], "Sol Ring")

    def test_meld_cards_written_with_what_they_become(self):
        d = read(HEAD + "1 Gisela, the Broken Blade // Brisela, Voice of Nightmares\n1 Sol Ring // Opt")
        self.assertEqual([e.card["name"] for e in d.entries], ["Gisela, the Broken Blade"])
        self.assertEqual(len(d.unresolved), 1)

    def test_split_lines_of_one_card_stay_counted(self):
        self.assertEqual(sum(e.qty for e in read(HEAD + "1 Sol Ring\n1 Sol Ring").entries), 2)


if __name__ == "__main__":
    unittest.main()
