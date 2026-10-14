# Ygra slice: current vs revised Design mode vs EDHREC's average (2026-10-14)

Spec: `docs/superpowers/specs/2026-10-14-concepts-packages-design.md` (rev 3), step 4. Ygra was used during
development, so none of this is independent evidence. The held-out judge (`2026-10-14-acceptance.md`) is the real test.

## Code and builds

| Deck | Code | File |
|---|---|---|
| Current Design | `64c305b` (baseline: judge v2, the `performs()` fix, comparison inputs) | `data/judge/compare/ygra-baseline.{txt,design.json}` |
| Revised Design | `b89c9c7` (this branch, after the final-review fixes and the singleton fix) | `data/judge/compare/ygra-revised.{txt,design.json}` |
| EDHREC average | bracket 2 "core" average deck, fetched 2026-10-14, **unvalidated** (not checked against bracket or price rules) | `data/judge/compare/ygra-edhrec.txt` |

The first revised build (on `8eeab3a`) had two copies of Creeping Corrosion and Elanor Gardner, and the current build
has two copies of Silverback Elder. Cause: `upgrade_roles` moves a theme card into a role slot, and a later combo
revert put the moved card back a second time. That bug predates this branch. It's fixed in `b89c9c7`, and the revised
deck was rebuilt from cache (no new Claude calls). The first round of pairs, judged on the duplicated decks, is
superseded. The current deck is kept as the baseline code built it, duplicate included.

## Card changes

- **Revised adds vs current (27):** Bane of Progress, Bastion of Remembrance, Bristlebud Farmer, Campsite Cuisine,
  Collective Resistance, Deadly Dispute, Experimental Confectioner, Garruk's Uprising, Greater Good, Grist, the Hunger
  Tide, Hazel's Brewmaster, Insidious Fungus, Karn, the Great Creator, Lord Skitter, Sewer King, Moldervine Reclamation,
  Overprotect, Pest Infestation, Pick Your Poison, Poison-Tip Archer, Reclamation Sage, Springleaf Parade, Talisman of
  Resilience, Trail of Crumbs, Tribute to the Wild, Vinereap Mentor, Wear Down, Witch's Oven.
- **Revised cuts vs current (26):** Braids, Arisen Nightmare, Deep Forest Hermit, Dina, Essence Brewer, Fade from
  History, Feasting Hobbit, Feasting Troll King, Feed the Cycle, Force of Vigor, Giant Opportunity, Gyome, Master Chef,
  Herd Heirloom, Lich-Knights' Conquest, Mycoloth, Nature's Claim, Nocturnal Hunger, Osteomancer Adept, Ravenous
  Chupacabra, Shard of the Void Dragon, Silverback Elder, Smothering Abomination, Tendershoot Dryad, Unlucky Cabbage
  Merchant, Vampiric Rites, Voracious Hydra, Welcome to Sweettooth, Zopandrel, Hunger Dominus.
- **Overlap with EDHREC's average:** current 46 cards, revised 54. The revised deck is *closer* to the average list, not
  further from it.

## Direction grades and choice (revised)

All three directions were feasible: pool fill 100%, no thin jobs, a checkable win path, and a twist package. Claude
ranked C first, so code kept C ("keeps the reliable aristocrat engine while filling outlet, drain and removal slots with
cards that only work this way under Ygra"). No grading conflicts. Grading changed nothing here, because every
direction passed.

## Concept, current vs revised (interpretation, not code-checked)

- **Current, "Calamity Beast Feast":** Ygra as the predator. The whole battlefield is a meal, with Squirrel, Saproling,
  Rat and Servo prey, Food-reading cards, and big hungry creatures (Zopandrel, Voracious Fell Beast, Mycoloth).
- **Revised, "Eater of All: The Valley Food Chain":** the same fantasy read more literally as rules text. Cards that eat
  Food become sacrifice outlets, artifact-death triggers become drains, and artifact removal becomes creature removal
  that can never hit Ygra.
  - Promise: a reliable sacrifice engine.
  - Metaphor: a food chain.
  - Distinction: generic Altar and Blood Artist effects are replaced by Ygra-only outlets and drains.
- **Kept:** the meal fantasy, the small-folk prey and the Creeping Corrosion trick.
- **Changed:** the big-beast payoffs (Zopandrel, Fell Beast, Mycoloth) gave way to drain engines (Marionette Master,
  Disciple, Mirkwood Bats) and token engines (Chatterfang, Pest Infestation).
- **Lost:** the creature-heavy "feast" look. The creature count fell from 38 to 30.

## Signature choices, current vs revised

- **In both:** Camellia, the Seedmiser; Creeping Corrosion; Disciple of the Vault; Supper for Spiders.
- **Current only:** Ashnod's Altar, Deep Forest Hermit, Feasting Hobbit, Kami of Whispered Hopes, Mycoloth, Night of
  the Sweets' Revenge, Voracious Fell Beast, Zopandrel, Hunger Dominus.
- **Revised only, with stated purpose:**
  - mechanical: Chatterfang, Gilded Goose, Karn, the Great Creator, Marionette Master, Mirkwood Bats, Pest
    Infestation, Savvy Hunter;
  - thematic: Tribute to the Wild.
- **Intended interactions (revised creative brief):**
  1. The Goose or Savvy Hunter eats tokens while Marionette Master or Disciple drains: all four cards are in the deck.
  2. Artifact removal kills a creature and Disciple drains: Disciple is in. The two example cards named (Thrashing
     Brontodon, Nature's Claim) are not, and other artifact removal does the job.
  3. Opponents must sacrifice to target Ygra: commander text only.
- No reopen ran on the final build, so no signature element was changed by a repair.

## Essentials (revised; code check + curation's claim)

| Essential | Kind | Code-checked | Curation |
|---|---|---|---|
| A steady supply of fodder | package | in the deck | kept |
| Food-wording outlets as the main sacrifice outlets | package | in the deck | kept |
| Artifact removal and artifact-death drain on creatures | interaction | in the deck | kept |

## Cohesion: packages and relationships (revised)

| Package | Essential | Twist | Live | Weak | Cards | Relationships | Share Ygra's types |
|---|---|---|---|---|---|---|---|
| Prey | yes | | yes | no | 11 | 3 | 0 |
| Food-wording outlets | yes | | yes | no | 14 | 5 | 1 |
| Backup outlets | | | yes | no | 6 | 2 | 0 |
| Artifacts that die | yes | yes | yes | no | 5 | 2 | 0 |
| The jaws | | yes | yes | no | 11 | 5 | 1 |

- **Relationships:** 17 in total. 10 are quoted (code found a quoted phrase from each card in its rules text), 6 are
  inferred and 1 is thematic. A quote is evidence, not a rules proof.
- **Isolated theme cards:** 4 of 24 (17%, under the 25% trigger): Talisman of Resilience, Innkeeper's Talent, Curious
  Herd, Overprotect.

## Closing paths (revised)

- **Primary:**
  - Repeated sacrifice of token fodder through Food outlets and free outlets, with stacked artifact-death and
    creature-death drains, over two or three turns.
  - Cards: Ygra, Disciple of the Vault, Marionette Master, Mirkwood Bats, Blood Artist, Poison-Tip Archer, Chatterfang,
    Ashnod's Altar, Gilded Goose.
  - Depends on: a token engine, one free outlet, two or more drains with Ygra out.
  - Vulnerable to: board wipes before the payoffs land, artifact hosers such as Collector Ouphe, lifegain, artifact
    wipes.
- **Backup:** Ygra grows from every death and kills with 21 commander damage, using trample or evasion.
- No named card is missing and no win-path job is short.
- *Membership and coverage checked by code; whether the path actually wins is untested.*

## Purposes and the gate (revised)

- **Theme-slot purposes:** 15 mechanical, 4 thematic, 3 experiential, 1 role, 1 unscored.
- No theme card failed the purpose gate, and no add was self-scored.

## Reopen

On the final build every check passed, so no repair call ran. The first (duplicated) build fired one reopen on a weak
package, made no swaps, and left nothing failing.

## Descriptive diagnostics (never goals)

| | Current | Revised | EDHREC |
|---|---|---|---|
| Flavor density | 85% | 74% | n/a |
| Nonland cards sharing Ygra's creature types | 2 | 3 | 3 |

## Function

| | Current | Revised |
|---|---|---|
| Roles (ramp / removal / wipe / draw / protection) | 12 / 9 / 3 / 12 / 1 | 12 / 9 / 3 / 12 / 1 |
| Precon comparison: creatures | 38 (high) | 30 (ok) |
| Precon comparison: ramp | 13 | 14 |
| Precon comparison: card draw | 10 | 12 |
| Precon comparison: removal | 13 (high) | 11 (ok) |
| Avg mana value | 3.16 (low) | 2.75 (low) |

## Test results

The gate (`.venv/bin/python -m unittest discover -s tests -t .`) at `b89c9c7` ran 374 tests: OK. These tests check
that the code computes what it says it computes. They are not evidence of creative quality.

## Judge (same model family as the designer; 4 samples, each deck shown first twice)

| Pair | Creative win | Function a − b |
|---|---|---|
| revised (a) vs current (b) | **revised** | **+1.00** (spread 0.00) |
| revised (a) vs EDHREC (b) | **revised** | **−1.00** (spread 0.00) |
| current (a) vs EDHREC (b) | neither | −1.75 (spread 0.43) |

Five creative dimensions, means (spread of the per-sample difference):

| Pair | identity | expression | experience | cohesion | distinctiveness |
|---|---|---|---|---|---|
| revised vs current | 4.75 vs 3.00 (0.43) | 4.25 vs 3.00 (0.43) | 4.00 vs 3.25 (0.43) | 4.00 vs 2.75 (0.43) | 4.75 vs 3.00 (0.43) |
| revised vs EDHREC | 4.50 vs 3.50 (0.00) | 4.50 vs 3.25 (0.43) | 4.00 vs 3.75 (0.43) | 3.75 vs 4.00 (0.43) | 4.50 vs 3.00 (0.50) |
| current vs EDHREC | 4.25 vs 4.00 (0.43) | 4.25 vs 4.00 (0.43) | 3.25 vs 4.00 (0.43) | 3.00 vs 4.00 (0.00) | 4.25 vs 3.25 (0.71) |

**Reading:**
- **Revised vs current:** revised scores higher on every dimension, and by more than the spread, so it's a measurable
  difference on this judge.
- **Revised vs EDHREC:** revised leads on identity, expression and distinctiveness. Experience and cohesion are inside
  the spread (no measurable change). EDHREC's list is a full point stronger on function.
- **Current vs EDHREC:** current didn't win and was 1.75 weaker on function. So the revised build closed part of the
  function gap and turned a creative non-win into a win.
- **Caveats:** Ygra was used in development, and the judge is the same model family as the designer.

## Your blind ratings

Pending. The sheet is `data/judge/compare/ygra-rating-sheet.md`, with decks X, Y and Z in a seeded random order. The key
is `ygra-rating-key.json`. Acceptance criterion 4 needs your rating for revised to be at least current's.

## Steal effects

None of the three decks plays a "gain control of target artifact" card. This is the class the audit flagged as missed.

## What code verified vs what is claimed

- **Verified by code:** 374 tests; 100 cards and singleton; bracket rules; every named closing-path card is in the deck;
  win-path jobs are at target; 10 relationship quotes found word for word; package and essential membership; the purpose
  gate.
- **Claimed, untested:** that the deck wins the way the paths say; that the relationships work as described; how the
  deck plays.
- Neither the automated tests nor the judge scores are evidence of actual gameplay enjoyment. Better connectivity or
  higher mechanics scores alone never count as an improvement.

## Opus calls used

- Current build: 2 (identity was already cached).
- First revised build: 4 (identity 234 s, scoring 199 s, curation 183 s, reopen 34 s).
- Revised rebuild: 0 (all cached).
- Judge pairs: 12 in the first round plus 8 in the re-run (the current vs EDHREC pair was cached).

Total: 26.
