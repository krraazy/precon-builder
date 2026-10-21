# Slice 2: a graveyard with recursion, attackers that tap, and the cheat-sheet harness (2026-10-21)

Status: spec written by the build session before any code, after Colt's "do it all" on the three follow-ups of
slice 1 (docs/superpowers/specs/2026-10-21-forge-reader-design.md). Section 7 lists the calls I made. The plan is
docs/superpowers/plans/2026-10-21-graveyard-pilot-cheatsheets.md.

## 1. Intent

After the Forge reader, the unread lines of the precon pool are dominated by concepts the engine lacks, and the
largest is the graveyard: cards returning from it, cards being put into it from anywhere, cards leaving it, and
payoffs that count it (about 370 unread `ChangeZone` units, most of them graveyard moves, plus about 350 trigger
modes about zones, over the 3,111 pool cards). Forge already describes those lines cleanly, so an engine graveyard
makes them readable at once (FORGE_VERSION 2). Second, one engine limitation left over from the first build: attackers
tap but still block on other seats' turns; fixing it is a rules correction that needs a pilot companion (keeping
blockers home when the crack-back would be lethal). Third, the Claude cheat-sheet pass the research planned (step 4):
a harness that writes per-card scripts in the simulator's own schema, validated in code, and a pilot batch that
measures first-try accuracy against Forge's readings, the number the research could not find published, before any
full pass is paid for.

## 2. Goals

1. A graveyard per piloted seat; recursion (return to the battlefield or to hand), "put into your graveyard from
   anywhere" and "cards leave your graveyard" triggers, graveyard counts and conditions (threshold, delirium).
2. Forge mappings for those (spec 1's table extended), `FORGE_VERSION = 2`; the commanders this reaches get fixtures.
3. Attackers tap (H10): a tapped creature can't block; the pilot keeps blockers home when an opponent's crack-back
   would be lethal (H10b).
4. `pcb/cheatsheet.py`: requests to the Batch API with the API key (never the subscription CLI), a JSON-schema
   output in the simulator's vocabulary, validation in code, a disk cache keyed by (Oracle text, schema version,
   model, prompt version), and a `claude` reader in `compile_card` that uses a cached sheet when one exists.
5. A pilot batch on Haiku 5.5 and Sonnet 5.5 over 100 cards Forge reads completely (known answers) and 100 cards
   both readers leave unread, with the agreement rate against Forge reported as first-try accuracy. Cost under a
   dollar; the full pass is not run in this slice.
6. `PARSER_VERSION = 4`, one recalibration at the end, the certified list reported honestly.

## 3. Non-goals and anti-goals

- No stack, no instant-speed play, no copies, no control change, no exile zone beyond the impulse cards (an
  "exile the graveyard" effect is read as not modelled).
- No flashback / escape / unearth / encore (casting from the graveyard by keyword): keyword costs are a later bucket.
- No full Claude pass: the pilot batch only, and only on the API key through the Batch API. No live model call at
  play time. No value, grade or priority number in any sheet.
- No Forge text in the repo; the pilot batch's prompts carry the card's Oracle text (WotC's, already in the DB) and
  the project's own schema words, never Forge's fields. Forge is the private oracle the answers are compared with.

## 4. The graveyard (pcb/playtest.py, pcb/simcards.py)

- State: `_Seat.grave`, a list of plans in order of arrival (nontoken cards only; the commander goes to the command
  zone; tokens vanish). Rate-model seats have none.
- Arrivals (`_to_grave(plan, origin)`): a nontoken body dies or a nontoken permanent is destroyed (origin
  "battlefield"); an aura falls off; an instant or sorcery resolves, a held counter or protection spell resolves
  (origin "stack"); a milled card (origin "library"); a discarded card, a Blood token's discard (origin "hand"); a
  sacrificed land. Bounced cards go to hand, impulse cards that expire go nowhere (exile).
- New whens: `to_grave` (subject; `extra["from"]` "any" or "not_battlefield"; `whose` mine or any: an opponent's
  card reaching its graveyard fires my "any" triggers through `others_event`) and `leaves_grave` (batch: once per
  effect that took cards out of my graveyard).
- New effect `return`: `("return", n, {"what": subject, "to": "battlefield" | "hand", "tapped": bool, "any_grave":
  bool, "max_power": int | None, "max_cmc": int | None})`. The engine picks, from my graveyard (or any seat's when
  `any_grave`, mine first), the best card that fits: for the battlefield a creature by power then mana value, else
  a permanent by mana value; for hand a nonland card by mana value, else a land when the subject names lands. A land
  returned to the battlefield is a land drop that doesn't use the turn's drop (`_land_in`); a creature enters
  summoning sick; the card leaves the graveyard (`leaves_grave` fires once). Nothing to return: nothing happens.
- Pilot: a spell whose effects are all `return` is cast only when a target exists (`p.needs_grave`, like an aura
  needing a body); an activation's `_value` is 2 x power for a battlefield return, 2 for a hand return, 0 without a
  target.
- Amounts and conditions: `("grave", subject)` = cards in my graveyard fitting the subject (`Count$ValidGraveyard
  <sel>` with YouOwn); conditions `("grave", subject, cmp, n)` (threshold = `("grave", E, "GE", 7)`), `("grave_types",
  cmp, n)` (delirium: distinct card types among my graveyard's cards, lands included).
- Logs: `cards[name]["gone"]` stays; a round's `milled` stays the opponents' total.

## 5. Forge mappings added (FORGE_VERSION 2)

| Forge | result |
|---|---|
| `ChangesZone` Destination Graveyard, Origin Any (ValidCard `<X>.YouOwn` / YouCtrl) | `to_grave` from "any", whose mine |
| `ChangesZone` Destination Graveyard, Origin a list without Battlefield | `to_grave` from "not_battlefield"; whose any when no YouOwn |
| `ChangesZoneAll` Origin Graveyard, Destination Any, ValidCards `Card.YouOwn` | `leaves_grave` (batch) |
| `ChangeZone` Origin Graveyard, Destination Battlefield (ValidTgts or ChangeType, YouOwn) | `return` to battlefield; `Tapped$ True` -> tapped; `powerLEn` / `cmcLEn` -> `max_power` / `max_cmc`; no YouOwn on a target -> `any_grave` |
| `ChangeZone` Origin Graveyard, Destination Hand (YouOwn) | `return` to hand |
| `ChangeZone` Origin Graveyard, Destination Exile | noop "graveyard exile" |
| `Count$ValidGraveyard <sel>` (YouOwn) | `("grave", subject)` amount; as a CheckSVar, a `("grave", ...)` condition |
| `Threshold$ True` | `("grave", E, "GE", 7)`; `Delirium$ True` -> `("grave_types", "GE", 4)` |
| `Defined$ Remembered` after a `return` with `RememberChanged$ True` | "it": the returned card (Admiral Brass's haste) |

`powerLTCount$CardPower` (Mirko) and other restrictions stay unmappable (cond). The regex reader is unchanged.

## 6. Attackers tap (H10, pcb/playtest.py)

- Rule (CR 302.6, not a hypothesis): a tapped creature can't block: `_Seat.units()` leaves out tapped bodies;
  `_combat` taps attackers without vigilance as it already did. `_forecast`, `_blocks`, `best_threat` and the
  concession rule all see the smaller board.
- H10b `reserve_when_lethal` (hypothesis, default true): before choosing attackers, the pilot looks at each living
  opponent's board (its creatures' power, since they untap on their turn) and, when the largest could deal my life
  or more with nothing home, keeps home the biggest-toughness ready bodies one by one, each absorbing the largest
  remaining attacker's power, until the unblocked damage is under my life or nothing is left to keep. Vigilance
  bodies attack anyway. `null` / false restores the build's rule (everything that should attack attacks).
- Test: a seat at 6 life facing a 5/5 and a 3/3 keeps one blocker home; at 20 life it attacks with everything; with
  the flag off it attacks with everything at 6 too.

## 7. The cheat-sheet harness (pcb/cheatsheet.py, scripts/cheatsheet_pilot.py)

- One request per card: system prompt = the schema in words (WHENS, EFFECTS, amount forms, the extras each effect
  may carry, subject words: creature types from the DB plus card words and markers, the cost dict) with four worked
  examples the readers already agree on (Sol Ring, Blood Artist, Mulldrifter, Anowon); user content = the card's
  name, type line, mana cost, power/toughness and Oracle text with its lines numbered; output = JSON
  `{"abilities": [{"line", "when", "subject", "effect", "amount", "extra"}], "noops": [{"line", "words"}], "unread":
  [line indexes]}`. Rules in the prompt: say only what the schema can say; a line it can't express goes in
  `unread`; never invent an amount (a floor of 1 with `approx` true); no judgement of the card. `PROMPT_VERSION = 1`,
  `SCHEMA_VERSION = simcards.PARSER_VERSION`.
- Validation (`cheatsheet.validate(card, sheet) -> (abilities, noops, unread, errors)`): `when` in WHENS, `effect` in
  EFFECTS, amounts in the known forms, subject words in the vocabulary, extras from a per-effect whitelist, line
  indexes in range, costs well formed; an ability that fails is dropped and its line listed. `describe()` renders
  every kept ability.
- Backend: `anthropic.Anthropic()` with the key from `.env` (through `designer._load_env`), `client.messages.batches`
  (create, retrieve until `ended`, results), `output_config` json schema as `claude.call` does; model and effort
  per call; usage and cost summed and reported. The CLI is never used. Nothing runs without the key: the script
  says so and stops.
- Cache: `data/cache/cheatsheets/<hash>.json` with hash(Oracle text, SCHEMA_VERSION, model, PROMPT_VERSION); a
  cached sheet is read by the `claude` reader (`compile_card` readers "forge,claude,regex" by default: Forge first,
  a cached sheet next on the lines Forge left, the regex last; no sheet, no effect on today's results).
- The pilot (`scripts/cheatsheet_pilot.py --model haiku|sonnet --known 100 --unread 100 [--dry-run]`): the 100
  "known" cards are precon-pool cards Forge reads completely (every unit complete, no cond), drawn by a fixed seed;
  the 100 "unread" cards come from `data/user/reader_unread.json`. Measures per model: schema-valid share, exact
  agreement with Forge per line (same `words` after sorting; the first-try accuracy), agreement on the effect name
  only, lines Claude claims to read that Forge couldn't, and cost. Writes `docs/research/2026-10-21-cheatsheet-pilot.md`
  (numbers only). Estimated cost: about 400 requests at a few thousand input tokens and under a thousand output
  tokens each: cents on Haiku, well under a dollar on Sonnet.

## 8. Calls I made

1. The graveyard holds plans, not bodies; a returned card re-enters through the same paths as a cast one, so its
   own enters triggers and the others' fire.
2. A battlefield return picks power first, mana value second; a hand return mana value first. No popularity.
3. "Exile a graveyard" effects are noops: opponents' recursion is rare in precons and the value is small.
4. The reservation rule only reacts to a lethal crack-back (the smallest change that keeps H1b's alpha strikes
   sensible once attackers can't block); a finer blocker reservation is a later pilot hypothesis.
5. The cheat-sheet reader sits between Forge and the regex: Forge's reading wins where both exist, Claude's wins over
   the regex (the regex's broad reads are the ones the review list exposed).
6. The pilot measures against Forge, not against the user's judgement: a disagreement is a flag, and the report lists
   the disagreeing cards for Colt to look at.
7. `PARSER_VERSION` 4 covers both engine changes; one calibration at the end.
8. (Builder check, 2026-10-21) The pilot's sheets never go live by themselves: the pilot writes to
   `data/cache/cheatsheets/pilot/<model>/`, the `claude` reader reads only `data/cache/cheatsheets/live/`, which
   stays empty until Colt accepts the numbers and promotes one model's sheets (a later step). The calibration
   therefore runs on Forge + regex alone, and tests point the live directory at a temp folder (tests/__init__.py)
   so no gate result depends on what is on a developer's disk.
9. (Builder check) The concession rule reads each seat's tapped state literally at the start of the round: a seat
   that swung all out last round is open, which is what H10b's reservation now guards against, and the leader's own
   tapped attackers leave it open to the crack-back check. No seat is judged "as if untapped".
10. (Builder check) The reservation runs before the attack is chosen, but a target the whole attack would kill
    (power against its life, blocks aside) is left out of the crack-back check: it won't swing back. Other seats'
    lethal boards still hold blockers home even when a kill is on the table.
11. (Builder check) The pilot runs both models at one fixed effort, "medium", recorded in the report, with the
    shared system prompt under a cache breakpoint so the cost stays a few cents on Haiku and under a dollar on
    Sonnet; "under a dollar" is an estimate, and the report prints the batch's actual usage and cost.
12. (Builder check) The 100 "unread" pilot cards leave out cards whose unread lines are all keyword-cost lines
    (cycling, ninjutsu, kicker and the like: the schema can't say them and the right answer is "unread"), so the
    number measures reading, not restraint; the filter and the count it removed are in the report.
13. (Build) A returned card is addressed by an explicit `scope: "returned"` on the chained abilities (Admiral
    Brass's haste), kept on the seat as `it` until the round ends; land Sims now carry their subtypes (Desert).
