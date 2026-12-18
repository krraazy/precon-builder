# MSC: Marvel Super Heroes Commander (2026-06-26)

Group key `msc`. Decks: Avengers Assemble, Doom Prevails, The Fantastic Four, Wakanda Forever, plus a Collector's
Edition of each. Deep audit: **Doom Prevails** and **Wakanda Forever** (`msc_audit.json`, 157 rows). Light analysis:
Avengers Assemble and The Fantastic Four.

Evidence labels: `[VERIFIED: url]`, `[INFERRED]`, `[UNRESOLVED]`. Card text, printings, flavor names and flavor text
come from `python3 scripts/research_decklist.py <deck_id>` (MTGJSON product printing + Scryfall) unless marked
otherwise. Marvel lore comes from Wikipedia and the Marvel Fandom wiki, which are community sources and are labeled
that way. marvel.com character pages returned HTTP 403 and could not be used.

---

## 1. Sources

| URL | Title | Author / role | Date | Covers | Loaded? |
|---|---|---|---|---|---|
| https://magic.wizards.com/en/news/announcements/marvel-super-heroes-commander-decklists | MSH Commander Decklists | Jubilee Finnegan (Wizards) | 2026-06-11 | Deck names, colors, face and alternate commanders, one-line pitches, product contents, Collector's Edition treatment | Yes |
| https://magic.wizards.com/en/news/making-magic/a-marvel-of-magic-design | A Marvel of Magic Design | Mark Rosewater (head designer) | 2026-06-02 | Design team credits, including the Commander team (Holt lead, Litzsinger exploratory, Fleischer vision sprint, Megan Smith); top-down intent; main-set mechanics and cuts (Signal, early power-up) | Yes |
| https://magic.wizards.com/en/news/making-magic/marvel-super-heroes-vision-design-handoff-part-1 | Vision Design Handoff, Part 1 | Mark Rosewater | 2026-06-08 | Creative brief (Earth-based heroes), four-tier character system, Hero/Villain/Mutant creature types, connive as the Villain-only mechanic | Yes |
| https://magic.wizards.com/en/news/making-magic/marvel-super-heroes-vision-design-handoff-part-2 | Vision Design Handoff, Part 2 | Mark Rosewater | 2026-06-15 | Signal rejected as "too hard to properly balance"; team-up renamed teamwork; one core design goal per character slot | Yes |
| https://magic.wizards.com/en/news/feature/conniving-and-designing-for-marvel-super-heroes | Conniving and Designing for MSH | Jeremy Geist (senior game designer, vision design #2) | 2026-06-04 | Why connive went to Villains (scheming villains who out-think heroes); connive retrofitted into Marvel's Spider-Man to enable mayhem | Yes |
| https://magic.wizards.com/en/news/feature/marvel-super-heroes-release-notes | MSH Release Notes | Eric Levine (compiler) | 2026-06-12 | Vibranium predefined token "created by cards in this release's Commander decks"; Plan subtype; main-set Doctor Doom makes Doombots; Commander card notes (villainous choice, Killmonger erratum, Kimoyo Beads, Frogs) | Yes; long page read in parts, ~70k characters not read |
| https://magic.wizards.com/en/news/card-preview/the-tokens-of-marvel-super-heroes | The Tokens of MSH | Jubilee Finnegan | 2026-06-12 | Commander deck tokens; Vibranium token caption only; no Doombot | Yes |
| https://magic.wizards.com/en/news/feature/collecting-marvel-super-heroes | Collecting MSH | Wizards | 2026 | Collector's Edition surge foil, full-art basics | Through search summary only |
| https://butwhytho.net/2026/06/marvel-commander-deck-magic-the-gathering/ | Interview with Daniel Holt | Jason Fanelli, interviewing Daniel Holt (Commander lead) | 2026-06-23 | Villain deck "catch-all" risk solved by a counter-villain cycle; Wakanda and FF counter villains; Invisible Woman; Willie Lumpkin challenge; 60% setting-feel target | Yes |
| https://monstervine.com/2026/06/magic-the-gathering-marvel-interview/ | Marvel interview | Luis Gutierrez, interviewing Humpherys, Klomparens, Holt | 2026-06-16 | Heroes and villains were the first two decks; Wakanda picked for its land-based power; Earth-only scope; Marvel approves art early | Yes (the feedbagel.com mirror was only a teaser) |
| https://en.wikipedia.org/wiki/Doctor_Doom | Doctor Doom | Wikipedia (community) | n/a | Latveria, Doombots, time machine (FF #5), taking the Silver Surfer's powers (FF #57-60), mother in Mephisto's Hell, Doomwar invasion of Wakanda | Yes (partial) |
| https://en.wikipedia.org/wiki/Wakanda | Wakanda | Wikipedia (community) | n/a | Mena Ngai meteorite, Bast, heart-shaped herb, Birnin Zana, Jabari, Dora Milaje, Hatut Zeraze | Yes (partial) |
| https://en.wikipedia.org/wiki/Klaw_(character) | Klaw | Wikipedia (community) | n/a | Killed T'Chaka, vibranium theft, Frightful Four member | Yes |
| https://en.wikipedia.org/wiki/Erik_Killmonger | Erik Killmonger | Wikipedia (community) | n/a | Ritual combat for the throne, heart-shaped herb | Yes |
| https://marvel.fandom.com/wiki/King_Solomon%27s_Frogs | King Solomon's Frogs | Marvel Fandom (community) | n/a | Kirby 1977 time/space-travel frogs | Search snippets only |
| https://edhrec.com/articles/wakanda-forever-marvel-super-heroes-precon-guide/ | Wakanda Forever precon guide | Kurohitsuki (EDHREC, community) | 2026 | Play pattern; weak cards (Whispersilk Cloak, M'Baku, Divine Visitation) | Yes |
| https://edhrec.com/precon/doom-prevails | Doom Prevails precon page | EDHREC (community data) | 2026 | Most-cut cards (Damocles Base 77%, Superior Foes 76%, Batroc 76%) | Through search summary only |
| https://www.marvel.com/characters/... | Doom and Black Panther character pages | Marvel | n/a | n/a | **No, HTTP 403** |
| Scryfall API (api.scryfall.com) | Printing data | Scryfall | n/a | First printings of reprints; new-art check; Collector's Edition treatments | Yes |

---

## 2. Inventory check

| Official deck (decklist page) | Colors | Face / alternate commander | `--list` ids |
|---|---|---|---|
| Avengers Assemble | RWU | Captain America, Team Leader / Director Nick Fury | `AvengersAssemble_MSC`, `AvengersAssembleCollectorSEdition_MSC` |
| Wakanda Forever | GW | T'Challa, the Black Panther / Shuri, the Black Panther | `WakandaForever_MSC`, `WakandaForeverCollectorSEdition_MSC` |
| The Fantastic Four | RGWU | Invisible Woman, Mister Fantastic, Human Torch, The Thing (all face commanders) | `TheFantasticFour_MSC`, `TheFantasticFourCollectorSEdition_MSC` |
| Doom Prevails | UBR | Doctor Doom, King of Latveria / Loki, the Deceiver | `DoomPrevails_MSC`, `DoomPrevailsCollectorSEdition_MSC` |

All from `[VERIFIED: https://magic.wizards.com/en/news/announcements/marvel-super-heroes-commander-decklists]`.

- **No omissions or extra products.** The deck names match. `--list` shows only Invisible Woman as the FF commander,
  but the official page names four face commanders.
- **Collector's Editions have identical decklists.** I compared card name and quantity for all four pairs and found
  no difference. The CE swaps every card to surge foil `[VERIFIED: decklist page]` and gives each card a new collector
  number. The face commander keeps the same art (Doom MSC #6 and #880 share an illustration id, and #880 is surge foil).
  CE basics are full-art with different art (Swamp MSH #291 by Eugene Maslovski becomes MSH #438 by Sylvia Liu, full
  art) `[VERIFIED: Scryfall API]`. Tokens are surge foil on one side. The treatment changes collectibility only, not
  flavor, so the decks are analysed once.
- **New-card counts differ from the script's NEW flag.** Official: 29 new-to-Magic cards in the 99 plus the new face
  commander (26 plus 4 for FF). The script flags Doom 35, Wakanda 30, FF 32 and Avengers 37 as new because it also
  counts main-set (MSH-numbered) legends included in the precons. Examples: Baron Strucker #88, Kang, Temporal Tyrant
  #217, Madame Hydra #221, Moonstone #107 and Villainous Hideout #276 in Doom. Counting only MSC-numbered new cards
  gives Doom 30, Wakanda 30 and FF 30, which match. Avengers comes to 32 against the official 30. The two extra are
  likely Rescue, Pepper Potts (#755) and Thor, Asgard's Avenger (#756), whose numbers sit outside the deck range
  `[UNRESOLVED]`.
- **Marvel-on-Marvel reprints.** Doom Prevails reprints four cards from *Marvel's Spider-Man* (SPM, 2025): Chameleon,
  Prowler, Superior Foes of Spider-Man and Tombstone `[VERIFIED: Scryfall first-printing lookup]`.

---

## 3. Case-study notes (designer accounts)

### Commander team and process (Rosewater, "A Marvel of Magic Design")
- Daniel Holt led the four Commander decks. His bio says top-down design is his favorite part of making cards
  `[VERIFIED: https://magic.wizards.com/en/news/making-magic/a-marvel-of-magic-design]`.
- Lukas Litzsinger led exploratory Commander design and tested several directions. His **color choices and face
  commanders "stuck"** `[VERIFIED: same]`. So the colors and leading characters were fixed first and survived.
- Ethan Fleischer then ran a **short vision sprint to solidify themes before the first art-concept wave**
  `[VERIFIED: same]`. Themes had to be settled early because licensed art takes long to commission and approve.
  MonsterVine adds that art is made early so Marvel can approve it
  `[VERIFIED: https://monstervine.com/2026/06/magic-the-gathering-marvel-interview/]`.
- Megan Smith worked on rates and play patterns and is credited as "likely behind" some of the decks' powerful cards
  `[VERIFIED: MMD]`.
- In set design (main set, not the precons), Tori Spurling suggested the FF members play together like the Fifth Dawn
  Stations `[VERIFIED: MMD]`. The precon's four FF face commanders share a "noncreature spell this turn" trigger and a
  {R}{G}{W}{U} activation. That reads as the same "they work as a unit" idea carried into Commander `[INFERRED]`.

### How the four decks were chosen (Holt interviews)
- Heroes and villains were the "pretty straightforward" first two decks, and the heroes deck became the Avengers
  `[VERIFIED: MonsterVine]`.
- The Fantastic Four was Holt's personal pick. Invisible Woman is his favorite hero, so she became the front card, a
  choice he called "kind of a biased decision" `[VERIFIED: MonsterVine; https://butwhytho.net/2026/06/marvel-commander-deck-magic-the-gathering/]`.
- Wakanda was chosen as "their own empire" `[VERIFIED: ButWhyTho]`, for its land-based power, and because it could
  absorb cards that don't fit the other decks `[VERIFIED: MonsterVine]`.
- Scope: there were more teams than slots. The set is "strictly on Earth" with exceptions, and Galactus and Silver
  Surfer appear only through their FF ties `[VERIFIED: MonsterVine]`. The brief was Earth-based heroes
  `[VERIFIED: VDH Part 1]`.
- Marvel gave Holt essentially free rein inside the set's parameters. He compared this with Final Fantasy, where every
  card in a deck had to come from one game `[VERIFIED: ButWhyTho]`.
- Holt's flavor target: for Magic-IP decks he aims for about 60% of cards to feel like the setting. For Marvel he
  treats the decks like Universes Beyond and packs in as much reference as possible `[VERIFIED: ButWhyTho]`.

### The villain deck problem (Doom Prevails)
- Holt called the villain deck the hardest because it risked being a "catch-all": all the villains show up there and
  in no other deck `[VERIFIED: MonsterVine; ButWhyTho]`.
- His fix was a **cycle of villains, each a foil to one hero deck, that counter that deck's strategy**. One is a
  Wakanda villain that hurts artifacts. Another is an FF villain that punishes noncreature spells
  `[VERIFIED: ButWhyTho]`.
- From the decklist, these are **Killmonger, Ruthless Usurper** (gets +1/+0 per artifact the defending player
  controls, then makes them sacrifice an artifact) and **The Frightful Four** (opponents lose life equal to the mana
  value of their first noncreature spell each turn) `[INFERRED: they are the only cards that fit Holt's
  descriptions]`. The Avengers foil is not named in any source `[UNRESOLVED]`. Candidates: Age of Ultron (chapter I
  destroys nonartifact creatures, and Ultron is the Avengers' signature foe), Kang Dynasty (goads and taps attackers)
  and Batroc the Leaper (a Captain America villain that spreads damage).

### Willie Lumpkin (FF deck)
- VP of design Aaron Forsythe challenged Holt to fit a very obscure, powerless character into the FF deck. Holt said
  "I think he was half-joking, but I got it in there." The character was Willie Lumpkin, Postman
  `[VERIFIED: ButWhyTho]`.

### Mechanic ownership at set level (applies to the precons)
- Connive is the **Villain-only** mechanic `[VERIFIED: VDH Part 1;
  https://magic.wizards.com/en/news/feature/conniving-and-designing-for-marvel-super-heroes]`. Geist says the set's
  best villains are scheming characters who out-think the heroes, and names Doom as his favorite. Kang, M.O.D.O.K., the
  Leader and Zemo each have a card that connives `[VERIFIED: Geist]`.
- Connive was retrofitted into *Marvel's Spider-Man* to link the Marvel sets and enable mayhem `[VERIFIED: Geist]`.
  That makes the SPM reprints (Prowler and others) natural fits for Doom Prevails `[INFERRED]`.
- The **Plan** enchantment subtype was added so players feel like a Super Villain `[VERIFIED: MMD]`. The precon uses
  it once, on Glorious Purpose.
- **Signal**, the Hero mechanic, was cut as too hard to balance, and team-up became teamwork `[VERIFIED: VDH Part 2]`.
  So the Hero side has no exclusive keyword. The Avengers deck's glue is the Hero type plus +1/+1 counters and
  "modified creatures" `[INFERRED from the decklist]`.
- **Vibranium** is a predefined token created only by the Commander decks' cards
  `[VERIFIED: https://magic.wizards.com/en/news/feature/marvel-super-heroes-release-notes]`.
- The main-set **Doctor Doom** (MSH, {4}{B}{B}) makes two Doombot Robot Villain tokens and has indestructible while
  you control an artifact creature or a Plan `[VERIFIED: release notes]`. The precon commander, Doctor Doom, King of
  Latveria, is a different design: a Villain lord built on connive. Doombots appear nowhere in Doom Prevails. Its
  robots come from Ultron (Ultron, Unlimited; Age of Ultron) `[VERIFIED: decklist]`. Why Doombots were left out is
  `[UNRESOLVED]`. A plausible reason is avoiding overlap with the main-set Doom card `[INFERRED]`.

---

## 4. Answers to the research questions

**Q1. What comes first?** The product brief and the team or faction come first, then the face commander and colors.
The brief was Earth-based Marvel `[VERIFIED: VDH1; MonsterVine]`. The heroes-and-villains split came first, then FF and
Wakanda `[VERIFIED: MonsterVine]`. Colors and face commanders were fixed in exploratory design and kept
`[VERIFIED: MMD]`. Themes were locked before art concepting `[VERIFIED: MMD]`. Mechanics came after the faction: a
Villain deck gets the Villain-only mechanic, connive, and a nation deck gets a nation resource, Vibranium.

**Q2. From universe to deck concept.** Each deck is a Marvel social unit: a team (Avengers), a family (FF), a nation
(Wakanda) or a rogues' gallery (villains). Units were picked by how well they hold together and how many teams fit the
Earth-only brief `[VERIFIED: MonsterVine]`. The villain deck is defined *relationally*, as the antagonist of the other
three `[VERIFIED: ButWhyTho]`. Its flavor text addresses the other decks directly, for example Namor's taunt on Drowned
Catacomb that "Wakanda is not forever" `[VERIFIED: card data]`.

**Q3. Choosing characters, objects and jokes.**
- Main set: a four-tier character system set how often each character appears `[VERIFIED: VDH1]`.
- Precons: designer passion (Invisible Woman) and a dare (Willie Lumpkin) both picked cards `[VERIFIED: ButWhyTho]`.
- From the finished Wakanda deck `[INFERRED]`, the deck covers the whole royal court:
  - family: T'Chaka, Ramonda, Shuri
  - guard: Okoye, Dora Milaje, Midnight Angels
  - rivals: M'Baku, plus Killmonger and Klaw on the villain side
  - outsiders: Everett Ross, Storm
  - gods and ancestors: Bast, Ancestral Communion, Helm of the Host
  - signature objects: Kimoyo Beads, the heart-shaped herb, the Spear of Bashenga, Panther Habit, the Great Mound,
    King Solomon's Frogs
- Jokes are kept: Everett Ross's flavor text about a bigger car and spare pants, the Thor-as-frog line on Chaos Warp,
  Skullclamp's M.O.D.O.K. head-games pun, the Superior Foes not being sinister or six.

**Q4. Which of those become mechanics?**
- In MSC, a character's **defining power or role** becomes the rules text whenever an existing mechanic can carry it
  `[INFERRED from the finished cards]`:
  - Puppet Master: goad
  - Doom's Time Platform and Kang Prime: time travel as suspend
  - Chameleon: clone
  - Typhoid Mary: random modes for her split personalities
  - Loki's Scepter: steals a creature and makes it a Villain
  - Dora Milaje: sacrifice to protect legendary (royal) permanents
  - Heart-Shaped Herb: sacrifice, return stronger, become monarch
  - Fight for the Throne: fight, then monarch
  - Panther Habit: damage becomes +1/+1 counters
  - King Solomon's Frogs: exile, with the owner drawing
- **Relationships** become targeting or ownership rules:
  - Archnemesis is an Aura on an opponent that moves to whoever attacks you.
  - M'Baku makes an opponent the monarch so your creatures are rewarded for attacking them.
  - Okoye gains double strike against whoever holds the crown.
  - Everett Ross buffs commanders only.
- **Status** becomes a type line. Hero, Villain, Noble and God carry royalty and allegiance. Loki's Scepter shows
  this best: mind control rewrites the stolen creature's type line to Villain.

**Q5. Rejected alternatives.**
- Verified cuts are at set level: Signal was cut `[VERIFIED: VDH2]` and early kicker-style power-up was dropped
  `[VERIFIED: MMD]`.
- At deck level, Holt's verified rejection is the **generic catch-all villain deck**. The counter-villain cycle
  replaced it `[VERIFIED: ButWhyTho]`.
- Doombots, the most iconic Doom object, are absent from the Doom deck `[VERIFIED: decklist]`. Whether that was an
  explicit rejection is `[UNRESOLVED]`.
- No source describes Commander mechanics tried and dropped in testing `[UNRESOLVED]`.

**Q6. Reprint selection.**
- **Mechanic imports.** Original-Magic cards come in when their mechanic is the deck's engine `[INFERRED]`:
  - Connive and discard: Lethal Scheme, Currency Converter, Containment Construct.
  - Monarch: Palace Jailer, Throne of the High City.
  - Artifact density: Thran Dynamo, Gilded Lotus, Metalwork Colossus, Trading Post.
- **Earlier Marvel cards** (SPM villains) deepen Villain typal `[VERIFIED: Scryfall]`.
- **Iconic objects** go to reprints through flavor names. Wakanda has six:
  - Black Panther's Claws (Hammer of Nazahn)
  - Skybreaker, Sword of Bashenga (Sword of the Animist)
  - Vibranium Dynamo (Thran Dynamo)
  - Orbital Vibranium Bomb (Scourglass)
  - Panther Idol (Mind's Eye)
  - Wakandan War Panther (Fleecemane Lion)

  Doom has three: Awesome Android, Loki's Double and Lady Loki's Manifestation.
- **New art.** Every reprint sampled has new Marvel art not used on any other printing: Coveted Jewel, Solemn
  Simulacrum, Currency Converter, Skullclamp, Trading Post, Lethal Scheme `[VERIFIED: Scryfall illustration ids]`.
  The rest probably do too `[INFERRED]`.
- **Per-deck staples.** Sol Ring, Arcane Signet and Command Tower get **a separate printing per deck** with
  deck-specific flavor text. Examples: Doom's Sol Ring is a Doom domination device, Wakanda's Arcane Signet is
  T'Challa's royal ring, and Command Tower is Castle Loki in one deck and the Royal Palace of Wakanda in another
  `[VERIFIED: card data]`.

**Q7. When a weaker or odd card is the better creative choice.**
- Willie Lumpkin, a 2-mana powerless postman, was included as a challenge `[VERIFIED: ButWhyTho]`.
- Damocles Base, Superior Foes and Batroc are the most-cut Doom cards in community data
  `[community: EDHREC precon page]`. Each carries a specific villain or joke.
- Whispersilk Cloak fits the "panther stalks unseen" flavor, but shroud blocks T'Challa's own equips
  `[community: EDHREC Wakanda guide]`. That is flavor over function `[INFERRED]`.

**Q8. Avoiding a generic tribal or artifact deck.**
- **Wakanda.** Green-white is an unusual artifact pairing, which the community calls the first precon of its kind
  `[community: Nerdleagues/Beckett]`. Because there is little generic GW artifact support, the deck has to be built
  from bespoke Wakanda cards `[INFERRED]`. The Vibranium token is indestructible and its mana only casts artifact
  spells, so the resource *is* the fiction: an unbreakable metal you can only use for technology `[INFERRED]`. A second
  axis, monarch as the throne, keeps it from being just an artifact deck.
- **Doom.** Villain typal could have been generic. Instead it is made relational (the counter cycle), given an
  owned mechanic (connive) and sub-themed by villain families: HYDRA (Strucker, Madame Hydra, Endless Ranks), Kang
  (Kang Prime, Kang Dynasty, Damocles Base, Progenitor's Icon), Loki (Loki, Lady Loki, Scepter, Loki's Double,
  Glorious Purpose) and Ultron.

**Q9. Constraints that kill or shape ideas.**
- Earth-only scope; more teams than slots `[VERIFIED: MonsterVine]`.
- Marvel art approval early, so themes are fixed before concept art `[VERIFIED: MMD; MonsterVine]`.
- Rates and power `[VERIFIED: MMD, Megan Smith]`.
- Connive locked to Villains, so non-Villain decks can't use it `[VERIFIED: VDH1]`.
- Shared land printings: a land in two or three decks gets one flavor text, so hero quotes end up in the villain deck
  (Pepper Potts on Coastal Peak, the Thing on Scorched Geyser) and Negative Zone or Savage Land text ends up in Wakanda
  (Terramorphic Expanse, Evolving Wilds) `[VERIFIED: card data; INFERRED that cost or printing logistics drive this]`.

**Q10. Preserving the fantasy when mechanics change.** The precons have no direct evidence. The only verified example
is in the main set: Squirrel Girl got a green mana and a 4/4 body after testing, keeping her concept `[VERIFIED: MMD]`.
The Killmonger erratum adds "until end of turn" to his pump, a rules fix that leaves the fantasy alone
`[VERIFIED: release notes]`.

**Q11. What makes it feel purpose-built.**
- A product-specific predefined token, Vibranium `[VERIFIED: release notes]`.
- Flavor names on reprints (see Q6).
- Per-deck staple printings (see Q6).
- New art on reprints.
- **Cross-deck dialogue in flavor text**, which turns four products into one story `[VERIFIED: card data]`:
  - Shuri warns Doom off Wakanda (Vanquish the Horde, Wakanda deck).
  - Namor taunts Wakanda (Drowned Catacomb, Doom deck).
  - Doom threatens Reed (Withering Torment) and gloats in Cut a Deal (FF deck).
  - The Wizard calls out Reed (The Frightful Four).
  - T'Challa orders war on Namor (Martial Coup).
- Mode names that are in-universe terms: Typhoid Mary's three personas; Kimoyo Beads' AV, Communication and Prime
  beads; Black Market Connections' Sell Contraband, Buy Information and Hire a Mercenary.
- Collector's Editions add surge foil and full-art basics but no flavor change `[VERIFIED]`.

**Q12. Licensed versus original settings.**
- Marvel is an active partner whose suggestions shape the work, and art goes in early for approval
  `[VERIFIED: MonsterVine]`.
- Holt felt less restricted than on Final Fantasy, with no single-source rule `[VERIFIED: ButWhyTho]`.
- Licensed decks lean on recognisable proper nouns and quotes. Original Magic cards are re-skinned with flavor names
  and flavor text, not new mechanics `[INFERRED]`.
- For Magic-IP decks the target is about 60% on-setting `[VERIFIED: ButWhyTho]`. Wakanda Forever runs much higher:
  almost every nonland card has Wakanda flavor text, a Wakanda flavor name or Wakanda art `[INFERRED from audit:
  7 weak / 0 none of 75 rows]`.

**Q13. Inferable versus needs a designer.**
- **Inferable from the list:** the counter cards; mechanic-as-power mappings; flavor names; shared-land compromises;
  villain sub-families; Vibranium's role.
- **Needs a designer account:** why these four units; that the villain cycle is *intended* as counters; the Avengers
  foil; that faces and colors were fixed early; the Willie Lumpkin dare; why Doombots are absent.

---

## 5. Deck analysis

### Doom Prevails (UBR), deep audit, 82 rows
- **Central fantasy.** You are Doctor Doom, master schemer of Marvel's villains. Your rogues' gallery out-thinks the
  heroes, and one villain is waiting for each hero team.
- **Verbs.** Connive (loot plus counters), discard lands to drain, cast from graveyard (mayhem) or exile, send cards
  through time (suspend), goad, steal permanents and cards, make Villain and Robot tokens.
- **How gameplay expresses it.**
  - Doom's combat trigger makes a different Villain scheme (connive) and become menacing each turn. Doom directs his
    minions instead of fighting himself `[INFERRED]`.
  - Connive is the villain's planning and its rewards (Iron Monger, Glorious Purpose, Ultron) `[VERIFIED: connive is
    the Villain mechanic]`.
  - Time manipulation (Doom's Time Platform, Kang Prime) and theft (Extract Power, Klaw, Stilt-Man, Loki's Scepter)
    make Doom's genius about *other people's* resources and *future* turns `[INFERRED]`.
- **Recognizable cards.**
  - Doctor Doom, King of Latveria: art checked, enthroned with a glowing orb.
  - Doom's Time Platform: art checked.
  - Archnemesis: art checked, Reed and Doom face to face.
  - Extract Power: Doom's flavor text about stealing the Power Cosmic.
  - The Frightful Four and Killmonger, Ruthless Usurper: the counter cycle, art checked.
  - Loki, the Deceiver.
  - Endless Ranks of HYDRA.
  - Typhoid Mary, Fractured.
  - Sol Ring: Doom invention flavor text; art checked, a giant ring machine.
- **Where flavor is thin.**
  - The commander's land-discard drain has no Doom story behind it. It is mechanical glue for connive's land branch
    `[INFERRED]`.
  - Doombots are missing.
  - The "all villains" catch-all pulls in villains unrelated to Doom: Spider-Man rogues (Superior Foes, Prowler,
    Tombstone, Chameleon), Daredevil's (Stilt-Man, Typhoid Mary, the Hand on Patchwork Banner), She-Hulk's (Titania).
    So the deck reads more as "Villains" than "Doom" `[INFERRED]`.
  - Shared lands carry hero quotes: Pepper Potts, the Thing, Thor, Mister Fantastic.
  - Generic reprints with weak links: Night's Whisper, Terminate, Kindred Dominance.
- **Flavor integration: 4/5 `[INFERRED]`.** The deck is defined by its relationships, connive is a clean owned
  mechanic, and several cards are strong mechanical metaphors (Puppet Master, Time Platform, Loki's Scepter, Typhoid
  Mary). It loses a point because the commander is a generic Villain lord with no Latverian or Doombot texture, and
  the catch-all roster dilutes Doom as the central character.

### Wakanda Forever (GW), deep audit, 75 rows
- **Central fantasy.** You are the Black Panther ruling a hidden, technologically supreme nation. You mine vibranium,
  build ever-bigger technology, guard the throne, and send the royal guard to war.
- **Verbs.** Make Vibranium, cast big artifacts (mana value 4 or more), become and stay monarch, attack the monarch,
  equip, crew, grow with counters, return ancestors from the graveyard.
- **How gameplay expresses it.**
  - T'Challa produces the national resource by acting: entering and attacking make Vibranium. He grows when Wakanda
    builds big things (two counters per 4+ mana value artifact).
  - Vibranium mana spends only on artifacts and abilities, an unbreakable metal for technology.
  - The monarch is the throne. Several cards reward taking or defending it: Okoye, Ramonda, Nakia, Spear of Bashenga,
    Throne of the High City, Heart-Shaped Herb, Fight for the Throne. M'Baku turns the throne into a challenge.
  - The ancestral plane is graveyard recursion: Ancestral Communion, T'Chaka, Helm of the Host, Loyal Retainers,
    Conduit of Worlds.
  - All of this is `[INFERRED]`, built on the verified rules and flavor text.
- **Recognizable cards.**
  - T'Challa, the Black Panther: art checked.
  - The Great Mound: art checked, a tree-topped rock city with a Wakandan aircraft.
  - Vibranium Mining Mech: art checked, mining glowing ore.
  - Shuri's Fabricator: art checked, the Panther suit in a holographic lab.
  - Heart-Shaped Herb: art checked.
  - King Solomon's Frogs: art checked, two golden frogs.
  - Kimoyo Beads.
  - Panther Habit.
  - Dora Milaje Elite.
  - Wakanda Forever!: art checked.
- **Where flavor is thin.**
  - Solemn Simulacrum: an unidentified jungle figure, no flavor text.
  - Harmonize, Birds of Paradise and Nature's Lore: generic Wakanda flavor text.
  - Shared fetch lands with FF flavor (Terramorphic Expanse) and Savage Land flavor (Evolving Wilds).
  - The monarch is a borrowed generic mechanic that does the throne's work.
  - Whispersilk Cloak works against the Voltron plan.
- **Flavor integration: 5/5 `[INFERRED]`.** Almost every card names a Wakandan person, object or place, through new
  card names, six flavor names, or deck-specific flavor text and art. The two core resources (Vibranium, the throne)
  are fiction and mechanics at once. The weak spots are a handful of shared lands and generic ramp.

### Avengers Assemble (RWU), light
- **Central fantasy.** Captain America assembles a team of Heroes who get stronger together.
- **Verbs.** Cast Heroes (discounted by Nick Fury, drawn by Jarvis), give haste and counters as they arrive, equip and
  modify, attack with modified creatures, avenge (Avenge, Heroic Return), sacrifice for teammates (Heroic Sacrifice).
- **How gameplay expresses it.**
  - Captain America, Team Leader rewards every Hero arrival for both him and the new arrival: leadership as a mutual
    buff.
  - Avengers Quinjet deploys Heroes.
  - Love on the Battlefield (Vision and Scarlet Witch) pays off attacking with exactly two creatures.
  - Hulkbuster Armor has a cheaper Equip for Heroes.
  - Iron Man and War Machine make Equipment and counters matter as "modified".
  - Avenge and Heroic Return get cheaper after you're attacked.
  - All `[INFERRED]` from the rules text.
- **Recognizable cards.** Captain America, Team Leader; Director Nick Fury; Avengers Quinjet; Avengers Tower; Love on
  the Battlefield; Heroic Sacrifice; Hulkbuster Armor; Jarvis, Earth's Mightiest Butler; Relic of Legends (Mjölnir
  flavor text). Three flavor names: S.H.I.E.L.D. Spy Satellite, Avengers Monitoring Station, Raise Repulsor Shields.
- **Where flavor is thin.**
  - Hero-typal staples with no flavor text: Door of Destinies, Metallic Mimic, Tome of Legends, Austere Command,
    Dismantling Wave.
  - Catch-all Marvel cameos with little Avengers link: Gwenpool on Prairie Stream, Kamala Khan, Stingray.
- **Flavor integration: 4/5 `[INFERRED]`.** It has a strong team-assembly identity and many Avengers in-jokes, but the
  Hero-typal shell is generic in places and the Hero side has no exclusive mechanic since Signal was cut
  `[VERIFIED: VDH2]`.

### The Fantastic Four (RGWU), light
- **Central fantasy.** Marvel's First Family uses science and teamwork, with four members who are stronger together,
  pushing science to its limits `[VERIFIED: decklist page pitch]`.
- **Verbs.** Cast noncreature spells ("science"), which turns on each member's start-of-combat trigger; pay
  {R}{G}{W}{U} (all four colors, one per member `[INFERRED]`) for each member's big activation; rebound spells; copy
  triggers (Mister Fantastic stretches the effect); make Walls (Invisible Woman's force fields).
- **How gameplay expresses it.**
  - Each commander's effect is their power: Invisible Woman makes walls and unblockability, Human Torch flames on with
    flying, double strike and haste, The Thing grows and doubles counters, Mister Fantastic copies triggers.
  - Council of Reeds turns off the legend rule (multiverse Reeds).
  - Galactus must attack unless Silver Surfer, his herald, is around. Ultimate Nullification exiles everything.
  - Franklin Richards "discovers" universes (discover 6).
  - Willie Lumpkin: unblockable postman who delivers a card to each side.
  - All `[INFERRED]` from the rules text.
- **Recognizable cards.** The four commanders, The Fantasticar, Council of Reeds, Galactus and Silver Surfer, Willie
  Lumpkin, Unstable Molecule Suit, Cosmic Crucible (origin cosmic rays), Ultimate Nullification, First Family.
- **Where flavor is thin.**
  - Generic four-color ramp (Cultivate, Farseek) and reprints without flavor text (Clever Concealment, Collective
    Effort, Into the Time Vortex, Quantum Misalignment, Seize the Day, Terramorph).
  - Shared lands carry Wakanda quotes (Canopy Vista, Sunpetal Grove).
  - Inhumans (Black Bolt, Medusa, Crystal, Lockjaw) and Namor broaden it beyond the family. The Inhumans are FF-adjacent
    in the comics.
- **Flavor integration: 4/5 `[INFERRED]`.** The commanders are excellent mechanical portraits and there are many deep
  cuts. Generic noncreature filler and four-color fixing thin it out.

---

## 6. Patterns: deep integration vs decoration

1. **The resource is the fiction.** Wakanda's Vibranium token is indestructible, taps for mana only for artifacts and
   abilities, and is minted by the king, a mine, a fabricator and the Great Mound `[VERIFIED: release notes, card data]`.
   One token definition carries the nation's identity across seven or more cards. This beats generic "artifacts
   matter".
2. **Relationships as targeting rules.** Archnemesis (a rivalry Aura that changes owner), M'Baku (crown the rival, then
   attack them), Okoye (punish whoever holds the crown) and Everett Ross (buffs only commanders, his royal charges) make
   *who* matters part of the rules. Decoration would be a quote on a generic card.
3. **The antagonist deck defined against the other decks.** Holt's counter-villain cycle `[VERIFIED: ButWhyTho]`
   (Killmonger against artifacts, Frightful Four against noncreature spells) plus cross-deck flavor text (Namor and
   Shuri on Doom's Wakanda invasion, Doom on Reed) turns a typal pile into an antagonist with a script.
4. **A power becomes an existing mechanic.** Puppet Master gets goad, Chameleon a clone, Kang and Doom suspend
   (time), Typhoid Mary random modes, the Frogs exile, Panther Habit damage-to-counters, Loki's Scepter a Threaten plus
   a type change. Strength follows how closely the power matches the rules. Batroc's multikicker and Stilt-Man's theft
   are looser.
5. **Re-skinning reprints in layers.** Flavor names for iconic objects (Black Panther's Claws, Skybreaker, Vibranium
   Dynamo, Orbital Vibranium Bomb, Awesome Android, Loki's Double). Flavor text that recasts what a card does (Sol Ring
   as a Doom device, Beast Within as vibranium mutation, Divine Visitation's Angels as the Midnight Angels). New art on
   nearly all reprints. The strongest re-skins align flavor with function: Scourglass spares artifacts, so it becomes
   Wakanda's bomb.
6. **Where decoration shows, shared printings are the main cause.** Lands used in two or three decks get one flavor
   text, which leaks hero voices into the villain deck and FF or X-Men places into Wakanda. Staples in all four decks
   get bespoke printings. The cost seems to be accepted only for cards in every deck `[INFERRED]`.
7. **Iconic objects can be missed.** Doom's Doombots live on the main-set Doom card, not in his own precon. Here
   flavor depth was spent on the villain roster instead of Doom's personal kit `[INFERRED]`.
