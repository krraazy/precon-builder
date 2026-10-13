# FIC: Magic: The Gathering—FINAL FANTASY Commander decks (2025-06-13)

Group key: `fic`. Decks: Counter Blitz (FFX), Limit Break (FFVII), Revival Trance (FFVI), Scions & Spellcraft (FFXIV).
Deep audit: **Limit Break** and **Counter Blitz** (every nonland card plus every nonbasic land, 182 rows in
`fic_audit.json`). Light, deck-level only: **Revival Trance** and **Scions & Spellcraft**.

Evidence labels: `[VERIFIED: url]`, `[INFERRED]`, `[UNRESOLVED]`. "Printing data" means
`python3 scripts/research_decklist.py <deck_id>` output (MTGJSON + Scryfall), run 2026-10-13.

---

## 1. Sources

| URL | Title | Author / role | Date | Covers | Loaded? |
|---|---|---|---|---|---|
| https://magic.wizards.com/en/news/feature/crafting-commander-decks-for-final-fantasy | Crafting Commander Decks for Magic: The Gathering—FINAL FANTASY | Daniel Holt, senior game designer, lead designer of the FIC decks | 2025-06-12 | Why four games; each deck's concept; rejected themes (landfall, limit breaks, 4/5 thresholds, choose-a-job); named new cards and reprints; process with creative team | Yes (read through WebFetch's summarizer in three passes, so wording is paraphrased) |
| https://magic.wizards.com/en/news/announcements/final-fantasy-commander-decklists | FINAL FANTASY Commander decklists | Jubilee Finnegan (Wizards) | 2025-05-12 | Full lists, both commanders per deck, tokens, punch-out counters, Collector's Edition = same cards in surge foil | Yes |
| https://magic.wizards.com/en/news/feature/collecting-final-fantasy | Collecting Magic: The Gathering—FINAL FANTASY: The Story Continues | Zakeel Gordon, Jubilee Finnegan | 2025-09-26 (as shown) | 25 new cards per deck; surge foil CE; four Secret Rendezvous versions; extended-art FIC cards; Sage's Nouliths misprint | Yes |
| https://www.cgmagonline.com/interviews/mtg-final-fantasy-design-interview | MTG Final Fantasy design interview | Philip Watson (CGMagazine) with Zakeel Gordon, Gavin Verhey, Daniel Holt, Dillon Deveney | 2025-06-10 | "Snapshot" approach to character colors; Holt's reprint logs for FFX; weekly Square Enix calls; flavor-text approachability | Yes |
| https://gameswithjames.substack.com/p/magic-designers-on-final-fantasy | Magic designers on Final Fantasy | James Mastromarino with Holt, Verhey, Deveney | 2025-06-09 | Holt pushed for FFX; Sephiroth's colors; Clever Concealment and Inspiring Call scenes; Noctis deck rejected; Square Enix review | Yes |
| https://edhrec.com/articles/yshtolas-designers-on-the-formats-top-commander/ | Y'shtola's Designers on the Format's Top Commander | Nick Wolf (EDHREC) with Holt and Verhey | page showed 2026-08-17 | Y'shtola's iteration; "every character is someone's favorite"; avoiding best-in-class staples | Yes (community outlet, designer quotes) |
| https://magic.wizards.com/en/news/feature/final-fantasy-mechanics | FINAL FANTASY mechanics | Matt Tabak | 2025-05-10 | Summons as Saga creatures; tiered; job select. No FIC content | Yes |
| https://www.gamerguides.com/final-fantasy-x-hd/guide/aeons/overview/magus-sisters ; https://jegged.com/Games/Final-Fantasy-X/Aeons/Valefor.html ; https://eip.gg/ffx-x2/guides/overdrives/ | FFX aeon / overdrive guides | community | n/a | Magus Sisters act on their own; Sonic Wings delays turns; Grand Summon, Ronso Rage via Lancet | Search-result snippets only (community) |
| https://www.thegamer.com/final-fantasy-7-best-summons-list/ ; https://www.thegamer.com/limit-breaks-in-final-fantasy-vii-ranked/ ; https://cavesofnarshe.com/ff7/limits.php | FFVII summon / limit-break lists | community | n/a | Kujata's Tetra-Disaster runs Lightning, Ice, Fire; Cosmo Memory is Red XIII's level 4 limit; Blade Beam is Cloud's level 2 | Snippets / partial page (community) |
| https://finalfantasy.fandom.com/wiki/... (Conformer, Kujata, Valefor, Magus Sisters) | Final Fantasy Wiki | community | n/a | Lore checks | **Failed** (HTTP 402) |
| https://strategywiki.org/wiki/Final_Fantasy_X/Overdrives ; .../Final_Fantasy_VII/Limit_Breaks | StrategyWiki | community | n/a | Lore checks | **Failed** (HTTP 403) |
| butwhytho.net Y'shtola interview; thepopverse.com PAX East panel | Holt interviews | press | 2025 | FFXIV research | Not fetched (surfaced in search only) |
| Scryfall card images (art_crop) for 42 cards + the full Brushland card | card art | n/a | n/a | Art checks | Yes (viewed locally) |

No Making Magic column about FIC turned up; Mark Rosewater does not appear to have covered the Commander decks
[UNRESOLVED: not found, not proven absent].

---

## 2. Inventory check

- **Official:** four decks, each also sold as a Collector's Edition: Revival Trance (R/W/B, FFVI), Limit Break (R/G/W,
  FFVII), Counter Blitz (G/W/U, FFX), Scions & Spellcraft (W/U/B, FFXIV)
  [VERIFIED: https://magic.wizards.com/en/news/feature/crafting-commander-decks-for-final-fantasy].
- **`--list`:** 8 ids, 4 regular + 4 Collector's Edition. Names match.
- **Commanders:** the script lists only the face commander. Wizards lists two per deck: Cloud, Ex-SOLDIER + Tifa,
  Martial Artist; Tidus, Yuna's Guardian + Yuna, Grand Summoner
  [VERIFIED: https://magic.wizards.com/en/news/announcements/final-fantasy-commander-decklists]. Holt's captions mark
  Terra and Celes for FFVI, and Y'shtola and G'raha Tia for FFXIV, as "face".
- **New-card counts:** Wizards says 25 new-to-Magic cards per deck
  [VERIFIED: https://magic.wizards.com/en/news/feature/collecting-final-fantasy]. The script's "new in product" gives
  27 (LB), 25 (CB), 27 (RT), 29 (SS). The extra cards are FIN main-set cards packed into the decks with FIN collector
  numbers: Barret Wallace (FIN 129) and Zack Fair (FIN 45) in Limit Break; Laughing Mad and Phoenix Down in Revival
  Trance; Astrologian's Planisphere, Circle of Power, Sage's Nouliths and White Auracite in Scions & Spellcraft.
  Counter Blitz has none. Each deck has exactly 25 new FIC-numbered cards [VERIFIED printing data].
- **Naming:** the decklist page calls Wrecking Ball Arm "Wrecking Ball" [VERIFIED: decklist page]. Card data uses
  "Wrecking Ball Arm".
- **Collector's Edition:** same 100 cards, all surge foil, plus surge-foil tokens
  [VERIFIED: decklist and Collecting pages]. In printing data the CE lists differ only in collector numbers for the two
  commanders (FIC 221–227 range), the FIN cards (Barret Wallace FIN 584, Zack Fair FIN 580), and the basics, which
  become full-art FIN 572–576. Analyzed once.
- **Extras:** Counter Blitz alone ships 4 punch-out counter cards plus 6 double-sided tokens. Limit Break ships
  8 Soldier//Rebel and 2 Foretell helper//Treasure tokens [VERIFIED: decklist page].
- **Misprint:** in some French, German, Italian, Spanish and English Scions & Spellcraft decks, Sage's Nouliths was
  replaced by Sahagin [VERIFIED: Collecting page].
- The Collecting page summary also mentions an "FFVII Commander Deck – Game Edition" with a mechanically identical
  Limit Break list [UNRESOLVED: only seen in the summarizer's output; not checked further].

---

## 3. Case-study notes

### 3a. Holt, "Crafting Commander Decks" (primary)
- **Concept origin.** Wizards chose four games and built a whole deck for each instead of one mixed canon, because of
  each game's story depth and cast size. Holt compares it to making four Universes Beyond products
  [VERIFIED: Holt]. He started in September 2022 [VERIFIED: Holt].
- **Designer familiarity shaped the process.** He knew FFX best (the one he played most), had never played FFVI, and
  played about 200 hours of FFXIV before designing to stay authentic. In-house subject-matter experts filled the gaps
  [VERIFIED: Holt]. CGM's paraphrase says the FFXIV play focused on the expansions after Shadowbringers/Endwalker,
  while the Wizards article says he paused at the start of Shadowbringers [UNRESOLVED conflict between sources].
- **FFVII / Limit Break.** The Equipment theme came from the party's iconic weapons. Each party member gets a new
  legend, and each weapon gets a card. Three rejections are on the record:
  1. A landfall theme tied to the battle for the Planet and the Lifestream was dropped as "too ambiguous".
  2. Limit breaks were explored as the theme and cut. A power-matters subtheme replaced them, for leveling up and to
     pair with Equipment.
  3. Power 4 and 5 thresholds were passed over because they are easy to reach and hard to build top-end cards for.
     Seven won (for VII). Internal feedback on that was mixed, but it tested well.
  Holt says FFVII reprints went after "non-combative story moments". Clever Concealment (Cloud in a dress) was the
  obvious pick once found, and Fan testers at Wizards asked for that scene. Secret Rendezvous stands for the Gold Saucer
  date. Zakeel Gordon proposed the non-Tifa versions for Collector Boosters [VERIFIED: Holt].
- **FFX / Counter Blitz.** The counters theme was set early, with Tidus as face. The Sphere Grid's visible
  progression became +1/+1 and keyword counters, and Holt made a top-down Sphere Grid card. Summons are Saga creatures
  that use lore counters. The deck includes punch-out lore counters, a first for a precon, so Tidus and other cards
  can move them and keep Summons around longer. Blitzball got a card (Blitzball Stadium) because it was the first
  thing coworkers named when FFX came up. Holt's favorite reprints for capturing "memorable and infamous" moments
  include Inspiring Call and Together Forever. Farewell and Endless Detour are pictured as examples. Creative lead
  Dillon Deveney approved most of Holt's prepared reprint and art suggestions in one meeting [VERIFIED: Holt].
- **FFVI / Revival Trance.** Early vision lead Yoni Skolnik suggested focusing on the World of Ruin. The deck follows
  Celes reuniting the party against Kefka, with the graveyard as the scattered party. Because the heroes are scattered
  rather than dead, reanimation was reframed as "getting back up". Holt wanted every party member in
  [VERIFIED: Holt].
- **FFXIV / Scions & Spellcraft.** The goal was the game's loop: casting, abilities, cooldowns, adventures. A
  "choose a job" decision-tree system was dropped for complexity and the amount of art it needed. Job-select Equipment
  replaced it, making Hero tokens so any player's Warrior of Light fits. Transpose uses rebound for the black mage
  cooldown. Tome of Legends stands for Wondrous Tails. Picking the face commander took longer than usual, and the theme
  was settled last [VERIFIED: Holt; EDHREC].
- **Constraints.** Universes Beyond decks can't use Magic-world proper nouns or legends (Holt's examples: Sram, Senior
  Artificer; Simic Growth Chamber), and this affects reprint creature types. Holt frames it as "restriction breeds
  creativity". Some reprints were picked for story fit over archetype strength [VERIFIED: Holt].

### 3b. CGMagazine roundtable
- Holt chose the deck themes and colors. Characters are "snapshotted" at one point in their story to fit the deck's
  colors. Example: Celes is Mardu because of her second-half role reuniting the party. Every Cloud in the wider set
  fits the Naya deck [VERIFIED: CGM].
- Holt kept logs of FFX reprints and concepts and worked with Deveney to put key moments on cards [VERIFIED: CGM].
- Deveney weighed referential names and flavor text against approachability, so cards make sense to non-fans. Each
  card names its source game in the bottom-left corner [VERIFIED: CGM]. I confirmed the game tag by looking at
  Brushland (FIC 377), which reads "FFX" [VERIFIED: image check].
- Square Enix: weekly calls, meetings with original developers, and a playtest trip to Japan, with revisions after
  [VERIFIED: CGM]. CGM doesn't say whether this covered FIC or only the main set.

### 3c. Games with James interview
- Holt pushed for FFX to be one of the four [VERIFIED: G].
- **Sephiroth** was debated because Limit Break has no black. Holt argued "you can't have FF7 without him", so he was
  built red-white to show the hero-to-villain turn [VERIFIED: G].
- Gogo leans red despite mimicry usually being blue (a snapshot exception) [VERIFIED: G].
- Holt names Yuna's sending, Tidus laughing and blitzball as memorable FFX moments. Inspiring Call is the laughing
  scene [VERIFIED: G].
- **Rejected:** a Noctis-led deck with his party. Noctis became a five-color Kenrith reprint on the FCA bonus sheet
  [VERIFIED: G].
- Square Enix reviewed rares and mythics and commented on names, creature types, flavor text and quotes, including
  English/Japanese localization differences. Wizards had final say on card text [VERIFIED: G].

### 3d. EDHREC (Holt + Verhey)
- Holt's motto: "Every character is someone's favorite" [VERIFIED: EDHREC].
- Y'shtola wasn't the first face. Her shape came from Sygg, River Cutthroat, lifegain was added later, and a
  token-making version was avoided [VERIFIED: EDHREC].
- Verhey: the team avoids making new "best in class" staples [VERIFIED: EDHREC].

---

## 4. Answers to the research questions

**Q1. What comes first?** The product brief comes first: four games, one deck each [VERIFIED: Holt]. Next comes a
mechanical archetype read off the game's signature system (FFVII weapons → Equipment; Sphere Grid → counters; World of
Ruin → reanimator; FFXIV's rotation loop → noncreature spells) [VERIFIED: Holt]. Color identity is then fixed to the
face commander, and every character is "snapshotted" to fit it [VERIFIED: CGM, G]. Picking the game came before
picking a character. For FFXIV the face commander and theme came last [VERIFIED: Holt, EDHREC].

**Q2. Universe → deck concept.** Holt looks for the game system players remember as interaction (Sphere Grid,
equipped weapons, cooldowns), and for a stretch of story that fits a Magic archetype (FFVI's World of Ruin as
"rejoin the party") [VERIFIED: Holt].

**Q3. Which characters and moments get cards?**
- Full party coverage is the baseline. Each FFVII party member gets a new legend [VERIFIED: Holt], and the deck has
  all nine playable members: Cloud, Tifa, Barret ×2, Aerith, Red XIII, Yuffie, Cait Sith, Vincent, Cid. Counter
  Blitz has all seven FFX guardians [VERIFIED printing data].
- Villains and side characters fill the rest: Sephiroth, Hojo, Heidegger, Elena, Avalanche; Seymour, Sin, Jyscal,
  Tromell, O'aka, Shelinda, Gatta & Luzzu.
- Moments go on reprints, especially non-combat ones: the dress scene, the Gold Saucer date, the laughing scene, the
  Macalania spring kiss, the ending [VERIFIED: Holt, G; art checked].
- Motto: "every character is someone's favorite" [VERIFIED: EDHREC].

**Q4. Which become mechanics?** The game's own named abilities become ability words, and where possible the rules
copy what the ability does in-game:
- Kimahri's Ronso Rage copies an enemy.
- Rikku's Steal moves a counter off an opponent's creature.
- Yuna's Grand Summon makes the next creature enter with counters.
- Magus Sisters picks modes at random.
- Kujata's chapters run Lightning, Ice, Fire.
- Cait Sith's Lucky Slots exiles and plays the top card.
- Valefor's Sonic Wings becomes stun counters.

These are [INFERRED] from card text plus community lore sources. Holt confirms only the Sphere Grid as deliberately
top-down.

**Q5. Alternatives rejected.** FFVII: landfall/Lifestream, limit breaks as the theme, power 4/5. FFXIV: choose-a-job
decision trees, a token-making Y'shtola. FFVI: literal death-and-return. Set-wide: a Noctis party deck [VERIFIED:
Holt, G, EDHREC]. The reasons given: ambiguity (landfall), complexity and art load (jobs), wrong story read (FFVI
heroes aren't dead), and thresholds too easy to reach for top-end cards (4/5).

**Q6. Reprint selection.** Holt keeps a running document of reprint candidates and art concepts per deck and refines
it with the creative team; Deveney approved most FFX suggestions [VERIFIED: Holt, CGM].

How the finished reprints connect to their games [VERIFIED printing data, INFERRED reading]:
- Limit Break: 24 of 36 nonland reprints carry FF flavor text.
- Counter Blitz: 22 of 38 do.
- Every reprint has new FF-sourced art (no FIC flavor names exist). For reprints without flavor text, art is the
  only link. Looking at those, some are specific (Hero's Blade = Buster Sword, Behemoth Sledge = Nail Bat, Collective
  Effort = the cable-slide rescue). Others are generic or unidentifiable (Mask of Memory, Fathom Mage, Gyre Sage).

**Q7. When a weaker card is the better creative choice.** Holt says some reprints are cards he normally wouldn't play,
picked for the story moment [VERIFIED: Holt]. Examples: Clever Concealment over stronger protection; Secret
Rendezvous, which helps an opponent; Together Forever; Endless Detour [VERIFIED: Holt].

**Q8. Avoiding generic tribal/Equipment/counters.**
- The universal mechanic is bent toward one game-specific number or object [INFERRED from deck data]:
  - In Limit Break, 8 new cards check or set power 7 (Cloud, Tifa, Vincent, Bugenhagen, Aerith's 7 life, Sephiroth's
    7/5, Wrecking Ball Arm's 7/7, Meteor's 7 damage) [VERIFIED printing data]. Holt confirms 7 is the VII number.
  - Counter Blitz uses many counter kinds (+1/+1, shield, stun, lore, vow, flying, charge). Blitzball Stadium pays
    per kind of counter, which makes the Sphere Grid's variety pay off [VERIFIED card text; INFERRED intent].
- Saga summons double as counter permanents [VERIFIED: Holt].

**Q9. Constraints that kill ideas.**
- Universes Beyond naming rules (no Magic proper nouns or legends) [VERIFIED: Holt].
- Color identity forces snapshots. Sephiroth needed a debate because the deck has no black [VERIFIED: CGM, G].
- Complexity and art load killed choose-a-job [VERIFIED: Holt].
- Weak thresholds (4/5) [VERIFIED: Holt].
- **Production:** every card shared between decks is one printing with one game's quote and art. The exceptions are
  Sol Ring, Arcane Signet and Command Tower, which get one printing per deck (e.g. Sol Ring LB #357, CB #358, RT #356,
  SS #359). So in Limit Break 9 of 27 flavored lands quote FFX, FFVI or FFXIV (Brushland's frame carries an "FFX" tag
  inside the FFVII deck). In Counter Blitz 7 of 26 quote other games [VERIFIED printing data + image]. Why only those
  three staples got per-deck printings is [INFERRED: they appear in all four decks and are most visible].

**Q10. Preserving the fantasy when a mechanic changes.** Limit breaks are the clearest case. The theme was cut
[VERIFIED: Holt], but the fantasy survives in four places [INFERRED]:
- the deck name;
- Cloud's Limit Break, a tiered instant whose tiers are named for real Cloud limits (Cross-Slash, Blade Beam,
  Omnislash);
- ability words named after limits on Cait Sith (Lucky Slots), Red XIII (Cosmo Memory) and Vincent (Chaos);
- the power-7 "leveling" replacement.

Likewise, the rejected Lifestream landfall survives as Lifestream's Blessing and as Bugenhagen quotes on Nature's Lore
and Rampant Growth [INFERRED].

**Q11. Making it feel purpose-built.**
- New art on every reprint.
- Flavor text drawn from game dialogue, with speaker attribution.
- The game tag on each frame [VERIFIED: CGM; image].
- Collector's Edition surge foil.
- Punch-out counters for Counter Blitz [VERIFIED: decklist].
- Four Secret Rendezvous art variants, one per date partner [VERIFIED: Collecting].
- Ability words named after in-game skills [VERIFIED card text].
- No flavor names: FF characters keep their own names [VERIFIED printing data: all flavor_name null].

**Q12. Licensed vs original.** Licensed decks get partner review: Square Enix weighed in on names, types, flavor text
and quotes, and caught localization differences [VERIFIED: G]. Wizards also cites UB naming bans [VERIFIED: Holt].
Uniquely here, one license produced four separate creative briefs, each with its own designer-familiarity problem
[VERIFIED: Holt].

**Q13. What decklists show and what needs a designer.** The decklists show the 7 motif, full party coverage, ability
words, cross-game land quotes, and which reprints have flavor text. Only the designer accounts tell us what was
rejected (landfall, limit breaks, 4/5, jobs, Noctis), who proposed what (Skolnik, Gordon), and which reprints were
chosen on purpose for scenes.

---

## 5. Deck analysis

### Limit Break (FINAL FANTASY VII): deep
- **Central fantasy:** Cloud's party arms up with their signature weapons and "levels up" past power 7 to bring down
  Shinra and Sephiroth.
- **Verbs:** equip, attach, attack, reach power 7, take extra combats, draw off equipped attackers, destroy tapped
  creatures, foretell big spells.
- **How gameplay expresses it:**
  - 16 Equipment, with the party's weapons pictured or named: Buster Sword on Hero's Blade, Nail Bat on Behemoth
    Sledge, Conformer Shuriken, Wrecking Ball Arm, Summoning Materia.
  - Power-7 payoffs.
  - Shinra's military as Soldier tokens: Heidegger, SOLDIER Military Program.
  - Foretell for the slow-burn plot spells: Holy, Meteor.
  - [INFERRED]
- **Recognizable cards:** Cloud, Ex-SOLDIER; Tifa, Martial Artist; Cloud's Limit Break; Zack Fair; Sephiroth, Fallen
  Hero; Ultimate Magic: Meteor; Ultimate Magic: Holy; Wrecking Ball Arm; Clever Concealment; Secret Rendezvous;
  Hero's Blade.
- **Where flavor is thin:**
  - Several art-only reprints with no clear referent: Mask of Memory, Professional Face-Breaker, Bronze Guardian.
  - Generic ramp carrying Bugenhagen quotes.
  - 9 lands quoting other games.
  - Only one summon.
  - Limit breaks as a mechanic reduced to one card.
- **Flavor integration: 4/5 [INFERRED].** Every party member is a well-mapped legend, the 7 motif is everywhere, and
  the weapons are real Equipment. Points off for the cut limit-break mechanic (the deck's name promises more than one
  card delivers) and a dozen interchangeable Equipment/ramp staples whose link is a quote.

### Counter Blitz (FINAL FANTASY X): deep
- **Central fantasy:** Yuna's guardians grow along the Sphere Grid and protect the summoner on her pilgrimage, while
  the aeons she calls fade as their story counters run out.
- **Verbs:** put counters, move counters, proliferate, steal counters, summon (Sagas), send (exile dead), draw when
  countered creatures connect.
- **How gameplay expresses it:**
  - Leveling = counters [VERIFIED: Holt].
  - Tidus moving counters = passing between teammates [INFERRED]; it also extends Sagas [VERIFIED: Holt].
  - Four Saga aeons whose chapters copy their in-game behavior: Valefor delays, Magus Sisters act randomly, Yojimbo
    takes payment [INFERRED].
  - Sin absorbs counters and always comes back [INFERRED].
- **Recognizable cards:** Tidus; Yuna, Grand Summoner; Sphere Grid; Blitzball Stadium; Summon: Valefor; Summon: Magus
  Sisters; Sin, Unending Cataclysm; Yuna's Decision; Yuna's Whistle; Together Forever; Inspiring Call; Farewell.
- **Where flavor is thin:**
  - Generic counter enablers with unidentifiable art: Fathom Mage, Gyre Sage, Incubation Druid, Chasm Skulker,
    Tireless Tracker, Scholar of New Horizons.
  - 7 off-game lands.
- **Flavor integration: 4/5 (high) [INFERRED].** The deepest mechanic-to-system mapping of the four (Sphere Grid,
  Cheer, Grand Summon, Steal, Ronso Rage), plus the densest run of story-moment reprints, chosen and approved on
  purpose. Points off for the large block of counter staples whose art adds nothing specific.

### Revival Trance (FINAL FANTASY VI): light
- **Central fantasy:** in the World of Ruin, Celes and Terra gather the scattered Returners for the final assault on
  Kefka [VERIFIED: Holt].
- **Verbs:** mill, reanimate, cast from the graveyard, flash back.
- **How gameplay expresses it:** "Returning" party members from the graveyard. Rejoin the Fight even lets opponents
  pick who comes back. The Falcon, Airship Restored brings a creature back when it connects (rebuilding the party by
  airship). The Warring Triad needs a full graveyard [INFERRED from card text].
- **Recognizable cards:** Terra, Herald of Hope (Trance); Celes, Rune Knight; Kefka, Dancing Mad; Rejoin the Fight;
  Rise of the Dark Realms; The Falcon; Phoenix Down; Espers to Magicite; Umaro (random modes); Setzer (coin flips).
- **Where flavor is thin:** stock black reanimation staples (Reanimate, Stitch Together, Sepulchral Primordial) read
  as death, the very framing Holt tried to avoid [INFERRED].
- **Flavor integration: 4/5 [INFERRED].** The reframing is well thought out, and party ability words (Mug, Rage,
  Sketch and Lore, Pray, Dance) map to FFVI commands. The "not dead" story still has to live inside a graveyard
  engine.

### Scions & Spellcraft (FINAL FANTASY XIV): light
- **Central fantasy:** you are a Warrior of Light (Hero tokens with job-select gear) fighting alongside the Scions in a
  spell-and-cooldown rotation [VERIFIED: Holt].
- **Verbs:** cast noncreature spells, drain, choose a job, rebound, draw extra cards.
- **How gameplay expresses it:**
  - Job-select Equipment builds your own hero [VERIFIED: Holt].
  - Transpose's rebound stands for a cooldown [VERIFIED: Holt].
  - Champions from Beyond's Light Party (4 attackers) and Full Party (8) match FFXIV party sizes [INFERRED].
  - Alisaie's Dualcast and Alphinaud's Eukrasia are job skills [INFERRED].
  - Tome of Legends = Wondrous Tails [VERIFIED: Holt].
- **Recognizable cards:** Y'shtola; G'raha Tia; Alisaie and Alphinaud (partner with); Hildibrand Manderville;
  Emet-Selch; Transpose; the job-select Equipment; Champions from Beyond.
- **Where flavor is thin:** a large bank of generic control staples (Swords to Plowshares, Vindicate, Propaganda,
  Talismans) and a theme that Holt says came last [VERIFIED: Holt].
- **Flavor integration: 4/5 [INFERRED].** Clever answers to an MMO with no fixed protagonist (Hero tokens, party-size
  thresholds). Points off because the spellslinger shell is the most interchangeable of the four.

---

## 6. Patterns: deep integration vs decoration (FIC)

1. **Named in-game ability → ability word → rules that act like the ability.** This is the strongest pattern
   [INFERRED]. Ronso Rage (copy an enemy), Steal (take an opponent's counter), Grand Summon (enters with extra
   counters), Lucky Slots (random top card), Kujata's Lightning/Ice/Fire chapters, Magus Sisters' random commands,
   Sonic Wings → stun counters. Decoration is an ability word whose rules ignore the source: Cosmo Memory (Red XIII)
   is just Equipment recursion, and Jump (Cid) is just flying.
2. **A franchise number becomes a rules threshold.** Holt verified that 7 drives Limit Break. It tested better than 4
   or 5, and it ties eight new cards together without words. Counter Blitz's version is "kinds of counters" (Blitzball
   Stadium) [INFERRED].
3. **Reprints carry the non-combat story.** Holt targeted "non-combative story moments" [VERIFIED]. The best ones also
   have a mechanical pun: Clever Concealment phases out (disguise), Secret Rendezvous has two players draw (a date),
   Collective Effort taps your team (group rescue), Endless Detour tucks a card away (Rikku's detours). The weakest
   rely on a quote alone (Vandalblast, Farseek, Inspiring Statuary) [INFERRED].
4. **Death mechanics get story-specific framing.** Zack Fair's sacrifice passes counters and Equipment (the Buster
   Sword handoff). Sin shuffles back into the library. Auron and Jyscal are typed Spirit because they are unsent.
   FFVI's reanimation was deliberately recast as regrouping [VERIFIED: Holt for FFVI; INFERRED for the rest].
5. **Shared printings leak flavor across decks.** Only three staples got per-deck art. Every shared land carries one
   game's quote into the other decks, which a fan opening Limit Break will notice (Brushland's FFX tag) [VERIFIED
   printing data + image]. In a multi-franchise product this is the main decoration-level mismatch.
6. **Rejected ideas leave residue.** The cut limit-break theme survives as a card, a deck name and ability words. The
   rejected Lifestream landfall survives as a card name and quotes [INFERRED]. When a mechanic is cut, the fantasy
   moves into naming instead of disappearing.
7. **Process tells.** One designer owned all four briefs and played the games he didn't know. A running reprint-and-
   art document was taken to the creative lead. Product architecture added collector hooks (Secret Rendezvous
   variants). Partner review covered names, quotes and localization [VERIFIED: Holt, CGM, G].
