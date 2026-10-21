# Slice 2 (graveyard, attackers tap, cheat-sheet harness) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The engine keeps a graveyard and returns cards from it, attackers can't block after attacking, and a
validated Claude cheat-sheet harness exists with a measured pilot batch, all under one recalibration.

**Architecture:** `pcb/playtest.py` gains `_Seat.grave`, `_to_grave`, the `return` effect, graveyard amounts and
conditions, the `to_grave` / `leaves_grave` whens, tapped bodies left out of `units()`, and the H10b reservation in
`_combat`. `pcb/forgeread.py` maps the graveyard lines (FORGE_VERSION 2). `pcb/cheatsheet.py` builds requests,
validates sheets, caches them; `scripts/cheatsheet_pilot.py` runs the Batch API pilot and writes the numbers;
`compile_card` gains the `claude` reader.

**Tech Stack:** Python 3.14 stdlib, unittest, the `anthropic` SDK already in `.venv` (1.13.0), the Batch API.

**Spec:** docs/superpowers/specs/2026-10-21-graveyard-pilot-cheatsheets-design.md

## Global Constraints

- Claude calls only through the API key in `.env` and the Batch API; never the subscription CLI; nothing runs without
  the key; no key is ever printed or logged. No full pass: the pilot's 400 requests at most.
- No value, grade or priority number in any sheet; no Forge text in a prompt, a sheet or the repo.
- `PARSER_VERSION = 4`, `FORGE_VERSION = 2`; one calibration at the end; gate green at every commit; explicit paths;
  nothing pushed.
- Every new number is a labelled hypothesis in `data/playtest.json` (H10b `reserve_when_lethal`).

## Review Focus

1. A card returned to the battlefield must not come back again from the same graveyard entry (it left the list).
   (Task 1 test `test_a_returned_card_leaves_the_graveyard`.)
2. The commander never enters a graveyard, from any path (death, sacrifice, destruction). (Task 1 test
   `test_the_commander_never_goes_to_the_graveyard`.)
3. With attackers unable to block, the concession rule must still see each seat's untapped bodies only on the turn
   it is attacked, never a phantom board. (Task 3 test `test_tapped_attackers_do_not_block`.)
4. A sheet with an unknown effect or a bad amount must be dropped line by line, never crash compile_card.
   (Task 4 test `test_a_bad_sheet_is_dropped_line_by_line`.)
5. The pilot script with `--dry-run` must build every request and estimate tokens without touching the network.
   (Task 5 test `test_dry_run_touches_no_network`.)

---

### Task 1: The graveyard in the engine

**Files:** Modify `pcb/playtest.py`, `pcb/simcards.py` (WHENS + `to_grave`, `leaves_grave`; EFFECTS + `return`;
amount `("grave", subject)`; describe words). Test `tests/test_playtest.py` (class `Graveyard`).

**Interfaces:** `_Seat.grave: list`; `_Seat._to_grave(plan, origin)` fires `to_grave` triggers (subject against the
plan; `from` "any" always, "not_battlefield" when origin != "battlefield"; whose any reaches the other seats through
`table.others_event(self, "to_grave", 1, plan)`); `_Seat._return(a, src, body, opp)` picks and moves (spec 4);
`_holds` reads `("grave", subject, cmp, n)` and `("grave_types", cmp, n)`; `_amt` reads `("grave", subject)`;
`_Plan.needs_grave`; `_value` for `return`.

- [ ] Tests: `test_dead_cards_milled_and_discarded_land_in_the_graveyard` (a nontoken body dies, 3 milled, 1
  discarded: `len(g.grave) == 5` and a token death adds nothing); `test_the_commander_never_goes_to_the_graveyard`;
  `test_a_spell_goes_to_the_graveyard_after_resolving`; `test_return_to_battlefield_picks_the_biggest_creature`
  (grave holds a 2/2 and a 4/4 plan: the 4/4 is on the battlefield, sick, and `len(g.grave) == 1`);
  `test_a_returned_card_leaves_the_graveyard` (a second return finds the 2/2); `test_return_to_hand`;
  `test_a_land_return_enters_tapped_without_using_the_drop`; `test_to_grave_and_leaves_grave_triggers` (a `to_grave`
  drain fires on a mill, not on a death when `from` is not_battlefield; `leaves_grave` fires once per return);
  `test_grave_counts_and_threshold`; `test_a_return_spell_waits_for_a_target`.
- [ ] Implement; run `tests.test_playtest`; commit `pcb/playtest.py pcb/simcards.py tests/test_playtest.py`.

### Task 2: Forge mappings for the graveyard (FORGE_VERSION 2)

**Files:** `pcb/forgeread.py` (`_timing` ChangesZone to Graveyard / ChangesZoneAll from Graveyard, `_zone` Origin
Graveyard, `_svar_cond` ValidGraveyard, Threshold / Delirium, Remembered after a return), `tests/test_forgeread.py`,
`tests/test_simcards_cards.py` (fixtures: Admiral Brass's return at begin_combat with a Pirate in the graveyard,
Disa, Syr Konrad is not a commander: Teval's land return, Quintorius / Teval `leaves_grave`, Yuma's Desert, Winter,
Mirko stays cond, Dogmeat's hand return, Sidar Jabari's Knight return).

- [ ] Tests on synthetic scripts per row of spec table 5; fixtures; `FORGE_VERSION = 2`; run; commit.

### Task 3: Attackers tap (H10, H10b)

**Files:** `pcb/playtest.py` (`units()` skips tapped; `_combat` reservation), `data/playtest.json`
(`_reserve_when_lethal` note + `reserve_when_lethal: true`), `tests/test_playtest.py` (class `AttackersTap`).

- [ ] Tests: `test_tapped_attackers_do_not_block` (after my attack, `units()` is empty until my untap);
  `test_blockers_stay_home_when_the_crack_back_is_lethal` (life 6, opponent has a 5/5 and a 3/3: one 4/4 stays
  home); `test_everything_attacks_when_safe` (life 20); `test_the_flag_off_restores_the_old_rule`.
- [ ] Implement; run; commit.

### Task 4: The cheat-sheet harness and the `claude` reader

**Files:** Create `pcb/cheatsheet.py`; modify `pcb/simcards.py` (`READERS` default "forge,claude,regex"; the
`claude` reader between the two: a cached sheet's validated abilities for the lines Forge left, attached by line
index); `tests/test_cheatsheet.py`.

**Interfaces:** `cheatsheet.PROMPT_VERSION = 1`, `SCHEMA_VERSION = simcards.PARSER_VERSION`, `MODELS = {"haiku":
"claude-haiku-5-5", "sonnet": "claude-sonnet-5-5"}`; `system_prompt(cdb) -> str`; `request(card, model) -> dict`
(a Batch API request with `custom_id` = the sheet's hash); `schema() -> dict` (JSON schema); `validate(cdb, card,
sheet) -> (abilities, noops, unread, errors)`; `sheet_path(card, model) -> str` (data/cache/cheatsheets); `cached(card)
-> sheet | None` (any model's, haiku first); `run_batch(client, requests, poll=...) -> {custom_id: result}` (create,
retrieve until ended, results; raises `claude.ClaudeError` with a safe message); `agreement(forge_abilities,
claude_abilities) -> (exact, effect_only)` using `forgeread.words`.

- [ ] Tests: `test_the_schema_names_every_when_and_effect`; `test_validate_keeps_good_lines_and_drops_bad_ones`
  (`test_a_bad_sheet_is_dropped_line_by_line`); `test_the_cache_key_changes_with_the_prompt_and_schema_versions`;
  `test_run_batch_with_a_fake_client` (a fake with create / retrieve / results); `test_the_claude_reader_uses_a_cached_sheet`
  (a sheet file for Stolen Identity read by `compile_card` with readers ("claude", "regex"): `reader == "claude"`);
  `test_agreement_counts_exact_and_effect_only`.
- [ ] Implement; run; commit.

### Task 5: The pilot batch and its report

**Files:** Create `scripts/cheatsheet_pilot.py`, `tests/test_cheatsheet_pilot.py`
(`test_dry_run_touches_no_network`: with `--dry-run` the script writes the request list and token estimate and
makes no client), `docs/research/2026-10-21-cheatsheet-pilot.md` (written by the run).

- [ ] Implement the script (sample 100 known + 100 unread by seed 2026, build requests for one model, dry-run or
  run, write the sheets to the cache, measure, write the markdown). Run `--dry-run`, then `--model haiku`, then
  `--model sonnet` (ask nothing: the spec's estimate is under a dollar; print the cost from the batch's usage).
  Commit the script, test and report.

### Task 6: Version, calibration, docs

- [ ] `PARSER_VERSION = 4`; `scripts/calibrate_playtest.py` in the background; CLAUDE.md lines; the reader report
  regenerated; the model committed with the certified list before -> after; the hand-over note updated.
