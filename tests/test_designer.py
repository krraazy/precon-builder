"""Designer tests use a fake Claude result: no network, no API key, no cost."""
import json
import os
import sys
import tempfile
import types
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
    deck = builder.fill_deck(cdb, model, info, skel, pool, bracket, web_weight=0.0)  # without the web: the tests
    eng = engine.read_engine(info)  # add Quietus Spike, which the web alone already picks for Anowon
    deck = creative.apply_creativity(info, deck, pool, eng, level)
    return {"info": info, "skel": skel, "pool": pool, "deck": deck, "bracket": bracket, "theme": None,
            "combos": [], "engine": eng, "creativity": level, "max_price": 25.0}


def change(cut, add, kind="spice", lever="flavor"):
    return {"cut": cut, "add": add, "kind": kind, "lever": lever, "why": "because"}


class Cuttable(unittest.TestCase):
    def test_the_players_hand_swaps_and_pets_are_never_cuttable(self):
        deck = [dict(e) for e in helpers.precon_state()["deck"]]
        theme = [e for e in deck if e["slot"] == "synergy" and e["name"] in designer.cuttable(helpers.cdb(), deck)]
        theme[0]["tag"] = "pick"  # swapped in by hand while the designer pass had failed
        theme[1]["pet"] = True
        cut = designer.cuttable(helpers.cdb(), deck)
        self.assertNotIn(theme[0]["name"], cut)
        self.assertNotIn(theme[1]["name"], cut)
        self.assertIn(theme[2]["name"], cut)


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
        self.assertLessEqual(len(applied), budget)
        self.assertLessEqual(sum(1 for d in deck if d["tag"] in ("engine", "spice")), budget)
        self.assertTrue(any("budget" in r["reason"] or "limit at this level" in r["reason"] for r in rejected))
        self.assertEqual(sum(d["qty"] for d in deck), 99)

    def test_total_creative_slots_stay_within_the_level(self):
        """Cutting proven cards may not push engine+spice past the level's total (bug seen in the first real run)."""
        budget = designer.budget_for(2)
        creative_now = sum(1 for d in self.state["deck"] if d["tag"] in ("engine", "spice"))
        proven_cuts = [n for n in self.cut if next(d for d in self.state["deck"] if d["name"] == n)["tag"] == "proven"]
        picks_cuts = [n for n in self.cut if n not in proven_cuts]
        adds = [a for a in ["Quietus Spike", "Inkfathom Infiltrator", "Nightveil Sprite", "Mindleech Ghoul",
                            "Mist-Cloaked Herald", "Brineborn Cutthroat", "Moon-Circuit Hacker", "Thieving Amalgam"]
                if a not in {d["name"] for d in self.state["deck"]}]
        changes = [change(c, a) for c, a in zip(proven_cuts[:3] + picks_cuts[:3], adds)]
        deck, applied, rejected = self.apply(changes)
        total = sum(1 for d in deck if d["tag"] in ("engine", "spice"))
        self.assertLessEqual(total, budget)
        self.assertEqual(total, max(creative_now, min(budget, creative_now + 3)))
        if creative_now >= budget:
            self.assertTrue(any("limit at this level" in r["reason"] for r in rejected))
            self.assertEqual(len(applied), len(picks_cuts[:3]))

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
        self.assertIn("at most 12 engine/spice cards", prompt)
        for name in designer.cuttable(helpers.cdb(), state["deck"]):
            self.assertIn(name, prompt)

    def test_unavailable_without_key(self):
        sdk = {"anthropic": types.ModuleType("anthropic")}  # installed or not, the key is what's missing here
        with mock.patch.dict(os.environ, {"PCB_CLAUDE_BACKEND": "api"}, clear=True), mock.patch.dict(sys.modules, sdk):
            ok, why = designer.available()
        self.assertFalse(ok)
        self.assertIn(".env", why)

    def test_unavailable_without_sdk(self):
        with mock.patch.dict(os.environ, {"PCB_CLAUDE_BACKEND": "api", "ANTHROPIC_API_KEY": "x"}, clear=True), \
                mock.patch.dict(sys.modules, {"anthropic": None}):  # None makes the import fail
            ok, why = designer.available()
        self.assertFalse(ok)
        self.assertIn("install anthropic", why)

    def test_subscription_needs_no_key(self):
        with mock.patch.dict(os.environ, {"PCB_CLAUDE_BACKEND": "subscription"}, clear=True), \
                mock.patch("pcb.claude.cli_ready", return_value=(True, None)):
            self.assertEqual(designer.available(), (True, None))
        with mock.patch.dict(os.environ, {"PCB_CLAUDE_BACKEND": "subscription"}, clear=True), \
                mock.patch("pcb.claude.cli_ready", return_value=(False, "not logged in")):
            self.assertEqual(designer.available(), (False, "not logged in"))

    def test_load_env_does_not_override(self):
        with tempfile.NamedTemporaryFile("w", suffix=".env", delete=False) as f:
            f.write("# comment\nexport PCB_TEST_A='one'\nPCB_TEST_B=two\n")
        with mock.patch.dict(os.environ, {"PCB_TEST_B": "kept"}, clear=False):
            designer.load_env(f.name)
            self.assertEqual((os.environ["PCB_TEST_A"], os.environ["PCB_TEST_B"]), ("one", "kept"))
        os.unlink(f.name)

    def test_cost(self):
        self.assertEqual(designer.cost_usd({"input_tokens": 1_000_000, "output_tokens": 100_000}), 6.0)


def block(type_, text=""):
    return types.SimpleNamespace(type=type_, text=text)


class FakeClient:
    """Stands in for anthropic.Anthropic(): records the request, returns a canned message."""

    def __init__(self, content, stop_reason="end_turn"):
        self.calls = []
        msg = types.SimpleNamespace(content=content, stop_reason=stop_reason, model="claude-opus-5-5",
                                    usage=types.SimpleNamespace(input_tokens=8000, output_tokens=6000,
                                                                cache_read_input_tokens=0,
                                                                cache_creation_input_tokens=0))
        outer = self

        class Stream:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def get_final_message(self):
                return msg

        def stream(**kw):
            outer.calls.append(kw)
            return Stream()

        self.beta = types.SimpleNamespace(messages=types.SimpleNamespace(stream=stream))


class CallClaude(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        patcher = mock.patch.object(designer, "CACHE_DIR", self.dir.name)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.dir.cleanup)

    def test_request_shape_usage_and_cache(self):
        client = FakeClient([block("thinking"), block("text", '{"changes": []}')])
        out = designer.call_claude("prompt A", client)
        kw = client.calls[0]
        self.assertEqual((kw["model"], kw["thinking"], kw["fallbacks"]), ("claude-opus-5-5", {"type": "adaptive"},
                                                                          "default"))
        self.assertEqual(kw["output_config"]["format"]["type"], "json_schema")
        self.assertIn("server-side-fallback-2026-07-01", kw["betas"])
        self.assertEqual((out["result"], out["cached"], out["cost_usd"]), ({"changes": []}, False, 0.152))
        again = designer.call_claude("prompt A", FakeClient([]))  # served from disk, client unused
        self.assertTrue(again["cached"])
        self.assertEqual(again["result"], {"changes": []})

    def test_design_reports_billing(self):
        state = make_state()
        client = FakeClient([block("text", json.dumps({"concept": {}, "engine": {}, "changes": [], "notes": []}))])
        self.assertEqual(designer.design(helpers.cdb(), state, "", client)["billing"], "api")

    def test_corrupt_cache_is_a_miss(self):
        with open(designer._cache_path("prompt B"), "w", encoding="utf-8") as f:
            f.write('{"result": ')
        out = designer.call_claude("prompt B", FakeClient([block("text", '{"ok": 1}')]))
        self.assertEqual(out["result"], {"ok": 1})
        with open(designer._cache_path("prompt B"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["result"], {"ok": 1})

    def test_refusal_and_cutoff_raise_clear_errors(self):
        for stop, words in (("refusal", "declined"), ("max_tokens", "cut off")):
            with self.subTest(stop=stop):
                with self.assertRaises(designer.DesignerError) as cm:
                    designer.call_claude("prompt " + stop, FakeClient([block("text", "{")], stop))
                self.assertIn(words, str(cm.exception))

    def test_text_after_a_fallback(self):
        fresh = [block("text", '{"partial'), block("fallback"), block("text", '{"answer": 2}')]
        self.assertEqual(designer.parse_result(fresh), {"answer": 2})
        continued = [block("text", '{"answ'), block("fallback"), block("text", 'er": 3}')]
        self.assertEqual(designer.parse_result(continued), {"answer": 3})
        self.assertIsNone(designer.parse_result([block("text", "not json")]))


if __name__ == "__main__":
    unittest.main()
