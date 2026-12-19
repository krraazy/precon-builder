# Dev commanders: Krenko, Kenrith, Kozilek and Chatterfang, current vs revised Design mode (2026-10-14)

Spec step 5 plus H's optional surprise check. Current = baseline code `64c305b`; revised = `b89c9c7`. All four were seen
during development, so this is not independent evidence. Judge: compare mode, the same model family as the designer, 4
samples with each deck shown first twice. Spread = population stdev of the per-sample difference. A difference inside
the spread is reported as no measurable change.

The Kozilek revised deck was first built on code with the duplicate-card bug (two Solemn Simulacrum). It was rebuilt on
`b89c9c7` before judging. No current deck here has a duplicate.

## Judge results

| Commander | Creative win | Function rev − cur | identity | expression | experience | cohesion | distinctiveness |
|---|---|---|---|---|---|---|---|
| Krenko, Mob Boss | **revised** | +0.25 (0.43): no measurable change | 4.25 vs 4.00 | 4.25 vs 3.75 | 4.00 vs 3.75 | 4.00 vs 3.25 | 3.75 vs 3.00 |
| Kenrith, the Returned King | neither | −0.50 (0.50): borderline | 3.75 vs 4.00 | 3.50 vs 4.00 | 3.75 vs 3.50 | 3.50 vs 3.25 | 3.75 vs 3.50 |
| Kozilek, Butcher of Truth | neither | **−0.75** (0.43) | 3.50 vs 3.25 | 3.50 vs 3.50 | **3.75 vs 3.00** | **3.00 vs 4.00** | **3.75 vs 2.50** |
| Chatterfang, Squirrel General | neither | −0.25 (0.43): no measurable change | **3.75 vs 5.00** | **3.75 vs 4.75** | 4.00 vs 4.00 | 3.75 vs 4.50 | **4.00 vs 3.00** |

Kenrith's per-dimension spreads are wide (0.83–1.30), so its creative differences are all within the noise.

### Reading

- **Krenko:** revised is ahead on every creative dimension, and function is unchanged within the noise.
- **Kenrith:** no measurable change.
- **The surprise targets:** for Kozilek and Chatterfang, where the first held-out run lost on surprise, revised is
  clearly more distinctive (+1.25 and +1.00) and Kozilek plays better (experience +0.75). They pay for it:
  - Kozilek loses cohesion (−1.00) and some function (−0.75).
  - Chatterfang loses identity (−1.25) and expression (−1.00).
- **The trade:** the twist package moves the deck away from the predictable pile, as intended (spec H), but in these
  two cases at a real cost to how recognisably it reads as *that* commander. The `on_type` diagnostic barely moved:
  Kozilek 29 → 28 cards sharing his creature types, Chatterfang 19 → 17.

## Build facts

| | Krenko | Kenrith | Kozilek | Chatterfang |
|---|---|---|---|---|
| Cards changed (in/out) | 17 / 17 | 26 / 26 | 17 / 17 | 20 / 20 |
| Concept (current → revised) | Krenko's Racket → The Family Business | The Five Courts of Eldraine → The Returned King's Court | Truth Unmade: Kozilek's Brood → Inevitable Tide | Canopy Warband → Supply Train of the Squirrel General |
| Direction chosen | C | C | C | C |
| All directions feasible | yes | yes | yes | yes |
| Twist package | The take (Treasure) | The Five Courts; Decree Discounts | Truth as a weapon (draw-punishers) | Stockpile and feast |
| Relationships (quoted / inferred / thematic) | 27 (25 / 2 / 0) | 16 (12 / 3 / 1) | 19 (13 / 5 / 1) | 22 (10 / 12 / 0) |
| Isolated theme cards | 1 / 25 | 2 / 22 | 4 / 24 | 2 / 24 |
| Essentials | 4 kept (one tone, not code-checked) | 3 kept | 4 (one "changed" by curation, still expressed) | 3 kept |
| Reopen | fired: 3 weak packages, 11/25 isolated | none | none (fired on the first, duplicated build) | fired: primary path named Viscera Seer, which curation had cut |
| Reopen result | no swaps; the repair's relationships fixed every check | — | — | path rewritten from in-deck cards; fixed |
| Purpose gate misses / self-scored adds | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Roles (ramp/removal/wipe/draw/protection) | same as current | same as current | same as current | same as current |
| Flavor density (descriptive) | 62% → 67% | 62% → 56% | 70% → 75% | 62% → 75% |

## Rates the spec asked for (dev builds)

- **Reopen trigger rate:** 2 of 5 final builds (Krenko, Chatterfang), 4 of 7 counting the two builds redone after the
  duplicate fix. That is not "most builds", so no tuning is proposed.
- **Chosen direction other than C:** 0 of 5. Claude ranked C first every time and C was always feasible, so grading
  never changed a choice. This is the "Claude always ranks C first" failure mode from the spec. Grading only matters when
  C is thin, which didn't happen on these five.

## What code verified vs what is claimed

- **Verified:**
  - 100 cards and singleton for every revised deck;
  - every closing-path card in the deck and win-path jobs at target;
  - quoted relationships found word for word;
  - essentials' membership.
- **Claimed, untested:** that the paths win and the relationships play out.
- The judge is a same-model check against regressions. Neither it nor the tests are evidence of gameplay enjoyment.

## Opus calls used

- **Revised builds:**
  - Krenko 4, including a reopen;
  - Kenrith 3;
  - Kozilek 4 on its first build, a reopen included (the rebuild was all cached);
  - Chatterfang 4.
- **Current builds:** Krenko 2, Kenrith 2, Kozilek 1 (curation only; identity and scoring were cached) and
  Chatterfang 0 (all cached).
- **Judge pairs:** 4 × 4 = 16.

Total: 36.
