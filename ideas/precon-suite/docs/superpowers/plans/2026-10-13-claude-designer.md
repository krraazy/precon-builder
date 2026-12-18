# Creative Designer Layer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make decks effective *and* creative: read each commander as an engine, split the 99 into Proven / Engine / Spice
slots behind a Creativity control, let Claude act as the deck designer (concept, spice picks, a reason for every card),
and learn the player's taste from their swaps.

**Architecture:** The tuned "proven" builder (`fill_deck` + `WEIGHTS`) is left untouched. A new rule-based engine
reader (`pcb/engine.py`) scores every pool card against the commander's trigger → scaling number → payoff, and a
creativity pass (`pcb/creative.py`) swaps the weakest *synergy* slots for engine and spice picks, so the skeleton
(lands, ramp, draw, removal...) never moves. Claude (`pcb/designer.py`) runs as an optional second pass over the built
deck; every pick it makes is validated in code before it touches the deck. Swaps and votes go to a local taste log
(`pcb/taste.py`) that biases future picks and is summarised for Claude.

**Tech Stack:** Python 3 stdlib (server, builder) · `anthropic` 1.x SDK in `.venv` (designer only, optional) ·
vanilla JS single-page UI · `unittest` for tests.

**Spec:** the approved brainstorm (phases 1-3) pasted into the 2026-10-13 session, and `CLAUDE.md` → "In progress:
Claude as designer".

## Global Constraints

- Creativity level 0 ("Safe precon") must produce exactly today's decks. The regression fixture is
  `tests/fixtures/baseline_decks.json`, captured before any change.
- `WEIGHTS`, `score_pool` and `fill_deck` stay unchanged, so the cold-backtest numbers in the README still hold.
- The app must keep running with no SDK and no API key: the designer is hidden and everything else works.
- `python3 app.py` stays the run command; it re-executes itself under `.venv/bin/python` when that exists.
- Model `claude-opus-5-5`, adaptive thinking, streaming, structured output (`output_config.format` JSON schema),
  `fallbacks: "default"` with beta `server-side-fallback-2026-07-01`; handle `stop_reason == "refusal"`.
- API key is read from the environment or from `.env` (gitignored). Never printed or logged.
- Engine and Spice picks only replace cards in **synergy** slots, and only with cards whose primary role is synergy.
- Every non-proven pick is checked: exists in the card DB, commander-legal, inside color identity, bracket rules
  (Game Changers, mass land denial, extra turns, Reserved List), price cap, singleton, and no new 2-card infinite at
  brackets 1-3.
- Slot budget per creativity level (engine + spice): 0 → 0+0, 1 → 4+2, 2 → 7+5 (default), 3 → 10+8; never more than
  `synergy slots - 4`.

## Review Focus

1. **A commander whose text matches no engine pattern** (e.g. a vanilla legend): the engine reader must return an empty
   breakdown, and creativity must still fill spice slots from lift/flavor or leave proven cards in place. No crash.
2. **Claude returns a card that doesn't exist, is off-color, is already in the deck, or tries to cut a land or a
   ramp spell**: the pick is rejected with a visible reason and the deck stays at 100 legal cards.
3. **No network to Anthropic / bad key / refusal**: the build already shown stays usable; the designer panel shows a
   short error; swaps still work.
4. **A build that expired from the in-memory cache** (server restarted) when the designer call returns: clear
   "build again" error, not a 500.
5. **Swapping a card after the designer ran**: the swapped-in card gets a sensible reason and tag, and the taste log
   records the cut card's tag.

---

## File map

| File | Responsibility |
|---|---|
| `pcb/edhrec.py` (modify) | keep EDHREC `lift` on each parsed card |
| `pcb/builder.py` (modify) | `card_allowed()` extracted from `candidate_pool` (pure refactor); pool entries carry `lift`, `incl_best` |
| `pcb/engine.py` (new) | `read_engine(info)` → engine breakdown; `card_levers(card, engine)` → lever hits with reasons |
| `pcb/creative.py` (new) | `LEVELS`, `apply_creativity(...)` (engine/spice picks into synergy slots), `label_for(entry)` |
| `pcb/taste.py` (new) | append-only JSONL log of swaps and votes; `affinity(name)`; `summary()` for the prompt |
| `pcb/designer.py` (new) | `available()`, `design(...)` Claude call, `apply_design(...)` validation, disk cache |
| `app.py` (modify) | venv re-exec, `.env` loading, `creativity` on build, `/api/design`, `/api/vote`, taste on swap |
| `web/index.html`, `web/app.js`, `web/app.css` (modify) | Creativity control, slot tags, concept/engine panel, designer status, votes |
| `precon.py` (modify) | `--creativity` flag |
| `tests/` (new) | `unittest` suite; gate = `.venv/bin/python -m unittest discover -s tests` |

## Tasks

### Task 1: Test harness + regression guard + `card_allowed` refactor + lift
- Create `tests/__init__.py`, `tests/helpers.py` (one shared `CardDB` / model, loaded once).
- `tests/test_regression.py`: for each commander in `baseline_decks.json`, `build(..., check_combos=False)` at level 0
  equals the fixture.
- Extract `card_allowed(cdb, card, ci, rules, max_price, commander_ids)` from `candidate_pool`; behaviour identical.
- `edhrec._parse` keeps `lift`; `candidate_pool` stores `e["lift"]` (max over sources, shrunk by the same trust factor)
  and `e["incl_best"]` (max inclusion seen). Neither enters `score_pool`.
- Gate green, commit.

### Task 2: Engine reader (`pcb/engine.py`)
- `read_engine(info) -> {"subject", "trigger", "scaler", "output", "levers": [...], "summary"}` from commander text with
  the name replaced by `CARDNAME`. Facets: triggers (combat damage, attacks, cast, enters, dies/sacrifice, counters,
  lifegain, draw, landfall), scalers (damage dealt, power, per-creature counts), outputs (mill, tokens, draw, lifegain,
  drain, counters, treasure), plus a second-axis lever (another way to win) and a legendary-discount lever.
- Subject-aware enablers: if only Rogues trigger it, a non-Rogue flyer is not an enabler; equipment/auras/team-wide
  grants are.
- `card_levers(card, engine) -> [{"lever": "enable"|"grow"|"cash_in"|"second_axis"|"legendary", "reason": str}]`.
- Tests: Anowon → combat-damage trigger, damage scaler, mill output; Blackblade Reforged hits `grow` + `legendary`;
  Quietus Spike hits `second_axis`; a non-Rogue flyer is not an enabler for Anowon; a vanilla legend gives no levers.

### Task 3: Creativity pass (`pcb/creative.py`)
- `LEVELS = {0: ("Safe precon", 0, 0), 1: ("Tuned", 4, 2), 2: ("Creative", 7, 5), 3: ("Wild brew", 10, 8)}`.
- `engine_score(e)`: lever count (distinct kinds) + lift bonus + taste affinity; needs some evidence (EDHREC presence
  for this commander, or `edhrec_rank < 15000`).
- `spice_score(e)`: lift with low inclusion, flavor (shares a creature type with the commander, or printed in the
  commander's set = same plane/story), engine hits, taste.
- `apply_creativity(cdb, info, deck, pool, engine, level, taste=None) -> deck`: tag all entries `proven`, then replace
  the weakest proven synergy cards (creature for creature where possible, MV within 1 when possible) with engine picks,
  then spice picks. Each pick gets `tag`, `lever`, and a designer-voice `why`.
- `label_for(entry)` gives a short role label (enabler, payoff, interaction, ramp, card draw, wipe, protection, land).
- Proven entries whose cards hit a lever get that lever reason prefixed to their stats.
- Tests: level 0 is a no-op; level 2 keeps 99 cards, the same role counts and land count, singleton, color identity;
  Anowon at level 2 includes Blackblade Reforged and Quietus Spike.

### Task 4: Wire creativity into build, API, CLI and UI
- `builder.build(..., creativity=0)`, `api_build` reads `creativity` (default 2), runs fill → combos → creativity →
  one combo re-check that reverts any pick completing a banned 2-card infinite.
- Payload: each deck entry gains `tag`, `label`, `lever`; build gains `engine` and `creativity`.
- `/api/alternatives` mixes the best engine/spice candidates into the list with their reasons.
- UI: Creativity segmented control in step 2; tag chips and engine panel in step 3; `report.new_card_slots` ignores
  non-proven cards.
- `precon.py --creativity N`.
- Verify in the browser; commit.

### Task 5: Claude designer (`pcb/designer.py`) + `/api/design`
- `.env` loader in `app.py` (stdlib, never logs the value); venv re-exec.
- `available() -> (bool, reason)`; `design(cdb, state, taste_summary)` builds a prompt with the commander, the rule
  engine read, the deck with tags/labels, a 60-card shortlist (engine/spice candidates not in the deck, with oracle text,
  lift, inclusion) and constraints; calls `client.beta.messages.stream(model="claude-opus-5-5", thinking adaptive,
  effort high, output_config.format json_schema, betas=["server-side-fallback-2026-07-01"], fallbacks="default")`.
- Output schema: `concept {name, pitch, how_to_play, key_interactions[], upgrade_path[]}`,
  `engine {trigger, scaling, payoff, levers[{lever, idea}]}`, `changes[{cut, add, kind, lever, why}]`,
  `notes[{name, why}]`.
- `apply_design(cdb, state, result) -> (deck, applied, rejected)`: validate each change (see Global Constraints),
  budget = slots for the level, cut must be a synergy-slot card; then notes overwrite `why` for named cards.
- Disk cache keyed by a hash of the prompt (`data/cache/designer/`), usage + cost returned for the UI.
- Tests use a fake result (no network): off-color, unknown card, duplicate, cutting a land, over budget → rejected;
  a valid change applies and keeps 100 cards.
- UI: after a build, if available, call `/api/design` in the background with a "Claude is designing" banner; then show
  the concept panel, re-render the deck, list rejected picks. A toggle in step 2 turns it off.

### Task 6: Taste learning (`pcb/taste.py`)
- Log at `data/user/taste.jsonl` (gitignored): swaps `{ts, commander, cut, cut_tag, add, add_tag}` and votes
  `{ts, commander, card, vote}`.
- `affinity(name)` in [-1, 1] from net adds/cuts/votes; `tag_bias()` (does the player cut spice or cut staples?);
  `summary(limit)` text for the prompt.
- Hook into `/api/swap`, new `/api/vote`; creativity scoring and the designer prompt use it.
- UI: 👍/👎 on engine and spice rows.
- Tests on a temp log file.

### Task 7: Docs + gate
- `CLAUDE.md`: move the designer out of "In progress", record the decisions and the gate command.
- `README.md`: Creativity levels, designer setup (`.env`), what each tag means.
- Full gate, browser check, commit.
