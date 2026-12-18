# TMC: Teenage Mutant Ninja Turtles Commander, "Turtle Power!" (flagship flavor case study)

Group key: `tmc`. Product: Magic: The Gathering | Teenage Mutant Ninja Turtles, Commander deck **Turtle Power!**
(set TMC "Teenage Mutant Ninja Turtles Eternal", released 2026-03-06, deck id `TurtlePower_TMC`).
Card-by-card audit: `docs/research/raw/tmc_audit.json` (93 unique cards, 100 total; every nonland card plus every land,
since every card in the deck has new art).

Labels: `[VERIFIED: url]`, `[INFERRED]`, `[UNRESOLVED]`. Community sources are marked "community".

---

## 1. Sources

| # | URL | Title | Author / role | Date | Covers | Loaded? |
|---|-----|-------|---------------|------|--------|---------|
| S1 | https://magic.wizards.com/en/news/feature/designing-the-turtle-power-commander-deck | Designing the Turtle Power! Commander Deck | Melissa DeTora, senior game designer, leads Casual Play Design; lead designer of the deck | 2026-02-18 | Deck origin, brainstorm lists, rejected themes, original Character Select, featured cards | Yes (full text) |
| S2 | https://magic.wizards.com/en/news/feature/insert-coin | Insert Coin | Crystal Frasier, senior narrative designer, worldbuilding lead for the set | 2026-03-04 | **Covers Turtle Power! (TMC).** Creative frame, fourth-wall debate, Tempestra, Irma, tone | Yes (full text) |
| S3 | https://magic.wizards.com/en/news/announcements/teenage-mutant-ninja-turtles-commander-decklist | TMNT Commander Decklist | Jubilee Finnegan | 2026-02-18 | Official list, face commander, contents, tokens | Yes |
| S4 | https://magic.wizards.com/en/news/making-magic/the-heroes-in-a-half-shell-game | The Heroes in a Half Shell Game (Making Magic) | Mark Rosewater, head designer | 2026-02-17 | How UB sets choose mechanics, using TMNT; no-single-canon policy | Yes |
| S5 | https://magic.wizards.com/en/news/feature/talking-turtles-with-magic-design | Talking Turtles with Magic Design | Eric Engelhard, set lead designer | 2026-02-17 | Team (DeTora on team), Turtle color mapping, tone, C-tier characters | Yes |
| S6 | https://magic.wizards.com/en/news/feature/turtles-by-design | Turtles by Design | Crystal Frasier | 2026-02-24 | Narrative role, "core of the Turtles", character redesigns, licensor leeway | Yes |
| S7 | https://magic.wizards.com/en/news/feature/turtles-turtles-everywhere | Turtles, Turtles Everywhere | Crystal Frasier | 2026-02-26 | Turtle legends at every rarity; Lita, Tokka & Rahzar; four-aspect method | Yes |
| S8 | https://magic.wizards.com/en/news/feature/sneak-into-design-with-teenage-mutant-ninja-turtles | Sneak Into Design | Eric Engelhard | 2026-02-25 | Main set sneak, legend rule, nonlegendary Alopex | Yes |
| S9 | https://magic.wizards.com/en/news/feature/mutants-and-mutagen-in-teenage-mutant-ninja-turtles | Mutants and Mutagen | Eric Engelhard | 2026-02-27 | Origin of Mutagen tokens, why Food not Treasure | Yes |
| S10 | https://magic.wizards.com/en/news/feature/designing-red-white-alliance-in-teenage-mutant-ninja-turtles | Designing Red-White Alliance | Eric Engelhard | 2026-03-03 | Alliance (Lita), red pizza color-pie debate | Yes |
| S11 | https://magic.wizards.com/en/news/feature/disappear-pizza-and-rats-in-teenage-mutant-ninja-turtles | Disappear, Pizza, and Rats | Eric Engelhard | 2026-03-05 | Disappear naming, "what is Food", casual play design retuning Rat King | Yes |
| S12 | https://magic.wizards.com/en/news/feature/blue-and-red-artifacts-in-teenage-mutant-ninja-turtles | Blue and Red Artifacts | Eric Engelhard | 2026-03-06 | Closing list of untold stories, incl. Turtle Power! redesign after a Lorwyn Eclipsed collision | Yes |
| S13 | https://magic.wizards.com/en/news/feature/collecting-teenage-mutant-ninja-turtles | Collecting TMNT | Athena Froehlich, Jubilee Finnegan | 2026-02-17 | TMC = Eternal-legal code, pixel treatment, deck contents | Yes |
| S14 | https://magic.wizards.com/en/news/feature/teenage-mutant-ninja-turtles-prerelease-guide | Prerelease Guide | Wizards | 2026 | Main-set archetypes (context only) | Yes |
| S15 | https://www.thepopverse.com/gaming-magic-the-gathering-teenage-mutant-ninja-turtles-commander-deck-video-games/ | MTG TMNT Commander deck video games | Jules Chin Greene (press, quotes Frasier and Engelhard from a press event) | 2026-02-17 | Narrative frame in Frasier's words; whiteboard process (Engelhard) | Yes |
| S16 | https://en.wikipedia.org/wiki/Teenage_Mutant_Ninja_Turtles:_Turtles_in_Time | Turtles in Time (community) | Wikipedia | n/a | Stage names, arcade vs SNES bosses, Foot-throw mechanic | Yes (via fetch summary) |
| S17 | https://turtlepedia.fandom.com/wiki/Shredder_(1987_video_games) | Shredder (1987 video games) (community) | fan wiki | n/a | 1989 arcade Shredder makes clones scaled to player count | Search snippet only |
| S18 | https://tmnt2012series.fandom.com/wiki/Fungus_Humungous | Fungus Humungous (community) | fan wiki | n/a | 2012-series fear-spore mushroom villain | Search snippet only |
| S19 | Scryfall API (`set:tmc`, per-card prints) | card data | n/a | n/a | Printings, flavor names, pixel cards, art reuse check | Yes |
| — | https://magic.wizards.com/en/news/feature/sneak-into-design | (guessed URL) | — | — | — | 404; the real URL is S8 |
| — | https://mtg.wiki/page/Teenage_Mutant_Ninja_Turtles | MTG Wiki set page | community | — | — | 403, not loaded |
| — | https://www.giantbomb.com/games/3030-18034/ | Giant Bomb, Turtles in Time | community | — | — | 403; search snippets only |

"Insert Coin" is about Turtle Power!, so it is analyzed here as a primary source.

---

## 2. Inventory check

- **Wizards:** one Commander deck for the set, Turtle Power! [VERIFIED: S3]. `--list` shows one TMC deck, `TurtlePower_TMC`. They match.
- **Face commander differs.** The script/MTGJSON names **Heroes in a Half Shell** as commander. Wizards names
  **Leonardo, the Balance** as the face commander. Heroes is one of five foil "featured commanders" along with
  Donatello, Splinter, Raphael and Michelangelo [VERIFIED: S3, S13]. The audit marks all six commander-slot cards
  (TMC 1-6) `commander: true`.
- **Mixed set codes.** The official deck-list widget is tagged `set="TMC,TMT"`. Six cards come from the main set's
  TMT printings: Lita, Mona Lisa, Lessons from Life, Everything Pizza, Escape Tunnel, Turtle Lair, plus TMT basic
  lands [VERIFIED: S3; script output]. Five of the six were new in 2026; Escape Tunnel is a reprint first printed in 2024.
- **New-card count.** The script counts 48 new cards: 43 new TMC cards (TMC 1-43) and 5 new TMT cards. Retailers
  advertise "43 new" [community: S15 search snippet].
- **Naming differences.** The Wizards list writes "Bebop, Skull and Crossbones" and "Tokka and Rahzar, Unsupervised";
  card data uses "&" [VERIFIED: S3].
- **Other products share the TMC code.** TMC 83-97 are the Collector Booster pixel cards, TMC 98-130 are the
  cooperative Turtle Team-Up product, and TMC 131-136 are Pizza Bundle promos [VERIFIED: S19, S13]. Turtle Team-Up is
  a 60-card co-op product, not a Commander precon, so it is correctly absent from `--list`.
- **Legality context.** TMC is an "Eternal-legal" code (Commander, Legacy, Vintage), not Standard [VERIFIED: S13].
  This is why Commander-only designs such as a partner pair could exist [VERIFIED: S1].
- **Contents.** 100 cards: 1 traditional-foil borderless face commander, 5 traditional-foil borderless featured
  commanders, 94 non-foil cards, 10 double-sided tokens (Food, Clue, Treasure and Mutagen backed with Ninja, Rat,
  Ooze, Robot and Copy) [VERIFIED: S3].
- **Every card has new art.** For all 93 unique cards, the product printing's illustration does not appear in any
  earlier printing on Scryfall [VERIFIED: S19 query run 2026-10-13]. Five reprints carry Universes Beyond flavor names.

---

## 3. Case-study notes per designer article

### S1 DeTora, "Designing the Turtle Power! Commander Deck" (the core design account)
- **Origin.** The lead product architect, Athena Froehlich, wanted a Commander deck. The franchise did not split
  into several decks without making the Turtles fight each other, so one deck had to hold the whole universe. Five
  colors were locked in immediately, with each Turtle and Splinter getting a monocolor identity and other characters
  spread across colors [VERIFIED: S1].
- **The hook came second, and it is a slice of the franchise.** To set the deck apart from the main set, the team
  chose TMNT video games, which the main set only touched lightly and which many fans associate first with the
  Turtles [VERIFIED: S1]. DeTora grounds this in personal memories of the NES game's water level and the arcade
  game [VERIFIED: S1].
- **Brainstorm on day one.** There were two lists [VERIFIED: S1]:
  - TMNT-specific: electric seaweed (the first item written), Roadkill Rodneys, Foot soldiers, recurring bosses
    (Bebop & Rocksteady, Baxter, Shredder, Krang), "Pizza time!", shell shock, Mousers, sewer surfing/auto-scroll
    levels, saving April or Splinter, a Shredder boss fight, the Turtle Van firing missiles, weapons and items, chasing
    the helicopter, the Turtle Blimp, inside the Technodrome.
  - Generic games: insert coin, Continue?, select character, bosses flashing red at low health, game over, combo
    attacks (attack + jump at once), high score, level up, arcade cabinets, stacks of quarters.
- **Picking the mechanical theme after the tropes.** DeTora says flavorful top-down cards aren't enough; an
  out-of-the-box deck has to play well. She graded the main-set themes [VERIFIED: S1]:
  - *Mutant/Ninja/Turtle typal:* didn't suit a video-game deck, and the reprint pool of payoffs was small. It was kept
    as a light touch only.
  - *Artifacts:* only Donatello is a machines character, so it was ruled out quickly.
  - *Sneak/ninjutsu:* very resonant, but Ninja decks are hard to design and play, unfriendly to new players, and need
    a dense set of cheap evasive creatures, enablers and payoffs. That was too much for the new-card budget.
  - *Mutagen + +1/+1 counters (chosen):* games are about gaining experience and leveling up, which counters
    represent. The theme is broad enough to tie the top-down cards together and works in all five colors.
- **Commander structure.** Four equally important Turtles. Putting all of them on one card was an option, but
  five-color cards carry power risk in the format. The team invented **Character Select**: reveal up to five such
  cards before the game, their combined identity becomes the commander's, pick two as commanders, and shuffle the rest
  in. It let fans pick favorites and echoed the arcade's character-select screen [VERIFIED: S1].
- **Why it died (after playtesting and iteration)** [VERIFIED: S1]: (1) it needed major rules support in the
  Comprehensive Rules and digital Magic; (2) it bent the Commander color-identity rule, which a single precon
  shouldn't do; (3) the deciding factor was wordiness, since every card with it would have to be short.
- **Replacement.** A partner variant, plus a {W}{U}{B}{R}{G} ability on one Turtle to give the deck its five-color
  identity [VERIFIED: S1, raw HTML shows five mana icons]. Card data shows that Turtle is Leonardo, the Balance
  (printed white, color identity WUBRG) [VERIFIED: S19].
- **Filling the file.** Video-game characters, bosses, enemies and items were added. Her favorites:
  - Irma: always mutating, which makes a top-down card that fits counters.
  - Bebop & Rocksteady: a partner pair because they're always together, and because a Commander product can do what
    a draftable set can't. Their creative treatment uses the pirate costumes from *Turtles in Time*.
  - Exploding Barrel: the beat-'em-up object that hurts everything nearby, sometimes the player.

  [VERIFIED: S1]

### S2 Frasier, "Insert Coin" (creative side of the same deck)
- **The theme surfaced in development.** People kept reminiscing about playing TMNT games with siblings. It didn't
  fit the main set's "aspirational coolness" tone, but it gave the Commander deck an outlet for the franchise's silly,
  cringe-lovable elements [VERIFIED: S2].
- **Tone pressure from the main set.** The team wanted Bebop & Rocksteady as pirates and a goofy Turtle win over them,
  which clashed with the pair's tough main-set role. The precon became the home for that tone [VERIFIED: S2].
- **The fourth-wall problem.** A whole meeting debated whether the deck depicts *playing a TMNT video game* or *the
  Turtles playing video games in the "real" world*. Wizards' rule is that art, titles and flavor text shouldn't break
  the fourth wall, and cards that speak to being a game sat badly with the team [VERIFIED: S2].
- **The solution is a character, Tempestra.** She is a 1987-series video-game villain brought to life by lightning
  who can bring other game elements to life. The creative frame: the Turtles and allies visit an arcade, Tempestra is
  unleashed, and they stop her and her army of digital clones [VERIFIED: S2]. In the Popverse interview, Frasier adds
  that she has made video-game doppelgangers of the Turtles' allies *and opponents* [VERIFIED: S15].
- **The frame justifies the cast.** With Tempestra in the background, the deck could include game elements in a "fun
  but self-serious" tone and give a home to the weirdest characters: pizza aliens, heli-pack Foot ninjas, Irma
  [VERIFIED: S2].
- **Irma** was created for the 1987 series. Frasier frames her as the "weird girl" archetype, whose recurring trait of
  being mutated or transformed is what the card reflects [VERIFIED: S2].
- Insert Coin shows Shellshock, High Score, Super Combo, Continue?, Here Comes a New Hero!, Game Over, Arcade Cabinet,
  Coin of Mastery and Vibrant Cityscape as illustrations without commentary [VERIFIED: S2].

### S15 Popverse (press-event quotes)
- Engelhard: the main set barely touched the arcade games, so the team wrote TMNT-specific and general game tropes on
  a whiteboard and picked "which ones we can make the coolest cards for" [VERIFIED: S15].
- Frasier gives a slightly different version of the frame: an after-hours night at the arcade, with a light next door
  bringing Tempestra to life [VERIFIED: S15]. It is consistent with S2.

### Context from the set articles (S4-S12), as it bears on the deck
- **No single canon.** TMNT has no central canon, so the set deliberately mixes incarnations, tones and visuals
  [VERIFIED: S4, S5]. The deck does the same: 1987 cartoon (Irma, Tempestra, Baxter the fly, Channel 6), the 1990-91
  films (Tokka & Rahzar, the Foot-as-family speech), the 2003 series (Battle Nexus), the 2012 series (Fungus
  Humungous), IDW comics (Lita) and the games (Turtles in Time stage names) [INFERRED from card data plus S7, S16, S18].
- **Turtle colors.** Leonardo is white, Donatello blue, Raphael red (his mask matches his mana) and Michelangelo
  green. Black goes to Splinter via Rats and Ninjas [VERIFIED: S5]. Frasier ties these to family roles [VERIFIED: S6].
- **Mutagen tokens** came from the main set. Erik Lauer pitched a simple counter-granting token, "like a Map token,
  but less fiddly", once the earlier "old mutagen" mechanic played too much like sneak [VERIFIED: S9]. Food was
  wanted for pizza; Treasure was judged a poor fit for the main set because what the Turtles treasure is pizza
  [VERIFIED: S9]. (The precon does use Treasure, on Coin of Mastery and Tokka & Rahzar [INFERRED: card data].)
- **"Food" has a fixed meaning.** The Pizza Face debate ("what exactly is Food?") ended with a compromise sacrifice
  line so Food keeps its sacrifice-to-gain-life meaning [VERIFIED: S11]. Dimension X Pizzasaur and Ninja Pizza follow
  that consistency [INFERRED].
- **Casual play design tunes for Commander identity.** The main-set Rat King had its last ability reworked after
  someone in casual play design suggested it as a Rat commander [VERIFIED: S11].
- **Redesign from a cross-product collision.** Engelhard lists among untold stories that Turtle Power! was
  "completely redesigned" because of an uncommon Lorwyn Eclipsed card, which was later changed away from the colliding
  design. He likes where they ended up, "with the simple Turtle anthem" [VERIFIED: S12]. Which card collided, and
  whether the anthem is Leonardo's ability, is [UNRESOLVED]. Leonardo's token-entry anthem is the likeliest candidate
  [INFERRED].
- **Main set handles weapons and Classes.** Signature weapons, the theme-song Classes and the Wind Avatars live in the
  main set [VERIFIED: S12]. This may explain why DeTora's "weapons and items" brainstorm didn't become precon cards
  [INFERRED].

---

## 4. Answers to the research questions

**Q1. What comes first?** The product brief and its constraint came first: one deck must cover the whole universe,
so five colors were locked on day one [VERIFIED: S1]. Next came a creative hook chosen to differentiate from the main
set (video games) [VERIFIED: S1]. Then the mechanical archetype was picked to serve both (counters as leveling up,
works in five colors) [VERIFIED: S1]. Then the commander structure [VERIFIED: S1]. Characters were selected inside
the hook ("bosses that show up in every game") [VERIFIED: S1].

**Q2. Broad universe to specific concept.** Pick a *slice* of the property that fans share as a memory (the arcade and
console games) and that the main product under-served [VERIFIED: S1, S2, S15]. The slice also solved a tone problem:
the main set aimed at "aspirational coolness", and the silly elements needed a home [VERIFIED: S2]. A narrative frame
(Tempestra's arcade night) then unified it [VERIFIED: S2, S15].

**Q3. How characters, scenes, objects and jokes were picked.** It was a whiteboard of tropes, split into
franchise-specific and generic-genre, followed by a filter of "which ones we can make the coolest cards for"
[VERIFIED: S1, S15]. Characters were picked as recurring game bosses (Bebop & Rocksteady, Baxter, Shredder, Krang)
[VERIFIED: S1], by designer passion for deep cuts (Tempestra, Irma) [VERIFIED: S2], and because a character solved a
creative problem (Tempestra solved the fourth wall) [VERIFIED: S2]. Engelhard's set-wide test was "we think that
character is cool", given a mechanic or a visual that tells a story [VERIFIED: S5].

**Q4. Which become mechanics.** Two tiers. (a) The *throughline* is +1/+1 counters, the abstract version of leveling
up that every card can share [VERIFIED: S1]. (b) *Top-down trope cards*, where each trope becomes its own rules shape:
Continue? returns what died this turn, Game Over is a wrath, High Score rewards the biggest creature, Level Up doubles
counters, Exploding Barrel builds pressure counters, and Double Jump // Flying Kick uses fuse to "press both buttons"
[mechanics VERIFIED by card data; metaphors partly VERIFIED: S1, and otherwise INFERRED]. Tropes that couldn't carry a
mechanic were absorbed into art and flavor text, such as the "Pizza Time" game on Arcade Cabinet's screen and level
types on Vibrant Cityscape [INFERRED; art checked].

**Q5. Alternatives considered and rejected.** Typal, artifacts and sneak/ninjutsu were rejected as deck themes, with
reasons [VERIFIED: S1]. The original Character Select was rejected for rules support, the color-identity rule and
wordiness [VERIFIED: S1]. A single five-color "all four Turtles" commander was flagged as a power risk [VERIFIED: S1];
it still ships as Heroes in a Half Shell, but as a featured option, not the face [VERIFIED: S3], [INFERRED that this is
the compromise]. A literal "playing a video game" fourth-wall-breaking frame was rejected for the in-world arcade frame
[VERIFIED: S2]. A full redesign followed a Lorwyn Eclipsed collision [VERIFIED: S12, details UNRESOLVED].

**Q6. How reprints were chosen.** The typal reprint pool was explicitly too thin, which pushed the theme to counters,
where the pool is deep in every color [VERIFIED: S1]. Reprints are mostly counter staples (Corpsejack Menace, Biogenic
Ooze, Steelbane Hydra, Voracious Hydra, Vigor, Together Forever, Wave Goodbye) [INFERRED from card data]. Five got
flavor names that point at TMNT things: Marauding Mutagen, Slash Clone, Heralds of the Shredder, Aggro Amalgam and
Humongous Fungus (the 2012-series Fungus Humungous) [VERIFIED: S19, community S18]. Every reprint got new art, and
most got TMNT flavor text that tells a micro-story or a joke [VERIFIED: S19]. Standout: **Steelbane Hydra** is
already a *Turtle* Hydra, so as "Slash Clone" it fits the flavor and counts for the Mutant/Ninja/Turtle typal touch
(Heroes, Turtle Lair, Path of Ancestry) [INFERRED].

**Q7. When a weaker card is the better creative choice.** Electric Seaweed (a 0/4 defender wall pinger) exists because
it was the first, most vivid memory on the brainstorm [VERIFIED: S1]. Tempestra is a 1/3 for two with a narrow
ability, but she carries the whole narrative frame [VERIFIED: S2]. Continue? is a narrow instant that embodies a
universal trope [INFERRED]. In the main set, by contrast, gameplay won: Alopex was made nonlegendary because the
Standard deck wanted four copies [VERIFIED: S8].

**Q8. Keeping a counters deck from feeling generic.** (a) The counters are *named* as leveling up and sourced from
Mutagen [VERIFIED: S1, S9]. (b) Roughly a third of the nonland cards are top-down game tropes [INFERRED: count in §5].
(c) Token types are flavored (Mutagen, Food, Ninja, Rat, Robot, Clue) and the double-sided tokens carry it into play
[VERIFIED: S3]. (d) A story frame explains why villains fight for you, since they are Tempestra's clones [VERIFIED:
S2, S15]. (e) Every card, even Sol Ring and Command Tower, has TMNT art and usually a TMNT flavor line [VERIFIED: S19].
(f) A dedicated pixel-art treatment exists for 15 new cards [VERIFIED: S13, S19].

**Q9. Constraints that killed ideas.** Rules and digital support, the color-identity rule, and wordiness killed
Character Select [VERIFIED: S1]. The new-card budget and thin reprint pool killed the sneak and typal themes
[VERIFIED: S1]. Five-color power concerns shaped the commander [VERIFIED: S1]. The fourth-wall rule shaped the
creative frame [VERIFIED: S2]. Main-set tone shaped which jokes moved to the precon [VERIFIED: S2]. A cross-set
mechanical collision forced a redesign [VERIFIED: S12]. The legend rule shaped main-set cards [VERIFIED: S8].

**Q10. Preserving the fantasy when a mechanic changes.** Character Select was cut, but its *name and verb* survived as
"Partner—Character select". The player still picks two favorite heroes before the game, and five colors moved onto
Leonardo's WUBRG activation [VERIFIED: S1, S3]. The arcade fantasy of choosing your Turtle survived even though the
reveal-five rules did not [INFERRED].

**Q11. New cards, art, treatments and names.** 48 new cards [script]. New art on all 93 cards [VERIFIED: S19]. Flavor
names on 5 reprints. Foil borderless commanders [VERIFIED: S3]. A **pixel** Collector Booster treatment (8 rares and
7 mythics, all new Turtle Power! cards, with a retro frame and font) [VERIFIED: S13]. Many names are game nouns
(Continue?, Game Over, High Score, Level Up, Special Move, Super Combo, Here Comes a New Hero!), Turtles in Time stage
names (Big Apple, 3 a.m.; Bebop, Skull & Crossbones) [community: S16], or puns (Raid (the Fridge), Little Orphan
Amphibian, Fly in the Ointment, Pale Piper) [INFERRED].

**Q12. Process differences for a licensed franchise.** There are subject-matter experts and licensor-assisted research
[VERIFIED: S4]. Nickelodeon gave "a lot of leeway" for Wizards' own spin [VERIFIED: S6]. With no single canon, mixing
eras is allowed [VERIFIED: S4, S5]. The precon carries the tonal register the main set refused [VERIFIED: S2], and
Commander-only formats allow partner pairs [VERIFIED: S1]. The fourth-wall rule still applies to licensed products
[VERIFIED: S2].

**Q13. What the list alone shows versus what needs an account.** The list alone shows the game-noun names, the
counters throughline, the WUBRG Leonardo trick and the Turtles in Time stage names. It does not show the rejected
themes, the original Character Select, the fourth-wall debate, the Tempestra frame (which explains why Shredder, Krang
and the Foot help you), or the Lorwyn Eclipsed collision [INFERRED].

---

## 5. Deck analysis: Turtle Power! (deep)

**Central fantasy (one sentence).** Pick your favorite Turtles at the arcade and fight through a TMNT beat-'em-up:
your team levels up, chains combos, hits continue when it falls, and faces (and copies) the classic bosses
[INFERRED from S1/S2].

**What the player does (verbs).** Select (two commanders), attack, level up (place and double +1/+1 counters), make
Mutagen/Food/Ninja/Rat/Robot tokens, combo (fuse, replicate, modal Special Move), continue (Continue?, Together
Forever), copy (Tempestra, Irma, Here Comes a New Hero!, Shredder), eat pizza (Food as mana), and investigate (April)
[VERIFIED: card data].

**How the gameplay expresses the fantasy** [INFERRED unless marked]:
- **Team fantasy and character select.** Six cards have Partner—Character select: the four Turtles (W/U/R/G),
  Splinter (B) and April (U) [VERIFIED: S19]. Each Turtle's ability is a family role.
  - Leonardo, *the Balance*, is the team anthem and is literally the card that lets the whole five-color team in.
  - Donatello, *the Brains*, makes extra Mutagen whenever tokens appear.
  - Raphael, *the Muscle*, doubles damage.
  - Michelangelo, *the Heart*, gets "Raid (the Fridge)": counters plus Food after combat.
  - Splinter, *the Mentor*, turns losses into Mutagen.

  Because only Leonardo has the WUBRG identity, the precon's 99 is legal as built only with Leonardo plus one other,
  or Heroes in a Half Shell alone. The "select your favorite" promise is real for the second slot only. The leader is
  always on the team, which is itself on-character. Heroes in a Half Shell is the "all four on one card" answer,
  keyworded with vigilance, menace, trample and haste, and rewards any Mutant/Ninja/Turtle connecting.
- **Mutagen = leveling up.** 33 cards mention counters; Mutagen appears on Donatello, Raphael, Splinter, Shellshock and
  Roadkill Rodney.
- **Pizza = fuel.** Michelangelo, Lita, Ninja Pizza (Foods tap for mana), Everything Pizza (a WUBRG "all toppings"
  burst) and Dimension X Pizzasaur.
- **Sewers = home and escape.** Turtle Lair, Hidden Hideout, Escape Tunnel (unblockable), and Big Apple, 3 a.m. (Rats).
- **Arcade.** Arcade Cabinet ("up to four" creatures, like a four-player cabinet), Coin of Mastery (spend coins, units
  enter bigger), Continue? (up to four creatures return), Game Over (cheaper once someone is "flashing red"), High
  Score, Level Up, Here Comes a New Hero!, Special Move (Jump Kick / Dash Attack / Foot Toss), Super Combo, Double Jump
  // Flying Kick, Exploding Barrel, Electric Seaweed, Fast Forward.
- **Bosses.** Bebop & Rocksteady (partner pair), Baxter, Krang, Shredder (copies attack every opponent), Tokka &
  Rahzar, Leatherhead and Rat King are almost the full Turtles in Time arcade/SNES boss roster [community: S16].
  Shredder's per-opponent copies mirror the 1989 arcade boss cloning himself by player count [community: S17].

**The 8-10 cards that make it recognizable:** Leonardo, the Balance; Heroes in a Half Shell; Michelangelo, the Heart;
Tempestra, Dame of Games; Arcade Cabinet; Continue?; Game Over; Electric Seaweed; Bebop, Skull & Crossbones +
Rocksteady, Mutant Marauder; Shredder, Shadow Master.

**Where flavor is thin** [INFERRED]:
- Krang's draw-trigger doubling has no game or character metaphor.
- Mona Lisa is a generic mana creature.
- Ray Fillet and Leatherhead carry their flavor mostly in the name.
- Biogenic Ooze has no flavor name or text.
- Assassin's Trophy, Blasphemous Act and Vanquish the Horde depend on flavor text whose source is hard to identify.
- Fabled Passage and Path of Ancestry have no flavor text.
- Typal is light: 18 of 31 creatures are Mutant/Ninja/Turtle, so Heroes' trigger is real but not dense.
- Several brainstorm items left no visible card: Turtle Van missiles, the Turtle Blimp, the Technodrome interior,
  saving April/Splinter, sewer surfing, and ninja stars/boomerangs/scrolls.

**Counts** [INFERRED from card data and the audit]:
- About 20 of 61 nonland slots are top-down game-trope cards.
- 21 are legendary named TMNT characters (counting Heroes in a Half Shell).
- The audit rates 39 cards strong, 35 moderate, 17 weak and 2 none.

**Flavor integration: 5/5** [INFERRED]. The theme reaches the commander structure, the mechanic, a narrative frame,
card names, art, flavor text, tokens and a collector treatment. The design account confirms the trope list drove card
creation, and nearly every new card resolves one trope as both name and rules. It is not a 5 for typal density, and
the mana base leans on flavor text alone, but that is a deliberate choice.

---

## 6. Patterns: deep integration versus decoration

1. **Trope as rules shape, not just as a name.**
   - Deep: Continue? returns what died *this turn*; Game Over's discount when someone is at half life; Coin of Mastery
     turns spent artifact mana into counters; Exploding Barrel's pressure counters; Double Jump // Flying Kick's fuse
     as two buttons at once.
   - Decoration: Krang, the All-Powerful, and Mona Lisa, Science Geek.

   [INFERRED]
2. **Turn the property's identity mechanic into the deck's currency.** Counters = leveling up = mutagen, so every
   staple reprint (Corpsejack Menace, Biogenic Ooze, hydras) becomes on-theme by association [VERIFIED: S1, INFERRED
   for the reprints].
3. **Solve tone and fourth-wall problems with an in-world character.** Tempestra lets game tropes exist diegetically
   and recasts villains in your deck as her clones (Shredder copies, Irma copies, Tempestra copies, Slash *Clone*)
   [VERIFIED: S2, S15; INFERRED for card links]. Art keeps the games diegetic: Arcade Cabinet shows a machine with an
   in-world pizza game, and Continue? shows Leonardo getting back up rather than a game screen [art checked].
4. **Keep the name of a dead mechanic.** Character Select survives as Partner—Character select [VERIFIED: S1, S3].
5. **Pick reprints whose existing type line already fits.** Steelbane Hydra is a Turtle Hydra and becomes Slash Clone;
   Vigor is an Elemental and becomes elemental warriors; Corpsejack Menace is a Fungus and becomes Fungus Humungous
   [INFERRED; art checked].
6. **A specific source mined for names.** Turtles in Time stage and boss names give a backbone of references a fan can
   decode: Big Apple, 3 a.m.; Skull & Crossbones; the neon night-riders line on Fast Forward; the lone-prairie line on
   Cinder Glade; the 1530 Caribbean on Sunken Hollow; prehistoric Earth on Smoldering Marsh; Tokka & Rahzar,
   Leatherhead and Baxter as bosses [community: S16, INFERRED].
7. **Lands as a storytelling budget.** 25 of the 32 unique lands carry one-line micro-stories that sweep eras and dimensions
   (Channel 6, Battle Nexus, Triceratons, Time Masters, Dimension X, Stump Asteroid). This is where breadth of canon
   goes when the 61 nonland slots are spent on the game hook [INFERRED].
8. **Collector treatment that matches the hook.** Pixel cards give the game theme its own frame and font [VERIFIED:
   S13].

### Copyright note
Several flavor texts in the product quote TMNT song lyrics (the 1987 theme and the 1990 "Turtle Power" song). This
file and the audit identify them without reproducing them.
