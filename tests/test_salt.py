"""pcb.salt: EDHREC's salt survey as a report line. Offline: the scores are faked."""
import unittest
from unittest import mock

from pcb import salt
from tests import helpers

FAKE = {"Grave Pact": 2.01, "Sheoldred, the Apocalypse": 2.28, "Tergrid, God of Fright": 2.81, "Rhystic Study": 1.9}


def entry(name):
    return {"name": name, "slot": "synergy", "card": helpers.card(name)}


@mock.patch.object(salt, "scores", return_value=FAKE)
class Salt(unittest.TestCase):
    def test_cards_at_or_over_two_are_listed_saltiest_first(self, _):
        deck = [entry("Grave Pact"), entry("Sheoldred, the Apocalypse"), entry("Rhystic Study"), entry("Sol Ring")]
        self.assertEqual([c["name"] for c in salt.salty(deck)], ["Sheoldred, the Apocalypse", "Grave Pact"])

    def test_a_double_faced_card_matches_by_its_front_name(self, _):
        out = salt.salty([entry("Tergrid, God of Fright // Tergrid's Lantern")])
        self.assertEqual(out, [{"name": "Tergrid, God of Fright // Tergrid's Lantern", "salt": 2.81}])

    def test_the_line_names_them_and_says_what_salt_is(self, _):
        line = salt.line([entry("Grave Pact"), entry("Sol Ring")])
        self.assertIn("Grave Pact 2.0", line)
        self.assertIn("not a ban list", line)

    def test_a_clean_deck_says_so(self, _):
        self.assertIn("no card", salt.line([entry("Sol Ring")]))


class Data(unittest.TestCase):
    def test_no_data_means_no_line(self):
        with mock.patch.object(salt, "scores", return_value={}):
            self.assertIsNone(salt.line([entry("Grave Pact")]))

    def test_a_failed_fetch_falls_back_to_the_cached_page(self):
        page = {"container": {"json_dict": {"cardlists": [{"cardviews": [{"name": "Stasis", "salt": 3.05}]}]}}}
        salt.scores.cache_clear()
        try:
            with mock.patch.object(salt.net, "get_json", side_effect=RuntimeError("offline")), \
                    mock.patch.object(salt, "_cached", return_value=page):
                self.assertEqual(salt.scores(), {"Stasis": 3.05})
        finally:
            salt.scores.cache_clear()


if __name__ == "__main__":
    unittest.main()
