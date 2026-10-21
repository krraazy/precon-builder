# The Forge reader, measured: lines read and cards whose play changed (2026-10-21)

Written by `scripts/reader_report.py` (spec docs/superpowers/specs/2026-10-21-forge-reader-design.md section 11). Readers compared: the regex alone against Forge first, the regex second (`simcards.READERS`). Forge pin `7ba2ebbc29d545500534131f2fe74d9936036a31`, FORGE_VERSION 1, PARSER_VERSION 3. Numbers only: no Forge text.

## The pool: 3111 distinct nonland cards of the 75 modern precons

| quality | 2026-10-20 measurement | regex alone (now) | Forge + regex |
|---|---|---|---|
| parsed | 25.3% | 790 (25.4%) | 802 (25.8%) |
| partial | 35.6% | 1104 (35.5%) | 1480 (47.6%) |
| vanilla | 26.2% | 815 (26.2%) | 564 (18.1%) |
| unmodelled | 12.9% | 402 (12.9%) | 265 (8.5%) |

Read (parsed, partial or vanilla): 2709 (87.1%) -> 2846 (91.5%). Cards whose play changed (the ability multiset differs, role defaults and noops excluded): **968 (31.1%)**. Cards parsed only because every remaining line is a noop (scry, surveil, an opponent's life gain): 10. Who read the cards: both 114, forge 1917, none 905, regex 175.

Oracle lines (nonland cards, front faces): Forge owned 2579, the regex alone read 1262, listed unread (nothing read, or read only in part) 3173.

## The 79 commanders

Tiers from the 2026-10-21 addendum (today / step1 / beyond: tests/fixtures/forge_tiers_2026-10-21.json).

| tier | commanders | Forge read at least one line | play changed | parsed before | parsed after |
|---|---|---|---|---|---|
| today | 17 | 15 | 14 | 1 | 4 |
| step1 | 26 | 21 | 16 | 10 | 6 |
| beyond | 36 | 20 | 18 | 4 | 3 |
| all | 79 | 56 | 48 | 15 | 13 |

| commander | tier | regex | Forge + regex | reader | play changed | lines still unread |
|---|---|---|---|---|---|---|
| Anikthea, Hand of Erebos | beyond | partial | partial | forge |  | 1 |
| Ashling, the Limitless | beyond | vanilla | vanilla | none |  | 2 |
| Bright-Palm, Soul Awakener | beyond | vanilla | vanilla | none |  | 2 |
| Brimaz, Blight of Oreskos | beyond | vanilla | vanilla | none |  | 2 |
| Caesar, Legion's Emperor | beyond | partial | parsed | forge | yes | 0 |
| Clavileño, First of the Blessed | beyond | partial | partial | regex |  | 1 |
| Cloud, Ex-SOLDIER | beyond | partial | partial | forge | yes | 2 |
| Davros, Dalek Creator | beyond | parsed | partial | forge | yes | 1 |
| Disa the Restless | beyond | vanilla | vanilla | none |  | 2 |
| Doctor Doom, King of Latveria | beyond | vanilla | partial | forge | yes | 2 |
| Felothar the Steadfast | beyond | partial | partial | forge | yes | 3 |
| Frodo, Adventurous Hobbit | beyond | parsed | partial | forge | yes | 1 |
| Galadriel, Elven-Queen | beyond | parsed | parsed | regex |  | 0 |
| Hazel of the Rootbloom | beyond | partial | partial | forge |  | 2 |
| Inspirit, Flagship Vessel | beyond | partial | partial | regex |  | 3 |
| Invisible Woman | beyond | partial | partial | forge | yes | 1 |
| Kaust, Eyes of the Glade | beyond | vanilla | partial | forge | yes | 2 |
| Killian, Decisive Mentor | beyond | vanilla | partial | forge | yes | 2 |
| Nelly Borca, Impulsive Accuser | beyond | vanilla | vanilla | none |  | 2 |
| Neyali, Suns' Vanguard | beyond | partial | parsed | forge | yes | 0 |
| Pantlaza, Sun-Favored | beyond | vanilla | vanilla | none |  | 1 |
| Saheeli, Radiant Creator | beyond | vanilla | partial | forge | yes | 1 |
| Satya, Aetherflux Genius | beyond | vanilla | partial | forge | yes | 1 |
| Sauron, Lord of the Rings | beyond | partial | partial | forge | yes | 2 |
| Shiko and Narset, Unified | beyond | parsed | partial | forge | yes | 1 |
| Sliver Gravemother | beyond | vanilla | vanilla | none |  | 3 |
| Stella Lee, Wild Card | beyond | partial | partial | forge | yes | 1 |
| Terra, Herald of Hope | beyond | vanilla | partial | forge | yes | 1 |
| The Tenth Doctor | beyond | vanilla | vanilla | none |  | 2 |
| The Thirteenth Doctor | beyond | partial | partial | forge | yes | 2 |
| The Wise Mothman | beyond | vanilla | vanilla | none |  | 2 |
| Tidus, Yuna's Guardian | beyond | partial | partial | forge | yes | 2 |
| Ulalek, Fused Atrocity | beyond | vanilla | vanilla | none |  | 1 |
| Valgavoth, Harrower of Souls | beyond | vanilla | vanilla | none |  | 1 |
| Zimone, Mystery Unraveler | beyond | vanilla | vanilla | none |  | 1 |
| Zurgo Stormrender | beyond | vanilla | vanilla | none |  | 2 |
| Admiral Brass, Unsinkable | step1 | vanilla | partial | forge | yes | 1 |
| Aminatou, Veil Piercer | step1 | vanilla | partial | forge |  | 1 |
| Auntie Ool, Cursewretch | step1 | vanilla | vanilla | none |  | 1 |
| Bello, Bard of the Brambles | step1 | vanilla | vanilla | none |  | 1 |
| Dina, Essence Brewer | step1 | partial | partial | forge | yes | 1 |
| Eshki, Temur's Roar | step1 | parsed | parsed | forge | yes | 0 |
| Gimbal, Gremlin Prodigy | step1 | partial | partial | forge | yes | 1 |
| Gonti, Canny Acquisitor | step1 | vanilla | vanilla | none |  | 2 |
| Hakbal of the Surging Soul | step1 | partial | partial | forge |  | 2 |
| Ixhel, Scion of Atraxa | step1 | partial | partial | regex |  | 1 |
| Jace, Multiverse Architect | step1 | partial | partial | forge |  | 4 |
| Kasla, the Broken Halo | step1 | parsed | partial | forge | yes | 1 |
| Mirko, Obsessive Theorist | step1 | vanilla | vanilla | none |  | 2 |
| Morska, Undersea Sleuth | step1 | parsed | parsed | forge |  | 0 |
| Ms. Bumbleflower | step1 | parsed | partial | forge | yes | 1 |
| Olivia, Opulent Outlaw | step1 | parsed | parsed | forge | yes | 0 |
| Rootha, Mastering the Moment | step1 | partial | partial | forge | yes | 1 |
| Sarah Jane Smith | step1 | parsed | partial | forge | yes | 1 |
| Sidar Jabari of Zhalfir | step1 | partial | partial | forge | yes | 2 |
| Temmet, Naktamun's Will | step1 | parsed | parsed | forge |  | 0 |
| The Fourth Doctor | step1 | vanilla | partial | forge | yes | 1 |
| Winter, Cynical Opportunist | step1 | vanilla | partial | forge | yes | 1 |
| Y'shtola, Night's Blessed | step1 | parsed | partial | forge | yes | 1 |
| Yasmin Khan | step1 | parsed | parsed | forge | yes | 0 |
| Zimone, Infinite Analyst | step1 | partial | partial | forge | yes | 2 |
| Éowyn, Shieldmaiden | step1 | parsed | parsed | forge | yes | 0 |
| Captain America, Team Leader | today | vanilla | parsed | forge | yes | 0 |
| Commodore Guff | today | partial | partial | forge | yes | 2 |
| Dogmeat, Ever Loyal | today | vanilla | partial | forge | yes | 2 |
| Dr. Madison Li | today | partial | partial | forge | yes | 1 |
| Ellivere of the Wild Court | today | partial | partial | forge | yes | 2 |
| Hearthhull, the Worldseed | today | partial | partial | regex |  | 3 |
| Heroes in a Half Shell | today | vanilla | parsed | forge | yes | 0 |
| Omo, Queen of Vesuva | today | vanilla | partial | forge | yes | 2 |
| Quintorius, History Chaser | today | partial | partial | forge | yes | 3 |
| Rose Tyler | today | partial | partial | forge | yes | 1 |
| Sam, Loyal Attendant | today | vanilla | parsed | forge | yes | 0 |
| T'Challa, the Black Panther | today | partial | partial | forge | yes | 2 |
| Tegwyll, Duke of Splendor | today | parsed | parsed | forge | yes | 0 |
| Teval, the Balanced Scale | today | vanilla | partial | forge | yes | 2 |
| Yuma, Proud Protector | today | partial | partial | forge | yes | 1 |
| Zhulodok, Void Gorger | today | vanilla | vanilla | none |  | 1 |
| Zinnia, Valley's Voice | today | partial | partial | forge |  | 2 |

## Per deck

| deck | cards | parsed (regex -> Forge) | unmodelled (regex -> Forge) | play changed | lines Forge / regex / unread |
|---|---|---|---|---|---|
| Corrupting Influence | 61 | 25 -> 24 | 6 -> 6 | 13 | 40 / 26 / 46 |
| Rebellion Rising | 61 | 36 -> 33 | 1 -> 1 | 17 | 69 / 25 / 38 |
| Call for Backup | 61 | 17 -> 21 | 7 -> 6 | 16 | 49 / 24 / 54 |
| Cavalry Charge | 60 | 39 -> 37 | 2 -> 2 | 14 | 62 / 28 / 26 |
| Divine Convocation | 60 | 26 -> 29 | 5 -> 3 | 11 | 52 / 34 / 40 |
| Growing Threat | 61 | 33 -> 32 | 3 -> 3 | 16 | 62 / 20 / 33 |
| Tinker Time | 61 | 23 -> 22 | 9 -> 4 | 22 | 62 / 15 / 47 |
| Elven Council | 61 | 25 -> 26 | 3 -> 3 | 14 | 54 / 17 / 41 |
| Food and Fellowship | 60 | 23 -> 31 | 3 -> 1 | 30 | 67 / 19 / 39 |
| Riders of Rohan | 61 | 26 -> 25 | 3 -> 2 | 20 | 64 / 20 / 43 |
| The Hosts of Mordor | 61 | 23 -> 16 | 8 -> 4 | 15 | 57 / 14 / 59 |
| Eldrazi Unbound | 61 | 26 -> 27 | 6 -> 3 | 14 | 59 / 27 / 49 |
| Enduring Enchantments | 62 | 27 -> 34 | 7 -> 5 | 16 | 60 / 18 / 46 |
| Planeswalker Party | 61 | 16 -> 16 | 15 -> 12 | 13 | 44 / 13 / 74 |
| Sliver Swarm | 62 | 25 -> 25 | 3 -> 1 | 6 | 33 / 13 / 40 |
| Fae Dominion | 60 | 23 -> 28 | 8 -> 4 | 15 | 53 / 44 / 35 |
| Virtue and Valor | 60 | 22 -> 22 | 6 -> 6 | 12 | 48 / 34 / 53 |
| Blast from the Past | 62 | 18 -> 18 | 13 -> 10 | 15 | 48 / 29 / 64 |
| Masters of Evil | 62 | 19 -> 12 | 16 -> 14 | 17 | 49 / 15 / 70 |
| Paradox Power | 62 | 14 -> 10 | 11 -> 10 | 14 | 43 / 15 / 84 |
| Timey-Wimey | 61 | 11 -> 7 | 15 -> 9 | 16 | 42 / 17 / 90 |
| Ahoy Mateys | 62 | 27 -> 22 | 2 -> 1 | 17 | 54 / 29 / 51 |
| Blood Rites | 62 | 33 -> 34 | 6 -> 5 | 13 | 61 / 28 / 35 |
| Explorers of the Deep | 63 | 19 -> 22 | 7 -> 5 | 17 | 50 / 21 / 57 |
| Veloci-Ramp-Tor | 60 | 24 -> 21 | 4 -> 2 | 16 | 54 / 17 / 47 |
| Blame Game | 62 | 14 -> 16 | 14 -> 10 | 14 | 44 / 23 / 60 |
| Deadly Disguise | 62 | 14 -> 13 | 8 -> 6 | 7 | 31 / 24 / 89 |
| Deep Clue Sea | 62 | 23 -> 24 | 5 -> 3 | 24 | 74 / 22 / 46 |
| Revenant Recon | 62 | 20 -> 19 | 13 -> 7 | 9 | 53 / 22 / 57 |
| Hail, Caesar | 63 | 22 -> 18 | 4 -> 3 | 23 | 63 / 13 / 64 |
| Mutant Menace | 60 | 16 -> 10 | 9 -> 9 | 10 | 37 / 26 / 72 |
| Science! | 62 | 19 -> 20 | 14 -> 10 | 27 | 68 / 17 / 57 |
| Scrappy Survivors | 61 | 15 -> 14 | 11 -> 11 | 15 | 50 / 36 / 60 |
| Desert Bloom | 59 | 18 -> 23 | 5 -> 2 | 22 | 47 / 17 / 59 |
| Grand Larceny | 61 | 21 -> 20 | 10 -> 8 | 12 | 32 / 29 / 54 |
| Most Wanted | 62 | 19 -> 18 | 6 -> 3 | 22 | 53 / 27 / 52 |
| Quick Draw | 61 | 21 -> 20 | 12 -> 7 | 15 | 53 / 14 / 55 |
| Creative Energy | 61 | 17 -> 19 | 8 -> 1 | 38 | 89 / 16 / 57 |
| Eldrazi Incursion | 61 | 23 -> 21 | 2 -> 1 | 19 | 67 / 34 / 55 |
| Graveyard Overdrive | 60 | 20 -> 18 | 6 -> 2 | 19 | 54 / 27 / 55 |
| Tricky Terrain | 55 | 22 -> 22 | 12 -> 5 | 16 | 45 / 13 / 43 |
| Animated Army | 61 | 26 -> 26 | 6 -> 4 | 8 | 58 / 14 / 50 |
| Family Matters | 61 | 32 -> 29 | 3 -> 2 | 15 | 62 / 20 / 41 |
| Peace Offering | 61 | 17 -> 19 | 3 -> 3 | 18 | 50 / 23 / 60 |
| Squirreled Away | 61 | 24 -> 25 | 3 -> 2 | 20 | 71 / 20 / 54 |
| Death Toll | 61 | 21 -> 19 | 10 -> 2 | 28 | 65 / 12 / 55 |
| Endless Punishment | 61 | 26 -> 25 | 2 -> 2 | 18 | 50 / 19 / 49 |
| Jump Scare! | 61 | 20 -> 20 | 12 -> 7 | 12 | 39 / 17 / 59 |
| Miracle Worker | 62 | 22 -> 21 | 12 -> 9 | 14 | 48 / 13 / 54 |
| Eternal Might | 60 | 25 -> 23 | 3 -> 2 | 12 | 55 / 14 / 48 |
| Living Energy | 61 | 26 -> 29 | 7 -> 3 | 27 | 84 / 14 / 38 |
| Abzan Armor | 61 | 27 -> 26 | 5 -> 3 | 16 | 51 / 27 / 47 |
| Jeskai Striker | 62 | 26 -> 22 | 8 -> 4 | 15 | 58 / 13 / 52 |
| Mardu Surge | 62 | 31 -> 29 | 3 -> 2 | 14 | 62 / 21 / 36 |
| Sultai Arisen | 62 | 21 -> 22 | 9 -> 6 | 21 | 51 / 18 / 61 |
| Temur Roar | 62 | 22 -> 23 | 3 -> 3 | 17 | 54 / 34 / 49 |
| Counter Blitz (FINAL FANTASY X) | 62 | 17 -> 15 | 9 -> 7 | 18 | 46 / 20 / 68 |
| Limit Break (FINAL FANTASY VII) | 62 | 23 -> 22 | 6 -> 3 | 17 | 55 / 38 / 56 |
| Revival Trance (FINAL FANTASY VI) | 62 | 25 -> 19 | 6 -> 4 | 22 | 52 / 20 / 57 |
| Scions & Spellcraft (FINAL FANTASY XIV) | 62 | 21 -> 24 | 4 -> 3 | 23 | 68 / 31 / 49 |
| Counter Intelligence | 59 | 16 -> 20 | 10 -> 5 | 22 | 59 / 17 / 52 |
| World Shaper | 57 | 19 -> 24 | 2 -> 1 | 23 | 57 / 15 / 52 |
| Blight Curse | 60 | 17 -> 14 | 10 -> 7 | 19 | 49 / 10 / 70 |
| Dance of the Elements | 59 | 17 -> 20 | 5 -> 2 | 12 | 51 / 24 / 50 |
| Turtle Power! | 60 | 18 -> 20 | 7 -> 1 | 18 | 55 / 29 / 56 |
| Lorehold Spirit | 62 | 17 -> 14 | 6 -> 4 | 13 | 46 / 26 / 62 |
| Prismari Artistry | 61 | 19 -> 17 | 11 -> 5 | 11 | 54 / 21 / 56 |
| Quandrix Unlimited | 62 | 23 -> 15 | 10 -> 7 | 30 | 53 / 24 / 61 |
| Silverquill Influence | 62 | 19 -> 14 | 11 -> 8 | 17 | 53 / 33 / 63 |
| Witherbloom Pestilence | 62 | 24 -> 30 | 1 -> 0 | 31 | 76 / 20 / 42 |
| Avengers Assemble | 61 | 26 -> 20 | 4 -> 3 | 11 | 54 / 38 / 51 |
| Doom Prevails | 62 | 19 -> 14 | 6 -> 6 | 14 | 49 / 23 / 63 |
| The Fantastic Four | 62 | 18 -> 17 | 13 -> 12 | 17 | 45 / 25 / 62 |
| Wakanda Forever | 61 | 24 -> 18 | 7 -> 5 | 19 | 66 / 18 / 55 |
| Multiverse Reforged | 60 | 28 -> 17 | 5 -> 2 | 12 | 64 / 17 / 53 |

## The unread list (precon pool)

2309 pool cards keep at least one unread line under both readers (or read nothing at all): `data/user/reader_unread.json` holds them with their lines.

## The whole Commander-legal pool: 30986 nonland cards (against a five-color identity)

| quality | regex alone | Forge + regex |
|---|---|---|
| parsed | 9167 (29.6%) | 9843 (31.8%) |
| partial | 7520 (24.3%) | 11523 (37.2%) |
| vanilla | 8935 (28.8%) | 6212 (20.0%) |
| unmodelled | 5364 (17.3%) | 3408 (11.0%) |

Read: 25622 (82.7%) -> 27578 (89.0%). Cards whose play changed: **9194 (29.7%)**. Who read them: both 873, forge 17498, none 11243, regex 1372. Cards with no Forge script: 37. Cards with an unread line under both readers: **21143** (`data/user/reader_unread_all.json`, the later Claude pass's input).

