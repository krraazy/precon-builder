"""Design mode end to end with fake Claude replies: stage order, draft fallback, failures. Offline."""
import unittest

from pcb import claude, designmode
from tests import helpers


class Run(unittest.TestCase):
    def test_full_run_reports_stages_in_order_and_totals_100(self):
        stages = []
        st = helpers.run_fake_design(progress=lambda s, m: stages.append(s))
        self.assertEqual(stages, list(designmode.STAGES))
        self.assertEqual(st["mode"], "design")
        self.assertEqual(1 + sum(d["qty"] for d in st["deck"]), 100)
        dm = st["design_mode"]
        self.assertTrue(dm["curated"])
        self.assertEqual(dm["concept"]["name"], "Library Heist")
        self.assertEqual(dm["report"]["total"], 100)
        self.assertEqual(set(dm["report"]["calls"]), {"identity", "scoring", "curation"})
        self.assertIn("A", dm["discovery"])

    def test_curation_failure_keeps_the_draft(self):
        st = helpers.run_fake_design(curation_reply="refusal")
        dm = st["design_mode"]
        self.assertFalse(dm["curated"])
        self.assertTrue(any("Curation didn't run" in x for x in dm["report"]["limitations"]))
        self.assertEqual(dm["report"]["total"], 100)

    def test_signature_only_lists_cards_in_the_final_deck(self):
        in_deck = next(d["name"] for d in helpers.design_state()["deck"] if d["slot"] == "synergy")
        sig = [{"name": in_deck, "role": "r", "concept_link": "c", "over": ""},
               {"name": "Shadowspear", "role": "evasion", "concept_link": "mechanical only", "over": ""}]
        st = helpers.run_fake_design(curation_reply=dict(helpers.FAKE_CURATION, signature=sig))
        dm = st["design_mode"]
        self.assertEqual([s["name"] for s in dm["signature"]], [in_deck])
        self.assertTrue(any("Shadowspear" in x and "not in the final deck" in x for x in dm["report"]["limitations"]))

    def test_identity_failure_raises(self):
        with self.assertRaises(claude.ClaudeError):
            helpers.run_fake_design(identity_reply="refusal")

    def test_missing_art_is_a_limitation(self):
        st = helpers.run_fake_design(art=None)
        self.assertTrue(any("art" in x for x in st["design_mode"]["report"]["limitations"]))


if __name__ == "__main__":
    unittest.main()
