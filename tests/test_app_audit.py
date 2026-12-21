"""Audit mode through the web API: start, swap, undo, keep, answer, save. Offline; temp user data."""
import collections
import copy
import os
import tempfile
import threading
import unittest
from unittest import mock

os.environ.setdefault("PCB_NO_VENV", "1")
import app  # noqa: E402
from pcb import cardfeed  # noqa: E402
from pcb.audit import fixes, imports, store, tags  # noqa: E402
from tests import helpers  # noqa: E402
from tests.test_audit_fixes import POOL, TEYSA, pool  # noqa: E402

FULL = TEYSA + "29 Swamp\n28 Plains\n"


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name
        self.combos = mock.Mock(return_value=[])
        for p in (mock.patch.object(app, "prefetch_images", lambda urls: None),
                  mock.patch.object(app.pool, "find_combos", self.combos),
                  mock.patch.object(app, "AUDITS", store.Store(os.path.join(tmp.name, "audits"))),
                  mock.patch.object(tags, "OVERRIDES_PATH", os.path.join(tmp.name, "card_tags.json")),
                  mock.patch.object(app, "AUDIT_POOLS", collections.OrderedDict()),
                  mock.patch.object(fixes, "commander_pool", lambda *a: pool(*POOL)),
                  mock.patch.object(fixes, "flavor_notes", lambda *a: lambda card: "")):
            p.start()
            self.addCleanup(p.stop)

    def start(self, text=FULL, **k):
        return app.api_audit_start(dict({"text": text, "bracket": 3, "role": "accelerator", "module": "aristocrats"}, **k))

    def count(self, p, name):
        return (p["cards"].get(name) or {"qty": 0})["qty"]


class Start(Case):
    def test_paste(self):
        p = self.start()
        self.assertEqual((p["commanders"], len(p["id"]), p["name"]), (["Teysa Karlov"], 12, "Teysa Karlov"))
        self.assertFalse(p["can_undo"])
        self.assertIn("1 Sol Ring", p["decklist"])

    def test_no_commander_asks_for_one(self):
        with self.assertRaisesRegex(ValueError, "commander"):
            self.start("1 Sol Ring\n1 Mind Stone\n")
        self.assertEqual(self.start("1 Sol Ring\n1 Mind Stone\n", commander="Teysa Karlov")["commanders"], ["Teysa Karlov"])

    def test_empty_and_huge_lists(self):
        for text, said in (("  ", "Paste"), ("1 Sol Ring\n" * 5000, "too long"), (None, "Paste")):
            with self.assertRaisesRegex(ValueError, said):
                self.start(text)

    def test_the_role_question_is_asked(self):
        with self.assertRaisesRegex(ValueError, "still win"):
            self.start(role=None, module=None)

    def test_bad_settings_read_plainly(self):
        for k in ({"bracket": "x"}, {"bracket": 5}, {"module": "../../x"}, {"role": "boss"}):
            with self.assertRaises(ValueError):
                self.start(**k)

    def test_combos_unchecked_when_spellbook_is_down(self):
        self.combos.return_value = None
        p = self.start()
        self.assertEqual(next(r for r in p["rules"] if r["key"] == "two_card_combos")["value"], "not checked")


class Tests(Case):
    def test_an_answer_is_saved_and_checked(self):
        p = self.start()
        app.api_audit_test({"id": p["id"], "key": "stress_1", "result": "holds", "note": "<b>" * 400})
        t = next(t for t in app.api_audit_open({"id": p["id"]})["tests"] if t["key"] == "stress_1")
        self.assertEqual((t["result"], len(t["note"])), ("holds", 500))
        self.assertFalse(app.api_audit_open({"id": p["id"]})["can_undo"])
        for bad in ({"key": "nope"}, {"key": "stress_1", "result": "maybe"}):
            with self.assertRaises(ValueError):
                app.api_audit_test(dict(bad, id=p["id"]))


class Change(Case):
    def test_swap_and_undo(self):
        p = self.start()
        q = app.api_audit_swap({"id": p["id"], "cut": "Mind Stone", "add": "Fellwar Stone"})
        self.assertEqual((self.count(q, "Mind Stone"), self.count(q, "Fellwar Stone"), q["can_undo"]), (0, 1, True))
        self.assertEqual(q["changes"], [{"cut": "Mind Stone", "add": "Fellwar Stone"}])
        u = app.api_audit_undo({"id": p["id"]})
        self.assertEqual((u["decklist"], u["can_undo"]), (p["decklist"], False))
        with self.assertRaisesRegex(ValueError, "Nothing to undo"):
            app.api_audit_undo({"id": p["id"]})

    def test_a_typed_card_by_any_printed_name(self):
        p = self.start()
        q = app.api_audit_swap({"id": p["id"], "cut": "Swamp", "add": "croft manor"})
        self.assertEqual(self.count(q, "Command Tower"), 2)  # the deck's own copy plus this one: the rules say so
        self.assertIn("singleton", [f["key"] for f in q["findings"] if f["group"] == "fix"])

    def test_an_unknown_card_names_close_ones(self):
        p = self.start()
        with self.assertRaisesRegex(ValueError, "Did you mean Viscera Seer"):
            app.api_audit_swap({"id": p["id"], "cut": "Swamp", "add": "Viscera Sear"})

    def test_two_clicks_at_once_both_count(self):
        p = self.start()
        ts = [threading.Thread(target=app.api_audit_swap, args=({"id": p["id"], "cut": c, "add": a},))
              for c, a in (("Mind Stone", "Fellwar Stone"), ("Solemn Simulacrum", "Selfless Spirit"))]
        [t.start() for t in ts]
        [t.join() for t in ts]
        q = app.api_audit_open({"id": p["id"]})
        self.assertEqual([self.count(q, n) for n in ("Fellwar Stone", "Selfless Spirit", "Mind Stone")], [1, 1, 0])

    def test_ideas(self):
        p = self.start()
        got = app.api_audit_ideas({"id": p["id"], "key": "protection"})
        self.assertTrue(got["ideas"])
        self.assertTrue(all(i["add_card"]["name"] == i["add"] for i in got["ideas"]))
        self.assertTrue(app.api_audit_ideas({"id": p["id"], "card": "Mind Stone"})["ideas"])

    def test_preview_of_a_typed_card(self):
        p = self.start()
        got = app.api_audit_ideas({"id": p["id"], "card": "Mind Stone", "add": "Grave Pact"})["ideas"]
        self.assertEqual([(i["cut"], i["add"]) for i in got], [("Mind Stone", "Grave Pact")])

    def test_settings_re_audit(self):
        p = self.start()
        q = app.api_audit_settings({"id": p["id"], "bracket": 2, "role": "core_engine", "module": None})
        self.assertEqual((q["settings"]["bracket"], q["archetype"]), (2, None))

    def test_unread_lines(self):
        p = self.start(FULL + "1 Viscera Sear\n1 Gibberish Zzz\n")
        q = app.api_audit_line({"id": p["id"], "line": "1 Viscera Sear", "name": "Selfless Spirit"})
        self.assertEqual(self.count(q, "Selfless Spirit"), 1)
        q = app.api_audit_line({"id": p["id"], "line": "1 Gibberish Zzz", "name": None})
        self.assertFalse([f for f in q["findings"] if f["kind"] == "unresolved"])


    def test_two_identical_unread_lines_settle_one_at_a_time(self):
        p = self.start(FULL + "1 Viscera Sear\n1 Viscera Sear\n")
        q = app.api_audit_line({"id": p["id"], "line": "1 Viscera Sear", "name": "Selfless Spirit"})
        self.assertEqual(len([f for f in q["findings"] if f["kind"] == "unresolved"]), 1)

    def test_combos_are_checked_again_when_spellbook_comes_back(self):
        self.combos.return_value = None
        p = self.start()
        self.combos.return_value = []
        q = app.api_audit_open({"id": p["id"]})
        self.assertEqual(next(r for r in q["rules"] if r["key"] == "two_card_combos")["value"], "0")


class Keep(Case):
    def finding(self, p, key):
        return next(f for f in p["findings"] if f["key"] == key)

    def test_keep_and_take_back(self):
        p = self.start()
        self.assertEqual(self.finding(p, "protection")["group"], "fix")
        q = app.api_audit_keep({"id": p["id"], "key": "protection", "reason": "flavor"})
        self.assertEqual((self.finding(q, "protection")["group"], self.finding(q, "protection")["reason"]), ("kept", "flavor"))
        self.assertEqual(self.finding(app.api_audit_open({"id": p["id"]}), "protection")["group"], "kept")
        q = app.api_audit_keep({"id": p["id"], "key": "protection", "keep": False})
        self.assertEqual(self.finding(q, "protection")["group"], "fix")

    def test_it_comes_back_when_the_number_gets_worse(self):
        p = self.start()
        app.api_audit_keep({"id": p["id"], "key": "targeted_artench"}) if any(
            f["key"] == "targeted_artench" for f in p["findings"]) else None
        app.api_audit_keep({"id": p["id"], "key": "ramp"}) if any(f["key"] == "ramp" for f in p["findings"]) else None
        app.api_audit_keep({"id": p["id"], "key": "card_advantage"})
        q = app.api_audit_swap({"id": p["id"], "cut": "Night's Whisper", "add": "Swamp"})
        self.assertEqual(self.finding(q, "card_advantage")["group"], "fix")

    def test_an_illegal_deck_cant_be_kept(self):
        p = self.start(FULL + "1 Boros Charm\n")
        with self.assertRaisesRegex(ValueError, "has to be fixed"):
            app.api_audit_keep({"id": p["id"], "key": "color_identity"})


class Answers(Case):
    def test_an_answer_is_remembered_for_every_deck(self):
        p = self.start()
        self.assertIn("Saw in Half", [c["name"] for c in p["confirm"]])
        q = app.api_audit_tag({"id": p["id"], "card": "Saw in Half", "key": "targeted", "value": False})
        self.assertNotIn("targeted", [j["key"] for j in q["cards"]["Saw in Half"]["jobs"]])
        self.assertNotIn("targeted", [j["key"] for j in self.start()["cards"]["Saw in Half"]["jobs"]])
        self.assertEqual(q["cards"]["Saw in Half"]["answers"], {"targeted": False})
        q = app.api_audit_tag({"id": p["id"], "card": "Saw in Half", "key": "targeted", "value": None})
        self.assertIn("targeted", [j["key"] for j in q["cards"]["Saw in Half"]["jobs"]])


    def test_an_answer_from_a_deleted_audit_isnt_saved(self):
        p = self.start()
        app.api_audit_delete({"id": p["id"]})
        with self.assertRaises(ValueError):
            app.api_audit_tag({"id": p["id"], "card": "Saw in Half", "key": "targeted", "value": False})
        self.assertFalse(os.path.exists(tags.OVERRIDES_PATH))

    def test_answers_about_another_archetype_have_names(self):
        p = self.start()
        app.api_audit_tag({"id": p["id"], "card": "Blood Artist", "key": "bucket:payoffs", "value": False})
        q = self.start(module=None)
        self.assertEqual(q["job_names"]["bucket:payoffs"], "Payoffs for creatures dying")


class Saved(Case):
    def test_list_open_delete(self):
        p = self.start()
        self.assertEqual([a["id"] for a in app.api_audits()["audits"]], [p["id"]])
        self.assertEqual(app.AUDITS.load(p["id"])["owner"], "local")
        app.api_audit_delete({"id": p["id"]})
        self.assertEqual(app.api_audits()["audits"], [])
        with self.assertRaises(ValueError):
            app.api_audit_open({"id": p["id"]})

    def test_bad_ids(self):
        for i in ("../../app", "", None, "x" * 12):
            with self.assertRaises(ValueError):
                app.api_audit_open({"id": i})

    def test_a_damaged_file_is_skipped(self):
        p = self.start()
        with open(os.path.join(self.dir, "audits", "aaaaaaaaaaaa.json"), "w") as f:
            f.write("{")
        self.assertEqual([a["id"] for a in app.api_audits()["audits"]], [p["id"]])

    def test_report(self):
        p = self.start()
        self.assertIn("Mana curve", app.api_audit_report({"id": p["id"]})["text"])


class FreshCards(Case):
    """The audit reads the daily copy; Precon and Design modes keep the cards they were tuned on."""

    def setUp(self):
        super().setUp()
        self.feed = cardfeed.Feed(os.path.join(self.dir, "live"))
        for p in (mock.patch.object(app, "FEED", self.feed), mock.patch.object(app, "AUDIT_CDB", None)):
            p.start()
            self.addCleanup(p.stop)

    def fresh(self):
        cdb = copy.copy(app.CDB)
        new = dict(app.CDB.by_name["mind stone"], name="Brand New Rock", front_name="Brand New Rock", oracle_id="new", live=True)
        cdb.by_id, cdb.by_name, cdb.live = dict(app.CDB.by_id, new=new), dict(app.CDB.by_name, **{"brand new rock": new}), True
        return cdb

    def test_a_new_card_works_in_the_audit_only(self):
        p = self.start(FULL.replace("1 Mind Stone", "1 Brand New Rock"))
        self.assertEqual([f["line"] for f in p["findings"] if f["kind"] == "unresolved"], ["1 Brand New Rock"])
        with mock.patch.object(self.feed, "open", self.fresh):
            app.load_fresh_cards()
        q = self.start(FULL.replace("1 Mind Stone", "1 Brand New Rock"))
        self.assertEqual(self.count(q, "Brand New Rock"), 1)
        self.assertNotIn("brand new rock", app.CDB.by_name)
        self.assertIn("Brand New Rock", app.api_audit_cards("brand new")["names"])

    def test_new_cards_drop_old_ideas(self):
        app.AUDIT_POOLS["x"] = 1
        with mock.patch.object(self.feed, "open", self.fresh):
            app.load_fresh_cards()
        self.assertEqual(app.AUDIT_POOLS, {})

    def test_the_page_says_how_old_the_cards_are(self):
        self.assertEqual(self.start()["card_data"]["from"], cardfeed.SHIPPED)
        self.feed._say(cards_from="2026-12-16T10:00:00+00:00", error="Scryfall isn't answering right now.")
        self.assertEqual(self.start()["card_data"]["from"], cardfeed.SHIPPED)  # still reading the shipped cards
        with mock.patch.object(self.feed, "open", self.fresh):
            app.load_fresh_cards()
        d = self.start()["card_data"]
        self.assertEqual((d["from"], d["error"]), ("2026-12-16", "Scryfall isn't answering right now."))

    def test_a_card_that_left_can_still_be_settled(self):
        p = self.start()
        s = app.AUDITS.load(p["id"])
        s["cards"][0].update(id="gone", written="Gone Card")
        app.AUDITS.save(s)
        q = app.api_audit_open({"id": p["id"]})
        line = next(f["line"] for f in q["findings"] if f["kind"] == "unresolved")
        r = app.api_audit_line({"id": p["id"], "line": line, "name": "Sol Ring"})
        self.assertFalse([f for f in r["findings"] if f["kind"] == "unresolved"])


class Imports(unittest.TestCase):
    DECK = {"name": "Teysa's Deal", "categories": [{"name": "Commander", "includedInDeck": True, "isPremier": True},
                                                  {"name": "Maybeboard", "includedInDeck": False}],
            "cards": [{"quantity": 1, "categories": ["Commander"], "card": {"oracleCard": {"name": "Teysa Karlov"}}},
                      {"quantity": 2, "categories": ["Lands"], "card": {"oracleCard": {"name": "Swamp"}}},
                      {"quantity": 1, "categories": ["Maybeboard"], "card": {"oracleCard": {"name": "Sol Ring"}}},
                      {"quantity": 1, "categories": [], "deletedAt": "2020", "card": {"oracleCard": {"name": "Plains"}}}]}

    def test_archidekt_link(self):
        with mock.patch.object(imports.net, "get_json", return_value=self.DECK) as get:
            name, text = imports.read("https://www.archidekt.com/decks/123456/teysas_deal")
        self.assertEqual(get.call_args[0][0], "https://archidekt.com/api/decks/123456/")
        self.assertEqual((name, text), ("Teysa's Deal", "Commander\n1 Teysa Karlov\n\nDeck\n2 Swamp"))

    def test_a_private_or_missing_deck(self):
        with mock.patch.object(imports.net, "get_json", return_value=None):
            with self.assertRaisesRegex(ValueError, "public"):
                imports.read("archidekt.com/decks/1")

    def test_moxfield_links_say_what_to_do(self):
        with self.assertRaisesRegex(ValueError, "Export"):
            imports.read("https://www.moxfield.com/decks/abc")

    def test_other_links(self):
        with self.assertRaisesRegex(ValueError, "Archidekt"):
            imports.read("https://example.com/decks/1")

    def test_csv(self):
        text = '"Count","Tradelist Count","Name","Edition"\n"1","0","Teysa, Orzhov Scion","gpt"\n"12","0","Swamp","m10"\n'
        self.assertEqual(imports.read(text), (None, "1 Teysa, Orzhov Scion\n12 Swamp"))
        self.assertEqual(imports.read("Quantity,Name,Categories\n1,Teysa Karlov,Commander\n1,Sol Ring,Ramp\n"),
                         (None, "Commander\n1 Teysa Karlov\n\nDeck\n1 Sol Ring"))

    def test_archidekt_keeps_each_cards_printing(self):
        deck = {"name": "Teysa", "cards": [
            {"quantity": 1, "categories": ["Commander"],
             "card": {"oracleCard": {"name": "Teysa Karlov"}, "edition": {"editioncode": "rna"}, "collectorNumber": "212"}},
            {"quantity": 1, "categories": ["Ramp"],
             "card": {"oracleCard": {"name": "Sol Ring"}, "edition": {"editioncode": "plst"}, "collectorNumber": "C21-263"}},
            {"quantity": 2, "categories": [], "card": {"oracleCard": {"name": "Swamp"}, "edition": "odd", "collectorNumber": ""}}]}
        with mock.patch.object(imports.net, "get_json", return_value=deck):
            self.assertEqual(imports.read("archidekt.com/decks/1")[1],
                             "Commander\n1 Teysa Karlov (RNA) 212\n\nDeck\n1 Sol Ring (PLST) C21-263\n2 Swamp")

    def test_csv_keeps_each_cards_printing(self):
        moxfield = ('"Count","Tradelist Count","Name","Edition","Condition","Language","Foil","Tags","Last Modified",'
                    '"Collector Number","Alter","Proxy","Purchase Price"\n'
                    '"1","0","Sol Ring","c21","Near Mint","English","foil","","2026-12-01","263","False","False",""\n'
                    '"1","0","Mind Stone","","Near Mint","English","","","2026-12-01","","False","False",""\n')
        self.assertEqual(imports.read(moxfield), (None, "1 Sol Ring (C21) 263\n1 Mind Stone"))
        archidekt = ("Quantity,Name,Edition Name,Edition Code,Collector Number,Category\n"
                     "1,Teysa Karlov,Ravnica Allegiance,rna,212,Commander\n1,Sol Ring,Commander 2021,c21,263,Ramp\n")
        self.assertEqual(imports.read(archidekt)[1], "Commander\n1 Teysa Karlov (RNA) 212\n\nDeck\n1 Sol Ring (C21) 263")

    def test_plain_text_is_untouched(self):
        self.assertEqual(imports.read("1 Sol Ring\n1 Swamp"), (None, "1 Sol Ring\n1 Swamp"))


if __name__ == "__main__":
    unittest.main()
