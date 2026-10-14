# Acceptance: hybrid design, graded concepts, packages, closing paths and the reopen (2026-10-14)

Spec: `docs/superpowers/specs/2026-10-14-concepts-packages-design.md` (rev 3), section "Acceptance".

- **Before:** `docs/evals/judge-20261014-152755.json`, code `64c305b`.
- **After:** `docs/evals/judge-20261014-163731.json`, code `b89c9c7`.
- **Panel:** the same 8 held-out commanders (seed "judge-v2 2026-10-14", frozen), 3 samples, judge v2.
- **Timing:** the after-run started while the baseline was still running. The baseline check below is
  `judge.against_baseline(after, before, names)`, computed once both had finished. It reports `same_panel: true`.

## Verdict: not accepted (function bar missed); creative bar met; your ratings pending

| # | Criterion | Measured | Result |
|---|---|---|---|
| 1 | Gate passes, including `test_regression.py` | 374 tests OK at `b89c9c7` | pass |
| 1 | Held-out function gap ≥ −0.5 | **−0.67** (before: −0.42) | **fail** |
| 1 | Function gap no more than 0.25 worse than baseline | 0.25 worse, `same_panel` true | pass, at the limit |
| 2 | Creative wins ≥ 6/8 | **7/8** (before: 6/8) | pass |
| 2 | No fewer than baseline − 1 | 7 vs 6 | pass |
| 2 | In the Ygra pairs, revised doesn't lose to current | revised wins on all five dimensions, function +1.00 | pass |
| 3 | No essential lost without a listed conflict (Ygra, Krenko, Kenrith) | every essential kept and expressed (tones not code-checked), no conflicts | pass |
| 4 | Your Ygra rating: revised ≥ current | sheet at `data/judge/compare/ygra-rating-sheet.md` | pending |

The baseline itself passed (6/8, −0.42), so the full bar applies, not the "after passes" fallback.

## Per commander (Design vs Precon Level 2)

| Commander | Creative win before → after | Function gap before → after | Creative mean diff before → after |
|---|---|---|---|
| Drana, Liberator of Malakir | no → no | −1.00 → −1.33 | −0.74 → **−1.27** |
| Kediss, Emberclaw Familiar | yes → yes | +0.67 → +0.67 | +1.60 → +1.66 |
| Samwise Gamgee | yes → yes | −1.00 → −1.00 | +0.73 → +1.40 |
| Kinnan, Bonder Prodigy | yes → yes | −0.67 → −1.00 | +1.20 → +1.33 |
| Jetmir, Nexus of Revels | yes → yes | −0.67 → −0.67 | +1.47 → +1.40 |
| Zacama, Primal Calamity | yes → yes | −0.67 → −1.00 | +1.07 → +0.93 |
| The Regalia | yes → yes | −1.00 → −1.00 | +1.73 → +0.94 |
| The Walls of Ba Sing Se | **no → yes** | +1.00 → +0.00 | −0.26 → **+1.07** |

### Reading

- **Function moved 0.25.** That is about one judge step on three commanders:
  - The Design side lost 0.33 on Drana, Kinnan, Zacama and Walls.
  - The Precon decks are identical across the two runs (Precon mode is untouched and its designer call was cached), yet
    Walls' Precon deck moved from 3.00 to 3.67 on function. That is pure judge noise, and it alone shifts the average
    gap by 0.08.
  - So the change is about the size of the noise. But the baseline already sat close to the bar (−0.42), and the after
    run is below it.
- **Drana is the one clear regression.** The judge saw a deck split between aristocrats, equipment and tribal lords,
  with 24 creatures, for a commander whose trigger needs many attackers. Identity and cohesion both fell to 2. It
  "misses the vampire-army picture in the art".
- **Walls of Ba Sing Se went from a loss to a win.** The deck now commits to the commander's real payoff:
  indestructible permanents make wipes one-sided.
- **Creative is clearly better:** one more win, and Samwise's lead nearly doubled. The Regalia's lead shrank but is
  still a win.

## Where the function gap likely comes from (hypothesis, from the judge's notes and the dev builds)

- **Lower creature counts:** Ygra 38 → 30, Drana 24 against the Precon's 36.
- **Theme engines displacing redundancy.** The role-slot counts themselves are unchanged in every build: the role rule
  from 634180e and the `performs()` fix hold.
- **The plan's held-back lever** (memory, 2026-10-13) was a creature cap. This points the other way: a creature
  *floor* for attack-trigger commanders.
- **Not to be tuned on this panel.** That would leak the panel (spec, Decisions: "Numbers"). Any fix gets tuned on dev
  commanders and then re-checked on a fresh held-out seed.

## Also found and fixed during the slice (not in the spec)

- **A duplicate-card bug in Design decks (`b89c9c7`):** a combo revert could restore a card that `upgrade_roles` had
  moved into a role slot.
  - It showed up in your Brudiclad build, two Ygra builds and a Kozilek build.
  - None of the 16 judged held-out decks in either run had a duplicate.
- **Delete, Start over and "open another revision" did nothing in the Claude app's browser pane (`c89a9b1`):** the
  native `confirm()` returns false there. They now use an in-page confirm box.

## What's verified vs claimed

- **Verified by code:**
  - the gate;
  - singleton and bracket legality;
  - closing-path membership;
  - quoted relationships;
  - essentials' membership;
  - the purpose gate.
- **Judge results:** a same-model check against regressions, with the noise shown above.
- **Not evidence:** neither the tests nor the judge show that the decks are fun to play. Your ratings are the remaining
  input.

## Opus calls for the whole effort (approximate)

| Item | Calls |
|---|---|
| Baseline held-out run | ~56 |
| After held-out run | ~60 |
| Ygra slice | 26 |
| Dev commanders | 36 |
| UI test build | 0 (cached) |
| **Total** | **~180** |

That's a little over the spec's estimate of 140–150, because of the duplicate-fix rebuilds and the Kozilek and
Chatterfang check.
