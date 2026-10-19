"""Discovery stage: seven pipelines, provenance, quotas, eligibility, logged failures. Offline."""
import copy
import os
import sqlite3
import tempfile
import unittest
from unittest import mock

from pcb import art, builder, discover, roles
from tests import helpers

NO_ARTS = "/nonexistent/arts.db"


def no_theme(slug, variant):
    return None


class Discover(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cdb, model = helpers.cdb(), helpers.model()
        cls.info = builder.analyze_commander(cdb, "Anowon, the Ruin Thief")
        cls.base = builder.candidate_pool(cdb, model, cls.info, None, 2, 25.0)
        cls.flavor = discover.FlavorIndex(NO_ARTS)
        cls.out = cls.run_with(helpers.FAKE_IDENTITY)

    @classmethod
    def run_with(cls, brief, **kw):
        kw.setdefault("fetch_theme", no_theme)
        info = kw.pop("info", cls.info)
        return discover.discover(helpers.cdb(), helpers.model(), info, brief, 2, 25.0, cls.flavor,
                                 base_pool=cls.base, **kw)

    def test_candidates_are_eligible_unique_nonland_with_provenance(self):
        cands = self.out["candidates"]
        self.assertLessEqual(len(cands), discover.CAP + discover.G_QUOTA)  # resilience rides on top of the cap
        self.assertEqual(len({e["name"] for e in cands}), len(cands))
        for e in cands:
            with self.subTest(card=e["name"]):
                self.assertTrue(builder.card_allowed(helpers.cdb(), e["card"], self.info, 2, 25.0))
                self.assertFalse(roles.is_land(e["card"]))
                self.assertTrue(e["pipelines"])
                self.assertTrue(set(e["card"]["color_identity"] or "") <= set("UB"))

    def test_every_pipeline_with_input_contributes(self):
        found = {p["pipeline"] for e in self.out["candidates"] for p in e["pipelines"]}
        self.assertTrue({"A", "B", "D", "E", "F"} <= found, found)

    def test_interaction_query_hits_match_the_query(self):
        d = [e for e in self.out["candidates"] if any(p["pipeline"] == "D" for p in e["pipelines"])]
        self.assertTrue(d)
        for e in d:
            self.assertRegex(e["card"]["oracle_text"], "(?i)can't be blocked")
            self.assertRegex(e["card"]["type_line"], "(?i)Rogue")

    def test_role_alternatives_cover_each_role(self):
        e_cards = [e for e in self.out["candidates"] if any(p["pipeline"] == "E" for p in e["pipelines"])]
        for role in ("ramp", "draw", "removal"):
            self.assertTrue(any(role in e["roles"] for e in e_cards), role)

    def test_bad_regexes_are_skipped_and_logged(self):
        brief = copy.deepcopy(helpers.FAKE_IDENTITY)
        brief["queries"] = [{"job": "", "pipeline": "interaction", "why": "broken", "filter": {"oracle": "("}},
                            {"job": "", "pipeline": "interaction", "why": "long", "filter": {"oracle": "a" * 201}},
                            {"job": "", "pipeline": "interaction", "why": "empty", "filter": {}}]
        out = self.run_with(brief)
        text = " ".join(out["limitations"])
        self.assertIn("doesn't compile", text)
        self.assertIn("over 200", text)
        self.assertIn("no regex", text)

    def test_nested_quantifiers_are_rejected(self):
        for pat in (r"(\w+\s?)+:", r"(a*)*b", r"(?:x+y?)+z"):
            with self.subTest(pat=pat):
                filt, err = discover.compile_filter({"oracle": pat})
                self.assertIsNone(filt)
                self.assertIn("nested", err)
        self.assertIsNotNone(discover.compile_filter({"oracle": r"(Food|Clue)+ token"})[0])

    def test_broad_query_is_capped_per_query(self):
        brief = copy.deepcopy(helpers.FAKE_IDENTITY)
        brief["queries"] = [{"job": "", "pipeline": "interaction", "why": "everything", "filter": {"oracle": "."}}]
        out = self.run_with(brief)
        self.assertLessEqual(out["counts"]["D"], discover.PER_QUERY)

    def test_flavor_query_without_arts_db_is_logged(self):
        brief = copy.deepcopy(helpers.FAKE_IDENTITY)
        brief["queries"] = [{"job": "", "pipeline": "flavor", "why": "quotes", "filter": {"flavor": "ruin"}}]
        out = self.run_with(brief)
        self.assertTrue(any("arts.db" in x for x in out["limitations"]))

    def test_theme_pages_feed_pipeline_c_and_respect_color(self):
        info = dict(self.info, themes=[{"slug": "rogues", "name": "Rogues", "decks": 100}])
        page = {"cards": {"Lightning Bolt": {"name": "Lightning Bolt", "inclusion": 0.9},
                          "Thieves' Guild Enforcer": {"name": "Thieves' Guild Enforcer", "inclusion": 0.5}}}
        out = discover.discover(helpers.cdb(), helpers.model(), info, helpers.FAKE_IDENTITY, 2, 25.0, self.flavor,
                                base_pool=self.base, fetch_theme=lambda slug, t: page)
        c = {e["name"] for e in out["candidates"] if any(p["pipeline"] == "C" for p in e["pipelines"])}
        self.assertIn("Thieves' Guild Enforcer", c)
        self.assertNotIn("Lightning Bolt", c)

    def test_theme_pipeline_reads_the_chosen_direction(self):
        info = dict(self.info, themes=[{"slug": "rogues", "name": "Rogues", "decks": 100}])
        brief = copy.deepcopy(helpers.FAKE_IDENTITY)
        brief["directions"]["chosen"] = "B"
        brief["directions"]["B"]["summary"] = "Thieves stealing."
        brief["directions"]["B"]["packages"] = [{"id": "theft", "name": "Theft", "loop": "", "essential": False}]
        brief["brief"]["secondary_themes"] = []
        out = discover.discover(helpers.cdb(), helpers.model(), info, brief, 2, 25.0, self.flavor,
                                base_pool=self.base, fetch_theme=lambda slug, t: {"cards": {}})
        self.assertTrue(any("No EDHREC theme matched" in x for x in out["limitations"]))

    def test_failed_theme_page_is_logged(self):
        info = dict(self.info, themes=[{"slug": "rogues", "name": "Rogues", "decks": 100}])
        out = discover.discover(helpers.cdb(), helpers.model(), info, helpers.FAKE_IDENTITY, 2, 25.0, self.flavor,
                                base_pool=self.base, fetch_theme=no_theme)
        self.assertTrue(any("didn't load" in x for x in out["limitations"]))

    def test_resilience_pushes_no_other_card_out(self):
        with mock.patch.object(discover, "resilience", return_value=([], [])):
            without = self.run_with(helpers.FAKE_IDENTITY)
        names = {e["name"] for e in self.out["candidates"]}
        self.assertLessEqual({e["name"] for e in without["candidates"]}, names)
        g = [p["detail"] for e in self.out["candidates"] for p in e["pipelines"] if p["pipeline"] == "G"]
        self.assertTrue(any("spares Rogues" in d for d in g), g)  # Anowon's Rogues: Kindred Dominance and the like
        self.assertEqual(self.out["counts"]["G"], len(g))
        self.assertEqual(discover.NAMES["G"], "resilience")

    def test_no_main_type_leaves_discovery_unchanged(self):
        info = dict(self.info, mechanics=[m for m in self.info["mechanics"] if not m.startswith("tribal:")])
        with mock.patch.object(discover, "resilience", return_value=([], [])):
            before = self.run_with(helpers.FAKE_IDENTITY, info=info)
        self.assertEqual(discover.main_types(info, before["candidates"]), [])
        after = self.run_with(helpers.FAKE_IDENTITY, info=info)
        self.assertEqual(after["candidates"], before["candidates"])  # so the scoring prompt stays byte-identical


class Merge(unittest.TestCase):
    def test_round_robin_gives_every_pipeline_a_share(self):
        lists = {"A": [({"name": "a%d" % i}, "") for i in range(100)],
                 "D": [({"name": "d%d" % i}, "") for i in range(300)],
                 "F": [({"name": "f%d" % i}, "") for i in range(5)]}
        out = discover.merge(lists, cap=60)
        names = [e["name"] for e in out]
        self.assertEqual(len(names), 60)
        self.assertEqual(sum(n.startswith("f") for n in names), 5)
        self.assertGreaterEqual(sum(n.startswith("a") for n in names), 27)
        self.assertGreaterEqual(sum(n.startswith("d") for n in names), 27)

    def test_provenance_keeps_every_pipeline(self):
        card = {"name": "X"}
        out = discover.merge({"A": [(card, "in 40% of decks")], "F": [(card, "flavor")]})
        self.assertEqual([p["pipeline"] for p in out[0]["pipelines"]], ["A", "F"])


def fake_arts(rows, watermark=True):
    """A temporary arts.db with (oracle_id, set_code, watermark) rows; watermark=False builds the pre-2026-10-19
    table, which has no watermark column."""
    d = tempfile.mkdtemp()
    path = os.path.join(d, "arts.db")
    con = sqlite3.connect(path)
    con.executescript(art.SCHEMA if watermark else
                      "CREATE TABLE arts (scryfall_id TEXT PRIMARY KEY, oracle_id TEXT, set_code TEXT, set_family TEXT,"
                      " set_type TEXT, released_at TEXT, flavor_text TEXT)")
    for i, (oid, set_code, mark) in enumerate(rows):
        con.execute("INSERT INTO arts (scryfall_id, oracle_id, set_code, set_family, set_type, released_at%s) "
                    "VALUES (?, ?, ?, ?, 'expansion', '2019-01-25'%s)" % ((", watermark", ", ?") if watermark else ("", "")),
                    (str(i), oid, set_code, set_code) + ((mark,) if watermark else ()))
    con.commit()
    con.close()
    return path


class Factions(unittest.TestCase):
    """Faction watermarks (guilds, clans, colleges, families, nations, Phyrexian/Mirran) from data/arts.db."""

    def test_a_cards_faction_watermarks(self):
        path = fake_arts([("a", "RNA", "orzhov"), ("a", "GK2", "orzhov"), ("b", "WAR", "azorius"),
                          ("c", "A25", "set"), ("d", "M19", None), ("e", "PRM", "fnm")])
        f = discover.FlavorIndex(path)
        self.assertEqual(f.factions("a"), {"orzhov"})
        self.assertEqual(f.factions("b"), {"azorius"})
        self.assertEqual(f.factions("c"), set())  # the set symbol, an event or a mechanic mark is no faction
        self.assertEqual(f.factions("d"), set())
        self.assertEqual(f.factions("e"), set())

    def test_an_arts_db_without_the_column_gives_no_factions(self):
        f = discover.FlavorIndex(fake_arts([("a", "RNA", None)], watermark=False))
        self.assertTrue(f.available)
        self.assertEqual(f.factions("a"), set())

    def test_no_arts_db_gives_no_factions(self):
        self.assertEqual(discover.FlavorIndex(NO_ARTS).factions("a"), set())

    def test_the_label_reads_like_the_watermark(self):
        self.assertEqual(discover.faction_label("orzhov"), "Orzhov")
        self.assertEqual(discover.faction_label("firenation"), "Fire Nation")


def pool(*names):
    return [{"name": n, "card": helpers.card(n)} for n in names]


class Resilience(unittest.TestCase):
    """Pipeline G: when the deck is built around one type, cards that protect it and wipes that spare it."""
    LEGAL = ["Darksteel Forge", "Whipflare", "Blasphemous Act", "The Walls of Ba Sing Se", "Kindred Dominance",
             "Raise the Palisade", "Heroic Intervention", "Sol Ring", "Padeem, Consul of Innovation", "Sterling Grove"]
    ARTIFACTS = ("Sol Ring", "Darksteel Forge", "Opt", "Swords to Plowshares", "Wrath of God", "Llanowar Elves")

    def g(self, candidates, mechanics=()):
        cdb = helpers.cdb()
        found, mains = discover.resilience(cdb, {"mechanics": list(mechanics)}, [helpers.card(n) for n in self.LEGAL],
                                           lambda c: discover.new_entry(cdb, c), candidates)
        return {e["name"]: d for e, d in found}, [w for w, _ in mains]

    def test_an_artifact_deck_finds_what_protects_artifacts_and_wipes_that_spare_them(self):
        why, mains = self.g(pool(*self.ARTIFACTS))  # 2 of 6 nonland candidates are artifacts: exactly a third
        self.assertEqual(mains, ["artifact"])
        self.assertIn("protects artifacts (33% of the candidates are artifacts)", why["Darksteel Forge"])
        self.assertIn("protects artifacts", why["Padeem, Consul of Innovation"])
        self.assertIn("a wipe that spares artifacts", why["Whipflare"])
        self.assertIn("every permanent you control indestructible", why["The Walls of Ba Sing Se"])
        self.assertIn("every permanent you control indestructible", why["Heroic Intervention"])
        for name in ("Blasphemous Act", "Sol Ring", "Kindred Dominance", "Raise the Palisade", "Sterling Grove"):
            self.assertNotIn(name, why)  # a wipe that hits artifacts too, a plain artifact, tribal wipes
        self.assertLessEqual(len(why), discover.G_QUOTA)

    def test_lands_dont_count_toward_the_share(self):
        _, mains = self.g(pool(*self.ARTIFACTS, "Command Tower", "Island"))
        self.assertEqual(mains, ["artifact"])

    def test_under_a_third_artifacts_is_no_artifact_deck(self):
        why, mains = self.g(pool(*self.ARTIFACTS, "Counterspell"))  # 2 of 7
        self.assertEqual((why, mains), ({}, []))

    def test_an_enchantment_deck_at_a_quarter(self):
        why, mains = self.g(pool("Sterling Grove", "Opt", "Swords to Plowshares", "Wrath of God"))
        self.assertEqual(mains, ["enchantment"])
        self.assertIn("protects enchantments", why["Sterling Grove"])

    def test_a_tribe_finds_wipes_that_spare_it(self):
        why, mains = self.g(pool("Opt", "Llanowar Elves"), ["tribal:Dragon"])
        self.assertEqual(mains, ["Dragon"])
        self.assertIn("a wipe that spares Dragons (the commander's creature type)", why["Kindred Dominance"])
        self.assertIn("a wipe that spares Dragons", why["Raise the Palisade"])
        for name in ("Whipflare", "The Walls of Ba Sing Se", "Darksteel Forge"):
            self.assertNotIn(name, why)  # every-permanent protection is for artifact and enchantment decks only

    def test_a_tribal_tag_that_no_creature_type_choice_can_name_is_ignored(self):
        why, mains = self.g(pool("Opt", "Llanowar Elves"), ["tribal:Food"])  # Ygra's tag
        self.assertEqual((why, mains), ({}, []))


@unittest.skipUnless(os.path.exists(discover.ARTS_DB), "needs data/arts.db")
class WorldPipeline(unittest.TestCase):
    def test_world_picks_are_first_printed_in_the_commanders_world(self):
        cdb, model = helpers.cdb(), helpers.model()
        info = builder.analyze_commander(cdb, "Ygra, Eater of All")
        flavor = discover.FlavorIndex()
        out = discover.discover(cdb, model, info, helpers.FAKE_IDENTITY, 2, 25.0, flavor, fetch_theme=no_theme)
        world = [e for e in out["candidates"]
                 if any("commander's world" in p["detail"] for p in e["pipelines"])]
        self.assertTrue(world)
        for e in world:
            self.assertEqual(flavor.origin(e["card"]["oracle_id"]), "BLB", e["name"])
        self.assertNotIn("Sol Ring", {e["name"] for e in world})


if __name__ == "__main__":
    unittest.main()
