"""pcb.claude (the shared structured-output call) and the net helpers it needs. Fake client: no network, no key."""
import hashlib
import json
import os
import subprocess
import tempfile
import unittest
from unittest import mock

from pcb import claude, designer, net
from tests.helpers import FakeClient, block

SCHEMA = {"type": "object"}


class Call(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def test_image_content_is_sent_and_cached_separately_from_text(self):
        content = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": "AAAA"}},
                   {"type": "text", "text": "hi"}]
        c1 = FakeClient([block("text", '{"a": 1}')])
        out = claude.call("sys", SCHEMA, content, self.dir.name, c1)
        self.assertEqual(c1.calls[0]["messages"][0]["content"], content)
        self.assertEqual((out["result"], out["cached"]), ({"a": 1}, False))
        self.assertTrue(claude.call("sys", SCHEMA, content, self.dir.name, FakeClient([]))["cached"])
        out2 = claude.call("sys", SCHEMA, "hi", self.dir.name, FakeClient([block("text", '{"a": 2}')]))
        self.assertEqual(out2["result"], {"a": 2})

    def test_system_and_schema_change_the_cache_key(self):
        p = claude.cache_path(self.dir.name, "s1", SCHEMA, "x")
        self.assertNotEqual(p, claude.cache_path(self.dir.name, "s2", SCHEMA, "x"))
        self.assertNotEqual(p, claude.cache_path(self.dir.name, "s1", {"type": "array"}, "x"))

    def test_hints_are_added_to_errors(self):
        with self.assertRaises(claude.ClaudeError) as cm:
            claude.call("sys", SCHEMA, "cut", self.dir.name, FakeClient([block("text", "{")], "max_tokens"),
                        cutoff_hint="Try a smaller deck.")
        self.assertIn("cut off (too long). Try a smaller deck.", str(cm.exception))

    def test_call_meta_drops_the_result(self):
        out = claude.call("sys", SCHEMA, "m", self.dir.name, FakeClient([block("text", '{"a": 1}')]))
        self.assertEqual(set(claude.call_meta(out)), {"usage", "cost_usd", "seconds", "cached", "model", "billing"})
        self.assertEqual(out["billing"], "api")

    def test_designer_cache_key_is_unchanged(self):
        # data/cache/designer entries written before the move must still be hits.
        old = hashlib.sha256((designer.MODEL + designer.EFFORT + designer.SYSTEM
                              + json.dumps(designer.SCHEMA, sort_keys=True) + "p").encode()).hexdigest()
        self.assertEqual(os.path.basename(designer._cache_path("p")), old[:32] + ".json")
        self.assertIs(designer.DesignerError, claude.ClaudeError)


def result_line(**kw):
    base = {"type": "result", "subtype": "success", "is_error": False, "stop_reason": "end_turn",
            "structured_output": {"a": 1}, "result": '{"a": 1}', "total_cost_usd": 0.5,
            "usage": {"input_tokens": 10, "output_tokens": 20, "cache_read_input_tokens": 0,
                      "cache_creation_input_tokens": 5}}
    base.update(kw)
    return base


class FakeCLI:
    """Stands in for running the claude CLI: records (args, stdin, env), returns canned stream-json lines."""

    def __init__(self, lines, code=0, stderr="", raises=None):
        self.lines, self.code, self.stderr, self.raises, self.calls = lines, code, stderr, raises, []

    def __call__(self, args, stdin, env):
        self.calls.append((args, stdin, env))
        if self.raises:
            raise self.raises
        out = "\n".join(json.dumps(x) if isinstance(x, dict) else x for x in self.lines)
        return self.code, out, self.stderr


class Subscription(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def call(self, runner, content="hi", **kw):
        return claude.call("sys", SCHEMA, content, self.dir.name, runner=runner, **kw)

    def test_flags_env_image_and_parsing(self):
        content = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": "AAAA"}},
                   {"type": "text", "text": "hi"}]
        cli = FakeCLI([{"type": "system", "subtype": "init"}, result_line()])
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-test", "ANTHROPIC_AUTH_TOKEN": "t"}):
            out = self.call(cli, content)
        args, stdin, env = cli.calls[0]
        flag = lambda name: args[args.index(name) + 1]  # noqa: E731
        self.assertEqual((args[0], args[1]), ("claude", "-p"))
        self.assertEqual(json.loads(flag("--json-schema")), SCHEMA)
        self.assertEqual((flag("--model"), flag("--effort"), flag("--tools"), flag("--system-prompt")),
                         (claude.MODEL, claude.EFFORT, "", "sys"))
        self.assertEqual((flag("--input-format"), flag("--output-format")), ("stream-json", "stream-json"))
        self.assertIn("--no-session-persistence", args)
        self.assertNotIn("ANTHROPIC_API_KEY", env)  # else the CLI bills the API instead of the subscription
        self.assertNotIn("ANTHROPIC_AUTH_TOKEN", env)
        self.assertEqual(json.loads(stdin)["message"]["content"], content)
        self.assertEqual((out["result"], out["billing"], out["cost_usd"], out["list_usd"], out["cached"]),
                         ({"a": 1}, "subscription", 0.0, 0.5, False))
        self.assertEqual(out["usage"]["input_tokens"], 10)
        self.assertTrue(self.call(FakeCLI([], raises=AssertionError("cache miss")), content)["cached"])

    def test_text_prompt_becomes_a_text_block(self):
        cli = FakeCLI([result_line()])
        self.call(cli, "plain prompt")
        self.assertEqual(json.loads(cli.calls[0][1])["message"]["content"], [{"type": "text", "text": "plain prompt"}])

    def test_falls_back_to_result_text(self):
        out = self.call(FakeCLI([result_line(structured_output=None, result='{"b": 2}')]))
        self.assertEqual(out["result"], {"b": 2})

    def test_errors_are_clear(self):
        cases = [
            (FakeCLI([result_line(is_error=True, subtype="error_during_execution",
                                  result="Claude AI usage limit reached|1760000000")]), "usage limit"),
            (FakeCLI([result_line(is_error=True, result="Invalid API key · Please run /login")]), "log in"),
            (FakeCLI(["not json"], code=1, stderr="boom happened"), "boom happened"),
            (FakeCLI([result_line(stop_reason="max_tokens", structured_output=None, result="{")]), "cut off"),
            (FakeCLI([result_line(stop_reason="refusal", structured_output=None, result="")]), "declined"),
            (FakeCLI([result_line(structured_output=None, result="not json")]), "valid JSON"),
            (FakeCLI([], raises=FileNotFoundError()), "isn't installed"),
            (FakeCLI([], raises=subprocess.TimeoutExpired("claude", 900)), "15 minutes"),
        ]
        for i, (cli, words) in enumerate(cases):
            with self.subTest(words=words):
                with self.assertRaises(claude.ClaudeError) as cm:
                    self.call(cli, "prompt %d" % i)
                self.assertIn(words, str(cm.exception))

    def test_backend_choice(self):
        with mock.patch.dict(os.environ, {"PCB_CLAUDE_BACKEND": "api"}):
            self.assertEqual(claude.backend(), "api")
        with mock.patch.dict(os.environ, {"PCB_CLAUDE_BACKEND": "subscription"}):
            self.assertEqual(claude.backend(), "subscription")
        with mock.patch.dict(os.environ, {"PCB_CLAUDE_BACKEND": ""}):
            with mock.patch("shutil.which", return_value="/usr/local/bin/claude"):
                self.assertEqual(claude.backend(), "subscription")
            with mock.patch("shutil.which", return_value=None):
                self.assertEqual(claude.backend(), "api")

    def test_client_still_means_api(self):
        with mock.patch.dict(os.environ, {"PCB_CLAUDE_BACKEND": "subscription"}):
            out = claude.call("sys", SCHEMA, "x", self.dir.name, FakeClient([block("text", '{"a": 3}')]))
        self.assertEqual((out["result"], out["billing"]), ({"a": 3}, "api"))

    def test_cli_ready(self):
        ok = FakeCLI(['{"loggedIn": true, "authMethod": "claude.ai"}'])
        self.assertEqual(claude.cli_ready(ok), (True, None))
        self.assertNotIn("ANTHROPIC_API_KEY", ok.calls[0][2])
        out = claude.cli_ready(FakeCLI(['{"loggedIn": false}'], code=1))
        self.assertFalse(out[0])
        self.assertIn("log in", out[1])
        self.assertIn("isn't installed", claude.cli_ready(FakeCLI([], raises=FileNotFoundError()))[1])


class Net(unittest.TestCase):
    def test_cached_image_only_proxies_scryfall(self):
        with self.assertRaises(ValueError):
            net.cached_image("https://example.com/x.jpg")

    def test_cached_at_reports_the_fetch_date(self):
        url = "https://json.edhrec.com/pages/commanders/x.json"
        with tempfile.TemporaryDirectory() as d, mock.patch.object(net, "CACHE", d):
            self.assertIsNone(net.cached_at(url))
            path = net.cache_file(url)
            os.makedirs(os.path.dirname(path))
            with open(path, "w", encoding="utf-8") as f:
                f.write("{}")
            self.assertRegex(net.cached_at(url), r"^\d{4}-\d{2}-\d{2}$")


if __name__ == "__main__":
    unittest.main()
