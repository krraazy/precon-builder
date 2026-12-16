"""The primer as data (data/primer/) must say what docs/primer/ says: every number quotes its line."""
import os
import re
import unittest

from pcb.audit import primer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def document(name):
    with open(os.path.join(ROOT, "docs", "primer", name), encoding="utf-8") as f:
        return f.read()


def numbers_in_text(text):
    return {float(n) for n in re.findall(r"\d+(?:\.\d+)?", text)}


def numbers_in(node):
    """Every number in a node's values, its own sourced children left out (they quote their own line)."""
    if isinstance(node, bool) or node is None or isinstance(node, str):
        return []
    if isinstance(node, (int, float)):
        return [abs(float(node))]
    items = [v for k, v in node.items() if k != "src"] if isinstance(node, dict) else node
    return [n for v in items if not (isinstance(v, dict) and "src" in v) for n in numbers_in(v)]


def walk_sourced(node, path=""):
    if isinstance(node, dict):
        if "src" in node:
            yield path, node
        for k, v in node.items():
            yield from walk_sourced(v, "%s/%s" % (path, k))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk_sourced(v, "%s/%d" % (path, i))


def unsourced_numbers(node, path=""):
    if isinstance(node, dict):
        if "src" in node:
            return [x for k, v in node.items() if isinstance(v, dict) for x in unsourced_numbers(v, path + "/" + k)
                    if "src" in v]
        return [x for k, v in node.items() for x in unsourced_numbers(v, path + "/" + k)]
    if isinstance(node, list):
        return [x for i, v in enumerate(node) for x in unsourced_numbers(v, "%s/%d" % (path, i))]
    return [path] if isinstance(node, (int, float)) and not isinstance(node, bool) else []


class Primer(unittest.TestCase):
    def check_quotes(self, data, doc):
        seen = 0
        for path, node in walk_sourced(data):
            self.assertIn(node["src"], doc, path)
            have = numbers_in_text(node["src"])
            for n in numbers_in(node):
                self.assertIn(n, have, path)
                seen += 1
        return seen

    def test_every_number_is_quoted_from_the_document(self):
        self.assertGreater(self.check_quotes(primer.load(), document("Core_Engine.md")), 200)

    def test_every_module_number_is_quoted_from_its_document(self):
        for key in primer.modules():
            self.assertGreater(self.check_quotes(primer.load_module(key), document("Archetype_Module_Template.md")), 5)

    def test_no_number_without_a_source(self):
        self.assertEqual(unsourced_numbers(primer.load()), [])
        self.assertEqual(unsourced_numbers(primer.load_module("aristocrats")), [])

    def test_version_matches_the_document(self):
        self.assertIn("Primer v%s" % primer.load()["version"], document("Core_Engine.md").splitlines()[0])

    def test_any_low_leak_blocks(self):
        self.assertIn("Any LOW leak, any up-shift, any unresolved card, or any hard-limit violation",
                      document("Core_Engine.md"))

    def test_game_changers_match_wotc(self):
        gc = primer.load()["game_changers"]
        self.assertEqual({k: len(v) for k, v in gc.items()},
                         {"fast_mana": 12, "disruption": 17, "tutors": 15, "resource": 11, "combo": 4})
        self.assertEqual(len({n for v in gc.values() for n in v}), 59)

    def test_game_changers_are_real_cards(self):
        from tests import helpers
        names = [n for v in primer.load()["game_changers"].values() for n in v]
        self.assertEqual([n for n in names if n.lower() not in helpers.cdb().by_name], [])

    def test_odds_reproduce_b9(self):
        for k, n, pct in ((8, 9, 54.7), (12, 11, 77.8), (10, 7, 53.7), (8, 18, 81.2), (4, 25, 69.4)):
            self.assertAlmostEqual(primer.odds(k, n) * 100, pct, delta=0.06)

    def test_aristocrats_buckets(self):
        b = primer.load_module("aristocrats")["buckets"]
        self.assertEqual([(b[k]["floor"], b[k]["target"]) for k in ("bodies", "outlets", "payoffs")],
                         [(12, 15), (8, 10), (6, 7)])


if __name__ == "__main__":
    unittest.main()
