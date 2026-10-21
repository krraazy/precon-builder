# Playtest bots that play Magic: how to make the pilots play the cards, get smarter, and what to build next

Research report, 2026-10-20. Based on five desk-research notes written the same day (rules engines; a smarter pilot;
LLM pilots; reading the cards; data and measurement) plus one local, read-only measurement of `pcb/simcards.py` on
WotC's 75 modern precons and the whole Commander pool (scratch scripts `measure_parser.py`, `other_bucket.py`,
`forge_stats.py`, never committed). Nothing in this report is built. Sources are cited inline; every effort, time
and cost figure is an estimate and is marked `[INFERRED]`.

**The question.** The owner's words: "the simulator doesn't know how to play Magic or the cards; we need to train
the bots to actually play the cards and get smarter as they play. Come up with ideas on how to make the
best-playing bots to test the decks." This report answers three things: what would make the bots play the cards,
what would make them get smarter as they play, and which path the project should build next.

**The rules this report obeys.** No AI scores, judges or grades deck quality (retired 2026-10-15). Colt is the only
judge. Decks are tested on the server. A bot that plays a game is not a judge, and the line between the two is
this, taken from the LLM-pilots note and tightened by the other four:

> An AI (a language model, or a fitted model) may say what a card does, in the simulator's own schema; may say
> how a competent pilot plays it (when to cast, what to target, what to hold, how to block); and may choose a move
> inside a game. It may never read or write a number, label, verdict or ranking about a deck, about a card's
> quality, or about a game's outcome, and never explain or recommend a change to a deck. Every deck-level number
> (pass share, holes, swaps) is code counting the outcomes of seeded games.

Tightened: (1) nothing a language model emits enters the game loop at play time; its output is offline data,
cached by content hash and versioned, like `data/cache/designer/` (the replay invariant demands it, see section
(c)). (2) A per-card number in a script (`value: 7`, `priority: 0.8`) is a card grade and is forbidden; a script
carries declarative facts (role, timing, "hold for a flyer") and code turns them into order. (3) A fitted scorer's
output is used only to pick the pilot's own move; it is never shown, stored or compared as a deck number. (4) When
two readers disagree about a card, a unit test or the owner decides, never a model. (5) A refused or failed
generation falls back to the regex reader's reading and is logged; it is never silently dropped and never guessed.

The short answer, up front: no path makes a bot "learn Magic" from scratch, and the bots can only play what the
card reader compiles, so the pilot is capped by the reader and the reader by the engine. The cheapest measured
gains are hand-written pilot rules that Forge already codifies (weeks, no speed cost), measured on seat-swapped
mirror pods (the only pilot-only measure, and cheap at 4 ms a game). "Gets smarter as it plays" is a per-card
statistics table and a fitted threat scorer, refitted between calibration runs and frozen during them. Playing
the cards means growing the engine bucket by bucket (conditions, counters, exile, costs, recursion, copies) and
then letting a language model write per-card scripts once, offline, into the simulator's own schema, validated
by code and reviewed by the owner. Forge cannot be the loop's engine; it can be an overnight referee, and that is
already planned (spec section 20, Task 8b).

---

## Where the simulator stands today

### The engine in five lines

1. `pcb/playtest.py` plays seeded four-player games: my deck in one seat, three of WotC's 75 modern precons drawn
   per game from the seed, every seat piloted by the same code (attack the seat closest to dying by the damage
   that connects under its blocks, join when the exchange is even, greedy blocks, held removal and wipes on
   Playgroup's timing curves, the table concedes to a seat three swings from clearing it; I can die)
   `[VERIFIED: pcb/playtest.py docstring]`.
2. What it cannot play, by its own docstring: the stack and instant-speed tricks (held cards answer only removal
   and wipes), politics, sacrifice and other non-mana costs (skipped), copies, theft, recursion, tutors, loyalty,
   exact conditions (a conditional trigger fires half the time, a conditional static holds from turn 6: hypotheses
   in `data/playtest.json`), and more than one "chosen type" `[VERIFIED: pcb/playtest.py docstring lines 55-60]`.
   There is no alternate-win concept at all, so even a read "you win the game" line does nothing
   `[VERIFIED: pcb/simcards.py docstring; measured locally, other_bucket.py]`.
3. The pilots are fixed heuristics; the one fitted number, kappa, is held at 1.0 by symmetry, not fitted
   `[VERIFIED: scripts/calibrate_playtest.py docstring]`.
4. Speed: about 4 ms a game, about 450,000 games in 20 minutes of one core's CPU (the brief's figures). One note
   (data and measurement) quotes 0.44 s a game by dividing the calibration's 1,153 s by 66 x 40 = 2,640 games; that
   divisor is the old base-game count, while the calibration plays references at 1,000 games a deck plus paired
   certification games per hole, hundreds of thousands in all `[VERIFIED: scripts/calibrate_playtest.py
   docstring, FIT_SEEDS / CERT_GAMES]`. So 4 ms is the figure to trust, and that note's battery cost ("about 40
   minutes") is roughly 100x too pessimistic `[INFERRED: 450,000 games / 1,153 s = 2.6 ms a game]`.
5. Determinism: the library is a permutation of deck positions, seeded, with no tie broken by name, so a swap that
   puts a new card at the cut card's position leaves every game identical until that card is drawn
   `[VERIFIED: pcb/playtest.py docstring, "Randomness"]`. This is what makes the paired swap comparisons in
   `pcb/reslot.py` affordable, and it is the invariant every option below is judged against.

### What the parser reads, measured

The measurement compiled every distinct nonland card of the 75 modern precons (3,111 cards) and of the whole
Commander-legal pool (30,986 cards) and read the quality label `simcards.py` assigns
`[VERIFIED: measured locally, measure_parser.py]`.

| Pool | Cards | Parsed | Partial | Vanilla | Unmodelled | Read (parsed + partial + vanilla) |
|---|---|---|---|---|---|---|
| WotC 75 precons, pooled | 3,111 | 786 (25.3%) | 1,108 (35.6%) | 815 (26.2%) | 402 (12.9%) | 2,709 (87.1%) |
| Whole Commander pool | 30,986 | 9,159 (29.6%) | 7,528 (24.3%) | 8,935 (28.8%) | 5,364 (17.3%) | 82.7% |

Per deck (75 decks): read share p10 / p50 / p90 = 79.0 / 90.0 / 95.2%, which reproduces the spec's 79 / 90 / 96;
fully-parsed share p50 = 35.5% (min 18.0% Timey-Wimey, max 65.0% Cavalry Charge). Seven decks read under 80% and
the calibration already leaves them out as the deck under test `[VERIFIED: measured locally; scripts/calibrate_playtest.py step 1]`.

By kind, the gap is first a creature problem: 815 of 1,768 creatures (46.1%) are played as plain bodies with their
text ignored, and the label counts them as "read". Instants and sorceries are 29.8% unmodelled, enchantments 36.9%,
artifacts 18.8% `[VERIFIED: measured locally]`.

The commanders matter most for "the bots actually play the cards": of the 79 commanders across 75 decks, 14 are
fully parsed, 31 partial, 34 vanilla, so 65 have unread lines `[VERIFIED: measured locally]`. The engine plays Sam,
Loyal Attendant without its Food, Admiral Brass without its mill or Pirate reanimation, Pantlaza without discover,
Hakbal without explore, and both Doctors of Timey-Wimey as vanilla bodies. The 80% deck gate does not catch this,
because the commander is one card `[INFERRED from the list]`.

Unread lines: 3,360 on 2,325 cards (74.7% of the pool has at least one). Buckets (a line can fall in several;
"solo" = cards whose every unread line is in the bucket, so reading the bucket alone makes the card fully parsed)
`[VERIFIED: measured locally]`:

| Bucket | Lines | Cards with any | Solo | What it is |
|---|---|---|---|---|
| other (no pattern) | 669 | 598 | 360 | 212 unique sentences on 203 cards, plus ordinary ETB (57), attack (52), activated (59), "you may" (42) lines the 21-effect vocabulary lacks |
| for each / equal to / X | 608 | 570 | 359 | amounts the reader cannot count |
| keyword actions (crew, flashback, cycling, morph, kicker, suspend...) | 545 | 512 | 243 | mostly costs and timing, not effects |
| conditions (if / as long as / unless) | 525 | 505 | 284 | only flagged today |
| counters other than +1/+1 | 468 | 389 | 237 | charge, time, oil, energy, rad, loyalty |
| exile | 266 | 251 | 128 | no exile zone |
| look / reveal / scry / surveil / mill / explore | 212 | 210 | 125 | |
| sacrifice (cost or effect) | 177 | 173 | 90 | costs are skipped |
| recursion | 156 | 152 | 76 | no graveyard-to-play |
| copies | 144 | 141 | 91 | no copy |
| modal (choose one) | 258 | 135 | 100 | |
| replacement ("instead") | 104 | 101 | 52 | |
| tutors | 37 | 37 | 21 | |
| theft | 33 | 33 | 20 | |
| alternate wins / can't lose | 10 | 10 | 4 | no state check |
| counterspells | 8 | 8 | 4 | no stack |

What unlocks the 402 unmodelled cards outright (solo): for-each 50, other 50, conditions 46, keyword actions 35,
exile 34, look/reveal 33, copy 32, other counters 32, modal 24, recursion 21 `[VERIFIED: measured locally]`. About a
fifth of all unread lines are keyword lines whose honest reading in this model is "costs more / cast later";
marking them read would lift the parsed share without changing a game, so any extension must report lines read
and cards whose play changes separately `[INFERRED from the template counts]`.

### Triskaidekaphile is one of a family

The ten alternate-win or can't-lose cards in the WotC pool and their labels: Gallifrey Stands (unmodelled),
Everybody Lives! (unmodelled), Simic Ascendancy (partial), Mechanized Production (unmodelled), Luck Bobblehead
(partial), Triskaidekaphile (partial), Twenty-Toed Toad (partial), Hellkite Tyrant (vanilla), Darksteel Reactor
(unmodelled), Darksteel Angel (vanilla) `[VERIFIED: measured locally, other_bucket.py]`. Four are one-liners. The
point is not these ten: Triskaidekaphile is the visible case of a general shape, "a condition over game state,
checked at a time, with an effect the engine has no verb for". The same shape covers the 525 condition lines, the
468 other-counter lines and the 266 exile lines. A separate proposal card in the session that started this research
(2026-10-20, "model alternate wins in the current engine", task ffa34413; a card in that session, not a file in the
repo) already covers modelling alternate wins inside the current engine; this report does not redo it. It treats the
alt-win state check as one of the engine items in section (d) and sequences it with the others (section
"Recommended path").

---

## (a) Running on a real rules engine

### Forge

Forge is the only engine that plays four-player Commander headless today, with 34,091 card scripts
`[VERIFIED: https://github.com/Card-Forge/forge, counted in the clone]`; 3,109 of the 3,111 WotC-pool cards have a
script (only Arvinox, the Mind Flail and Baldin, Century Herdmaster are missing)
`[VERIFIED: measured locally, forge_stats.py]`. Commander is first class: command-zone replacement, a 2-generic tax
per earlier cast, loss at 21 commander damage, partner decks of 98, color-identity deck checks
`[VERIFIED: https://github.com/Card-Forge/forge/blob/master/forge-game/src/main/java/forge/game/player/Player.java;
https://github.com/Card-Forge/forge/blob/master/forge-core/src/main/java/forge/deck/DeckFormat.java]`.

The exact invocation: `java -jar forge.jar sim -d A.dck B.dck C.dck D.dck -f commander -n N -c SECONDS -s SEED
[-a Profile ...] [-q] [-D deckdir]`; `-c` defaults to 120 s and a timed-out game is a draw; `-q` drops everything
but the result line `[VERIFIED: https://github.com/Card-Forge/forge/blob/master/forge-gui-desktop/src/main/java/forge/view/SimulateMatch.java]`.
The log prints `Turn: Turn N (player)` with the global turn number, `Life:`, `Damage:`, `Combat:` lines, then
`Game Result: Game k ended in M ms. <name> has won!` or `... ended in a Draw!`; the end-of-game `Game Outcome:
Turn N` divides by 2 whatever the player count, so rounds in a pod are `ceil(last global turn / 4)` from the Turn
lines `[VERIFIED: GameLogFormatter.java line 44; INFERRED for the pod formula]`. Each `-d` deck becomes one player,
so four decks are a four-player game; `-p` is players per pairing in tournaments only
`[VERIFIED: SimulateMatch.java]`. (The data note left "does `-p 4` work" unresolved; the rules note read the file
and settled it: four `-d` decks suffice. This report trusts the file.)

Why Forge games cannot be replayed from a seed: `-s` seeds one shared `java.util.Random` for the whole process, so
game k's randomness depends on how many random numbers games 1..k-1 and every earlier AI evaluation consumed; AI
decisions run under wall-clock deadlines (5 s per decision, a 2 s join, then `Thread.stop()`; 120 s per game), so
under load the AI can take a different branch; and `Collections.shuffle` permutes by index, so a 99-card list with
one card changed shuffles into a different order under the same seed `[VERIFIED: https://github.com/Card-Forge/forge/pull/11365;
https://github.com/Card-Forge/forge/blob/master/forge-core/src/main/java/forge/util/MyRandom.java; INFERRED for the
consequences]`. The PR that added `-s` promises only "the same random input". The project's "identical until the
swapped card is drawn" property does not exist in Forge, so every Forge comparison is unpaired.

The AI's structure: a hand-written heuristic system in `forge-ai` (193 Java files, 155 per-effect AI classes,
the attack and block controllers at 1,881 and 1,449 lines) plus 2,313 scripts with AI hints and four flat `.ai`
profiles of numeric knobs
`[VERIFIED: https://github.com/Card-Forge/forge/tree/master/forge-ai/src/main/java/forge/ai, counted]`. A
simulation-based picker exists but the `sim` command never turns it on (`createAiPlayer` passes `options = null`)
`[VERIFIED: GamePlayerUtil.java; AIOption.java]`. Documented weaknesses: the wiki says the AI "is not trained",
"Best with Aggro and midrange decks", "Poor to Ok in control decks", "Pretty bad for most combo decks", and "Games
can lag and become almost unbearably long" `[VERIFIED: https://github.com/Card-Forge/forge/wiki/ai]`. In
multiplayer it scores each opponent by board position plus a low-life term, drops anyone more than (10 + turn)
below the top, and picks at random among the rest; the code says "TODO commander damage"
`[VERIFIED: https://github.com/Card-Forge/forge/blob/master/forge-ai/src/main/java/forge/ai/AiAttackController.java lines ~191-233]`.
4,679 scripts (13.7%) carry `AI:RemoveDeck`, the marker for cards the AI cannot use well; a WotC list will contain
some, and their misplays are silent in the log `[VERIFIED: counted; INFERRED for the consequence]`.

Licence: GPL-3.0-or-later `[VERIFIED: https://github.com/Card-Forge/forge/blob/master/LICENSE]`. Shelling out to
`forge.jar sim` and parsing its stdout keeps the Python project a separate program under the FSF's reading ("pipes,
sockets and command-line arguments are communication mechanisms normally used between two separate programs");
the output of a program is not covered by the program's copyright; private modifications need no release
`[VERIFIED: https://www.gnu.org/licenses/gpl-faq.html]`. Copying Forge's card scripts, or a table derived from
reading them, into the public repo would distribute GPL material; reading them privately as a test oracle creates
no obligation `[INFERRED from the FAQ; the FSF's reading, not a court's]`.

The budget arithmetic, from the owner's own 10-55 s per four-player game on 2-3 cores (2026-10-20) and the one
published batch figure (0.6 games/s across up to six JVMs, two-player constructed, "a JVM takes about 4 s to start")
`[VERIFIED: https://github.com/robmillersoftware/mtg-deckbuilder/pull/61]` `[INFERRED arithmetic throughout]`:

| Rate | Per game | Games/hour (6 JVMs on 14 cores) | Overnight, 8 h | A week | Days to 450,000 |
|---|---|---|---|---|---|
| Fast | 10 s | 2,160 | 17,280 | 362,880 | 8.7 |
| Mid | 30 s | 720 | 5,760 | 120,960 | 26.0 |
| Slow | 55 s | 393 | 3,142 | 66,000 | 48 |

One JVM pinned per core (`-XX:+UseSerialGC -XX:ActiveProcessorCount=1 -Xmx1g`, 12 JVMs, 12 GB of 24) might reach
960 games/hour if a game stretches 1.5x, unverified `[INFERRED]`. Per core-second the Python simulator does about
375 games (450,000 / 1,200 s) and Forge 0.014-0.1, a ratio of roughly 4,000-26,000x `[INFERRED]`. 450,000 games is
not reachable overnight, not in a week, and barely in a month with the Mac doing nothing else.

What smaller runs conclude, for a pass share near 0.65 (standard error sqrt(p(1-p)/n): 0.107 at n = 20, 0.067 at
50, 0.034 at 200, 0.015 at 1,000) `[INFERRED]`:

| Run | Games | Hours at 720/h | What it tells | What it cannot |
|---|---|---|---|---|
| 66 decks x 20 | 1,320 | 1.8 | rank correlation of Forge vs Python pass shares across 66 decks; whether Forge pods also end in the 10-15 round window | any per-deck placement inside WotC's 6-point p25-p75 band (±21 points at 95%) |
| 66 x 50 | 3,300 | 4.6 | the same with tighter ranks | the same (±13 points) |
| 10 decks x 200 | 2,000 | 2.8 | each deck's pass share to ±7 points, the full distribution of ending rounds and KO causes; whether the Python sim's pace holes show as symptoms in Forge's logs | tuning holes or ranking swaps |
| one swap, unpaired | 2,850 (1,427 per arm) | 4 | a 5-point change in pass share at 80% power | anything about the reslot loop's 8 swaps x 8 rounds |

Why the swap loop cannot run in Forge: it needs paired games (identical until the card is drawn) and hundreds of
thousands of them per calibration; Forge offers neither `[INFERRED from the seeding and budget findings]`.
Lowering `-c` to speed things up removes the long, stalled games, the very games the pace check is about, so a
Forge referee must keep `-c 600` and record draws separately `[INFERRED]`.

### XMage, Magarena, the newer engines

XMage is MIT, has 32,530 one-class-per-card Java files (3,026 of the WotC pool, 97.3%; the misses are mostly the
2026 Marvel decks and the 2023 Doctor Who decks), "Commander Free For All" up to 10 players, and a stronger AI:
"Computer - mad" is a minimax look-ahead with `maxThinkTimeSecs = skill x 3` (18 s per decision at skill 6, 5,000
simulated nodes), "Computer - monte carlo" an MCTS on all cores `[VERIFIED: https://github.com/magefree/mage;
https://github.com/magefree/mage/blob/master/Mage.Server.Plugins/Mage.Player.AI.MAD/src/mage/player/ai/ComputerPlayer6.java;
counted in the clone]`. But there is no batch mode: AI-vs-AI games without the GUI mean writing and building a Java
harness against its JUnit base classes (`CardTestCommander4PlayersWithAIHelps`) and a full Maven build of 32k card
classes, rebuilt per release `[VERIFIED: https://github.com/magefree/mage/tree/master/Mage.Tests/src/test/java/org/mage/test/serverside/base]`.
In simulated combat it attacks the first opponent in the list `[VERIFIED: SimulatedPlayer2.java line 240]`. No
wall-clock figures for stock XMage AI games exist; RL forks report ~112 s per two-player game per runner and ~250
games/hour on 13 threads with their own MCTS `[VERIFIED: https://github.com/jackmaiorino/mage;
https://github.com/WillWroble/MageZero]`. Four MAD players at skill 6 would run minutes a game `[INFERRED]`.

Magarena is two-player only, GPL-3, last release 1.96 on 29 Dec 2019, last commits April 2023, about 11.9k cards;
its `DeckStrCal` is the cleanest batch design of the three but nothing transfers to four-player Commander
`[VERIFIED: https://github.com/magarena/magarena/releases; https://www.slightlymagic.net/wiki/List_of_MTG_Engines]`.
The live Rust engines are rustmage (MIT, Python bindings, deterministic, 517 Foundations cards, two-player, no AI)
and MTG-Ichor (MIT, explicitly targeting four-player Commander, deterministic, a handful of cards, commander rules
"remain" as of 2026-10-06) `[VERIFIED: https://github.com/altf4/rustmage; https://github.com/lcmaier/MTG-Ichor]`.
The one MTG RL benchmark on arXiv uses 56 cards, two players, and an unnamed engine
`[VERIFIED: https://arxiv.org/abs/2605.06066]`.

**Verdict for this project.** Forge is a referee, not an engine for the loop: thousands of times too slow, no
paired replays, a heuristic AI blind to commander damage, and a GPL that is fine for shell-out and grey for
copying scripts. Spec section 20 already says this and plans `scripts/forge_referee.py` as Task 8b (not built: no
Java on this Mac; installing it is the owner's call) `[VERIFIED: docs/superpowers/specs/2026-10-19-playtest-design.md
section 20; docs/superpowers/plans/2026-10-19-playtest.md Task 8b]`. The right use is 10 decks x 200 games
overnight as an independent cross-check of the sim's pace readings, which is exactly the bar the spec sets before
pace and closing holes may drive a swap (Spearman >= 0.6). XMage would be a stronger referee only after a Java
harness nobody has written. The Rust engines are a year or more from coverage and would still have no pilot.

---

## (b) A smarter pilot on the current engine

Five members of this family, from cheapest to dearest. All of them run on the abstract `Sim` model, so all are
capped by the reader: a search can only branch on abilities the reader compiled, a learned scorer can only weigh
features the reader exposes, and a per-card statistic can only be collected for effects the sim resolves
`[INFERRED, the smarter-pilot note's central point]`.

### Heuristic improvements, with Forge as the template

Forge's attack controller picks an aggression level per turn (0 stay home; 1 only unblockable; 2 expecting to
survive; 3 expecting a trade or damage; 4 expecting a trade or a free attack; 5 all-out; 6 exalted/max) from force
ratios, life-to-damage ratios, attrition and `turnsUntilDeathByUnblockable`; it keeps blockers home by predicting
each opponent's next-turn swing (`notNeededAsBlockers`, `predictNextCombatsRemainingLife`)
`[VERIFIED: https://raw.githubusercontent.com/Card-Forge/forge/master/forge-ai/src/main/java/forge/ai/AiAttackController.java]`.
Its block controller runs passes in order: kill-and-survive, safe, upside, trade only when
`evaluateCreature(blocker) + (life x 2 - 5) < evaluateCreature(attacker)`, gang blocks, then only if `lifeInDanger`
trades and chumps, and if `lifeInSeriousDanger` it clears everything and starts over
`[VERIFIED: https://raw.githubusercontent.com/Card-Forge/forge/master/forge-ai/src/main/java/forge/ai/AiBlockController.java]`.
`CreatureEvaluator` is a ready table of keyword weights (base 80, power x15, toughness x10, flying power x10,
deathtouch +25, indestructible +70, hexproof +35; haste not scored)
`[VERIFIED: https://raw.githubusercontent.com/Card-Forge/forge/master/forge-ai/src/main/java/forge/ai/CreatureEvaluator.java]`.
`Default.ai` holds the knobs: `AI_IN_DANGER_THRESHOLD=4`, `CHANCE_TO_ATTACK_INTO_TRADE=0`,
`HOLD_LAND_DROP_FOR_MAIN2_IF_UNUSED=100`, counter chances 30/75/100 by mana value
`[VERIFIED: https://raw.githubusercontent.com/Card-Forge/forge/master/forge-gui/res/ai/Default.ai]`.

The Commander strategy literature adds codifiable multiplayer rules the pilot lacks: rank threats by card draw and
mana first, remove one piece of an engine, pressure the player playing the longest game, let someone else play the
first big threat, pair with the player who is behind, don't retaliate against whoever hit you last
`[VERIFIED: https://draftsim.com/mtg-commander-threat-assessment/; https://blog.cardkingdom.com/threat-assessment-in-commander/]`.
Politics in the strict sense (deals) has no codified precedent in any bot found; the codifiable part is target
selection `[INFERRED]`.

Mapped onto the project's pilot: it already has Forge's level-1 and level-4 behaviour and a greedy block close to
Forge's first passes. It lacks (a) an aggression level chosen per turn from force ratio and race math; (b) blocker
reservation against each opponent's next-turn swing (the standard fix for "attacked into a crack-back and died");
(c) danger escalation in blocks (the project chumps only against lethal; Forge trades and chumps at a 4-life
margin); (d) held removal keyed to "immediately unblockable" and "will die in combat anyway"; (e) mana reserved for
the opponents' turns after a threshold; (f) a creature value richer than power/toughness; and (g) a per-opponent
threat score (cards drawn per turn, mana, board value, commander out, distance to lethal) for both attack and
removal targeting `[INFERRED from the Forge files and the articles]`. Both Forge's maintainers and the 2012 human
testers single out "too cautious when ahead" as the rule player's typical fault, and the project's own stall rate
(19% to 11% after the attack-exchange rule) says the same, so the aggression ladder is probably the single
highest-value change `[VERIFIED: https://github.com/Card-Forge/forge/wiki/ai;
https://eprints.whiterose.ac.uk/75050/1/EnsDetMagic.pdf; INFERRED for the ranking]`.

Needs nothing from the reader, costs no speed or determinism, and is 1-3 developer-weeks `[INFERRED: two
single-file controllers of a few dozen rules each; the sim already exposes the inputs]`; every number is a
hypothesis like the rest of `data/playtest.json`.

### A per-card statistics table and a fitted scorer: the "gets smarter as it plays" loop

The best-documented precedent is Święchowski, Tajmajer and Janusz (CIG 2018): a value network over 750 features
(256/128/64) trained on 3.5 M states from the engine's own games, retrained every 3,000 games for 64 iterations,
each generation rated against the earlier ones by Glicko-2 over 50k matches; it raised the first player's win rate
by up to 9 points and could double the second player's; the networks finally chosen came from iterations 21 and
33, not the last `[VERIFIED: https://ar5iv.labs.arxiv.org/html/1808.04794]`. 17lands' "games in hand win rate" is
the per-card precedent, with its known floor (cards under 500 games are hidden) and population bias
`[VERIFIED: https://articles.starcitygames.com/select/using-17lands-com-as-a-resource-to-improve-at-limited/]`.

For this project, in the owner's words, the loop is a table, not a network `[INFERRED]`: for every card, over a
calibration run, record casts by turn, damage dealt per cast, times removed, and the caster's outcome; then (a)
adjust cast priority inside a role group by the card's own measured value, and (b) adjust removal targeting by
measured threat (damage per turn alive). Cards under a 500-game floor keep the hand-written default. On top of it,
a fitted linear scorer (logistic regression in pure Python over 30-60 features the pilot already sees: my life and
each opponent's, power/toughness/evasion sums, blockers, hand size, lands, turn, held wipe, who is closest to
lethal; label = did this seat win / survive / end on pace) answers the judgment question the pilot lacks most,
"who at the table is winning", and can replace the attack and removal rules directly. One calibration already
yields about 450,000 games x 4 seats x many decisions, more than the 3.5 M samples above; training takes minutes,
inference is a dot product of ~50 terms (~10 µs) `[INFERRED]`.

Determinism: the table and the weights live in a versioned JSON next to `data/playtest_model.json`, loaded once per
run; the fitting script reads the previous run's logs and writes a new file; the seeded run never touches it. A
refit changes the pilot for all four seats, so WotC's reference numbers must be re-measured after every refit,
exactly as the calibration re-certifies today `[INFERRED]`. The round log already exists; the table is 1-2
weeks, the fitted scorer 2-4 `[INFERRED]`. Two risks: the loop learns the reader's holes (a card the sim resolves
as a blank earns a blank statistic, honestly but uselessly), and a scorer fitted on the current pilot's games
learns its blind spots (it never saw a held counterspell on turn 8). Święchowski avoided the second by generating data with a stronger,
cheating teacher; the project has none, so the cheap fix is a seeded epsilon of exploration during data-collection
runs only, never during measurement runs `[INFERRED]`. The Slay the Spire negative result (a value net with 1-ply
lookahead reached floor 8 against the MCTS teacher's 23: "judgment-type decisions compress into small networks
easily, while planning-type decisions resist") says to ask the scorer "how good is this board", never "will this
line win" `[VERIFIED: https://huggingface.co/Jialeiv/sts-rl-agent]`.

### One-turn lookahead

The affordable member of the search family: enumerate this turn's cast sets and attack subsets (the project already
foresees blocks deterministically), copy-and-resolve each on a snapshot, score with a weighted sum (Forge's
`GameStateEvaluator`: life x2, opponent hand cards x4, creature value, mana), play the best
`[VERIFIED: https://raw.githubusercontent.com/Card-Forge/forge/master/forge-ai/src/main/java/forge/ai/simulation/GameStateEvaluator.java]`.
The measured record favours it: in Legends of Code and Magic, Coac's depth-3 search with heavy pruning won three
editions at 86-94%, DrainPower's "simulate my turn and the opponent's reply" won another, and "search-based agents
won all v1.2 competitions" `[VERIFIED: https://ar5iv.labs.arxiv.org/html/2305.11814]`. Cost: with 10-40 candidate
lines per pilot turn, a game becomes 10-40x slower (40-160 ms), so the 20-minute calibration becomes 3-13 hours on
one core or 15-60 minutes on 14 `[INFERRED]`. The hidden cost is state copying: Python's `copy.deepcopy` is slow,
and a hand-written snapshot/restore is most of the engineering. Determinism is preserved as long as the evaluation
reads only visible state and the pilot's own library order; it never samples hidden cards `[INFERRED]`. Build time
2-4 weeks plus re-certification `[INFERRED]`. It cannot discover a line the reader did not compile; it will,
however, expose reader gaps faster, because a lookahead that sees no value in an unread card stops casting it.

### Full MCTS

Every published MTG search result sits on a complete rules engine for a tiny pool and decides card choice only:
Cowling, Ward and Powley (2012) used 40-card decks of 17 lands and 23 vanilla creatures, both players on the same
deck, with attacks and blocks left to the rule player; an ensemble of 40 determinizations x 250 simulations
reached 50.4-52.0% against their expert rules player at 0.17-3.6 s per move; random rollouts were "very weak", and
naive MCTS over all deals won 23% `[VERIFIED: https://eprints.whiterose.ac.uk/75050/1/EnsDetMagic.pdf]`.
Magarena's open problem: "MCTS makes bad plays when it is losing"
`[VERIFIED: https://www.slideshare.net/slideshow/building-a-state-of-the-art-ai-to-play-magic-the-gathering/38744310]`.
The Hearthstone bots hand the attack assignment to a greedy board solver rather than searching it
`[VERIFIED: https://ar5iv.labs.arxiv.org/html/1808.04794]`. So the component this project most wants improved,
combat in a four-player game, is the one search has the least evidence for `[INFERRED]`. Cost at the published
budget (10,000 simulations per decision x ~60 decisions per game) is 10^4-10^5x the 4 ms game in pure Python; a C
or Rust port of the sim (the Hearthstone C++ sim did 10K games/s) is the precondition, itself a multi-month job
`[INFERRED]`. Determinized MCTS breaks the paired invariant unless its deals are seed-keyed and
decklist-independent, because dealing the opponent's actual library changes which cards the search sees before the
swapped card is ever drawn `[INFERRED]`. Build time 2-4 months plus the port; the 2012 paper's tuning was a journal
paper's worth of experiments `[INFERRED]`.

### Self-play RL

The published compute floors: DouZero, 48 cores and four 1080 Ti for 30 days on a fixed 54-card game
`[VERIFIED: https://ar5iv.labs.arxiv.org/html/2106.06135]`; ByteRL, "24 Units" for 72 hours where one unit is a
V100 plus 600 CPU cores `[VERIFIED: https://ar5iv.labs.arxiv.org/html/2303.04096]`; ByteDance's Hearthstone agent,
24 V100s and 5,856 cores, 350+ cards `[VERIFIED: https://ar5iv.labs.arxiv.org/html/2303.05197]`; Pluribus, eight
days on 64 cores with no equilibrium guarantee beyond two-player zero-sum
`[VERIFIED: https://ai.meta.com/blog/pluribus-first-ai-to-beat-pros-in-6-player-poker/]`. The one MTG RL
benchmark (May 2026, 56 cards, two players, PPO at 10^6+ steps per opponent) still loses to its own scripted
heuristic on two of five archetypes: Azorius Control 20.6%, Boros Convoke 57.2%, Dimir Midrange 52.2%, Domain Ramp
20.6%, Mono-Red Aggro 67.8% `[VERIFIED: https://arxiv.org/html/2605.06066v1]`. The cheapest learned win over a
heuristic found (sts-rl-agent: 100k parameters, REINFORCE, 15,000 games, 14% vs 6%) worked because search handled
combat `[VERIFIED: https://huggingface.co/Jialeiv/sts-rl-agent]`. No paper trains self-play in a free-for-all card
game with three or more independent seats `[UNRESOLVED]`.

For this project: a learned policy's inference in pure Python would make each game 100-1,000x slower unless
numpy/torch are added (new dependencies, the owner's call); a once-per-calibration commander is never seen often
enough for a card embedding to learn it; and in a four-player free-for-all a self-play pilot learns to beat itself,
so "on pace vs WotC" would drift with every retrain and the yardstick would move `[INFERRED]`. Build time 3-6+
months with a real chance of no gain `[INFERRED: a two-year part-time MTG kernel project has no results;
https://manifund.org/projects/reproducible-research-on-self-play-generalization-in-magic-the-gathering]`.

### Side by side

| Approach | Needs | Improves | Cost per game vs 4 ms | Build time | Determinism | Risk |
|---|---|---|---|---|---|---|
| Heuristic upgrades (Forge ladder, blocker reservation, danger escalation, threat score) | nothing new | attacks, blocks, targeting, crack-back deaths, over-extension | ~1x | 1-3 weeks | unchanged | low |
| Per-card statistics table | round-log aggregation, frozen table per run | sequencing, removal targets; the loop the owner asked for | ~1x | 1-2 weeks | frozen per run | learns the reader's holes; 500-game floor |
| Fitted linear scorer | feature logging, fitting script, re-certification | attack/removal judgment, multi-seat threat | ~1-2x | 2-4 weeks | frozen weights per run | trained on the current pilot's blind spots unless exploration is added |
| One-turn lookahead | snapshot/restore, line enumeration, an evaluator | sequencing, attack sets, removal timing | 10-40x; calibration 15-60 min on 14 cores | 2-4 weeks + re-cert | preserved if the evaluator reads visible state only | Python copy cost; blind to unread cards |
| Ensemble-determinization MCTS | compiled port, legal moves, rollout policy | card choice; little evidence for combat | 10^4-10^5x in Python | 2-4 months + port | breaks pairing unless seed-keyed | "bad plays when losing"; research-grade tuning |
| Self-play RL | numpy/torch, encoding, vectorized self-play, a GPU helps | everything in principle; nothing shown at 4 players | 100-1,000x in Python | 3-6+ months | frozen per run; every retrain moves the yardstick | no 4-player precedent; sub-heuristic on slow decks even at 56 cards |

All build times and multipliers `[INFERRED]`.

**Verdict for this project.** Heuristic upgrades first (what Forge and the Commander literature already codify, no
speed or determinism cost), then the per-card table and the fitted threat scorer (the owner's "gets smarter as it
plays", frozen per run), then a one-turn lookahead only if the paired comparison shows the rules still leave
measurable pace on the table and an hours-long calibration is acceptable. MCTS and self-play RL both wait on a
compiled simulator and a fuller reader, and neither has a published result in a four-player free-for-all. The
honest framing: a smarter pilot makes the sim's measurement of pace less noisy (fewer games decided by a bad
attack); it does not make the sim "know Magic". Only the reader does that.

---

## (c) LLM pilots and the hybrid

### Measured play strength in card games

Measured LLM play is "beats random, sometimes beats scripted bots, below strong humans", and every study that
tracked it found the harness matters as much as the model. PokeLLMon reports 49% on the Pokemon Showdown ladder and
56% in invited battles against humans, with hallucination and "panic switching" as named failures
`[VERIFIED: https://arxiv.org/abs/2402.01118]`; PokeChamp, which puts the LLM inside a minimax search, wins 84%
against the strongest rule-based bot `[VERIFIED: https://arxiv.org/abs/2503.04094]`. PTCG-Bench (May 2026, ten
models, a Python rules engine) shows the harness effect in one table: the full harness gives 3.3% invalid actions
and rating 1726; without legal-action masking 15.9% invalid; the minimal harness 27.3% invalid; the authors
conclude "higher inference cost does not reliably mean stronger play" `[VERIFIED: https://arxiv.org/html/2605.29653v1]`.

In Magic specifically, the only public numbers are hobby benchmarks. MageBench runs LLMs through MCP tools on XMage;
its author says a game costs "typically a dollar or more", that models "hallucinate card effects" and "misremember
card costs", and that in Commander the models "haven't really talked to each other"; the Season 1 leaderboard
(2026-05-28, 4-16 games per model) shows Claude Opus 4.6 (medium) at $8.93 per game, Claude Sonnet 4.5 (medium)
$5.24, Claude Haiku 4.5 (low) $1.71, GPT-4o-mini $0.11 `[VERIFIED: https://news.ycombinator.com/item?id=47049227;
https://benchmarklist.com/benchmarks/mage_bench_season1/]`. MTG Bench (June 2026) found small local models could
not play legal turns until the system prompt passed 10k tokens, that most failures were tool-sequencing not rules,
and that "there is no cost effective way to run this app" `[VERIFIED: https://news.ycombinator.com/item?id=48492177]`.
The fact that matters most here: both grade play with another LLM. MageBench's blunder index is computed by Opus,
and its author says it "flags a lot of stuff that I really don't consider to be true blunders"; MTG Bench scores
turns 0-10 with a gpt-5.5 judge `[VERIFIED: the same two threads]`. Neither separates "the bot plays" from "an AI
judges", so neither harness can be adopted as is. zachmay/mtg-bench (Forge over a TCP bridge, enumerated legal
options) publishes no win rates `[VERIFIED: https://github.com/zachmay/mtg-bench]`.

### Prices, latency, determinism, terms (read 2026-10-20)

| Model | Input / MTok | Output / MTok | Cache hit | Batch (50% off) |
|---|---|---|---|---|
| Claude Haiku 5.5 (prompts up to 100k) | $0.10 | $0.50 | $0.01 | $0.05 / $0.25 |
| Claude Sonnet 5.5 | $2 | $10 | $0.10 | $1 / $5 |
| Claude Opus 5.5 | $4 | $20 | $0.20 | $2 / $10 |
| Claude Fable 5.1 | $10 | $50 | $0.25 | $5 / $25 |

`[VERIFIED: https://platform.claude.com/docs/en/about-claude/pricing]`. Start-tier limits: 1,000 requests per
minute, a $500 monthly cap `[VERIFIED: https://platform.claude.com/docs/en/api/rate-limits]`.

Per-game arithmetic for a pure pilot (A), all four seats, mid case of 270 decisions (15 rounds x 4 seats x 4.5
decision points), 4,000 input tokens of which 3,000 cached, 300 output `[INFERRED from the verified prices]`:

| Workload | Haiku 5.5 | Sonnet 5.5 | Opus 5.5 | Fable 5.1 |
|---|---|---|---|---|
| One game, cached, lean | $0.08 | $1.43 | $2.86 | $6.95 |
| One game, cached, with 1,000 thinking tokens | $0.17 | $3.32 | $6.64 | $16.40 |
| 300-game playtest, all seats | $23 | $429 | $858 | $2,085 |
| 300-game playtest, my seat only (68 decisions) | $5.70 | $108 | $216 | $525 |
| 450,000-game calibration, all seats | $34,000 | $644,000 | $1.29 M | $3.1 M |

MageBench's measured 1v1 games ($1.71-$8.93 with thinking and tool loops) sit at 1-3x the "with thinking" column
scaled to two seats, so the table is the optimistic end `[INFERRED]`. Latency: at low effort Sonnet 5.5 shows 1.11 s
to first token and 106 tokens/s, Opus 5.5 4.04 s and 80 t/s, Haiku 5.5 6.03 s and 171 t/s (the Haiku figure looks
anomalous next to Sonnet's) `[VERIFIED: https://artificialanalysis.ai/models/claude-sonnet-5-5-low;
https://artificialanalysis.ai/models/claude-opus-5-5-low; https://artificialanalysis.ai/models/claude-haiku-5-5-low]`,
so a 270-decision game takes about 18-35 minutes of sequential model time against 4 ms, a factor of 300,000-500,000;
the 45-second playtest budget fits about 11 Sonnet decisions, not one game `[INFERRED]`. The calibration would need
121.5 M sequential requests, 84 days at 1,000 RPM before cost; the Batch API cannot pipeline them because each
decision depends on the last one in the same game `[INFERRED]`.

Non-determinism: the Messages API reference says "Models released after Claude Opus 4.6 do not support setting
temperature. A value of 1.0 will be accepted for backwards compatibility, all other values will be rejected with a
400 error", and "even with temperature of 0.0, the results will not be fully deterministic"
`[VERIFIED: https://platform.claude.com/docs/en/api/messages/create]`. Thinking Machines measured 80 distinct
completions in 1,000 temperature-0 runs because batch size varies with server load
`[VERIFIED: https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference]`. Thinking cannot be turned
off on the current models `[VERIFIED: https://code.claude.com/docs/en/costs]`. So a live LLM seat breaks the paired
invariant at its first decision, and no provider setting restores it `[INFERRED]`.

Subscription terms: the Consumer Terms (effective 2025-10-08, section 3 item 7) forbid access "through automated or
non-human means, whether through a bot, script, or otherwise" except via an API key or where Anthropic explicitly
permits it `[VERIFIED: https://www.anthropic.com/legal/consumer-terms]`; the Claude Code legal page says Pro/Max
limits "assume ordinary, individual usage" and that products built on the Agent SDK "should use API key
authentication" `[VERIFIED: https://code.claude.com/docs/en/legal-and-compliance]`; the headless docs recommend
`--bare` with `ANTHROPIC_API_KEY` for scripted calls `[VERIFIED: https://code.claude.com/docs/en/headless]`. On
2026-10-07 Max and Team plans gained monthly API credits whose amounts the page does not state
`[VERIFIED: https://support.claude.com/en/articles/15036540]` `[UNRESOLVED: amounts]`. The project's present use (one
`claude -p` call per deck build) is ordinary individual usage; thousands of scripted calls per playtest are not.
Treat the subscription as unavailable for any pilot, and borderline even for a one-time script pass unless done at
a human pace `[INFERRED]`.

Record-and-replay: cache each decision by hash(model id, prompt version, canonical state with its legal-action
list) and replay from disk. Replays are byte-identical while the cache is intact; a swap replays the prefix and
then spends fresh, non-reproducible calls for the suffix, so a paired run compares two frozen samples of a random
policy, not the policy; the policy's variance is invisible unless k samples per state are stored (k times the
cost); and the cache is bound to a model that will be retired (Sonnet 4.5 reaches end-of-life 2026-11-30), so the
results stop being regenerable `[VERIFIED: https://platform.claude.com/docs/en/api/messages/create; INFERRED for
the design]`. Option B (hard decisions only: ~10 calls per game, $0.84 per 300-game playtest on Haiku, 40 s per
game) is affordable but inherits all of this: one LLM mulligan forks the whole game from a random source. The only
form of B that keeps determinism is "what does this unread card do", cached by Oracle text, which is option C
`[INFERRED]`.

### The hybrid (C): per-card scripts written once, offline, into the simulator's own schema

A language model writes, for each card, a script in `simcards.py`'s own `Ability(when, subject, effect, amount,
extra)` shape (plus whatever the schema grows by, section (d)), generated once, keyed by hash(Oracle text, schema
version, model id, prompt version), stored like `data/cache/designer/`, and read as data at play time. Nothing at
play time calls a model; a regenerated script changes outcomes only in games where that card is drawn, the same
locality the seeded swap design has; a `SCRIPT_VERSION` next to `PARSER_VERSION` keeps the
`tests/test_calibrate.CommittedModel` pin honest `[INFERRED]`. Two scripts per card are conceivable (a rules
script: what it does; a play script: when a competent pilot casts it, what it targets, what it holds for), and the
precedents only ever attempted the first; Forge's `AILogic$` hints are the nearest analogue of a play script and no
accuracy for generating them exists `[INFERRED]`.

Cost of a one-time pass, assuming ~3,000 cached tokens (schema, few-shot examples), ~500 uncached (the card), ~2,000
output (script plus thinking at medium effort) `[INFERRED from the verified prices]`:

| Scope | Haiku 5.5 | Sonnet 5.5 | Opus 5.5 | Fable 5.1 |
|---|---|---|---|---|
| ~3,000 cards (the 75 precons), list price | $3 | $64 | $128 | $317 |
| same, Batch API | $1.60 | $32 | $64 | $159 |
| ~30,000 cards (the whole pool), list price | $32 | $640 | $1,280 | $3,170 |
| same, Batch API | $16 | $320 | $640 | $1,585 |

A validate-and-retry loop roughly doubles the failing share's cost; even at 50% retries the 3,000-card pass stays
under $200 on Opus. 3,000 independent requests is 3 minutes at 1,000 RPM, or one batch ("most batches finishing in
less than 1 hour") `[VERIFIED: https://platform.claude.com/docs/en/build-with-claude/batch-processing; INFERRED]`.

The precedents' accuracy numbers, and the lesson: parse success runs far ahead of semantic correctness. card2code
(13,297 MTG cards as XMage Java; 665 Hearthstone cards) gave a best exact match of 4.8% on the MTG split in 2016
and 1.5-28.8% on Hearthstone across later models `[VERIFIED: https://ar5iv.labs.arxiv.org/html/1603.06744;
https://arxiv.org/pdf/1812.01194]`; wyrmling (a from-scratch model into a typed MTG DSL) reportedly parses ~92% but
matches canonically ~45% of 5,051 held-out cards `[UNRESOLVED: search snippet only,
https://huggingface.co/Tagashy/wyrmling-mtg-dsl]`; ForgeScribe (2018, seq2seq into Forge's script format) called
60% "a reasonable result" as a goal, never measured it, and relied on human review
`[VERIFIED: https://slightlymagic.net/forum/viewtopic.php?f=52&t=22473]`; SilverquiLLM-bench (2026) scores coding
agents implementing real cards in an XMage-like engine against a hidden audited test suite, and its score has a
"broken" term because agents break existing cards while adding new ones
`[VERIFIED: https://github.com/snowfoxbuilds/SilverquiLLM-bench]`. No published number exists for "share of Magic
cards implemented correctly on first try by a 2025-2026 model" `[UNRESOLVED]`. The lesson: a wrong script is silent
unless something executes it, so validation is the whole game.

How a generated script is validated without a rules engine `[INFERRED, from the card-reading note]`: (1) schema
validation in code (`when` in the known set, `effect` in the known set, amount forms, subjects from the type
vocabulary; what `apply_design()` already does for swaps); (2) per-card fixture tests over `playtest.py`
("Triskaidekaphile on the battlefield, 13 cards in hand, run the upkeep: I win"; "Anowon: 3 Rogues connect for 5:
the opponent mills 5 and I draw if a creature was milled"), one row per card in a committed table, run in the
gate, following XMage's 1,855 single-card tests (235 of them cover pool cards) as the pattern; (3) field comparison
with Forge's scripts as a private oracle, never shipped (`WinsGame` = alt_win, `Mill` = mill, `Cost$ T` = tap,
`Mode$ Phase | Phase$ Upkeep` = upkeep, `NumCards$ 3` = 3), a disagreement being a review flag, not a grade; (4)
agreement with the regex reader where both read a line, disagreements going to a review queue; (5)
self-consistency: generate twice and keep only agreeing fields; (6) `describe()` renders the script to words the
owner can check against the card, which is the owner's allowed use of an AI.

### D: LLM-assisted parser code, reviewed by the developer

A model writing or extending `simcards.py`'s rules is ordinary code generation reviewed by the developer and
guarded by the regression suite over already-parsed cards; the SilverquiLLM evidence (agents breaking existing
cards while adding new ones) says that suite is the essential guard, and the project has it in the gate
`[INFERRED]`. It is the lowest-risk option and needs no new rule.

**Verdict for this project.** A (pure pilot): impossible on cost for every model but Haiku, 20-40 minutes a game
against 4 ms, 121 M sequential calls for a calibration, no determinism, and the subscription terms forbid it. B
(hard decisions only): affordable, but still breaks byte-identical replays and the 45-second budget. C (per-card
scripts): viable, cheap (tens to low hundreds of dollars once for 3,000 cards), deterministic by construction, and
inside the judge line provided scripts carry no quality numbers; its risk is silent semantic error, which only
per-card tests catch. D: do it now. Ranked: D, C, the cached form of B (which is C), never A.

---

## (d) Reading the cards

### Forge's scripts

34,091 scripts in a flat `Key:value` text format; 29,571 (86.7%) use at least one ApiType; 2,270 have no ability
line at all `[VERIFIED: measured locally, forge_stats.py]`. The meaning lives in Java: 206 ApiType enum entries
each backed by an effect class, 150 trigger types, 91 static modes, a replacement system, 1,328 distinct `Param$`
names, a `Count$` amount mini-language with 190 heads, and cross-ability `Remember` state in 3,847 scripts
`[VERIFIED: forge_stats.py; ApiType.java in the clone]`. Usage is skewed: the top 20 ApiTypes are 76.9% of all
uses; by card, a script using only the top 10 ApiTypes covers 44.3% of the WotC pool, top 20 62.0%, top 30 71.8%,
top 50 86.8%, top 100 96.3%, top 150 99.6% `[VERIFIED: forge_stats.py]`. The top ten: ChangeZone (11.3%), Pump,
Draw, Token, PutCounter, Cleanup, DealDamage, Mana, Effect, GainLife. Triskaidekaphile's alt-win is one ApiType
(`DB$ WinsGame`) behind an `IsPresent$ ... PresentCompare$ EQ13` condition; Anowon's mill-then-draw is three
ApiTypes chained with `Remember` state and a `Count$DamageAmount` expression `[VERIFIED: cardsfolder files in the clone]`.

No interpreter outside Forge's Java exists: GitHub code search finds two third-party Python readers that parse the
fields into data and execute nothing, and no JavaScript reader `[VERIFIED: gh api search/code, 2026-10-20]`.
"Importing Forge's scripts" therefore imports a vocabulary, not behaviour; a Python interpreter of the common
ApiTypes is a rules engine with a Forge-shaped front end `[INFERRED]`. The licence consequence: for private use on
this Mac nothing is needed; if the project is published, copied scripts or tables derived from them ship under
GPL-3.0, and an interpreter whose purpose is to run them, shipped in the same repo, risks being judged a combined
work, while using the files only as a private test oracle creates no obligation
`[VERIFIED: https://www.gnu.org/licenses/gpl-faq.html; INFERRED for the application]`. Forge's AI hints
(`AILogic$`, `AI:RemoveDeck`) are Forge's own pilot's judgement about playing a card, not a grade of it, and say
which cards its bot cannot pilot (4,679) `[INFERRED]`.

### XMage's composition and tests

32,530 one-class-per-card Java files composed from about 1,350 reusable ability, effect and condition classes;
97.3% of the WotC pool has a class; 1,855 per-card JUnit tests, 235 of them over pool cards; MIT
`[VERIFIED: counted in the clone; https://github.com/magefree/mage]`. Triskaidekaphile reads as
`BeginningOfUpkeepTriggeredAbility(WinGameSourceControllerEffect()).withInterveningIf(CardsInHandCondition(EQUAL_TO, 13))`,
each Oracle line a comment above its object `[VERIFIED: Triskaidekaphile.java in the clone]`. The composition is
more regular than Forge's text for the common shapes (trigger class, condition class, effect class) and worse for
the unusual ones (custom inner classes with imperative `apply()`), and neither is data you can load `[INFERRED]`.
XMage's `Mage.Verify` compares each implemented card's generated rules text with MTGJSON's, a pattern worth
borrowing for the project's own scripts `[VERIFIED: VerifyCardDataTest.java in the clone]`.

### Scryfall, MTGJSON, and the parser projects

Scryfall's card object gives `keywords`, `produced_mana`, per-face `oracle_text`, `all_parts` combo pieces,
`game_changer`, `edhrec_rank` and legalities; MTGJSON adds `rulings`, `relatedCards` (the tokens a card makes),
`leadershipSkills` and `isGameChanger` `[VERIFIED: https://api.scryfall.com/cards/named?exact=Triskaidekaphile;
https://mtgjson.com/data-models/card/card-atomic/]`. None of it says what an ability does. The project already
pulls Tagger's functional tags through the official search endpoint (39 tags, 57,809 rows over 23,186 oracle ids)
`[VERIFIED: measured locally, data/precon.db card_tags]`. Every published Oracle-text grammar is partial and
abandoned: demystify (ANTLR, mana costs and type lines fully, "181 errors for triggers", "a low priority personal
project"), spells ("pre-pre-Alpha"), THELEMA (an MSc that "did not focus much on building an AT parser")
`[VERIFIED: https://github.com/Zannick/demystify; https://github.com/eirc/spells;
https://www.slightlymagic.net/forum/viewtopic.php?p=222693]`. The one live project, mtg-compiler (MIT, Python,
3,480 commits since April 2026), compiles Oracle text to a typed AST and a closed-vocabulary DSL over ~32k cards,
reports coverage in tiers (Parse OK to Gold), publishes no pass rates on its page, and has no engine behind it
`[VERIFIED: GitLab README; UNRESOLVED: pass rates]`. Three independent efforts stalling at type lines and partial
triggers is the strongest evidence against "just extend the grammar" to the long tail `[INFERRED]`.

### The three reader options compared

| | (a) extend the regex parser bucket by bucket | (b) Python interpreter for a Forge subset, import the scripts | (c) per-card scripts in the Sim schema, generated once, cached |
|---|---|---|---|
| Coverage reachable (WotC pool) | read ~93-95%, parsed ~50-60%; the "other" tail (203 cards of unique sentences) and compound commander lines stay unread | top-30 ApiTypes ~72% of cards fully, top-50 86.8%; scripts exist for 98% of the pool and for every new set within days | bounded by the schema, not by text; the tail is handled card by card, 95%+ read reachable |
| Fidelity | approximate: conditions stay flags, instants resolve at sorcery timing | the interpreter's: each ApiType's Java semantics re-implemented and tested | as good as the schema plus engine; a script can be wrong in ways regex never is (hallucinated amounts), so validation is everything |
| Effort | 1-3 days per simple bucket; 4-8 weeks to the plateau; 1-2 days per new set | 3-6 months for a faithful top-50 subset on an engine that first gains a stack and zones; then tracking Forge refactors | 2-4 weeks for schema growth plus the validation harness; generation in days; ~1 day per new set |
| Determinism | full | full once interpreted | full at play time (cached, versioned, committed) |
| Licence | none | GPL-3.0 on the scripts and derived tables; a combined-work risk if shipped together | none, if Forge files are a private oracle only |
| Maintenance | the long tail never ends | free coverage, drifting format | per card, once; a schema change regenerates |

All effort figures `[INFERRED]`; coverage figures `[INFERRED from the measured counts]`.

### The engine work all three need

No reader closes the alternate-win or stack gaps by itself; they are engine gaps, and every reader pays for them.
From the bucket counts `[INFERRED]`: (1) a stack with priority passes and responses (counterspells: 8 pool cards;
instant-speed removal and protection, today only "held cards answer removal and wipes"); (2) targeting at instant
speed with legality and retargeting on fizzle; (3) zones: exile with "may play / return" (266 lines), a real library
model for tutors (37) and recursion (156), the graveyard as a resource; (4) replacement and prevention effects (104
"instead" lines; enters-tapped is the one case handled today); (5) copies and clones (144 lines); (6) counters other
than +1/+1 (468 lines, including loyalty for 36 planeswalkers); (7) a condition evaluator over game state (525
lines); (8) alternate win / can't lose as a state-based check (10 cards; the separate proposal's territory); (9)
control change (33), modal choice (135 cards), sacrifice as a cost (173), dice and votes (17). Items 1-5 are "the
bots actually play the cards"; without them a perfect reader changes little for instants, enchantments and the 46%
of creatures whose text is about those zones.

**Verdict for this project.** Pick (c), with (a) kept as the second reader and Forge's fields as a private oracle,
after the engine work that all three need, chosen bucket by bucket from the measured counts. Do not pick (b) as the
primary route: a Python subset faithful enough to trust is a second rules engine, and the GPL makes its inputs
something the public repo cannot ship as is. The regex parser's 786 fully-parsed cards are the seed of the
validation set, and `describe()` is the owner's window onto every script.

---

## (e) Data and measurement

### Playgroup.gg: what it publishes that the project does not yet use

The only source with recorded Commander games at scale: "740,000+ recorded Commander games, as of 21 Oct 2026";
aggregate statistics under CC BY 4.0 ("cite the page the number appears on"); no API, dataset or export; move-by-move
replays exist inside Playgroup Live but are not exported; "get in touch" for anything unpublished
`[VERIFIED: https://playgroup.gg/about; https://playgroup.gg/legal; https://playgroup.gg/playgroup-live]`. Beyond
the three pages the project already uses `[VERIFIED: the pages named]`:

| Statistic | n | Numbers | Page |
|---|---|---|---|
| Win rate by seat, four-player | 284,950 games | seat 1 29.2%, 2 25.7%, 3 23.6%, 4 21.5% (±0.16 pp) | /commander/turn-order |
| Lands in the kept 7 | 151,886 hands | 0: 0%, 1: 5%, 2: 28%, 3: 40%, 4: 21%, 5: 5%, 6: 1%; 89% at 2-4; mean 2.96 | /commander/how-many-lands |
| Mulligans | (n stated as 1,567,212, probably seats) | 0: 65%, 1: 24%, 2: 8%, 3+: 3% | same |
| Win rate by lands in the opener, 4-6 players | 423 to 61,310 hands per bin | 0: 18%, 1: 25%, 2-4: 29%, 5: 28%, 6: 26% ("directional, not a verdict") | same |
| Stock-precon tier list | 84 precons, 24,380 games; faded under 40 games | top Planeswalker Party 35.0% (182 games), bottom Wretched Ranks 11.4% (387); "no clear win-rate gain from modifying a precon" | /commander/precons |
| Game-Changer count vs pod-normalized win rate | 398,490 games | 0 GC -4.1%, 1-3 GC +3.7%, 4+ GC +11.0% (95% CIs given); game length by bracket: no measured data | /commander/power-level |
| Per-card cast-turn distribution (Playgroup Live only) | Sol Ring 25,823 casts | T1 38%, T2 10%, T3 7%, median 3; won 31% when cast vs 22% when never left the library | /cards/sol-ring |
| Deck-template bands by colour identity (p25-p75) | 1,147 to 12,520 decks | Five Color lands 35/37/38, ramp 12/16/20, draw 8/11/14 | /commander/deck-template |
| A pre-registered rules experiment | read point 3,000 games | baseline seat-1 minus seat-4 gap 7.73 points, success criterion and placebo check fixed in advance | /commander/turn-order/experiment |

The precon list is noisy at its middle: a 35.0% rate on 182 games has a 95% half-width of about ±6.9 pp, and the
top three moved from 40.5 / 36.9 / 33.4% in August to 35.0 / 28.4 / 24.2% in October as samples grew; only its
ends are stable `[VERIFIED: the page and an August search-engine cache; INFERRED arithmetic]`.

EDHREC has no game data; its terms (effective 2024-08-06) license the site "solely for your own personal,
noncommercial use" and prohibit "automated searches, requests, or queries" and derivative works
`[VERIFIED: https://edhrec.com/terms]`. The project's cached JSON reads are automated queries under those terms;
the risk is every scraper's, and should be a named risk, not an assumed permission `[INFERRED]`. 17lands is a
Limited-only Arena tracker; its public dataset page is client-rendered and could not be read; no Commander, Brawl
or multiplayer game-log dataset was found on GitHub, Kaggle or Hugging Face; MTGO replays stay inside the client
`[VERIFIED: searches 2026-10-21; https://raw.githubusercontent.com/rconroy293/mtga-log-client/master/README.md]`.
WotC's only public numbers are the bracket turn statements, "at least nine / eight / six / four turns before you
win or lose" for brackets 1-4 (October 2025), framed as a floor, with the "average precon is Bracket 2" tie
withdrawn because "precon power levels vary widely"
`[VERIFIED: https://magic.wizards.com/en/news/announcements/commander-brackets-beta-update-october-21-2025]`.

### Measurement designs that need no AI judge

The standard in chess-engine testing and card-game AI competitions is the same decks, the same seeds, every seat
mirrored, and a paired comparison: cutechess plays each opening twice with colours swapped; the Strategy Card Game
AI Competition played "a fixed number of randomly sampled decks ten times on the same random seed, resulting in
identical card ordering ... two deterministic agents would achieve the same results in all ten games", with every
match mirrored `[VERIFIED: https://raw.githubusercontent.com/cutechess/cutechess/master/docs/cutechess-cli.6.txt;
https://arxiv.org/pdf/2305.11814 section IV-B]`. Fishtest's non-regression tests run 38,000-91,000 games because 2
Elo is 0.3 pp; this simulator seeks 2-3 pp differences and needs far fewer
`[VERIFIED: https://github.com/official-stockfish/fishtest/wiki/Creating-my-first-test; INFERRED]`.

The game-count arithmetic `[INFERRED from the binomial formulas; z = 1.96, 80% power]`:

| Quantity | Formula | Numbers |
|---|---|---|
| One win rate at p = 0.25, 95% half-width | 0.849 / sqrt(n) | n = 40: ±13.4 pp; 400: ±4.2; 1,000: ±2.7; 4,000: ±1.3 |
| One pace share at p = 0.65, 95% half-width | 0.935 / sqrt(n) | n = 40 (one deck today): ±14.8 pp; 1,000: ±3.0; 2,640 pooled: ±1.8 |
| Two unpaired arms, win rate, detect Δ | 2.94 / Δ² per arm | 10 pp: 294; 5 pp: 1,176; 3 pp: 3,267; 2 pp: 7,350 per arm |
| Two unpaired arms, pace share, detect Δ | 3.567 / Δ² per arm | 3 pp: 3,963; 2 pp: 8,918 per arm |
| Paired mirror games, win rate | 2.94 (1 - ρ) / Δ² pairs | 3 pp at ρ = 0: 3,267 pairs; ρ = 0.5: 1,634; ρ = 0.7: 980 |

ρ, the correlation of the two pilots' win indicators across identical seeds, must be measured from the first batch;
with identical shuffles and three identical fixed opponents it is plausibly high, because many games are decided by
the draw `[INFERRED; UNRESOLVED: its value]`. Seat mirroring is mandatory: Playgroup's seat ladder spans 7.7 pp,
bigger than the effect sought `[INFERRED from the turn-order page]`.

What each design measures `[INFERRED]`:

| Design | Measures | Needs | Noise / bias |
|---|---|---|---|
| (1) Pilot A vs B on mirror pods (same decks, seeds, seats, fixed opponents) | the pilot only; the reader and pod mix cancel | 1,600-3,300 pairs for 3 pp | cleanest; relative; both pilots can share a blind spot (a card both misread) |
| (2) Forge as referee | the whole simulator vs another heuristic engine; mostly reader and engine fidelity | Java, overnight | two heuristics agreeing proves agreement, not truth |
| (3) Spearman vs Playgroup's precon list | the whole simulator vs human results | ~65 decks x 100+ games | per-deck ±3.5-7 pp on their side; direction check only (ρ > 0.3) |
| (4) Known-strong vs known-weak probes | monotonicity | 4-6 probes x 400 games | effects are large; "upgraded beats stock" is NOT supported by Playgroup; use GC count (+11 pp at 4+) and a landless deck (~0%) |
| (5) Match Playgroup's aggregates | the whole simulator (keep rule, timing, pod mix) | the existing calibration games | match shapes, not levels, except pilot-only quantities (keep rule, cast-on-curve) |
| (6) The owner's logged games | the real table; the final veto | 10 games: Wilson on 7/10 on pace = 40-89%; 30 games: 49-81% | too few for a number; a veto on direction and a source of qualitative holes |

Only (1) measures the pilot alone. (2) and the per-card Playgroup matches (cast-turn distributions) touch the
reader. (3) to (6) measure the whole simulator and cannot say whether a miss is the pilot or the reader.

### The recommended battery and its cost

In order of cost per bit `[INFERRED]`: (a) monotonic probes, 5 x 400 = 2,000 games once per pilot change, failure
means stop; (b) aggregate match, reuse the calibration games and add the seat ladder, mulligan share, opener land
histogram, lands-vs-win curve and 3-5 cards' cast-turn distributions as report-only lines next to Playgroup's; (c)
pilot regression on mirror pods, pre-registered like Playgroup's experiment (read point, success criterion, a
placebo seat check): the data note sized this at 20 decks x 4 seats x 40 seeds = 3,200 paired games and costed it
at about 40 minutes using its 0.44 s per game; at the true 4 ms a game the same 6,400 games are about 26 seconds,
so the right size is bigger: 66 decks x 4 seats x 100 seeds = 26,400 pairs = 52,800 games, about 3.5 minutes of
one core, resolving about 1 pp at ρ = 0 and 0.75 pp at ρ = 0.5 `[INFERRED: 2.94 (1 - ρ) / 26,400]`; (d) Spearman
against Playgroup's list yearly; (e) Forge only for disputed cards; (f) the owner's games as veto. Every number is a
count from games; the only judgement left to a person is the owner's reading of the direction checks.

**Verdict for this project.** Build the mirror-pod harness first; it is the one instrument that can show a pilot
change did anything, it costs minutes, and without it every pilot claim below is a feeling. Add Playgroup's five
aggregates as report-only lines. Name the EDHREC terms risk in the docs. Expect no Commander game-log dataset to
appear; if per-game human data is ever wanted, the route is an email to Playgroup, outcome unknown.

---

## The options on the same axes

| Option | How well it plays | Card coverage | Speed per game | Determinism | Build time | Running cost | Risk |
|---|---|---|---|---|---|---|---|
| Keep the current parser and heuristics | baseline | 87% read / 25% parsed (WotC pool) | 4 ms | full, paired | 0 | 0 | the known gaps stay; 34 of 79 commanders play vanilla |
| Heuristics upgrade (Forge ladder, blocker reservation, danger escalation, threat score) | + (the best-evidenced cheap gain) | unchanged | ~4 ms | full, paired | 1-3 wk | 0 | low |
| Per-card stats + fitted scorer | + (judgment, targeting; the "smarter as it plays" loop) | unchanged; learns the reader's holes | ~4-8 ms | full if frozen per run | 3-6 wk | 0 (CPU minutes per refit) | fits the current pilot's blind spots; 500-game floor |
| One-turn lookahead | ++ (best measured search per unit compute) | unchanged | 40-160 ms | full if the evaluator reads visible state only | 2-4 wk + re-cert | 0 (calibration 15-60 min on 14 cores) | Python copy cost; blind to unread cards |
| MCTS on a compiled port | ++ on card choice; unproven on combat or at 4 players | unchanged | 10-100x after a port; 10^4x in Python | breaks pairing unless seed-keyed deals | 2-4 mo + a port | 0 | research-grade tuning; "bad plays when losing" |
| Self-play RL | ? (no 4-player precedent; loses to scripts on slow decks at 56 cards) | unchanged; needs each card seen thousands of times | 100-1,000x in Python | frozen per run; every retrain moves the yardstick | 3-6+ mo | GPU time if any | highest; may show no gain |
| Pure LLM pilot (A) | "beats random, below strong humans"; hallucinated card effects | reads the text (hallucinates it) | 18-35 min | none | 2-4 wk | $23 (Haiku) to $2,085 (Fable) per 300 games; calibration $34k-$3.1M | breaks the invariant; terms forbid on subscription |
| LLM for hard decisions only (B) | small, unmeasured | partial | 40 s | none (one call forks the game) | 1-2 wk | $0.84-$77 per 300 games | breaks the invariant; the cached form is C |
| LLM-written per-card scripts (C) | pilot unchanged; the sim plays more of each card | bounded by the schema; 95%+ read reachable | 4 ms (data at play time) | full (cached, versioned) | 2-4 wk + the engine work | $2-$130 once for 3,000 cards; $16-$1,280 for 30,000 | silent semantic errors; catch with fixture tests and the Forge oracle |
| LLM-assisted parser code (D) | pilot unchanged | whatever the rules reach | 4 ms | full | continuous, small | 0 beyond the dev session | lowest; the regression suite guards it |
| Forge as the engine | Forge's heuristic AI; blind to commander damage | 99.9% of the pool | 10-55 s on 2-3 cores | none (no replay, no pairing) | 1-2 wk harness + Java | 0 | no swap loop; 450,000 games = 9-48 days |
| Forge as offline referee (spec s.20, Task 8b) | n/a (a check, not a pilot) | 99.9% | 10-55 s | unpaired | 1 wk + Java | 0 | agreement proves agreement; draws at `-c` |
| XMage via a Java harness | stronger (minimax) two-player AI; crude pod targeting | 97.3% of the pool | minutes (18 s per decision at skill 6) | undocumented | 2-4 wk + a Maven build of 32k classes per release | 0 | no batch mode exists; a harness nobody has written |
| Extend the regex parser (a) | pilot unchanged | ~93-95% read / 50-60% parsed at the plateau | 4 ms | full | 4-8 wk to the plateau | 0 | the long tail never ends (three grammars stalled there) |
| Forge-script interpreter (b) | pilot unchanged | top-50 ApiTypes = 86.8% of the pool fully | 4 ms once built | full | 3-6 mo on an engine that first gains a stack and zones | 0 | a second rules engine; GPL on the inputs; format drift |

Legend: "How well it plays" is relative to today's pilot, judged from the published evidence in (b) and (c), not
measured here. "Card coverage" is the share of the WotC pool the simulator can play with its text honoured. "Speed"
is per four-player game. "Determinism" asks whether a one-card swap still leaves every game identical until the
card is drawn. "Build time" is developer time with an AI assistant. "Running cost" is money, not CPU. Every
estimate in this table is `[INFERRED]`; the coverage figures rest on the local measurement and on `forge_stats.py`.

---

## Recommended path

One path, in order. Each step says what it unlocks and how it is measured without an AI judge. Files are named
where the notes name them; new files are marked "(new, name proposed)".

1. **The mirror-pod harness (measurement first).** A script (new, name proposed `scripts/pilot_ab.py`) that plays
   pilot A and pilot B on the same 66 WotC decks, the same seeds, every seat in turn, the same three fixed
   opponents, and reports the paired win-rate difference, the paired end-turn difference, the measured ρ, and a
   placebo seat check, pre-registered (read point, success criterion) the way Playgroup's experiment is. 66 x 4 x
   100 = 26,400 pairs, about 3.5 minutes of one core at 4 ms a game. Unlocks: every later step gets a number. Measured
   by: nothing yet; this is the instrument. Also add Playgroup's five aggregates (seat ladder, mulligan share, opener
   land histogram, lands-vs-win curve, Sol Ring's cast-turn shape) as report-only lines in the calibration output.
   About 1 week `[INFERRED]`.
2. **Heuristic pilot upgrades in `pcb/playtest.py`**, with Forge's two controllers and the Commander
   threat-assessment rules as the template: the aggression ladder, blocker reservation against each opponent's
   next swing, danger escalation in blocks, held removal keyed to unblockable threats, mana reserved after a
   threshold turn, a per-opponent threat score for attack and removal targeting, and Forge's creature value table.
   Each as a labelled hypothesis in `data/playtest.json`, like the pilots' four existing ones, each with a test in
   `tests/test_playtest.py`. Unlocks: fewer games decided by a bad attack, so every pace reading gets less noisy.
   Measured by: step 1's paired difference; then a `scripts/calibrate_playtest.py` run (20-30 minutes of CPU on the 2026-10-20 runs) and
   the model re-certified under the gates already in the project (66 decks kept, Spearman >= 0.85 between halves,
   the per-hole certification bars). 1-3 weeks `[INFERRED]`.
3. **Engine growth, bucket by bucket, from the measured counts**, in `pcb/playtest.py` and `pcb/simcards.py`:
   a condition evaluator with a small closed grammar (525 lines; replaces the half-the-time and from-turn-6
   hypotheses), counters other than +1/+1 (468), an exile zone with return-or-play (266), sacrifice as a cost (177),
   recursion to hand or battlefield (156), copies (144), control change (33), and the alternate-win state check,
   which this report leaves to the separate proposal and sequences here. Each bucket lands with the cheap regex
   templates that read it (option (a) for the top templates: the keyword-cost lines, simple ETB / attack /
   activated lines in the "other" bucket) and a `PARSER_VERSION` bump. Unlocks: the 402 unmodelled cards' solo
   unlocks (for-each 50, conditions 46, exile 34, copy 32, counters 32, recursion 21) and the 34 vanilla commanders'
   lines. Measured by: parsed share and "cards whose play changed" reported separately; per-card fixture tests in
   the gate (new, name proposed `tests/test_simcards_cards.py`, one row per card); the calibration re-run and
   re-certification after each version. 6-10 weeks for these buckets, without a true stack `[INFERRED: the
   card-reading note's 1-3 days per simple bucket and 4-8 weeks to the regex plateau, plus engine verbs]`.
4. **LLM-written per-card scripts (option C), once the schema can say what the cards do.** Start with the 65
   commanders with unread lines and the 402 unmodelled cards, then the rest of the 3,111 pool cards. API key, Batch
   API, Haiku 5.5 or Sonnet 5.5 ($1.60-$32 for the pass; Opus $64 if the cheaper models fail validation), keyed by
   hash(Oracle text, schema version, model id, prompt version) into a committed cache like `data/cache/designer/`,
   a `SCRIPT_VERSION` next to `PARSER_VERSION`. Validation in code: schema check, the fixture tests from step 3,
   Forge's scripts read privately as a field oracle (new, name proposed `scripts/oracle_forge.py`, never shipping
   the files), agreement with the regex reader, generate-twice self-consistency, and `describe()` for the owner's
   review. No script carries a value or priority number. Throughout, option D: the parser's own rules extended
   with an AI assistant under review and the regression suite. Unlocks: the long tail the regex cannot reach,
   per card, once. Measured by: first-try and after-one-repair fixture pass rates (the number this research could
   not find published), the Forge-oracle disagreement rate, and the calibration re-certified. 2-4 weeks for the
   schema growth and the harness, days for generation `[INFERRED]`.
5. **The per-card statistics table and the fitted threat scorer**: the "gets smarter as it plays" loop. A script
   (new, name proposed `scripts/fit_pilot.py`) reads the previous calibration's round logs, writes a versioned JSON
   next to `data/playtest_model.json` (per-card casts by turn, damage per cast, times removed, the caster's outcome;
   and the logistic weights over the pilot's visible features), with a 500-game floor per card and a seeded
   exploration epsilon used only in data-collection runs. The pilot loads it once per run and never writes it.
   Unlocks: cast priority and removal targeting that reflect what the cards did in this engine, and a multi-seat
   "who is winning" judgment. Measured by: step 1's paired difference against the frozen heuristic pilot; the model
   re-certified after every refit (a refit is a new pilot for all four seats). 3-6 weeks `[INFERRED]`.
6. **Conditional: a one-turn lookahead**, only if step 1 shows the heuristic and fitted pilots have plateaued and
   the owner accepts calibration taking 15-60 minutes on 14 cores. A snapshot/restore layer for the `Sim` state,
   enumeration of this turn's cast sets and attack subsets, the fitted scorer as the evaluator. 2-4 weeks plus
   re-certification `[INFERRED]`. See the runner-up section for the trigger.
7. **Optional, the owner's call: the Forge offline referee** (spec section 20, Task 8b, `scripts/forge_referee.py`,
   `tests/test_forge_referee.py` parsing only), once Java 17+ is installed: one pinned release, `.dck` export, 10
   decks x 200 games overnight at `-c 600` with draws recorded separately, rounds from the Turn lines, Spearman per
   category against the engine. Unlocks: pace and closing holes may drive a swap when Spearman >= 0.6, the bar the
   spec already sets. Not a pilot improvement; a check on the whole simulator.

Rough total: steps 1-5 are about 4-6 months of developer time with an AI assistant, part of it parallel (step 5's
logging can land with step 2) `[INFERRED: the sum of the step estimates]`. Running cost in dollars: $2-$130 once
for the script pass (step 4), $0 for everything else; CPU: a 20-30 minute calibration per pilot or reader version,
minutes per mirror-pod run. No new dependency is needed for a linear scorer; numpy would be the owner's call only
if a small network is ever wanted.

Where a note recommends otherwise: the card-reading note puts the engine work before any pilot work ("the reader
can only describe what the engine can do"); this report puts the heuristic pilot first because it is weeks, needs
nothing from the reader, gets a number from step 1 immediately, and stays valid after the reader grows; the caveat
is that every pilot number must be re-measured after each reader version, which the re-certification already
forces. The data note sized the mirror pods at 3,200 pairs on a per-game cost this report corrects (section "Where
the simulator stands today"), so this report asks for a larger set. The LLM note ranks D before C; this report
agrees and makes D continuous.

What this path deliberately leaves out: a true stack with priority passes (the largest engine item; the pilot has
no instant-speed policy to use it, and counterspells are 8 pool cards), politics and deals, MCTS, self-play RL, any
live model call at game time, any Forge script copied into the repo, and any AI-written play script with a quality
number. What it does not reach, said plainly: no path makes a bot "learn Magic" from scratch; the reader caps the
pilot and the engine caps the reader, so the bots will play the cards the schema can say and no others; "gets
smarter as it plays" is a table refitted between runs and frozen during them, not a bot learning mid-game; Forge
cannot be the loop's engine; and nothing here judges a deck. The owner stays the only judge.

---

## Runner-up, and when it wins

The runner-up is the search pilot: the one-turn lookahead (step 6) built before the reader work of steps 3-4, with
the fitted scorer as its evaluator. It has the best measured record per unit of compute in the card-game AI
competitions (search-based agents won every LOCM v1.2 edition at 86-94%), it keeps determinism, and it needs no
money `[VERIFIED: https://ar5iv.labs.arxiv.org/html/2305.11814; INFERRED for the fit]`. It loses to the
recommendation today because its gain is capped by a reader that plays 46% of creatures as vanilla, and because it
multiplies every calibration's CPU by 10-40x.

It should replace the recommendation's order when all three of these hold, each a code count, none a judgement
`[INFERRED thresholds, to be set before the first read, Playgroup-style]`: (1) two successive heuristic or fitted
pilot versions each show a paired win-rate gain under 1 pp on the 26,400-pair mirror run, with the 95% interval
excluding 2 pp (the rules have plateaued); (2) the round log's "lethal available but not taken" count (the damage
`_forecast` already computes under the defender's deterministic blocks, compared with the target's life) still
exceeds 3% of the deck under test's turns from round 8 on (a planning failure a rule did not fix); and (3) the
owner accepts calibration at 15-60 minutes on 14 cores. If (1) and (2) hold but a Forge referee run (step 7) shows
Spearman under 0.6 between the sim's and Forge's pace rankings, the reader work stays first: the miss is fidelity,
not planning.

---

## What this research could not settle

The unresolved items that bear on the decision, with the one-evening check that settles each:

| Item | Why it matters | The check |
|---|---|---|
| Forge timing on this Mac: the median of 10-55 s, the share of games hitting `-c 600`, whether `-XX:ActiveProcessorCount=1` keeps a game on one core `[UNRESOLVED]` | sizes the referee's overnight budget (720 vs 2,160 games/hour) | needs Java 17+, the owner's call; one evening with 4 `.dck` files and 50 games |
| Whether Forge can take a pre-ordered library (a scripted `Random` into `Zone.shuffle`) `[UNRESOLVED]` | the only way a Forge game could ever be paired | a Java harness; not worth it unless the referee proves valuable |
| Forge's hybrid/full simulation mode strength `[UNRESOLVED]` | moot: `sim` never turns it on | none |
| The pair correlation ρ and the per-game SD of end turn in this simulator `[UNRESOLVED]` | fixes the mirror-pod game count | step 1's first run reports both |
| mtg-compiler's pass rates and whether its typed AST maps onto the Sim schema `[UNRESOLVED]` | could save the schema design in step 3 | one evening reading its `src/` and running its tests |
| First-try semantic correctness of LLM-written scripts in the Sim schema (no published number) `[UNRESOLVED]` | decides Haiku vs Sonnet vs Opus for step 4 and whether C beats regex-only | a 100-card pilot batch with the fixture tests, before the 3,000-card pass |
| Whether Playgroup would share per-game replays `[UNRESOLVED]` | the only route to human turn-by-turn Commander data | an email to the address on its About page |
| Max-plan monthly API credit amounts after 2026-10-07 `[UNRESOLVED]` | whether step 4 costs anything out of pocket | a read of the support article when it states them |
| XMage's determinism and stock AI wall-clock `[UNRESOLVED]` | only if XMage ever replaces Forge as referee | a Java harness; skip |
| Forge's `-p 4` for Commander | settled by reading `SimulateMatch.java`: four `-d` decks are four players; `-p` is tournament pairing size `[VERIFIED]`; the data note's doubt is withdrawn | none |

Where the notes disagreed, which this report trusted and why: the per-game cost (4 ms, the brief and the
calibration's own game counts, over the data note's 0.44 s); the `-p 4` question (the file over the wiki page); the
engine-first vs pilot-first order (resolved above by cost and by the re-certification that re-measures pilots after
every reader change).

---

## Sources

**Rules engines (Forge, XMage, Magarena, others)**
- https://github.com/Card-Forge/forge and the sparse clone at commit 5ce64d9 (script counts, Commander rules, the AI module layout)
- https://github.com/Card-Forge/forge/blob/master/forge-gui-desktop/src/main/java/forge/view/SimulateMatch.java (the `sim` syntax, timeouts, players per `-d`)
- https://github.com/Card-Forge/forge/pull/11365 and https://github.com/Card-Forge/forge/blob/master/forge-core/src/main/java/forge/util/MyRandom.java (why `-s` is not a replay)
- https://github.com/Card-Forge/forge/blob/master/forge-ai/src/main/java/forge/ai/AiController.java, AiAttackController.java, AiBlockController.java, CreatureEvaluator.java, simulation/GameStateEvaluator.java, simulation/SpellAbilityPicker.java (the AI's structure and the templates for the heuristic upgrade)
- https://github.com/Card-Forge/forge/wiki/ai and https://github.com/Card-Forge/forge/wiki (documented weaknesses, the headless mode)
- https://github.com/Card-Forge/forge/blob/master/forge-game/src/main/java/forge/game/GameLogFormatter.java (the two-player turn formula)
- https://github.com/robmillersoftware/mtg-deckbuilder/pull/61 and its `forge.py` (the only published batch throughput and invocation)
- https://github.com/Card-Forge/forge/blob/master/LICENSE and https://www.gnu.org/licenses/gpl-faq.html (GPL, shell-out vs copying)
- https://github.com/magefree/mage and the blob-less clone at 297d2d2; ComputerPlayer6.java, ComputerPlayerMCTS.java, SimulatedPlayer2.java, the `Mage.Tests` base classes, `Mage.Verify` (XMage's AI, harness, composition, tests)
- https://github.com/magefree/mage/wiki/Development-Testing-Tools (headless test mode)
- https://github.com/jackmaiorino/mage and https://github.com/WillWroble/MageZero (XMage RL forks' speeds)
- https://github.com/magarena/magarena, its releases page, and `DeckStrCal.java` (two-player only, dormant, the batch tool)
- https://www.slightlymagic.net/wiki/List_of_MTG_Engines (the dead engines' table)
- https://github.com/altf4/rustmage, https://github.com/lcmaier/MTG-Ichor, https://github.com/benprew/mage-go (the newer engines)
- https://arxiv.org/abs/2605.06066 (the one MTG RL benchmark)

**A smarter pilot**
- https://eprints.whiterose.ac.uk/75050/1/EnsDetMagic.pdf (Cowling, Ward and Powley 2012: MCTS on a creatures-and-lands Magic, card choice only)
- https://ar5iv.labs.arxiv.org/html/2305.11814 (Legends of Code and Magic: search-based agents won every v1.2 edition)
- https://ar5iv.labs.arxiv.org/html/1808.04794 (Święchowski et al.: the value-network improvement loop, the board solver, simulator speeds)
- https://www.cs.unh.edu/~ruml/papers/duelyst-cog-23.pdf (one-ply Monte Carlo at 13 s per action)
- https://www.slideshare.net/slideshow/building-a-state-of-the-art-ai-to-play-magic-the-gathering/38744310 and https://www.slightlymagic.net/forum/viewtopic.php?p=116519 (Magarena's MCTS and its "bad plays when losing")
- https://github.com/gamerpuppy/sts_lightspeed and https://huggingface.co/Jialeiv/sts-rl-agent (a compiled simulator's speed; the cheapest learned win; the judgment-vs-planning lesson)
- https://ar5iv.labs.arxiv.org/html/2106.06135, https://ar5iv.labs.arxiv.org/html/2303.04096, https://ar5iv.labs.arxiv.org/html/2303.05197, https://ai.meta.com/blog/pluribus-first-ai-to-beat-pros-in-6-player-poker/, https://arxiv.org/abs/1902.10565 (self-play RL compute floors and the multiplayer caveats)
- https://arxiv.org/html/2605.06066v1 (PPO vs scripted heuristic per archetype)
- https://manifund.org/projects/reproducible-research-on-self-play-generalization-in-magic-the-gathering (a two-year MTG kernel with no results yet)
- https://content.iospress.com/articles/icga-journal/icg36102 and https://dke.maastrichtuniversity.nl/m.winands/documents/Multi_Overview.pdf (max^n vs paranoid in multiplayer search)
- https://articles.starcitygames.com/select/using-17lands-com-as-a-resource-to-improve-at-limited/ (the per-card statistic precedent and its 500-game floor)
- https://raw.githubusercontent.com/Card-Forge/forge/master/forge-gui/res/ai/Default.ai (the tunable profile)
- https://blog.cardkingdom.com/threat-assessment-in-commander/, https://draftsim.com/mtg-commander-threat-assessment/, https://edhrec.com/articles/am-i-the-bolas-win-rate-threat-assessment (codifiable Commander threat rules)

**LLM pilots and the hybrid**
- https://arxiv.org/abs/2402.01118, https://arxiv.org/abs/2503.04094 (PokeLLMon, PokeChamp)
- https://arxiv.org/html/2605.29653v1 (PTCG-Bench: the harness ablation)
- https://news.ycombinator.com/item?id=47049227, https://github.com/GregorStocks/mage-bench, https://benchmarklist.com/benchmarks/mage_bench_season1/ (MageBench: costs per game, the Opus blunder judge)
- https://news.ycombinator.com/item?id=48492177 (MTG Bench: the gpt-5.5 judge, tool-sequencing failures)
- https://github.com/zachmay/mtg-bench (a Forge bridge with no published results)
- https://platform.claude.com/docs/en/about-claude/pricing, https://platform.claude.com/docs/en/api/rate-limits, https://platform.claude.com/docs/en/build-with-claude/prompt-caching, https://platform.claude.com/docs/en/build-with-claude/batch-processing (prices and limits, read 2026-10-20)
- https://platform.claude.com/docs/en/api/messages/create (temperature deprecated; not deterministic at 0; model end-of-life dates)
- https://code.claude.com/docs/en/costs, https://code.claude.com/docs/en/headless, https://code.claude.com/docs/en/legal-and-compliance, https://www.anthropic.com/legal/consumer-terms, https://support.claude.com/en/articles/15036540 (thinking always on; `--bare` with an API key; the subscription terms)
- https://artificialanalysis.ai/models/claude-sonnet-5-5-low, https://artificialanalysis.ai/models/claude-opus-5-5-low, https://artificialanalysis.ai/models/claude-haiku-5-5-low (latency)
- https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference (80 distinct completions at temperature 0)
- https://slightlymagic.net/forum/viewtopic.php?f=52&t=22473 (ForgeScribe), https://ar5iv.labs.arxiv.org/html/1603.06744 and https://arxiv.org/pdf/1812.01194 (card2code exact-match rates), https://huggingface.co/Tagashy/wyrmling-mtg-dsl (parse vs exact match, unresolved), https://github.com/snowfoxbuilds/SilverquiLLM-bench (hidden test suites, the "broken" term)
- https://boggs.tech/posts/large-language-models-for-magic-the-gathering/ (MTG-Eval's GPT-4 grader, as a judge precedent to avoid)

**Reading the cards**
- Local measurement: `measure_parser.py`, `other_bucket.py`, `forge_stats.py` (scratchpad, not committed) over `pcb/simcards.py`, `data/precon.db`, the Forge sparse clone and the XMage blob-less clone
- https://github.com/Card-Forge/forge/wiki/Card-scripting-API and the in-repo `docs/Card-scripting-API/` (the script format)
- https://api.scryfall.com/cards/named?exact=Triskaidekaphile, https://mtgjson.com/data-models/card/card-atomic/ (the structured fields)
- https://scryfall.com/blog/a-belated-year-in-review-152 (Tagger)
- https://github.com/Zannick/demystify, https://github.com/eirc/spells, https://www.slightlymagic.net/forum/viewtopic.php?p=222693 (the stalled grammars)
- https://gitlab.com/Tagashy/mtg-compiler (the live Oracle-text compiler; pass rates unresolved)
- https://journals.flvc.org/FLAIRS/article/view/133044 (code generation for card games with complex APIs; numbers unresolved)

**Data and measurement**
- https://playgroup.gg/about, https://playgroup.gg/legal, https://playgroup.gg/tos, https://playgroup.gg/commander/turn-order, https://playgroup.gg/commander/turn-order/experiment, https://playgroup.gg/commander/how-many-lands, https://playgroup.gg/commander/precons, https://playgroup.gg/commander/power-level, https://playgroup.gg/commander/game-changers, https://playgroup.gg/cards/sol-ring, https://playgroup.gg/commander/deck-template, https://playgroup.gg/playgroup-live, https://playgroup.gg/research (everything Playgroup publishes; CC BY 4.0; no API)
- https://edhrec.com/terms, https://edhrec.com/top/salt (no game data; terms forbid automated queries)
- https://raw.githubusercontent.com/rconroy293/mtga-log-client/master/README.md (17lands is Limited only)
- https://magic.wizards.com/en/news/announcements/commander-brackets-beta-update-october-21-2025 and https://magic.wizards.com/en/news/announcements/introducing-commander-brackets-beta (WotC's turn statements)
- https://github.com/official-stockfish/fishtest/wiki/Fishtest-mathematics, https://github.com/official-stockfish/fishtest/wiki/Creating-my-first-test, https://raw.githubusercontent.com/cutechess/cutechess/master/docs/cutechess-cli.6.txt (the chess standard: pairs, mirrored colours, SPRT)
- https://arxiv.org/pdf/2305.11814 section IV-B (identical card ordering, mirrored matches)
- https://www.microsoft.com/en-us/research/project/trueskill-ranking-system/ (free-for-all rating, games needed)
- https://en.wikipedia.org/wiki/Binomial_proportion_confidence_interval (Wilson and Wald intervals)

**Project files read for this report**
- `pcb/playtest.py` (docstring: what it plays, what it cannot, the seeding), `pcb/simcards.py` (docstring: what it cannot read), `scripts/calibrate_playtest.py` (docstring: the games per calibration, the gates), `docs/superpowers/specs/2026-10-19-playtest-design.md` section 20 and `docs/superpowers/plans/2026-10-19-playtest.md` Task 8b (the Forge referee as planned), `CLAUDE.md` (the owner's rules and the playtest section)

---

## Addendum, 2026-10-21: Forge's card scripts as the reader, measured

The owner asked whether Forge's card database (github.com/Card-Forge/forge, `forge-gui/res/cardsfolder`, 34,091
plain-text scripts) can feed the robot directly, before any cheat sheets are written. Measured on the sparse clone
from 2026-10-20 with a scratch script (`forge_cmdrs.py`, not committed): each script's ApiTypes and trigger modes
were sorted into three tiers against the simulator's own vocabulary (`simcards.WHENS` / `EFFECTS`): "today" = every
effect and trigger already has a word in the simulator; "step 1" = needs only the engine moves of the recommended
path's step 3 (sacrifice, other counters, conditions, exile and return, dig, discard, explore, tap); "beyond" =
needs a concept the engine lacks (copies, delayed triggers, goad, the Ring, proliferate, choices, monarch, votes)
`[VERIFIED: measured locally, forge_cmdrs.py]`.

| | today | step 1 | beyond | no script |
|---|---|---|---|---|
| The 79 WotC commanders | 17 | 26 | 36 | 0 |
| The WotC pool, 3,111 cards | 1,329 (43%) | 740 (24%) | 1,040 (33%) | 2 |

Against the regex parser's labels: of the 17 "today" commanders only 1 is fully parsed today and 7 are played as
vanilla bodies (Sam, Loyal Attendant: a Food token at the beginning of combat is one `Token` line; Dogmeat, Teval,
Omo, Heroes in a Half Shell, Captain America, Zhulodok), so a translator from Forge's fields into the Sim schema
would read 17 commanders at once and 43 (54%) after step 3's engine moves, where the regex reads 14
`[VERIFIED: measured locally]`. The tiers count effect and trigger names only; a translator must also map the
selector syntax (`Creature.Pirate+Other+YouCtrl`), `Defined$` / `ValidTgts$` and the common `Count$` heads, so the
counts are upper bounds `[INFERRED]`. The "beyond" third needs engine work under every reader, Forge included.

What this changes in the recommended path (step 4): read Forge's scripts first, by a translator (new, name proposed
`pcb/forgeread.py`) that maps the common ApiTypes, modes and parameters into `Ability` records and leaves anything
it cannot map as unread, exactly as the regex does; keep the regex as the fallback; send to Claude only the cards
left unread by both. That cuts the cheat-sheet pass to the tail, makes the common cards deterministic and free, and
gives every new set a human-written source within days of release. Licence: the project's GitHub repository is
private (`gh repo view`, 2026-10-21), so private use needs nothing; to keep publication possible, the Forge checkout
and the translated records live under `data/raw/` and `data/cache/`, which are gitignored, and are regenerated
locally, so no GPL-derived data is ever committed `[VERIFIED: .gitignore; INFERRED from the GPL FAQ]`. The
translator is 1-2 weeks for the top 30 ApiTypes and their parameters `[INFERRED]`.
