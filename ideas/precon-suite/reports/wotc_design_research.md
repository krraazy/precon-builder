# How Wizards builds Commander precons — design rules for the generator

Research compiled 2026-10-13. **[S]** = sourced, **[D]** = derived from MTGJSON decklists, **[I]** = inference.
Our own measured numbers (Scryfall-tagger roles, not regex) live in `precon_study.md`.

## 1. Design process
- **[S] Theme → face commander → reprint core → new cards to fill gaps**, in parallel. C21 designed ~200–300 cards, printed ~70–80. Themes rarely change during development; the face commander changes most. One designer per deck, lead designer finalizes. (Gavin Verhey, C21 AMA — https://www.playedh.com/articles/gavin-verhey-commander-2021-ama)
- **[S] Reprints are chosen to fill each deck's gaps** (Signets/Talismans per deck by curve and rock count). Prefer card draw that nets more cards. **Avoid printing new auto-include staples** (Arcane Signet called a mistake; Fierce Guardianship "did not need to exist") — white is the exception and gets deliberate new staples.
- **[S] "Who is this for?"** Each product mixes newcomer-friendly decks with decks for enfranchised players. Themes must be graspable quickly and avoid re-treading what a color pair already had.
- **[S] Encourage combat** — games where nobody attacks are a known failure mode.
- **[S] Balance inside a cycle** comes from internal playtesting ("an inexact art"); power creep is managed by novelty of theme, not raw power.
- **[S] Box structure (2026):** 100 cards, two foil commanders (face + featured), "10 new-to-Magic cards", 10 double-sided tokens (Secrets of Strixhaven decklists).
- **[D] Legends in the 99:** median 6 in non-UB 2023–26 decks (UB: 10–27). The third legend per deck was cut in C21 because data showed nobody played it.

### New cards per deck over time [D/S]
| Era | New cards/deck |
|---|---|
| 2011–2019 annual products | ~15–17 |
| 2020 C20 | 16–26 |
| 2021–2022 set tie-ins | ~15–18 |
| 2023–2026 non-UB tie-ins | ~10–12 (WotC: "10 new-to-Magic cards" + 2 foil commanders) |
| Universes Beyond | 25–50 |
| Starter / Foundations beginner decks | 0 |

### Product cadence and color cycles [D/S]
- One 5-deck product per year until 2017 → 4 decks (C17) → set tie-ins from 2020 on (2, 4 or 5 decks).
- 5-deck cycles hit every color exactly 2× (allied pairs / colleges) or 3× (shards/wedges); 4-deck cycles ~2× each; 2-deck cycles cover 4–5 colors with no overlap.
- Since 2021: 59 of 109 decks are 3-color, 41 are 2-color, 5 are 5-color, 2 are 4-color ("mishmashy").

## 2. Skeleton conventions (2023–2026, regex-derived by the research agent; see precon_study.md for tagger-derived)
| Metric | Median (IQR) |
|---|---|
| Lands | 38 (37–38) |
| Basics | 15 (12–18), falling over time |
| Tapped nonbasics | 12 (10–14), ~8 unconditionally |
| Creatures | 30 (26–34); spells decks 17–25, typal/go-wide 35–45 |
| Avg MV (nonland) | 3.5 (3.3–3.7), trending down |
| Ramp (incl. Treasure) | 11 (9–12); non-green ~8 rocks, green ~4.7 rocks + land ramp |
| Draw/advantage | 11 (9–14) |
| Spot interaction | 6 (4–7) |
| Board wipes | 2 (2–3) |
| Protection | 0–1 |

Curve (avg cards per MV, 2024–26): 0:0.2 · 1:4.9 · 2:15.1 · 3:15.2 · 4:11.1 · 5:7.4 · 6:4.1 · 7+:4.0

**[S] Mana bases are deliberately modest** (reprint equity, price point, few enemy-color dual cycles). WotC has started completing cycles inside precons and adding new tapped duals.

## 3. Power level — Commander Brackets
| Bracket | Game Changers | MLD | Extra turns | 2-card combos | Tutors |
|---|---|---|---|---|---|
| 1 Exhibition | 0 | no | no | no | sparse |
| 2 Core | 0 | no | not chained | none intentional | sparse |
| 3 Upgraded | ≤3 | no | not chained | no early-game | sparse |
| 4 Optimized | any | | | | |
| 5 cEDH | any | | | | |

- Brackets beta launched 2025-02-11 (https://magic.wizards.com/en/news/announcements/introducing-commander-brackets-beta); the original text put the average modern precon at Core (Bracket 2).
- **2025-10-21 update:** expected minimum game length is B1 ≥9 turns, B2 ≥8, B3 ≥6, B4 ≥4. Tutor restriction removed (strong tutors are Game Changers). Core "doesn't have to be tied to precons." Ten cards came off the GC list (Expropriate, Jin-Gitaxias, Sway of the Stars, Vorinclex, Kinnan, Urza, Winota, Yuriko, Deflecting Swat, Food Chain).
- **2026-02-09 update:** Farewell added. Biorhythm unbanned straight onto the GC list.
- **Current Game Changers:** 53 cards, read from Scryfall's `game_changer` flag in our DB.
- **[D] What recent precons contain:** none of the decks released after April 2025 (EOC, ECC, TMC, SOC, MSC, FRC, FDC) has a Game Changer, an extra-turn card, mass land denial, or a generic tutor. Older precons did ship cards that are Game Changers today (Farewell, Seedborn Muse, Jeska's Will, Notion Thief…).
- **[I] Generator rule:** target B2 → 0 GC, no MLD, no extra turns, no generic tutors, and no 2-card infinite combos (check via Commander Spellbook).

## 4. Upgrade path
- **[S]** "We want to make it clear how to make your deck better." Main sets print rares keyed to each precon's mechanic or creature type. WotC avoids printing new must-plays so players can slot in their own staples.
- **[D]** Upgrade room is visible in the lists: ~8 always-tapped lands, budget removal and draw, and ~8 cards at 6+ MV. These are the slots EDHREC precon pages list under "Cards/Lands to Cut".
- **[I]** Include 2–3 build-around legends. Leave obvious cut candidates. Spread theme cards over MV 2–6.

## 5. Staple reprint rates [D]
- Sol Ring is in ~all decks.
- Command Tower is in every multicolor deck.
- Arcane Signet: 0% (2011–16) → 95%+ (2021+).
- Exotic Orchard: ~73%. Path of Ancestry: ~60%.
- Declining: Commander's Sphere, Myriad Landscape, Temple of the False God.
- Color staples (2021+, rate within that color):
  - White: Swords to Plowshares 52%, Path to Exile 31%.
  - Green: Cultivate 45%, Beast Within 34%, Rampant Growth 32%, Farseek 30%.
  - Red: Chaos Warp 33%, Blasphemous Act 33%.
  - Black: Feed the Swarm 24%, Night's Whisper 20%.
  - Blue: Arcane Denial 14%.

## 6. Data sources
- **MTGJSON:** `DeckList.json` and `decks/<fileName>.json`. The card objects carry `isReprint` (verified in our data), `edhrecRank`, `leadershipSkills`.
- **Scryfall:** bulk oracle cards (now gzipped JSONL). `otag:` tagger roles. `is:gamechanger`.
- **EDHREC** JSON pages: `commanders/<slug>[/<core|upgraded|…|theme|budget>]`, `average-decks/<slug>[/<bracket>]`, `precon/<deck-slug>` (with `cardstocut` / `cardstoadd`), `combos/<slug>`. Card fields: `synergy`, `num_decks`, `potential_decks`. No official API, so cache and rate-limit.
- **Commander Spellbook:** `backend.commanderspellbook.com` (`find-my-combos`, `estimate-bracket`).
