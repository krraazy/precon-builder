import functools
import math
import os
import unittest

from pcb import builder, flavor_eval as fe

HAS_ARTS = os.path.exists(fe.ARTS_DB)


@functools.lru_cache(maxsize=None)
def cdb():  # own loader: tests/helpers.py belongs to the Design-mode work in progress
    return builder.CardDB()


@functools.lru_cache(maxsize=None)
def model():
    return builder.load_model()


def card(name):
    c = cdb().find(name)
    assert c, name
    return c


def channels(r):
    return {c["channel"] for c in r["channels"]}


LATHLISS = fe.make_concept("Lathliss, Dragon Queen", sets=["FDC"], terms=["hoard", "kobold", "treasure"],
                           types=["Dragon", "Kobold"])
REFORGED = fe.make_concept("Jace, Multiverse Architect", terms=["polymorph"],
                           excluded=[{"term": "Phyrexian", "why": "Jace erased Phyrexia"},
                                     {"term": "Bolas", "why": "Jace erased Bolas"}])
ANOWON = fe.make_concept("Anowon, the Ruin Thief", families=["ZNR"], terms=["ruin", "relic", "mill"],
                         types=["Rogue", "Vampire"])


class Resonance(unittest.TestCase):
    def test_name_and_rules_channels(self):
        self.assertIn("name", channels(fe.resonance(card("Dragon's Hoard"), LATHLISS)))
        r = fe.resonance(card("Smothering Tithe"), LATHLISS, printing={})  # its rules create Treasure
        self.assertEqual(channels(r), {"rules"})
        self.assertEqual(r["score"], fe.WEIGHTS["rules"])

    def test_type_alone_is_one_channel(self):
        r = fe.resonance(card("Shivan Dragon"), LATHLISS)
        self.assertEqual(channels(r) - {"flavor_text"}, {"type"})

    def test_baggage_in_rules_text(self):
        r = fe.resonance(card("Skrelv's Hive"), REFORGED)
        self.assertEqual([b["term"] for b in r["baggage"]], ["Phyrexian"])
        self.assertLess(r["score"], 0)

    def test_pinned_printing_controls_flavor(self):
        c = card("Sol Ring")
        quoted = fe.resonance(c, LATHLISS, printing={"flavor_text": "\"Mine.\"\n—Lathliss"})
        self.assertIn("direct", channels(quoted))
        self.assertIn("speaker", channels(quoted))
        plain = fe.resonance(c, LATHLISS, printing={"flavor_text": None})
        self.assertNotIn("direct", channels(plain))

    def test_art_hits_are_a_channel(self):
        r = fe.resonance(card("Sol Ring"), LATHLISS, printing={}, art_hits={"dragon": {"Sol Ring"}})
        self.assertIn("art_tag", channels(r))

    def test_word_boundaries(self):
        concept = fe.make_concept("X", terms=["ant"])
        self.assertNotIn("name", channels(fe.resonance(card("Giant Growth"), concept, printing={})))

    @unittest.skipUnless(HAS_ARTS, "needs data/arts.db (scripts/fetch_arts.py)")
    def test_home_setting_from_first_printing(self):
        self.assertIn("home_setting", channels(fe.resonance(card("Nimana Skitter-Sneak"), ANOWON)))
        self.assertNotIn("home_setting", channels(fe.resonance(card("Sol Ring"), ANOWON)))


class Filters(unittest.TestCase):
    def test_rejects_bad_filters(self):
        for f, why in (({}, "no regex"), ({"oracle": "("}, "bad regex"), ({"name": "a" * 201}, "over")):
            with self.subTest(f=f):
                with self.assertRaises(ValueError) as cm:
                    fe.compile_filter(f)
                self.assertIn(why, str(cm.exception))


class GradeDirection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info = builder.analyze_commander(cdb(), "Anowon, the Ruin Thief")

    def test_depth_per_job_and_logged_failures(self):
        g = fe.grade_direction(cdb(), self.info, [
            {"job": "evasive_rogues", "filter": {"type": "Rogue", "oracle": "can't be blocked|flying|menace"}},
            {"job": "bolts", "filter": {"name": "^Lightning Bolt$"}},       # red: outside Anowon's colors
            {"job": "broken", "filter": {"oracle": "(("}},
        ], concept=REFORGED)
        self.assertGreater(g["jobs"]["evasive_rogues"]["depth"], 10)
        self.assertEqual(g["distinct_share"], 1.0)  # no EDHREC list given: nothing counts as a staple
        self.assertEqual(g["jobs"]["bolts"]["depth"], 0)
        self.assertEqual(g["jobs"]["broken"]["depth"], 0)
        self.assertTrue(any("broken" in x for x in g["limitations"]))
        self.assertGreaterEqual(g["pool_depth"], g["jobs"]["evasive_rogues"]["depth"])
        front = g["jobs"]["evasive_rogues"]["sample"][0]  # the most-played match is always in the front 30
        g2 = fe.grade_direction(cdb(), self.info, [{"job": "evasive_rogues", "filter": {
            "type": "Rogue", "oracle": "can't be blocked|flying|menace"}}], edhrec_top=[front])
        self.assertLess(g2["distinct_share"], 1.0)

    def test_no_valid_query(self):
        g = fe.grade_direction(cdb(), self.info, [{"job": "x", "filter": {}}])
        self.assertEqual(g["pool_depth"], 0)


class Deck(unittest.TestCase):
    def test_consistency_math(self):
        deck = [{"name": "K%d" % i, "qty": 1} for i in range(10)] + [{"name": "Island", "qty": 89}]
        want = 1 - math.comb(89, 10) / math.comb(99, 10)
        self.assertAlmostEqual(fe.consistency(deck, ["K%d" % i for i in range(10)]), round(want, 3))
        self.assertEqual(fe.consistency(deck, []), 0.0)

    def test_audit_deck_on_a_real_build(self):
        info = builder.analyze_commander(cdb(), "Anowon, the Ruin Thief")
        builder.resolve_theme(cdb(), info, None)
        skel = builder.make_skeleton(model(), info, None)
        pool = builder.candidate_pool(cdb(), model(), info)
        deck = builder.fill_deck(cdb(), model(), info, skel, pool)
        key = [e["name"] for e in deck if "Rogue" in (e["card"].get("type_line") or "")]
        a = fe.audit_deck(deck, ANOWON, key, edhrec_top=[e["name"] for e in pool[:60]])
        self.assertTrue(0 < a["coverage"] <= 1)
        self.assertGreater(a["consistency"], 0.9)  # Rogue-heavy deck: a Rogue is almost always in the first 10
        self.assertIsNotNone(a["distinct_share"])
        bad = fe.audit_deck(deck, fe.make_concept("Anowon, the Ruin Thief", excluded=["Rogue"]), [])
        self.assertFalse(bad["pass"])
        self.assertTrue(any("baggage" in r for r in bad["reasons"]))


if __name__ == "__main__":
    unittest.main()
