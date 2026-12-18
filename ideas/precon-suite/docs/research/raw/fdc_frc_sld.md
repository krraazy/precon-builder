# FDC / FRC / SLD: Foundations Commander, Multiverse Reforged, and the Secret Lair Commander decks

Group key: `fdc_frc_sld`. Products covered:

- **Foundations Commander** (set FDC, released 2026-10-02): Calling All Angels, Keen Engineering, **Reign of Dragons** (deep),
  Tramplesaurus Rex, Wretched Ranks. An introductory product.
- **Reality Fracture Commander** (set FRC, 2026-10-02): **Multiverse Reforged** (deep), commander Jace, Multiverse Architect.
- **Secret Lair Commander decks** in the window (set SLD): 20 Ways to Win (2024-12), Everyone's Invited! (2025-05),
  Goblin Storm (2026-05), Hatsune Miku (2026-08). Light analysis.
- Plus the **inventory check for the whole window** (2024-10-13 to 2026-10-13), section 2.

Card-by-card audit: `docs/research/raw/fdc_frc_sld_audit.json` (130 rows: every nonland card of Reign of Dragons and
Multiverse Reforged, plus lands with new art, story flavor text or a token/story hook).

Labels: `[VERIFIED: url]` = a primary source or card data says it; `[INFERRED]` = my reading of the finished product;
`[UNRESOLVED]` = can't tell. Community sources are marked "community". Card data (printing, artist, flavor text, new-in-product)
comes from `scripts/research_decklist.py`; "new art" / "new flavor text" for reprints comes from my own comparison of the
product printing against every earlier Scryfall printing of the card (illustration id and flavor text), labeled
`[VERIFIED: card data]`.

---

## 1. Sources

| # | URL | Title | Author / role | Date | Covers | Loaded? |
|---|-----|-------|---------------|------|--------|---------|
| S1 | https://magic.wizards.com/en/news/making-magic/reality-check-part-1 | Reality Check, Part 1 (Making Magic) | Mark Rosewater, head designer | 2026-09-08 | Echoverse premise, what-if theme, the "inside baseball" problem, Planar Chaos precedent, echoed pairs | Yes (full text) |
| S2 | https://magic.wizards.com/en/news/making-magic/reality-check-part-2 | Reality Check, Part 2 (Making Magic) | Mark Rosewater; Commander Design section by Gavin Verhey (lead) | 2026-09-14 | **Covers Multiverse Reforged.** Commander team (Verhey, Tom Chitwood), polymorph theme, "Mirrodin Pure" art reused, ten-plane structure dropped, "glimpsing other worlds" | Yes (full text) |
| S3 | https://magic.wizards.com/en/news/announcements/reality-fracture-multiverse-reforged-commander-decklist | Reality Fracture Multiverse Reforged Commander Decklist | Jubilee Finnegan | 2026-09-16 | Official list, contents (16 new-to-Magic in the 98), tokens, Echoverse framing | Yes |
| S4 | https://magic.wizards.com/en/news/magic-story/the-legends-of-reality-fracture | The Legends of Reality Fracture | Meris Mullaley, Christopher Stuart-Reckling, K. Arsenault Rivera, DK Billins (story team) | 2026-10-12 (living article) | Lore bios for every Commander-deck legend (Nissa, Akroma, Avacyn, Dack, Ginger, Jhoira, Memnarch, Niv-Mizzet, Ob Nixilis, Omnath, Tamiyo, Ur-Sphinx, Venser) | Yes |
| S5 | https://magic.wizards.com/en/news/feature/reality-fracture-buyers-guide-for-commander | Reality Fracture Buyer's Guide for Commander | Jubilee Finnegan | 2026-09-08 | Positions FDC "for new players", MR "for experienced players"; one-line pitch per deck | Yes |
| S6 | https://magic.wizards.com/en/news/announcements/foundations-commander-decklists | Foundations Commander Decklists | Jubilee Finnegan | 2026-09-18 | Official lists for all five FDC decks, purpose ("introduce the Commander format to new players"), contents | Yes |
| S7 | https://magic.wizards.com/en/products/foundations | Magic: The Gathering Foundations product page | Wizards | live | Foundations 2024 lineup (no Commander decks in 2024) + FDC listed under Foundations | Yes |
| S8 | https://www.wargamer.com/magic-the-gathering/reality-fracture-commander-deck-dead-characters | Prepare to see beloved, deceased MTG characters in the Reality Fracture Commander deck | Matt Bassil (press; quotes Rosewater, Roy Graham, Ben Bleiweiss from a MagicCon Amsterdam press panel) | updated 2026-07-23 | Why dead characters and the dropped ten-plane idea went to the Commander deck | Yes (via summarizer; quotes paraphrased) |
| S9 | https://mtg.wiki/page/Reality_Fracture/Commander | Reality Fracture/Commander (community wiki) | community | 2026 | Summarizes a Polygon interview with Verhey (one deck, villain, rare color combo, characters that can't appear in the main set); color-shift table | Yes (community) |
| S10 | (Polygon, Corey Plante, 2026-05-05, "Magic designer reveals new details about Reality Fracture's one-of-a-kind Commander deck") | Polygon interview with Verhey | press | 2026-05-05 | Cited by S9 | **No**: URL not found by search; only S9's summary used |
| S11 | https://mtg.wiki/page/Foundations_Commander_Decks | Foundations Commander Decks (community wiki) | community | 2026 | FDC is all reprints, borrows the FDC code, design like the 2022 Starter Commander Decks | Yes (community) |
| S12 | https://magic.wizards.com/en/news/announcements/secret-lair-commander-deck-20-ways-to-win-full-decklist | Secret Lair Commander Deck: 20 Ways to Win Full Decklist | Wizards | 2024-11-27 | Contents, tanuki trickster art concept, designer Daniel Holt, sale 2024-12-02 | Yes |
| S13 | https://magic.wizards.com/en/news/announcements/secret-lair-everyones-invited-commander-decklist | Secret Lair: Everyone's Invited! Commander Decklist | Wizards | 2025-05-12 | Party premise, designers Megan Smith and Victoria Spurling (Studio X), art with creature-type motifs | Yes |
| S14 | https://magic.wizards.com/en/news/announcements/secret-lair-commander-deck-goblin-storm-decklist | Secret Lair Commander Deck: Goblin Storm Decklist | Wizards | 2026-05-06 | Designers Eli Rice and Carmen Klomparens (Studio X), storm strategy, Wizard of Barge art, sale 2026-05-18 | Yes |
| S15 | https://magic.wizards.com/en/news/announcements/secret-lair-commander-deck-hatsune-miku-decklist | Secret Lair Commander Deck: Hatsune Miku Decklist | Wizards (with aside by Matthew Hodgins, director of Secret Lair) | 2026-08-04 | Designer Carmen Klomparens (Studio X), flavor names, Japanese artists incl. KEI, 24-hour order window | Yes |
| S16 | https://magic.wizards.com/en/news/announcements/secret-lair-commander-deck-odds-and-ends-decklist | Secret Lair Commander Deck: Odds and Ends Decklist | Wizards | 2026-09-27 | **Not in our data.** Yennett, designer Megan Smith, Ricardo Cavolo art, sale 2026-09-28 | Yes |
| S17 | https://draftsim.com/mtg-secret-lair-commander-deck/ | Every Secret Lair Commander Deck | Draftsim (community) | 2026-06 | Chronological list of SLD Commander decks | Yes (community) |
| S18 | https://magic.wizards.com/en/news/announcements/everything-announced-for-magic-the-gathering-in-2026 | Everything Announced for Magic in 2026 | Wizards | 2025-09-26 | 2026 set calendar (Star Trek = November 2026, outside window) | Yes |
| S19-S27 | magic.wizards.com/en/news/announcements/{aetherdrift, tarkir-dragonstorm, final-fantasy, edge-of-eternities, lorwyn-eclipsed, secrets-of-strixhaven, marvel-super-heroes, duskmourn-house-of-horror}-commander-decklists and .../teenage-mutant-ninja-turtles-commander-decklist | Official Commander decklist pages | Jubilee Finnegan (Kendall Pepple for Duskmourn) | 2024-09-12 to 2026-06-11 | Deck names, counts, release dates, Collector's Editions | Yes (all 9) |
| S28 | https://magic.wizards.com/en/products/avatar-the-last-airbender, .../the-hobbit, .../spider-man | Official product pages | Wizards | live | Avatar: Commander's Bundle (not a deck); Hobbit: Scene Boxes; Spider-Man page 404 | Avatar/Hobbit yes; Spider-Man **404** |
| S29 | https://draftsim.com/no-spiderman-commander-decks/ and https://draftsim.com/no-last-airbender-commander/ (via search) | No Spider-Man / no Avatar Commander decks | community | 2025 | Corroborates absence of precons | Search snippets only (community) |
| S30 | Scryfall API (api.scryfall.com/cards/search, unique=prints) | Printing history | card data | 2026-10-13 | New art / new flavor text detection for every card in the 10 decks | Yes |

No designer article exists for Foundations Commander, I searched for one; the only official texts are S5, S6, S7.
No designer article exists for any of the four Secret Lair decks beyond the announcement/decklist pages (S12-S15).

---

## 2. Inventory check

### 2a. My product lines vs `--list`

Every official decklist I loaded matches the data card-for-card by name (I parsed the official pages and diffed them against
`research_decklist.py --json`): all five FDC decks, Multiverse Reforged, Hatsune Miku, Goblin Storm, 20 Ways to Win,
Everyone's Invited! `[VERIFIED: S3, S6, S12-S15]`. Differences:

- **FDC new-card count.** The official page lists 99 non-foil cards with no "new-to-Magic" line `[VERIFIED: S6]`; the data
  marks 0 new cards. Consistent: every FDC card is a reprint. Each commander has new art and new flavor text
  `[VERIFIED: card data]`.
- **Multiverse Reforged new-card count.** Official: "98 Non-foil cards, including 16 new-to-Magic cards" plus two foil
  commanders `[VERIFIED: S3]` = 18 new FRC cards (FRC #1-18). The data says 20 new: it also counts **Fatehold Charm** and
  **Plan for All Outcomes**, which are printed as FRA (main set) cards in the deck and premiere the same day. Not an error,
  but a definitional difference: "new in product" vs "new-to-Magic in the Commander product". mtg.wiki says 18 (community).
- **Odds and Ends (Secret Lair, Yennett, Cryptic Sovereign) is missing from our data.** Official decklist 2026-09-27, sale
  window 2026-09-28 to 09-29 inside the research window; most orders ship July 2027 `[VERIFIED: S16]`. Probably absent
  because MTGJSON/Scryfall hasn't cataloged an unshipped product yet `[INFERRED]`.
- **SLD dates.** Data dates 20 Ways to Win 2024-12-04; official sale start was 2024-12-02 `[VERIFIED: S12]`. Hatsune Miku
  (2026-08-10) and Odds and Ends used 24-hour order windows with most copies shipping in 2027 `[VERIFIED: S15, S16]`,
  so "release date" for these means sale date, not availability.
- **Naming.** Data id `EveryoneSInvited_SLD` and `...CollectorSEdition...` are apostrophe-mangled ids; the display names are right.

### 2b. Every official Commander preconstructed deck released 2024-10-13 to 2026-10-13

| Release | Product (set) | Decks | In `--list`? | Source |
|---|---|---|---|---|
| 2024-12-02 (sale) | Secret Lair Commander Deck: 20 Ways to Win (SLD) | 1 | Yes (dated 12-04) | S12 |
| 2025-02-14 | Aetherdrift Commander (DRC) | Living Energy, Eternal Might | Yes | S19 (aetherdrift-commander-decklists, 2025-01-24) |
| 2025-04-11 | Tarkir: Dragonstorm Commander (TDC) | Abzan Armor, Jeskai Striker, Sultai Arisen, Mardu Surge, Temur Roar | Yes | tarkir-dragonstorm-commander-decklists (2025-03-25) |
| 2025-05-12 | Secret Lair Commander Deck: Everyone's Invited! (SLD) | 1 | Yes | S13 |
| 2025-06-13 | FINAL FANTASY Commander (FIC) | Revival Trance, Limit Break, Counter Blitz, Scions & Spellcraft (+ 4 Collector's Editions) | Yes (8 ids) | final-fantasy-commander-decklists (2025-05-12) |
| 2025-08-01 | Edge of Eternities Commander (EOC) | World Shaper, Counter Intelligence | Yes | edge-of-eternities-commander-decklists (2025-07-10) |
| 2026-01-23 | Lorwyn Eclipsed Commander (ECC) | Dance of the Elements, Blight Curse | Yes | lorwyn-eclipsed-commander-decklists (2026-01-06) |
| 2026-03-06 | TMNT Commander (TMC) | Turtle Power! | Yes | teenage-mutant-ninja-turtles-commander-decklist (2026-02-18) |
| 2026-04-24 | Secrets of Strixhaven Commander (SOC) | Silverquill Influence, Prismari Artistry, Witherbloom Pestilence, Lorehold Spirit, Quandrix Unlimited | Yes | secrets-of-strixhaven-commander-decklists (2026-04-01) |
| 2026-05-18 (sale) | Secret Lair Commander Deck: Goblin Storm (SLD) | 1 | Yes | S14 |
| 2026-06-26 | Marvel Super Heroes Commander (MSC) | Avengers Assemble, Wakanda Forever, The Fantastic Four, Doom Prevails (+ 4 Collector's Editions) | Yes (8 ids) | marvel-super-heroes-commander-decklists (2026-06-11) |
| 2026-08-10 (sale) | Secret Lair Commander Deck: Hatsune Miku (SLD) | 1 | Yes | S15 |
| 2026-09-28 (sale) | Secret Lair Commander Deck: Odds and Ends (SLD) | 1 | **No** | S16 |
| 2026-10-02 | Foundations Commander (FDC) | Calling All Angels, Keen Engineering, Wretched Ranks, Reign of Dragons, Tramplesaurus Rex | Yes | S6 |
| 2026-10-02 | Reality Fracture Commander (FRC) | Multiverse Reforged | Yes | S3 |

**Distinct decklists in the window: 36** (35 in our data + Odds and Ends; corrected 2026-10-14, see
docs/audits/2026-10-14-design-audit.md). Our `--list` has 43 ids because the 8 Collector's
Edition ids duplicate 8 lists.

Omissions and edge cases, both directions:

- **Collector's Editions are not separate decks.** FINAL FANTASY's page says they contain the same cards as the regular
  decks, with surge foil on all 100 `[VERIFIED: final-fantasy-commander-decklists]`; Marvel Super Heroes sells the same
  Collector's Edition format `[VERIFIED: marvel-super-heroes-commander-decklists]`. Counting them would double-weight FIC and MSC
  in any statistics. Recommend dedup by decklist.
- **Duskmourn Commander (DSC: Miracle Worker, Death Toll, Jump Scare!, Endless Punishment) released 2024-09-27**, 16 days
  before the window opens `[VERIFIED: duskmourn-house-of-horror-commander-decklists]`. Correctly excluded; worth a note
  because it is the most recent pre-window precon set and the decklist article ran on 2024-09-12.
- **Sets in the window with no Commander decks:** Foundations 2024 (product lineup has Play/Collector Boosters, Bundle,
  Jumpstart, Starter Collection, Beginner Box, no Commander decks `[VERIFIED: S7]`); Avatar: The Last Airbender (a
  "Commander's Bundle" of boosters plus Commander staples, not a deck `[VERIFIED: S28]`); The Hobbit (Scene Boxes `[VERIFIED: S28]`);
  Marvel's Spider-Man (no precons; community sources and a Hasbro CEO remark reported by them; official product page
  404'd, so `[UNRESOLVED]` from primary sources). These are correctly absent.
- **Foundations Commander is a real Commander precon line despite being an intro product.** It is marketed under Foundations
  and introduced as decks "designed to introduce the Commander format to new players" `[VERIFIED: S6]`. Include it. Note the
  image asset ids on the official page carry the code `MTGSC2` (e.g., "0007_MTGSC2_SCBrdls: Lathliss, Dragon Queen")
  `[VERIFIED: S6]`, which reads like "Starter Commander 2" `[INFERRED]`, and 22 of 68 non-basic Reign of Dragons cards were also in
  the 2022 Starter Commander Decks (SCD) `[VERIFIED: card data]`. mtg.wiki says the design is like the 2022 Starter Commander
  decks and that the FDC code was borrowed from the Foundations Starter Collection (community, S11).
- **Universes Beyond decks** in the window (FIC, TMC, MSC, Hatsune Miku as a licensed Secret Lair) are all present.
- **MTGO-only or Arena-only Commander decks:** none found `[UNRESOLVED]` (searched; no source). MTG Arena has no Commander
  precons.
- **Not yet in window:** Star Trek is November 2026 `[VERIFIED: S18]`; a rumored Spider-Man precon for December 2026 is an
  unconfirmed leak (community).
- **Other Secret Lair Commander decks are outside the window:** Heads I Win, Tails You Lose (2021), From Cute to Brute,
  Angels: They're Just Like Us but Cooler and with Wings, Raining Cats and Dogs (January 2024) (community, S17).
- **Should Secret Lair decks count as "Commander precons"?** They are 100-card ready-to-play Commander decks sold through the
  Secret Lair storefront, designed by Studio X or a Wizards designer `[VERIFIED: S12-S16]`. They are not set-attached and are
  limited/print-to-demand. I'd keep them, flagged as a separate product class: their creative brief is an art or licensed
  concept, not a setting.

---

## 3. Case-study notes per source

### S1 + S2: Rosewater, "Reality Check" Parts 1-2 (set design, with Verhey on the Commander deck)

**Premise.** Jace builds an alternate Multiverse, the Echoverse, where he rewrites history so that certain horrors never
existed; Rosewater's example list is Nicol Bolas, the Eldrazi and the Phyrexians `[VERIFIED: S1]`.

**The central creative problem is legibility.** A what-if card only lands if you know the normal version. Rosewater's example:
an icy Chandra only reads as a twist if you know Chandra is a fire mage `[VERIFIED: S1]`. Planar Chaos (2007) is named as the
earlier what-if set that went wrong, in part because the theme was "inside baseball" `[VERIFIED: S1]`. The set's fix was
echoed pairs: the main-Multiverse card and its Echoverse double in the same booster, always in different colors, each pair
built by picking one core aspect of the character and contrasting it `[VERIFIED: S1]`.

**Commander design (Verhey, in S2).** Verhey describes the job as an unusual one-deck Commander product that could use deep-cut
Magic references and new versions of beloved characters; he "called dibs" `[VERIFIED: S2]`. The team picked a theme they say
was never done before, Polymorph, because it "felt so true to Jace", turning creatures from one reality into his own creations
(paraphrase) `[VERIFIED: S2]`. Tom Chitwood, then a game design intern and this deck his first project, built the original
decklist, tried themes, designed cards and tuned the mana base; Verhey says the core of the deck carries his fingerprints
`[VERIFIED: S2]`. The deck design was started early so Chitwood could be tried out on it `[VERIFIED: S2]`.

**Concepts that died in the set and survived in the deck.** Vision design first tried ten two-color archetypes, each a
reshaped plane (Zendikar without Eldrazi in green, Mirrodin without Phyrexia in blue). Feedback from March of the Machine
said a many-plane story was too broad, so the set focused on one plane and only glimpsed others `[VERIFIED: S2]`. Creative
then picked "Mirrodin Pure" (the Phyrexian-free outcome teased in 2011) and rejected it as too inside-baseball and
logically wrong (in the Echoverse the Phyrexians never existed, so it's just Mirrodin) `[VERIFIED: S2]`. The art made in 2011
for the "Mirrodin Pure" sample card finally appears on a card in the Reality Fracture Commander deck; the image shown is
**Darksteel Angel** `[VERIFIED: S2]`. Rosewater lists "glimpsing other worlds" as one what-if technique and says the
Commander deck "goes all in" on it `[VERIFIED: S2]`.

**Other named what-if techniques** that the Commander deck also uses: spell tweaks, color shifts (Planar Chaos style but
within the color pie), flavor bends, completing cycles `[VERIFIED: S2]`.

### S8: MagicCon Amsterdam press panel (Wargamer report)

- Rosewater: the original ten-reshaped-worlds plan had execution problems, but some of the ideas carried over to the
  Commander deck `[VERIFIED: S8, press report]`.
- Roy Graham (head of story): precons are a tool for including material that would otherwise take over the set; the deck still
  has lore tidbits without the ten-plane structure (paraphrase) `[VERIFIED: S8, press report]`.
- Ben Bleiweiss (product architect): many fan-favorite characters are dead in canon, and putting their alternate versions in the
  main set would have meant pairing them with dead "regular" versions; the Commander deck avoids the pairing `[VERIFIED: S8, press report]`.

So the Commander deck's reference list was shaped by a **structural constraint of the main set** (echoed pairs need a living
main-Multiverse twin) plus a **creative leftover** (the dropped ten-plane idea). That explains why the deck's new legends come
from ten different planes and why several are canonically dead characters `[INFERRED]`.

### S9: Polygon interview via mtg.wiki (community summary; original not loaded)

Verhey reportedly said they made only one deck, built on the set's villain with an interesting mechanic, because players
preferred that to familiar themes; that a single deck had to be unique, hence a rare color combination (four colors, no
green) and an unusual archetype; and that the deck could hold characters who can't appear in the main set `[community, S9]`.
Treat as supporting only.

### S4: The Legends of Reality Fracture (story team)

Each new Commander-deck legend gets a bio that explains the inversion, and each bio's central detail is the card's mechanic
`[VERIFIED: S4]` + `[INFERRED]` for the mapping:

| Card | Normal version | Echoverse bio (paraphrased) | Rules-text expression |
|---|---|---|---|
| Ob Nixilis, the Ascended (mono-W Angel) | demon planeswalker | a general freed from his demonic contract by Capenna's angels | destroys tapped enemy creatures; makes Angels after lifegain |
| Avacyn, Angel of Horror (mono-B) | Avacyn, Angel of Hope (W) | asks her faithful for faith beyond death, raises fallen followers; jailed her sister angels | deathtouch; your dead nontoken creatures return at end step |
| Omnath, Locus of the Void (colorless) | Omnath, Locus of Mana (G) | an apocalypse-myth elemental that eats mana along Zendikar's leylines | grows with unspent mana, converts mana to colorless, landfall adds {C}{C} |
| Nissa, Leyline Tamer (WUBR, no green) | green Nissa | leads an elf revolt against a Kor Empire, using the kor's own hedron network | landfall draws and reveals a creature onto the battlefield |
| Dack Fayden, Helping Hand (mono-W) | Dack the thief (U/R) | Fiora's beloved philanthropist with a golden hand | reveals creatures and gives one to each opponent, goaded |
| Jhoira, Weatherlight Corsair (mono-B) | Jhoira the artificer | infamous sky pirate of the Weatherlight | steals a historic permanent from an opponent's library |
| Venser, Fervent Forger (mono-R) | Venser the artificer (W/U) | teleporting magical thief, Jhoira's first mate | flash; copies an opponent's spell or permanent |
| Niv-Mizzet, Ghost Counsel (W/B Spirit Dragon) | Niv-Mizzet, the Firemind (U/R) | bought his way onto the Orzhov Ghost Council via life-insurance policies | pay life to draw on lifegain; drain |
| Tamiyo, Upriser Crowned (R/W) | Tamiyo the scholar (U) | a revolutionary who took Kamigawa's throne | monarch; stuns attackers |
| Memnarch, the Warden (colorless) | Memnarch the villain | Karn's devoted helper making Mirrodin a utopia, with his Myr | makes Myr, draws per artifact |
| Ginger, Queen of Sweets (artifact Food Noble) | Gingerbrute (Eldraine) | a cookie queen whose kingdom rose out of a bakery | monarch; Gingerbrute tokens |
| The Ur-Sphinx (W/U/B) | The Ur-Dragon (5c) | the progenitor of every sphinx, parent of Hexhaven's elder sphinxes | eminence for Sphinxes |
| Akroma, Angel of Fury (reprint) | Akroma, Angel of Wrath | a fury angel made by Nivea for revenge | reprint; the 2007 Planar Chaos what-if card |

### S3, S5: official decklist + buyer's guide (marketing copy, but it tells you what the designers want noticed)

S3 picks three cards to headline: a mono-white Ob Nixilis, a mono-black Avacyn, a colorless Omnath `[VERIFIED: S3]`. All
three are color inversions, the most legible kind of what-if (Rosewater's legibility point, S1). S5 pitches the play pattern
in story terms: Jace cheats his versions of famous legends onto the battlefield; turn a creature token into Darksteel Angel
`[VERIFIED: S5]`. S5 also positions MR as a deck for players who want "a more intricate approach" and the FDC decks as the
place new players start `[VERIFIED: S5]`.

### S5, S6, S7, S11: Foundations Commander

- Purpose: designed to introduce Commander to new players; each mono-color deck runs a simple, straightforward strategy
  "like artifacts, big creatures, or Dragons" `[VERIFIED: S6]`.
- Inspiration: "inspired by the gameplay of" Foundations; each showcases one of Commander's most popular themes `[VERIFIED: S5]`.
- The S5 pitch for each deck is archetype-first. Reign of Dragons is pitched as Lathliss "brings the heat", race ahead with
  Treasure, cast the biggest Dragon you can `[VERIFIED: S5]`. Calling All Angels: each Angel makes the next one bigger.
  Wretched Ranks: sacrifice a big creature for a Zombie horde. No plot, no setting.
- S5 even suggests putting a Reality Fracture legend (Liliana the Repentant) into Wretched Ranks or replacing Gisa with it
  `[VERIFIED: S5]`: the intro decks are framed as a shell to customize, not a story.
- Every card is a reprint `[VERIFIED: S6 + card data]`. Product contents include a Monarch helper token in four of five decks
  `[VERIFIED: S6]`.

### S12-S16: Secret Lair Commander announcements

- **20 Ways to Win**: designer Daniel Holt, Senior Game Designer `[VERIFIED: S12]`. Premise is a joke on the format's normal
  three win routes; the ten new-art cards share one recurring character, a tanuki trickster spirit "making mischief and
  turning tables" `[VERIFIED: S12]`.
- **Everyone's Invited!**: designed by Megan Smith and Victoria Spurling (Studio X); the deck combines typal strategies from many
  creature types in one deck via Shapeshifters; each new artwork hides motifs from iconic creature types `[VERIFIED: S13]`.
- **Goblin Storm**: designed by Eli Rice and Carmen Klomparens (Studio X); strategy is literally "play Goblins and wield a
  storm of spells"; all new art by Wizard of Barge; three non-foil reprints get new art showing "impulsive" goblin scenes
  `[VERIFIED: S14]`.
- **Hatsune Miku**: designed by Carmen Klomparens (Studio X); the deck "knows exactly what it wants to do": creatures,
  lifegain, build up (paraphrase); Trostani, Selesnya's Voice is the commander under the flavor name "Miku, Song of the People";
  14 new borderless pieces by Japanese artists including KEI, Miku's original software-package illustrator `[VERIFIED: S15]`.
- **Odds and Ends** (not in data): designed by Megan Smith; Yennett casts odd-mana-value spells free; Ricardo Cavolo art
  `[VERIFIED: S16]`.

---

## 4. Answers to the research questions

**Q1. What comes first?**
- *Reality Fracture Commander:* the character and the set's story premise came first (one deck, the set's villain), then a
  mechanic chosen because it expresses the character (polymorph = Jace replacing creatures with his creations), then a rare
  color identity chosen to stand out `[VERIFIED: S2]` + `[community, S9]` for the color choice.
- *Foundations Commander:* the archetype and the mono-color identity come first; the products are described entirely in
  strategy terms ("artifacts, big creatures, or Dragons") `[VERIFIED: S6]`. The commander is an existing legend that does the
  archetype `[INFERRED]`.
- *Secret Lair:* a concept comes first, and it's either an art/character concept (tanuki trickster, Wizard of Barge goblins,
  Hatsune Miku) or a joke/premise phrase ("20 ways to win", "everyone's invited") that also names a mechanical filter
  (alternate wins; every creature type) `[VERIFIED: S12-S15]` + `[INFERRED]` that the phrase doubles as the filter.

**Q2. From a broad universe to a specific deck.** For MR the "universe" was the whole Multiverse rewritten, and the narrowing
happened by elimination. The set chose one plane (Hexhaven/Strixhaven), and the Commander deck absorbed the many-planes
idea the set dropped `[VERIFIED: S2, S8]`. The deck then needed a single mechanical lens that could hold ten planes' worth of
characters: polymorph, which makes "other worlds' creatures turning into Jace's versions" the thing you do every game
`[INFERRED]`.

**Q3. How characters and moments get a card.** In MR, three filters are visible:
1. *Can't be in the main set.* Characters without a living main-Multiverse twin to pair with (the dead ones) went to the
   Commander deck `[VERIFIED: S8]`. Several of the deck's legends are canonically dead in the main timeline (Avacyn, Dack Fayden,
   Venser, Memnarch) `[INFERRED from Magic canon; not stated per card by WotC]`.
2. *Legible inversion.* Each new legend flips one well-known trait (demon→angel, thief→philanthropist, hope→horror,
   villain→caretaker, scholar→revolutionary, Izzet→Orzhov) and usually its color `[VERIFIED: S4]`. This matches Rosewater's
   "pick one core aspect and contrast it" rule for echoed pairs `[VERIFIED: S1]`.
3. *Deep cuts for enfranchised players.* Gingerbrute as a queen, Kobolds of Kher Keep, the Ur-Sphinx (an answer to the Ur-Dragon),
   the "Mirrodin Pure" art, Planar Chaos's Akroma. Verhey says the product was meant to tap deep-cut references `[VERIFIED: S2]`.
   Note the tension with Rosewater's "inside baseball" worry: the set avoided deep cuts, the Commander deck, aimed at
   experienced players (S5), leaned into them `[INFERRED]`.

In Reign of Dragons, no character selection is visible beyond the commander; the only other story character is Sarkhan
(Sarkhan, Dragon Ascendant) `[VERIFIED: card data]`.

**Q4. Which become mechanics.** In MR the character twist becomes the rules text almost every time (table in S4 notes). The
one deck-level mechanic is polymorph: Jace's -3, Nissa's landfall, Mass Polymorph, Synthetic Destiny, Proteus Staff
`[VERIFIED: card data]`. Supporting text on the new cards extends "reveal until you find a creature" to theft (Jhoira reveals an
opponent's library) and gifts (Dack reveals creatures for opponents) `[VERIFIED: card data]`, so the polymorph verb is
re-flavored three ways: transform (Jace), steal (Jhoira), give (Dack) `[INFERRED]`.

**Q5. Alternatives considered and rejected.** For the set: ten plane-archetypes; Mirrodin Pure as the setting; normal amass
alongside "amass Jace" (rejected because the Gatewatch isn't building an army) `[VERIFIED: S2]`. For the Commander deck:
Chitwood "trying out different themes" before polymorph `[VERIFIED: S2]`; the specific alternatives are not described
`[UNRESOLVED]`. For FDC and SLD: no accounts `[UNRESOLVED]`.

**Q6. How reprints represent things.**
- *MR:* reprints mostly do jobs: token makers (Elspeth, Secure the Wastes, Lingering Souls, Grand Crescendo, Shark Typhoon,
  Skrelv's Hive, Dreadhorde Invasion) and big polymorph hits (Archon of Cruelty, Archfiend of Despair, Serra's Emissary, Overlord of
  the Mistmoors). Story is carried by **new art and new flavor text on staples**: Sol Ring, Arcane Signet, Command Tower and Reflecting
  Pool all got new art and new flavor text that quotes Jace, Tam or Vraska or comments on Jace's world `[VERIFIED: card data]`.
  One reprint is a story reference in itself: Akroma, Angel of Fury, the original Planar Chaos what-if, with new art and a lore bio
  `[VERIFIED: card data, S4]`.
- *Reign of Dragons:* reprints are chosen by creature type and keyword. 38 of 68 non-basic cards say "Dragon" in name, type or
  rules text `[VERIFIED: card data]`. Flavor rides on names (Dragon's Hoard, Orb of Dragonkind, Dragonlord's Servant,
  Dragonspeaker Shaman, The Elder Dragon War) and on relationships already printed (kobolds and goblins serving dragons:
  Minion of the Mighty, Nogi, Dragonlord's Servant) `[INFERRED]`. The one reprint whose text names the commander is Carnelian
  Orb of Dragonkind (its Foundations 2024 flavor text mentions Lathliss) `[VERIFIED: card data]`.
- *Secret Lair:* reprints are re-skinned by art (all four decks) and, only for the licensed deck, flavor names (Miku)
  `[VERIFIED: S12-S15, card data]`. See Q11.

**Q7. When the weaker card is the better creative choice.**
- MR runs **18 creatures, every one mana value 6 or more** (Dack, Ginger, Jhoira, Niv-Mizzet, Tamiyo, Venser at 6, up to
  Memnarch at 10) `[VERIFIED: card data]`. Cheap creatures would make the deck smoother but would make polymorph whiff into a
  small creature; all small bodies are tokens instead `[INFERRED]`. The design cost is real (a top-heavy deck), and it is paid
  so that every polymorph reveal lands on a big Echoverse legend or angel.
- Teferi's Reproach and Dack Fayden are low-power, political cards whose value is the joke/character `[INFERRED]`.
- In Reign of Dragons, small dragon-flavored role-players (Firespitter Whelp, Dragonmaster Outcast, Dragonlord's Servant) are
  kept over stronger generic red cards `[INFERRED]`.

**Q8. Avoiding generic typal decks.** Reign of Dragons does not avoid it, by design: it is a mono-red Dragon typal deck,
which is the brief for an intro product `[VERIFIED: S6]`. It reaches some texture through Dragon-adjacent relationships
(kobold worshippers, goblin servants, Sarkhan becoming a dragon, a hoard) `[INFERRED]`. MR avoids it by having no creature type
at all: the shared identity is "Echoverse version of a famous legend", and the deck's verb (polymorph) is the story `[INFERRED]`.

**Q9. Constraints that kill or shape ideas.** Booster structure (echoed pairs need a living twin) pushed dead characters into
the deck `[VERIFIED: S8]`. Story breadth feedback (March of the Machine) killed the ten-plane set structure `[VERIFIED: S2]`.
Legibility (the "inside baseball" problem) killed Mirrodin Pure as the setting `[VERIFIED: S2]`. In FDC, simplicity for new
players constrains everything to one color and one strategy `[VERIFIED: S6]`.

**Q10. Preserving the fantasy when mechanics change.** No FDC/SLD/FRC Commander source describes a mechanic changing in
development `[UNRESOLVED]`. The closest is the set's "amass Jace" being renamed "empower Jace" for rules accuracy while
keeping the Jace-token fantasy `[VERIFIED: S2]`; MR includes two empower Jace cards (Fatehold Charm, Plan for All Outcomes).

**Q11. New cards, art, treatments, names.**
- *MR:* 18 new FRC cards; the commander and backup commander are borderless foil `[VERIFIED: S3]`; new art and new flavor text on
  five reprinted staples/lands (Sol Ring, Arcane Signet, Command Tower, Reflecting Pool, plus new art on Akroma) `[VERIFIED: card data]`;
  the new Turbulent land cycle is a story channel (all three flavor texts are Tam's field notes doubting the Theorist)
  `[VERIFIED: card data]`. Token sheet is built for the deck: Spirit // Jace token, Gingerbrute // Myr, Kobolds of Kher Keep //
  Phyrexian Mite `[VERIFIED: S3]`.
- *FDC:* the only new creative is on the five commanders (new borderless art + a new flavor line each) and on a couple of other
  cards (Breath Weapon in Reign of Dragons; Whiptongue Hydra in Tramplesaurus Rex) `[VERIFIED: card data]`. No flavor names.
- *SLD:* the new art budget goes to the cards that state the premise. In 20 Ways to Win, 9 of the 10 borderless cards are
  win conditions or the commander (plus Sol Ring) `[VERIFIED: S12, card data]`. In Hatsune Miku, the flavor-named cards are the
  commander and three "Voice"/song cards `[VERIFIED: S15, card data]`. In Goblin Storm, the new art covers Zada, Krenko, the storm
  spells Empty the Warrens and Grapeshot, and goblin staples `[VERIFIED: S14, card data]`.
- *SLD new flavor text is the main re-flavoring tool, and it re-reads the card's own name.* Printing comparison shows new flavor
  text on 7 cards in 20 Ways to Win, 8 in Everyone's Invited!, 14 in Goblin Storm and 10 Miku-specific lines in Hatsune Miku
  `[VERIFIED: card data]`. The lines treat the existing card name as a pun on the premise: Grapeshot becomes a complaint about bad
  grapes; Raise the Palisade turns a "keep out" wall into a cookout; Taurean Mauler "drops beats"; Finale of Devastation becomes a
  concert finale (its flavor text is an encore chant); Felidar Sovereign and Helix Pinnacle become the tanuki's victories (a
  snickering king, a beaten buffet) `[VERIFIED: card data]` + `[INFERRED]` for the pun reading. So an off-theme name is not
  discarded; it is recaptioned.

**Q12. Process differences.**
- *Original Magic setting with a story deck (FRC):* designer + story team; lore bios written for each Commander legend;
  references chosen by story structure and by what the main set couldn't hold `[VERIFIED: S2, S4, S8]`.
- *Intro product (FDC):* archetype first, all reprints, flavor limited to the commander's new art/flavor text and the natural
  flavor of typal card names `[VERIFIED: S6, card data]`.
- *Licensed Secret Lair (Miku):* the licensed character lives in the art (14 new pieces by Japanese artists) and in flavor names
  on four cards; the strategy (go-wide lifegain, Selesnya) is a generic Commander shell chosen to match "voice/song" names
  `[VERIFIED: S15]` + `[INFERRED]` for the name-matching.
- *Joke/premise Secret Lair (20 Ways to Win, Everyone's Invited!):* the premise is a mechanical filter (alternate win cards;
  changelings and every-type cards), dressed by one art concept `[VERIFIED: S12, S13]`.

**Q13. What decklists alone show vs what needs a designer.** Decklists show: MR's creature-curve discipline, the polymorph
package, which staples got new creative, the token sheet's story links, and the Phyrexian/Bolas mismatches (below). They do
not show: why polymorph beat other themes, why these ten planes, that dead characters were routed to the deck because of
booster pairing, or that Darksteel Angel's art is the 2011 "Mirrodin Pure" sample. Those needed S2, S4 and S8.

---

## 5. Deck analysis

### Reign of Dragons (FDC, mono-red, Lathliss, Dragon Queen): DEEP

- **Central fantasy:** you are the dragon queen, and every dragon you summon brings another.
- **Verbs:** ramp (Treasure, rocks, cost reducers), cast big Dragons, multiply them (Lathliss, Utvara Hellkite, Skyline Despot),
  burn on arrival (Scourge of Valkas, Dragon Tempest), sweep the ground (Breath Weapon, Magmaquake), attack in the air.
- **How gameplay expresses the fantasy:** Lathliss's trigger is the fantasy in one line: each nontoken Dragon brings a 5/5
  Dragon token. The rest is a typal support web: Dragon cost reducers (Dragonspeaker Shaman, Dragonlord's Servant, Nogi, Herald's
  Horn), Dragon-only mana (Orb of Dragonkind, Haven of the Spirit Dragon), Dragon payoffs (Crucible of Fire, Dragon Tempest,
  Dragonstorm Globe) `[VERIFIED: card data]`.
- **Recognizable cards (5-10):** Lathliss, Dragon Queen; Utvara Hellkite; Dragon's Hoard; Orb of Dragonkind; Carnelian Orb of
  Dragonkind (names Lathliss); Sarkhan, Dragon Ascendant; Minion of the Mighty; Nogi, Draco-Zealot; Breath Weapon; The Elder
  Dragon War.
- **Where flavor is thin:** about a third of the deck is color-generic staples (Lightning Bolt, Chaos Warp, Blasphemous Act, Sol Ring,
  Commander's Sphere, Swiftfoot Boots, Thrill of Possibility, Count on Luck) and off-plane pieces (Hazoret's Monument, Basilisk
  Collar) `[VERIFIED: card data]`. No queen/court story beyond the commander: the dragons come from ten planes (Tarkir, Theros,
  Kamigawa, Dominaria, Bloomburrow, Ravnica...) with no shared setting `[VERIFIED: card data]`. 23 of 63 audited cards have no
  reference at all.
- **Flavor integration: 3/5** `[INFERRED]`. The fantasy is clear and the commander's text is the fantasy, which is exactly
  what an intro deck needs. It loses points for having no setting, no new creative beyond two cards, and generic
  staples. It gains points for the kobold/goblin servant relationships and the hoard/treasure metaphor, which make "dragon
  queen and her court" readable without any text.

### Multiverse Reforged (FRC, WUBR, Jace, Multiverse Architect): DEEP

- **Central fantasy:** you are Jace the Theorist, overwriting reality, replacing ordinary creatures with your rewritten versions
  of the Multiverse's legends.
- **Verbs:** make tokens, polymorph them (Jace -3, Mass Polymorph, Synthetic Destiny, Proteus Staff, Nissa's landfall), steal
  and copy (Jhoira, Venser), give away (Dack), become the monarch (Ginger, Tamiyo), protect (Flawless Maneuver, Grand Crescendo,
  Teferi's Reproach).
- **How gameplay expresses the fantasy:** the deck's whole engine is the sentence "turn creatures from one reality into Jace's
  creations" `[VERIFIED: S2]`. Small bodies come only from tokens; every real creature is mana value 6+ and most are new
  Echoverse legends or legendary-scale angels `[VERIFIED: card data]`, so each polymorph turns a 1/1 into a famous character's
  alternate self. The Echoverse legends' own text repeats the reveal-until pattern in story-specific ways (Jhoira steals from
  libraries, Dack gives creatures away, Nissa reveals on landfall) `[VERIFIED: card data]`.
- **Recognizable cards:** Jace, Multiverse Architect; Nissa, Leyline Tamer; Ob Nixilis, the Ascended; Avacyn, Angel of Horror;
  Omnath, Locus of the Void; Dack Fayden, Helping Hand; Darksteel Angel; Mass Polymorph; Akroma, Angel of Fury; Reflecting Pool.
- **Where flavor is thin:** the token makers and removal are generic reprints (33 of 67 audited cards carry no reference). Some
  token makers contradict the premise. Skrelv's Hive and White Sun's Twilight make Phyrexian Mites, Dreadhorde Invasion is Bolas's
  army, Synthetic Destiny's flavor text names Jin-Gitaxias, and the token sheet pairs Kobolds of Kher Keep with a Phyrexian Mite
  `[VERIFIED: card data, S3]`, all in a world where Jace erased Bolas and the Phyrexians `[VERIFIED: S1]`. A charitable reading is that
  tokens represent the old reality that Jace's polymorph overwrites, which fits Verhey's description `[INFERRED]`, but no source says
  this was intended `[UNRESOLVED]`. Ten planes in one deck also means no single setting; the glue is the premise, not a place.
- **Flavor integration: 5/5** `[INFERRED]`. The commander's signature ability is the story's central act; nearly every new
  card is an inversion that is legible on its face and whose rules text carries the inversion; staples were given new art and
  story flavor text; the creature suite was built so the story verb lands every time. The Phyrexian/Bolas token makers are
  the one visible seam.

### Calling All Angels (FDC, mono-W, Giada, Font of Hope): light
- **Fantasy:** a growing host of angels. **Verbs:** cast Angels, each one bigger than the last (Giada), make Angel tokens, wipe and rebuild.
- **Expression:** Giada's +1/+1 counters per Angel make the "host grows" fantasy mechanical `[VERIFIED: card data]`; Angel typal
  reprints dominate (Lyra Dawnbringer, Linvala, the Preserver, Sephara, Righteous Valkyrie, Herald of Eternal Dawn). Odd pieces:
  Clue makers (Wojek Investigator, Search the Premises, Angelic Sleuth) for card draw, which the token sheet supports (Angel // Clue).
- **Recognizable:** Giada, Lyra Dawnbringer, Linvala, Angel of Vitality, Angelic Field Marshal, Sunblast Angel.
- **Thin:** generic white removal and rocks; no setting. Commander got new art and flavor text (a line about making her city
  something to be proud of) `[VERIFIED: card data]`.
- **Integration: 3/5** `[INFERRED]`. Clear archetype, flavor carried by creature type.

### Keen Engineering (FDC, mono-U, Sai, Master Thopterist): light
- **Fantasy:** an artificer whose workshop builds a fleet of thopters and ever-bigger constructs.
- **Verbs:** cast artifacts, make Thopters, sacrifice artifacts to draw, cast a huge construct.
- **Expression:** Sai's trigger (artifact spell → Thopter) is the fantasy; thopter and myr support (Thopter Fabricator, Thopter Spy
  Network, Whirler Rogue, Myr Battlesphere, Palladium/Silver/Shimmer Myr) and big constructs (Darksteel Juggernaut, Steel Hellkite,
  Skysovereign) `[VERIFIED: card data]`.
- **Recognizable:** Sai, Thopter Fabricator, Whirler Rogue, Master of Etherium, Myr Battlesphere, Skysovereign.
- **Thin:** generic counterspells and blue card draw. New creative only on Sai `[VERIFIED: card data]`.
- **Integration: 3/5** `[INFERRED]`.

### Tramplesaurus Rex (FDC, mono-G, Ghalta, Primal Hunger): light
- **Fantasy:** stomping dinosaurs and giant beasts. **Verbs:** ramp, cast huge creatures cheaply (Ghalta), trample over blockers.
- **Expression:** the deck name is a pun that names the keyword. 11 Dinosaurs (Ghalta, Carnage Tyrant, Gigantosaurus, Regal
  Imperiosaur, Ripjaw Raptor, Verdant Sun's Avatar, Terrian, Thrashing Brontodon...) and 11 cards with trample in their text
  (Overwhelming Stampede, Garruk's Uprising, Ram Through, Rhonas, Surrak and Goreclaw...) `[VERIFIED: card data]`. Mixed types
  otherwise: Spiders (Arasta, Arachnogenesis), Elf mana dorks, Hydras.
- **Recognizable:** Ghalta, Gigantosaurus, Regal Imperiosaur, Ripjaw Raptor, Carnage Tyrant, Overwhelming Stampede.
- **Thin:** not a Dinosaur typal deck; it's "big creatures" with dinosaur seasoning `[INFERRED]`. New creative on Ghalta (new art;
  flavor text is a Huatli quote about her age) and Whiptongue Hydra `[VERIFIED: card data]`.
- **Integration: 3/5** `[INFERRED]`. The name-pun does more flavor work than any card except Ghalta.

### Wretched Ranks (FDC, mono-B, Ghoulcaller Gisa): light
- **Fantasy:** a necromancer raising an endless zombie horde. **Verbs:** sacrifice, make Zombies, recur, drain.
- **Expression:** Gisa turns a sacrificed creature's power into Zombie tokens `[VERIFIED: card data]`; zombie lords and makers (Death
  Baron, Lord of the Undead, Cemetery Reaper, Army of the Damned, Grave Titan, Diregraf Colossus, Endless Ranks of the Dead) and drain
  (Gray Merchant, Tendrils of Corruption).
- **Recognizable:** Gisa, Grave Titan, Army of the Damned, Diregraf Colossus, Cemetery Reaper, Gray Merchant.
- **Thin:** Phyrexian Arena, generic removal. New creative on Gisa (new art; new flavor text places her under Innistrad's moon)
  `[VERIFIED: card data]`.
- **Integration: 3.5/5** `[INFERRED]`. Gisa is a story character with a setting (Innistrad), and many Innistrad zombie cards
  (Cryptbreaker, Diregraf Colossus, Headless Rider, Geier Reach Sanitarium) give it a home plane.

### 20 Ways to Win (SLD, 5-color, Go-Shintai of Life's Origin): light
- **Fantasy/joke:** a trickster who wins in absurd ways; the title is the brief. **Verbs:** assemble alternate win cards and
  protect your enchantments.
- **Expression:** 16 cards with "win/lose the game" text plus Halo Fountain etc. `[VERIFIED: card data]`; numeric jokes:
  Twenty-Toed Toad, Triskaidekaphile `[VERIFIED: card data]`. The commander is a Shrine that returns Shrines/enchantment creatures; the
  art concept re-skins it as a tanuki spirit, a folkloric trickster `[VERIFIED: S12]`.
- **Recognizable:** Go-Shintai (tanuki), Approach of the Second Sun, Felidar Sovereign, Maze's End, Happily Ever After, Helix Pinnacle,
  Triskaidekaphile, Twenty-Toed Toad.
- **Thin:** no flavor names; the tanuki appears only on the 10 borderless cards, 7 of which also carry new flavor text that
  reads as the trickster's boasts `[VERIFIED: card data]`; everything else is a stamped reprint `[VERIFIED: S12]`.
- **Integration: 3.5/5** `[INFERRED]`. A premise that is a mechanical filter is automatically integrated; the tanuki adds a face
  to it on the cards that matter.

### Everyone's Invited! (SLD, 5-color, Morophon, the Boundless): light
- **Fantasy/joke:** a party where every creature type shows up. **Verbs:** cast changelings and every-type cards, cost-reduce, pump.
- **Expression:** Morophon (changeling, cost reduction and anthem for a chosen type), changelings, Maskwood Nexus, Kindred
  Summons, Coat of Arms `[VERIFIED: card data]`; art hides motifs from many creature types `[VERIFIED: S13]`. The non-foil Rin and
  Seri, Inseparable reads as a callback to the earlier Raining Cats and Dogs Secret Lair deck's commander `[INFERRED]`.
- **Recognizable:** Morophon, Maskwood Nexus, Coat of Arms, Kindred Summons, Chameleon Colossus, Mirror Entity, The Bears of Littjara.
- **Thin:** ramp and removal; no flavor names. The 8 new flavor texts are all party lines (bring your friends, everyone's welcome)
  `[VERIFIED: card data]`, so the party exists only on the borderless cards.
- **Integration: 4/5** `[INFERRED]`. "Every creature type" is a rules concept (changeling) that is also the joke.

### Goblin Storm (SLD, mono-R, Zada, Hedron Grinder): light
- **Fantasy/joke:** a literal storm of goblins (the article links "raining down from the sky"). **Verbs:** cast cheap spells,
  copy them across goblins (Zada), storm, make goblin tokens.
- **Expression:** the title is a double meaning: goblins plus the storm keyword (Empty the Warrens, Grapeshot, Haze of Rage,
  Spreading Insurrection) `[VERIFIED: S14]`. Wizard of Barge's art carries the chaotic tone; 22 panoramic borderless Mountains
  `[VERIFIED: S14]`.
- **Recognizable:** Zada, Krenko, Mob Boss, Empty the Warrens, Grapeshot, Goblin Bombardment, Siege-Gang Commander.
- **Thin:** generic red rituals and rummaging are on-genre for both goblins and storm, so little is thin. 14 cards carry new
  goblin-joke flavor text (e.g., Skullclamp as a hat that cost many goblins before they learned its use) `[VERIFIED: card data]`.
- **Integration: 4/5** `[INFERRED]`.

### Hatsune Miku (SLD, G/W, Trostani as "Miku, Song of the People"): light
- **Fantasy:** a concert: Miku performs, the crowd grows, the show lifts everyone up (life gain). **Verbs:** make creatures and
  tokens, gain life, convert life into power.
- **Expression and re-flavoring method:** four flavor names map Miku onto existing legends: Trostani → "Miku, Song of the People",
  Shalai → "Miku, Voice Over All", Vorinclex → "Miku, the Complete Performer", plus Archangel of Thune → "Archangel of Tunes" (a pun)
  and Halo Fountain → "Cascade of Song" `[VERIFIED: S15, card data]`. The deck also collects existing cards whose *official* names are
  musical: 14 cards with Voice/Song/Chorus/Hymn/Crescendo/Theater/Speaker/Lecturer in the name (Selesnya's Voice, Voice of Plenty,
  Voice of Hunger, Voice of the Blessed, Voice of Resurgence, Song of the Worldsoul, Song of Freyalise, Angelic Chorus, Invincible
  Hymn, Grand Crescendo, Dazzling Theater, Speaker of the Heavens, Silverquill Lecturer, Archangel of Thune) `[VERIFIED: card data]`.
  That density is unlikely by chance for a G/W lifegain list `[INFERRED]`: the names are a selection filter. The "Voice" legends
  were the natural candidates for Miku flavor names, since Miku is a voice synthesizer `[INFERRED]`.
- **Recognizable:** Miku, Song of the People; Archangel of Tunes; Miku, Voice Over All; Song of the Worldsoul; Grand Crescendo; the
  Miku basic lands.
- **Thin:** ramp and removal; Vorinclex (a Phyrexian praetor) wearing a Miku name is the kind of re-skin that only works because
  the art replaces the subject entirely `[INFERRED]`.
- **Integration: 4/5** `[INFERRED]` for a licensed re-skin: the strategy is generic, but the naming filter plus flavor names make
  the deck read as a performance.

### Odds and Ends (SLD, Yennett): not analyzed (not in our data); premise = odd mana values, riddle-themed sovereign `[VERIFIED: S16]`.

---

## 6. Patterns: deep integration vs decoration

1. **Make the commander's main ability the story's main act.** Jace's -3 is "replace a creature from one reality with one of
   my creations" `[VERIFIED: S2, card data]`; Lathliss's trigger is "my brood multiplies" `[VERIFIED: card data]`. Both decks get
   their best flavor from the commander alone. In an intro product that is close to all the flavor there is `[INFERRED]`.
2. **Build the creature suite around the commander's verb, even at a gameplay cost.** MR has no creature under mana value 6;
   small bodies are tokens only, so every polymorph lands on a legend `[VERIFIED: card data]`. This is the clearest example in my
   group of a card-selection rule that exists for the fantasy `[INFERRED]`.
3. **One legible inversion per character, and put it in the rules text.** Demon→angel (Ob Nixilis destroys attackers and makes
   Angels), thief→philanthropist (Dack gives creatures away), hope→horror (Avacyn raises the dead), villain→caretaker (Memnarch makes
   Myr helpers) `[VERIFIED: S4, card data]`. Rosewater's "contrast one core aspect" rule for echoed pairs `[VERIFIED: S1]` applies to
   the Commander legends too `[INFERRED]`.
4. **Use the product's structure to decide who gets a card.** Characters the main set couldn't hold (dead ones, no living twin)
   went to the Commander deck; a structure the set dropped (many planes) became the deck's reference range `[VERIFIED: S2, S8]`.
5. **Spend new creative on staples to carry story.** Sol Ring, Arcane Signet, Command Tower, Reflecting Pool with new art and Jace/Tam/
   Vraska flavor text; a new land cycle (Turbulent) whose flavor texts form a small narrative (Tam's doubts) `[VERIFIED: card data]`.
   FDC spends new creative only on commanders `[VERIFIED: card data]`; that's the visible difference between a story deck and an intro deck.
6. **Function-first reprints carry their old stories with them.** Dreadhorde Invasion, Skrelv's Hive, White Sun's Twilight and
   Synthetic Destiny bring Bolas and Phyrexia into a deck about a Multiverse without them `[VERIFIED: card data, S1]`. When a
   premise is defined by what's absent, audit reprint names and flavor text for the absent thing `[INFERRED]`. On-color swaps
   that do the same job without the baggage exist: Bitterblossom for Skrelv's Hive (same pay-1-life upkeep token engine),
   Assemble the Legion for Dreadhorde Invasion (growing upkeep token engine) `[INFERRED]`.
7. **For premise decks, make the premise a rules filter.** "20 ways to win" = alternate-win cards; "everyone's invited" =
   changelings; "goblin storm" = goblins + the storm keyword `[VERIFIED: S12-S14]`. The joke and the archetype are the same thing,
   so even plain reprints are on theme `[INFERRED]`.
8. **For licensed re-skins of existing cards, filter by existing card names, then rename the few that matter.** Hatsune Miku: 14
   musically named cards, five flavor names, new art on the commander and song cards `[VERIFIED: S15, card data]`. The commander's
   official name already contains "Voice", so the flavor name is a short hop `[INFERRED]`. Below the flavor-name tier, new flavor
   text does the work: 10 new-art Miku cards carry new lines about Miku's song and audience (e.g., Cultivate: life flourishing in
   answer to her singing) `[VERIFIED: card data]`.
9. **Recaption, don't replace.** Secret Lair decks keep functional reprints whose names don't fit and give them new art plus a new
   flavor line that turns the name into a joke about the premise (Grapeshot, Raise the Palisade, Finale of Devastation)
   `[VERIFIED: card data]` + `[INFERRED]`. That's a cheap, repeatable way to pull a "functional filler" card onto theme without
   changing the card. Multiverse Reforged does the serious version of the same move on Sol Ring, Arcane Signet, Command Tower and
   Reflecting Pool `[VERIFIED: card data]`.
10. **Intro products trade flavor depth for one-sentence clarity.** FDC decks are described only by strategy, all reprints, mono-color,
   and the commander art/flavor line is the only purpose-built creative `[VERIFIED: S6, card data]`. Their flavor comes from creature
   type and card names, the cheapest flavor that exists `[INFERRED]`. A builder targeting new players can copy this; a builder
   targeting "flavor-first" should treat it as the floor, not the model `[INFERRED]`.

### Copyright note
All article content is paraphrased; short phrases quoted are under 15 words and attributed. No card galleries reproduced.
