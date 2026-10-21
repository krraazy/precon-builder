# The Forge reader, measured: lines read and cards whose play changed (2026-10-21)

Written by `scripts/reader_report.py` (spec docs/superpowers/specs/2026-10-21-forge-reader-design.md section 11). Readers compared: the regex alone against Forge first, the regex second (`simcards.READERS`). Forge pin `7ba2ebbc29d545500534131f2fe74d9936036a31`, FORGE_VERSION 3, PARSER_VERSION 4. Numbers only: no Forge text.

## The pool: 3111 distinct nonland cards of the 75 modern precons

| quality | 2026-10-20 measurement | regex alone (now) | Forge + regex |
|---|---|---|---|
| parsed | 25.3% | 790 (25.4%) | 862 (27.7%) |
| partial | 35.6% | 1104 (35.5%) | 1500 (48.2%) |
| vanilla | 26.2% | 815 (26.2%) | 519 (16.7%) |
| unmodelled | 12.9% | 402 (12.9%) | 230 (7.4%) |

Read (parsed, partial or vanilla): 2709 (87.1%) -> 2881 (92.6%). Cards whose play changed (the ability multiset differs, role defaults and noops excluded): **1067 (34.3%)**. Cards parsed only because every remaining line is a noop (scry, surveil, an opponent's life gain): 10. Who read the cards: both 111, forge 2001, none 823, regex 176.

Oracle lines (nonland cards, front faces): Forge owned 2709, the regex alone read 1254, listed unread (nothing read, or read only in part) 3064.

## The 79 commanders

Tiers from the 2026-10-21 addendum (today / step1 / beyond: tests/fixtures/forge_tiers_2026-10-21.json).

| tier | commanders | Forge read at least one line | play changed | parsed before | parsed after |
|---|---|---|---|---|---|
| today | 17 | 15 | 14 | 1 | 7 |
| step1 | 26 | 21 | 16 | 10 | 7 |
| beyond | 36 | 21 | 19 | 4 | 4 |
| all | 79 | 57 | 49 | 15 | 18 |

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
| Disa the Restless | beyond | vanilla | partial | forge | yes | 1 |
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
| Sauron, Lord of the Rings | beyond | partial | partial | forge | yes | 1 |
| Shiko and Narset, Unified | beyond | parsed | partial | forge | yes | 1 |
| Sliver Gravemother | beyond | vanilla | vanilla | none |  | 3 |
| Stella Lee, Wild Card | beyond | partial | partial | forge | yes | 1 |
| Terra, Herald of Hope | beyond | vanilla | parsed | forge | yes | 0 |
| The Tenth Doctor | beyond | vanilla | vanilla | none |  | 2 |
| The Thirteenth Doctor | beyond | partial | partial | forge | yes | 2 |
| The Wise Mothman | beyond | vanilla | vanilla | none |  | 2 |
| Tidus, Yuna's Guardian | beyond | partial | partial | forge | yes | 2 |
| Ulalek, Fused Atrocity | beyond | vanilla | vanilla | none |  | 1 |
| Valgavoth, Harrower of Souls | beyond | vanilla | vanilla | none |  | 1 |
| Zimone, Mystery Unraveler | beyond | vanilla | vanilla | none |  | 1 |
| Zurgo Stormrender | beyond | vanilla | vanilla | none |  | 2 |
| Admiral Brass, Unsinkable | step1 | vanilla | parsed | forge | yes | 0 |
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
| Sidar Jabari of Zhalfir | step1 | partial | partial | forge | yes | 1 |
| Temmet, Naktamun's Will | step1 | parsed | parsed | forge |  | 0 |
| The Fourth Doctor | step1 | vanilla | partial | forge | yes | 1 |
| Winter, Cynical Opportunist | step1 | vanilla | partial | forge | yes | 1 |
| Y'shtola, Night's Blessed | step1 | parsed | partial | forge | yes | 1 |
| Yasmin Khan | step1 | parsed | parsed | forge | yes | 0 |
| Zimone, Infinite Analyst | step1 | partial | partial | forge | yes | 2 |
| Éowyn, Shieldmaiden | step1 | parsed | parsed | forge | yes | 0 |
| Captain America, Team Leader | today | vanilla | parsed | forge | yes | 0 |
| Commodore Guff | today | partial | partial | forge | yes | 2 |
| Dogmeat, Ever Loyal | today | vanilla | partial | forge | yes | 1 |
| Dr. Madison Li | today | partial | parsed | forge | yes | 0 |
| Ellivere of the Wild Court | today | partial | partial | forge | yes | 2 |
| Hearthhull, the Worldseed | today | partial | partial | regex |  | 3 |
| Heroes in a Half Shell | today | vanilla | parsed | forge | yes | 0 |
| Omo, Queen of Vesuva | today | vanilla | partial | forge | yes | 2 |
| Quintorius, History Chaser | today | partial | partial | forge | yes | 2 |
| Rose Tyler | today | partial | partial | forge | yes | 1 |
| Sam, Loyal Attendant | today | vanilla | parsed | forge | yes | 0 |
| T'Challa, the Black Panther | today | partial | partial | forge | yes | 2 |
| Tegwyll, Duke of Splendor | today | parsed | parsed | forge | yes | 0 |
| Teval, the Balanced Scale | today | vanilla | parsed | forge | yes | 0 |
| Yuma, Proud Protector | today | partial | parsed | forge | yes | 0 |
| Zhulodok, Void Gorger | today | vanilla | vanilla | none |  | 1 |
| Zinnia, Valley's Voice | today | partial | partial | forge |  | 2 |

## Per deck

| deck | cards | parsed (regex -> Forge) | unmodelled (regex -> Forge) | play changed | lines Forge / regex / unread |
|---|---|---|---|---|---|
| Corrupting Influence | 61 | 25 -> 24 | 6 -> 3 | 17 | 44 / 25 / 46 |
| Rebellion Rising | 61 | 36 -> 33 | 1 -> 1 | 17 | 70 / 25 / 37 |
| Call for Backup | 61 | 17 -> 21 | 7 -> 5 | 16 | 50 / 24 / 53 |
| Cavalry Charge | 60 | 39 -> 37 | 2 -> 2 | 14 | 62 / 28 / 26 |
| Divine Convocation | 60 | 26 -> 29 | 5 -> 3 | 11 | 52 / 34 / 40 |
| Growing Threat | 61 | 33 -> 33 | 3 -> 2 | 20 | 66 / 19 / 32 |
| Tinker Time | 61 | 23 -> 22 | 9 -> 4 | 22 | 62 / 15 / 47 |
| Elven Council | 61 | 25 -> 26 | 3 -> 2 | 15 | 55 / 17 / 41 |
| Food and Fellowship | 60 | 23 -> 33 | 3 -> 1 | 31 | 68 / 19 / 37 |
| Riders of Rohan | 61 | 26 -> 25 | 3 -> 2 | 21 | 65 / 20 / 42 |
| The Hosts of Mordor | 61 | 23 -> 17 | 8 -> 4 | 15 | 58 / 14 / 57 |
| Eldrazi Unbound | 61 | 26 -> 27 | 6 -> 3 | 16 | 61 / 27 / 47 |
| Enduring Enchantments | 62 | 27 -> 35 | 7 -> 4 | 17 | 62 / 18 / 44 |
| Planeswalker Party | 61 | 16 -> 16 | 15 -> 12 | 14 | 45 / 13 / 73 |
| Sliver Swarm | 62 | 25 -> 25 | 3 -> 1 | 6 | 33 / 13 / 40 |
| Fae Dominion | 60 | 23 -> 29 | 8 -> 3 | 17 | 55 / 43 / 34 |
| Virtue and Valor | 60 | 22 -> 25 | 6 -> 4 | 15 | 51 / 34 / 50 |
| Blast from the Past | 62 | 18 -> 18 | 13 -> 10 | 16 | 49 / 28 / 64 |
| Masters of Evil | 62 | 19 -> 12 | 16 -> 14 | 18 | 51 / 14 / 70 |
| Paradox Power | 62 | 14 -> 10 | 11 -> 10 | 14 | 43 / 16 / 83 |
| Timey-Wimey | 61 | 11 -> 7 | 15 -> 9 | 16 | 42 / 17 / 90 |
| Ahoy Mateys | 62 | 27 -> 23 | 2 -> 1 | 17 | 57 / 28 / 49 |
| Blood Rites | 62 | 33 -> 36 | 6 -> 5 | 15 | 63 / 28 / 33 |
| Explorers of the Deep | 63 | 19 -> 22 | 7 -> 4 | 18 | 51 / 21 / 57 |
| Veloci-Ramp-Tor | 60 | 24 -> 23 | 4 -> 1 | 18 | 56 / 17 / 45 |
| Blame Game | 62 | 14 -> 17 | 14 -> 8 | 18 | 48 / 22 / 59 |
| Deadly Disguise | 62 | 14 -> 14 | 8 -> 6 | 9 | 33 / 24 / 87 |
| Deep Clue Sea | 62 | 23 -> 24 | 5 -> 3 | 21 | 74 / 22 / 47 |
| Revenant Recon | 62 | 20 -> 19 | 13 -> 6 | 11 | 55 / 21 / 57 |
| Hail, Caesar | 63 | 22 -> 18 | 4 -> 3 | 24 | 65 / 12 / 63 |
| Mutant Menace | 60 | 16 -> 12 | 9 -> 9 | 12 | 39 / 26 / 70 |
| Science! | 62 | 19 -> 20 | 14 -> 10 | 28 | 70 / 17 / 55 |
| Scrappy Survivors | 61 | 15 -> 16 | 11 -> 11 | 18 | 54 / 34 / 58 |
| Desert Bloom | 59 | 18 -> 27 | 5 -> 1 | 30 | 54 / 17 / 50 |
| Grand Larceny | 61 | 21 -> 20 | 10 -> 8 | 12 | 33 / 29 / 54 |
| Most Wanted | 62 | 19 -> 21 | 6 -> 2 | 25 | 58 / 27 / 47 |
| Quick Draw | 61 | 21 -> 20 | 12 -> 5 | 15 | 55 / 14 / 55 |
| Creative Energy | 61 | 17 -> 19 | 8 -> 1 | 38 | 89 / 16 / 56 |
| Eldrazi Incursion | 61 | 23 -> 22 | 2 -> 1 | 20 | 68 / 34 / 53 |
| Graveyard Overdrive | 60 | 20 -> 23 | 6 -> 2 | 23 | 59 / 27 / 49 |
| Tricky Terrain | 55 | 22 -> 23 | 12 -> 5 | 19 | 46 / 12 / 41 |
| Animated Army | 61 | 26 -> 26 | 6 -> 4 | 8 | 58 / 14 / 50 |
| Family Matters | 61 | 32 -> 30 | 3 -> 2 | 17 | 64 / 19 / 40 |
| Peace Offering | 61 | 17 -> 19 | 3 -> 2 | 19 | 51 / 23 / 59 |
| Squirreled Away | 61 | 24 -> 26 | 3 -> 2 | 20 | 71 / 22 / 52 |
| Death Toll | 61 | 21 -> 25 | 10 -> 2 | 32 | 70 / 14 / 47 |
| Endless Punishment | 61 | 26 -> 25 | 2 -> 2 | 18 | 50 / 19 / 49 |
| Jump Scare! | 61 | 20 -> 21 | 12 -> 7 | 13 | 40 / 17 / 58 |
| Miracle Worker | 62 | 22 -> 22 | 12 -> 8 | 17 | 52 / 12 / 52 |
| Eternal Might | 60 | 25 -> 26 | 3 -> 1 | 13 | 59 / 14 / 45 |
| Living Energy | 61 | 26 -> 29 | 7 -> 3 | 27 | 85 / 14 / 37 |
| Abzan Armor | 61 | 27 -> 26 | 5 -> 1 | 17 | 54 / 27 / 46 |
| Jeskai Striker | 62 | 26 -> 22 | 8 -> 4 | 15 | 58 / 13 / 52 |
| Mardu Surge | 62 | 31 -> 30 | 3 -> 2 | 15 | 63 / 21 / 35 |
| Sultai Arisen | 62 | 21 -> 29 | 9 -> 2 | 30 | 64 / 19 / 47 |
| Temur Roar | 62 | 22 -> 23 | 3 -> 3 | 17 | 54 / 34 / 49 |
| Counter Blitz (FINAL FANTASY X) | 62 | 17 -> 15 | 9 -> 7 | 20 | 48 / 19 / 67 |
| Limit Break (FINAL FANTASY VII) | 62 | 23 -> 26 | 6 -> 2 | 20 | 60 / 38 / 51 |
| Revival Trance (FINAL FANTASY VI) | 62 | 25 -> 24 | 6 -> 2 | 29 | 59 / 20 / 49 |
| Scions & Spellcraft (FINAL FANTASY XIV) | 62 | 21 -> 24 | 4 -> 3 | 23 | 68 / 31 / 49 |
| Counter Intelligence | 59 | 16 -> 20 | 10 -> 5 | 22 | 60 / 17 / 51 |
| World Shaper | 57 | 19 -> 25 | 2 -> 1 | 24 | 59 / 16 / 49 |
| Blight Curse | 60 | 17 -> 16 | 10 -> 6 | 23 | 54 / 9 / 68 |
| Dance of the Elements | 59 | 17 -> 20 | 5 -> 2 | 13 | 52 / 24 / 49 |
| Turtle Power! | 60 | 18 -> 20 | 7 -> 1 | 18 | 55 / 29 / 56 |
| Lorehold Spirit | 62 | 17 -> 16 | 6 -> 3 | 22 | 56 / 26 / 55 |
| Prismari Artistry | 61 | 19 -> 17 | 11 -> 5 | 11 | 55 / 21 / 56 |
| Quandrix Unlimited | 62 | 23 -> 15 | 10 -> 7 | 30 | 53 / 24 / 61 |
| Silverquill Influence | 62 | 19 -> 16 | 11 -> 6 | 20 | 57 / 30 / 61 |
| Witherbloom Pestilence | 62 | 24 -> 35 | 1 -> 0 | 35 | 78 / 23 / 37 |
| Avengers Assemble | 61 | 26 -> 20 | 4 -> 1 | 14 | 57 / 37 / 50 |
| Doom Prevails | 62 | 19 -> 15 | 6 -> 5 | 15 | 51 / 23 / 62 |
| The Fantastic Four | 62 | 18 -> 17 | 13 -> 12 | 18 | 47 / 24 / 60 |
| Wakanda Forever | 61 | 24 -> 20 | 7 -> 3 | 23 | 70 / 18 / 51 |
| Multiverse Reforged | 60 | 28 -> 17 | 5 -> 2 | 12 | 64 / 17 / 53 |

## The unread list (precon pool)

2249 pool cards keep at least one unread line under both readers (or read nothing at all): `data/user/reader_unread.json` holds them with their lines.

## The whole Commander-legal pool: 30986 nonland cards (against a five-color identity)

| quality | regex alone | Forge + regex |
|---|---|---|
| parsed | 9167 (29.6%) | 10471 (33.8%) |
| partial | 7520 (24.3%) | 11579 (37.4%) |
| vanilla | 8935 (28.8%) | 5842 (18.9%) |
| unmodelled | 5364 (17.3%) | 3094 (10.0%) |

Read: 25622 (82.7%) -> 27892 (90.0%). Cards whose play changed: **9972 (32.2%)**. Who read them: both 862, forge 18214, none 10549, regex 1361. Cards with no Forge script: 37. Cards with an unread line under both readers: **20515** (`data/user/reader_unread_all.json`, the later Claude pass's input).

