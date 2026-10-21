"""pcb.cheatsheet: per-card scripts written by Claude in the simulator's own schema, validated in code, cached, and
read by the `claude` reader (slice 2, spec s.7). Offline: a fake Batch API client; no key, no network."""
import json
import os
import tempfile
import unittest
from unittest import mock

from pcb import cheatsheet, claude, forgeread, simcards
from pcb.simcards import FLYING, HASTE
from tests import helpers
from tests.test_simcards import info_for

E = frozenset()


def card(name):
    return helpers.card(name)


class Prompt(unittest.TestCase):
    def test_the_schema_names_every_when_and_effect(self):
        text = cheatsheet.system_prompt(helpers.cdb())
        for w in simcards.WHENS:
            self.assertIn('"%s"' % w, text)
        for e in simcards.EFFECTS:
            self.assertIn('"%s"' % e, text)
        self.assertIn("Sol Ring", text)
        self.assertNotIn("TriggerDescription", text)  # the project's words, never Forge's fields
        schema = cheatsheet.schema()
        self.assertEqual(sorted(schema["properties"]), ["abilities", "noops", "unread"])
        self.assertEqual(sorted(schema["properties"]["abilities"]["items"]["properties"]), ["amount", "effect", "extra", "line", "subject", "when"])

    def test_a_request_numbers_the_lines_and_caches_the_system_prompt(self):
        r = cheatsheet.request(helpers.cdb(), card("Blood Artist"), "haiku")
        self.assertEqual(r["params"]["model"], "claude-haiku-5-5")
        self.assertEqual(r["params"]["output_config"]["effort"], cheatsheet.EFFORT)
        self.assertEqual(r["params"]["output_config"]["format"]["type"], "json_schema")
        self.assertEqual(r["params"]["system"][0]["cache_control"], {"type": "ephemeral"})
        user = r["params"]["messages"][0]["content"]
        self.assertIn("0: whenever cardname or another creature dies", user.lower())
        self.assertEqual(r["custom_id"], cheatsheet.sheet_key(card("Blood Artist"), "haiku"))

    def test_the_cache_key_changes_with_the_prompt_schema_and_model(self):
        c = card("Sol Ring")
        k = cheatsheet.sheet_key(c, "haiku")
        self.assertNotEqual(k, cheatsheet.sheet_key(c, "sonnet"))
        with mock.patch.object(cheatsheet, "PROMPT_VERSION", 99):
            self.assertNotEqual(k, cheatsheet.sheet_key(c, "haiku"))
        with mock.patch.object(cheatsheet, "SCHEMA_VERSION", 99):
            self.assertNotEqual(k, cheatsheet.sheet_key(c, "haiku"))
        self.assertEqual(cheatsheet.live_key(c), cheatsheet.live_key(dict(c)))
        self.assertNotEqual(cheatsheet.live_key(c), k)


class Validate(unittest.TestCase):
    def validate(self, name, sheet):
        return cheatsheet.validate(helpers.cdb(), card(name), sheet)

    def test_validate_keeps_good_lines_and_drops_bad_ones(self):
        sheet = {"abilities": [
            {"line": 0, "when": "dies", "subject": ["creature"], "effect": "drain", "amount": 1, "extra": {"who": "one", "incl_self": True}},
            {"line": 0, "when": "dies", "subject": [], "effect": "gain", "amount": 1, "extra": {}},
            {"line": 0, "when": "nonsense", "subject": [], "effect": "draw", "amount": 1, "extra": {}},
            {"line": 0, "when": "etb", "subject": [], "effect": "teleport", "amount": 1, "extra": {}},
            {"line": 7, "when": "etb", "subject": [], "effect": "draw", "amount": 1, "extra": {}},
            {"line": 0, "when": "etb", "subject": ["goblin"], "effect": "draw", "amount": {"count": ["goblin"]}, "extra": {"who": "nobody"}}],
            "noops": [{"line": 0, "words": "scry 1"}], "unread": [0]}
        abilities, noops, unread, errors = self.validate("Blood Artist", sheet)
        self.assertEqual([(a.when, a.effect, a.amount) for a in abilities],
                         [("dies", "drain", 1), ("dies", "gain", 1), ("etb", "draw", ("count", frozenset({"goblin"})))])
        self.assertTrue(all(a.extra.get("by") == "claude" for a in abilities))
        self.assertEqual(abilities[0].extra["who"], "one")
        self.assertNotIn("who", abilities[2].extra)  # an unknown value is dropped, the ability kept
        self.assertEqual(noops, [(0, "scry 1")])
        self.assertEqual(unread, {0})
        self.assertEqual(len(errors), 3)  # the when, the effect, the line index

    def test_a_bad_sheet_is_dropped_line_by_line(self):
        for bad in ({}, {"abilities": "no"}, {"abilities": [{"line": "x"}], "noops": [], "unread": []}, None, "text"):
            abilities, noops, unread, errors = self.validate("Sol Ring", bad)
            self.assertEqual((abilities, noops), ([], []))
            self.assertTrue(errors)

    def test_amount_forms_subjects_costs_and_conditions(self):
        sheet = {"abilities": [
            {"line": 0, "when": "act", "subject": [], "effect": "tokens", "amount": {"count": ["goblin"]},
             "extra": {"p": 1, "t": 1, "types": ["goblin"], "keywords": ["haste"], "cost": {"tap": True}}},
            {"line": 0, "when": "self_hit", "subject": [], "effect": "mill", "amount": "damage", "extra": {"who": "one"}},
            {"line": 0, "when": "static", "subject": ["rogue"], "effect": "anthem", "amount": 1, "extra": {"t": 1, "scope": ["rogue"], "other": True}},
            {"line": 0, "when": "static", "subject": [], "effect": "grant", "amount": ["flying", "haste"], "extra": {"scope": ["elf"]}},
            {"line": 0, "when": "end", "subject": [], "effect": "draw", "amount": 1, "extra": {"if": ["count", ["human"], "GE", 6]}},
            {"line": 0, "when": "act", "subject": [], "effect": "gain", "amount": 3, "extra": {"cost": {"generic": 2, "tap": True, "sac_what": {"n": 1, "what": ["creature"]}}}},
            {"line": 0, "when": "spell", "subject": [], "effect": "removal", "amount": 1, "extra": {"dmg": 3, "any": True}},
            {"line": 0, "when": "cast", "subject": ["artifact"], "effect": "energy", "amount": 1, "extra": {"whose": "mine"}},
            {"line": 0, "when": "spell", "subject": [], "effect": "return", "amount": 1, "extra": {"what": ["creature"], "to": "battlefield", "tapped": True}},
            {"line": 0, "when": "static", "subject": ["food"], "effect": "reduce", "amount": 1, "extra": {"kind": "ability"}},
            {"line": 0, "when": "static", "subject": [], "effect": "anthem", "amount": {"ctr": "time"}, "extra": {"t": {"ctr": "time"}, "scope": "self"}},
            {"line": 0, "when": "cast", "subject": ["creature"], "effect": "drain", "amount": {"stat": "power", "of": "self"}, "extra": {"who": "each"}},
            ], "noops": [], "unread": []}
        abilities, noops, unread, errors = self.validate("Krenko, Mob Boss", sheet)
        self.assertEqual(errors, [])
        a = {x.effect: x for x in abilities if not (x.effect == "anthem" and x.extra.get("scope") == "self")}
        self.assertEqual((a["tokens"].amount, a["tokens"].extra["kw"], a["tokens"].extra["types"], a["tokens"].extra["cost"]["tap"]),
                         (("count", frozenset({"goblin"})), HASTE, frozenset({"goblin"}), True))
        self.assertEqual(a["mill"].amount, ("damage",))
        self.assertEqual((a["anthem"].extra["scope"], a["anthem"].extra["other"]), (frozenset({"rogue"}), True))
        self.assertEqual((a["grant"].amount, a["grant"].extra["scope"], a["grant"].extra["eot"]), (FLYING | HASTE, frozenset({"elf"}), False))
        self.assertEqual(a["draw"].extra["if"], ("count", frozenset({"human"}), "GE", 6))
        self.assertEqual(a["gain"].extra["cost"]["sac_what"], (1, E))  # "a creature": any creature, as Forge's Sac<1/Creature>
        self.assertEqual(a["gain"].extra["cost"]["generic"], 2)
        self.assertEqual((a["removal"].extra["dmg"], a["removal"].extra["any"]), (3, True))
        self.assertEqual(a["energy"].subject, frozenset({"artifact"}))
        self.assertEqual((a["return"].extra["what"], a["return"].extra["to"], a["return"].extra["tapped"]), (frozenset({"creature"}), "battlefield", True))
        self.assertEqual((a["reduce"].subject, a["reduce"].extra["kind"]), (frozenset({"food"}), "ability"))
        self.assertEqual(a["drain"].amount, ("stat", "power", "self"))
        self.assertTrue(all("by" in x.extra for x in abilities))
        for x in abilities:
            simcards._ability_words(x)  # every validated ability renders

    def test_agreement_counts_exact_and_effect_only(self):
        A = simcards.Ability
        f = [A("etb", E, "draw", 2, {"by": "forge"})]
        self.assertEqual(cheatsheet.agreement(f, [A("etb", E, "draw", 2, {"by": "claude"})]), (True, True, True))
        self.assertEqual(cheatsheet.agreement(f, [A("etb", E, "draw", 1, {"by": "claude"})]), (False, True, False))
        self.assertEqual(cheatsheet.agreement(f, [A("etb", E, "mill", 2, {"by": "claude"})]), (False, False, False))
        self.assertEqual(cheatsheet.agreement(f, []), (False, False, False))


class FakeBatches:
    def __init__(self, answers):
        self.answers, self.created = answers, []

    def create(self, requests):
        self.created.append(requests)
        return type("B", (), {"id": "batch_1", "processing_status": "in_progress"})()

    def retrieve(self, bid):
        return type("B", (), {"id": bid, "processing_status": "ended", "request_counts": type("C", (), {"succeeded": len(self.answers), "errored": 0, "processing": 0})()})()

    def results(self, bid):
        out = []
        for cid, text in self.answers.items():
            content = [type("T", (), {"type": "text", "text": text})()]
            usage = type("U", (), {"input_tokens": 100, "output_tokens": 50, "cache_read_input_tokens": 1000, "cache_creation_input_tokens": 0})()
            msg = type("M", (), {"content": content, "usage": usage, "model": "claude-haiku-5-5", "stop_reason": "end_turn"})()
            res = type("R", (), {"type": "succeeded", "message": msg})() if text != "ERR" else type("R", (), {"type": "errored", "error": type("E", (), {"type": "server_error"})()})()
            out.append(type("Row", (), {"custom_id": cid, "result": res})())
        return out


class FakeClient:
    def __init__(self, answers):
        self.messages = type("Ms", (), {"batches": FakeBatches(answers)})()


class Batch(unittest.TestCase):
    def test_run_batch_with_a_fake_client(self):
        good = json.dumps({"abilities": [{"line": 0, "when": "act", "subject": [], "effect": "mana", "amount": 2, "extra": {"colors": ["C"], "cost": {"tap": True}}}], "noops": [], "unread": []})
        client = FakeClient({"a": good, "b": "not json", "c": "ERR"})
        out = cheatsheet.run_batch(client, [{"custom_id": k, "params": {}} for k in ("a", "b", "c")], poll=0, log=lambda *a: None)
        self.assertEqual(sorted(out), ["a", "b", "c"])
        self.assertEqual(out["a"]["sheet"]["abilities"][0]["effect"], "mana")
        self.assertEqual(out["a"]["usage"]["output_tokens"], 50)
        self.assertIsNone(out["b"]["sheet"])
        self.assertIn("JSON", out["b"]["error"])
        self.assertIn("server_error", out["c"]["error"])
        self.assertGreater(cheatsheet.cost_usd(out["a"]["usage"], "claude-haiku-5-5"), 0)

    def test_run_batch_needs_a_client_with_batches(self):
        with self.assertRaises(claude.ClaudeError):
            cheatsheet.run_batch(object(), [{"custom_id": "a", "params": {}}], poll=0, log=lambda *a: None)


class Reader(unittest.TestCase):
    def test_the_claude_reader_uses_a_live_sheet(self):
        c = card("Stolen Identity")
        sheet = {"abilities": [{"line": 0, "when": "spell", "subject": [], "effect": "tokens", "amount": 1,
                                "extra": {"p": 3, "t": 3, "types": ["beast"]}}], "noops": [], "unread": []}
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(cheatsheet, "LIVE", d):
                cheatsheet.save_live(c, sheet, "haiku")
                self.assertEqual(cheatsheet.cached(c)["abilities"][0]["effect"], "tokens")
                simcards._CACHE.clear()
                s = simcards.compile_card(helpers.cdb(), c, info_for("Krenko, Mob Boss"), readers=("claude", "regex"))
                self.assertEqual((s.reader, [a.effect for a in s.abilities if a.extra.get("by") == "claude"]), ("claude", ["tokens"]))
                self.assertIn(s.quality, ("parsed", "partial"))  # its cipher line stays unread
                self.assertNotIn(simcards._front_text(c).split("\n")[0], s.unparsed)
                s2 = simcards.compile_card(helpers.cdb(), c, info_for("Krenko, Mob Boss"), readers=("forge", "claude", "regex"))
                self.assertIn("claude", s2.reader)
        simcards._CACHE.clear()

    def test_no_live_sheet_changes_nothing(self):
        c = card("Stolen Identity")
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(cheatsheet, "LIVE", d):
                simcards._CACHE.clear()
                a = simcards.compile_card(helpers.cdb(), c, info_for("Krenko, Mob Boss"), readers=("claude", "regex"))
                b = simcards.compile_card(helpers.cdb(), c, info_for("Krenko, Mob Boss"), readers=("regex",))
                self.assertEqual((a.quality, a.abilities, a.reader), (b.quality, b.abilities, b.reader))
        simcards._CACHE.clear()


if __name__ == "__main__":
    unittest.main()


class PromptV2(unittest.TestCase):
    def test_multi_word_keywords_and_modal(self):
        sheet = {"abilities": [
            {"line": 0, "when": "act", "subject": [], "effect": "grant", "amount": "double strike, vigilance", "extra": [{"key": "scope", "value": "knight"}, {"key": "cost.generic", "value": "3"}]},
            {"line": 0, "when": "etb", "subject": [], "effect": "tokens", "amount": "1", "extra": [{"key": "keywords", "value": "flying, first strike"}, {"key": "modal", "value": "one"}]}],
            "noops": [], "unread": []}
        abilities, noops, unread, errors = cheatsheet.validate(helpers.cdb(), card("Valiant Knight"), sheet)
        self.assertEqual(errors, [])
        self.assertEqual(abilities[0].amount, simcards.DOUBLE_STRIKE | simcards.VIGILANCE)
        self.assertEqual((abilities[1].extra["kw"], abilities[1].extra["modal"]), (FLYING | simcards.FIRST_STRIKE, "one"))
        self.assertIn("modal=one", cheatsheet.system_prompt(helpers.cdb()))
        self.assertIn("ctr:p1p1", cheatsheet.system_prompt(helpers.cdb()))
        self.assertEqual(cheatsheet.PROMPT_VERSION, 2)

    def test_loose_agreement_ignores_cond(self):
        A = simcards.Ability
        f = [A("spell", E, "wipe", 1, {"one_sided": False, "dmg": None, "by": "forge"})]
        c = [A("spell", E, "wipe", 1, {"one_sided": False, "dmg": None, "cond": True, "cond_text": "nonenchantment", "by": "claude"})]
        self.assertEqual(cheatsheet.agreement(f, c), (False, True, True))
