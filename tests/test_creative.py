import collections
import unittest
from unittest import mock

from pcb import builder, creative, engine
from tests import helpers


def build(name, theme=None, level=2, taste=None):
    cdb, model = helpers.cdb(), helpers.model()
    info = builder.analyze_commander(cdb, name)
    builder.resolve_theme(cdb, info, theme)
    skel = builder.make_skeleton(model, info, theme)
    pool = builder.candidate_pool(cdb, model, info, theme)
    proven = builder.fill_deck(cdb, model, info, skel, pool)
    deck = creative.apply_creativity(info, proven, pool, engine.read_engine(info), level, taste)
    return info, proven, deck


class Creativity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info, cls.proven, cls.deck = build("Anowon, the Ruin Thief")

    def test_level0_changes_no_cards(self):
        _, proven, deck = build("Anowon, the Ruin Thief", level=0)
        self.assertEqual([d["name"] for d in deck], [d["name"] for d in proven])
        self.assertEqual([d["why"] for d in deck], [d["why"] for d in proven])  # reasons untouched too
        self.assertTrue(all(d["tag"] == "proven" and d["label"] for d in deck))

    def test_level2_keeps_the_skeleton(self):
        cdb = helpers.cdb()
        self.assertEqual(sum(d["qty"] for d in self.deck), 99)
        self.assertEqual(creative.role_counts(cdb, self.deck), creative.role_counts(cdb, self.proven))
        lands = lambda deck: sum(d["qty"] for d in deck if d["slot"] == "land")  # noqa: E731
        self.assertEqual(lands(self.deck), lands(self.proven))
        names = [d["name"] for d in self.deck if "Basic" not in (d["card"].get("type_line") or "")]
        self.assertEqual([n for n, k in collections.Counter(names).items() if k > 1], [])
        ci = set(self.info["color_identity"])
        self.assertTrue(all(set(d["card"].get("color_identity") or "") <= ci for d in self.deck))

    def test_level2_budget_and_reasons(self):
        tags = collections.Counter(d["tag"] for d in self.deck)
        self.assertLessEqual(tags["engine"], 7)
        self.assertLessEqual(tags["spice"], 5)
        for d in self.deck:
            if d["tag"] != "proven":
                self.assertTrue(d["replaced"] and d["why"] and d["label"], d["name"])

    def test_anowon_finds_the_creative_picks(self):
        names = {d["name"] for d in self.deck}
        self.assertIn("Blackblade Reforged", names)
        eng = engine.read_engine(self.info)
        picked_levers = {h["lever"] for d in self.deck if d["tag"] != "proven" for h in engine.card_levers(d["card"], eng)}
        self.assertIn("second_axis", picked_levers)  # a second clock (Quietus Spike / Scytheclaw style)

    def test_revert_restores_the_replaced_card(self):
        pick = next(d for d in self.deck if d["tag"] == "engine")
        pool = builder.candidate_pool(helpers.cdb(), helpers.model(), self.info)
        back = creative.revert(self.deck, {pick["name"]}, pool)
        names = {d["name"] for d in back}
        self.assertNotIn(pick["name"], names)
        self.assertIn(pick["replaced"], names)
        self.assertEqual(sum(d["qty"] for d in back), 99)

    def test_taste_pulls_a_liked_card_in(self):
        class Likes:
            def affinity(self, name):
                return 0.9 if name == "Quietus Spike" else 0

        with mock.patch.dict(builder.WEIGHTS, {"web": 0.0}):  # the web alone picks Quietus Spike for Anowon now
            _, _, plain = build("Anowon, the Ruin Thief")
            self.assertNotIn("Quietus Spike", {d["name"] for d in plain})
            _, _, deck = build("Anowon, the Ruin Thief", taste=Likes())
        self.assertIn("Quietus Spike", {d["name"] for d in deck})

    def test_game_changer_cap(self):
        """At bracket 3 (max 3), picks never add a Game Changer to a deck that already has 3."""
        cdb, model = helpers.cdb(), helpers.model()
        info = builder.analyze_commander(cdb, "Anowon, the Ruin Thief")
        builder.resolve_theme(cdb, info, None)
        pool = builder.candidate_pool(cdb, model, info, None, 3, 25.0)
        proven = builder.fill_deck(cdb, model, info, builder.make_skeleton(model, info, None), pool, 3)
        eng = engine.read_engine(info)
        free = creative.apply_creativity(info, proven, pool, eng, 3)
        star = next(d["name"] for d in free if d["tag"] == "engine")
        for e in pool:  # pretend the top engine pick is a Game Changer, and the deck is already at the cap
            if e["name"] == star:
                e["card"] = dict(e["card"], game_changer=1)
        capped = [dict(d, card=dict(d["card"], game_changer=1)) if i < 3 else d for i, d in enumerate(proven)]
        gcs = lambda deck: sum(1 for d in deck if d["card"].get("game_changer"))  # noqa: E731
        self.assertGreaterEqual(gcs(capped), 3)
        deck = creative.apply_creativity(info, capped, pool, eng, 3, max_gc=3)
        self.assertNotIn(star, {d["name"] for d in deck})
        self.assertLessEqual(gcs(deck), gcs(capped))
        if gcs(proven) < 3:  # room left: allowed
            self.assertIn(star, {d["name"] for d in creative.apply_creativity(info, proven, pool, eng, 3, max_gc=3)})

    def test_parse_level(self):
        self.assertEqual(creative.parse_level("3"), 3)
        self.assertEqual(creative.parse_level(None), creative.DEFAULT_LEVEL)
        self.assertEqual(creative.parse_level(9), creative.DEFAULT_LEVEL)


if __name__ == "__main__":
    unittest.main()
