# Design audit: Flavor-First Commander Builder (2026-10-14)

Read-only audit of the code at commit `edd9380`, done before adding any new features. It answers one question: does
the system produce intentionally designed decks, or a functional precon-style deck with a flavored subset of cards?

**Method.** I traced the code myself, and three read-only investigators covered evaluation and inventory, the flavor
checker and preferences, and EDHREC and legality. Every headline claim below was re-checked in code or data before it
was written here. No Claude calls were made, except that cached answers were re-read. Live checks against Scryfall,
EDHREC, Commander Spellbook and Wizards were made on 2026-10-14.

**Short answer.** Today it is mostly the second thing: about 76 of the 99 cards are fixed by rules (38 lands and about
38 role slots taken from the Precon builder). Only about 23 theme slots are chosen by design. Within those slots the
design is real: for Ygra it finds the interactions that only Ygra's text creates. The evaluation that said "Design
matches Precon on function" is not independent. The fix was tuned on the same 8 commanders, the judge is the same
model, and the judge's noise is as large as the effect it reported.

---

## Findings ranked by severity

### Critical

**C1. Most of the deck is locked; flavor can only touch about 23 slots (items 1–2).**
| Part of the deck | Who picks it | Can a flavorful card replace it? | Code |
|---|---|---|---|
| Lands (about 38) | Precon mana-base rules | **No.** Discovery never looks at lands; curation and revise reject land swaps; `why_not` rejects land adds. | `discover.py` `allowed()`, `curate.py` `apply_changes`, `revise.py` `apply`, `designer.py` `why_not` |
| WotC staples (Sol Ring, Arcane Signet, Command Tower…, ≥50% of precons) | Auto-include | **No.** Curation, revise and pets all keep them. | `curate.STAPLE`, `revise._keep` |
| Role slots: ramp, draw, removal, protection, tutor (about 35) | **The Precon builder's exact picks** (`curate.precon_roles`, commit 7ce5158) | Curation can swap at most 3, and only for a card with the same role tag. Revise can swap up to 8, with no role cap. | `curate.design_pool`, `MAX_ROLE_SWAPS` |
| Board wipes (about 3) | Precon builder | **No.** `why_not` rejects every wipe add, so a wipe slot can never change. | `designer.why_not` |
| Theme slots (about 23) | Design score + job balancing + curation | Yes | `curate.assemble`, `balance_jobs` |

Evidence the lock costs real design quality, from Ygra:
- Before 7ce5158, Ygra's removal was artifact removal that now kills creatures: Nature's Claim, Wear Down, Cankerbloom. Claude scored these mechanics 4, theme 2, distinctive 4.
- After the fix, the role slots took the Precon builder's Putrefy (mechanics 3, theme 1, distinctive 1) and Casualties of War, which was never scored at all.
- The fix restored function by deleting exactly the commander-specific reinterpretation the brief asks for.

**C2. The judge's PASS isn't independent evidence (item 5).** Source: `scripts/judge.py`, `data/judge/*.json`.
- **Tuned on the test set:**
  - The baseline was saved at 23:29:37. Commit 7ce5158 landed at 23:32:19, and its message cites the judge's own notes.
  - The rerun used the same 8 commanders, seeds, deck order and judge model.
  - Function parity holds largely by construction, because the role slots are now identical. The judge noticed this itself: for Ygra it wrote that the decks share "the same mana base and the same removal suite".
- **Noise equals the effect:** between the runs the Precon decks were identical (cached), yet 13 of 40 Precon score cells changed (net −7). Of the −1.00 → 0.00 closure, +0.38 came from the unchanged Precon side dropping.
- **The panel isn't clean:**
  - Anowon is the worked example in the designer prompt, the engine docs and the test fixtures.
  - Ygra was the live debug commander.
  - The Wise Mothman leads a **training** deck of the backtest that tuned `WEIGHTS`.
  - Gyome and Hashaton appear in window precons.
  - Tifa's universe is in the flavor calibration set.
  - Only Krenko and Kenrith are clean.
- **Same-model judging plus an anchor:** Opus judges Opus's style, and the rubric tells it "a typical retail precon is a 3".
- **Weak statistics:** one sample per pair, one fixed order, ties counted as wins.

**C3. The 47% backtest leaks the answer (item 5).** Source: `pcb/builder.py:72-76,398`, `scripts/analyze_precons.py`, `scripts/backtest.py`.
- **What the metric measures:** reprint recall, i.e. how many of WotC's reprinted cards the builder picked. That measures imitating WotC, not quality.
- **`precon_history` counts the deck under test** (verified: `precon_appearances` counts every precon, and nothing excludes the test deck). 798 of 4,701 targets (17%), and 253 of 1,572 holdout targets, carry the flag only because of the test deck itself.
- **The staple list and skeleton medians are computed from the same 75 precons**, holdout included. A staples-only list already gets **26.5%** recall.
- **Weak validation:** a single 24-deck holdout, the best of 60 search iterations, and no confidence interval.
- **Overclaimed:** the README calls 47.3% "current accuracy" and leak-free, while the script's own docstring says to use it only to compare weight settings.

**C4. The flavor checker's "commander's world" is wrong for 18% of commanders and overweighted for all (item 3).**
- **Wrong world:** `grounding.build_concept` takes the set from the card DB's default printing, not the first printing. Verified examples:
  - Rashmi resolves to DSC (Duskmourn) instead of KLD.
  - Meren resolves to TDC instead of C15.
  - 733 of 4,081 commanders are affected.
- **Biased calibration:** the `home_setting` weight of 4.0 was fit only on cards *inside* official precons. There, 299 home-world cards were labeled 171 strong, 114 moderate, 14 weak and **0 none**. The weight sits at the top of the search grid, with a flat curve beyond it.
- **Dominant in real builds:** it supplies 46% (Ygra) and 61% (Eshki) of all resonance score. It credits generic commons and rival factions. For Ygra: Wear Down, Patchwork Banner, Moonstone Eulogist. For Eshki: Focus the Mind, and Monks from other Tarkir clans.
- **Two definitions of "world":** discovery uses *any* printing in the family, resonance uses the *first*. Pipeline F's "from the commander's world" slice is therefore filled with Sol Ring, Arcane Signet and Skullclamp (9 of 9 for Eshki).
- **Family scope is wrong both ways:**
  - Too broad: it folds in Commander products and core sets (FDN covers 189 generic cards).
  - Too narrow: return visits are separate families (KTK, FRF and DTK aren't Tarkir for Eshki).

### Important

**I1. "Verified" evidence overstates what's verified (item 3).**
- **The `rules` channel is a keyword hit, not a mechanical metaphor.** For Ygra, 50 of 51 hits are the word "Food". For Eshki, 12 of 15 are "harmonize".
- **`art_tag` is never filled in Design mode.** The scorer's "art" label can never be confirmed.
- **`lore` is never code-checked.**
- **Yet the scorer is told to "treat it as fact".**
- **Coverage is inflated:** it counts cards whose only evidence is the home world or the creature type, even though type-only is documented as "not a link".

**I2. The art/vibe preference barely reaches selection (item 9).**
- Choosing "drawn to its art or vibe" only changes one sentence of call 1. Claude sees the commander's art and never a candidate's.
- `flavor_eval.art_tag_hits` (Scryfall's community art tags) exists but Design mode never calls it.
- The preference flows only indirectly, through concept words.

**I3. Role-slot comparisons don't compare like with like (item 4).**
- Role cards are never weighed against alternatives that perform the same role. They're simply the Precon builder's picks.
- Theme slots compare across jobs on one total, with no mechanical floor. In practice that rarely hurts: only 3 of 3,404 scores were M ≤ 2 with a high total.
- **Distinctiveness (D) tracks obscurity.** The median EDHREC rank by D is 34, 1,337, 2,710, 3,363, 4,540 and 5,302 for D = 0–5, so D is a hidden inverse-popularity term. Its 10% weight and its correlation with M (0.40) keep it from rewarding useless obscurity.
- **T correlates with M (0.43),** so the scorer's theme judgment isn't independent of power.

**I4. Preferences promote silently (item 10).**
- **Hard preferences** (pets and never cards) are enforced everywhere in code. Sound.
- **Contextual preferences** (why-chips) are scoped per build, and card affinity per commander. No cross-deck leaks found.
- **But global craft lessons promote at 2 commanders, from one chip click each,** with no confirmation, decay or contrary-evidence check.
  - "Cheaper" is inferred automatically from the swap.
  - "Stronger" becomes "takes raw power over on-theme" for **every** deck, including Design mode. The real `memory.json` already holds two "stronger" reasons, both for one commander; one more commander promotes it.
- **The lint lets card and mechanic lessons through,** e.g. "Counterspell is overrated", "instants and flash", "Bloomburrow".
- **Cached revise calls add duplicate lessons.**

**I5. Unpriced cards bypass the price cap (item 7).** 1,124 legal cards have `price_usd` NULL, often because the bulk file picked a future or unpriced printing (Chaos Warp from MBC, 2026-11-09). `card_allowed` and `why_not` treat NULL as $0. Verified.

**I6. The precon inventory is inconsistent, and the 11 audited decks weren't chosen by a rule (item 6).**
- **The counts:**
  - 43 DB ids, including 8 Collector's Edition duplicates;
  - **35** distinct decklists in the DB;
  - **36** including Odds and Ends, which isn't in the DB;
  - **31** = 35 minus the 4 Secret Lair decks. That number appears only in a chat message, never in a repo file.
- **The errors:** `PRECON_RESEARCH.md` says "35 = 34 in our data + Odds and Ends", which is wrong, and contradicts its own 36-row table.
- **The 11 deep-audited decks:** assigned roughly 2 per product line, with no stated criterion. No Edge of Eternities or Secret Lair decks.
- **The calibration holdout** (TMC, Temur Roar, FRC) was picked by rating after the data had been seen.
- **97% of the fixture concept terms are copied word for word from the same decks' audit notes,** so the reported held-out score (0.69) is optimistic.

**I7. Upstream changes would fail silently (item 7).**
- If EDHREC dropped `lift`, it would be read as 0. Pipeline B would empty out and spice scoring would collapse, with no warning.
- There's no stale-cache fallback.
- Precon mode shows no data date.
- The card DB records no build date, so a later ban or Game Changer change goes unnoticed.

**I8. The tests mostly check that the code agrees with itself (item 5).**
- **What the 243 tests are:**
  - 131 plumbing tests against fake Claude replies;
  - 91 rule tests against the real card DB;
  - 20 logic and storage tests;
  - 1 snapshot test.
- **Several only check the code against itself:**
  - the regression snapshot was generated by the same code;
  - the role-slot test asserts the deck equals the function the code calls;
  - flavor tests read back the tuned constants;
  - the Anowon tests encode the development example.
- **No held-out quality test exists.**

### Minor
- **Bracket wording is stricter than the official text:**
  - at bracket 2, extra turns are officially "low quantity, no chaining", yet the code calls them "banned";
  - at bracket 3, only early-game 2-card infinites are officially banned, yet the code bans all;
  - tutor limits are house rules.

  The behaviour is a reasonable precon-style choice, but the reasons shown are misleading.
- **The combo check** doesn't catch an HTML or garbled 200 response. `post_json` misses `ValueError`/`OSError`, so the whole build fails.
- **Revise has no role-swap cap** (curation has 3).
- **The edhrec.py docstring is outdated:** bracket+theme pages are served now.
- **Judge results are gitignored** and its cache doesn't store the prompt, so runs can't be reproduced.

### Confirmed sound
- **Legality:** the DB's 53 Game Changers equal Scryfall `is:gamechanger` exactly, and all 83 cards on Scryfall `banned:commander` are marked illegal. That includes the February 2026 Game Changer update, which added Farewell and Biorhythm and unbanned Biorhythm.
- **EDHREC:** the JSON still has `num_decks`, `potential_decks`, `synergy` and `lift` on all 287 Ygra cardviews. The `/core` and theme subpages, average decks and partner redirects work.
- **Commander Spellbook:** returns the expected shape.
- **The Ygra case study (item 8): it is not just a Food deck.**
  - The identity call writes searches aimed at Ygra's own text: Food and artifact sacrifice costs, artifact-to-graveyard triggers, forage, and "artifact removal now hits creatures".
  - Each Ygra build plays **13–17 cards whose wording Ygra changes**:
    - 3–8 artifact-removal cards that become creature removal;
    - 2–4 artifact sacrifice outlets that now eat creatures;
    - 4–5 artifact-death payoffs that fire on every creature death: Disciple of the Vault, Marionette Master, Viridian Revel.
  - **It also runs 14–21 conventional Food-token makers.** Some of that overlaps, because tokens feed Ygra's counters, but it leans toward a stock Food package.
  - **Missed class:** steal effects ("gain control of target artifact" now steals creatures).

---

## Proposed changes, in priority order

**P1. Protect functions, not cards (C1, I3; items 1, 2, 4).**
- **Role slots keep their counts, but each slot's card becomes replaceable.** A scored candidate replaces the Precon pick for a slot when all of these hold:
  1. Code confirms it truly performs the role. The role pattern must match the rules text with reminder text stripped, so a Treasure-on-hit creature or a cost reducer doesn't count as ramp.
  2. Its mechanics score is at least the Precon pick's. An unscored pick counts as its scored M, or 3.
  3. It has the higher theme score among the qualifying cards.
- **This replaces the blunt 3-swap cap,** and the same rule applies in revise.
- **Board wipes become replaceable the same way** ("a wipe for a wipe").
- **Lands come in phase 2:** on-color nonbasic substitutions of the same land kind or better (an untapped dual for an untapped dual), drawn from home-world or concept lands.

**P2. Fix and split the flavor evidence (C4, I1).**
- **Home world:** use the commander's first real printing, skipping reprint, Commander, Secret Lair and promo set types. Exclude core sets.
- **One definition:** discovery and resonance both use first printings.
- **Separate world from theme:** show "world=" apart from theme evidence. World or type alone never counts as a link, for the scorer or for coverage. Cap world credit.
- **Honest labels:** rename `rules` to `rules_keyword`. Tell the scorer evidence is "a string match on the card", not "fact".
- **Recalibrate** with non-precon cards from the same sets as negatives.

**P3. Make evaluation honest (C2, C3, I8, I6).**
- **Backtest:** stop counting the test deck in `precon_history`. Recompute staples and skeleton per fold. Report the staples-only baseline next to recall. Use k-fold with a confidence interval.
- **Judge:**
  - Use a **fresh held-out panel** of 8 or more commanders absent from prompts, tests, fixtures and backtest decks, with the exclusion list recorded.
  - Freeze the code before judging.
  - Take 3 samples per pair in both orders, and stop counting ties as wins.
  - Remove the "precon is a 3" anchor.
  - Commit the summaries.
- **Docs:**
  - Relabel the README claims and give the inventory numbers everywhere: 35 / 36 / 31 / 43.
  - Describe the tests as "regression and plumbing".

**P4. Preferences that never promote silently (I4).**
- **Suggested, then confirmed:** craft lessons start as "suggested" and promote at 3 or more distinct commanders, with partner order normalized. Only confirmed lessons reach prompts, and the drawer offers Accept and Dismiss, with undo.
- **Contrary evidence:** a swap toward the more expensive card cancels "cheaper".
- **No "stronger" in Design mode:** "stronger" never reaches Design scoring unless the questionnaire agrees.
- **Lint and duplicates:** a stricter lint checks card names, types, keywords and sets at any position. Lessons are de-duplicated per build.

**P5. Data guards (I5, I7, minor).**
- **Prices:** treat a missing price as unknown, rejected under a cap, or take the cheapest priced printing.
- **EDHREC:** a schema-drift warning in the limitations, a stale-cache fallback, and the data date in Precon mode.
- **Card DB:** record the build date and warn after 30 days.
- **Combo check:** catch `ValueError`/`OSError` in `post_json`.
- **Brackets:** reword to "kept out to match WotC precon style".

**P6. Real visual signal for art preferences (I2).**
- **Art tags:** Claude names art tags in call 1, code fetches Scryfall's community art tags (cached), and the `art_tag` channel gets filled.
- **Optional vision pass:** when the player picks "art or vibe", show Claude the art of the top ~12 signature candidates during curation.

## Results after P1–P4 (2026-10-14)

Implemented in commits 634180e (P1), 866e314 (P2), a1dcb3b (P4), 3e8103f, 9a3b32f and a1b562f (P3).

- **Backtest, leak-free:** 42.1% on all 71 precons (was 43.7%), 45.5% ± 3.7 on the held-out third (was 47.3%),
  against a 25.6% staples-only floor.
- **Judge on a held-out panel**, the first run on commanders never used in development
  (`docs/evals/judge-20261014-115431.json`; 3 samples each with the order swapped, code at 3e8103f). It **failed**
  the bar that was set before the run:
  - **Creative wins: 5 of 8**, where 6 were needed. Kozilek and Chatterfang lost on surprise by 1.0–1.3, and Miirym
    on coherence by 0.67, while all three were well ahead on flavor.
  - **Function gap: −0.33**, inside the −0.5 bar. It's no longer equal by construction, since role slots now
    change.
  - **Flavor:** Design is ahead or tied on all 8 (ahead on 6).
  - **Spread across samples:** mostly 0 to 0.5. No pair moved more than 0.94.
- **Reading:** the flavor advantage holds on unseen commanders. The weak spot is that a strongly on-theme list can
  read as predictable (Eldrazi for Kozilek, Squirrels for Chatterfang). That points at distinctiveness within the
  theme, not at function.

## Regression tests to add
- **P1 (functions, not cards):**
  - For Ygra, Nature's Claim (mechanics 4) replaces Putrefy (mechanics 3) in a removal slot.
  - A Treasure-on-hit creature or a cost reducer can't take a ramp slot.
  - Role counts never drop below the skeleton.
  - Revise and curation apply the same per-slot rule.
  - A wipe can replace a wipe.
- **P2 (flavor evidence):**
  - Rashmi's world resolves to KLD.
  - A home-only card (Wear Down for Ygra) and a type-only card aren't on-concept.
  - Pipeline F never labels Sol Ring "from the commander's world".
  - A Foundations (FDN) commander gets no world credit.
- **P3 (evaluation):**
  - The backtest feature excludes the deck under test.
  - A judge verdict with ties doesn't count them as wins.
  - The panel builder rejects commanders found in prompts, fixtures or backtest decks.
- **P4 (preferences):**
  - Two commanders produce a *suggested* lesson that stays out of prompts until confirmed.
  - "A + B" and "B + A" count as one commander.
  - The lint table sends card, mechanic and set lessons to deck scope.
  - A cached revise adds no duplicate lessons.
- **P5 (data guards):**
  - An unpriced card is rejected under a $25 cap.
  - `_parse` against a saved real EDHREC page gives nonzero lift, and stripping lift gives a warning.
  - An HTML combo response yields `COMBO_CHECK_SKIPPED`.

---

## Appendix: precon manifest (2024-10-13 to 2026-10-13)

Totals: 43 DB ids, 35 distinct decklists, 36 including Odds and Ends, 31 excluding Secret Lair. 11 decks deep-audited
(833 cards); 26 in the backtest window (9 holdout, 17 train).

Columns:
- **Deep:** one of the 11 hand-audited decks.
- **Calib:** its role in the flavor calibration.
- **Backtest:** its split in the Precon backtest.

| # | Release | Set | deck_id | Deep | Calib | Backtest |
|---|---|---|---|---|---|---|
| 1 | 2024-12-04 | SLD | 20WaysToWin_SLD | – | – | – |
| 2 | 2025-02-14 | DRC | EternalMight_DRC | – | – | hold |
| 3 | 2025-02-14 | DRC | LivingEnergy_DRC | Y | train | train |
| 4 | 2025-04-11 | TDC | AbzanArmor_TDC | – | – | train |
| 5 | 2025-04-11 | TDC | JeskaiStriker_TDC | – | – | train |
| 6 | 2025-04-11 | TDC | MarduSurge_TDC | – | – | hold |
| 7 | 2025-04-11 | TDC | SultaiArisen_TDC | – | – | train |
| 8 | 2025-04-11 | TDC | TemurRoar_TDC | Y | held-out | train |
| 9 | 2025-05-12 | SLD | EveryoneSInvited_SLD | – | – | – |
| 10 | 2025-06-13 | FIC | CounterBlitzFinalFantasyX_FIC | Y | train | hold |
| 11 | 2025-06-13 | FIC | LimitBreakFinalFantasyVii_FIC | Y | train | train |
| 12 | 2025-06-13 | FIC | RevivalTranceFinalFantasyVi_FIC | – | – | train |
| 13 | 2025-06-13 | FIC | ScionsSpellcraftFinalFantasyXiv_FIC | – | – | hold |
| 14 | 2025-08-01 | EOC | CounterIntelligence_EOC | – | – | train |
| 15 | 2025-08-01 | EOC | WorldShaper_EOC | – | – | train |
| 16 | 2026-01-23 | ECC | BlightCurse_ECC | Y | train | train |
| 17 | 2026-01-23 | ECC | DanceOfTheElements_ECC | – | – | hold |
| 18 | 2026-03-06 | TMC | TurtlePower_TMC | Y | held-out | train |
| 19 | 2026-04-24 | SOC | LoreholdSpirit_SOC | Y | train | train |
| 20 | 2026-04-24 | SOC | PrismariArtistry_SOC | – | – | hold |
| 21 | 2026-04-24 | SOC | QuandrixUnlimited_SOC | – | – | train |
| 22 | 2026-04-24 | SOC | SilverquillInfluence_SOC | – | – | train |
| 23 | 2026-04-24 | SOC | WitherbloomPestilence_SOC | – | – | hold |
| 24 | 2026-05-18 | SLD | GoblinStorm_SLD | – | – | – |
| 25 | 2026-06-26 | MSC | AvengersAssemble_MSC | – | – | train |
| 26 | 2026-06-26 | MSC | DoomPrevails_MSC | Y | train | train |
| 27 | 2026-06-26 | MSC | TheFantasticFour_MSC | – | – | hold |
| 28 | 2026-06-26 | MSC | WakandaForever_MSC | Y | train | train |
| 29 | 2026-08-10 | SLD | HatsuneMiku_SLD | – | – | – |
| 30 | 2026-10-02 | FDC | CallingAllAngels_FDC | – | – | – |
| 31 | 2026-10-02 | FDC | KeenEngineering_FDC | – | – | – |
| 32 | 2026-10-02 | FDC | ReignOfDragons_FDC | Y | train | – |
| 33 | 2026-10-02 | FDC | TramplesaurusRex_FDC | – | – | – |
| 34 | 2026-10-02 | FDC | WretchedRanks_FDC | – | – | – |
| 35 | 2026-10-02 | FRC | MultiverseReforged_FRC | Y | held-out | hold |
| 36 | 2026-09-28 | SLD | Odds and Ends (not in the DB) | – | – | – |

Plus 8 Collector's Edition duplicates (4 FIC, 4 MSC) that repeat regular lists.

Sources for live checks: [WotC brackets update, 2026-02-09](https://magic.wizards.com/en/news/announcements/commander-brackets-beta-update-february-9-2026),
[WotC brackets update, 2025-10-21](https://magic.wizards.com/en/news/announcements/commander-brackets-beta-update-october-21-2025),
[WotC Commander format page](https://magic.wizards.com/en/formats/commander), Scryfall `is:gamechanger` and `banned:commander`,
json.edhrec.com, backend.commanderspellbook.com.
