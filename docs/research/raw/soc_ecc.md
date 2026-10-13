# soc_ecc: Secrets of Strixhaven Commander (SOC) and Lorwyn Eclipsed Commander (ECC)

These are two Commander products for original Magic settings. The 2026 return to Strixhaven has five college decks; the 2026 return to Lorwyn-Shadowmoor has two "light vs dark" decks.
**Deep audit:** Lorehold Spirit (SOC) and Blight Curse (ECC). The card-by-card audit is in `soc_ecc_audit.json` (137 records).
**Light analysis:** Prismari Artistry, Quandrix Unlimited, Silverquill Influence, Witherbloom Pestilence, Dance of the Elements.

Card data comes from `scripts/research_decklist.py` (MTGJSON product printings plus Scryfall). For every reprint I also asked Scryfall whether the product printing's
illustration and flavor text were used in an earlier printing, and in which set the art and flavor text first appeared. The scratch script is
`soc_ecc/origin.py` in the session scratchpad. Those results are labeled `[VERIFIED: card data]`.

---

## 1. Sources

| URL | Title | Author / role | Date | Covers | Loaded? |
|---|---|---|---|---|---|
| https://magic.wizards.com/en/news/making-magic/schools-in-session-part-2 | School's in Session, Part 2 | Mark Rosewater (Head Designer) | 2026-04-13 | SOS set design story; Commander Design team bios; flashback becoming R/W; classes cut but two kept in Commander; mascot token changes | Yes |
| https://magic.wizards.com/en/news/making-magic/schools-in-session-part-1 | School's in Session, Part 1 | Mark Rosewater | 2026-04-06 | Vision/exploratory design; Must/Might/Won't-do lists from original Strixhaven; classes; Commander team deferred to Part 2 | Yes |
| https://magic.wizards.com/en/news/making-magic/secrets-of-strixhaven-vision-design-handoff-part-1 | SOS Vision Design Handoff, Part 1 | Rosewater with Annie Sardelis (vision lead) | 2026-04-20 | Creative north star "field trip gone wrong"; each college's discipline, play style and mascot; colleges should play alike in Limited and Commander | Yes |
| https://magic.wizards.com/en/news/making-magic/secrets-of-strixhaven-vision-design-handoff-part-2 | SOS Vision Design Handoff, Part 2 | Rosewater | 2026-04-27 | Mechanics section (prepared spells, magecraft) | Not fetched (found in search; mechanics only) |
| https://magic.wizards.com/en/news/announcements/secrets-of-strixhaven-commander-decklists | Secrets of Strixhaven Commander Decklists | Jubilee Finnegan | 2026-04-01 | Product contents, five decks with two commanders each, full lists, tokens | Yes |
| https://magic.wizards.com/en/news/magic-story/the-legends-of-secrets-of-strixhaven | The Legends of Secrets of Strixhaven | Lauren Bond, Laurel Pratt (story) | 2026-04-13 | Official profiles: Quintorius, Augusta, Kirol, Excava, Velomachus, Killian, Rootha, Zimone, Dina, Scriv, Muddle, Gorma, Primo | Yes |
| https://magic.wizards.com/en/news/making-magic/total-eclipsed-of-the-sun | Total Eclipsed of the Sun | Rosewater, with Mark Gottlieb and Ellie Rice sections | 2026-01-05 | ECL design; Commander team (Ellie Rice lead, Adam Prosak fine-tuning); Lorwyn/Shadowmoor merge; -1/-1 counters only | Yes |
| https://magic.wizards.com/en/news/making-magic/lorwyn-eclipsed-vision-design-handoff-document-part-1 | ECL Vision Design Handoff, Part 1 | Rosewater / Gottlieb | 2026-01-12 | Lorwyn is the default side and Shadowmoor its "dark mirror"; blight's origin and intent; no +1/+1 counters | Yes |
| https://magic.wizards.com/en/news/making-magic/then-and-now-part-1 | Then and Now, Part 1 | Rosewater | 2026-01-26 | Callbacks in ECL (Commands, Champions, Hatchlings); no ECC cards | Yes |
| https://magic.wizards.com/en/news/making-magic/then-and-now-part-2 | Then and Now, Part 2 | Rosewater | 2026-02-02 | **Oft-Nabbed Goat (ECC)** design story; Elemental Incarnations mixing evoke and Shadowmoor hybrid | Yes |
| https://magic.wizards.com/en/news/announcements/lorwyn-eclipsed-commander-decklists | Lorwyn Eclipsed Commander Decklists | Jubilee Finnegan | 2026-01-06 | Product contents, deck blurbs, commanders, lists ("Shadowmoor Arcane Signet", "Shadowmoor Command Tower") | Yes |
| https://magic.wizards.com/en/news/magic-story/the-legends-of-lorwyn-eclipsed | The Legends of Lorwyn Eclipsed | Neale LaPlante Johnson (story) | 2026-01-13 | Official profiles: Auntie Ool, The Reaper, Ashling, Ferrafor, Auntie Grub, Isilu/Eirdu; Shadowmoor tone | Yes |
| https://www.gamespot.com/gallery/heres-an-exclusive-look-at-mtg-secrets-of-strixhavens-witherbloom-pestilence-commander-precon/2900-7627/ | Exclusive look at Witherbloom Pestilence | GameSpot (interview with Daniel Holt) | 2026-03/04 | Holt on the five decks | **No** (HTTP 403 / Cloudflare). Seen only through search-engine summaries, so its content is `[UNRESOLVED]` |
| https://www.coolstuffinc.com/a/paigesmith-seo-04022026-the-five-secrets-of-strixhaven-commander-decks-are-finally-unveiled | The Five SOC Decks Are Finally Unveiled | Paige Smith (retailer blog) | 2026-04-02 | Holt quote on Silverquill's Aura approach (citing GameSpot/Polygon/IGN); names three new-art reprints in Lorehold | Yes (community) |
| https://www.coolstuffinc.com/a/cashinds-seo-04062026-a-look-at-the-lorehold-spirit-commander-deck | A Look at the Lorehold Spirit Commander Deck | Cas Hinds (retailer blog) | 2026-04-06 | Player-side review; no designer quotes | Yes (community) |
| https://www.wargamer.com/new-strixhaven-mtg-commander-deck-reveals-are-a-welcome-antidote-for-universes-beyond-fatigue | SOC reveals as antidote to UB fatigue | Cat Bussell (press) | 2026-04-01 | Reception: original-setting decks vs Universes Beyond | Yes (community) |
| https://www.mtgsalvation.com/articles/features/49935-auntie-ools-long-slow-goodbye-a-look-at-lorwyn | Auntie Ool's Long, Slow Goodbye | Mike BC (community) | 2026-01-29 | Player review of Blight Curse; no designer quotes | Yes (community) |
| Scryfall API (`/cards/{set}/{n}`, `prints_search_uri`) | Card data | n/a | queried 2026-10-13 | Product printings; first appearance of every reprint's art and flavor text | Yes |

I found no designer-written deck article (no "Making of the Commander decks" piece) for either product. The SOC Commander team is introduced only in short bios.
The ECC team appears only in a bio section. The single card-level designer account of a deck card is Oft-Nabbed Goat.

---

## 2. Inventory check

| Product | Official Wizards decklist page | `--list` deck id | Commander(s) in `--list` | Notes |
|---|---|---|---|---|
| SOC | Lorehold Spirit (R/W): Quintorius, History Chaser; Excava, the Risen Past | LoreholdSpirit_SOC | Quintorius only | `--list` and the MTGJSON dump mark only the face commander. Excava appears as a normal card. The official page lists both as commanders `[VERIFIED: DL page]` |
| SOC | Prismari Artistry (U/R): Rootha, Mastering the Moment; Muddle, the Ever-Changing | PrismariArtistry_SOC | Rootha | same |
| SOC | Quandrix Unlimited (G/U): Zimone, Infinite Analyst; Primo, the Unbounded | QuandrixUnlimited_SOC | Zimone | same |
| SOC | Silverquill Influence (W/B): Killian, Decisive Mentor; Scriv, the Obligator | SilverquillInfluence_SOC | Killian | same |
| SOC | Witherbloom Pestilence (B/G): Dina, Essence Brewer; Gorma, the Gullet | WitherbloomPestilence_SOC | Dina | same |
| ECC | Blight Curse (B/R/G): Auntie Ool, Cursewretch; The Reaper, King No More | BlightCurse_ECC | Auntie Ool | same |
| ECC | Dance of the Elements (WUBRG): Ashling, the Limitless; Mass of Mysteries | DanceOfTheElements_ECC | Ashling | same |

- No omissions and no extra products. Both products match their official pages deck for deck.
- **"New" count difference.** The official pages say each deck has 10 new-to-Magic cards, plus two new foil commanders. `--list` reports 16 new for Lorehold and 14 for Blight Curse. The extra
  cards are **main-set cards shipped inside the deck**, which MTGJSON counts as new because they premiered the same day. In Lorehold these are Kirol, History Buff; Lorehold Charm; Primary Research; and Fields of Strife, all SOS
  printings. In Blight Curse they are Burning Curiosity and Lasting Tarfire, ECL printings. Counting only SOC/ECC-numbered new cards gives 12 per deck (10 plus 2 commanders), which matches
  the official count `[VERIFIED: card data + DL pages]`.
- **Printing differences.** Some reprints ship as main-set printings with new Strixhaven art or flavor: Seize the Spoils (SOS #129), Terramorphic Expanse (SOS #265), and the SOS basics. On the ECC side,
  Evolving Wilds (ECL #264) and the ECL basics do the same. The official ECC page names two cards as "Shadowmoor Arcane Signet" and "Shadowmoor Command Tower" `[VERIFIED: ECC DL page]`.

---

## 3. Case-study notes (per source)

### 3a. School's in Session Part 2 (Rosewater, SOS set and Commander design)
- **Commander team.** Daniel Holt led all five SOC decks, with Megan Smith, Melissa DeTora and Tori Spurling. Each bio pairs the designer with a college as a joke (DeTora's knack for number patterns fits
  Quandrix, and Holt is billed as a Lorehold enthusiast). The article does **not** say who built which deck, and it does not discuss commanders or reprints `[VERIFIED: SIS2]`.
- **Faction mechanics changed in set design.** Vision design kept the original "shared mechanics, used differently" structure. Set design later gave each college its own hook:
  repartee for Silverquill, opus for Prismari, infusion for Witherbloom, increment for Quandrix, and **flashback for Lorehold**. Flashback started in all five colors and was narrowed to R/W
  because it suited Lorehold `[VERIFIED: SIS2]`. In the Lorehold deck, flashback appears only on reprints (Faithless Looting, Sevinne's Reclamation). The deck's own glue is "cards leaving
  your graveyard", which flashback happens to trigger `[INFERRED]`.
- **Classes were cut from the main set, but two survived into the Commander decks** `[VERIFIED: SIS2]`. These are Advanced Reconstruction (Lorehold) and Intermediate Chirography (Silverquill)
  `[VERIFIED: card data]`. Both names read like course titles, so the Class card type becomes a school pun `[INFERRED]`.
- **Lorehold's mascot changed.** The Spirit mascot was handed off as a 2/3 artifact that exiled graveyard cards when it attacked. It shipped as a vanilla 2/2 `[VERIFIED: SIS2]`. The handoff
  doc says the extra text was cut because the complexity was needed elsewhere `[VERIFIED: HAND1]`. The commander deck does not use that 2/2. It uses Quintorius's 3/2 R/W Spirit from 2021 `[VERIFIED: card data]`.

### 3b. SOS Vision Design Handoff Part 1 (Sardelis, via Rosewater)
- **North star: a field trip gone wrong.** Students leave campus to explore Arcavios, and the Omenpaths link to Lorwyn Eclipsed `[VERIFIED: HAND1]`.
- **Lorehold.** It is defined as archaeomancy, the study of the past: a slow graveyard deck about cards leaving the graveyard and reanimation, with an artifact angle as a nod to
  archaeology. The article treats the graveyard as the way to explore the past `[VERIFIED: HAND1]`. The Lorehold Commander deck follows this brief closely. Its commander, Excava, Lorehold Archivist,
  Relic Retriever and Primary Research all hinge on "a card left your graveyard". Artifacts show up through Restore Relic and Excava `[VERIFIED: card data]`.
- **Commander constraint.** The team wanted the colleges to play similarly in Limited and Commander, and wanted both Strixhaven sets' cards to work together `[VERIFIED: HAND1]`. This explains
  the heavy use of 2021 STX/C21 reprints (section 6).

### 3c. Legends of Secrets of Strixhaven (Bond and Pratt, story)
- **Quintorius** recently became a planeswalker. He researches a lost colonizing people across the Multiverse and has returned to guide Lorehold students at the Fields of Strife
  `[VERIFIED: LEG-SOS]`. On cards: "Legendary Planeswalker" that can be your commander, and a +1 that loots and mills (research) `[VERIFIED: card data]`.
- **Augusta** died in the Phyrexian invasion, arranged to be summoned back as a spirit, and is interim dean training a successor `[VERIFIED: LEG-SOS]`. Her card changed from Human Cleric (STX) to
  Spirit Advisor, and her flavor line is about not abandoning her students `[VERIFIED: card data]`.
- **Excava** is an animated war-horse statue from the Blood Age that died at the Fields of Strife. As a spirit she carries only worthy riders `[VERIFIED: LEG-SOS]`.
- **Kirol** is a ruin-loving vampire torn between history and family expectations `[VERIFIED: LEG-SOS]`.
- **Velomachus Lorehold** is the founder dragon who records history but rarely intervenes `[VERIFIED: LEG-SOS]`. In the deck she appears only as a flavor-text quote on Turbulent Steppe. She is the only
  founder dragon absent from her college's SOC deck: Galazeth, Tanazir, Shadrix and Beledros are all in their decks `[VERIFIED: card data]`.
- The commander faces are all original-STX students "aged up" after the Phyrexian invasion (Killian, Rootha, Zimone, Dina, Quintorius). Each secondary commander is a college creature with a new
  identity (Scriv the contract-enforcing inkling, Muddle the unfinished elemental, Gorma the spared pest, Primo the fractal wolf, Excava the statue horse) `[VERIFIED: LEG-SOS]`.

### 3d. Daniel Holt interview (GameSpot), not loaded
- A search-engine summary attributes three points to Holt: (1) each deck is led by a returning STX legend, and he asked what the original uncommon would look like as the face of a
  deck; (2) he wanted as many cards flavored for Strixhaven as possible; (3) a target of about 60% of cards with Strixhaven or Arcavios art. **The page returned 403, so all of this is
  `[UNRESOLVED]`.** Point (1) agrees with the card evidence: Quintorius, History Chaser's static is word for word his 2021 uncommon's trigger `[VERIFIED: card data]`. I measured point (3).
  Counting cards whose art is new or was first printed in STX/STA/C21/SOS/SOC, including basics, the shares are Lorehold 53/100, Prismari 57, Quandrix 51, Silverquill 50 and
  Witherbloom 54. Excluding basics, they are 40-49% `[VERIFIED: card data]`. These numbers sit a little under the reported 60%. The gap may come from a different definition (for example, counting
  new flavor text) `[INFERRED]`.
- CoolStuffInc, citing GameSpot/Polygon/IGN, quotes Holt as saying Silverquill went Aura-heavy because players had built the original Killian that way `[community, citing interview]`.
  That is player behavior with the 2021 card shaping the 2026 deck.

### 3e. Total Eclipsed of the Sun and ECL Vision Handoff Part 1 (ECL design)
- Ellie Rice led Commander design (her first lead), and Adam Prosak did fine-tuning. The article says **nothing** about how the two decks were conceived `[VERIFIED: TE]`.
- **The setting brief.** Lorwyn and Shadowmoor have merged geographically. Lorwyn is the default and iconic side; Shadowmoor is the "dark mirror" with more mechanical depth `[VERIFIED: HAND-ECL]`.
  The two ECC decks split along that line: Dance of the Elements is "light", with Ashling's beauty, and Blight Curse is "dark", hexing your opponents `[VERIFIED: ECC DL page]`.
- **Blight** is new. It puts -1/-1 counters on your own creatures as a cost, works as a finer-grained sacrifice, and is tied to black, red and Goblins. It was designed to give -1/-1 counters a role
  without Shadowmoor's grinding attrition `[VERIFIED: HAND-ECL]`. The set uses only -1/-1 counters, because mixing them with +1/+1 counters was confusing in playtests `[VERIFIED: TE, HAND-ECL]`. Blight Curse's commander is a B/R/G
  Goblin with "Ward—Blight 2". That puts the main-set mechanic's color and creature-type identity on the face card `[VERIFIED: card data]`.
- Wither is avoided as a main-set mechanic because of attrition `[VERIFIED: HAND-ECL]`. The Commander deck reprints the wither cards anyway (Kulrath Knight, Midnight Banshee, Necroskitter,
  Everlasting Torment, Massacre Girl, Village Pillagers). Commander is where the Shadowmoor attrition fantasy gets its full expression `[INFERRED]`.

### 3f. Then and Now Part 2 (Oft-Nabbed Goat, ECC)
- The card **did not start as a callback.** It came from wanting to do something with -1/-1 counters that +1/+1 counters could not easily do: a creature that is stolen back and forth and
  builds counters while its power stays near zero. A +1/+1 version would have needed to start around 5/5 `[VERIFIED: TN2]`.
- **Goat was chosen afterward**, because Lorwyn established Goats as the creature that gets stolen (Goatnapper). That gives the card a callback after the fact `[VERIFIED: TN2]`.
  This is the clearest evidence in this group of **mechanics first, flavor fitted from the setting's existing jokes**. The deck reinforces it with a reprint whose new flavor text is also a goat joke (Hoarder's
  Greed) `[VERIFIED: card data]`.
- Elemental Incarnations mix Lorwyn's evoke with Shadowmoor's hybrid two-effect designs `[VERIFIED: TN2]`. Dance of the Elements adds five new Incarnations named for emotions (Belonging,
  Lamentation, Jubilation, Impulsivity, Subterfuge), which use encore instead of evoke, while Ashling grants evoke `[VERIFIED: card data]`.

### 3g. Legends of Lorwyn Eclipsed (story)
- **Auntie Ool** is a Shadowmoor boggart feared for harsh curses over small slights. She spreads blight, tames wild magic, and lives in a hut on giant frog legs `[VERIFIED: LEG-ECL]`.
- **The Reaper** is a scarecrow ruler with disputed origins. It lost territory when the planes merged and spreads blight to regain its realm `[VERIFIED: LEG-ECL]`.
- **Ferrafor** is the last yew treefolk, revived from a sapling cutting. Her Shadowmoor self is cruel and works through hexes and chaos `[VERIFIED: LEG-ECL]`.
- **Isilu and Eirdu** are the twin worldsouls of night and day `[VERIFIED: LEG-ECL]`. They appear as the paired flavor text on the two decks' Sol Rings and Arcane Signets `[VERIFIED: card data]`.

---

## 4. Answers to the research questions

**Q1. What comes first?** For these faction and returning-world products, the **product's creative brief and the college or plane identity** come first. Then **one returning character per
faction**, then mechanics. In SOC, the deck count and color pairs are fixed by the five colleges. Each face commander is a 2021 student `[VERIFIED: DL page, LEG-SOS]`. Holt reportedly started
from what that student's old uncommon would look like as a deck's face `[UNRESOLVED: GameSpot]`, and Quintorius's card supports that `[VERIFIED: card data]`. In ECC the split is the setting's own
duality, light versus dark, and each deck showcases one main-set mechanic: evoke for Dance, blight for Blight Curse `[VERIFIED: ECC DL page]`. At the level of individual cards, Oft-Nabbed Goat
was mechanics first `[VERIFIED: TN2]`.

**Q2. How do designers get from a broad universe to a specific deck?** They reuse an existing faction axis rather than invent one: college equals deck, or Lorwyn versus Shadowmoor equals deck. The college's
**set-level discipline** becomes the deck's play pattern. For Lorehold, archaeomancy (studying the past) becomes "cards leave the graveyard" `[VERIFIED: HAND1 + card data]`. For Blight Curse,
Shadowmoor plus blight becomes -1/-1 counters on everyone `[VERIFIED: HAND-ECL + card data]`.

**Q3. How are characters and moments chosen?** Returning, already-popular characters fill the commander slots: the STX students, Ashling, and the Reaper King. New characters fill the secondary
slots: Excava, Scriv, Muddle, Gorma, Primo, Mass of Mysteries, and Auntie Ool as a new face `[VERIFIED: LEG-SOS, LEG-ECL]`. Story events from the new set's lore are encoded in type lines and
flavor. Augusta's death makes her a Spirit, Quintorius's planeswalker spark makes him a planeswalker, and the Reaper's lost realm puts "King No More" in its name and drops two of its colors
`[VERIFIED: card data + LEG]`. Older character printings come back as reprints to show a character across time: three Quintorius cards (STX 2021, MOM 2023, SOC 2026) and three Zimones in
Quandrix `[VERIFIED: card data]`.

**Q4. Which elements become mechanics?**
- *Discipline becomes a trigger.* Studying the past becomes "whenever cards leave your graveyard" (Quintorius, Kirol, Spirit of Resilience, Relic Retriever, Primary Research, Advanced Reconstruction)
  `[VERIFIED: card data]`.
- *Social behavior becomes a rules hook.* "Curses for small transgressions" becomes Ward—Blight 2 on Auntie Ool `[INFERRED from LEG-ECL + card text]`.
- *An item becomes a token generator.* The wickersmith's tools make Scarecrow tokens `[VERIFIED: card data]`.
- *A character's relationship becomes a two-commander pair.* Zimone and her fractal protector Primo share the base-power-0 Fractal plan `[VERIFIED: LEG-SOS + card data]`.

**Q5. Alternatives considered and rejected?** Only set-level evidence is available. Lorehold's mascot lost its graveyard-exile attack trigger. Classes and extra credit were cut from the main set,
but two Classes were rescued for Commander. Flashback went from five colors to R/W. Mixing +1/+1 and -1/-1 counters in ECL was rejected after testing `[VERIFIED: SIS2, HAND1, TE]`. No source
describes rejected options inside a Commander deck `[UNRESOLVED]`.

**Q6. How are reprints chosen to represent moments?** The evidence shows four channels:
1. **Same-setting reprints:** 2021 STX/C21 cards in SOC, and 2008 Shadowmoor/Eventide cards in Blight Curse. In Lorehold, 20 reprints have STX-family art. In Blight Curse, 22 reprints have Lorwyn-family art `[VERIFIED: card data]`.
2. **Reprints with new art (and usually new flavor) commissioned for the product.** Lorehold has 8 with new art (Arcane Signet, Sol Ring, Fabled Passage, Terramorphic Expanse, Seize the Spoils, Moonshaker Cavalry, Wave of Reckoning, Staff of the Storyteller). All except Staff, which has no flavor text, also got new flavor. Blight Curse has 12 (Arcane Signet, Sol Ring, Command Tower, Blowfly Infestation, Fire Covenant, Hoarder's Greed, Ignoble Hierarch, Necroskitter, Tree of Perdition, Vernal Fen, Festering Thicket, Evolving Wilds) `[VERIFIED: card data]`.
3. **New flavor text on existing art.** Command Tower in SOC ("knowledge is wasted if not shared") `[VERIFIED: card data]`.
4. **Off-plane reprints whose existing name or flavor happens to fit.** Examples are Mind Stone's Ixalan archaeology flavor, Tocasia's Welcome (Tocasia was an archaeologist), and Squee's "impossible to get rid of" joke on a card that keeps leaving the graveyard. Whether these were picked for flavor is `[INFERRED]`.

**Q7. When is a weaker card the better creative choice?** Evidence is limited. In Lorehold, Quintorius, Field Historian is a five-mana 2021 uncommon included alongside the commander, and
reads as character redundancy more than raw power `[INFERRED]`. In Blight Curse, Oft-Nabbed Goat is a 0/5 that helps opponents draw. It exists to create a story at the table rather than for efficiency
`[VERIFIED: TN2 for intent]`.

**Q8. Avoiding a generic tribal or counters deck?** Both deep decks lean on a **mechanical noun that is also a world noun**. In Lorehold, "Spirit" is the token the story produces: the Blood Age dead at the
Fields of Strife. In Blight Curse, the "-1/-1 counter" is the curse and the blight. New cards and new-art reprints then tie the noun to the place. Both decks still fall back to generic pools. Lorehold
uses **Spirit typal glue from Kamigawa** (Ao, Atsushi, Drumbellower, Kami of Ancient Law, Containment Construct) and generic white reanimation (Sun Titan, Karmic Guide, Serra Paragon, Angel of
Indemnity, Guardian Scalelord). Blight Curse uses the **Amonkhet and Phyrexian -1/-1 pool** (Archfiend of Ifnir, Hapatra, Liliana Death Wielder, The Scorpion God, Skinrender, Black Sun's Zenith,
Carnifex Demon, Glissa Sunslayer, compleated Vraska) `[VERIFIED: card data; judgement INFERRED]`.

**Q9. What kills ideas?** Complexity budget (Lorehold mascot text), set-level play patterns (classes, extra credit, mixing counter types), and another set already using a mechanic (flashback
was cut from STX in 2021 partly because Innistrad: Midnight Hunt had it) `[VERIFIED: SIS2, HAND1, TE]`. In Commander, color identity forces off-plane fillers. R/W has thin ramp, so
Bitterthorn (a Phyrexian equipment) is the ramp piece, and community coverage notes it exists for that reason `[community]` `[INFERRED]`.

**Q10. Preserving the fantasy when mechanics change?** In SOS, the Spirit mascot lost its archaeology text. The Commander deck instead revives Quintorius's 2021 token with a "cards left your
graveyard" trigger, which keeps the "spirits of the past rise when you dig" fantasy alive at the deck level `[INFERRED]`.

**Q11. What makes it feel purpose-built?**
- Two borderless foil commanders per deck `[VERIFIED: DL pages]`.
- About 40-49% of nonbasic cards with setting art, rising to about 50-57% with the product's own basics `[VERIFIED: card data]`.
- Staples reskinned per deck, and in ECC **mirrored between the two decks**. Sol Ring carries a "Verselet of Shadowmoor" about Isilu in Blight Curse and a "Verselet of Lorwyn" about Eirdu in Dance. Arcane Signet carries Isilu versus Eirdu. Command Tower is a Rotbog boggart tower versus the flamekin Path of Flame. Vernal Fen says "Shadowmoor contains many such places" while Sodden Verdure says "Lorwyn contains many such places" `[VERIFIED: card data]`.
- Prepared spells on new cards borrow iconic old spell names (Wheel of Fortune, Braingeyser, Channel, Replenish, Exsanguinate), a Mystical-Archive-style touch `[VERIFIED: card data; intent INFERRED]`.
- No flavor names are used in either product `[VERIFIED: card data]`. Purpose-built feel comes from new art and new flavor text, not renames. Universes Beyond decks lean on flavor names instead (see 6).

**Q12. How do original-setting, faction and licensed products differ?** In these products, reprints are **re-illustrated and re-flavored into the world** instead of renamed. Characters come from the
setting's own story team, with official profiles published the same week. Mechanics come from the main set: prepared, Classes and flashback in SOC; blight, evoke, vivid and changeling in ECC. Cross-product continuity
is possible. An ECL Evolving Wilds quotes a Strixhaven first-year lost on a trip, tying into SOS's Omenpath field-trip premise `[VERIFIED: card data + HAND1]`. Press framed SOC as a
contrast to Universes Beyond fatigue `[community: Wargamer]`. A licensed product cannot re-illustrate a staple into its IP this freely without approval, and has no main-set mechanics of its own
to showcase `[INFERRED]`.

**Q13. What can be inferred from lists alone versus what needs a designer?** Lists plus Scryfall reveal new versus reprint, new art and flavor, origin sets, typal glue and callbacks, such as the Reaper's
{2/B}{2/R}{2/G} cost being a cut-down version of the Reaper King's five-color {2/x} cost. They cannot reveal intent. Oft-Nabbed Goat looks like a deliberate Goatnapper callback, but the designer says it was not one
`[VERIFIED: TN2]`. That is a direct warning against reading intent off finished cards.

---

## 5. Deck analysis

### Lorehold Spirit (SOC, R/W; Quintorius, History Chaser / Excava, the Risen Past), **deep**
- **Central fantasy:** a Lorehold archaeomancer digs up the past, and the dead of the Blood Age rise as spirits to fight again.
- **Verbs:** discard, mill, exile from graveyard, reanimate, make Spirits, pump Spirits, recur.
- **How gameplay expresses it:** every graveyard exit, whether flashback, reanimation, exile or recast, creates a 3/2 Spirit (Quintorius, Field Historian), grows something (Spirit of Resilience, Laelia),
  draws (Primary Research) or makes Treasure (Relic Retriever). Wraths leave your dead behind as Spirits (Ceaseless Conflict, Hofri). The −4 sends the spirit army in with double strike.
- **Recognizable cards:** Quintorius, History Chaser; Excava, the Risen Past; Augusta, Order Returned; Ceaseless Conflict; Lorehold Archivist // Restore Relic; Kirol, History Buff;
  Quintorius, Field Historian; Hofri Ghostforge; Relic Retriever; Fields of Strife.
- **Thin spots:** Spirit typal glue from Kamigawa (Ao, Atsushi, Drumbellower, Kami of Ancient Law), generic white reanimation (Sun Titan, Karmic Guide, Angel of Indemnity, Serra Paragon,
  Guardian Scalelord), off-plane utility (Bitterthorn, Claim Jumper, Patchwork Banner, Millikin, Currency Converter, Containment Construct). Velomachus Lorehold, Lorehold Command and Spirit
  Summoning are missing even though comparable college cards appear in the sibling decks. Velomachus's spell-casting text probably did not fit the graveyard-exit plan `[INFERRED]`.
  The audit rates 12 of 72 records strong, 26 moderate, 29 weak and 5 none.
- **Flavor integration: 4/5** `[INFERRED]`. The commander, both legends, the board wipe and the key new cards come straight from the official lore, and the mechanic is a real metaphor for
  archaeology. Points come off for the volume of Spirit-type and reanimation filler with no Arcavios connection.

### Blight Curse (ECC, B/R/G; Auntie Ool, Cursewretch / The Reaper, King No More), **deep**
- **Central fantasy:** Shadowmoor's boggart hag curses everything in reach, and the blight turns the cursed into her fuel and her opponents' doom.
- **Verbs:** blight (curse your own creatures), wither, spread -1/-1 counters, drain, draw, steal the cursed dead, proliferate.
- **How gameplay expresses it:** Auntie Ool rewards counters on your creatures with cards and on theirs with life loss, so the deck curses indiscriminately. Shadowmoor originals (Everlasting
  Torment, Kulrath Knight, Grim Poppet, Incremental Blight, Midnight Banshee, Dusk Urchins, Wickerbough Elder) convert damage and attrition into counters. The Reaper and Necroskitter
  recruit the cursed dead, matching the Reaper's lore of spreading blight to rebuild a realm.
- **Recognizable cards:** Auntie Ool; The Reaper, King No More; Oft-Nabbed Goat; Dread Tiller; Wickersmith's Tools; Ferrafor, Young Yew; Everlasting Torment; Kulrath Knight; Grim Poppet;
  Shadowmoor Command Tower and Sol Ring.
- **Thin spots:** the Amonkhet -1/-1 package and the Phyrexian package. Their flavor texts quote Geth, Elesh Norn and compleated planeswalkers, which works against the fairy-tale horror.
  The deck also carries generic Jund removal and draw (Terminate, Putrefy, Assassin's Trophy, Infernal Grasp, Night's Whisper, Painful Truths, Harmonize, Grave Titan, Chimil). Grave Venerations is a new card with no visible
  Lorwyn hook. Audit: 17 of 65 strong, 21 moderate, 13 weak, 14 none.
- **Flavor integration: 4/5** `[INFERRED]`. The commander's ward cost is the best single mechanical metaphor in this group. The deck carries more original-setting reprints than Lorehold (22
  Lorwyn-family-art reprints versus Lorehold's 20 STX-family). Points come off for the large off-plane -1/-1 fallback pool.

### Prismari Artistry (SOC, U/R; Rootha, Mastering the Moment / Muddle, the Ever-Changing), light
- **Fantasy:** elemental artists whose big spells become living works of art. **Verbs:** cast big instants and sorceries, make Elementals, copy creatures.
- **Expression:** Rootha makes flying Elementals sized by the largest spell cast this turn. This echoes the opus/5+ mana-value Prismari identity from the handoff, and Rootha's perfectionism fits a token that is only as good as
  your biggest work `[VERIFIED: HAND1, LEG-SOS; INFERRED link]`. Muddle, an unfinished creation that changes with other students' work, becomes a copy of your creatures `[VERIFIED: LEG-SOS + card]`.
  New bard cards (Prismari Pianist, Leitmotif Composer) and Summitfest flavor on Chain Reaction ("STAY ON THE STAGE!") carry the performing-arts angle `[VERIFIED: card data]`.
- **Recognizable:** Rootha ×2, Muddle, Galazeth Prismari, Prismari Command and Charm, Prismari Pianist, Leitmotif Composer, Magma Opus, Expressive Iteration.
- **Thin:** generic big red sorceries (Volcanic Salvo, Blasphemous Act, Dance with Calamity) and Izzet-era dragons. Score **4/5** `[INFERRED]`. It has the highest share of setting art in the product (57/100).

### Quandrix Unlimited (SOC, G/U; Zimone, Infinite Analyst / Primo, the Unbounded), light
- **Fantasy:** numeromancers scaling equations to infinity. **Verbs:** cast X spells, add counters, proliferate, make Fractals.
- **Expression:** X is the mathematical variable. Zimone discounts the first X spell each turn and grows. Primo, her fractal companion, rewards base-power-0 Fractals `[VERIFIED: card data,
  LEG-SOS]`. New cards: Expansion Algorithm (proliferate X times), Lattice Library (study counters), Owlin Spiralmancer, Nev, the Practical Dean (a dean quote) `[VERIFIED: card data]`.
- **Recognizable:** three Zimones, Primo, Tanazir Quandrix, Deekah, Quandrix Command, Zimone's Hypothesis, Expansion Algorithm, Lattice Library.
- **Thin:** a hydra pile (Goldvein, Steelbane, Primordial, Lifeblood, Benevolent Hydra) plus Hardened Scales and Hangarback Walker. That is a generic +1/+1/X shell, with Eldraine and Theros flavor on several cards. Score **3.5/5** `[INFERRED]`.

### Silverquill Influence (SOC, W/B; Killian, Decisive Mentor / Scriv, the Obligator), light
- **Fantasy:** eloquence as coercion, with words (Auras and Contracts) that bind others. **Verbs:** enchant, goad, draw off enchanted attackers.
- **Expression:** Killian goads with every enchantment. Holt said the Aura focus follows how players built the original Killian `[community, citing interview]`. Scriv attaches
  "Contract" Aura tokens to opponents' creatures, which is the legend's treaty-enforcing inkling in rules form `[VERIFIED: LEG-SOS + card]`. Forum Filibuster and Intermediate Chirography (a Class) carry school puns `[VERIFIED: card data]`.
- **Recognizable:** Killian ×2, Scriv, Shadrix Silverquill, Breena, Forum Filibuster, Intermediate Chirography, Inkshield, Vanishing Verse, Forum of Amity.
- **Thin:** a large generic Aura toolbox (Ghostly Prison, Angelic Destiny, Eldrazi Conscription, Darksteel Mutation, the Impetus cycle). Score **3.5/5** `[INFERRED]`. It has the lowest setting-art share (50/100).

### Witherbloom Pestilence (SOC, B/G; Dina, Essence Brewer / Gorma, the Gullet), light
- **Fantasy:** essence brewers harvesting life from pests and sacrifice. **Verbs:** sacrifice, make Pests, gain and drain life, counters.
- **Expression:** Dina, a tea-brewing dryad, draws on sacrifice and converts power into life and counters. Gorma, the spared pest with an endless appetite, grows when creatures die
  `[VERIFIED: LEG-SOS + card]`. Pest support comes from Teacher's Pest (a pun), Pest Rescuer, Feral Appetite and Pest Infestation. STX reprints add Gyome and Trudge Garden quotes `[VERIFIED: card data]`.
- **Thin:** a standard Golgari aristocrats core (Blood Artist, Zulaport Cutthroat, Viscera Seer, Priest of Forgotten Gods, Morbid Opportunist) with Innistrad, Zendikar and Ravnica flavor. Score **3.5/5** `[INFERRED]`.

### Dance of the Elements (ECC, WUBRG; Ashling, the Limitless / Mass of Mysteries), light
- **Fantasy:** Ashling, a flamekin pilgrim who embraced the plane's duality, guides a dance of living ideas, the Elementals. **Verbs:** evoke, sacrifice, copy, cast big Elementals, encore.
- **Expression:** Ashling gives Elementals evoke {4} and returns sacrificed ones as hasty copies, so evoke stops being a sacrifice and becomes a performance. Five new Elemental Incarnations named for
  emotions extend the idea that Lorwyn elementals are concepts given form (Ingot Chewer's flavor) `[VERIFIED: card data]`. Ashling's legend says she accepts both light and shadow `[VERIFIED: LEG-ECL]`.
  The deck mirrors Blight Curse through the Eirdu Sol Ring, Arcane Signet and Command Tower `[VERIFIED: card data]`.
- **Recognizable:** Ashling, Mass of Mysteries, Horde of Notions, Mulldrifter, Shriekmaw, Fury and Endurance with new art, Smokebraider, Flamebraider, Primal Beyond, the new Incarnations.
- **Thin:** five-color mana fixing (Thriving lands, tri-lands) and generic Elemental legends from other planes (Omnath ×2, Muldrotha, Yarok, Maelstrom Wanderer). Score **4/5** `[INFERRED]`.

---

## 6. Patterns: what separates deep integration from decoration here

1. **The commander is the old card, grown up.** Quintorius, History Chaser keeps his 2021 uncommon's exact trigger and adds planeswalker loyalty, because the story gave him a spark `[VERIFIED: card data + LEG-SOS]`.
   The Reaper keeps the Reaper King's {2/x} hybrid cost shape minus two colors, plus a name stating its fall `[VERIFIED: card data; meaning INFERRED]`. When a faction or world returns, **new mechanics express
   the character's story since last time** (death becomes Spirit for Augusta, a spark becomes planeswalker for Quintorius, deposition becomes "King No More"), while **the old card's core ability carries the continuity**.
2. **Discipline becomes a trigger, not a creature type.** Lorehold is about studying the past, so the deck's trigger is "a card left your graveyard". That is more specific than "graveyard deck",
   and it lets flashback, exile, reanimation and recursion all count `[VERIFIED: HAND1 + card data]`. Blight Curse does the same with "a -1/-1 counter was put on a creature", whoever owns it.
3. **Reskin the staples, and mirror them across sibling decks.** Every SOC deck shares the same Strixhaven Sol Ring, Signet and Passage. ECC instead gives each deck its own **paired** staple flavor
   (Isilu versus Eirdu, boggart tower versus flamekin path, "Shadowmoor contains..." versus "Lorwyn contains...") `[VERIFIED: card data]`. That is cheap, high-yield flavor that adds no rules text.
4. **Reprints from the setting's own past do more than off-plane reprints with the right type.** Shadowmoor originals in Blight Curse (Everlasting Torment, Kulrath Knight, Grim Poppet,
   Wickerbough Elder) carry both mechanics and world. Off-plane cards with the right type or mechanic carry only mechanics: Kamigawa kami as "Spirits" in Lorehold, Amonkhet and Phyrexian -1/-1 cards in
   Blight Curse. Some even carry clashing flavor (Elesh Norn on Skinrender, Geth on Black Sun's Zenith) `[VERIFIED: card data; judgement INFERRED]`.
5. **Fallback pools are predictable.** When a faction mechanic needs density beyond what the setting has printed, decks reach for the last block that pushed the same mechanic: Amonkhet for -1/-1 counters, Kamigawa for Spirits, the hydra
   and Hardened Scales pool for X and counters, the aristocrats core for sacrifice, the generic Aura toolbox for Auras `[INFERRED]`. These are the thin-flavor slots in every deck here.
6. **School and world puns live in names and card types.** Classes become courses (Advanced Reconstruction, Intermediate Chirography), along with Primary Research, Teacher's Pest, Forum Filibuster and
   "past or present" votes. Goats exist to be stolen `[VERIFIED: card data; Goat VERIFIED: TN2]`. These carry tone at no complexity cost.
7. **Unlike licensed products, there are no flavor names here.** Every on-theme reprint is either native to the setting or re-illustrated and re-flavored. The setting's own story team publishes legend profiles the week
   the decks release, so each new legendary card has a canonical character sheet behind it `[VERIFIED: card data + LEG pages]`.

### Unresolved
- Which SOC designer built which deck, and any deck-level design history for either product. No designer article exists in the sources found.
- Daniel Holt's GameSpot interview could not be loaded (403). The "60% Strixhaven art" goal and his statement of method remain unverified.
- The speaker "Kequia Akosa" on Spirit of Resilience is not identified in any source read.
- Whether the off-plane flavor fits (Mind Stone's archaeology text, Tocasia's Welcome) were chosen deliberately.
