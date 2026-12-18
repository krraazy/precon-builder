# How Wizards designs flavor-first Commander precons (2024-10-13 to 2026-10-13)

Research for the flavor-first deck builder. Companion files:
- `FLAVOR_DESIGN_METHODOLOGY.md`: the method this research supports.
- `FLAVOR_FIRST_AGENT_SPEC.md`: how the builder implements it.
- `PRECON_FLAVOR_AUDIT.json` / `.csv`: the card-by-card audit (3,004 rows, 833 of them audited by hand).
- `raw/*.md`: the six product-line reports with full source tables, case notes and deck analyses.
- `raw/*_audit.json`: the hand-audited rows, merged into the main audit.
- `RESEARCH_BRIEF.md`: the instructions every researcher followed.

**Evidence labels.** `[V]` means a primary source or card data says it, and the source is cited. `[I]` means it is
inferred from the finished product. `[U]` means unresolved. Community sources (wikis, EDHREC, press) are marked
*community*. An inferred internal process is never presented as fact.

---

## 1. Summary

**The method that is best supported.** In every product with a designer account, the order is the same:
1. The **product brief** comes first, as a constraint.
2. The team picks **a slice of the source** that this product can hold.
3. They brainstorm a **list of tropes and moments**.
4. They choose **one mechanical throughline that is a metaphor for the slice**, graded on fit, card-pool depth,
   color coverage and play complexity.
5. Then the **commander structure**.
6. Then the **cards**: top-down new cards for the tropes, and reprints chosen for story moments, type lines and
   recaptionable names.
7. When a mechanic fails testing, its **name and fantasy survive** on other cards.

The evidence for this order is strongest in the Turtle Power!, FINAL FANTASY and Multiverse Reforged designer
accounts `[V]` (section 4).

**Strongest evidence.**
- **TMNT** `[V: DeTora]`. Turtle Power! (Melissa DeTora) gives the full sequence:
  - a brief that locked five colors;
  - a hook (TMNT video games);
  - two trope lists;
  - three rejected themes, each with a reason;
  - "counters = leveling up" chosen;
  - a commander mechanic, Character Select, cut for wordiness, whose name survived.
- **FINAL FANTASY** `[V: Holt]`. Daniel Holt read each deck off the game's signature system (weapons, Sphere Grid,
  World of Ruin, rotation). He rejected Lifestream landfall, limit breaks as a theme, and power 4/5 thresholds, and
  he picked reprints for "non-combative story moments".
- **Reality Fracture** `[V: Reality Check pt 2]`. Gavin Verhey chose polymorph because it "felt so true to Jace".
  The deck then runs no creature under mana value 6, so the story verb always lands.
- **Marvel** `[V: ButWhyTho]`. Holt states a target of about **60% of cards feeling like the setting** for decks set
  in Magic's own worlds. He says he treats licensed decks as "pack in as much as possible".

**What separates deep flavor from decoration** (section 7). In the deepest decks:
- **The resource is the fiction** (Vibranium).
- **Relationships become targeting rules** (Archnemesis, the monarch as Wakanda's throne).
- **Tropes become rules shapes**, not names (Continue?, Game Over, Exploding Barrel).
- **The commander's main ability is the story's main act** (Jace's polymorph).

Decoration is a generic staple carrying a quote. Thin decks fall back on the last block that pushed their
mechanic: Kamigawa Spirits for Lorehold, Amonkhet -1/-1 for Blight Curse, multiversal Dragons for Temur Roar `[I]`.

---

## 2. Scope and method

- **Products.** Every official Commander precon released 2024-10-13 to 2026-10-13. That is 36 distinct decklists:
  35 in our data plus Secret Lair "Odds and Ends", which isn't catalogued yet (31 if the 4 catalogued Secret Lair
  decks are left out; 43 DB ids including the Collector's Editions). Corrected 2026-10-14 by the design audit, which
  lists every deck: docs/audits/2026-10-14-design-audit.md, appendix. The 8 FINAL FANTASY and Marvel
  Collector's Editions repeat their regular decks' cards, so they are not counted separately `[V: decklist pages]`.
- **Card data.** Product printings come from MTGJSON deck files (`data/precon.db`, `data/arts.db`), with each
  printing's art, artist, flavor name and flavor text from Scryfall.
  - `scripts/research_decklist.py` dumps one deck.
  - `scripts/build_flavor_audit.py` builds the whole audit.
  - Official decklist pages can show newer printings, so the audit always uses the product printing.
- **Six parallel researchers**, each covering one product line, followed `RESEARCH_BRIEF.md`.
  - **Deep audits (every nonland card, plus lands with new creative):** Turtle Power!, Limit Break, Counter Blitz,
    Doom Prevails, Wakanda Forever, Lorehold Spirit, Blight Curse, Temur Roar, Living Energy, Reign of Dragons,
    Multiverse Reforged.
  - **Deck-level analysis only:** the other 24 decks.
  - Artwork claims rest on an official description or on the researcher viewing the image (about 120 images viewed).
- **Known weakness.** Flavor-integration scores (1-5) and per-card strength ratings were given by six different
  researchers and were **not calibrated against each other**. Use them as ordinal signals within a product line, not
  as measurements across lines.

---

## 3. Release inventory

| Release | Product (set) | Decks | Kind |
|---|---|---|---|
| 2024-12-02 | Secret Lair: 20 Ways to Win (SLD) | 1 | premise / joke |
| 2025-02-14 | Aetherdrift Commander (DRC) | Living Energy, Eternal Might | returning planes |
| 2025-04-11 | Tarkir: Dragonstorm Commander (TDC) | Abzan Armor, Jeskai Striker, Mardu Surge, Sultai Arisen, Temur Roar | factions (clans) |
| 2025-05-12 | Secret Lair: Everyone's Invited! (SLD) | 1 | premise |
| 2025-06-13 | FINAL FANTASY Commander (FIC) | Revival Trance, Limit Break, Counter Blitz, Scions & Spellcraft (+4 CE) | licensed, one game per deck |
| 2025-08-01 | Edge of Eternities Commander (EOC) | World Shaper, Counter Intelligence | new setting |
| 2026-01-23 | Lorwyn Eclipsed Commander (ECC) | Dance of the Elements, Blight Curse | returning world, duality |
| 2026-03-06 | TMNT Commander (TMC) | Turtle Power! | licensed, one deck |
| 2026-04-24 | Secrets of Strixhaven Commander (SOC) | Lorehold, Prismari, Quandrix, Silverquill, Witherbloom | factions (colleges) |
| 2026-05-18 | Secret Lair: Goblin Storm (SLD) | 1 | premise |
| 2026-06-26 | Marvel Super Heroes Commander (MSC) | Avengers Assemble, Doom Prevails, The Fantastic Four, Wakanda Forever (+4 CE) | licensed, social units |
| 2026-08-10 | Secret Lair: Hatsune Miku (SLD) | 1 | licensed re-skin |
| 2026-09-28 | Secret Lair: Odds and Ends (SLD) | 1 | **not in our data yet** |
| 2026-10-02 | Foundations Commander (FDC) | Calling All Angels, Keen Engineering, Reign of Dragons, Tramplesaurus Rex, Wretched Ranks | introductory |
| 2026-10-02 | Reality Fracture Commander (FRC) | Multiverse Reforged | story deck, one deck |

Sources: the official decklist pages for each product `[V]`; see `raw/fdc_frc_sld.md` §2b for every URL.

**Edge cases.**
- Duskmourn Commander (2024-09-27) falls just outside the window.
- These products have no Commander decks: Foundations 2024, Avatar (a "Commander's Bundle"), The Hobbit (Scene
  Boxes) and Marvel's Spider-Man. Spider-Man's absence is *community*; its official page returned 404 `[V]`.
- **Data caveats for the builder.**
  - Our data names one commander per deck, but most products ship two. Turtle Power! ships six and The Fantastic Four
    ships four.
  - Our "new in product" flag also counts main-set cards packed into the deck, so it overcounts against Wizards'
    "new-to-Magic" figures by 0-7 per deck `[V: per-product checks in raw/]`.

---

## 4. Case studies (paraphrased; full notes in raw/)

### Turtle Power! (TMC) `raw/tmc.md`
Sources: DeTora, "Designing the Turtle Power! Commander Deck"; Frasier, "Insert Coin"; Rosewater and Engelhard set
articles.

1. **Brief.** One deck had to hold the whole universe, so five colors were locked on day one, with each Turtle and
   Splinter mapped to a color `[V: DeTora]`.
2. **Hook.** TMNT video games. The main set had barely used them, and fans share memories of them `[V: DeTora,
   Popverse]`.
3. **Brainstorm.** Two lists:
   - TMNT-specific: electric seaweed, Roadkill Rodneys, recurring bosses, Pizza time, the Technodrome, and more.
   - Generic games: Continue?, game over, high score, level up, combo attacks, and more.

   The filter was "which ones we can make the coolest cards for" `[V: DeTora; Engelhard via Popverse]`.
4. **Theme grading** `[V: DeTora]`:
   - Typal: wrong for a video-game deck, and too few reprints.
   - Artifacts: fits Donatello only.
   - Sneak/ninjutsu: hard to design and to learn, and needs too many new cards.
   - **+1/+1 counters: chosen.** Counters read as leveling up and work in all five colors.
5. **Commander structure.** "Character Select" (reveal five, pick two) was cut for three reasons: it needed rules
   support, it bent the color-identity rule, and the deciding one was **wordiness**. It became "Partner—Character
   select" plus a WUBRG ability on Leonardo `[V: DeTora, card data]`.
6. **Creative frame.** Wizards' rule is no fourth-wall breaks. The team solved it with a character, Tempestra,
   a video-game villain brought to life who makes "digital clones". That also explains why Shredder fights on your
   side `[V: Frasier]`.
7. **Result.**
   - 48 cards new in the product.
   - New art on all 93 unique cards `[V: Scryfall]`.
   - 5 flavor names on reprints, such as Steelbane Hydra (already a Turtle Hydra) as "Slash Clone".
   - A pixel-art treatment for collectors `[V]`.
   - Rated 5/5 `[I]`.

### FINAL FANTASY Commander (FIC) `raw/fic.md`
Sources: Holt, "Crafting Commander Decks for FINAL FANTASY"; CGMagazine, Games with James and EDHREC interviews.

1. **Brief.** Four games, one deck each, because of each game's story depth and cast size `[V: Holt]`.
2. **Theme read off the game's remembered system** `[V: Holt]`:
   - FFVII's weapons became Equipment.
   - FFX's Sphere Grid became counters.
   - FFVI's World of Ruin became the graveyard as a scattered party.
   - FFXIV's rotation became noncreature spells.
3. **Rejected in Limit Break, with reasons** `[V: Holt]`:
   - Lifestream landfall: "too ambiguous".
   - Limit breaks as the theme: cut.
   - Power 4/5 thresholds: too easy to reach. Power **7** was chosen instead.

   Rejected elsewhere `[V: Holt, Games with James, EDHREC]`:
   - FFXIV's choose-a-job system: too complex and too much art.
   - FFVI's literal death and return: the heroes are scattered, not dead.
   - A Noctis deck.
4. **Snapshotting.** Each character is shown at one point in their story that fits the deck's colors. Sephiroth was
   debated because the deck has no black, and became red-white to show the hero-turned-villain `[V: CGM, G]`.
5. **Reprints.**
   - Holt kept a running document of reprint and art ideas, and the creative lead approved most of them in one
     meeting `[V: Holt]`.
   - Reprints go after **non-combat story moments** and are sometimes chosen over stronger cards: Clever Concealment
     for the dress scene, Secret Rendezvous for the Gold Saucer date `[V: Holt]`.
   - "Every character is someone's favorite" `[V: EDHREC]`.
6. **Leakage.** Shared lands carry another game's quote into each deck. In Limit Break, 9 of 27 flavored lands quote
   other games `[V: card data]`.
7. **Ratings.** All four decks 4/5 `[I]`.

### Multiverse Reforged (FRC) `raw/fdc_frc_sld.md`
Sources: Rosewater and Verhey, "Reality Check" Parts 1-2; "The Legends of Reality Fracture"; the MagicCon press panel
as reported by Wargamer.

1. **Character and premise first.** One deck, built on the set's villain. Polymorph was chosen because it "felt so
   true to Jace" `[V]`.
2. **The product's structure decided who got a card** `[V: press panel]`. Main-set boosters pair each
   alternate-reality character with its living twin, so characters who are dead in canon went to the deck.
3. **The deck absorbed what the set dropped.** It took the cut "ten reshaped planes" structure, and it uses the 2011
   "Mirrodin Pure" art on Darksteel Angel `[V]`.
4. **One legible inversion per character, carried in rules text** `[V: Legends article + card data]`:
   - Ob Nixilis goes from demon to angel.
   - Dack goes from thief to philanthropist.
   - Avacyn goes from hope to horror.
5. **Function bent to fantasy.** All 18 creatures cost 6 or more, and small bodies come only from tokens, so every
   polymorph lands on a legend `[V: card data]`.
6. **Seam.** Token makers drag in Phyrexian Mites and Bolas's Dreadhorde, in a world where Jace erased both
   `[V: card data; I: unintended]`.
7. **Rating.** 5/5 `[I]`.

### Marvel Super Heroes Commander (MSC) `raw/msc.md`
Sources: Rosewater, "A Marvel of Magic Design" and the vision handoff articles; Holt interviews in ButWhyTho and
MonsterVine.

1. **The team or faction came first.** Each deck is a social unit: Avengers, a family, a nation, a rogues' gallery
   `[V: MonsterVine]`. Colors and face commanders from exploratory design stuck, and themes were locked before
   concept art because Marvel approves art early `[V: MMD]`.
2. **The villain deck is defined against the other three.** To avoid a catch-all, it has a cycle of villains, each a
   foil to one hero deck `[V: ButWhyTho]`.
3. **Wakanda's resource is the fiction.** The Vibranium token can't be destroyed and its mana only casts artifact
   spells `[V: release notes; I: reading]`. The monarch stands for the throne, with relationships in the rules
   (M'Baku, Okoye). Rated 5/5 `[I]`.
4. **Willie Lumpkin**, a powerless postman, got in on a half-joking dare from the VP of design `[V]`.
5. **Holt's targets** `[V: ButWhyTho]`:
   - About 60% on-setting for Magic's own worlds.
   - Pack in as much as possible for licensed decks.

### Strixhaven and Lorwyn (SOC, ECC) `raw/soc_ecc.md`
Sources: Rosewater, "School's in Session" and "Then and Now"; the vision handoffs; the Legends articles. No designer
article exists for either deck.

1. **The faction axis is reused:** one college per deck, or Lorwyn against Shadowmoor `[V]`.
2. **The discipline becomes a trigger.** Lorehold studies the past, so its trigger is "cards leave your graveyard"
   `[V: vision handoff + card data]`.
3. **The commander is the old card grown up.** Quintorius keeps his 2021 trigger word for word and becomes a
   planeswalker because the story gave him a spark `[V]`.
4. **Staples are mirrored between sibling decks.** Sol Ring names the night goddess Isilu in one deck and the day
   goddess Eirdu in the other `[V: card data]`.
5. **A warning against reading intent.** Oft-Nabbed Goat looks like a deliberate callback, but it came from exploring
   -1/-1 counters; Goat was chosen afterwards `[V: Then and Now pt 2]`.
6. **Ratings.** Lorehold 4/5, Blight Curse 4/5 `[I]`.

### Tarkir, Aetherdrift, Edge of Eternities (TDC, DRC, EOC) `raw/tdc_drc_eoc.md`
No designer deck articles exist.

1. **Aetherdrift.** The decks are built around the worlds of Avishkar and Amonkhet, not the set's racing story
   `[V: Rosewater, Blogatog]`.
2. **Tarkir: Dragonstorm.** Knowledge of the plane and its clans "helped shape the themes" `[V: MM pt 2]`.
3. **Edge of Eternities.** The designers name their decks by mechanic ("charge counter deck") `[V: MM]`.
4. **Ratings** `[I]`:
   - Temur Roar 3/5: "dragons first, Temur second", with about 20 multiversal Dragons.
   - Living Energy 4/5: about 28 Kaladesh reprints.
   - Abzan 4/5, Sultai 4/5, Jeskai 3/5, Mardu 3/5.
5. **Timeline clash.** Old reprints carry an old story: Atarka the dragonlord sits in the deck of Eshki, who rebelled
   against Atarka `[V: Legends bio + card data]`.

### Foundations and Secret Lair (FDC, SLD) `raw/fdc_frc_sld.md`
1. **Foundations Commander.**
   - All reprints, one color each, and pitched by strategy only ("artifacts, big creatures, or Dragons") `[V: decklist
     page]`.
   - The only new creative is on the commanders.
   - Rated 3-3.5/5 `[I]`.
2. **Secret Lair decks.**
   - **The premise is the rules filter:** "20 ways to win" means alternate-win cards; "Everyone's Invited" means
     changelings `[V; I]`.
   - **Off-theme names get recaptioned,** not replaced: new art plus a new flavor line that turns the card's name into
     a joke. Grapeshot becomes a complaint about bad grapes; Finale of Devastation becomes a concert encore `[V: card
     data; I: pun reading]`.
   - **Hatsune Miku chose cards by their real names.** It runs 14 cards with Voice, Song, Hymn and the like in the
     name, and renames five of them `[V]`.

---

## 5. Answers to the research questions (across products)

**Q1. What comes first?** The **product brief** comes first in every documented case: one deck for a universe, four
games, Earth-only Marvel, one deck per clan or college `[V: DeTora, Holt, MonsterVine, MM]`. Next comes a **slice or
hook** (video games, a game's signature system, a plane instead of a race, the set's villain). The mechanic follows,
then the commander. The exceptions:
- **Edge of Eternities** and **Foundations** are mechanic-first, and Foundations Commander is pitched by archetype
  alone `[V]`.
- **Strixhaven** starts from the returning character's old card `[V: card data; U: Holt interview blocked]`.

**Q2. From a broad universe to a deck concept.** Choose a **slice the main product can't hold or under-serves** `[V]`:
- TMNT: the games.
- FINAL FANTASY: one game per deck.
- Aetherdrift: the planes, not the race.
- Reality Fracture: dead characters and the dropped ten-plane idea.
- Marvel: a social unit.

Then, where possible, find the source's **remembered system** that already behaves like a Magic mechanic: Sphere
Grid as counters, weapons as Equipment, aether as energy `[V: Holt; I]`.

**Q3. Which characters, moments, objects and jokes get cards?**
- **Brainstorm lists** split into franchise-specific and genre-generic, filtered by which can become the coolest cards
  `[V: DeTora]`.
- **Full party coverage**, because "every character is someone's favorite" `[V: Holt]`.
- **Recurring bosses** `[V: DeTora]`.
- **Designer passion** (Invisible Woman, Irma) and **dares** (Willie Lumpkin) `[V]`.
- **Characters that solve a problem** (Tempestra and the fourth wall) `[V]`.
- **Characters the product's structure can't place elsewhere** (Reality Fracture's dead characters) `[V]`.
- **Non-combat moments go to reprints** `[V: Holt]`.

**Q4. Which elements become mechanics?** Two tiers.
1. **One throughline mechanic** that is an abstract metaphor every card can share: counters as leveling up, power 7,
   polymorph, Vibranium, a graveyard trigger as "studying the past" `[V: DeTora, Holt, Verhey]`.
2. **Top-down trope cards** whose rules copy the trope `[I, from card data]`:
   - Continue? returns what died this turn.
   - Game Over gets cheaper once a player is "flashing red".
   - Rikku's Steal takes counters.
   - Kimahri's Ronso Rage copies an enemy.
   - Typhoid Mary's personalities are random modes.
   - Archnemesis is an Aura that moves to whoever attacks you.

   Tropes that can't carry a mechanic go into art and flavor text instead.

**Q5. How alternatives are rejected.** Documented reasons `[V]`:
- **Ambiguity:** Lifestream landfall.
- **Thin reprint pool:** TMNT typal.
- **Fits only one character:** TMNT artifacts.
- **Hard to learn and needs too many new cards:** ninjutsu.
- **Rules overhead, wordiness, breaking a format rule:** Character Select.
- **Complexity and art load:** choose-a-job.
- **Thresholds too easy to reach:** power 4/5.
- **Wrong story read:** FFVI death.
- **Too inside-baseball:** Mirrodin Pure.
- **A catch-all with no shape:** the generic villain deck.

**Q6. How existing cards represent moments.** Five channels `[V: card data; I: selection logic]`:
1. A **story-moment reprint** whose rules mirror the scene: Clever Concealment phases out (a disguise); Secret
   Rendezvous has two players draw (a date).
2. A **type line that already fits**: Steelbane Hydra is a Turtle; Corpsejack Menace is a Fungus.
3. **Reprints from the home plane**: about 28 Kaladesh cards in Living Energy; Shadowmoor originals in Blight Curse.
4. **Names that already fit**: Hatsune Miku's Voice, Song and Hymn cards; Tocasia's Welcome in the archaeology deck.
5. **Re-skins**: flavor names, new art and new flavor text. Only licensed and Secret Lair products use flavor names;
   decks set in Magic's own worlds use new art and new flavor text `[V]`.

**Q7. When a weaker card is the better creative choice.** When it carries a moment or a character. Holt says so
directly `[V]`. Examples: Electric Seaweed, the first item on the brainstorm `[V]`; Willie Lumpkin `[V]`; Multiverse
Reforged running only 6+ mana creatures so polymorph always lands `[V: card data]`. Whispersilk Cloak is the
counter-case: it fits the flavor but blocks the commander's own equips `[community]`.

**Q8. Keeping a deck from being generic archetype with thin flavor.**
- Name the throughline as the fiction ("leveling up", Vibranium).
- Make a **resource or relationship** the fiction.
- Give the antagonist a relational definition.
- Keep top-down cards dense: about a third of Turtle Power!'s nonland slots `[I]`.
- Prefer home-setting reprints.
- Give every staple deck-specific art and text.

The failures are just as consistent `[I]`: decks fall back on the last block that pushed their mechanic (Kamigawa
Spirits, Amonkhet -1/-1, multiversal Dragons), and shared lands leak another deck's voice.

**Q9. Constraints that kill ideas.** Rules support, wordiness, the color-identity rule, power risk of five-color cards,
new-card budgets (10-12 per deck in Magic's own worlds, more in licensed products), thin reprint pools, art load,
fourth-wall rules, licensor approval timelines, main-set tone and structure, collisions with other sets, and shared
printings `[V across sources]`.

**Q10. Preserving the fantasy when a mechanic changes.** The **name and verb outlive the rules** `[V: DeTora, Holt;
I]`:
- Character Select became "Partner—Character select".
- Limit breaks survive as the deck name, Cloud's Limit Break and ability words.
- Lifestream survives as a card name.

**Q11. What makes it feel purpose-built.**
- New cards: about 50% in TMNT, 39% in Marvel, 29% in FINAL FANTASY, 11-17% in Magic's own worlds, 0% in Foundations
  and Secret Lair (share of deck rows, our audit) `[V]`.
- New art on reprints (all of them in TMNT and FINAL FANTASY).
- Flavor names (licensed only).
- Per-deck staple printings.
- Flavor text with a named speaker: 121 of 373 rows in FINAL FANTASY.
- Cross-deck dialogue (Marvel).
- Token sheets with story links, punch-out counters, collector treatments `[V]`.

**Q12. Original vs licensed vs faction vs intro.**
- **Licensed:** partner review; more new cards; flavor names; "pack in as much as possible"; no Magic proper nouns
  allowed `[V]`.
- **Returning worlds:** lean on home-plane reprints, at the risk of the old timeline (Atarka) `[V; I]`.
- **New worlds:** buy flavor with re-illustrated reprints (Edge of Eternities) `[V]`.
- **Faction products:** reuse the faction axis; the discipline becomes a trigger `[V; I]`.
- **Intro:** archetype first, flavor from creature type and card names `[V]`.

**Q13. What decklists show alone, and what needs a designer.**
- **Lists show:** names, type-line fits, counts, re-skins, shared-print leakage, numeric motifs.
- **Lists can't show:** rejected themes, build order, intent, or why a character was included.
- Oft-Nabbed Goat is the warning: an apparent callback was a mechanics-first card `[V]`.
- So the builder must label every reading of intent as an inference.

---

## 6. What the numbers show (from `PRECON_FLAVOR_AUDIT.json`)

| Product | Kind | Share of deck rows new in product | Flavor names | Rows with a quoted speaker |
|---|---|---|---|---|
| TMC | licensed | 52% | 5 | 22 |
| MSC | licensed | 39% | 15 | 41 |
| FIC | licensed | 29% | 0 | 121 |
| ECC / SOC / TDC / EOC / DRC | Magic's own worlds | 17 / 17 / 13 / 13 / 11% | 0 | 8-28 per product |
| FRC | story deck | 22% | 0 | 7 |
| FDC | intro | 0% | 0 | 28 |
| SLD (4 decks) | Secret Lair | 0% | 5 (Miku) | 22 |

Hand-audited decks, share of rows rated *strong* or *moderate* (each researcher's own scale):

| Deck | Strong or moderate | Rated (1-5) |
|---|---|---|
| Wakanda Forever | 90% | 5 |
| Limit Break | 80% | 4 |
| Turtle Power! | 79% | 5 |
| Counter Blitz | 76% | 4 |
| Doom Prevails | 75% | 4 |
| Living Energy | 68% | 4 |
| Blight Curse | 58% | 4 |
| Lorehold Spirit | 52% | 4 |
| Reign of Dragons | 52% | 3 |
| Multiverse Reforged | 41% | 5 |
| Temur Roar | 33% | 3 |

Multiverse Reforged's low share and high rating is the important case. A deck can be rated 5 with under half its
cards on theme when **the commander's ability and the verb every game runs on are the fantasy**. Card-count coverage
alone is the wrong single metric `[I]`.

---

## 7. Deep integration versus decoration

| Deep integration (examples) | Decoration (examples) |
|---|---|
| **Resource is the fiction:** Vibranium mana only for artifacts | A generic ramp spell with a character quote (Farseek with a Bugenhagen quote) |
| **Relationship as targeting:** Archnemesis moves to whoever attacks you; M'Baku crowns a rival | A type-line-only typal fill: ~20 multiversal Dragons in Temur Roar |
| **Trope as rules shape:** Continue? returns what died *this turn*; Game Over discounted at half life | A trope as a name only: Krang with a generic doubling ability |
| **Commander ability = story act:** Jace polymorphs; Lathliss's brood multiplies | A commander who is a generic lord: Doom with no Latveria or Doombots |
| **Number motif:** power 7 across eight new FFVII cards | Shared lands quoting another franchise inside a deck |
| **Old card grown up:** Quintorius keeps his 2021 trigger and gains a spark | Reprints carrying a contradicting story: Atarka in Eshki's deck; Phyrexian Mites in a Phyrexia-free world |
| **Recaption off-theme names:** Secret Lair puns | Off-plane fallback pools with clashing quotes: Elesh Norn on Skinrender in Shadowmoor |

What the deep-integration examples share: **the card's rules text does the story's job**, and the reader needs no
flavor text to see it. Flavor text and art are a second layer that strengthens it, not a substitute `[I, across all
eleven deep audits]`.

---

## 8. Unresolved questions

- How Wizards chose reprints for decks set in Magic's own worlds. No deck-level design article exists for Tarkir,
  Aetherdrift, Edge of Eternities, Strixhaven, Lorwyn or Foundations.
- Holt's GameSpot interview on Strixhaven (blocked, 403), including how he applies the 60% target to Strixhaven.
- Which Lorwyn Eclipsed card forced the Turtle Power! redesign `[V: that it happened; U: which card]`.
- Why Doombots are absent from Doom Prevails.
- Which card is the Avengers foil in Marvel's counter-villain cycle.
- Whether Multiverse Reforged's Phyrexian and Bolas token makers were a deliberate "old reality" reading.
- Secret Lair "Odds and Ends" isn't catalogued by MTGJSON or Scryfall yet.
- Cross-researcher calibration of the 1-5 ratings (see §2).

---

## 9. What this means for a builder that uses existing cards only

The builder can't print cards, commission art or write flavor text onto cards. Here is what carries over:
1. **Brief → slice → throughline metaphor → commander → cards.** Every step can be done with existing cards.
2. **Grade mechanical directions the way DeTora and Holt did:** fit to the slice, reprint-pool depth, color coverage,
   play complexity, ambiguity, and how easily thresholds are reached.
3. **The two-tier mechanic:** one throughline every card can share, plus a small set of cards whose rules mirror a
   trope.
4. **Five channels for representing a concept with existing cards:** story-moment rules, a type line that fits,
   home-setting reprints, names that fit, and a recaption. The builder's per-card reason works as a recaption.
5. **Baggage check:** reprints carry their own setting and story into the deck; audit them against the concept.
6. **Bend function to fantasy deliberately and say so:** Multiverse Reforged's 6+ creatures; Clever Concealment over
   stronger protection.
7. **Coverage target:** about 60% of cards should feel like the concept, per Holt for decks set in Magic's own
   worlds. It's a starting calibration, not a rule. The commander's verb matters more than the count.

`FLAVOR_DESIGN_METHODOLOGY.md` turns these into checkpoints.
