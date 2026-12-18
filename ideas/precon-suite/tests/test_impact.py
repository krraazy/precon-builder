"""Swap impact: the precon numbers before and after a change, and the notes worth showing."""
import unittest

from pcb import builder, impact, roles
from tests import helpers


def row(metric, value, lo, hi):
    flag = "ok" if lo - 0.01 <= value <= hi + 0.01 else ("low" if value < lo else "high")
    return {"metric": metric, "value": value, "precon_median": (lo + hi) / 2, "precon_range": [lo, hi], "flag": flag}


def stats(removal=9, avg=3.1, curve2=10, target2=10.0, gcs=0, tutors=0):
    return {"rows": {"Removal": row("Removal", removal, 8, 10), "Avg mana value": row("Avg mana value", avg, 2.9, 3.4)},
            "curve": [{"mv": k, "count": curve2 if k == 2 else 5, "target": target2 if k == 2 else 5.0}
                      for k in range(8)],
            "game_changers": gcs, "tutors": tutors}


class Notes(unittest.TestCase):
    def test_leaving_the_range_is_a_warning(self):
        out = impact.notes(stats(removal=8), stats(removal=7), 2)
        self.assertEqual(out, [{"text": "Removal 8 → 7, below the range (precons 8–10)", "level": "warn"}])

    def test_moving_to_the_edge_is_info(self):
        out = impact.notes(stats(removal=9), stats(removal=8), 2)
        self.assertEqual(out, [{"text": "Removal 9 → 8, at the low end (precons 8–10)", "level": "info"}])

    def test_neutral_swap_has_no_notes(self):
        self.assertEqual(impact.notes(stats(), stats(), 2), [])

    def test_avg_mana_value_only_warns_when_it_leaves_the_range(self):
        self.assertEqual(impact.notes(stats(avg=3.1), stats(avg=3.0), 2), [])
        out = impact.notes(stats(avg=3.35), stats(avg=3.5), 2)
        self.assertEqual(out[0]["level"], "warn")
        self.assertIn("Avg mana value 3.35 → 3.5, above the range", out[0]["text"])

    def test_curve_bucket_moving_away_from_target(self):
        out = impact.notes(stats(curve2=9, target2=11.0), stats(curve2=8, target2=11.0), 2)
        self.assertEqual(out, [{"text": "2-drops 9 → 8 (precon ≈ 11)", "level": "info"}])
        self.assertEqual(impact.notes(stats(curve2=10), stats(curve2=11), 2), [])  # 1 off target: not worth a note

    def test_game_changer_over_the_bracket(self):
        out = impact.notes(stats(gcs=0), stats(gcs=1), 2)
        self.assertEqual(out, [{"text": "Game Changers 0 → 1; bracket 2 allows 0", "level": "warn"}])
        self.assertEqual(impact.notes(stats(gcs=0), stats(gcs=1), 4), [])

    def test_combo_notes(self):
        two = {"cards": ["A", "B"], "produces": ["Infinite mana"], "size": 2, "infinite": True}
        three = {"cards": ["A", "B", "C"], "produces": ["Infinite tokens"], "size": 3, "infinite": True}
        self.assertEqual(impact.combo_notes([], [two], 2),
                         [{"text": "Completes a 2-card combo (A + B); bracket 2 doesn't allow it.", "level": "warn"}])
        self.assertEqual(impact.combo_notes([], [three], 2),
                         [{"text": "Completes a combo: A + B + C → Infinite tokens", "level": "info"}])
        self.assertEqual(impact.combo_notes([two], [two], 2), [])


class Stats(unittest.TestCase):
    def test_stats_match_validate_and_count_every_nonland(self):
        st = helpers.precon_state()
        s = impact.stats(helpers.cdb(), helpers.model(), st["info"], st["skel"], st["deck"], 2)
        rep = builder.validate(helpers.cdb(), helpers.model(), st["info"], st["skel"], st["deck"], 2)
        self.assertEqual({r["metric"]: r["value"] for r in rep["comparison"]},
                         {k: v["value"] for k, v in s["rows"].items()})
        self.assertEqual(sum(c["count"] for c in s["curve"]), sum(1 for e in st["deck"] if e["slot"] != "land"))
        self.assertEqual(len(s["curve"]), 8)

    def test_cutting_removal_for_a_theme_card_lowers_removal(self):
        st, cdb = helpers.precon_state(), helpers.cdb()
        deck = st["deck"]
        i = next(i for i, e in enumerate(deck) if roles.primary_role(cdb.roles(e["card"])) == "removal")
        used = {e["name"] for e in deck}
        filler = next(e for e in st["pool"] if e["name"] not in used and e["primary"] == "synergy")
        after = deck[:i] + [dict(filler, qty=1, slot=deck[i]["slot"])] + deck[i + 1:]
        b = impact.stats(cdb, helpers.model(), st["info"], st["skel"], deck, 2)
        a = impact.stats(cdb, helpers.model(), st["info"], st["skel"], after, 2)
        self.assertEqual(a["rows"]["Removal"]["value"], b["rows"]["Removal"]["value"] - 1)


if __name__ == "__main__":
    unittest.main()
