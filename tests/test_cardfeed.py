"""Daily card updates (pcb/cardfeed.py): a fresh copy for the audit, never a worse one. Offline; everything in a temp folder."""
import gzip
import json
import os
import sqlite3
import tempfile
import time
import unittest
from unittest import mock

from pcb import builder, cardfeed, db
from pcb.audit import measure, names, primer, session
from tests import helpers


def scry(n, name=None, **k):
    return dict({"oracle_id": "id-%d" % n, "name": name or "Card %d" % n, "mana_cost": "{1}", "cmc": 1.0, "layout": "normal",
                 "type_line": "Artifact", "oracle_text": "Draw a card.", "colors": [], "color_identity": [], "keywords": [],
                 "legalities": {"commander": "legal"}, "prices": {"usd": "1.50"}, "set": "tst", "game_changer": False,
                 "image_uris": {"normal": "https://cards.scryfall.io/x.jpg"}, "released_at": "2026-01-01"}, **k)


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base, self.root = os.path.join(tmp.name, "precon.db"), os.path.join(tmp.name, "live")
        con = db.connect(self.base)
        con.executemany(cardfeed.INSERT, [cardfeed.row(scry(i)) for i in range(50)] + [cardfeed.row(scry(99, "Sol Ring"))])
        con.execute("INSERT INTO card_tags VALUES ('id-1', 'ramp')")
        con.execute("INSERT INTO precons (deck_id, name, set_code) VALUES ('d', 'Deck', 'TST')")
        con.commit()
        con.close()
        self.before = self.read(self.base)
        self.feed = cardfeed.Feed(self.root, self.base)
        self.bulk = [scry(i) for i in range(50)] + [scry(99, "Sol Ring")]
        self.stamp, self.tag_pages, self.downloads = "2026-12-16T10:00:00+00:00", {"ramp": ["id-2"]}, 0
        for p in (mock.patch.object(cardfeed.net, "get_json", self.get), mock.patch.object(cardfeed.net, "download", self.download)):
            p.start()
            self.addCleanup(p.stop)

    def read(self, path):
        with open(path, "rb") as f:
            return f.read()

    def get(self, url, params=None, cache_days=7, retries=3):
        self.assertEqual(cache_days, 0)
        if "bulk-data" in url:
            if isinstance(self.stamp, Exception):
                raise self.stamp
            return {"updated_at": self.stamp, "jsonl_download_uri": "https://data.scryfall.io/oracle.jsonl.gz"}
        tag = params["q"].split()[0][5:]
        if isinstance(self.tag_pages, Exception):
            raise self.tag_pages
        ids = self.tag_pages.get(tag)
        return {"data": [{"oracle_id": i} for i in ids], "has_more": False} if ids else None

    def download(self, url, dest):
        self.downloads += 1
        with gzip.open(dest, "wt", encoding="utf-8") as f:
            f.write("\n".join(json.dumps(c) for c in self.bulk))

    def card(self, name):
        return builder.CardDB(db.connect(self.feed.path)).by_name.get(name.lower())


class Update(Case):
    def test_new_and_changed_cards_arrive(self):
        self.bulk[3]["oracle_text"] = "Draw two cards."
        self.bulk.append(scry(60, "Brand New Card"))
        self.assertEqual(self.feed.update()["state"], "updated")
        self.assertEqual(self.card("Brand New Card")["price_usd"], 1.5)
        self.assertEqual(self.card("Card 3")["oracle_text"], "Draw two cards.")
        s = self.feed.status()
        self.assertEqual((s["new"], s["changed"], s["error"], s["cards_from"]), (["Brand New Card"], 1, None, self.stamp))

    def test_the_tuned_database_is_never_touched(self):
        self.feed.update()
        self.assertEqual(self.read(self.base), self.before)

    def test_precons_come_along(self):
        self.feed.update()
        self.assertEqual(sqlite3.connect(self.feed.path).execute("SELECT count(*) FROM precons").fetchone()[0], 1)

    def test_nothing_new_downloads_nothing(self):
        self.feed.update()
        self.assertEqual(self.feed.update()["state"], "current")
        self.assertEqual(self.downloads, 1)

    def test_the_download_is_cleaned_up(self):
        self.feed.update()
        self.assertEqual(sorted(os.listdir(self.root)), ["cards.db", "status.json"])


class Trouble(Case):
    def test_scryfall_is_down(self):
        self.feed.update()
        good, self.stamp = self.read(self.feed.path), RuntimeError("failed to fetch")
        self.assertEqual(self.feed.update()["state"], "failed")
        self.assertEqual(self.read(self.feed.path), good)
        s = self.feed.status()
        self.assertIn("Scryfall", s["error"])
        self.assertEqual(s["cards_from"], "2026-12-16T10:00:00+00:00")

    def test_a_maintenance_page_is_not_card_data(self):
        self.stamp = json.JSONDecodeError("Expecting value", "<!DOCTYPE html>", 0)
        self.assertEqual(self.feed.update()["state"], "failed")
        self.assertFalse(os.path.exists(self.feed.path))

    def test_a_short_file_is_refused(self):
        self.feed.update()
        good, self.stamp = self.read(self.feed.path), "2026-12-17T10:00:00+00:00"
        self.bulk = self.bulk[:20]
        self.assertEqual(self.feed.update()["state"], "failed")
        self.assertEqual(self.read(self.feed.path), good)

    def test_a_file_with_holes_is_refused(self):
        for c in self.bulk[:40]:
            c["type_line"] = ""
        self.assertEqual(self.feed.update()["state"], "failed")
        self.assertFalse(os.path.exists(self.feed.path))

    def test_tags_failing_keeps_the_old_tags_and_the_new_cards(self):
        self.tag_pages = RuntimeError("down")
        self.bulk.append(scry(60, "Brand New Card"))
        self.assertEqual(self.feed.update()["state"], "updated")
        self.assertEqual(builder.CardDB(db.connect(self.feed.path)).tags["id-1"], {"ramp"})
        self.assertIsNone(self.feed.status()["tags_at"])

    def test_a_damaged_status_file_starts_over(self):
        self.feed.update()
        with open(os.path.join(self.root, "status.json"), "w") as f:
            f.write("{")
        self.assertTrue(self.feed.due())

    def test_one_update_at_a_time(self):
        with self.feed.lock:
            self.assertEqual(self.feed.update()["state"], "busy")


class Schedule(Case):
    def test_due(self):
        now = time.time()
        self.assertTrue(self.feed.due(now))
        self.feed.update()
        self.assertFalse(self.feed.due(now + 3600))
        self.assertTrue(self.feed.due(now + 25 * 3600))

    def test_a_failure_is_tried_again_within_hours(self):
        self.stamp = RuntimeError("down")
        self.feed.update()
        self.assertFalse(self.feed.due(time.time() + 60))
        self.assertTrue(self.feed.due(time.time() + 2 * 3600))

    def test_tags_refresh_weekly(self):
        self.feed.update()
        first = self.feed.status()["tags_at"]
        self.tag_pages, self.stamp = {"ramp": ["id-3"]}, "2026-12-17T10:00:00+00:00"
        self.feed.update()
        self.assertEqual(self.feed.status()["tags_at"], first)
        self.stamp = "2026-12-25T10:00:00+00:00"
        self.feed.update(now=time.time() + 8 * 86400)
        self.assertEqual(builder.CardDB(db.connect(self.feed.path)).tags["id-3"], {"ramp"})

    def test_open_falls_back_to_the_shipped_cards(self):
        self.assertFalse(self.feed.open().live)
        self.feed.update()
        self.assertTrue(self.feed.open().live)
        with open(self.feed.path, "wb") as f:
            f.write(b"not a database")
        self.assertFalse(self.feed.open().live)


class InTheAudit(unittest.TestCase):
    def test_fresh_legality_wins_over_the_primers_note(self):
        name, legal = next(iter(primer.load()["legality_changes"].items()))
        old = dict(helpers.card(name), legal_commander=0 if legal else 1)
        self.assertEqual(primer.legal(old), bool(legal))
        self.assertEqual(primer.legal(dict(old, live=True)), not legal)

    def test_a_new_game_changer_counts_and_is_reported(self):
        card = dict(helpers.card("Mind Stone"), game_changer=1, live=True)
        d = names.Deck([helpers.card("Teysa Karlov")], [names.Entry(card, 1, "Mind Stone")], [])
        m = next(m for m in measure.hard_limits(d, {}, 3, []) if m.key == "game_changers")
        self.assertEqual(m.value, 1)
        self.assertIn("Mind Stone", cardfeed.differs([card])["new_game_changers"])

    def test_a_card_that_left_the_database_becomes_an_unread_line(self):
        state = {"commanders": [helpers.card("Teysa Karlov")["oracle_id"]], "unread": [],
                 "cards": [{"id": "gone", "qty": 1, "written": "Old Name"}, {"id": "gone2", "qty": 2, "written": "Sol Ring"}]}
        d = session.deck(helpers.cdb(), state)
        self.assertEqual([(u.line, u.qty) for u in d.unresolved], [("1 Old Name", 1)])
        self.assertEqual([(e.card["name"], e.qty) for e in d.entries], [("Sol Ring", 2)])


if __name__ == "__main__":
    unittest.main()
