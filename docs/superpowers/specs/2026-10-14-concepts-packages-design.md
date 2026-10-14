# Design mode: graded concepts, packages, closing paths and one protected reopen

Status: revision 2, written 2026-10-14 for review. Nothing is built yet.

Sources:
- an outside instruction ("Concept-First, Package-Driven Precon Designer"), trimmed in conversation;
- two follow-up instructions from the user's helper ("revised plan", "Creative Quality Preservation and Regression
  Gate");
- the same-day audit (`docs/audits/2026-10-14-design-audit.md`) and the commits that followed it.

## Goal

The smallest end-to-end change that shows whether package relationships and a whole-deck audit improve the actual
design, while keeping today's functional guarantees. Design mode should:
1. pick the strongest *feasible* reading of the commander before the expensive calls;
2. record what must survive about that reading;
3. build from packages of cards that feed each other, with a credible way to win;
4. check its finished deck once, and repair it without quietly giving up the concept.

Precon mode doesn't change.

## Scope

| Item | Status | What this spec does |
|---|---|---|
| Direction grading | New | Call 1 writes jobs and a win path for A, B and C. Code grades each against the card pool and picks. |
| Creative brief | New | Call 1 records, per direction, the experience promise, metaphor, distinction from a generic deck, and the essentials that must survive. |
| Relationships | New | Cheap name-only links while scoring. Typed relationships with card-text quotes only for the final deck's packages. |
| Closing paths | New | A win path per direction in call 1. A primary and backup path, dependencies and vulnerabilities in curation. Code checks membership and coverage only. |
| One protected reopen | New | Code triggers. At most one repair call. The direction stays fixed, and the essentials and functional floors are protected. |
| Judge v2 | New (evaluation tooling) | Five creative dimensions plus the unchanged function benchmark, and a compare mode for any two decklists. |
| Role-slot loosening | **Kept** (634180e) | The rule stays. A bug fix: `performs()` rejects real staples such as Farseek, Chaos Warp and Windfall (section G). |

## Decisions

| Decision | Choice | Why |
|---|---|---|
| 634180e | Kept and not reverted. It's part of the baseline. | User decision, 2026-10-14. |
| Baseline | The current code (last code commit today: `a1b562f`) plus two step-1 commits: judge v2 and the `performs()` fix (G). Record the sha after those, and check that `git diff <sha> -- pcb web` is empty when the baseline runs. | Measuring a known bug would mix its fix into the after-run's result. Judge v2 has to exist before the baseline so both runs use the same rubric. |
| Functional benchmark | Unchanged: the mean function score is no more than 0.5 below Precon Level 2's, and the regression suite passes. | User decision. These are safeguards, not proof of quality. |
| Creative acceptance | The judge's five creative dimensions (section C). Proxies are diagnostics only. | Helper instruction C. The proxies are the share outside EDHREC's top 60, world-of-origin and keyword hits; the audit showed they mislead (C4, I1). |
| Where the concept is reconsidered | Before scoring, in code, with no extra Claude call. | Switching direction later means new discovery and scoring, which is a second build. |
| What the reopen may change | Cards (≤ 8, from already scored candidates), optional packages, and optional job targets. Never the direction, an essential, a win-path job, a role floor or bracket rules. | User decisions 3 and B. |
| Relationship evidence | Three labels: *quoted* (code found both quotes word for word in the cards' rules text), *inferred* (Claude's claim), *thematic*. A quote is evidence, not a rules proof. | Code can't verify an interaction in general (audit I1). |
| Numbers | Starting hypotheses: named constants, printed in the report, tuned only on dev commanders. | Tuning on the held-out panel would leak it (audit C2). |

## Untouched

Precon mode: `pcb/builder.py` (including `fill_deck`), `pcb/creative.py`, `pcb/designer.py` (`why_not` is only
called), `WEIGHTS`, `scripts/backtest.py` and `tests/test_regression.py`.

Also unchanged: `pcb/revise.py` and the role-slot rule from 634180e. The `performs()` regex fix in section G does
reach Precon-mode comment revisions; it is listed there. Any other change to any of these needs its own approved
experiment.

## Architecture

```
commander ─► 1 Identity    Claude: brief; A/B/C each with creative brief, packages, jobs, win path; ranking;
                           concept words; queries per job
             1b Grading    code (NEW): one pool pass → per direction feasible / fill / thin jobs / win-path depth
                           → first feasible in Claude's ranking, else the top one lightened (non-essential jobs only)
                           → creative_brief frozen for the rest of the build
             2 Discovery   unchanged, chosen direction's queries
             3 Scoring     Claude: M/T/R/D + jobs + links (NEW: ≤ 3 names, labelled inferred)
             4 Assembly    unchanged (skeleton, 634180e role rule, job balancing)
             5 Curation    Claude: as now + package view in, and out: typed relationships with quotes,
                           closing paths, five-dimension self-check, essentials status
                           code: verify quotes and memberships, connectivity, closing-path coverage
             6 Reopen      code triggers (NEW) → ≤ 1 repair call → validated → essentials and conflicts reported
```

### A. Creative brief (call 1, `identity.py`)

Each direction gains these fields:
- `promise`: the experience promise, in one sentence.
- `metaphor`: the central gameplay metaphor.
- `distinction`: how it differs from the deck EDHREC's averages would build for this commander.
- `essentials`: 2–4 entries `{id, what, kind: package|interaction|tone, package: <package id or "">}`. These are the
  elements that must survive the build.
- `interactions`: 2–4 intended signature interactions, each described by its mechanism. Example card names are
  optional; code checks they exist and drops the ones that don't, with a limitation.

Packages become `{id, name, loop, essential: bool}`.

Visual and tonal identity stays where it is (`brief.tone`, labelled claims).

After grading, the chosen direction's creative brief is frozen into `design_mode.creative_brief`. It's the reference
for the reopen and the final report.

### B. Direction grading (`identity.py`, `grounding.py`)

- `jobs[]` gain these fields:
  - `directions`: a non-empty subset of A/B/C.
  - `package`: a package id.
  - `part`: one of `enabler`, `payoff`, `win`, `support`.
  - `essential`: true when the job's package is essential.
- Each direction gains `win_path`:
  - `how`: one or two sentences.
  - `needs`: a list of job ids, or `"commander"` when the commander's own engine is the threat.

  There's no fixed finisher quota. A win path may rest on the engine.
- `directions.chosen` is replaced by `ranking` (all three letters) plus `why`. Code writes `chosen` afterwards as
  `"B"` or `"B-light"`. Old saved builds hold `"C"` or `"C-light"`, which stay valid.
- Caps (hypotheses): `MAX_JOBS` 8 per direction and 14 in total. `MAX_QUERIES` goes from 12 to 20.

`grounding.grade_directions` replaces `check_depth`, whose only caller is `designmode.run`:
- It makes **one** `flavor_eval.grade_direction` pass over all safe queries, which gives the depth per job.
- For each direction it computes:
  - `fill`: the mean of `min(1, depth/min)`;
  - `thin`: the jobs under their min;
  - `win_ok`: every job named in `win_path.needs` is at its min, and `"commander"` always counts;
  - `feasible`: no thin *essential* or win-path jobs, and `win_ok`.
- Choice: the first feasible direction in Claude's ranking. If none is feasible, the top-ranked one is lightened:
  - thin *non-essential* jobs drop their min to their depth;
  - thin essential or win-path jobs are reported as a **conflict** and keep their min, so they're never quietly
    lowered.
- The brief then keeps only the chosen direction's jobs and queries.
- `check_depth`'s tests are rewritten for the new function and keep the same cases.

Output: `design_mode.grades` = `{A|B|C: {summary, fill, feasible, thin, win_ok}, ranking, chosen, conflicts}`.

UI changes:
- "Directions considered" highlights the chosen letter instead of always C, and shows fill, thin jobs and win path.
- `curate._identity_lines` prints the chosen direction; today it always prints C's.

### C. Relationships (`curate.py`)

- **While scoring (call 2), lightweight:** `links`, up to 3 exact names of other candidates.
  - Code drops unknown names and self-links, caps each card at 3, and makes links symmetric.
  - Links are labelled *inferred, name-only*.
  - They're used only for connectivity signals and for listing repair candidates.
- **In curation (call 3), for the final deck's packages only:** `relationships` =
  `[{cards: [2–3 names], package, type: rules|synergy|theme, how, quotes: [{card, text}]}]`.
  - For `type: rules`, code checks each quote appears in that card's rules text. The check ignores case and
    whitespace and strips reminder text. Every quote found means *quoted*; otherwise the relationship is *inferred*.
    It's labelled, not dropped.
  - Entries naming a card outside the final deck are dropped.
- **Connectivity, computed by code:**
  - *Isolated card:* a theme-slot card with no relationship and no link partner in the deck.
  - *Weak package:* fewer than 2 relationships among its in-deck cards, or more than a third of its cards isolated
    (hypothesis).
- **Report:** `design_mode.packages` = `[{id, name, loop, essential, live, weak, jobs: [{id, part, have, min}],
  cards, relationships}]` plus `isolated`. A package is *live* when every one of its jobs is at its min.

### D. Closing paths (curation, `curate.py`)

- Curation writes `closing_paths` = `{primary, backup}`. Each holds:
  - `how`;
  - `cards` (named cards in the deck);
  - `depends_on` (what must be true, e.g. "Ygra survives a turn cycle");
  - `vulnerable_to` (e.g. "exile removal on Ygra", "graveyard hate").
- Code checks two things:
  - every named card is in the final deck;
  - the win-path jobs from call 1 are at their min.
- The report says, word for word: "Membership and coverage checked by code; whether the path actually wins is
  untested."
- `win_plan` stays.

### E. One protected reopen (new `pcb/reopen.py`)

`checks(...)` runs after curation, pets and the combo revert. The triggers are code checks plus the generator's own
self-check. No proxy metric is a trigger.

| Check | Fails when (hypothesis) |
|---|---|
| win path | a primary-path card isn't in the deck, a win-path job is under its min, or there's no backup path |
| package | a package isn't live, or is weak |
| isolated | more than 25% of theme-slot cards are isolated |
| essentials | an essential has no in-deck expression (no card in its package's jobs, or no named interaction card) |
| self-check | any of curation's five-dimension `creative_check` answers has `ok: false` |

The self-check is the generator grading itself, so it is a trigger, not an evaluation.

- **No failures:** no call.
- **Failures:** one repair call. The prompt carries:
  - the failing checks;
  - the frozen creative brief;
  - the deck;
  - for each failing job or package, the best unplayed scored candidates and their links.

  The output holds:
  - `changes` (≤ 8);
  - `package_edits` (drop or merge a non-essential package, reassign optional jobs, adjust a non-essential job's
    target);
  - updated relationships and closing paths;
  - `essentials` (each one `kept | changed | lost` with why);
  - a status per failing check: `fixed`, `not fixed` or `conflict`.

Validation, all in code:
- Card changes go through `curate.apply_changes` with a cap of 8. That covers legality, the role floor, staples, pets,
  never-cards and lands. Adds come only from already scored candidates.
- Cards in a signature relationship are protected like staples. A change may cut one only if the same response names
  a replacement relationship whose cards are all in the deck afterwards.
- A change or package edit is rejected when it would:
  - leave an essential with no in-deck expression;
  - drop or merge an essential package;
  - lower the min of an essential or win-path job;
  - move a role count.
- Rejected edits are listed with reasons.

After the repair:
- Re-run `revert_combos`, `keep_signature`, `report`, the relationship and closing-path checks, then `checks`.
- **There's never a second reopen.** Checks still failing stay listed. Any that the repair marked `conflict`, or that
  couldn't pass without breaking an essential, are shown as **Conflicts** at the top of the report. Neither standard is
  quietly weakened.
- The report gets `reopen = {triggers, applied, rejected, package_edits, essentials, still_failing, conflicts}`.
- A `ClaudeError` keeps the curated deck and adds a limitation. `STAGES` gains `"reopen"`, which shows only when a
  check fails.

### F. Judge v2 (`scripts/judge.py`): evaluation tooling, changed before the baseline

- **Rubric:**
  - `function` stays, with the same anchor text, so the functional benchmark is unchanged.
  - `synergy` stays as a reported dimension.
  - The creative dimensions become these five, in place of flavor, surprise and coherence:
    1. `identity`: commander-specific identity and concept clarity.
    2. `expression`: mechanical expression of the intended fantasy.
    3. `signature`: strength and memorability of signature choices and interactions.
    4. `cohesion`: whole-deck thematic cohesion.
    5. `distinctiveness`: meaningful distinctiveness, including atmosphere where relevant.
  - The judge sees the commander's art (one image, the same for both decks) and the decklists. Nothing else.
- **Creative win:** Design's mean over the five dimensions is higher, and no dimension is worse by more than 0.5.
  Ties aren't wins. This is today's rule, applied to the new dimensions.
- **Compare mode:** `--compare <deck A file> <deck B file> --commander "<name>"` judges any two saved decklists
  blind, 3 samples, both orders. That covers current vs revised and either vs EDHREC's average.
- Cache keys change with the rubric. `tests/test_judge.py` gains tests for the five-dimension verdict and for compare
  mode. The judge changes before the baseline run, so before and after are scored on the same rubric. No Design code
  changes in that step.

### G. `performs()` false negatives: a bug in 634180e (`curate.ROLE_RX`, `tests/test_curate.py`)

I checked this on 2026-10-14. Among cards with an EDHREC rank under 3000, `performs()` rejects 270 that are tagged ramp,
195 tagged draw, 103 tagged removal and 11 tagged protection. Many of those rejections are right (Path to Exile isn't
ramp). Some are real staples the regexes miss:

| Card | Role | Today | Why the regex misses it |
|---|---|---|---|
| Farseek, Nature's Lore, Three Visits | ramp | rejected | searches for "a Forest card" or a land-type list, not "basic land" |
| Windfall | draw | rejected | "draws cards equal to" |
| Sylvan Library | draw | rejected | "draw two additional cards" |
| Chaos Warp | removal | rejected | "shuffles it into their library" |
| Darksteel Mutation | removal | rejected | an Aura that removes abilities |
| Akroma's Will, Eldrazi Monument | protection | rejected | the keyword sits inside a list ("gain flying, vigilance, and …", "have flying and indestructible") |

**The effect today:**
- In Design mode, `upgrade_roles` treats a Precon pick like Farseek as "doesn't do its job" and replaces it.
- Curation can't add Chaos Warp to a removal slot.
- `revise.py` calls `role_floor` in **both** modes, so a comment revision in Precon mode can't swap these cards into role
  slots either.

**The fix:** in step 1, its own commit, before the baseline.
- Widen `ROLE_RX` for the cases above.
- Add all of them as positive tests.
- Keep these as deliberate negatives:
  - Smothering Tithe and Deadly Dispute: Treasure only appears in reminder text, the rule 634180e set on purpose;
  - Path to Exile and Mana Drain as ramp;
  - Giant Growth as removal;
  - Eternal Witness as draw.
- Re-run the sweep and record the before and after counts.

Not fixed here: Lightning Greaves fails because the card DB's tagger roles don't include protection for it. That's a
data gap, not the regex.

This widening only makes the check accept real role cards. Precon mode's own build path doesn't call `performs()`;
only its comment revisions do, through `role_floor`.

## Order of work and review gates

| Step | What | Model calls (Claude plan) | Gate |
|---|---|---|---|
| 0 | Approve this spec. Its cost and failure-mode sections are the record asked for before any live run. | 0 | **Your approval of this spec** |
| 1 | Judge v2 (F) and the `performs()` fix (G), each its own commit. Offline tests. Then record the baseline sha. | 0 | the gate suite passes |
| 2 | Baselines: held-out judge v2 on the baseline Design code; a current Design build of Ygra, saved; EDHREC's bracket-2 average deck for Ygra (`edhrec.average_deck`), labelled unvalidated | ~56–64 (judge) + ≤ 3 (Ygra, maybe cached) + 0 | **ask before running** |
| 3 | Build A–E in sub-steps, each committed and tested: (3a) call 1 + grading; (3b) relationships and closing paths, report only; (3c) reopen | 0 (fake clients) | the gate suite passes |
| 4 | Ygra slice: a revised build; three blind pairs (revised vs current, revised vs EDHREC, current vs EDHREC) | 3–4 + 9 | **ask before running**, then **stop for review** |
| 5 | Krenko, Mob Boss (narrow engine) and Kenrith, the Returned King (several archetypes): current vs revised | ~2 × (3 + 4 + 3) = 20 | **ask before running** |
| 6 | Held-out judge v2 after, same seed and samples, frozen code | ~60–68 | **ask before running** |

The total is about 160 Opus calls on your plan across all steps, most of it the two held-out judge runs. On the API it
would be about $15 per held-out run and about $1 per Design build. Time: a Design build takes about 8 minutes (about
10 with a reopen), and a held-out run takes about 1.5 hours.

The Ygra write-up (step 4) reports:
- the actual card changes between the three decks;
- the essentials kept, changed or lost;
- packages and their relationships, with evidence labels;
- primary and backup win paths, with dependencies and vulnerabilities;
- direction grades;
- reopen triggers and edits;
- the role and function comparison;
- the judge scores with their spread;
- test results;
- the calls used.

Ygra was used in development, so its judge result isn't independent evidence.

## Acceptance

A change is accepted only when all of these hold:
1. **Functional (unchanged):** the gate suite passes, including `test_regression.py`. The held-out judge's function gap
   is ≥ −0.5 and no more than 0.25 worse than the baseline.
2. **Creative:** creative wins on ≥ 6/8 of the held-out panel under judge v2, and no fewer than the baseline minus 1.
   In the Ygra pairs, revised doesn't lose to current on the five-dimension rule.
3. **Identity preserved:** no essential is lost without a listed conflict, in the Ygra, Krenko and Kenrith builds.
4. **Your ratings:** your Ygra rating for the revised deck is at least the current deck's.

Better connectivity or higher mechanics scores alone never count as an improvement. A difference inside the judge's
spread is written up as "no measurable change". If the baseline itself fails (1) or (2), the bar becomes "after
passes".

## Tests: two kinds, reported apart

**Metric and plumbing tests** (offline, fake Claude results; gate: `.venv/bin/python -m unittest discover -s tests -t
.`). These check that the code computes what it says it computes. They aren't evidence of creative quality.
- **identity:**
  - shared jobs are kept once;
  - unknown letters, parts and packages are dropped;
  - caps hold;
  - invented card names in `interactions` are dropped.
- **grading:**
  - the first feasible direction in the ranking wins (a ranked-second B wins when C is thin);
  - with none feasible, the top one is lightened on non-essential jobs only, and essential or win-path thinness becomes
    a conflict;
  - a win path resting on the commander counts as covered;
  - there's one pool pass.
- **relationships:**
  - links are symmetric and capped;
  - an exact quote gives *quoted*, and a paraphrase gives *inferred* without being dropped;
  - reminder text is stripped before matching;
  - isolated cards and weak packages are counted correctly on a fixture deck.
- **closing paths:**
  - a card outside the deck is flagged;
  - a win-path job under its min is flagged;
  - a missing backup is flagged.
- **reopen:**
  - each trigger fires on its own;
  - no failure means no call;
  - there are at most 8 swaps;
  - an essential package can't be dropped;
  - an essential or win-path min can't be lowered;
  - a signature-relationship card can't be cut without a replacement relationship;
  - a role count can't move;
  - an unfixable check is reported as a conflict;
  - there's never a second call;
  - a `ClaudeError` keeps the deck.
- **judge:**
  - the five-dimension creative win: ties and a single dimension worse by more than 0.5 are not wins;
  - the function gap is unchanged;
  - compare mode's blinding is deterministic per seed and flips the order across samples.
- **designmode.run** (fake client): the result has `creative_brief`, `grades`, `packages`, `closing_paths` and
  `reopen`.
- **back-compat:** a saved build without the new fields opens and renders.
- **unchanged and passing:** `test_regression.py` and the 634180e tests.

**Judge results** (live, approved runs only). Scores from a same-model judge on the rubric above. They're a check
against regressions, and neither kind of result is evidence of actual gameplay enjoyment.

## Failure modes

| Failure | Effect | Handling |
|---|---|---|
| Call 1 output cut off (it's larger now) | no deck | caps; `claude.call` reports the cutoff; retry |
| Claude always ranks C first | grading changes nothing | report how often the chosen direction isn't C across dev builds |
| Invented card names (interactions, relationships, paths) | false claims | code drops or flags them; limitations list them |
| Quotes paraphrased | relationships under-verified | labelled *inferred*, not dropped; report the quoted share |
| The reopen fires on most builds | it becomes a standard fourth call (+2 min) | report the trigger rate on dev builds before step 6; tune there |
| A check can't pass without breaking an essential | a weak deck or a lost concept | listed as a conflict, never resolved quietly |
| Judge noise ≥ the effect | false win or loss | 3 samples in both orders; spread reported; "no measurable change" |
| Same-model judge bias | inflated creative scores | your blind ratings break ties; stated in every write-up |
| EDHREC average deck breaks bracket or price rules | an unfair comparison | labelled unvalidated in the Ygra write-up |
| All Design prompts change | first builds miss the cache (8–10 min) | expected; noted |
| The audit session edits the same files (P5/P6 touch `identity.py`, `curate.py`) | merge conflicts, a moving baseline | don't run them at the same time; re-record the baseline sha if Design code moves before step 2 |
