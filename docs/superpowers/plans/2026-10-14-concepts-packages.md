# Hybrid Design, Graded Concepts, Packages, Closing Paths and One Protected Reopen: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Design mode serves the user's hybrid design philosophy (spec section 0). It does six things that are new or fixed:
- grades all three directions against the card pool before the expensive calls, each with a twist package so the deck isn't the predictable pile;
- freezes what must survive about the chosen direction;
- scores every card for mechanical, thematic and experiential contribution, and gives each a defensible purpose;
- builds from packages tied together by checkable relationships, with a credible way to win;
- repairs its finished deck at most once without quietly giving up the concept;
- is measured by a judge with five creative dimensions, experience among them.

Precon mode doesn't change.

**Architecture:**
- **Code checks** live in two new modules:
  - `pcb/packages.py`: relationships, connectivity, package status, closing paths, essentials and the `on_type` diagnostic;
  - `pcb/reopen.py`: triggers, one repair call, validation.
- **Call-1 shape:** `pcb/directions.py` reads the directions in both their old and new shapes, so no reader assumes direction C.
- **Grading:** `grounding.grade_directions` replaces `check_depth`, with one pool pass.
- **Scoring:** it moves to M/T/E/R and a purpose.
- **The purpose gate:** `curate.defensible`, `add_scores` and `role_floor(gate=True)` guard theme slots in assembly, curation, the reopen and comment revisions.
- **Judge v2:** a five-dimension rubric, the commander's art, a new frozen panel seed, a compare mode and a baseline check.

**Tech Stack:**
- Python 3 stdlib with `unittest`. Gate: `.venv/bin/python -m unittest discover -s tests -t .`.
- Vanilla JS in `web/app.js`.
- Claude through `pcb/claude.py`. Tests use fake clients only.

**Spec:** `docs/superpowers/specs/2026-10-14-concepts-packages-design.md`, revision 3. It holds:
- section 0, the governing hybrid design philosophy;
- sections A–G, as reviewed in rev 2;
- sections H–K, added in rev 3: the twist package, E and purpose, the purpose gate, cohesion over density, plus comment revisions that self-score (J).

Read the whole spec before starting any task. Rev 3 must be approved by the user before Step 0.

## Global Constraints

- **Precon mode is untouched.** Leave these files unchanged: `pcb/builder.py` (including `fill_deck`), `pcb/creative.py`, `pcb/designer.py` (its functions are only called), `WEIGHTS` in `builder.py`, `scripts/backtest.py`, `tests/test_regression.py`.
- **Allowed changes outside Design mode:**
  - `pcb/revise.py`, only as spec J says: comment revisions self-score their adds and are gated in Design mode only.
  - `app.py`, only for Design-only fields: the score chip data, the score keys `_swap` copies, and the self-scored count of a revise.
- **Never edit `pcb/flavor_eval.py` or `tests/test_flavor_eval.py`.** The audit session owns them; it merged its workstream into this plan and stays out of the files this plan changes.
- **Gate before every commit:** `.venv/bin/python -m unittest discover -s tests -t .` must pass. Run single modules with `.venv/bin/python -m unittest tests.test_<name> -v`. Always use `.venv/bin/python`, because the fake API client path imports `anthropic`. Don't pipe the gate through `tail`: the code's stdout prints flush after unittest's summary and hide it.
- **No live calls in tests.** Every test passes a fake client (`helpers.FakeClient` or `helpers.SequenceClient`) and a temp `cache_dir`, and mocks `builder.find_combos`. A Claude call site without `client` and `cache_dir` threaded through would make a live call on the user's plan.
- **Card names Claude writes are resolved offline** with `designer._lookup(cdb, name)`, never `cdb.find`, which falls back to Scryfall over the network.
- **The commander counts as a deck card** in every membership check (relationships, closing paths, the reopen's protections), even though it isn't a `deck` entry.
- **Every new `design_mode` field is JSON-native:** dict, list, str, int, float, bool or None. Never a set or a tuple. `app.Handler._send` uses plain `json.dumps`.
- **No proxy metric is a trigger or an acceptance input.** That covers density/coverage, the share outside EDHREC's top 60, world, keyword hits and `on_type`. They are descriptive only.
- **Numbers are hypotheses.** Use named constants:
  - `identity`: `MAX_JOBS` 8 per direction, `MAX_TOTAL_JOBS` 14, `MAX_QUERIES` 20, `MAX_ESSENTIALS` 4, `MAX_INTERACTIONS` 4;
  - `curate`: `MAX_LINKS` 3, the weights 0.35/0.30/0.20/0.15, `GATE_PENALTY` 10, and the gate's thresholds inside `defensible`;
  - `packages`: `WEAK_RELATIONSHIPS` 2, `WEAK_ISOLATED_SHARE` 1/3;
  - `reopen`: `ISOLATED_SHARE` 0.25, `MAX_CHANGES` 8.

  Tune them only on dev commanders (Ygra, Krenko, Kenrith, and the already-seen Kozilek and Chatterfang), never on the held-out panel.
- **Git:** work on `main`, one commit per task. Stage explicit paths only, never `git add -A` / `git add .`. End every commit message with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Don't push.
- **Live runs need the user's explicit OK in chat.** That covers any Design build, judge run or EDHREC fetch (Tasks 4, 14, 15, 16). Those tasks are for the main session, not subagents. Every approval message names the expected Opus calls and the likely failure modes.
- **Writing style:** comments and docstrings are plain and short, like the surrounding code. Strings shown to the user follow the voice of the existing limitations. Keep source lines under about 120 characters, as the files already do.

## Decisions this plan makes

These are binding for every task. Where one departs from the spec text, it says so.

1. **Thin optional jobs** in the chosen direction are lightened even when that direction is feasible: min becomes the depth and `chosen` becomes `"<letter>-light"`. This keeps F1's purpose and today's thin-job tests.
2. **A job with no safe query has no depth.** It is never thin, it is left out of `fill`, and it is listed as `ungraded`. A win path that names it counts as covered.
3. **Win path checkability.**
   - A direction's win path is *checkable* when `needs` names the commander or that direction's own jobs.
   - An uncheckable win path makes the direction infeasible.
   - A thin win-path job makes it infeasible too, as a conflict.
   - Only an uncheckable path gets the "names nothing code can check" conflict.
4. **Queries with no job** (pure flavor searches) survive the narrowing to the chosen direction.
5. **`essential` on a job** is derived in code from its package's flag in the chosen direction. A package is essential when Claude flags it, *or when one of the direction's essentials names it*.
6. **Old-shape jobs** (no `directions`) belong to all three directions. String packages become `{id, name, loop: "", essential: false, twist: false}`.
7. **Display names resolve to ids.** `win_path.needs` entries and job `package` values that use a display name resolve to the id. A job's package that none of its directions has becomes `""`.
8. **"Signature relationship" and protected cards.** A signature relationship is a verified relationship whose evidence is `quoted`, or that includes one of curation's signature picks. The reopen protects those cards plus the in-deck cards named by the creative brief's intended interactions.
9. **How essentials are code-checked** (spec E's trigger table):
   - A package essential: some deck card holds a job of its package.
   - An interaction essential with no package: one of the intended interactions' named cards (not the commander) is in the deck. This is a membership check, not proof the interaction works.
   - A tone essential, or one with nothing to check against: `expressed: None` ("not code-checked"). It is reported, never a trigger.
10. **"Role count" in the reopen means slot counts.** `curate.apply_changes` keeps the slot, so they can't move; tests pin it.
11. **The reopen runs only when curation ran.** The self-check isn't re-asked after the repair. A self-check failure therefore stays in `still_failing`, marked "(not re-asked after the repair)", unless the repair marks every self-check status `fixed`.
12. **The repair's `relationships` and `closing_paths` replace curation's only when given:** a non-empty list, or a primary path with non-empty `how`.
13. **Package edits:**
    - `drop` removes the package and its jobs from the brief; `merge` moves its jobs into another package.
    - A package that is essential or holds an essential can't be dropped or merged.
    - A job can't be moved out of such a package.
    - Essential and win-path jobs can't be retargeted.
14. **The held-out panel uses a new seed (`judge-v2 2026-10-14`) and is frozen at its first draw** in `data/judge/held-out-panel.json` (gitignored).
    - The first held-out run's 8 commanders are named in `docs/evals/`, so they are never drawn; a test pins this.
    - With `--baseline`, the after-run takes the panel from the baseline summary itself.
    - Even a `judge.py` run without `--yes` freezes the panel, so nobody runs it before Task 4.
15. **`creative_check` items become `{dimension, answer, ok}`** with the five judge dimensions. Old builds keep `{question, answer, ok}`, and the UI shows either.
16. **Current Krenko and Kenrith builds.** They need the baseline code, and spec step 5 counts them after the Ygra review. Task 4 offers them as a separate, optional item, flagged as running ahead of the Ygra gate. If the user declines, Task 15 builds them from a `git archive` export of BASELINE (not a worktree) at the same cost.
17. **Spec J's anti-gaming rule.** An add's scores come from the pool when the scorer rated the card, else from Claude's own claim on the change, marked `self_scored`.
    - Pool entries scored before rev 3 have no E and aren't gated.
    - In a Design build, a theme-slot add with no scores at all is refused.
    - Precon-mode comment revisions carry claims but are never gated, and self-scores aren't attached to their deck entries.
18. **Where the gate applies in assembly.** `fill_deck` is shared and has no score floor, so gate-failing scored cards get `score - GATE_PENALTY` in `design_pool`. They fill a theme slot only when too few pass, and are counted in a limitation (`curate.purpose_misses`). Job balancing and `upgrade_roles`' theme refill skip them.
19. **A package with no jobs is not code-checked** (`live: None`), like a tone essential. It is reported, and it can still be weak, but its liveness is never a trigger.
20. **`on_type` ignores Human,** as `creative._flavor` already does: almost every deck has Humans, and the diagnostic is about predictable type piles. Creature types are read from every face, Kindred spells count, and a Changeling shares every type.
21. **The twist in the reopen.** Spec H tells the reopen not to cut the twist, and makes an essential twist undroppable. A non-essential twist package can still be dropped or merged by a package edit, as spec E allows for optional packages. When that happens the build adds a limitation ("expect a more predictable list").

## Review Focus

These are the input classes most likely to bite a real user that the spec's own test list doesn't cover. Each has a test in the owning task.
1. **A live call-1 answer with sloppy new fields:** job display names in `win_path.needs`, packages by display name, duplicate or unknown letters, string packages, unknown parts, essentials pointing at unflagged packages. Cleaned by `identity.normalize`; tested in Task 5.
2. **An old saved Design build opened in the UI:** string packages, `chosen: "C-light"`, D scores and none of the new keys. It must open and render. Tested by Task 12's API test, a node render check and the browser check.
3. **Pet cards forced in after curation** cut cards that curation's relationships named. The checks must not crash, and dropped relationships become a limitation. Tested in Task 11.
4. **A repair or revise that tries to add an unscored, gate-failing, off-color or role-breaking card,** or to cut a land, staple, pet or signature card. It must be refused with a plain reason. Tested in Tasks 7b, 7c and 10.
5. **Compare-mode decklist files** with `(SET) num` suffixes, double-faced names, the commander's own line and comments. Parsed correctly; unknown names are refused by name. Tested in Task 2. EDHREC page shapes are tested in Task 3.

## File map

| File | Change | Responsibility |
|---|---|---|
| `pcb/curate.py` | modify | `ROLE_RX` (T1); `_identity_lines` (T5); scoring E/purpose/links, `SCORE_RUBRIC` (T7); the purpose gate (T7b); curation schema/prompt/`view` (T9); `apply_changes(max_changes=)` (T10) |
| `scripts/judge.py` | rewrite | judge v2 (T2) |
| `pcb/edhrec.py` | modify | `parse_average` (T3) |
| `scripts/edhrec_average.py` | create | EDHREC average deck to a decklist file (T3) |
| `precon.py` | modify | `--design --out` writes the list and a `.design.json` (T3); the density line (T9) |
| `pcb/directions.py` | create | old/new call-1 direction shapes; `creative_brief` (T5) |
| `pcb/identity.py` | rewrite | call-1 schema, prompt, `normalize`, `drop_unknown_cards` (T5) |
| `pcb/discover.py` | modify | the theme pipeline reads the chosen direction (T5) |
| `pcb/grounding.py` | modify | `grade_directions` replaces `check_depth` (T6); density stays descriptive (T9) |
| `pcb/revise.py` | modify | self-scored adds, Design-mode gate (T7c) |
| `app.py` | modify | score chip data, `_swap` keys (T7); self-scored count (T7c) |
| `pcb/packages.py` | create | relationships, connectivity, packages, closing paths, essentials, `on_type` (T8) |
| `pcb/reopen.py` | create | checks, repair call, validation, signature status (T10) |
| `pcb/designmode.py` | modify | wiring (T6, T7, T7b, T9, T11) |
| `web/app.js` | modify | score chip (T7); panels for grades, brief, cohesion, paths, reopen; reopen stage (T12) |
| `tests/helpers.py` | modify | new `FAKE_IDENTITY`, E scores, `fake_curation`, `FAKE_REOPEN`, `run_fake_design` options (T5, T7, T9, T10, T11) |
| `tests/test_*.py` | modify/create | per task |
| `CLAUDE.md` | modify | document the new design (T13) |

---

### Step 0: Approval and committing the plan (main session)

- [ ] **Step 0.1: Get the user's approval of spec rev 3 and this plan.**

STOP until the user approves both in chat.

- [ ] **Step 0.2: Commit them, staging explicit paths**

```bash
git add docs/superpowers/specs/2026-10-14-concepts-packages-design.md docs/superpowers/plans/2026-10-14-concepts-packages.md
git commit -m "Spec rev 3 and plan: hybrid design philosophy, graded concepts, packages, closing paths, one protected reopen

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

Expected: `git status --short` prints nothing afterwards.

---

### Task 1: `performs()` accepts the role staples its regexes missed (spec G)

**Files:**
- Modify: `pcb/curate.py`, the four `ROLE_RX` entries `ramp`, `draw`, `removal`, `protection`. `wipe` and `tutor` are unchanged.
- Test: `tests/test_curate.py`, class `Performs`.

**Interfaces:**
- Consumes: nothing new.
- Produces: no signature change. `curate.performs(cdb, card, role)` accepts more real role cards.

- [ ] **Step 1: Record the sweep before the change**

Run from the repo root:

```bash
PCB_NO_VENV=1 .venv/bin/python -c "
import collections
from tests import helpers
from pcb import curate
cdb = helpers.cdb()
rej, tagged = collections.Counter(), collections.Counter()
for c in cdb.by_id.values():
    if c['edhrec_rank'] is None or c['edhrec_rank'] >= 3000:
        continue
    for r in ('ramp', 'draw', 'removal', 'protection', 'wipe', 'tutor'):
        if r in cdb.roles(c):
            tagged[r] += 1
            rej[r] += not curate.performs(cdb, c, r)
print({r: (tagged[r], rej[r]) for r in tagged})
"
```

Expected rejected counts: ramp 270, draw 195, removal 103, protection 11, wipe 52, tutor 61. Keep the output for the commit message.

- [ ] **Step 2: Write the failing tests**

Add these two methods to `class Performs` in `tests/test_curate.py`. Keep `test_role_text_check` unchanged.

```python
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
```

- [ ] **Step 3: Run them to verify the new positives fail**

Run: `.venv/bin/python -m unittest tests.test_curate.Performs -v`
Expected: `test_staples_the_first_regexes_missed` FAILS on 9 subtests. The other two pass, both before and after the change.

- [ ] **Step 4: Widen the four regexes**

In `pcb/curate.py`, replace the `"ramp"`, `"draw"`, `"removal"` and `"protection"` entries of `ROLE_RX` with the entries below. Keep `"wipe"` and `"tutor"` exactly as they are, and keep the dict's order.

```python
    "ramp": re.compile(r"\badd \{|\badd (one|two|three|x|that much) mana|\badd mana|search your library for "
                       r"(a|an|up to \w+|\w+) (basic )?lands?|"
                       r"put (a|up to \w+|\w+) land cards? [^.]*onto the battlefield|"
                       r"search your library for [^.]*\b(land|forest|plains|island|swamp|mountain)s? cards?\b[^.]*"
                       r"onto the battlefield", re.I),
    "draw": re.compile(r"\bdraws? (a|an|one|two|three|four|five|x|that many|\w+) (additional )?cards?|"
                       r"\bdraws? cards? equal", re.I),
    "removal": re.compile(r"(destroy|exile)( up to \w+| any number of| two| three)? (other )?target|counter target|"
                          r"deals? [^.]* damage to (any target|target creature|target player or planeswalker|each creature)|"
                          r"(target|each) (player|opponent) sacrifices|fights? (target|another|up to)|"
                          r"return (target|up to \w+ target) (nonland )?(permanent|creature)s? to (its|their) owner|"
                          r"owner of target [^.]*shuffles it into (their|its owner's) library|"
                          r"\b(enchanted|target) (creature|permanent|artifact or creature)\b[^.]*\bloses all "
                          r"(other )?(card types and )?abilities", re.I),
```

and

```python
    "protection": re.compile(r"\b(gains?|ha(ve|s)) ((\w+( \w+)?|\"[^\"]*\"), )*(\w+( \w+)?,? and )?"
                             r"(hexproof|indestructible|shroud|protection|ward)|can't be (the )?"
                             r"target|phase out|regenerate", re.I),
```

Notes for the implementer:
- Keep "search **your** library": Path to Exile says "their".
- Never add "add an amount of": that phrase would make Mana Drain count as ramp.
- The `\"[^\"]*\"` inside the raw string is intentional. It matches abilities quoted in straight quotes.

- [ ] **Step 5: Run the role tests and everything that uses `performs`**

Run: `.venv/bin/python -m unittest tests.test_curate tests.test_revise -v`
Expected: all pass.

- [ ] **Step 6: Re-run the sweep from Step 1**

Expected rejected counts: ramp 256, draw 185, removal 94, protection 3, wipe 52, tutor 61. No card goes from accepted to rejected.

- [ ] **Step 7: Run the gate**

Run: `.venv/bin/python -m unittest discover -s tests -t .`
Expected: OK.

- [ ] **Step 8: Commit**

```bash
git add pcb/curate.py tests/test_curate.py
git commit -m "Accept role staples performs() missed: land-type fetches, extra draw, shuffle-away and ability-loss removal, keyword-list protection

Spec G. Design mode's upgrade_roles replaced Farseek, Chaos Warp and Windfall as
cards that 'don't do the job', and comment revisions in both modes couldn't swap them
into role slots. Rejected among tagged cards under EDHREC rank 3000: ramp 270->256,
draw 195->185, removal 103->94, protection 11->3; nothing goes from accepted to
rejected. Treasure-only ramp, Path to Exile and Mana Drain stay rejected on purpose.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: Judge v2: five creative dimensions with experience, the commander's art, a new frozen panel, compare mode, baseline check (spec F, H)

**Files:**
- Rewrite: `scripts/judge.py`
- Rewrite: `tests/test_judge.py`

**Interfaces:**
- Consumes:
  - `designmode._art(info, loader)`, which reads `info["card"]["image"]` and returns JPEG bytes or None;
  - `net.cached_image`;
  - `designer._lookup`;
  - `claude.call(system, schema, content, cache_dir, client=None)`.
- Produces (all in `scripts/judge.py`):
  - `DIMS`, `CREATIVE`, `PANEL_SEED = "judge-v2 2026-10-14"`
  - `blind_texts(texts, seed, sample=0) -> (body, key)`
  - `blind_pair(design_text, precon_text, seed, sample=0)`
  - `content_for(body, sample, art=None) -> list`
  - `judge_pair(texts, seed, samples=3, art=None, client=None, cache_dir=CACHE_DIR) -> (samples, cost)`
  - `average(samples, sides=("design", "precon"))`
  - `creative_win(a, b)`
  - `verdict(rows)`
  - `against_baseline(v, base) -> {function_drop, fewer_wins, ok}`
  - `frozen_panel(cdb, path=PANEL_FILE, seed=PANEL_SEED) -> (names, notes)`
  - `choose_panel(cdb, args, base=None) -> (label, names, notes)`
  - `read_decklist(cdb, path, commander_names) -> [{name, qty, card}]`
  - `compare(cdb, args)`
  - `_sha()`, which appends `+dirty` when `pcb/` or `web/` has uncommitted changes
  - the `--compare A B --commander NAME` and `--baseline FILE` options

- [ ] **Step 1: Write the failing tests**

Replace `tests/test_judge.py` with:

```python
"""scripts/judge.py: blinding, the rubric, the success bar, the frozen panel and compare mode. The paid calls go
through fake clients here."""
import argparse
import glob
import importlib.util
import json
import os
import tempfile
import unittest
from unittest import mock

from pcb import db

from tests import helpers

_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "judge.py")
_spec = importlib.util.spec_from_file_location("judge", _path)
judge = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(judge)


def scores(**kw):
    base = {d: 3 for d in judge.DIMS}
    base.update(kw)
    return base


class Judge(unittest.TestCase):
    def test_rubric_keeps_the_function_benchmark_and_judges_experience(self):
        self.assertIn("function (mana, curve, interaction, card flow: can it execute its plan and win)", judge.SYSTEM)
        self.assertIn("synergy (cards work with the commander and with each other)", judge.SYSTEM)
        self.assertIn("not the share of on-theme cards", judge.SYSTEM)
        self.assertEqual(judge.CREATIVE, ["identity", "expression", "experience", "cohesion", "distinctiveness"])
        self.assertEqual(judge.DIMS[:2], ["function", "synergy"])
        self.assertTrue(set(judge.CREATIVE) < set(judge.DIMS))

    def test_blind_pair_is_repeatable_and_shuffles(self):
        a = judge.blind_pair("DESIGN", "PRECON", "Ygra")
        self.assertEqual(a, judge.blind_pair("DESIGN", "PRECON", "Ygra"))
        orders = {judge.blind_pair("DESIGN", "PRECON", s)[1]["1"] for s in ("a", "b", "c", "d", "e", "f", "g", "h")}
        self.assertEqual(orders, {"design", "precon"})
        body, key = a
        self.assertIn("# Deck 1", body)
        self.assertEqual(set(key.values()), {"design", "precon"})

    def test_unblind_maps_back(self):
        key = {"1": "precon", "2": "design"}
        result = {"decks": [dict(scores(identity=5), deck="2", notes="n"), dict(scores(), deck="1", notes="m")]}
        out = judge.unblind(result, key)
        self.assertEqual(out["design"]["identity"], 5)
        self.assertEqual(out["precon"]["identity"], 3)

    def test_verdict(self):
        win = {"scores": {"design": scores(identity=4, experience=4), "precon": scores()}}
        lose = {"scores": {"design": scores(identity=2), "precon": scores()}}
        self.assertTrue(judge.verdict([win] * 6 + [lose] * 2)["pass"])
        self.assertFalse(judge.verdict([win] * 5 + [lose] * 3)["pass"])
        weak = {"scores": {"design": scores(identity=4, function=2), "precon": scores(function=3)}}
        v = judge.verdict([weak] * 8)
        self.assertEqual((v["creative_wins"], v["function_gap"], v["pass"]), (8, -1.0, False))

    def test_ties_are_not_wins(self):
        tie = {"scores": {"design": scores(), "precon": scores()}}
        self.assertEqual(judge.verdict([tie] * 8)["creative_wins"], 0)

    def test_one_much_worse_dimension_blocks_a_win(self):
        mixed = {"scores": {"design": scores(identity=5, expression=4, experience=4, cohesion=4, distinctiveness=2),
                            "precon": scores()}}
        self.assertEqual(judge.verdict([mixed])["creative_wins"], 0)

    def test_samples_swap_the_order_and_average(self):
        _, k0 = judge.blind_pair("D", "P", "X", sample=0)
        _, k1 = judge.blind_pair("D", "P", "X", sample=1)
        self.assertEqual(k0["1"], k1["2"])  # the order flips between samples
        means, spread = judge.average([{"design": scores(identity=5), "precon": scores()},
                                       {"design": scores(identity=3), "precon": scores()}])
        self.assertEqual(means["design"]["identity"], 4.0)
        self.assertEqual(spread["identity"], 1.0)  # spread of design-minus-precon across samples

    def test_judge_pair_sends_the_art_and_the_sample_number_and_flips_the_order(self):
        def reply(kw):
            return {"decks": [dict(scores(identity=5), deck="1", notes=""), dict(scores(), deck="2", notes="")]}
        client = helpers.SequenceClient([reply, reply])
        with tempfile.TemporaryDirectory() as d:
            samples, spent = judge.judge_pair({"a": "A LIST", "b": "B LIST"}, "seed", 2, b"jpeg", client, d)
        first = client.calls[0]["messages"][0]["content"]
        self.assertEqual(first[0]["type"], "image")
        self.assertIn("# Sample 1", first[1]["text"])
        self.assertIn("A LIST", first[1]["text"])
        self.assertIn("# Sample 2", client.calls[1]["messages"][0]["content"][1]["text"])
        winners = [next(k for k, v in s.items() if v["identity"] == 5) for s in samples]
        self.assertEqual(sorted(winners), ["a", "b"])  # deck "1" was a different side each time
        self.assertGreater(spent, 0)

    def test_without_art_the_judge_is_told_so(self):
        content = judge.content_for("BODY", 0, None)
        self.assertEqual([b["type"] for b in content], ["text"])
        self.assertIn("art isn't available", content[0]["text"])

    def test_held_out_panel_avoids_everything_used_in_development(self):
        panel, notes = judge.held_out_panel(helpers.cdb(), n=8)
        self.assertEqual(len(panel), 8)
        self.assertEqual(panel, judge.held_out_panel(helpers.cdb(), n=8)[0])  # repeatable
        text = judge.repo_text()
        precon = judge.precon_commanders(db.connect())
        for name in panel:
            self.assertNotIn(name.lower(), text, name)
            self.assertNotIn(name, precon, name)
            self.assertNotIn(name, judge.DEV_PANEL)
        self.assertGreater(notes["excluded"], 0)
        json.dumps(notes)  # recorded with the results

    def test_no_commander_from_an_earlier_summary_is_drawn(self):
        seen = set()
        for path in glob.glob(os.path.join(judge.EVAL_DIR, "judge-*.json")):
            with open(path) as f:
                seen |= {r["commander"] for r in json.load(f).get("rows") or []}
        self.assertTrue(seen)  # docs/evals holds the first held-out run
        panel, _ = judge.held_out_panel(helpers.cdb(), n=8)
        self.assertFalse(seen & set(panel))
        self.assertNotEqual(judge.PANEL_SEED, "held-out 2026-10-14")

    def test_the_panel_is_frozen_after_the_first_draw(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "panel.json")
            first, _ = judge.frozen_panel(helpers.cdb(), path)
            with mock.patch.object(judge, "held_out_panel", side_effect=AssertionError("drew again")):
                again, notes = judge.frozen_panel(helpers.cdb(), path)
        self.assertEqual(first, again)
        self.assertEqual(notes["frozen"], path)

    def test_a_baseline_run_fixes_the_panel(self):
        base = {"panel": "held-out", "rows": [{"commander": "A"}, {"commander": "B"}], "panel_notes": {"seed": "s"}}
        a = argparse.Namespace(only=None, panel="held-out", baseline="b.json")
        with mock.patch.object(judge, "frozen_panel", side_effect=AssertionError("drew")):
            label, names, notes = judge.choose_panel(helpers.cdb(), a, base)
        self.assertEqual((label, names, notes["baseline"]), ("held-out", ["A", "B"], "b.json"))
        with self.assertRaises(SystemExit):
            judge.choose_panel(helpers.cdb(), argparse.Namespace(only=["C"], panel="held-out", baseline="b.json"), base)

    def test_decklist_hides_reasons_and_scores(self):
        st = helpers.design_state()
        text = judge.decklist(st["info"], st["deck"])
        self.assertTrue(text.startswith("Commander: Anowon, the Ruin Thief"))
        self.assertNotIn("fake reason", text)
        self.assertNotIn("proven", text)

    def test_read_decklist_handles_set_codes_faces_comments_and_the_commander(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "deck.txt")
            with open(path, "w") as f:
                f.write("# EDHREC average, unvalidated\n1 Anowon, the Ruin Thief\n1 Sol Ring (FIC) 359\n\n"
                        "1 Adventurous Eater // Have a Bite\n12 Swamp\n")
            deck = judge.read_decklist(helpers.cdb(), path, ["Anowon, the Ruin Thief"])
            self.assertEqual([(e["qty"], e["name"]) for e in deck],
                             [(1, "Sol Ring"), (1, "Adventurous Eater // Have a Bite"), (12, "Swamp")])
            with open(path, "a") as f:
                f.write("1 Not A Real Card Name\n")
            with self.assertRaises(ValueError) as cm:
                judge.read_decklist(helpers.cdb(), path, [])
            self.assertIn("Not A Real Card Name", str(cm.exception))

    def test_against_baseline(self):
        base = {"function_gap": 0.0, "creative_wins": 7}
        self.assertTrue(judge.against_baseline({"function_gap": -0.25, "creative_wins": 6}, base)["ok"])
        self.assertFalse(judge.against_baseline({"function_gap": -0.3, "creative_wins": 7}, base)["ok"])
        self.assertFalse(judge.against_baseline({"function_gap": 0.0, "creative_wins": 5}, base)["ok"])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run them to verify they fail**

Run: `.venv/bin/python -m unittest tests.test_judge -v`
Expected: `FAILED (failures=3, errors=8)`: AttributeErrors for the new names (`judge_pair`, `content_for`, `frozen_panel` twice, `read_decklist`, `against_baseline`), `KeyError: 'identity'` in the unblind and average tests, and failures on the rubric, seed and verdict tests. A few tests already pass on the old file: blind_pair, decklist, held_out_panel and ties. `one_much_worse` passes only by accident, because the old file ignores the new dimension names. That's fine.

- [ ] **Step 3: Rewrite `scripts/judge.py`**

Replace the whole file with:

```python
#!/usr/bin/env python3
"""Blind panel judge for Design mode (docs/superpowers/specs/2026-10-14-concepts-packages-design.md, sections F, H).

For each panel commander: build a Design-mode deck and a Precon Level-2 deck with the Claude designer, strip every
explanation, and ask a separate Claude call to score both 1-5 on function and synergy (the functional benchmark) and
five creative dimensions: identity, expression, experience, cohesion, distinctiveness. The judge sees the commander's
art (one image, the same for both decks) and the two lists, nothing else.

Held out by default (audit P3, docs/audits/2026-10-14-design-audit.md): the panel is drawn at random from popular
commanders that appear nowhere in the repo's code, tests, fixtures or docs and lead no precon in the card DB, so the
system is never judged on commanders it was developed or tuned on. The first held-out run's commanders are named in
docs/evals, so they're never drawn again. The first draw is frozen in data/judge/held-out-panel.json (even a run
without --yes freezes it); delete the file to draw again. With --baseline the panel is that summary's commanders.
Each pair is judged --samples times with the deck order swapped between samples; scores are averaged and the spread
reported. A commander counts as a creative win only if Design is better on average across the five creative
dimensions AND no worse than half a point on any of them; ties are not wins. Summaries are committed under
docs/evals/.

--compare A B --commander NAME judges two decklist files ("1 Sol Ring" or "1 Sol Ring (FIC) 359" lines) on the same
rubric: current vs revised Design mode, or either vs EDHREC's average deck.

    .venv/bin/python scripts/judge.py --yes [--samples 3] [--panel held-out|dev] [--only "<commander>"] [--baseline F]
    .venv/bin/python scripts/judge.py --yes --compare A.txt B.txt --commander "<commander>" [--samples 3]

Known bias: the judge is the same model family as the designer. The user's own ratings break ties.
"""
import argparse
import base64
import json
import os
import random
import re
import statistics
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pcb import builder, claude, db, designer, designmode, net, roles  # noqa: E402

# The first two runs' panel. Every one of these was used during development (prompt examples, test fixtures,
# debugging, tuning decks), so it's kept only for comparison with those runs: --panel dev.
DEV_PANEL = ["Ygra, Eater of All", "Anowon, the Ruin Thief", "Krenko, Mob Boss", "Kenrith, the Returned King",
             "Gyome, Master Chef", "Tifa Lockhart", "Hashaton, Scarab's Fist", "The Wise Mothman"]
DIMS = ["function", "synergy", "identity", "expression", "experience", "cohesion", "distinctiveness"]
CREATIVE = ["identity", "expression", "experience", "cohesion", "distinctiveness"]
PANEL_SEED = "judge-v2 2026-10-14"  # the first held-out run used "held-out 2026-10-14"; its 8 are now seen
MAX_RANK = 2500  # popular enough to have real EDHREC data
EST_PER_COMMANDER = 1.8
OUT_DIR = os.path.join(net.DATA, "judge")
EVAL_DIR = os.path.join(net.ROOT, "docs", "evals")
CACHE_DIR = os.path.join(net.CACHE, "judge")
PANEL_FILE = os.path.join(OUT_DIR, "held-out-panel.json")
REPO_SOURCES = ("pcb", "tests", "docs", "scripts", "web", "README.md", "CLAUDE.md")
LINE_RX = re.compile(r"^\s*(\d+)\s+(.+?)(?:\s+\([A-Za-z0-9]+\)\s+\S+)?\s*$")

SYSTEM = """You judge two Commander decklists built for the same commander at the same power level (Bracket 2). \
You see the commander's art when it's available, and the two lists; nothing else. Score each deck 1-5 on: function \
(mana, curve, interaction, card flow: can it execute its plan and win), synergy (cards work with the commander and \
with each other), identity (the deck is clearly about THIS commander; its concept is clear and specific to it), \
expression (the cards mechanically express the commander's fantasy in how the deck plays, not only in names), \
experience (the play experience: meaningful decisions, memorable signature interactions, flexibility, satisfying \
games), cohesion (one plan and one theme across the whole deck; few cards that feel random), distinctiveness \
(meaningful choices a player wouldn't find alone that still do something, including fit with the art and atmosphere \
where relevant). Judge the whole deck, not the share of on-theme cards: a card off the theme belongs when it makes \
the deck play better. Be strict and use the whole scale."""

SCHEMA = {"type": "object", "properties": {"decks": {"type": "array", "items": {"type": "object", "properties": dict(
    {"deck": {"type": "string", "enum": ["1", "2"]}, "notes": {"type": "string"}},
    **{d: {"type": "integer"} for d in DIMS}), "required": ["deck"] + DIMS + ["notes"],
    "additionalProperties": False}}},
    "required": ["decks"], "additionalProperties": False}


def repo_text():
    """Lower-cased text of everything a developer wrote or read while building the system."""
    parts = []
    for src in REPO_SOURCES:
        path = os.path.join(net.ROOT, src)
        files = [path] if os.path.isfile(path) else [os.path.join(r, f) for r, _, fs in os.walk(path) for f in fs]
        for f in files:
            if f.endswith((".py", ".md", ".json", ".js", ".html", ".csv", ".txt")):
                with open(f, encoding="utf-8", errors="ignore") as fh:
                    parts.append(fh.read().lower())
    return "\n".join(parts)


def precon_commanders(con):
    names = set()
    for cmdrs, display in con.execute("SELECT commanders, display_commanders FROM precons"):
        for raw in (cmdrs, display):
            names |= set(json.loads(raw or "[]"))
    return names


def held_out_panel(cdb, n=8, seed=PANEL_SEED):
    """n commanders never used in development: not named anywhere in the repo, not leading any precon, not on the
    dev panel. Drawn at random (repeatable seed) with at most two per color count. Returns (names, notes)."""
    text, precon = repo_text(), precon_commanders(db.connect())
    pool = sorted(c["name"] for c in cdb.by_id.values()
                  if c["can_be_commander"] and c["legal_commander"] and (c["edhrec_rank"] or 99999) <= MAX_RANK)
    clean = [nm for nm in pool if nm not in precon and nm not in DEV_PANEL and nm.lower() not in text
             and nm.split(",")[0].lower() not in text]
    random.Random(seed).shuffle(clean)
    picks, per_count = [], {}
    for nm in clean:
        k = len(cdb.by_name[nm.lower()]["color_identity"] or "")
        if per_count.get(k, 0) < 2:
            picks.append(nm)
            per_count[k] = per_count.get(k, 0) + 1
        if len(picks) == n:
            break
    return picks, {"seed": seed, "max_edhrec_rank": MAX_RANK, "candidates": len(pool),
                   "excluded": len(pool) - len(clean), "sources": list(REPO_SOURCES)}


def frozen_panel(cdb, path=PANEL_FILE, seed=PANEL_SEED):
    """The held-out panel, drawn once and then reused, so the before and after runs judge the same commanders even
    after new docs name them (a fresh draw would exclude them). Delete the file to draw again."""
    try:
        with open(path) as f:
            saved = json.load(f)
        if saved.get("seed") == seed:
            return saved["panel"], dict(saved["notes"], frozen=path)
    except (OSError, ValueError, KeyError):
        pass
    panel, notes = held_out_panel(cdb, seed=seed)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump({"seed": seed, "panel": panel, "notes": notes}, f, indent=2)
    return panel, dict(notes, frozen=path)


def choose_panel(cdb, a, base=None):
    """(label, names, notes). With --baseline the panel is that summary's commanders: the after-run must judge the
    same commanders as the run it's checked against, even if the freeze file is gone."""
    if base:
        names = [r["commander"] for r in base["rows"]]
        if a.only and sorted(a.only) != sorted(names):
            raise SystemExit("--only doesn't match the baseline's commanders: " + ", ".join(names))
        return base.get("panel", "held-out"), names, dict(base.get("panel_notes") or {}, baseline=a.baseline)
    if a.only:
        return "custom", a.only, {}
    if a.panel == "dev":
        return "dev", DEV_PANEL, {}
    names, notes = frozen_panel(cdb)
    return "held-out", names, notes


def decklist(info, deck):
    """Plain list grouped by card type: no slots, tags, scores or reasons."""
    groups = {}
    for e in deck:
        tl = e["card"].get("type_line") or ""
        t = "Land" if "Basic" in tl or not tl else roles.primary_type(e["card"])
        groups.setdefault(t, []).append((e["name"], e["qty"]))
    lines = ["Commander: " + " + ".join(info["names"])]
    for t in sorted(groups):
        lines.append("\n%s (%d)" % (t, sum(q for _, q in groups[t])))
        lines += ["%d %s" % (q, n) for n, q in sorted(groups[t])]
    return "\n".join(lines)


def read_decklist(cdb, path, commander_names):
    """[{name, qty, card}] from a "1 Sol Ring" or "1 Sol Ring (FIC) 359" file. Comment (#) and blank lines are
    skipped and the commander's own lines dropped. Unknown names raise ValueError listing them."""
    skip = {n.lower() for n in commander_names}
    entries, unknown = [], []
    with open(path) as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            m = LINE_RX.match(line)
            card = designer._lookup(cdb, m.group(2)) if m else None
            if card is None:
                unknown.append(m.group(2) if m else line)
            elif card["name"].lower() not in skip:
                entries.append({"name": card["name"], "qty": int(m.group(1)), "card": card})
    if unknown:
        raise ValueError("%s: unknown card lines: %s" % (path, "; ".join(unknown[:10])))
    return entries


def blind_texts(texts, seed, sample=0):
    """(prompt body, {"1": side, "2": side}) for two named decklists. The order is random per seed and flips on odd
    samples."""
    order = sorted(texts)
    random.Random(seed).shuffle(order)
    if sample % 2:
        order.reverse()
    body = "\n\n".join("# Deck %d\n%s" % (i + 1, texts[k]) for i, k in enumerate(order))
    return body, {str(i + 1): k for i, k in enumerate(order)}


def blind_pair(design_text, precon_text, seed, sample=0):
    return blind_texts({"design": design_text, "precon": precon_text}, seed, sample)


def content_for(body, sample, art=None):
    """The judge's user content: the commander's art (if any), then the sample number and both lists. The sample
    number keeps samples 0 and 2 (same order, same body) apart in the cache."""
    note = "The image above is the commander's art." if art else "The commander's art isn't available."
    blocks = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                           "data": base64.b64encode(art).decode()}}] if art else []
    return blocks + [{"type": "text", "text": "# Sample %d\n%s\n\n%s" % (sample + 1, note, body)}]


def unblind(result, key):
    out = {}
    for d in result.get("decks") or []:
        if d.get("deck") in key:
            out[key[d["deck"]]] = dict({k: d[k] for k in DIMS}, notes=d.get("notes", ""))
    return out


def judge_pair(texts, seed, samples=3, art=None, client=None, cache_dir=CACHE_DIR):
    """Blind-judge two decklists `samples` times, the order flipping between samples. Returns (samples, cost)."""
    out, spent = [], 0.0
    for s in range(samples):
        body, key = blind_texts(texts, seed, s)
        call = claude.call(SYSTEM, SCHEMA, content_for(body, s, art), cache_dir, client)
        spent += 0.0 if call["cached"] else call["cost_usd"]
        out.append(unblind(call["result"], key))
    return out, spent


def average(samples, sides=("design", "precon")):
    """Mean score per side and dimension across samples, and the spread (population stdev) of first-minus-second
    side per dimension. Samples missing a side are skipped."""
    a, b = sides
    ok = [s for s in samples if a in s and b in s]
    means = {side: {d: round(statistics.mean(s[side][d] for s in ok), 2) for d in DIMS} for side in sides}
    spread = {d: round(statistics.pstdev([s[a][d] - s[b][d] for s in ok]), 2) if len(ok) > 1 else 0.0 for d in DIMS}
    return means, spread


def creative_win(a, b):
    diffs = [a[d] - b[d] for d in CREATIVE]
    return statistics.mean(diffs) > 0 and min(diffs) >= -0.5


def verdict(rows):
    """Pass = creative wins on >= 6/8 of the panel (ties aren't wins) and mean function no more than 0.5 below
    Precon's. rows[i]["scores"] holds each side's (mean) scores."""
    scored = [r for r in rows if "design" in r["scores"] and "precon" in r["scores"]]
    wins = sum(1 for r in scored if creative_win(r["scores"]["design"], r["scores"]["precon"]))
    need = -(-6 * len(scored) // 8)  # ceil(6/8 of the panel)

    def mean(k):
        return sum(r["scores"][k]["function"] for r in scored) / max(1, len(scored))
    gap = round(mean("design") - mean("precon"), 2) if scored else 0.0
    return {"commanders": len(scored), "creative_wins": wins, "needed": need, "function_gap": gap,
            "pass": bool(scored) and wins >= need and gap >= -0.5}


def against_baseline(v, base):
    """The spec's no-regression check against an earlier verdict on the same panel and rubric: the function gap may
    drop by at most 0.25 and the creative wins by at most 1."""
    drop = round(base["function_gap"] - v["function_gap"], 2)
    fewer = base["creative_wins"] - v["creative_wins"]
    return {"function_drop": drop, "fewer_wins": fewer, "ok": drop <= 0.25 and fewer <= 1}


def precon_deck(cdb, model, name):
    res = builder.build(cdb, model, name, bracket=2, max_price=25.0, creativity=2)
    out = designer.design(cdb, dict(res, max_price=25.0), "")
    return res["info"], out["deck"], 0.0 if out["cached"] else out["cost_usd"]


def _sha():
    """HEAD's short sha, plus "+dirty" when pcb/ or web/ has uncommitted changes. Read when a run starts."""
    sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                         cwd=net.ROOT).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--", "pcb", "web"], capture_output=True, text=True,
                           cwd=net.ROOT).stdout.strip()
    return sha + ("+dirty" if dirty else "")


def _ready():
    designer.load_env(os.path.join(net.ROOT, ".env"))
    ok, why = designer.available()
    if not ok:
        raise SystemExit(why)


def compare(cdb, a):
    """--compare A B --commander NAME: blind-judge two decklist files on the same rubric."""
    code = _sha()
    if not a.commander:
        raise SystemExit("--compare needs --commander")
    cmd = designer._lookup(cdb, a.commander)
    if cmd is None:
        raise SystemExit("Unknown commander: %s" % a.commander)
    info = {"names": [cmd["name"]], "card": cmd}
    try:
        decks = {side: read_decklist(cdb, path, info["names"]) for side, path in zip(("a", "b"), a.compare)}
    except (OSError, ValueError) as e:
        raise SystemExit(str(e))
    texts = {side: decklist(info, deck) for side, deck in decks.items()}
    for side, path in zip(("a", "b"), a.compare):
        print("Deck %s: %s (%d cards)" % (side, path, sum(e["qty"] for e in decks[side])))
    print("About %d Opus calls." % a.samples)
    if not a.yes:
        raise SystemExit("Re-run with --yes to run it.")
    _ready()
    samples, spent = judge_pair(texts, cmd["name"], a.samples, designmode._art(info, net.cached_image))
    means, spread = average(samples, ("a", "b"))
    result = {"commander": cmd["name"], "a": a.compare[0], "b": a.compare[1], "samples": a.samples,
              "scores": means, "spread": spread, "a_creative_win": creative_win(means["a"], means["b"]),
              "b_creative_win": creative_win(means["b"], means["a"]),
              "function_diff": round(means["a"]["function"] - means["b"]["function"], 2), "rows": samples,
              "code": code, "spent_usd": round(spent, 2)}
    for side in ("a", "b"):
        print("   %s       " % side + " ".join("%s %.2f" % (d, means[side][d]) for d in DIMS))
    print("   spread  " + " ".join("%s %.2f" % (d, spread[d]) for d in DIMS))
    print("Creative win: %s. Function a minus b: %+.2f." % (
        "a" if result["a_creative_win"] else "b" if result["b_creative_win"] else "neither", result["function_diff"]))
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, "compare-%s.json" % time.strftime("%Y%m%d-%H%M%S"))
    with open(path, "w") as f:
        json.dump(result, f, indent=2)
    print("Saved " + path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--yes", action="store_true", help="actually run it")
    ap.add_argument("--samples", type=int, default=3)
    ap.add_argument("--panel", choices=["held-out", "dev"], default="held-out")
    ap.add_argument("--max-usd", type=float, default=15.0, help="API backend only")
    ap.add_argument("--only", action="append", help="judge just this commander (repeatable)")
    ap.add_argument("--baseline", help="an earlier docs/evals summary to check for regressions against")
    ap.add_argument("--compare", nargs=2, metavar=("DECK_A", "DECK_B"), help="judge two decklist files instead")
    ap.add_argument("--commander", help="the commander both --compare decks are for")
    a = ap.parse_args()
    code = _sha()
    cdb, model = builder.CardDB(), builder.load_model()
    if a.compare:
        return compare(cdb, a)
    base = None
    if a.baseline:
        with open(a.baseline) as f:
            base = json.load(f)
        if base.get("rubric") != CREATIVE:
            raise SystemExit("%s isn't a judge v2 summary (another rubric), so it can't be a baseline." % a.baseline)
    label, panel, notes = choose_panel(cdb, a, base)
    print("Panel (%s): %s" % (label, ", ".join(panel)))
    if claude.backend() == "subscription":
        print("On your Claude plan: about %d to %d Opus calls (a Design reopen adds one; a cached Precon designer "
              "call saves one); counts toward its usage limits." % (len(panel) * (4 + a.samples),
                                                                    len(panel) * (5 + a.samples)))
    else:
        print("Estimated $%.0f (cap $%.0f)." % (EST_PER_COMMANDER * len(panel), a.max_usd))
    if not a.yes:
        raise SystemExit("Re-run with --yes to run it.")
    _ready()
    spent, rows = 0.0, []
    for name in panel:
        if claude.backend() != "subscription" and spent + EST_PER_COMMANDER > a.max_usd:
            print("Stopping: the next commander could pass the $%.0f cap." % a.max_usd)
            break
        print("== " + name)
        st = designmode.run(cdb, model, name, bracket=2, max_price=25.0, progress=lambda s, m: print("   " + m))
        spent += st["design_mode"]["report"]["cost_usd"]
        pinfo, pdeck, pcost = precon_deck(cdb, model, name)
        spent += pcost
        dtext, ptext = decklist(st["info"], st["deck"]), decklist(pinfo, pdeck)
        samples, cost = judge_pair({"design": dtext, "precon": ptext}, name, a.samples,
                                   designmode._art(st["info"], net.cached_image))
        spent += cost
        means, spread = average(samples)
        row = {"commander": name, "scores": means, "spread": spread, "samples": samples,
               "decklists": {"design": dtext, "precon": ptext}}
        rows.append(row)
        print("   design  " + " ".join("%s %.2f" % (d, means["design"][d]) for d in DIMS))
        print("   precon  " + " ".join("%s %.2f" % (d, means["precon"][d]) for d in DIMS))
        print("   spread  " + " ".join("%s %.2f" % (d, spread[d]) for d in DIMS))
    v = verdict(rows)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    summary = {"code": code, "panel": label, "panel_notes": notes, "samples": a.samples, "rubric": CREATIVE,
               "verdict": v, "rows": [{k: r[k] for k in ("commander", "scores", "spread")} for r in rows]}
    if base:
        summary["against_baseline"] = against_baseline(v, base["verdict"])
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, stamp + ".json"), "w") as f:
        json.dump(dict(summary, rows=rows, spent_usd=round(spent, 2)), f, indent=2)
    os.makedirs(EVAL_DIR, exist_ok=True)
    path = os.path.join(EVAL_DIR, "judge-%s.json" % stamp)
    with open(path, "w") as f:
        json.dump(summary, f, indent=2)
    print("\nCreative wins %d/%d (need %d), function gap %+.2f: %s. Summary: %s"
          % (v["creative_wins"], v["commanders"], v["needed"], v["function_gap"], "PASS" if v["pass"] else "FAIL",
             path))
    if base:
        b = summary["against_baseline"]
        print("Against the baseline: function gap dropped %+.2f, %d fewer creative wins: %s"
              % (b["function_drop"], b["fewer_wins"], "OK" if b["ok"] else "REGRESSION"))


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run the judge tests**

Run: `.venv/bin/python -m unittest tests.test_judge -v`
Expected: 16 tests pass.

Don't run `scripts/judge.py` itself here: even without `--yes` it freezes `data/judge/held-out-panel.json`. If a run happened by mistake, delete that file before Task 4.

- [ ] **Step 5: Run the gate**

Run: `.venv/bin/python -m unittest discover -s tests -t .`
Expected: OK.

- [ ] **Step 6: Commit**

```bash
git add scripts/judge.py tests/test_judge.py
git commit -m "Judge v2: five creative dimensions with experience, the commander's art, a new frozen panel, compare and baseline modes

Spec F and H. Function and synergy keep their anchor text, so the functional benchmark
is unchanged; flavor/surprise/coherence become identity, expression, experience,
cohesion, distinctiveness, with the same win rule, and the rubric says density isn't
the goal. A new seed draws a fresh held-out panel (the first run's 8 are named in
docs/evals and never drawn), frozen at first draw; --baseline takes the panel from
the baseline summary. The code sha is read when a run starts.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 3: Comparison inputs: `--design --out` and EDHREC's average deck as decklist files

**Files:**
- Modify: `precon.py` (`design_cli`)
- Modify: `pcb/edhrec.py` (`average_deck` → `parse_average`)
- Create: `scripts/edhrec_average.py`
- Test: `tests/test_cli.py` (create), `tests/test_edhrec.py` (create)

**Interfaces:**
- Consumes:
  - `builder.to_text(result)`, which writes the commander first as `"1 <name>"`;
  - `builder.validate`;
  - `edhrec.commander_slug`;
  - `edhrec._get`;
  - `designer._lookup`.
- Produces:
  - `edhrec.parse_average(page) -> {name: qty}`;
  - `edhrec.average_deck(slug, bracket=None) -> {name: qty} | None`;
  - `precon.py "<commander>" --design --out <file.txt>` writes `<file.txt>` and `<file>.design.json`, holding `{"design_mode", "comparison", "deck"}`, where `comparison` is the validate rows against precon medians;
  - `scripts/edhrec_average.py "<commander>" --bracket 2 --out <file.txt>`.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_edhrec.py`:

```python
"""edhrec.parse_average: the average-deck page shapes the parser accepts. Offline."""
import unittest

from pcb import edhrec


class ParseAverage(unittest.TestCase):
    def test_grouped_pairs(self):
        page = {"deck": {"cards": {"Creatures": [["Gilded Goose", 1]], "Lands": [["Forest", 12], ["Swamp", "11"]]}}}
        self.assertEqual(edhrec.parse_average(page), {"Gilded Goose": 1, "Forest": 12, "Swamp": 11})

    def test_a_list_of_lines(self):
        self.assertEqual(edhrec.parse_average({"deck": ["1 Sol Ring", "12 Forest", "not a line"]}),
                         {"Sol Ring": 1, "Forest": 12})

    def test_unknown_shapes_give_nothing(self):
        for page in ({}, {"deck": None}, {"deck": "1 Sol Ring"}, {"deck": {"cards": {"x": [["Bad", "many"]]}}}):
            with self.subTest(page=page):
                self.assertEqual(edhrec.parse_average(page), {})


if __name__ == "__main__":
    unittest.main()
```

Create `tests/test_cli.py`:

```python
"""precon.py's Design CLI: --out writes the decklist and the design record. Offline: designmode.run is faked."""
import argparse
import contextlib
import copy
import io
import json
import os
import tempfile
import types
import unittest
from unittest import mock

import precon
from pcb import designer, designmode, preferences
from tests import helpers


class DesignOut(unittest.TestCase):
    def test_out_writes_the_list_and_the_design_record(self):
        st = copy.deepcopy(helpers.design_state())
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "compare", "anowon.txt")
            a = argparse.Namespace(commander="Anowon, the Ruin Thief", partner=None, bracket=2, max_price=25.0,
                                   signal="none", out=out)
            with mock.patch.object(designmode, "run", lambda *x, **k: st), \
                    mock.patch.object(designer, "available", lambda: (True, None)), \
                    mock.patch.object(designer, "load_env", lambda path: None), \
                    mock.patch.object(preferences, "Memory", lambda: types.SimpleNamespace(craft_block=lambda: "")), \
                    contextlib.redirect_stdout(io.StringIO()):
                precon.design_cli(helpers.cdb(), helpers.model(), a)
            with open(out) as f:
                lines = f.read().splitlines()
            with open(os.path.join(d, "compare", "anowon.design.json")) as f:
                rec = json.load(f)
        self.assertEqual(lines[0], "1 Anowon, the Ruin Thief")
        self.assertEqual(sum(int(x.split(" ", 1)[0]) for x in lines), 100)
        self.assertEqual(rec["design_mode"]["concept"]["name"], "Library Heist")
        self.assertNotIn("card", rec["deck"][0])
        self.assertEqual([r["metric"] for r in rec["comparison"]][:2], ["Lands", "Creatures"])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run them to verify they fail**

Run: `.venv/bin/python -m unittest tests.test_edhrec tests.test_cli -v`
Expected:
- `test_edhrec` errors with `AttributeError: module 'pcb.edhrec' has no attribute 'parse_average'`.
- `test_cli` errors with `FileNotFoundError`, because `design_cli` ignores `--out` today.

- [ ] **Step 3: Add `parse_average` to `pcb/edhrec.py`**

Replace the whole `average_deck` function, the last function in the file, with the code below. `re` is already imported.

```python
def parse_average(page):
    """{name: qty} from an average-deck page. The first parser assumed deck.cards = {group: [[name, qty], ...]} and
    was never checked against a live page, so a list of "1 Card Name" strings is accepted too. Any other shape, or a
    quantity that isn't a number, gives nothing for that entry."""
    deck = (page or {}).get("deck")
    out = {}
    if isinstance(deck, dict):
        for group in (deck.get("cards") or {}).values():
            for item in group or []:
                if not isinstance(item, (list, tuple)) or len(item) < 2:
                    continue
                try:
                    out[str(item[0])] = out.get(str(item[0]), 0) + int(item[1])
                except (TypeError, ValueError):
                    continue
    elif isinstance(deck, list):
        for line in deck:
            m = re.match(r"^\s*(\d+)\s+(.+?)\s*$", str(line))
            if m:
                out[m.group(2)] = out.get(m.group(2), 0) + int(m.group(1))
    return out


def average_deck(slug, bracket=None):
    page, _ = _get("average-decks/%s%s" % (slug, "/" + BRACKET_SLUGS[bracket] if bracket else ""))
    return parse_average(page) if page else None
```

- [ ] **Step 4: Make `design_cli` honor `--out`**

`design_cli` reuses the name `a` for the audit dict further down (`a = rep.get("audit")`), so `--out` has to be read first. Make two edits in `precon.py`.

1. Directly after the first line of `design_cli`, `    from pcb import designer, designmode, preferences`, add:

```python
    out = a.out  # read now: `a` is rebound to the audit dict further down
```

2. Directly after the line `print("\n" + builder.to_text(result))` at the end of `design_cli`, add:

```python
    if out:  # a decklist for judge.py --compare, plus the design record the write-ups read
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out, "w") as f:
            f.write(builder.to_text(result) + "\n")
        side = os.path.splitext(out)[0] + ".design.json"
        with open(side, "w") as f:
            json.dump({"design_mode": dm,
                       "comparison": builder.validate(cdb, model, st["info"], st["skel"], st["deck"],
                                                      st["bracket"])["comparison"],
                       "deck": [{k: v for k, v in e.items() if k not in ("card", "_was")} for e in st["deck"]]},
                      f, indent=1)
        print("  Saved %s and %s" % (out, side))
```

Leave the existing `a = rep.get("audit")` lines unchanged.

- [ ] **Step 5: Create `scripts/edhrec_average.py`**

```python
#!/usr/bin/env python3
"""EDHREC's average deck for a commander, as a decklist file for judge.py --compare. One network fetch (cached 14
days). The list is EDHREC's and unvalidated: it can break bracket or price rules, and the file's header says so.

    .venv/bin/python scripts/edhrec_average.py "<commander>" [--bracket 2] --out data/judge/compare/<name>-edhrec.txt
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pcb import builder, designer, edhrec  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("commander")
    ap.add_argument("--bracket", type=int, default=2, choices=sorted(edhrec.BRACKET_SLUGS))
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cdb = builder.CardDB()
    cmd = designer._lookup(cdb, a.commander)
    if cmd is None:
        raise SystemExit("Unknown commander: %s" % a.commander)
    deck = edhrec.average_deck(edhrec.commander_slug(cmd["name"]), a.bracket)
    if not deck:
        raise SystemExit("EDHREC gave no average deck for %s at bracket %d (missing page or an unknown page shape)."
                         % (cmd["name"], a.bracket))
    lines, unknown, gcs, pricey = [], [], [], []
    for name, qty in sorted(deck.items()):
        card = designer._lookup(cdb, name)
        if card is None:
            unknown.append(name)
            continue
        if card["name"] == cmd["name"]:
            continue
        lines.append("%d %s" % (qty, card["name"]))
        if card.get("game_changer"):
            gcs.append(card["name"])
        if (card.get("price_usd") or 0) > 25:
            pricey.append(card["name"])
    head = ["# EDHREC average deck for %s, bracket %d (%s), fetched %s. Unvalidated."
            % (cmd["name"], a.bracket, edhrec.BRACKET_SLUGS[a.bracket], time.strftime("%Y-%m-%d")),
            "# %d cards besides the commander." % sum(int(x.split(" ", 1)[0]) for x in lines)]
    if gcs:
        head.append("# Game Changers (bracket 2 allows none): " + ", ".join(gcs))
    if pricey:
        head.append("# Over $25: " + ", ".join(pricey))
    if unknown:
        head.append("# Not in the card DB, left out: " + ", ".join(unknown))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w") as f:
        f.write("\n".join(head + ["1 " + cmd["name"]] + lines) + "\n")
    print("\n".join(head))
    print("Saved " + a.out)


if __name__ == "__main__":
    main()
```

The script makes a network fetch, so it isn't unit-tested. Task 4 runs it, with approval.

- [ ] **Step 6: Run the tests**

Run: `.venv/bin/python -m unittest tests.test_edhrec tests.test_cli -v && .venv/bin/python -m py_compile scripts/edhrec_average.py`
Expected: 4 tests pass and the script compiles.

- [ ] **Step 7: Run the gate**

Run: `.venv/bin/python -m unittest discover -s tests -t .`
Expected: OK.

- [ ] **Step 8: Commit**

```bash
git add precon.py pcb/edhrec.py scripts/edhrec_average.py tests/test_cli.py tests/test_edhrec.py
git commit -m "Write comparison inputs: --design --out saves the list and design record, EDHREC average deck to a file

The Ygra slice compares current Design mode, revised Design mode and EDHREC's average
deck through judge.py --compare, which reads decklist files. design_cli reads --out
before it reuses 'a' for the audit. The design record carries the validate rows
against precon medians. edhrec.average_deck had never run against a live page, so
parse_average accepts both plausible shapes and returns nothing for anything else.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---
### Task 4: Record the baseline and run it (main session, needs the user's OK)

This task is operational. A subagent must not run it. It ends with a **STOP** until the user approves the live runs.

- [ ] **Step 1: Confirm the candidate baseline**

Run:

```bash
git rev-parse HEAD && git log --oneline -5 && git status --short -- pcb web scripts tests precon.py app.py && ls data/judge/
```

Expected:
- HEAD is Task 3's commit.
- The `git status` part prints nothing, because no code is modified or untracked.
- `data/judge/` has no `held-out-panel.json`. If one is there from an accidental `judge.py` run, delete it now, since the draw must happen in this task.

Record the full sha as CANDIDATE.

- [ ] **Step 2: Ask the user for approval**

Send this in chat and wait for an explicit yes:

> Baseline candidate `<CANDIDATE short sha>`: Tasks 1–3 are done and the gate is green. Approve these live runs?
> 1. Held-out judge v2 (`scripts/judge.py --yes`): 8 commanders, 3 samples each. About 56 Opus calls: per commander, 3 for the Design build (the baseline code has no reopen), 1 for the Precon Level-2 designer and 3 judge samples. Fewer if any are cached. (The script prints 56 to 64: its upper bound counts a reopen, which the baseline code doesn't have.) About 1.5 hours. This also draws and freezes the new panel.
> 2. A current Design build of Ygra (`precon.py --design --out`): 3 Opus calls, about 8 minutes, or fewer if cached.
> 3. One EDHREC fetch of Ygra's bracket-2 average deck. No Claude calls.
> 4. Optional, and ahead of the Ygra review gate: current Design builds of Krenko, Mob Boss and Kenrith, the Returned King. That's 3 Opus calls each, about 16 minutes. They're the "current" side of the step-5 comparisons. Running them now is simplest because the code is still at the baseline. If you'd rather wait, Task 15 builds them later from an export of the baseline commit, at the same cost.
>
> What can go wrong:
> - Call 1 gets cut off. There's no deck, and a retry costs another 3 calls.
> - EDHREC's page shape is unknown. The script exits before any Claude call, and I commit a parser fix on its own first. That moves the baseline sha once, and I'll tell you the new sha.
> - Commander Spellbook is down. The combo check is skipped and noted.
> - Judge noise can be as large as the effect. It's reported with its spread.
> - The judge is the same model family as the designer.
>
> Nothing runs until you say so.

**STOP here until the user approves.** If they approve only some of the runs, do only those.

- [ ] **Step 3: The EDHREC fetch first (if approved)**

```bash
.venv/bin/python scripts/edhrec_average.py "Ygra, Eater of All" --bracket 2 --out data/judge/compare/ygra-edhrec.txt
```

Expected: the header lines print and the file exists. If the script exits with "unknown page shape":
1. Read the cached page with `.venv/bin/python -c "from pcb import edhrec; print(list((edhrec._get('average-decks/ygra-eater-of-all/core')[0] or {}).keys()))"`.
2. Extend `parse_average` to the real shape, with a fixture test of that shape in `tests/test_edhrec.py`.
3. Run the gate and commit that fix on its own.
4. Tell the user the new HEAD, then re-run the fetch.

- [ ] **Step 4: Record BASELINE**

Run `git rev-parse HEAD` and record it as BASELINE. Then:

```bash
git diff --quiet <BASELINE> -- pcb web scripts && echo clean
```

Expected: `clean`. Make no commits until every baseline run has finished.

- [ ] **Step 5: Run the approved builds, then the judge**

Before each command, run `git diff --quiet <BASELINE> -- pcb web && echo clean`. If it doesn't print `clean`, stop: the Design code has moved.

```bash
.venv/bin/python precon.py "Ygra, Eater of All" --design --out data/judge/compare/ygra-baseline.txt
```

If item 4 was approved:

```bash
.venv/bin/python precon.py "Krenko, Mob Boss" --design --out data/judge/compare/krenko-baseline.txt
```

```bash
.venv/bin/python precon.py "Kenrith, the Returned King" --design --out data/judge/compare/kenrith-baseline.txt
```

Then the judge, in the background:

```bash
.venv/bin/python scripts/judge.py --yes
```

Expected:
- Each build writes its `.txt` and `.design.json`.
- The judge prints the panel, the per-commander scores and the verdict line naming `docs/evals/judge-<stamp>.json`. Its summary's `"code"` equals the BASELINE short sha, without `+dirty`.
- `data/judge/held-out-panel.json` now exists.

- [ ] **Step 6: Write the baseline record and commit it**

Create `docs/evals/baseline-2026-10-14.md`, filling each value from the runs:
- the BASELINE sha and the `clean` checks;
- the judge summary file name and its verdict (creative wins, function gap, PASS/FAIL). Don't paste the panel names: the summary JSON already holds them.
- the panel file path;
- the Ygra files and the EDHREC header lines;
- whether the Krenko and Kenrith current builds were made (and their files), or deferred to Task 15;
- the Opus calls used: count the non-cached `report.calls` entries in each `.design.json`, plus the judge's calls;
- a note that the first held-out run (`docs/evals/judge-20261014-115431.json`: judge v1, a different panel) can't be compared with v2 numbers.

```bash
git add docs/evals/baseline-2026-10-14.md docs/evals/judge-<stamp>.json
git commit -m "Record the baseline: held-out judge v2 on <BASELINE short sha>, Ygra current build, EDHREC average

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 5: The call-1 shape: per-direction creative briefs, packages (with a twist), win paths, a ranking; readers follow the chosen direction (spec A, B, H; step 3a)

**Files:**
- Create: `pcb/directions.py`
- Rewrite: `pcb/identity.py`
- Modify:
  - `pcb/curate.py`: the import line and `_identity_lines`
  - `pcb/discover.py`: the import line and the top of `_theme_pipeline`
  - `tests/helpers.py`: `_direction`, a new `_pkg`, and `FAKE_IDENTITY`
- Test:
  - `tests/test_directions.py` (create)
  - `tests/test_identity.py`
  - `tests/test_curate.py`
  - `tests/test_discover.py`

**Interfaces:**
- Consumes: `designer._lookup`.
- Produces:
  - `directions.LETTERS = ("A", "B", "C")`
  - `directions.chosen_letter(dirs) -> str`
  - `directions.chosen(dirs) -> dict`
  - `directions.package_names(direction) -> [str]`
  - `directions.creative_brief(brief) -> {direction, summary, promise, metaphor, distinction, essentials, interactions, packages, win_path}`
  - `identity.normalize(result)`. It now returns:
    - `directions[A|B|C]`, each with `summary, promise, metaphor, distinction, packages[{id, name, loop, essential, twist}], essentials[{id, what, kind, package}], interactions[{how, cards}], win_path{how, needs}, checks`;
    - `directions.ranking` and a provisional `directions.chosen`;
    - `jobs[{id, name, description, min, max, directions, package, part, essential}]`.
  - `identity.drop_unknown_cards(cdb, brief) -> (brief, limitations)`
  - `identity.MAX_JOBS` (8 per direction), `MAX_TOTAL_JOBS` (14), `MAX_QUERIES` (20), `MAX_ESSENTIALS` (4), `MAX_INTERACTIONS` (4), `PARTS`, `ESSENTIAL_KINDS`

- [ ] **Step 1: Write `tests/test_directions.py`**

```python
"""pcb.directions: reading call 1's directions in the old shape (saved builds) and the new one. Offline."""
import unittest

from pcb import directions, identity
from tests import helpers


class Directions(unittest.TestCase):
    def test_old_and_new_shapes(self):
        old = {"A": {}, "B": {}, "C": {"summary": "s", "packages": ["Rogues", "theft"]}, "chosen": "C-light", "why": ""}
        self.assertEqual(directions.chosen_letter(old), "C")
        self.assertEqual(directions.package_names(directions.chosen(old)), ["Rogues", "theft"])
        new = {"A": {}, "B": {"packages": [{"id": "x", "name": "Thieves", "loop": "", "essential": True}]}, "C": {},
               "ranking": ["B", "C", "A"]}
        self.assertEqual(directions.chosen_letter(new), "B")
        self.assertEqual(directions.package_names(directions.chosen(new)), ["Thieves"])
        self.assertEqual(directions.chosen_letter(dict(new, chosen="A-light")), "A")
        self.assertEqual(directions.chosen_letter({}), "C")

    def test_creative_brief_is_the_chosen_directions(self):
        cb = directions.creative_brief(identity.normalize(helpers.FAKE_IDENTITY))
        self.assertEqual((cb["direction"], cb["summary"]), ("C", "Evasive Rogues that steal while they mill."))
        self.assertEqual([e["id"] for e in cb["essentials"]], ["heist", "mood"])
        self.assertEqual(cb["win_path"]["needs"], ["commander"])
        self.assertTrue(cb["promise"] and cb["metaphor"] and cb["distinction"])
        self.assertEqual([p["id"] for p in cb["packages"] if p["twist"]], ["mill"])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Update `tests/test_identity.py`**

1. Add `import collections` to the imports.
2. Replace `test_jobs_and_queries_are_cleaned` with:

```python
    def test_jobs_and_queries_are_cleaned(self):
        raw = copy.deepcopy(helpers.FAKE_IDENTITY)
        raw["jobs"] = ([{"id": "Food Makers!", "name": "Food makers", "description": "d", "min": 12, "max": 8},
                        {"id": "food_makers", "name": "dupe", "description": "d", "min": 1, "max": 2}]
                       + [{"id": "j%d" % i, "name": "J", "description": "d", "min": 1, "max": 99} for i in range(10)])
        raw["queries"] = [{"job": "Food Makers!", "pipeline": "flavor", "why": "w", "filter": {"name": "x"}}] * 24
        out = identity.normalize(raw)
        self.assertEqual(out["jobs"][0], {"id": "food_makers", "name": "Food makers", "description": "d",
                                          "min": 12, "max": 12, "directions": ["A", "B", "C"], "package": "",
                                          "part": "support", "essential": False})
        self.assertEqual(len(out["jobs"]), identity.MAX_JOBS)  # jobs without directions count for all three
        self.assertEqual(out["jobs"][1]["max"], 30)
        self.assertEqual(len(out["queries"]), identity.MAX_QUERIES)
        self.assertEqual(out["queries"][0]["job"], "food_makers")
```

3. Add these seven tests to `class Normalize`:

```python
    def test_directions_are_cleaned_and_ranked(self):
        raw = copy.deepcopy(helpers.FAKE_IDENTITY)
        raw["directions"]["ranking"] = ["B", "B", "Z"]
        raw["directions"]["C"]["packages"].append("Old string package")
        raw["directions"]["C"]["essentials"].append({"id": "x", "what": "w", "kind": "bogus", "package": "nope"})
        raw["jobs"][2]["name"] = "Payoffs for milling"  # a name whose slug is not the id
        raw["directions"]["C"]["win_path"]["needs"] = ["Payoffs for milling", "Commander", "mill_payoffs"]
        out = identity.normalize(raw)
        d = out["directions"]
        self.assertEqual(d["ranking"], ["B", "C", "A"])
        self.assertEqual(d["chosen"], "B")  # provisional until grading picks
        self.assertIn({"id": "old_string_package", "name": "Old string package", "loop": "", "essential": False,
                       "twist": False}, d["C"]["packages"])
        self.assertEqual(d["C"]["essentials"][-1], {"id": "x", "what": "w", "kind": "tone", "package": ""})
        self.assertEqual(d["C"]["win_path"]["needs"], ["mill_payoffs", "commander"])  # job names become ids, deduped
        self.assertEqual(raw["directions"]["ranking"], ["B", "B", "Z"])  # input untouched

    def test_jobs_carry_directions_package_part_and_essential(self):
        jobs = {j["id"]: j for j in identity.normalize(helpers.FAKE_IDENTITY)["jobs"]}
        self.assertEqual(jobs["evasion"]["directions"], ["A", "C"])
        self.assertTrue(jobs["rogue_bodies"]["essential"])  # its package is essential
        self.assertFalse(jobs["evasion"]["essential"])
        self.assertEqual(jobs["mill_payoffs"]["part"], "payoff")

    def test_a_package_an_essential_names_becomes_essential(self):
        raw = copy.deepcopy(helpers.FAKE_IDENTITY)
        raw["directions"]["C"]["essentials"].append({"id": "slip", "what": "unblockable thieves", "kind": "interaction",
                                                     "package": "evasion"})
        out = identity.normalize(raw)
        self.assertTrue(next(p for p in out["directions"]["C"]["packages"] if p["id"] == "evasion")["essential"])
        self.assertTrue({j["id"]: j for j in out["jobs"]}["evasion"]["essential"])

    def test_unknown_job_letters_parts_and_packages_are_dropped_and_names_resolve(self):
        raw = copy.deepcopy(helpers.FAKE_IDENTITY)
        raw["jobs"] += [{"id": "odd", "name": "Odd", "description": "d", "min": 1, "max": 2,
                         "directions": ["C", "Z"], "package": "no_such_package", "part": "finisher"},
                        {"id": "elsewhere", "name": "Elsewhere", "description": "d", "min": 1, "max": 2,
                         "directions": ["B"], "package": "evasion", "part": "payoff"},
                        {"id": "named", "name": "Named", "description": "d", "min": 1, "max": 2,
                         "directions": ["C"], "package": "theft", "part": "payoff"}]
        jobs = {j["id"]: j for j in identity.normalize(raw)["jobs"]}
        self.assertEqual((jobs["odd"]["directions"], jobs["odd"]["package"], jobs["odd"]["part"],
                          jobs["odd"]["essential"]), (["C"], "", "support", False))
        self.assertEqual(jobs["elsewhere"]["package"], "")  # evasion is a package of A and C, not of B
        self.assertEqual(jobs["named"]["package"], "mill")  # C's package named "theft" has the id "mill"

    def test_caps_per_direction_and_in_total(self):
        raw = copy.deepcopy(helpers.FAKE_IDENTITY)
        raw["jobs"] = [{"id": "c%d" % i, "name": "C", "description": "d", "min": 1, "max": 2, "directions": ["C"],
                        "package": "", "part": "support"} for i in range(10)]
        raw["jobs"] += [{"id": "a%d" % i, "name": "A", "description": "d", "min": 1, "max": 2, "directions": ["A"],
                         "package": "", "part": "support"} for i in range(10)]
        out = identity.normalize(raw)
        per = collections.Counter(x for j in out["jobs"] for x in j["directions"])
        self.assertEqual(per["C"], identity.MAX_JOBS)
        self.assertEqual(len(out["jobs"]), identity.MAX_TOTAL_JOBS)  # 8 C jobs, then A jobs up to 14

    def test_twist_packages_are_kept(self):
        d = identity.normalize(helpers.FAKE_IDENTITY)["directions"]
        self.assertEqual([p["id"] for p in d["C"]["packages"] if p["twist"]], ["mill"])
        self.assertIn("twist", identity.SCHEMA["properties"]["directions"]["properties"]["C"]["properties"]
                      ["packages"]["items"]["required"])

    def test_invented_interaction_cards_are_dropped(self):
        brief = identity.normalize(helpers.FAKE_IDENTITY)
        brief["directions"]["C"]["interactions"][0]["cards"].append("Grumbletooth the Imaginary")
        out, lims = identity.drop_unknown_cards(helpers.cdb(), brief)
        self.assertEqual(out["directions"]["C"]["interactions"][0]["cards"], ["Thieves' Guild Enforcer"])
        self.assertIn("Grumbletooth the Imaginary", lims[0])
        self.assertIn("Grumbletooth the Imaginary", brief["directions"]["C"]["interactions"][0]["cards"])
```

4. Leave `Interpret.test_call_shape_and_missing_art_limitation` as is. Its `chosen == "C"` holds because `FAKE_IDENTITY`'s ranking starts with C.

- [ ] **Step 3: Add the curate and discover tests**

In `tests/test_curate.py`, change the import to `from pcb import builder, curate, discover, identity` and add:

```python
class IdentityLines(unittest.TestCase):
    def test_identity_lines_follow_the_chosen_direction(self):
        brief = identity.normalize(helpers.FAKE_IDENTITY)
        brief["directions"]["chosen"] = "B-light"
        line = curate._identity_lines(brief)[2]
        self.assertIn("Chosen direction (B-light): A thieves' guild stealing from libraries.", line)
        self.assertIn("Packages: Rogues; theft.", line)
```

In `tests/test_discover.py`, add to the class that defines `test_theme_pages_feed_pipeline_c_and_respect_color`. It uses the same `self.info`, `self.flavor` and `self.base`:

```python
    def test_theme_pipeline_reads_the_chosen_direction(self):
        info = dict(self.info, themes=[{"slug": "rogues", "name": "Rogues", "decks": 100}])
        brief = copy.deepcopy(helpers.FAKE_IDENTITY)
        brief["directions"]["chosen"] = "B"
        brief["directions"]["B"]["summary"] = "Thieves stealing."
        brief["directions"]["B"]["packages"] = [{"id": "theft", "name": "Theft", "loop": "", "essential": False,
                                                 "twist": True}]
        brief["brief"]["secondary_themes"] = []
        out = discover.discover(helpers.cdb(), helpers.model(), info, brief, 2, 25.0, self.flavor,
                                base_pool=self.base, fetch_theme=lambda slug, t: {"cards": {}})
        self.assertTrue(any("No EDHREC theme matched" in x for x in out["limitations"]))
```

- [ ] **Step 4: Update the fixtures in `tests/helpers.py`**

Replace `_direction` and the `"directions"` and `"jobs"` entries of `FAKE_IDENTITY` as below. Leave `brief`, `concept` and `queries` as they are.

```python
def _direction(summary, packages, essentials=(), interactions=()):
    checks = {k: {"ok": True, "note": "fine"} for k in ("uses_abilities", "pool_support", "distinctive",
                                                        "gameplay_expression", "restrictions", "consistency")}
    return {"summary": summary, "promise": "A heist: " + summary.lower(), "metaphor": "robbing the library",
            "distinction": "Not the Rogue pile EDHREC's average builds: it steals from libraries.",
            "packages": [dict(p) for p in packages], "essentials": list(essentials),
            "interactions": list(interactions),
            "win_path": {"how": "Rogues connect until the library runs out.", "needs": ["commander"]},
            "checks": checks}


def _pkg(pid, name, essential=False, twist=False):
    return {"id": pid, "name": name, "loop": "%s feed the engine." % name, "essential": essential, "twist": twist}
```

```python
    "directions": {"A": _direction("Evasive Rogues and mill payoffs.",
                                   [_pkg("rogues", "Rogues", True), _pkg("evasion", "evasion"),
                                    _pkg("mill", "mill", twist=True)]),
                   "B": _direction("A thieves' guild stealing from libraries.",
                                   [_pkg("rogues", "Rogues", True), _pkg("mill", "theft", twist=True)]),
                   "C": _direction("Evasive Rogues that steal while they mill.",
                                   [_pkg("rogues", "Rogues", True), _pkg("evasion", "evasion"),
                                    _pkg("mill", "theft", twist=True)],
                                   essentials=[{"id": "heist", "what": "Rogues robbing the library", "kind": "package",
                                                "package": "rogues"},
                                               {"id": "mood", "what": "a vampire scholar's heist", "kind": "tone",
                                                "package": ""}],
                                   interactions=[{"how": "Rogues that enter make each opponent mill.",
                                                  "cards": ["Thieves' Guild Enforcer"]}]),
                   "ranking": ["C", "A", "B"], "why": "Keeps the engine, adds theft."},
    "jobs": [{"id": "rogue_bodies", "name": "Rogue bodies", "description": "Rogues to carry the trigger",
              "min": 10, "max": 16, "directions": ["A", "B", "C"], "package": "rogues", "part": "enabler"},
             {"id": "evasion", "name": "Evasion", "description": "ways to connect", "min": 4, "max": 8,
              "directions": ["A", "C"], "package": "evasion", "part": "enabler"},
             {"id": "mill_payoffs", "name": "Mill payoffs", "description": "cards that use milling", "min": 3,
              "max": 6, "directions": ["A", "B", "C"], "package": "mill", "part": "payoff"}],
```

Notes:
- `FAKE_IDENTITY` is raw call-1 output. It has no `chosen` (code writes it) and no per-job `essential` (code derives it).
- C's package names stay "Rogues", "evasion", "theft", so `test_theme_pages_feed_pipeline_c_and_respect_color` still matches the "Rogues" theme.

- [ ] **Step 5: Run the new tests to verify they fail**

Run: `.venv/bin/python -m unittest tests.test_directions tests.test_identity tests.test_curate.IdentityLines tests.test_discover -v`
Expected:
- `ImportError: cannot import name 'directions' from 'pcb'`;
- `AttributeError` for `identity.drop_unknown_cards`;
- failures in the new identity tests;
- a `TypeError` in `test_discover`'s setUpClass, because the old theme pipeline joins dict packages.

- [ ] **Step 6: Create `pcb/directions.py`**

```python
"""The shape of identity call 1's directions, old and new.

Builds saved before 2026-10-14 hold directions {A, B, C, chosen: "C" | "C-light", why} with packages as strings.
Newer ones also carry a ranking, a creative brief per direction and packages as {id, name, loop, essential, twist},
and chosen can be any letter with an optional "-light". Readers go through these helpers instead of assuming C.
"""
LETTERS = ("A", "B", "C")


def chosen_letter(directions):
    """The chosen direction's letter: from chosen ("B-light" -> "B"), else the top of the ranking, else C."""
    d = directions or {}
    c = (d.get("chosen") or "")[:1]
    if c in LETTERS:
        return c
    ranked = [x for x in d.get("ranking") or [] if x in LETTERS]
    return ranked[0] if ranked else "C"


def chosen(directions):
    """The chosen direction's dict, empty if it's missing."""
    return (directions or {}).get(chosen_letter(directions)) or {}


def package_names(direction):
    """Package names, whether packages are strings (old builds) or {id, name, ...} dicts."""
    return [p if isinstance(p, str) else (p.get("name") or p.get("id") or "")
            for p in (direction or {}).get("packages") or []]


def creative_brief(brief):
    """The chosen direction's promise, metaphor, distinction, essentials, intended interactions, packages and win
    path: frozen after grading as what the reopen and the report check against."""
    d = brief.get("directions") or {}
    c = chosen(d)
    return {"direction": d.get("chosen") or chosen_letter(d), "summary": c.get("summary") or "",
            "promise": c.get("promise") or "", "metaphor": c.get("metaphor") or "",
            "distinction": c.get("distinction") or "",
            "essentials": [dict(e) for e in c.get("essentials") or []],
            "interactions": [dict(i, cards=list(i.get("cards") or [])) for i in c.get("interactions") or []],
            "packages": [dict(p) for p in c.get("packages") or [] if isinstance(p, dict)],
            "win_path": {"how": (c.get("win_path") or {}).get("how") or "",
                         "needs": list((c.get("win_path") or {}).get("needs") or [])}}
```

- [ ] **Step 7: Rewrite `pcb/identity.py`**

Replace the whole file with the following. `parse_signal`, `player_text`, `build_content`, `_slug`, `_count` and `interpret` are copied unchanged.

```python
"""Step 1 of Design mode: read the commander as a designer would, before looking at any card.

One Claude call returns the Commander Identity Brief (mechanics, tone, lore, risks), three design directions (proven
engine / thematic / hybrid), each with its creative brief (promise, metaphor, distinction from the predictable deck,
packages including a twist package, essentials, intended interactions, win path), a ranking of the three, the theme
jobs the directions must staff, and card-pool queries that pcb.discover runs on the local database. Code grades the
directions against the pool and picks (grounding.grade_directions). Every tone/lore claim carries a label: card-data
(printed on the card or in data we gave), model-recall (Claude's memory, unverified) or interpretation.
"""
import base64
import copy
import os
import re

from . import builder, claude, deckbrief, designer, directions, engine, net

CACHE_DIR = os.path.join(net.CACHE, "design")
LABELS = ["card-data", "model-recall", "interpretation"]
PIPELINES = ["interaction", "alternative", "flavor"]
CHECK_KEYS = ["uses_abilities", "pool_support", "distinctive", "gameplay_expression", "restrictions", "consistency"]
PARTS = ["enabler", "payoff", "win", "support"]
ESSENTIAL_KINDS = ["package", "interaction", "tone"]
MAX_JOBS = 8  # per direction
MAX_TOTAL_JOBS = 14
MAX_QUERIES = 20
MAX_COUNT = 30
MAX_ESSENTIALS = 4
MAX_INTERACTIONS = 4

SIGNAL_TEXT = {
    "ability": "The player is drawn to its ability.",
    "art": "The player is drawn to its art and overall vibe.",
    "lore": "The player is drawn to its character and lore.",
    "theme": "The player wants this theme: %s",
    "none": "The player gave no preference: choose a balanced direction.",
}

SYSTEM = """You are the creative lead on a Commander deck. Before anyone looks for cards, you read the commander \
and decide what the deck is about. A scorer and a curator will work from your jobs and your queries. The goal is the \
best complete Commander experience: thematic expression, mechanical synergy and enjoyable play together, not the most \
flavor or the most efficiency.

Work in this order.
1. Brief. What the commander rewards and enables (mechanical thesis), the verbs a player repeats, what starts the \
engine (enablers), what rewards it (payoffs), how resources circulate, natural secondary themes, and risks \
(dependencies, rules traps, play patterns that undermine it). Then identity: tone (the first impression from name, art \
and presentation), lore, and one creative interpretation of how card choices could express this commander.
Label every tone, lore and interpretation claim: "card-data" = printed on the card or in the data given to you (rules \
text, type line, set, flavor text); "model-recall" = from your own memory of Magic's story (it may be wrong; say only \
what you're confident of); "interpretation" = your reading. When you see the commander's art, describe only what is \
visibly there and label readings of mood as interpretation. Not every commander needs a story theme; some identities \
are mainly mechanical.
2. Three directions. A: the proven, well-supported way to make the ability productive. B: a distinctive experience \
suggested by the abilities, look or character. C: the hybrid that keeps A's engine and adds a selected group of cards \
that carry B. For each direction write: summary; promise (the experience a player should have, one sentence); \
metaphor (the central gameplay metaphor); distinction (name the predictable deck for this commander, its own \
creature-type or keyword pile or EDHREC's average, and say what this direction does instead); packages (2-5 groups of \
cards that feed each other: id, name, loop = one sentence on how they feed each other, essential = true when the \
direction stops being itself without it, twist = true for a package that expresses the commander through its rules \
text, art or story with cards that neither share its creature types nor repeat its main keyword; every direction has \
at least one twist package); essentials (2-4 elements that must survive the build: id, what, kind package / \
interaction / tone, and the id of the package it lives in, or ""); interactions (2-4 intended signature \
interactions, described by how they work; name example cards only when you are sure they exist); win_path (how this \
direction wins, in one or two sentences, and needs: the ids of the jobs it depends on, exactly as you write them in \
step 3, or "commander" when the commander's own engine is the threat; there is no fixed finisher count). Answer the \
six checks for each. Then rank all three, best first: the most distinctive reading that still works. Code counts each \
direction's legal cards and takes the first feasible one in your ranking, so rank honestly; C is not a default.
3. Theme jobs: the jobs each direction's theme cards must do, each with a target count range; per direction 4-8 jobs \
that together want roughly 25-35 cards (a card can do two jobs). Write each job once and list every direction that \
uses it (directions), the id of its package exactly as in step 2, and its part: enabler (starts the engine), payoff \
(rewards it), win (closes the game), support (anything else). Name jobs by function ("Food makers", "sacrifice \
outlets", "payoffs for counters"), not by card names. Ramp, card draw, removal, board wipes and protection are handled \
separately: no jobs for them.
4. Card-pool queries: up to 20 searches a program runs on every legal card. filter fields are case-insensitive \
Python regexes: oracle (rules text), type (type line), name, flavor (flavor text), plus cmc_max. pipeline \
"interaction" = cards whose exact wording interacts unusually well with this commander's wording; "alternative" = \
cards that do a skeleton role (ramp, draw, removal, protection) while also serving the theme; "flavor" = cards that \
express the identity through name, type, flavor text or behaviour. Keep each regex under 200 characters and specific \
enough to match tens of cards, not thousands. Give every direction's jobs at least one query each, so code can count \
their pools.
5. Concept words that a program checks against every candidate's name, type line and flavor text: terms (objects, \
places, actions and tones that belong, as single words or short phrases the cards would print: "Food", "feast", \
"meadow"), types (creature types that belong; a shared type alone is never a link), characters (story characters tied \
to the commander), and excluded: entities, settings or tones this concept contradicts, each with why ("Phyrexian" in \
a deck set before Phyrexia arrives; a dragonlord in a deck about rebelling against her). Cards that mention an \
excluded term get flagged as baggage. Leave excluded empty if nothing clashes.

When the player says what draws them to this commander, shift emphasis: ability -> mechanical interactions and \
unusual readings of the text; art -> visual and tonal identity and mechanically expressive cards; lore -> story \
connections (labelled honestly); a theme -> a creative constraint that still keeps the commander's engine.

Plain, specific language. No hype."""

_S = {"type": "string"}
_STR_LIST = {"type": "array", "items": {"type": "string"}}
_CLAIM = {"type": "object", "properties": {"claim": {"type": "string"}, "label": {"type": "string", "enum": LABELS}},
          "required": ["claim", "label"], "additionalProperties": False}
_CHECK = {"type": "object", "properties": {"ok": {"type": "boolean"}, "note": {"type": "string"}},
          "required": ["ok", "note"], "additionalProperties": False}
_PACKAGE = {"type": "object", "properties": {"id": _S, "name": _S, "loop": _S, "essential": {"type": "boolean"},
                                             "twist": {"type": "boolean"}},
            "required": ["id", "name", "loop", "essential", "twist"], "additionalProperties": False}
_ESSENTIAL = {"type": "object", "properties": {"id": _S, "what": _S, "kind": {"type": "string", "enum": ESSENTIAL_KINDS},
                                               "package": _S},
              "required": ["id", "what", "kind", "package"], "additionalProperties": False}
_INTERACTION = {"type": "object", "properties": {"how": _S, "cards": _STR_LIST}, "required": ["how", "cards"],
                "additionalProperties": False}
_WIN_PATH = {"type": "object", "properties": {"how": _S, "needs": _STR_LIST}, "required": ["how", "needs"],
             "additionalProperties": False}
_DIRECTION_KEYS = ["summary", "promise", "metaphor", "distinction", "packages", "essentials", "interactions",
                   "win_path", "checks"]
_DIRECTION = {"type": "object", "properties": {
    "summary": _S, "promise": _S, "metaphor": _S, "distinction": _S,
    "packages": {"type": "array", "items": _PACKAGE}, "essentials": {"type": "array", "items": _ESSENTIAL},
    "interactions": {"type": "array", "items": _INTERACTION}, "win_path": _WIN_PATH,
    "checks": {"type": "object", "properties": {k: _CHECK for k in CHECK_KEYS}, "required": CHECK_KEYS,
               "additionalProperties": False}},
    "required": _DIRECTION_KEYS, "additionalProperties": False}
_TERM = {"type": "object", "properties": {"term": {"type": "string"}, "kind": {"type": "string",
          "enum": ["object", "character", "place", "action", "tone"]}}, "required": ["term", "kind"],
          "additionalProperties": False}
_EXCLUDED = {"type": "object", "properties": {"term": {"type": "string"}, "why": {"type": "string"}},
             "required": ["term", "why"], "additionalProperties": False}
CONCEPT_KEYS = ["terms", "types", "characters", "excluded"]
_BRIEF_KEYS = ["mechanical_thesis", "verbs", "enablers", "payoffs", "resource_loop", "secondary_themes", "tone", "lore",
               "interpretation", "risks"]
SCHEMA = {
    "type": "object",
    "properties": {
        "brief": {"type": "object", "properties": {
            "mechanical_thesis": {"type": "string"}, "verbs": _STR_LIST, "enablers": _STR_LIST, "payoffs": _STR_LIST,
            "resource_loop": {"type": "string"}, "secondary_themes": _STR_LIST,
            "tone": {"type": "array", "items": _CLAIM}, "lore": {"type": "array", "items": _CLAIM},
            "interpretation": _CLAIM, "risks": _STR_LIST},
            "required": _BRIEF_KEYS, "additionalProperties": False},
        "directions": {"type": "object", "properties": {
            "A": _DIRECTION, "B": _DIRECTION, "C": _DIRECTION,
            "ranking": {"type": "array", "items": {"type": "string", "enum": list(directions.LETTERS)}},
            "why": {"type": "string"}},
            "required": ["A", "B", "C", "ranking", "why"], "additionalProperties": False},
        "jobs": {"type": "array", "items": {"type": "object", "properties": {
            "id": {"type": "string"}, "name": {"type": "string"}, "description": {"type": "string"},
            "min": {"type": "integer"}, "max": {"type": "integer"},
            "directions": {"type": "array", "items": {"type": "string", "enum": list(directions.LETTERS)}},
            "package": {"type": "string"}, "part": {"type": "string", "enum": PARTS}},
            "required": ["id", "name", "description", "min", "max", "directions", "package", "part"],
            "additionalProperties": False}},
        "concept": {"type": "object", "properties": {
            "terms": {"type": "array", "items": _TERM}, "types": _STR_LIST, "characters": _STR_LIST,
            "excluded": {"type": "array", "items": _EXCLUDED}},
            "required": CONCEPT_KEYS, "additionalProperties": False},
        "queries": {"type": "array", "items": {"type": "object", "properties": {
            "job": {"type": "string"}, "pipeline": {"type": "string", "enum": PIPELINES}, "why": {"type": "string"},
            "filter": {"type": "object", "properties": {
                "oracle": {"type": "string"}, "type": {"type": "string"}, "name": {"type": "string"},
                "flavor": {"type": "string"}, "cmc_max": {"type": "integer"}},
                "additionalProperties": False}},
            "required": ["job", "pipeline", "why", "filter"], "additionalProperties": False}},
    },
    "required": ["brief", "directions", "jobs", "concept", "queries"],
    "additionalProperties": False,
}


def parse_signal(signal):
    """'art' -> ('art', ''); 'theme:Dragons' -> ('theme', 'Dragons'); anything else -> ('none', '')."""
    s = (signal or "").strip()
    if s.startswith("theme:"):
        theme = s.split(":", 1)[1].strip()
        return ("theme", theme) if theme else ("none", "")
    return (s, "") if s in ("ability", "art", "lore") else ("none", "")


def player_text(signal=None, brief=None):
    """The '# The player' section. An empty brief gives exactly the old one-line signal text."""
    b = deckbrief.normalize(brief)
    kind, theme = parse_signal(b["draws"] or signal)
    first = SIGNAL_TEXT["theme"] % theme if kind == "theme" else SIGNAL_TEXT[kind]
    extra = deckbrief.lines(b)
    if extra and kind == "none":
        first = "The player isn't drawn to one thing in particular."
    return "\n".join([first] + extra)


def build_content(info, bracket=2, max_price=25.0, signal=None, art=None, flavor_text="", brief=None, craft=""):
    eng = engine.read_engine(info)["summary"]
    lines = ["# Commander"]
    for c in (info["card"], info.get("partner")):
        if c:
            lines.append("%s %s | %s | %s" % (c["name"], c.get("mana_cost") or "", c.get("type_line") or "",
                                              " ".join((c.get("oracle_text") or "").split())))
            lines.append("Set: %s. Released %s." % (c.get("set_code"), c.get("released_at")))
    if flavor_text:
        lines.append("Flavor text: " + flavor_text)
    lines.append("Color identity: %s." % (info["color_identity"] or "colorless"))
    lines.append("\n# A rules-based read of the engine (improve on it)")
    lines.append("Trigger: %s. Scales with: %s. Payoff: %s." % (eng.get("trigger") or "?", eng.get("scaling") or "?",
                                                                eng.get("payoff") or "?"))
    themes = info.get("themes") or []
    lines.append("\n# EDHREC themes players build (decks)")
    lines.append(", ".join("%s (%d)" % (t["name"], t["decks"]) for t in themes) if themes
                 else "No EDHREC data for this commander.")
    lines.append("\n# Constraints\nBracket %d (%s). Price cap: %s per card." % (
        bracket, builder.BRACKET_NAMES[bracket], "$%.0f" % max_price if max_price else "none"))
    lines.append("\n# The player\n" + player_text(signal, brief))
    if craft:
        lines.append("\n" + craft)
    lines.append("\n" + ("The image above is the commander's art." if art else "The commander's art isn't available."))
    lines.append("Write the brief, the three directions, the theme jobs, the concept words and the queries.")
    content = []
    if art:
        content.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                                    "data": base64.b64encode(art).decode()}})
    content.append({"type": "text", "text": "\n".join(lines)})
    return content


def _slug(s):
    return re.sub(r"[^a-z0-9]+", "_", (s or "").lower()).strip("_")[:40] or "job"


def _count(v):
    try:
        return max(0, min(MAX_COUNT, int(v)))
    except (TypeError, ValueError):
        return 0


def _letters(v):
    return [x for x in dict.fromkeys(v or []) if x in directions.LETTERS]


def _clean_direction(d):
    """One direction: packages as {id, name, loop, essential, twist} (an old string package becomes an optional one),
    essentials tied only to this direction's packages (a package an essential names becomes essential), kinds and
    counts capped, win_path needs slugged."""
    d = dict(d or {})
    pkgs, seen = [], set()
    for p in d.get("packages") or []:
        p = {"name": p} if isinstance(p, str) else dict(p)
        pid = _slug(p.get("id") or p.get("name"))
        if pid in seen:
            continue
        seen.add(pid)
        pkgs.append({"id": pid, "name": p.get("name") or pid, "loop": p.get("loop") or "",
                     "essential": bool(p.get("essential")), "twist": bool(p.get("twist"))})
    ess = []
    for e in (d.get("essentials") or [])[:MAX_ESSENTIALS]:
        pid = _slug(e.get("package")) if e.get("package") else ""
        ess.append({"id": _slug(e.get("id") or e.get("what")), "what": e.get("what") or "",
                    "kind": e.get("kind") if e.get("kind") in ESSENTIAL_KINDS else "tone",
                    "package": pid if pid in seen else ""})
    named = {e["package"] for e in ess if e["package"]}
    for p in pkgs:  # an essential that lives in a package makes that package essential
        p["essential"] = p["essential"] or p["id"] in named
    d["packages"], d["essentials"] = pkgs, ess
    d["interactions"] = [{"how": i.get("how") or "", "cards": [str(c) for c in i.get("cards") or []]}
                         for i in (d.get("interactions") or [])[:MAX_INTERACTIONS]]
    w = d.get("win_path") or {}
    d["win_path"] = {"how": w.get("how") or "",
                     "needs": list(dict.fromkeys("commander" if str(n).strip().lower() == "commander" else _slug(n)
                                                 for n in w.get("needs") or []))}
    for k in ("summary", "promise", "metaphor", "distinction"):
        d[k] = d.get(k) or ""
    return d


def normalize(result):
    """Clean call 1's answer without touching it. Directions: each cleaned (_clean_direction), a full ranking
    (unknown or repeated letters dropped, missing ones appended C, B, A) and a provisional chosen (the top of the
    ranking) until grading picks. Jobs: ids slugged and deduplicated; directions (none listed means all three); a
    package given by id or display name resolves to the id and is cleared when none of the job's directions has it;
    an unknown part becomes support; essential comes from the package; at most MAX_JOBS per direction and
    MAX_TOTAL_JOBS in all. Win-path needs that name a job are mapped to its id. Queries naming an unknown job still
    run (job "")."""
    out = copy.deepcopy(result)
    dirs = out.get("directions") or {}
    for k in directions.LETTERS:
        dirs[k] = _clean_direction(dirs.get(k))
    ranking = _letters(dirs.get("ranking"))
    dirs["ranking"] = ranking + [k for k in ("C", "B", "A") if k not in ranking]
    dirs["chosen"] = dirs.get("chosen") or dirs["ranking"][0]
    dirs["why"] = dirs.get("why") or ""
    out["directions"] = dirs
    essential = {(k, p["id"]) for k in directions.LETTERS for p in dirs[k]["packages"] if p["essential"]}
    known_pkgs = {k: {p["id"] for p in dirs[k]["packages"]} for k in directions.LETTERS}
    pkg_ref = {p["id"]: p["id"] for k in directions.LETTERS for p in dirs[k]["packages"]}
    for k in directions.LETTERS:  # a package named by its display name resolves to its id; ids win
        for p in dirs[k]["packages"]:
            pkg_ref.setdefault(_slug(p["name"]), p["id"])
    jobs, seen, per = [], set(), dict.fromkeys(directions.LETTERS, 0)
    for j in result.get("jobs") or []:
        jid = _slug(j.get("id") or j.get("name"))
        if jid in seen or len(jobs) == MAX_TOTAL_JOBS:
            continue
        letters = [k for k in (_letters(j.get("directions")) or list(directions.LETTERS)) if per[k] < MAX_JOBS]
        if not letters:
            continue
        seen.add(jid)
        for k in letters:
            per[k] += 1
        lo = _count(j.get("min"))
        pkg = pkg_ref.get(_slug(j.get("package")), "") if j.get("package") else ""
        if not any(pkg in known_pkgs[k] for k in letters):
            pkg = ""  # a package none of the job's directions has
        jobs.append({"id": jid, "name": j.get("name") or jid, "description": j.get("description") or "",
                     "min": lo, "max": max(lo, _count(j.get("max"))), "directions": letters, "package": pkg,
                     "part": j.get("part") if j.get("part") in PARTS else "support",
                     "essential": any((k, pkg) in essential for k in letters)})
    known = {j["id"] for j in jobs}
    by_name = {_slug(j["name"]): j["id"] for j in jobs}
    by_name.update({j["id"]: j["id"] for j in jobs})
    for k in directions.LETTERS:
        w = dirs[k]["win_path"]
        w["needs"] = list(dict.fromkeys(by_name.get(n, n) for n in w["needs"]))
    out["jobs"] = jobs
    concept = result.get("concept") or {}
    out["concept"] = {k: list(concept.get(k) or []) for k in CONCEPT_KEYS}
    out["queries"] = [dict(q, job=_slug(q.get("job")) if _slug(q.get("job")) in known else "",
                           filter=q.get("filter") or {})
                      for q in (out.get("queries") or [])[:MAX_QUERIES]]
    return out


def drop_unknown_cards(cdb, brief):
    """Example cards in the directions' interactions must be real: unknown names are dropped and listed, so no
    invented card reaches a prompt or the report. Offline (designer._lookup). Returns (brief, limitations)."""
    out, gone = copy.deepcopy(brief), []
    for k in directions.LETTERS:
        for i in (out["directions"].get(k) or {}).get("interactions") or []:
            found = [designer._lookup(cdb, n) for n in i["cards"]]
            gone += [n for n, c in zip(i["cards"], found) if c is None]
            i["cards"] = [c["name"] for c in found if c]
    if not gone:
        return out, []
    return out, ["Call 1 named cards that don't exist (dropped): %s." % ", ".join(dict.fromkeys(gone))]


def interpret(info, bracket=2, max_price=25.0, signal=None, art=None, flavor_text="", client=None, cache_dir=None,
              brief=None, craft=""):
    content = build_content(info, bracket, max_price, signal, art, flavor_text, brief=brief, craft=craft)
    call = claude.call(SYSTEM, SCHEMA, content, cache_dir or CACHE_DIR, client, cutoff_hint="Try again.")
    limitations = [] if art else ["The commander's art couldn't be loaded, so tone claims rest on its name and text."]
    return {"identity": normalize(call["result"]), "call": claude.call_meta(call), "limitations": limitations}
```

`known` (job ids) is used only by the query mapping. The win-path needs come from `by_name`, which keeps an unresolved need as it is, so decision 3 still marks that path uncheckable.

- [ ] **Step 8: Make the curate and discover readers follow the chosen direction**

In `pcb/curate.py`:
1. Change the import to `from . import builder, claude, designer, directions, edhrec, net`.
2. Replace `_identity_lines` with:

```python
def _identity_lines(brief):
    b, d = brief["brief"], brief["directions"]
    ch = directions.chosen(d)
    return ["Mechanical thesis: " + b["mechanical_thesis"],
            "Interpretation: %s [%s]" % (b["interpretation"]["claim"], b["interpretation"]["label"]),
            "Chosen direction (%s): %s Packages: %s." % (d.get("chosen") or directions.chosen_letter(d),
                                                         ch.get("summary") or "",
                                                         "; ".join(directions.package_names(ch))),
            "Tone: " + "; ".join(c["claim"] for c in b.get("tone") or [])]
```

In `pcb/discover.py`:
1. Change the import to `from . import builder, directions, edhrec, net, roles`.
2. Replace the first two statements of `_theme_pipeline` (`d = ...` and `text = ...`) with:

```python
    d = directions.chosen(brief.get("directions"))
    text = " ".join([d.get("summary") or ""] + directions.package_names(d)
                    + ((brief.get("brief") or {}).get("secondary_themes") or [])).lower()
```

- [ ] **Step 9: Run the tests**

Run: `.venv/bin/python -m unittest tests.test_directions tests.test_identity tests.test_curate tests.test_discover tests.test_grounding tests.test_designmode -v`
Expected: all pass.
- `grounding.check_depth` still runs in this task, and the readers accept the `chosen = "C-light"` it writes.
- The curate prompt's identity line stays byte-identical to before for `FAKE_IDENTITY`: `Chosen direction (C): Evasive Rogues that steal while they mill. Packages: Rogues; evasion; theft.`

- [ ] **Step 10: Run the gate**

Run: `.venv/bin/python -m unittest discover -s tests -t .`
Expected: OK.

- [ ] **Step 11: Commit**

```bash
git add pcb/directions.py pcb/identity.py pcb/curate.py pcb/discover.py tests/helpers.py tests/test_directions.py tests/test_identity.py tests/test_curate.py tests/test_discover.py
git commit -m "Call 1 writes a creative brief, packages with a twist, essentials and a win path per direction, and ranks them

Spec A, B and H (step 3a). The distinction names the predictable deck; every direction
carries a twist package outside the commander's own type and keyword. Jobs list their
directions, a package and a part; a package an essential names becomes essential, and
display names resolve to ids. directions.py reads old builds and new ones, so curate's
identity lines and discovery's theme pipeline follow the chosen direction instead of
always C. Invented example cards are dropped with a limitation.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 6: Grade all three directions in one pool pass and pick; freeze the creative brief (spec B, H; step 3a)

**Files:**
- Modify:
  - `pcb/grounding.py`: `check_depth` is replaced by `grade_directions` and its helpers; update the module docstring.
  - `pcb/designmode.py`: the grading call, the creative brief, the result keys, the docstring.
- Test:
  - `tests/test_grounding.py`: rewrite class `Grounding`.
  - `tests/test_designmode.py`: two new tests.

**Interfaces:**
- Consumes:
  - `identity.drop_unknown_cards`
  - `directions.LETTERS`
  - `directions.creative_brief`
  - `flavor_eval.grade_direction(cdb, info, queries, bracket, max_price, concept=, printings=)`, with the queries at **positional index 2**
  - `discover.compile_filter(f) -> (filt, reason)`
- Produces:
  - `grounding.grade_directions(cdb, info, brief, bracket, max_price, concept, printings=None, grade=None) -> (brief, depth, grades, limitations)`. `brief` is narrowed to the chosen direction's jobs (with `essential` recomputed for it) and its queries plus job-less ones, and has `directions.chosen` set. `depth` is `{"jobs": {id: n}, "pool_depth", "baggage_share"}`. `grades` is `{A|B|C: {summary, fill, feasible, thin, hard, win_ok, checkable, twist, ungraded}, ranking, chosen, conflicts: [{what, why}]}`.
  - `design_mode["creative_brief"]` and `design_mode["grades"]`.

- [ ] **Step 1: Rewrite the `Grounding` test class**

In `tests/test_grounding.py`, replace everything from the line `class Grounding(unittest.TestCase):` through the end of `test_unsafe_regexes_never_reach_grading` with the block below. `test_concept_comes_from_the_brief_and_the_commanders_set` is repeated in it unchanged. `test_resonance_and_baggage_are_attached` comes after that span in the file; keep it as it is.

```python
class Grounding(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info = builder.analyze_commander(helpers.cdb(), "Anowon, the Ruin Thief")
        cls.brief = identity.normalize(helpers.FAKE_IDENTITY)
        cls.printings = flavor_eval.Printings(NO_ARTS)
        cls.concept = grounding.build_concept(cls.info, cls.brief, discover.FlavorIndex(NO_ARTS))

    def grade(self, brief, grade=None):
        return grounding.grade_directions(helpers.cdb(), self.info, brief, 2, 25.0, self.concept, self.printings,
                                          **({"grade": grade} if grade else {}))

    @staticmethod
    def depths(**jobs):
        """A fake one-pass grader that reports these job depths."""
        return mock.Mock(return_value={"jobs": {j: {"depth": n, "sample": []} for j, n in jobs.items()},
                                       "pool_depth": 100, "baggage_share": 0.0, "distinct_share": 0.0,
                                       "limitations": []})

    def test_concept_comes_from_the_brief_and_the_commanders_set(self):
        c = self.concept
        self.assertEqual(c["commander"], "Anowon, the Ruin Thief")
        self.assertEqual(c["setting"], {"sets": [], "families": []})
        self.assertIsNone(c["world"])  # no arts.db in this test
        self.assertEqual([x["term"] for x in c["excluded"]], ["Phyrexian"])
        self.assertIn("thief", [t["term"] for t in c["terms"]])
        self.assertEqual(c["types"], ["Rogue", "Vampire"])

    def test_a_thin_job_lightens_the_direction_and_its_target(self):
        brief = copy.deepcopy(self.brief)
        next(j for j in brief["jobs"] if j["id"] == "evasion")["min"] = 999
        out, depth, grades, limitations = self.grade(brief)
        evasion = next(j for j in out["jobs"] if j["id"] == "evasion")
        self.assertEqual(out["directions"]["chosen"], "C-light")
        self.assertEqual(evasion["min"], depth["jobs"]["evasion"])
        self.assertLess(evasion["min"], 999)
        self.assertGreaterEqual(evasion["max"], evasion["min"])
        self.assertTrue(any("evasion" in x.lower() and "C-light" in x for x in limitations))
        self.assertEqual(next(j for j in brief["jobs"] if j["id"] == "evasion")["min"], 999)  # input untouched

    def test_deep_jobs_change_nothing(self):
        out, depth, grades, limitations = self.grade(self.brief)
        self.assertEqual(out["directions"]["chosen"], "C")
        self.assertEqual(out["jobs"], self.brief["jobs"])
        self.assertEqual(out["queries"], self.brief["queries"])  # the job-less flavor query stays
        self.assertFalse(any("-light" in x for x in limitations))
        self.assertIn("evasion", depth["jobs"])
        self.assertNotIn("distinct_share", depth)  # needs the EDHREC top list (F7), which isn't passed: no fake 1.0
        self.assertNotIn("", depth["jobs"])  # a query with no job has nothing to check
        self.assertEqual(grades["C"]["ungraded"], ["Mill payoffs"])  # no query: never thin

    def test_unsafe_regexes_never_reach_grading(self):
        brief = copy.deepcopy(self.brief)
        brief["queries"] = [{"job": "evasion", "pipeline": "interaction", "why": "x",
                             "filter": {"oracle": r"(\w+\s?)+:"}}]
        grade = self.depths()
        self.grade(brief, grade)
        passed = grade.call_args[0][2] if grade.called else []
        self.assertEqual(passed, [])

    def test_a_lower_ranked_direction_wins_when_the_higher_ones_are_thin(self):
        brief = copy.deepcopy(self.brief)
        for k in "AC":  # evasion is essential in A and C; B has no evasion job
            next(p for p in brief["directions"][k]["packages"] if p["id"] == "evasion")["essential"] = True
        grade = self.depths(evasion=1, rogue_bodies=70)
        out, depth, grades, limitations = self.grade(brief, grade)
        self.assertEqual(grade.call_count, 1)  # one pool pass for all three directions
        self.assertEqual(out["directions"]["chosen"], "B")
        self.assertEqual([k for k in "ABC" if grades[k]["feasible"]], ["B"])
        self.assertEqual({j["id"] for j in out["jobs"]}, {"rogue_bodies", "mill_payoffs"})
        self.assertEqual({q["job"] for q in out["queries"]}, {"rogue_bodies", ""})
        self.assertIn("Code chose B", out["directions"]["why"])

    def test_none_feasible_keeps_essential_minimums_and_reports_a_conflict(self):
        out, depth, grades, limitations = self.grade(copy.deepcopy(self.brief),
                                                     self.depths(evasion=1, rogue_bodies=2))
        jobs = {j["id"]: j for j in out["jobs"]}
        self.assertEqual(out["directions"]["chosen"], "C-light")  # the top-ranked one; its optional evasion lightened
        self.assertEqual((jobs["rogue_bodies"]["min"], jobs["evasion"]["min"]), (10, 1))
        self.assertEqual([c["what"] for c in grades["conflicts"]], ["Rogue bodies"])
        self.assertTrue(any(x.startswith("Conflict:") and "Rogue bodies" in x for x in limitations))

    def test_a_thin_win_path_job_is_a_conflict_and_keeps_its_target(self):
        brief = copy.deepcopy(self.brief)
        for k in "ABC":
            brief["directions"][k]["win_path"]["needs"] = ["evasion"]  # B has no evasion job: not checkable
        out, depth, grades, limitations = self.grade(brief, self.depths(evasion=1, rogue_bodies=70))
        self.assertEqual([k for k in "ABC" if grades[k]["feasible"]], [])
        self.assertEqual((grades["C"]["checkable"], grades["B"]["checkable"]), (True, False))
        self.assertEqual(next(j for j in out["jobs"] if j["id"] == "evasion")["min"], 4)
        self.assertEqual([c["what"] for c in grades["conflicts"]], ["Evasion"])  # no false "names nothing" conflict
        self.assertEqual(out["directions"]["chosen"], "C")

    def test_a_win_path_needs_something_code_can_check(self):
        out, depth, grades, limitations = self.grade(copy.deepcopy(self.brief),
                                                     self.depths(evasion=50, rogue_bodies=70))
        self.assertTrue(grades["C"]["win_ok"])  # needs ["commander"]: the engine is the threat
        brief = copy.deepcopy(self.brief)
        brief["directions"]["C"]["win_path"]["needs"] = ["no_such_job"]
        out, depth, grades, limitations = self.grade(brief, self.depths(evasion=50, rogue_bodies=70))
        self.assertFalse(grades["C"]["checkable"])
        self.assertEqual(out["directions"]["chosen"], "A")  # ranking C, A, B

    def test_a_direction_without_a_twist_package_is_flagged(self):
        out, depth, grades, limitations = self.grade(copy.deepcopy(self.brief),
                                                     self.depths(evasion=50, rogue_bodies=70))
        self.assertTrue(grades["C"]["twist"])  # the theft package
        brief = copy.deepcopy(self.brief)
        for p in brief["directions"]["C"]["packages"]:
            p["twist"] = False
        out, depth, grades, limitations = self.grade(brief, self.depths(evasion=50, rogue_bodies=70))
        self.assertFalse(grades["C"]["twist"])
        self.assertEqual(out["directions"]["chosen"], "C")  # not a feasibility rule
        self.assertTrue(any("no twist package" in x for x in limitations))
```

- [ ] **Step 2: Add the designmode tests**

In `tests/test_designmode.py`, add `import json` to the imports, and add to `class Run`:

```python
    def test_grades_and_creative_brief_reach_the_result(self):
        dm = helpers.design_state()["design_mode"]
        self.assertEqual((dm["grades"]["chosen"], dm["grades"]["ranking"]), ("C", ["C", "A", "B"]))
        self.assertTrue(all(dm["grades"][k]["feasible"] for k in "ABC"))
        self.assertEqual(dm["creative_brief"]["direction"], "C")
        self.assertEqual([e["id"] for e in dm["creative_brief"]["essentials"]], ["heist", "mood"])
        json.dumps(dm)  # the web layer sends it with plain json.dumps

    def test_invented_cards_in_call_1_become_a_limitation(self):
        ident = copy.deepcopy(helpers.FAKE_IDENTITY)
        ident["directions"]["C"]["interactions"][0]["cards"].append("Grumbletooth the Imaginary")
        dm = helpers.run_fake_design(identity_reply=ident)["design_mode"]
        self.assertEqual(dm["creative_brief"]["interactions"][0]["cards"], ["Thieves' Guild Enforcer"])
        self.assertTrue(any("Grumbletooth" in x for x in dm["report"]["limitations"]))
```

- [ ] **Step 3: Run them to verify they fail**

Run: `.venv/bin/python -m unittest tests.test_grounding tests.test_designmode -v`
Expected: errors such as `AttributeError: module 'pcb.grounding' has no attribute 'grade_directions'` and `KeyError: 'grades'`.

- [ ] **Step 4: Replace `check_depth` in `pcb/grounding.py`**

1. Change the import to `from . import directions, discover, flavor_eval`.
2. In the module docstring, replace the `check_depth` entry (its three lines) with:

```
  grade_directions  F1, for all three directions in one pass: how many legal, in-budget cards each theme job's
                    queries reach across the whole card pool, then the first feasible direction in Claude's ranking.
                    Thin optional jobs lighten the chosen direction (their minimum drops to what exists); thin
                    essential or win-path jobs keep their minimum and are reported as conflicts.
```

3. Replace the whole `check_depth` function with:

```python
def _essential_packages(d):
    return {p["id"] for p in d.get("packages") or [] if isinstance(p, dict) and p.get("essential")}


def _grade(letter, d, jobs, depth):
    """One direction against the pool depth: fill, thin jobs, hard jobs (thin and essential or on the win path),
    whether its win path is checkable and covered, whether it has a twist package with a job, and the jobs no query
    measured (never thin)."""
    mine = [j for j in jobs if letter in (j.get("directions") or directions.LETTERS)]
    ids = {j["id"] for j in mine}
    graded = [j for j in mine if j["id"] in depth]
    thin = [j for j in graded if depth[j["id"]] < j["min"]]
    needs = (d.get("win_path") or {}).get("needs") or []
    win_jobs = {n for n in needs if n != "commander"}
    ess = _essential_packages(d)
    hard = [j["id"] for j in thin if (j.get("package") or "") in ess or j["id"] in win_jobs]
    checkable = bool(needs) and win_jobs <= ids  # names the commander or this direction's own jobs
    win_ok = checkable and not win_jobs & {j["id"] for j in thin}
    fill = (round(sum(min(1.0, depth[j["id"]] / j["min"]) if j["min"] else 1.0 for j in graded) / len(graded), 2)
            if graded else None)
    twist = any(p.get("twist") and any((j.get("package") or "") == p["id"] for j in mine)
                for p in d.get("packages") or [] if isinstance(p, dict))
    return {"summary": d.get("summary") or "", "fill": fill, "feasible": not hard and win_ok,
            "thin": [j["name"] for j in thin], "hard": hard, "win_ok": win_ok, "checkable": checkable,
            "twist": twist, "ungraded": [j["name"] for j in mine if j["id"] not in depth]}


def grade_directions(cdb, info, brief, bracket, max_price, concept, printings=None, grade=None):
    """Grade the three directions against the card pool in ONE pass, then pick. Returns (brief, depth report, grades,
    limitations). The brief is a copy narrowed to the chosen direction's jobs (essential recomputed for it) and
    queries; queries with no job (pure flavor searches) stay.

    Feasible = no thin essential or win-path job, and a checkable win path (it names the commander or this
    direction's own jobs). Code takes the first feasible direction in Claude's ranking, else the top-ranked one. A
    job with no safe query has no depth and is never thin. A chosen direction without a twist package is noted."""
    grade = grade or flavor_eval.grade_direction
    job_ids = {j["id"] for j in brief["jobs"]}
    # Only queries that pass discover's checks (incl. the nested-repetition guard that prevents hangs) get graded.
    safe = [q for q in brief.get("queries") or [] if q.get("job") in job_ids and
            discover.compile_filter(q.get("filter"))[1] is None]
    g = grade(cdb, info, safe, bracket, max_price, concept=concept, printings=printings)
    depth = {j: g["jobs"].get(j, {}).get("depth", 0) for j in {q["job"] for q in safe}}
    limitations = list(g.get("limitations") or [])
    dirs = brief["directions"]
    ranking = [k for k in dirs.get("ranking") or [] if k in directions.LETTERS] or ["C", "B", "A"]
    grades = {k: _grade(k, dirs.get(k) or {}, brief["jobs"], depth) for k in directions.LETTERS}
    letter = next((k for k in ranking if grades[k]["feasible"]), ranking[0])
    out = copy.deepcopy(brief)
    ess = _essential_packages(out["directions"].get(letter) or {})
    out["jobs"] = [dict(j, essential=(j.get("package") or "") in ess) for j in out["jobs"]
                   if letter in (j.get("directions") or directions.LETTERS)]
    keep = {j["id"] for j in out["jobs"]}
    out["queries"] = [q for q in out.get("queries") or [] if q.get("job") in keep or not q.get("job")]
    hard, lowered, conflicts = set(grades[letter]["hard"]), [], []
    for j in out["jobs"]:
        if j["id"] not in depth or depth[j["id"]] >= j["min"]:
            continue
        if j["id"] in hard:
            conflicts.append({"what": j["name"], "why": "only %d legal cards in the whole pool do it (target %d), and "
                              "it's an essential or win-path job, so its target stays" % (depth[j["id"]], j["min"])})
            limitations.append("Conflict: only %d legal cards in the whole pool do the %s job (target %d), an "
                               "essential or win-path job, so its target stays." % (depth[j["id"]], j["name"], j["min"]))
            continue
        limitations.append("Only %d legal cards in the whole pool do the %s job (target %d), so the direction "
                           "was lightened to %s-light and the target lowered to %d."
                           % (depth[j["id"]], j["name"], j["min"], letter, depth[j["id"]]))
        j["min"] = depth[j["id"]]
        j["max"] = max(j["max"], j["min"])
        lowered.append(j["name"])
    if not grades[letter]["checkable"]:  # a thin win-path job is already a conflict above
        conflicts.append({"what": "win path", "why": "it names nothing code can check (the commander or this "
                                                     "direction's own jobs)"})
        limitations.append("Conflict: direction %s's win path names nothing code can check." % letter)
    if not grades[letter]["twist"]:
        limitations.append("Direction %s has no twist package (cards outside the commander's own type and keyword) "
                           "with a job, so expect a predictable list." % letter)
    d = out["directions"]
    d["chosen"] = letter + ("-light" if lowered else "")
    why = d.get("why") or ""
    passed = ranking[:ranking.index(letter)]
    if passed:
        why += " Code chose %s: %s ranked higher but didn't pass the pool check." % (letter, " and ".join(passed))
    if lowered:
        why += " Code lightened it: %s had too few legal cards." % ", ".join(lowered)
    d["why"] = why.strip()
    report = {"jobs": {j: n for j, n in depth.items() if j in keep}, "pool_depth": g.get("pool_depth", 0),
              "baggage_share": g.get("baggage_share", 0.0)}
    return out, report, dict(grades, ranking=ranking, chosen=d["chosen"], conflicts=conflicts), limitations
```

- [ ] **Step 5: Wire grading into `pcb/designmode.py`**

1. Change the import line to these two lines:

```python
from . import (builder, claude, curate, deckbrief, directions, discover, engine, flavor_eval, grounding, identity,
               net)
```

2. In the module docstring, replace the line `    grounding.check_depth   code counts each job's legal cards; a job thinner than its minimum lightens to C-light` with:

```
    grounding.grade_directions  code grades all three directions in one pool pass and takes the first feasible one
                            in Claude's ranking; thin optional jobs lighten it, thin essential ones are conflicts
```

3. Replace these lines:

```python
    brief, limitations = ident["identity"], list(ident["limitations"])

    say("discovery", "Checking pool depth, then finding candidates through six pipelines")
    fconcept = grounding.build_concept(info, brief, flavor)  # what flavor_eval checks cards against
    brief, depth, lims = grounding.check_depth(cdb, info, brief, bracket, max_price, fconcept, printings)
    brief = dict(brief, depth=depth)
    limitations += lims
```

with:

```python
    brief, limitations = ident["identity"], list(ident["limitations"])
    brief, lims = identity.drop_unknown_cards(cdb, brief)
    limitations += lims

    say("discovery", "Grading the three directions against the card pool, then finding candidates")
    fconcept = grounding.build_concept(info, brief, flavor)  # what flavor_eval checks cards against
    brief, depth, grades, lims = grounding.grade_directions(cdb, info, brief, bracket, max_price, fconcept, printings)
    brief = dict(brief, depth=depth)
    limitations += lims
    cbrief = directions.creative_brief(brief)  # frozen: what the checks and the report hold the deck to
```

4. In the returned dict, change the line `"design_mode": {"identity": brief, "discovery": found["counts"], "moves": moves, "curated": curated,` to these two lines, aligned with the lines below them:

```python
            "design_mode": {"identity": brief, "creative_brief": cbrief, "grades": grades,
                            "discovery": found["counts"], "moves": moves, "curated": curated,
```

- [ ] **Step 6: Run the tests**

Run: `.venv/bin/python -m unittest tests.test_grounding tests.test_designmode tests.test_app_design tests.test_curate -v`
Expected: all pass. `test_a_thin_job_is_lightened_before_scoring` still gets `C-light` and evasion min 1, because evasion isn't essential in C.

- [ ] **Step 7: Check that nothing still calls `check_depth`**

Run: `! grep -rn "check_depth" pcb tests scripts app.py precon.py`
Expected: no output and exit 0.

- [ ] **Step 8: Run the gate**

Run: `.venv/bin/python -m unittest discover -s tests -t .`
Expected: OK.

- [ ] **Step 9: Commit**

```bash
git add pcb/grounding.py pcb/designmode.py tests/test_grounding.py tests/test_designmode.py
git commit -m "Grade all three directions in one pool pass and take the first feasible one in Claude's ranking

Spec B and H (step 3a). Feasible = no thin essential or win-path job and a checkable
win path. Thin optional jobs still lighten the chosen direction to <letter>-light;
thin essential or win-path jobs keep their target and are conflicts, and only an
uncheckable path says so. A chosen direction without a twist package is noted. The
creative brief is frozen into design_mode for the checks.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---
### Task 7: Scoring: E replaces D, each card names its purpose, and up to 3 links (spec I, C lightweight; step 3b)

**Files:**
- Modify:
  - `pcb/curate.py`: the module docstring, `WEIGHTS`, `PURPOSES`, `MAX_LINKS`, `SCORE_RUBRIC`, `SCORE_SYSTEM`, `SCORE_SCHEMA`, `total`, `score_candidates`, `DESIGN_KEYS`, `_scores`, the two prompt headers.
  - `pcb/designmode.py`: the scoring line of the docstring and the scoring stage message.
  - `app.py`: `deck_entry` and `_swap`.
  - `web/app.js`: `designChip` and the scoring label in `DESIGN_STAGES`.
  - `tests/helpers.py`: `fake_scores`.
- Test: `tests/test_curate.py`, `tests/test_app_design.py`.

**Interfaces:**
- Consumes: nothing new.
- Produces:
  - `curate.WEIGHTS = {"M": .35, "T": .30, "E": .20, "R": .15}`
  - `curate.total(m, t, e, r)`
  - `curate.PURPOSES = ["mechanical", "thematic", "experiential", "role"]`
  - `curate.SCORE_RUBRIC`, the M/T/E/R and purpose text that Task 7c reuses
  - scored entries carrying `M, T, E, R, total, purpose, links`
  - `DESIGN_KEYS` that now has `E` and `purpose` and no `D`
  - `app.deck_entry` emitting `scores: {M, T, E, R[, D]}`, `purpose`, `self_scored` and `purpose_ok` in place of `mtrd`
  - `links` stays on pool entries only

- [ ] **Step 1: Update the scoring tests**

In `tests/test_curate.py`:
1. Replace `test_total_formula` with:

```python
    def test_total_formula(self):
        self.assertEqual(curate.total(5, 5, 5, 5), 40.0)
        self.assertEqual(curate.total(0, 0, 0, 0), 0.0)
        self.assertEqual(curate.total(4, 3, 2, 1), 22.8)  # 8 x (.35 x 4 + .30 x 3 + .20 x 2 + .15 x 1)
```

2. In `test_popularity_never_changes_a_total`, replace the `same = {...}` line with:

```python
        same = {"M": 3, "T": 4, "E": 1, "R": 2, "purpose": "thematic", "jobs": [], "links": [], "evidence": ["rules"],
                "reason": "r"}
```

3. Replace `test_clamps_drops_unknown_and_logs_missing` with:

```python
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
```

4. In `test_front_face_name_matches` and in the `Grounded` test whose answer has `"D": 1`, replace `"D": <n>` with `"E": <n>`.
5. In `FunctionsNotCards.boosted`, replace `curate.total(5, 5, e["R"], e["D"])` with `curate.total(5, 5, e["E"], e["R"])`.
6. Add to `class Scoring`:

```python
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
```

In `tests/test_app_design.py`, replace `self.assertEqual(len(scored[0]["mtrd"]), 4)` with:

```python
        self.assertEqual(set(scored[0]["scores"]), {"M", "T", "E", "R"})
        self.assertIn(scored[0]["purpose"], ("mechanical", "thematic", "experiential", "role"))
```

- [ ] **Step 2: Update `fake_scores` in `tests/helpers.py`**

Replace the `out.append({...})` statement in `fake_scores` with:

```python
        out.append({"name": e["name"], "M": 2 + min(len(jobs), 3), "T": 1 + i % 4, "E": 2 + i % 3,
                    "R": 3 if e["primary"] != "synergy" else 2, "purpose": "mechanical" if jobs else "thematic",
                    "jobs": jobs, "evidence": ["rules"], "reason": "fake reason for %s" % e["name"]})
```

- [ ] **Step 3: Run them to verify they fail**

Run: `.venv/bin/python -m unittest tests.test_curate.Scoring tests.test_app_design -v`
Expected: failures. The total formula still uses D, `KeyError: 'E'`, no `SCORE_RUBRIC`, and no `scores` in the payload.

- [ ] **Step 4: Change scoring in `pcb/curate.py`**

1. Replace `WEIGHTS = {...}` and add the constants below it:

```python
WEIGHTS = {"M": 0.35, "T": 0.30, "E": 0.20, "R": 0.15}  # spec I: E replaced D, which mostly tracked obscurity
PURPOSES = ["mechanical", "thematic", "experiential", "role"]
MAX_LINKS = 3  # per scored card (hypothesis)
```

2. Replace the whole `SCORE_SYSTEM = """..."""` with:

```python
SCORE_RUBRIC = """M Mechanical contribution: 5 essential, or an exceptional interaction with the commander; 4 strong \
support with good synergy or redundancy; 3 useful, does a needed job; 2 marginal, or a clearly better alternative \
exists; 1 contributes little to the plan; 0 can't do its job here.
T Thematic resonance: 5 defining, makes the fantasy recognizable or creates a signature interaction; 4 clearly \
reinforces it through behaviour, imagery, name or lore; 3 fits the mood; 2 a weak link that needs explaining; \
1 generic; 0 undermines the identity. A mechanical interaction can be an excellent thematic expression. A shared \
creature type, color or broad archetype alone is not a thematic link: score it 1-2 unless something else connects.
E Experiential contribution: what the card adds to playing the deck. 5 memorable moments or real decisions most games \
(a choice of modes, a payoff that changes how you play, an interaction players remember); 4 adds real decisions or \
flexibility; 3 plays fine, with some choices; 2 rote but serviceable; 1 dull or awkward to use; 0 makes games worse \
(slow, repetitive, unfun). Never reward obscurity or unfamiliarity by itself; an unusual card earns E only by what it \
does in play.
R Role and consistency: fills a needed theme job or skeleton role (ramp, card draw, removal, protection), helps the \
curve, adds useful redundancy. Don't reward a role that is already oversupplied.
purpose: the card's main reason to be in THIS deck: mechanical, thematic, experiential or role. A card doesn't need \
to score high on everything, but it needs a defensible purpose: a generic staple or a weak look-alike doesn't have \
one."""

SCORE_SYSTEM = """You score candidate cards for one Commander deck. You get the deck's identity, its chosen \
direction and its theme jobs. Score every candidate on four 0-5 integer scales as part of THIS deck's concept, not as \
a universal ranking, and name its purpose.

""" + SCORE_RUBRIC + """

EDHREC figures show how established a card is with this commander. Use them to support or question a synergy claim, \
never as a reason by themselves; a low-inclusion card is not worse for being rare.

jobs: the theme job ids this card performs (none is fine). evidence: what the thematic link rests on: rules (its rules \
text), gameplay (how it plays in this deck), name, flavor_text, art (only the commander's art, which was seen in an \
earlier step; you have not seen these cards' art), lore (story knowledge: say so in the reason), set. reason: one \
short sentence on what the card does for this deck. links: up to 3 exact names of OTHER candidates in this list that \
this card directly works with (it needs that card to work, or that card makes it clearly better); not the commander, \
whose fit M already covers; [] is fine. Links are your claim; code doesn't verify them. Score every candidate exactly \
once, by its exact name.

Some lines carry "string match:" evidence: code found one of the concept's words printed on the card. name and \
flavor_text are the word in the name or flavor text, speaker is a story character quoted in the flavor text, direct \
means it names the commander, type is a creature type, rules_keyword is the word somewhere in the rules text (a \
keyword hit, not a mechanical metaphor). These are real but shallow: you still judge T. "world: first printed in X" \
means the card debuted in the commander's world; like a shared creature type, it is not a theme link on its own. \
"BAGGAGE:" means the card names something this concept excludes; give it T 0-1 unless your reason says plainly why \
it still fits. "Pool depth" is how many legal cards each job's searches reach across the whole pool."""
```

3. Replace `SCORE_SCHEMA` with:

```python
SCORE_SCHEMA = {
    "type": "object",
    "properties": {"scores": {"type": "array", "items": {"type": "object", "properties": {
        "name": {"type": "string"}, "M": {"type": "integer"}, "T": {"type": "integer"}, "E": {"type": "integer"},
        "R": {"type": "integer"}, "purpose": {"type": "string", "enum": PURPOSES},
        "jobs": {"type": "array", "items": {"type": "string"}}, "links": {"type": "array", "items": {"type": "string"}},
        "evidence": {"type": "array", "items": {"type": "string", "enum": EVIDENCE}}, "reason": {"type": "string"}},
        "required": ["name", "M", "T", "E", "R", "purpose", "jobs", "links", "evidence", "reason"],
        "additionalProperties": False}}},
    "required": ["scores"],
    "additionalProperties": False,
}
```

4. Replace `total` with:

```python
def total(m, t, e, r):
    return round(8 * (WEIGHTS["M"] * m + WEIGHTS["T"] * t + WEIGHTS["E"] * e + WEIGHTS["R"] * r), 2)
```

5. In `score_candidates`, replace the line `m, t, r, d = (_clamp(s.get(k)) for k in ("M", "T", "R", "D"))` with the code below.

```python
        m, t, x, r = (_clamp(s.get(k)) for k in ("M", "T", "E", "R"))
        links = []
        for n in s.get("links") or []:
            hit = by_name.get(str(n or "").strip().lower())
            if hit and hit["name"] != e["name"] and hit["name"] not in links:
                links.append(hit["name"])
```

   Then, in the `scored.append(dict(e, ...))` call, replace `M=m, T=t, R=r, D=d, total=total(m, t, r, d),` with:

```python
                           M=m, T=t, E=x, R=r, total=total(m, t, x, r),
                           purpose=s.get("purpose") if s.get("purpose") in PURPOSES else "", links=links[:MAX_LINKS],
```

6. Replace `DESIGN_KEYS` with:

```python
DESIGN_KEYS = ("jobs", "M", "T", "E", "R", "total", "purpose", "pipelines", "reason", "verified", "baggage", "confirmed",
               "world")
```

7. Replace `_scores` with:

```python
def _scores(e):
    return "%d/%d/%d/%d %.0f" % (e["M"], e["T"], e["E"], e["R"], e["total"]) if "total" in e else "unscored"
```

8. In `curate_prompt`, change `M/T/R/D total` to `M/T/E/R total` in its two header strings: the draft-deck header and the best-unplayed header.

9. In the module docstring, change `Claude scores every candidate 0-5 on Mechanics, Theme, Role, Distinctiveness` to `Claude scores every candidate 0-5 on Mechanics, Theme, Experience, Role`. Rewrap the line if it passes about 120 characters.

10. In `pcb/designmode.py`:
   - In the docstring, change `3 curate.score_candidates Claude scores M/T/R/D; code computes the total` to `3 curate.score_candidates Claude scores M/T/E/R and a purpose; code computes the total`.
   - Change the scoring stage message `"Scoring %d candidates on mechanics, theme, role and distinctiveness"` to `"Scoring %d candidates on mechanics, theme, experience and role"`.

- [ ] **Step 5: Update `app.py` and the web chip**

In `app.py` `deck_entry`, replace `"mtrd": [e[k] for k in ("M", "T", "R", "D")] if "M" in e else None,` with:

```python
            "scores": {k: e[k] for k in ("M", "T", "E", "R", "D") if k in e} or None, "purpose": e.get("purpose"),
            "self_scored": bool(e.get("self_scored")), "purpose_ok": e.get("purpose_ok"),
```

In `app.py` `_swap`, change the copied key tuple `("jobs", "M", "T", "R", "D", "total", "pipelines", "reason")` to `("jobs", "M", "T", "E", "R", "D", "total", "purpose", "pipelines", "reason")`.

In `web/app.js`, change the scoring entry of `DESIGN_STAGES` to `["scoring", "Scoring candidates on mechanics, theme, experience and role"],`. Then replace the whole `function designChip(e) {...}` with the code below. Old saved builds still carry D and render as "Distinctive".

```js
const SCORE_NAMES = { M: "Mechanics", T: "Theme", E: "Experience", R: "Role", D: "Distinctive" };
function designChip(e) {
  const s = e.scores || {}, warn = (e.baggage || []).length || e.purpose_ok === false;
  const tip = Object.keys(SCORE_NAMES).filter((k) => k in s).map((k) => `${SCORE_NAMES[k]} ${s[k]}/5`).join(" · ") +
    (e.purpose ? `\nPurpose: ${e.purpose}` : "") +
    (e.self_scored ? "\nSelf-scored: Claude scored this card when it added it; the scorer never rated it" : "") +
    (e.purpose_ok === false ? "\n⚠ No defensible purpose: too few candidates passed the purpose check" : "") +
    (e.jobs.length ? `\nJobs: ${e.jobs.join(", ")}` : "") + (e.found_by.length ? `\nFound by: ${e.found_by.join(", ")}` : "") +
    ((e.verified || []).length ? `\nConcept words on the card: ${e.verified.join(", ")}` : "") +
    (e.world ? `\nFirst printed in the commander's world (${e.world}); not a theme link by itself` : "") +
    ((e.baggage || []).length ? `\n⚠ Clashes with the concept: ${e.baggage.join(", ")}` : "");
  return `<span class="mtrd${warn ? " bag" : ""}" title="${esc(tip)}">${Math.round(e.total)}${warn ? " ⚠" : ""}</span>`;
}
```

- [ ] **Step 6: Run the tests**

Run: `.venv/bin/python -m unittest tests.test_curate tests.test_app_design tests.test_designmode tests.test_revise -v && node --check web/app.js`
Expected: all pass, and node is quiet.

- [ ] **Step 7: Run the gate**

Run: `.venv/bin/python -m unittest discover -s tests -t .`
Expected: OK.

- [ ] **Step 8: Commit**

```bash
git add pcb/curate.py pcb/designmode.py app.py web/app.js tests/helpers.py tests/test_curate.py tests/test_app_design.py
git commit -m "Score mechanical, thematic and experiential contribution: E replaces D, every card names its purpose

Spec I and C. The audit found D mostly tracked obscurity (median EDHREC rank rises
from 34 at D=0 to 5302 at D=5); E scores what a card adds to play, and its rubric
keeps 'never reward obscurity'. Total = 8 x (.35M + .30T + .20E + .15R). The scorer
also names up to 3 linked candidates, labelled as its claim. The score chip shows
E and the purpose; old builds keep D and still render.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 7b: The defensible-purpose gate (spec J)

**Files:**
- Modify:
  - `pcb/curate.py`: `GATE_PENALTY`, `defensible`, `add_scores`, `purpose_floor`, `attach_self_scores`, `purpose_misses`; `design_pool`, `balance_jobs`, `upgrade_roles` and `assemble`; `role_floor(..., claimed=None, gate=False)`; `apply_changes`; the changes schema and the CURATE_SYSTEM rule.
  - `pcb/designmode.py`: the purpose-miss limitation, `design_mode["purpose_misses"]` and `["self_scored"]`.
- Test: `tests/test_curate.py`: the new `PurposeGate` class and the `change` helper; small edits to two Curation tests.

**Interfaces:**
- Consumes: `PURPOSES`, `total`, `_clamp` (Task 7).
- Produces:
  - `curate.GATE_PENALTY` (10)
  - `curate.defensible(scores) -> True | False | None`. None means the scores predate E.
  - `curate.add_scores(card, by_pool, claimed=None) -> {M, T, E, R, [total], purpose, self_scored} | None`
  - `curate.purpose_floor(scores) -> reason | None`
  - `curate.attach_self_scores(entry, scores) -> entry`
  - `curate.purpose_misses(deck) -> [names]`
  - `curate.role_floor(cdb, old, card, by_pool=None, claimed=None, gate=False)`
  - `apply_changes`, which gates theme-slot adds and attaches self-scores
  - curation change items carrying `M, T, E, R, purpose`

- [ ] **Step 1: Write the failing tests**

In `tests/test_curate.py`:
1. Change the import to `from pcb import builder, curate, designer, discover, identity, roles`.
2. Replace the `change` helper with:

```python
def change(cut, add, job="evasion", scores=(4, 4, 3, 3)):
    """A curation change. scores: Claude's own M/T/E/R for the add, used only when the scorer never rated it."""
    m, t, e, r = scores
    return {"cut": cut, "add": add, "job": job, "why": "because", "M": m, "T": t, "E": e, "R": r,
            "purpose": "thematic"}
```

3. In `Curation.test_valid_theme_swap_applies` and `Curation.test_combo_add_is_reverted`, pass `strong={add}` to `self.apply(...)`. The fake scorer can give these adds a gate-failing score, and those tests are about the swap, not the gate.

4. Add:

```python
class PurposeGate(unittest.TestCase):
    """Spec J: a theme card needs a defensible purpose."""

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
```

5. Add to `class Curation`. It uses the class's `@mock.patch` decorator, so its methods take `(self, _)`:

```python
    def test_an_unscored_add_needs_a_defensible_purpose_and_is_self_scored(self, _):
        cdb = helpers.cdb()
        taken = {e["name"] for e in self.pool} | {d["name"] for d in self.deck}
        add = next(c["name"] for c in cdb.by_id.values() if c["name"] not in taken and not c.get("game_changer")
                   and roles.primary_role(cdb.roles(c)) == "synergy" and not designer._is_tutor(cdb, c)
                   and designer.why_not(cdb, c, self.info, 2, 25.0, self.deck) is None)
        deck, applied, rejected = self.apply([change(self.theme, add, scores=(1, 5, 1, 2))])
        self.assertEqual(applied, [])
        self.assertIn("fails the purpose gate: M1 T5 E1", rejected[0]["reason"])
        deck, applied, rejected = self.apply([change(self.theme, add)])
        new = next(d for d in deck if d["name"] == add)
        self.assertEqual((new["self_scored"], new["M"], new["T"], new["E"], new["R"]), (True, 4, 4, 3, 3))
```

- [ ] **Step 2: Run them to verify they fail**

Run: `.venv/bin/python -m unittest tests.test_curate -v`
Expected: `AttributeError: module 'pcb.curate' has no attribute 'defensible'`, plus failures in the new tests.

- [ ] **Step 3: Implement the gate in `pcb/curate.py`**

1. Below `MAX_LINKS`, add:

```python
GATE_PENALTY = 10  # a gate-failing scored card's pool score drops by this: it fills a theme slot only if too few pass


def defensible(s):
    """The defensible-purpose gate (spec J) on M/T/E: M >= 2; and max(M, T, E) >= 4 or two of them >= 3; and generic
    filler (T <= 1 and E <= 2) only when M is 5. None when the scores predate E (rev 3) and can't be judged."""
    if not s or "M" not in s or "E" not in s:
        return None
    m, t, e = s["M"], s.get("T", 0), s["E"]
    if m < 2 or (t <= 1 and e <= 2 and m < 5):
        return False
    return max(m, t, e) >= 4 or sum(x >= 3 for x in (m, t, e)) >= 2


def add_scores(card, by_pool, claimed=None):
    """The scores an add is judged by. The scorer's, when the pool has them: a later pass can't re-rate a card the
    scorer already rated. Otherwise Claude's own claim on the change, clamped and marked self_scored. None when
    there are neither."""
    e = (by_pool or {}).get(card["name"]) or {}
    if "M" in e:
        return dict({k: e[k] for k in ("M", "T", "E", "R") if k in e}, purpose=e.get("purpose") or "",
                    self_scored=False)
    if claimed and all(k in claimed for k in ("M", "T", "E", "R")):
        m, t, x, r = (_clamp(claimed.get(k)) for k in ("M", "T", "E", "R"))
        return {"M": m, "T": t, "E": x, "R": r, "total": total(m, t, x, r), "self_scored": True,
                "purpose": claimed.get("purpose") if claimed.get("purpose") in PURPOSES else ""}
    return None


def purpose_floor(scores):
    """Why an add fails the purpose gate, or None. Scores that predate E (old builds) aren't judged."""
    if scores is None:
        return "it has no scores, so its purpose can't be checked"
    if defensible(scores) is False:
        return "fails the purpose gate: M%d T%d E%d" % (scores["M"], scores.get("T", 0), scores["E"])
    return None


def attach_self_scores(entry, scores):
    """Copy Claude's own scores onto a new deck entry when the scorer never rated the card (self_scored)."""
    if scores and scores.get("self_scored"):
        entry.update({k: scores[k] for k in ("M", "T", "E", "R", "total", "purpose")}, self_scored=True)
    return entry


def purpose_misses(deck):
    """Theme-slot cards whose scores fail the purpose gate: in the deck only because too few candidates passed."""
    return [d["name"] for d in deck if d["slot"] == "synergy" and not d.get("pet") and defensible(d) is False]
```

`defensible`, `add_scores` and the others use `total` and `_clamp`, which are defined above them in the file. Place the block after `_clamp` if `MAX_LINKS` sits above `total`.

2. In `design_pool`, replace the theme-slot list comprehension (the `pool += [dict(e, score=e["total"] / 10, ...) for e in scored if e["name"] not in role_names]`) with:

```python
    pool += [dict(e, score=e["total"] / 10 - (GATE_PENALTY if defensible(e) is False else 0),
                  primary="synergy" if e["primary"] in builder.ROLE_SLOTS else e["primary"])
             for e in scored if e["name"] not in role_names]
```

   Add to `design_pool`'s docstring: "A gate-failing scored card (spec J) sits GATE_PENALTY lower, so it fills a theme slot only when too few cards pass."

3. In `balance_jobs`, replace the `ranked = sorted(...)` line with:

```python
    ranked = sorted((e for e in pool if "total" in e and e["primary"] != "land" and defensible(e) is not False),
                    key=lambda e: -e["total"])
```

4. In `upgrade_roles`, inside the `if j is not None:` refill, change the generator to skip gate-failing cards:

```python
            fill = next((e for e in sorted(scored, key=lambda e: -e["total"]) if e["name"] not in used
                         and defensible(e) is not False and legal(e, others, "synergy")), None)
```

5. In `assemble`, replace its `return` line with:

```python
    deck = [dict(d, purpose_ok=False) if d["slot"] == "synergy" and defensible(d) is False else d for d in deck]
    return deck, pool, combos, upgrades + moves
```

6. Replace `role_floor` with:

```python
def role_floor(cdb, old, card, by_pool=None, claimed=None, gate=False):
    """A slot keeps its function. Role slots: the add must actually do the job (performs) and, when both are scored,
    be at least as strong mechanically as the card it replaces. Theme slots, with gate=True (Design builds): the add
    needs a defensible purpose (spec J), judged on add_scores: the pool's scores, else Claude's claim."""
    slot = old["slot"]
    if slot == "synergy":
        return purpose_floor(add_scores(card, by_pool, claimed)) if gate else None
    if slot not in builder.ROLE_SLOTS:
        return None
    if not performs(cdb, card, slot):
        return "the deck needs this %s slot, and %s doesn't fill that role" % (slot, card["name"])
    new_m = (by_pool or {}).get(card["name"], {}).get("M")
    if new_m is not None and new_m < old.get("M", BASE_M):
        return "%s is weaker at the %s job (mechanics %d vs %d)" % (card["name"], slot, new_m, old.get("M", BASE_M))
    return None
```

7. In `apply_changes`:
   - Replace `reason = reason or role_floor(cdb, old, card, by_pool)` with `reason = reason or role_floor(cdb, old, card, by_pool, claimed=ch, gate=True)`.
   - Directly after `new.update({k: e[k] for k in DESIGN_KEYS if k in e})`, add `attach_self_scores(new, add_scores(card, by_pool, ch))`.

8. In `CURATE_SCHEMA`, replace the `"changes"` entry with:

```python
        "changes": {"type": "array", "items": {"type": "object", "properties": {
            "cut": _STR, "add": _STR, "job": _STR, "why": _STR, "M": {"type": "integer"}, "T": {"type": "integer"},
            "E": {"type": "integer"}, "R": {"type": "integer"}, "purpose": {"type": "string", "enum": PURPOSES}},
            "required": ["cut", "add", "job", "why", "M", "T", "E", "R", "purpose"], "additionalProperties": False}},
```

9. In `CURATE_SYSTEM`, add this bullet at the end of the "Rules for changes" list, after `... At most 15 changes; fewer is fine.`:

```
- Score every card you add on the scoring rubric (M, T, E, R and its purpose). Code checks those scores for a \
defensible purpose; when the scorer already rated the card, its scores are used instead of yours, so score honestly.
```

   Then append the rubric itself to the end of `CURATE_SYSTEM`. Leave the existing text unchanged and write after it:

```python
CURATE_SYSTEM += "\n\nThe scoring rubric for cards you add:\n" + SCORE_RUBRIC
```

- [ ] **Step 4: Report misses and self-scored cards in `pcb/designmode.py`**

Directly before `rep = curate.report(...)`, add:

```python
    misses = curate.purpose_misses(deck)
    if misses:
        limitations.append("%d theme cards have no defensible purpose: too few candidates passed the purpose gate, so "
                           "the best of the rest fill those slots (%s)." % (len(misses), ", ".join(misses)))
```

In the returned `"design_mode"` dict, add after `"grades": grades,`:

```python
                            "purpose_misses": misses, "self_scored": sum(1 for d in deck if d.get("self_scored")),
```

- [ ] **Step 5: Run the tests**

Run: `.venv/bin/python -m unittest tests.test_curate tests.test_designmode tests.test_deckbrief tests.test_revise tests.test_app_design -v`
Expected: all pass.
- `test_deckbrief`'s `apply_changes` calls are rejected before the gate (pet, never-card).
- `test_revise` doesn't pass `gate`, so Precon revisions are unchanged.

- [ ] **Step 6: Run the gate**

Run: `.venv/bin/python -m unittest discover -s tests -t .`
Expected: OK.

- [ ] **Step 7: Commit**

```bash
git add pcb/curate.py pcb/designmode.py tests/test_curate.py
git commit -m "Every theme card needs a defensible purpose: the gate in assembly, balancing and every add

Spec J. M >= 2, and one of M/T/E >= 4 or two >= 3; generic filler (T <= 1 and
E <= 2) only at M 5. fill_deck is shared and has no floor, so gate-failing cards
sit GATE_PENALTY lower in the design pool and fill a theme slot only when too few
pass, then are counted. Adds are judged on the pool's scores when the scorer rated
the card (anti-gaming), else on Claude's own claim, marked self_scored. Role slots
keep performs and role_floor.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 7c: Comment revisions self-score their adds; the purpose gate checks them in Design builds (spec J)

**Files:**
- Modify:
  - `pcb/revise.py`: `SYSTEM`, `SCHEMA`, `apply`, and `revise`'s return value.
  - `app.py` (`api_revise` keeps the count).
  - `tests/test_app_memory.py`: the fake `revise` result in `Revise.fake` gains `"self_scored": 0`, since `revise.revise` now always returns it.
- Test: `tests/test_revise.py`, new class `DesignGate`.

**Interfaces:**
- Consumes: `curate.SCORE_RUBRIC`, `PURPOSES`, `add_scores`, `attach_self_scores` and `role_floor(..., claimed, gate)` from Tasks 7 and 7b.
- Produces:
  - revise change items carrying `M, T, E, R, purpose`, all required;
  - `revise.apply` gating theme-slot adds when `state["mode"] == "design"`, and attaching self-scores there only;
  - applied rows carrying `self_scored`;
  - `revise.revise(...)` returning `"self_scored": n`;
  - `state["revise"]["self_scored"]` in the app.

Note: this changes revise's prompt and schema, so earlier revise answers miss the cache and re-run once. That's expected.

- [ ] **Step 1: Write the failing tests**

In `tests/test_revise.py`, add `import copy` if it isn't imported, and add:

```python
class DesignGate(unittest.TestCase):
    """Spec J: in Design builds, comment revisions self-score their adds and the purpose gate checks them."""

    def setUp(self):
        self.cdb, self.model = helpers.cdb(), helpers.model()
        self.st = copy.deepcopy(helpers.design_state())
        self.pool = {e["name"]: e for e in self.st["pool"]}
        self.cut = next(d["name"] for d in self.st["deck"] if d["slot"] == "synergy" and not d.get("pet")
                        and self.pool.get(d["name"], {}).get("staple_rate", 0) < curate.STAPLE)
        taken = set(self.pool) | {d["name"] for d in self.st["deck"]}
        self.unscored = next(c["name"] for c in self.cdb.by_id.values() if c["name"] not in taken
                             and not c.get("game_changer") and roles.primary_role(self.cdb.roles(c)) == "synergy"
                             and not designer._is_tutor(self.cdb, c)
                             and designer.why_not(self.cdb, c, self.st["info"], 2, 25.0, self.st["deck"]) is None)

    def apply(self, add, scores, state=None):
        m, t, e, r = scores
        ch = {"cut": self.cut, "add": add, "why": "w", "M": m, "T": t, "E": e, "R": r, "purpose": "thematic"}
        return revise.apply(self.cdb, self.model, state or self.st, {"changes": [ch]})

    def test_an_unscored_add_that_fails_the_gate_is_refused(self):
        deck, applied, rejected = self.apply(self.unscored, (1, 5, 1, 2))
        self.assertEqual(applied, [])
        self.assertIn("fails the purpose gate: M1 T5 E1", rejected[0]["reason"])

    def test_an_unscored_add_that_passes_is_self_scored(self):
        deck, applied, rejected = self.apply(self.unscored, (4, 4, 3, 3))
        new = next(d for d in deck if d["name"] == self.unscored)
        self.assertEqual((new["M"], new["T"], new["E"], new["R"], new["self_scored"]), (4, 4, 3, 3, True))
        self.assertTrue(applied[0]["self_scored"])

    def test_the_scorers_scores_beat_a_higher_claim(self):
        used = {d["name"] for d in self.st["deck"]}
        name = next(n for n, e in self.pool.items() if "total" in e and n not in used and e["primary"] != "land"
                    and not e["card"].get("game_changer") and not designer._is_tutor(self.cdb, e["card"])
                    and designer.why_not(self.cdb, e["card"], self.st["info"], 2, 25.0, self.st["deck"]) is None)
        st = copy.deepcopy(self.st)
        for e in st["pool"]:
            if e["name"] == name:
                e.update(M=1, T=1, E=1)
        deck, applied, rejected = self.apply(name, (5, 5, 5, 5), st)
        self.assertEqual(applied, [])
        self.assertIn("fails the purpose gate: M1 T1 E1", rejected[0]["reason"])

    def test_precon_revisions_are_not_gated(self):
        st = helpers.precon_state()
        pool = {e["name"]: e for e in st["pool"]}
        cut = next(e["name"] for e in st["deck"] if e["slot"] == "synergy"
                   and pool.get(e["name"], {}).get("staple_rate", 0) < curate.STAPLE)
        used = {e["name"] for e in st["deck"]}
        add = next(e["name"] for e in st["pool"] if e["name"] not in used and e["primary"] == "synergy"
                   and designer.why_not(self.cdb, e["card"], st["info"], 2, 25.0, st["deck"]) is None)
        ch = {"cut": cut, "add": add, "why": "w", "M": 1, "T": 5, "E": 1, "R": 2, "purpose": "thematic"}
        deck, applied, rejected = revise.apply(self.cdb, self.model, st, {"changes": [ch]})
        self.assertEqual(len(applied), 1)
        self.assertNotIn("self_scored", next(d for d in deck if d["name"] == add))

    def test_curation_and_revise_give_the_same_verdict(self):
        card = self.cdb.by_name[self.unscored.lower()]
        old = next(d for d in self.st["deck"] if d["name"] == self.cut)
        claim = {"M": 1, "T": 5, "E": 1, "R": 2, "purpose": "thematic"}
        said = curate.role_floor(self.cdb, old, card, self.pool, claimed=claim, gate=True)
        _, _, rejected = self.apply(self.unscored, (1, 5, 1, 2))
        self.assertEqual(rejected[0]["reason"], said)

    def test_the_prompt_and_schema_ask_for_scores(self):
        self.assertTrue(set("MTER") <= set(revise.SCHEMA["properties"]["changes"]["items"]["required"]))
        self.assertIn(curate.SCORE_RUBRIC, revise.SYSTEM)
```

- [ ] **Step 2: Run them to verify they fail**

Run: `.venv/bin/python -m unittest tests.test_revise -v`
Expected: the gate and self-score tests fail (`applied` isn't empty, and there's no `self_scored`), and the schema test fails.

- [ ] **Step 3: Implement in `pcb/revise.py`**

1. In `SYSTEM`, add this bullet after `- Don't create 2-card infinite combos at brackets 1-3.`:

```
- Score every card you add (M, T, E, R and its purpose) on the rubric at the end. In Design decks code checks those \
scores for a defensible purpose, and the deck scorer's own scores win when it already rated the card, so score \
honestly.
```

   Then, below the `SYSTEM = """..."""` assignment, add:

```python
SYSTEM += "\n\nThe scoring rubric for cards you add:\n" + curate.SCORE_RUBRIC
```

2. Replace the `"changes"` entry of `SCHEMA` with:

```python
        "changes": {"type": "array", "items": {"type": "object", "properties": {
            "cut": _STR, "add": _STR, "why": _STR, "M": {"type": "integer"}, "T": {"type": "integer"},
            "E": {"type": "integer"}, "R": {"type": "integer"}, "purpose": {"type": "string", "enum": curate.PURPOSES}},
            "required": ["cut", "add", "why", "M", "T", "E", "R", "purpose"], "additionalProperties": False}},
```

3. In `apply`:
   - Add `design = state.get("mode") == "design"  # the purpose gate is Design-only; Precon revisions validate as before` as the first line after the `info, bracket, max_price = ...` line.
   - Replace `reason = reason or curate.role_floor(cdb, old, card, by_pool)` with `reason = reason or curate.role_floor(cdb, old, card, by_pool, claimed=ch, gate=design)`.
   - Directly after `new.update({k: e[k] for k in curate.DESIGN_KEYS if k in e})`, add:

```python
        if design:
            curate.attach_self_scores(new, curate.add_scores(card, by_pool, ch))
```

   - In the `applied.append({...})` call, add `"self_scored": bool(new.get("self_scored")),`.

4. In `revise`, add `"self_scored": sum(1 for a in applied if a.get("self_scored")),` to the returned dict.

5. In `app.py` `api_revise`, add `"self_scored": out["self_scored"],` to the `state["revise"] = {...}` dict.

6. In `tests/test_app_memory.py` `Revise.fake`, add `"self_scored": 0,` to the dict `run` returns, after `"rejected": [],`. The fake stands in for `revise.revise`, whose result now always carries the count.

- [ ] **Step 4: Run the tests**

Run: `.venv/bin/python -m unittest tests.test_revise tests.test_app_memory tests.test_curate -v`
Expected: all pass. The existing Precon-mode revise tests send no scores and stay ungated.

- [ ] **Step 5: Run the gate**

Run: `.venv/bin/python -m unittest discover -s tests -t .`
Expected: OK.

- [ ] **Step 6: Commit**

```bash
git add pcb/revise.py app.py tests/test_revise.py tests/test_app_memory.py
git commit -m "Comment revisions self-score their adds; the purpose gate checks them in Design builds

Spec J. Revise reuses the scoring rubric (curate.SCORE_RUBRIC) and the same helper
as curation: the pool's scores win when the scorer rated the card, else Claude's
clamped claim, marked self_scored; the gate sits in role_floor, so curation and
revise can't drift apart. Precon-mode revisions carry the scores but aren't gated.
Changing the prompt and schema means earlier revise answers re-run once.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---
### Task 8: `pcb/packages.py`: relationships, cohesion, package status, closing paths, essentials, `on_type` (spec C, D, H, K; step 3b)

**Files:**
- Create: `pcb/packages.py`
- Test: `tests/test_packages.py` (create)

**Interfaces:**
- Consumes: `curate.REMINDER_RX`, `curate.job_counts`, `designer._lookup`, `directions.chosen`.
- Produces:
  - constants `packages.TYPES`, `WEAK_RELATIONSHIPS` (2), `WEAK_ISOLATED_SHARE` (1/3), `PATH_NOTE`.
  - `clean_text(s) -> str`.
  - `creature_types(card) -> set`. `{"*"}` means Changeling.
  - `on_type(card, commanders) -> bool`.
  - `verify_relationships(cdb, deck, relationships, brief, commanders=()) -> (rels, dropped_names)`. Each rel is `{cards, package, type, how, quotes: [{card, text, found}], evidence: "quoted"|"inferred"|"thematic"}`.
  - `links_graph(pool) -> {name: set(names)}`.
  - `evaluate(deck, pool, brief, rels, commanders=()) -> {"packages": [...], "isolated": [names], "on_type": {"cards", "theme_slots"}}`. Each package is `{id, name, loop, essential, twist, live: True|False|None, weak, jobs: [{id, part, have, min}], cards, relationships, on_type}`.
  - `closing_check(cdb, deck, brief, paths, commanders=()) -> {primary, backup, short, no_backup, note}`. Each path is `{how, cards, depends_on, vulnerable_to, missing}`.
  - `essentials_status(deck, brief, cbrief, claimed=(), commanders=()) -> [{id, what, kind, package, expressed: True|False|None, status, why}]`.
  - Everywhere: `commanders` is the list of commander card dicts (and the partner's). It counts as deck cards.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_packages.py`:

```python
"""pcb.packages: relationships, cohesion, package status, closing paths, essentials and on_type. Offline."""
import unittest

from pcb import directions, identity, packages
from tests import helpers

ANOWON = "Anowon, the Ruin Thief"
ENFORCER_QUOTE = "Whenever this creature or another Rogue you control enters, each opponent mills two cards"
BLADE_QUOTE = "this creature can't be blocked"


def entry(name, slot="synergy", jobs=()):
    return {"name": name, "qty": 1, "slot": slot, "card": helpers.card(name), "jobs": list(jobs)}


class Fixture(unittest.TestCase):
    def setUp(self):
        self.brief = identity.normalize(helpers.FAKE_IDENTITY)
        for j in self.brief["jobs"]:
            j["min"] = 1
        self.deck = [entry("Slither Blade", jobs=["rogue_bodies", "evasion"]), entry("Shadow Stinger", jobs=["rogue_bodies"]),
                     entry("Thieves' Guild Enforcer", jobs=["rogue_bodies"]), entry("Blasphemous Edict"),
                     entry("Darksteel Plate"), entry("Sol Ring", slot="ramp")]
        self.cmdrs = [helpers.card(ANOWON)]

    @staticmethod
    def rel(cards, package="rogues", type_="synergy", quotes=()):
        return {"cards": list(cards), "package": package, "type": type_, "how": "h", "quotes": list(quotes)}


class Relationships(Fixture):
    def test_quoted_needs_a_found_quote_from_every_card(self):
        both = [{"card": "Thieves' Guild Enforcer", "text": ENFORCER_QUOTE.upper()},
                {"card": "Slither Blade", "text": BLADE_QUOTE}]
        rels = [self.rel(["Thieves' Guild Enforcer", "Slither Blade"], type_="rules", quotes=both),
                self.rel(["Thieves' Guild Enforcer", "Slither Blade"], type_="rules",
                         quotes=[{"card": "Thieves' Guild Enforcer", "text": "a paraphrase that isn't printed"},
                                 {"card": "Slither Blade", "text": BLADE_QUOTE}]),
                self.rel(["Thieves' Guild Enforcer", "Slither Blade"], type_="rules", quotes=both[:1]),  # one side
                self.rel(["Shadow Stinger", "Slither Blade"], package="nope", type_="theme"),
                self.rel(["Shadow Stinger", "Slither Blade"], package="Rogues")]
        out, dropped = packages.verify_relationships(helpers.cdb(), self.deck, rels, self.brief)
        self.assertEqual([r["evidence"] for r in out], ["quoted", "inferred", "inferred", "thematic", "inferred"])
        self.assertEqual([r["package"] for r in out[3:]], ["", "rogues"])  # unknown ids clear; names resolve
        self.assertEqual(dropped, [])

    def test_reminder_text_is_stripped_before_matching(self):
        real = "you draw a card. (To mill a card, a player puts the top card of their library into their graveyard.)"
        only_reminder = "a player puts the top card of their library into their graveyard"
        rels = [self.rel([ANOWON, "Slither Blade"], "mill", "rules",
                         [{"card": ANOWON, "text": t}, {"card": "Slither Blade", "text": BLADE_QUOTE}])
                for t in (real, only_reminder)]
        out, _ = packages.verify_relationships(helpers.cdb(), self.deck, rels, self.brief, self.cmdrs)
        self.assertEqual([r["evidence"] for r in out], ["quoted", "inferred"])

    def test_the_commander_counts_as_a_deck_card(self):
        rels = [self.rel([ANOWON, "Slither Blade"], "rogues", "rules",
                         [{"card": ANOWON, "text": "other rogues you control get +1/+1"},
                          {"card": "Slither Blade", "text": BLADE_QUOTE}])]
        out, dropped = packages.verify_relationships(helpers.cdb(), self.deck, rels, self.brief, self.cmdrs)
        self.assertEqual(([r["evidence"] for r in out], dropped), (["quoted"], []))
        self.assertEqual(packages.verify_relationships(helpers.cdb(), self.deck, rels, self.brief)[1], [ANOWON])

    def test_cards_outside_the_deck_drop_the_entry(self):
        rels = [self.rel(["Slither Blade", "Lightning Bolt"]), self.rel(["Slither Blade"])]
        out, dropped = packages.verify_relationships(helpers.cdb(), self.deck, rels, self.brief)
        self.assertEqual((out, dropped), ([], ["Lightning Bolt"]))


class Cohesion(Fixture):
    def test_links_count_both_ways(self):
        g = packages.links_graph([{"name": "A", "links": ["B"]}, {"name": "B", "links": []}, {"name": "C"}])
        self.assertEqual((g["A"], g["B"]), ({"B"}, {"A"}))

    def test_isolated_live_and_weak(self):
        pool = [{"name": "Darksteel Plate", "links": ["Slither Blade"]}]
        rels = [dict(self.rel(["Slither Blade", "Shadow Stinger"]), evidence="inferred")]
        out = packages.evaluate(self.deck, pool, self.brief, rels, self.cmdrs)
        self.assertEqual(out["isolated"], ["Thieves' Guild Enforcer", "Blasphemous Edict"])  # no relationship, no link
        by = {p["id"]: p for p in out["packages"]}
        self.assertEqual((by["rogues"]["live"], by["rogues"]["weak"]), (True, True))  # one relationship < 2
        self.assertEqual(by["rogues"]["cards"], ["Slither Blade", "Shadow Stinger", "Thieves' Guild Enforcer"])
        self.assertFalse(by["mill"]["live"])  # no card holds its job
        self.assertTrue(by["mill"]["twist"])
        rels.append(dict(self.rel(["Shadow Stinger", "Thieves' Guild Enforcer"]), evidence="inferred"))
        again = packages.evaluate(self.deck, pool, self.brief, rels, self.cmdrs)
        self.assertFalse({p["id"]: p for p in again["packages"]}["rogues"]["weak"])
        self.assertNotIn("Thieves' Guild Enforcer", again["isolated"])

    def test_a_relationship_with_the_commander_gives_a_partner(self):
        rels = [dict(self.rel([ANOWON, "Blasphemous Edict"], package=""), evidence="thematic")]
        out = packages.evaluate(self.deck, [], self.brief, rels, self.cmdrs)
        self.assertNotIn("Blasphemous Edict", out["isolated"])

    def test_a_package_without_jobs_is_not_code_checked(self):
        directions.chosen(self.brief["directions"])["packages"].append(
            {"id": "extra", "name": "Extra", "loop": "", "essential": False, "twist": False})
        by = {p["id"]: p for p in packages.evaluate(self.deck, [], self.brief, [], self.cmdrs)["packages"]}
        self.assertIsNone(by["extra"]["live"])

    def test_on_type_counts_shared_creature_types(self):
        out = packages.evaluate(self.deck, [], self.brief, [], self.cmdrs)
        self.assertEqual(out["on_type"], {"cards": 3, "theme_slots": 5})  # three Rogues; Edict and Plate aren't
        self.assertEqual({p["id"]: p["on_type"] for p in out["packages"]}, {"rogues": 3, "evasion": 1, "mill": 0})


class OnType(unittest.TestCase):
    def test_faces_kindred_and_changeling_count_and_human_does_not(self):
        cmd = [{"type_line": "Legendary Creature — Human Rogue"}]
        cases = [({"type_line": "Creature — Snake Rogue"}, True),
                 ({"type_line": "Kindred Instant — Rogue"}, True),
                 ({"type_line": "Artifact // Creature — Construct Rogue"}, True),
                 ({"type_line": "Creature — Shapeshifter", "keywords": ["Changeling"]}, True),
                 ({"type_line": "Creature — Human Wizard"}, False),  # Human alone, as in creative._flavor
                 ({"type_line": "Artifact — Equipment"}, False),
                 ({"type_line": "Enchantment — Aura"}, False)]
        for card, want in cases:
            with self.subTest(card=card["type_line"]):
                self.assertIs(packages.on_type(card, cmd), want)


class Closing(Fixture):
    def path(self, cards, how="h"):
        return {"how": how, "cards": list(cards), "depends_on": ["x"], "vulnerable_to": ["y"]}

    def test_membership_coverage_and_backup(self):
        paths = {"primary": self.path(["Slither Blade", "Lightning Bolt"], "Rogues connect"),
                 "backup": self.path([], "")}
        directions.chosen(self.brief["directions"])["win_path"]["needs"] = ["commander", "mill_payoffs"]
        out = packages.closing_check(helpers.cdb(), self.deck, self.brief, paths, self.cmdrs)
        self.assertEqual(out["primary"]["missing"], ["Lightning Bolt"])
        self.assertEqual(out["short"], ["Mill payoffs"])
        self.assertTrue(out["no_backup"])
        self.assertEqual(out["note"], packages.PATH_NOTE)

    def test_a_path_naming_the_commander_is_not_missing_it(self):
        p = self.path([ANOWON, "Slither Blade"])
        out = packages.closing_check(helpers.cdb(), self.deck, self.brief, {"primary": p, "backup": p}, self.cmdrs)
        self.assertEqual(out["primary"]["missing"], [])
        self.assertFalse(out["no_backup"])


class Essentials(Fixture):
    def test_expressed_through_the_package_and_claims_attached(self):
        cb = directions.creative_brief(self.brief)
        out = packages.essentials_status(self.deck, self.brief, cb, [{"id": "heist", "status": "kept", "why": "w"}])
        self.assertEqual({e["id"]: e["expressed"] for e in out}, {"heist": True, "mood": None})
        self.assertEqual((out[0]["status"], out[0]["why"]), ("kept", "w"))
        bare = [dict(d, jobs=[]) for d in self.deck]
        self.assertFalse(packages.essentials_status(bare, self.brief, cb)[0]["expressed"])

    def test_an_interaction_essential_is_checked_through_its_named_cards(self):
        cb = directions.creative_brief(self.brief)  # its interaction names Thieves' Guild Enforcer
        cb["essentials"].append({"id": "steal", "what": "w", "kind": "interaction", "package": ""})

        def status(deck, commanders=()):
            return {e["id"]: e["expressed"] for e in packages.essentials_status(deck, self.brief, cb, (), commanders)}
        self.assertTrue(status(self.deck)["steal"])
        self.assertFalse(status([d for d in self.deck if d["name"] != "Thieves' Guild Enforcer"])["steal"])
        cb["interactions"] = [dict(i, cards=[ANOWON]) for i in cb["interactions"]]
        self.assertIsNone(status(self.deck, self.cmdrs)["steal"])  # the commander is always there: not a check
        cb["interactions"] = [dict(i, cards=[]) for i in cb["interactions"]]
        self.assertIsNone(status(self.deck)["steal"])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run them to verify they fail**

Run: `.venv/bin/python -m unittest tests.test_packages -v`
Expected: `ImportError: cannot import name 'packages' from 'pcb'`.

- [ ] **Step 3: Create `pcb/packages.py`**

```python
"""Code checks on a finished Design deck: relationships, cohesion (connectivity and package status), closing paths,
essentials and the on_type diagnostic (docs/superpowers/specs/2026-10-14-concepts-packages-design.md, C, D, H, K).

Nothing here proves an interaction or a win. A relationship is "quoted" when every one of its cards has a quote and
code finds every quoted phrase in that card's rules text (reminder text stripped), "thematic" when it's a story or
tone link, and "inferred" otherwise. A closing path is checked for membership and coverage only. The commander (and
partner) counts as a deck card in every membership check. on_type is descriptive: never a trigger or a goal.
"""
import collections

from . import curate, designer, directions

TYPES = ("rules", "synergy", "theme")
WEAK_RELATIONSHIPS = 2  # hypothesis: a package with fewer relationships among its cards is weakly connected
WEAK_ISOLATED_SHARE = 1 / 3  # hypothesis: ...or with more than this share of its theme-slot cards isolated
PATH_NOTE = "Membership and coverage checked by code; whether the path actually wins is untested."
TYPE_FACES = ("Creature", "Kindred", "Tribal")  # faces whose subtypes are creature types


def clean_text(s):
    """Rules text as quotes are matched: reminder text out, whitespace collapsed, lower case."""
    return " ".join(curate.REMINDER_RX.sub("", s or "").split()).lower()


def creature_types(card):
    """The creature types on every face of a card: a creature back face and a Kindred spell count. A Changeling is
    every type ({"*"})."""
    if "Changeling" in (card.get("keywords") or []):
        return {"*"}
    out = set()
    for face in (card.get("type_line") or "").split("//"):
        main, _, sub = face.partition("—")
        if any(t in main for t in TYPE_FACES):
            out |= set(sub.split())
    return out


def on_type(card, commanders):
    """Shares a creature type with the commander. Human alone doesn't count, as in creative._flavor."""
    mine = set().union(*(creature_types(c) for c in commanders or () if c)) - {"Human", "*"}
    theirs = creature_types(card)
    return bool(mine) and ("*" in theirs or bool(theirs & mine))


def _packages(brief):
    return [p for p in directions.chosen(brief["directions"]).get("packages") or [] if isinstance(p, dict)]


def verify_relationships(cdb, deck, relationships, brief, commanders=()):
    """Claude's relationships, checked. Every card must resolve offline and be in the deck (the commanders count),
    with 2-3 distinct cards, or the entry is dropped (its missing names are returned). The package must be one of the
    chosen direction's, by id or by name, else "". The type defaults to synergy. Returns (relationships, dropped)."""
    in_deck = {d["name"]: d for d in deck}
    in_deck.update({c["name"]: {"name": c["name"], "card": c} for c in commanders or () if c})
    ref = {}
    for p in _packages(brief):
        ref.setdefault((p.get("name") or "").lower(), p["id"])
    ref.update({p["id"]: p["id"] for p in _packages(brief)})  # ids win over names
    out, dropped = [], []
    for r in relationships or []:
        raw = [str(n) for n in r.get("cards") or []]
        names = list(dict.fromkeys((designer._lookup(cdb, n) or {}).get("name") or n for n in raw))
        missing = [n for n in names if n not in in_deck]
        if missing or not 2 <= len(names) <= 3:
            dropped += missing
            continue
        rtype = r.get("type") if r.get("type") in TYPES else "synergy"
        quotes = []
        for q in r.get("quotes") or []:
            name = (designer._lookup(cdb, q.get("card")) or {}).get("name") or str(q.get("card") or "")
            text = clean_text(q.get("text"))
            found = bool(text) and name in names and text in clean_text(in_deck[name]["card"].get("oracle_text"))
            quotes.append({"card": name, "text": q.get("text") or "", "found": found})
        quoted = (rtype == "rules" and bool(quotes) and all(q["found"] for q in quotes)
                  and {q["card"] for q in quotes} >= set(names))
        pkg = str(r.get("package") or "")
        out.append({"cards": names, "package": ref.get(pkg, ref.get(pkg.lower(), "")), "type": rtype,
                    "how": r.get("how") or "", "quotes": quotes,
                    "evidence": "thematic" if rtype == "theme" else "quoted" if quoted else "inferred"})
    return out, list(dict.fromkeys(dropped))


def links_graph(pool):
    """Undirected graph of the scorer's links (name -> set of names): a link either card claims counts both ways.
    Links are name-only and inferred: code never checks them."""
    g = collections.defaultdict(set)
    for e in pool:
        for n in e.get("links") or []:
            g[e["name"]].add(n)
            g[n].add(e["name"])
    return g


def evaluate(deck, pool, brief, relationships, commanders=()):
    """Cohesion for the chosen direction: package status and connectivity.

    live: True/False when the package has jobs (every one at its minimum); None when it has none (not code-checked).
    isolated: a theme-slot card (slot "synergy") with no relationship and no scorer link to another deck card (spec
    C); the commanders count as deck cards. weak: fewer than WEAK_RELATIONSHIPS relationships among the package's
    cards, or more than WEAK_ISOLATED_SHARE of its theme-slot cards isolated. on_type (spec H): cards sharing a
    creature type with the commander, per package and across the theme slots; descriptive only."""
    counts = curate.job_counts(deck, brief["jobs"])
    jobs_of = collections.defaultdict(list)
    for j in brief["jobs"]:
        jobs_of[j.get("package") or ""].append(j)
    names = {d["name"] for d in deck} | {c["name"] for c in commanders or () if c}
    graph = links_graph(pool)
    partners = collections.defaultdict(set)
    for r in relationships:
        for n in r["cards"]:
            partners[n] |= set(r["cards"]) - {n}
    for n in names:
        partners[n] |= (graph.get(n, set()) & names) - {n}
    isolated = [d["name"] for d in deck if d["slot"] == "synergy" and not partners[d["name"]]]
    typed = {d["name"] for d in deck if on_type(d["card"], commanders)}
    out = []
    for p in _packages(brief):
        mine = jobs_of[p["id"]]
        ids = {j["id"] for j in mine}
        cards = [d["name"] for d in deck if set(d.get("jobs") or []) & ids]
        rels = [r for r in relationships if r["package"] == p["id"] or set(r["cards"]) <= set(cards)]
        theme = [d["name"] for d in deck if d["slot"] == "synergy" and d["name"] in cards]
        alone = [n for n in theme if n in isolated]
        out.append({"id": p["id"], "name": p.get("name") or p["id"], "loop": p.get("loop") or "",
                    "essential": bool(p.get("essential")), "twist": bool(p.get("twist")),
                    "live": all(counts[j["id"]] >= j["min"] for j in mine) if mine else None,
                    "weak": len(rels) < WEAK_RELATIONSHIPS or (bool(theme) and len(alone) / len(theme)
                                                              > WEAK_ISOLATED_SHARE),
                    "jobs": [{"id": j["id"], "part": j.get("part") or "support", "have": counts[j["id"]],
                              "min": j["min"]} for j in mine],
                    "cards": cards, "relationships": rels, "on_type": sum(1 for n in cards if n in typed)})
    theme_slots = [d["name"] for d in deck if d["slot"] == "synergy"]
    return {"packages": out, "isolated": isolated,
            "on_type": {"cards": sum(1 for n in theme_slots if n in typed), "theme_slots": len(theme_slots)}}


def closing_check(cdb, deck, brief, paths, commanders=()):
    """Curation's primary and backup closing paths, checked for membership and coverage only. Returns {primary,
    backup, short (win-path jobs under their minimum), no_backup, note}; each path carries missing (named cards not
    in the deck; the commanders count)."""
    names = {d["name"] for d in deck} | {c["name"] for c in commanders or () if c}
    counts = curate.job_counts(deck, brief["jobs"])
    by_id = {j["id"]: j for j in brief["jobs"]}

    def path(p):
        p = p or {}
        cards = [(designer._lookup(cdb, n) or {}).get("name") or str(n) for n in p.get("cards") or []]
        return {"how": p.get("how") or "", "cards": cards, "depends_on": [str(x) for x in p.get("depends_on") or []],
                "vulnerable_to": [str(x) for x in p.get("vulnerable_to") or []],
                "missing": [n for n in cards if n not in names]}
    primary, backup = path((paths or {}).get("primary")), path((paths or {}).get("backup"))
    needs = (directions.chosen(brief["directions"]).get("win_path") or {}).get("needs") or []
    short = [by_id[n]["name"] for n in needs if n in by_id and counts[n] < by_id[n]["min"]]
    return {"primary": primary, "backup": backup, "short": short,
            "no_backup": not (backup["how"] or backup["cards"]), "note": PATH_NOTE}


def essentials_status(deck, brief, cbrief, claimed=(), commanders=()):
    """Each essential of the frozen creative brief with expressed: True/False when code can check it, None when it
    can't. A package essential: some deck card holds a job of its package. An interaction essential with no package:
    one of the brief's intended interactions' named cards (not the commander) is in the deck; a membership check, not
    proof the interaction works. A tone, or nothing to check against: None. claimed: curation's or the repair's
    statuses [{id, status, why}], attached as status and why."""
    held = {j for d in deck for j in d.get("jobs") or []}
    names = {d["name"] for d in deck}
    named = {n for i in cbrief.get("interactions") or [] for n in i.get("cards") or []} - \
        {c["name"] for c in commanders or () if c}
    pkg_jobs = collections.defaultdict(set)
    for j in brief["jobs"]:
        pkg_jobs[j.get("package") or ""].add(j["id"])
    said = {c.get("id"): c for c in claimed or []}
    out = []
    for e in cbrief.get("essentials") or []:
        jobs = pkg_jobs[e.get("package")] if e.get("package") else set()
        if jobs:
            expressed = bool(jobs & held)
        elif e.get("kind") == "interaction" and named:
            expressed = bool(named & names)
        else:
            expressed = None
        c = said.get(e["id"]) or {}
        out.append(dict(e, expressed=expressed, status=c.get("status") or "", why=c.get("why") or ""))
    return out
```

- [ ] **Step 4: Run the tests**

Run: `.venv/bin/python -m unittest tests.test_packages -v`
Expected: all pass. If a quote test fails, print the card's `oracle_text` with `helpers.card(name)["oracle_text"]`. The fixture quotes are copied from the card DB as of 2026-10-14; if a card's Oracle text changed, copy the phrase again as printed.

- [ ] **Step 5: Run the gate**

Run: `.venv/bin/python -m unittest discover -s tests -t .`
Expected: OK.

- [ ] **Step 6: Commit**

```bash
git add pcb/packages.py tests/test_packages.py
git commit -m "Add the deck checks: relationships with quote evidence, cohesion, closing paths, essentials, on_type

Spec C, D, H and K. A relationship is 'quoted' only when every card has a quote and
code finds each phrase in that card's rules text with reminder text stripped;
otherwise it's labelled inferred or thematic, never dropped. The commander counts as
a deck card. Isolated follows spec C exactly. Closing paths are checked for membership
and coverage only, and say so. An interaction essential without a package is checked
through the brief's named interaction cards. on_type is a diagnostic only.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---
### Task 9: Curation writes relationships, closing paths, essential statuses, stated purposes and a five-dimension self-check; the deck checks reach the result; density stays descriptive (spec C, D, H, K; step 3b, report only)

**Files:**
- Modify:
  - `pcb/curate.py`: `DIMENSIONS`, `CURATE_SYSTEM`, `_LIST`, `_PATH`, `CURATE_SCHEMA` (creative_check, relationships, closing_paths, essentials; signature and notes gain `purpose`), `apply_notes`, `curate_prompt(..., view=None)`, `curate(..., view=None)`.
  - `pcb/grounding.py`: `audit` no longer fails on low coverage (spec K); docstrings.
  - `pcb/designmode.py`: `cmdrs`; the package view before curation; the checks after pets and the combo revert; new result keys.
  - `precon.py`: the density line of the Design CLI.
  - `tests/helpers.py`: `FIVE_OK`, `FAKE_CURATION.creative_check`, `_pairs`, `fake_curation`, `run_fake_design` (curation replies become overrides on a passing fake).
- Test:
  - `tests/test_curate.py`: new class `CurationOutputs`.
  - `tests/test_designmode.py`: three tests.
  - `tests/test_grounding.py`: one test.

**Interfaces:**
- Consumes:
  - from Task 8: `packages.evaluate`, `verify_relationships`, `closing_check`, `essentials_status` and `PATH_NOTE`;
  - from Task 5: `directions.creative_brief`;
  - from Task 7: `curate.PURPOSES`.
- Produces:
  - `curate.DIMENSIONS == ["identity", "expression", "experience", "cohesion", "distinctiveness"]`.
  - `curate.curate_prompt(cdb, info, brief, skel, deck, pool, bracket, max_price, memory="", view=None)`.
  - `curate.curate(..., memory="", client=None, cache_dir=None, view=None)`.
  - Curation results carry:
    - `relationships`;
    - `closing_paths{primary, backup}`;
    - `essentials[{id, status, why}]`;
    - `creative_check[{dimension, answer, ok}]`;
    - `signature[].purpose` and `notes[].purpose`.
  - `apply_notes` sets a deck entry's `purpose` from its note when the note names a valid one.
  - New `design_mode` keys: `relationships`, `packages`, `isolated`, `on_type`, `closing_paths`, `essentials`.
  - `helpers.FIVE_OK`.
  - `helpers.fake_curation(deck, ident=None)`.
  - `helpers.run_fake_design(curation_reply=...)`, where `curation_reply` is one of:
    - `None`: the passing fake;
    - a dict: overrides on top of the passing fake;
    - `"refusal"`: the call fails;
    - a callable: answers as before.

- [ ] **Step 1: Write the failing tests**

In `tests/test_curate.py`, change the import to `from pcb import builder, curate, designer, discover, identity, packages, roles` and add:

```python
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
```

In `tests/test_designmode.py`, change the import to `from pcb import claude, designmode, packages` and add to `class Run`:

```python
    def test_the_deck_checks_reach_the_result(self):
        dm = helpers.design_state()["design_mode"]
        self.assertEqual({p["id"] for p in dm["packages"]}, {"rogues", "evasion", "mill"})
        self.assertTrue(all(len(p["cards"]) >= 3 for p in dm["packages"]),
                        [(p["id"], len(p["cards"])) for p in dm["packages"]])  # the fixture can drift: say so
        self.assertTrue(all(p["live"] and not p["weak"] for p in dm["packages"]))
        self.assertTrue(dm["relationships"] and all(r["evidence"] == "inferred" for r in dm["relationships"]))
        self.assertFalse(dm["closing_paths"]["no_backup"])
        self.assertEqual(dm["closing_paths"]["note"], packages.PATH_NOTE)
        self.assertEqual([(e["id"], e["expressed"], e["status"]) for e in dm["essentials"]],
                         [("heist", True, "kept"), ("mood", None, "kept")])
        self.assertEqual(set(dm["on_type"]), {"cards", "theme_slots"})
        json.dumps(dm)

    def test_relationships_naming_cards_outside_the_deck_are_dropped(self):
        reply = {"relationships": [{"cards": ["Lightning Bolt", "Slither Blade"], "package": "rogues",
                                    "type": "synergy", "how": "x", "quotes": []}]}
        dm = helpers.run_fake_design(curation_reply=reply)["design_mode"]
        self.assertEqual(dm["relationships"], [])
        self.assertTrue(any("Lightning Bolt" in x for x in dm["report"]["limitations"]))

    def test_a_relationship_with_the_commander_is_kept(self):
        rel = {"cards": ["Anowon, the Ruin Thief", "Slither Blade"], "package": "rogues", "type": "synergy",
               "how": "x", "quotes": []}
        dm = helpers.run_fake_design(curation_reply={"relationships": [rel]})["design_mode"]
        self.assertIn(["Anowon, the Ruin Thief", "Slither Blade"], [r["cards"] for r in dm["relationships"]])
        self.assertFalse(any("Anowon" in x for x in dm["report"]["limitations"]))
```

In `tests/test_grounding.py`, add to `class Audit`:

```python
    def test_low_density_is_descriptive_not_a_failure(self):
        st = helpers.design_state()
        brief = copy.deepcopy(st["design_mode"]["identity"])
        brief["concept"] = {}  # no concept words: almost nothing matches
        concept = grounding.build_concept(st["info"], brief, discover.FlavorIndex(NO_ARTS))
        deck = [dict(d, T=0) if "T" in d else d for d in st["deck"]]
        out = grounding.audit(deck, concept, [], st["pool"], flavor_eval.Printings(NO_ARTS))
        self.assertLess(out["coverage"], out["coverage_target"] - 0.15)
        self.assertFalse(any(r.startswith("coverage") for r in out["reasons"]))  # spec K: never a failure reason
```

- [ ] **Step 2: Run them to verify they fail**

Run: `.venv/bin/python -m unittest tests.test_curate.CurationOutputs tests.test_designmode tests.test_grounding.Audit -v`
Expected: failures and errors:
- the schema has no `relationships`;
- `curate_prompt` takes no `view`;
- `KeyError: 'packages'`;
- `apply_notes` stores no purpose;
- the audit still lists a coverage reason.

- [ ] **Step 3: Update `tests/helpers.py`**

1. Above `FAKE_CURATION`, add:

```python
FIVE_OK = [{"dimension": d, "answer": "Yes.", "ok": True}
           for d in ("identity", "expression", "experience", "cohesion", "distinctiveness")]
```

2. In `FAKE_CURATION`, replace `"creative_check": [{"question": "Recognizable?", "answer": "Yes", "ok": True}]` with `"creative_check": FIVE_OK`.

3. Below `FAKE_CURATION`, add:

```python
def _pairs(names):
    """Overlapping consecutive pairs: n >= 3 cards give n - 1 >= 2 relationships, so no live package (every fake job
    has min >= 3) falls under packages.WEAK_RELATIONSHIPS, and every card gets a partner when there are 2 or more."""
    return [names[i:i + 2] for i in range(len(names) - 1)]


def fake_curation(deck, ident=None):
    """A curation answer that passes every deck check for this draft: relationships chaining each package's cards,
    and the jobless theme cards, in overlapping pairs; a primary and a backup path that name no cards; every essential
    kept; five ok answers."""
    from pcb import directions, identity
    brief = identity.normalize(ident or FAKE_IDENTITY)
    letter = directions.chosen_letter(brief["directions"])
    groups = {}
    for j in brief["jobs"]:
        if letter in j["directions"]:
            groups.setdefault(j["package"], set()).add(j["id"])
    rels = []
    for pid, ids in groups.items():
        names = [d["name"] for d in deck if set(d.get("jobs") or []) & ids]
        rels += [{"cards": p, "package": pid, "type": "synergy", "how": "fake", "quotes": []} for p in _pairs(names)]
    loose = [d["name"] for d in deck if d["slot"] == "synergy" and not d.get("jobs")]
    rels += [{"cards": p, "package": "", "type": "synergy", "how": "fake", "quotes": []} for p in _pairs(loose)]
    path = {"how": "Rogues connect and mill.", "cards": [], "depends_on": ["Rogues connect"],
            "vulnerable_to": ["blockers"]}
    return dict(FAKE_CURATION, relationships=rels,
                closing_paths={"primary": path, "backup": dict(path, how="Beat down with evasive Rogues.")},
                essentials=[{"id": e["id"], "status": "kept", "why": "fake"}
                            for e in directions.chosen(brief["directions"])["essentials"]])
```

4. Replace `run_fake_design` with:

```python
def run_fake_design(name="Anowon, the Ruin Thief", identity_reply=None, curation_reply=None, art=b"jpeg",
                    progress=None):
    """designmode.run end to end with fake Claude replies, no combo lookups, no theme pages, no arts.db.
    The scoring reply is fake_scores over the real candidates (captured from discovery). curation_reply: None for
    fake_curation over the assembled draft (it passes every deck check), a dict of overrides on top of that,
    "refusal" to make that call fail, or a callable(request) -> dict."""
    from pcb import curate, designmode, discover, flavor_eval
    captured = {}
    real, real_assemble = discover.discover, curate.assemble

    def spy(*a, **k):
        captured.update(real(*a, **k))
        return captured

    def spy_assemble(*a, **k):
        out = real_assemble(*a, **k)
        captured["draft"] = out[0]
        return out

    def curation(kw):
        base = fake_curation(captured["draft"], identity_reply if isinstance(identity_reply, dict) else None)
        return dict(base, **curation_reply) if isinstance(curation_reply, dict) else base

    cur = curation_reply if curation_reply == "refusal" or callable(curation_reply) else curation
    replies = [identity_reply or FAKE_IDENTITY, lambda kw: fake_scores(captured["candidates"]), cur]
    with tempfile.TemporaryDirectory() as d, mock.patch.object(builder, "find_combos", return_value=[]), \
            mock.patch.object(discover, "discover", spy), mock.patch.object(curate, "assemble", spy_assemble):
        return designmode.run(cdb(), model(), name, client=SequenceClient(replies),
                              flavor=discover.FlavorIndex("/nonexistent"), art_loader=lambda url: art,
                              printings=flavor_eval.Printings("/nonexistent"),
                              progress=progress, cache_dir=d, fetch_theme=lambda s, t: None)
```

Existing tests that pass `dict(helpers.FAKE_CURATION, ...)` keep working: those dicts now override the passing fake.

- [ ] **Step 4: Extend curation in `pcb/curate.py`**

1. Below `NOTE = ...`, add:

```python
DIMENSIONS = ["identity", "expression", "experience", "cohesion", "distinctiveness"]  # the self-check, as the judge's
```

2. In `CURATE_SYSTEM`'s "How to choose." paragraph, replace the line

```
just because it is unusual. EDHREC popularity is not a reason by itself.
```

with

```
just because it is unusual. EDHREC popularity is not a reason by itself. Keep every essential in the creative brief \
alive in the final deck. Cohesion means cards that connect (relationships, packages), not the share of on-theme cards. \
The twist package (marked twist under Packages) expresses the commander through cards outside its own creature types \
and keyword: put its strongest cards among the signature picks and in relationships.
```

3. Replace the whole `- signature: 8-12 of the most important inclusions ...` bullet (3 lines, ending `never invent flavor for a staple.`) with:

```
- signature: 8-12 of the most important inclusions in the FINAL deck: role, purpose (mechanical, thematic, \
experiential or role: why it is in THIS deck), concept_link, and over (the plausible alternative it beat, or ""). For \
any card without a real theme link, staple or not, write concept_link "mechanical only" and explain its mechanical \
purpose honestly; never invent flavor.
```

4. Replace the whole `- creative_check: answer these about the final deck: ... marquee card?` bullet (4 lines) with:

```
- creative_check: one answer per dimension about the final deck, ok false when it falls short: identity (is the \
concept clear and specific to this commander?), expression (do the cards mechanically express the fantasy?), \
experience (does it play well: real decisions, memorable signature interactions, flexibility, satisfying games?), \
cohesion (do the cards connect into one plan and one theme, judged on the whole deck and not on the share of on-theme \
cards?), distinctiveness (choices a player wouldn't find alone that still do something; did popularity displace \
better fits?). This is your self-check; an ok false makes code reopen the deck once.
- relationships: the cards in the FINAL deck that work together, by package id from the Packages section: 2-3 cards \
each; the commander counts as a deck card, so name it exactly when it is part of the interaction; type rules (their \
rules text interacts: quote, for each card, the exact words of its rules text that make it work, copied as printed), \
synergy (they help each other without a direct rules interaction) or theme (a story or tone link). Code checks every \
quote word for word; a paraphrase, or a card left unquoted, is recorded as inferred. Cover every package, and tie each \
theme card to at least one other card where you honestly can.
- closing_paths: primary and backup: how the deck wins, the deck cards each path needs (the commander counts), what \
must be true for it (depends_on) and what stops it (vulnerable_to). Code checks only that the cards are in the deck, \
so don't overstate.
- essentials: for each essential in the creative brief: kept, changed or lost, and why.
```

5. Replace the `- notes: one for every nonland card ...` bullet (2 lines) with:

```
- notes: one for every nonland card in the final deck: a one-or-two-word label (enabler, payoff, ramp, interaction, \
protection, finisher, value engine, flavor...), its purpose (mechanical, thematic, experiential or role) and one or \
two sentences on what it does for THIS deck.
```

6. Replace the last bullet, `- If the chosen direction is "C-light" because ...` (2 lines, ending `"""`), with:

```
- If the chosen direction ends in "-light" (for example "C-light") because code found a job's card pool too thin, \
keep the original concept alive anyway: in the deck name, in 2-3 signature picks, and say so in identity."""
```

The `CURATE_SYSTEM += ...` rubric line from Task 7b stays below it.

7. Below `_STR = {"type": "string"}`, add:

```python
_LIST = {"type": "array", "items": _STR}
_PURPOSE = {"type": "string", "enum": PURPOSES}
_PATH = {"type": "object", "properties": {"how": _STR, "cards": _LIST, "depends_on": _LIST, "vulnerable_to": _LIST},
         "required": ["how", "cards", "depends_on", "vulnerable_to"], "additionalProperties": False}
```

8. In `CURATE_SCHEMA["properties"]`:
   - Replace the `"signature"` entry with:

```python
        "signature": {"type": "array", "items": {"type": "object", "properties": {
            "name": _STR, "role": _STR, "purpose": _PURPOSE, "concept_link": _STR, "over": _STR},
            "required": ["name", "role", "purpose", "concept_link", "over"], "additionalProperties": False}},
```

   - Replace the `"notes"` entry with:

```python
        "notes": {"type": "array", "items": {"type": "object", "properties": {
            "name": _STR, "label": _STR, "purpose": _PURPOSE, "why": _STR},
            "required": ["name", "label", "purpose", "why"], "additionalProperties": False}},
```

   - Replace the `"creative_check"` entry with the entries below.
   - Then append `"relationships", "closing_paths", "essentials"` to `CURATE_SCHEMA["required"]`.

```python
        "creative_check": {"type": "array", "items": {"type": "object", "properties": {
            "dimension": {"type": "string", "enum": DIMENSIONS}, "answer": _STR, "ok": {"type": "boolean"}},
            "required": ["dimension", "answer", "ok"], "additionalProperties": False}},
        "relationships": {"type": "array", "items": {"type": "object", "properties": {
            "cards": _LIST, "package": _STR, "type": {"type": "string", "enum": ["rules", "synergy", "theme"]},
            "how": _STR, "quotes": {"type": "array", "items": {"type": "object", "properties": {
                "card": _STR, "text": _STR}, "required": ["card", "text"], "additionalProperties": False}}},
            "required": ["cards", "package", "type", "how", "quotes"], "additionalProperties": False}},
        "closing_paths": {"type": "object", "properties": {"primary": _PATH, "backup": _PATH},
                          "required": ["primary", "backup"], "additionalProperties": False},
        "essentials": {"type": "array", "items": {"type": "object", "properties": {
            "id": _STR, "status": {"type": "string", "enum": ["kept", "changed", "lost"]}, "why": _STR},
            "required": ["id", "status", "why"], "additionalProperties": False}},
```

9. In `apply_notes`, replace the `d = dict(d, why=..., designer=True)` statement with:

```python
            d = dict(d, why=n.get("why") or d["why"], label=(n.get("label") or d.get("label") or "").lower()[:24],
                     designer=True)
            if n.get("purpose") in PURPOSES:  # curation's stated purpose (spec K); revise notes carry none
                d["purpose"] = n["purpose"]
```

10. In `curate_prompt`:
   - Change the signature to `def curate_prompt(cdb, info, brief, skel, deck, pool, bracket, max_price, memory="", view=None):`.
   - Right after the `Risks:` block, add the creative brief block below.
   - Right after the theme-jobs lines (the `lines += [... for j in brief["jobs"]]` that follows `# Theme jobs`), add the packages block below.
   - Replace the final `lines.append("\nCurate the deck. ...")` with the new final line below.

Creative brief block:

```python
    cb = directions.creative_brief(brief)
    lines.append("\n# Creative brief (keep it alive)")
    lines.append("Promise: %s Metaphor: %s Not the predictable list: %s" % (cb["promise"], cb["metaphor"],
                                                                           cb["distinction"]))
    lines += ["Essential %s (%s%s): %s" % (e["id"], e["kind"], ", package " + e["package"] if e["package"] else "",
                                           e["what"]) for e in cb["essentials"]]
    lines += ["Intended interaction: %s%s" % (i["how"], " (%s)" % ", ".join(i["cards"]) if i["cards"] else "")
              for i in cb["interactions"]]
    lines.append("Win path from step 1: %s Needs: %s." % (cb["win_path"]["how"] or "-",
                                                         ", ".join(cb["win_path"]["needs"]) or "-"))
```

Packages block:

```python
    if view:
        lines.append("\n# Packages (id | name | essential or optional, twist | loop | jobs: part have/target | cards "
                     "in the draft)")
        for p in view["packages"]:
            kind = ("essential" if p["essential"] else "optional") + (", twist" if p["twist"] else "")
            lines.append("%s | %s | %s | %s | %s | %s" % (
                p["id"], p["name"], kind, p["loop"] or "-",
                ", ".join("%s %s %d/%d" % (j["id"], j["part"], j["have"], j["min"]) for j in p["jobs"]) or "-",
                ", ".join(p["cards"]) or "-"))
        if view["isolated"]:
            lines.append("Theme cards tied to nothing yet (no relationship and no scorer link to a deck card; links "
                         "are name-only and unverified): " + ", ".join(view["isolated"]))
```

New final line:

```python
    lines.append("\nCurate the deck. Return identity, changes, selections, signature, alternatives, creative_check, "
                 "relationships, closing_paths, essentials and a note for every nonland card in the final deck.")
```

`on_type` stays out of the prompt: it's a diagnostic for the report, not something to steer by.

11. Replace `curate` with:

```python
def curate(cdb, info, brief, skel, deck, pool, bracket, max_price, memory="", client=None, cache_dir=None,
           view=None):
    prompt = curate_prompt(cdb, info, brief, skel, deck, pool, bracket, max_price, memory, view)
    call = claude.call(CURATE_SYSTEM, CURATE_SCHEMA, prompt, cache_dir or CACHE_DIR, client,
                       refusal_hint="The draft stays as code built it.", cutoff_hint="Try again.")
    return {"result": call["result"], "call": claude.call_meta(call)}
```

- [ ] **Step 5: Make density descriptive (spec K)**

In `pcb/grounding.py`:
1. In the module docstring's `audit` entry, change `flavor coverage vs a 60% target` to `flavor density (coverage; descriptive only, never a failure reason: spec K)`. Rewrap to the file's width.
2. In `audit`, delete these three lines:

```python
    if out["coverage"] < coverage_target - 0.15:
        out["reasons"].insert(0, "coverage %.0f%% is more than 15 points under the %.0f%% target"
                              % (100 * out["coverage"], 100 * coverage_target))
```

3. Append to `audit`'s docstring: ` Coverage is flavor density: reported, never a reason the audit fails (spec K: cohesion over density).`

`coverage_target` stays in the output, so saved builds and `test_audit_reports_coverage_consistency_and_distinctness` keep their shape.

In `precon.py` `design_cli`, replace the density `print(...)` (3 statements' worth of lines, starting `print("  Flavor coverage %d%% (target %d%%)`) with:

```python
        print("  Flavor density %d%% (descriptive, not a goal), a key card in the first 10 cards in %d%% of games%s."
              % (100 * a["coverage"], 100 * a["consistency"],
                 ", %d%% outside EDHREC's top 60" % (100 * a["distinct_share"]) if a["distinct_share"] is not None
                 else ""))
```

- [ ] **Step 6: Wire the checks into `pcb/designmode.py` (report only)**

1. Change the import to:

```python
from . import (builder, claude, curate, deckbrief, directions, discover, engine, flavor_eval, grounding, identity,
               net, packages)
```

2. Directly above `say("curation", ...)`, add:

```python
    cmdrs = [c for c in (info["card"], info.get("partner")) if c]  # the commander counts as a deck card
```

3. Replace the curation call `cur = curate.curate(cdb, info, brief, skel, deck, pool, bracket, max_price, memory, client, cache_dir)` with:

```python
        cur = curate.curate(cdb, info, brief, skel, deck, pool, bracket, max_price, memory, client, cache_dir,
                            view=packages.evaluate(deck, pool, brief, [], cmdrs))
```

4. Directly after the `if check_combos:` revert block, and before `signature, dropped = curate.keep_signature(...)`, add:

```python
    rels, dropped_rels = packages.verify_relationships(cdb, deck, result.get("relationships") or [], brief, cmdrs)
    if dropped_rels:
        limitations.append("Relationships that named cards outside the final deck were dropped: %s."
                           % ", ".join(dropped_rels))
    view = packages.evaluate(deck, pool, brief, rels, cmdrs)
    closing = packages.closing_check(cdb, deck, brief, result.get("closing_paths") or {}, cmdrs)
    essentials = packages.essentials_status(deck, brief, cbrief, result.get("essentials") or [], cmdrs)
```

5. In the returned `"design_mode"` dict, add this line directly after the `"purpose_misses": ...` line from Task 7b:

```python
                            "relationships": rels, "packages": view["packages"], "isolated": view["isolated"],
                            "on_type": view["on_type"], "closing_paths": closing, "essentials": essentials,
```

- [ ] **Step 7: Run the tests**

Run: `.venv/bin/python -m unittest tests.test_curate tests.test_designmode tests.test_app_design tests.test_grounding tests.test_judge tests.test_cli -v`
Expected: all pass. `tests.test_cli` exists from Task 3.

- [ ] **Step 8: Run the gate**

Run: `.venv/bin/python -m unittest discover -s tests -t .`
Expected: OK.

- [ ] **Step 9: Commit**

```bash
git add pcb/curate.py pcb/grounding.py pcb/designmode.py precon.py tests/helpers.py tests/test_curate.py tests/test_designmode.py tests/test_grounding.py
git commit -m "Curation names relationships, closing paths, essential statuses and purposes; code checks them

Spec C, D, H and K (step 3b, report only). Curation sees the creative brief and the
package view (twist marked), states each card's purpose, and answers the five-dimension
self-check the judge uses. Relationship quotes are checked word for word; paths for
membership and coverage; the commander counts as a deck card. Flavor density is
descriptive only and no longer an audit failure. The test fake passes every check by
default, and dict replies override it.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---
### Task 10: `pcb/reopen.py`: the checks, one repair call, and validation that protects the concept (spec E, H, J; step 3c)

**Files:**
- Modify: `pcb/curate.py` (`apply_changes` gains `max_changes=MAX_CHANGES`)
- Create: `pcb/reopen.py`
- Modify: `tests/helpers.py` (add `FAKE_REOPEN`)
- Test: `tests/test_reopen.py` (create)

**Interfaces:**
- Consumes:
  - `curate`: `apply_changes`, `CURATE_SCHEMA`, `SCORE_RUBRIC`, `defensible`, `job_counts`, `_scores`, `STAPLE`, `PER_JOB`.
  - `packages`: `links_graph`, `essentials_status`.
  - `directions.chosen`.
  - `identity.MAX_COUNT`.
  - `designer`: `_lookup`, `_card_line`.
  - `claude`: `call`, `call_meta`.
- Produces:
  - `curate.apply_changes(cdb, info, deck, pool, result, jobs, bracket, max_price, never=(), max_changes=MAX_CHANGES)`.
  - `reopen` constants: `MAX_CHANGES` (8), `ISOLATED_SHARE` (0.25), `PROTECT` (`"protected: "`), `ACTIONS`, `SYSTEM`, `SCHEMA`.
  - `reopen.checks(deck, view, closing, essentials, creative_check=()) -> [{check, detail}]`. `check` is one of `win path`, `package`, `isolated`, `essentials`, `self-check`.
  - `reopen.signature_cards(rels, signature=(), cbrief=None) -> set`.
  - `reopen.prompt(info, brief, cbrief, deck, pool, rels, signature, failing, bracket, max_price) -> str`.
  - `reopen.repair(info, brief, cbrief, deck, pool, rels, signature, failing, bracket, max_price, client=None, cache_dir=None) -> {result, call}`.
  - `reopen.edit_packages(brief, cbrief, edits) -> (applied, rejected)`. It changes `brief` in place.
  - `reopen.apply(cdb, info, deck, pool, brief, cbrief, rels, signature, result, bracket, max_price, never=()) -> (deck, brief, applied, rejected, edits)`.
  - `reopen.conflicts(statuses, still, rejected) -> [{check, why}]`.
  - `reopen.signature_status(before, after, signature, cbrief, applied) -> [{kind, what, cards, status, why}]`.
  - `helpers.FAKE_REOPEN`.

- [ ] **Step 1: Add `FAKE_REOPEN` to `tests/helpers.py`**

Add it below `fake_curation`:

```python
FAKE_REOPEN = {"changes": [], "package_edits": [], "relationships": [],
               "closing_paths": {"primary": {"how": "", "cards": [], "depends_on": [], "vulnerable_to": []},
                                 "backup": {"how": "", "cards": [], "depends_on": [], "vulnerable_to": []}},
               "essentials": [], "notes": [], "checks": []}
```

- [ ] **Step 2: Write the failing tests**

Create `tests/test_reopen.py`:

```python
"""pcb.reopen: the triggers, the validation that protects the concept, and conflicts. Offline, fake answers."""
import collections
import copy
import unittest
from unittest import mock

from pcb import builder, curate, designer, directions, identity, reopen
from tests import helpers

ANOWON = "Anowon, the Ruin Thief"


def change(cut, add):
    """A repair change. Its claimed scores pass the gate; for scored candidates the scorer's scores are used."""
    return {"cut": cut, "add": add, "job": "", "why": "w", "M": 3, "T": 3, "E": 3, "R": 3, "purpose": "thematic"}


def edit(action, package="", into="", job="", min_=0):
    return {"action": action, "package": package, "into": into, "job": job, "min": min_, "why": "w"}


class Checks(unittest.TestCase):
    def clean(self):
        deck = [{"name": "x%d" % i, "slot": "synergy"} for i in range(4)]
        view = {"packages": [{"name": "Rogues", "live": True, "weak": False}], "isolated": []}
        closing = {"primary": {"missing": []}, "short": [], "no_backup": False}
        essentials = [{"id": "e", "what": "w", "expressed": True}, {"id": "t", "what": "tone", "expressed": None}]
        return deck, view, closing, essentials, [{"dimension": "identity", "answer": "a", "ok": True}]

    def fired(self, change_state):
        state = self.clean()
        change_state(*state)
        return [f["check"] for f in reopen.checks(*state)]

    def test_a_clean_deck_fails_nothing(self):
        self.assertEqual(reopen.checks(*self.clean()), [])

    def test_each_check_fires_on_its_own(self):
        self.assertEqual(self.fired(lambda d, v, c, e, s: c["primary"]["missing"].append("Bolt")), ["win path"])
        self.assertEqual(self.fired(lambda d, v, c, e, s: c["short"].append("Mill payoffs")), ["win path"])
        self.assertEqual(self.fired(lambda d, v, c, e, s: c.update(no_backup=True)), ["win path"])
        self.assertEqual(self.fired(lambda d, v, c, e, s: v["packages"][0].update(live=False)), ["package"])
        self.assertEqual(self.fired(lambda d, v, c, e, s: v["packages"][0].update(weak=True)), ["package"])
        self.assertEqual(self.fired(lambda d, v, c, e, s: v["packages"][0].update(live=None)), [])  # no jobs
        self.assertEqual(self.fired(lambda d, v, c, e, s: v["isolated"].extend(["x0", "x1"])), ["isolated"])
        self.assertEqual(self.fired(lambda d, v, c, e, s: v["isolated"].append("x0")), [])  # 1 of 4 isn't over 25%
        self.assertEqual(self.fired(lambda d, v, c, e, s: e[0].update(expressed=False)), ["essentials"])
        self.assertEqual(self.fired(lambda d, v, c, e, s: s[0].update(ok=False)), ["self-check"])

    def test_conflicts_come_from_the_repair_and_from_protected_refusals(self):
        statuses = [{"check": "package", "status": "conflict", "why": "no card"},
                    {"check": "win path", "status": "fixed", "why": ""}]
        still = [{"check": "isolated", "detail": "3 of 10 theme cards are isolated"}]
        refused = [{"add": "X", "cut": "Y", "reason": reopen.PROTECT + "Y is a signature card"}]
        self.assertEqual([c["check"] for c in reopen.conflicts(statuses, still, refused)], ["package", "isolated"])
        self.assertEqual(reopen.conflicts(statuses, still, []), [{"check": "package", "why": "no card"}])

    def test_signature_status_says_what_the_repair_did(self):
        before, after = [{"name": "A"}, {"name": "B"}], [{"name": "Z"}, {"name": "B"}]
        cb = {"interactions": [{"how": "h", "cards": ["A", "B"]}, {"how": "t", "cards": []}]}
        out = reopen.signature_status(before, after, ["A"], cb, [{"cut": "A", "add": "Z", "why": "w"}])
        self.assertEqual([s["status"] for s in out], ["cut", "changed", "not code-checked"])
        self.assertEqual(out[0]["why"], "swapped for Z: w")


class Apply(unittest.TestCase):
    def setUp(self):
        self.st = copy.deepcopy(helpers.design_state())
        dm = self.st["design_mode"]
        self.deck, self.pool, self.brief, self.cb = self.st["deck"], self.st["pool"], dm["identity"], dm["creative_brief"]
        cdb, by_pool, used = helpers.cdb(), {e["name"]: e for e in self.pool}, {d["name"] for d in self.deck}
        protected = reopen.signature_cards([], [], self.cb)  # the brief's intended-interaction cards
        self.theme = [d["name"] for d in self.deck if d["slot"] == "synergy" and not d.get("pet")
                      and d["name"] not in protected
                      and by_pool.get(d["name"], {}).get("staple_rate", 0) < curate.STAPLE]
        self.adds = [e["name"] for e in sorted(self.pool, key=lambda e: -e.get("total", 0))
                     if "total" in e and e["name"] not in used and curate.defensible(e) is not False
                     and not e["card"].get("game_changer") and not designer._is_tutor(cdb, e["card"])
                     and designer.why_not(cdb, e["card"], self.st["info"], 2, 25.0, self.deck) is None]

    def apply(self, changes=(), edits=(), rels=(), new_rels=(), deck=None, pool=None, brief=None, cb=None):
        result = dict(helpers.FAKE_REOPEN, changes=list(changes), package_edits=list(edits),
                      relationships=list(new_rels))
        with mock.patch.object(builder, "find_combos", return_value=[]):
            return reopen.apply(helpers.cdb(), self.st["info"], deck or self.deck, pool or self.pool,
                                brief or self.brief, cb or self.cb, list(rels), [], result, 2, 25.0)

    def test_at_most_eight_swaps_and_slots_never_move(self):
        self.assertGreaterEqual(min(len(self.theme), len(self.adds)), 10)
        deck, _, applied, rejected, _ = self.apply([change(c, a) for c, a in zip(self.theme[:10], self.adds[:10])])
        self.assertEqual(len(applied), reopen.MAX_CHANGES)
        self.assertEqual([r["reason"] for r in rejected], ["over the 8-change limit"] * 2)
        slots = lambda dk: collections.Counter(d["slot"] for d in dk)  # noqa: E731
        self.assertEqual(slots(deck), slots(self.deck))

    def test_adds_come_only_from_scored_candidates(self):
        pool = [{k: v for k, v in e.items() if k != "total"} if e["name"] == self.adds[0] else e for e in self.pool]
        deck, _, applied, rejected, _ = self.apply([change(self.theme[0], self.adds[0])], pool=pool)
        self.assertEqual(applied, [])
        self.assertIn("isn't one of the scored candidates", rejected[0]["reason"])

    def test_a_gate_failing_candidate_is_refused_whatever_the_repair_claims(self):
        pool = [dict(e, M=1, T=1, E=1) if e["name"] == self.adds[0] else e for e in self.pool]
        deck, _, applied, rejected, _ = self.apply([change(self.theme[0], self.adds[0])], pool=pool)
        self.assertEqual(applied, [])
        self.assertIn("fails the purpose gate: M1 T1 E1", rejected[0]["reason"])

    def test_a_signature_card_needs_a_replacement_relationship(self):
        a, b, add = self.theme[0], self.theme[1], self.adds[0]
        rels = [{"cards": [a, b], "package": "rogues", "type": "rules", "how": "", "quotes": [], "evidence": "quoted"}]
        deck, _, applied, rejected, _ = self.apply([change(a, add)], rels=rels)
        self.assertIn(a, {d["name"] for d in deck})
        self.assertTrue(rejected[-1]["reason"].startswith(reopen.PROTECT))
        replacement = [{"cards": [add, b], "package": "rogues", "type": "synergy", "how": "h", "quotes": []}]
        deck, _, applied, _, _ = self.apply([change(a, add)], rels=rels, new_rels=replacement)
        self.assertIn(add, {d["name"] for d in deck})
        with_commander = [{"cards": [ANOWON, add], "package": "rogues", "type": "synergy", "how": "h", "quotes": []}]
        deck, _, applied, _, _ = self.apply([change(a, add)], rels=rels, new_rels=with_commander)
        self.assertIn(add, {d["name"] for d in deck})  # the commander counts as a deck card

    def test_an_essential_keeps_a_card(self):
        brief, cb, deck = copy.deepcopy(self.brief), copy.deepcopy(self.cb), copy.deepcopy(self.deck)
        directions.chosen(brief["directions"])["packages"].append(
            {"id": "solo", "name": "Solo", "loop": "", "essential": True, "twist": False})
        brief["jobs"].append({"id": "solo_job", "name": "Solo job", "description": "", "min": 1, "max": 1,
                              "directions": ["C"], "package": "solo", "part": "payoff", "essential": True})
        cb["essentials"].append({"id": "solo_e", "what": "the solo card", "kind": "package", "package": "solo"})
        holder = next(d for d in deck if d["name"] == self.theme[0])
        holder["jobs"] = list(holder.get("jobs") or []) + ["solo_job"]
        out, _, applied, rejected, _ = self.apply([change(holder["name"], self.adds[0])], deck=deck, brief=brief, cb=cb)
        self.assertIn(holder["name"], {d["name"] for d in out})
        self.assertEqual(applied, [])
        self.assertTrue(any(r["reason"].startswith(reopen.PROTECT) and "solo_e" in r["reason"] for r in rejected))

    def test_an_interaction_essential_keeps_its_last_named_card(self):
        cb = copy.deepcopy(self.cb)
        cb["essentials"].append({"id": "steal", "what": "w", "kind": "interaction", "package": ""})
        cb["interactions"] = [{"how": "h", "cards": [self.theme[0]]}]
        replacement = [{"cards": [self.adds[0], self.theme[1]], "package": "", "type": "synergy", "how": "h",
                        "quotes": []}]
        deck, _, applied, rejected, _ = self.apply([change(self.theme[0], self.adds[0])], new_rels=replacement, cb=cb)
        self.assertIn(self.theme[0], {d["name"] for d in deck})
        self.assertEqual(applied, [])
        self.assertTrue(any(r["reason"].startswith(reopen.PROTECT) and "steal" in r["reason"] for r in rejected))

    def test_package_edits_respect_essentials_and_win_paths(self):
        brief = copy.deepcopy(self.brief)
        edits = [edit("drop", "rogues"), edit("set_target", job="rogue_bodies", min_=1),
                 edit("set_target", job="evasion", min_=2), edit("merge", "mill", "evasion"), edit("drop", "nope")]
        applied, rejected = reopen.edit_packages(brief, self.cb, edits)
        self.assertEqual([e["action"] for e in applied], ["set_target", "merge"])
        self.assertEqual([r["reason"].startswith(reopen.PROTECT) for r in rejected], [True, True, False])
        jobs = {j["id"]: j for j in brief["jobs"]}
        self.assertEqual(jobs["evasion"]["min"], 2)
        self.assertEqual(jobs["rogue_bodies"]["min"], {j["id"]: j for j in self.brief["jobs"]}["rogue_bodies"]["min"])
        self.assertEqual(jobs["mill_payoffs"]["package"], "evasion")
        self.assertNotIn("mill", [p["id"] for p in directions.chosen(brief["directions"])["packages"]])
        cb = dict(self.cb, win_path={"how": "h", "needs": ["mill_payoffs"]})
        applied, rejected = reopen.edit_packages(copy.deepcopy(self.brief), cb, [edit("drop", "mill")])
        self.assertEqual(applied, [])
        self.assertTrue(rejected[0]["reason"].startswith(reopen.PROTECT))  # holds a win-path job

    def test_a_package_holding_an_essential_cant_be_dropped_merged_or_emptied(self):
        cb = dict(self.cb, essentials=self.cb["essentials"] + [{"id": "sneak", "what": "w", "kind": "package",
                                                                 "package": "evasion"}])
        for e in (edit("drop", "evasion"), edit("merge", "evasion", "mill"),
                  edit("move_job", into="mill", job="evasion")):
            brief = copy.deepcopy(self.brief)
            applied, rejected = reopen.edit_packages(brief, cb, [e])
            self.assertEqual(applied, [], e["action"])
            self.assertTrue(rejected[0]["reason"].startswith(reopen.PROTECT), e["action"])
            self.assertIn("evasion", {j.get("package") for j in brief["jobs"]})

    def test_a_package_an_essential_names_is_protected_by_its_flag(self):
        raw = copy.deepcopy(helpers.FAKE_IDENTITY)
        raw["directions"]["C"]["essentials"].append({"id": "slip", "what": "w", "kind": "interaction",
                                                     "package": "evasion"})
        brief = identity.normalize(raw)
        cb = dict(directions.creative_brief(brief), essentials=[])  # only normalize's package flag protects it now
        applied, rejected = reopen.edit_packages(brief, cb, [edit("drop", "evasion")])
        self.assertEqual(applied, [])
        self.assertTrue(rejected[0]["reason"].startswith(reopen.PROTECT))

    def test_a_win_path_job_keeps_its_target_and_package(self):
        brief = copy.deepcopy(self.brief)
        before = next(j["min"] for j in brief["jobs"] if j["id"] == "evasion")
        cb = dict(self.cb, win_path={"how": "h", "needs": ["evasion"]})  # evasion is optional: only the path guards it
        applied, rejected = reopen.edit_packages(brief, cb, [edit("set_target", job="evasion", min_=1),
                                                             edit("move_job", into="mill", job="evasion")])
        self.assertEqual(applied, [])
        self.assertEqual(len(rejected), 2)
        self.assertTrue(all(r["reason"].startswith(reopen.PROTECT) for r in rejected))
        jobs = {j["id"]: j for j in brief["jobs"]}
        self.assertEqual((jobs["evasion"]["min"], jobs["evasion"]["package"]), (before, "evasion"))

    def test_a_role_slot_keeps_its_role(self):
        by_pool = {e["name"]: e for e in self.pool}
        ramp = next(d["name"] for d in self.deck if d["slot"] == "ramp" and not d.get("pet")
                    and by_pool.get(d["name"], {}).get("staple_rate", 0) < curate.STAPLE)
        add = next(a for a in self.adds if not curate.performs(helpers.cdb(), helpers.card(a), "ramp"))
        deck, _, applied, rejected, _ = self.apply([change(ramp, add)])
        self.assertEqual(applied, [])
        self.assertIn("ramp slot", rejected[0]["reason"])
        self.assertIn(ramp, {d["name"] for d in deck})


class Prompt(unittest.TestCase):
    def test_the_prompt_names_the_failing_checks_brief_and_candidates(self):
        st = helpers.design_state()
        dm = st["design_mode"]
        failing = [{"check": "win path", "detail": "there's no backup path"}]
        args = (st["info"], dm["identity"], dm["creative_brief"], st["deck"])
        p = reopen.prompt(*args, st["pool"], dm["relationships"], [], failing, 2, 25.0)
        self.assertIn("- win path: there's no backup path", p)
        self.assertIn("Essential heist", p)
        self.assertIn("Intended interaction: Rogues that enter make each opponent mill. (Thieves' Guild Enforcer)", p)
        self.assertIn("rogues | Rogues | essential |", p)
        self.assertIn("mill | theft | optional, twist |", p)
        self.assertIn("# Candidates you may add", p)
        self.assertIn("name-only, inferred, unverified", p)
        self.assertIn("rogue_bodies | rogues | enabler", p)
        used = {d["name"] for d in st["deck"]}
        top = next(e for e in sorted(st["pool"], key=lambda e: -e.get("total", 0))
                   if "total" in e and e["jobs"] and e["name"] not in used and curate.defensible(e) is not False)
        self.assertIn(top["name"], p)
        pool = [dict(e, M=1, T=1, E=1) if e["name"] == top["name"] else e for e in st["pool"]]
        self.assertNotIn(top["name"], reopen.prompt(*args, pool, dm["relationships"], [], failing, 2, 25.0))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 3: Run them to verify they fail**

Run: `.venv/bin/python -m unittest tests.test_reopen -v`
Expected: `ImportError: cannot import name 'reopen' from 'pcb'`.

- [ ] **Step 4: Give `apply_changes` a cap parameter**

In `pcb/curate.py`:
- Change the signature to `def apply_changes(cdb, info, deck, pool, result, jobs, bracket, max_price, never=(), max_changes=MAX_CHANGES):`.
- In its loop, replace the two `MAX_CHANGES` uses with `max_changes`:

```python
        if len(applied) >= max_changes:
            rejected.append(dict(ch, reason="over the %d-change limit" % max_changes))
            continue
```

Existing callers pass `never` positionally as the 9th argument and never pass a cap, so curation keeps 15.

- [ ] **Step 5: Create `pcb/reopen.py`**

```python
"""Step 6 of Design mode: one protected reopen (docs/superpowers/specs/2026-10-14-concepts-packages-design.md, E).

checks()  code triggers on the finished deck: win path, package, isolated, essentials, and curation's own
          five-dimension self-check. No proxy metric (density, EDHREC share, world, keyword hits, on_type) is a
          trigger.
repair()  at most one Claude call: swaps from already-scored candidates and edits to optional packages. The
          direction and the creative brief are fixed.
apply()   validates the repair in code. curate.apply_changes covers legality, the role floor, the purpose gate,
          staples, pets, never-cards and lands, capped at MAX_CHANGES. Adds come only from scored candidates.
          Signature cards and essentials are protected, and essential and win-path targets never drop. designmode
          re-runs the checks once afterwards; whatever still fails is reported. There is never a second reopen.
"""
import copy
import os

from . import claude, curate, designer, directions, identity, net, packages

CACHE_DIR = os.path.join(net.CACHE, "design")
MAX_CHANGES = 8
ISOLATED_SHARE = 0.25  # hypothesis: a bigger share of isolated theme cards fails the check
PROTECT = "protected: "  # rejections that kept the concept intact; a check still failing after one is a conflict
ACTIONS = ["drop", "merge", "move_job", "set_target"]

SYSTEM = """You are the lead designer fixing a finished Commander deck after code checked it. The direction and its \
creative brief are fixed. Fix what the failing checks name with the smallest set of changes, and keep the deck \
recognizably itself.

You may:
- swap up to 8 cards, adding only cards from the candidate lists below (already scored for this deck). A card in a \
skeleton role slot (ramp, draw, removal, wipe, protection, tutor) may only be replaced by a card that does the same \
role. Lands, [staple] cards and [keep] cards stay.
- edit optional packages: drop or merge one that isn't essential and holds no essential, move an optional job out of \
a package that holds no essential, or set an optional job's target.

You may not:
- change the direction or its concept, drop or merge an essential package, or change the target of an essential or \
win-path job;
- cut a card marked [sig] unless you name the relationship that replaces it, with all its cards in the deck afterwards;
- fix a check by cutting the twist package's cards (marked twist under Packages): the twist is what keeps the list \
from being the predictable one;
- trade a distinctive interaction for a generic staple just to pass a check.

If a check can't be fixed without breaking the concept or the deck's function, say so: status "conflict" with why. \
Don't weaken either standard quietly.

Writing: changes with a one-sentence why each, plus M, T, E, R and the purpose of each card you add; package_edits \
(action, package, into, job, min, why; leave unused fields "" or 0); relationships and closing_paths for the deck \
after your changes (same rules as curation: the commander counts as a deck card; quote rules text word for word, code \
checks it; return none to keep curation's); essentials: kept, changed or lost with why; notes for the cards you add, \
with their purpose; checks: one status per failing check (fixed, not fixed, conflict) and why. Plain, specific \
language."""
SYSTEM += "\n\nThe scoring rubric (code uses the scorer's own scores for these candidates):\n" + curate.SCORE_RUBRIC

_S = {"type": "string"}
_CURATED = curate.CURATE_SCHEMA["properties"]
SCHEMA = {
    "type": "object",
    "properties": {
        "changes": _CURATED["changes"],
        "package_edits": {"type": "array", "items": {"type": "object", "properties": {
            "action": {"type": "string", "enum": ACTIONS}, "package": _S, "into": _S, "job": _S,
            "min": {"type": "integer"}, "why": _S},
            "required": ["action", "package", "into", "job", "min", "why"], "additionalProperties": False}},
        "relationships": _CURATED["relationships"],
        "closing_paths": _CURATED["closing_paths"],
        "essentials": _CURATED["essentials"],
        "notes": _CURATED["notes"],
        "checks": {"type": "array", "items": {"type": "object", "properties": {
            "check": _S, "status": {"type": "string", "enum": ["fixed", "not fixed", "conflict"]}, "why": _S},
            "required": ["check", "status", "why"], "additionalProperties": False}},
    },
    "required": ["changes", "package_edits", "relationships", "closing_paths", "essentials", "notes", "checks"],
    "additionalProperties": False,
}


def checks(deck, view, closing, essentials, creative_check=()):
    """The failing checks, as [{"check", "detail"}]. A package without jobs (live None) isn't checked for liveness."""
    out = []
    if closing["primary"]["missing"]:
        out.append({"check": "win path", "detail": "the primary path names cards that aren't in the deck: %s"
                                                   % ", ".join(closing["primary"]["missing"])})
    if closing["short"]:
        out.append({"check": "win path", "detail": "win-path jobs under their target: %s" % ", ".join(closing["short"])})
    if closing["no_backup"]:
        out.append({"check": "win path", "detail": "there's no backup path"})
    for p in view["packages"]:
        bad = [x for x, b in (("not live (a job is under its target)", p["live"] is False),
                              ("weakly connected (few relationships among its cards)", p["weak"])) if b]
        if bad:
            out.append({"check": "package", "detail": "%s is %s" % (p["name"], " and ".join(bad))})
    theme = [d for d in deck if d["slot"] == "synergy"]
    if theme and len(view["isolated"]) / len(theme) > ISOLATED_SHARE:
        out.append({"check": "isolated", "detail": "%d of %d theme cards are isolated: %s"
                                                   % (len(view["isolated"]), len(theme), ", ".join(view["isolated"]))})
    for e in essentials:
        if e.get("expressed") is False:
            out.append({"check": "essentials", "detail": "essential %s (%s) has no card in the deck"
                                                         % (e["id"], e["what"])})
    for c in creative_check or []:
        if c.get("ok") is False:
            out.append({"check": "self-check", "detail": "%s: %s" % (c.get("dimension") or c.get("question") or "?",
                                                                    c.get("answer") or "")})
    return out


def signature_cards(rels, signature=(), cbrief=None):
    """Cards the reopen protects (plan decision 8): every card of a relationship whose quotes code found (evidence
    "quoted") or that includes one of curation's signature picks, plus the cards the creative brief's intended
    interactions name."""
    sig = set(signature)
    out = {n for r in rels if r["evidence"] == "quoted" or set(r["cards"]) & sig for n in r["cards"]}
    return out | {n for i in (cbrief or {}).get("interactions") or [] for n in i.get("cards") or []}


def _held(cbrief):
    """Packages an essential lives in: protected like essential packages, even if call 1 didn't flag them."""
    return {e.get("package") for e in cbrief.get("essentials") or [] if e.get("package")}


def prompt(info, brief, cbrief, deck, pool, rels, signature, failing, bracket, max_price):
    by_pool = {e["name"]: e for e in pool}
    protected = signature_cards(rels, signature, cbrief)
    held = _held(cbrief)
    graph = packages.links_graph(pool)
    names = {d["name"] for d in deck}
    lines = ["# Commander"] + [designer._card_line(c) for c in (info["card"], info.get("partner")) if c]
    lines.append("Bracket %d. Price cap: %s per card." % (bracket, "$%.0f" % max_price if max_price else "none"))
    lines.append("\n# Failing checks")
    lines += ["- %s: %s" % (f["check"], f["detail"]) for f in failing]
    lines.append("\n# Creative brief (fixed)")
    lines.append("Direction %s: %s" % (cbrief["direction"], cbrief["summary"]))
    lines.append("Promise: %s Metaphor: %s Not the predictable list: %s" % (cbrief["promise"], cbrief["metaphor"],
                                                                           cbrief["distinction"]))
    lines += ["Essential %s (%s%s): %s" % (e["id"], e["kind"], ", package " + e["package"] if e["package"] else "",
                                           e["what"]) for e in cbrief["essentials"]]
    lines += ["Intended interaction: %s%s" % (i["how"], " (%s)" % ", ".join(i["cards"]) if i["cards"] else "")
              for i in cbrief.get("interactions") or []]
    lines.append("Signature picks: %s" % (", ".join(signature) or "-"))
    tone = [c["claim"] for c in (brief.get("brief") or {}).get("tone") or []]
    if tone:
        lines.append("Tone: " + "; ".join(tone))
    win = cbrief["win_path"].get("needs") or []
    lines.append("Win path: %s Needs: %s." % (cbrief["win_path"].get("how") or "-", ", ".join(win) or "-"))
    counts = curate.job_counts(deck, brief["jobs"])
    lines.append("\n# Jobs (job | package | part | have | target | protected or optional)")
    lines += ["%s | %s | %s | %d | %d | %s" % (
        j["id"], j.get("package") or "-", j.get("part") or "support", counts[j["id"]], j["min"],
        "protected" if j.get("essential") or j["id"] in win or (j.get("package") or "") in held else "optional")
        for j in brief["jobs"]]
    lines.append("\n# Packages (id | name | essential or optional, twist | loop)")
    lines += ["%s | %s | %s%s | %s" % (p["id"], p.get("name") or p["id"],
                                       "essential" if p.get("essential") or p["id"] in held else "optional",
                                       ", twist" if p.get("twist") else "", p.get("loop") or "-")
              for p in directions.chosen(brief["directions"]).get("packages") or [] if isinstance(p, dict)]
    lines.append("\n# Deck (slot | jobs | card). [staple] stays, [keep] = pet card, [sig] = signature card")
    for d in sorted((d for d in deck if d["slot"] != "land"), key=lambda d: (d["slot"], d["name"])):
        tags = "".join((" [staple]" if by_pool.get(d["name"], {}).get("staple_rate", 0) >= curate.STAPLE else "",
                        " [keep]" if d.get("pet") else "", " [sig]" if d["name"] in protected else ""))
        lines.append("%s | %s | %s%s" % (d["slot"], ",".join(d.get("jobs") or []) or "-",
                                         designer._card_line(d["card"]), tags))
    lines.append("\n# Signature relationships")
    lines += ["- %s (%s, %s): %s" % (" + ".join(r["cards"]), r["package"] or "-", r["evidence"], r["how"])
              for r in rels if set(r["cards"]) & protected] or ["- none"]
    lines.append("\n# Candidates you may add, by job (card | M/T/E/R total | scorer's links to deck cards: name-only, "
                 "inferred, unverified | scorer's reason)")
    unplayed = sorted((e for e in pool if e["name"] not in names and "total" in e and curate.defensible(e) is not False),
                      key=lambda e: -e["total"])
    for j in brief["jobs"]:
        cands = [e for e in unplayed if j["id"] in e["jobs"]][:curate.PER_JOB]
        if cands:
            lines.append("## " + j["id"])
            lines += ["%s | %s | %s | %s" % (designer._card_line(e["card"]), curate._scores(e),
                                             ", ".join(sorted(graph.get(e["name"], set()) & names)) or "-", e["reason"])
                      for e in cands]
    lines.append("\nFix the failing checks. Return changes, package_edits, relationships, closing_paths, essentials, "
                 "notes for the cards you add, and a status for each failing check.")
    return "\n".join(lines)


def repair(info, brief, cbrief, deck, pool, rels, signature, failing, bracket, max_price, client=None, cache_dir=None):
    body = prompt(info, brief, cbrief, deck, pool, rels, signature, failing, bracket, max_price)
    call = claude.call(SYSTEM, SCHEMA, body, cache_dir or CACHE_DIR, client,
                       refusal_hint="The deck stays as curation left it.", cutoff_hint="Try again.")
    return {"result": call["result"], "call": claude.call_meta(call)}


def edit_packages(brief, cbrief, edits):
    """Apply the repair's package edits to brief in place (chosen direction only). Allowed: drop or merge a package
    that is not essential, holds no essential and holds no win-path job; move a job out of a package that holds no
    essential; retarget a job that is neither essential, nor on the win path, nor in a package holding an essential.
    drop removes the package's jobs; merge moves them. Returns (applied, rejected)."""
    pkgs = directions.chosen(brief["directions"]).setdefault("packages", [])
    by_id = {p["id"]: p for p in pkgs if isinstance(p, dict)}
    win = set(cbrief["win_path"].get("needs") or [])
    held = _held(cbrief)
    applied, rejected = [], []
    for e in edits:
        act, pid, into, jid = e.get("action"), e.get("package") or "", e.get("into") or "", e.get("job") or ""
        jobs = {j["id"]: j for j in brief["jobs"]}
        members = [j for j in brief["jobs"] if (j.get("package") or "") == pid]
        reason = None
        if act in ("drop", "merge"):
            if pid not in by_id:
                reason = "there's no package %s" % pid
            elif by_id[pid].get("essential") or pid in held:
                reason = PROTECT + "%s is an essential package or holds an essential" % pid
            elif any(j["id"] in win for j in members):
                reason = PROTECT + "%s holds a win-path job" % pid
            elif act == "merge" and (into not in by_id or into == pid):
                reason = "can't merge %s into %s" % (pid, into or "nothing")
        elif act in ("move_job", "set_target"):
            if jid not in jobs:
                reason = "there's no job %s" % jid
            elif jobs[jid].get("essential") or jid in win or (jobs[jid].get("package") or "") in held:
                reason = PROTECT + "%s is an essential or win-path job" % jid
            elif act == "move_job" and into not in by_id:
                reason = "there's no package %s" % into
        else:
            reason = "unknown edit %s" % act
        if reason:
            rejected.append(dict(e, reason=reason))
            continue
        if act == "drop":
            brief["jobs"] = [j for j in brief["jobs"] if (j.get("package") or "") != pid]
        elif act == "merge":
            for j in members:
                j.update(package=into, essential=bool(by_id[into].get("essential")))
        elif act == "move_job":
            jobs[jid].update(package=into, essential=bool(by_id[into].get("essential")))
        else:
            lo = max(0, min(identity.MAX_COUNT, int(e.get("min") or 0)))
            jobs[jid].update(min=lo, max=max(jobs[jid]["max"], lo))
        if act in ("drop", "merge"):
            pkgs[:] = [p for p in pkgs if not (isinstance(p, dict) and p["id"] == pid)]
            del by_id[pid]
        applied.append(dict(e))
    return applied, rejected


def _protect(cdb, info, new, old, brief, cbrief, rels, signature, new_rels, applied):
    """Undo applied swaps that cut a signature card (signature_cards) with no replacement relationship naming the add,
    or that leave an essential (expressed before) with no card in the deck. The commanders count as deck cards.
    Returns (deck, undone rows)."""
    cmdrs = [c for c in (info["card"], info.get("partner")) if c]
    protected = signature_cards(rels, signature, cbrief)
    after = {d["name"] for d in new} | {c["name"] for c in cmdrs}
    covered = set()
    for r in new_rels:
        cards = [(designer._lookup(cdb, n) or {}).get("name") or str(n) for n in r.get("cards") or []]
        if len(cards) >= 2 and all(n in after for n in cards):
            covered |= set(cards)
    index = {d["name"]: i for i, d in enumerate(new)}
    undone = []

    def undo(a, why):
        i = index.pop(a["add"], None)
        if i is not None:
            new[i] = new[i]["_was"]
            undone.append(dict(a, reason=PROTECT + why))

    for a in applied:
        if a["cut"] in protected and a["add"] not in covered:
            undo(a, "%s is a signature card and no replacement relationship names %s" % (a["cut"], a["add"]))
    named = {n for i in cbrief.get("interactions") or [] for n in i.get("cards") or []}
    before = {e["id"]: e["expressed"] for e in packages.essentials_status(old, brief, cbrief, (), cmdrs)}
    for e in packages.essentials_status(new, brief, cbrief, (), cmdrs):
        if before.get(e["id"]) and e["expressed"] is False:
            jobs = {j["id"] for j in brief["jobs"] if e["package"] and (j.get("package") or "") == e["package"]}
            for a in applied:
                i = index.get(a["add"])
                if i is not None and ((set(new[i]["_was"].get("jobs") or []) & jobs)
                                      or (not jobs and a["cut"] in named)):
                    undo(a, "it would leave essential %s with no card in the deck" % e["id"])
    return new, undone


def apply(cdb, info, deck, pool, brief, cbrief, rels, signature, result, bracket, max_price, never=()):
    """Validate and apply one repair. Returns (deck, brief, applied, rejected, package edits applied). Rejection
    reasons that start with PROTECT kept an essential, a signature card or a win-path target intact."""
    brief = copy.deepcopy(brief)
    edits, rejected = edit_packages(brief, cbrief, result.get("package_edits") or [])
    by_pool = {e["name"]: e for e in pool}
    changes = []
    for ch in result.get("changes") or []:
        card = designer._lookup(cdb, ch.get("add"))
        if card is not None and "total" not in by_pool.get(card["name"], {}):
            rejected.append(dict(ch, reason="%s isn't one of the scored candidates" % card["name"]))
        else:
            changes.append(ch)
    new, applied, refused = curate.apply_changes(cdb, info, deck, pool, {"changes": changes}, brief["jobs"], bracket,
                                                 max_price, never, max_changes=MAX_CHANGES)
    new, undone = _protect(cdb, info, new, deck, brief, cbrief, rels, signature, result.get("relationships") or [],
                           applied)
    gone = {u["add"] for u in undone}
    return new, brief, [a for a in applied if a["add"] not in gone], rejected + refused + undone, edits


def conflicts(statuses, still, rejected):
    """The repair's declared conflicts, plus each check still failing after a fix was refused to protect the
    concept. Neither standard is weakened quietly: these go to the top of the report."""
    out = [{"check": s.get("check") or "", "why": s.get("why") or ""} for s in statuses or []
           if s.get("status") == "conflict"]
    refused = [r["reason"][len(PROTECT):] for r in rejected if str(r.get("reason") or "").startswith(PROTECT)]
    if refused:
        seen = {c["check"] for c in out}
        out += [{"check": f["check"], "why": "%s; the fix was refused: %s" % (f["detail"], refused[0])}
                for f in still if f["check"] not in seen]
    return out


def signature_status(before, after, signature, cbrief, applied):
    """What the repair did to each signature element: curation's signature picks and the brief's intended
    interactions. kept, cut, or changed (an interaction lost some of its cards), with the swap's why. An interaction
    whose named cards were never in the deck is "not code-checked"."""
    was, now = {d["name"] for d in before}, {d["name"] for d in after}
    why = {a["cut"]: "swapped for %s: %s" % (a["add"], a.get("why") or "") for a in applied}
    out = [{"kind": "pick", "what": n, "cards": [n], "status": "kept" if n in now else "cut",
            "why": "" if n in now else why.get(n, "not in the deck after the repair")} for n in signature]
    for i in cbrief.get("interactions") or []:
        held = [n for n in i.get("cards") or [] if n in was]
        gone = [n for n in held if n not in now]
        out.append({"kind": "interaction", "what": i.get("how") or "", "cards": list(i.get("cards") or []),
                    "status": "not code-checked" if not held else "changed" if gone else "kept",
                    "why": "; ".join("%s %s" % (n, why.get(n, "left the deck")) for n in gone)})
    return out
```

- [ ] **Step 6: Run the tests**

Run: `.venv/bin/python -m unittest tests.test_reopen tests.test_curate tests.test_deckbrief -v`
Expected: all pass. `test_deckbrief` calls `apply_changes` positionally and must be unaffected.

If a test's first `next()` or its count assertion fails, the fixture lacks what the test needs. That covers `test_at_most_eight_swaps...` (fewer than 10 usable theme cards or adds) and `test_a_role_slot_keeps_its_role` (no non-staple, non-pet ramp slot). Print the lists the test builds, and lower the counts or pick another non-staple role slot. Don't weaken what the test checks.

- [ ] **Step 7: Run the gate**

Run: `.venv/bin/python -m unittest discover -s tests -t .`
Expected: OK.

- [ ] **Step 8: Commit**

```bash
git add pcb/curate.py pcb/reopen.py tests/helpers.py tests/test_reopen.py
git commit -m "Add the protected reopen: checks, one repair call, validation that keeps the concept

Spec E, H and J (step 3c). Triggers are code checks plus curation's self-check, never
a proxy metric. The repair may swap up to 8 scored candidates that pass the purpose
gate and edit optional packages. It may not change the direction; drop, merge or empty
a package that is or holds an essential; retarget an essential or win-path job; cut a
signature or intended-interaction card without a replacement relationship; or leave an
essential with no card. It's told not to cut the twist. Refusals that protected the
concept turn still-failing checks into reported conflicts.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---
### Task 11: Run the reopen once after the checks; report triggers, swaps, edits, essentials before and after, signature elements, what still fails and conflicts (spec E, H; step 3c)

**Files:**
- Modify:
  - `pcb/designmode.py`: `STAGES`, the docstring, the reopen block, `design_mode["reopen"]`.
  - `tests/helpers.py`: `run_fake_design` gains `reopen_reply=None, calls_out=None` and always supplies a fourth reply.
- Test: `tests/test_designmode.py`.

**Interfaces:**
- Consumes: everything from Tasks 8–10.
- Produces:
  - `designmode.STAGES == ("identity", "discovery", "scoring", "assembly", "curation", "reopen")`. The `"reopen"` stage is emitted only when a check fails.
  - `design_mode["reopen"] = {triggers, ran, applied, rejected, package_edits, essentials, statuses, signature, still_failing, conflicts}`:
    - `essentials` lists each essential after the repair, with `before: {expressed, status, why}`;
    - `signature` is `reopen.signature_status(...)`.
  - `report["calls"]["reopen"]`, present only when it ran.
  - `helpers.run_fake_design(..., reopen_reply=None, calls_out=None)`:
    - the default fourth reply is `FAKE_REOPEN`, used only if a check fails;
    - `calls_out`, when given, receives every request the fake client saw.

- [ ] **Step 1: Write the failing tests**

In `tests/test_designmode.py`, replace `test_full_run_reports_stages_in_order_and_totals_100` with:

```python
    def test_full_run_reports_stages_in_order_and_totals_100(self):
        stages, calls = [], []
        st = helpers.run_fake_design(progress=lambda s, m: stages.append(s), calls_out=calls)
        self.assertEqual(stages, [s for s in designmode.STAGES if s != "reopen"])  # no check failed
        self.assertEqual(st["mode"], "design")
        self.assertEqual(1 + sum(d["qty"] for d in st["deck"]), 100)
        dm = st["design_mode"]
        self.assertTrue(dm["curated"])
        self.assertEqual(dm["concept"]["name"], "Library Heist")
        self.assertEqual(dm["report"]["total"], 100)
        self.assertEqual(set(dm["report"]["calls"]), {"identity", "scoring", "curation"})
        self.assertIn("A", dm["discovery"])
        self.assertEqual((dm["reopen"]["triggers"], dm["reopen"]["ran"], len(calls)), ([], False, 3))
        self.assertEqual(dm["reopen"]["essentials"], [])
```

Then add to `class Run`:

```python
    NO_BACKUP = {"primary": {"how": "Rogues connect.", "cards": [], "depends_on": [], "vulnerable_to": []},
                 "backup": {"how": "", "cards": [], "depends_on": [], "vulnerable_to": []}}

    def test_a_failing_check_reopens_the_deck_once(self):
        fixed = dict(self.NO_BACKUP, backup={"how": "Beat down with evasive Rogues.", "cards": [], "depends_on": [],
                                             "vulnerable_to": []})
        fix = dict(helpers.FAKE_REOPEN, closing_paths=fixed,
                   essentials=[{"id": "heist", "status": "changed", "why": "named a backup"}],
                   checks=[{"check": "win path", "status": "fixed", "why": "named a backup"}])
        stages, calls = [], []
        st = helpers.run_fake_design(curation_reply={"closing_paths": self.NO_BACKUP}, reopen_reply=fix,
                                     progress=lambda s, m: stages.append(s), calls_out=calls)
        dm = st["design_mode"]
        self.assertEqual([f["check"] for f in dm["reopen"]["triggers"]], ["win path"])
        self.assertTrue(dm["reopen"]["ran"])
        self.assertEqual((dm["reopen"]["still_failing"], dm["reopen"]["conflicts"]), ([], []))
        self.assertFalse(dm["closing_paths"]["no_backup"])
        self.assertEqual([(e["id"], e["before"]["status"], e["status"]) for e in dm["reopen"]["essentials"]],
                         [("heist", "kept", "changed"), ("mood", "kept", "")])
        self.assertEqual(dm["essentials"][0]["status"], "changed")
        self.assertTrue(all(s["status"] in ("kept", "not code-checked") for s in dm["reopen"]["signature"]))
        self.assertIn("reopen", dm["report"]["calls"])
        self.assertEqual(stages[-1], "reopen")
        self.assertEqual(len(calls), 4)  # one repair call
        self.assertEqual(dm["report"]["total"], 100)
        json.dumps(dm)

    def test_an_unfixable_check_is_reported_as_a_conflict(self):
        fix = dict(helpers.FAKE_REOPEN, checks=[{"check": "win path", "status": "conflict",
                                                 "why": "no backup without breaking the heist"}])
        stages, calls = [], []
        dm = helpers.run_fake_design(curation_reply={"closing_paths": self.NO_BACKUP}, reopen_reply=fix,
                                     progress=lambda s, m: stages.append(s), calls_out=calls)["design_mode"]
        self.assertEqual(dm["reopen"]["conflicts"], [{"check": "win path", "why": "no backup without breaking the heist"}])
        self.assertEqual([f["check"] for f in dm["reopen"]["still_failing"]], ["win path"])
        self.assertEqual((len(calls), stages.count("reopen")), (4, 1))  # still failing, yet never a second reopen

    def test_a_failed_reopen_call_keeps_the_deck(self):
        dm = helpers.run_fake_design(curation_reply={"closing_paths": self.NO_BACKUP},
                                     reopen_reply="refusal")["design_mode"]
        self.assertFalse(dm["reopen"]["ran"])
        self.assertTrue(any("reopen didn't run" in x for x in dm["report"]["limitations"]))
        self.assertEqual(dm["report"]["total"], 100)

    def test_a_self_check_miss_triggers_the_reopen_and_stays_listed_unless_fixed(self):
        miss = [dict(c) for c in helpers.FIVE_OK]
        miss[0]["ok"] = False
        dm = helpers.run_fake_design(curation_reply={"creative_check": miss})["design_mode"]
        self.assertEqual([f["check"] for f in dm["reopen"]["triggers"]], ["self-check"])
        self.assertTrue(dm["reopen"]["ran"])
        self.assertEqual([f["check"] for f in dm["reopen"]["still_failing"]], ["self-check"])  # nothing changed
        self.assertIn("not re-asked", dm["reopen"]["still_failing"][0]["detail"])
        ok = dict(helpers.FAKE_REOPEN, checks=[{"check": "self-check", "status": "fixed", "why": "w"}])
        dm = helpers.run_fake_design(curation_reply={"creative_check": miss}, reopen_reply=ok)["design_mode"]
        self.assertEqual(dm["reopen"]["still_failing"], [])

    def test_dropping_the_twist_package_is_reported(self):
        drop = {"action": "drop", "package": "mill", "into": "", "job": "", "min": 0, "why": "w"}
        fix = dict(helpers.FAKE_REOPEN, package_edits=[drop])
        dm = helpers.run_fake_design(curation_reply={"closing_paths": self.NO_BACKUP}, reopen_reply=fix)["design_mode"]
        self.assertEqual([e["package"] for e in dm["reopen"]["package_edits"]], ["mill"])
        self.assertTrue(any("twist package mill" in x for x in dm["report"]["limitations"]))

    def test_pets_forced_in_after_curation_never_break_the_checks(self):
        base = helpers.design_state()
        names = {d["name"] for d in base["deck"]}
        pet = next(e["name"] for e in base["pool"] if "total" in e and e["name"] not in names and
                   designer.why_not(helpers.cdb(), e["card"], base["info"], 2, 25.0, base["deck"]) is None)
        st = helpers.run_fake_design_with(deck_brief={"pets": [pet]})
        self.assertIn(pet, {d["name"] for d in st["deck"]})
        self.assertEqual(st["design_mode"]["report"]["total"], 100)
        cut = names - {d["name"] for d in st["deck"]}
        named = {n for r in base["design_mode"]["relationships"] for n in r["cards"]}
        self.assertTrue(cut & named)  # the pet displaced a card curation's relationships named
        self.assertTrue(any("outside the final deck were dropped" in x
                            for x in st["design_mode"]["report"]["limitations"]))
        json.dumps(st["design_mode"])
```

Change the `test_designmode.py` import to `from pcb import claude, designer, designmode, packages`.

- [ ] **Step 2: Run them to verify they fail**

Run: `.venv/bin/python -m unittest tests.test_designmode -v`
Expected: `TypeError: run_fake_design() got an unexpected keyword argument 'calls_out'`, plus `KeyError: 'reopen'`.

- [ ] **Step 3: Give `run_fake_design` the fourth reply**

In `tests/helpers.py`:
1. Change `run_fake_design`'s signature to `def run_fake_design(name="Anowon, the Ruin Thief", identity_reply=None, curation_reply=None, art=b"jpeg", progress=None, reopen_reply=None, calls_out=None):`. Wrap it at about 116 characters.
2. Append these two lines to its docstring:

```
    reopen_reply: the fourth reply, used only when a check fails (default FAKE_REOPEN, which changes nothing).
    calls_out: a list that receives every request the fake client saw.
```

3. Replace the `replies = [...]` line and the `with` block with:

```python
    replies = [identity_reply or FAKE_IDENTITY, lambda kw: fake_scores(captured["candidates"]), cur,
               FAKE_REOPEN if reopen_reply is None else reopen_reply]
    client = SequenceClient(replies)
    with tempfile.TemporaryDirectory() as d, mock.patch.object(builder, "find_combos", return_value=[]), \
            mock.patch.object(discover, "discover", spy), mock.patch.object(curate, "assemble", spy_assemble):
        st = designmode.run(cdb(), model(), name, client=client,
                            flavor=discover.FlavorIndex("/nonexistent"), art_loader=lambda url: art,
                            printings=flavor_eval.Printings("/nonexistent"),
                            progress=progress, cache_dir=d, fetch_theme=lambda s, t: None)
    if calls_out is not None:
        calls_out.extend(client.calls)
    return st
```

- [ ] **Step 4: Add the reopen to `pcb/designmode.py`**

1. Add `reopen` to the `from . import (...)` lines, after `packages`.
2. Change `STAGES` to `("identity", "discovery", "scoring", "assembly", "curation", "reopen")`.
3. In the module docstring, add these lines directly after the `    deckbrief.force_pets ...` line. Pets go in before the checks run.

```
    packages.*              code checks relationships, cohesion, closing paths and essentials (report only)
  6 reopen.checks / repair  if a check or curation's self-check fails: ONE repair call, validated in code, then the
                            checks once more; what still fails is reported, conflicts first. Never a second reopen.
```

   In the docstring's last paragraph, add the sentence `If step 6's call fails, the curated deck stays.` after its first sentence.

4. Directly after the `essentials = packages.essentials_status(...)` line from Task 9, and before `signature, dropped = curate.keep_signature(...)`, add:

```python
    failing = reopen.checks(deck, view, closing, essentials, result.get("creative_check") or [])
    reopened = {"triggers": failing, "ran": False, "applied": [], "rejected": [], "package_edits": [],
                "essentials": [], "statuses": [], "signature": [], "still_failing": failing, "conflicts": []}
    if failing and curated:
        say("reopen", "Fixing what the checks found: %s" % ", ".join(dict.fromkeys(f["check"] for f in failing)))
        sig = [s["name"] for s in curate.keep_signature(cdb, deck, result.get("signature") or [])[0]]
        ess_before = essentials
        try:
            rp = reopen.repair(info, brief, cbrief, deck, pool, rels, sig, failing, bracket, max_price, client,
                               cache_dir)
            calls["reopen"], fix = rp["call"], rp["result"]
            before = deck
            deck, brief, fixed, refused, edits = reopen.apply(cdb, info, deck, pool, brief, cbrief, rels, sig, fix,
                                                              bracket, max_price, never)
            deck = curate.apply_notes(cdb, deck, fix)
            if check_combos:  # may also undo a curation or balancing add that the repair's add completes a combo with
                deck, combos, reverted = curate.revert_combos(info, deck, bracket, combos)
                refused += reverted
                gone = {r["add"] for r in reverted}
                fixed = [a for a in fixed if a["add"] not in gone]
                applied = [a for a in applied if a["add"] not in gone]
            rels, dropped_rels = packages.verify_relationships(
                cdb, deck, fix.get("relationships") or result.get("relationships") or [], brief, cmdrs)
            if dropped_rels:
                limitations.append("Relationships that named cards outside the repaired deck were dropped: %s."
                                   % ", ".join(dropped_rels))
            paths = fix.get("closing_paths") if ((fix.get("closing_paths") or {}).get("primary") or {}).get("how") \
                else result.get("closing_paths")
            view = packages.evaluate(deck, pool, brief, rels, cmdrs)
            closing = packages.closing_check(cdb, deck, brief, paths or {}, cmdrs)
            essentials = packages.essentials_status(deck, brief, cbrief, fix.get("essentials") or [], cmdrs)
            still = reopen.checks(deck, view, closing, essentials)  # the self-check isn't re-asked...
            said = [s.get("status") for s in fix.get("checks") or []
                    if str(s.get("check") or "").startswith("self-check")]
            if not said or any(x != "fixed" for x in said):  # ...so it stays listed unless the repair says it's fixed
                still += [dict(f, detail=f["detail"] + " (not re-asked after the repair)")
                          for f in failing if f["check"] == "self-check"]
            twists = {p["id"] for p in cbrief["packages"] if p.get("twist")}
            limitations += ["The reopen %s the twist package %s, so expect a more predictable list."
                            % ("dropped" if x["action"] == "drop" else "merged away", x["package"])
                            for x in edits if x["action"] in ("drop", "merge") and x["package"] in twists]
            # Both essentials lists follow cbrief["essentials"]; curation's claims stay under "before".
            reopened.update(ran=True, applied=fixed, rejected=refused, package_edits=edits,
                            essentials=[dict(x, before={k: b[k] for k in ("expressed", "status", "why")})
                                        for x, b in zip(essentials, ess_before)],
                            statuses=fix.get("checks") or [],
                            signature=reopen.signature_status(before, deck, sig, cbrief, fixed),
                            still_failing=still, conflicts=reopen.conflicts(fix.get("checks") or [], still, refused))
            applied += fixed
            rejected += [r for r in refused if r.get("add")]  # package-edit refusals stay under reopen
        except claude.ClaudeError as e:
            limitations.append("The reopen didn't run (%s), so the deck stays as curation left it." % e)
    elif failing:
        limitations.append("Some checks failed, but curation didn't run, so there was nothing to reopen.")
```

5. In the returned `"design_mode"` dict, add `"reopen": reopened,` after `"essentials": essentials,`.

After a repair, `brief` may hold its package edits. The report and `design_mode["identity"]` use that brief, so the job targets on screen match what was checked. `cbrief` stays frozen.

- [ ] **Step 5: Run the tests**

Run: `.venv/bin/python -m unittest tests.test_designmode tests.test_reopen tests.test_app_design tests.test_grounding tests.test_judge tests.test_cli -v`
Expected: all pass.

- [ ] **Step 6: Run the gate**

Run: `.venv/bin/python -m unittest discover -s tests -t .`
Expected: OK.

- [ ] **Step 7: Commit**

```bash
git add pcb/designmode.py tests/helpers.py tests/test_designmode.py
git commit -m "Reopen a Design deck once when a check fails, then check again and report what's left

Spec E and H (step 3c). The reopen runs after curation, pets and the combo revert,
only when a code check or curation's self-check fails and curation ran. One repair
call, through the same client and cache as the other calls. The checks run once
more; the self-check isn't re-asked, so it stays listed unless the repair says it's
fixed. The record keeps essentials before and after, what happened to each signature
element, what still fails and the conflicts. Dropping the twist is noted. A failed
call keeps curation's deck.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---
### Task 12: The UI shows grades, the creative brief, cohesion, closing paths, the reopen, conflicts, purposes and self-scored adds; old builds still render (spec B, C, D, E, H, I, J, K)

**Files:**
- Modify: `web/app.js`: constants after `CLAIM_LABELS`; `pollDesign`; `renderDesignPanel`; `renderRevise`.
- Test: `tests/test_app_design.py`, two tests. JS is checked with `node --check`, with a node render check and in the browser preview. The repo has no JS test runner, and adding one would be a new dependency that needs the user's OK.

**Interfaces:**
- Consumes: the `design_mode` keys from Tasks 6, 7b, 9 and 11, all optional for old builds; `state.revise.self_scored` from Task 7c.
- Produces: no API change. The UI is the user's view of the spec's "design explanation".

- [ ] **Step 1: Write the Python tests**

In `tests/test_app_design.py`, add `import json` and add to `class DesignApi`:

```python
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
                    "checks": d[k]["checks"]}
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
```

- [ ] **Step 2: Run them**

Run: `.venv/bin/python -m unittest tests.test_app_design -v`
Expected: both pass already. The server passes `design_mode` through untouched, and Task 7's `deck_entry` keeps D. These tests pin that for the new fields and for old builds; the rendering is checked in Steps 6 and 7.

- [ ] **Step 3: Add the constants and the reopen stage to `web/app.js`**

After `const CLAIM_LABELS = {...};`, add:

```js
const DIR_NAMES = { A: "A · Proven engine", B: "B · Thematic", C: "C · Hybrid" };
const EVIDENCE_LABELS = { quoted: "card text quoted", inferred: "inferred", thematic: "thematic" };
```

In `pollDesign`, replace the line `markStage(DESIGN_STAGES.findIndex(([id]) => id === p.stage), p.message);` with:

```js
    let i = DESIGN_STAGES.findIndex(([id]) => id === p.stage);
    if (i < 0 && p.stage === "reopen") {  // shown only when a check fails
      if ($("#loadSteps").children.length === DESIGN_STAGES.length) {
        $("#loadSteps").insertAdjacentHTML("beforeend", `<li>${esc(p.message)}</li>`);
      }
      i = DESIGN_STAGES.length;
    }
    markStage(i, p.message);
```

- [ ] **Step 4: Extend `renderDesignPanel`**

1. Replace the two lines `const dirName = {...};` and `const dir = (k) => ...;` with:

```js
  // Builds saved before 2026-10-14 have no grades, creative_brief, packages, closing_paths or reopen, keep string
  // packages and always chose C: every new section checks for its data first.
  const letter = (id.directions.chosen || "C").charAt(0), g = dm.grades || null, cb = dm.creative_brief || null;
  const dir = (k) => {
    const d = id.directions[k] || {}, gr = g && g[k], w = d.win_path || {};
    return `<div class="${k === letter ? "chosen" : ""}"><h4>${DIR_NAMES[k]}${k === letter ? ` <small>(${esc(id.directions.chosen)})</small>` : ""}</h4><p>${esc(d.summary || "")}</p>` +
      (gr ? `<p><small>${gr.feasible ? "Feasible" : "Not feasible"} · pool fill ${gr.fill == null ? "not measured" : Math.round(100 * gr.fill) + "%"}${gr.thin.length ? ` · thin: ${esc(gr.thin.join(", "))}` : ""}${gr.win_ok ? "" : " · no checkable win path"}${gr.twist ? " · has a twist package" : " · no twist package"}</small></p>` : "") +
      (w.how ? `<p><small>Wins: ${esc(w.how)}</small></p>` : "") + `</div>`;
  };
  const conflicts = ((g && g.conflicts) || []).map((x) => ({ check: x.what, why: x.why }))
    .concat((dm.reopen && dm.reopen.conflicts) || []);
  const essLi = (e) => `<li><b>${esc(e.what)}</b> <span class="claim">${esc(e.kind)}</span> ` +
    (e.expressed === true ? "in the deck" : e.expressed === false ? `<span class="rej">no card in the deck</span>` : "not code-checked") +
    (e.status ? ` · ${dm.reopen && dm.reopen.ran ? "after the reopen" : "curation"}: ${esc(e.status)}${e.why ? ` (${esc(e.why)})` : ""}` : "") + `</li>`;
  const relLi = (r) => `<li>${esc(r.cards.join(" + "))} <span class="claim ${r.evidence === "quoted" ? "card-data" : r.evidence === "inferred" ? "model-recall" : "interpretation"}">${esc(EVIDENCE_LABELS[r.evidence] || r.evidence)}</span>${r.how ? `: ${esc(r.how)}` : ""}` +
    ((r.quotes || []).length ? `<br><small>${r.quotes.map((q) => `${esc(q.card)}: “${esc(q.text)}”${q.found ? "" : " (not found in its text)"}`).join(" · ")}</small>` : "") + `</li>`;
  const pkgBlock = (p) => `<div><h4>${esc(p.name)}${p.essential ? " · essential" : ""}${p.twist ? " · twist" : ""}</h4><p>${esc(p.loop)}</p>
    <p><small>${p.live === null ? "no jobs (not code-checked)" : p.live ? "live" : `<span class="rej">not live</span>`}${p.weak ? ` · <span class="rej">weakly connected</span>` : ""}${p.jobs.map((j) => ` · ${esc(j.id)} (${esc(j.part)}) ${j.have}/${j.min}`).join("")}${p.on_type != null ? ` · ${p.on_type} share the commander's creature types` : ""}</small></p>
    ${p.relationships.length ? `<ul>${p.relationships.map(relLi).join("")}</ul>` : "<p><small>No relationships named.</small></p>"}</div>`;
  const loose = (dm.relationships || []).filter((r) => !r.package);
  const pathBlock = (title, p) => !p || !(p.how || p.cards.length) ? `<div><h4>${title}</h4><p class="rej">None named.</p></div>` :
    `<div><h4>${title}</h4><p>${esc(p.how)}</p>` +
    (p.cards.length ? `<p><small>Cards: ${esc(p.cards.join(", "))}</small></p>` : "") +
    (p.missing.length ? `<p class="rej">Not in the deck: ${esc(p.missing.join(", "))}</p>` : "") +
    (p.depends_on.length ? `<p><small>Depends on: ${esc(p.depends_on.join("; "))}</small></p>` : "") +
    (p.vulnerable_to.length ? `<p><small>Vulnerable to: ${esc(p.vulnerable_to.join("; "))}</small></p>` : "") + `</div>`;
  const ro = dm.reopen && dm.reopen.triggers.length ? dm.reopen : null;
```

2. In the `el.innerHTML` template, right after the line `${(c.caveats || []).map((x) => `<p class="warn">⚠ ${esc(x)}</p>`).join("")}`, add:

```js
    ${conflicts.map((x) => `<p class="warn">⚠ Conflict (${esc(x.check)}): ${esc(x.why)}</p>`).join("")}
```

3. In the Signature choices list, replace `<span class="role">${esc(s.role)}</span>` with:

```js
<span class="role">${esc(s.role)}</span>${s.purpose ? ` <span class="claim">${esc(s.purpose)}</span>` : ""}
```

4. Right after the `</div>` that closes the first `<div class="concept-grid two">` (the Core loop and Signature choices grid), and before `<details><summary>Identity brief`, add:

```js
    ${cb ? `<details open><summary>Creative brief: what must survive</summary><div class="concept-grid two">
      <div><h4>Promise</h4><p>${esc(cb.promise)}</p><h4>Metaphor</h4><p>${esc(cb.metaphor)}</p><h4>Not the predictable list</h4><p>${esc(cb.distinction)}</p></div>
      <div><h4>Essentials</h4><ul>${(dm.essentials || cb.essentials).map(essLi).join("")}</ul>${cb.interactions.length ? `<h4>Intended interactions</h4><ul>${cb.interactions.map((i) => `<li>${esc(i.how)}${i.cards.length ? ` <small>(${esc(i.cards.join(", "))})</small>` : ""}</li>`).join("")}</ul>` : ""}</div>
    </div></details>` : ""}
    ${dm.closing_paths ? `<details><summary>How it wins: primary and backup paths</summary><div class="concept-grid two">${pathBlock("Primary path", dm.closing_paths.primary)}${pathBlock("Backup path", dm.closing_paths.backup)}</div>
      ${dm.closing_paths.short.length ? `<p class="rej">Win-path jobs under target: ${esc(dm.closing_paths.short.join(", "))}</p>` : ""}<p><small>${esc(dm.closing_paths.note)}</small></p></details>` : ""}
    ${(dm.packages || []).length ? `<details><summary>Cohesion: packages and how the cards connect (${dm.packages.length})</summary>
      <div class="concept-grid two">${dm.packages.map(pkgBlock).join("")}</div>
      ${loose.length ? `<h4>Other relationships</h4><ul>${loose.map(relLi).join("")}</ul>` : ""}
      ${(dm.isolated || []).length ? `<p class="rej">Theme cards tied to nothing: ${esc(dm.isolated.join(", "))}</p>` : ""}
      ${dm.on_type ? `<p><small>${dm.on_type.cards} of ${dm.on_type.theme_slots} theme cards share the commander's creature types (descriptive, not a goal).</small></p>` : ""}
      <p><small>Relationships are Claude's claims. “Card text quoted” means code found a quoted phrase from each card in its rules text: evidence, not a rules proof. “Tied to nothing” and “weakly connected” also count the scorer's links: name-only, inferred, not checked by code.</small></p></details>` : ""}
```

5. Right before `<details><summary>Validation &amp; confidence`, add:

```js
    ${ro ? `<details><summary>Reopen: ${ro.ran ? `one repair pass, ${ro.applied.length} swap${ro.applied.length === 1 ? "" : "s"}` : "didn't run"}${ro.still_failing.length ? `, ${ro.still_failing.length} still failing` : ""}</summary><ul>
      ${ro.triggers.map((f) => `<li>Check failed · ${esc(f.check)}: ${esc(f.detail)}</li>`).join("")}
      ${ro.applied.map((a) => `<li>Swapped ${esc(a.cut)} for <b>${esc(a.add)}</b>: ${esc(a.why)}</li>`).join("")}
      ${ro.package_edits.map((e) => `<li>Package edit (${esc(e.action)}) ${esc(e.package || e.job)}${e.into ? ` into ${esc(e.into)}` : ""}: ${esc(e.why)}</li>`).join("")}
      ${ro.rejected.filter((r) => !r.add).map((r) => `<li class="rej">Package edit refused (${esc(r.action || "")}) ${esc(r.package || r.job || "")}: ${esc(r.reason)}</li>`).join("")}
      ${(ro.essentials || []).map((e) => `<li>Essential ${esc(e.what)}: ${esc(e.before.status || "-")} → ${esc(e.status || "not stated")}${e.why ? ` (${esc(e.why)})` : ""}${e.expressed === false ? ` · <span class="rej">no card in the deck</span>` : ""}</li>`).join("")}
      ${(ro.signature || []).map((s) => `<li${s.status === "cut" || s.status === "changed" ? ` class="rej"` : ""}>Signature ${esc(s.kind)} · ${esc(s.what)}: ${esc(s.status)}${s.why ? ` (${esc(s.why)})` : ""}</li>`).join("")}
      ${ro.statuses.map((s) => `<li>${esc(s.check)}: ${esc(s.status)} · ${esc(s.why)}</li>`).join("")}
      ${ro.still_failing.map((f) => `<li class="rej">Still failing · ${esc(f.check)}: ${esc(f.detail)}</li>`).join("")}
    </ul></details>` : ""}
```

6. In the Validation list:
   - Replace the `${rep.audit ? `<li>Flavor coverage ...` line with:

```js
      ${rep.audit ? `<li>Flavor density ${Math.round(100 * rep.audit.coverage)}% (descriptive, not a goal) · a key card in the first 10 cards in ${Math.round(100 * rep.audit.consistency)}% of games${rep.audit.distinct_share != null ? ` · ${Math.round(100 * rep.audit.distinct_share)}% of the deck outside EDHREC's top 60` : ""}</li>` : ""}
```

   - Right after the `<li>Combo check: ${esc(rep.combo_check)}</li>` line, add:

```js
      ${(dm.creative_check || []).map((x) => `<li${x.ok ? "" : ` class="rej"`}>Self-check · ${esc(x.dimension || x.question || "")}: ${esc(x.answer)}</li>`).join("")}
      ${dm.self_scored ? `<li>${dm.self_scored} added card${dm.self_scored === 1 ? " was" : "s were"} self-scored: Claude scored ${dm.self_scored === 1 ? "it" : "them"} when adding; the scorer never rated ${dm.self_scored === 1 ? "it" : "them"}.</li>` : ""}
```

   The purpose-gate misses already reach the Validation list as a limitation (Task 7b), and each one's chip carries a ⚠ (Task 7).

- [ ] **Step 5: Mark self-scored adds in `renderRevise`**

In the `r.applied.map(...)` row, replace `<li><b>${esc(a.add)}</b> instead of ${esc(a.cut)}: ${esc(a.why)}${impactLines(a.impact)}</li>` with:

```js
<li><b>${esc(a.add)}</b>${a.self_scored ? ` <span class="claim model-recall">self-scored</span>` : ""} instead of ${esc(a.cut)}: ${esc(a.why)}${impactLines(a.impact)}</li>
```

Then, directly after that `</ul>`, add:

```js
${r.self_scored ? `<p class="hint">${r.self_scored} add${r.self_scored === 1 ? " was" : "s were"} self-scored: Claude scored ${r.self_scored === 1 ? "it" : "them"} for the purpose check because the deck's scorer never rated ${r.self_scored === 1 ? "it" : "them"}.</p>` : ""}
```

- [ ] **Step 6: Syntax check and an offline render check**

Run: `node --check web/app.js`
Expected: no output, exit 0.

Then render the panel with node against three build shapes. `SCRATCH` is your session's scratchpad directory; these are throwaway files, not repo files.

```bash
export SCRATCH=<your scratchpad directory>
PCB_NO_VENV=1 .venv/bin/python -c "
import copy, json, os
from tests import helpers
out = os.environ['SCRATCH']
nb = {'primary': {'how': 'Rogues connect.', 'cards': [], 'depends_on': [], 'vulnerable_to': []},
      'backup': {'how': '', 'cards': [], 'depends_on': [], 'vulnerable_to': []}}
fix = dict(helpers.FAKE_REOPEN, checks=[{'check': 'win path', 'status': 'conflict', 'why': 'test conflict'}])
new = helpers.run_fake_design(curation_reply={'closing_paths': nb}, reopen_reply=fix)['design_mode']
old = copy.deepcopy(helpers.design_state()['design_mode'])
for k in ('creative_brief', 'grades', 'relationships', 'packages', 'isolated', 'on_type', 'closing_paths',
          'essentials', 'reopen', 'purpose_misses', 'self_scored'):
    old.pop(k)
d = old['identity']['directions']
for k in 'ABC':
    d[k] = {'summary': d[k]['summary'], 'packages': [p['name'] for p in d[k]['packages']], 'checks': d[k]['checks']}
d.pop('ranking'); d['chosen'] = 'C-light'
old['creative_check'] = [{'question': 'Recognizable?', 'answer': 'Yes', 'ok': True}]
for name, dm in (('new', new), ('default', helpers.design_state()['design_mode']), ('old', old)):
    json.dump({'design_mode': dm, 'info': {'names': ['Anowon, the Ruin Thief']}, 'bracket': 2},
              open(os.path.join(out, 'build_%s.json' % name), 'w'))
"
```

Write `$SCRATCH/render.js`:

```js
// Offline smoke test: run renderDesignPanel from web/app.js against saved builds.
const fs = require("fs");
const [appPath, ...files] = process.argv.slice(2);
const src = fs.readFileSync(appPath, "utf8");
const line = (rx) => src.match(rx)[0];
const i = src.indexOf("function renderDesignPanel()");
const rest = src.slice(i), end = rest.match(/\n}\n/);
const code = [line(/^const esc = .*$/m), line(/^const CLAIM_LABELS = .*$/m), line(/^const DIR_NAMES = .*$/m),
  line(/^const EVIDENCE_LABELS = .*$/m), line(/^const claimLi = .*$/m), rest.slice(0, end.index + end[0].length),
  "return renderDesignPanel;"].join("\n");
const needles = ["Conflict (win path): test conflict", "Creative brief: what must survive",
  "How it wins: primary and backup paths", "None named.", "Cohesion: packages and how the cards connect",
  "Reopen: one repair pass, 0 swaps, 1 still failing", "Self-check · identity", "Flavor density",
  "Directions considered (chose C-light)", "Self-check · Recognizable?"];
for (const f of files) {
  const el = { hidden: true, className: "", innerHTML: "" };
  const render = new Function("state", "$", code)({ build: JSON.parse(fs.readFileSync(f, "utf8")) }, () => el);
  try {
    render();
    const text = el.innerHTML.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ");
    console.log("== " + f + ": OK");
    for (const n of needles) console.log("   " + (text.includes(n) ? "has " : "no  ") + JSON.stringify(n));
  } catch (e) {
    console.log("== " + f + ": THROWS " + e.stack.split("\n").slice(0, 2).join(" | "));
  }
}
```

Run: `node "$SCRATCH/render.js" web/app.js "$SCRATCH/build_new.json" "$SCRATCH/build_default.json" "$SCRATCH/build_old.json"`

Expected:
- All three print `OK`; none throws.
- `build_new.json` has every needle from "Conflict (win path): test conflict" through "Flavor density".
- `build_old.json` has "Directions considered (chose C-light)" and "Self-check · Recognizable?".
- `build_default.json` has "Cohesion: packages and how the cards connect".

If `renderDesignPanel` starts calling another top-level helper, add that helper's line to `code` the same way.

- [ ] **Step 7: Check it in the browser (main session; a subagent reports this step as not done)**

1. Start the preview with `preview_start`, name `precon-builder` (from `.claude/launch.json`).
2. **Old build:** open ☰ My decks and open a saved Design build from before this work. Check with `read_page` that the Design panel renders, with "Directions considered (chose C…)" and the validation list. `read_console_messages` must show no errors.
3. **New shape:** with that build open, use `javascript_tool` to run `state.build.design_mode = <the design_mode object in $SCRATCH/build_new.json>; renderConcept();`.
4. Check with `read_page` that the Step 6 strings appear, and that there are no console errors.
5. Take a screenshot as proof, then reload the page so the injected state is gone.

- [ ] **Step 8: Run the gate**

Run: `.venv/bin/python -m unittest discover -s tests -t .`
Expected: OK.

- [ ] **Step 9: Commit**

```bash
git add web/app.js tests/test_app_design.py
git commit -m "Show direction grades, the creative brief, cohesion, closing paths, the reopen and purposes

Conflicts from grading and the reopen go to the top of the panel. Relationships carry
their evidence label and say quotes are evidence, not a rules proof; scorer links are
labelled name-only; closing paths say membership was checked, not the win; density and
on_type are labelled descriptive. Signature picks show their purpose, and self-scored
adds are marked. Builds saved before these fields render as before. The progress
overlay adds the reopen step only when a check fails.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---
### Task 13: Docs, the full gate, and a fresh review before any live run

**Files:**
- Modify: `CLAUDE.md`, `docs/superpowers/specs/2026-10-14-concepts-packages-design.md` (status line only).

- [ ] **Step 1: Update `CLAUDE.md`'s "Design mode" section**

Make each edit with Edit, using the exact text given. Several anchors span two lines; keep the two-space indent of the continuation lines.

1. Replace

```
`discover.py` (6 pipelines, round-robin cap 220, provenance) -> `curate.py` (call 2: M/T/R/D scores, total =
  8 x (.40M+.35T+.15R+.10D), no popularity term;
```

with

```
`discover.py` (6 pipelines, round-robin cap 220, provenance) -> `curate.py` (call 2: M/T/E/R scores and a purpose,
  total = 8 x (.35M+.30T+.20E+.15R), no popularity term;
```

If the second line now runs past about 120 characters, rewrap it.

2. Replace

```
code counts each job's legal cards (`grade_direction`); a job thinner than its min lightens the direction to
  C-light and lowers the min.
```

with

```
code grades all three directions in one pass (`grounding.grade_directions`, see below).
```

Leave the rest of that line (` Every candidate gets code-found flavor evidence and baggage flags into call 2 (audit`) and the lines after it unchanged. Rewrap if the joined line passes about 120 characters.

3. Replace `F4/F6/F7 (report only, `grounding.audit`): flavor coverage vs 60%,` with `F4/F6/F7 (report only, `grounding.audit`): flavor density (descriptive, never a failure),`.

4. Replace `F10: a C-light deck keeps its original concept in the name and 2-3 signature picks.` with `F10: a lightened (`<letter>-light`) deck keeps its original concept in the name and 2-3 signature picks.`

5. Replace `three Opus calls on the Claude plan` with `three Opus calls (four when the reopen fires) on the Claude plan`.

6. Replace the two-line `- Judge: ...` bullet with:

```
- Judge v2: `.venv/bin/python scripts/judge.py --yes [--baseline docs/evals/judge-<stamp>.json]`: a held-out 8-commander
  panel (seed "judge-v2 2026-10-14", frozen at its first draw in `data/judge/held-out-panel.json`; with --baseline the
  panel is that run's commanders) vs Precon Level 2, 3 samples in both orders, with the commander's art; function and
  synergy unchanged plus five creative dimensions (identity, expression, experience, cohesion, distinctiveness).
  `--compare A.txt B.txt --commander "<name>"` judges two decklist files (`precon.py "<name>" --design --out F`,
  `scripts/edhrec_average.py`). Summaries in `docs/evals/`. Live builds and the judge use the plan's Opus limits (or
  API money): ask first.
```

- [ ] **Step 2: Add a section to `CLAUDE.md`**

Add this section after the "Design mode" section, before "## Revisions and memory":

```
## Hybrid design: graded concepts, purposes, packages, closing paths, reopen (built 2026-10-<dd>, spec docs/superpowers/specs/2026-10-14-concepts-packages-design.md)
- Governing idea (spec section 0, the user's): every card earns its place by mechanical, thematic or experiential
  contribution; every inclusion needs a defensible purpose; cohesion beats density; EDHREC is evidence, not authority.
- Call 1 writes, per direction, a creative brief (promise, metaphor, distinction from the predictable deck, packages
  with essential and twist flags, essentials, intended interactions, a win path) and ranks A/B/C. Each direction has
  a twist package: cards outside the commander's own creature types and keyword. Jobs list their directions, package
  and part; `essential` comes from the package (a package an essential names is essential). `pcb/directions.py`
  reads old builds (string packages, chosen C/C-light) and new ones: never assume direction C.
- `grounding.grade_directions` grades all three in one pool pass and takes the first feasible one in Claude's ranking
  (no thin essential or win-path job, a checkable win path). Thin optional jobs lighten it to `<letter>-light`; thin
  essential ones keep their target and are conflicts. No twist package = a limitation.
- Scoring is M/T/E/R + purpose (E = experiential contribution; it replaced D, which tracked obscurity) plus up to 3
  name-only scorer links. The purpose gate (`curate.defensible`): M >= 2, and one of M/T/E >= 4 or two >= 3; generic
  filler (T <= 1, E <= 2) only at M 5. Gate-failing cards fill theme slots only when too few pass (`GATE_PENALTY`,
  marked `purpose_ok: false`). Adds are judged by `curate.add_scores`: the scorer's scores when it rated the card,
  else Claude's own claim (`self_scored`). Curation, the reopen and Design-mode comment revisions all go through
  `role_floor(gate=True)`; Precon revisions aren't gated.
- Curation adds relationships (rules quotes checked word for word: quoted / inferred / thematic), primary and backup
  closing paths (membership and coverage only), essential statuses, stated purposes and a five-dimension self-check.
  `pcb/packages.py` checks them; the commander counts as a deck card. Cohesion = relationships and packages; density
  and `on_type` (cards sharing the commander's creature types) are descriptive only, never a trigger or a goal.
- `pcb/reopen.py`: if a check fails (win path, package, isolated > 25%, essentials, self-check; never a proxy
  metric), ONE repair call: up to 8 swaps from scored candidates that pass the gate, plus optional-package edits.
  Code protects essentials, signature cards (quoted relationships, signature picks, intended-interaction cards),
  essential and win-path targets and role slots; refusals that protected the concept turn still-failing checks into
  conflicts, shown first in the UI. Never a second reopen.
- The numbers (caps, gate thresholds, the penalty, 25%, 1/3, 3 links, 8 swaps) are hypotheses: tune on dev commanders
  only, never the held-out panel.
```

Replace `<dd>` with the day Task 12 was committed (`git log -1 --format=%ad --date=format:%d`).

- [ ] **Step 3: Update the spec's status line**

In `docs/superpowers/specs/2026-10-14-concepts-packages-design.md`, replace the whole line that starts with `Status: revision 3` with:

```
Status: revision 3, approved <YYYY-MM-DD, the day the user approved it in Step 0>. Built per docs/superpowers/plans/2026-10-14-concepts-packages.md.
```

Then run `git diff docs/superpowers/specs/2026-10-14-concepts-packages-design.md`. Expected: the status line is the only change. If anything else changed, another session edited the spec; stop and ask before staging it.

- [ ] **Step 4: Run the full gate and the leftovers check**

```bash
.venv/bin/python -m unittest discover -s tests -t . && node --check web/app.js && ! grep -rn "check_depth\|d\[\"C\"\]\|get(\"C\")\|M/T/R/D" pcb web/app.js app.py precon.py
```

Expected:
- the tests pass;
- `node` is quiet;
- the grep prints nothing, so no reader still assumes direction C or D scores;
- the whole chain exits 0.

- [ ] **Step 5: Commit**

```bash
git add CLAUDE.md docs/superpowers/specs/2026-10-14-concepts-packages-design.md
git commit -m "Document hybrid design: graded concepts, purposes and the gate, packages, closing paths, the reopen, judge v2

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

- [ ] **Step 6: Fresh-eyes review (main session)**

Dispatch the `rogue-studio:reviewer` agent on the unpushed commits from Task 1 onward. Ask it to check in particular:
- Precon mode and `fill_deck` untouched; `revise.py` changed only as spec J says, with Precon-mode revisions ungated;
- no live calls in tests: every Claude call site threads `client` and `cache_dir`;
- every new `design_mode` field is JSON-native;
- no reader assumes direction C or D scores;
- the purpose gate can't be bypassed by a self-score when the scorer rated the card;
- no proxy metric (density, `on_type`, EDHREC share, world, keyword hits) is a trigger;
- cache keys change only where prompts changed.

Fix every confirmed finding as its own commit, with the gate green. Report the findings and fixes to the user before Task 14.

---

### Task 14: The Ygra slice (main session; needs the user's OK; ends with a STOP for review)

- [ ] **Step 1: Ask for approval**

Send this in chat and wait:

> The build is done and reviewed, and the gate is green at `<sha>`. Approve the Ygra slice?
> 1. A revised Design build of Ygra: 3 Opus calls, 4 if the reopen fires; about 8–10 minutes.
> 2. Three blind judge pairs (revised vs current, revised vs EDHREC, current vs EDHREC), 3 samples each: 9 Opus calls.
>
> What can go wrong:
> - The reopen adds 1 call and about 2 minutes.
> - Call 1 can be cut off; a retry costs 3–4 calls.
> - The EDHREC average deck isn't checked against bracket or price rules, so it's labelled unvalidated.
> - Ygra was used in development, so its judge result isn't independent evidence.
> - A difference inside the judge's spread is reported as "no measurable change".
>
> Nothing runs until you say so.

**STOP until approved.**

- [ ] **Step 2: Build and judge**

```bash
.venv/bin/python precon.py "Ygra, Eater of All" --design --out data/judge/compare/ygra-revised.txt
```

```bash
.venv/bin/python scripts/judge.py --yes --compare data/judge/compare/ygra-revised.txt data/judge/compare/ygra-baseline.txt --commander "Ygra, Eater of All"
```

```bash
.venv/bin/python scripts/judge.py --yes --compare data/judge/compare/ygra-revised.txt data/judge/compare/ygra-edhrec.txt --commander "Ygra, Eater of All"
```

```bash
.venv/bin/python scripts/judge.py --yes --compare data/judge/compare/ygra-baseline.txt data/judge/compare/ygra-edhrec.txt --commander "Ygra, Eater of All"
```

- [ ] **Step 3: Compute the card changes among the three decks, and the steal check**

```bash
PCB_NO_VENV=1 .venv/bin/python -c "
import re
from tests import helpers
from pcb import designer
def names(p):
    out = set()
    for line in open(p):
        m = re.match(r'^\s*\d+\s+(.+?)(?:\s+\([A-Za-z0-9]+\)\s+\S+)?\s*$', line)
        if m and not line.startswith('#'):
            out.add(m.group(1))
    return out
d = 'data/judge/compare/'
cur, rev, avg = names(d + 'ygra-baseline.txt'), names(d + 'ygra-revised.txt'), names(d + 'ygra-edhrec.txt')
print('revised adds vs current:', sorted(rev - cur)); print('revised cuts vs current:', sorted(cur - rev))
print('shared with EDHREC average: current %d, revised %d' % (len(cur & avg), len(rev & avg)))
print('current vs EDHREC: only current', sorted(cur - avg)); print('only EDHREC (vs current)', sorted(avg - cur))
print('revised vs EDHREC: only revised', sorted(rev - avg)); print('only EDHREC (vs revised)', sorted(avg - rev))
steal = lambda s: sorted(n for n in s if 'gain control of target artifact' in (designer._lookup(helpers.cdb(), n) or {}).get('oracle_text', '').lower())
print('steal effects: current', steal(cur), 'revised', steal(rev))
"
```

- [ ] **Step 4: Get the user's blind ratings**

1. Write `data/judge/compare/ygra-rating-sheet.md`:
   - the three decklists as `decklist()`-style text, labelled X, Y and Z;
   - the order drawn by `random.Random("ygra ratings").shuffle`;
   - under each list, a blank rating table: function, synergy, identity, expression, experience, cohesion, distinctiveness, 1–5 each.
2. Write the key to `data/judge/compare/ygra-rating-key.json`. Both files are gitignored.
3. Send the sheet with `SendUserFile` and ask the user to rate it. Don't reveal the key until they reply.

- [ ] **Step 5: Write `docs/evals/2026-10-<dd>-ygra-slice.md`**

Take every section from the files named here:
- **Code and builds:** the baseline and revised shas, and the file paths.
- **Card changes:** from Step 3. Revised vs current adds and cuts, and each Design deck's differences from EDHREC's average.
- **Direction grades and choice:** `ygra-revised.design.json` → `design_mode.grades` (feasible, fill, thin, win path, twist), `identity.directions.why`, and any grading conflicts.
- **Creative brief and essentials:** `design_mode.creative_brief`; `design_mode.essentials` with expressed, status and why. Say which essentials stayed, changed or were lost.
- **Concept, current vs revised:**
  - Put the current build's `design_mode.concept` (name, core_loop, win_plan) beside the revised build's `concept` and `creative_brief` (promise, metaphor, distinction).
  - For each thematic element of the current concept, say whether the revised deck kept it, changed it or lost it, and why.
  - Mark this as interpretation, not code-checked.
- **Signature choices and interactions, current vs revised:**
  - Every `design_mode.signature` pick (name, role, purpose, concept_link) from both design.json files, marked in both / current only / revised only.
  - The revised build's intended `creative_brief.interactions`, each marked by whether its named cards are in each deck, and by whether a relationship in `design_mode.relationships` expresses it (with its evidence label).
  - If the reopen ran, `design_mode.reopen.signature`: status and why per element.
  - Say which signature elements remain, which changed, and why: curation choice, reopen swap, pet, or combo revert.
- **Cohesion:**
  - `design_mode.packages`: live, weak, jobs, twist, and `on_type` per package.
  - Each relationship with its evidence label, and the shares quoted / inferred / thematic.
  - `isolated`.
- **Purposes and the gate:**
  - the count of each scored `purpose` among theme-slot cards;
  - `design_mode.purpose_misses`;
  - `design_mode.self_scored`.
- **Closing paths:** primary and backup `how`, `cards`, `depends_on` and `vulnerable_to`, the `short` list, and the note sentence word for word.
- **Reopen:** triggers, swaps, package edits, refusals, essentials before → after (`reopen.essentials`), statuses, still failing, conflicts.
- **Descriptive diagnostics (never goals):**
  - flavor density from `report.audit`;
  - `on_type` across theme slots, for both Design builds and for the EDHREC average. Use `packages.on_type` on its card list with Ygra as the commander.
- **Function:** `design_mode.report.roles` and `report.jobs` for both Design builds, and the top-level `comparison` rows (metric, value, precon median/range, flag) from both `.design.json` files, side by side.
- **Test results:** in a section of its own, apart from the judge and the ratings:
  - the gate command, the sha it ran at, and its result (tests run, failures);
  - say that these tests check that the code computes what it claims, not creative quality.
- **Judge:**
  - the three compare results: means and spread;
  - write any difference inside the spread as "no measurable change";
  - state that Ygra was used in development, so this isn't independent evidence;
  - state that the judge is the same model family as the designer.
- **The user's blind ratings:** unblinded with the key.
- **Steal effects:** the audit's missed class, from Step 3.
- **Two separate lists:**
  - what code verified: tests, membership, coverage, quotes;
  - the claims about how the deck plays, which are untested.

  Then one line: neither the automated tests nor the judge scores are evidence of actual gameplay enjoyment. Better connectivity or higher mechanics scores alone never count as an improvement.
- **Opus calls used:** the non-cached `report.calls` from both Design builds, plus 9 judge calls, with seconds where recorded.

```bash
git add docs/evals/2026-10-*-ygra-slice.md
git commit -m "Ygra slice: current vs revised Design mode vs EDHREC's average, with the user's blind ratings

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

- [ ] **Step 6: STOP for review**

Send the write-up (`SendUserFile`) with a short summary:
- the actual card changes;
- whether the essentials and signature elements survived;
- the closing paths;
- the gate result, then the judge and rating results. Keep these apart from each other and from the untested claims about how the deck plays.

Don't start Task 15 until the user says so.

---

### Task 15: Krenko and Kenrith, plus an optional Kozilek and Chatterfang check (main session; needs the user's OK)

- [ ] **Step 1: Ask for approval**

Send this in chat and wait:

> Approve the two remaining dev commanders? For Krenko, Mob Boss (narrow engine) and Kenrith, the Returned King (several archetypes): a revised Design build each (3 Opus calls, 4 with a reopen) and one blind pair each, revised vs current (3 calls). That's about 12–14 Opus calls and 20 minutes.
>
> [If the Task 4 current builds weren't made, add:] It also needs a current build of each from the baseline code `<BASELINE short sha>`: 3 more Opus calls each, about 6 calls and 16 minutes more.
>
> Optional, separately: Kozilek, Butcher of Truth and Chatterfang, Squirrel General, where the first held-out run lost on surprise. Same shape: a current and a revised build each, plus one pair, about 18–20 calls and 30 minutes. These two have been looked at during development, so the result isn't independent evidence.
>
> What can go wrong:
> - The same risks as the Ygra slice.
> - I'll also report how often the reopen fired and how often the chosen direction wasn't C.
> - If the reopen fires on most builds, I'll propose a tuning change, not apply it.
>
> Nothing runs until you say so.

**STOP until approved.** Run only what was approved.

- [ ] **Step 2: Build any missing current decks from BASELINE (no worktree)**

For each approved commander whose `data/judge/compare/<slug>-baseline.txt` doesn't exist, with `<slug>` = `krenko`, `kenrith`, `kozilek` or `chatterfang`:

```bash
B="<your scratchpad directory>/baseline" && rm -rf "$B" && mkdir -p "$B"
git archive <BASELINE> | tar -x -C "$B"
for p in data/cache data/arts.db data/user; do rm -rf "$B/$p"; ln -s "$PWD/$p" "$B/$p"; done
.venv/bin/python "$B/precon.py" "<commander>" --design --out data/judge/compare/<slug>-baseline.txt
```

Notes:
- Run it from the repo root, so `--out` lands in the main checkout.
- `pcb/net.py` resolves `data/` from the export, so the baseline `pcb` runs while the caches, `arts.db` and memory are shared.
- It uses the default subscription backend. Don't copy or link `.env`.
- Delete `$B` afterwards.
- Record in the write-up that this current build was made later than Task 4, and give the BASELINE sha.

- [ ] **Step 3: Build, judge and write up**

For each approved commander:

```bash
.venv/bin/python precon.py "<commander>" --design --out data/judge/compare/<slug>-revised.txt
```

```bash
.venv/bin/python scripts/judge.py --yes --compare data/judge/compare/<slug>-revised.txt data/judge/compare/<slug>-baseline.txt --commander "<commander>"
```

Then:
1. Write `docs/evals/2026-10-<dd>-krenko-kenrith.md` (and the Kozilek/Chatterfang check in its own section if it ran). Use the same sections as Task 14 Step 5, except the EDHREC pair and the ratings. Also report:
   - the reopen trigger rate across the dev builds;
   - how often the chosen direction wasn't C;
   - for Kozilek and Chatterfang, whether the twist package made it into the deck, and `on_type` before and after.
2. If a hypothesis number misbehaves on these dev builds (for example the reopen fires on every build, or the gate leaves many `purpose_misses`), propose the change to the user. Don't apply it unasked.
3. Commit the write-up.

---

### Task 16: The held-out judge after (main session; needs the user's OK)

- [ ] **Step 1: Ask for approval**

Send this in chat and wait:

> Approve the after-run? Held-out judge v2 on `<sha>`, on the same frozen panel (the baseline summary's commanders) with 3 samples. About 56–64 Opus calls: per commander, 3 Design calls, plus 1 if the reopen fires, plus 1 Precon designer call and 3 judge samples. Up to 8 fewer if the Precon designer calls are cache hits from the baseline run. About 1.5 hours. `scripts/judge.py` prints its own estimate before it starts.
>
> What can go wrong:
> - If the reopen fires on every build, the run reaches the top of the range.
> - The panel is the baseline's, so the before and after runs judge the same commanders.
> - A difference inside the spread is reported as "no measurable change".
> - The judge is the same model family as the designer.
>
> Nothing runs until you say so.

**STOP until approved.**

- [ ] **Step 2: Run against the baseline**

```bash
.venv/bin/python scripts/judge.py --yes --baseline docs/evals/judge-<baseline stamp>.json
```

- [ ] **Step 3: Write `docs/evals/2026-10-<dd>-acceptance.md`**

Report the spec's four acceptance criteria as a table (criterion, measured, pass or fail):
1. **Functional:** the gate passes; the function gap is ≥ −0.5 and dropped by no more than 0.25; `same_panel` is true (all from `against_baseline`).
2. **Creative:** wins ≥ 6/8 and no fewer than the baseline minus 1; revised doesn't lose to current in the Ygra pairs.
3. **Identity preserved:** no essential lost without a listed conflict, across Ygra, Krenko and Kenrith.
4. **The user's ratings:** the Ygra rating for revised is at least current's.

Also:
- If the baseline itself failed (1) or (2), apply the spec's fallback rule: the bar becomes "after passes".
- Write "no measurable change" wherever a difference is inside the spread.
- Keep the gate result (criterion 1) and the judge results in separate sections. State that the tests check only that the code computes what it claims, and that the judge is a same-model check against regressions. Neither is evidence of gameplay enjoyment. Better connectivity or higher mechanics scores alone never count as an improvement.
- List the automated checks and the untested claims separately.

Commit it, then send it to the user.

---

## Self-review notes

- **Spec coverage.** Each spec section has a task:
  - 0 (the hybrid philosophy): served by B and H (Tasks 5, 6), I and J (Tasks 7, 7b, 7c), C and K (Tasks 7–9), D (Tasks 8, 9), E (Tasks 10, 11), F (Task 2); written into CLAUDE.md in Task 13.
  - A → Task 5 (call 1) and Task 6 (the frozen creative brief).
  - B → Tasks 5 and 6.
  - C → Task 7 (links), Task 8 (checks), Task 9 (curation).
  - D → Tasks 8 and 9.
  - E → Tasks 10 and 11.
  - F → Task 2.
  - G → Task 1.
  - H → Task 5 (twist flag), Task 6 (grades and the limitation), Task 8 (`on_type`), Task 9 (curation told to feature the twist), Task 10 (the reopen told not to cut it), Task 11 (a dropped twist noted), Task 2 (new seed, past panel never drawn), Task 15 (the optional Kozilek/Chatterfang check).
  - I → Task 7.
  - J → Task 7b (the gate, the penalty, `add_scores`), Task 7c (revise), Task 10 (reopen candidates).
  - K → Task 8 (cohesion), Task 9 (density descriptive, stated purposes), Task 12 (labels).
  - The order of work and its gates → Tasks 4, 14, 15, 16.
  - Acceptance → Task 16.
  - The spec's own test list → the tests in Tasks 1, 2, 5, 6, 7, 7b, 7c, 8, 9, 10, 11 and 12.
  - Its failure modes are handled in these places:
    - caps: Task 5;
    - invented names: Tasks 5 and 8;
    - labelled quotes: Task 8;
    - trigger rate reported: Task 15;
    - conflicts: Tasks 10 and 11;
    - judge spread: Tasks 2 and 14;
    - the frozen panel: Task 2;
    - gate misses counted: Task 7b;
    - E judged by the judge and the user: Tasks 2 and 14.
- **Back-compat surface:**
  - `directions.py` (Task 5);
  - `deck_entry` keeping D and the chip naming it (Task 7);
  - `defensible` returning None for D-only entries (Task 7b);
  - the `renderDesignPanel` guards (Task 12);
  - the API test and the node render check for old builds (Task 12).
- **Deliberate non-changes:** `fill_deck`, Precon's build path, `builder.WEIGHTS`, `flavor_eval.py`. `revise.py` changes only per spec J, and Precon-mode revisions stay ungated.
- **Not covered by a test:** the post-reopen combo revert removing a curation add from `applied` (Task 11). `run_fake_design` mocks `find_combos` to `[]`, so a regression test would need a second patch layer. The code mirrors the existing curation revert, and the reviewer in Task 13 should read it.
