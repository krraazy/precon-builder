"""The audit as the page draws it (pcb/audit/page.py): plain words, every number, a mana value spread and target each."""
import json
import re
import unittest

from pcb import audit
from pcb.audit import page, primer, report
from tests import helpers
from tests.test_audit_cli import LIST, run


def rows(p):
    out = [r for c in p["categories"] for r in [c["main"]] + c["subs"]]
    return out + (p["archetype"]["parts"] if p["archetype"] else []) + p["rules"] + p["curve"]["notes"]


class Payload(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = run()
        cls.page = page.payload(cls.audit)

    def category(self, key):
        return next(c for c in self.page["categories"] if c["key"] == key)

    def test_each_row_says_how_far_off_it_is_and_why(self):
        metrics = {m.key: m for m in self.audit.metrics}
        for r in rows(self.page):
            m = metrics[r["key"]]
            off = m.value is not None and m.status not in ("ON", "NOT MEASURED")
            self.assertEqual(r["gap"] > 0, off, r["key"])
        ramp = self.category("ramp")["subs"][0]
        self.assertIn("Never below 8", ramp["why"])
        self.assertFalse([w for r in rows(self.page) for w in r["why"] if "Primer" in w])

    def test_every_finding_has_a_row_to_open(self):
        shown = {r["key"] for r in rows(self.page)} | {r["key"] for c in self.page["categories"] for r in c["also"]} | \
            {r["key"] for r in self.page["archetype"]["also"]}
        self.assertEqual({f["key"] for f in self.page["findings"] if f["key"]} - shown, set())

    def test_crowded_piles(self):
        own = min(6, self.audit.dials.commander_mv)
        status = {m.key: m for m in self.audit.metrics}
        full = {p["mv"]: p["crowded"] for p in self.page["curve"]["piles"]}
        self.assertEqual(full.pop(own), status["commander_mv_cap"].status == "HIGH")
        self.assertEqual(sum(full.values()), status["crowded"].value)

    def test_brackets_compare(self):
        b = self.page["brackets"]
        self.assertEqual([x["aim"] for x in b["game_changers"]], ["none", "none", "up to 3", "up to 6"])
        self.assertEqual([x["aim"] for x in b["two_card_combos"]], ["none", "none", "none", "no target"])
        mine = self.page["settings"]["bracket"] - 1
        for r in self.page["rules"]:
            if r["key"] in b:
                self.assertEqual(b[r["key"]][mine]["aim"], r["aim"], r["key"])

    def test_stress_tests_keep_the_answers(self):
        self.assertEqual(sorted(t["title"] for t in self.page["tests"]), sorted(self.page["unmeasured"]))
        known = {r["key"] for r in rows(self.page)}
        self.assertTrue(all(set(t["numbers"]) <= known for t in self.page["tests"]))
        p = page.payload(self.audit, {"stress_2": {"result": "fails", "note": "no recursion"}})
        t = next(t for t in p["tests"] if t["key"] == "stress_2")
        self.assertEqual((t["result"], t["note"]), ("fails", "no recursion"))
        self.assertEqual(p["verdict"], self.page["verdict"])

    def test_it_is_json(self):
        json.dumps(self.page)

    def test_every_number_is_on_the_page(self):
        shown = {r["key"] for r in rows(self.page)} | {z["key"] for r in rows(self.page) for z in r["zones"]}
        wanted = {m.key for m in self.audit.metrics if m.group != "unmeasured"}
        self.assertEqual(wanted - shown, set())
        self.assertEqual(len(self.page["unmeasured"]), 6)

    def test_every_spell_category_shows_its_spread_and_its_target(self):
        for c in self.page["categories"]:
            if c["key"] == "lands":
                continue
            for r in [c["main"]] + c["subs"]:
                if r["key"] == "two_job":
                    continue
                self.assertEqual(len(r["by_mv"]), 6, r["key"])
                self.assertTrue(r["mv_target"], r["key"])
        self.assertEqual(self.category("plan")["subs"][-1]["key"], "two_job")

    def test_no_target_is_said_not_invented(self):
        r = next(r for r in self.category("plan")["subs"] if r["key"] == "recursion")
        self.assertEqual((r["mv_target"], r["zones"]), ("No mana value target in the primer.", []))

    def test_zones(self):
        zone = lambda key: {r["key"]: [(z["from"], z["to"]) for z in r["zones"]] for r in rows(self.page)}[key]
        self.assertEqual(zone("ramp"), [(1, 2), (3, 6)])
        self.assertEqual(zone("card_advantage"), [(1, 3), (4, 6)])
        self.assertEqual(zone("targeted"), [(1, 2)])
        self.assertEqual(zone("resets"), [(1, 4)])
        self.assertEqual(zone("protection"), [(1, 3)])
        self.assertEqual(zone("bucket:bodies"), [(1, 3)])
        ramp = self.category("ramp")["main"]["zones"][0]
        self.assertEqual((ramp["have"], ramp["said"], ramp["span"]), ("1", "too few", "1 to 2 mana"))

    def test_piles_hold_every_spell_once(self):
        piles = self.page["curve"]["piles"]
        self.assertEqual([p["ideal"] for p in piles], list(primer.curve(self.audit.dials).values()))
        laid = [c for p in piles for c in p["cards"]]
        spells = [e.card["name"] for e in self.audit.deck.entries if "Land" not in e.card["type_line"]]
        self.assertEqual(sorted(laid), sorted(spells))
        self.assertTrue(set(laid) <= set(self.page["cards"]))

    def test_cards_say_what_they_count_as(self):
        saw = self.page["cards"]["Saw in Half"]
        self.assertTrue(all(set(j) == {"key", "label", "why", "sure"} for j in saw["jobs"]))
        self.assertFalse(next(j for j in saw["jobs"] if j["key"] == "targeted")["sure"])
        self.assertEqual(self.page["cards"]["Bojuka Bog"]["written"], "Barrow-Downs")

    def test_words_stay_plain(self):
        text = []

        def walk(v, key=None):
            if isinstance(v, dict):
                [walk(x, k) for k, x in v.items()]
            elif isinstance(v, list):
                [walk(x, key) for x in v]
            elif isinstance(v, str) and key not in ("key", "kind", "status", "state", "image", "role", "profile", "ladder", "module", "jobs_here"):
                text.append(v)
        walk({k: v for k, v in self.page.items() if k != "settings"})
        found = re.findall(r"\b(LOW|HIGH|ON|MV|WD|P1|B3|dial|leak|tagger|confidence|up_shift|accelerator|bucket)\b", "\n".join(text))
        self.assertEqual(found, [])


class Verdict(unittest.TestCase):
    def test_blocked(self):
        v = page.payload(run())["verdict"]
        self.assertEqual(v["state"], "no")
        self.assertRegex(v["headline"], r"^Not signed off yet")

    def test_findings_are_sorted_into_fix_look_and_kept(self):
        a = run(accepted={"targeted": "my table is fine with it"})
        p = page.payload(a)
        kept = [f for f in p["findings"] if f["group"] == "kept"]
        self.assertEqual([(f["key"], f["reason"]) for f in kept], [("targeted", "my table is fine with it")])
        self.assertTrue(all(f["can_keep"] for f in p["findings"] if f["group"] == "fix" and f["key"] == "ramp_early"))

    def test_an_unread_card_cant_be_kept(self):
        f = page.payload(run(LIST + "1 Viscera Sear\n"))["findings"]
        f = next(x for x in f if x["kind"] == "unresolved")
        self.assertFalse(f["can_keep"])
        self.assertEqual((f["line"], f["suggestions"][0]), ("1 Viscera Sear", "Viscera Seer"))

    def test_an_illegal_deck_cant_be_kept(self):
        f = next(x for x in page.payload(run())["findings"] if x["key"] == "size")
        self.assertFalse(f["can_keep"])

    def test_combos_that_werent_checked_are_said(self):
        r = next(r for r in page.payload(run(combos=None))["rules"] if r["key"] == "two_card_combos")
        self.assertEqual((r["value"], r["said"]), ("not checked", "not checked"))


class Check(unittest.TestCase):
    def test_check_gives_the_same_audit_as_run(self):
        a = run()
        b = audit.check(helpers.cdb(), a.deck, a.dials, combos=[])
        self.assertEqual([(m.key, m.value, m.status) for m in a.metrics], [(m.key, m.value, m.status) for m in b.metrics])


class Curve(unittest.TestCase):
    def test_the_download_and_the_page_agree_on_split_cards(self):
        a = run(LIST + "1 Wear // Tear\n1 Fire // Ice\n")
        have = [p["have"] for p in page.payload(a)["curve"]["piles"]]
        text = report.render(a)
        self.assertEqual([int(n) for n in re.findall(r"(\d+)   ideal", text)], have)


class Confirm(unittest.TestCase):
    def test_the_question_reads_as_a_sentence(self):
        c = next(c for c in page.payload(run())["confirm"] if c["name"] == "Saw in Half")
        self.assertEqual([j["ask"] for j in c["jobs"]], ["removal"])
