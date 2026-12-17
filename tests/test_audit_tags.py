"""pcb/audit/tags.py: what each card counts as. The fixture holds the primer's own rulings, card by card."""
import json
import os
import tempfile
import unittest

from pcb.audit import primer, tags
from tests import helpers

with open(os.path.join(helpers.FIXTURES, "primer_rulings.json"), encoding="utf-8") as _f:
    RULINGS = json.load(_f)


def tag(name, module=None, **k):
    return tags.tag(helpers.cdb(), helpers.card(name), primer.load_module(module) if module else None, **k)


class Tags(unittest.TestCase):
    def test_primer_rulings(self):
        for name, want in RULINGS.items():
            with self.subTest(card=name, rule=want["rule"]):
                got = tag(name, want.get("module"))
                for k in want["has"]:
                    self.assertIn(k, got)
                for k in want["not"]:
                    hit = [g for g in got if (g.startswith(k[:-1]) if k.endswith("*") else g == k)]
                    self.assertEqual(hit, [], [got[h].why for h in hit])
                if "one_of" in want:
                    self.assertEqual(sum(k in got for k in want["one_of"]), 1)
                for k in want.get("sure", []):
                    self.assertEqual(got[k].confidence, "rule", k)
                if want.get("unsure"):
                    self.assertIn("uncertain", {t.confidence for t in got.values()})
                if "land" in want:
                    self.assertEqual(got["land"].weight, want["land"])

    def test_effective_mv(self):
        for name, mv in (("Wayfarer's Bauble", 2), ("Mind Stone", 2), ("Crowded Crypt", 3), ("Gilded Lotus", 5)):
            self.assertEqual(tags.effective_mv(helpers.card(name)), mv, name)

    def test_every_tag_says_why(self):
        for name, want in RULINGS.items():
            for t in tag(name, want.get("module")).values():
                self.assertTrue(t.why.strip(), (name, t.key))
                self.assertIn(t.confidence, ("confirmed", "rule", "tagger", "uncertain"))

    def test_tagger_only_hit_is_not_called_rule_matched(self):
        c = dict(helpers.card("Sol Ring"), oracle_text="")
        self.assertEqual(tags.tag(helpers.cdb(), c)["ramp_early"].confidence, "tagger")

    def test_saw_in_half_goes_to_review(self):
        self.assertEqual(tag("Saw in Half")["targeted"].confidence, "uncertain")

    def test_a_modal_card_with_one_removal_mode_goes_to_review(self):
        self.assertEqual(tag("Abzan Charm")["targeted"].confidence, "uncertain")

    def test_overload_goes_to_review(self):
        self.assertEqual(tag("Cyclonic Rift")["targeted"].confidence, "uncertain")

    def test_partial_sweepers_and_single_treasures_go_to_review(self):
        for name, key in (("Aetherize", "reset"), ("Settle the Wreckage", "reset"), ("Deadly Dispute", "ramp_explosive"),
                          ("Kaya, Geist Hunter", "mass"), ("Exploration", "ramp_early")):
            self.assertEqual(tag(name)[key].confidence, "uncertain", name)

    def test_what_each_kind_of_deck_counts_twice(self):
        # Primer A4. Only the named profile gets the second job.
        keys = lambda name, profile: set(tags.tag(helpers.cdb(), helpers.card(name), profile=profile))
        self.assertIn("closer", keys("Lightning Bolt", "P2"))  # burn that can hit a player
        self.assertNotIn("closer", keys("Lightning Bolt", "P1"))
        self.assertNotIn("closer", keys("Swords to Plowshares", "P2"))
        self.assertIn("plan", keys("Cultivate", "P3"))  # land ramp is a landfall enabler
        self.assertNotIn("plan", keys("Cultivate", "P1"))
        self.assertNotIn("plan", keys("Sol Ring", "P3"))
        self.assertIn("proactive", keys("Brainstorm", "P4"))  # a cantrip is a play, never card advantage
        self.assertEqual({k for k in keys("Brainstorm", "P4") if k.startswith("ca_")}, set())
        self.assertNotIn("proactive", keys("Brainstorm", "P1"))
        self.assertIn("protection", keys("Propaganda", "P5"))  # pillowfort protects your life total
        self.assertNotIn("protection", keys("Propaganda", "P1"))
        self.assertNotIn("protection", keys("Collector Ouphe", "P5"))
        self.assertIn("closer", keys("Enlightened Tutor", "P7"))  # a tutor finds the combo
        self.assertNotIn("closer", keys("Enlightened Tutor", "P1"))

    def test_land_denial_is_certain_only_when_the_text_says_so(self):
        for name in ("Blood Moon", "Winter Orb", "Armageddon", "Ruination", "Jokulhaups", "Stasis", "Wildfire"):
            self.assertEqual(tag(name)["land_denial"].confidence, "rule", name)
        for name in ("Liliana, Dreadhorde General", "Whims of the Fates", "Gideon, Champion of Justice"):
            self.assertEqual(tag(name)["land_denial"].confidence, "uncertain", name)

    def test_your_own_blink_is_not_removal(self):
        self.assertNotIn("targeted", tag("Cloudshift"))

    def test_confirmed_override_wins_both_ways_and_persists(self):
        with tempfile.TemporaryDirectory() as d:
            p, c = os.path.join(d, "t.json"), helpers.card("Saw in Half")
            o = tags.Overrides(p)
            o.set(c, "targeted", False)
            o.set(c, "protection", True)
            got = tags.tag(helpers.cdb(), c, overrides=tags.Overrides(p).get(c["oracle_id"]))
            self.assertNotIn("targeted", got)
            self.assertNotIn("targeted_instant", got)  # the details go with the job
            self.assertEqual(got["protection"].confidence, "confirmed")
            self.assertIn("plan", got)

    def test_confirming_a_job_settles_its_details(self):
        got = tag("Cyclonic Rift", overrides={"targeted": True})
        self.assertEqual({got[k].confidence for k in got if k.startswith("targeted")}, {"confirmed"})

    def test_archetype_jobs_can_be_settled_by_their_plain_name(self):
        with tempfile.TemporaryDirectory() as d:
            o = tags.Overrides(os.path.join(d, "t.json"))
            c = helpers.card("Viscera Seer")
            o.set(c, "outlets", False)
            self.assertEqual(o.get(c["oracle_id"]), {"bucket:outlets": False})
            with self.assertRaises(ValueError):
                o.set(c, "bucket:nonsense", True)

    def test_override_rejects_unknown_jobs(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                tags.Overrides(os.path.join(d, "t.json")).set(helpers.card("Sol Ring"), "rampp", True)

    def test_no_card_crashes_the_reader(self):
        module = primer.load_module("aristocrats")
        for c in helpers.cdb().by_id.values():
            if c["legal_commander"]:
                tags.tag(helpers.cdb(), c, module)


if __name__ == "__main__":
    unittest.main()
