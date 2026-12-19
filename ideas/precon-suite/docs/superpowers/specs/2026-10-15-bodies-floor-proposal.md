# Proposal: a bodies floor for commanders that count attackers or creatures (2026-10-15)

**Status:** approved and built on 2026-10-15, then tested: no measurable effect on a fresh held-out panel
(the eval write-up was deleted when the judge was retired). Reverted in `34ac520`. Superseded by a floor of 29
(p25 of the WotC precons whose commanders need bodies), shown as a number, and a warning instead of a forced swap
where the commander's own WotC precon ran fewer.

**Why:** the held-out acceptance run (`docs/evals/2026-10-14-acceptance.md`) missed the function bar: −0.67 against
a −0.5 bar. The clear regression was Drana, Liberator of Malakir: 24 creatures, where the Precon deck had 36. Everything
below was measured on dev commanders only. Nothing was tuned on the held-out panel.

## What the dev builds show

Method: replayed on `493ad36` (Design code as of `b89c9c7`) with live calls blocked.
- Every Claude call was a cache hit, so the prompts were identical to the original builds.
- Each final count matches the saved build in `data/judge/compare/*-revised.design.json`.

Creatures after each stage:

| Commander | fill_deck | upgrade_roles | balance_jobs | curation | final | bodies* |
|---|---|---|---|---|---|---|
| Ygra | 29 | 29 | 29 | 30 | 30 | 35 |
| Krenko | 29 | **23** | 23 | 24 | 25 | 30 |
| Kenrith | **24** | 27 | 26 | 27 | 27 | 31 |
| Kozilek | 28 | 29 | 29 | 28 | 28 | 33 |
| Chatterfang | 29 | 32 | 32 | 31 | 31 | 40 |

\* Bodies = creature cards + noncreature cards that create creature tokens.

- **No step after `fill_deck` looks at the creature count.** `fill_deck`'s creature nudge reaches the skeleton's 29
  on most pools. Kenrith's design scores outweigh it, so that pool lands at 24.
- **`upgrade_roles` ignores creatures.** It cost Krenko 6 of them:
  - It replaced 13 Goblins in role slots:
    - 11 because their own text doesn't do the role: cost reducers in ramp slots, Goblin Ringleader and Muxus in
      draw slots;
    - 2 as a better fit for the same job.
  - 10 of the 13 replacements are noncreature: Sticky Fingers, Staff of Domination, Patriar's Seal and others.
  - This is mostly the `performs()` fix working as intended. Nothing makes up for the side effect.
- **Curation and the reopen never see a creature count.** It's in neither prompt, and `apply_changes` doesn't
  check it. Where in this chain Drana lost its creatures wasn't inspected (held-out).
- **Krenko is the dev case of the Drana problem.** Its rules text scales with Goblin count, yet the final deck has
  30 bodies (25 creatures), against 37 (31) in Precon mode.
- **Side note, no change proposed:** the skeleton's typal raise to 33 creatures never fires in Design mode.
  `designmode.run` calls `resolve_theme(info, None)`, which clears the tribe.

## Proposal (Design mode only; Precon mode and `make_skeleton` untouched)

1. **Who gets a floor: `engine.needs_bodies(info)`.** It checks the commander's own rules text, with reminder text
   stripped as `read_engine` does. It passes when the text has:
   - **an attack or combat-damage trigger for creatures other than the commander:** "whenever you attack",
     "whenever a/one or more creatures (or its tribe) you control attack / deal combat damage", "each attacking
     creature", "attacking creatures you control";
   - **a creature-enters trigger:** "whenever another creature (or its tribe) you control enters";
   - **a creature-count number:** "for each creature (or its tribe) you control", "number of creatures you control".

   A trigger on the commander alone ("whenever CARDNAME attacks") doesn't count.
2. **What counts: bodies, not creatures.** WotC's Neyali deck runs 16 creatures plus 18 token makers. A raw creature
   floor would push creatures into decks like that one.
3. **The number: 33 bodies** (a hypothesis, tuned on dev commanders only).
   - It's the median across all 75 modern WotC decks (p25 29, p75 36).
   - The 11 WotC decks whose commander passes the check run a median of 35 (p25 29).
4. **Where the floor holds:**
   - **`curate.assemble`:** a `top_up_bodies` pass after `balance_jobs`, shaped like `balance_jobs`. While bodies are
     under 33, it swaps the lowest-total non-body theme card for the best unplayed scored body that passes the
     purpose gate and `why_not`.
     - It never cuts a staple, a pet or a card holding a job at its minimum.
     - It never touches role slots.
   - **`curate.apply_changes` (this covers curation and the reopen) and Design revisions in `revise.py`:** when the
     deck is at the floor, a swap that cuts a body for a non-body is refused. The check sits next to `role_floor`.
   - **Prompts:** curation, reopen and revise get one line: "Bodies (creatures + creature-token makers): N, floor 33,
     because <trigger>."
     - The line goes only to commanders that pass the check.
     - Every other commander's prompts stay byte-identical, so their cached builds stay valid.
   - **Report:** bodies vs the floor, plus a limitation if pets or a combo revert leave the deck under it.
5. **Tests (offline):**
   - The classifier: Krenko, Adeline and Old Gnawbone pass; Ygra, Kenrith, Kozilek, Chatterfang and a "whenever
     CARDNAME attacks" commander don't.
   - The top-up pass.
   - The refusal in `apply_changes`.
   - Unchanged prompts for commanders that don't pass.
   - `test_regression.py` still passes.

## Dev evidence (offline, 0 Claude calls)

**Which commanders pass the check:**
- Krenko (creature count), and the two new attack-trigger dev commanders: Adeline, Resplendent Cathar (attack and
  creature count) and Old Gnawbone (combat damage per creature).
- Ygra, Kenrith, Kozilek and Chatterfang don't pass. Replayed with the pass in place, their prompts are unchanged and
  still served from cache, so their decks don't change.

**Krenko, the draft Design mode hands to curation** (`builder.validate` rows; ranges are WotC's p25–p75):

| | Bodies | Creatures | Ramp | Card draw | Removal | Wipes | Avg MV |
|---|---|---|---|---|---|---|---|
| Now (HEAD) | 28 | 24 (low) | 22 (high) | 8 (low) | 12 | 3 | 3.10 (low) |
| With the floor | 33 | 29 (ok) | 21 (high) | 12 (ok) | 10 | 3 | 2.85 (low) |
| Now, final deck (after curation and reopen) | 30 | 25 (ok) | 21 (high) | 9 (low) | 12 | 3 | 2.93 (low) |
| Precon mode, level 0 | 37 | 31 (ok) | 12 | 12 | 11 | 3 | 2.77 (low) |

**The pass's six swaps,** all in theme slots, with similar design totals on both sides:
- Insurrection → Grenzo, Havoc Raiser
- The Fire Crystal → Conspicuous Snoop
- Coat of Arms → Rundvelt Hordemaster
- Mob Justice → Goblin Ringleader
- Mob Rule → General Kreat, the Boltbringer
- Burn at the Stake → Goblin King

The real curation, working on the draft without the floor, made two of the same cuts (Insurrection, The Fire Crystal)
and two of the same adds (General Kreat, Rundvelt Hordemaster).

**Not measured:** curation on the floored draft. Its prompt changes, so it needs a live call.

**Adeline and Old Gnawbone in Precon mode, level 0:** 39 and 34 bodies, 29 creatures each. Their Design builds aren't
cached.

## Ruled out

- **Raising only the skeleton's creature target:** `fill_deck` already misses its target on one pool (Kenrith 24
  of 29), and `upgrade_roles` and curation move the count afterwards.
- **A top-up after curation:** on Krenko it stops at 32. All 7 noncreature theme cards left in the final deck are
  signature or closing-path cards.
- **Making `upgrade_roles` prefer creatures:** more invasive, and the pass after it covers the loss.
- **A floor for every commander:** the four other dev decks sit inside WotC's range, so there's no evidence they
  need one.

## Risks

- **Payoffs give way to bodies.**
  - Krenko's pass cut Coat of Arms, Mob Justice and Burn at the Stake. The real build later made those signature or
    closing-path cards.
  - With the floor, curation can bring one back only by cutting another non-body.
  - The finisher job still had 12 cards, against a target of 3–5.
- **False positives.** WotC's The Tenth Doctor (24 bodies) and Invisible Woman (21) pass the check. The floor would
  push decks like those above what WotC chose.
- **Held-out coverage.** Only 14 of the 122 commanders a fresh held-out panel can draw from pass the check (11%). A
  random 8 has a 38% chance of including none, and then it can't test the floor.
- **What I looked at on the held-out panel.**
  - I ran the finished check once on the current panel's commanders. It passes Drana and Samwise, and not Jetmir,
    whose text works through "as long as you control three or more creatures".
  - The check was written before that run and not changed after it.
  - Adding a pattern for Jetmir's wording on this evidence would be tuning on the panel.

## Cost of checking it (Opus calls on your Claude plan; ask before each step)

| Step | Calls |
|---|---|
| Implement and test | 0 |
| Dev: Krenko rebuilt with the floor (curation, maybe the reopen) | 1–2 |
| Dev: Adeline and Old Gnawbone, a current build and a floor build each (about 8 min per new build) | 8–12 |
| Optional dev judge pairs (floor vs current, 4 samples × 3 commanders) | 12 |
| Fresh held-out re-check, baseline: a new stratified seed (8 commanders, at least 3 that pass the check; needs a small change to `held_out_panel`), run on current code **before** the floor lands | ~56–60 |
| Fresh held-out re-check, after-run with `--baseline`: unchanged commanders come from cache, so only the qualifying ones rebuild curation and re-judge | ~12–15 |
| **Total** | **~90–100** (~78–89 without the optional judge pairs) |

For scale: the whole concepts/packages effort used about 180.

## Decisions for you

1. **The design:** bodies rather than creatures, 33, Design mode only, enforced at assembly, at the swap checks and in
   the prompts.
2. **The stratified fresh panel:** at least 3 of 8 commanders that pass the check.
3. **The live calls:** dev builds first (9–14 calls), then the held-out re-check (about 70–75 calls).
