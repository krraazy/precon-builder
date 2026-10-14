"""edhrec.parse_average: the average-deck page shapes the parser accepts. Offline."""
import unittest

from pcb import edhrec


class ParseAverage(unittest.TestCase):
    def test_grouped_pairs(self):
        page = {"deck": {"cards": {"Creatures": [["Gilded Goose", 1]], "Lands": [["Forest", 12], ["Swamp", "11"]]}}}
        self.assertEqual(edhrec.parse_average(page), {"Gilded Goose": 1, "Forest": 12, "Swamp": 11})

    def test_a_list_of_lines(self):
        self.assertEqual(edhrec.parse_average({"deck": ["1 Sol Ring", "12 Forest", "not a line"]}),
                         {"Sol Ring": 1, "Forest": 12})

    def test_unknown_shapes_give_nothing(self):
        for page in ({}, {"deck": None}, {"deck": "1 Sol Ring"}, {"deck": {"cards": {"x": [["Bad", "many"]]}}}):
            with self.subTest(page=page):
                self.assertEqual(edhrec.parse_average(page), {})


if __name__ == "__main__":
    unittest.main()
