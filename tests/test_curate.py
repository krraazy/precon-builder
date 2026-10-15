"""Design mode's scoring, assembly and curation. Fake clients and no combo lookups: offline, no key, no cost."""
import collections
import copy
import json
import tempfile
import unittest
from unittest import mock

from pcb import builder, curate, designer, discover, identity, packages, roles
from tests import helpers
from tests.helpers import FakeClient, block


def anowon_discovery():
    cdb, model = helpers.cdb(), helpers.model()
    info = builder.analyze_commander(cdb, "Anowon, the Ruin Thief")
    builder.resolve_theme(cdb, info, None)
    out = discover.discover(cdb, model, info, helpers.FAKE_IDENTITY, 2, 25.0, discover.FlavorIndex("/nonexistent"),
                            fetch_theme=lambda s, t: None)
    return info, out


class Scoring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info, cls.found = anowon_discovery()
        cls.cands = cls.found["candidates"]

    def score(self, answer, cands=None):
        with tempfile.TemporaryDirectory() as d:
            return curate.score_candidates(helpers.FAKE_IDENTITY, cands or self.cands, "",
                                           FakeClient([block("text", json.dumps(answer))]), d)

    def test_total_formula(self):
        self.assertEqual(curate.total(5, 5, 5, 5), 40.0)
        self.assertEqual(curate.total(0, 0, 0, 0), 0.0)
        self.assertEqual(curate.total(4, 3, 2, 1), 22.8)  # 8 x (.35 x 4 + .30 x 3 + .20 x 2 + .15 x 1)

    def test_popularity_never_changes_a_total(self):
        a, b = copy.deepcopy(self.cands[0]), copy.deepcopy(self.cands[1])
        a.update(incl_best=0.95, lift=9.0, all_incl=0.9)
        b.update(incl_best=0.0, lift=0.0, all_incl=0.0)
        same = {"M": 3, "T": 4, "E": 1, "R": 2, "purpose": "thematic", "jobs": [], "links": [], "evidence": ["rules"],
                "reason": "r"}
        out = self.score({"scores": [dict(same, name=a["name"]), dict(same, name=b["name"])]}, [a, b])
        self.assertEqual(out["scored"][0]["total"], out["scored"][1]["total"])

    def test_clamps_drops_unknown_and_logs_missing(self):
        answer = {"scores": [
            {"name": self.cands[0]["name"], "M": 7, "T": -1, "E": 2, "R": "x", "purpose": "vibes",
             "jobs": ["evasion", "bogus"], "evidence": ["rules", "vibes"], "reason": "r"},
            {"name": "Not A Candidate", "M": 5, "T": 5, "E": 5, "R": 5, "jobs": [], "evidence": [], "reason": "r"},
            {"name": self.cands[0]["name"], "M": 1, "T": 1, "E": 1, "R": 1, "jobs": [], "evidence": [], "reason": "dupe"}]}
        out = self.score(answer)
        self.assertEqual(len(out["scored"]), 1)
        s = out["scored"][0]
        self.assertEqual((s["M"], s["T"], s["E"], s["R"], s["purpose"]), (5, 0, 2, 0, ""))
        self.assertEqual((s["jobs"], s["evidence"]), (["evasion"], ["rules"]))
        text = " ".join(out["limitations"])
        self.assertIn("Not A Candidate", text)
        self.assertIn("got no score", text)

    def test_front_face_name_matches(self):
        dfc = next(c for c in helpers.cdb().by_id.values() if " // " in c["name"] and c.get("front_name"))
        entry = discover.new_entry(helpers.cdb(), dfc)
        answer = {"scores": [{"name": dfc["front_name"], "M": 3, "T": 3, "R": 3, "E": 3, "jobs": [],
                              "evidence": ["rules"], "reason": "r"}]}
        out = self.score(answer, [entry])
        self.assertEqual(out["scored"][0]["name"], dfc["name"])

    def test_prompt_shows_evidence_without_making_it_a_score(self):
        p = curate.score_prompt(helpers.FAKE_IDENTITY, self.cands)
        self.assertIn("found by", p)
        self.assertIn("EDHREC: in", p)
        self.assertIn("never as a reason by themselves", curate.SCORE_SYSTEM)
        self.assertIn("rogue_bodies", p)

    def test_scores_carry_experience_and_purpose(self):
        ans = helpers.fake_scores(self.cands)
        ans["scores"][0].update(E=4, purpose="experiential")
        s = next(e for e in self.score(ans)["scored"] if e["name"] == self.cands[0]["name"])
        self.assertEqual((s["E"], s["purpose"]), (4, "experiential"))
        self.assertNotIn("D", s)
        self.assertIn("never reward obscurity", curate.SCORE_RUBRIC.lower())
        self.assertEqual(curate.SCORE_SCHEMA["properties"]["scores"]["items"]["properties"]["purpose"]["enum"],
                         curate.PURPOSES)

    def test_links_are_cleaned_and_capped(self):
        names = [e["name"] for e in self.cands[:5]]
        ans = helpers.fake_scores(self.cands)
        ans["scores"][0]["links"] = [names[1], "Not A Candidate", names[0], names[1], names[2], names[3], names[4]]
        out = {e["name"]: e for e in self.score(ans)["scored"]}
        self.assertEqual(out[names[0]]["links"], names[1:4])  # no unknown name, no self-link, no repeat, at most 3
        self.assertEqual(out[names[1]]["links"], [])  # one-way here; packages.links_graph counts it both ways
        self.assertIn("links", curate.SCORE_SCHEMA["properties"]["scores"]["items"]["required"])


def scored_for(found, info):
    with tempfile.TemporaryDirectory() as d:
        return curate.score_candidates(helpers.FAKE_IDENTITY, found["candidates"], "",
                                       FakeClient([block("text", json.dumps(helpers.fake_scores(found["candidates"])))]),
                                       d)["scored"]


@mock.patch.object(builder, "find_combos", return_value=[])
class Assembly(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info, cls.found = anowon_discovery()
        cls.skel = builder.make_skeleton(helpers.model(), cls.info, None)
        cls.scored = scored_for(cls.found, cls.info)

    def build(self, jobs=None, info=None, skel=None, scored=None, base=None, max_price=25.0, bracket=2):
        return curate.assemble(helpers.cdb(), helpers.model(), info or self.info, skel or self.skel,
                               self.scored if scored is None else scored,
                               self.found["base_pool"] if base is None else base,
                               helpers.FAKE_IDENTITY["jobs"] if jobs is None else jobs, bracket, max_price)

    def test_draft_is_legal_and_totals_100(self, _):
        deck, pool, combos, moves = self.build()
        rep = builder.validate(helpers.cdb(), helpers.model(), self.info, self.skel, deck, 2)
        self.assertEqual(rep["total"], 100)
        self.assertEqual(rep["issues"], [])

    def test_role_counts_match_the_skeleton(self, _):
        deck, *_ = self.build()
        slots = collections.Counter(d["slot"] for d in deck)
        for r in ("ramp", "draw", "removal"):
            self.assertEqual(slots[r], self.skel[r], r)

    def test_role_slots_hold_proven_picks_or_upgrades_that_do_the_job(self, _):
        deck, pool, combos, moves = self.build()
        proven = curate.precon_roles(helpers.cdb(), helpers.model(), self.info, self.skel, self.found["base_pool"], 2)
        upgraded = {(m["add"], m["job"]) for m in moves}
        for d in deck:
            if d["slot"] in builder.ROLE_SLOTS and d["name"] not in proven:
                self.assertIn((d["name"], d["slot"]), upgraded)
                self.assertTrue(curate.performs(helpers.cdb(), d["card"], d["slot"]), d["name"])

    def test_role_tagged_theme_cards_compete_for_theme_slots(self, _):
        deck, pool, *_ = self.build()
        proven = curate.precon_roles(helpers.cdb(), helpers.model(), self.info, self.skel, self.found["base_pool"], 2)
        moved = [d for d in deck if d["slot"] != "land" and d["name"] not in proven
                 and set(helpers.cdb().roles(d["card"])) & {"ramp", "draw"}]
        self.assertTrue(moved)  # theme cards that also ramp/draw still make the deck...
        for d in moved:  # ...and take a ramp/draw slot only when their own text does that job
            if d["slot"] in builder.ROLE_SLOTS:
                self.assertTrue(curate.performs(helpers.cdb(), d["card"], d["slot"]), d["name"])

    def test_only_scored_cards_staples_and_lands_are_played(self, _):
        deck, pool, *_ = self.build()
        for d in deck:  # role slots are the Precon builder's proven picks; every theme slot is a scored card
            if d["slot"] == "synergy":
                self.assertIn("total", d, d["name"])
                self.assertEqual(d["tag"], "design")

    def test_balancing_fills_a_short_job_without_breaking_others(self, _):
        loose = [dict(j, min=0) for j in helpers.FAKE_IDENTITY["jobs"]]
        before = curate.job_counts(self.build(loose)[0], loose)["rogue_bodies"]
        tight = [dict(j, min=before + 3) if j["id"] == "rogue_bodies" else dict(j, min=0) for j in loose]
        deck, pool, combos, moves = self.build(tight)
        after = curate.job_counts(deck, tight)["rogue_bodies"]
        self.assertGreater(after, before)
        job_moves = [m for m in moves if m["job"] not in builder.ROLE_SLOTS]  # role upgrades are listed too
        self.assertTrue(job_moves)
        self.assertTrue(all(m["job"] == "rogue_bodies" for m in job_moves))
        self.assertEqual(sum(d["qty"] for d in deck), self.skel["slots"])

    def test_cold_commander_still_gets_100(self, _):
        cold = [dict(e, incl_best=0.0, lift=0.0, bracket_incl=0.0, all_incl=0.0) for e in self.found["base_pool"]]
        found = discover.discover(helpers.cdb(), helpers.model(), dict(self.info, themes=[]), helpers.FAKE_IDENTITY,
                                  2, 25.0, discover.FlavorIndex("/nonexistent"), base_pool=cold,
                                  fetch_theme=lambda s, t: None)
        deck, *_ = self.build(scored=scored_for(found, self.info), base=found["base_pool"])
        self.assertEqual(sum(d["qty"] for d in deck), self.skel["slots"])

    def test_tiny_price_cap_still_100(self, _):
        cdb, model = helpers.cdb(), helpers.model()
        base = builder.candidate_pool(cdb, model, self.info, None, 1, 1.0)
        found = discover.discover(cdb, model, self.info, helpers.FAKE_IDENTITY, 1, 1.0,
                                  discover.FlavorIndex("/nonexistent"), base_pool=base, fetch_theme=lambda s, t: None)
        deck, *_ = self.build(scored=scored_for(found, self.info), base=base, max_price=1.0, bracket=1)
        self.assertEqual(sum(d["qty"] for d in deck), self.skel["slots"])
        self.assertTrue(all((d["card"].get("price_usd") or 0) <= 1.0 for d in deck
                            if "Basic" not in (d["card"].get("type_line") or "")))

    @mock.patch("pcb.edhrec.commander_page", return_value=None)
    @mock.patch.object(builder, "proxy_pages", return_value=[])
    def test_partner_pair_totals_100(self, _proxy, _page, _combo):
        cdb, model = helpers.cdb(), helpers.model()
        info = builder.analyze_commander(cdb, "Halana, Kessig Ranger", "Alena, Kessig Trapper")
        builder.resolve_theme(cdb, info, None)
        skel = builder.make_skeleton(model, info, None)
        found = discover.discover(cdb, model, info, helpers.FAKE_IDENTITY, 2, 25.0,
                                  discover.FlavorIndex("/nonexistent"), fetch_theme=lambda s, t: None)
        deck, *_ = self.build(info=info, skel=skel, scored=scored_for(found, info), base=found["base_pool"])
        rep = builder.validate(cdb, model, info, skel, deck, 2)
        self.assertEqual(rep["total"], 100)
        self.assertEqual(rep["issues"], [])


def change(cut, add, job="evasion", scores=(4, 4, 3, 3)):
    """A curation change. scores: Claude's own M/T/E/R for the add, used only when the scorer never rated it."""
    m, t, e, r = scores
    return {"cut": cut, "add": add, "job": job, "why": "because", "M": m, "T": t, "E": e, "R": r,
            "purpose": "thematic"}


def first_not_in(deck, names):
    used = {d["name"] for d in deck}
    return next(n for n in names if n not in used and helpers.cdb().by_name.get(n.lower()))


@mock.patch.object(builder, "find_combos", return_value=[])
class Curation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info, cls.found = anowon_discovery()
        cls.skel = builder.make_skeleton(helpers.model(), cls.info, None)
        with mock.patch.object(builder, "find_combos", return_value=[]):
            cls.deck, cls.pool, _, _ = curate.assemble(helpers.cdb(), helpers.model(), cls.info, cls.skel,
                                                       scored_for(cls.found, cls.info), cls.found["base_pool"],
                                                       helpers.FAKE_IDENTITY["jobs"])
        staples = {e["name"] for e in cls.pool if e.get("staple_rate", 0) >= curate.STAPLE}
        cls.theme = next(d["name"] for d in cls.deck if d["slot"] == "synergy" and d["name"] not in staples)
        cls.ramp = next(d["name"] for d in cls.deck if d["slot"] == "ramp" and d["name"] not in staples
                        and "M" not in d)  # an unscored proven pick, so any real ramp card is "as strong"
        cls.staple = next((d["name"] for d in cls.deck if d["name"] in staples and d["slot"] != "land"), None)

    def apply(self, changes, strong=()):
        """strong: names whose pool score is raised to M5 (the fake scorer gives jobless cards M2)."""
        pool = [dict(e, M=5) if e["name"] in strong else e for e in self.pool]
        return curate.apply_changes(helpers.cdb(), self.info, self.deck, pool, {"changes": changes},
                                    helpers.FAKE_IDENTITY["jobs"], 2, 25.0)

    def test_valid_theme_swap_applies(self, _):
        add = first_not_in(self.deck, ["Thieves' Guild Enforcer", "Fallen Shinobi", "Ninja of the Deep Hours",
                                       "Dimir Infiltrator"])
        deck, applied, rejected = self.apply([change(self.theme, add)], strong={add})
        self.assertEqual(rejected, [])
        new = next(d for d in deck if d["name"] == add)
        self.assertEqual((new["replaced"], new["_was"]["name"]), (self.theme, self.theme))
        self.assertIn("evasion", new["jobs"])
        self.assertEqual(sum(d["qty"] for d in deck), sum(d["qty"] for d in self.deck))

    def test_role_floor_allows_a_role_card_and_blocks_a_vanilla_one(self, _):
        ramp_add = first_not_in(self.deck, ["Dimir Signet", "Talisman of Dominance", "Mind Stone", "Fellwar Stone",
                                            "Thought Vessel"])
        _, applied, rejected = self.apply([change(self.ramp, ramp_add)], strong={ramp_add})
        self.assertEqual((len(applied), rejected), (1, []))
        vanilla = first_not_in(self.deck, ["Thieves' Guild Enforcer", "Fallen Shinobi", "Slither Blade",
                                           "Mist-Cloaked Herald", "Deathcult Rogue"])
        _, applied, rejected = self.apply([change(self.ramp, vanilla)])
        self.assertEqual(applied, [])
        self.assertIn("ramp slot", rejected[0]["reason"])

    def test_bad_changes_are_rejected_with_reasons(self, _):
        land = next(d["name"] for d in self.deck if d["slot"] == "land" and "Basic" not in d["card"]["type_line"])
        cases = [(change(self.theme, "Lightning Bolt"), "outside the color identity"),
                 (change(self.theme, "Not A Real Card Name"), "not a real card name"),
                 (change(self.theme, "Watery Grave"), "lands stay"),
                 (change(self.theme, first_not_in(self.deck, ["Damnation", "Crux of Fate", "Languish",
                                                              "Extinction Event", "Decree of Pain"])), "board wipe"),
                 (change(land, "Fallen Shinobi"), "lands stay"),
                 (change("Not In Deck", "Fallen Shinobi"), "isn't in the deck")]
        if self.staple:
            cases.append((change(self.staple, "Fallen Shinobi"), "auto-include"))
        for ch, why in cases:
            with self.subTest(add=ch["add"], cut=ch["cut"]):
                deck, applied, rejected = self.apply([ch])
                self.assertEqual(applied, [])
                self.assertIn(why, rejected[0]["reason"])
                self.assertEqual([d["name"] for d in deck], [d["name"] for d in self.deck])

    def test_role_swaps_need_the_job_done_at_least_as_well(self, _):
        cdb = helpers.cdb()
        staples = {e["name"] for e in self.pool if e.get("staple_rate", 0) >= curate.STAPLE}
        cuts = [d for d in self.deck if d["slot"] == "ramp" and d["name"] not in staples]
        used = {d["name"] for d in self.deck}
        real = [e for e in self.pool if e["name"] not in used and e["primary"] != "land" and "M" in e
                and curate.performs(cdb, e["card"], "ramp") and not e["card"].get("game_changer")]
        cut = next(c for c in cuts if any(e["M"] >= c.get("M", curate.BASE_M) for e in real))
        strong = next(e for e in real if e["M"] >= cut.get("M", curate.BASE_M))
        _, applied, rejected = self.apply([change(cut["name"], strong["name"])])
        self.assertEqual((len(applied), rejected), (1, []))
        weaker = dict(cuts[0], M=5)
        weak = next((e for e in real if e["M"] < 5), None)
        if weak:
            self.assertIn("weaker", curate.role_floor(cdb, weaker, weak["card"], {weak["name"]: weak}))
        good = [e for e in real if e["M"] >= 5]
        many = [change(c["name"], e["name"]) for c, e in zip(cuts, good)]
        _, applied, _ = self.apply(many)
        self.assertEqual(len(applied), len(many))  # no blanket cap: each swap is judged on the job

    def test_a_wipe_can_replace_a_wipe(self, _):
        wipe = next(d["name"] for d in self.deck if d["slot"] == "wipe")
        add = first_not_in(self.deck, ["Damnation", "Crux of Fate", "Languish", "Extinction Event", "Decree of Pain"])
        _, applied, rejected = self.apply([change(wipe, add)], strong={add})
        self.assertEqual((len(applied), rejected), (1, []))

    def test_change_limit(self, _):
        theme = [d["name"] for d in self.deck if d["slot"] == "synergy" and "total" in d]
        adds = [e["name"] for e in self.pool if "total" in e and e["primary"] == "synergy"
                and e["name"] not in {d["name"] for d in self.deck}]
        changes = [change(c, a) for c, a in zip(theme, adds)][:curate.MAX_CHANGES + 3]
        _, applied, rejected = self.apply(changes)
        self.assertLessEqual(len(applied), curate.MAX_CHANGES)
        if len(applied) == curate.MAX_CHANGES and len(changes) > curate.MAX_CHANGES:
            self.assertTrue(any("limit" in r["reason"] for r in rejected))

    def test_combo_add_is_reverted(self, combo_mock):
        add = first_not_in(self.deck, ["Fallen Shinobi", "Thieves' Guild Enforcer", "Dimir Infiltrator"])
        deck, applied, _ = self.apply([change(self.theme, add)], strong={add})
        combo_mock.return_value = [{"cards": [add, "Sol Ring"], "size": 2, "infinite": True, "produces": ["x"]}]
        deck, combos, rejected = curate.revert_combos(self.info, deck, 2, [])
        self.assertIn(self.theme, {d["name"] for d in deck})
        self.assertNotIn(add, {d["name"] for d in deck})
        self.assertIn("2-card infinite", rejected[0]["reason"])

    def test_notes_apply_but_not_to_basics(self, _):
        basic = next(d["name"] for d in self.deck if "Basic" in (d["card"].get("type_line") or ""))
        notes = [{"name": self.theme, "label": "Enabler", "why": "new reason"}, {"name": basic, "label": "x", "why": "no"}]
        deck = curate.apply_notes(helpers.cdb(), self.deck, {"notes": notes})
        d = next(d for d in deck if d["name"] == self.theme)
        self.assertEqual((d["why"], d["label"]), ("new reason", "enabler"))
        self.assertNotEqual(next(d for d in deck if d["name"] == basic)["why"], "no")

    def test_report(self, _):
        call = {"usage": {}, "cost_usd": 0.4, "seconds": 3.0, "cached": False, "model": "m"}
        rep = curate.report(helpers.cdb(), helpers.model(), self.info, self.skel, self.deck, 2,
                            helpers.FAKE_IDENTITY, [], [], ["a limitation"], {"identity": call, "scoring": call})
        self.assertEqual((rep["total"], rep["legal"]), (100, True))
        self.assertEqual(rep["note"], "Theorycrafted; not playtested or simulated.")
        self.assertEqual((rep["claims"], rep["recall_claims"]), (3, 1))
        self.assertEqual(rep["limitations"], ["a limitation"])
        self.assertEqual(rep["cost_usd"], 0.8)
        self.assertEqual({j["id"] for j in rep["jobs"]}, {"rogue_bodies", "evasion", "mill_payoffs"})
        self.assertEqual(curate.report(helpers.cdb(), helpers.model(), self.info, self.skel, self.deck, 2,
                                       helpers.FAKE_IDENTITY, None, [], [], {})["combo_check"], "not run")

    def test_report_names_the_billing(self, _):
        sub = {"usage": {}, "cost_usd": 0.0, "seconds": 3.0, "cached": False, "model": "m", "billing": "subscription"}
        rep = curate.report(helpers.cdb(), helpers.model(), self.info, self.skel, self.deck, 2,
                            helpers.FAKE_IDENTITY, [], [], [], {"identity": sub, "scoring": dict(sub, cached=True)})
        self.assertEqual(rep["billing"], "subscription")
        self.assertEqual(rep["calls"]["identity"]["billing"], "subscription")
        api = dict(sub, billing="api", cost_usd=0.3)
        self.assertEqual(curate.report(helpers.cdb(), helpers.model(), self.info, self.skel, self.deck, 2,
                                       helpers.FAKE_IDENTITY, [], [], [], {"identity": api})["billing"], "api")

    def test_prompt_marks_staples_and_lists_runners_up(self, _):
        p = curate.curate_prompt(helpers.cdb(), self.info, helpers.FAKE_IDENTITY, self.skel, self.deck, self.pool,
                                 2, 25.0)
        if self.staple:
            self.assertIn("[staple]", p)
        self.assertIn("## rogue_bodies", p)
        self.assertIn("Skeleton roles", p)

    def test_a_card_cut_in_this_batch_cant_come_back(self, _):
        adds = [n for n in (e["name"] for e in self.pool if "total" in e) if n not in {d["name"] for d in self.deck}]
        other = next(d["name"] for d in self.deck if d["slot"] == "synergy" and d["name"] != self.theme
                     and self.pool and d["name"] not in {e["name"] for e in self.pool
                                                         if e.get("staple_rate", 0) >= curate.STAPLE})
        deck, applied, rejected = self.apply([change(self.theme, adds[0]), change(other, self.theme)],
                                             strong={adds[0], self.theme})
        self.assertEqual([x["add"] for x in applied], [adds[0]])
        self.assertIn("was cut earlier in this batch", rejected[0]["reason"])
        self.assertEqual(len({d["name"] for d in deck}), len(deck))

    def test_refill_finds_a_legal_unplayed_card_for_a_slot(self, _):
        refill = curate.refill_from(helpers.cdb(), self.info, self.pool, 2, 25.0)
        names = {d["name"] for d in self.deck}
        theme = refill("synergy", self.deck)
        self.assertEqual(theme["slot"], "synergy")
        self.assertNotIn(theme["name"], names)
        self.assertIsNot(curate.defensible(theme), False)
        ramp = refill("ramp", self.deck)
        self.assertTrue(curate.performs(helpers.cdb(), ramp["card"], "ramp"))
        self.assertNotIn(ramp["name"], names)

    def test_a_card_added_in_this_batch_cant_be_cut_again(self, _):
        adds = [n for n in (e["name"] for e in self.pool if "total" in e) if n not in {d["name"] for d in self.deck}]
        a, b = adds[0], adds[1]
        deck, applied, rejected = self.apply([change(self.theme, a), change(a, b)], strong={a, b})
        self.assertEqual([x["add"] for x in applied], [a])
        self.assertIn("added earlier in this batch", rejected[0]["reason"])

    def test_an_unscored_add_needs_a_defensible_purpose_and_is_self_scored(self, _):
        cdb = helpers.cdb()
        taken = {e["name"] for e in self.pool} | {d["name"] for d in self.deck}
        add = next(c["name"] for c in cdb.by_id.values() if c["name"] not in taken and not c.get("game_changer")
                   and roles.primary_role(cdb.roles(c)) == "synergy" and not designer._is_tutor(cdb, c)
                   and curate.is_body(c)  # a body, so Anowon's bodies floor stays out of this test
                   and designer.why_not(cdb, c, self.info, 2, 25.0, self.deck) is None)
        deck, applied, rejected = self.apply([change(self.theme, add, scores=(1, 5, 1, 2))])
        self.assertEqual(applied, [])
        self.assertIn("fails the purpose gate: M1 T5 E1", rejected[0]["reason"])
        deck, applied, rejected = self.apply([change(self.theme, add)])
        new = next(d for d in deck if d["name"] == add)
        self.assertEqual((new["self_scored"], new["M"], new["T"], new["E"], new["R"]), (True, 4, 4, 3, 3))


@mock.patch.object(builder, "find_combos")
class ComboRevert(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info, cls.found = anowon_discovery()
        cls.skel = builder.make_skeleton(helpers.model(), cls.info, None)
        cls.scored = scored_for(cls.found, cls.info)
        loose = [dict(j, min=0) for j in helpers.FAKE_IDENTITY["jobs"]]
        with mock.patch.object(builder, "find_combos", return_value=[]):
            base = curate.assemble(helpers.cdb(), helpers.model(), cls.info, cls.skel, cls.scored,
                                   cls.found["base_pool"], loose)[0]
            cls.before = curate.job_counts(base, loose)["rogue_bodies"]
            cls.tight = [dict(j, min=cls.before + 3) if j["id"] == "rogue_bodies" else j for j in loose]
            cls.deck, cls.pool, _, cls.moves = curate.assemble(helpers.cdb(), helpers.model(), cls.info, cls.skel,
                                                               cls.scored, cls.found["base_pool"], cls.tight)

    def test_report_is_legal_after_a_combo_revert(self, combo):
        add = self.moves[0]["add"]
        combo.side_effect = [[{"cards": [add, "Sol Ring"], "size": 2, "infinite": True, "produces": ["x"]}], []]
        deck, combos, rejected = curate.revert_combos(self.info, self.deck, 2, [])
        self.assertEqual(combos, [])
        rep = curate.report(helpers.cdb(), helpers.model(), self.info, self.skel, deck, 2, helpers.FAKE_IDENTITY,
                            combos, rejected, [], {})
        self.assertTrue(rep["legal"], rep["issues"])

    def test_a_revert_never_duplicates_a_card_that_moved(self, combo):
        """upgrade_roles moves a theme card into a role slot and refills its theme slot; the refill's _was is the card
        that moved. Reverting the refill must not put that card back a second time (Commander is singleton)."""
        nexus = {"name": "Nexus of Becoming", "slot": "synergy", "qty": 1}
        deck = [dict(nexus, slot="draw", _was={"name": "Thopter Spy Network", "slot": "draw", "qty": 1}),
                {"name": "Saheeli, the Sun's Brilliance", "slot": "synergy", "qty": 1, "_was": nexus}]
        bad = [{"cards": ["Saheeli, the Sun's Brilliance", "Sol Ring"], "size": 2, "infinite": True, "produces": []}]
        combo.side_effect = [bad, []]
        out, _, rejected = curate.revert_combos(self.info, deck, 2, [],
                                                refill=lambda slot, rest, skip: {"name": "Fresh Card", "slot": slot,
                                                                                  "qty": 1})
        self.assertEqual([d["name"] for d in out], ["Nexus of Becoming", "Fresh Card"])
        self.assertEqual(rejected[0]["add"], "Saheeli, the Sun's Brilliance")

    def test_a_refill_never_brings_back_the_card_it_reverts(self, combo):
        """Krenko with the bodies floor: upgrade_roles put Staff of Domination in a draw slot for Goblin Ringleader, the
        top-up re-added Ringleader as a body, so reverting Staff took a refill, and the refill picked Staff again."""
        card = helpers.card
        whisper = {"name": "Night's Whisper", "slot": "draw", "qty": 1, "card": card("Night's Whisper")}
        deck = [dict(whisper, slot="synergy"),
                {"name": "Staff of Domination", "slot": "draw", "qty": 1, "card": card("Staff of Domination"),
                 "_was": whisper}]
        pool = [{"name": n, "card": card(n), "primary": "draw", "score": s}
                for n, s in (("Staff of Domination", 9.0), ("Phyrexian Arena", 1.0))]
        combo.side_effect = [[{"cards": ["Staff of Domination", "Sol Ring"], "size": 2, "infinite": True,
                               "produces": ["x"]}], []]
        refill = curate.refill_from(helpers.cdb(), self.info, pool, 2, 25.0)
        out, combos, rejected = curate.revert_combos(self.info, deck, 2, [], refill)
        self.assertEqual([d["name"] for d in out], ["Night's Whisper", "Phyrexian Arena"])
        self.assertEqual((rejected[0]["add"], combos), ("Staff of Domination", []))

    def test_balancing_adds_are_reverted_when_they_complete_a_combo(self, combo):
        m = self.moves[0]
        combo.side_effect = [[{"cards": [m["add"], "Sol Ring"], "size": 2, "infinite": True, "produces": ["x"]}], []]
        deck, _, rejected = curate.revert_combos(self.info, self.deck, 2, [])
        names = {d["name"] for d in deck}
        self.assertNotIn(m["add"], names)
        self.assertIn(m["cut"], names)
        self.assertEqual(rejected[0]["add"], m["add"])

    def test_spellbook_down_after_revert_drops_the_reverted_combo(self, combo):
        add = self.moves[0]["add"]
        combo.side_effect = [[{"cards": [add, "Sol Ring"], "size": 2, "infinite": True, "produces": ["x"]}], None]
        deck, combos, _ = curate.revert_combos(self.info, self.deck, 2, [])
        self.assertFalse(any(add in c["cards"] for c in combos))
        self.assertIn(builder.COMBO_CHECK_SKIPPED, combos)


class Grounded(unittest.TestCase):
    """F1-F3 evidence through scoring, curation and the report."""

    @classmethod
    def setUpClass(cls):
        cls.info, cls.found = anowon_discovery()
        cls.skel = builder.make_skeleton(helpers.model(), cls.info, None)
        a, b = cls.found["candidates"][:2]
        cls.thief = dict(a, verified=[{"channel": "name", "match": "thief"}], baggage=[])
        cls.bad = dict(b, verified=[], baggage=[{"term": "Phyrexian", "where": "flavor_text", "why": "w"}])
        cls.brief = dict(helpers.FAKE_IDENTITY, depth={"jobs": {"evasion": 42}, "pool_depth": 300})

    def test_score_prompt_carries_verified_evidence_baggage_and_depth(self):
        p = curate.score_prompt(self.brief, [dict(self.thief, world="ZNR"), self.bad])
        self.assertIn("string match: name=thief", p)
        self.assertIn("world: first printed in ZNR", p)
        self.assertNotIn("treat it as fact", curate.SCORE_SYSTEM.lower())
        self.assertIn("not a theme link", curate.SCORE_SYSTEM)
        self.assertIn("BAGGAGE: Phyrexian (flavor_text)", p)
        self.assertIn("evasion: 42", p)
        self.assertIn("BAGGAGE", curate.SCORE_SYSTEM)

    def test_model_evidence_is_marked_confirmed_only_where_code_agrees(self):
        answer = {"scores": [{"name": self.thief["name"], "M": 3, "T": 4, "R": 2, "E": 1, "jobs": [],
                              "evidence": ["name", "lore", "set"], "reason": "r"}]}
        with tempfile.TemporaryDirectory() as d:
            out = curate.score_candidates(self.brief, [self.thief, dict(self.thief, name="x")][:1], "",
                                          FakeClient([block("text", json.dumps(answer))]), d)
            world = curate.score_candidates(self.brief, [dict(self.thief, world="ZNR")], "",
                                            FakeClient([block("text", json.dumps(answer))]), d + "w")
        s = out["scored"][0]
        self.assertEqual(s["confirmed"], ["name"])  # "set" isn't confirmed without a world
        self.assertEqual(world["scored"][0]["confirmed"], ["name", "set"])
        self.assertEqual(s["verified"], self.thief["verified"])
        self.assertIn("verified", curate.DESIGN_KEYS)
        self.assertIn("baggage", curate.DESIGN_KEYS)

    def test_curation_sees_baggage_and_can_keep_with_a_reason(self):
        self.assertIn("kept_despite_baggage", curate.CURATE_SCHEMA["required"])
        deck = [dict(d) for d in self._deck()]
        i = next(k for k, d in enumerate(deck) if d["slot"] == "synergy")
        deck[i] = dict(deck[i], baggage=[{"term": "Phyrexian", "where": "flavor_text", "why": "w"}])
        p = curate.curate_prompt(helpers.cdb(), self.info, self.brief, self.skel, deck, self.found["candidates"], 2,
                                 25.0)
        self.assertIn("[BAGGAGE: Phyrexian]", p)
        self.assertIn("kept_despite_baggage", curate.CURATE_SYSTEM)
        rep = curate.report(helpers.cdb(), helpers.model(), self.info, self.skel, deck, 2, self.brief, [], [], [], {},
                            kept=[{"name": deck[i]["name"], "why": "it's the only 1-drop outlet"}])
        flagged = [b for b in rep["baggage"] if b["name"] == deck[i]["name"]]
        self.assertEqual(flagged, [{"name": deck[i]["name"], "term": "Phyrexian", "where": "flavor_text",
                                    "kept_why": "it's the only 1-drop outlet"}])
        self.assertEqual(rep["depth"]["jobs"], {"evasion": 42})

    def test_curation_asks_for_custom_gaps_and_keeps_a_lightened_concept(self):
        self.assertIn("custom_gaps", curate.CURATE_SCHEMA["required"])
        self.assertIn("CUSTOM", curate.CURATE_SYSTEM)
        self.assertIn("C-light", curate.CURATE_SYSTEM)

    def _deck(self):
        with mock.patch.object(builder, "find_combos", return_value=[]):
            return curate.assemble(helpers.cdb(), helpers.model(), self.info, self.skel,
                                   scored_for(self.found, self.info), self.found["base_pool"],
                                   helpers.FAKE_IDENTITY["jobs"])[0]


class Performs(unittest.TestCase):
    """P1: a card only fills a role slot if its own rules text does the job (reminder text doesn't count)."""

    def test_role_text_check(self):
        cases = [("Gilded Goose", "ramp", True), ("Arcane Signet", "ramp", True), ("Cultivate", "ramp", True),
                 ("Prosperous Thief", "ramp", False),  # Treasure only appears in reminder text
                 ("Frogtosser Banneret", "ramp", False),  # a cost reducer, tagged ramp
                 ("Nature's Claim", "removal", True), ("Wear Down", "removal", True), ("Putrefy", "removal", True),
                 ("Damnation", "wipe", True), ("Creeping Corrosion", "wipe", True), ("Harmonize", "draw", True),
                 ("Ninja of the Deep Hours", "draw", True), ("Swiftfoot Boots", "protection", True),
                 ("Demonic Tutor", "tutor", True), ("Harmonize", "removal", False)]
        for name, role, want in cases:
            with self.subTest(card=name, role=role):
                self.assertEqual(curate.performs(helpers.cdb(), helpers.card(name), role), want)

    def test_staples_the_first_regexes_missed(self):
        """Spec G: real role cards worded differently from the first regexes."""
        cases = [("Farseek", "ramp"), ("Nature's Lore", "ramp"),
                 ("Three Visits", "ramp"),  # a land-type card, not "basic land"
                 ("Windfall", "draw"),  # "draws cards equal to"
                 ("Sylvan Library", "draw"),  # "draw two additional cards"
                 ("Chaos Warp", "removal"),  # "shuffles it into their library"
                 ("Darksteel Mutation", "removal"),  # an Aura: "loses all other abilities"
                 ("Akroma's Will", "protection"),  # "gain lifelink, indestructible, and protection"
                 ("Eldrazi Monument", "protection")]  # "have flying and indestructible"
        for name, role in cases:
            with self.subTest(card=name, role=role):
                self.assertTrue(curate.performs(helpers.cdb(), helpers.card(name), role))

    def test_deliberate_negatives_stay_rejected(self):
        cases = [("Smothering Tithe", "ramp"), ("Deadly Dispute", "ramp"),  # Treasure only in reminder text
                 ("Path to Exile", "ramp"),  # the opponent searches ("their library")
                 ("Mana Drain", "ramp"),  # "add an amount of {C}" next turn, a counterspell
                 ("Giant Growth", "removal"),  # untagged: rejected by the tag check; its text is checked below
                 ("Eternal Witness", "draw")]
        for name, role in cases:
            with self.subTest(card=name, role=role):
                self.assertFalse(curate.performs(helpers.cdb(), helpers.card(name), role))
        # Giant Growth is tagged only 'synergy', so performs() stops at the tag check. Check the widened removal regex
        # on its text directly: "Target creature gets +3/+3" must not read as removal.
        text = curate.REMINDER_RX.sub("", helpers.card("Giant Growth")["oracle_text"])
        self.assertIsNone(curate.ROLE_RX["removal"].search(text))


@mock.patch.object(builder, "find_combos", return_value=[])
class FunctionsNotCards(unittest.TestCase):
    """P1: role counts stay fixed; each role slot's card is replaceable by a better-themed card that does the job."""

    @classmethod
    def setUpClass(cls):
        cls.info, cls.found = anowon_discovery()
        cls.skel = builder.make_skeleton(helpers.model(), cls.info, None)
        cls.scored = scored_for(cls.found, cls.info)
        cls.proven = curate.precon_roles(helpers.cdb(), helpers.model(), cls.info, cls.skel, cls.found["base_pool"], 2)

    def build(self, scored):
        return curate.assemble(helpers.cdb(), helpers.model(), self.info, self.skel, scored, self.found["base_pool"],
                               helpers.FAKE_IDENTITY["jobs"], 2, 25.0)

    def boosted(self, pick):
        """The scored list with one candidate raised to M5 T5."""
        return [dict(e, M=5, T=5, total=curate.total(5, 5, e["E"], e["R"])) if pick(e) else e for e in self.scored]

    def test_a_better_themed_card_that_does_the_job_takes_a_role_slot(self, _):
        cdb = helpers.cdb()
        cand = next(e for e in self.scored if e["name"] not in self.proven and curate.performs(cdb, e["card"], "removal")
                    and not e["card"].get("game_changer"))
        deck, pool, combos, moves = self.build(self.boosted(lambda e: e["name"] == cand["name"]))
        hit = next(d for d in deck if d["name"] == cand["name"])
        self.assertIn(hit["slot"], builder.ROLE_SLOTS)
        self.assertTrue(curate.performs(cdb, hit["card"], hit["slot"]))
        self.assertTrue(hit.get("_was"))  # the proven card it replaced, so the combo revert can restore it
        slots = collections.Counter(d["slot"] for d in deck)
        for r in builder.ROLE_SLOTS:
            self.assertEqual(slots[r], self.skel[r], r)

    def test_a_card_that_only_looks_like_ramp_never_takes_a_ramp_slot(self, _):
        cdb = helpers.cdb()
        fake = [e for e in self.scored if "ramp" in e["roles"] and not curate.performs(cdb, e["card"], "ramp")]
        self.assertTrue(fake, "fixture should contain a card tagged ramp that doesn't ramp")
        names = {e["name"] for e in fake}
        deck, *_ = self.build(self.boosted(lambda e: e["name"] in names))
        self.assertFalse([d["name"] for d in deck if d["slot"] == "ramp" and d["name"] in names])

    def test_every_role_slot_card_does_its_job(self, _):
        cdb = helpers.cdb()
        deck, *_ = self.build(self.scored)
        for d in deck:
            if d["slot"] in builder.ROLE_SLOTS and d["name"] not in self.proven:
                self.assertTrue(curate.performs(cdb, d["card"], d["slot"]), (d["name"], d["slot"]))


class IdentityLines(unittest.TestCase):
    def test_identity_lines_follow_the_chosen_direction(self):
        brief = identity.normalize(helpers.FAKE_IDENTITY)
        brief["directions"]["chosen"] = "B-light"
        line = curate._identity_lines(brief)[2]
        self.assertIn("Chosen direction (B-light): A thieves' guild stealing from libraries.", line)
        self.assertIn("Packages: Rogues; theft.", line)



class PurposeGate(unittest.TestCase):
    """Spec J: a theme card needs a defensible purpose."""

    def test_a_self_scored_slot_card_sets_no_mechanics_floor(self):
        card, pool = helpers.card("Chaos Warp"), {"Chaos Warp": {"M": 4}}
        old = {"name": "X", "slot": "removal", "M": 5, "self_scored": True}
        self.assertIsNone(curate.role_floor(helpers.cdb(), old, card, pool))  # Claude's own M5 claim isn't the bar
        self.assertIn("weaker", curate.role_floor(helpers.cdb(), dict(old, self_scored=False), card, pool))

    def test_mark_purpose_follows_the_final_deck(self):
        fail = {"M": 1, "T": 1, "E": 1}
        deck = [dict(fail, name="Pet", slot="synergy", pet=True, purpose_ok=False),
                dict(fail, name="Restored", slot="synergy"),
                {"name": "Fine", "slot": "synergy", "M": 5, "T": 4, "E": 4, "purpose_ok": False}]
        out = curate.mark_purpose(deck)
        self.assertEqual([d.get("purpose_ok") for d in out], [None, False, None])  # pets are never gated
        self.assertEqual(curate.purpose_misses(out), ["Restored"])

    def test_the_rule(self):
        cases = [((2, 4, 1), True), ((4, 1, 2), False), ((5, 1, 1), True), ((3, 3, 0), True), ((3, 2, 2), False),
                 ((1, 5, 5), False), ((2, 3, 3), True)]
        for (m, t, e), want in cases:
            with self.subTest(m=m, t=t, e=e):
                self.assertIs(curate.defensible({"M": m, "T": t, "E": e}), want)
        self.assertIsNone(curate.defensible({"M": 3, "T": 3, "R": 2, "D": 1}))  # scored before E: not judged

    def test_the_pools_scores_beat_a_claim_and_a_claim_is_self_scored(self):
        card = helpers.card("Slither Blade")
        pool = {"Slither Blade": {"M": 1, "T": 1, "E": 1, "R": 1, "purpose": "role"}}
        s = curate.add_scores(card, pool, {"M": 5, "T": 5, "E": 5, "R": 5, "purpose": "thematic"})
        self.assertEqual((s["M"], s["self_scored"]), (1, False))
        s = curate.add_scores(card, {}, {"M": 9, "T": 4, "E": 3, "R": 3, "purpose": "bogus"})
        self.assertEqual((s["M"], s["T"], s["E"], s["purpose"], s["self_scored"]), (5, 4, 3, "", True))
        self.assertIsNone(curate.add_scores(card, {}, {"M": 3}))

    def test_role_floor_gates_theme_slots_only_when_asked(self):
        card = helpers.card("Slither Blade")
        old = {"name": "X", "slot": "synergy"}
        pool = {"Slither Blade": {"M": 1, "T": 5, "E": 1, "R": 2}}
        self.assertIsNone(curate.role_floor(helpers.cdb(), old, card, pool))  # gate off, as for Precon revisions
        self.assertEqual(curate.role_floor(helpers.cdb(), old, card, pool, gate=True),
                         "fails the purpose gate: M1 T5 E1")
        self.assertIn("no scores", curate.role_floor(helpers.cdb(), old, card, {}, gate=True))

    @mock.patch.object(builder, "find_combos", return_value=[])
    def test_gate_failing_cards_fill_theme_slots_only_when_too_few_pass(self, _):
        info, found = anowon_discovery()
        skel = builder.make_skeleton(helpers.model(), info, None)
        scored = scored_for(found, info)
        keep = {e["name"] for e in scored[:10]}
        scored = [dict(e, M=5, T=4, E=4) if e["name"] in keep else dict(e, M=1) for e in scored]
        loose = [dict(j, min=0) for j in helpers.FAKE_IDENTITY["jobs"]]
        deck, pool, _, _ = curate.assemble(helpers.cdb(), helpers.model(), info, skel, scored, found["base_pool"],
                                           loose)
        misses = curate.purpose_misses(deck)
        self.assertTrue(misses)  # 23 theme slots, at most 10 passing cards
        self.assertFalse(keep & set(misses))
        self.assertEqual({d["name"] for d in deck if d.get("purpose_ok") is False}, set(misses))
        placed = {d["name"] for d in deck}
        left = [e["name"] for e in pool if e["name"] in keep and e["name"] not in placed and e["primary"] == "synergy"
                and not e["card"].get("game_changer") and not designer._is_tutor(helpers.cdb(), e["card"])]
        self.assertEqual(left, [])  # no passing card waits while a failing one plays


class CurationOutputs(unittest.TestCase):
    def test_schema_asks_for_relationships_paths_essentials_purposes_and_five_dimensions(self):
        for k in ("relationships", "closing_paths", "essentials", "creative_check"):
            self.assertIn(k, curate.CURATE_SCHEMA["required"])
        props = curate.CURATE_SCHEMA["properties"]
        self.assertEqual(props["creative_check"]["items"]["properties"]["dimension"]["enum"],
                         ["identity", "expression", "experience", "cohesion", "distinctiveness"])
        for k in ("signature", "notes"):
            self.assertIn("purpose", props[k]["items"]["required"])
            self.assertEqual(props[k]["items"]["properties"]["purpose"]["enum"], curate.PURPOSES)
        for s in ("word for word", "-light", "the commander counts as a deck card", "twist", "mechanical only"):
            self.assertIn(s, curate.CURATE_SYSTEM)

    @mock.patch.object(builder, "find_combos", return_value=[])
    def test_prompt_carries_the_creative_brief_and_the_packages(self, _):
        info, found = anowon_discovery()
        skel = builder.make_skeleton(helpers.model(), info, None)
        brief = identity.normalize(helpers.FAKE_IDENTITY)
        deck, pool, _, _ = curate.assemble(helpers.cdb(), helpers.model(), info, skel, scored_for(found, info),
                                           found["base_pool"], brief["jobs"])
        view = packages.evaluate(deck, pool, brief, [], [info["card"]])
        p = curate.curate_prompt(helpers.cdb(), info, brief, skel, deck, pool, 2, 25.0, "", view)
        self.assertIn("# Creative brief (keep it alive)", p)
        self.assertIn("Essential heist (package, package rogues): Rogues robbing the library", p)
        self.assertIn("Intended interaction: Rogues that enter make each opponent mill. (Thieves' Guild Enforcer)", p)
        self.assertIn("# Packages", p)
        self.assertIn("rogues | Rogues | essential |", p)
        self.assertIn("mill | theft | optional, twist |", p)
        self.assertNotIn("# Packages", curate.curate_prompt(helpers.cdb(), info, brief, skel, deck, pool, 2, 25.0))

    def test_notes_state_a_purpose(self):
        deck = [{"name": "Slither Blade", "card": helpers.card("Slither Blade"), "why": "w", "purpose": "thematic"},
                {"name": "Sol Ring", "card": helpers.card("Sol Ring"), "why": "w"}]
        out = curate.apply_notes(helpers.cdb(), deck, {"notes": [
            {"name": "Slither Blade", "label": "enabler", "purpose": "mechanical", "why": "connects"},
            {"name": "Sol Ring", "label": "ramp", "purpose": "vibes", "why": "mana"}]})
        self.assertEqual([d.get("purpose") for d in out], ["mechanical", None])  # an unknown purpose isn't stored


def lite_info(name):
    card = helpers.card(name)
    tribes = builder.text_tribes(helpers.cdb(), (card["oracle_text"] or "").replace(card["name"], ""))
    return {"card": card, "partner": None, "mechanics": ["tribal:" + t for t in tribes]}


@mock.patch.object(builder, "find_combos", return_value=[])
class BodiesFloor(unittest.TestCase):
    """Anowon's trigger needs Rogues that connect, so his Design decks keep a floor of bodies."""
    @classmethod
    def setUpClass(cls):
        cls.info, cls.found = anowon_discovery()
        cls.skel = builder.make_skeleton(helpers.model(), cls.info, None)
        cls.scored = scored_for(cls.found, cls.info)
        cls.jobs = [dict(j, min=0) for j in helpers.FAKE_IDENTITY["jobs"]]

    def build(self, floor):
        with mock.patch.object(curate, "BODY_FLOOR", floor):
            return curate.assemble(helpers.cdb(), helpers.model(), self.info, self.skel, self.scored,
                                   self.found["base_pool"], self.jobs)

    def test_bodies_are_creatures_and_creature_token_makers(self, _):
        for name, body in (("Slither Blade", True), ("Hordeling Outburst", True), ("Fable of the Mirror-Breaker", True),
                           ("Sol Ring", False), ("Smothering Tithe", False), ("Ponder", False)):
            self.assertEqual(curate.is_body(helpers.card(name)), body, name)

    def test_only_commanders_whose_text_needs_creatures_get_a_floor(self, _):
        floor = curate.body_floor(self.info)
        self.assertEqual(floor["n"], curate.BODY_FLOOR)
        self.assertIn("attack", floor["why"])
        self.assertIsNone(curate.body_floor(lite_info("Kenrith, the Returned King")))
        with mock.patch.object(curate, "BODY_FLOOR", 0):
            self.assertIsNone(curate.body_floor(self.info))

    def test_assembly_tops_up_bodies_from_theme_slots(self, _):
        base, *_ , base_moves = self.build(0)
        self.assertFalse([m for m in base_moves if m["job"] == "bodies"])
        have = curate.bodies(base)
        deck, pool, _, moves = self.build(have + 3)
        self.assertEqual(curate.bodies(deck), have + 3)
        tops = [m for m in moves if m["job"] == "bodies"]
        self.assertEqual(len(tops), 3)
        by_name = {d["name"]: d for d in deck}
        for m in tops:
            self.assertEqual(by_name[m["add"]]["slot"], "synergy")
            self.assertTrue(curate.is_body(by_name[m["add"]]["card"]))
            self.assertFalse(curate.is_body(helpers.card(m["cut"])))
        roles = lambda d: sorted((x["slot"], x["name"]) for x in d if x["slot"] in builder.ROLE_SLOTS)
        self.assertEqual(roles(deck), roles(base))  # role slots are never touched
        rep = builder.validate(helpers.cdb(), helpers.model(), self.info, self.skel, deck, 2)
        self.assertEqual((rep["total"], rep["issues"]), (100, []))

    def test_top_up_never_takes_a_job_below_its_minimum(self, _):
        base, *_ = self.build(0)
        counts = curate.job_counts(base, self.jobs)
        tight = [dict(j, min=counts[j["id"]]) for j in self.jobs]
        with mock.patch.object(curate, "BODY_FLOOR", curate.bodies(base) + 3):
            deck, *_ = curate.assemble(helpers.cdb(), helpers.model(), self.info, self.skel, self.scored,
                                       self.found["base_pool"], tight)
        after = curate.job_counts(deck, tight)
        for j in tight:
            self.assertGreaterEqual(after[j["id"]], j["min"], j["id"])

    def apply(self, deck, pool, changes, floor):
        with mock.patch.object(curate, "BODY_FLOOR", floor):
            return curate.apply_changes(helpers.cdb(), self.info, deck, pool, {"changes": changes}, self.jobs, 2, 25.0)

    def test_curation_cant_cut_a_body_for_a_non_body_at_the_floor(self, _):
        deck, pool, *_ = self.build(0)
        staples = {e["name"] for e in pool if e.get("staple_rate", 0) >= curate.STAPLE}
        body = next(d["name"] for d in deck if d["slot"] == "synergy" and curate.is_body(d["card"])
                    and d["name"] not in staples)
        used = {d["name"] for d in deck}
        unplayed = [e for e in pool if "total" in e and e["name"] not in used and e["primary"] != "land"]
        spell = next(e["name"] for e in unplayed if not curate.is_body(e["card"]) and curate.defensible(e)
                     and designer.why_not(helpers.cdb(), e["card"], self.info, 2, 25.0, deck) is None)
        creature = next(e["name"] for e in unplayed if curate.is_body(e["card"]) and curate.defensible(e))
        have = curate.bodies(deck)
        _, applied, rejected = self.apply(deck, pool, [change(body, spell)], have)
        self.assertEqual(applied, [])
        self.assertIn("bodies", rejected[0]["reason"])
        _, applied, rejected = self.apply(deck, pool, [change(body, creature)], have)  # a body for a body is fine
        self.assertEqual((len(applied), rejected), (1, []))
        _, applied, rejected = self.apply(deck, pool, [change(body, spell)], have - 1)  # above the floor, it's fine
        self.assertEqual((len(applied), rejected), (1, []))

    def test_prompt_states_the_floor_only_when_there_is_one(self, _):
        deck, pool, *_ = self.build(0)
        args = (helpers.cdb(), self.info, helpers.FAKE_IDENTITY, self.skel, deck, pool, 2, 25.0)
        p = curate.curate_prompt(*args)
        self.assertIn("# Bodies (creatures and creature-token makers, marked [body] in the deck): %d, floor %d"
                      % (curate.bodies(deck), curate.BODY_FLOOR), p)
        body = next(d for d in deck if d["slot"] == "synergy" and curate.is_body(d["card"]))
        other = next(d for d in deck if d["slot"] == "synergy" and not curate.is_body(d["card"]))
        line = lambda d: next(x for x in p.splitlines() if curate._card_line(d["card"]) in x)  # noqa: E731
        self.assertTrue(line(body).endswith("[body]"))  # Claude can't tell a creature-token maker from the text alone
        self.assertNotIn("[body]", line(other))
        with mock.patch.object(curate, "BODY_FLOOR", 0):  # off, or a commander without the need: the prompt is
            p = curate.curate_prompt(*args)  # byte-identical to before, so caches hold
        self.assertNotIn("# Bodies", p)
        self.assertNotIn("[body]", p)


if __name__ == "__main__":
    unittest.main()
