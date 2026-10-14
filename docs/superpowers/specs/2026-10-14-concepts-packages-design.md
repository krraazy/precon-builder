# Design mode: graded concepts, packages and one reopen

Status: written 2026-10-14 for review. Nothing is built yet.
Source: a ChatGPT/Perplexity instruction ("Evolve Design Mode into a Concept-First, Package-Driven Precon Designer"),
trimmed in conversation to four items. This spec also takes into account the same-day audit
(`docs/audits/2026-10-14-design-audit.md`) and the commits that followed it.

## Goal

Design mode should pick the strongest *feasible* reading of the commander before it spends the expensive calls. It
should build the deck from packages of cards that feed each other, with a named way to win. It should also check its
own finished deck once and repair what fails. Precon mode doesn't change.

## Scope after the audit

| Item | Status | What this spec does |
|---|---|---|
| 1. Concept feasibility grading | New | Call 1 writes jobs for all three directions. Code grades each against the card pool and picks. |
| 2. Packages with closers and card-to-card links | New | Jobs belong to packages and have a part (enabler, payoff, closer). The scorer names links, and curation names signature interactions. |
| 3. One bounded reopen | New | Code checks the finished deck. If a check fails, one repair call runs (at most 8 swaps), and that's the end. |
| 4. Role-slot loosening behind `performs()` | **Already shipped** in 634180e (audit P1) | No new code. Role slots start from the Precon picks. A scored card that does the same job (its own rules text, tag AND text), is at least as strong (M) and is better themed (T) takes the slot. Curation and revise use the same per-slot rule. This is measured as part of the baseline. |

## Decisions

| Decision | Choice | Why |
|---|---|---|
| The bar | `scripts/judge.py` on the **held-out panel** (seed `held-out 2026-10-14`, 3 samples, both orders), with the rerun's thresholds: creative wins on ≥ 6/8 and a function gap no worse than −0.5. Run once on the frozen baseline and once after. | You asked for the judge rerun as the bar. Its thresholds stay, but the audit (C2) showed the rerun panel was tuned on and that its noise equals the effect. 3e8103f built a held-out panel for exactly this. The dev-panel numbers are kept as reference only. |
| Where the concept is reconsidered | Before scoring, in code, at no extra Claude cost. | Switching direction after scoring repeats calls 2 and 3 (about 5 more minutes of Opus). Grading up front gets most of the benefit for free. |
| What the reopen may change | Cards only (≤ 8 swaps from the scored pool). Never the direction or the packages. | Keeps the reopen to one extra call that can be tested. A reopen that rewrites the concept is a second build. |
| Card-to-card links | The scorer's claim, labelled as such. Code checks only that both cards exist. | Code can't verify an interaction. The audit (I1) warns against calling keyword hits "verified". |
| Numbers (caps, thresholds) | Starting hypotheses, kept as named constants and reported in the output. Tune them on dev-panel commanders only. | Tuning on the held-out panel would leak it (audit C2). |

## Untouched

Precon mode: `pcb/builder.py`, `pcb/creative.py`, `pcb/designer.py` (`why_not` is only called), `WEIGHTS`,
`fill_deck`, `tests/test_regression.py`, `scripts/backtest.py`. Also unchanged: `pcb/revise.py` and the role-slot rule
from 634180e. Extra keys on jobs are harmless to revise.

## Architecture

```
commander ─► 1 Identity    Claude: brief, directions A/B/C each with packages + jobs (part: enabler/payoff/closer),
                           a ranking, concept words, queries per job
             1b Grading    code (NEW): one pool pass → depth per job → per direction: feasible? fill?
                           → first feasible direction in Claude's ranking, else the top one lightened
             2 Discovery   unchanged, on the chosen direction's queries
             3 Scoring     Claude: M/T/R/D + jobs + links (NEW, ≤ 3 candidate names per card)
             4 Assembly    unchanged (precon skeleton, 634180e role rule, job balancing; closer jobs balance like any job)
             5 Curation    Claude: as now + a package view in the prompt + signature_interactions (NEW)
             6 Reopen      code checks (NEW) → if any fail: Claude repair call (≤ 8 swaps), validated as in curation
                           → final report: checks before and after
```

### 1. Concept feasibility grading (`identity.py`, `grounding.py`)

Changes to call 1's schema:
- `directions.A/B/C.packages` change from strings to objects `{id, name, loop}`. `loop` is one sentence on how the
  cards feed each other.
- `jobs[]` gain three fields:
  - `directions`: a non-empty subset of A/B/C. A job shared by A and C is written once.
  - `package`: a package id.
  - `part`: one of `enabler`, `payoff`, `closer`, `support`.
- Every direction needs at least one `closer` job. A closer is a card that ends the game from the board this deck makes
  (a drain, an overrun, an evasive threat that scales). It must stay within the bracket rules.
- `directions.chosen` is replaced by `directions.ranking`, all three letters in order, plus `why`. Code writes
  `chosen` afterwards, in the same string format as today: `"B"` or `"B-light"`. Old saved builds hold `"C"` or
  `"C-light"`, which stay valid.
- Caps (hypotheses): `MAX_JOBS` 8 per direction and 14 in total, `MAX_QUERIES` 12 → 20.
- The prompt drops "Choose C". It asks for an honest ranking: which reading is most distinctive while still working.

New function `grounding.grade_directions(...)`:
- It makes **one** `flavor_eval.grade_direction` pass over every safe query, which gives the depth per job. This
  reuses `check_depth`'s query filter.
- For each direction it computes:
  - `fill`: the mean of `min(1, depth/min)` over the direction's jobs.
  - `thin`: the jobs below their min.
  - `feasible`: no thin jobs, and at least one closer job at its min.
- Choice: the first feasible direction in Claude's ranking. If none is feasible, the top-ranked direction is
  lightened exactly as `check_depth` does today (each thin job's min drops to its depth) and becomes `"<X>-light"`.
- The brief then keeps only the chosen direction's jobs and their queries, so discovery, scoring and curation see one
  direction, as now.
- `grade_directions` replaces `check_depth`, whose only caller is `designmode.run`. Its tests are rewritten for the new
  function and keep the same cases (a thin job lowers its min, and the limitation text names the job).

Output: `design_mode.grades` = `{A|B|C: {summary, fill, feasible, thin: [job names], closer_depth}, chosen, ranking}`.

The UI ("Directions considered") highlights the chosen letter instead of always C, and shows fill and thin jobs per
direction. `curate._identity_lines` prints the chosen direction's summary and packages; today it always prints C's.

### 2. Packages, closers and links (`identity.py`, `curate.py`)

- **Packages in assembly:** none of the logic changes. Closer jobs are ordinary jobs, so `balance_jobs` already brings
  them up to their min. New helper `package_status(deck, brief)`: a package is *live* when every one of its jobs is at
  its min.
- **Links (call 2):** each score gains `links`, up to 3 exact names of *other candidates* this card directly works with
  (it needs that card to function, or makes it clearly better). The commander doesn't count; M already covers it.
  Code then:
  - drops unknown names and self-links;
  - caps each card at 3;
  - makes links symmetric.
  The prompt and the report call these "the scorer's claim". Expected cost: about 15–20% more output on call 2.
- **Connectivity:** `connectivity(deck)` gives each theme-slot card the number of in-deck link partners. *Isolated*
  means zero partners and no job in a live package.
- **Curation (call 3)** gets a `# Packages` section in its prompt. For each package it shows the loop, each job's have
  and min with its part, the package's cards, and the isolated cards. Its output gains `signature_interactions`: 3–6
  entries of `{cards: [2–3 names], how}` from the final deck. Code drops any entry naming a card that isn't in the
  final deck, the same way `keep_signature` does.
- **Report:** `design_mode.packages` = `[{id, name, loop, live, jobs: [{id, part, have, min}], cards}]`, plus
  `isolated` and `signature_interactions`. `win_plan` already exists and stays.

### 3. One bounded reopen (new `pcb/reopen.py`)

`checks(deck, brief, report, audit, result)` runs after curation, pets and the combo revert. It returns failing
checks in plain words:

| Check | Fails when (hypothesis) |
|---|---|
| closer | any closer job is under its min |
| package | any package isn't live |
| isolated | more than 25% of theme-slot cards are isolated |
| generic | flavor coverage is more than 15 points under target (`grounding.audit`), or `distinct_share` < 0.30 |
| self-check | any of curation's own `creative_check` answers has `ok: false` |

- **No failures:** no call, and the report says the checks passed.
- **Failures:** **one** repair call. The prompt carries:
  - the failing checks;
  - the deck, in the curation prompt's format;
  - for each failing job or package, the best unplayed candidates and their links to in-deck cards;
  - the isolated cards.
  The repair returns `changes` (≤ 8), notes for the added cards, and `{check, fixed, how}` per failing check.
- **Validation:** `curate.apply_changes` with a cap of 8. That covers legality, the role floor, staples, pets,
  never-cards and lands. After it run `revert_combos`, `keep_signature`, `report` and `audit`, then re-run `checks`.
- **Never a second reopen.** Checks still failing become limitations. The report gets
  `reopen = {triggers, applied, rejected, still_failing}`.
- **Failures of the call itself:** a `ClaudeError` keeps the curated deck and adds a limitation. The call is cached by
  prompt hash like the others.
- **UI:** `STAGES` gains `"reopen"`, and it shows in progress only when a check fails.
- **Cost:** about 2 minutes and one Opus call, only on builds that fail a check.

## Measurement

1. **Baseline (before any code):** record the current `main` sha. Run
   `.venv/bin/python scripts/judge.py --yes` (held-out panel, 3 samples; about 56 Opus calls on the plan; **ask
   first**). Also build Ygra, Eater of All in Design mode and save it to My decks.
2. **Ygra slice:** build the new flow end to end for Ygra and compare it with the baseline Ygra:
   - cards in and out;
   - each direction's grades and the one chosen;
   - packages and closers;
   - links and isolated cards;
   - reopen triggers and swaps.

   You rate both decks blind. The audit found that the missing class for Ygra is steal effects; check whether they
   appear.
3. **Two more dev commanders**, kept off the held-out panel: Krenko, Mob Boss (narrow engine) and Kenrith, the
   Returned King (several archetypes). Tune hypotheses here only.
4. **After:** freeze the code and re-run the judge with the same seed and samples.

**Pass:**
- (a) The judge verdict is PASS: creative wins ≥ 6/8 and function gap ≥ −0.5.
- (b) It's no worse than the baseline: the function gap drops by at most 0.25, and creative wins drop by at most 1.
- (c) Your Ygra rating for the new deck is at least the old one's.

If the baseline itself fails (a), the bar becomes "after passes (a)". A difference inside the judge's reported spread
is written up as "no measurable change", never as a win. The write-up keeps code-verified facts (legality, counts,
checks) apart from untested claims about how the deck plays.

## Tests (offline, fake Claude results; the gate is `.venv/bin/python -m unittest discover -s tests -t .`)

- **identity:**
  - normalize keeps shared jobs once and drops unknown direction letters, parts and packages;
  - caps hold;
  - a direction with no closer job is flagged.
- **grading:**
  - it picks the first feasible direction in the ranking (a ranked-second B wins when C is thin);
  - with none feasible, the top one is lightened and its mins lowered to depth;
  - a closer below its min makes a direction infeasible;
  - it takes one pool pass, not three.
- **links:**
  - unknown names and self-links are dropped;
  - links are symmetric and capped at 3;
  - `connectivity` and `package_status` are checked on a fixture deck.
- **curation:** `signature_interactions` naming a card outside the deck is dropped.
- **reopen:**
  - each check fires on its own;
  - no failure means no call (the fake client asserts it isn't called);
  - swaps are capped at 8 and lands, staples, pets and the role floor are rejected through `apply_changes`;
  - there's never a second call;
  - a `ClaudeError` keeps the deck.
- **designmode.run:**
  - with a fake client, the result has `grades`, `packages` and `reopen`;
  - the `"reopen"` stage appears only when triggered.
- **back-compat:** a saved build without the new fields opens and renders (`test_revisions`, `test_app_design`).
- **unchanged and passing:** `test_regression.py` and the 634180e role-rule tests.

## Risks

- **Call 1 output grows** (three directions' jobs and queries), so a cutoff is more likely. The caps keep it bounded,
  and `claude.call` already reports cutoffs.
- **Every Design prompt changes,** so every commander's first build after this ships is a full cache miss (about 8–10
  minutes).
- **Same-model bias:** Opus writes the links and Opus judges. Links are labelled as claims, and your ratings break ties.
- **Untested thresholds:** the reopen thresholds are guesses. If they fire on most builds, the reopen becomes a
  standard fourth call. Report the trigger rate across the dev commanders before the judge run.
- **Another session works in these files:** the audit's P6 (art tags in call 1, a vision pass in curation) touches
  `identity.py` and `curate.py`. Don't run it at the same time as this.
