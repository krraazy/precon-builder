"""Card art: the index, the best-fit pick and its reasons, the player's picks, and the decklist export."""
import json
import os
import sqlite3
import tempfile
import unittest

from pcb import art, builder, taste
from tests import helpers

TIDUS = "Tidus, Yuna's Guardian"


def scry(oracle_id, name, set_code, number, released, illus, artist="Someone", set_type="expansion", **kw):
    """A minimal Scryfall card object."""
    c = {"id": "%s-%s" % (set_code, number), "oracle_id": oracle_id, "name": name, "set": set_code,
         "set_name": kw.pop("set_name", set_code.upper() + " set"), "set_type": set_type, "collector_number": number,
         "released_at": released, "artist": artist, "illustration_id": illus, "frame": "2015", "border_color": "black",
         "lang": "en", "games": ["paper"], "highres_image": True,
         "image_uris": {"normal": "https://cards.scryfall.io/normal/front/x/y/%s-%s.jpg" % (set_code, number)}}
    c.update(kw)
    return c


FAMILIES = {"fin": "fin", "fic": "fin", "sld": "sld", "c21": "c21", "m10": "m10", "ltr": "ltr"}


class ArtFixture(unittest.TestCase):
    """A throwaway arts.db: Tidus and Sol Ring printings, and one precon that used a Final Fantasy Sol Ring."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "arts.db")
        self.tidus = helpers.card(TIDUS)
        self.sol = helpers.card("Sol Ring")
        self.forest = helpers.card("Forest")
        t, s, f = self.tidus["oracle_id"], self.sol["oracle_id"], self.forest["oracle_id"]
        cards = [
            scry(t, TIDUS, "fic", "1", "2025-06-13", "tidus-art", artist="Tetsuya Nomura", set_name="Final Fantasy Commander"),
            scry(s, "Sol Ring", "c21", "263", "2021-04-23", "sol-c21"),
            scry(s, "Sol Ring", "fic", "359", "2025-06-13", "sol-fic", set_name="Final Fantasy Commander"),
            scry(s, "Sol Ring", "ltr", "400", "2025-09-01", "sol-ltr", set_name="Lord of the Rings"),  # newest
            scry(s, "Sol Ring", "sld", "1011", "2025-10-01", "sol-sld", set_type="box", set_name="Secret Lair Drop"),
            scry(s, "Sol Ring", "m10", "9", "2009-07-17", "sol-artist", artist="Tetsuya Nomura"),
            scry(f, "Forest", "fin", "300", "2025-06-13", "forest-fin", set_name="Final Fantasy",
                 flavor_text="The guardians walk where Tidus once played."),
            scry(f, "Forest", "ltr", "301", "2025-09-01", "forest-ltr", set_name="Lord of the Rings"),
            # never offered: digital, Japanese, gold-bordered, art series
            scry(s, "Sol Ring", "m10", "90", "2009-07-17", "x1", digital=True),
            scry(s, "Sol Ring", "m10", "91", "2009-07-17", "x2", lang="ja"),
            scry(s, "Sol Ring", "m10", "92", "2009-07-17", "x3", border_color="gold"),
            scry(s, "Sol Ring", "m10", "93", "2009-07-17", "x4", layout="art_series"),
        ]
        con = sqlite3.connect(self.path)
        con.executescript(art.SCHEMA)
        con.executemany("INSERT INTO arts VALUES (%s)" % ",".join("?" * len(art.COLUMNS)),
                        [art.row_from_scryfall(c, FAMILIES) for c in cards if art.eligible(c)])
        self.precon_rows = [("CounterBlitz", "Counter Blitz (FINAL FANTASY X)", json.dumps([TIDUS]), "commander", t,
                             "tidus-art", "FIC", "1"),
                            ("CounterBlitz", "Counter Blitz (FINAL FANTASY X)", json.dumps([TIDUS]), "main", s,
                             "sol-fic", "FIC", "359")]
        con.commit()
        con.close()
        self.index = art.ArtIndex(self.path)
        self.info = {"card": self.tidus, "partner": None, "names": [TIDUS], "mechanics": []}

    def tearDown(self):
        self.tmp.cleanup()

    def add_precon(self):
        con = sqlite3.connect(self.path)
        con.executemany("INSERT INTO precon_arts VALUES (?,?,?,?,?,?,?,?)", self.precon_rows)
        con.commit()
        con.close()

    def deck(self, *cards):
        return [(c["name"], c["oracle_id"]) for c in cards]


class Filtering(ArtFixture):
    def test_only_english_paper_real_cards(self):
        ids = {p["illustration_id"] for p in self.index.printings(self.sol["oracle_id"])}
        self.assertEqual(ids, {"sol-c21", "sol-fic", "sol-ltr", "sol-sld", "sol-artist"})

    def test_set_family_is_the_root_parent(self):
        fam = art.set_families([{"code": "fin"}, {"code": "fic", "parent_set_code": "fin"},
                                {"code": "pfic", "parent_set_code": "fic"}])
        self.assertEqual(fam, {"fin": "fin", "fic": "fin", "pfic": "fin"})

    def test_double_faced_cards_use_the_front_face(self):
        c = scry("o", "A // B", "m10", "1", "2009-07-17", None, card_faces=[
            {"illustration_id": "front", "image_uris": {"normal": "https://cards.scryfall.io/front.jpg"}},
            {"illustration_id": "back", "image_uris": {"normal": "https://cards.scryfall.io/back.jpg"}}])
        del c["image_uris"]
        p = art.printing(art.row_from_scryfall(c, {}))
        self.assertEqual((p["illustration_id"], p["image"]), ("front", "https://cards.scryfall.io/front.jpg"))


class BestFit(ArtFixture):
    def test_wotc_precon_printing_wins_and_says_so(self):
        self.add_precon()
        arts = art.pick_deck(self.index, self.info, self.deck(self.sol))
        self.assertEqual(arts[TIDUS]["illustration_id"], "tidus-art")
        self.assertEqual(arts["Sol Ring"]["illustration_id"], "sol-fic")
        self.assertIn("The art WotC printed in Counter Blitz (FINAL FANTASY X)", arts["Sol Ring"]["reasons"])

    def test_precon_art_exports_the_precons_own_printing(self):
        """Same illustration as a collector's printing: the decklist should name the precon's printing."""
        self.precon_rows[1] = self.precon_rows[1][:5] + ("sol-c21", "ZNC", "120")
        self.add_precon()
        arts = art.pick_deck(self.index, self.info, self.deck(self.sol))
        sol = arts["Sol Ring"]
        self.assertEqual((sol["illustration_id"], sol["set_code"], sol["collector_number"]), ("sol-c21", "ZNC", "120"))
        line = builder.to_text({"info": self.info, "deck": [{"qty": 1, "name": "Sol Ring"}]}, arts).split("\n")[1]
        self.assertEqual(line, "1 Sol Ring (ZNC) 120")

    def test_commanders_set_beats_a_newer_printing(self):
        arts = art.pick_deck(self.index, self.info, self.deck(self.sol))
        self.assertEqual(arts["Sol Ring"]["illustration_id"], "sol-fic")
        self.assertIn("Printed in Final Fantasy Commander, the commander's set", arts["Sol Ring"]["reasons"])

    def test_same_universe_counts_and_flavor_text_is_quoted_as_fact(self):
        arts = art.pick_deck(self.index, self.info, self.deck(self.forest))
        self.assertEqual(arts["Forest"]["illustration_id"], "forest-fin")
        self.assertIn("From the same universe as the commander (Final Fantasy)", arts["Forest"]["reasons"])
        self.assertIn("Flavor text mentions Tidus", arts["Forest"]["reasons"])

    def test_same_artist_is_a_tiebreak_not_a_trump(self):
        ranked = art.rank(self.index.printings(self.sol["oracle_id"]),
                          art.make_context(self.info, self.index.printings(self.tidus["oracle_id"])[0]),
                          card_name="Sol Ring")
        by = {p["illustration_id"]: p for p in ranked}
        self.assertIn("Same artist as Tidus (Tetsuya Nomura)", by["sol-artist"]["reasons"])
        self.assertEqual(ranked[0]["illustration_id"], "sol-fic")

    def test_grab_bag_sets_get_no_same_set_credit(self):
        sld_cmdr = {"set_code": "SLD", "set_family": "SLD", "set_type": "box", "artist": "x", "scryfall_id": "z"}
        ranked = art.rank(self.index.printings(self.sol["oracle_id"]), art.make_context(self.info, sld_cmdr))
        sld = next(p for p in ranked if p["set_code"] == "SLD")
        self.assertFalse(any("commander's set" in r for r in sld["reasons"]))

    def test_without_any_signal_the_newest_printing_wins(self):
        info = {"card": dict(self.tidus, set_code=None), "partner": None, "names": [TIDUS], "mechanics": []}
        ranked = art.rank(self.index.printings(self.sol["oracle_id"]), art.make_context(info))
        self.assertEqual(ranked[0]["illustration_id"], "sol-sld")
        self.assertEqual(ranked[0]["reasons"], ["Newest high-quality printing"])


class PlayerPicks(ArtFixture):
    def test_players_earlier_pick_beats_everything(self):
        self.add_precon()
        t = taste.Taste(os.path.join(self.tmp.name, "taste.jsonl"))
        c21 = next(p for p in self.index.printings(self.sol["oracle_id"]) if p["set_code"] == "C21")
        t.record_art("Someone else", "Sol Ring", c21)
        arts = art.pick_deck(self.index, self.info, self.deck(self.sol), taste=t)
        self.assertEqual(arts["Sol Ring"]["illustration_id"], "sol-c21")
        self.assertEqual(arts["Sol Ring"]["reasons"][0], "Your pick from an earlier deck")
        # reloads from disk; art events don't disturb card affinity
        again = taste.Taste(os.path.join(self.tmp.name, "taste.jsonl"))
        self.assertEqual(again.art_picks(), {"Sol Ring": "sol-c21"})
        self.assertEqual(again.artist_counts()["Someone"], 1)
        self.assertEqual(again.affinity("Sol Ring"), 0)

    def test_chosen_art_is_kept(self):
        ltr = next(p for p in self.index.printings(self.sol["oracle_id"]) if p["set_code"] == "LTR")
        arts = art.pick_deck(self.index, self.info, self.deck(self.sol), chosen={"Sol Ring": ltr})
        self.assertEqual(arts["Sol Ring"]["illustration_id"], "sol-ltr")

    def test_no_index_keeps_only_what_was_chosen(self):
        missing = art.ArtIndex(os.path.join(self.tmp.name, "nope.db"))
        self.assertFalse(missing.available())
        self.assertEqual(art.pick_deck(missing, self.info, self.deck(self.sol)), {})
        ltr = next(p for p in self.index.printings(self.sol["oracle_id"]) if p["set_code"] == "LTR")
        self.assertEqual(art.pick_deck(missing, self.info, self.deck(self.sol), chosen={"Sol Ring": ltr}),
                         {"Sol Ring": ltr})


class Export(ArtFixture):
    def test_decklist_pins_the_printing(self):
        arts = art.pick_deck(self.index, self.info, self.deck(self.sol))
        deck = [{"name": "Sol Ring", "qty": 1}, {"name": "Island", "qty": 9}]
        text = builder.to_text({"info": self.info, "deck": deck}, arts)
        self.assertEqual(text.splitlines(), ["1 %s (FIC) 1" % TIDUS, "1 Sol Ring (FIC) 359", "9 Island"])
        self.assertEqual(builder.to_text({"info": self.info, "deck": deck}).splitlines()[1], "1 Sol Ring")

    def test_badges(self):
        p = {"border_color": "borderless", "frame_effects": ["showcase"], "full_art": 1, "frame": "1997"}
        self.assertEqual(art.badges(p), ["borderless", "showcase", "retro frame"])


class AppFlow(ArtFixture):
    """api_arts / api_art against a hand-made build state (no EDHREC needed)."""

    @classmethod
    def setUpClass(cls):
        os.environ["PCB_NO_VENV"] = "1"
        import app
        cls.app = app

    def setUp(self):
        super().setUp()
        self.add_precon()
        a = self.app
        self._saved = (a.ARTS, a.TASTE, a.build_payload, a.prefetch_images)
        a.ARTS = self.index
        a.TASTE = taste.Taste(os.path.join(self.tmp.name, "taste.jsonl"))
        a.build_payload = lambda build_id, state: state
        a.prefetch_images = lambda urls: None
        import threading
        deck = [{"name": c["name"], "qty": 1, "slot": "ramp", "card": c, "score": 1, "why": ""}
                for c in (self.sol, self.forest)]
        self.state = {"info": self.info, "deck": deck, "arts": {}, "art_mine": set(), "lock": threading.Lock()}
        a.refresh_arts(self.state)
        a.BUILDS["t"] = self.state

    def tearDown(self):
        self.app.ARTS, self.app.TASTE, self.app.build_payload, self.app.prefetch_images = self._saved
        self.app.BUILDS.pop("t", None)
        super().tearDown()

    def test_picker_lists_every_art_best_first(self):
        out = self.app.api_arts({"build_id": "t", "name": "Sol Ring"})
        self.assertEqual(out["source"], "index")
        self.assertEqual(len(out["printings"]), 5)
        self.assertTrue(out["printings"][0]["best"] and out["printings"][0]["current"])
        self.assertEqual(out["printings"][0]["set"], "FIC")

    def test_picking_a_card_art_is_remembered(self):
        st = self.app.api_art({"build_id": "t", "name": "Sol Ring", "id": "ltr-400"})
        self.assertEqual(st["arts"]["Sol Ring"]["set_code"], "LTR")
        self.assertIn("Sol Ring", st["art_mine"])
        self.assertEqual(self.app.TASTE.art_picks(), {"Sol Ring": "sol-ltr"})
        st = self.app.api_art({"build_id": "t", "name": "Sol Ring", "reset": True})
        self.assertNotIn("Sol Ring", st["art_mine"])
        # back to auto, which now remembers the player liked the LTR art
        self.assertEqual(st["arts"]["Sol Ring"]["set_code"], "LTR")

    def test_changing_the_commanders_art_rematches_auto_picks_only(self):
        con = sqlite3.connect(self.path)
        con.execute("DELETE FROM precon_arts")
        con.executemany("INSERT INTO arts VALUES (%s)" % ",".join("?" * len(art.COLUMNS)), [art.row_from_scryfall(
            scry(self.tidus["oracle_id"], TIDUS, "ltr", "1", "2025-09-01", "tidus-ltr", set_name="Lord of the Rings"),
            FAMILIES)])
        con.commit()
        con.close()
        self.state["arts"], self.state["art_mine"] = {}, set()
        self.app.refresh_arts(self.state)
        self.assertEqual(self.state["arts"]["Forest"]["set_code"], "FIN")
        self.app.api_art({"build_id": "t", "name": TIDUS, "id": "ltr-1"})
        self.assertEqual(self.state["arts"]["Forest"]["set_code"], "LTR")  # followed the commander's new set
        self.assertEqual(self.state["arts"]["Sol Ring"]["set_code"], "LTR")

    def test_unknown_printing_is_refused(self):
        with self.assertRaises(ValueError):
            self.app.api_art({"build_id": "t", "name": "Sol Ring", "id": "fin-300"})


if __name__ == "__main__":
    unittest.main()
