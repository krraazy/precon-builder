"""pcb.packages: relationships, cohesion, package status, closing paths, essentials and on_type. Offline."""
import unittest

from pcb import directions, identity, packages
from tests import helpers

ANOWON = "Anowon, the Ruin Thief"
ENFORCER_QUOTE = "Whenever this creature or another Rogue you control enters, each opponent mills two cards"
BLADE_QUOTE = "this creature can't be blocked"


def entry(name, slot="synergy", jobs=()):
    return {"name": name, "qty": 1, "slot": slot, "card": helpers.card(name), "jobs": list(jobs)}


class Fixture(unittest.TestCase):
    def setUp(self):
        self.brief = identity.normalize(helpers.FAKE_IDENTITY)
        for j in self.brief["jobs"]:
            j["min"] = 1
        self.deck = [entry("Slither Blade", jobs=["rogue_bodies", "evasion"]), entry("Shadow Stinger", jobs=["rogue_bodies"]),
                     entry("Thieves' Guild Enforcer", jobs=["rogue_bodies"]), entry("Blasphemous Edict"),
                     entry("Darksteel Plate"), entry("Sol Ring", slot="ramp")]
        self.cmdrs = [helpers.card(ANOWON)]

    @staticmethod
    def rel(cards, package="rogues", type_="synergy", quotes=()):
        return {"cards": list(cards), "package": package, "type": type_, "how": "h", "quotes": list(quotes)}


class Relationships(Fixture):
    def test_quoted_needs_a_found_quote_from_every_card(self):
        both = [{"card": "Thieves' Guild Enforcer", "text": ENFORCER_QUOTE.upper()},
                {"card": "Slither Blade", "text": BLADE_QUOTE}]
        rels = [self.rel(["Thieves' Guild Enforcer", "Slither Blade"], type_="rules", quotes=both),
                self.rel(["Thieves' Guild Enforcer", "Slither Blade"], type_="rules",
                         quotes=[{"card": "Thieves' Guild Enforcer", "text": "a paraphrase that isn't printed"},
                                 {"card": "Slither Blade", "text": BLADE_QUOTE}]),
                self.rel(["Thieves' Guild Enforcer", "Slither Blade"], type_="rules", quotes=both[:1]),  # one side
                self.rel(["Shadow Stinger", "Slither Blade"], package="nope", type_="theme"),
                self.rel(["Shadow Stinger", "Slither Blade"], package="Rogues")]
        out, dropped = packages.verify_relationships(helpers.cdb(), self.deck, rels, self.brief)
        self.assertEqual([r["evidence"] for r in out], ["quoted", "inferred", "inferred", "thematic", "inferred"])
        self.assertEqual([r["package"] for r in out[3:]], ["", "rogues"])  # unknown ids clear; names resolve
        self.assertEqual(dropped, [])

    def test_reminder_text_is_stripped_before_matching(self):
        real = "you draw a card. (To mill a card, a player puts the top card of their library into their graveyard.)"
        only_reminder = "a player puts the top card of their library into their graveyard"
        rels = [self.rel([ANOWON, "Slither Blade"], "mill", "rules",
                         [{"card": ANOWON, "text": t}, {"card": "Slither Blade", "text": BLADE_QUOTE}])
                for t in (real, only_reminder)]
        out, _ = packages.verify_relationships(helpers.cdb(), self.deck, rels, self.brief, self.cmdrs)
        self.assertEqual([r["evidence"] for r in out], ["quoted", "inferred"])

    def test_the_commander_counts_as_a_deck_card(self):
        rels = [self.rel([ANOWON, "Slither Blade"], "rogues", "rules",
                         [{"card": ANOWON, "text": "other rogues you control get +1/+1"},
                          {"card": "Slither Blade", "text": BLADE_QUOTE}])]
        out, dropped = packages.verify_relationships(helpers.cdb(), self.deck, rels, self.brief, self.cmdrs)
        self.assertEqual(([r["evidence"] for r in out], dropped), (["quoted"], []))
        self.assertEqual(packages.verify_relationships(helpers.cdb(), self.deck, rels, self.brief)[1], [ANOWON])

    def test_cards_outside_the_deck_drop_the_entry(self):
        rels = [self.rel(["Slither Blade", "Lightning Bolt"]), self.rel(["Slither Blade"])]
        out, dropped = packages.verify_relationships(helpers.cdb(), self.deck, rels, self.brief)
        self.assertEqual((out, dropped), ([], ["Lightning Bolt"]))


class Cohesion(Fixture):
    def test_links_count_both_ways(self):
        g = packages.links_graph([{"name": "A", "links": ["B"]}, {"name": "B", "links": []}, {"name": "C"}])
        self.assertEqual((g["A"], g["B"]), ({"B"}, {"A"}))

    def test_isolated_live_and_weak(self):
        pool = [{"name": "Darksteel Plate", "links": ["Slither Blade"]}]
        rels = [dict(self.rel(["Slither Blade", "Shadow Stinger"]), evidence="inferred")]
        out = packages.evaluate(self.deck, pool, self.brief, rels, self.cmdrs)
        self.assertEqual(out["isolated"], ["Thieves' Guild Enforcer", "Blasphemous Edict"])  # no relationship, no link
        by = {p["id"]: p for p in out["packages"]}
        self.assertEqual((by["rogues"]["live"], by["rogues"]["weak"]), (True, True))  # one relationship < 2
        self.assertEqual(by["rogues"]["cards"], ["Slither Blade", "Shadow Stinger", "Thieves' Guild Enforcer"])
        self.assertFalse(by["mill"]["live"])  # no card holds its job
        self.assertTrue(by["mill"]["twist"])
        rels.append(dict(self.rel(["Shadow Stinger", "Thieves' Guild Enforcer"]), evidence="inferred"))
        again = packages.evaluate(self.deck, pool, self.brief, rels, self.cmdrs)
        self.assertFalse({p["id"]: p for p in again["packages"]}["rogues"]["weak"])
        self.assertNotIn("Thieves' Guild Enforcer", again["isolated"])

    def test_a_relationship_with_the_commander_gives_a_partner(self):
        rels = [dict(self.rel([ANOWON, "Blasphemous Edict"], package=""), evidence="thematic")]
        out = packages.evaluate(self.deck, [], self.brief, rels, self.cmdrs)
        self.assertNotIn("Blasphemous Edict", out["isolated"])

    def test_a_package_without_jobs_is_not_code_checked(self):
        directions.chosen(self.brief["directions"])["packages"].append(
            {"id": "extra", "name": "Extra", "loop": "", "essential": False, "twist": False})
        by = {p["id"]: p for p in packages.evaluate(self.deck, [], self.brief, [], self.cmdrs)["packages"]}
        self.assertIsNone(by["extra"]["live"])

    def test_on_type_counts_shared_creature_types(self):
        out = packages.evaluate(self.deck, [], self.brief, [], self.cmdrs)
        self.assertEqual(out["on_type"], {"cards": 3, "theme_slots": 5})  # three Rogues; Edict and Plate aren't
        self.assertEqual({p["id"]: p["on_type"] for p in out["packages"]}, {"rogues": 3, "evasion": 1, "mill": 0})


class OnType(unittest.TestCase):
    def test_faces_kindred_and_changeling_count_and_human_does_not(self):
        cmd = [{"type_line": "Legendary Creature — Human Rogue"}]
        cases = [({"type_line": "Creature — Snake Rogue"}, True),
                 ({"type_line": "Kindred Instant — Rogue"}, True),
                 ({"type_line": "Artifact // Creature — Construct Rogue"}, True),
                 ({"type_line": "Creature — Shapeshifter", "keywords": ["Changeling"]}, True),
                 ({"type_line": "Creature — Human Wizard"}, False),  # Human alone, as in creative._flavor
                 ({"type_line": "Artifact — Equipment"}, False),
                 ({"type_line": "Enchantment — Aura"}, False)]
        for card, want in cases:
            with self.subTest(card=card["type_line"]):
                self.assertIs(packages.on_type(card, cmd), want)


class Closing(Fixture):
    def path(self, cards, how="h"):
        return {"how": how, "cards": list(cards), "depends_on": ["x"], "vulnerable_to": ["y"]}

    def test_membership_coverage_and_backup(self):
        paths = {"primary": self.path(["Slither Blade", "Lightning Bolt"], "Rogues connect"),
                 "backup": self.path([], "")}
        directions.chosen(self.brief["directions"])["win_path"]["needs"] = ["commander", "mill_payoffs"]
        out = packages.closing_check(helpers.cdb(), self.deck, self.brief, paths, self.cmdrs)
        self.assertEqual(out["primary"]["missing"], ["Lightning Bolt"])
        self.assertEqual(out["short"], ["Mill payoffs"])
        self.assertTrue(out["no_backup"])
        self.assertEqual(out["note"], packages.PATH_NOTE)

    def test_a_path_naming_the_commander_is_not_missing_it(self):
        p = self.path([ANOWON, "Slither Blade"])
        out = packages.closing_check(helpers.cdb(), self.deck, self.brief, {"primary": p, "backup": p}, self.cmdrs)
        self.assertEqual(out["primary"]["missing"], [])
        self.assertFalse(out["no_backup"])


class Essentials(Fixture):
    def test_expressed_through_the_package_and_claims_attached(self):
        cb = directions.creative_brief(self.brief)
        out = packages.essentials_status(self.deck, self.brief, cb, [{"id": "heist", "status": "kept", "why": "w"}])
        self.assertEqual({e["id"]: e["expressed"] for e in out}, {"heist": True, "mood": None})
        self.assertEqual((out[0]["status"], out[0]["why"]), ("kept", "w"))
        bare = [dict(d, jobs=[]) for d in self.deck]
        self.assertFalse(packages.essentials_status(bare, self.brief, cb)[0]["expressed"])

    def test_an_interaction_essential_is_checked_through_its_named_cards(self):
        cb = directions.creative_brief(self.brief)  # its interaction names Thieves' Guild Enforcer
        cb["essentials"].append({"id": "steal", "what": "w", "kind": "interaction", "package": ""})

        def status(deck, commanders=()):
            return {e["id"]: e["expressed"] for e in packages.essentials_status(deck, self.brief, cb, (), commanders)}
        self.assertTrue(status(self.deck)["steal"])
        self.assertFalse(status([d for d in self.deck if d["name"] != "Thieves' Guild Enforcer"])["steal"])
        cb["interactions"] = [dict(i, cards=[ANOWON]) for i in cb["interactions"]]
        self.assertIsNone(status(self.deck, self.cmdrs)["steal"])  # the commander is always there: not a check
        cb["interactions"] = [dict(i, cards=[]) for i in cb["interactions"]]
        self.assertIsNone(status(self.deck)["steal"])


if __name__ == "__main__":
    unittest.main()
