"""Designer tests use a fake Claude result: no network, no API key, no cost."""
import os
import tempfile
import unittest
from unittest import mock

from pcb import builder, creative, designer, engine
from tests import helpers


def make_state(name="Anowon, the Ruin Thief", level=2, bracket=2):
    cdb, model = helpers.cdb(), helpers.model()
    info = builder.analyze_commander(cdb, name)
    builder.resolve_theme(cdb, info, None)
    skel = builder.make_skeleton(model, info, None)
    pool = builder.candidate_pool(cdb, model, info, None, bracket, 25.0)
    deck = builder.fill_deck(cdb, model, info, skel, pool, bracket)
    eng = engine.read_engine(info)
    deck = creative.apply_creativity(info, deck, pool, eng, level)
    return {"info": info, "skel": skel, "pool": pool, "deck": deck, "bracket": bracket, "theme": None,
            "combos": [], "engine": eng, "creativity": level, "max_price": 25.0}


def change(cut, add, kind="spice", lever="flavor"):
    return {"cut": cut, "add": add, "kind": kind, "lever": lever, "why": "because"}


class ApplyDesign(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.state = make_state()
        cls.cut = sorted(designer.cuttable(helpers.cdb(), cls.state["deck"]))

    def apply(self, changes, notes=()):
        return designer.apply_design(helpers.cdb(), self.state, {"changes": changes, "notes": list(notes)})

    def test_valid_change_applies(self):
        deck, applied, rejected = self.apply([change(self.cut[0], "Quietus Spike", "engine", "second_axis")])
        self.assertEqual(rejected, [])
        self.assertEqual(applied[0]["add"], "Quietus Spike")
        names = [d["name"] for d in deck]
        self.assertIn("Quietus Spike", names)
        self.assertNotIn(self.cut[0], names)
        self.assertEqual(sum(d["qty"] for d in deck), 99)
        spike = next(d for d in deck if d["name"] == "Quietus Spike")
        self.assertEqual((spike["tag"], spike["replaced"], spike["label"]), ("engine", self.cut[0], "second clock"))

    def test_bad_changes_are_rejected_with_reasons(self):
        lands = [d["name"] for d in self.state["deck"] if d["slot"] == "land" and "Basic" not in d["card"]["type_line"]]
        ramp = next(d["name"] for d in self.state["deck"] if d["slot"] == "ramp")
        in_deck = next(d["name"] for d in self.state["deck"] if d["slot"] == "synergy")
        cases = [
            (change(self.cut[0], "Lightning Bolt"), "outside the color identity"),
            (change(self.cut[0], "Not A Real Card Name"), "not a real card name"),
            (change(self.cut[0], in_deck), "already in the deck"),
            (change(lands[0], "Quietus Spike"), "isn't a theme slot"),
            (change(ramp, "Quietus Spike"), "isn't a theme slot"),
            (change(self.cut[0], "Watery Grave"), "lands stay"),
            (change(self.cut[0], "Rhystic Study"), "Game Changer"),
            (change(self.cut[0], "Damnation"), "board wipe"),
            (change(self.cut[0], "The One Ring"), "Game Changer"),
        ]
        for ch, why in cases:
            with self.subTest(add=ch["add"], cut=ch["cut"]):
                deck, applied, rejected = self.apply([ch])
                self.assertEqual(applied, [])
                self.assertIn(why, rejected[0]["reason"])
                self.assertEqual([d["name"] for d in deck], [d["name"] for d in self.state["deck"]])

    def test_budget_caps_changes(self):
        budget = designer.budget_for(2)
        adds = ["Quietus Spike", "Scytheclaw", "Heirloom Blade", "Inkfathom Infiltrator", "Latchkey Faerie",
                "Nightveil Sprite", "Thada Adel, Acquisitor", "Mindleech Ghoul", "Dimir Infiltrator",
                "Ninja of the Deep Hours", "Silver-Fur Master", "Fallen Shinobi", "Higure, the Still Wind",
                "Sakashima's Student", "Tetsuko Umezawa, Fugitive", "Mist-Cloaked Herald", "Quietus Spike",
                "Brineborn Cutthroat", "Moon-Circuit Hacker", "Thieving Amalgam", "Hostage Taker"]
        used = {d["name"] for d in self.state["deck"]}
        adds = [a for a in adds if a not in used]
        changes = [change(c, a) for c, a in zip(self.cut, adds)]
        self.assertGreater(len(changes), budget)
        deck, applied, rejected = self.apply(changes)
        self.assertEqual(len(applied), budget)
        self.assertTrue(any("budget" in r["reason"] for r in rejected))
        self.assertEqual(sum(d["qty"] for d in deck), 99)

    def test_notes_replace_reasons_but_not_on_basics(self):
        target = self.state["deck"][0]["name"]
        deck, _, _ = self.apply([], [{"name": target, "label": "Enabler", "why": "designer words"},
                                     {"name": "Island", "label": "land", "why": "should not stick"}])
        d = next(d for d in deck if d["name"] == target)
        self.assertEqual((d["why"], d["label"]), ("designer words", "enabler"))
        island = next(d for d in deck if d["name"] == "Island")
        self.assertNotEqual(island["why"], "should not stick")


class PromptAndCall(unittest.TestCase):
    def test_prompt_marks_cuttable_cards_and_includes_shortlist(self):
        state = make_state()
        prompt = designer.build_prompt(helpers.cdb(), state, "Likes equipment.")
        self.assertIn("[cuttable]", prompt)
        self.assertIn("# Shortlist", prompt)
        self.assertIn("Likes equipment.", prompt)
        self.assertIn("Up to 12 changes", prompt)
        for name in designer.cuttable(helpers.cdb(), state["deck"]):
            self.assertIn(name, prompt)

    def test_unavailable_without_key(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            ok, why = designer.available()
        self.assertFalse(ok)
        self.assertIn(".env", why)

    def test_load_env_does_not_override(self):
        with tempfile.NamedTemporaryFile("w", suffix=".env", delete=False) as f:
            f.write("# comment\nexport PCB_TEST_A='one'\nPCB_TEST_B=two\n")
        with mock.patch.dict(os.environ, {"PCB_TEST_B": "kept"}, clear=False):
            designer.load_env(f.name)
            self.assertEqual((os.environ["PCB_TEST_A"], os.environ["PCB_TEST_B"]), ("one", "kept"))
        os.unlink(f.name)

    def test_cost(self):
        self.assertEqual(designer.cost_usd({"input_tokens": 1_000_000, "output_tokens": 100_000}), 6.0)


if __name__ == "__main__":
    unittest.main()
