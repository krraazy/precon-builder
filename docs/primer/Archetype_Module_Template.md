# Archetype Module Template (spoke for Core_Engine v3.0)

**How to use:** copy the template below, fill it in for one archetype and save it as `Module_<Archetype>.md`. Attach it to Core_Engine.md only when auditing that archetype. Keep it to one page and list deltas only: anything you leave out uses the Core value.

**Module rules (keep these in every module):**
- A module changes targets only. It never changes Core Part B tagging rules or a bracket's hard limits.
- Every number carries a source tag or (h). Odds come from Core B9 [M].
- Where the module and its profile disagree, the module wins for this archetype; the "Why" column says why.
- At sign-off, a deviation counts as intentional only if this module or a dial names it (Core A5).

---

## 1. Header

| Field | Fill in |
| :--- | :--- |
| Archetype | |
| Profile (Core A2) | P_ , and why this profile |
| Brackets (Core A3) | Which fit, which don't, and why |
| Usual commander role (Core A1) | Dependence: Accelerator / Payoff / Core Engine. Job: Enabler / Payoff / Enhancer |
| Engine in one line | |
| Win turn it's built for | By bracket |

## 2. Sub-category overrides

| Subcategory | Profile value | Module value | Why |
| :--- | :---: | :---: | :--- |
| Ramp: early / scaling / explosive | | | |
| Card advantage: total; engine / board-independent / rebuild | | | |
| Card advantage: at ≤3 MV / at 4+ MV | | | |
| Targeted: count; instant %; 1–2 MV %; artifact/enchantment minimum | | | |
| Mass: count; real resets; resets at ≤4 MV | | | |
| Protection: count; the 1–2 blind spots to cover | | | |
| Ways to close; team-wide minimum | | | |

## 3. Mana curve overrides

| Curve item | Profile value | Module value | Why |
| :--- | :---: | :---: | :--- |
| Average MV | | | |
| 0–2 MV share; proactive 1–2 MV plays | | | |
| 3–4 MV maximum; caps at 4 / 5 / 6+ | | | |
| Lands: Karsten inputs (average MV, cheap draw/ramp count) and floor | | | |

## 4. Internal plan ratios

| Bucket | Floor | Target | Notes |
| :--- | :---: | :---: | :--- |
| Enabler A | | | |
| Enabler B | | | |
| Payoffs | | | |
| Enhancers (maximum) | | | |
| Odds all buckets are in hand by T6 / T7 (Core B7, B9) | | | |
| Two-job cards needed (bucket total − theme slots) | | | |

Rules (Core B7): raise the smallest bucket first; a card in two buckets counts in both; if the commander is a piece, size the other two.

## 5. Trap cards and false positives

| Card or card type | Looks like | Actually counts as | Core rule |
| :--- | :--- | :--- | :---: |
| | | | |

## 6. Win-condition patterns

| Pattern | Finishers | Ways to close that feed it | Team-wide? | Bracket limits |
| :--- | :--- | :--- | :---: | :--- |
| | | | | |

## 7. Failure modes for sign-off

| Deviation this archetype tends to show | Intentional when | Failure mode (stress test, odds) |
| :--- | :--- | :--- |
| | | |

## 8. Mulligan line

| Keep | Ship | Note |
| :--- | :--- | :--- |
| | | |

---

# Example: Aristocrats (filled in)

Card text checked on Scryfall, 2026-12-15 [S].

**1. Header**

| Field | Value |
| :--- | :--- |
| Archetype | Aristocrats: sacrifice your own creatures; every death drains, draws or makes mana |
| Profile | P1: it wins through death triggers over several turns |
| Brackets | B1–B4. In B1–B3 no two-card combos are allowed, so any pair of cards that loops sacrifices endlessly is out [B4] |
| Usual commander role | Often an Enhancer (Teysa Karlov makes death triggers happen an additional time [S]), so fill with enablers at about 3:1 |
| Engine in one line | Bodies (A) go into an outlet (B); payoffs turn each death into damage, cards or mana |
| Win turn | Core A3 |

**2. Sub-category overrides**

| Subcategory | Profile value | Module value | Why |
| :--- | :---: | :---: | :--- |
| Explosive ramp | 3–4 | 3–4, outlets that make mana included | Ashnod's Altar and Pitiless Plunderer grow with deaths [S], so they're explosive (Core B3) |
| Card advantage: engine / board-independent / rebuild | 5–6 / 3–4 / 2–3 | 6–7 / 3–4 / 2–3 | Death-trigger draw is the engine; rebuild recursion returns bodies (h) |
| Mass disruption | 6 | 6, with at most 1 repeatable edict | Grave Pact makes each other player sacrifice whenever your creature dies [S]: mass, not a real reset (Core B5) |
| Protection: blind spots | — | Exile and bounce | Destroy and -X/-X wipes feed the payoffs (Core B6) |
| Ways to close | 7–8 | 7–8, drains included | Drain payoffs are non-combat reach (Core B7) |

**3. Mana curve overrides**

| Curve item | Profile value | Module value | Why |
| :--- | :---: | :---: | :--- |
| Fodder and outlets at 1–3 MV | ≥70% (Core B8) | ≥75% (h) | Bodies have to land before the T5–6 wipe window |

**4. Internal plan ratios**

| Bucket | Floor | Target | Notes |
| :--- | :---: | :---: | :--- |
| Enabler A: bodies | 12 | 15 | Raise first once outlets reach 8 |
| Enabler B: outlets | 8 | 10 | Outlets that sacrifice for free count fully (Viscera Seer, Ashnod's Altar [S]) |
| Payoffs | 6 | 7 | |
| Enhancers | — | ≤2 plus the commander | Doubling zero is zero |
| Odds all three are in hand by T6 / T7 with draw | 12/8/6: 31% / 52% | 15/10/7: 43% / 64% | [M] |
| Two-job cards needed | 26–32 bucket cards vs 21–27 theme slots | 5+ | Core B7 |

**5. Trap cards and false positives**

| Card | Looks like | Actually counts as | Core rule |
| :--- | :--- | :--- | :---: |
| Viscera Seer | Card advantage (scry) | Outlet (Enabler B); scry is selection, not card advantage | B4 |
| Skullclamp | A buff | Engine card advantage: each equipped creature's death draws two [S]; board-dependent | B4 |
| Pitiless Plunderer, Ashnod's Altar | Normal ramp | Explosive ramp in the Plan: output grows with deaths | B3 |
| Grave Pact | Removal | Mass disruption, not a real reset | B5 |
| Blood Artist | Targeted disruption (it targets a player) | Payoff and way to close (drain reach) | B7 |

**6. Win-condition patterns**

| Pattern | Finishers | Ways to close that feed it | Team-wide? | Bracket limits |
| :--- | :--- | :--- | :---: | :--- |
| Drain on death | Drain payoffs plus a mass-sacrifice turn | Outlets, recursion for bodies, an enhancer commander | Drains hit players directly | B1–B3: no two-card loops [B4] |
| Go wide, then sacrifice for value | Token makers plus payoffs | Team pump, overruns | Yes | — |

**7. Failure modes for sign-off**

| Deviation | Intentional when | Failure mode |
| :--- | :--- | :--- |
| Outlets below 8 | Never: it's the smallest bucket | The engine assembles in fewer than the 31% of games by T6 that 12/8/6 gives [M]; Stress Test 1 |
| No protection against exile or bounce | The colors don't allow it (mono-black) | Farewell or Cyclonic Rift ends the game; lean on layer 4 and board-independent draw (Core B6) |

**8. Mulligan line**

| Keep | Ship | Note |
| :--- | :--- | :--- |
| 2–4 lands, a body-maker, and an outlet or payoff castable by T3 | Payoffs with no bodies | If the commander is the enhancer, keep hands that work without it |
