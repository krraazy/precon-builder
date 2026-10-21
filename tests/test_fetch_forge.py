"""scripts/fetch_forge.py and pcb.forgeread's index: the pinned Forge checkout under data/raw/forge (gitignored,
untrusted data, read only) and how a card's script is found. No network, no Forge file: the trees are built here."""
import json
import os
import tempfile
import unittest
from unittest import mock

from pcb import forgeread


def tree(root, files):
    for rel, text in files.items():
        p = os.path.join(root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)


class Pin(unittest.TestCase):
    def test_the_pin_has_the_four_keys(self):
        with open(forgeread.PIN_PATH) as f:
            pin = json.load(f)
        self.assertTrue(pin["remote"].endswith("Card-Forge/forge.git"))
        self.assertRegex(pin["commit"], r"^[0-9a-f]{40}$")
        self.assertEqual(pin["paths"], [forgeread.CARDS_DIR, forgeread.TOKENS_DIR])
        self.assertRegex(pin["fetched"], r"^\d{4}-\d{2}-\d{2}$")


class Index(unittest.TestCase):
    def test_build_index_reads_name_lines(self):
        with tempfile.TemporaryDirectory() as d:
            tree(d, {forgeread.CARDS_DIR + "/a/x.txt": "Name:Foo // Bar\nManaCost:1\n",
                     forgeread.CARDS_DIR + "/b/y.txt": "Name:Baz\n",
                     forgeread.TOKENS_DIR + "/c_a_food_sac.txt": "Name:Food Token\n"})
            idx = forgeread.build_index(d)
        self.assertEqual(idx["cards"]["foo // bar"], forgeread.CARDS_DIR + "/a/x.txt")
        self.assertEqual(idx["cards"]["baz"], forgeread.CARDS_DIR + "/b/y.txt")
        self.assertEqual(idx["tokens"]["c_a_food_sac"], forgeread.TOKENS_DIR + "/c_a_food_sac.txt")

    def test_read_script_refuses_paths_outside_the_root(self):
        with tempfile.TemporaryDirectory() as d:
            tree(d, {"repo/" + forgeread.CARDS_DIR + "/a/x.txt": "Name:Foo\n", "secret.txt": "no"})
            with mock.patch.object(forgeread, "ROOT", os.path.join(d, "repo")):
                self.assertEqual(forgeread.read_script(forgeread.CARDS_DIR + "/a/x.txt"), "Name:Foo\n")
                self.assertIsNone(forgeread.read_script("../secret.txt"))
                self.assertIsNone(forgeread.read_script("/etc/hosts"))
                self.assertIsNone(forgeread.read_script(forgeread.CARDS_DIR + "/a/missing.txt"))

    def test_script_for_falls_back_to_the_front_face(self):
        with tempfile.TemporaryDirectory() as d:
            tree(d, {forgeread.CARDS_DIR + "/m/murderous_rider.txt": "Name:Murderous Rider\n"})
            idx = {"cards": {"murderous rider": forgeread.CARDS_DIR + "/m/murderous_rider.txt"}, "tokens": {}}
            with mock.patch.object(forgeread, "ROOT", d), mock.patch.object(forgeread, "index", lambda: idx):
                self.assertEqual(forgeread.script_for({"name": "Murderous Rider // Swift End"}), "Name:Murderous Rider\n")
                self.assertIsNone(forgeread.script_for({"name": "Nobody"}))

    def test_available_needs_both_dirs(self):
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(forgeread, "ROOT", d):
                self.assertFalse(forgeread.available())
                tree(d, {forgeread.CARDS_DIR + "/a/x.txt": "Name:Foo\n", forgeread.TOKENS_DIR + "/t.txt": "Name:T\n"})
                self.assertTrue(forgeread.available())

    def test_the_index_cache_is_keyed_by_the_pins_commit(self):
        with tempfile.TemporaryDirectory() as d:
            tree(d, {"repo/" + forgeread.CARDS_DIR + "/a/x.txt": "Name:Foo\n",
                     "repo/" + forgeread.TOKENS_DIR + "/t.txt": "Name:T\n"})
            cache = os.path.join(d, "forge_index.json")
            with open(cache, "w") as f:
                json.dump({"commit": "old", "cards": {"stale": "x"}, "tokens": {}}, f)
            with mock.patch.object(forgeread, "ROOT", os.path.join(d, "repo")), \
                    mock.patch.object(forgeread, "INDEX_PATH", cache), \
                    mock.patch.object(forgeread, "pin", lambda: {"commit": "new"}):
                forgeread._INDEX.clear()
                idx = forgeread.index()
                self.assertEqual(idx["cards"], {"foo": forgeread.CARDS_DIR + "/a/x.txt"})
                with open(cache) as f:
                    self.assertEqual(json.load(f)["commit"], "new")
            forgeread._INDEX.clear()


if __name__ == "__main__":
    unittest.main()
