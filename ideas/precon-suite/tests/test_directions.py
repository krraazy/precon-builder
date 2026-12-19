"""pcb.directions: reading call 1's directions in the old shape (saved builds) and the new one. Offline."""
import unittest

from pcb import directions, identity
from tests import helpers


class Directions(unittest.TestCase):
    def test_old_and_new_shapes(self):
        old = {"A": {}, "B": {}, "C": {"summary": "s", "packages": ["Rogues", "theft"]}, "chosen": "C-light", "why": ""}
        self.assertEqual(directions.chosen_letter(old), "C")
        self.assertEqual(directions.package_names(directions.chosen(old)), ["Rogues", "theft"])
        new = {"A": {}, "B": {"packages": [{"id": "x", "name": "Thieves", "loop": "", "essential": True}]}, "C": {},
               "ranking": ["B", "C", "A"]}
        self.assertEqual(directions.chosen_letter(new), "B")
        self.assertEqual(directions.package_names(directions.chosen(new)), ["Thieves"])
        self.assertEqual(directions.chosen_letter(dict(new, chosen="A-light")), "A")
        self.assertEqual(directions.chosen_letter({}), "C")

    def test_creative_brief_is_the_chosen_directions(self):
        cb = directions.creative_brief(identity.normalize(helpers.FAKE_IDENTITY))
        self.assertEqual((cb["direction"], cb["summary"]), ("C", "Evasive Rogues that steal while they mill."))
        self.assertEqual([e["id"] for e in cb["essentials"]], ["heist", "mood"])
        self.assertEqual(cb["win_path"]["needs"], ["commander"])
        self.assertTrue(cb["promise"] and cb["metaphor"] and cb["distinction"])
        self.assertEqual([p["id"] for p in cb["packages"]], ["rogues", "evasion", "mill"])


if __name__ == "__main__":
    unittest.main()
