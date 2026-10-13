import collections
import unittest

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

        self.assertNotIn("Quietus Spike", {d["name"] for d in self.deck})
        _, _, deck = build("Anowon, the Ruin Thief", taste=Likes())
        self.assertIn("Quietus Spike", {d["name"] for d in deck})

    def test_parse_level(self):
        self.assertEqual(creative.parse_level("3"), 3)
        self.assertEqual(creative.parse_level(None), creative.DEFAULT_LEVEL)
        self.assertEqual(creative.parse_level(9), creative.DEFAULT_LEVEL)


if __name__ == "__main__":
    unittest.main()
