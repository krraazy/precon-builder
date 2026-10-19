# Resilience pipeline: protect what the deck is made of (proposal, 2026-10-15)

Status: approved by Colt and implemented 2026-10-19 (`discover.resilience`, `discover.main_types`, the
`resilience:` evidence line in `curate._grounding`). No live Claude calls yet. Every number below comes from
offline replays: call 1 was read from cache, then discovery re-ran on the local card DB. Prototype scripts are in the
side-session notes folder under `resilience-prototype/`, not in the repo.

Re-checked on main at 8702d75, after the design-brief pivot. `discover.py` is unchanged and every G list below is
identical on the new code: Darksteel Forge, Whipflare and Delete still enter both Brudiclad pools. With the editable
design brief, Colt can already force the Forge in by naming it as a big moment. G is for Design mode to find it
unprompted.

## The miss

Design build `65059a314f7e` ("Compleation Line": Brudiclad, Telchor Engineer, bracket 3, no price cap) runs three of
its own wipes: Nevinyrral's Disk, Blasphemous Act and Chain Reaction. Indestructible survives all three, because they
destroy or deal damage. Brudiclad, his Myr and most of his tokens are artifacts, so Darksteel Forge would make all
three wipes one-sided. The Forge was never a candidate. Four things kept it out:

- **Call 1 is told not to look.** The identity prompt says "Ramp, card draw, removal, board wipes and protection are
  handled separately: no jobs for them." None of the 15 queries looks for protection. The nearest one,
  `(other myr|artifact creatures?) you control (get|have)`, misses "Artifacts you control have indestructible."
- **EDHREC saw it but ranked it low.** The Forge is in the base pool (7% inclusion, lift 3.8). Pipeline A takes the top
  50 by inclusion and B the top 40 by lift, and the Forge made neither cut.
- **Pipeline E has 6 protection slots.** Cards that match a theme query come first, then the rest by EDHREC rank. The
  slots went to Sword of Wealth and Power, Cryptothrall, Krang, Fleeting Reflection and Mithril Coat (query matches),
  then Swiftfoot Boots. The Forge (rank 1431) never got a slot.
- **The wipes came from elsewhere.** Disk, Act and Chain Reaction came from the Precon builder's role picks, not from
  discovery. Nothing ever paired them with a card that protects the deck's own type.

## Proposal: pipeline G "resilience" (code, Design mode only, `pcb/discover.py`)

1. **Find the deck's main type.** Count the nonland cards among the candidates the six pipelines already found (the
   merged list, before G).
   - *artifact* when at least 1/3 are artifacts; *enchantment* when at least 1/4 are enchantments. For comparison,
     the nonland cards in the 99 WotC precons from 2023 on are 19% artifacts at the median (90th percentile 43%) and
     8% enchantments (90th percentile 21%).
   - each creature type in the commander's `tribal:` mechanics. Non-creature subtypes are dropped: the tag gives Ygra
     `tribal:Food`, and Kindred Dominance can't name Food. That tag comes from `builder.py`, which stays untouched, so G
     filters it locally.
   - Creatures in general are not a trigger. Creature decks already get mass creature protection from A, B and E:
     Flawless Maneuver, Akroma's Will and Heroic Intervention are in the pools for Adeline, Gishath, Rin and Seri, and
     others.
2. **Search every legal card with three code-written lists**, each ordered by EDHREC rank like D and F, interleaved,
   at most 10 cards in all:
   - *protects T*: "Ts you control" or "T creatures you control" … have/gain … indestructible, hexproof, shroud,
     protection from, or can't be destroyed. Examples: Darksteel Forge, Padeem, Leonin Abunas, Krang, Cryptothrall,
     Sterling Grove, Dragonologist.
   - *wipes that spare T*: wipe-role cards with "all/each non-T" (Whipflare, Delete, Organic Extinction, Seismic Wave,
     Extinguish All Hope, and The Great Synthesis, which spares Phyrexians). For a tribe, also "creatures that aren't of
     the chosen type" (Kindred Dominance, Raise the Palisade, Crippling Fear, Kindred Judgment).
   - *artifact and enchantment decks only, ranked last*: "permanents you control have/gain indestructible" (The Walls
     of Ba Sing Se, Soul of New Phyrexia, Boros Charm, Flare of Fortitude, Dawn's Truce).
3. **G sits on top of the cap**: the limit becomes 220 plus G's new cards, so at most 230. As built, G's new cards
   go after the other 220, so every other card keeps its place; G only adds to the provenance of cards already in.
   In my first run G shared the cap and pushed out 7-8 of Claude's interaction (D) finds per artifact commander. Those
   were the low-popularity end of D, the cards the user most wants kept.
4. **The scorer sees why G found a card.** The "found by" column shows "resilience". G cards also get one line of code
   evidence, for example "protects artifacts (41% of the candidates are artifacts)".
5. **Nothing else changes**: call 1, grading, assembly, role slots, curation, the reopen, the bodies floor and Precon
   mode (`builder.py`, `fill_deck`, `creative.py`, `designer.py`) all stay as they are. G cards compete like any other
   candidate:
   - a protector can take a protection slot through `upgrade_roles` (same job, M at least the slot card's, higher T)
     or a theme slot on its total;
   - a sparing wipe competes for the wipe slots the same way;
   - the Commander Spellbook combo check still applies.

## Offline evidence (no Claude calls)

"New" means the card is in the 220-230 candidates with G and was not in them without it. All runs use bracket 2 and a
$25 cap unless noted.

| Commander | Main type | New candidates from G | Already in |
|---|---|---|---|
| Brudiclad, build 65059a314f7e (B3, no cap) | artifact 41%, Myr, Phyrexian | **Darksteel Forge**, Whipflare, Delete, Seismic Wave, Raise the Palisade, Walls of Ba Sing Se, Soul of New Phyrexia | Padeem, Cryptothrall, Krang |
| Brudiclad, build 6142a8b99237 (B3, no cap) | artifact 36% | **Darksteel Forge**, Whipflare, Delete, Seismic Wave, Raise the Palisade, Walls, Cryptothrall, Krang | Padeem, Soul of New Phyrexia |
| Bruenor Battlehammer (RW Equipment) | artifact 47% | Organic Extinction, Leonin Abunas, Indomitable Archangel, Rebbec, Krang, Whipflare, Delete, Dawn's Truce, Flare of Fortitude | Boros Charm |
| Kozilek, the Great Distortion / Marvin (colorless) | artifact 67% / 90% | Krang, Walls (Kozilek: also Soul of New Phyrexia) | |
| Miirym, Sentinel Wyrm | Dragon | Raise the Palisade, Draconic Intervention | Dragonologist, Desolation of Smaug, Breath Weapon |
| Chatterfang, Squirrel General | Squirrel | Kindred Dominance, Crippling Fear | |
| Rin and Seri, build f9b90f2f7637 | Cat, Dog | Kindred Judgment, Basri, Tomorrow's Champion | Feline Sovereign, Hungry Lynx |
| Sythis, Tuvasa, Anikthea (EDHREC-only pools, no call 1) | enchantment 45-50% | Fountain Watch, Walls, Flare of Fortitude; Anikthea also Kindred Dominance (Zombie) | Sterling Grove, Heroic Intervention, Dawn's Truce |

- **No change**: Adeline, Haliya, Kenrith, Old Gnawbone, The Wise Mothman, Tifa and Ygra (once the Food fix is in).
  Their candidates stay identical, so their cached scoring calls still hit.
- **G runs but adds no new cards**:
  - Krenko is mono-red, and no card spares Goblins.
  - Gishath's two matches were already candidates. They would still gain "resilience" in their found-by column, so
    Gishath's scoring prompt changes.
- **Price cap**: the Forge costs $51, so at the default $25 cap `card_allowed` excludes it for Bruenor, Kozilek and
  Marvin. The Brudiclad build had no cap.
- **Borderline false positive**: Feldon, Ronom Excavator is 33.6% artifacts, just over the 1/3 line, and gets Delete,
  Whipflare and Seismic Wave. Brudiclad's second build is at 35.5%, so the share alone can't separate the two cleanly.
  The share depends partly on Claude's queries. 1/3 and 1/4 are hypotheses: tune them on dev commanders only. A false
  positive costs up to 10 extra candidates, which the scorer can rate low.
- **No judge run**: the AI judge is retired (2026-10-15); Colt judges deck quality by testing the decks himself.
  Every replay above used dev commanders.

## Why not a call-1 prompt line (option B)

- It means lifting the "no jobs for protection or wipes" rule. Any change to call 1's system prompt changes its cache
  key for every commander. Right now that costs nothing extra: the pivot (2fccd6e) already changed call 1's prompt, so
  every commander's call 1 is a cache miss anyway. The three reasons below still stand.
- It can't be measured offline. Whether Claude writes the job, and a regex that finds the Forge, only shows up in live
  runs, one commander at a time.
- A theme job made of protection and wipe cards would count toward job balancing and theme slots. That overlaps the
  skeleton's protection and wipe slots.
- Its upside is judgment. For example, a token deck would want Hour of Reckoning, which destroys only nontoken
  creatures. That could be a later, narrower change: a "nontoken" sparing rule in G for token decks.

## Cost

These figures come from `data/cache/design`, medians of recent runs, at Claude API list prices. By default the calls
are billed to the Claude plan instead.

| Call | Time | List price |
|---|---|---|
| identity (call 1) | 204 s | $0.41 |
| scoring (call 2) | 215 s | $0.81 |
| curation (call 3) | 174 s | $0.54 |
| reopen | ~170 s | ~$0.51 |

- **Option A (G)**: call 1's prompt doesn't change. Commanders where G matches anything get a new scoring prompt, so
  scoring, curation and the reopen (when it fires) re-run. The scoring prompt grows by up to 10 lines, about +5%.
- **Live builds for Colt to test (ask first)**:
  - Every build is now a full 3-4-call build, with or without G. The pivot changed call 1's prompt, so Brudiclad's
    call 1 is a cache miss with the saved build's settings (checked offline at 8702d75). Each build takes about
    10-13 minutes and about $1.75-2.30 at list price.
  - Brudiclad alone: 3-4 Opus calls.
  - Brudiclad plus Bruenor and Miirym (artifact and tribal): about 9-12 Opus calls, about 35-40 minutes, about
    $5.25-6.90 at list price.
- **What to look at in those builds** (Colt plays them on the server; the build data shows the rest):
  - the Forge's M/T/E scores;
  - whether it reaches Brudiclad's final deck (protection slot, theme slot, or a curation swap);
  - whether curation states the Forge and wipe pairing as a relationship.

  A candidate can still score low (it costs 9 mana). If it does, the next lever is how curation is told about the
  deck's own wipes, not discovery.

## If approved: implementation and tests

**Coordinate first.** Another session's design-brief pivot is done (8702d75), and the offline replay was re-run on it.
Tell that session before starting, because three of the touchpoints are in files it just changed: `curate._grounding`,
the "six candidate pipelines" wording in `designmode.py`'s docstring and `web/app.js`, and `tests/test_discover.py`.

- **Code**: `discover.py` gets `dominant_types(info, candidates)`, `resilience(...)` and a G entry in `ORDER` and
  `NAMES`. The merge cap grows by G's new cards. `curate._grounding` gets the G evidence line. The web label
  "Finding candidates through six pipelines" and the `designmode.py` docstring are updated.
- **Tests** in `tests/test_discover.py`:
  - G finds an "Artifacts you control have indestructible" fixture card when artifacts are at least 1/3;
  - a sparing wipe is found for a tribe;
  - G pushes no other candidate out of the cap;
  - with no main type the candidates are unchanged, so the scoring prompt is byte-identical;
  - `tribal:Food` is ignored.
- **Gate**: `.venv/bin/python -m unittest discover -s tests -t .`
