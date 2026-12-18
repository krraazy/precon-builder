# Design mode: a hybrid design philosophy, graded concepts, packages, closing paths and one protected reopen

Status: revision 3, approved 2026-10-14. Built per docs/superpowers/plans/2026-10-14-concepts-packages.md.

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

## 0. Governing principle: the hybrid design philosophy

This is the user's design input, condensed by the audit session and quoted as given. Everything else in this spec serves it.

> "Hybrid Design Philosophy: design every deck as an intentional hybrid of thematic expression, mechanical synergy and
> enjoyable gameplay. Evaluate each card independently for (1) mechanical contribution: engine, connected package,
> essential role, credible win; (2) thematic contribution: commander, setting, story, imagery, fantasy; (3) experiential
> contribution: decisions, memorable interactions, flexibility, satisfying play. Don't require every card to score high
> in all three. A thematic card can earn its place by expressing identity; a mechanically exceptional card despite weak
> theme; a card with a powerful interaction with other selected cards even when its link to the commander isn't obvious.
> But every inclusion needs a defensible purpose. Don't use efficiency as an excuse for generic staples, or thematic
> resemblance as an excuse for weak or disconnected cards. Prefer multi-dimension cards, especially mechanics that also
> express the fantasy, and keep room for exceptional single-dimension cards. Judge the whole deck, not the percentage of
> themed cards: flavor cohesion beats flavor density, and no hard rule like '60% must connect' (descriptive metric only).
> EDHREC is evidence, not authority. The objective is the best complete Commander experience, not max flavor or max
> efficiency. A player should see why each card is there, then discover in play that the relationships make the whole
> better than the parts."

How each part serves it:

| Part | Serves |
|---|---|
| Direction grading (B), twist package (H) | an intentional concept that holds up in the card pool and isn't the predictable pile |
| Scoring M/T/E/R and purpose (I) | each card judged on mechanical, thematic and experiential contribution separately |
| The defensible-purpose gate (J) | every inclusion needs a defensible purpose; no generic filler, no weak look-alikes |
| Relationships and packages (C) as the cohesion measure (K) | flavor cohesion over density; the whole better than the parts |
| Closing paths (D) | a credible way to win |
| The protected reopen (E) | function and identity together, conflicts reported instead of quietly traded |
| Judge v2 (F) | the complete experience judged on the whole deck, density not the goal |

## Scope

| Item | Status | What this spec does |
|---|---|---|
| Direction grading | New | Call 1 writes jobs and a win path for A, B and C. Code grades each against the card pool and picks. |
| Creative brief | New | Call 1 records, per direction, the experience promise, metaphor, distinction from a generic deck, and the essentials that must survive. |
| Relationships | New | Cheap name-only links while scoring. Typed relationships with card-text quotes only for the final deck's packages. |
| Closing paths | New | A win path per direction in call 1. A primary and backup path, dependencies and vulnerabilities in curation. Code checks membership and coverage only. |
| One protected reopen | New | Code triggers. At most one repair call. The direction stays fixed, and the essentials and functional floors are protected. |
| Judge v2 | New (evaluation tooling) | Five creative dimensions plus the unchanged function benchmark, and a compare mode for any two decklists. |
| Twist package (H) | New (rev 3) | Each direction includes a package of cards outside the commander's type and keyword; it's held to the package checks. `on_type` is a diagnostic only. |
| Scoring M/T/E/R and purpose (I) | New (rev 3) | E replaces D; every scored card names its purpose. |
| Defensible-purpose gate (J) | New (rev 3) | Theme slots need a defensible purpose, enforced in assembly and on every scored add. |
| Cohesion over density (K) | New (rev 3) | Relationships and packages are the cohesion measure; density is descriptive only; notes and signature picks state a purpose. |
| Role-slot loosening | **Kept** (634180e) | The rule stays. A bug fix: `performs()` rejects real staples such as Farseek, Chaos Warp and Windfall (section G). |

## Decisions

| Decision | Choice | Why |
|---|---|---|
| 634180e | Kept and not reverted. It's part of the baseline. | User decision, 2026-10-14. |
| Baseline | The current code (last code commit today: `a1b562f`) plus two step-1 commits: judge v2 and the `performs()` fix (G). Record the sha after those, and check that `git diff <sha> -- pcb web` is empty when the baseline runs. | Measuring a known bug would mix its fix into the after-run's result. Judge v2 has to exist before the baseline so both runs use the same rubric. |
| Functional benchmark | Unchanged: the mean function score is no more than 0.5 below Precon Level 2's, and the regression suite passes. | User decision. These are safeguards, not proof of quality. |
| Creative acceptance | The judge's five creative dimensions (section F: identity, expression, experience, cohesion, distinctiveness). Proxies, density included, are diagnostics only. | Helper instruction C. The proxies are the share outside EDHREC's top 60, world-of-origin and keyword hits; the audit showed they mislead (C4, I1). |
| Where the concept is reconsidered | Before scoring, in code, with no extra Claude call. | Switching direction later means new discovery and scoring, which is a second build. |
| What the reopen may change | Cards (≤ 8, from already scored candidates), optional packages, and optional job targets. Never the direction, an essential, a win-path job, a role floor or bracket rules. | User decisions 3 and B. |
| Relationship evidence | Three labels: *quoted* (code found both quotes word for word in the cards' rules text), *inferred* (Claude's claim), *thematic*. A quote is evidence, not a rules proof. | Code can't verify an interaction in general (audit I1). |
| Numbers | Starting hypotheses: named constants, printed in the report, tuned only on dev commanders. | Tuning on the held-out panel would leak it (audit C2). |

## Untouched

Precon mode: `pcb/builder.py` (including `fill_deck`), `pcb/creative.py`, `pcb/designer.py` (`why_not` is only
called), `WEIGHTS`, `scripts/backtest.py` and `tests/test_regression.py`.

Also unchanged: the role-slot rule from 634180e. `pcb/revise.py` changes in rev 3 only to self-score its adds and gate them in Design mode (section J); Precon-mode revisions validate as before. `app.py` changes only Design-only fields: the score chip data in `deck_entry`, the score keys `_swap` copies, and the self-scored count in the revise result (sections I and J). The `performs()` regex fix in section G does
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
             3 Scoring     Claude: M/T/E/R + purpose (NEW, I) + jobs + links (NEW: ≤ 3 names, labelled inferred)
             4 Assembly    skeleton, 634180e role rule, job balancing; gate-failing cards last (NEW, J)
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
    3. `experience`: the play experience: meaningful decisions, memorable signature interactions, flexibility, satisfying games. Rev 3 folds rev 2's `signature` (strength and memorability of signature choices and interactions) into this dimension, so section 0's experiential contribution is judged.
    4. `cohesion`: whole-deck thematic cohesion.
    5. `distinctiveness`: meaningful distinctiveness, including atmosphere where relevant.
  - The rubric says the whole deck is judged, and that the share of on-theme cards isn't the goal.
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

### H. Predictability: the twist package (added 2026-10-14 from the first held-out run)

**Evidence.** `docs/evals/judge-20261014-115431.json` is the first held-out run: judge v1, 3 samples, on code from before this spec.
- The creative bar was 5/8 (6 needed) and the function gap −0.33, which passes.
- Design led or tied on flavor for all 8 commanders.
- It lost on surprise for Kozilek (2.7 vs 4.0) and Chatterfang (3.0 vs 4.0), and on coherence for Miirym (3.3 vs 4.0).

The reading (from the audit session): lists that are strongly on theme read as predictable, for example Eldrazi for Kozilek and Squirrels for Chatterfang.

**Changes:**
- **Call 1, `distinction`:** it must name the predictable deck for this commander (its own creature-type or keyword pile, or EDHREC's average) and say what this direction does instead.
- **Call 1, packages:** each package gains `twist: bool`. A twist package expresses the commander (its rules text, art or story) through cards that neither share its creature types nor repeat its main keyword. Every direction includes at least one twist package with at least one job.
- **Grading:** grades report `twist` per direction: a twist package that has a job. The choice rule is unchanged: the first feasible direction in Claude's ranking. If the chosen direction has no twist package, that becomes a limitation ("expect a predictable list").
- **The checks:** a twist package is held to the same live and weak checks as any other, so a missing twist triggers the reopen. If Claude also marks it essential, the reopen can't drop it.
- **Curation:** it is told to put the twist package's strongest cards among the signature picks and in relationships. The reopen is told not to fix a check by cutting the twist.
- **A diagnostic only:** per package and across the theme slots, `on_type` counts the deck cards that share a creature type with the commander. It is reported in the UI and the write-ups and is never a trigger or an acceptance input.
- **Measurement:**
  - Judge v2 uses a new panel seed. The 8 commanders from the first run are named in `docs/evals/`, so they're never drawn again, and a test pins that.
  - Task 15 offers a targeted check on Kozilek and Chatterfang, where surprise lost. Those two have now been looked at during development, so the result isn't independent evidence.

### I. Scoring: E replaces D, and each card names its purpose (rev 3)

- **Why:** the audit found D (distinctiveness) mostly tracks obscurity. The median EDHREC rank by D is 34, 1,337, 2,710, 3,363, 4,540 and 5,302 for D = 0–5.
- **The new scale:** the scorer rates E, experiential contribution (0–5): decisions, memorable interactions, flexibility, satisfying play. E's rubric carries D's old rule: never reward obscurity or unfamiliarity by itself.
- **The new total:** 8 × (0.35M + 0.30T + 0.20E + 0.15R).
- **Purpose:** the scorer also names each card's primary purpose: mechanical, thematic, experiential or role.
- **Where the change reaches:** `curate` (weights, schema, `DESIGN_KEYS`, prompt headers), `app.deck_entry` and `app._swap` (D is Design-only data), and the web score chip. Old saved builds keep D and still render.

### J. The defensible-purpose gate (rev 3)

The rule, in code, for theme slots (slot `synergy`): a scored card has a defensible purpose when all of these hold:
- `M >= 2`;
- `max(M, T, E) >= 4`, or at least two of M/T/E are 3 or more;
- generic filler (`T <= 1` and `E <= 2`) needs `M = 5`, an exceptional card.

The thresholds are hypotheses, like every other number here.

Where the gate applies:
- **Assembly:** `fill_deck` is shared with Precon mode and has no score floor, so the gate isn't a hard filter there. Gate-failing scored cards get a score penalty in `design_pool`. They fill a theme slot only when too few cards pass, and are then marked `purpose_ok: false` and counted in a limitation.
- **Balancing and refills:** job balancing and `upgrade_roles`' theme refill skip gate-failing cards.
- **Adds:** the gate sits in `curate.role_floor` for synergy slots, so it covers curation adds, reopen adds and comment-revision adds. `revise.py` turns it on only for Design builds (see Mode below). Precon pools carry no M/T/E, so Precon mode is unaffected.
- **One helper for both curation and revise:** `curate.add_scores(card, by_pool, claimed)` picks the scores an add is judged by.
  - If the pool has the scorer's scores for that card, they win and Claude's claim is ignored. That's anti-gaming: a pass can't re-rate a card the scorer already rated.
  - Otherwise Claude's claim is used, clamped, and the deck entry is marked `self_scored`.
  - Pool entries scored before rev 3 have no E, so they aren't gated.
- **Curation and comment revisions self-score their adds.** Their change items carry M, T, E, R and a purpose, all required. Comment revisions reuse the scoring call's rubric text (`curate.SCORE_RUBRIC`, not a fork).
- **Mode:** the gate applies to Design-mode builds only. Precon-mode revisions carry the scores but aren't gated, so Precon validation is unchanged.
- **Reporting:** the revise result and the UI count self-scored adds, and the score chip says "self-scored".
- **Cache:** this changes `revise.py`'s prompt and schema, so earlier revise answers miss the cache and re-run once.
- **Role slots** keep audit P1's `performs` and `role_floor` rules. The purpose gate isn't applied to them.
- **Pets** are the player's choice and are never gated.

### K. Cohesion over density, and stated purposes (rev 3)

- **Cohesion:** relationships, packages and connectivity (C) are the cohesion measure. The report and the UI call them that.
- **Density:** flavor coverage stays a descriptive number. `grounding.audit` no longer counts coverage under 60% as a failure reason, and the UI says "density, descriptive". No density threshold is a trigger, an acceptance input or a goal.
- **Stated purposes:** curation's notes and signature picks state each card's purpose (mechanical, thematic, experiential or role). "Mechanical only" is the honest concept link for any off-theme card, not just staples; flavor is never invented.

## Order of work and review gates

| Step | What | Model calls (Claude plan) | Gate |
|---|---|---|---|
| 0 | Approve this spec. Its cost and failure-mode sections are the record asked for before any live run. | 0 | **Your approval of this spec** |
| 1 | Judge v2 (F) and the `performs()` fix (G), each its own commit. Offline tests. Then record the baseline sha. | 0 | the gate suite passes |
| 2 | Baselines: held-out judge v2 on the baseline Design code; a current Design build of Ygra, saved; EDHREC's bracket-2 average deck for Ygra (`edhrec.average_deck`), labelled unvalidated | ~56–64 (judge) + ≤ 3 (Ygra, maybe cached) + 0 | **ask before running** |
| 3 | Build A–E in sub-steps, each committed and tested: (3a) call 1 + grading; (3b) relationships and closing paths, report only; (3c) reopen | 0 (fake clients) | the gate suite passes |
| 4 | Ygra slice: a revised build; three blind pairs (revised vs current, revised vs EDHREC, current vs EDHREC) | 3–4 + 9 | **ask before running**, then **stop for review** |
| 5 | Krenko, Mob Boss (narrow engine) and Kenrith, the Returned King (several archetypes): current vs revised | ~2 × (3 + 4 + 3) = 20 | **ask before running** |
| 6 | Held-out judge v2 after, same panel and samples, frozen code | ~56–64 | **ask before running** |

The total is about 140–150 Opus calls on your plan across all steps, most of it the two held-out judge runs. On the API it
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

> **Superseded 2026-10-15.** The AI judge is retired and the user is the only judge of deck quality. Items 1
> (judge function gap) and 2 (judge creative wins) no longer apply; the gate suite and the user's own testing remain.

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
- **scoring and purpose (rev 3):**
  - the total uses the new weights;
  - E and purpose are stored on scored entries;
  - old D-only entries still reach the UI payload.
- **gate (rev 3):**
  - the rule's edge cases (M 2/T 4, M 4/T 1/E 2, M 5/T 1/E 1, M 3/T 3/E 0, M 3/T 2/E 2);
  - gate-failing cards fill theme slots only after passing ones run out, and are then marked and counted;
  - `role_floor` refuses a gate-failing scored add to a synergy slot;
  - Precon-mode revisions are unaffected.
- **twist (rev 3):**
  - normalize keeps `twist`;
  - grades report it, and a chosen direction without one gets a limitation;
  - `on_type` counts shared creature types, faces and Kindred included.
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
| The purpose gate rejects most candidates for a commander | theme slots fill with marked gate-failing cards | penalty fallback; counted and shown; thresholds tuned on dev commanders only |
| E is the same model's judgment of play experience | E is inflated or flat | it's one input among four; the judge's experience dimension and your ratings check it |
| Another session edits Design code (`pcb/`, `web/`) before or during step 2 | a moving baseline | `git diff <baseline sha> -- pcb web` must be empty before each baseline run; if it isn't, stop and re-record the baseline |
