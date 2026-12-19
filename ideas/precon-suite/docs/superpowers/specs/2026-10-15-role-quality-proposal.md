# Proposal: role slots keep how well they do the job, not just the count (2026-10-15)

**Status (2026-10-15):** the AI judge is retired; the user is the only judge of deck quality. The judge runs and
the function-bar numbers below no longer gate anything. Role counts are now checked by plain rules against WotC's
p25–p75 (`pcb/rules.py`).

**Original status:** proposal, not built. No live Claude calls: every replay ran from cache with live calls blocked.

**Why:** Design mode has missed the held-out function bar three runs in a row: −0.67, −0.62 and −0.58, against a bar
of −0.5. The judge's notes on the 2026-10-15 panel blame weak role cards:
- "very little ramp for an 8-drop", with rituals and Ashnod's Altar in the ramp slots;
- thin removal and slow card draw;
- "no commander protection at all".

Those notes were only the starting point. Everything below was measured on the 7 dev commanders (Ygra, Krenko,
Kenrith, Kozilek, Chatterfang, Adeline, Old Gnawbone) and on WotC's 75 modern precons. I didn't open any held-out
build.

## Root cause: `upgrade_roles` re-picks role slots by theme

Design mode starts its role slots from the Precon builder's picks. Then `curate.upgrade_roles` goes through every slot:
- **"Better fit, same job":** a scored card takes the slot if it passes `performs()`, has a higher T, and has an M at
  least as high. Candidates are ranked by T first.
  - An unscored Precon pick counts as M 3, T 1, and scored staples rate about the same (Path to Exile: M 3, T 1).
    So a themed M 3 / T 2 card beats Path to Exile.
- **"Didn't do the job":** a pick that fails `performs()` gets the highest-T card that passes.

Neither branch asks how well the new card does the job: its mana value, its speed, whether it needs a creature or a
condition, or whether the mana lasts.
- `performs()` only checks that the rules text names the job. So rituals pass, Ashnod's Altar passes, and so does
  Spawnsire of Ulamog (MV 10): its Spawn tokens' "Add {C}" is in quotes, not reminder text.
- The scorer's M measures what a card adds to the concept, not how efficient it is at the role. In Ygra's deck it
  rates Cultivate and Rampant Growth M 2.

Curation doesn't repair this. Its prompt lists unplayed cards only by theme job, so a cut staple never comes back up:
Beast Within, Night's Whisper and Skullclamp are cut this way in several dev decks.

## What the dev builds show

**Method:** replayed at `aa58d1c` (floor reverted) with live calls blocked, and every Design call was a cache hit.
- 5 of the 7 decks match their saved builds card for card.
- Ygra and Kozilek each differ by one card because of the combo-revert refill fix (`ad1656d`). Their saved builds
  kept a banned 2-card infinite that the fix now removes:
  - Ygra gets Farseek instead of Experimental Confectioner;
  - Kozilek gets Worn Powerstone instead of Ashnod's Altar.
- For those two, compare against a fresh replay, not the saved files.
- The changed decks make their reopen fire, which was blocked, so those two show the deck as curation left it.

**`upgrade_roles` made 150 swaps across the 7 decks.**
- 89 were "better fit" and 61 "didn't do the job".
- In the final decks, only 124 of 259 role slots still hold the Precon builder's pick.
- Most "better fit" swaps had equal M, so the scorer saw no mechanical gain, and they cost efficiency:
  - **Kozilek, a 10-mana commander:**
    - Mind Stone → Kozilek's Command;
    - Worn Powerstone → Emrakul, the Exigent Doom (MV 10);
    - Palladium Myr → Spawnsire of Ulamog (MV 10);
    - Thought Vessel → Dreamstone Hedron (MV 6);
    - Everflowing Chalice → Spawnbed Protector (MV 7);
    - Solemn Simulacrum → Ashnod's Altar.

    The combo check later takes out Ashnod's Altar and Spawnsire, which together make a banned infinite. The other
    four stay in the final deck.
  - **Kenrith:**
    - Path to Exile → Palace Jailer;
    - Chaos Warp → Court of Ire (MV 5);
    - Beast Within → Loran of the Third Path;
    - Night's Whisper → Combustible Gearhulk (MV 6);
    - Commander's Sphere → Glorious Sunrise (MV 5).
  - **Chatterfang:**
    - Assassin's Trophy → Szat's Will (MV 5);
    - Beast Within → Dictate of Erebos (MV 5);
    - Skullclamp → Black Market Connections;
    - Heroic Intervention → Gyome.
  - **Krenko:**
    - Mind Stone → Brightstone Ritual → Ashnod's Altar;
    - Swiftfoot Boots → Eldrazi Monument (MV 5);
    - Chaos Warp → Pashalik Mons.

**The judge already flagged this on dev commanders** (compare runs, 2026-10-14, revised vs current Design). Its
function notes on the revised decks name the cards `upgrade_roles` cut:
- **Kenrith (−0.50):** "The weak spot is interaction", against the other deck's Path, Anguished Unmaking, Chaos Warp
  and Binding the Old Gods.
- **Chatterfang (−0.25):** "no Trophy or Casualties", and no Heroic Intervention.
- **Krenko:** "no Swiftfoot Boots … the removal suite is lighter."
- **Ygra, against EDHREC's average deck:** "Ramp is thin … Sol Ring, Arcane Signet, Gilded Goose, Sakura-Tribe Elder
  and little else". Cultivate, Rampant Growth and Farseek had been swapped out.

**WotC's 75 modern precons:**
- 96% of their ramp cards that pass `performs()` make lasting mana. Rituals and sacrifice-for-mana are 18 of about
  1,030 ramp cards.
- 96% of their lasting ramp costs 4 or less.
- 26% of their removal is conditional, so the rule below compares a card with the one it replaces instead of banning
  conditions.

## Proposal (Design mode only)

**Untouched:** Precon mode, `fill_deck`, `WEIGHTS`, and the prompts for calls 1 (identity) and 2 (scoring).

1. **`curate.no_worse(old, new, role)`:** refuse a replacement in a role slot when:
   - it costs more mana than the card it replaces;
   - the slot is ramp and the card doesn't make lasting mana. Lasting means a mana ability, a mana trigger each turn,
     or lands onto the battlefield. That rules out rituals and sacrifice-for-mana.
   - the slot is removal and the card answers conditionally where the old card didn't. Conditional means fight or
     bite, fixed damage, an edict, a power or mana-value limit, attacking/blocking/tapped only, or "that dealt damage
     to you".
2. **`upgrade_roles`:** both branches must pass `no_worse`.
   - A "better fit" swap also needs an M strictly higher than the slot card's (an unscored card counts as 3). At equal
     mechanics, the proven card stays.
   - The rest is unchanged: higher T, `performs()`, legality, and refilling the theme slot.
3. **`role_floor` with `gate=True`** (curation, the reopen and Design comment revisions): apply `no_worse` there too,
   so Claude can't bring the slow card back.
   - Its M rule stays "at least as high": a swap Claude explains may be a sidegrade; an automatic one may not.
   - Precon revisions keep today's rule.
4. **Prompts:** one sentence in curation's and the reopen's role-swap rule. Both calls miss the cache anyway, because
   the draft changes.
   - Revise's prompt stays as it is, so Precon revisions keep their cache. Its refusals already show the reason.
5. **Tests (offline):**
   - `no_worse` refuses Spawnsire, Ashnod's Altar and Dark Ritual for ramp, and Szat's Will for Assassin's Trophy.
   - It allows Wear Down for Beast Within.
   - `upgrade_roles` keeps an equal-M pick and takes a stronger card that costs no more.
   - `role_floor` refuses a pricier role add in Design but not in Precon.
   - `test_regression.py` is unchanged.

**Optional, a separate commit: role-text misreads.** This is a correctness cleanup, not the function fix: on the dev
drafts it moves no number below by more than five cards.
- **`ROLE_RX` misses removal worded "deals damage [equal to …] to target creature":** Ram Through, Rabid Bite, Bite
  Down, Fling, Hobgoblin Bandit Lord and Mob Justice (270 tagged cards).
- **It misses wipes worded:**
  - "each nonland permanent with…" or "all nontoken creatures": Culling Ritual, Hour of Reckoning, Steel Hellkite;
  - "−X/−X": Toxic Deluge;
  - "deals damage equal to … to each creature": Chandra's Ignition.

  That's 80 tagged cards.
- **It misses ramp worded "add an additional {C}":** Forsaken Monument.
- **It reads two non-draw wordings as card draw:** "Whenever you draw a card" and "target opponent draws" (27 cards).
  Psychosis Crawler and Thought-Knot Seer hold Kozilek's draw slots through it.

## Dev evidence for the fix (offline, 0 calls)

**How the drafts were built:**
- These are the pre-curation drafts, rebuilt from the cached identity and scoring calls with the rule swapped in.
  `check_combos` was off.
- The table gives totals over the 7 dev commanders; the mana-value row is the mean per deck.
- Precon is the Level 2 deck the judge compares against.
- For Adeline and Old Gnawbone, the Precon deck is missing its designer call, which isn't cached. That call only
  changes theme slots.

| | Now | With the rule | Precon L2 |
|---|---|---|---|
| Role slots holding the Precon builder's pick | 123 of 261 | 177 | 259 |
| Themed role cards (T ≥ 3) | 127 | 88 | 0 |
| Lasting ramp at MV ≤ 3 | 62 | 74 | 68 |
| Ramp-slot cards without lasting mana | 14 | 3 | 20* |
| Removal at MV ≤ 3, instant or flash | 20 | 31 | 27 |
| Unconditional removal | 41 | 57 | 48 |
| Average mana value | 3.55 | 3.29 | 3.29 |
| Cards at MV 5+ | 110 | 86 | 78 |
| Creatures | 189 | 183 | 186 |

\* Mostly cost reducers and Treasure makers, which `performs()` already doesn't count as ramp.

**The biggest moves** (now → with the rule, Precon in brackets):
- **Kozilek:** cheap lasting ramp 4 → 8 (9); average MV 5.20 → 4.61 (3.85).
- **Kenrith:** cheap instant removal 3 → 7 (7); cards at MV 5+ 14 → 6 (7).
- **Chatterfang:** cheap instant removal 3 → 5 (5).
- **Old Gnawbone:** unconditional removal 2 → 6 (7).
- **Ygra and Adeline barely move:** most of their swaps are the kind the rule keeps.

**What it keeps, the case the role-swap rule (`634180e`) was for:** 29 of the rebuilt drafts' 88 "better fit" swaps
survive. Examples:
- **Ygra:**
  - Wear Down for Beast Within;
  - Creeping Corrosion for Fade from History;
  - Grist for Putrefy;
  - Krosan Grip for Casualties of War;
  - Campsite Cuisine for Gyome.
- **Kenrith:** Palace Jailer for Binding the Old Gods, plus Faeburrow Elder and Kami of Whispered Hopes.
- **Old Gnawbone:** Fanatic of Rhonas and Selvala, Heart of the Wilds.
- **Adeline:** Patchwork Banner, Martial Coup and Grand Crescendo.
- Kozilek's two survivors are the draw misreads above, which the optional commit removes.

**Not measured:** curation and the reopen on the new drafts. Their prompts change, so they need live calls.

## The three hypotheses

1. **`upgrade_roles`' rule lets themed one-shot or slow cards into role slots:** confirmed. It's the main cause.
2. **`ROLE_RX` gaps:** confirmed, plus two more (wipe wordings, draw triggers). The effect is small, so the fix is the
   optional commit.
3. **Twist packages pull in costly equipment:** not on dev builds.
   - 6 of the 7 decks run 0 to 4 pieces, all with equip 2 or less.
   - Only Old Gnawbone runs 4 pieces with equip 3 or more, and one of them, Quietus Spike, is from the twist package.
   - Quietus Spike is also your own example of a good pick.
   - No change proposed.

## Ruled out

- **Dropping "better fit" entirely:** about the same function numbers (cheap instant removal 30, average MV 3.34),
  but it also drops the commander-specific swaps the role-swap rule was built for. Themed role cards: 77, against 88.
- **Ranking by the scorer's R:** R doesn't separate good swaps from bad. Path to Exile (R 4) → Palace Jailer (R 5);
  Skullclamp (R 4) → Black Market Connections (R 4).
- **Only a prompt line for curation:** `upgrade_roles` swaps before curation, and curation's prompt no longer lists
  the cut staples.
- **Counting Precon's own rituals as "didn't do the job":** it changes 2 cards across 7 decks.

## Risks

- **Creative scores.**
  - Themed role cards drop from 127 to 88, and the creative bar had no margin on the last panel (6/8).
  - The rule keeps the swaps the scorer rates mechanically stronger, which are the commander-specific ones.
  - Only a judge run can check this.
- **Mana value is a blunt cost measure.** Cost reducers and X spells fool it: Village Pillagers passes for Blasphemous
  Act (MV 9 on paper), and Martial Coup (MV 2 with X = 0) passes for Austere Command.
- **"Lasting mana" and "conditional" are text patterns.**
  - Emrakul, the Exigent Doom reads as lasting mana. The mana-value check stops it.
  - Insidious Fungus reads as land ramp, but it only puts a land from your hand.
- **Unverified offline:** curation's response. Also, the judge is the same model family as the designer.
- **Sequencing:** the uncommitted resilience proposal also wants a held-out re-check. Running both changes in one
  re-check would confound them.

## Cost of checking it (Opus calls on your Claude plan; ask before each step)

| Step | Calls |
|---|---|
| Implement and test | 0 |
| Dev: rebuild the 7 decks (identity and scoring cached; curation, plus the reopen where it fires) | ~11–13 |
| Fresh held-out baseline on current code: a new `PANEL_SEED` in `scripts/judge.py`; 8 commanders × 3–4 Design calls, 1 Precon designer call and 3 judge samples | ~56–64 |
| Held-out after-run with `--baseline`: identity, scoring and Precon come from cache; curation (+ reopen) and 3 judge samples per commander | ~36–40 |
| **Total** | **~103–117** |

- **Optional dev judge pairs**, before and after against Precon L2: +44. That's 42 judge calls plus 2 Precon designer
  calls that aren't cached.
- **For scale:** the bodies floor used 97 calls.
- **The panel draw:** `PANEL_MIN_BODIES` can go back to 0 now that the floor is reverted.

## Decisions for you

1. **The rule:**
   - a replacement can't cost more;
   - ramp must be lasting;
   - removal can't trade an unconditional answer for a conditional one;
   - automatic swaps need a strictly higher M.
2. **The role-text fixes:** ride along as a separate commit, or wait.
3. **The live calls:** dev rebuilds first (~11–13), then the fresh held-out baseline and after-run (~92–104).
