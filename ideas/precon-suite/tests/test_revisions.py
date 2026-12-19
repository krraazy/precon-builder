"""Saved builds and revisions on disk."""
import json
import os
import tempfile
import unittest

from pcb import revisions
from tests import helpers


class Revisions(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = revisions.Store(self.tmp.name)
        self.cdb = helpers.cdb()
        self.state = helpers.precon_state()
        self.bid = revisions.new_id()

    def swap_one(self, state):
        used = {e["name"] for e in state["deck"]}
        i = next(i for i, e in enumerate(state["deck"]) if e["slot"] == "synergy")
        new = next(e for e in state["pool"] if e["name"] not in used and e["primary"] == "synergy")
        old = state["deck"][i]["name"]
        state["deck"][i] = {"name": new["name"], "qty": 1, "slot": "synergy", "card": new["card"], "score": 1.0,
                            "why": "test", "tag": "pick", "replaced": old}
        return old, new["name"]

    def test_original_then_manual_round_trip(self):
        orig = self.store.save_revision(self.bid, self.state, "original")
        self.assertEqual((orig["source"], orig["diff"]), ("original", {"added": [], "cut": []}))
        self.state["revision"] = orig
        cut, added = self.swap_one(self.state)
        man = self.store.save_revision(self.bid, self.state, "manual")
        self.assertEqual(man["diff"], {"added": [added], "cut": [cut]})
        st = self.store.load_revision(self.cdb, man["rev_id"])
        self.assertEqual([e["name"] for e in st["deck"]], [e["name"] for e in self.state["deck"]])
        self.assertIs(st["deck"][0]["card"], self.cdb.by_name[st["deck"][0]["name"].lower()])
        self.assertEqual(st["skel"]["curve"], self.state["skel"]["curve"])  # int keys survive JSON
        self.assertIsInstance(st["pool"][0]["roles"], set)
        self.assertEqual(st["revision"]["rev_id"], man["rev_id"])
        self.assertEqual(sum(e["qty"] for e in st["deck"]), sum(e["qty"] for e in self.state["deck"]))

    def test_list_groups_newest_first(self):
        a = self.store.save_revision(self.bid, self.state, "original")
        self.state["revision"] = a
        b = self.store.save_revision(self.bid, self.state, "manual")
        groups = self.store.list_groups()
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["commander"], "Anowon, the Ruin Thief")
        self.assertEqual([r["rev_id"] for r in groups[0]["revisions"]], [b["rev_id"], a["rev_id"]])
        self.assertNotIn("deck", groups[0]["revisions"][0])

    def test_comment_lineage(self):
        a = self.store.save_revision(self.bid, self.state, "original")
        self.state["revision"] = a
        b = self.store.save_revision(self.bid, self.state, "revised", comment="fewer counterspells")
        self.state["revision"] = b
        c = self.store.save_revision(self.bid, self.state, "revised", comment="more theft")
        self.assertEqual(c["comments"], ["fewer counterspells", "more theft"])
        self.state["revision"] = c
        self.assertEqual(self.store.save_revision(self.bid, self.state, "manual")["comments"], c["comments"])

    def test_overwrite_in_place_keeps_identity(self):
        a = self.store.save_revision(self.bid, self.state, "original")
        self.state["revision"] = a
        self.state["design"] = {"concept": {"name": "Library Heist"}}
        again = self.store.save_revision(self.bid, self.state, "original", rev_id=a["rev_id"])
        self.assertEqual((again["rev_id"], again["created"], again["name"]), (a["rev_id"], a["created"], "Library Heist"))
        self.assertEqual(len(self.store.list_groups()[0]["revisions"]), 1)

    def test_rule_fixes_are_kept_with_each_revision(self):
        fix = {"rule": "ramp", "detail": "Ramp 17 above", "cut": "Mind Stone", "add": "X"}
        self.state["rules"] = {"fixed": []}
        a = self.store.save_revision(self.bid, self.state, "original")
        self.state["rules"] = {"fixed": [fix]}  # the designer pass fixed a range, then re-saved in place
        self.store.save_revision(self.bid, self.state, "original", rev_id=a["rev_id"])
        self.assertEqual(self.store.load_revision(self.cdb, a["rev_id"])["rules"], {"fixed": [fix]})

    def test_delete_rules(self):
        a = self.store.save_revision(self.bid, self.state, "original")
        self.state["revision"] = a
        b = self.store.save_revision(self.bid, self.state, "manual")
        with self.assertRaises(ValueError):
            self.store.delete_revision(a["rev_id"])  # an original with siblings needs confirm
        self.assertEqual(self.store.delete_revision(b["rev_id"]), [b["rev_id"]])
        self.assertEqual(self.store.delete_revision(a["rev_id"]), [a["rev_id"]])
        self.assertEqual(os.listdir(os.path.join(self.tmp.name, "builds")), [])  # last revision took the build

    def test_confirmed_original_delete_takes_its_revisions(self):
        a = self.store.save_revision(self.bid, self.state, "original")
        self.state["revision"] = a
        b = self.store.save_revision(self.bid, self.state, "manual")
        self.assertEqual(sorted(self.store.delete_revision(a["rev_id"], confirm=True)),
                         sorted([a["rev_id"], b["rev_id"]]))
        self.assertEqual(self.store.list_groups(), [])

    def test_star_toggles(self):
        a = self.store.save_revision(self.bid, self.state, "original")
        self.assertTrue(self.store.star(a["rev_id"]))
        self.assertFalse(self.store.star(a["rev_id"]))

    def test_bad_ids_are_refused(self):
        for bad in ("../../etc/passwd", "abc", "", "ABCDEF123456", None):
            with self.assertRaises(ValueError):
                self.store.load_revision(self.cdb, bad)
            with self.assertRaises(ValueError):
                self.store.delete_revision(bad)

    def test_missing_card_names_the_card(self):
        a = self.store.save_revision(self.bid, self.state, "original")
        path = os.path.join(self.tmp.name, "revisions", a["rev_id"] + ".json")
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        data["deck"][0]["name"] = "Zzyzx the Unprinted"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        with self.assertRaises(ValueError) as cm:
            self.store.load_revision(self.cdb, a["rev_id"])
        self.assertIn("Zzyzx the Unprinted", str(cm.exception))

    def test_corrupt_revision_file_is_skipped(self):
        self.store.save_revision(self.bid, self.state, "original")
        with open(os.path.join(self.tmp.name, "revisions", "0123456789ab.json"), "w", encoding="utf-8") as f:
            f.write('{"rev_id": "0123')
        self.assertEqual(len(self.store.list_groups()[0]["revisions"]), 1)


    def test_valid_json_with_the_wrong_shape_is_skipped(self):
        a = self.store.save_revision(self.bid, self.state, "original")
        for name, data in (("0123456789ab", {"rev_id": "0123456789ab"}), ("0123456789ac", {"rev_id": 5}),
                           ("0123456789ad", ["not", "a", "dict"])):
            with open(os.path.join(self.tmp.name, "revisions", name + ".json"), "w", encoding="utf-8") as f:
                json.dump(data, f)
        self.assertEqual([r["rev_id"] for r in self.store.list_groups()[0]["revisions"]], [a["rev_id"]])
        self.assertEqual(self.store.delete_revision(a["rev_id"]), [a["rev_id"]])
        with self.assertRaises(ValueError):
            self.store.load_revision(self.cdb, "0123456789ab")


if __name__ == "__main__":
    unittest.main()
