# Fun & flavor research, checked against the code (2026-10-19)

Source: "Fun and Flavor Deckbuilding for Precon Builder: Designer Principles, Community Frameworks and Data Sources"
(the user's Downloads, 2026-10-19). Its 15 "codifiable rules" are checked one by one against the code, and its guessed
thresholds against WotC's precons in `data/precon.db`. Nothing here is built yet.

How the WotC numbers below were measured: 99 precons released 2023 or later in `data/precon.db`, nonland cards only,
a rough regex, one pass. They are good enough to say whether a threshold is in the right neighbourhood, not to
become one.

## Already built (no action)

| # | Research rule | Where it lives |
|---|---|---|
| 1 | One broad mechanical spine | Design brief main plan (`designbrief.py`); web packages (`web.py`); theme by trigger (`engine.read_trigger`) |
| 2 | Score card-to-card links, punish orphans | `web.gain()` in `fill_deck` (weight 0.03); isolated > 25% triggers the reopen. We use WotC's measured connected share (44-76%) instead of the note's guessed "average degree >= 3" |
| 3 | No 2-card combos with the commander | Stricter already: brackets 1-2 ban every 2-card infinite (`builder.banned_combo`) |
| 5 | Interaction | Removal 7-12, wipes 3-4 (`rules.py`, WotC p25-p75) |
| 6 | Catch-up tools >= 3 | WotC median is 3 (p25-p75 1-4), almost all of it wipes, which the rules already hold at 3-4 |
| 11 | Sub-theme needs >= 4 cards | Web package = 2+ producers and 2+ consumers, so 4 is the floor already |
| 12 | Personal / surprise slots | Creative layer Spice (high lift, low inclusion); Design mode reports the share outside EDHREC's top 60 |
| 13 | Explicit flavor score | `flavor_eval.py` (name, flavor text, art tags, home setting, baggage) via `grounding.py` |
| 15 | Benchmark against real precons | Rule ranges, web model and backtest all come from WotC's 75 modern precons |
| WotC step 8 | Reprint list + art concepts | MTGJSON precons and WotC's own art per precon (`arts.db`) |

## Worth taking (ranked)

1. **Enabler/payoff balance per package (rule 14).** BUILT 2026-10-19 as a report (per-resource WotC ranges; see
   CLAUDE.md "Card web"). The original note: `web.metrics()` already counts producers and consumers per
   resource, so the check is cheap. The note's 1:1 to 2:1 target is its own guess: measure WotC's ratio from the same
   75 decks first, the way `analyze_web.py` measured connected share, and use their p25-p75. The playtest spec's
   "payoffs without enablers" diagnosis (`docs/superpowers/specs/2026-10-19-playtest-design.md`, G3) is the natural
   place to use it.
2. **Signature effect count (rule 11, the 7x9 half).** BUILT 2026-10-19 as opening-hand odds on the trigger line
   (WotC measured: 16 readable triggers, 11-43 cards fire them, so no WotC target is shown). The original note: Seven copies gives about 41% to see one in an opening hand.
   Grounding already reports the odds a signature card is in the first 10 cards (F6). Adding "the main plan's effect
   has N cards, WotC-style decks have M" to the review and sidebar is small. Measure M from WotC before showing a target.
3. **Faction watermarks as flavor evidence (rule 13).** BUILT 2026-10-19 (story groups only; scorer evidence like
   world). The original note: Guild, clan and faction watermarks (Scryfall `watermark`) are
   a checkable lore link we don't store. `fetch_arts.py` could add the column; grounding (not `flavor_eval.py`, which
   the other session owns) would read it. `story_spotlight` is a weaker signal: optional.
4. **Salt flag (rule 7), lower value than it looks.** BUILT 2026-10-19 as a line in every mode (not only Tune):
   about 19 of the 65 cards at 2+ get past bracket 2's rules. The original note: 8 of EDHREC's 2025 top-10 saltiest cards are already blocked at
   brackets 1-3: Stasis, Winter Orb, Static Orb and Armageddon are tagged mass-land-denial; Rhystic Study, Tergrid,
   Thassa's Oracle and Tabernacle are Game Changers. Vivi Ornitier and Vorinclex, Voice of Hunger are not blocked.
   Data cost: commander pages carry no per-card salt (cardviews have lift/synergy/inclusion only); salt sits on each
   card's own EDHREC page (`card.salt`) or the top-salt list. So: a warning (never a block) in Tune to bracket 3/4,
   fed by the top-salt list, one fetch. EDHREC calls salt "not a ban list".
5. **Command Zone 2025 template as a second source for the b3 profile.** DONE 2026-10-19 (`_second_source`).
   The original note: CZ: 38 lands, 10 ramp, 12 card advantage,
   12 targeted, 6 mass disruption. Our `b3` inference: 35-37 lands, 10-13 ramp, 10-13 draw, 8-11 removal, 2-3 wipes.
   The land count disagrees. Note it in `profiles.json`'s labels; change numbers only after the user's playtests.

## Skip (data or the user's rules say no)

| # | Research rule | Why not |
|---|---|---|
| 4 | Attack incentives >= 6 | WotC median is ~18 cards with attack triggers, evasion, haste or goad (p25-p75 14-23); 6 is never the binding limit. Pace is the playtest spec's job |
| 8 | Cap distinct keywords at 5-6 | WotC median is 21 distinct Scryfall keywords per deck (p25-p75 17-24). A complexity setting needs a different count (mechanics the player must track), and the earlier research note (simple / standard / intricate) is still unbuilt |
| 9 | Multi-spell late turns, goldfish | Covered by the playtest design (not built yet) |
| 10 | Light typal sub-package of 5-10 | Conflicts with the user's rule: creature type alone never counts as a theme link, `on_type` is descriptive only. Spice already nudges shared types |
| 1 | "Require >= 20 cards on the spine" | No WotC measurement behind it; the web's package sizes would be the place to check if it ever matters |

## What the note gets right about us

Its diagnosis of AI and EDHREC-only builders (hub-and-spoke decks, "average deck") is what the card web, the purpose
gate and Spice were built against. Nothing new to do there.
