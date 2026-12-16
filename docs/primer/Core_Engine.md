# Core Engine — Universal Commander Primer v3.1

**Hub file: load it for every build or audit.** Attach one archetype module (spoke) when one exists for the deck. The v2.5 compendium stays in the project as the reference library (full sources, Karsten's caveats, plain-language encyclopedia). Where the two disagree, this file wins.

**Tags.** [T1]–[T9] videos · [K1]–[K3] Karsten · [B1] WotC, Oct 2025 · [B2] WotC, Feb 2026 · [B4] WotC brackets update, Dec 14 2026 (replaces [B3]'s bracket table) · [CR] rules · [S] Scryfall · [E1] EDHREC · [P] project audits · [M] exact math, N = 99 · (h) heuristic: no source gives the number, so test it · WD working definition, Krazy can overrule · (Krazy) Krazy's call · NEW = changed in v3.0. Source list: v2.5 §10.

**Run order.** 1) Set Dials A, B and C, and attach a module if there is one. 2) Write the target sheet: Base Skeleton (B1), then profile values (A2), bracket shifts (A3), commander adjustments (A1) and module overrides, then clamp everything to floors and hard limits. 3) Tag every card with Part B. 4) Measure. 5) Sign off (A5).

**Precedence.** Hard limits (deck legality, card text, bracket restrictions) > Part B tagging rules > module > dials > Base Skeleton. When two dials touch the same number, add their shifts.

**Defaults.** Profile P1 at Bracket 3 (Clash) reproduces v2.5's targets exactly. Tagging changes are marked NEW.

**Baseline vs. rule.** A baseline is a sensible starting number; move off it with a reason a dial or module can name. A rule comes from the format, the card text or the bracket, and doesn't bend. Card examples show a role; they aren't automatic recommendations for every deck or color identity.

---

# PART A — DIALS (set all three before any audit)

## A1. Dial A — Commander cost and role

**Ramp ladder**: the mana you aim to have each turn. Ramp skips the commander's own cost [T5].

| Commander MV | Ladder | How it plays | Commander-MV cap | Karsten's model: lands + 2-MV rocks [K1] |
| :--- | :--- | :--- | :--- | :---: |
| ≤3, green | **1 → 3** | 1-mana ramp T1, 3 mana T2, commander T2 [T5]. With 6–8 one-mana ramp pieces, you hold one in your first 8 cards 40–50% of the time [M], so treat T2 as the upside line, not the plan. 2-MV land ramp and dorks count as early ramp (WD); no 2-MV rocks (settled) | 2-cost: 2-drops 11–13. 3-cost: 3-drops 9–11 | 42 + 0 |
| ≤3, non-green, **Option A (default)** | **Double-Spell** | Commander on curve off lands (T2 or T3), then two spells a turn. Ramp is Sol Ring and other 1-mana ramp only; no 2-MV rocks (settled [K1][T5]). The ramp target drops to those cards, and lands come from Karsten's formula (≈38.5–39 with 6–8 cheap spells) [K2][M] | same | 42 + 0 |
| ≤3, non-green, **Option B (Krazy; overrides Karsten)** | **3 → 4 → 6** | Commander T3, then a 2-MV rock plus a 2-drop T4, 6 mana T5. Use it only with a reason Karsten's model can't see [K1]: three or more colors that need rock fixing, artifact synergy (the rocks are enablers), or a commander ability or sink that wants 6 mana by T5. Ramp 8–10; lands by formula | same | — |
| 4 | **2 → 4** | 2-MV ramp T2, commander T3. Doing it reliably takes 14–15 two-mana ramp pieces, or about 10 plus a mulligan for one [T2] | 4-drops 5–7, then trim 5s [T2][T6] | 39 + 7 |
| 5 | **1-3-5** or **3 → 5** | 1-mana source T1, 3-MV ramp T2, commander T3 [T5]; or 3-MV ramp T3, commander T4 [T6] | 5-drops 2–3 [T2] | 39 + 8 |
| 6+ | **2-4-6** | 2-MV ramp T2, 4 mana T3, commander T4 [T5] | 6-drops weaker than the commander: 2–3 in all [T1][T5] | 38 + 9 |

**Role: how much the deck depends on the commander** [T1][T4][T5]. This sets the protection base.

| Role | Means | Protection and recursion base |
| :--- | :--- | :---: |
| Accelerator | Speeds the deck up; the 99 still wins if it dies 2–3 times | 4–6 |
| Payoff / Finisher | Build first, cast it to close; needs strong early setup and draw that works without it | 6–10 (WD) |
| Core Engine | The deck revolves around it staying in play | 10–12 (h), plus backup engines in the 99 |

**Commander job** [T2]: Enabler → fill with payoffs. Payoff → fill with enablers. Enhancer or multiplier → fill with enablers; start near 3 enablers per payoff [P] and watch the enhancer count [T2]. Doubling zero is zero.

**Commander Role Overlap Rule** (h):
- **Trigger (WD):** the commander does a vegetable category's job by itself every turn cycle it's in play, starting the turn it lands: draws a card each turn, ramps each turn, removes a permanent each turn. Conditional or once-only effects don't qualify.
- **Shift:** count the commander as 1 card of that category (2 if it does the job twice a cycle). Cut that many from the category and move the slots to Protection.
- **Floors still hold in the 99:** card advantage ≥10, ramp ≥8, targeted disruption ≥9. Lands never shift: a commander that ramps is ramp, not a land.
- **Guard:** re-run Stress Test 3 (commander dies 2–3 times). If the 99 no longer functions, undo the shift or re-dial the commander as a Core Engine.

## A2. Dial B — Structural profile

Pick the profile by how the deck wins and what its curve looks like, not by its theme's name. If a deck straddles two, use the win-plan profile for curve and closing and the engine profile for ramp and card advantage. When in doubt, use P1 (h).

| Profile | Archetypes it covers |
| :--- | :--- |
| **P1 Midrange / Synergy Engine** (default) | Aristocrats, Tokens, +1/+1 Counters, Typal, Blink/ETB, Artifacts, Enchantress, Reanimator (value), Graveyard value, Lifegain, Theft, Clones/Copy |
| **P2 Low-Curve Aggro / Burn / Group Slug** | Go-wide aggro, Burn and pingers, Group slug, Extra combats, Infect/Poison |
| **P3 Big Mana / Landfall / Battlecruiser** | Landfall, Lands matter, Ramp into big spells, Big creatures (Dragons, Eldrazi), X-spells, Superfriends |
| **P4 Spellslinger / Storm** | Spellslinger (magecraft, prowess), Storm, Wheels, Copy spells |
| **P5 Control / Stax / Pillowfort** | Draw-go control, Stax, Pillowfort, Group hug and politics, Mill |
| **P6 Voltron** | Commander damage, Equipment, Auras |
| **P7 Turbo / Dedicated Combo** | Two- and three-card combo decks, Turbo reanimator |

**Profile targets at Bracket 3 (Clash).** Dial C shifts them afterwards. P1 is v2.5 exactly; every other number is (h) unless tagged.

| Subcategory | P1 Midrange | P2 Low-curve | P3 Big Mana | P4 Spells | P5 Control | P6 Voltron | P7 Combo |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Avg MV, nonland | 2.8–3.2 (TCZ ≈3.0 [T2][M]) | ≤2.5 | 3.3–3.8 | 2.4–2.8 | 2.8–3.3 | 2.6–3.0 | ≤2.4 |
| Lands, effective (Karsten's formula at that average [K2][M]) | 38 (formula 37.5) | ≈35 | ≈39, +1–3 for landfall | ≈34 | ≈38 | ≈36.5 | ≈32 |
| Land floor, effective | 36.5 (Krazy) | 34 | 37 | 34 | 36.5 | 36.5 | 32, B4 only |
| Ramp, normal | 10–12 | 6–8 | 12–15 | 8–10 | 10–12 | 8–10 | 10–14 |
| ↳ early, 1–2 MV (floor) | 8 | 5 | 8 | 6 | 7 | 7 | 10 |
| ↳ scaling, 3+ MV | 2–4 | 0–1 | 4–7 | 1–2 | 2–4 | 1–2 | 0–2 |
| Explosive ramp, in the Plan | 3–4 [T1] | 1–2 | 4–6 | 3–4 | 2–3 | 1–2 | 4–6 |
| Card advantage | 12+; 12–15+ for weak or multi-piece engines | 12 | 12–15 | 15+ | 12–15 | 12 | 12, plus tutors |
| ↳ engine / board-independent / rebuild | 5–6 / 3–4 / 2–3 | 6–8 / 3–4 / 0–1 | 4–5 / 4–5 / 2–3 | 6–8 / 4–5 / 1–2 | 3–4 / 5–7 / 2–3 | 4–5 / 4–5 / 2–3 | 4–6 / 5–7 / 1–2 |
| ↳ at ≤3 MV / at 4+ MV | ≈8 / ≈4 [T1][T3] | 10 / 2 | 7 / 5 | 10 / 3 | 8 / 5 | 9 / 3 | 10 / 2 |
| Targeted disruption | 10–12 | 8–10 | 9–11 | 12–15 | 14–18 | 8–10 | 8–10 |
| ↳ instant speed | ≥60–70% | ≥60% | ≥60% | ≥80% | ≥80% | ≥60% | ≥80% |
| ↳ at 1–2 MV | ≥50% | ≥70% | ≥40% | ≥60% | ≥50% | ≥60% | ≥70% |
| ↳ catch-alls at 3–4 MV, max | 3–4 | 2 | 5 | 3 | 5 | 3 | 2 |
| ↳ artifact/enchantment answers, min | 4 | 3 | 4 | 4 | 5 | 4 | 3 |
| Mass disruption | 6 | 3–4 | 6 | 5 | 8–10 | 4–5 | 3–5 |
| ↳ real resets (of them at ≤4 MV) | 2–4 (1–2) | 1–2, one-sided (1) | 2–4 (1) | 2–3 (1–2) | 3–5 (2) | 1–2, one-sided or protected (1) | 1–2 (1) |
| Plan | 30 [T2] | 30 | 30 | 30 | 24 [T1][T3] | 30 | 24–30 |
| Protection shift, on the Dial A base | 0 | −1 | 0 | +1 | 0 | +3 | +2 |
| Ways to close (Dial C shifts) | 7–8 | 10–12 | 7–8 | 7–8 | 6–8 | 7–8 | 6–8, tutors included |
| ↳ team-wide, min | 4–5 | 6 | 4–5 | 3 | 3 | 0–2 (one big threat) | — |
| Share of nonland cards at 0–2 MV | 43–49% [T2][K1][M] | ≥55% | ≥35% | ≥55% | ≥45% | ≥50% | ≥60% |
| Cards at 3–4 MV, max | 30 | 20 | 30 | 22 | 30 | 24 | 16 |
| Cap at 4 / 5 / 6+ MV | 12 / 7 / 3–5 | 6 / 3 / 0–2 | 14 / 10 / 6–10 [K1] | 8 / 4 / 2–4 | 12 / 7 / 3–5 | 8 / 4 / 1–3 | 5 / 2 / 0–2 |
| Proactive 1–2 MV plays, min | 12–14 | 16 | 12–14 | 12–14 | 10–12 | 12–14 | 14–16 |

- **Two-job cards needed** = the sum of your dialed land, ramp, card advantage, targeted, mass and Plan targets − 100, plus 1 if the commander isn't a plan card [M]. At each profile's midpoints: P1 8–9, P2 none (3–4 slots spare), P3 ≈12, P4 ≈7, P5 ≈12, P6 ≈1, P7 none (≈4 spare).
- 4-MV and 5-MV caps sit at TCZ's baseline + 2, because 3+ over baseline is "crowded" (B8) [T2]. For a commander's own cost, the commander-MV cap (A1) replaces these.

## A3. Dial C — Bracket and target win turn

WotC redefined the brackets on Dec 14, 2026 [B4]. They are still in beta, and WotC calls them descriptions of expectations, not rules. This primer treats the deck-building limits as hard.

| | B1 Exhibition | B2 Battlecruiser (was Core) | B3 Clash (was Upgraded) | B4 High-Power (new) |
| :--- | :---: | :---: | :---: | :---: |
| WotC: turns of setup before anyone loses [B4] | ≈9 | ≈8 | ≈7 | ≈5 |
| Target win turn | 10+ (Krazy) | 8–10 (Krazy) | 7–8 (WD: Krazy set 6–8; WotC moved Clash to ≈7 on Dec 14) | 4–6 (Krazy) |
| Game Changers [B4] | 0 (a thematic one by table agreement [B1]) | 0 | ≤3, none from Permanent Fast Mana | ≤6, ≤3 from Permanent Fast Mana |
| Two-card combos [B4] | no | no | no (the old "not before T6" allowance is gone) | allowed |
| Extra turns [B4] | no intent to take multiple | no intent to take multiple | no intent to take multiple | allowed |
| Mass land denial [B4] | no | no | no | no |
| **SMOOTHNESS: lands, card advantage, color sources, curve shape** | Dial B | Dial B | Dial B | Dial B |
| **POWER: explosive ramp** (P1 base; add the profile's shift, never below 0) | 0–1 (h) | ≈2 [T1] | 3–4 [T1] | 4–6 (h) |
| Targeted disruption, shift [M] | −1 | −1 | 0 | +3 |
| ↳ instant speed, min (h) | 50% | 60% | 60–70% | 75% |
| Mass disruption, shift (h) | −2 | −1 | 0 | +1 |
| Protection, shift (h; never below 2) | −2 | −1 | 0 | +2 |
| Ways to close [M] | 5–6 | 6–7 | 7–8 | 9–11 |
| Tutors, Game Changer tutors included (h) | 0–1 | 0–2 | 1–3 | 3–6 |
| Curve shift: 6+ cap / avg MV / 0–2 MV share (h) | +2 / +0.2 / −3 pts | +1 / +0.1 / −2 pts | 0 | −1 / −0.3 / +5 pts |

**Where the numbers come from**
- **Targeted shift [M]:** the smallest count giving ≥80% to hold an answer two turns before the bracket's setup turn (cards seen = 7 + turn): B1 11 (by T7), B2 11 (by T6), B3 12 (by T5, matching TCZ's 12 [T2]), B4 15 (by T3). Shifts are taken against B3, so P1 keeps v2.5's 10–12.
- **Ways to close [M]:** the smallest count giving ≥80% to see one by the target win turn, with v2.5's draw assumption (18 cards by T7, 25 by T10): T10 → 6, T9 → 6–7, T7 → 8 (81.2%), T5 → 11.
- **Real resets don't scale down.** 2–4 is sourced across four videos [T1][T3][T4][T9], and a go-wide board can bury you at any bracket; the rest of mass disruption scales.
- **Smoothness doesn't move with the bracket.** Karsten's land formula depends on your curve and cheap spells, not your bracket [K2].
- **Profiles and brackets that clash:** P7 needs two-card combos, so below B4 it's limited to 3+-card combos that respect the bracket's turns. P5's heavy stax pieces are mostly Disruption Game Changers (0 allowed in B1–B2), and mass land denial is off everywhere below B5 [B4].

## A4. Double-dipping (overlap)

**General rules (v2.5):** a card counts in every category whose job it reliably does, across categories, but never twice inside disruption [T2]; a land that's also removal counts in both. When a card's second job is unreliable, classify it by the job it most reliably performs. MDFCs count fully as a land and as their spell [T2]. Counterspells count as targeted disruption and protection. Teferi's Protection counts as mass disruption and protection [T2]. Modal and overload spells count once, under the mode you cast most [T2].

**The double-dip test (WD):** would the card do both jobs in most games? If one job needs a rare board state, count it once.

| Profile | Counts twice | What it buys (h) |
| :--- | :--- | :--- |
| P2 | A burn spell that can hit players ("any target," like Lightning Bolt [S]) = targeted disruption + way to close. Repeatable damage to each opponent = way to close + engine | With average MV ≤2.5 and ≥10 ways to close (79.9% to see one by T5 [M]): early-ramp floor 8 → 5, lands to the formula (floor 34), real resets 1–2 one-sided, 6+ cap 0–2 |
| P3 | Land ramp = ramp + landfall enabler. Explosive ramp = ramp + Plan enabler | Plan room for haymakers |
| P4 | Counterspell = targeted + protection. Ritual = explosive ramp + spell-count enabler. Cantrip = proactive play + enabler, never card advantage | Land floor 34, because cantrips count as cheap spells in Karsten's formula [K2] |
| P5 | Tax or pillowfort piece = mass disruption + protection of your life total. Counterspell = targeted + protection | Plan can drop to 24 [T1][T3] |
| P6 | Equipment or aura granting hexproof, indestructible or ward = protection + Plan enabler. Evasion granter = way to close | Protection +3 without losing plan slots |
| P7 | Tutor that finds a combo piece = way to close (B7). Counterspell = targeted + protection | Plan 24–30 |

## A5. Audit sign-off: ceiling vs. failure mode

Mark every metric **ON** (inside its dialed target), **LOW** or **HIGH**. Then run each LOW or HIGH through three steps:

1. **Intentional modifier or unintended leak?** It's intentional only if a dial, the module or the Role Overlap Rule explains its direction and size; name which one. Otherwise it's a leak.
2. **Predict the failure mode.** Name the game state that punishes it, tied to a stress test (B10) or the bracket's turns, with odds where the math allows. Example: 9 targeted pieces at B3 hold an answer by T5 in 70.4% of games, against 80.8% with 12 [M], so an unanswered T4 engine runs away before your T7 close.
3. **Accidental up-shift check (B1–B3).** It's an up-shift if any power number exceeds its bracket dial, or if the Turn 7 goldfish wins 2+ turns before the bracket's setup turns (B1 ≈9, B2 ≈8, B3 ≈7) [B4]. Fix it by trading power cards for smoothness or flavor cards, or by moving the deck up a bracket.

**Hard limits are binary:** deck legality (100 cards, singleton, color identity, banned list) and the bracket's restrictions (A3). A violation can't be intentional.

| Verdict | When |
| :--- | :--- |
| **SIGNED OFF** | No leaks, no violations |
| **SIGNED OFF WITH WATCH ITEMS** | Only intentional deviations, each with its failure mode logged, or HIGH leaks |
| **SIGNED OFF BY THE PLAYER** | Everything that would block was kept on purpose by the player, at a number they saw. Deck legality and unresolved cards can't be kept |
| **NOT SIGNED OFF** | Any LOW leak, any up-shift, any unresolved card, or any hard-limit violation |

Changed in v3.1 (Krazy, 2026-12-16): a LOW above its floor used to fall between two verdicts. Now any LOW leak blocks until it's fixed, explained by a dial, module or the Role Overlap Rule, or kept on purpose by the player.

## A6. Floors and minimums (new in v3.1)

One list, so no audit has to guess. No dial takes a number below these.

| Floor | Value |
| :--- | :--- |
| Effective lands, P1 / P2 / P3 / P4 / P5 / P6 / P7 | 36.5 / 34 / 37 / 34 / 36.5 / 36.5 / 32 |
| Early ramp, P1 / P2 / P3 / P4 / P5 / P6 / P7 | 8 / 5 / 8 / 6 / 7 / 7 / 10 |
| The 99 under the Role Overlap Rule: card advantage / ramp / targeted | 10 / 8 / 9 |
| Artifact and enchantment answers, P1 / P2 / P3 / P4 / P5 / P6 / P7 | 4 / 3 / 4 / 4 / 5 / 4 / 3 |
| Graveyard hate / land destruction | 1 / 1 |
| Plan cards | 24 |
| Finishers | 2 |
| Protection, at any bracket | 2 |
| Real resets, P1 / P2 / P3 / P4 / P5 / P6 / P7 | 2 / 1 / 2 / 2 / 3 / 1 / 1 |
| Module buckets | Each module's own floor column |

---

# PART B — COUNTING RULEBOOK

v2.5's rules, reorganized. Unchanged unless marked NEW.

## B1. Base skeleton (P1 at B3)

| Category | Target | Sources and notes |
| :--- | :--- | :--- |
| Lands | 38; 36.5–37 effective only with extra cheap ramp/draw; never below 36.5 effective (Krazy) | 38 [T1][T2][T3][T9]; 36–37 [T6]; 37+ [T7]. TCZ ran Karsten's math (≈43 by their reading) and chose 38, calling it greedy, because of the free mulligan, casual tables and heavy ramp and draw; the host's 25 decks average ≈37.5 counting MDFCs [T2]. Karsten's formula gives ≈37.5 at average MV 3.0 with 12 cheap ramp/draw spells, ±3 [K2][M]; his model's floor is 37 [K1] |
| Ramp | 10–12 | 10, up to 12 [T2]; at least 10 [T1][T9]; 11 [T3]. Karsten's model ran 8–10 rocks for 4- to 6-cost commanders [K1] |
| Card advantage | 12+; 12–15+ for weak or multi-piece engines | 12 minimum [T1][T2]; 12 [T3]; 10+ [T9]. The lower your card quality, the more quantity you need [T2]; 12–15+ is (h) |
| Targeted disruption | 12 (10–12) | 12 [T2]; about 10 [T1]; 8 [T3]; 10+ [T9]; 10–15 with protection [T7] |
| Mass disruption | 6, including 2–4 real resets | 6 [T2]. Resets: 2–4 [T1]; 3 [T3]; 2, raised to 4 after testing [T4]; 2+, one-sided if possible [T9]. Only 2–3 creature wipes; 1–2 resets at ≤4 MV (h) |
| Plan | 30 (24–30) | 30 [T2]; 24 [T1][T3]. Enablers, payoffs, enhancers; the commander can count as one |
| ↳ Protection & recursion | 6–10, scaled by role (A1) | 4 pieces → 69%, 8 → 91% to hold one by T10 with steady draw [T9][M] |
| ↳ Mana sinks | 3–4 (h) | Repeatable ways to spend 10+ mana late. Commander tax is a built-in sink |
| ↳ Finishers / ways to close | 3–4 (floor 2) / 7–8, 4–5 of them team-wide | [T1][T3][T7] / (h); EDHREC asks for ≥7 [E1] |

- **108-card overflow** [T2][M]: 38 + 12 + 10 + 12 + 6 + 30 = 108, so ≥8 cards must do two jobs (9 if the commander isn't a plan card). At the top of every range (38 + 12 + 15 + 12 + 6 + 30 = 113), 13–14. Decide which cards double up before you cut.
- **Vegetables and theme slots** [M]: TCZ: commander 1 + lands 38 + card advantage 12 + ramp 10 + disruption 18 (12 + 6) = 79, leaving 21 theme slots; Plan 30 from ≈9 overlaps [T2]. Seven-step video: 1 + 38 + 12 + 10 (+2–4 explosive, riding in the theme) + 12–14 (≈10 spot + 2–4 wipes) = 73–75, leaving 25–27; Patch 2 rounds that to 24–26; Plan 30+ from 3–5 overlaps [T1].
- **Where to recover slots** [T2]: MDFCs (Sink into Stupor: land + bounce; Witch Enchanter: land + artifact/enchantment removal [S]); utility lands (Demolition Field: land destruction; Bojuka Bog: graveyard hate, enters tapped so it uses tapland budget [S]); interaction that fits the plan (Reclamation Sage in an Elf deck; Insidious Fungus [S]).

## B2. Lands and mana base

**Effective lands** (Karsten's weighting [K2]):

| Card | Counts as |
| :--- | :---: |
| Real land, tapped or untapped (WD: a tapland still counts 1.0; the tapland budget covers the lost tempo) | 1.0 |
| Bolt MDFC: pay 3 life to enter untapped (WD: "untapped" goes by how the card enters, not its rarity) | 0.75 |
| Tapped MDFC | 0.40 |
| One-mana landcycler (Karsten files it as cheap draw; track it separately) | 0 |

- Karsten found non-mythic MDFCs worth 0.38 of a land and mythic ones 0.74, because the mythics could enter untapped; 0.40 and 0.75 round those [K2].
- **Floor 36.5 effective** for P1 (profile floors in A2): 36 real lands alone fail; 36 + one bolt MDFC (36.75) or 35 + two (36.5) pass.
- **Karsten's formula:** lands ≈ 31.42 + 3.13 × average nonland MV − 0.28 × cheap draw/ramp spells (MV ≤2, cantrips and landcyclers included), good to ±3 [K2]. What 36.5 asks: at average MV 3.0, about 15 cheap spells; at 2.8, about 13 [K2][M]. "Extra" cheap ramp/draw (WD): 38 lands with 10 cheap spells, 37 with 14, 36.5 with 15, at average MV 3.0. The raw formula reaches 36 at 17; the primer stops at 36.5.
- **MDFCs:** early they make land drops; late they're spells instead of dead lands. Treat one as a land when your hand needs mana and as a spell when you're flush. Run 2–4 as part of the land package (h); with more than two, add a real land. TCZ counts them as full lands (35 lands + 2 MDFCs ≈ 37.5) [T2]; three are worth ≈1.5–2 lands [K2]. Land drops come first: with 2–3 lands and no 1-drop in hand, play the MDFC tapped on T1. If the deck keeps missing land drops, add real lands, not MDFCs [T2].
- **Landcyclers** (Troll of Khazad-dûm [S]) are spells: they take a spell slot and cost mana before they find a land. Track them apart from lands when judging opening hands [T2].

**Taplands.** Guaranteed taplands ≤4 (h): tapped MDFCs, surveil lands, Triomes, Thriving lands, Gates, Bojuka Bog. On T1 with no 1-drop in hand, a tapland costs nothing [T2]; the damage is several arriving T2–4. Karsten's models treat every land as untapped, so real decks with taplands do a little worse than his numbers [K1].

| Enters untapped when… [S] | Cycles |
| :--- | :--- |
| Always | Fetchlands (fetch a shock or basic), painlands, Pathways (one color, chosen as played), Verge lands (first color always; the second needs a land with one of its named basic types) |
| You pay 2 life | Shocklands |
| You control ≤2 other lands (T1–3) | Fast lands |
| You have 2+ opponents | Bond lands |
| You control a land of a named type (usually T2+) | Check lands |
| You control 2+ basics (T3+) | Battle lands |
| You control 2+ other lands (tapped T1–2) | Slow lands |
| Always, but filtering needs another colored source | Filter lands (double pips from T3) |
| Never: count toward the ≤4 budget | Surveil lands, Triomes, Thriving lands, Gates |

- Don't strip your basics: check lands, battle lands, Verge lands, fetches and basic-land ramp need them.
- **Colorless utility lands:** ≤3–4 in two colors, ≤1–2 in three or more, no cap in mono-color (Krazy) (h). Bojuka Bog makes black, so it isn't colorless. In three or more colors, land-slot land destruction can fill the whole cap.

**Color sources** (Karsten's 99-card numbers: about 90% to cast on curve once land drops are hit; the free mulligan and T1 draw are built in) [K3]:

| Cost (turn) | Sources | Cost (turn) | Sources | Cost (turn) | Sources |
| :--- | :---: | :--- | :---: | :--- | :---: |
| C (T1) | 19 | CC (T2) | 30 | CCC (T3) | 36 |
| 1C (T2) | 19 | 1CC (T3) | 28 | 1CCC (T4) | 33 |
| 2C (T3) | 18 | 2CC (T4) | 26 | 2CCC (T5) | 30 |
| 3C (T4) | 16 | 3CC (T5) | 23 | 3CCC (T6) | 28 |
| 4C (T5) | 15 | 4CC (T6) | 22 | CCCC (T4) | 39 |
| 5C (T6) | 14 | 5CC (T7) | 20 | 1CCCC (T5) | 36 |

- C = one mana of the color in question. 22–26 sources cover double pips only from T4–6. In three colors, treat triple pips as T5–6 plays unless the mana leans hard that way or has global fixers: Chromatic Lantern fixes every color; Yavimaya, Cradle of Growth and Urborg, Tomb of Yawgmoth fix only green and black [S].
- Count every source: lands, rocks and dorks. Split basics by colored pips, weighting the cards you need early and the commander's own cost most.

## B3. Ramp

- **Counts:** mana rocks, mana dorks, and spells that put extra lands into play. **Doesn't count:** a land spell that only makes up for a missed land drop [T2].
- **NEW: tiers by effective MV (Krazy's spec).** Early = effective MV 1–2. Scaling = effective MV 3+. This replaces v2.5's "taps for 3+" test for scaling ramp. Never count scaling ramp toward T1–3 odds.
- **NEW: explosive ramp (strict WD).** Either (a) a one-shot burst: rituals, Treasure bursts; or (b) a permanent whose output grows with the board or the game state, with no fixed cap: Cabal Coffers (per Swamp), Gaea's Cradle (per creature), Smothering Tithe (per opponent's draw), Pitiless Plunderer (per death), Kami of Whispered Hopes (X = its power), Gyre Sage (per counter) [S]. Fixed output is never explosive, however large: Incubation Druid (1 mana, or 3 with a counter) is 2-MV early ramp; Gilded Lotus (3) is 5-MV scaling ramp [S]. Explosive ramp sits in the Plan, on top of normal ramp, never inside it [T1][P].
- **Lands before rocks:** if you miss land drops, Rampant Growth stops being ramp; it's a land that cost 2 mana. Hit your land count first, then tune ramp [T2].
- **Cheaper ramp is better:** 1-MV beats 2-MV beats 3-MV [T1]. Swapping 3- and 4-MV ramp for 2-MV ramp speeds a deck up [T6], except where the ladder calls for 3 or 4 (5- and 6-cost commanders) [T5][T6].
- Land ramp (Nature's Lore, Three Visits, Farseek) survives board wipes better than rock or dork ramp [T2]. Dorks smooth T1–2 and carry counters later, but die to wipes.
- **Effective MV, activations included** [S]: Wayfarer's Bauble costs 1 but needs 2 more to ramp, so it's 2-MV ramp and goes in the 2-MV bar of the curve chart (Krazy). Crowded Crypt is a 3-MV rock; its Zombie ability costs 6 more and sacrifices it, so it's a one-time late play, not a repeatable mana sink.
- **Odds** [T2][M]: 10 ramp → 53.7% in the opening hand, 63.3% by T2, and 78.6% within your first two sevens if you'd ship any seven without one. 12 → 70.4% by T2. 14–15 → 76.2–78.7% by T2. An early-ramp floor of 8 → 54.7% by T2, 70.4% with the mulligan.
- **Bracket:** Smothering Tithe is a Game Changer (Resource Advantage). Mana Vault, Grim Monolith, Ancient Tomb and Gaea's Cradle are Permanent Fast Mana Game Changers, so they're out of B1–B3 entirely [B4][S]. Sol Ring isn't a Game Changer [B4].

## B4. Card advantage

- **Counts** only when one card nets more than one playable card. Call the category card advantage, not card draw [T1][T2][T3].
- **Never counts** [T2]: cantrips and selection (Ponder; Mind Stone, which is ramp that later replaces itself; Sensei's Divining Top); card-negative looting (Faithless Looting draws two, discards two); draw enhancers (Teferi's Ageless Insight draws nothing alone → Plan enhancer); a tutor (one card for one). Conditional draw (Sylvan Library) counts only if you'll actually pay the life.
- **Self-mill:** only in decks that reliably cast from the graveyard (Karador, Muldrotha), and then at most 2/3 of a slot, or 0 until playtesting proves it. It can't make land drops unless the commander plays lands from the graveyard: Muldrotha can, Karador can't [T2][S].
- **Recursion** counts only at net +1: repeatable, or a one-shot that returns 2+ cards. A one-shot that returns one card nets nothing; it lives in the Plan, under protection and rebuild [P]. A one-shot Regrowth trades one card for one.
- **Broad counting:** some sources also count filtering, recursion and tokens [T4][T7]. Credit those as a bonus on top of 12 strict cards. A looter is selection.
- **Buckets** (P1): engine draw 5–6 (rewards doing the deck's thing); board-independent 3–4 (enchantments, instant-speed burst draw, Monarch/Initiative, tax draw); graveyard rebuild 2–3 (net +1 recursion only). Twelve draw cards that all need creatures in play still run dry after a wipe.
- **Curve, 2:1 cheap to explosive** [T1][T3]: about 8 at ≤3 MV (cheap burst draw, or engines drawing about a card a turn) and 4 at 4+ MV (explosive draw for 5–6+ cards). [T3] draws the line one step higher (8 at ≤4, 4 at 5+); in both videos the line sat just under that deck's commander cost.
- **Keep the engine in your own hands** (h): ≥60–70% of your early ramp, your card draw and your enablers must work off your own actions, not opponents'. Check each of the three groups on its own (WD). Rhystic Study and Smothering Tithe pay off only when opponents act, and opponents decide how much.
- **Quality vs. quantity:** the weaker, jankier or more multi-piece your engine, the more raw card advantage it takes: 12–15+ (h) [T2].
- **Bracket:** Rhystic Study and Smothering Tithe are Game Changers (Resource Advantage) [B4][S].

## B5. Disruption

**Card-parity test** [T2]: one card spent to answer one opposing card leaves you behind the two opponents you didn't touch. That trade is fine when the answer is efficient and stops a bigger problem. Mass disruption makes your one card cost every opponent, or most of the table, something.

**Targeted disruption** (one card answers one or two opposing pieces):
- **Counts:** spot removal and counterspells; bounce; phasing out an opponent's permanent (March of Swirling Mist); land destruction (Wasteland, Demolition Field); targeted graveyard hate on one card or one player's graveyard (Scavenging Ooze, Bojuka Bog) [T2][S]. TCZ files Bog as mass; this primer counts it as targeted (Krazy, Patch 3).
- **Priorities:** 1–2 MV instants that handle several permanent types; exile > destroy > bounce. Cover creatures, artifacts, enchantments, planeswalkers and lands, plus 1–2 graveyard answers and a way past hexproof or indestructible [T6][T7]. In blue, counterspells answer any card type before it lands [T6]. MDFC lands keep the count high painlessly.
- **Minimums inside the count** (P1, h): 60–70% instant speed (a land you activate counts; Bojuka Bog doesn't, since it works only as you play it); ≥4 answers to artifacts or enchantments; 1–2 land destruction, preferably in land slots; 1–2 graveyard hate, at least one instant-speed or in a land slot; ≥50% at 1–2 MV; ≤3–4 catch-alls at 3–4 MV.

**Mass disruption** (one card disrupts the whole table at card parity or better):
- **Counts:** board wipes of any kind; emptying every opponent's graveyard (Soul-Guide Lantern); goad (Disrupt Decorum); fogs; stax and tax pieces that restrict opponents on their own turns (Propaganda, Collector Ouphe); turn-blanking (Teferi's Protection); one card that answers a permanent from each opponent (Grasp of Fate) [T2].
- **NEW (strict WD): Silence effects are protection, not mass disruption.** A card that only stops opponents casting spells or activating abilities during your turn (Grand Abolisher, Kutzil, Malamet Exemplar, Silence [S]) guards your turn and sets back nobody's own turn. File it under Protection, layer 1.
- **Doesn't count:** killing or countering one thing; cards that only protect your side (Heroic Intervention, Snakeskin Veil → Plan enablers) [T2].
- **Diversify the 6** [T2]: only 2–3 creature wipes, ideally one-sided; 2–4 real resets in all [T1][T3][T9]; mix in artifact/enchantment wipes (Bane of Progress), mass graveyard hate, goad, fogs, stax and tax, turn-blanking. Every deck needs a reset: one go-wide or aggro deck can out-race you before your engine pays off.
- **Real reset (WD):** clears the creatures off opponents' boards, so whoever got ahead starts over. Goad, fogs and tax pieces don't count, because the creatures are still there next turn. Keep 1–2 at ≤4 MV (h).
- **No double-counting:** a modal or overload spell counts once inside disruption, under the mode you cast most. TCZ files Vandalblast and Cyclonic Rift as mass; Galadriel's Dismissal also counts once [T2].
- **Bracket:** Cyclonic Rift, Farewell and Teferi's Protection are Game Changers (Disruption) [B4][S]. Sunfall and Toxic Deluge aren't [S].

## B6. Protection (Plan cards, never disruption [T2])

- **Four layers:** (1) stack answers: counterspells, and NEW, Silence effects; (2) instant board protection: phasing > indestructible; (3) on-board shields: hexproof, ward, shield counters; (4) death or counter insurance: bank resources, recur the board, punish whoever wiped it.
- **What each layer misses** [S]: indestructible stops destroy and damage, not -X/-X (Toxic Deluge), exile, bounce or sacrifice. Phasing dodges nearly every wipe, including -X/-X, mass exile (Farewell, Sunfall) and mass bounce (Cyclonic Rift), but phased-out creatures can't block, and it doesn't stop a combo, a drain or attacks on your life total. Teferi's Protection also locks your life total.
- **Counts:** anything that gives your side hexproof, ward, indestructible or phasing; recursion shares these slots. **Counts twice:** counterspells (also targeted disruption); Teferi's Protection (also mass disruption) [T2].
- **How many:** the Dial A role base (Accelerator 4–6, Payoff 6–10 WD, Core Engine 10–12) plus the profile and bracket shifts. Between them, cover destroy, -X/-X, exile and bounce. ≥70% at 0–3 MV, free or convoke (h).
- **Blind spots** (h): name the 1–2 kinds of wipe or hate that get past your deck's natural resilience, then dedicate 3–5 protection and counterspell slots to them where your colors allow (Krazy). Usual suspects: mass exile, mass bounce, -X/-X. Aristocrats profit from destroy and -X/-X wipes, so exile and bounce are theirs. These slots come out of the protection and disruption counts; they aren't extra (WD). Blue and white can reach 3–5; other colors lean on layer 4 and board-independent draw.
- **Color toolkits** [T7]: white protection spells, red redirects, blue counters and phasing, green fogs and hexproof.

## B7. Plan and closing

- **Roles:** enablers make the plan happen; payoffs reward it; enhancers make what's already happening bigger.
- **Three-piece engines** (aristocrats: bodies = Enabler A, sacrifice outlet = Enabler B, payoff) (h): size each bucket on its own: about 12–15 A, 8–10 B, 6–7 payoffs (floors, WD), close to the 3-enablers-per-payoff ratio that keeps payoffs from crowding enablers out. The engine runs only with all three in hand: at 12/8/6 that's 31% by T6 and 52% by T7 with extra draw; at 15/10/7, 43% and 64% [M]. Raise the smallest bucket first. A card filling two buckets counts in both. If the commander is a piece, size the other two. The buckets total 26–32 against 21–27 theme slots, so many must be two-job cards.
- **Finishers:** the most common homebrew failure is a deck full of synergy with no card that turns it into a win [T7]. Run 3–4 cards that actually end the game, never fewer than 2 [T1][T3][T7], all serving one plan [T8][T9] ([T7] likes a backup way to win). The test: drawn with a normal T7 board, would you win?
- **Ways to close:** the finishers, plus breakthrough (evasion, trample, overruns, one-sided wipes), plus tutors and recursion for a finisher. 7–8 at B3 (Dial C scales it), mostly plan cards that also close, not extra slots. EDHREC asks for ≥7 [E1]. 8 give 81.2% to see one by T7 (about 18 cards) [M]. Make 4–5 team-wide (unblockable, trample, flying, one-sided bounce wipes) (h).
- **Diversify closers:** combat breakthrough, combat multipliers (double strike, extra combats) and non-combat reach (direct damage, drain, compact combos), so one Propaganda or Fog can't lock you out.
- **Mana sinks** (h): 3–4 repeatable ways to spend 10+ mana late (activated abilities, X-spells, utility lands). Commander tax is a built-in sink.

## B8. Curve rules

- **Commander-MV cap** (values in A1): a maximum, not a target. Karsten's best simulated deck ran zero other spells at the commander's cost; keep only cards there that synergize with the plan or want a late enters effect [K1]. Five of the nine videos agree: cut cards at the commander's cost that aren't better than the commander [T5]; beside a 4-cost commander run few 4s and 5s, favoring 3s and 6s [T6]; trim 4-drops beside a 4-cost commander and 5-drops beside a 5-cost one [T2]; skip 3-MV ramp beside a 3-cost commander [T9]; go lighter at the commander's cost and heavier one step above and below [T1]. In a rebuild of Karsten's model (within 0.6% of his published score), each card at that cost costs about 0.1–0.2% of the mana-spent score, rising slowly with no cliff; the caps cost 0.3–1.5% and the full baseline 1–3% [M]. For scale, swapping six lands for six 3-drops costs about 2% [K1].
- **Baseline curves** (spells at 1 / 2 / 3 / 4 / 5 / 6+):

| Baseline | 1 | 2 | 3 | 4 | 5 | 6+ | Notes |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| TCZ template [T2] | 9 | 18 | 15 | 10 | 5 | 5 | With 38 lands; one host's real decks, outliers removed; totals 101 with the commander, so treat it as a shape |
| Karsten, 2-cost commander [K1] | 9 | 0 | 20 | 14 | 9 | 4 | + 42 lands, Sol Ring |
| Karsten, 3-cost | 8 | 19 | 0 | 16 | 10 | 3 | + 42 lands, Sol Ring |
| Karsten, 4-cost | 6 | 12 | 13 | 0 | 13 | 8 | + 39 lands, 7 Signets, Sol Ring |
| Karsten, 5-cost | 6 | 12 | 10 | 13 | 0 | 10 | + 39 lands, 8 Signets, Sol Ring |
| Karsten, 6-cost | 6 | 12 | 10 | 14 | 9 | 0 | + 38 lands, 9 Signets, Sol Ring |

- Karsten's curves come from his no-opponent model; TCZ's from real decks. Where they disagree (Karsten likes 5-drops; TCZ calls 5 the awkward cliff), the commander-MV cap rule decides.
- **TCZ's slot roles** [T2]: 1 MV (9): ramp, targeted disruption, and the 1-drop that pairs with a 2-drop on T3. 2 MV (18): the peak; rocks and enablers, and two 2-drops on T3 after T2 ramp. 3 MV (15): core engine pieces (h). 4 MV (10): high-impact engine permanents (h); thin it if the commander costs 4. 5 MV (5): the awkward cliff; prefer flexible instants (Mystic Confluence) to tap-out permanents. 6+ (5): big modal or one-sided wipes (Austere Command) and haymakers; 7+ cards are game-enders.
- **Two-mana peak:** 2 MV should be the tallest bar (true in 20 of TCZ's 25 decks); exception: a 2-cost commander [T2].
- **0–2 MV share:** 43–49% of nonland cards (roughly 25–30), counting cheap rocks: TCZ 27 of 62 (44%); Karsten's 3- to 6-cost decks 26–28 of 57–61 [T2][K1][M]. Exception: Karsten's best deck for a 2-cost commander has 10 cards at 0–2 and 34 at 3–4 [K1].
- **3–4 MV bulge** (h): the baselines hold 13–25 spells at 3–4 MV for 4- to 6-cost commanders. Past 30, you often cast one spell a turn through T6, with nothing left to double-spell or hold up protection.
- **Crowded:** outside the commander's cost, a cost running 3+ cards over its baseline gets thinned first.
- **Turn 1–2 proactive floor** (h): ≥12–14 proactive plays at 1–2 MV: ramp, enablers and cheap draw you cast on your own turn to build your board, not answers you hold. With 12 you have one by T2 in 70% of games, with 14 in 76%; if you'd mulligan any seven without one, 85% and 89% [M]. An opponent-dependent card can count if you'd cast it T1–2; the proactive-share rule (B4) limits how many (WD).
- **Proactive vs. reactive:** count them separately at each cost [T9]. A 2-MV slot full of answers you'd rather hold leaves nothing to do on T2; an instant-speed counterspell doesn't fill your proactive T3 play, even at 3 MV.
- **Wipe window** (a theory; TCZ says they don't know for sure): fewer tokens survived T5–6 in their games, so wipes may cluster there [T2]. Don't tap out for a big permanent into it; a 4-drop plus held-up protection or interaction is usually the safer turn (h).
- **MV gates** [T1]:
  - **6+:** changes the game, or gives an edge opponents can't recover from, within one turn; otherwise cut it, no exceptions. Cap the slot at 3–5 (3–4 for lean lists) (h); TCZ runs 5 [T2], Karsten's model 8–10 for 4- and 5-cost commanders [K1].
  - **5:** a dramatic advantage the turn it lands, or a threat that wins within a few turns if unanswered. Default to flexible instants, which dodge the T5–6 wipe window [T2].
  - **4:** powerful, synergistic engine pieces that push the deck into overdrive; thin the slot if the commander costs 4 [T2].
  - **1–3:** engine pieces that keep giving value turn after turn.
- **Hit-rate gate** (h): a conditional enhancer, recursion card or payoff (one creature type, low power, one MV, nontoken creatures) must work on ≥65–70% of the cards in the 99 it's meant for, or directly assemble a core win loop. It matters most at 4+ MV. WD: under 65% fails, 70%+ passes, 65–70% passes only with a stated reason. To count: take the cards the effect is meant for (the creatures a recursion spell would return, the deaths a payoff would see) and find the share that meets its restriction.
- **Effective MV** (sound practice, not Karsten [K1]): cost reducers, convoke, affinity and improvise play cheaper than printed; X-spells, kicker and spree often play 2–3 higher. Count activations too (B3).
- **Curves inside categories:** card advantage ≈8 at ≤3 MV and ≈4 at 4+; ramp 1 > 2 > 3 MV; fodder and other enablers ≥70% at 1–3 MV (h); targeted ≥50% at 1–2 MV and ≤3–4 catch-alls at 3–4 MV (h); protection ≥70% at 0–3 MV, free or convoke (h); mass ≥1–2 real resets at ≤4 MV (h).

## B9. Odds [M]

P(at least one) = 1 − C(99 − K, n) / C(99, n), where K = cards in the 99 that do the job and n = cards seen. In multiplayer nobody skips the first draw [CR]: 7 in the opening hand, 9 by T2, 11 by T4, 13 by T6. "18 by T7" assumes about four extra cards drawn; "25 by T10" is [T9]'s steady-draw figure.

| K | 7 (open) | 9 (T2) | 11 (T4) | 13 (T6) | 18 (T7 + draw) | 25 (T10 + draw) | Read |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 4 | 25.8% | 32.1% | 38.1% | 43.6% | 55.8% | 69.4% | Too thin for a core plan; fine for tutorable silver bullets |
| 6 | 36.4% | 44.4% | 51.6% | 58.0% | 71.0% | 83.5% | Coin flip by T4; minimum for a minor sub-theme |
| 7 | 41.2% | 49.8% | 57.4% | 63.9% | 76.6% | 87.9% | = a 4-of in 60 cards (57.4% vs 56.6% within 11 cards); any job you need every game [T8][T9] |
| 8 | 45.6% | 54.7% | 62.5% | 69.0% | 81.2% | 91.2% | Sweet spot for closers by T7 |
| 10 | 53.7% | 63.3% | 71.0% | 77.3% | 87.9% | 95.4% | Reliable pillar (ramp, protection) |
| 12 | 60.7% | 70.4% | 77.8% | 83.5% | 92.3% | 97.6% | Consistent core (card draw, interaction) |
| 15 | 69.6% | 78.7% | 85.3% | 89.9% | 96.2% | 99.2% | Near-guaranteed |

- These are natural-draw odds; mulligans, tutors, extra draw and self-replacing cards raise them. The first multiplayer mulligan is free [CR].
- **Lands at 38** [T2][M]: 3+ in the opening seven 54.8%, basically a coin flip; 2+ 82.9% (TCZ rounds to 82.8% and warns two-land keeps are risky); 3+ within your first 8 cards 65.8%; shipping every hand under 3 lands gets there 79.6% of the time (TCZ ballparked ≈75%). At 36 and 37 lands, 3+ in the opening seven is 50.1% and 52.5%; a keepable 2–5 lands is 79.0% at 36, 80.4% at 37 and 81.7% at 38.

## B10. Build and audit process

- **Write the game plan first** [T7], as three acts: **T1–3 setup** (untapped land drops, early ramp or cheap setup bodies, your colors); **T4–6 engine and snowball** (commander or main engines, double-spelling, holding up interaction or protection); **T7–15 close and grind** (evasion, one-sided wipes, combo reach, mana sinks, surviving the answers). Count how many cards serve each act.
- **Keyword extraction** [T1]: break the commander's text into mechanical keywords (Hei Bai: enters, attacks, sacrifice a creature, sacrifice an artifact, +1/+1 counters, leaves the battlefield) and search Scryfall with them [T1][T5]. Favor multi-point synergy: cards hitting 2+ keywords with the commander and the 99 (Marionette Master: artifacts, sacrifice and power). The payoff: the deck still wins if the commander is never cast [T1][T4][T5].
- **Flavor first:** before cutting a signature flavor card, fix the mana base (cut taplands; add untapped duals and MDFCs), fix curve bottlenecks (trim redundant win-more cards at crowded costs, starting with the commander's own cost), and use two-job cards [T2]. Pick the surprise over the staple only when it does the job just as well [T9].
- **Karsten's authority:** start from his mana numbers, then adjust for what his model leaves out: interaction, card draw, colors, taplands, commander deaths; it scores mana spent through T7, not games won [K1]. Karsten and the videos agree → settled (thin the commander's cost; skip 2-MV rocks with a 2–3-cost commander; run about 37–38 lands). They disagree → test in games (how many 5-drops; how much an MDFC counts as a land). Only one covers it → use that one (Karsten for colors and odds; the videos for how the deck plays). Your own games outrank all of it. Don't stray far from his curves without a reason you can name [K1]. Why his land formula is ±3: it was fit on 95,143 winning 60-card decks, scaled to 99 cards and cut by 1.35 lands for Commander's free mulligan and T1 draw (a cut he calls imprecise); even on 60-card decks it misses by about 2.75 lands, and average cost plus cheap spells explain only about 40% of land choices [K2]. His curve model played its winning deck 200,000 times [K1].
- **Cutting workflow (115 → 100):**
  1. **Verify the count:** 99 + commander. Separate basics, nonbasics, MDFCs, landcyclers and spells. Land floor 38; go to 36.5–37 effective only with extra cheap ramp/draw, never below the profile's floor (cEDH fast mana aside), and never to squeeze in a pet card. [T6] set the floor at 36 total lands; Patch 3 raised it (h). Karsten's model floor is 37 [K1].
  2. **Lock the vegetables** (B1). What's left is the theme.
  3. **Cut top-down** through the MV gates and the hit-rate gate (B8) [T1].
  4. **Thin the commander's cost** to its cap, then any cost still 3+ over its baseline. Cut the lowest-floor, most redundant win-more cards first [T5][K1].
  5. **Three tests** [T8][T9]: does it advance the plan? Work without the commander? Fill a core role (WD: lands, ramp, card advantage, disruption, protection)? Fails all three → cut, however much you like it.
  6. **Cut single-function redundancy:** with 12 protection spells, cut the one that does one thing (temporary indestructible with no draw, no counters, no exile protection).
  7. **Devil's advocate:** before cutting a unique synergy card, test its ceiling at a four-player table (does it trigger on every opponent's turn? does it sustain itself?). Keep high-ceiling engines; cut slow, random or redundant payoffs.
  8. **Last-slot ties:** cross-synergy with the 99 first, MV second (h); the seven-step video's lean is that cheaper is usually better [T1].
  9. **Bracket check** (A3).
  10. **3-line mulligan guide:** what a keepable seven looks like for this deck (e.g., "2–3 lands, at least 2 untapped, + 1 early ramp or setup piece + 1 engine or draw piece; ship 3+ taplands or no play before T3"). The first mulligan is free [CR], so ship hands that fail the guide. The specificity tax: the pickier your keep, the more lands you need [T2].
- **Stress tests** (run before sign-off):
  1. Opponents go wide and you don't draw a wipe: evasion to race, lifelink or fogs to stall, a one-sided reset?
  2. Protection countered, a wipe resolves T8: how much mana was in dorks and rocks that died? Recursion or board-independent draw to rebuild in 1–2 turns?
  3. You're the archenemy and the commander dies 2–3 times: tax is +2 per recast, so a 4-drop becomes 8–10. Does the 99 still function and win?
  4. Your draw doesn't fire, a top-deck war on T10–15: mana sinks, utility lands and MDFCs, so top-decks aren't dead?
  5. Your best engine is exiled, not destroyed: recursion can't fetch it. Do about 7 cards do the same job (B9)?
- **Goldfish** to the end of T7 [T1] (T8 in [T4]) with realistic combat (a 1/1 on T5 probably doesn't get a free attack). **Win-con audit:** could I win right now? Is there a card in the deck that wins if I draw it next turn? Two no's → search your keywords for a finisher that turns that board into a table kill [T1]: Marionette Master for artifact or +1/+1-counter boards; Faerie Bladecrafter, which drains each opponent for its power when it dies [S]. Repeat until there are 3–4 dedicated win conditions (2 minimum) [T1][T3][T7]. Then [T7]'s questions: can you cast your hand with your ramp and colors? How many extra cards do you draw per turn? When is interaction up, and when isn't it? Is the deck moving toward its win? [T4] adds: does it draw enough to find the winning card? Replay goldfish games as if key pieces were countered or removed [T7]. Play real games, log every loss as what your deck lacked, and change on patterns, not single games [T6]. Trust the template until real games argue otherwise [T2].

## B11. Words with two meanings

| Word | Meaning 1 | Meaning 2 |
| :--- | :--- | :--- |
| Cheap | Ramp: 1–2 MV | Card advantage: ≤3 MV. Land formula: ≤2 MV, cantrips included |
| Proactive | Pushes your plan instead of answering [T9] | Works off your own actions, not opponents' (Patch 3) |
| Plan | The 30 plan cards | The game plan itself |
| Payoff | A plan card that rewards the plan | A commander you cast last to win |
| Floor | The lowest number allowed | How good a card is on its worst day |
| Gate | The MV gates or the hit-rate gate | Gate lands, which enter tapped |
| Counter | To cancel a spell | A +1/+1 or shield counter |
| Reach | Winning without attacking | The keyword for blocking fliers |
| C in cost tables | One mana of the color you need | {C} on a real card is colorless |

## Bracket notes [B4]

- **Game Changers:** check live with Scryfall `is:gamechanger` (59 cards on 2026-12-15 [S]). Five categories: Permanent Fast Mana 12, Disruption 17, Tutors 15, Resource Advantage 11, Combo Pieces 4.
- **Dec 14, 2026:** Griselbrand and Sylvan Primordial unbanned, both as Game Changers. Also added: Entomb, Demonic Consultation, Tainted Pact, Displacer Kitten, Mana Drain, Mox Opal, Mox Amber, Gemstone Caverns. Removed: Biorhythm, Coalition Victory, Consecrated Sphinx, Panoptic Mirror. Brackets renamed; the old Brackets 4 and 5 merged into B5 Unlimited, which has no restrictions.
- Tutors aren't limited by bracket; the most efficient ones are Game Changers [B1][B4].
- Brackets guide the pregame conversation [B2]: tell your table what your deck does. WotC advises picking the bracket before building [B4].
