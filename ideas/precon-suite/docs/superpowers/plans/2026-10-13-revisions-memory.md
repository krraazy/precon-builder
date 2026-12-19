# Revisions, Memory, Swap Impact and Comment Revisions Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Save/open/delete deck revisions, learn the player's reasons in three memory layers, show what each swap
does to the precon numbers, and revise a deck from a comment with one cached Claude call.

**Architecture:** Four small new modules in `pcb/` (`impact`, `revisions`, `deckbrief`, `preferences`, `revise`),
JSON files under the gitignored `data/user/`, new endpoints in `app.py`, and UI in `web/`. Precon and Design mode
pipelines are only *called*; the only prompt changes are behind non-empty memory or a non-empty questionnaire.

**Tech Stack:** Python 3 stdlib (`http.server`, `json`, `unittest`), existing `pcb` modules, vanilla JS/CSS.

**Spec:** `docs/superpowers/specs/2026-10-13-revisions-memory-design.md`

## Global Constraints

- Git: work on `main`, commit after every task with explicit paths (never `git add -A`/`.`), end messages with
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Do not push.
- Gate: `.venv/bin/python -m unittest discover -s tests -t .` (163 tests pass before this plan). Run single files
  with `.venv/bin/python -m unittest tests.test_<name> -v`.
- No new dependencies. No live Claude calls in tests or during implementation (they use the user's plan); use the
  fakes in `tests/helpers.py`.
- Untouched: `builder.WEIGHTS`, `score_pool`, `candidate_pool`, `fill_deck`, `scripts/backtest.py`,
  `pcb/flavor_eval.py`, Level 0 output (`tests/test_regression.py` must keep passing).
- With an empty questionnaire and empty memory, every Claude prompt must be byte-identical to today's
  (checked in Task 9).
- User data lives in `data/user/` (gitignored): `builds/`, `revisions/`, `memory.json`, `taste.jsonl`.
  Tests must never write there: patch `app.REVS`, `app.PREFS`, `app.TASTE` to temp paths.
- Revise: at most 8 swaps (`revise.MAX_CHANGES = 8`). Craft promotion: same reason for 2 different commanders.
- Craft lessons never name a card, creature type or mechanic word (lint in `preferences.lint_craft`).
- Copy in the UI: plain, specific, no hype. Match the existing JS/CSS style (template strings, `esc()`, `$()`).

## Review Focus

- A hand-edited or guessed id (`../../etc`, `abc`) sent as `rev_id`/`build_id` to the revisions API must be refused
  with a clear error, never read or delete a path outside `data/user/` (pinned in Task 3).
- A revision whose card no longer exists in `data/precon.db` (DB rebuilt) must fail to open with a message naming the
  card, not a 500 (pinned in Task 3).
- A corrupt `memory.json` or revision file (crash mid-write, hand edit) must not break the app or lose the other
  data: bad revision files are skipped, a bad `memory.json` is moved aside and memory starts empty (Tasks 3 and 8).
- A misspelled or off-color pet card, or a pet that is a land, must leave a note and a 100-card deck, never crash or
  shrink the deck (pinned in Task 7).
- Clicking Revise twice, or swapping while a revise runs, must be refused with a clear message (pinned in Task 13).

---

## Phase 1: swap impact and revisions

### Task 1: `pcb/impact.py`: deck numbers and swap notes

**Files:**
- Create: `pcb/impact.py`
- Modify: `app.py` (`report_payload`, lines ~140-157: use `impact.curve`)
- Modify: `tests/helpers.py` (add `precon`, `precon_state`)
- Test: `tests/test_impact.py`

**Interfaces:**
- Produces: `impact.curve(skel, deck) -> list[{"mv": int, "count": int, "target": float}]` (8 buckets, 7 = 7+);
  `impact.stats(cdb, model, info, skel, deck, bracket) -> {"rows": {metric: comparison_row}, "curve": [...],
  "game_changers": int, "tutors": int}`; `impact.notes(before, after, bracket) -> list[{"text": str, "level":
  "warn"|"info"}]`; `impact.combo_notes(before_combos, after_combos, bracket) -> same list shape`.
- Produces (tests): `helpers.precon(name)` (cached `builder.build` result) and `helpers.precon_state(name)` (a fresh
  deep copy shaped like `app.BUILDS` state: `info, skel, pool, deck, bracket, theme, combos, engine, creativity,
  max_price, mode`).

- [ ] **Step 1: Add the test helpers**

Append to `tests/helpers.py` (add `import copy` to the imports at the top):

```python
@functools.lru_cache(maxsize=None)
def precon(name="Anowon, the Ruin Thief"):
    """A Level 0 precon build, no combo lookups. Cached: copy before mutating (precon_state does)."""
    return builder.build(cdb(), model(), name, check_combos=False)


def precon_state(name="Anowon, the Ruin Thief"):
    """A fresh copy of a precon build, shaped like app.BUILDS state."""
    r = precon(name)
    return copy.deepcopy({"info": r["info"], "skel": r["skeleton"], "pool": r["pool"], "deck": r["deck"],
                          "bracket": 2, "theme": None, "combos": [], "engine": r["engine"], "creativity": 0,
                          "max_price": 25.0, "mode": "precon"})
```

- [ ] **Step 2: Write the failing tests**

Create `tests/test_impact.py`:

```python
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
```

- [ ] **Step 3: Run the tests to see them fail**

Run: `.venv/bin/python -m unittest tests.test_impact -v`
Expected: ERROR, `ImportError: cannot import name 'impact' from 'pcb'`.

- [ ] **Step 4: Write `pcb/impact.py`**

```python
"""Swap impact: what a change does to the numbers a precon is judged by. Pure code: no Claude, no network.

stats()  the deck's comparison rows (from builder.validate), curve, Game Changers and tutors
notes()  short notes for the stats a change pushed out of the precon range, to its edge, or past a bracket rule
Neutral changes get no notes, so a note always means something moved.
"""
import collections

from . import builder

TOL = 0.01  # builder.validate's range tolerance
CURVE_SLACK = 2  # a curve bucket this far from the precon target is worth a note
NO_EDGE = {"Avg mana value"}  # moves on almost every swap: only note it leaving the range


def curve(skel, deck):
    """Nonland cards per mana value (7 = 7+), with the precon target scaled to this deck's nonland count."""
    counts = collections.Counter(min(int(e["card"].get("cmc") or 0), 7) for e in deck if e["slot"] != "land")
    scale = (skel["slots"] - skel["lands"]) / (sum(skel["curve"].values()) or 1)
    return [{"mv": k, "count": counts[k], "target": round(skel["curve"].get(k, 0) * scale, 1)} for k in range(8)]


def stats(cdb, model, info, skel, deck, bracket):
    rep = builder.validate(cdb, model, info, skel, deck, bracket)
    return {"rows": {r["metric"]: r for r in rep["comparison"]}, "curve": curve(skel, deck),
            "game_changers": len(rep["game_changers"]), "tutors": rep["tutors"]}


def _num(v):
    return ("%.2f" % v).rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


def _out(v, lo, hi):
    """How far v sits outside [lo, hi] (0 inside)."""
    return max(lo - TOL - v, v - hi - TOL, 0)


def notes(before, after, bracket):
    out = []
    for metric, a in after["rows"].items():
        b = before["rows"].get(metric)
        if not b or a["value"] == b["value"]:
            continue
        lo, hi = a["precon_range"]
        moved = "%s %s → %s" % (metric, _num(b["value"]), _num(a["value"]))
        rng = "precons %s–%s" % (_num(lo), _num(hi))
        if _out(a["value"], lo, hi) > _out(b["value"], lo, hi):
            side = "below" if a["value"] < lo else "above"
            out.append({"text": "%s, %s the range (%s)" % (moved, side, rng), "level": "warn"})
        elif _out(a["value"], lo, hi) == 0 and metric not in NO_EDGE:
            if a["value"] < b["value"] and a["value"] - lo < 1:
                out.append({"text": "%s, at the low end (%s)" % (moved, rng), "level": "info"})
            elif a["value"] > b["value"] and hi - a["value"] < 1:
                out.append({"text": "%s, at the high end (%s)" % (moved, rng), "level": "info"})
    for ca, cb in zip(after["curve"], before["curve"]):
        if ca["count"] == cb["count"]:
            continue
        far, was = abs(ca["count"] - ca["target"]), abs(cb["count"] - cb["target"])
        if far > was and far >= CURVE_SLACK:
            label = "7+" if ca["mv"] == 7 else str(ca["mv"])
            out.append({"text": "%s-drops %d → %d (precon ≈ %s)" % (label, cb["count"], ca["count"],
                                                                    _num(ca["target"])), "level": "info"})
    rules = builder.BRACKET_RULES[bracket]
    for key, label, limit in (("game_changers", "Game Changers", rules["max_gc"]),
                              ("tutors", "Non-land tutors", rules["max_tutors"])):
        if after[key] > before[key] and after[key] > limit:
            out.append({"text": "%s %d → %d; bracket %d allows %d" % (label, before[key], after[key], bracket, limit),
                        "level": "warn"})
    return out


def combo_notes(before, after, bracket):
    """Combos the change completed (from Commander Spellbook results before and after)."""
    seen = {frozenset(c["cards"]) for c in before or []}
    banned = not builder.BRACKET_RULES[bracket]["two_card_combos"]
    out = []
    for c in after or []:
        if not c["cards"] or frozenset(c["cards"]) in seen:
            continue
        cards = " + ".join(c["cards"])
        if banned and c["size"] <= 2 and c["infinite"]:
            out.append({"text": "Completes a 2-card combo (%s); bracket %d doesn't allow it." % (cards, bracket),
                        "level": "warn"})
        else:
            out.append({"text": "Completes a combo: %s → %s" % (cards, (c["produces"] or ["?"])[0]), "level": "info"})
    return out
```

Note: `_num(11.0)` gives `"11"`, `_num(3.35)` gives `"3.35"`, `_num(3.5)` gives `"3.5"`. That matches the test strings.

- [ ] **Step 5: Use `impact.curve` in `report_payload`**

In `app.py`, add `impact` to the `from pcb import ...` line (keep it alphabetical:
`from pcb import art, builder, claude, creative, designer, designmode, discover, impact, net, roles, taste`), then
replace the curve block in `report_payload`:

```python
    curve = collections.Counter(min(int(e["card"].get("cmc") or 0), 7) for e in deck if e["slot"] != "land")
    rep["curve"] = [{"mv": k, "count": curve[k], "target": round(skel["curve"].get(k, 0) *
                                                                (skel["slots"] - skel["lands"]) /
                                                                (sum(skel["curve"].values()) or 1), 1)}
                    for k in range(8)]
```

with:

```python
    rep["curve"] = impact.curve(skel, deck)
```

- [ ] **Step 6: Run the tests**

Run: `.venv/bin/python -m unittest tests.test_impact -v` → all PASS.
Run the gate: `.venv/bin/python -m unittest discover -s tests -t .` → OK (165+ tests).

- [ ] **Step 7: Commit**

```bash
git add pcb/impact.py app.py tests/helpers.py tests/test_impact.py
git commit -m "Add swap impact: precon numbers before and after a change, with notes only when something moves

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: impact in the swap dialog and on swapped rows

**Files:**
- Modify: `app.py` (`deck_entry`, `api_alternatives`, `_swap`; new `_stats`, `_alt_impact`)
- Test: `tests/test_app_memory.py` (new; later tasks add to it)

**Interfaces:**
- Consumes: `impact.stats`, `impact.notes`, `impact.combo_notes` (Task 1), `helpers.precon_state` (Task 1).
- Produces: every alternative from `/api/alternatives` has `"impact": [{"text","level"}]`; deck rows in the build
  payload have `"impact"` (list, empty when none); a swapped deck entry stores `entry["impact"]`.
- Produces (tests): `tests/test_app_memory.py` with class `AppCase(unittest.TestCase)` whose `setUp` patches
  `app.prefetch_images`, `app.TASTE`, `app.builder.find_combos` and `app.designer.available`, and a helper
  `self.build(**body)` that calls `app.api_build` for Anowon at bracket 2, Level 0. Later tasks extend `setUp`.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_app_memory.py`:

```python
"""Revisions, memory, swap impact and comment revisions through the web API. Offline; temp user data."""
import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("PCB_NO_VENV", "1")
import app  # noqa: E402  (loads the card DB once, ~1s)
from pcb import taste  # noqa: E402

WARN = [{"text": "Removal 8 → 7, below the range (precons 8–10)", "level": "warn"}]


class AppCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        for p in self.patches():
            p.start()
            self.addCleanup(p.stop)

    def patches(self):
        return [mock.patch.object(app, "prefetch_images", lambda urls: None),
                mock.patch.object(app, "TASTE", taste.Taste(os.path.join(self.tmp.name, "taste.jsonl"))),
                mock.patch.object(app.builder, "find_combos", return_value=[]),
                mock.patch.object(app.designer, "available", lambda: (True, None))]

    def build(self, **kw):
        body = {"commander": "Anowon, the Ruin Thief", "bracket": 2, "max_price": 25, "creativity": 0}
        body.update(kw)
        return app.api_build(body)

    def synergy_card(self, payload):
        return next(e for e in payload["deck"] if e["slot"] == "synergy")


class Impact(AppCase):
    def test_alternatives_carry_impact_notes(self):
        b = self.build()
        card = self.synergy_card(b)
        with mock.patch.object(app.impact, "notes", return_value=WARN):
            alts = app.api_alternatives({"build_id": b["build_id"], "name": card["name"]})["alternatives"]
        self.assertTrue(alts)
        self.assertTrue(all(a["impact"] == WARN for a in alts))

    def test_swap_stores_impact_on_the_new_row(self):
        b = self.build()
        card = self.synergy_card(b)
        alt = app.api_alternatives({"build_id": b["build_id"], "name": card["name"]})["alternatives"][0]
        combo = {"cards": [alt["name"], "Anowon, the Ruin Thief"], "produces": ["Infinite mill"], "size": 2,
                 "infinite": True}
        with mock.patch.object(app.impact, "notes", return_value=WARN), \
                mock.patch.object(app.builder, "find_combos", return_value=[combo]):
            out = app.api_swap({"build_id": b["build_id"], "old": card["name"], "new": alt["name"], "tag": "proven"})
        row = next(e for e in out["deck"] if e["name"] == alt["name"])
        self.assertEqual(row["impact"][0], WARN[0])
        self.assertIn("Completes a 2-card combo", row["impact"][1]["text"])

    def test_rows_without_impact_have_an_empty_list(self):
        b = self.build()
        self.assertTrue(all(e["impact"] == [] for e in b["deck"]))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run to see them fail**

Run: `.venv/bin/python -m unittest tests.test_app_memory -v`
Expected: FAIL/ERROR with `KeyError: 'impact'`.

- [ ] **Step 3: Implement**

In `app.py`, in `deck_entry`, add to the returned dict (after `"baggage": ...`):

```python
            "impact": e.get("impact") or []}
```

(Move the closing `}` accordingly: `"baggage": [...],` then `"impact": e.get("impact") or []}`.)

Add after `_state` (around line 278):

```python
def _stats(state, deck):
    return impact.stats(CDB, MODEL, state["info"], state["skel"], deck, state["bracket"])


def _alt_impact(state, old, cards):
    """{name: impact notes} for each candidate card taking `old`'s slot."""
    i = state["deck"].index(old)
    before = _stats(state, state["deck"])
    out = {}
    for c in cards:
        trial = {"name": c["name"], "qty": 1, "slot": old["slot"], "card": c, "score": 0}
        out[c["name"]] = impact.notes(before, _stats(state, state["deck"][:i] + [trial] + state["deck"][i + 1:]),
                                      state["bracket"])
    return out
```

In `api_alternatives`, both return paths build a dict; give each alternative its notes. Replace the Design-mode
return with:

```python
        notes = _alt_impact(state, old, [e["card"] for e in alts])
        return {"for": old["name"], "slot": old["slot"],
                "alternatives": [dict(card_summary(e["card"]), why=e["reason"], tag="design", score=e["total"],
                                      impact=notes[e["name"]]) for e in alts]}
```

and the final return with:

```python
    notes = _alt_impact(state, old, [e["card"] for e, _ in alts])
    return {"for": old["name"], "slot": old["slot"],
            "alternatives": [dict(card_summary(e["card"]), why=_alt_reason(e, tag, state["info"]), tag=tag,
                                  score=round(e["score"], 2), impact=notes[e["name"]]) for e, tag in alts]}
```

In `_swap`, compute the numbers before the deck changes and the notes after. Replace from
`state["deck"][idx] = entry` through `state["combos"] = ...`:

```python
    before, combos_before = _stats(state, state["deck"]), state.get("combos") or []
    state["deck"][idx] = entry
    TASTE.record_swap(" + ".join(state["info"]["names"]), old["name"], old.get("tag"), new["name"], body.get("tag"),
                      mode=state.get("mode"))
    state["combos"] = builder.find_combos(state["info"], state["deck"]) or []
    entry["impact"] = (impact.notes(before, _stats(state, state["deck"]), state["bracket"])
                       + impact.combo_notes(combos_before, state["combos"], state["bracket"]))
```

- [ ] **Step 4: Run tests**

Run: `.venv/bin/python -m unittest tests.test_app_memory -v` → PASS. Then the gate → OK.

- [ ] **Step 5: Commit**

```bash
git add app.py tests/test_app_memory.py
git commit -m "Show each swap's impact on the precon numbers, per alternative and on the swapped row

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 3: `pcb/revisions.py`: build and revision files

**Files:**
- Create: `pcb/revisions.py`
- Test: `tests/test_revisions.py`

**Interfaces:**
- Consumes: `designer._lookup(cdb, name)` (exact/front-face name lookup, no network), `helpers.precon_state`.
- Produces: `revisions.Store(root)` with
  - `save_revision(build_id, state, source, comment=None, rev_id=None) -> meta` (writes the build file the first
    time; `rev_id` overwrites that revision's deck/name/diff in place, keeping its source/created/comments)
  - `load_revision(cdb, rev_id) -> state` (full swappable state; `state["revision"]` is the meta)
  - `list_groups() -> [{"commander", "image", "revisions": [meta...]}]` (newest first)
  - `delete_revision(rev_id, confirm=False) -> [deleted rev_ids]` (raises `ValueError` for an original with siblings
    unless `confirm`)
  - `star(rev_id) -> bool`
  - meta keys: `rev_id, build_id, commander, image, name, source, comment, comments, created, starred, diff
    {added, cut}`
  - `revisions.SOURCES = ("original", "revised", "manual", "started_over")`,
    `revisions.ORIGINALS = ("original", "started_over")`, `revisions.new_id() -> 12 hex chars`.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_revisions.py`:

```python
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
        self.assertEqual(sorted(self.store.delete_revision(a["rev_id"], confirm=True)), sorted([a["rev_id"], b["rev_id"]]))
        self.assertEqual(self.store.list_groups(), [])

    def test_star_toggles(self):
        a = self.store.save_revision(self.bid, self.state, "original")
        self.assertTrue(self.store.star(a["rev_id"]))
        self.assertFalse(self.store.star(a["rev_id"]))

    def test_bad_ids_are_refused(self):
        for bad in ("../../etc/passwd", "abc", "", "ABCDEF123456"):
            with self.assertRaises(ValueError):
                self.store.load_revision(self.cdb, bad)
            with self.assertRaises(ValueError):
                self.store.delete_revision(bad)

    def test_missing_card_names_the_card(self):
        a = self.store.save_revision(self.bid, self.state, "original")
        path = os.path.join(self.tmp.name, "revisions", a["rev_id"] + ".json")
        with open(path) as f:
            data = json.load(f)
        data["deck"][0]["name"] = "Zzyzx the Unprinted"
        with open(path, "w") as f:
            json.dump(data, f)
        with self.assertRaises(ValueError) as cm:
            self.store.load_revision(self.cdb, a["rev_id"])
        self.assertIn("Zzyzx the Unprinted", str(cm.exception))

    def test_corrupt_revision_file_is_skipped(self):
        self.store.save_revision(self.bid, self.state, "original")
        with open(os.path.join(self.tmp.name, "revisions", "0123456789ab.json"), "w") as f:
            f.write('{"rev_id": "0123')
        self.assertEqual(len(self.store.list_groups()[0]["revisions"]), 1)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run to see them fail**

Run: `.venv/bin/python -m unittest tests.test_revisions -v`
Expected: ERROR, `ImportError: cannot import name 'revisions'`.

- [ ] **Step 3: Write `pcb/revisions.py`**

```python
"""Saved decks: the build state written once, plus small revision files that point at it.

  data/user/builds/<build_id>.json     everything a swap needs: info, skeleton, pool, Design-mode brief, original deck
  data/user/revisions/<rev_id>.json    one deck state: entries without card dicts, where it came from, its comments
Deleting the last revision of a build deletes the build file too. Ids are 12 lowercase hex characters; anything else
is refused before it touches the disk.
"""
import json
import os
import re
import threading
import time
import uuid

from . import designer, net

ROOT = os.path.join(net.DATA, "user")
ID_RX = re.compile(r"^[0-9a-f]{12}$")
SOURCES = ("original", "revised", "manual", "started_over")
ORIGINALS = ("original", "started_over")
BUILD_KEYS = ("info", "skel", "pool", "bracket", "theme", "creativity", "max_price", "mode", "engine", "design_mode",
              "deck_brief")
HEAVY = ("deck", "combos", "design", "revise")  # in the revision file, left out of listings


def new_id():
    return uuid.uuid4().hex[:12]


def _check(i):
    if not isinstance(i, str) or not ID_RX.match(i):
        raise ValueError("That saved deck id isn't valid.")
    return i


def _jsonable(o):
    if isinstance(o, (set, frozenset, tuple)):
        return sorted(o, key=str)
    raise TypeError("can't save %s" % type(o).__name__)


def _write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w") as f:
        json.dump(data, f, default=_jsonable)
    os.replace(tmp, path)  # atomic: a crash never leaves a half-written file


def _names(deck):
    """Card names that count for a diff: everything but basic lands (they only change in number)."""
    return {e["name"] for e in deck if "Basic" not in ((e.get("card") or {}).get("type_line") or "")}


def deck_name(state):
    """The design concept's name when Claude named the deck, else 'Commander · theme'."""
    for key in ("design", "design_mode"):
        name = ((state.get(key) or {}).get("concept") or {}).get("name")
        if name:
            return name
    first = state["info"]["names"][0]
    return first + (" · " + state["theme"] if state.get("theme") else "")


class Store:
    def __init__(self, root=ROOT):
        self.builds = os.path.join(root, "builds")
        self.revs = os.path.join(root, "revisions")
        self.lock = threading.Lock()

    # ------------------------------------------------------------------ files
    def _build_path(self, build_id):
        return os.path.join(self.builds, _check(build_id) + ".json")

    def _rev_path(self, rev_id):
        return os.path.join(self.revs, _check(rev_id) + ".json")

    def _read_rev(self, rev_id):
        try:
            with open(self._rev_path(rev_id)) as f:
                return json.load(f)
        except FileNotFoundError:
            raise ValueError("That revision was deleted.")
        except ValueError:
            raise ValueError("That revision's file is damaged and can't be opened.")

    def _all(self):
        out = []
        if not os.path.isdir(self.revs):
            return out
        for fn in os.listdir(self.revs):
            if not fn.endswith(".json"):
                continue
            try:
                with open(os.path.join(self.revs, fn)) as f:
                    r = json.load(f)
                if ID_RX.match(r.get("rev_id", "")):
                    out.append(r)
            except (OSError, ValueError):
                print("  skipping unreadable revision file %s" % fn)
        return out

    def _save_build(self, build_id, state):
        path = self._build_path(build_id)
        if os.path.exists(path):
            return
        data = {k: state.get(k) for k in BUILD_KEYS}
        data["original"] = sorted(_names(state["deck"]))
        _write(path, data)

    def load_build(self, build_id):
        try:
            with open(self._build_path(build_id)) as f:
                st = json.load(f)
        except FileNotFoundError:
            raise ValueError("This deck's saved build is gone, so the revision can't be opened.")
        st["skel"]["curve"] = {int(k): v for k, v in st["skel"]["curve"].items()}  # JSON made the keys strings
        for e in st["pool"]:
            if "roles" in e:
                e["roles"] = set(e["roles"])
        return st

    # ------------------------------------------------------------------ revisions
    def save_revision(self, build_id, state, source, comment=None, rev_id=None):
        if source not in SOURCES:
            raise ValueError("Unknown revision source %r." % source)
        with self.lock:
            self._save_build(build_id, state)
            with open(self._build_path(build_id)) as f:
                original = set(json.load(f).get("original") or [])
            now = _names(state["deck"])
            if rev_id:
                meta = {k: v for k, v in self._read_rev(rev_id).items() if k not in HEAVY}
            else:
                parent = state.get("revision") or {}
                meta = {"rev_id": new_id(), "build_id": build_id, "source": source, "comment": comment,
                        "comments": list(parent.get("comments") or []) + ([comment] if comment else []),
                        "created": time.time(), "starred": False}
            meta.update(commander=" + ".join(state["info"]["names"]), image=state["info"]["card"].get("image"),
                        name=deck_name(state), diff={"added": sorted(now - original), "cut": sorted(original - now)})
            data = dict(meta, deck=[{k: v for k, v in e.items() if k not in ("card", "_was")} for e in state["deck"]],
                        combos=state.get("combos") or [], design=state.get("design"), revise=state.get("revise"))
            _write(self._rev_path(meta["rev_id"]), data)
            return meta

    def load_revision(self, cdb, rev_id):
        rev = self._read_rev(rev_id)
        st = self.load_build(rev["build_id"])
        deck = []
        for e in rev["deck"]:
            card = designer._lookup(cdb, e["name"])
            if card is None:
                raise ValueError("%s is no longer in the card database, so this revision can't be opened."
                                 % e["name"])
            deck.append(dict(e, card=card))
        st.update(deck=deck, combos=rev.get("combos") or [], design=rev.get("design"), revise=rev.get("revise"),
                  revision={k: v for k, v in rev.items() if k not in HEAVY})
        return st

    def list_groups(self):
        metas = sorted(({k: v for k, v in r.items() if k not in HEAVY} for r in self._all()),
                       key=lambda r: -r["created"])
        groups = {}
        for m in metas:
            g = groups.setdefault(m["commander"], {"commander": m["commander"], "image": m.get("image"),
                                                   "revisions": []})
            g["revisions"].append(m)
        return list(groups.values())  # dicts keep insertion order: newest group first

    def delete_revision(self, rev_id, confirm=False):
        with self.lock:
            meta = self._read_rev(rev_id)
            siblings = [r["rev_id"] for r in self._all() if r["build_id"] == meta["build_id"] and r["rev_id"] != rev_id]
            doomed = [rev_id]
            if meta["source"] in ORIGINALS and siblings:
                if not confirm:
                    raise ValueError("Deleting the original also deletes its %d other revision%s. Confirm to go ahead."
                                     % (len(siblings), "" if len(siblings) == 1 else "s"))
                doomed += siblings
            for r in doomed:
                os.remove(self._rev_path(r))
            if not [r for r in self._all() if r["build_id"] == meta["build_id"]]:
                try:
                    os.remove(self._build_path(meta["build_id"]))
                except FileNotFoundError:
                    pass
            return doomed

    def star(self, rev_id):
        with self.lock:
            data = self._read_rev(rev_id)
            data["starred"] = not data.get("starred")
            _write(self._rev_path(rev_id), data)
            return data["starred"]
```

`_names` is only called on live state decks, whose entries carry `card`.

- [ ] **Step 4: Run tests**

Run: `.venv/bin/python -m unittest tests.test_revisions -v` → PASS. Then the gate → OK.

- [ ] **Step 5: Commit**

```bash
git add pcb/revisions.py tests/test_revisions.py
git commit -m "Store builds once and deck revisions as small files that point at them

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 4: revisions in the web API

**Files:**
- Modify: `app.py` (globals, `build_payload`, `api_build`, `start_design`, `api_design`, `_swap`, new
  `api_revisions*`, routes)
- Modify: `tests/test_app_design.py` (`setUp`: patch `app.REVS`)
- Modify: `tests/test_app_memory.py` (`patches`: add `app.REVS`; new tests)
- Check: `grep -n "api_build\|api_swap" tests/*.py` and patch `app.REVS` in any other test class that calls them.

**Interfaces:**
- Consumes: `revisions.Store` (Task 3).
- Produces: `app.REVS`; build payload keys `revision` (meta + `unsaved` bool or `None`) and `max_price`;
  `api_build` body key `source` (`"original"` default or `"started_over"`); endpoints:
  `GET /api/revisions` → `{"groups": [...]}`; `POST /api/revisions/save {build_id}` → build payload;
  `POST /api/revisions/open {rev_id}` → build payload; `POST /api/revisions/delete {rev_id, confirm}` →
  `{"deleted": [...]}`; `POST /api/revisions/star {rev_id}` → `{"starred": bool}`.
- Helper used later: `commander_key(state) -> " + ".join(state["info"]["names"])`.

- [ ] **Step 1: Write the failing tests**

In `tests/test_app_memory.py`: add `from pcb import revisions, taste` (replace the existing `from pcb import taste`),
and add to `patches()`:

```python
                mock.patch.object(app, "REVS", revisions.Store(os.path.join(self.tmp.name, "user"))),
```

Then add:

```python
class Revisions(AppCase):
    def test_build_auto_saves_the_original(self):
        b = self.build()
        self.assertEqual((b["revision"]["source"], b["revision"]["unsaved"]), ("original", False))
        self.assertEqual(len(app.api_revisions()["groups"][0]["revisions"]), 1)

    def test_swap_marks_unsaved_then_save_makes_a_manual_revision(self):
        b = self.build()
        card = self.synergy_card(b)
        alt = app.api_alternatives({"build_id": b["build_id"], "name": card["name"]})["alternatives"][0]
        out = app.api_swap({"build_id": b["build_id"], "old": card["name"], "new": alt["name"], "tag": "proven"})
        self.assertTrue(out["revision"]["unsaved"])
        saved = app.api_revisions_save({"build_id": b["build_id"]})
        self.assertEqual((saved["revision"]["source"], saved["revision"]["unsaved"]), ("manual", False))
        self.assertEqual(saved["revision"]["diff"], {"added": [alt["name"]], "cut": [card["name"]]})

    def test_open_restores_a_swappable_deck(self):
        b = self.build()
        orig = b["revision"]["rev_id"]
        card = self.synergy_card(b)
        alt = app.api_alternatives({"build_id": b["build_id"], "name": card["name"]})["alternatives"][0]
        app.api_swap({"build_id": b["build_id"], "old": card["name"], "new": alt["name"], "tag": "proven"})
        opened = app.api_revisions_open({"rev_id": orig})
        self.assertEqual(sorted(e["name"] for e in opened["deck"]), sorted(e["name"] for e in b["deck"]))
        self.assertEqual(opened["revision"]["rev_id"], orig)
        alts = app.api_alternatives({"build_id": opened["build_id"], "name": card["name"]})["alternatives"]
        self.assertTrue(alts)

    def test_delete_original_needs_confirm_and_clears_the_open_deck(self):
        b = self.build()
        app.api_revisions_save({"build_id": b["build_id"]})
        with self.assertRaises(ValueError):
            app.api_revisions_delete({"rev_id": b["revision"]["rev_id"]})
        out = app.api_revisions_delete({"rev_id": b["revision"]["rev_id"], "confirm": True})
        self.assertEqual(len(out["deleted"]), 2)
        self.assertIsNone(app._state(b["build_id"]).get("revision"))
        self.assertEqual(app.api_revisions()["groups"], [])

    def test_star(self):
        b = self.build()
        self.assertTrue(app.api_revisions_star({"rev_id": b["revision"]["rev_id"]})["starred"])

    def test_started_over_source(self):
        self.assertEqual(self.build(source="started_over")["revision"]["source"], "started_over")
        self.assertEqual(self.build(source="bogus")["revision"]["source"], "original")

    def test_designer_pass_updates_the_original_in_place(self):
        b = self.build()
        state = app._state(b["build_id"])
        fake = {"deck": state["deck"], "concept": {"name": "Library Heist"}, "engine": None, "applied": [],
                "rejected": [], "usage": {}, "cost_usd": 0.0, "seconds": 0, "cached": True, "model": "m",
                "billing": "subscription"}
        with mock.patch.object(app.designer, "design", return_value=fake):
            out = app.api_design({"build_id": b["build_id"]})
        self.assertEqual((out["revision"]["rev_id"], out["revision"]["name"]), (b["revision"]["rev_id"], "Library Heist"))
        self.assertEqual(len(app.api_revisions()["groups"][0]["revisions"]), 1)
```

In `tests/test_app_design.py` `setUp`, add to the patch tuple (and `from pcb import claude, revisions, taste`):

```python
                  mock.patch.object(app, "REVS", revisions.Store(os.path.join(self.tmp.name, "user"))),
```

and add this test to `DesignApi`:

```python
    def test_design_build_auto_saves_the_original(self):
        _, p = self.start()
        self.assertEqual(p["build"]["revision"]["source"], "original")
        self.assertEqual(p["build"]["revision"]["name"], "Library Heist")
```

- [ ] **Step 2: Run to see them fail**

Run: `.venv/bin/python -m unittest tests.test_app_memory tests.test_app_design -v`
Expected: ERROR, `AttributeError: module 'app' has no attribute 'REVS'`.

- [ ] **Step 3: Implement in `app.py`**

Imports: add `revisions` to the `from pcb import ...` line. Globals, after `TASTE = ...`:

```python
REVS = revisions.Store()  # data/user/builds + revisions: saved decks for the My decks menu
```

Helpers, after `_state`:

```python
def commander_key(state):
    return " + ".join(state["info"]["names"])


def _rev_public(state):
    rev = state.get("revision")
    return dict(rev, unsaved=bool(state.get("unsaved"))) if rev else None


def _save_original(build_id, state, source):
    state["revision"] = REVS.save_revision(build_id, state, source if source in revisions.ORIGINALS else "original")
    state["unsaved"] = False
```

`build_payload`: add to the returned dict:

```python
            "revision": _rev_public(state), "max_price": state.get("max_price"),
```

`api_build` (precon path): just before `return build_payload(build_id, state)`:

```python
    _save_original(build_id, state, body.get("source"))
```

`start_design.work()`: after `_store(build_id, st)` and before `prog.update(stage="done", ...)`:

```python
            _save_original(build_id, st, body.get("source"))
```

`api_design`: after `state["design"] = {...}` and `refresh_arts(state)`, add:

```python
        if state.get("revision") and not state.get("unsaved"):  # the designer pass is part of the build
            state["revision"] = REVS.save_revision(body["build_id"], state, state["revision"]["source"],
                                                   rev_id=state["revision"]["rev_id"])
```

`_swap`: after `entry["impact"] = ...` add `state["unsaved"] = True`.

New endpoints (put them after `api_vote`):

```python
# ------------------------------------------------------------------------------------------ revisions
def api_revisions():
    return {"groups": REVS.list_groups()}


def api_revisions_save(body):
    state = _state(body["build_id"])
    if state.get("designing") or state.get("revising"):
        raise ValueError("Claude is still working on this deck; save once it's done.")
    with state["lock"]:
        state["revision"] = REVS.save_revision(body["build_id"], state, "manual")
        state["unsaved"] = False
        return build_payload(body["build_id"], state)


def api_revisions_open(body):
    st = REVS.load_revision(CDB, body.get("rev_id"))
    st.update(lock=threading.Lock(), arts={}, art_mine=set(), unsaved=False)
    build_id = st["revision"]["build_id"]
    refresh_arts(st)
    prefetch_images(shown_images(st))
    _store(build_id, st)
    return build_payload(build_id, st)


def api_revisions_delete(body):
    doomed = REVS.delete_revision(body.get("rev_id"), bool(body.get("confirm")))
    with BUILDS_LOCK:
        states = list(BUILDS.values())
    for st in states:  # an open deck whose revision is gone is now unsaved work
        if (st.get("revision") or {}).get("rev_id") in doomed:
            st["revision"], st["unsaved"] = None, True
    return {"deleted": doomed}


def api_revisions_star(body):
    return {"starred": REVS.star(body.get("rev_id"))}
```

Routes: add to `ROUTES_POST`:

```python
               "/api/revisions/save": api_revisions_save, "/api/revisions/open": api_revisions_open,
               "/api/revisions/delete": api_revisions_delete, "/api/revisions/star": api_revisions_star,
```

and in `do_GET` after the `/api/status` branch:

```python
        if url.path == "/api/revisions":
            return self._send(200, api_revisions())
```

- [ ] **Step 4: Run tests**

Run: `.venv/bin/python -m unittest tests.test_app_memory tests.test_app_design -v` → PASS. Gate → OK.
Then confirm no test wrote to the real folder: `git status --short data/` shows nothing new and
`ls data/user` shows only `taste.jsonl` (plus anything that was there before this task).

- [ ] **Step 5: Commit**

```bash
git add app.py tests/test_app_memory.py tests/test_app_design.py
git commit -m "Auto-save each build's original and add save/open/delete/star revision endpoints

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 5: UI: My decks drawer, Save revision, impact lines

**Files:**
- Modify: `web/index.html` (menu button, drawer)
- Modify: `web/app.js` (drawer, revisions list, save button, impact lines)
- Modify: `web/app.css` (drawer, revisions, impact)

**Interfaces:**
- Consumes: the Task 2 and Task 4 endpoints and payload keys (`revision`, `deck[].impact`,
  `alternatives[].impact`).
- Produces (JS): `openDrawer(tab)`, `renderRevisions(data)`, `impactLines(notes)`, `restoreSettings(b)`,
  `SOURCE_LABEL`, `state.drawerTab`. The drawer has a hidden "What I've learned" tab that Task 11 enables.

- [ ] **Step 1: HTML**

In `web/index.html`, after `</ol>` of the stepper inside `<header>`:

```html
    <button class="ghost menu-btn" type="button" id="menuBtn">☰ My decks</button>
```

After the `#modal` div:

```html
  <aside class="drawer" id="drawer" hidden aria-label="My decks">
    <div class="drawer-head">
      <div class="tabs">
        <button type="button" class="tab sel" data-tab="revs">Revisions</button>
        <button type="button" class="tab" data-tab="memory" hidden>What I've learned</button>
      </div>
      <button class="close" id="drawerClose" aria-label="Close">×</button>
    </div>
    <div id="drawerBody"></div>
  </aside>
```

- [ ] **Step 2: CSS**

Append to `web/app.css` (before the `@media (max-width: 960px)` block):

```css
/* my decks drawer */
.menu-btn { padding: 8px 14px; font-size: 14px; }
.drawer { position: fixed; top: 0; right: 0; bottom: 0; width: min(420px, 100%); background: var(--panel); border-left: 1px solid var(--line); box-shadow: var(--shadow); z-index: 45; display: flex; flex-direction: column; }
.drawer-head { display: flex; align-items: center; gap: 8px; padding: 14px 16px; border-bottom: 1px solid var(--line); }
.drawer-head .close { position: static; margin-left: auto; }
.tabs { display: flex; gap: 6px; }
.tab { background: none; border: 1px solid var(--line); border-radius: 99px; padding: 6px 12px; font-size: 13px; color: var(--muted); }
.tab.sel { color: var(--text); border-color: var(--gold); }
#drawerBody { overflow: auto; padding: 4px 16px 24px; }
#drawerBody h4 { font-family: Cinzel, serif; font-size: 13px; color: var(--gold2); margin: 16px 0 6px; }
.rev-group h4 { display: flex; align-items: center; gap: 8px; }
.rev-group h4 img { width: 28px; border-radius: 4px; }
.rev { display: flex; align-items: center; gap: 6px; padding: 8px 10px; border: 1px solid transparent; border-radius: 10px; cursor: pointer; }
.rev:hover { background: var(--panel2); }
.rev.cur { border-color: var(--gold); }
.rev-main { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.rev-main b { font-weight: 600; font-size: 14px; }
.rev-main small { color: var(--muted); font-size: 12px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.rev .star, .rev .del, .mem .del { background: none; border: none; font-size: 15px; color: var(--muted); padding: 4px; }
.rev .star.on { color: var(--gold2); }
.rev .del:hover, .mem .del:hover { color: var(--bad); }
.revname { display: block; font-size: 12px; color: var(--muted); font-family: Inter, sans-serif; letter-spacing: 0; font-weight: 400; }
.impact { display: flex; flex-direction: column; gap: 2px; }
.impact .warn { color: var(--warn); font-size: 11px; }
.impact .info { color: var(--muted); font-size: 11px; }
.row .impact { grid-column: 2 / 4; }
```

- [ ] **Step 3: JS: drawer and revisions list**

In `web/app.js`, add `drawerTab: "revs"` to the `state` object literal. Add a new section before
`// ------------------------------------------------------------------ art picker`:

```js
// ------------------------------------------------------------------ my decks drawer
const SOURCE_LABEL = { original: "Original", manual: "Manual edit", revised: "Revised", started_over: "Started over" };

function impactLines(notes) {
  if (!notes || !notes.length) return "";
  return `<span class="impact">${notes.map((n) => `<span class="${esc(n.level)}">${esc(n.text)}</span>`).join("")}</span>`;
}

async function openDrawer(tab) {
  if (tab) state.drawerTab = tab;
  $("#drawer").hidden = false;
  document.querySelectorAll("#drawer .tab").forEach((t) => t.classList.toggle("sel", t.dataset.tab === state.drawerTab));
  $("#drawerBody").innerHTML = `<p class="hint">Loading…</p>`;
  try {
    if (state.drawerTab === "revs") renderRevisions(await api("/api/revisions"));
    else renderMemory(await api("/api/memory?build_id=" + encodeURIComponent(state.build ? state.build.build_id : "")));
  } catch (e) { $("#drawerBody").innerHTML = `<p class="hint">${esc(e.message)}</p>`; }
}

function renderRevisions(data) {
  const cur = state.build && state.build.revision ? state.build.revision.rev_id : null;
  if (!data.groups.length) {
    $("#drawerBody").innerHTML = `<p class="hint">No saved decks yet. Every build saves its original here; Save revision keeps your edits.</p>`;
    return;
  }
  const all = data.groups.flatMap((g) => g.revisions);
  $("#drawerBody").innerHTML = data.groups.map((g) => `
    <section class="rev-group"><h4>${g.image ? `<img src="${esc(small(g.image))}" alt="">` : ""}${esc(g.commander)}</h4>
    ${g.revisions.map((r) => `
      <div class="rev ${r.rev_id === cur ? "cur" : ""}" data-id="${esc(r.rev_id)}" role="button" tabindex="0">
        <div class="rev-main"><b>${esc(r.name)}</b>
          <small>${esc(SOURCE_LABEL[r.source] || r.source)}${r.comment ? `: “${esc(r.comment)}”` : ""}</small>
          <small>${r.diff.added.length ? `+${r.diff.added.length} / −${r.diff.cut.length} vs original · ` : ""}${esc(new Date(r.created * 1000).toLocaleString())}</small></div>
        <button type="button" class="star ${r.starred ? "on" : ""}" data-star="${esc(r.rev_id)}" title="Mark as best" aria-label="Mark as best">★</button>
        <button type="button" class="del" data-del="${esc(r.rev_id)}" title="Delete" aria-label="Delete revision">🗑</button>
      </div>`).join("")}</section>`).join("");
  $("#drawerBody").querySelectorAll(".rev").forEach((row) => {
    row.onclick = () => openRevision(row.dataset.id);
    row.onkeydown = (e) => { if (e.key === "Enter") openRevision(row.dataset.id); };
  });
  $("#drawerBody").querySelectorAll("[data-star]").forEach((b) => (b.onclick = async (e) => {
    e.stopPropagation();
    try { await api("/api/revisions/star", { rev_id: b.dataset.star }); openDrawer("revs"); } catch (err) { toast(err.message, true); }
  }));
  $("#drawerBody").querySelectorAll("[data-del]").forEach((b) => (b.onclick = async (e) => {
    e.stopPropagation();
    const r = all.find((x) => x.rev_id === b.dataset.del);
    const others = all.filter((x) => x.build_id === r.build_id && x.rev_id !== r.rev_id).length;
    const original = r.source === "original" || r.source === "started_over";
    if (!confirm(original && others ? `Delete the original and its ${others} other revision${others === 1 ? "" : "s"}?` : "Delete this revision?")) return;
    try {
      const out = await api("/api/revisions/delete", { rev_id: r.rev_id, confirm: true });
      if (state.build && state.build.revision && out.deleted.includes(state.build.revision.rev_id)) {
        state.build.revision = null;
        if (!$("#step3").hidden) renderStep3();
      }
      openDrawer("revs");
    } catch (err) { toast(err.message, true); }
  }));
}

// Make Step 2's settings match a deck opened from the drawer, so Start over and "← Theme & power" use them.
function restoreSettings(b) {
  state.commander = b.info.names[0];
  state.partner = b.info.names[1] || null;
  state.info = b.info;
  state.theme = b.theme;
  state.bracket = b.bracket;
  state.mode = b.mode;
  if (b.mode !== "design") state.creativity = b.creativity;
  state.maxPrice = b.max_price || 0;
  $("#price").value = state.maxPrice;
}

async function openRevision(revId) {
  try {
    const res = await api("/api/revisions/open", { rev_id: revId });
    state.build = res;
    state.swapped = new Set();
    state.designing = false;
    state.designError = null;
    restoreSettings(res);
    renderStep3();
    goto(3);
    $("#drawer").hidden = true;
    toast(`Opened “${res.revision.name}”`);
  } catch (e) { toast(e.message, true); }
}

$("#menuBtn").onclick = () => ($("#drawer").hidden ? openDrawer() : ($("#drawer").hidden = true));
$("#drawerClose").onclick = () => ($("#drawer").hidden = true);
document.querySelectorAll("#drawer .tab").forEach((t) => (t.onclick = () => openDrawer(t.dataset.tab)));
```

Extend the existing Escape handler to close the drawer too:

```js
document.addEventListener("keydown", (e) => { if (e.key === "Escape") { $("#modal").hidden = true; $("#drawer").hidden = true; } });
```

(Replace the old one-liner; don't add a second listener.)

- [ ] **Step 4: JS: Save revision, revision name, impact on rows and alternatives**

In `renderStep3`, in the `#deckHead` template:
- change `<h2>${esc(info.names.join(" + "))}</h2>` to
  ```js
  <h2>${esc(info.names.join(" + "))}${b.revision ? `<span class="revname">${esc(b.revision.name)} · ${esc(SOURCE_LABEL[b.revision.source] || "")}${b.revision.unsaved ? " · unsaved changes" : ""}</span>` : `<span class="revname">Not saved</span>`}</h2>
  ```
- add as the first button in `.btns`:
  ```js
      <button class="ghost" id="saveRev">${b.revision && !b.revision.unsaved ? "Saved ✓" : "Save revision"}</button>
  ```
After `$("#rebuild").onclick = build;` add:

```js
  $("#saveRev").onclick = async () => {
    if (b.revision && !b.revision.unsaved) return toast("Already saved: make a change first");
    try {
      state.build = await api("/api/revisions/save", { build_id: b.build_id });
      renderStep3();
      toast("Saved as a revision: ☰ My decks");
    } catch (e) { toast(e.message, true); }
  };
```

In the deck row template, inside the `.why` span, after the `(instead of …)` part, append `${impactLines(e.impact)}`:

```js
        ${e.qty === 1 ? `<span class="why">${e.label && e.slot === "synergy" ? `<span class="lbl">${esc(e.label)}</span>` : ""}${esc(e.why)}${e.replaced && e.tag !== "proven" ? ` <i>(instead of ${esc(e.replaced)})</i>` : ""}${impactLines(e.impact)}</span>` : ""}
```

In `openSwap`, the alternative button: after `<small>${esc(a.why || "fits the slot")}</small>` add
`${impactLines(a.impact)}`.

- [ ] **Step 5: Verify in the browser**

Start the app with the preview tool (create `.claude/launch.json` if missing:
`{"version": "0.0.1", "configurations": [{"name": "precon", "runtimeExecutable": ".venv/bin/python", "runtimeArgs": ["app.py"], "port": 8000}]}`).
Then: build Anowon (Precon, Level 0, no Claude designer: untick "Claude as designer"), confirm:
1. Header shows "Saved ✓" and the revision name; ☰ My decks lists Anowon with one "Original".
2. Click a theme card, the swap dialog shows amber/grey impact lines under some alternatives; pick one; the row
   shows its impact; header shows "unsaved changes" and "Save revision".
3. Save revision → drawer lists "Manual edit, +1 / −1 vs original".
4. Open the Original from the drawer → the deck reverts; delete the Manual edit → it disappears.
5. Console has no errors (`read_console_messages`). Resize to mobile (375px): the drawer fills the width, no
   horizontal scroll.
Take a screenshot of the drawer and of a swap dialog with impact lines for the report.

This step writes real files to `data/user/` (the user's own app data, which is the point). Delete the test
revisions you made through the drawer before moving on.

- [ ] **Step 6: Commit**

```bash
git add web/index.html web/app.js web/app.css
git commit -m "Add the My decks drawer, Save revision, and impact lines in the swap dialog and deck rows

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

(If `.claude/launch.json` was created, leave it uncommitted and mention it in the report.)

---

## Phase 2: memory and the questionnaire

### Task 6: per-commander card affinity

**Files:**
- Modify: `pcb/taste.py`
- Modify: `app.py` (`api_build`: pass `TASTE.scoped(...)`)
- Test: `tests/test_taste.py`

**Interfaces:**
- Produces: `Taste.card_scores(commander=None)`, `Taste.affinity(name, commander=None)`,
  `Taste.scoped(commander) -> object with .affinity(name)` (what `creative.engine_score/spice_score` call).
  `summary()` is unchanged (global; no longer sent to Claude after Task 9).

- [ ] **Step 1: Write the failing test**

Add to `TasteLog` in `tests/test_taste.py`:

```python
    def test_affinity_is_per_commander(self):
        t = taste.Taste(self.path)
        t.record_vote("Anowon, the Ruin Thief", "Blackblade Reforged", 1, "engine")
        t.record_swap("Anowon, the Ruin Thief", "Murder", "proven", "Quietus Spike", "spice")
        anowon, rhys = t.scoped("Anowon, the Ruin Thief"), t.scoped("Rhys the Exiled")
        self.assertGreater(anowon.affinity("Blackblade Reforged"), 0)
        self.assertEqual(rhys.affinity("Blackblade Reforged"), 0)
        self.assertEqual(rhys.affinity("Murder"), 0)
        self.assertGreater(t.affinity("Blackblade Reforged"), 0)  # unscoped still sees everything
        t.record_vote("Rhys the Exiled", "Blackblade Reforged", -1)
        self.assertLess(t.scoped("Rhys the Exiled").affinity("Blackblade Reforged"), 0)  # cache dropped on new event
```

- [ ] **Step 2: Run to see it fail**

Run: `.venv/bin/python -m unittest tests.test_taste -v` → ERROR `AttributeError: 'Taste' object has no attribute 'scoped'`.

- [ ] **Step 3: Implement in `pcb/taste.py`**

Update the module docstring's first bullet to: `affinity(name, commander)  nudges engine/spice ranking toward cards
the player keeps choosing for that commander and away from ones they cut`. Then:

- In `__init__`: `self._scores = {}  # card_scores() per commander ("" = all), dropped on every new event`
- In `_append`: `self._scores = {}`
- Replace `card_scores` and `affinity`:

```python
    def card_scores(self, commander=None):
        key = commander or ""
        if key in self._scores:
            return self._scores[key]
        s = collections.Counter()
        for e in self.events:
            if commander and e.get("commander") != commander:
                continue
            if e["type"] == "swap":
                s[e["add"]] += 1
                s[e["cut"]] -= 1
            elif e["type"] == "vote":
                s[e["card"]] += VOTE_WEIGHT * e["vote"]
        self._scores[key] = s
        return s

    def affinity(self, name, commander=None):
        """In (-1, 1): saturates, so one swap is a nudge and a pattern is a push."""
        s = self.card_scores(commander).get(name, 0)
        return s / (abs(s) + 2)

    def scoped(self, commander):
        """A view whose affinity() only counts this commander's swaps and votes: one deck's picks don't leak."""
        return _Scoped(self, commander)
```

Add at the end of the file:

```python
class _Scoped:
    def __init__(self, taste, commander):
        self.taste, self.commander = taste, commander

    def affinity(self, name):
        return self.taste.affinity(name, self.commander)
```

In `app.py` `api_build`, change the `add_creativity` call's last argument from `TASTE` to
`TASTE.scoped(" + ".join(info["names"]))`.

- [ ] **Step 4: Run tests**

`.venv/bin/python -m unittest tests.test_taste tests.test_creative -v` → PASS. Gate → OK.

- [ ] **Step 5: Commit**

```bash
git add pcb/taste.py app.py tests/test_taste.py
git commit -m "Scope card affinity to the commander, so one deck's votes don't push cards into others

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 7: `pcb/deckbrief.py`: the questionnaire, pets and nevers

**Files:**
- Create: `pcb/deckbrief.py`
- Modify: `pcb/designer.py` (`cuttable`: never pets)
- Modify: `pcb/curate.py` (`apply_changes`: never cut pets)
- Test: `tests/test_deckbrief.py`

**Interfaces:**
- Consumes: `designer._lookup`, `designer.why_not`, `designer.cuttable`, `curate.DESIGN_KEYS`.
- Produces: `deckbrief.normalize(raw) -> dict` with keys `draws, style, interaction, want, avoid, pets, never`;
  `deckbrief.is_empty(b) -> bool`; `deckbrief.lines(b, with_draws=False) -> list[str]`;
  `deckbrief.never_names(cdb, b) -> (set[str], list[str] notes)`;
  `deckbrief.force_pets(cdb, info, deck, pool, b, bracket, max_price) -> (deck, notes)`;
  constants `DRAWS, STYLES, INTERACTION`. Pet entries carry `"pet": True`, `"tag": "pick"`.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_deckbrief.py`:

```python
"""The pre-build questionnaire: cleaning answers, never-cards and pet cards."""
import unittest

from pcb import curate, deckbrief, designer, roles
from tests import helpers


class Normalize(unittest.TestCase):
    def test_garbage_becomes_an_empty_brief(self):
        b = deckbrief.normalize({"draws": "money", "style": 5, "interaction": ["removal", "nukes"], "want": "  x  y ",
                                 "pets": ["Sol Ring", "", 7], "never": "Cyclonic Rift"})
        self.assertEqual(b, {"draws": "", "style": "", "interaction": ["removal"], "want": "x y", "avoid": "",
                             "pets": ["Sol Ring"], "never": []})
        self.assertTrue(deckbrief.is_empty(deckbrief.normalize(None)))
        self.assertFalse(deckbrief.is_empty(b))

    def test_limits(self):
        b = deckbrief.normalize({"want": "w" * 900, "pets": ["Card %d" % i for i in range(30)]})
        self.assertEqual(len(b["want"]), deckbrief.MAX_TEXT)
        self.assertEqual(len(b["pets"]), deckbrief.MAX_PETS)

    def test_lines(self):
        b = deckbrief.normalize({"draws": "art", "style": "wide", "interaction": ["removal", "politics"],
                                 "want": "theft", "avoid": "stax", "pets": ["Sol Ring"], "never": ["Cyclonic Rift"]})
        self.assertEqual(deckbrief.lines(b, with_draws=True), [
            "Drawn to its art or vibe.", "Play style: go wide.", "Likes to interact with: removal, politics.",
            "Wants: theft", "Avoid: stax", "Pet cards (they stay in the deck): Sol Ring.", "Never play: Cyclonic Rift."])
        self.assertNotIn("Drawn to its art or vibe.", deckbrief.lines(b))
        self.assertEqual(deckbrief.lines(deckbrief.normalize({})), [])


class PetsAndNevers(unittest.TestCase):
    def setUp(self):
        self.cdb, self.st = helpers.cdb(), helpers.precon_state()

    def pets(self, *names):
        b = deckbrief.normalize({"pets": list(names)})
        return deckbrief.force_pets(self.cdb, self.st["info"], self.st["deck"], self.st["pool"], b, 2, 25.0)

    def legal_pet(self):
        used = {e["name"] for e in self.st["deck"]}
        return next(e["name"] for e in self.st["pool"] if e["name"] not in used and e["primary"] == "synergy"
                    and designer.why_not(self.cdb, e["card"], self.st["info"], 2, 25.0, self.st["deck"]) is None)

    def unplayed_land(self):
        used = {e["name"] for e in self.st["deck"]}
        return next(c["name"] for c in self.cdb.by_id.values() if roles.is_land(c) and c["legal_commander"]
                    and "Basic" not in c["type_line"] and set(c["color_identity"] or "") <= set("UB")
                    and c["name"] not in used)

    def test_never_names_resolves_and_reports_unknowns(self):
        names, notes = deckbrief.never_names(self.cdb, deckbrief.normalize({"never": ["sol ring", "Not A Real Card"]}))
        self.assertEqual(names, {"Sol Ring"})
        self.assertEqual(notes, ["Never-play card “Not A Real Card” isn't a card name I know; ignored."])

    def test_legal_pet_replaces_the_weakest_theme_slot(self):
        pet = self.legal_pet()
        deck, notes = self.pets(pet)
        self.assertEqual(notes, [])
        self.assertEqual(len(deck), len(self.st["deck"]))
        row = next(e for e in deck if e["name"] == pet)
        self.assertTrue(row["pet"])
        self.assertEqual((row["slot"], row["tag"]), ("synergy", "pick"))
        cut = row["replaced"]
        cands = [e for e in self.st["deck"] if e["name"] in designer.cuttable(self.cdb, self.st["deck"])]
        self.assertEqual(cut, min(cands, key=lambda e: e["score"])["name"])

    def test_illegal_unknown_and_land_pets_leave_notes_and_a_full_deck(self):
        deck, notes = self.pets("Lightning Bolt", "Not A Real Card", self.unplayed_land())
        self.assertEqual([e["name"] for e in deck], [e["name"] for e in self.st["deck"]])
        self.assertEqual(len(notes), 3)
        self.assertIn("outside the color identity", notes[0])
        self.assertIn("isn't a card name I know", notes[1])
        self.assertIn("lands stay with the mana base", notes[2])

    def test_pets_are_never_cuttable(self):
        pet = self.legal_pet()
        deck, _ = self.pets(pet)
        self.assertNotIn(pet, designer.cuttable(self.cdb, deck))
        result = {"changes": [{"cut": pet, "add": "Thieves' Guild Enforcer", "why": "x"}]}
        _, applied, rejected = curate.apply_changes(self.cdb, self.st["info"], deck, self.st["pool"], result, [], 2, 25.0)
        self.assertEqual(applied, [])
        self.assertIn("pet card", rejected[0]["reason"])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run to see them fail**

`.venv/bin/python -m unittest tests.test_deckbrief -v` → ERROR, no module `deckbrief`.

- [ ] **Step 3: Write `pcb/deckbrief.py`**

```python
"""The pre-build questionnaire: what the player wants from THIS deck. Every answer is optional and starts blank.

Code enforces the hard parts for free (never-cards leave the pool, pet cards go in); Claude gets the rest as text.
A blank brief changes nothing, so Level 0 and every cached prompt stay as they were.
"""
from . import curate, designer

DRAWS = {"ability": "its ability", "art": "its art or vibe", "lore": "its character or lore"}
STYLES = {"wide": "go wide", "big": "big threats", "grind": "grind for value", "combo": "combo-ish"}
INTERACTION = {"removal": "removal", "counters": "counterspells", "wipes": "board wipes", "politics": "politics"}
MAX_TEXT, MAX_NAME, MAX_PETS, MAX_NEVER = 300, 150, 10, 20


def _text(v, n):
    return " ".join(v.split())[:n] if isinstance(v, str) else ""


def _names(v, n):
    out = []
    for x in v if isinstance(v, list) else []:
        x = _text(x, MAX_NAME)
        if x and x not in out:
            out.append(x)
    return out[:n]


def normalize(raw):
    raw = raw if isinstance(raw, dict) else {}
    inter = raw.get("interaction") if isinstance(raw.get("interaction"), list) else []
    return {"draws": raw.get("draws") if raw.get("draws") in DRAWS else "",
            "style": raw.get("style") if raw.get("style") in STYLES else "",
            "interaction": [k for k in INTERACTION if k in inter],
            "want": _text(raw.get("want"), MAX_TEXT), "avoid": _text(raw.get("avoid"), MAX_TEXT),
            "pets": _names(raw.get("pets"), MAX_PETS), "never": _names(raw.get("never"), MAX_NEVER)}


def is_empty(b):
    return not any(normalize(b).values())


def lines(b, with_draws=False):
    b = normalize(b)
    out = []
    if with_draws and b["draws"]:
        out.append("Drawn to %s." % DRAWS[b["draws"]])
    if b["style"]:
        out.append("Play style: %s." % STYLES[b["style"]])
    if b["interaction"]:
        out.append("Likes to interact with: %s." % ", ".join(INTERACTION[k] for k in b["interaction"]))
    if b["want"]:
        out.append("Wants: %s" % b["want"])
    if b["avoid"]:
        out.append("Avoid: %s" % b["avoid"])
    if b["pets"]:
        out.append("Pet cards (they stay in the deck): %s." % ", ".join(b["pets"]))
    if b["never"]:
        out.append("Never play: %s." % ", ".join(b["never"]))
    return out


def never_names(cdb, b):
    names, notes = set(), []
    for n in normalize(b)["never"]:
        card = designer._lookup(cdb, n)
        if card:
            names.add(card["name"])
        else:
            notes.append("Never-play card “%s” isn't a card name I know; ignored." % n)
    return names, notes


def force_pets(cdb, info, deck, pool, b, bracket, max_price):
    """Put each legal pet card in the deck, replacing the weakest theme slot. Returns (deck, notes)."""
    deck = [dict(d) for d in deck]
    by_pool = {e["name"]: e for e in pool}
    notes = []
    for n in normalize(b)["pets"]:
        card = designer._lookup(cdb, n)
        if card is None:
            notes.append("Pet card “%s” isn't a card name I know; skipped." % n)
            continue
        if card["name"] in {d["name"] for d in deck}:
            next(d for d in deck if d["name"] == card["name"])["pet"] = True
            continue
        reason = designer.why_not(cdb, card, info, bracket, max_price, deck)
        if reason:
            notes.append("Pet card %s can't go in: %s." % (card["name"], reason))
            continue
        cut_ok = designer.cuttable(cdb, deck)
        victims = [i for i, d in enumerate(deck) if d["name"] in cut_ok]
        if not victims:
            notes.append("Pet card %s: no theme slot left to swap out." % card["name"])
            continue
        i = min(victims, key=lambda k: deck[k]["score"])
        e = by_pool.get(card["name"]) or {}
        new = {"name": card["name"], "qty": 1, "slot": "synergy", "card": card,
               "score": round(e.get("score", 0.0), 2), "why": "Your pet card, from the questionnaire.",
               "tag": "pick", "label": "pet card", "replaced": deck[i]["name"], "pet": True}
        new.update({k: e[k] for k in curate.DESIGN_KEYS if k in e})
        deck[i] = new
    return deck, notes
```

- [ ] **Step 4: Protect pets in `designer.cuttable` and `curate.apply_changes`**

`pcb/designer.py` `cuttable`:

```python
def cuttable(cdb, deck):
    """Names of cards Claude may cut: theme slots whose primary role is synergy, never the player's pet cards."""
    return {d["name"] for d in deck if d["slot"] == "synergy" and not d.get("pet")
            and roles.primary_role(cdb.roles(d["card"])) == "synergy"}
```

`pcb/curate.py` `apply_changes`, right after the `if old["slot"] == "land":` block:

```python
        if old.get("pet"):
            rejected.append(dict(ch, reason="%s is the player's pet card and stays" % old["name"]))
            continue
```

(`deckbrief` imports `curate` and `designer`; neither imports `deckbrief`, so there's no cycle.)

- [ ] **Step 5: Run tests**

`.venv/bin/python -m unittest tests.test_deckbrief tests.test_designer tests.test_curate -v` → PASS. Gate → OK.

If `Lightning Bolt` is somehow missing from the DB, use another red-only nonland card; keep the assertion shape.

- [ ] **Step 6: Commit**

```bash
git add pcb/deckbrief.py pcb/designer.py pcb/curate.py tests/test_deckbrief.py
git commit -m "Add the deck questionnaire: clean answers, drop never-cards, force legal pet cards

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 8: `pcb/preferences.py`: why-reasons, deck memory, craft lessons

**Files:**
- Create: `pcb/preferences.py`
- Test: `tests/test_preferences.py`

**Interfaces:**
- Consumes: `deckbrief.lines` (Task 7), `cdb.by_name`, `cdb.by_id`, `cdb.tags`, `cdb.roles`, `roles.primary_role`,
  `roles.is_land`.
- Produces:
  - `preferences.chips_for(cdb, cut_card, add_card) -> [{"id", "label", "scope"}]`
  - `preferences.lint_craft(cdb, text) -> str | None` (reason it can't be a craft lesson)
  - `preferences.Memory(path)` with `add_why(commander, build_id, cut, add, chip=None, text=None) -> reason|None`,
    `add_learned(cdb, commander, build_id, items) -> [reason]`, `delete_reason(reason_id) -> bool`,
    `dismiss(key)`, `craft_lessons() -> [{"key", "text", "commanders"}]`, `deck_reasons(build_id) -> [reason]`,
    `deck_block(build_id, brief) -> str`, `craft_block() -> str`, `prompt_block(build_id, brief) -> str`.
  - reason dict: `{"id", "source": "why"|"comment", "commander", "build_id", "cut", "add", "chip", "text", "scope":
    "craft"|"deck", "key", "created"}`.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_preferences.py`:

```python
"""What the player tells us: why-chips, comment lessons, deck scoping and craft promotion."""
import json
import os
import tempfile
import unittest

from pcb import deckbrief, preferences
from tests import helpers

A, R = "Anowon, the Ruin Thief", "Rhys the Exiled"


class Chips(unittest.TestCase):
    def test_counter_to_removal_offers_the_role_shift_and_cheaper(self):
        cdb = helpers.cdb()
        chips = preferences.chips_for(cdb, helpers.card("Counterspell"), helpers.card("Fatal Push"))
        ids = [c["id"] for c in chips]
        self.assertEqual(ids[:2], ["role:removal:counterspells", "cheaper"])
        self.assertEqual(chips[0]["label"], "Prefer removal over counterspells")
        self.assertEqual(ids[-4:], ["stronger", "flavor", "theme", "testing"])

    def test_theme_for_theme_has_no_role_chip(self):
        chips = preferences.chips_for(helpers.cdb(), helpers.card("Blackblade Reforged"), helpers.card("Quietus Spike"))
        self.assertFalse(any(c["id"].startswith("role:") for c in chips))


class Lint(unittest.TestCase):
    def test_craft_lessons_must_not_name_cards_types_or_mechanics(self):
        cdb = helpers.cdb()
        self.assertIsNone(preferences.lint_craft(cdb, "Prefers removal over counterspells"))
        self.assertIsNone(preferences.lint_craft(cdb, "Values instant-speed interaction"))
        self.assertIsNone(preferences.lint_craft(cdb, "Cuts 6+ drops that don't win the game"))
        for bad in ("Likes Blackblade Reforged", "Prefers Counterspell over Murder", "Wants more Elves",
                    "More tokens please", "Loves equipment"):
            self.assertIsNotNone(preferences.lint_craft(cdb, bad), bad)


class MemoryStore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = os.path.join(self.tmp.name, "user", "memory.json")
        self.m = preferences.Memory(self.path)

    def test_testing_chip_saves_nothing(self):
        self.assertIsNone(self.m.add_why(A, "aaaaaaaaaaaa", "X", "Y", chip="testing"))

    def test_bad_chip_is_refused(self):
        with self.assertRaises(ValueError):
            self.m.add_why(A, "aaaaaaaaaaaa", "X", "Y", chip="role:everything:nothing")

    def test_promotion_needs_two_commanders(self):
        self.m.add_why(A, "aaaaaaaaaaaa", "Counterspell", "Murder", chip="role:removal:counterspells")
        self.m.add_why(A, "bbbbbbbbbbbb", "Negate", "Murder", chip="role:removal:counterspells")
        self.assertEqual(self.m.craft_lessons(), [])  # same commander twice: still a local habit
        self.m.add_why(R, "cccccccccccc", "Counterspell", "Beast Within", chip="role:removal:counterspells")
        lessons = self.m.craft_lessons()
        self.assertEqual([(l["text"], l["commanders"]) for l in lessons],
                         [("Prefers removal over counterspells", [A, R])])
        self.assertIn("Prefers removal over counterspells", self.m.craft_block())

    def test_deck_chips_never_promote_and_stay_in_their_deck(self):
        for cmd, bid in ((A, "aaaaaaaaaaaa"), (R, "cccccccccccc")):
            self.m.add_why(cmd, bid, "X", "Y", chip="flavor")
        self.assertEqual(self.m.craft_lessons(), [])
        block = self.m.deck_block("aaaaaaaaaaaa", None)
        self.assertIn("Better flavor: Y over X", block)
        self.assertEqual(self.m.deck_block("dddddddddddd", None), "")  # another build sees nothing

    def test_deck_block_has_brief_and_why_reasons_not_comment_lessons(self):
        self.m.add_why(A, "aaaaaaaaaaaa", "Counterspell", "Murder", chip="role:removal:counterspells")
        self.m.add_learned(helpers.cdb(), A, "aaaaaaaaaaaa", [{"text": "Wants more theft", "scope": "deck"}])
        block = self.m.deck_block("aaaaaaaaaaaa", deckbrief.normalize({"style": "wide"}))
        self.assertTrue(block.startswith("# The player, for this deck"))
        self.assertIn("Play style: go wide.", block)
        self.assertIn("- Prefers removal over counterspells (cut Counterspell for Murder)", block)
        self.assertNotIn("theft", block)
        self.assertEqual(len(self.m.deck_reasons("aaaaaaaaaaaa")), 2)  # the drawer shows both

    def test_learned_craft_that_fails_the_lint_becomes_deck(self):
        out = self.m.add_learned(helpers.cdb(), A, "aaaaaaaaaaaa", [
            {"text": "Prefers cheap interaction", "scope": "craft"}, {"text": "Loves equipment", "scope": "craft"},
            {"text": "  ", "scope": "deck"}])
        self.assertEqual([(r["text"], r["scope"]) for r in out],
                         [("Prefers cheap interaction", "craft"), ("Loves equipment", "deck")])

    def test_dismiss_stops_a_lesson_and_delete_removes_a_reason(self):
        r1 = self.m.add_why(A, "aaaaaaaaaaaa", "X", "Y", chip="cheaper")
        self.m.add_why(R, "cccccccccccc", "X", "Y", chip="cheaper")
        key = self.m.craft_lessons()[0]["key"]
        self.m.dismiss(key)
        self.assertEqual(self.m.craft_lessons(), [])
        self.m.add_why(R, "eeeeeeeeeeee", "X", "Y", chip="cheaper")
        self.assertEqual(self.m.craft_lessons(), [])  # dismissed stays dismissed
        self.assertTrue(self.m.delete_reason(r1["id"]))
        self.assertFalse(self.m.delete_reason(r1["id"]))

    def test_persists_and_survives_a_corrupt_file(self):
        self.m.add_why(A, "aaaaaaaaaaaa", "X", "Y", chip="cheaper")
        self.assertEqual(len(preferences.Memory(self.path).deck_reasons("aaaaaaaaaaaa")), 1)
        with open(self.path, "w") as f:
            f.write('{"reasons": [')
        fresh = preferences.Memory(self.path)
        self.assertEqual(fresh.deck_reasons("aaaaaaaaaaaa"), [])
        self.assertTrue([n for n in os.listdir(os.path.dirname(self.path)) if n.startswith("memory.json.bad")])

    def test_prompt_block_is_empty_with_no_memory(self):
        self.assertEqual(self.m.prompt_block("aaaaaaaaaaaa", None), "")
        self.assertEqual(self.m.prompt_block("aaaaaaaaaaaa", deckbrief.normalize({})), "")


if __name__ == "__main__":
    unittest.main()
```

Before writing code, check the chip test's cards: `Counterspell` has the `counterspell` tag (role removal, cmc 2) and
`Fatal Push` is removal with cmc 1. If `Fatal Push` isn't in the DB, use another 1-mana black removal spell.

- [ ] **Step 2: Run to see them fail**

`.venv/bin/python -m unittest tests.test_preferences -v` → ERROR, no module `preferences`.

- [ ] **Step 3: Write `pcb/preferences.py`**

```python
"""What the player tells us, in two scopes (docs/superpowers/specs/2026-10-13-revisions-memory-design.md):

  deck memory   the questionnaire plus the reasons given while tuning ONE build. Never read by another build.
  craft memory  lessons about building any good precon. A craft reason becomes a lesson once the same reason shows
                up for two different commanders. Lessons never name a card, creature type or mechanic.

Stored at data/user/memory.json (gitignored). Only the "why" reasons go into prompts; reasons Claude read from a
comment are shown in the drawer and can promote craft lessons, but the comments themselves travel with the
revision (pcb/revisions.py), which keeps a repeated comment a cache hit.
"""
import functools
import json
import os
import re
import threading
import time
import uuid

from . import deckbrief, net, roles

PATH = os.path.join(net.DATA, "user", "memory.json")
KINDS = {"wipe": "board wipes", "removal": "removal", "ramp": "ramp", "draw": "card draw", "protection": "protection",
         "tutor": "tutors"}
KIND_NAMES = set(KINDS.values()) | {"counterspells"}
CHIPS = {  # id: (label, scope, lesson text); {cut}/{add} filled per swap
    "cheaper": ("Cheaper", "craft", "Prefers the cheaper card when the job is the same"),
    "bigger": ("Want a bigger threat", "craft", "Wants fewer, bigger threats"),
    "stronger": ("Stronger", "craft", "Takes raw power over a weaker on-theme card"),
    "flavor": ("Better flavor", "deck", "Better flavor: {add} over {cut}"),
    "theme": ("Fits the theme better", "deck", "Fits the theme better: {add} over {cut}"),
    "testing": ("Just testing", None, None),
}
MECHANIC_WORDS = {
    "token", "tokens", "equipment", "equip", "aura", "auras", "voltron", "lifegain", "mill", "milling", "graveyard",
    "reanimate", "reanimation", "sacrifice", "aristocrats", "artifact", "artifacts", "enchantment", "enchantments",
    "spellslinger", "tribal", "typal", "landfall", "blink", "flicker", "proliferate", "+1/+1", "-1/-1", "energy",
    "treasure", "treasures", "clue", "clues", "food", "flying", "trample", "deathtouch", "lifelink", "haste",
    "vigilance", "menace", "ninjutsu", "cascade", "storm", "convoke", "infect", "poison", "dragons",
    "vehicles", "vehicle", "saga", "sagas", "dungeon", "venture", "monarch", "initiative", "dredge", "flashback",
}
STOP = {"a", "an", "the", "i", "me", "my", "really", "just", "please", "more", "some"}
MAX_LEARNED = 5


def card_kind(cdb, card):
    """A swap-chip word for what a card does: 'counterspells', 'removal', ... or None for theme cards."""
    if roles.is_land(card):
        return None
    if "counterspell" in cdb.tags.get(card.get("oracle_id"), set()):
        return "counterspells"
    return KINDS.get(roles.primary_role(cdb.roles(card)))


def chips_for(cdb, cut_card, add_card):
    out = []
    old, new = card_kind(cdb, cut_card), card_kind(cdb, add_card)
    if old and new and old != new:
        out.append({"id": "role:%s:%s" % (new, old), "label": "Prefer %s over %s" % (new, old), "scope": "craft"})
    diff = (add_card.get("cmc") or 0) - (cut_card.get("cmc") or 0)
    if diff < 0:
        out.append({"id": "cheaper", "label": CHIPS["cheaper"][0], "scope": "craft"})
    elif diff >= 2:
        out.append({"id": "bigger", "label": CHIPS["bigger"][0], "scope": "craft"})
    out += [{"id": k, "label": CHIPS[k][0], "scope": CHIPS[k][1]} for k in ("stronger", "flavor", "theme", "testing")]
    return out


def normalize(text):
    words = re.findall(r"[a-z0-9+/-]+", (text or "").lower())
    return " ".join(w for w in words if w not in STOP)


@functools.lru_cache(maxsize=4)
def _creature_types(cdb):
    types = set()
    for c in cdb.by_id.values():
        line = (c.get("type_line") or "").split("//")[0]
        if "Creature" in line and "—" in line:
            types |= {t.lower() for t in line.split("—", 1)[1].split()}
    return types


def lint_craft(cdb, text):
    """Why `text` can't be a craft lesson (it names a card, creature type or mechanic), or None if it can."""
    words = re.findall(r"[A-Za-z0-9+/'-]+", text or "")
    low = [w.lower() for w in words]
    for w in low:
        if w in MECHANIC_WORDS:
            return "names a mechanic (%s)" % w
        forms = {w, w[:-1] if w.endswith("s") else w, w[:-3] + "f" if w.endswith("ves") else w}
        if forms & _creature_types(cdb):
            return "names a creature type (%s)" % w
    for n in range(6, 0, -1):
        for i in range(len(words) - n + 1):
            phrase = " ".join(low[i:i + n])
            if phrase not in cdb.by_name:
                continue
            if n > 1 or (i > 0 and words[i][:1].isupper()):  # one-word names count only when capitalized mid-text
                return "names a card (%s)" % cdb.by_name[phrase]["name"]
    return None


class Memory:
    def __init__(self, path=PATH):
        self.path = path
        self.lock = threading.Lock()
        self.data = {"reasons": [], "dismissed": []}
        if os.path.exists(path):
            try:
                with open(path) as f:
                    loaded = json.load(f)
                self.data = {"reasons": list(loaded.get("reasons") or []),
                             "dismissed": list(loaded.get("dismissed") or [])}
            except (OSError, ValueError, AttributeError):
                bad = "%s.bad-%d" % (path, time.time())
                os.replace(path, bad)  # keep the damaged file for the player; start clean
                print("  memory.json was unreadable; moved it to %s and started empty" % bad)

    def _save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp = "%s.%d.tmp" % (self.path, os.getpid())
        with open(tmp, "w") as f:
            json.dump(self.data, f, indent=1)
        os.replace(tmp, self.path)

    def _add(self, **reason):
        reason.update(id="r" + uuid.uuid4().hex[:10], created=round(time.time(), 3))
        with self.lock:
            self.data["reasons"].append(reason)
            self._save()
        return reason

    def add_why(self, commander, build_id, cut, add, chip=None, text=None):
        """A reason the player gave for one swap. 'testing' (or nothing) saves nothing."""
        if chip == "testing" or not (chip or (text or "").strip()):
            return None
        if chip:
            if chip.startswith("role:"):
                parts = chip.split(":")
                if len(parts) != 3 or parts[1] not in KIND_NAMES or parts[2] not in KIND_NAMES or parts[1] == parts[2]:
                    raise ValueError("Unknown reason.")
                scope, lesson = "craft", "Prefers %s over %s" % (parts[1], parts[2])
            elif chip in CHIPS:
                _, scope, template = CHIPS[chip]
                lesson = template.format(cut=cut, add=add)
            else:
                raise ValueError("Unknown reason.")
            key = chip
        else:
            scope, lesson = "deck", " ".join(text.split())[:200]
            key = normalize(lesson)
        return self._add(source="why", commander=commander, build_id=build_id, cut=cut, add=add, chip=chip,
                         text=lesson, scope=scope, key=key)

    def add_learned(self, cdb, commander, build_id, items):
        """Preferences Claude read from a comment. A craft one that names a card/type/mechanic stays deck-only."""
        out = []
        for it in (items or [])[:MAX_LEARNED]:
            text = " ".join((it.get("text") or "").split())[:200]
            if not text:
                continue
            scope = "craft" if it.get("scope") == "craft" and lint_craft(cdb, text) is None else "deck"
            out.append(self._add(source="comment", commander=commander, build_id=build_id, cut=None, add=None,
                                 chip=None, text=text, scope=scope, key=normalize(text)))
        return out

    def delete_reason(self, reason_id):
        with self.lock:
            n = len(self.data["reasons"])
            self.data["reasons"] = [r for r in self.data["reasons"] if r["id"] != reason_id]
            if len(self.data["reasons"]) == n:
                return False
            self._save()
            return True

    def dismiss(self, key):
        with self.lock:
            if key not in self.data["dismissed"]:
                self.data["dismissed"].append(key)
                self._save()

    def craft_lessons(self):
        by_key = {}
        for r in self.data["reasons"]:
            if r["scope"] != "craft" or r["key"] in self.data["dismissed"]:
                continue
            g = by_key.setdefault(r["key"], {"key": r["key"], "text": r["text"], "commanders": []})
            g["text"] = r["text"]  # latest wording wins
            if r["commander"] not in g["commanders"]:
                g["commanders"].append(r["commander"])
        return [g for g in by_key.values() if len(g["commanders"]) >= 2]

    def deck_reasons(self, build_id):
        return [r for r in self.data["reasons"] if r["build_id"] == build_id]

    def deck_block(self, build_id, brief):
        lines = deckbrief.lines(brief, with_draws=True)
        whys = [r for r in self.deck_reasons(build_id) if r["source"] == "why"]
        if whys:
            lines.append("Why they changed cards in this deck:")
            lines += ["- %s (cut %s for %s)" % (r["text"], r["cut"], r["add"]) for r in whys]
        return "\n".join(["# The player, for this deck"] + lines) if lines else ""

    def craft_block(self):
        lessons = self.craft_lessons()
        if not lessons:
            return ""
        return "\n".join(["# Craft lessons from this player (all their decks; refine choices within the precon "
                          "skeleton, never override it)"] + ["- " + l["text"] for l in lessons])

    def prompt_block(self, build_id, brief):
        return "\n\n".join(b for b in (self.deck_block(build_id, brief), self.craft_block()) if b)
```

- [ ] **Step 4: Run tests**

`.venv/bin/python -m unittest tests.test_preferences -v` → PASS. If a lint test fails on a legitimate craft phrase
because a common word is a creature type or a one-word card name, adjust the test phrase only if the word is
genuinely mechanic-flavored; otherwise add the word to an `ALLOW = {...}` set checked before the type test, and
note it in the commit message. Gate → OK.

- [ ] **Step 5: Commit**

```bash
git add pcb/preferences.py tests/test_preferences.py
git commit -m "Add deck and craft memory: why-chips, comment lessons, two-commander promotion, lint

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 9: memory and the questionnaire reach the builds and prompts

**Files:**
- Modify: `pcb/identity.py` (`player_text`, `build_content`, `interpret`)
- Modify: `pcb/curate.py` (`score_prompt`, `score_candidates`, `curate_prompt`, `curate`: `taste_summary` → `memory`)
- Modify: `pcb/designer.py` (`build_prompt`, `design`: `taste_summary` → `memory`)
- Modify: `pcb/designmode.py` (`run`: `memory`, `craft`, `deck_brief`; nevers and pets)
- Modify: `app.py` (`PREFS`; `api_build`, `start_design`, `api_design`; `deck_brief` in state and payload)
- Modify: `precon.py` (`design_cli`)
- Modify: `tests/test_app_design.py`, `tests/test_app_memory.py` (patch `app.PREFS`)
- Test: `tests/test_identity.py`, `tests/test_designmode.py`, `tests/test_app_memory.py`

**Interfaces:**
- Consumes: `deckbrief` (Task 7), `preferences.Memory` (Task 8).
- Produces: `identity.player_text(signal=None, brief=None) -> str`;
  `identity.build_content(info, bracket, max_price, signal, art, flavor_text, brief=None, craft="")`;
  `identity.interpret(..., client=None, cache_dir=None, brief=None, craft="")`;
  `designmode.run(..., memory="", craft="", deck_brief=None, ...)` (replaces `taste_summary`);
  `curate.score_candidates(brief, candidates, memory="", ...)`, `curate.curate(..., memory="", ...)`,
  `designer.design(cdb, state, memory="", client=None)`; `app.PREFS`; state/payload key `deck_brief`.

- [ ] **Step 1: Record today's prompt hashes (before any change)**

Write `$SCRATCH/prompt_hashes.py` (the session scratchpad) with:

```python
import hashlib, json, sys
from unittest import mock
sys.path.insert(0, ".")
from pcb import claude, designer
from tests import helpers

seen, real = [], claude.call


def spy(system, schema, content, *a, **k):
    seen.append(hashlib.sha256((system + json.dumps(content, sort_keys=True)).encode()).hexdigest())
    return real(system, schema, content, *a, **k)


with mock.patch.object(claude, "call", spy):
    helpers.run_fake_design()
seen.append(hashlib.sha256(designer.build_prompt(helpers.cdb(), helpers.precon_state(), "").encode()).hexdigest())
print(json.dumps(seen))
```

Run from the repo root: `.venv/bin/python $SCRATCH/prompt_hashes.py > $SCRATCH/before.json` and check it holds 4
hashes (identity, scoring, curation, designer).

- [ ] **Step 2: Write the failing tests**

Add to `tests/test_identity.py` (inside the existing test class; it already imports `identity` and `helpers`):

```python
    def test_player_text_matches_the_old_signal_line_when_the_brief_is_empty(self):
        for sig in (None, "art", "theme:Dragons"):
            kind, theme = identity.parse_signal(sig)
            old = identity.SIGNAL_TEXT["theme"] % theme if kind == "theme" else identity.SIGNAL_TEXT[kind]
            self.assertEqual(identity.player_text(sig, None), old)
            self.assertEqual(identity.player_text(sig, {}), old)

    def test_player_text_with_a_brief(self):
        text = identity.player_text(None, {"draws": "lore", "style": "grind", "avoid": "stax"})
        self.assertEqual(text.split("\n"), [identity.SIGNAL_TEXT["lore"], "Play style: grind for value.", "Avoid: stax"])
        text = identity.player_text(None, {"style": "wide"})
        self.assertEqual(text.split("\n")[0], "The player isn't drawn to one thing in particular.")

    def test_craft_block_follows_the_player(self):
        info = helpers.precon("Anowon, the Ruin Thief")["info"]
        text = identity.build_content(info, 2, 25.0, "art", None, "", craft="# Craft lessons\n- x")[-1]["text"]
        self.assertIn(identity.SIGNAL_TEXT["art"] + "\n\n# Craft lessons\n- x", text)
```

Add to `tests/test_designmode.py` (check its imports; add `from tests import helpers` if missing):

```python
    def test_never_cards_never_appear_and_pets_go_in(self):
        base = helpers.design_state()
        never = next(e["name"] for e in base["deck"] if e["slot"] == "synergy" and e.get("tag") != "pick")
        pet = "Thieves' Guild Enforcer"
        st = helpers.run_fake_design_with(deck_brief={"never": [never], "pets": [pet]})
        names = {e["name"] for e in st["deck"]}
        self.assertNotIn(never, names)
        self.assertNotIn(never, {e["name"] for e in st["pool"]})
        self.assertIn(pet, names)
        self.assertTrue(next(e for e in st["deck"] if e["name"] == pet)["pet"])
```

and add to `tests/helpers.py` a variant that passes keyword arguments through (keep `run_fake_design` unchanged so
the hash script and existing tests keep their exact behavior):

```python
def run_fake_design_with(**run_kw):
    """run_fake_design with extra designmode.run keyword arguments (deck_brief, memory, craft)."""
    from pcb import designmode
    real = designmode.run
    with mock.patch.object(designmode, "run", lambda *a, **k: real(*a, **dict(k, **run_kw))):
        return run_fake_design()
```

(If `Thieves' Guild Enforcer` lands in the fake deck already, `force_pets` just marks it as a pet; the test still
passes. If it's over the price cap or missing, pick another cheap mono-black Rogue.)

Add to `tests/test_app_memory.py`: `from pcb import preferences, revisions, taste`, and to `patches()`:

```python
                mock.patch.object(app, "PREFS", preferences.Memory(os.path.join(self.tmp.name, "user", "memory.json"))),
```

and a class:

```python
class Brief(AppCase):
    def test_precon_build_applies_never_and_pets_and_keeps_the_brief(self):
        plain = self.build()
        never = self.synergy_card(plain)["name"]
        pet = "Thieves' Guild Enforcer"
        b = self.build(deck_brief={"never": [never], "pets": [pet, "Not A Real Card"]})
        names = {e["name"] for e in b["deck"]}
        self.assertNotIn(never, names)
        self.assertIn(pet, names)
        self.assertEqual(sum(e["qty"] for e in b["deck"]), sum(e["qty"] for e in plain["deck"]))
        self.assertEqual(b["deck_brief"]["pets"], [pet, "Not A Real Card"])
        self.assertTrue(any("Not A Real Card" in n for n in b["skeleton"]["notes"]))

    def test_blank_brief_changes_nothing(self):
        self.assertEqual([e["name"] for e in self.build(deck_brief={})["deck"]],
                         [e["name"] for e in self.build()["deck"]])
```

In `tests/test_app_design.py` `setUp`, add the same `app.PREFS` patch (and `preferences` to its `from pcb import`).

- [ ] **Step 3: Run to see them fail**

`.venv/bin/python -m unittest tests.test_identity tests.test_designmode tests.test_app_memory -v` → failures for
missing `player_text`, unexpected `deck_brief`, missing `PREFS`.

- [ ] **Step 4: `pcb/identity.py`**

Add `deckbrief` to the `from . import ...` line. Add after `parse_signal`:

```python
def player_text(signal=None, brief=None):
    """The '# The player' section. An empty brief gives exactly the old one-line signal text."""
    b = deckbrief.normalize(brief)
    kind, theme = parse_signal(b["draws"] or signal)
    first = SIGNAL_TEXT["theme"] % theme if kind == "theme" else SIGNAL_TEXT[kind]
    extra = deckbrief.lines(b)
    if extra and kind == "none":
        first = "The player isn't drawn to one thing in particular."
    return "\n".join([first] + extra)
```

Change `build_content`'s signature to `def build_content(info, bracket=2, max_price=25.0, signal=None, art=None,
flavor_text="", brief=None, craft=""):`, delete its first line `kind, theme = parse_signal(signal)`, and replace

```python
    lines.append("\n# The player\n" + (SIGNAL_TEXT["theme"] % theme if kind == "theme" else SIGNAL_TEXT[kind]))
```

with

```python
    lines.append("\n# The player\n" + player_text(signal, brief))
    if craft:
        lines.append("\n" + craft)
```

Change `interpret`'s signature to add `brief=None, craft=""` at the end and pass them through to
`build_content(..., brief=brief, craft=craft)`. (Read `interpret` first; keep every other argument as is.)

- [ ] **Step 5: `pcb/curate.py` and `pcb/designer.py`: rename to `memory`, own headings**

`curate.py`:
- `def score_prompt(brief, candidates, memory=""):` and replace
  `if taste_summary:` / `lines.append("\n# This player's taste (from their past swaps and votes)\n" + taste_summary)`
  with `if memory:` / `lines.append("\n" + memory)`.
- `def score_candidates(brief, candidates, memory="", client=None, cache_dir=None):` and
  `prompt = score_prompt(brief, candidates, memory)`.
- `def curate_prompt(cdb, info, brief, skel, deck, pool, bracket, max_price, memory=""):` with the same two-line
  replacement at its end.
- `def curate(cdb, info, brief, skel, deck, pool, bracket, max_price, memory="", client=None, cache_dir=None):` and
  pass `memory`.

`designer.py`:
- `def build_prompt(cdb, state, memory=""):` with `if memory:` / `lines.append("\n" + memory)` replacing the taste
  lines.
- `def design(cdb, state, memory="", client=None):` and `prompt = build_prompt(cdb, state, memory)`.

The memory text from `preferences` carries its own `# ...` headings, so these prompts only change when memory is
non-empty.

- [ ] **Step 6: `pcb/designmode.py`**

Add `deckbrief` to the imports. Change the signature: replace `taste_summary=""` with
`memory="", craft="", deck_brief=None`. Then:

- identity call: `identity.interpret(info, bracket, max_price, signal, _art(info, art_loader),
  flavor.flavor_text(info["card"]["oracle_id"]), client, cache_dir, brief=deck_brief, craft=craft)`
- right after `found = discover.discover(...)` and `limitations += found["limitations"]`:

```python
    never, notes = deckbrief.never_names(cdb, deck_brief)
    limitations += notes
    if never:
        found["candidates"] = [c for c in found["candidates"] if c["name"] not in never]
        found["base_pool"] = [e for e in found["base_pool"] if e["name"] not in never]
```

- `curate.score_candidates(brief, candidates, memory, client, cache_dir)` and
  `curate.curate(cdb, info, brief, skel, deck, pool, bracket, max_price, memory, client, cache_dir)`
- just before `if check_combos:  # job balancing and curation both add cards ...`:

```python
    deck, notes = deckbrief.force_pets(cdb, info, deck, pool, deck_brief, bracket, max_price)
    limitations += notes
```

- in the returned dict add `"deck_brief": deckbrief.normalize(deck_brief),`.

Update the module docstring's step list with one line under step 5: `deckbrief.force_pets the player's pet cards go in
last; never-cards left the pool after discovery`.

- [ ] **Step 7: `app.py`**

Imports: add `deckbrief, preferences` to the `from pcb import ...` line. Global after `REVS`:

```python
PREFS = preferences.Memory()  # data/user/memory.json: deck reasons and craft lessons
```

`api_build` (precon path), replace the middle with:

```python
    brief = deckbrief.normalize(body.get("deck_brief"))
    info = builder.analyze_commander(CDB, body["commander"], body.get("partner") or None)
    builder.resolve_theme(CDB, info, theme)
    skel = builder.make_skeleton(MODEL, info, theme)
    pool = builder.candidate_pool(CDB, MODEL, info, theme, bracket, max_price)
    never, notes = deckbrief.never_names(CDB, brief)
    pool = [e for e in pool if e["name"] not in never]
    level = creative.parse_level(body.get("creativity"))
    deck = builder.fill_deck(CDB, MODEL, info, skel, pool, bracket)
    deck, combos = builder.enforce_combos(CDB, MODEL, info, skel, deck, pool, bracket)
    deck, eng, combos = builder.add_creativity(CDB, info, deck, pool, bracket, level, combos,
                                               TASTE.scoped(" + ".join(info["names"])))
    deck, pet_notes = deckbrief.force_pets(CDB, info, deck, pool, brief, bracket, max_price)
    skel["notes"] = skel["notes"] + notes + pet_notes
    state = {"info": info, "skel": skel, "pool": pool, "deck": deck, "bracket": bracket, "theme": theme,
             "combos": combos, "engine": eng, "creativity": level, "max_price": max_price, "lock": threading.Lock(),
             "arts": {}, "art_mine": set(), "deck_brief": brief}
```

(Keep the lines after `state = ...` as they are. When `brief` is blank, `never` is empty and `force_pets` returns the
deck unchanged, so Level 0 stays identical.)

`start_design.work()`: replace `taste_summary=TASTE.summary()` with:

```python
                                memory=PREFS.prompt_block(build_id, body.get("deck_brief")),
                                craft=PREFS.craft_block(), deck_brief=body.get("deck_brief"),
```

`api_design`: `out = designer.design(CDB, state, PREFS.prompt_block(body["build_id"], state.get("deck_brief")))`.

`build_payload`: add `"deck_brief": state.get("deck_brief") or deckbrief.normalize(None),`.

- [ ] **Step 8: `precon.py`**

In `design_cli`: change `from pcb import designer, designmode, taste` to
`from pcb import designer, designmode, preferences`, and replace `taste_summary=taste.Taste().summary(),` with
`craft=preferences.Memory().craft_block(), memory=preferences.Memory().craft_block(),`.

- [ ] **Step 9: Run tests and the byte-identity check**

`.venv/bin/python -m unittest tests.test_identity tests.test_designmode tests.test_app_memory tests.test_app_design -v`
→ PASS. Gate → OK (including `tests.test_regression`).

Then `.venv/bin/python $SCRATCH/prompt_hashes.py > $SCRATCH/after.json && diff $SCRATCH/before.json $SCRATCH/after.json`
→ no output. If they differ, the empty-memory path changed a prompt: find the difference before committing.

Note for the report: the user's real `taste.jsonl` has swaps and votes, so today's cached Design and designer
entries were made with a non-empty taste summary in the prompt. Those entries miss once after this task (the summary
is gone); every build after that is cached as before. This is the leak fix, not a regression.

- [ ] **Step 10: Commit**

```bash
git add pcb/identity.py pcb/curate.py pcb/designer.py pcb/designmode.py app.py precon.py tests/helpers.py tests/test_identity.py tests/test_designmode.py tests/test_app_memory.py tests/test_app_design.py
git commit -m "Feed deck memory and craft lessons to Claude instead of the swap-count summary; apply pets and nevers

The old taste summary changed with every swap or vote, so each one invalidated Design mode's
scoring and curation cache. Memory now changes only when the player gives a reason or edits it.
With no memory and a blank questionnaire, every prompt is byte-identical to before.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 10: memory endpoints and why-chips after a swap

**Files:**
- Modify: `app.py` (`_swap`, new `api_why`, `api_memory`, `api_memory_delete`, `api_cards`, routes)
- Test: `tests/test_app_memory.py`

**Interfaces:**
- Consumes: `preferences.chips_for`, `PREFS` (Tasks 8-9), `commander_key` (Task 4).
- Produces: `/api/swap` response adds `"why": {"cut", "add", "chips": [...]}`;
  `POST /api/why {build_id, cut, add, chip?, text?}` → `{"saved": bool, "promoted": [lesson texts]}`;
  `GET /api/memory?build_id=` → `{"craft": [...], "deck": [...], "brief": [lines]}`;
  `POST /api/memory/delete {reason_id}` or `{craft_key}` → `{"ok": true}`;
  `GET /api/cards?q=` → `{"names": [up to 12]}`.

- [ ] **Step 1: Write the failing tests**

Add to `tests/test_app_memory.py`:

```python
class Why(AppCase):
    def swap(self):
        b = self.build()
        card = self.synergy_card(b)
        alt = app.api_alternatives({"build_id": b["build_id"], "name": card["name"]})["alternatives"][0]
        return b, app.api_swap({"build_id": b["build_id"], "old": card["name"], "new": alt["name"], "tag": "proven"})

    def test_swap_offers_chips(self):
        _, out = self.swap()
        self.assertEqual([c["id"] for c in out["why"]["chips"]][-4:], ["stronger", "flavor", "theme", "testing"])

    def test_why_saves_to_this_deck_and_promotes_across_commanders(self):
        b, out = self.swap()
        w = out["why"]
        r = app.api_why({"build_id": b["build_id"], "cut": w["cut"], "add": w["add"], "chip": "stronger"})
        self.assertEqual(r, {"saved": True, "promoted": []})
        mem = app.api_memory(b["build_id"])
        self.assertEqual([x["text"] for x in mem["deck"]], ["Takes raw power over a weaker on-theme card"])
        app.PREFS.add_why("Rhys the Exiled", "cccccccccccc", "X", "Y", chip="stronger")
        b2, out2 = self.swap()
        r2 = app.api_why({"build_id": b2["build_id"], "cut": out2["why"]["cut"], "add": out2["why"]["add"],
                          "chip": "stronger"})
        self.assertEqual(r2["promoted"], [])  # already promoted by Rhys + the first Anowon reason
        self.assertEqual([l["text"] for l in app.api_memory("")["craft"]],
                         ["Takes raw power over a weaker on-theme card"])

    def test_testing_chip_and_unknown_card(self):
        b, out = self.swap()
        self.assertFalse(app.api_why({"build_id": b["build_id"], "cut": out["why"]["cut"], "add": out["why"]["add"],
                                      "chip": "testing"})["saved"])
        with self.assertRaises(ValueError):
            app.api_why({"build_id": b["build_id"], "cut": "X", "add": "Not In Deck", "chip": "stronger"})

    def test_memory_delete(self):
        b, out = self.swap()
        app.api_why({"build_id": b["build_id"], "cut": out["why"]["cut"], "add": out["why"]["add"], "chip": "flavor"})
        rid = app.api_memory(b["build_id"])["deck"][0]["id"]
        self.assertEqual(app.api_memory_delete({"reason_id": rid}), {"ok": True})
        self.assertEqual(app.api_memory(b["build_id"])["deck"], [])
        with self.assertRaises(ValueError):
            app.api_memory_delete({"reason_id": rid})

    def test_memory_shows_the_brief(self):
        b = self.build(deck_brief={"style": "wide"})
        self.assertEqual(app.api_memory(b["build_id"])["brief"], ["Play style: go wide."])

    def test_card_search(self):
        names = app.api_cards("blackblade")["names"]
        self.assertIn("Blackblade Reforged", names)
        self.assertEqual(app.api_cards("b")["names"], [])
```

- [ ] **Step 2: Run to see them fail**

`.venv/bin/python -m unittest tests.test_app_memory -v` → `KeyError: 'why'` / missing attributes.

- [ ] **Step 3: Implement in `app.py`**

At the end of `_swap`, replace `return build_payload(body["build_id"], state)` with:

```python
    out = build_payload(body["build_id"], state)
    out["why"] = {"cut": old["name"], "add": new["name"], "chips": preferences.chips_for(CDB, old["card"], new["card"])}
    return out
```

Globals after `COMMANDERS = ...`:

```python
CARD_NAMES = sorted({c["name"] for c in CDB.by_id.values() if c.get("legal_commander")})  # pet/never suggestions
```

New endpoints after the revisions endpoints:

```python
# ------------------------------------------------------------------------------------------ memory
def api_why(body):
    """The reason the player gave for a swap they just made."""
    state = _state(body["build_id"])
    if body.get("add") not in {e["name"] for e in state["deck"]}:
        raise ValueError("Card not in deck.")
    before = {l["key"] for l in PREFS.craft_lessons()}
    saved = PREFS.add_why(commander_key(state), body["build_id"], body.get("cut") or "", body["add"],
                          chip=body.get("chip"), text=body.get("text"))
    return {"saved": bool(saved), "promoted": [l["text"] for l in PREFS.craft_lessons() if l["key"] not in before]}


def api_memory(build_id):
    with BUILDS_LOCK:
        state = BUILDS.get(build_id) if build_id else None
    return {"craft": PREFS.craft_lessons(), "deck": PREFS.deck_reasons(build_id) if build_id else [],
            "brief": deckbrief.lines((state or {}).get("deck_brief"), with_draws=True)}


def api_memory_delete(body):
    if body.get("craft_key"):
        PREFS.dismiss(body["craft_key"])
    elif not PREFS.delete_reason(body.get("reason_id")):
        raise ValueError("That memory is already gone.")
    return {"ok": True}


def api_cards(q):
    q = (q or "").strip().lower()
    if len(q) < 3:
        return {"names": []}
    starts = [n for n in CARD_NAMES if n.lower().startswith(q)]
    contains = [n for n in CARD_NAMES if q in n.lower() and not n.lower().startswith(q)] if len(starts) < 12 else []
    return {"names": (starts + contains)[:12]}
```

Routes: add `"/api/why": api_why, "/api/memory/delete": api_memory_delete,` to `ROUTES_POST`, and in `do_GET`:

```python
        if url.path == "/api/memory":
            return self._send(200, api_memory(parse_qs(url.query).get("build_id", [""])[0]))
        if url.path == "/api/cards":
            return self._send(200, api_cards(parse_qs(url.query).get("q", [""])[0]))
```

- [ ] **Step 4: Run tests**

`.venv/bin/python -m unittest tests.test_app_memory -v` → PASS. Gate → OK.

- [ ] **Step 5: Commit**

```bash
git add app.py tests/test_app_memory.py
git commit -m "Ask why after a swap and serve deck memory, craft lessons and card-name suggestions

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 11: UI: questionnaire, why-chips, What I've learned

**Files:**
- Modify: `web/index.html` (questionnaire in Step 2 replaces `#designOpts`; enable the memory tab)
- Modify: `web/app.js`
- Modify: `web/app.css`

**Interfaces:**
- Consumes: `/api/why`, `/api/memory`, `/api/memory/delete`, `/api/cards`, swap response `why`, payload
  `deck_brief`; `openDrawer`, `restoreSettings` (Task 5).
- Produces (JS): `state.brief`, `emptyBrief()`, `renderQuiz()`, `renderMemory(m)`, `whyAsk(e)`, `state.whyFor`.

- [ ] **Step 1: HTML**

In `web/index.html`, replace the whole `<div id="designOpts" hidden> … </div>` block with:

```html
          <details class="quiz" id="quiz">
            <summary>Tell me what you like <small class="hint">(optional, this deck only)</small></summary>
            <p class="hint">Leave anything blank. Pet cards go in if they're legal; never-cards stay out.</p>
            <h4>What draws you to this commander?</h4><div class="levels" id="qDraws"></div>
            <h4>Play style</h4><div class="levels" id="qStyle"></div>
            <h4>How you like to interact <small class="hint">(pick any)</small></h4><div class="levels" id="qInteraction"></div>
            <h4>Mechanics or flavor you want</h4>
            <input id="qWant" type="text" maxlength="300" placeholder="e.g. a hungry cat eating the whole world; equipment">
            <h4>Mechanics or flavor to avoid</h4>
            <input id="qAvoid" type="text" maxlength="300" placeholder="e.g. infinite lifegain, stax">
            <h4>Pet cards to include</h4>
            <div class="cardpick" data-field="pets"><input type="text" list="cardNames" placeholder="Card name, then Enter"><div class="picked"></div></div>
            <h4>Cards to never play</h4>
            <div class="cardpick" data-field="never"><input type="text" list="cardNames" placeholder="Card name, then Enter"><div class="picked"></div></div>
            <datalist id="cardNames"></datalist>
            <p class="hint" id="craftInUse"></p>
          </details>
```

Remove `hidden` from the `data-tab="memory"` button in the drawer.

- [ ] **Step 2: CSS**

Append (before the media query):

```css
.quiz { margin-top: 28px; border: 1px solid var(--line); border-radius: var(--radius); padding: 12px 16px; background: var(--panel); }
.quiz summary { cursor: pointer; font-family: Cinzel, serif; color: var(--gold2); font-size: 16px; }
.quiz h4 { font-size: 13px; color: var(--text); margin: 16px 0 6px; font-weight: 600; }
.quiz input[type=text] { width: 100%; padding: 10px 12px; border-radius: 8px; border: 1px solid var(--line); background: var(--bg2); color: var(--text); font: inherit; }
.quiz .levels { grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); }
.picked { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }
.picked .chip button { background: none; border: none; color: var(--muted); padding: 0 0 0 4px; }
.whyask { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; padding: 6px 8px 10px 34px; font-size: 12px; }
.whyask small { color: var(--gold2); width: 100%; }
.whyask .chip { font-size: 12px; padding: 4px 10px; }
.whyask input { flex: 1 1 200px; padding: 6px 10px; border-radius: 8px; border: 1px solid var(--line); background: var(--bg2); color: var(--text); font: inherit; }
.mem { list-style: none; padding: 0; margin: 0; }
.mem li { display: flex; align-items: flex-start; gap: 8px; padding: 6px 0; border-bottom: 1px solid var(--line); font-size: 13px; }
.mem li span { flex: 1; }
.mem li small { display: block; color: var(--muted); font-size: 11px; }
.mem.plain li { border: none; padding: 2px 0; color: var(--muted); }
```

- [ ] **Step 3: JS: questionnaire**

In `web/app.js`:
- Delete the `SIGNALS` constant, the `signal`/`signalTheme` fields from `state`, the `#signals`/`#signalTheme`/
  `#designOpts` lines in `renderStep2`, and the `$("#signalTheme").oninput = ...` line.
- In `renderStep2`, keep `$("#modeHint")` text but change its cache sentence to:
  `" Rebuilding with the same settings comes from cache unless your memory or questionnaire changed."`
- Add the questionnaire code after `renderPrice()`'s definition:

```js
// ------------------------------------------------------------------ questionnaire (this deck only)
const DRAWS = [["", "Nothing in particular"], ["ability", "Its ability"], ["art", "Its art or vibe"], ["lore", "Its character or lore"]];
const STYLES = [["", "No preference"], ["wide", "Go wide"], ["big", "Big threats"], ["grind", "Grind for value"], ["combo", "Combo-ish"]];
const INTERACTION = [["removal", "Removal"], ["counters", "Counterspells"], ["wipes", "Board wipes"], ["politics", "Politics"]];
const emptyBrief = () => ({ draws: "", style: "", interaction: [], want: "", avoid: "", pets: [], never: [] });
state.brief = emptyBrief();

function renderQuiz() {
  const b = state.brief;
  const one = (el, opts, key) => {
    $(el).innerHTML = opts.map(([id, name]) => `<button type="button" class="level ${b[key] === id ? "sel" : ""}" data-id="${id}"><b>${esc(name)}</b></button>`).join("");
    $(el).querySelectorAll(".level").forEach((x) => (x.onclick = () => { b[key] = x.dataset.id; renderQuiz(); }));
  };
  one("#qDraws", DRAWS, "draws");
  one("#qStyle", STYLES, "style");
  $("#qInteraction").innerHTML = INTERACTION.map(([id, name]) => `<button type="button" class="level ${b.interaction.includes(id) ? "sel" : ""}" data-id="${id}"><b>${esc(name)}</b></button>`).join("");
  $("#qInteraction").querySelectorAll(".level").forEach((x) => (x.onclick = () => {
    const id = x.dataset.id;
    b.interaction = b.interaction.includes(id) ? b.interaction.filter((v) => v !== id) : [...b.interaction, id];
    renderQuiz();
  }));
  $("#qWant").value = b.want;
  $("#qAvoid").value = b.avoid;
  document.querySelectorAll(".cardpick").forEach((box) => {
    const field = box.dataset.field;
    box.querySelector(".picked").innerHTML = b[field].map((n, i) => `<span class="chip">${esc(n)}<button type="button" data-i="${i}" aria-label="Remove ${esc(n)}">×</button></span>`).join("");
    box.querySelectorAll(".picked button").forEach((x) => (x.onclick = () => { b[field].splice(+x.dataset.i, 1); renderQuiz(); }));
  });
}
$("#qWant").oninput = (e) => (state.brief.want = e.target.value);
$("#qAvoid").oninput = (e) => (state.brief.avoid = e.target.value);
document.querySelectorAll(".cardpick input").forEach((input) => {
  const field = input.closest(".cardpick").dataset.field;
  input.addEventListener("input", async () => {
    const q = input.value.trim();
    if (q.length < 3) return;
    try {
      const r = await api("/api/cards?q=" + encodeURIComponent(q));
      $("#cardNames").innerHTML = r.names.map((n) => `<option value="${esc(n)}">`).join("");
    } catch { /* suggestions are optional */ }
  });
  input.addEventListener("keydown", (e) => {
    if (e.key !== "Enter") return;
    e.preventDefault();
    const n = input.value.trim();
    if (n && !state.brief[field].includes(n)) state.brief[field].push(n);
    input.value = "";
    renderQuiz();
  });
});
```

- At the end of `renderStep2` add:

```js
  renderQuiz();
  api("/api/memory").then((m) => {
    $("#craftInUse").textContent = m.craft.length
      ? `Craft memory in use: ${m.craft.length} lesson${m.craft.length === 1 ? "" : "s"} from all your decks (☰ My decks → What I've learned).`
      : "No craft lessons yet: a reason you give in decks for two different commanders becomes one.";
  }).catch(() => {});
```

- In `analyze()`, after `state.theme = ...`: `state.brief = emptyBrief();`
- In `restoreSettings(b)` (Task 5) add: `state.brief = Object.assign(emptyBrief(), b.deck_brief || {});`
- In `build()` (precon), add to the request body: `deck_brief: state.brief, source: state.source || "original",`
  and right after the `await api(...)` line: `state.source = null;`
- In `buildDesign()`: delete the two `signal` lines at its top and send
  `{ mode: "design", commander: state.commander, partner: state.partner, bracket: state.bracket, max_price: state.maxPrice, signal: state.brief.draws || "none", deck_brief: state.brief, source: state.source || "original" }`,
  then `state.source = null;` after the `await`.

- [ ] **Step 4: JS: why-chips**

In `openSwap`, after a successful swap (`state.build = await api("/api/swap", ...)`), add
`state.whyFor = state.build.why || null;`. In `build()`, `buildDesign()` and `openRevision()` set
`state.whyFor = null;` next to `state.swapped = new Set();`.

Add near `voteButtons`:

```js
function whyAsk(e) {
  const w = state.whyFor;
  if (!w || w.add !== e.name) return "";
  return `<div class="whyask"><small>Why ${esc(w.cut)} → ${esc(w.add)}? It helps the next build.</small>
    ${w.chips.map((c) => `<button type="button" class="chip" data-chip="${esc(c.id)}">${esc(c.label)}</button>`).join("")}
    <button type="button" class="chip" data-chip="other">Something else…</button>
    <input type="text" class="whytext" placeholder="Say why, then Enter" maxlength="200" hidden>
    <button type="button" class="linkish skip" aria-label="Skip">✕</button></div>`;
}
```

In `renderStep3`'s row template, append `${whyAsk(e)}` right after each row's closing `</div>` (inside the
`rows.map(...)` template, so the chips sit under the row they belong to). After the existing
`$("#decklist").querySelectorAll(".vote")...` binding, add:

```js
  $("#decklist").querySelectorAll(".whyask").forEach((box) => {
    const send = async (body) => {
      const w = state.whyFor;
      state.whyFor = null;
      renderStep3();
      if (!body) return;
      try {
        const r = await api("/api/why", { build_id: state.build.build_id, cut: w.cut, add: w.add, ...body });
        toast(r.promoted.length ? `New craft lesson for all decks: ${r.promoted[0]}` : r.saved ? "Got it" : "Nothing saved");
      } catch (err) { toast(err.message, true); }
    };
    box.querySelectorAll("[data-chip]").forEach((b) => (b.onclick = (ev) => {
      ev.stopPropagation();
      if (b.dataset.chip === "other") { const t = box.querySelector(".whytext"); t.hidden = false; t.focus(); return; }
      send({ chip: b.dataset.chip });
    }));
    box.querySelector(".whytext").onkeydown = (ev) => { if (ev.key === "Enter" && ev.target.value.trim()) send({ text: ev.target.value.trim() }); };
    box.querySelector(".skip").onclick = (ev) => { ev.stopPropagation(); send(null); };
  });
```

- [ ] **Step 5: JS: What I've learned tab**

Add after `renderRevisions`:

```js
function renderMemory(m) {
  const craft = m.craft.length
    ? `<ul class="mem">${m.craft.map((l) => `<li><span>${esc(l.text)}<small>from ${esc(l.commanders.join(", "))}</small></span><button type="button" class="del" data-craft="${esc(l.key)}" title="Forget" aria-label="Forget this lesson">🗑</button></li>`).join("")}</ul>`
    : `<p class="hint">No craft lessons yet. When you give the same reason in decks for two different commanders, it becomes a lesson for every build.</p>`;
  const deck = !state.build ? `<p class="hint">Open a deck to see what it remembers.</p>` : `
    ${m.brief.length ? `<ul class="mem plain">${m.brief.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : `<p class="hint">No questionnaire answers for this deck.</p>`}
    ${m.deck.length ? `<ul class="mem">${m.deck.map((r) => `<li><span>${esc(r.text)}<small>${r.source === "comment" ? "from a comment" : `${esc(r.cut)} → ${esc(r.add)}`} · ${r.scope === "craft" ? "craft" : "this deck"}</small></span><button type="button" class="del" data-reason="${esc(r.id)}" title="Forget" aria-label="Forget">🗑</button></li>`).join("")}</ul>`
      : `<p class="hint">No reasons yet: swap a card and say why.</p>`}`;
  $("#drawerBody").innerHTML = `<h4>Craft memory · all decks</h4>${craft}<h4>This deck</h4>${deck}`;
  $("#drawerBody").querySelectorAll("[data-craft],[data-reason]").forEach((b) => (b.onclick = async () => {
    try {
      await api("/api/memory/delete", b.dataset.craft ? { craft_key: b.dataset.craft } : { reason_id: b.dataset.reason });
      openDrawer("memory");
    } catch (e) { toast(e.message, true); }
  }));
}
```

- [ ] **Step 6: Verify in the browser**

Reload the preview. Check:
1. Step 2 shows "Tell me what you like" for both modes; chips toggle; typing "black" in Pet cards suggests names;
   Enter adds a chip; × removes it. No Design-mode signal chips remain.
2. Build Anowon (Precon, Level 0, designer off) with a pet card (e.g. Thieves' Guild Enforcer) and a never-card →
   the pet is in the deck labelled "pet card"; the never-card isn't; an unknown pet name shows in "How this skeleton
   was set".
3. Swap a card → the why-chips appear under the new row; click "Stronger" → toast "Got it"; ☰ My decks → What I've
   learned lists it under This deck; 🗑 removes it.
4. No console errors. Mobile width: the questionnaire and chips wrap with no horizontal scroll.
Screenshot the questionnaire and a why-chip row. Delete the test revisions and memory entries you created through
the UI.

- [ ] **Step 7: Commit**

```bash
git add web/index.html web/app.js web/app.css
git commit -m "Add the questionnaire, why-chips after swaps, and the What I've learned tab

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

## Phase 3: comment revisions

### Task 12: `pcb/revise.py`: one cached call, validated swaps

**Files:**
- Create: `pcb/revise.py`
- Test: `tests/test_revise.py`

**Interfaces:**
- Consumes: `claude.call`, `claude.call_meta`, `designer._lookup`, `designer.why_not`, `designer._card_line`,
  `curate.role_floor`, `curate.revert_combos`, `curate.STAPLE`, `curate.DESIGN_KEYS`, `impact.stats`,
  `impact.notes`, `engine.read_engine`, `builder.find_combos`, `builder.BRACKET_RULES`, `builder.BRACKET_NAMES`,
  `roles.primary_role`.
- Produces: `revise.MAX_CHANGES = 8`, `revise.CACHE_DIR`, `revise.SYSTEM`, `revise.SCHEMA`,
  `revise.shortlist(state) -> [pool entries]`, `revise.build_prompt(cdb, model, state, comment, memory="",
  earlier=()) -> str`, `revise.apply(cdb, model, state, result) -> (deck, applied, rejected)`,
  `revise.revise(cdb, model, state, comment, memory="", earlier=(), client=None, cache_dir=None, check_combos=True)
  -> {"deck", "combos", "reply", "applied", "rejected", "learned", "call"}`.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_revise.py`:

```python
"""Comment revisions: the prompt, validation of Claude's swaps, caching."""
import json
import tempfile
import unittest
from unittest import mock

from pcb import builder, curate, designer, revise, roles
from tests import helpers


def reply(changes=(), learned=(), text="Swapped two cards."):
    return {"reply": text, "changes": list(changes), "learned": list(learned)}


class Fixture(unittest.TestCase):
    def setUp(self):
        self.cdb, self.model = helpers.cdb(), helpers.model()
        self.st = helpers.precon_state()
        self.pool = {e["name"]: e for e in self.st["pool"]}
        used = {e["name"] for e in self.st["deck"]}
        self.theme = next(e for e in self.st["deck"] if e["slot"] == "synergy"
                          and self.pool.get(e["name"], {}).get("staple_rate", 0) < curate.STAPLE)["name"]
        self.unplayed = [e["name"] for e in self.st["pool"] if e["name"] not in used and e["primary"] == "synergy"
                         and designer.why_not(self.cdb, e["card"], self.st["info"], 2, 25.0, self.st["deck"]) is None]
        self.removal = next(e["name"] for e in self.st["deck"]
                            if e["slot"] == "removal" and roles.primary_role(self.cdb.roles(e["card"])) == "removal")


class Prompt(Fixture):
    def test_prompt_is_deterministic_and_complete(self):
        self.st["deck"][0]["pet"] = True
        a = revise.build_prompt(self.cdb, self.model, self.st, "fewer counterspells", "# Craft lessons\n- x",
                                ["more theft"])
        b = revise.build_prompt(self.cdb, self.model, self.st, "fewer counterspells", "# Craft lessons\n- x",
                                ["more theft"])
        self.assertEqual(a, b)
        self.assertIn("# The player's comment\nfewer counterspells", a)
        self.assertIn("# Earlier comments on this deck (oldest first)\n- more theft", a)
        self.assertIn("# Craft lessons\n- x", a)
        self.assertIn("[keep]", a)
        self.assertIn("Removal ", a)
        deck_names = {e["name"] for e in self.st["deck"]}
        self.assertFalse([e["name"] for e in revise.shortlist(self.st) if e["name"] in deck_names])
        self.assertLessEqual(len(revise.shortlist(self.st)), revise.SHORTLIST)


class Apply(Fixture):
    def test_legal_theme_swap_is_applied_with_impact(self):
        deck, applied, rejected = revise.apply(self.cdb, self.model, self.st, reply(
            [{"cut": self.theme, "add": self.unplayed[0], "why": "steals more"}]))
        self.assertEqual(rejected, [])
        self.assertEqual(applied[0]["add"], self.unplayed[0])
        row = next(e for e in deck if e["name"] == self.unplayed[0])
        self.assertEqual((row["tag"], row["replaced"], row["why"]), ("design", self.theme, "steals more"))
        self.assertIn("impact", row)
        self.assertEqual(row["_was"]["name"], self.theme)
        self.assertEqual(len(deck), len(self.st["deck"]))

    def test_rules_reject_bad_swaps(self):
        land = next(e["name"] for e in self.st["deck"] if e["slot"] == "land" and "Basic" not in e["card"]["type_line"])
        staple = next(e["name"] for e in self.st["deck"] if e["slot"] != "land"
                      and self.pool.get(e["name"], {}).get("staple_rate", 0) >= curate.STAPLE)
        self.st["deck"][[e["name"] for e in self.st["deck"]].index(self.theme)]["pet"] = True
        _, applied, rejected = revise.apply(self.cdb, self.model, self.st, reply([
            {"cut": self.theme, "add": self.unplayed[0], "why": ""},          # pet
            {"cut": land, "add": self.unplayed[0], "why": ""},                # land
            {"cut": staple, "add": self.unplayed[0], "why": ""},              # staple
            {"cut": self.removal, "add": self.unplayed[0], "why": ""},        # role floor
            {"cut": "Not In Deck", "add": self.unplayed[0], "why": ""},
            {"cut": self.removal, "add": "Lightning Bolt", "why": ""},        # off-color
        ]))
        self.assertEqual(applied, [])
        reasons = [r["reason"] for r in rejected]
        self.assertIn("pet card", reasons[0])
        self.assertIn("lands stay", reasons[1])
        self.assertIn("auto-include", reasons[2])
        self.assertIn("doesn't fill that role", reasons[3])
        self.assertIn("isn't in the deck", reasons[4])
        self.assertIn("color identity", reasons[5])

    def test_at_most_eight(self):
        cut_ok = designer.cuttable(self.cdb, self.st["deck"])
        cuts = [e["name"] for e in self.st["deck"] if e["name"] in cut_ok
                and self.pool.get(e["name"], {}).get("staple_rate", 0) < curate.STAPLE][:10]
        changes = [{"cut": c, "add": a, "why": ""} for c, a in zip(cuts, self.unplayed)]
        self.assertGreaterEqual(len(changes), 9)
        _, applied, rejected = revise.apply(self.cdb, self.model, self.st, reply(changes))
        self.assertEqual(len(applied), revise.MAX_CHANGES)
        self.assertIn("8-swap limit", rejected[-1]["reason"])


class Call(Fixture):
    def test_revise_end_to_end_and_cached(self):
        answer = reply([{"cut": self.theme, "add": self.unplayed[0], "why": "x"}],
                       [{"text": "Wants more theft", "scope": "deck"}] + [{"text": "t%d" % i, "scope": "deck"} for i in range(9)])
        client = helpers.FakeClient([helpers.block("text", json.dumps(answer))])
        with tempfile.TemporaryDirectory() as d, mock.patch.object(builder, "find_combos", return_value=[]):
            out = revise.revise(self.cdb, self.model, self.st, " more  theft ", client=client, cache_dir=d)
            again = revise.revise(self.cdb, self.model, self.st, "more theft", client=client, cache_dir=d)
        self.assertEqual(len(client.calls), 1)  # same deck + comment + memory: cache hit
        self.assertFalse(out["call"]["cached"])
        self.assertTrue(again["call"]["cached"])
        self.assertEqual(out["reply"], "Swapped two cards.")
        self.assertEqual(len(out["learned"]), 5)
        self.assertEqual([a["add"] for a in out["applied"]], [self.unplayed[0]])

    def test_banned_combo_add_is_reverted(self):
        answer = reply([{"cut": self.theme, "add": self.unplayed[0], "why": "x"}])
        combo = {"cards": [self.unplayed[0], "Anowon, the Ruin Thief"], "produces": ["Infinite mill"], "size": 2,
                 "infinite": True}
        client = helpers.FakeClient([helpers.block("text", json.dumps(answer))])
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(builder, "find_combos", side_effect=[[combo], []]):
            out = revise.revise(self.cdb, self.model, self.st, "theft", client=client, cache_dir=d)
        self.assertEqual(out["applied"], [])
        self.assertIn(self.theme, {e["name"] for e in out["deck"]})
        self.assertIn("2-card infinite", out["rejected"][0]["reason"])

    def test_empty_comment_is_refused(self):
        with self.assertRaises(ValueError):
            revise.revise(self.cdb, self.model, self.st, "   ")


if __name__ == "__main__":
    unittest.main()
```

If the Anowon Level 0 deck has fewer than 9 cuttable non-staple theme cards, use Rhys the Exiled's precon
(`helpers.precon_state("Rhys the Exiled")`) for that one test; the assertion that matters is the cap.

- [ ] **Step 2: Run to see them fail**

`.venv/bin/python -m unittest tests.test_revise -v` → ERROR, no module `revise`.

- [ ] **Step 3: Write `pcb/revise.py`**

```python
"""Revise a finished deck from the player's comment: one structured Claude call, at most 8 validated swaps.

The prompt is fully determined by the deck, the comment, the comments that led to this revision, and memory (deck
reasons + craft lessons). No randomness and no timestamps, so the same comment on the same revision is a cache hit
(claude.call caches by prompt hash). Code checks every swap (designer.why_not, curate.role_floor, pets, staples,
lands) and writes the impact notes; Claude never states a stat.
"""
import collections
import os

from . import builder, claude, curate, designer, engine, impact, net, roles

CACHE_DIR = os.path.join(net.CACHE, "revise")
MAX_CHANGES = 8
SHORTLIST = 60
PER_GROUP = 6
MAX_COMMENT = 1000
MAX_LEARNED = 5

SYSTEM = """You are the lead designer revising a finished Commander precon after the player's feedback. The deck \
already matches real WotC precons: its skeleton (lands, ramp, card draw, removal, board wipes, protection) and its \
numbers are the foundation. Answer the player's comment with the smallest set of swaps that does what they asked, \
and keep everything else the same.

Rules:
- At most 8 swaps. Fewer is better when fewer answers the comment. If the comment asks for something these rules \
forbid, say so in the reply and make no swap for it.
- Only cut cards listed in the deck. Never cut a card marked [keep], and never cut a land.
- A card in a skeleton role slot (ramp, draw, removal, wipe, protection, tutor) may only be replaced by a card that \
does the same role. Theme slots (synergy) may take any theme card.
- Every added card must be a real Magic card, spelled exactly as its English Oracle name, legal in Commander, inside \
the color identity, within the bracket rules and price cap, not already in the deck, and not a land or board wipe. \
Prefer the shortlist; your own ideas are allowed and are checked the same way.
- Keep the numbers in the precon range where you can. If a swap the player asked for pushes one out (less removal, \
a heavier curve), make it anyway and say so in its "why".
- Respect the player's notes for this deck and their craft lessons; they never override these rules.
- Don't create 2-card infinite combos at brackets 1-3.

Writing:
- reply: one short paragraph to the player: what you changed and why, and anything you didn't do.
- changes: each "why" is one or two sentences on what the new card does for this deck.
- learned: what the comment says about the player's preferences, as short statements ("Wants fewer counterspells in \
this deck", "Prefers cheap interaction"). Use scope "craft" only for lessons about building any good precon that \
name no mechanic, creature type, theme or card; everything else is "deck". Empty if the comment only asks for a \
change.
Plain, specific language. No hype."""

_STR = {"type": "string"}
SCHEMA = {
    "type": "object",
    "properties": {
        "reply": _STR,
        "changes": {"type": "array", "items": {"type": "object", "properties": {"cut": _STR, "add": _STR, "why": _STR},
                                               "required": ["cut", "add", "why"], "additionalProperties": False}},
        "learned": {"type": "array", "items": {"type": "object", "properties": {
            "text": _STR, "scope": {"type": "string", "enum": ["craft", "deck"]}},
            "required": ["text", "scope"], "additionalProperties": False}},
    },
    "required": ["reply", "changes", "learned"],
    "additionalProperties": False,
}


def _rank(e):
    return e["total"] if "total" in e else e.get("score", 0)


def shortlist(state):
    """Unplayed nonland pool cards: the best few per theme job (or per role), then the best overall. Stable order."""
    used = {d["name"] for d in state["deck"]}
    cands = sorted((e for e in state["pool"] if e["name"] not in used and e.get("primary") != "land"),
                   key=lambda e: (-_rank(e), e["name"]))
    groups = collections.defaultdict(list)
    for e in cands:
        for g in (e.get("jobs") or [e.get("primary") or "synergy"]):
            groups[g].append(e)
    picks = []
    for g in sorted(groups):
        picks += [e for e in groups[g][:PER_GROUP] if e not in picks]
    picks += [e for e in cands if e not in picks]
    return sorted(picks[:SHORTLIST], key=lambda e: (-_rank(e), e["name"]))


def _keep(state, by_pool, d):
    return d.get("pet") or by_pool.get(d["name"], {}).get("staple_rate", 0) >= curate.STAPLE


def build_prompt(cdb, model, state, comment, memory="", earlier=()):
    info, bracket, max_price = state["info"], state["bracket"], state.get("max_price")
    rules = builder.BRACKET_RULES[bracket]
    by_pool = {e["name"]: e for e in state["pool"]}
    lines = ["# Commander"]
    for c in (info["card"], info.get("partner")):
        if c:
            lines.append(designer._card_line(c))
    lines.append("Color identity: %s. Bracket %d (%s): Game Changers %s, tutors up to %s, 2-card infinite combos %s. "
                 "Price cap: %s per card." % (
                     info["color_identity"] or "colorless", bracket, builder.BRACKET_NAMES[bracket],
                     rules["max_gc"] if rules["max_gc"] < 99 else "any",
                     rules["max_tutors"] if rules["max_tutors"] < 99 else "any",
                     "allowed" if rules["two_card_combos"] else "banned",
                     "$%.0f" % max_price if max_price else "none"))
    s = (state.get("engine") or engine.read_engine(info)).get("summary") or {}
    lines.append("Engine (rules-based read): trigger %s; scales with %s; payoff %s." % (
        s.get("trigger") or "?", s.get("scaling") or "?", s.get("payoff") or "?"))
    lands = sum(d["qty"] for d in state["deck"] if d["slot"] == "land")
    lines.append("\n# Current deck (slot | role | tag | card). [keep] = pet card or WotC staple: don't cut")
    lines.append("%d lands (fixed)." % lands)
    for d in sorted((d for d in state["deck"] if d["slot"] != "land"),
                    key=lambda d: (d["slot"], d["card"].get("cmc") or 0, d["name"])):
        lines.append("%s | %s | %s | %s%s" % (d["slot"], roles.primary_role(cdb.roles(d["card"])), d.get("tag", "proven"),
                                              designer._card_line(d["card"]), " [keep]" if _keep(state, by_pool, d) else ""))
    st = impact.stats(cdb, model, info, state["skel"], state["deck"], bracket)
    lines.append("\n# The numbers vs real precons")
    lines += ["%s %s (precons %s–%s)" % (m, impact._num(r["value"]), impact._num(r["precon_range"][0]),
                                         impact._num(r["precon_range"][1])) for m, r in st["rows"].items()]
    lines.append("Curve (mana value: count, precon ≈ target): " + ", ".join(
        "%s: %d (≈%s)" % ("7+" if c["mv"] == 7 else c["mv"], c["count"], impact._num(c["target"])) for c in st["curve"]))
    lines.append("Game Changers %d (bracket allows %s); non-land tutors %d (allows %s)." % (
        st["game_changers"], rules["max_gc"] if rules["max_gc"] < 99 else "any", st["tutors"],
        rules["max_tutors"] if rules["max_tutors"] < 99 else "any"))
    if memory:
        lines.append("\n" + memory)
    if earlier:
        lines.append("\n# Earlier comments on this deck (oldest first)")
        lines += ["- " + c for c in earlier]
    lines.append("\n# Shortlist: legal unplayed cards from this deck's pool (card | role | score)")
    for e in shortlist(state):
        extra = " | %s" % e["reason"] if e.get("reason") else ""
        lines.append("%s | %s | %s%s" % (designer._card_line(e["card"]), e.get("primary") or "synergy",
                                         impact._num(round(_rank(e), 2)), extra))
    lines.append("\n# The player's comment\n" + comment)
    lines.append("\nRevise the deck: up to %d swaps that answer the comment, a reply, and what you learned." % MAX_CHANGES)
    return "\n".join(lines)


def apply(cdb, model, state, result):
    """Validate Claude's swaps against the deck. Returns (deck, applied, rejected)."""
    info, bracket, max_price = state["info"], state["bracket"], state.get("max_price")
    deck = [{k: v for k, v in d.items() if k != "_was"} for d in state["deck"]]  # only this revise's adds revert
    by_pool = {e["name"]: e for e in state["pool"]}
    applied, rejected = [], []
    for ch in result.get("changes") or []:
        if len(applied) >= MAX_CHANGES:
            rejected.append(dict(ch, reason="over the %d-swap limit" % MAX_CHANGES))
            continue
        cut = designer._lookup(cdb, ch.get("cut"))
        cut_name = cut["name"] if cut else (ch.get("cut") or "")
        i = next((k for k, d in enumerate(deck) if d["name"] == cut_name), None)
        if i is None:
            rejected.append(dict(ch, reason="%s isn't in the deck" % cut_name))
            continue
        old = deck[i]
        if old["slot"] == "land":
            rejected.append(dict(ch, reason="lands stay with the mana base"))
            continue
        if old.get("pet"):
            rejected.append(dict(ch, reason="%s is the player's pet card and stays" % old["name"]))
            continue
        if by_pool.get(old["name"], {}).get("staple_rate", 0) >= curate.STAPLE:
            rejected.append(dict(ch, reason="%s is a WotC auto-include and stays" % old["name"]))
            continue
        card = designer._lookup(cdb, ch.get("add"))
        reason = designer.why_not(cdb, card, info, bracket, max_price, deck[:i] + deck[i + 1:])
        reason = reason or curate.role_floor(cdb, old, card)
        if reason:
            rejected.append(dict(ch, reason=reason))
            continue
        before = impact.stats(cdb, model, info, state["skel"], deck, bracket)
        e = by_pool.get(card["name"]) or {}
        new = {"name": card["name"], "qty": 1, "slot": old["slot"], "card": card,
               "score": round(e.get("score", 0.0), 2), "why": ch.get("why") or "revised for your comment",
               "tag": "design", "replaced": old["name"], "designer": True, "_was": old}
        new.update({k: e[k] for k in curate.DESIGN_KEYS if k in e})
        deck[i] = new
        new["impact"] = impact.notes(before, impact.stats(cdb, model, info, state["skel"], deck, bracket), bracket)
        applied.append({"cut": old["name"], "add": card["name"], "why": new["why"], "impact": new["impact"]})
    return deck, applied, rejected


def revise(cdb, model, state, comment, memory="", earlier=(), client=None, cache_dir=None, check_combos=True):
    comment = " ".join((comment or "").split())[:MAX_COMMENT]
    if not comment:
        raise ValueError("Write a comment first: what would you change?")
    prompt = build_prompt(cdb, model, state, comment, memory, list(earlier))
    call = claude.call(SYSTEM, SCHEMA, prompt, cache_dir or CACHE_DIR, client,
                       refusal_hint="The deck is unchanged.", cutoff_hint="Try a shorter comment.")
    r = call["result"]
    deck, applied, rejected = apply(cdb, model, state, r)
    combos = state.get("combos") or []
    if check_combos and applied:
        if builder.BRACKET_RULES[state["bracket"]]["two_card_combos"]:
            combos = builder.find_combos(state["info"], deck) or combos
        else:
            deck, combos, reverted = curate.revert_combos(state["info"], deck, state["bracket"], combos)
            rejected += reverted
            gone = {x["add"] for x in reverted}
            applied = [a for a in applied if a["add"] not in gone]
    learned = [x for x in r.get("learned") or [] if (x.get("text") or "").strip()][:MAX_LEARNED]
    return {"deck": deck, "combos": combos, "reply": r.get("reply") or "", "applied": applied, "rejected": rejected,
            "learned": learned, "call": claude.call_meta(call)}
```

Check `designer._card_line` exists (it does: `designer.py:141`). `curate.revert_combos` calls `builder.find_combos`
once to find combos and once more after reverting; the test's `side_effect=[[combo], []]` matches that.

- [ ] **Step 4: Run tests**

`.venv/bin/python -m unittest tests.test_revise -v` → PASS. Gate → OK.

- [ ] **Step 5: Commit**

```bash
git add pcb/revise.py tests/test_revise.py
git commit -m "Add comment revisions: one cached Claude call, at most 8 swaps, every one checked by code

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 13: revise in the web API

**Files:**
- Modify: `app.py` (new `api_revise`, `build_payload`, `api_swap`, routes)
- Test: `tests/test_app_memory.py`

**Interfaces:**
- Consumes: `revise.revise` (Task 12), `PREFS.prompt_block`, `PREFS.add_learned`, `REVS.save_revision`,
  `commander_key`.
- Produces: `POST /api/revise {build_id, comment}` → `{"build_id", "pending": true}`, then `/api/progress` reports
  `revising` → `done` with the build payload. Payload adds `revise` (`{comment, reply, applied, rejected, cached,
  call}` or `None`) and `revising` (bool).

- [ ] **Step 1: Write the failing tests**

Add to `tests/test_app_memory.py` (add `import threading, time` at the top):

```python
def wait(build_id):
    for _ in range(200):
        p = app.api_progress(build_id)
        if p["stage"] in ("done", "error"):
            return p
        time.sleep(0.02)
    raise AssertionError("revise job never finished")


class Revise(AppCase):
    def fake(self, seen, gate=None):
        def run(cdb, model, state, comment, memory="", earlier=(), **kw):
            if gate:
                gate.wait(5)
            seen.append({"comment": comment, "memory": memory, "earlier": list(earlier)})
            deck = [dict(d) for d in state["deck"]]
            used = {d["name"] for d in deck}
            i = next(k for k, d in enumerate(deck) if d["slot"] == "synergy")
            new = next(e for e in state["pool"] if e["name"] not in used and e["primary"] == "synergy")
            old = deck[i]["name"]
            deck[i] = {"name": new["name"], "qty": 1, "slot": "synergy", "card": new["card"], "score": 1.0,
                       "why": "x", "tag": "design", "replaced": old}
            return {"deck": deck, "combos": [], "reply": "Done.", "learned": [{"text": "Wants theft", "scope": "deck"}],
                    "applied": [{"cut": old, "add": new["name"], "why": "x", "impact": []}], "rejected": [],
                    "call": {"cached": False, "usage": {}, "cost_usd": 0, "seconds": 1, "model": "m",
                             "billing": "subscription"}}
        return run

    def test_revise_saves_a_revision_and_learns(self):
        b, seen = self.build(), []
        with mock.patch.object(app.revise, "revise", self.fake(seen)):
            self.assertTrue(app.api_revise({"build_id": b["build_id"], "comment": "more theft"})["pending"])
            p = wait(b["build_id"])
            self.assertEqual(p["stage"], "done")
            out = p["build"]
            self.assertEqual((out["revision"]["source"], out["revision"]["comment"]), ("revised", "more theft"))
            self.assertEqual(out["revise"]["reply"], "Done.")
            self.assertFalse(out["revising"])
            self.assertEqual([r["text"] for r in app.api_memory(b["build_id"])["deck"]], ["Wants theft"])
            app.api_revise({"build_id": b["build_id"], "comment": "less lifegain"})
            wait(b["build_id"])
        self.assertEqual(seen[1]["earlier"], ["more theft"])  # the comment lineage travels with the revision
        self.assertNotIn("Wants theft", seen[1]["memory"])  # comment lessons stay out of the prompt

    def test_refuses_while_running_and_blocks_swaps(self):
        b, seen, gate = self.build(), [], threading.Event()
        with mock.patch.object(app.revise, "revise", self.fake(seen, gate)):
            app.api_revise({"build_id": b["build_id"], "comment": "more theft"})
            with self.assertRaises(ValueError):
                app.api_revise({"build_id": b["build_id"], "comment": "again"})
            card = self.synergy_card(b)
            with self.assertRaises(ValueError):
                app.api_swap({"build_id": b["build_id"], "old": card["name"], "new": "X", "tag": "proven"})
            gate.set()
            self.assertEqual(wait(b["build_id"])["stage"], "done")

    def test_empty_comment_and_claude_errors(self):
        b = self.build()
        with self.assertRaises(ValueError):
            app.api_revise({"build_id": b["build_id"], "comment": "  "})

        def boom(*a, **k):
            raise app.claude.ClaudeError("Your Claude plan's usage limit is reached.")
        with mock.patch.object(app.revise, "revise", boom):
            app.api_revise({"build_id": b["build_id"], "comment": "x"})
            p = wait(b["build_id"])
        self.assertEqual(p["stage"], "error")
        self.assertIn("usage limit", p["error"])
        self.assertFalse(app._state(b["build_id"]).get("revising"))
```

- [ ] **Step 2: Run to see them fail**

`.venv/bin/python -m unittest tests.test_app_memory -v` → `AttributeError: module 'app' has no attribute 'api_revise'`.

- [ ] **Step 3: Implement in `app.py`**

Imports: add `revise` to the `from pcb import ...` line.

`build_payload`: add `"revise": state.get("revise"), "revising": bool(state.get("revising")),`.

`api_swap`: change the guard to:

```python
    if state.get("designing") or state.get("revising"):
        raise ValueError("Claude is still working on this deck; swap once it's done.")
```

New endpoint after the memory endpoints:

```python
# ------------------------------------------------------------------------------------------ comment revisions
def api_revise(body):
    """Revise the deck from a comment in the background (one Claude call); the UI polls /api/progress."""
    build_id = body["build_id"]
    state = _state(build_id)
    comment = " ".join((body.get("comment") or "").split())
    if not comment:
        raise ValueError("Write a comment first: what would you change?")
    ok, why = designer.available()
    if not ok:
        raise ValueError("Revising needs Claude. " + why)
    with state["lock"]:
        if state.get("designing") or state.get("revising"):
            raise ValueError("Claude is still working on this deck; try again when it's done.")
        state["revising"] = True
    prog = {"stage": "revising", "message": "Revising the deck for your comment", "error": None}
    with BUILDS_LOCK:
        PROGRESS[build_id] = prog

    def work():
        try:
            memory = PREFS.prompt_block(build_id, state.get("deck_brief"))
            earlier = (state.get("revision") or {}).get("comments") or []
            out = revise.revise(CDB, MODEL, state, comment, memory, earlier)
            with state["lock"]:
                state["deck"], state["combos"] = out["deck"], out["combos"]
                state["revise"] = {"comment": comment, "reply": out["reply"], "applied": out["applied"],
                                   "rejected": out["rejected"], "cached": out["call"]["cached"], "call": out["call"]}
                PREFS.add_learned(CDB, commander_key(state), build_id, out["learned"])
                state["revision"] = REVS.save_revision(build_id, state, "revised", comment=comment)
                state["unsaved"] = False
                refresh_arts(state)
            prefetch_images(shown_images(state))
            state["revising"] = False
            prog.update(stage="done", message="Done")
        except (claude.ClaudeError, ValueError) as e:
            state["revising"] = False
            prog.update(stage="error", error=str(e))
        except Exception as e:  # keep the server alive; show the error in the UI
            traceback.print_exc()
            state["revising"] = False
            prog.update(stage="error", error="%s: %s" % (type(e).__name__, re.sub(r"\s+", " ", str(e))[:300]))

    threading.Thread(target=work, daemon=True).start()
    return {"build_id": build_id, "pending": True}
```

Route: add `"/api/revise": api_revise,` to `ROUTES_POST`. Also make `api_revisions_open` reset the flag: in its
`st.update(...)` add `revising=False`.

- [ ] **Step 4: Run tests**

`.venv/bin/python -m unittest tests.test_app_memory -v` → PASS. Gate → OK.

- [ ] **Step 5: Commit**

```bash
git add app.py tests/test_app_memory.py
git commit -m "Serve comment revisions as a background job that saves a revision and learns from the comment

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 14: UI: the comment box and Start over

**Files:**
- Modify: `web/index.html` (`#revise` after `#concept`)
- Modify: `web/app.js` (`renderRevise`, `runRevise`, `startOver`; Rebuild → Start over)
- Modify: `web/app.css`

**Interfaces:**
- Consumes: `/api/revise`, `/api/progress` via `pollDesign(buildId)`, payload `revise`/`revising`,
  `restoreSettings`, `impactLines`, `state.source` (Tasks 5, 11, 13).
- Produces (JS): `renderRevise()`, `runRevise()`, `startOver(comment)`, `state.revising`, `state.commentDraft`.

- [ ] **Step 1: HTML and CSS**

`web/index.html`: after `<div class="concept" id="concept" hidden></div>` add
`<div class="revise panel" id="revise" hidden></div>`.

`web/app.css` (before the media query):

```css
.revise { margin-bottom: 24px; }
.revise h3 { font-size: 16px; color: var(--gold2); margin-bottom: 4px; }
.revise textarea { width: 100%; padding: 10px 12px; border-radius: 8px; border: 1px solid var(--line); background: var(--bg2); color: var(--text); font: inherit; resize: vertical; }
.revise .actions { display: flex; gap: 8px; margin-top: 10px; flex-wrap: wrap; }
.revise.busy { display: flex; gap: 16px; align-items: center; color: var(--muted); }
.revise.busy .spinner { margin: 0; flex: none; }
.revise-out { margin-top: 14px; font-size: 13px; }
.revise-out ul { padding-left: 18px; }
.revise-out li { margin: 4px 0; }
.revise-out .rej { color: var(--warn); }
```

- [ ] **Step 2: JS**

Add `revising: false, commentDraft: "", source: null,` to the `state` literal. Add after `renderConcept`:

```js
// ------------------------------------------------------------------ comment revisions
function renderRevise() {
  const el = $("#revise"), b = state.build;
  clearInterval(renderRevise._t);
  el.hidden = false;
  el.className = "revise panel";
  if (!state.designer.available) {
    el.innerHTML = `<p class="hint">Revising from a comment needs Claude. ${esc(state.designer.reason || "")}</p>`;
    return;
  }
  if (state.revising) {
    el.classList.add("busy");
    const t0 = Date.now();
    const tick = () => {
      el.innerHTML = `<div class="spinner"></div><div><b>Revising for your comment</b> · ${Math.round((Date.now() - t0) / 1000)}s<br>
        Usually a minute or two. You can browse meanwhile; swaps unlock when it's done.</div>`;
    };
    tick();
    renderRevise._t = setInterval(tick, 1000);
    return;
  }
  const r = b.revise;
  el.innerHTML = `
    <h3>What would you change?</h3>
    <p class="hint">Claude makes up to 8 checked swaps and keeps the rest of the deck. The same comment on the same revision gives the same answer.</p>
    <textarea id="comment" rows="2" maxlength="1000" placeholder="e.g. fewer counterspells, more ways to steal their stuff">${esc(state.commentDraft)}</textarea>
    <div class="actions"><button class="primary" type="button" id="reviseBtn">Revise</button>
      <button class="ghost" type="button" id="startOver">Start over…</button></div>
    ${r ? `<div class="revise-out"><p class="eyebrow">Revised for “${esc(r.comment)}”${r.cached ? " · same as before, from cache" : ""}</p><p>${esc(r.reply)}</p>
      <ul>${r.applied.map((a) => `<li><b>${esc(a.add)}</b> instead of ${esc(a.cut)}: ${esc(a.why)}${impactLines(a.impact)}</li>`).join("") || "<li>No swaps.</li>"}</ul>
      ${r.rejected.length ? `<details><summary>${r.rejected.length} suggestion${r.rejected.length === 1 ? "" : "s"} rejected by the rules check</summary><ul>${r.rejected.map((x) => `<li class="rej">${esc(x.add || "")}${x.cut ? ` for ${esc(x.cut)}` : ""}: ${esc(x.reason)}</li>`).join("")}</ul></details>` : ""}</div>` : ""}`;
  $("#comment").oninput = (e) => (state.commentDraft = e.target.value);
  $("#reviseBtn").onclick = runRevise;
  $("#startOver").onclick = () => startOver($("#comment").value.trim());
}

async function runRevise() {
  const comment = ($("#comment").value || "").trim();
  if (!comment) return toast("Write what you'd change first", true);
  const buildId = state.build.build_id;
  state.revising = true;
  renderRevise();
  try {
    await api("/api/revise", { build_id: buildId, comment });
    const res = await pollDesign(buildId);
    if (state.build.build_id !== buildId) return;
    state.build = res;
    state.revising = false;
    state.commentDraft = "";
    state.whyFor = null;
    state.swapped = new Set(res.revise.applied.map((a) => a.add));
    renderStep3();
    const n = res.revise.applied.length;
    toast(`${n} swap${n === 1 ? "" : "s"}; saved as a revision${res.revise.cached ? " (same as before)" : ""}`);
  } catch (e) {
    state.revising = false;
    renderRevise();
    toast(e.message, true);
  }
}

function startOver(comment) {
  const b = state.build, design = b.mode === "design";
  const what = design ? "a full Design build: three Opus calls, about 8 minutes on your Claude plan"
    : "a fresh build" + (state.useDesigner && state.designer.available ? " plus the Claude designer pass" : "");
  if (!confirm(`Start over? This runs ${what}.${comment ? " Your comment is added to the questionnaire's “want”." : ""} The current deck stays in ☰ My decks.`)) return;
  restoreSettings(b);
  if (comment) state.brief.want = (state.brief.want ? state.brief.want + "; " : "") + comment;
  state.commentDraft = "";
  state.source = "started_over";
  build();
}
```

In `renderStep3`: change the Rebuild button label to `↻ Start over…` and its handler to
`$("#rebuild").onclick = () => startOver("");`. Call `renderRevise();` right after `renderConcept();`.
In `openSwap`, at the top: `if (state.revising) return toast("Claude is still revising this deck; swap once it's done.");`.
In `build()`, `buildDesign()` and `openRevision()`: set `state.revising = false;` next to `state.designing = ...`.

- [ ] **Step 3: Verify in the browser (no live Claude call)**

A real revise uses the user's Claude plan, so don't press Revise against the real backend without asking the user.
Verify the UI with the backend unavailable and with a canned answer instead:
1. Reload; build Anowon. The comment box shows under the concept area; "↻ Start over…" asks for confirmation and
   rebuilds with source "Started over" (check the drawer).
2. To see a finished revise without spending usage: in the browser console run
   `state.build.revise = { comment: "more theft", reply: "Swapped one theft card in.", applied: [{ add: "X", cut: "Y", why: "steals", impact: [{ text: "Removal 9 → 8, at the low end (precons 8–10)", level: "info" }] }], rejected: [{ add: "Z", cut: "Y", reason: "outside the color identity (R)" }], cached: true }; renderRevise();`
   and check the reply, the impact line, the folded rejection and "same as before".
3. `state.revising = true; renderRevise();` shows the spinner; clicking a card says swaps are locked.
4. No console errors; mobile width fine.
Screenshot the comment box with the canned result. Then ask the user whether to run one real revise end to end.

- [ ] **Step 4: Commit**

```bash
git add web/index.html web/app.js web/app.css
git commit -m "Add the comment box for revisions and a confirmed Start over in place of Rebuild

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 15: docs, full gate, review

**Files:**
- Modify: `CLAUDE.md` (new section), `README.md` (feature list / architecture: read it first and match its style)

- [ ] **Step 1: CLAUDE.md**

Add after the "Design mode" section:

```markdown
## Revisions and memory (built 2026-10-13, spec docs/superpowers/specs/2026-10-13-revisions-memory-design.md)
- `pcb/revisions.py`: `data/user/builds/<id>.json` (full state, written once) + `revisions/<id>.json` (deck entries,
  source original/revised/manual/started_over, comment lineage). Every build auto-saves its original; ☰ My decks opens,
  stars and deletes. Ids are 12 hex chars, checked before any file access.
- Memory, three layers: the fixed skeleton (never learned); deck memory = the Step 2 questionnaire (`pcb/deckbrief.py`:
  pets forced in, nevers out of the pool) + why-chip reasons for that build only; craft memory (`pcb/preferences.py`,
  `data/user/memory.json`) = craft reasons seen for 2+ commanders, linted to never name a card/type/mechanic.
  Card affinity in `taste.py` is per commander. `taste.summary()` no longer goes to Claude (it broke the cache on
  every swap); `PREFS.prompt_block()` does, and is empty with no memory, so prompts stay byte-identical.
- `pcb/impact.py`: code-only notes when a swap pushes a precon number out of range / to its edge / past a bracket rule;
  shown per alternative and on swapped rows.
- `pcb/revise.py`: a comment revises the current deck in one cached Opus call (≤8 swaps, validated like curation,
  lands/pets/staples stay). The prompt holds the comment lineage, not comment-derived lessons, so the same comment on
  the same revision is a cache hit. "Start over" is a confirmed full rebuild. Live revises use the plan: ask first.
```

- [ ] **Step 2: README**

Read `README.md`, then add a short "Revisions and memory" subsection in the same style as its existing feature
sections: the drawer, the questionnaire, why-chips, craft lessons, impact notes, comment revisions and what each
costs (code-only vs one Claude call).

- [ ] **Step 3: Full gate**

Run `.venv/bin/python -m unittest discover -s tests -t .` (or dispatch the `rogue-studio:gate-runner` agent) and
report the real count and result. Confirm `git status --short` shows only intended files and that `data/user/` was
not touched by tests (`ls -la data/user` before/after the gate).

- [ ] **Step 4: Commit and review**

```bash
git add CLAUDE.md README.md
git commit -m "Document revisions, the three memory layers, swap impact and comment revisions

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

Then dispatch the `rogue-studio:reviewer` agent on the unpushed commits. Fix real findings in new commits. Do not
push: report to the user and wait for their word.

---

## Self-review notes (resolved while writing)

- Spec coverage: revisions (Tasks 3-5), three memory layers (6-11), questionnaire (7, 9, 11), impact (1, 2, 5),
  revise + Start over (12-14), API table (4, 10, 13), testing list (all tasks + Task 9's byte check), docs (15).
- Consistency: `commander_key` (Task 4) is the same string `taste` already logs (`" + ".join(info["names"])`);
  `memory`/`craft`/`deck_brief` names match across identity, curate, designer, designmode and app; `revise.MAX_CHANGES`
  is 8 everywhere; impact notes are always `{"text", "level"}`.
- Disk use: each build writes a ~0.75 MB build file (the scored pool). Deleting a build's last revision removes it.
  Pruning old unstarred builds automatically is out of scope; flag it to the user if `data/user/builds` grows.
