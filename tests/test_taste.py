import os
import tempfile
import unittest

from pcb import taste


class TasteLog(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "user", "taste.jsonl")

    def tearDown(self):
        self.dir.cleanup()

    def test_empty(self):
        t = taste.Taste(self.path)
        self.assertEqual(t.affinity("Sol Ring"), 0)
        self.assertEqual(t.summary(), "")

    def test_swaps_and_votes_persist_and_score(self):
        t = taste.Taste(self.path)
        t.record_swap("Anowon", "Murder", "proven", "Quietus Spike", "spice")
        t.record_vote("Anowon", "Quietus Spike", 1, "spice")
        t.record_vote("Anowon", "Bonehoard", -1, "engine")
        again = taste.Taste(self.path)  # reloads from disk
        self.assertEqual(len(again.events), 3)
        self.assertGreater(again.affinity("Quietus Spike"), 0.5)
        self.assertLess(again.affinity("Murder"), 0)
        self.assertLess(again.affinity("Bonehoard"), 0)
        self.assertLess(again.affinity("Quietus Spike"), 1)
        s = again.summary()
        self.assertIn("Quietus Spike", s.split("\n")[0])
        self.assertIn("Murder", s)
        self.assertIn("spice picks +2", s)

    def test_mode_is_recorded_when_given(self):
        t = taste.Taste(self.path)
        t.record_swap("Ygra", "A", "proven", "B", "design", mode="design")
        t.record_vote("Ygra", "B", 1, "design", mode="design")
        t.record_swap("Ygra", "C", "proven", "D", "proven")
        self.assertEqual([e.get("mode") for e in t.events], ["design", "design", None])

    def test_torn_line_is_skipped(self):
        t = taste.Taste(self.path)
        t.record_vote("A", "Sol Ring", 1)
        with open(self.path, "a") as f:
            f.write('{"type": "vote", "car')
        self.assertEqual(len(taste.Taste(self.path).events), 1)


if __name__ == "__main__":
    unittest.main()
