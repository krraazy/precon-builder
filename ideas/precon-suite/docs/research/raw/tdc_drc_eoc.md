# TDC / DRC / EOC: original-setting Commander decks (2025)

Group key `tdc_drc_eoc`. Products: *Tarkir: Dragonstorm Commander* (TDC, 2025-04-11, five clan decks),
*Aetherdrift Commander* (DRC, 2025-02-14, two decks), *Edge of Eternities Commander* (EOC, 2025-08-01, two decks).
Deep audit: **Temur Roar** and **Living Energy** (`tdc_drc_eoc_audit.json`, 134 rows). Light analysis: the other seven.

Labels: `[VERIFIED: url]` a primary or card-data source says it; `[INFERRED]` my reading of the finished product;
`[UNRESOLVED]` we can't tell. `[COMMUNITY: url]` marks fan or retail sources used only as supporting evidence.
Card text, printings, artists, flavor text and new/reprint status come from `scripts/research_decklist.py`
(MTGJSON product printings + Scryfall). New-art status of reprints was cross-checked against `data/arts.db` and the
collector-number ranges mtg.wiki gives for each product.

---

## 1. Sources

| URL | Title | Author / role | Date (as shown on page) | Covers | Loaded? |
|---|---|---|---|---|---|
| https://magic.wizards.com/en/news/announcements/tarkir-dragonstorm-commander-decklists | TDM Commander Decklists | Jubilee Finnegan (WotC) | 2025-03-25 (mtg.wiki cites 2025-02-21) | the 5 decks, both commanders per deck, full lists | Yes |
| https://magic.wizards.com/en/news/making-magic/a-dragonstorm-is-brewing-part-1 | A Dragonstorm Is Brewing, Part 1 | Mark Rosewater (Head Designer) | 2025-03-18 | set concept, Dragonstorm enchantments, Spirit Dragon cycle, Dragon typal crowding out morph | Yes |
| https://magic.wizards.com/en/news/making-magic/a-dragonstorm-is-brewing-part-2 | A Dragonstorm Is Brewing, Part 2 | Mark Rosewater | 2025-03-24 | Commander design team bios (Megan Smith lead), how each clan mechanic evolved (Temur: erupt → rekindle → fierce → harmonize) | Yes |
| https://magic.wizards.com/en/news/feature/collecting-tarkir-dragonstorm | Collecting TDM | Athena Froehlich & Jubilee Finnegan | 2025-03-18 | deck contents: 2 mythic borderless legends + 8 new rares per deck | Yes |
| https://magic.wizards.com/en/news/feature/planeswalkers-guide-to-tarkir-dragonstorm-part-1 | Planeswalker's Guide to TDM, Part 1 | Lauren Bond & DK Billins | 2025-02-21 | Abzan, Jeskai lore | Yes |
| https://magic.wizards.com/en/news/feature/planeswalkers-guide-to-tarkir-dragonstorm-part-2 | Planeswalker's Guide to TDM, Part 2 | Lauren Bond & DK Billins | 2025-02-24 | Sultai, Mardu, **Temur** lore (dragons, animal companions, whisperers) | Yes |
| https://magic.wizards.com/en/news/feature/the-legends-of-tarkir-dragonstorm | The Legends of TDM | Lauren Bond & DK Billins | 2025-04-02 | bios of all 10 TDC commanders (Eshki, Ureni, Felothar, Betor, Elsha, Shiko, Narset, Kotis, Teval, Zurgo, Neriv) | Yes |
| https://magic.wizards.com/en/products/tarkir-dragonstorm | TDM product page | WotC | n/a | only the tagline "Choose your clan!" for Commander | Yes (thin) |
| https://magic.wizards.com/en/news/announcements/aetherdrift-commander-decklists | Aetherdrift Commander Decklists | Jubilee Finnegan | 2025-01-24 (mtg.wiki: 2025-01-21) | both decks, both commanders, full lists | Yes |
| https://markrosewater.tumblr.com/post/773407423700598784 | Blogatog: why didn't DRC decks focus on vehicles/speed? | Mark Rosewater | 2025-01-22 | **the decks were built around Avishkar and Amonkhet** | Yes |
| https://markrosewater.tumblr.com/post/794101892755177472/im-guessing-it-was-an-experiment-to-make-three | Blogatog: were the three energy precons a success? | Mark Rosewater | 2025-09-08 | "Not as much as we hoped." | Yes |
| https://markrosewater.tumblr.com/post/793436240438509568/the-comment-on-energy-precons-got-me-thinking | Blogatog: high five to the Living Energy designer | Mark Rosewater | 2025-08-31 | player praise; no design content | Yes |
| https://magic.wizards.com/en/news/feature/collecting-aetherdrift | Collecting Aetherdrift | Jubilee Finnegan & Max McCall | 2025-01-21 (mtg.wiki: 2024-12-10) | deck names, contents; no deck descriptions | Yes |
| https://magic.wizards.com/en/news/feature/planeswalkers-guide-to-aetherdrift-part-1 | Planeswalker's Guide to Aetherdrift, Part 1 | Miguel Lopez | 2024-12-10 | racing teams; Aether Rangers with Chief Engineer Pia Nalaar; Champions of Amonkhet | Yes |
| https://magic.wizards.com/en/news/feature/planeswalkers-guide-to-aetherdrift-part-2 | Planeswalker's Guide to Aetherdrift, Part 2 | Miguel Lopez | 2024-12-11 | Avishkar Assembly, aether distribution politics, Omenpaths; Naktamun, the dead, Chitin Court | Yes |
| https://magic.wizards.com/en/news/feature/the-legends-of-aetherdrift | The Legends of Aetherdrift | Miguel Lopez | 2025-02-05 | race-team legends; Chandra racing for Nissa; Goblin Rocketeers etc. No DRC legends | Yes |
| https://magic.wizards.com/en/story/avishkar-plane | Avishkar (plane page) | WotC | undated | aether as ecology + invention, Consulate overthrown | Yes |
| https://magic.wizards.com/en/products/aetherdrift | Aetherdrift product page | WotC | n/a | only "Legendary Creatures!" for Commander | Yes (thin) |
| https://www.youtube.com/watch?v=lc49Agb9u9o | Why Does Aetherdrift Only Have Two Commander Precon Decks? | Gavin Verhey (Good Morning Magic) | 2025-01-24 (per mtg.wiki) | reason for two decks | **No**: page loaded without description or transcript |
| https://magic.wizards.com/en/news/announcements/edge-of-eternities-commander-decklists | EOE Commander Decklists | Jubilee Finnegan | 2025-07-10 (mtg.wiki: 2025-06-20) | both decks, commanders, lists; "Reform the lands of Sothera" | Yes |
| https://magic.wizards.com/en/news/making-magic/giving-the-players-an-edge-part-2 | Giving the Players an Edge, Part 2 | Mark Rosewater | 2025-07-14 | **EOC team: Cameron Williams (lead) and Eric Levine, who built which deck** | Yes |
| https://magic.wizards.com/en/news/feature/collecting-edge-of-eternities | Collecting EOE | Mike Turian & Jubilee Finnegan | 2025-07-08 | deck contents | Yes |
| https://magic.wizards.com/en/news/magic-story/planeswalkers-guide-to-edge-of-eternities | Planeswalker's Guide to EOE | Miguel Lopez, Jay Annelli, Laurel Pratt, Amanda LaFranco | 2025-06-20 | Sothera, Weft travel, factions (Pinnacle, Illvoi/Uthros, Monoists, Summists, Kav, Eumidians, mechans, Astelli) | Yes |
| https://magic.wizards.com/en/news/magic-story/the-legends-of-edge-of-eternities | The Legends of EOE | same four authors | 2025-07-22 (mtg.wiki: 2025-07-10) | Inspirit, Kilo, Hearthhull, Szarel, under a "Legends of EOE Commander" heading | Yes |
| https://magic.wizards.com/en/products/edge-of-eternities | EOE product page | WotC | n/a | 12 new cards per deck, incl. 2 new rare dual lands | Yes (thin) |
| https://bsky.app/profile/gavinverhey.bsky.social/post/3ltkj3nju422o | Verhey on finishing land cycles (EOC enemy duals) | Gavin Verhey | 2025-07-09 (per mtg.wiki) | why EOC prints enemy bicycle/battle lands | **No**: page shell only |
| https://open.spotify.com/episode/3feVg1dGdmcKmDzy9FrwLl | Faerie Conclave ep. 121: Interview with Megan Smith (TDC lead) | podcast | 2025-04-07 | TDC design | **Not used**: audio, no transcript |
| https://mtg.wiki/page/Tarkir:_Dragonstorm/Commander, /Aetherdrift/Commander, /Edge_of_Eternities/Commander | mtg.wiki product pages | community | n/a | design credits, new-art collector-number ranges, deck taglines, cycles, tokens | Yes (via API; direct page 403) `[COMMUNITY]` |
| https://mtg.wiki/page/Kilo, /Inspirit, /Hearthhull, /Szarel, /Eumidian | mtg.wiki lore pages | community | n/a | summaries of the Legends/PG articles (checked against the originals above) | Yes `[COMMUNITY]` |
| https://edhrec.com/articles/living-energy-precon-review-aetherdrift | Living Energy Precon Review | Andy Zupke (EDHREC) | 2025-01-29 | community read of theme coherence | Yes `[COMMUNITY]` |
| https://blog.cardkingdom.com/tarkir-dragonstorm-temur-roar-precon-upgrade-review/ | Temur Roar review | Jacob Lackner (Card Kingdom) | 2025-04-01 | community read: dragon deck first, big-creature payoffs | Yes `[COMMUNITY]` |
| https://draftsim.com/mtg-energy-commander-failed-experiment/ | Energy Commander "failed experiment" | Draftsim | 2025-09 | aggregates Rosewater energy comments | Yes `[COMMUNITY]` |

Not found: no designer-written deck article for any of the three products (no "Commander deck design" feature like
the ones some Universes Beyond products get). The only first-party design accounts are the Making Magic team-bio
sections and Rosewater's Blogatog answers. `[VERIFIED by absence in searches; UNRESOLVED whether one exists]`

## 2. Inventory check

| Product | Official decks (Wizards decklist pages) | `--list` deck ids | Notes |
|---|---|---|---|
| TDC | Abzan Armor, Jeskai Striker, Mardu Surge, Sultai Arisen, Temur Roar | AbzanArmor_TDC, JeskaiStriker_TDC, MarduSurge_TDC, SultaiArisen_TDC, TemurRoar_TDC | Match. `--list` names only one commander per deck (Felothar, Shiko and Narset, Zurgo, Teval, Eshki). The decklist page lists both legends without ranking them. mtg.wiki cites the MagicCon Chicago preview panel: either legend can lead and the decks work with both. Collecting TDM says "face commander and featured commander". `[VERIFIED: TDC_LIST; COMMUNITY: mtg.wiki]` |
| DRC | Living Energy (Saheeli / Pia Nalaar), Eternal Might (Temmet / Hashaton) | LivingEnergy_DRC, EternalMight_DRC | Match. |
| EOC | World Shaper (Hearthhull / Szarel), Counter Intelligence (Inspirit / Kilo) | WorldShaper_EOC, CounterIntelligence_EOC | Match. |

Counting differences to know about:
- **New-card counts.** Officially each TDC deck has 10 new cards [VERIFIED: Collecting TDM]. The script flags 14 for
  Temur Roar and 12 for Sultai Arisen because it also counts **main-set TDM cards that premiered in the same release
  window and are printed with the TDM code in the deck**: Breaching Dragonstorm, Encroaching Dragonstorm, Stormshriek
  Feral, Whirlwing Stormbrood (Temur); Essence Anchor, Kishla Skimmer (Sultai) [COMMUNITY: mtg.wiki lists them as
  main-set printings]. The audit keeps the script's `new_in_product: true` and records the TDM printing.
- **TDC staples.** TDC has *one* new-art Arcane Signet (#105, Jeskai flavor), Sol Ring (#106, Mardu flavor) and Command
  Tower (#107, Abzan flavor) shared by all five decks. DRC prints **separate** plane-specific versions per deck
  (Living Energy #52/#57/#60, Eternal Might #51/#56/#59). EOC shares one set across both decks (#53/#57/#59) with
  setting-wide Edge flavor. [VERIFIED: product printings via script]
- New-art reprint ranges: TDC #91-107, DRC #37-61, EOC #45-62 [COMMUNITY: mtg.wiki; consistent with arts.db checks].

## 3. Case-study notes (what first-party sources actually say)

### 3a. TDC: Making Magic "A Dragonstorm Is Brewing" Parts 1-2 (Rosewater)
- **Team.** Megan Smith led Commander design; TDM was her first time leading a Commander product. The team was
  Adam Prosak, Melissa DeTora, Victoria Spurling, Liam Etelson (intern) and Alexander Smith (WPN, "final paces").
  Eli Rice (Casual Play Design) worked to make the main set's multicolor cards appealing to Commander players.
  [VERIFIED: MM2]
- **Clan fidelity was a stated goal.** Prosak, the main-set design lead, briefly joined the Commander team, and his
  knowledge of the plane and clans "helped shape the themes of the decks" so they feel like the people and places they
  represent (paraphrase). [VERIFIED: MM2] This is the only first-party sentence on how TDC deck themes were chosen.
- **Main-set context the decks inherit.** Dragonstorm enchantments reduce Dragon costs and return to hand when a Dragon
  enters; Dragon typal needed so much space that it crowded out options such as morph's return; the team built new
  three-color Spirit Dragons instead of monocolor dragonlords. [VERIFIED: MM1]
- **How the Temur mechanic was found (main set).** Erupt (graveyard cast on a land drop) did not feel especially Temur.
  Rekindle keyed off casting a 5+ mana-value creature. "Fierce" checked a creature on the battlefield against a power
  threshold and let you tap a creature to reduce cost by its power. Set Design renamed it **harmonize**.
  [VERIFIED: MM2] So the Temur fantasy of big creatures enabling magic survived three mechanical rewrites. Eshki's
  power-4/6 thresholds sit in the same "power matters" space. [INFERRED]
- **Not covered:** which deck was conceived first, rejected Commander themes, reprint selection, playtest changes.
  [UNRESOLVED]

### 3b. DRC: Rosewater Blogatog answers
- A player asked why neither DRC deck was about vehicles or speed. Rosewater: the decks were built around **Avishkar
  and Amonkhet**, highlighting appealing parts of those worlds the main set had no room for (paraphrase). [VERIFIED: MARO 2025-01-22]
  This is a direct statement that **plane identity came before the set's headline mechanic**. The race is the set's
  hook; the Commander decks deliberately look past it.
- Three energy precons in about a year (Fallout, MH3, Aetherdrift): asked if they succeeded, Rosewater answered
  "Not as much as we hoped." [VERIFIED: MARO 2025-09-08]
- Draftsim paraphrases a Rosewater claim that energy went into the Commander deck because it didn't fit the main set
  and fans would expect it on a return to Kaladesh. I could not find that post. [COMMUNITY, unverified]
- Credits: Ethan Fleischer (lead), Adam Prosak, Megan Smith. [COMMUNITY: mtg.wiki] Two decks rather than more
  responded to complaints about Commander product volume. [COMMUNITY: mtg.wiki citing the Verhey video I could not load]

### 3c. EOC: Making Magic "Giving the Players an Edge" Part 2
- Cameron Williams led EOC design. He built the first draft of the **charge counter deck** and later polished the
  **land sacrifice deck**. He likes new cards that reimagine existing mechanics for space opera. Eric Levine (rules
  manager, formerly a Commander writer) started World Shaper, finished Counter Intelligence, helped design new cards,
  and used deep knowledge of Commander-playable cards to iterate the lists. [VERIFIED: MM-EOE2]
- The team describes its own decks by **mechanic** ("charge counter deck", "land sacrifice deck"), not by character or
  faction. [VERIFIED wording; INFERRED that mechanic labels were the working vocabulary]
- The Legends article presents Inspirit, Kilo, Hearthhull and Szarel under a "Legends of EOE Commander" heading
  with full lore bios. The precon commanders were treated as story legends, not just mechanical faces. [VERIFIED: LEG-EOE]
- New dual lands (enemy bicycle and battle lands) finish older land cycles. Verhey explained this on Bluesky and
  YouTube [COMMUNITY: mtg.wiki; sources not loaded]. That goal has nothing to do with deck flavor, though the
  lands got setting flavor text (Kavaron, Evendo, Antioxa the Drix). [VERIFIED: printings]

## 4. Answers to the research questions

**Q1. What comes first?**
- DRC: the **sub-setting** (plane) came first, ahead of the set's main mechanics. [VERIFIED: MARO 2025-01-22]
- TDC: the **faction** came first. One deck per clan, both commanders are clan figures, and plane/clan knowledge
  shaped the deck themes. [VERIFIED: TDC_LIST, MM2]
- EOC: the designers' own vocabulary is **mechanical** ("charge counter deck", "land sacrifice deck"). The legends were
  then given full story bios. [VERIFIED: MM-EOE2, LEG-EOE] The order (mechanic or Kilo/Hearthhull first) is [UNRESOLVED].
- Colour identity follows the faction in TDC (clans are wedges). In DRC, Rosewater's answer suggests the plane drove
  the theme, but which came first between plane and Temur colours is [UNRESOLVED]. EDHREC's reviewer guesses Temur
  rather than Jeskai to avoid overlapping the Fallout energy deck [COMMUNITY].

**Q2. Broad universe → specific deck.** All three products divide the setting before they pick a mechanic. TDC splits
by clan, DRC by visited plane (Avishkar / Amonkhet, not the race), EOC by faction-and-world (mechan pilgrims aboard
the *Inspirit* vs. Eumidians terraforming Evendo). [VERIFIED products + lore pages; INFERRED as a method]

**Q3. Which characters/moments get cards?** Each TDC deck pairs the clan's **khan** with its **Spirit Dragon**, a
two-cycle template (mtg.wiki's cycle table; Legends of TDM bios). [VERIFIED] DRC pairs a plane-native legend (Saheeli
/ Temmet) with a second legend (Pia, the race-team engineer / Hashaton). EOC pairs a **ship** with a **person tied to
that ship**: Kilo emerged from the *Inspirit*'s navigational mind, and Szarel runs terrasymbiosis on the world the
Hearthhull guards. [VERIFIED: LEG-EOE] Picking pairs with a story relationship is a strong pattern. [INFERRED]

**Q4. Which story elements become mechanics?**
- TDC commanders and new cards carry the main set's clan mechanics: flurry on Shiko and Narset and Aligned Heart;
  mobilize on Zurgo and Infantry Shield; harmonize on Zenith Festival. Sultai's "cards leave your graveyard" triggers
  sit in the same space as the main set's renew. [VERIFIED card text; INFERRED intent]
- DRC: Kaladesh **energy is aether**, so a returning resource mechanic is the plane's fiction. [INFERRED; Avishkar page
  says aether drives both ecology and invention]
- EOC: **station** (tap creatures to charge a ship) becomes crew-powering-a-ship. Kilo proliferates when tapped, so
  the navigator literally powers the ship. Hearthhull sacrificing lands becomes terraforming. [INFERRED]

**Q5. Alternatives considered and rejected.** Only main-set history is documented (Temur: erupt/rekindle/fierce;
Dragon typal crowding out morph). [VERIFIED: MM1, MM2] For DRC, a vehicles/speed deck was not made in favour of
plane themes. [VERIFIED: MARO] No Commander-specific rejected ideas are on record. [UNRESOLVED]

**Q6. Reprint selection.**
- Returning planes lean on **home-plane reprints**: about 28 Kaladesh-associated reprints in Living Energy (22
  Kaladesh-block cards plus Pia and Kiran Nalaar, Whirler Rogue, Thopter Spy Network, Sai, Saheeli Sublime Artificer,
  One with the Machine). Eternal Might has a similar Amonkhet/War of the Spark Eternals core. [VERIFIED card origins]
- Temur Roar has only about 12 Tarkir-origin reprints (Atarka x2, Dragonlord's Servant, Harbinger of the Hunt,
  Thunderbreak Regent, Dragon Tempest, Temur Ascendancy, Frontier Siege, Frontier Bivouac, Haven of the Spirit Dragon,
  Reality Shift, Sarkhan). The rest are multiversal Dragons picked for the Dragon type line. [VERIFIED counts; INFERRED rationale]
- A **new setting** (EOC) has nothing to reprint from home, so reprint flavor comes almost entirely from **18
  re-illustrated reprints with new flavor text** naming Edge factions (Pinnacle, Illvoi, Astelli, Sunstar,
  Palatinate, Kav, Eumidians). [VERIFIED printings]

**Q7. When is a weaker card the better creative choice?** [INFERRED throughout]
- Deceptive Frostkite: a clone limited to power 4+ that becomes a Dragon. The restriction is the joke (a little dragon
  pretending to be big), and its art and flavor text match.
- Atarka, World Render and Dragonlord's Servant are not top-tier Commander cards but bring the Atarka/Temur past.
- Pia and Kiran Nalaar puts Pia's family story beside Pia, Chief Mechanic.

**Q8. Avoiding a generic tribal deck.**
- Temur Roar is the cautionary case. 29 of its 35 creatures are Dragons, and roughly 20 of those are multiversal
  dragons with no Tarkir tie. The clan comes through the commander's power-based (not Dragon-based) ability, Temur
  Ascendancy, harmonize, and the **art of the new spells** (mounted riders, a clan gathering, a spirit festival).
  [VERIFIED counts + art checked; INFERRED judgement]
- Living Energy avoids generic "artifacts/energy" through home-plane density and plane-specific new flavor on reprints.

**Q9. Constraints that kill or shape ideas.**
- New-card budgets: 10 per deck in TDC and DRC, 12 in EOC, including 2 lands. [VERIFIED]
- TDC shares one staple printing across five decks, so Temur Roar's Signet, Sol Ring and Tower carry Jeskai, Mardu and
  Abzan text. [VERIFIED]
- Product volume cut DRC to two decks. [COMMUNITY]
- Cycle-completion goals took EOC new-card slots (lands). [VERIFIED product page: 2 new rare duals per deck]
- In Temur Roar, the two deck-specific new-art reprints (Dragon Tempest, Temple of the Dragon Queen) have **no flavor
  text**, while sibling decks got clan quotes (Tree of Redemption, Life from the Loam, Vanquish the Horde, Skullclamp).
  [VERIFIED printings; INFERRED as a lost opportunity]

**Q10. Preserving the fantasy when a mechanic changes.** The only documented case is Temur's main-set mechanic, where
"big creatures fuel magic" survived erupt → rekindle → fierce → harmonize. [VERIFIED: MM2]

**Q11. What makes a deck feel purpose-built.**
- Named tokens: Nalaar Aetherjet for Pia; Karox Bladewing as a TDC token. [VERIFIED: mtg.wiki token lists]
- Cross-deck cycles: the Wills of the Clans.
- Deck-specific new art and flavor on staples (DRC).
- Flavor text that names set-story characters on reprints: Tailpipe, Rocketeer on Chain Reaction; Rashmi and Nissa
  on Sol Ring; Kotis on Life from the Loam; Felothar on Vanquish the Horde.
- Commanders with Legends-article bios (TDC, EOC).
- No flavor names are used in any of the nine decks; all `flavor_name` fields are null. [VERIFIED]

**Q12. Process differences within original settings.**
- **Returning plane with a deep catalogue** (Kaladesh, Amonkhet): fiction rides on old reprints, plus plane-specific
  re-illustrated staples.
- **Returning plane rebuilt by its story** (Tarkir after the dragonlords): old reprints carry the *old* timeline,
  which creates tensions such as dragonlord Atarka in the deck of Eshki, who turned Atarka's forces against her.
- **New setting** (Edge): fiction rides almost entirely on new cards and new-art reprints.
[INFERRED from the three products]

**Q13. What finished decklists can and cannot show.**
- Lists reveal: faction mapping, mechanic sharing with the main set, reprint origin density, which reprints were
  re-illustrated, and shared vs. per-deck staples.
- Lists cannot reveal: build order (mechanic vs. character first), rejected themes, why Temur became Dragons rather
  than animal companions, why DRC shied away from the race. That last one is answered only by a Blogatog post.
  [VERIFIED/INFERRED as stated]

## 5. Deck analysis

### 5.1 Temur Roar (TDC, GUR), Eshki, Temur's Roar / Ureni of the Unwritten. DEEP
- **Central fantasy:** the Temur clan rides out with the wild dragons its whisperers called down from the dragonstorms.
  [INFERRED, grounded in PG2: whisperers predict dragonstorms so the clan can reach and bring in new wild dragons, who
  then train beside warriors and guard Temur lands]
- **Player verbs:** ramp; cast big creatures (mostly Dragons); grow Eshki and draw on 4+ power, burn on 6+; cheat
  Dragons in with Ureni, Thundermane, Broodcaller and Selvala's Stampede; recast Dragonstorms; overrun with Become the
  Avalanche.
- **How gameplay expresses it:**
  - Eshki rewards *creature power*, the Temur "might" identity, and is shown leading clan warriors with no dragon in the
    art. [VERIFIED art checked; INFERRED reading]
  - Ureni and the Dragonstorm enchantments express calling dragons. Will of the Temur turns any permanent into a Dragon,
    which reads as the clan adopting dragons. [INFERRED]
- **Clan vs archetype:** half clan, half archetype. The **lore supports Dragons** as Temur (PG2), so a Dragon deck is
  not off-brand [VERIFIED lore]. But PG2's other Temur pillars (one animal companion per person, whisperers, elemental
  magic, stewardship) appear in the creature base only through Taurean Mauler and Beast tokens. They live mostly in
  **new-spell art**: mounted riders in Become the Avalanche, a mixed-species clan gathering in Will of the Temur,
  spectral animal spirits in Zenith Festival. [VERIFIED art checked; INFERRED]
- **Recognizable cards:** Eshki; Ureni; Become the Avalanche; Will of the Temur; Zenith Festival (the only harmonize
  card); Deceptive Frostkite; Temur Ascendancy; Frontier Bivouac; Dragon Tempest (re-illustrated as a dragonstorm);
  Encroaching/Breaching Dragonstorm.
- **Where flavor is thin:**
  - About 20 multiversal Dragons whose only link is the type line (Lathliss, Verix, Steel Hellkite, Territorial
    Hellkite, Scourge of the Throne and others).
  - Other-plane flavor text on Glorybringer (Hazoret), Storm's Wrath (Keranos), Blasphemous Act (Bloomburrow),
    Elemental Bond (Nissa/Zendikar).
  - The shared staples carry Jeskai/Mardu/Abzan text.
  - Two dragonlord-Atarka reprints and the Atarka-servant goblins conflict with Eshki's rebellion against Atarka
    (Legends of TDM).
  - Parapet Thrasher and Hammerhead Tyrant are generic.
- **Flavor integration: 3/5** `[INFERRED]`. The new cards and art are strongly Temur. The 99 reads as "Gruul-Izzet
  Dragon typal" more than "the Temur": 6 strong rows of 68 audited. Card Kingdom's reviewer also calls it a dragon
  deck first. [COMMUNITY]

### 5.2 Living Energy (DRC, GUR), Saheeli, Radiant Creator / Pia Nalaar, Chief Mechanic. DEEP
- **Central fantasy:** Avishkar's inventors and its living, aether-soaked wilds, fuelling creations with energy
  (aether). Saheeli copies her best works. [INFERRED; "Living Energy" = aether in nature + invention, per the Avishkar
  plane page]
- **Player verbs:** cast artifacts and Artificers for energy; bank energy from lands (Nissa, Architect), combat (Peema
  Trailblazer, Pia) and spells (Aetherflux Conduit); spend energy on 5/5 hasty copies, Aetherjets, Thopters, extra
  combats, free spells.
- **How gameplay expresses it:** energy is Kaladesh's mechanic for aether. 25 cards make or use energy, 26 nonland
  artifacts, 9 Artificers. The deck is dense with Kaladesh-block reprints, so mechanics and fiction were already
  aligned before any new card was designed. [VERIFIED counts; INFERRED reading]
- **How the set hook (the race) shows up:** barely, and on purpose (Rosewater: the decks lean into the planes, not
  vehicles or speed).
  - Pia Nalaar, Chief Mechanic is the Aether Rangers' Chief Engineer in PGA1 and makes named Nalaar Aetherjet Vehicles.
    [VERIFIED; art checked]
  - Peema Trailblazer carries exhaust, the main set's mechanic.
  - Two reprints got race flavor text: Chain Reaction (Tailpipe of the Goblin Rocketeers) and Chaos Warp
    (rival-team sabotage tech).
  - Lightning Runner's "Catch me if you can" reads as a racer line [INFERRED].
- **Recognizable cards:** Saheeli, Radiant Creator; Pia Nalaar, Chief Mechanic; Nissa, Worldsoul Speaker; Aetherflux
  Conduit; Aetherworks Marvel; Aether Hub; Pia and Kiran Nalaar; Saheeli, Sublime Artificer; Rampaging Aetherhood;
  Sol Ring (Rashmi's sun-light device for Nissa).
- **Where flavor is thin:**
  - Adaptive Omnitool, Territorial Aetherkite, Aetheric Amplifier have generic or no flavor.
  - Generic staples carry Innistrad, New Capenna or Tamiyo flavor (Conjurer's Closet, Bootleggers' Stash, Blasphemous
    Act, Talisman of Curiosity).
  - Saheeli herself is absent from the Aetherdrift story pages I loaded, so the commander is a plane icon rather than a
    set-story protagonist. [VERIFIED absence in PGA1, PGA2, Legends]
  - EDHREC's reviewer notes many cards don't advance energy and Pia's Vehicles feel underdeveloped. [COMMUNITY]
- **Flavor integration: 4/5** `[INFERRED]`. It's one of the most plane-dense decks in the window: 22 strong and 23
  moderate rows of 66. It loses a point because the set's story hook is limited to Pia plus two flavor texts.

### 5.3 Abzan Armor (TDC, WBG), Felothar the Steadfast / Betor, Ancestor's Voice. Light
- **Fantasy:** Abzan walls become weapons (tagline "Let Your Shield Be Your Sword"). Betor offers ancestor recursion.
  [COMMUNITY: mtg.wiki tagline and deck description "defenders that can turn toughness into power"; VERIFIED: card text]
- **Verbs:** play defenders, deal damage by toughness, attack with Walls, sacrifice high-toughness creatures to draw,
  recur family.
- **Expression:** Felothar's rules are a direct mechanical metaphor for PG1's defensive clan that outlasts its
  enemies. Reunion of the House ("we stand or fall as a family", Betor) and the re-illustrated Tree of Redemption (the
  first Kin-Tree recovered after Dromoka) tie to Kin-Trees.
- **Thin:** about 12 generic Walls from many planes. Jaws of Defeat's flavor jabs at the Jeskai.
- **Integration 4/5** `[INFERRED]`. The archetype *is* the clan's martial identity.

### 5.4 Jeskai Striker (TDC, URW), Shiko and Narset, Unified / Elsha, Threefold Master. Light
- **Fantasy:** monks of the Way chaining techniques ("Hit Hard And Hit Often"). [COMMUNITY tagline]
- **Verbs:** cast two spells a turn (flurry), copy spells, make prowess Monks.
- **Expression:**
  - Flurry is the main-set Jeskai mechanic. Elsha's bio is about mastering all three monasteries.
  - Voracious Bibliophile and the shared Signet both reference the lost Jeskai archives. [VERIFIED Legends/PG1; printings]
  - Narset's Reversal, Goblin Electromancer and Young Pyromancer got monastery flavor. Vanquish the Horde quotes
    Felothar, a cross-clan voice.
- **Thin:** the reprint core is a stock Izzet/Strixhaven spellslinger shell (Prismari Command, Magma Opus, Archmage
  Emeritus, Velomachus Lorehold).
- **Integration 3/5** `[INFERRED]`. Clan-true commanders, generic 99.

### 5.5 Mardu Surge (TDC, RWB), Zurgo Stormrender / Neriv, Crackling Vanguard. Light
- **Fantasy:** a mobile Mardu war-host that surges and sacrifices ("Strike While The Iron Is Hot"). [COMMUNITY tagline]
- **Verbs:** attack, make attacking tokens (mobilize, myriad), cash in tokens as they leave, drain.
- **Expression:**
  - Mobilize (the main-set Mardu mechanic) on Zurgo and Infantry Shield.
  - Redoubled Stormsinger and Ironwill Forger evoke PG2's stormsingers and blacksmiths.
  - Re-illustrated Skullclamp and Lightning Greaves carry Mardu blacksmith and lightning flavor.
  - Ainok Strike Leader's flavor names dalkovans (Mardu camp-cities).
- **Thin:**
  - A generic go-wide/aristocrats reprint shell (Adeline, Hero of Bladehold, Siege-Gang, Divine Visitation,
    Lingering Souls).
  - The re-illustrated Shadow Summoning in a TDC slot is set on Innistrad. [COMMUNITY: mtg.wiki; VERIFIED flavor text]
- **Integration 3/5** `[INFERRED]`.

### 5.6 Sultai Arisen (TDC, BGU), Teval, the Balanced Scale / Kotis, Sibsig Champion. Light
- **Fantasy:** Sultai necro-farmers. The honored dead rise as sibsig to keep working the harvest ("Grow Back From
  Beyond"). [COMMUNITY tagline; VERIFIED PG2 sibsig]
- **Verbs:** mill, replay lands from the graveyard, make 2/2 Zombie *Druid* tokens when cards leave the graveyard, cast
  creatures from the graveyard.
- **Expression:**
  - The Zombie **Druid** token type fuses necromancy with farming. Floral Evoker and Steward of the Harvest carry
    lifepool/replenishment flavor.
  - Re-illustrated Life from the Loam quotes Kotis wishing to be "a farmer again". Gravecrawler carries the sibsig
    rite chant. [VERIFIED printings + Legends bio of Kotis as a farmer]
  - The deck reframes Sultai from Khans-era decadence to TDM's cycle-of-life clan.
- **Thin:** generic graveyard staples (Living Death, Meren, Jarad, Phyrexian Reclamation).
- **Integration 4/5** `[INFERRED]`.

### 5.7 Eternal Might (DRC, WUB), Temmet, Naktamun's Will / Hashaton, Scarab's Fist. Light
- **Fantasy:** Naktamun's living and dead together, plus the Chitin Court lurking. [INFERRED from PGA2 + flavor text]
- **Verbs:** attack and loot (Temmet), discard and cycle creatures, eternalize/embalm into Zombie tokens, pump Zombies.
- **Expression:**
  - The Amonkhet-block reprint core: embalm/eternalize cards, Deserts, The Scarab God, God-Pharaoh's Gift.
  - The re-illustrated staples are all Amonkhet-specific: Command Tower quotes Temmet as a vizier of Naktamun; Sol
    Ring quotes Varina of the Broken Lands; Cryptbreaker names the Chitin Court. The eternalized tokens are printed.
- **Race hook:** none found. Zahur and Basri's Champions of Amonkhet team never appears. [VERIFIED by reading the
  printed flavor list; INFERRED significance]
- **Integration 4/5** `[INFERRED]`.

### 5.8 Counter Intelligence (EOC, URW), Inspirit, Flagship Vessel / Kilo, Apogee Mind. Light
- **Fantasy:** a lost eternity ship and the AI navigator who woke inside it, gathering mechan pilgrims.
  [VERIFIED: LEG-EOE]
- **Verbs:** station the Spacecraft, put charge and +1/+1 counters on artifacts, proliferate, animate artifacts
  (Depthshaker Titan), draw.
- **Expression:**
  - Kilo proliferates whenever it becomes tapped, and stationing taps creatures. So the navigator crewing its own ship
    is literal gameplay [INFERRED].
  - "Artifacts become creatures" echoes mechans awakening to consciousness [INFERRED].
  - The new-art reprints spread setting-wide faction flavor (Pinnacle ad, Illvoi cloudsculpting, Astelli, Sunstar
    mantra, Kavaron).
- **Thin:**
  - The deck name is a pun on its mechanic. Many reprints are generic Mirrodin/Kaldheim artifact staples.
  - The faction flavor on reprints is setting-wide, not specific to the *Inspirit*.
  - Tezzeret's Gambit and Thirst for Knowledge got new Edge flavor featuring Tezzeret, which fits the EOE story
    rather than this ship.
- **Integration 3/5** `[INFERRED]`.

### 5.9 World Shaper (EOC, BRG), Hearthhull, the Worldseed / Szarel, Genesis Shepherd. Light
- **Fantasy:** Eumidian terrasymbiosis. Reshape Evendo by spending and regrowing its land, guarded by a living
  seedship ("Reform the lands of Sothera"). [VERIFIED: EOC decklist page, LEG-EOE, PG-EOE]
- **Verbs:** sacrifice lands, replay them from the graveyard, ramp extra land drops, drain per land sacrificed, make
  Insect and Beast tokens.
- **Expression:**
  - Land sacrifice is a direct metaphor for terraforming.
  - Eumidian Hatchery ("only future generations will see it finished") mirrors Szarel's bio (he knows he won't live to
    see the project done). [VERIFIED both]
  - Re-illustrated Farseek and Mountain Valley got Eumidian/Evendo text. Horizon Explorer uses the main set's Lander
    token. Planetary Annihilation is the anti-terraform.
- **Thin:** a reprint shell of multiversal land-sac legends (Gitrog, Korvold, Titania, Omnath, Uurg).
- **Integration 4/5** `[INFERRED]`.

## 6. Patterns: deep integration vs decoration

1. **The faction pillar the mechanic picks decides how the deck reads.** [INFERRED]
   - Abzan (defence), Sultai (harvest-death cycle) and World Shaper (terraforming) map the faction's *defining
     activity* onto the rules, and score highest.
   - Temur Roar mapped one sanctioned Temur pillar (dragons, which PG2 supports) and left the others (animal
     companions, whisperers, elemental magic) to art. It reads as Dragon typal with a Temur skin.
   - Contrast Become the Avalanche, whose art (mounted riders) and verb (mass charge) agree.
2. **The set's story hook rarely reaches the Commander decks.** [VERIFIED for DRC via Rosewater; INFERRED elsewhere]
   - DRC chose planes over the race. The race survives only as Pia's Aetherjets, one exhaust card and two reprint
     flavor texts.
   - EOC chose sub-factions over the Monoist/Summist war that drives the main story.
   - TDC's hook (dragonstorms + reformed clans) does reach the decks, through Dragonstorm enchantments and Spirit
     Dragon commanders.
3. **Home-plane reprint density does much of the flavor work on returning planes.** About 28 Kaladesh-associated
   reprints in Living Energy against about 12 Tarkir-origin reprints in Temur Roar, which goes a long way to explain
   the gap in feel. A new world (EOC) has to buy flavor through re-illustrated reprints. [VERIFIED counts; INFERRED effect]
4. **Old reprints can carry the *old* timeline.**
   - Atarka and Dragonlord's Servant bring the dragonlord era into the deck of a khan who overthrew it.
   - Ikra Shidiqi's new TDC art carries dragonlord-tribute text in Abzan.
   - Decide whether a reprint is "history" or "present day" before choosing it. [INFERRED]
5. **Staple customization is a cheap, high-yield signal, and it was spent unevenly.**
   - DRC gave each deck its own plane-specific Signet, Sol Ring and Tower.
   - TDC shared one set across five decks, each naming a different clan.
   - Temur Roar's own new-art reprints carry no text. [VERIFIED printings]
6. **Pair commanders by story relationship.** Ship + navigator AI (Inspirit/Kilo), seedship + terraform officer
   (Hearthhull/Szarel), khan + clan spirit dragon (TDC), plus Pia across two cards with her late husband Kiran. The
   pairings give the deck an internal story without extra cards. [VERIFIED lore; INFERRED method]
7. **The best mechanical metaphors put the joke in the restriction.** Deceptive Frostkite (power-4+-only clone that
   becomes a Dragon, an illusion of a big dragon), Kilo (proliferate when tapped), Hearthhull (sacrifice a land, draw
   two, play another). [INFERRED]
