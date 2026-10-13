"""pcb.claude (the shared structured-output call) and the net helpers it needs. Fake client: no network, no key."""
import hashlib
import json
import os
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
        self.assertEqual(set(claude.call_meta(out)), {"usage", "cost_usd", "seconds", "cached", "model"})

    def test_designer_cache_key_is_unchanged(self):
        # data/cache/designer entries written before the move must still be hits.
        old = hashlib.sha256((designer.MODEL + designer.EFFORT + designer.SYSTEM
                              + json.dumps(designer.SCHEMA, sort_keys=True) + "p").encode()).hexdigest()
        self.assertEqual(os.path.basename(designer._cache_path("p")), old[:32] + ".json")
        self.assertIs(designer.DesignerError, claude.ClaudeError)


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
            with open(path, "w") as f:
                f.write("{}")
            self.assertRegex(net.cached_at(url), r"^\d{4}-\d{2}-\d{2}$")


if __name__ == "__main__":
    unittest.main()
