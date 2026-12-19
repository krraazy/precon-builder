"""Design mode through the web API: background job, progress, payload, alternatives, swaps. Offline."""
import copy
import json
import os
import tempfile
import time
import unittest
from unittest import mock

os.environ.setdefault("PCB_NO_VENV", "1")
import app  # noqa: E402  (loads the card DB once, ~1s)
from pcb import claude, preferences, revisions, taste  # noqa: E402
from tests import helpers  # noqa: E402


def wait(build_id, until=("done", "error")):
    for _ in range(200):
        p = app.api_progress(build_id)
        if p["stage"] in until:
            return p
        time.sleep(0.05)
    raise AssertionError("design job never reached %s" % (until,))


def fake_plan():
    st = helpers.design_state()
    return {"info": st["info"], "cbrief": st["design_mode"]["creative_brief"], "limitations": [],
            "design_brief": st["design_mode"]["design_brief"]}


class DesignApi(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        for p in (mock.patch.object(app, "prefetch_images", lambda urls: None),
                  mock.patch.object(app, "TASTE", taste.Taste(os.path.join(self.tmp.name, "t.jsonl"))),
                  mock.patch.object(app.designer, "available", lambda: (True, None)),
                  mock.patch.object(app, "REVS", revisions.Store(os.path.join(self.tmp.name, "user"))),
                  mock.patch.object(app, "PREFS", preferences.Memory(os.path.join(self.tmp.name, "user", "m.json"))),
                  mock.patch.object(app.builder, "find_combos", return_value=[])):
            p.start()
            self.addCleanup(p.stop)

    def start(self, run=None, design_brief=None, seen=None, prepare=None):
        """Build through the API: prepare (patched) stops at the brief, then continue runs finish (patched with
        run(cdb, model, plan, design_brief, ...) or the fake design state)."""
        state = helpers.design_state()  # built before designmode is patched (it calls the real run)
        run = run or (lambda *a, **k: copy.deepcopy(state))
        with mock.patch.object(app.designmode, "prepare", prepare or (lambda *a, **k: fake_plan())), \
                mock.patch.object(app.designmode, "finish", run):
            out = app.api_build({"mode": "design", "commander": "Anowon, the Ruin Thief", "bracket": 2,
                                 "max_price": 25, "signal": "art"})
            self.assertTrue(out["pending"])
            brief = wait(out["build_id"], ("brief", "error"))
            if seen is not None:
                seen.append(brief)
            if brief["stage"] == "error":
                return out["build_id"], brief
            app.api_design_continue({"build_id": out["build_id"], "design_brief": design_brief})
            return out["build_id"], wait(out["build_id"])

    def test_a_swap_rechecks_the_design_panel_against_the_deck(self):
        build_id, p = self.start()
        dm, deck = p["build"]["design_mode"], p["build"]["deck"]
        theme = {e["name"] for e in deck if e["slot"] == "synergy"}
        card = next(n for r in dm["relationships"] for n in r["cards"] if n in theme)
        alt = app.api_alternatives({"build_id": build_id, "name": card})["alternatives"][0]["name"]
        out = app.api_swap({"build_id": build_id, "old": card, "new": alt, "tag": "proven"})
        after = out["design_mode"]
        self.assertNotIn(card, {n for r in after["relationships"] for n in r["cards"]})  # it left the deck
        self.assertTrue(after["rechecked"])
        self.assertTrue(alt in after["isolated"] or any(alt in r["cards"] for r in after["relationships"])
                        or alt not in {e["name"] for e in out["deck"] if e["slot"] == "synergy"})
        kept = app._state(build_id)["design_mode"]["relationships"]
        self.assertIn(card, {n for r in kept for n in r["cards"]})  # the build-time record is unchanged
        json.dumps(after)

    def test_new_design_fields_reach_the_payload_as_plain_json(self):
        _, p = self.start()
        dm = p["build"]["design_mode"]
        for k in ("creative_brief", "grades", "packages", "relationships", "isolated", "on_type", "closing_paths",
                  "essentials", "reopen", "purpose_misses", "self_scored"):
            self.assertIn(k, dm)
        json.dumps(dm)  # the HTTP layer uses plain json.dumps

    def test_a_saved_build_from_before_the_new_fields_still_opens(self):
        old = copy.deepcopy(helpers.design_state())
        dm = old["design_mode"]
        for k in ("creative_brief", "grades", "relationships", "packages", "isolated", "on_type", "closing_paths",
                  "essentials", "reopen", "purpose_misses", "self_scored"):
            dm.pop(k)
        d = dm["identity"]["directions"]
        for k in "ABC":
            d[k] = {"summary": d[k]["summary"], "packages": [p["name"] for p in d[k]["packages"]],
                    "checks": {"distinctive": {"ok": True, "note": "fine"}}}  # old builds carried call 1's self-checks
        d.pop("ranking")
        d["chosen"] = "C-light"
        dm["identity"]["jobs"] = [{k: j[k] for k in ("id", "name", "description", "min", "max")}
                                  for j in dm["identity"]["jobs"]]
        dm["creative_check"] = [{"question": "Recognizable?", "answer": "Yes", "ok": True}]
        for e in old["deck"] + old["pool"]:  # scored before rev 3: D, no E, no purpose
            if "E" in e:
                e["D"] = e.pop("E")
            e.pop("purpose", None)
            e.pop("purpose_ok", None)
        _, p = self.start(lambda *a, **k: copy.deepcopy(old))
        opened = app.api_revisions_open({"rev_id": p["build"]["revision"]["rev_id"]})
        json.dumps(opened)
        self.assertEqual(opened["design_mode"]["identity"]["directions"]["chosen"], "C-light")
        self.assertNotIn("packages", opened["design_mode"])
        scored = [e for e in opened["deck"] if e["scores"]]
        self.assertTrue(scored and all(set(e["scores"]) == {"M", "T", "R", "D"} for e in scored))

    def test_design_build_finishes_with_design_payload(self):
        build_id, p = self.start()
        self.assertEqual(p["stage"], "done")
        b = p["build"]
        self.assertEqual((b["mode"], b["creativity_name"]), ("design", "Design mode"))
        self.assertEqual(b["design_mode"]["concept"]["name"], "Library Heist")
        scored = [e for e in b["deck"] if e["total"] is not None]
        self.assertTrue(scored)
        self.assertEqual(set(scored[0]["scores"]), {"M", "T", "E", "R"})
        self.assertIn(scored[0]["purpose"], ("mechanical", "thematic", "experiential", "role"))
        self.assertTrue(scored[0]["found_by"])
        self.assertTrue(all(isinstance(e["verified"], list) and isinstance(e["baggage"], list) for e in scored))
        self.assertIn("depth", b["design_mode"]["report"])

    def test_design_build_auto_saves_the_original(self):
        _, p = self.start()
        self.assertEqual(p["build"]["revision"]["source"], "original")
        self.assertEqual(p["build"]["revision"]["name"], "Library Heist")

    def test_signal_and_options_reach_the_run(self):
        seen = {}

        def prepare(*a, **k):
            seen.update(k, args=a)
            return fake_plan()
        self.start(prepare=prepare)
        self.assertEqual(seen["signal"], "art")
        self.assertEqual(seen["args"][2:5], ("Anowon, the Ruin Thief", None, 2))

    def test_run_failure_becomes_an_error_stage(self):
        def boom(*a, **k):
            raise claude.ClaudeError("Rate limited by the Anthropic API.")
        _, p = self.start(boom)
        self.assertEqual(p["stage"], "error")
        self.assertIn("Rate limited", p["error"])

    def test_the_build_stops_at_the_brief_and_goes_on_with_the_edit(self):
        got, seen = [], []
        edited = {"main_plan": "my plan", "twists": [], "big_moments": [], "anchors": []}
        _, p = self.start(lambda cdb, model, plan, db, **k: got.append(db) or copy.deepcopy(helpers.design_state()),
                          design_brief=edited, seen=seen)
        self.assertEqual(p["stage"], "done")
        brief = seen[0]["brief"]
        self.assertEqual(brief["design_brief"]["main_plan"],
                         "Rogues connect, every hit mills, and milled creatures refill the hand.")
        self.assertEqual(brief["direction"], "C")
        self.assertEqual(got, [edited])
        json.dumps(brief)

    def test_a_failed_build_keeps_the_edited_brief_for_another_try(self):
        state = helpers.design_state()
        edited = {"main_plan": "my plan", "twists": [], "big_moments": [], "anchors": []}
        calls = []

        def finish(cdb, model, plan, db, **k):
            calls.append(db)
            if len(calls) == 1:
                raise claude.ClaudeError("Usage limit reached.")
            return copy.deepcopy(state)
        with mock.patch.object(app.designmode, "prepare", lambda *a, **k: dict(fake_plan(),
                                                                               deck_brief=k.get("deck_brief"))), \
                mock.patch.object(app.designmode, "finish", finish):
            out = app.api_build({"mode": "design", "commander": "Anowon, the Ruin Thief",
                                 "deck_brief": {"never": ["Sol Ring"]}})
            p = wait(out["build_id"], ("brief", "error"))
            self.assertEqual(p["brief"]["never"], ["Sol Ring"])
            app.api_design_continue({"build_id": out["build_id"], "design_brief": edited})
            p = wait(out["build_id"])
            self.assertEqual(p["stage"], "error")
            self.assertEqual(p["brief"]["design_brief"], edited)  # the edits are still there
            self.assertIn("Usage limit", p["brief"]["error"])
            app.api_design_continue({"build_id": out["build_id"], "design_brief": p["brief"]["design_brief"]})
            p = wait(out["build_id"])
        self.assertEqual(p["stage"], "done")
        self.assertEqual(calls, [edited, edited])
        with self.assertRaises(ValueError):  # the plan is used up once the deck is built
            app.api_design_continue({"build_id": out["build_id"]})

    def test_continue_needs_a_waiting_brief(self):
        with self.assertRaises(ValueError) as cm:
            app.api_design_continue({"build_id": "nope"})
        self.assertIn("build again", str(cm.exception))

    def test_unknown_build_progress_is_a_clear_error(self):
        with self.assertRaises(ValueError) as cm:
            app.api_progress("nope")
        self.assertIn("build again", str(cm.exception))

    def test_unavailable_designer_refuses_design_mode(self):
        with mock.patch.object(app.designer, "available", lambda: (False, "No API key")):
            with self.assertRaises(ValueError):
                app.api_build({"mode": "design", "commander": "Anowon, the Ruin Thief"})

    def test_alternatives_share_the_job_and_swap_logs_design_mode(self):
        build_id, p = self.start()
        card = next(e for e in p["build"]["deck"] if e["slot"] == "synergy" and e["jobs"])
        alts = app.api_alternatives({"build_id": build_id, "name": card["name"]})["alternatives"]
        self.assertTrue(alts)
        state = app._state(build_id)
        pool = {e["name"]: e for e in state["pool"]}
        for a in alts:
            self.assertTrue(set(pool[a["name"]]["jobs"]) & set(card["jobs"]), a["name"])
        self.assertEqual(alts, sorted(alts, key=lambda a: -a["score"]))
        app.api_swap({"build_id": build_id, "old": card["name"], "new": alts[0]["name"], "tag": "design"})
        self.assertEqual(app.TASTE.events[-1]["mode"], "design")
        new = next(e for e in state["deck"] if e["name"] == alts[0]["name"])
        self.assertEqual(new["jobs"], pool[alts[0]["name"]]["jobs"])

    def test_claude_designer_pass_is_refused_on_design_builds(self):
        build_id, _ = self.start()
        with self.assertRaises(ValueError):
            app.api_design({"build_id": build_id})


if __name__ == "__main__":
    unittest.main()
