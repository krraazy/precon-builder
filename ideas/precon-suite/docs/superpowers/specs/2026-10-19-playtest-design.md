# Playtest: simulated games, why a deck misses its pace, and reslotting until it passes

Status: built, 2026-10-20 (Tasks 1-9 of the plan; Task 8b, Forge, not built: no Java on this Mac). Calibration result:
uncalibrated (the kappa fit is flat, WotC pods run to a median of 13 rounds against Playgroup's 9, KO causes 92% combat),
so the playtest reports and the loop swaps nothing until the engine's pilots are fixed; see CLAUDE.md "Playtest".
Design approved in chat by the user ("nothing, build it") after three playbacks; this document writes that down for the
builder. The user's words are quoted where they set a requirement.

## 1. Intent

The builder makes decks that look right on paper (counts inside WotC's ranges, a card web, a theme). Nothing yet asks
whether the deck *plays*: "is the deck being tested in the matrix to see how fast it finishes opponents and if the
mechanics work cohesively together for a fluent experience?"

The user wants the builder to test each deck with math in code ("using math in the matrix instead of calling a
separate tool unless that's the most efficient way"), and when it fails, to "ask itself why the deck isn't performing
to find the holes ... am I drawing too much? why don't I have enough creatures? why isn't my board big enough or my
strategy working or doing something ... then we reslot cards and do the same tests until we pass a certain
percentage." Fixes follow the player's questionnaire, and "if the swap affects flavor we need to try and search for
something to replace it that matches; if not we do what's best for the deck."

## 2. Goals

- G1. Simulate many games of a built deck, in code, with a normal amount of interaction from three opponents.
- G2. Measure pace against the user's target: "game should end somewhere between 10-15 or taking one person out by
  turn 8 if the game has a normal amount of interaction".
- G3. When the deck misses, diagnose why from what happened in the games, in the user's categories: mana, cards
  (drawing too much, nothing to cast), board (too few creatures, too small), strategy (the commander's engine not
  firing, payoffs without enablers), closing (a board but no kill).
- G4. Reslot cards to fill the diagnosed holes, re-run the same tests, and loop until the deck passes a set share of
  games, or stops improving; then say which holes it couldn't fill.
- G5. Every swap carries the finding behind it, in plain words with numbers from the games, and the result is saved
  as a revision the player can undo (like Tune).
- G6. The Step 2 questionnaire steers the fixes; flavor first, then function, for every replacement.

## 3. Non-goals

- Not a rules engine. It doesn't play Magic card by card with the stack, priority or exact text; it models what each
  card contributes (mana, cards, bodies, damage, the commander's engine) from facts code already reads.
- No AI anywhere: no Claude call to simulate, diagnose, score, grade or pick. The user is the only judge of deck
  quality; the playtest is a code check, like the rule checks.
- It doesn't model opponents' actual decks, politics, or the player's own skill.
- It doesn't replace the user's own playtests: the feedback form's playtest log stays the ground truth, and the
  simulator's parameters are hypotheses to calibrate against it.

## 4. Anti-goals (would make this a failure even if it technically works)

- Swaps that cut the player's cards: pets, picks, hand swaps, cards cut by hand coming back, never-play cards coming
  in, Design mode's concept cards.
- A deck that "passes" by turning into an EDHREC goodstuff pile: flavor must be searched first on every swap.
- Swaps whose reason is a number the player can't check ("score 0.73"). Each reason is a game finding.
- Counts pushed outside WotC's ranges (or the tuned profile's, once tuned), or bracket rules broken.
- Overfitting: a swap kept because the simulator rewards something unreal (noise, or a parser artifact).

## 5. Constraints

- Code only; Python stdlib (no new dependencies); offline after the card DB and cached EDHREC pages.
- Fast enough to run in the request: a full test in a few seconds, the whole reslot loop well under a minute.
- Deterministic: the same deck and settings give the same games (seeded), so a re-run is comparable and tests are
  stable.
- Every number (interaction rates, thresholds, pass share) is data, labelled a hypothesis, in one place, calibrated
  against WotC's 75 modern precons and then the user's playtest logs.
- Bracket rules, `rules.enforce` invariants and Tune's protections (pets, picks, `cut_by_hand`, never-play, Design
  `keep`) hold for every swap.

## 6. Shape

Five new pieces, all Python stdlib, offline, no Claude call. Each mirrors something the repo already does.

| Piece | Does | Modelled on |
|---|---|---|
| `pcb/simcards.py` | Reads each card once per deck into a `Sim` record: mana facts, body, abilities with timing, subject, effect and amount; a quality label. `PARSER_VERSION`. | `web.tags` (cached per card) |
| `pcb/playtest.py` | The seeded game engine (me + 3 opponents), per-game logs, aggregates, the verdict. | new |
| `pcb/diagnose.py` | Turns failing games into holes in the user's five categories, each a plain-words finding with numbers. | `impact.notes` (code-only notes) |
| `pcb/reslot.py` | The loop: fix the top hole with a flavor-first swap, re-test, repeat; then `rules.enforce`. | `tune.tune` |
| `data/playtest.json` + `data/playtest_model.json` + `scripts/calibrate_playtest.py` | Hand-set hypotheses; numbers fitted on WotC's 75 modern precons. | `profiles.json`; `analyze_web.py` -> `web_model.json` |

Surfaces copy Tune: `POST /api/playtest` (a background job with progress, like the Design build), a Playtest panel
next to the Tuned panel, a sidebar line, `## Playtest` in the review file, `state["playtest"]` saved with each
revision, and CLI flags. `builder.build` / `fill_deck` are untouched (the regression test and backtest numbers hold).

Prototypes from the design phase (session scratchpad, not repo code; reference only): `fidelity/` (engine, ~1 ms per
game), `diag_design/` (diagnosis and a toy loop), `calib_skeptic/` (calibration and noise probes).

## 7. Card model (`simcards.compile_card(cdb, card, info, trig) -> Sim`)

Cached per (oracle_id, commander key). Built on existing reads: `web._text` (lower-cased, reminder stripped, own name
as `cardname`), `tune.always_tapped`, `roles.land_kind`, `builder._is_fixer`, `builder.BASICS`, `engine.read_trigger`
/ `fires`, `curate.performs`, Tagger tags.

- **Cost**: generic, colored pips (hybrid -> the first identity color), X flag, cmc. Commander tax on recasts.
- **Lands**: colors = `produced_mana` ∩ identity ("any color" and WUBRG lists become the identity); tapped =
  `always_tapped` OR `land_kind == "tapped"`; fetches put a basic of a missing color in tapped. Builder basics are
  stubs: map by name through `builder.BASICS`, expand qty into library positions. Spell//land MDFCs keep a land face
  and are played as a land when no land is in hand and fewer than 5 are out.
- **Mana sources**: rocks and dorks from "add {..}" text with amounts (Sol Ring = 2), Treasures as wildcards, cost
  reducers only from text with an amount (Herald's Horn reduces, never adds mana).
- **Body**: power/toughness ints; `*` reads "equal to the number of X you control" where it can, else
  `max(1, cmc-1)/max(1, cmc)` flagged estimated. Keywords from a whitelist (Scryfall's list mixes in action words):
  flying, menace, unblockable, trample, haste, deathtouch, lifelink, first/double strike, vigilance, defender, reach,
  hexproof, indestructible, infect, toxic, can't block; "cardname can't be blocked" from text; types incl. changeling.
- **Abilities**: `(when, subject, effect, amount)`.
  - when: spell, etb, static, activated ({T} and mana cost parsed), self attack / combat damage, any creature (of a
    subject) attacks / deals combat damage, equipped creature, enters (subject), dies (subject), upkeep, end step,
    begin combat, cast (subject), landfall, on draw, on life gain.
  - effects: mana, land (Cultivate-style), treasure, tokens (count, p/t, keywords, types, tapped and attacking), draw,
    drain (each opponent), burn (one target), gain life, mill, +1/+1 counters, anthem (+p/+t, scope, "other"),
    one-turn team pump, grant keyword, equip bonus/keyword/cost, cost reduction, removal, wipe (one-sided flag),
    counterspell, protection, extra combat, poison/infect.
  - amount: an int, X (all remaining mana), a count ("the number of Goblins you control"), or damage dealt (mill
    per damage).
  - subject markers: `nontoken` (so Lathliss doesn't loop on its own Dragon tokens), "only once each turn", "the
    chosen type" (= the commander's types).
- **Tokens are vanilla records** (p, t, keywords, types): they never inherit their maker's abilities (prototype: a
  Krenko board tripled and games took 2.6 s when they did).
- **Role defaults**, only when no effect was read and `curate.performs(card, role)` is true: removal removes one
  blocker; a wipe only if the text mentions creatures; draw draws 1; ramp is one extra mana.
- **The commander** compiles with the same function, so its statics, triggers and activations work (Anowon's Rogue
  anthem and mill-per-damage, Krenko's {T} tokens, Lathliss's Dragon trigger), which `read_engine` misses today.
  `engine.fires` still marks which cards fire its trigger (for diagnosis and flavor).
- **Planeswalkers**: each `[+N]:` line is an activated ability used once per turn; loyalty isn't modelled.
- **Quality label** per card: parsed (every line read), partial, vanilla (a body, abilities unread), unmodelled. The
  unread lines are kept for the report.

## 8. The game (`playtest.play(sims, cmdrs, params, seed) -> GameLog`)

- **Randomness**: independent streams `random.Random(seed*16 + k)` (shuffle, my choices, each opponent); never
  `hash()`. The library is a permutation of deck positions, so a swap puts the new card at the cut card's position and
  every game stays identical until it's drawn (prototype: paired noise fell 2.5x).
- **Setup**: my seat drawn 0-3; every seat draws on its first turn (revised 2026-10-20: the build had seat 0 skip
  it, the two-player rule; CR 103.8c and Playgroup's turn-order page say nobody skips in a pod). Keep 2-5 lands (an MDFC counts); otherwise one free
  mulligan, then London to 6 bottoming the highest-cmc spell (or an extra land); keep any 6.
- **My turn**: untap; upkeep triggers; draw; land drop (the land adding a color the hand needs, untapped first; a
  tapped land when nothing castable needs it this turn); then a cast loop in priority order:
  1. mana, land and Treasure effects while turn <= 6;
  2. the commander as soon as it can be paid;
  3. creatures and token makers, highest cmc first (style "wide": token makers first);
  4. engine permanents (anthems, equipment, draw / drain / mill engines, extra combats);
  5. one-shot draw when the hand is 3 or fewer or nothing else casts;
  6. other proactive spells (burn to face only when it's lethal). X spells spend all remaining mana.
  Held, never cast proactively: counterspells and protection (they answer removal and wipes aimed at me, if their
  mana is left up), instant removal. Removal goes on the target opponent's biggest blocker when that blocker would stop
  an attack; a one-sided wipe when the target has 2+ blockers; a symmetric wipe only when opponents' blockers total 7+
  and my board power is under 6. Then {T} abilities (token, draw, drain) on a body that wouldn't deal more by
  attacking; equip and auras on the best evasive body. Unspent mana is logged.
- **Combat** (1 + up to 2 extra): target = the living opponent with the fewest turns to kill (life / my damage, poison,
  commander damage, library / mill), ties to fewer blockers. A body attacks if it's evasive against that opponent's
  blockers, survives their best blocker, trades up, is a token while the commander rewards attacks, or if total power is
  lethal (then everything attacks). Revised 2026-10-20 (calibration open work, H1, `data/playtest.json`
  `engine.target_by_through` and `engine.attack_exchange`): "my damage" in the clock is the damage my attackers would
  connect for under that opponent's own blocks (the block rule is deterministic, so the pilot foresees it), ties to
  lower life; and the bodies the per-body rule leaves home join the attack when the damage they add is at least the
  power the attack loses (my dying attackers minus their dying blockers; the even exchange, chosen a priori). The
  per-body rule above still decides who attacks regardless. The opponent blocks greedily: kill-and-survive first, trade only against power 3+,
  chump only when unblocked damage is lethal; flying needs flying/reach, menace needs 2. Damage: trample overflow,
  double/first strike, deathtouch, lifelink, infect/toxic to poison, commander damage tracked (21 = out). Attack and
  combat-damage triggers fire (once per combat for "one or more", per creature for "each"); deaths fire dies
  triggers; the commander returns to the command zone.
- **Second main**, end-step triggers, discard to 7 (lands and cheap spells first, logged).
- **Events**: entering fires etb, others' "enters" (respecting nontoken / once per turn) and landfall; casting fires
  cast triggers. Trigger depth capped at 8, the board at 80 bodies, identical tokens stacked as one record with a count.
- **Opponent turn** (each living opponent): see section 9; then table pressure.
- **Logged per turn**: lands, mana available and spent, hand size, castable count, colour-blocked spells, bodies,
  board power, damage dealt by source, trigger fires, removal and wipes received, and per card: drawn, cast, turn cast,
  stuck in hand, damage / cards / mana / tokens produced.
- **End**: an opponent is out at life <= 0, poison >= 10, commander damage >= 21 or a draw from an empty library. The
  KO is mine when my deck caused at least half of what they lost on that axis (commander damage and poison always).
  The game ends when all three are out; cap turn 20. Revised 2026-10-20: a life KO's cause is the finishing blow's
  axis (combat, drain or burn: what Playgroup's winning table records; H3a, `ko_cause`), not the axis that took most
  of the life; and the table concedes (H2, `concede_turns` 2) at the start of a round to a seat whose attackers
  would kill every other seat within two swings when the others together could not kill it as fast and none holds a
  wipe: those seats go out that round as its KOs. X burn spells are cast with X = the mana left after the cost (H3b;
  the build cast them with X = 0, so never).

## 9. Opponents and "a normal amount of interaction"

**Revised 2026-10-20 (research check, s.20).** The first engine modelled opponents as rates and never let me die.
Probes on the committed model showed why that can't reach real game lengths: 46% of all table damage landed on my
immortal seat and was wasted, the last opponent could only be killed by my deck (80% of game-ending KOs were mine),
and no interaction level κ (even 0) shortened WotC pods below a median of 11-12 rounds, against the real 9. Mill and
burn never finished anyone (0% vs 21% non-combat endings in real games). So:

- **Opponents are real decks.** Each game draws three of WotC's 75 modern precons from `pcb/wotcdecks.load()`
  (seeded, never the deck under test's own commander), compiled with `simcards` and piloted by the same engine as me
  (one `_Game` state per seat: library, hand, mana, board, life, commander tax). They attack, block, remove, wipe and
  drain each other and me with their own cards. The "mirror" fixed point and the blocker table go away; blockers,
  interaction and table damage now fall out of the decks. The attack target rule is the same for every seat (the
  player closest to dying by the damage that would connect under its blocks, ties to lower life and fewer blockers;
  revised 2026-10-20, H1a). Removal targeting is the same for every seat (the biggest threat
  on the table, with the commander and noncreature-engine bonuses). An opponent's decision depth is the same as
  mine; no seat gets a smarter pilot.
- **I can die.** My life is tracked and checked like theirs; a game where I'm out before the table is cleared ends for
  me there (`end` = the turn I died, `ko1` as earned; a KO by me still counts). The report says how often I died and
  on which turn (median).
- **One knob, κ, scales how often opponents aim interaction at me vs each other**, replacing the interaction scale on
  card rates. Interaction *timing* follows Playgroup.gg's published curves (spot removal rises to a peak on round 7,
  wipes peak on round 7 and stay high; wipe likelihood 1.0x / 1.3x / 2.5x for a target with 0-1 / 2 / 3+ creatures;
  from 21,480 interaction spells in 6,934 tracked games, playgroup.gg/playgroup-live/how-sparring-works, read
  2026-10-20): a held removal or wipe is cast when the curve says so and a target qualifies, not on a flat per-turn
  roll. Rates per 99 cards come from the decks themselves.
- **My answers**: unchanged (a held counterspell or protection card stops one removal or wipe if its mana is up).
- Speed: four piloted seats cost about 4x one; the budget in s.12 is kept by cutting games per test, not fidelity
  (the Python engine ran 0.8 ms a game with one pilot; the target is <= 4 ms with four).

The old rate model (below, kept for the record) is the fallback only when `wotcdecks` can't load (no DB), and the
report then says "opponents modelled as rates".

Rate model (superseded): three opponents built like a typical WotC modern precon. Every rate is a hypothesis in
`data/playtest.json`, derived from facts the repo measures, scaled by one fitted number, the interaction scale κ.

- **Cards they see**: 7 at the start, 1 per turn, plus 1 more with p 0.3. Each is removal with p κ·9/99 (WotC's
  median removal count), a wipe with p κ·3/99, a creature with p 29/99 (median creatures).
- **Blockers**: a creature card becomes a blocker when the opponent can pay for it: its power, toughness, flying/reach
  and mana value are drawn from the real creature faces of WotC's 75 precons (loaded once from `precon_cards`), and it
  enters on the first of that opponent's turns where the turn number >= its mana value, at most one a turn, at most 6
  on board. They die to my removal, combat and wipes, and to the table: each opponent turn every opponent loses one
  blocker with p 0.15 (fights between opponents; hypothesis).
- **Removal at me**: an opponent holding removal aims at my best threat (power, +4 for my commander when it has
  abilities, +2 for any body with abilities; hexproof skipped) with p 1/3, or 0.6 when I'm clearly ahead (my board
  power > 1.5x their average and >= 6). A share of WotC's removal hits artifacts or enchantments (the calibration
  measures it from the 75 precons' Tagger tags): with that share the removal goes to my best noncreature engine
  (anthem, equipment, drain / draw / token engine) instead, when I have one. Otherwise it spends it on someone else
  with p 0.5 a turn, and half the time that kills another opponent's blocker.
- **Wipes**: an opponent holding a wipe casts it from turn 5 when I have 4+ bodies, with p 0.5 per eligible turn. It
  destroys every non-indestructible creature, blockers included.
- **My answers**: a held counterspell or protection card stops one removal or wipe if its mana is up.
- **Table pressure ("the mirror")**: each opponent turn, that opponent deals `mirror[t]` damage to one other living
  player at random (another opponent or me). `mirror[t]` is the median damage per turn that WotC's own precons deal in
  this same engine at this κ: a fixed point the calibration finds, not a free number. So the other three seats are
  typical precons fighting each other and me.
- (Superseded) I never die and opponents don't race me.

## 10. Pace and the verdict

- Per game: `ko1` = the turn my deck eliminates its first opponent (table kills don't count); `end` = the turn the
  last opponent is out (any cause); both None at the cap.
- **On pace** (the user's rule): `ko1 <= 8` OR `10 <= end <= 15`. Ruling (mine, listed in s.18): a game that ends
  on turn 9 with no KO by turn 8 counts as on pace; it is neither slow nor below bracket 2's floor of 8 turns.
- **Too fast** (logged, never a goal): `end < review.GAME_TURNS[bracket]` (8 at bracket 2). The loop refuses a swap
  that pushes the too-fast share above 10%.
- **Per deck** on the report set (section 12): pass share with a Wilson 95% interval, median `ko1` and `end`, mean end
  (capped at 21; far more sensitive to one swap than the share), share with a KO by 8, share ending 10-15, never-ended
  share, too-fast share, how my KOs happened, interaction received per game.
- **Next to WotC**: the deck's percentile among WotC's 75 pass shares under the same model, WotC's p25 / median /
  p75, and the share at κ x0.75 and κ x1.25 (a robustness band). Rankings barely move with κ (prototype Spearman
  0.96) even where absolute shares do (WotC median 97% / 48% / 15% at κ 0.5 / 0.75 / 1.0).
- **Target** (the user's decision, 2026-10-20): **at least as good as 3 in 4 WotC precons**, i.e. WotC's p25 deck's
  pass share from `playtest_model.json` (87% at the 2026-10-20 calibration: WotC's median deck is on pace in 92% of
  simulated games, p25 87%, p75 96%). `data/playtest.json` says `"default_target": "wotc_p25"`, resolved at run time
  (fallback 0.87 without a model). The user can still set a number per run (API `target`, CLI `--target`); it's
  stored in `state["playtest"]`. The panel shows the target as "as good as 3 in 4 WotC precons (87% of games)". The
  earlier 60% default was dropped: real precons miss the pace in about 1 game in 12, so 60% only caught decks far
  worse than anything WotC ships.
- After the s.9 revision every WotC reference number (pass shares, percentiles, p25 target) is recomputed by the
  calibration; the 87% above is the first engine's figure and will move.
- **Pace by bracket**: brackets 1-2 use the user's rule. Bracket 3 and 4 decks (built directly or tuned) use the
  profile's pace in `data/playtest.json` (b3: `ko1 <= 7` or end 8-13; b4: `ko1 <= 6` or end 6-11), labelled inferred.
  Their opponents are still bracket-2 precons (κ is fitted on WotC's decks only), so for brackets 3-4 the playtest is
  **report only** (no reslot) and shows no WotC comparison, saying why.

## 11. Calibration (`scripts/calibrate_playtest.py` -> `data/playtest_model.json`, committed)

1. **Load WotC's 75 modern precons** with real basics (the `analyze_web.deck_web` pattern) and an offline commander
   info builder (no EDHREC). Decks whose parser coverage (parsed + partial + vanilla bodies) is under 80% are listed
   and left out of the fit.
2. **Blocker table**: power/toughness/flying-reach of every creature face in the 75.
3. **Fit κ to real game lengths** (revised 2026-10-20; the first fit's "WotC pods end on turn 12.5" was my
   assumption, and real four-player games are shorter). Ground truth: Playgroup.gg's four-player single-winner games
   (284,950 games, computed 19 Oct 2026 from 577,284 finished multiplayer games; playgroup.gg/commander/turn-order,
   read 2026-10-20): game length `<= 6 rounds 15.5%, 7-9 44.3%, 10-13 34.1%, >= 14 6.1%`, median 9 rounds; and how
   games end (playgroup.gg/commander/how-to-play, 386,128 multiplayer games with a recorded ending, read 2026-10-20):
   combat 53.3%, non-combat damage 20.9%, combo 8.1%, commander damage 8.0%, alt-win 6.6%, mill 1.8%, poison 1.2%.
   A "round" there is one full table cycle, the same as the app's turn. Caveats, recorded in the model file:
   self-logged, all brackets and power levels mixed (a declared bracket explains only 2-3% of the spread), and about
   2.7% of games end in round 1 (concessions or logging noise), so the `<= 6` bucket is read as 13-16%. For κ on a
   grid (0.00-1.50 by 0.10, then +-0.05), run WotC-only pods (the deck under test is itself a WotC precon) and pick
   the κ that minimises the sum of absolute bucket differences against the length histogram; record the KO-cause
   shares at that κ next to Playgroup's (combat, non-combat damage = drain + burn, commander, mill, poison; combo and
   alt-win have no engine counterpart and are left out of the comparison). Recorded in the file and shown in the UI
   as "interaction set so that a pod of WotC precons ends its games like real four-player games (median 9 rounds)".
4. **Holdout and stability checks** (recorded; any failure marks results "uncalibrated"): refit on 2023-24
   releases and check 2025-26 decks' length histogram is within 8 points per bucket of the fit's; two disjoint seed
   sets give per-deck pass-share Spearman >= 0.85; κ x0.75 vs x1.25 rank Spearman on mean end >= 0.85; the pooled
   `<= 6` share is 8-25% and the median end is 8-10 (Playgroup's shape, with room for precon pods being slower than
   the all-bracket mix); KO-cause shares within 10 points of Playgroup's for combat and non-combat damage; at least
   50 of the 75 decks pass the coverage cut. Revised 2026-10-20 (the pods' open work, then the user's mandate to build to the
   experience): under every pilot rule tried (H1-H4, `data/playtest.json`) WotC precon pods end 0-3% of their games
   by round 6, and the table's length depends on κ only through the deck under test's own immunity to removal (κ aims
   removal at my seat alone; with concessions the fit picked κ 0.00 that way). Playgroup publishes no per-bracket
   length (checked 2026-10-20; the site-wide median is 9 rounds, 8.8 on average). So: κ is 1.0 by symmetry and not
   fitted (`--histogram` runs the fit as a diagnostic); the `<= 6` / median shape and the KO-cause comparison are
   recorded and shown as context (`gates: false`), and `calibrated` is the gating checks alone (decks kept, κ's
   status, seed stability, the κ band, too fast). Whether the loop may act is decided hole by hole by the
   certification (s.11.6): a certified hole's swaps run under a calibrated model, the rest stay "seen, not acted
   on". The certification runs 500 games a deck per change (200 left three holes flipping across runs). **Uncalibrated means report only**: the playtest still runs and
   shows its numbers labelled "uncalibrated", but the loop swaps nothing. Making every check pass is not open-ended
   work: fix what a check points at when it's a clear parser or engine gap (planeswalkers, colors, a missed template),
   time-boxed to this build, and ship the label for the rest.
5. **Reference distributions** at κ*, 1000 games a deck: p10/p25/p50/p75/p90 across the 75 decks of each deck's
   pass share, mean end and median `ko1`; for every diagnosis measurement (section 13) the same percentiles of each
   deck's median value, and of each deck's symptom rate (share of its games showing the symptom); the share of WotC
   removal that hits artifacts or enchantments (Tagger tags, section 9).
6. **Certify each hole**: apply a perturbation that should create it to every WotC deck (mana: 6 lands become blank
   4-drops; colors: second-color basics become first-color; flood: 6 spells become basics; clunky: 6 cheap spells
   become 6-drops; bodies: half the creatures become blanks; small board: power halved; strategy: trigger-firing cards
   become blanks, trigger decks only; closing: evasion and anthems removed). A hole is **certified** when the
   perturbation lowers the pass share or raises mean end by > 2 paired SE in >= 80% of decks; the hole is among the
   top 2 holes past WotC's line (rule 2 of section 13, without the target gate: this tests whether the "why" points at
   the right thing) in >= 70% of perturbed decks; and the full rule (target gate included) names it among the top 2
   holes on <= 10% of unperturbed decks (the user's decision, 2026-10-22: the alarm counts the top 2, as naming does;
   before, any firing counted, and under PARSER_VERSION 4 mana screw fired somewhere in the list on 8 of 74 unchanged
   decks, 10.8%, while it was in the top 2 on 4). Holes with no perturbation (too much draw, out of gas, no recovery, stranded payoffs) get one
   where a fair one exists (too much draw: 6 threats become draw-1 cantrips; out of gas: the deck's draw cards become
   blanks; stranded: the producers of the deck's biggest web resource become blanks); otherwise they stay "seen, not
   acted on". Uncertified holes are reported and never drive a swap.
7. Writes `version`, `parser_version` (a test fails when it differs from `simcards.PARSER_VERSION`, forcing a
   recalibration), seeds, κ*, the mirror, the references, certification and the checks, with source and date.
8. **The user's playtest logs** stay manual (no code reads the feedback files): `--show <rev_id>` prints the sim's
   numbers for a saved deck so the user can put them next to the turn they logged; `--kappa X` writes a hand-chosen κ
   with source "user playtests <date>".

## 12. Determinism, noise and runtime

- Seed sets in `data/playtest.json`: **A** (select, 300 games), **B** (confirm, 600), **D** (the net check, 1000),
  **C** (report, 1000). Decisions never use C; the reported number never comes from A, B or D. Same deck + params +
  target = byte-identical record. The builder may change the game counts within the 45 s budget if the noise
  measured in tests says so; the separation of sets may not change.
- Paired comparison by position (section 8) for every swap test.
- Speed target: <= 2 ms a game. A report run (C) <= 2 s; the reslot loop budget 45 s (stops cleanly, says so);
  typical 10-25 s. Calibration is an offline script (minutes).

## 13. Diagnosis (`diagnose.holes(logs, ref, deck_ctx) -> [hole]`)

**The deck against WotC, not only its lost games** (the user's decision, 2026-10-20). Even a weak deck misses the pace
in only 10-15% of games, too few to diagnose from lost games alone (the first certification, with gates on failing
games, certified nothing). So a hole fires when both hold:
1. the deck is below its target (section 10); and
2. the deck's own number for that hole is worse than 3 in 4 WotC precons: its **symptom rate** (share of all its
   games showing the symptom) is above WotC's p75 deck, or, for a measure where low is bad (bodies and power on turn
   8, trigger fires), the deck's median is below WotC's p25 deck. All from `playtest_model.json`'s per-deck references.
Holes that fire are ranked by how far past WotC's line the deck sits (in units of WotC's p25-p75 spread; a rate on the
arcsine-root scale, asin(sqrt(p)), where the spread is never less than the deck's own sampling noise, 1 / (2 sqrt n):
s.18 item 19; a median in its own units). The why-chain
(mana -> cards -> board -> strategy -> closing: each game that missed the pace is put down to its first symptom)
still counts the lost games for the finding sentence. (The lift rule, which dropped a hole whose rate was no higher
in lost games than in games on pace, was removed 2026-10-20: s.18 item 17.) The per-game cut-offs in the table are fixed
hypotheses in `data/playtest.json`. The finding sentence adds the WotC comparison: "... (games on pace: {b} of {np}).
Across all {n} games it happened in {r}% of games; WotC precons: {w}% (3 in 4 do better)." Every hole carries:
category, label, the finding sentence, the numbers, the cut kind and the add kind.

| Category | Question (the user's words) | Per-game symptom | Fix (counts stay inside the ranges) |
|---|---|---|---|
| Mana | Am I stuck on lands? | lands on turn 4 <= 2, or 2+ missed drops turns 2-5 | +1 land (untapped, `tune.land_fits`) if lands < range high, else +1 cheap ramp, else a 3+ cmc ramp card for a <= 2 one |
| Mana | Wrong colors? | 2+ turns (2-8) a spell was affordable by amount, not by colors | land for land: one that makes the short color |
| Mana | Flooding / too much ramp? | 2+ turns (6-10) ending with 2+ lands in hand (was: 3+ mana unspent and nothing to cast; s.18 item 18) | too many lands: cut a basic (if lands > low), add a threat or mana sink; too much ramp: cut the plain highest-cmc ramp (if ramp > low), add a threat |
| Cards | Hand full of cards I can't cast yet? | 2+ turns (2-6) holding 3+ spells the turn's mana doesn't pay for, colors aside (was: 2+ spells, none affordable; s.18 item 18) | a >= 6-cmc theme card for one doing the same job at <= 3 |
| Cards | Drawing too much, too few threats? | 4+ extra cards drawn by turn 8 and <= 3 threats cast | cut the plain weakest draw card (if draw > low), add a threat in the style's direction; at the low: a draw spell for a creature that draws |
| Cards | Running out of gas? | 2+ turns (5-10) starting with at most 1 spell in hand and under 2 lands in hand (was: no spell in hand, not flooding; s.18 item 18) | add draw (repeatable for grind, a creature that draws otherwise) if draw < high |
| Board | Not enough creatures? | bodies on turn 8 at or under WotC p25 | cut the weakest non-body theme card, add a body (wide: token makers; big: power >= 4) |
| Board | Board too small to pressure? | power on turn 8 under WotC p25 (bodies fine) | big: a body with power >= max(4, cmc+1) for the lowest power-per-mana creature that fires nothing; wide: an anthem for the weakest non-body theme card |
| Board | Does my board come back? | after a wipe or big removal, power 2 rounds later < 30% of before; or commander removed 2+ times and recast late | liked counterspell (while removal < high), else protection, recursion (grind), repeating token makers (wide), haste/shroud equipment (commander removals) |
| Strategy | Is my commander's trigger firing? | commander out 3+ of turns 4-10 but the trigger fires on <= 2 | a card that fires it (evasive firers or the `enable` lever first for combat triggers) for the weakest theme card that doesn't |
| Strategy | Payoffs without their enablers? | a payoff for resource r stranded 2+ turns (on board, no producer of r) | a producer of r with the highest `web.gain` for the stranded payoff with the lowest score; the web never thins |
| Closing | A board but walled? | blocked power >= damage through (turns 4-10) with power on turn 8 >= WotC p25 (was: median; s.18 item 18) | an evasive body / team evasion / trample for the weakest non-evasive body that fires nothing; politics liked: goad |
| Closing | A board but no kill? | power on turn 8 >= WotC p25, not walled, first KO after turn 15 (was: median, turn 10; s.18 item 18) | by style: team pump / overrun (wide), drain per event (grind), extra combat, a `second_axis` / `cash_in` card; combo: a tutor while under the bracket's limit |

Being wiped or losing creatures is never a hole by itself; only failing to recover is. If parser coverage is under
75%, only mana and cards holes are acted on.

## 14. The reslot loop (`reslot.reslot(...) -> (deck, swaps, rounds, unfilled, warnings)`)

Built like `tune.tune`, on the state's pool (Design mode: Claude-scored, gate-passing first), with the DB fallback for
counted roles (`rules.best_anywhere` pattern).

- **Never cut** (`mine`): pets / forced, tags `pick` / `tuned` / `playtest`, the commander, Design `keep`
  (`app.design_keep`), liked-interaction cards (`preferences.card_kind` in the questionnaire's kinds), unmodelled
  cards and cards with an unread trigger line (they'd only look useless because the test can't read them).
- **Never add**: never-play cards, `cut_by_hand` names, a pick's `replaced`, anything cut earlier in this run,
  `avoid`-word matches, illegal / over-limit / over-price cards.
- **Round** (one swap a round, so every finding is re-measured; at most 8 swaps, 8 rounds, 3 per hole):
  1. Stop if the confirm set B passes the target.
  2. Holes from set A; drop exhausted, uncertified or capped holes; take the top one by distance past WotC's line.
  3. Victims of the hole's cut kind, ordered: flavor carriers last, WotC staples last, `want`-word matches last,
     Design cards holding a job at its minimum last, then build score ascending. Try the first 2.
  4. For each victim, walk the flavor tiers (section 15): T1 strong flavor, T2 shares a kin signal with the victim,
     T3 no flavor. In a tier, take the top 4 that do the hole's job (`want` matches and style first). Each candidate
     deck must keep every RANGED count inside `rules.ranges(model, profile)`, the bodies floor (unless warn-only), the
     tuned avg MV, GC / tutor limits, singleton and color identity.
  5. Test on A, paired: rank candidates whose hole symptom drops by their mean-end gain (mean end is the sensitive
     measure; one swap moves the pass share only 1-2 points, inside the noise). Confirm only the best of each tier on
     B, paired: mean end lower by more than 2 paired standard errors, pass share not lower by more than 1 paired SE,
     symptom lower, too-fast share <= max(before, 10%). A flavor-carrying victim needs 3 SE, and with draws lore/art
     only T1 may replace it. The first tier with a confirmed candidate wins: flavor comes first.
  6. Commit: new entry `{..., tag: "playtest", replaced, playtest_round, finding, flavor_note, why, impact}`; a basic
     victim loses one copy; `cuts` gets the victim.
  7. Nothing confirms: mark the hole exhausted (with what was tried and the best gain seen) and try the next hole. Two
     rounds in a row with no commit: stop ("stopped improving").
- **Finish**: `rules.enforce(..., never | cuts, keep = keep | adds | tuned / playtest names | liked, stale=True,
  profile)`; its fixes become "Counts" swaps like Tune's stage 5. **Net check** on set D, paired against the original:
  keep the swaps only if neither the pass share nor the mean end got worse by more than 1 paired SE and at least one
  improved by more than 2; otherwise every swap is undone and the record says so. Then the report set C gives the
  before and after numbers.
- **Finding sentence**, built from counts only: "In {a} of the {nf} simulated games that missed the pace, {symptom
  with its number} (games on pace: {b} of {np}). Cut {victim} ({why it was the cut}) for {add} ({its modelled
  effect}). {flavor note}. Same games again: {pA}% -> {pA'}% on pace."
- **Unfilled holes** are reported with the reason: what was tried, "lands already at WotC's maximum of 38", "the
  simulator can't read 14 of this deck's cards", "seen, not certified".

## 15. Flavor first, and the questionnaire

`flavor_context(state)` once per deck; `flavor_fit(card, ctx) -> {score, strong, kin, reasons}`. Code facts only.

- **Strong** (any one makes a card a flavor carrier): same world as the commander (`discover.FlavorIndex.origin`,
  set family); the name or the shown printing's flavor text names the commander (printing pinned to
  `state["arts"]`, so Sol Ring doesn't match "ruin" through some other printing); Design mode: on-concept name or flavor
  text (`grounding.on_concept`, `flavor_eval.resonance` with the printing pinned); labels flavor anchor / twist / big
  moment; spice picks that share a type.
- **Kin** (ranks, never enough alone): fires the commander's trigger; shares a non-Human creature type; matches the
  theme pattern; the legendary lever; WotC put it in this commander's own precon (only for cards in <= 3 precons);
  the flavor text names its tribe; Design: holds a job or package.
- **Baggage**: Design's excluded terms count against.
- No `arts.db`: world and flavor text vanish; the note says "flavor checked on creature type, trigger and theme
  only (data/arts.db missing)", never "no flavor".
- Each add says why it fits ("first printed in Zendikar Rising like Anowon; a Rogue, so it fires Anowon") or, from
  T3, "no card that does this job fits the deck's flavor; took X, the best for the deck".

The questionnaire (`deckbrief.normalize`):
- **style** picks the add direction inside a hole's job (never which hole): wide -> token makers, anthems, team
  pumps; big -> power >= 4, +X equipment, trample; grind -> repeatable draw, recursion, drain per event; combo -> the
  trigger's enablers, tutors up to the bracket limit, protection for the key piece (never a banned combo); blank ->
  the simulator compares kinds.
- **interaction**: liked kinds (removal role, counterspell tag, wipe role, goad for politics) are never cut and are
  tried first when a fix needs interaction (counterspells only while removal < its high, since they count as removal).
- **want / avoid**: words of 4+ letters, stopwords dropped, matched on word boundaries against name, type line and
  reminder-stripped text. avoid matches are never added (the panel names them); want matches rank first in their tier
  and are cut last.
- **draws** lore or art: strong-flavor weights x1.5 and a flavor carrier may only be replaced from T1; art also counts
  printing facts (commander's set, same universe) as kin.
- **pets / never**: already hard rules (`mine`, `never`).

## 16. Where it shows

- **When it runs**: automatically after every build, as its own step after the original is saved (Precon: after the
  designer pass when that runs; Design mode: after the build finishes), so the original stays the builder's deck and
  the playtest is a revision on top. A "Playtest" button on the deck page re-runs it (with the target) after hand
  swaps, revises or Tune. A checkbox on the build step turns the automatic run off. Not run inside `builder.build`.
- **API**: `POST /api/playtest {build_id, target, fix: true}`: a background job with progress stages (baseline, round
  N: <hole>, confirming, report) via the existing progress endpoint; a `playtesting` busy flag that swaps, saves,
  revises, Tune and the designer pass respect. `fix: false` = report only (synchronous, ~2 s).
- **State and revisions**: `state["playtest"]` = target, params and parser versions, deck signature, before / after
  (set C stats), verdict, holes, swaps, unfilled, stopped reason, coverage and unread cards, WotC reference. Added to
  revisions' HEAVY, save and load, and `build_payload`. With swaps: a `revised` revision, comment "Playtested: 52% ->
  61% of games on pace (target 60%), 3 swaps". Without: the record is stored on the current revision. When the deck's
  signature changes after the record (hand swap, revise, Tune), the record shows as stale with "Playtest again".
  Report only (no swaps) when the model is uncalibrated, the deck is bracket 3-4 or tuned, or `fix: false`.
- **Protection later**: Tune's `mine` protects `playtest` adds; the playtest protects `tuned` adds.
- **Panel** (`#playtest`, beside `#tuned`): the honesty line first; before -> after on-pace share with interval, the
  target and what it means against WotC, median KO / end turns, interaction received; holes found (category, finding);
  swaps in order with finding and flavor note; holes left unfilled with reasons; coverage ("read 54 of 61 spells").
- **Sidebar**: one line, "Playtest: on pace in 63% of 1,000 simulated games (WotC median 51%) · first KO turn 9".
- **Review file**: `## Playtest` after `## Tuning`, before `## Decklist`: the same content as the panel.
- **CLI**: runs after the build (and after `--tune`) unless `--no-playtest`; `--target 0.6`; prints the panel's
  content; the `--out` JSON carries `playtest`.

## 17. Honesty (shown, not buried)

- The panel opens: "A code model of your deck against three average opponents. Your own games are the real test; log
  them on the feedback form." Every number says "(simulated)".
- Opponents are rates, not decks; the panel prints how much interaction actually happened per game and the band at
  25% less and 25% more interaction. κ's assumption (WotC pods end mid-window) is stated.
- I never die and opponents don't race me; "game ends" means the turn the table is cleared.
- Coverage: unread cards are named; over 25% unread means low confidence (only mana and cards fixes run).
- Not modelled, by name: politics beyond goad, the stack and instant-speed tricks, removal's value against opponents'
  threats (so WotC's removal and wipe ranges stay enforced and the loop can't strip them), 3+-card combos and complex
  engines (read as parts), copy / theft, exact X and `*` values, loyalty.
- Noise is shown: "63% ± 3 of 1,000 simulated games". Findings are counts, never scores, and sit next to WotC's
  number for the same measurement.

## 18. Calls I made (check these)

1. A game ending on turn 9 with no KO by turn 8 counts as on pace (s.10).
2. "Normal interaction" = the κ at which WotC's median precon ends its games on turn 12.5 (s.11). Everything absolute
   depends on it; the WotC percentile and the band are shown so a wrong κ can't hide.
3. The playtest runs automatically after every build, with a checkbox to turn it off (s.16).
4. Tuned decks are tested against inferred faster paces (s.10); the user's rule is the bracket-2 rule.
5. `playtest` adds are protected by Tune and later playtests; liked interaction is never cut by the loop.
6. Uncertified holes are reported but never acted on, even if that leaves the user's "am I flooding?" as an
   observation for a while (the prototype barely reacted to land counts).
7. The net check (its own seed set D) can undo the whole loop when the deck didn't clearly get better.
8. Opponents' boards are mana-gated and wear down from the table (p 0.15 a turn); some of their removal hits my
   noncreature engines, at WotC's own share (s.9). Without these the loop would favour evasion and drain engines for
   reasons that aren't real.
9. Swaps are judged on mean end turn (sensitive) with the pass share as a guard, at 2 paired standard errors (s.14).
10. Uncalibrated, or bracket 3-4 / tuned: report only, no swaps (s.10, s.11).
11. A hole fires when the deck is below target and its own number is worse than 3 in 4 WotC precons (s.13): the user
    chose this over diagnosing from lost games alone (2026-10-20).
12. The target is WotC's p25 deck (87% on the first engine; recomputed after s.9), the user's decision (2026-10-20,
    s.10); 60% was dropped.
13. (2026-10-20, after the research check, s.20) Opponents are real WotC precons piloted by the engine, and I can
    die; κ is fitted to Playgroup.gg's four-player game-length histogram, not to an assumed turn. Forge is an offline
    referee only, never in the build loop. Pace and closing holes stay report-only until the Forge cross-check agrees
    (s.20).
14. (2026-10-20, the user's decision, relayed by the top session) Death in the window: keep the literal reading of
    s.9/s.10. A game that ends on turns 10-15 is on pace even when the player's own deck died in it; the death turn is
    the game's end for the pace rule (`pace.wotc.death_in_window_counts` true). This overrules Task 4c's ruling 3,
    which set the flag false because under the literal reading a deck with six blank lands passed the pace as often as
    the real one (it died inside the window); the user accepts that, and keeps the literal rule. The flag was flipped
    to true and the model re-run the same day (the died share and died turn stay next to the pass share so a deck
    that only dies inside the window can be told apart from one that wins).
15. (2026-10-20, the user's mandate: build to the experience, as close to a real pod as code gets) The table concedes
    at three swings (`concede_turns` 3, was my a-priori 2): a table that sees the leader three swings from clearing
    it, with no one able to race and no wipe in hand, calls it. It is also the depth closest to Playgroup's histogram,
    said so that the choice isn't mistaken for a derivation. κ fixed at 1.0 by symmetry; the shape and cause checks
    are context; the loop acts per certified hole (s.11.4 as revised).
16. (2026-10-20, same day) The measures never reward dying. Under the literal pace reading (14) the first re-run
    showed the pass share collapsing into a 60-76% band across WotC's decks and the mana-screw change "hurting" only
    64% of them (was 79-86%), because a deck that dies inside the window now passes, and its mean end turn falls. So
    `playtest.clear_turn`: for mean end, the paired comparisons, the loop's acceptance and the certification, a game
    the deck didn't win (by the cap or by dying) counts at the cap, as it did before the flip. `on_pace` alone follows
    the literal rule. The panel's "game over turn" and "mean end" are therefore the deck's own clearing of the table.
17. (2026-10-20, the certification's "named" check) The lift rule is gone. Under the literal pace reading (14) a lost
    game is an early death or a stall past turn 15, and a planted hole shows less in the stalls: a deck whose board is
    small stalls in the games its board came together, a deck whose trigger idles stalls when its commander never
    came out. Measured on WotC's 66 decks with the hole planted, the rule dropped small board in 12, the idle trigger
    in 4 of 6, walled in 10, no reach in 11 and stranded in 15. Rule 2 of s.13 (worse than 3 in 4 WotC precons) is
    the noise filter; nothing else was added in its place.
18. (2026-10-20, the same work) Four per-game symptoms were redefined so that WotC's own decks show them (a symptom
    WotC's median deck shows in under 1% of games has no p25-p75 spread to measure a deck against, and the moment it
    appears its distance is enormous) and so that the planted change moves them. Each was chosen by what the
    player's question means and checked on all eleven changes at once (a symptom worth keeping lights up under its
    own change and sits at the base rate under the others); the bars of s.11.6 were not touched. Flood: lands stuck
    in hand (2+ lands in hand at the end of 2+ of turns 6-10; was 3+ mana unspent with nothing to cast, 0.9% of
    WotC's games, since the pilot spends its mana). Clunky: 3+ spells in hand the turn's mana doesn't pay for,
    colors aside, on 2+ of turns 2-6 (was 2+ spells with none castable, 6%). Out of gas: topdecking, at most one
    spell in hand and no lands waiting, on 2+ of turns 5-10 (was no spell in hand, 0.2%). The closing holes ask for
    a board at WotC's p25 deck (the line small_board reads; the median line left half of WotC's decks unable to show
    them) and no reach is no KO by the end of the pace window, turn 15 (the old "by turn 10" held in 90% of games, so
    the symptom measured board size and fell under its own change). Too much draw keeps the table's symptom: in the
    engine six creatures made into cantrips read as few bodies (the draw spells wait for a small hand, +0.3 cards by
    turn 8), and no symptom tried tells the two apart. The strategy change keeps the bodies (s.11.6). What each hole
    does under the certification after this is in `data/playtest_model.json` ("certified", with a note).
19. (2026-10-20, the user's yes after that re-certification) A rate hole's distance past WotC's line is measured on
    the arcsine-root scale: (asin(sqrt(rate)) - asin(sqrt(p75))) / max(asin(sqrt(p75)) - asin(sqrt(p25)),
    1 / (2 sqrt n)). On that scale a rate's sampling noise is the same whatever the rate, so one spread means the
    same thing for a symptom WotC barely shows as for a common one. In raw rate too much draw's spread (its p75 deck
    1.6% of games, its p25 deck 0.3%) was a percentage point, so a deck showing it in 5% of games sat 2.5 spreads
    past its line and outranked the planted few bodies on 36 of 66 WotC decks. The median holes (bodies and power on
    turn 8, the trigger's fires) keep their own units. Which holes are past the line cannot change (the scale is
    monotonic), so hurt and false alarms stay where they were; only the order does. Measured first in scratch (200
    games a deck, in-sample references), named in the top 2: few_bodies 76 -> 80, small_board 70 -> 74, flood 59 ->
    61, clunky 50 -> 52, screw 94 -> 95, too_much_draw 45 -> 41, out_of_gas 35 -> 33, too much draw still ahead of
    few bodies on 17 decks (was 36). The full calibration (500 games a deck, the model's references, 1153 s CPU)
    moved less. Hurt and false alarms are identical for every hole, as they must be. Named in the top 2, before ->
    after: few_bodies 74 -> 76 (49 -> 50 of 66 decks), trigger_idle 0 -> 33 (1 of 3), too_much_draw 48 -> 47 (32 ->
    31), out_of_gas 47 -> 42 (31 -> 28); every other hole unchanged, small_board still 46 of 66 against the 70% bar,
    screw still the only certified hole. The scale shrinks every rate hole's distance while the median holes (bodies,
    power, the trigger's fires) keep their units, so it favours those over all rate holes, which is why out of gas
    lost ground. A wash; whether it stays is the user's call (CLAUDE.md's calibration bullet has the numbers).

20. (2026-10-22, the user's decision) A false alarm (s.11.6) counts only when the hole is in the top 2 on the
    unchanged deck, as the naming check counts it on the changed deck; before, any firing in the list counted. The
    reason: under PARSER_VERSION 4 (the graveyard, attackers tap) the model stayed calibrated but no hole certified,
    mana screw's alarms at 10.8% (8 of 74 unchanged WotC decks) against the 10% bar after 5.4% under PARSER_VERSION
    3, few bodies at 14.9%; a scratch re-run showed 20 of 74 decks below the target, screw firing on 8 of them and in
    the top 2 on 4 (5.4%). The alarm is the rule's own base rate (a WotC deck in the bottom quarter on pass share and
    past the 3-in-4 line on the symptom), about 6% if the two were independent, so four decks flipped it either way
    and the two checks read different lists. The bar stays 10%; hurt and named are untouched; the model is
    recalibrated under the new count and its numbers recorded in CLAUDE.md.

## 19. Left to the builder

Exact regexes and templates in `simcards`, data structures, the progress-stage wording, panel layout details within
the existing style, and the order of implementation, provided calibration (section 11) runs before any reslot result
is trusted or shown as pass/fail.

## 20. Research check (2026-10-20) and the offline referee

A researcher compared ways to simulate real games (report: "Simulating 4-Player Commander to Grade Precon Builds",
2026-10-20; it ran no code and had no repo access). Four verification agents re-checked its claims against sources
and against the committed code (scratch: session scratchpad `verify/`). What stands, what doesn't, and what changes.

**Confirmed and adopted**
- Real four-player games are shorter than my 12.5-turn assumption: Playgroup.gg median 9 rounds (s.11, numbers
  there). The κ fit now targets that histogram, and KO causes are checked against Playgroup's shares.
- The structural reason the engine couldn't match them (my immortal seat soaking up 46% of table damage; opponents
  that never attack; mill and burn never finishing anyone) is fixed by real, piloted opponents and by letting me die
  (s.9).
- Playgroup's interaction timing curves and wipe likelihood by creature count (s.9) replace flat per-turn rolls.
- Forge (github.com/Card-Forge/forge, GPL-3.0-or-later, release 2.0.15) runs headless four-player Commander AI vs AI:
  `sim -d A.dck B.dck C.dck D.dck -f commander -n N -c 600 -s SEED` (format case-insensitive on the first letter;
  `-c` defaults to 120 wall-clock seconds and a timed-out game is a draw; `-s` exists since Forge PR #11365,
  2026-07-24; `-a` picks an AI profile; there is no `-o`, output is stdout). It is thousands of times too slow for the
  build loop (10-55 s a game, 2-3 cores per game) and does not replay a game exactly from its seed. Its AI is
  heuristic ("best with aggro and midrange, poor to ok in control, pretty bad for most combo"). XMage has no
  user-facing batch mode. So Forge is an **offline referee only**: a separate script
  (`scripts/forge_referee.py`, a later task) exports decks to `.dck`, runs pods overnight, and compares rankings and
  category rates with the engine's. It needs Java 17+, which this Mac doesn't have; installing it is the user's call.
  Reading Forge's log: rounds come from the per-player "Turn: Turn N (player)" lines (the end-of-game "Turn N" is
  ceil(global turn / 2), a two-player formula: "Turn 18" in a pod is round 9); elimination turns are inferred from a
  player's last turn line; damage is logged as combat or non-combat with its source; drain and other life loss has no
  cause; commander damage shows only as the final loss reason.
- Validation tiers before any category drives a swap: (0) the engine's "<= 2 lands on turn 4" rate on a deck whose
  spells are inert matches exact hypergeometric math with the engine's mulligan rule within 0.5 points (it does:
  +0.01 to +0.13 points at 100,000 games; the logged count on a real deck runs 0.9-2.4 points under exact because
  ramp and draw are counted, so the test must blank the spells); (1) certification on the real-opponent engine
  (s.11.6); (2) WotC-pod length and KO-cause shape against Playgroup (s.11.4); (3) the Forge cross-check: Spearman
  >= 0.6 between engine and Forge per category across WotC's precons; **pace and closing holes (walled, no reach)
  stay report-only until the Forge check passes**, since they depend most on opponents' play; (4) the user's own
  logged games, read only when the user asks (no code reads the feedback files).

**Checked and rejected**
- "κ at the bottom of the grid means the fit wanted less interaction than allowed": no; game length rose with κ and
  the 12.5 target sat between 0.30 and 0.35. The real problem was the target and the immortal seat.
- "Fit was to a mean": it was to a median. "Blockers are rates, removal doesn't target the commander, add paired
  seeds, Wilson intervals, coverage reporting": all already built (mana-gated blockers that wear down; removal at
  the commander and at noncreature engines at WotC's 42% share; paired games by library position, 4x less noise than
  independent runs; Wilson intervals; coverage with an 80% cut).
- "10,000 games per swap test": 8.5 s a candidate, which can't fit the 45 s budget; the paired design makes 300-600
  games enough for swap decisions (paired SE 0.6 points at 300). 10,000 games are used for the reference and report
  runs only.
- "One JVM per core, 6 in parallel": a Forge game drives 2-3 cores; two at once were slower than one on a 4-CPU box.
- Karsten's 31.42 intercept already includes the 1.35-land mulligan adjustment; don't subtract it again.
- The precon tier list on Playgroup ranks stock precons against upgraded decks, not against each other; it isn't a
  ranking reference for precon-only pods.
- The Command Zone figures (turn 10.29 average, 70% in rounds 8-12) come from a June 2020 episode on ~100 games at
  power 6-8 (secondhand recap); low weight.

**Coverage, honestly**: "read" counts fully parsed, partly parsed and vanilla bodies: per deck p10/p50/p90 = 79/90/96%.
Fully parsed alone is a median 36%. The report shows both numbers.
