# Bodies floor: dev builds and a fresh held-out check (2026-10-15)

Proposal: `docs/superpowers/specs/2026-10-15-bodies-floor-proposal.md`.

- **Baseline (floor off):** `docs/evals/judge-20261015-124722.json`.
- **After (floor on):** `docs/evals/judge-20261015-131355.json`.
- **Panel:** fresh, seed "judge-v2 2026-10-15", frozen before any results. 8 commanders, 3 of them qualify for the floor.

## Verdict: no measurable effect; reverted (`34ac520`, Colt's decision)

| Bar | Needed | Baseline (floor off) | After (floor on) |
|---|---|---|---|
| Creative wins | ≥ 6/8 | 6/8 | 6/8 |
| Function gap | ≥ −0.5 | −0.62 FAIL | −0.58 FAIL |
| No regression vs the baseline | gap drop ≤ 0.25, wins drop ≤ 1 | — | OK (+0.04, 0) |

**The decision rule.** It was proposed in chat before the baseline finished and recorded with a timestamp before the
after-run. You haven't confirmed it.

- Both runs fail the function bar, so its third case applies: keep the floor only if the qualifying commanders' mean
  Design function rises by at least +0.33 (one judge step).
- It rose by +0.11: 0 for Knuckles, 0 for Elas il-Kor, +0.33 for Iroas.
- So: revert.
- Iroas's +0.33 isn't even the floor. Its deck already had 35 bodies, so the change is curation and judge randomness.

## Per commander (Design minus Precon Level 2)

| Commander | Floor? | Bodies before → after | Function before → after | Creative win |
|---|---|---|---|---|
| Knuckles the Echidna | yes (a false positive, see below) | 18 → 30 | 0.00 → 0.00 | yes → yes |
| Elas il-Kor, Sadistic Pilgrim | yes | 29 → 33 | 0.00 → 0.00 | yes → yes |
| Iroas, God of Victory | yes (already above 33) | 35 → 36 | −1.00 → −0.67 | no → no |
| Arwen, Weaver of Hope | no | 24 | −1.33 | no |
| Isshin, Two Heavens as One | no | 32 | −1.00 | yes |
| Dionus, Elvish Archdruid | no | 37 | −0.33 | yes |
| Teysa Karlov | no | 37 | −0.33 | yes |
| Razaketh, the Foulblooded | no | 33 | −1.00 | yes |

The five commanders without a floor got byte-identical decks and judge prompts, so their rows are identical in both
runs (cache).

## What the floor did, and what it didn't

- **Elas il-Kor (the intended case):** 29 → 33 bodies, with Blood Artist, Cruel Celebrant, Viscera Seer, Ophiomancer
  and Sun Titan in. Function didn't move (4.00 both times, equal to Precon).
- **Knuckles (a false positive):** "one or more creatures you control deal combat damage" fires once per combat, and
  the deck is equipment with a 30-artifact win.
  - The floor pushed 11 creatures in and cut Brass Knuckles and other equipment.
  - Function didn't move. Cohesion slipped from 4.00 to 3.67.
  - The check wasn't changed after this was seen: it also stratified this panel.
- **Most of the gap is elsewhere:** −4.00 of the −4.67 total design − precon function comes from the five commanders
  the floor doesn't touch.
  - Razaketh runs 33 bodies and Dionus and Teysa 37, so low creature count isn't what the judge penalizes on this
    panel.

## Where the function gap comes from (from the judge's notes; to test on dev commanders only)

- **Role cards that fill a count but play weak:**
  - Razaketh: "very little ramp for an 8-drop commander". Its ramp slots hold rituals and Ashnod's Altar.
  - Isshin: "removal is thin", card draw is limited, and there's "no commander protection at all".
- **Split plans and expensive equipment:**
  - Arwen "pulls in two directions at once": counters and Elves, against equipment and anthems.
  - Isshin's equipment "costs a lot to cast and equip".
  - Drana's note on the old panel said the same.
- **Hypotheses for the next change:**
  - `upgrade_roles`' "higher T, M at least as high" rule lets themed but one-shot or slow cards take role slots.
  - The twist packages often land on equipment.
- **Role-text gaps seen in the dev builds:**
  - "deals damage equal to its power to target creature" (Ram Through) isn't counted as removal.
  - "deals damage to target player" without words in between (Mob Justice) doesn't match the removal pattern.

## Dev builds (live)

| | Krenko | Adeline | Old Gnawbone |
|---|---|---|---|
| Why the floor applies | counts Goblins | attack + creature count | each creature that connects |
| Bodies, floor off → on | 30 → 33 | 36 → 35 (already above, no swaps) | 32 → 33 |
| Creatures | 25 → 28 | 21 → 21 (low both times) | 29 → 30 |
| Card draw | 9 (low) → 11 | 12 → 13 | 10 → 10 |
| Lost | signature picks Mob Justice, Curse of Opulence | — | Ram Through (signature) |

Two bugs found and fixed along the way:
- **`ad1656d`:** a combo revert's refill could bring back the card it was reverting. Krenko's first floor build kept
  a banned 2-card infinite.
- **`3be0b78`:** Claude couldn't tell which cards count as bodies, so the floor refused swaps it didn't expect. The
  prompts now mark `[body]`.

## Audit

- **Floor off reproduces the pre-floor code.**
  - All 8 baseline decks rebuild character for character at `3be0b78` with `BODY_FLOOR = 0` and live calls blocked.
    The refill fix changed nothing on this panel.
  - The 5 earlier dev decks were checked the same way at `f3c25c0`, before the refill fix.
- **The refill fix does change two dev decks, which shows its bug predates the floor.**
  - The saved Ygra revised deck (`b89c9c7`, used in the Ygra slice) held a banned 2-card infinite: Peregrin Took +
    Experimental Confectioner. Its own report flagged it, and the slice write-up missed it. With the fix, Farseek takes
    that slot.
  - The saved Kozilek deck kept Ashnod's Altar after the revert had rejected it. With the fix, Worn Powerstone takes
    that slot; both versions are legal.
  - Decks judged before `ad1656d` may have been affected the same way. Nobody has checked.
- **The baseline ran on `f036e86` with the floor off; the after-run on `3be0b78`.**
  - The baseline summary records "f036e86" but not that the floor was off. It ran through a wrapper that sets
    `curate.BODY_FLOOR = 0`.
  - The only difference on this panel is the floor, its refusals and the prompt line and marks.
- **Confounds:**
  - Curation is random between runs. Adeline's deck changed with zero floor swaps.
  - The judge moves about ±0.33 per commander.
  - With 3 samples, one deck is shown first twice.
  - The judge is the same model family as the designer.
- **This panel is now seen.** The next held-out check needs a new seed.

## Opus calls

97 live calls since 10:28 (the cache files written): 56 Design mode (the dev builds, then the panel's builds), 8
Precon designer, 33 judge. That's over the estimate of about 77–93 because of two extra Krenko rebuilds for the fixes.
