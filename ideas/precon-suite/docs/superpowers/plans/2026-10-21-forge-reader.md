# Forge reader (slice 1) Implementation Plan

Status 2026-10-21: all tasks built and committed (a03b6a3, 1737124, b23187d, f8dafdf, then the PARSER_VERSION 3 model commit).

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** The playtest reads each card's Forge script first and the regex second, with the engine moves that let the
"step 1" commanders' lines play (Food, sacrifice costs, other counters, conditions, impulse), validated per card.

**Architecture:** `scripts/fetch_forge.py` pins and fetches Forge's card and token scripts under `data/raw/forge/`
(gitignored). `pcb/forgeread.py` parses one script into units (root + chain), maps fields to the simulator's
`Ability` records with mapping tables, and attaches units to Oracle lines by description. `simcards.compile_card`
runs Forge per line, then the regex, logs disagreements and keeps Forge's. `pcb/playtest.py` gains the engine moves as
labelled hypotheses. A report script measures lines read vs play changed; the calibration is re-run.

**Tech Stack:** Python 3.14 stdlib (`.venv/bin/python`), unittest, git (sparse checkout), sqlite card DB.

**Spec:** docs/superpowers/specs/2026-10-21-forge-reader-design.md

## Global Constraints

- Stdlib only; offline except `scripts/fetch_forge.py`.
- Nothing from `data/raw/` or `data/cache/` is committed; tests use synthetic scripts written here, never Forge files.
- Forge files are untrusted data: read-only, text only, paths resolved under `data/raw/forge/repo`.
- No value, grade or priority number on any card record.
- `PARSER_VERSION = 3`, `FORGE_VERSION = 1`; the calibration records both.
- Gate green at every commit: `.venv/bin/python -m unittest discover -s tests -t .`; tests that need the checkout
  skip when `forgeread.available()` is False.
- Work on main; stage explicit paths; commits end with `Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>`.
- Every new number in `data/playtest.json` has a `_<name>` note naming its hypothesis (H5-H9).

## Review Focus

1. A Forge description that matches two Oracle lines (an "enters or attacks" pair, or a card whose two paragraphs
   share most words): the unit must land on one line only. (Task 3 test `test_a_description_attaches_to_one_line`.)
2. A card with a Forge script but no readable unit must compile exactly as today (regex only, `reader == "regex"`).
   (Task 4 test `test_a_card_forge_cannot_read_is_the_regex_reading`.)
3. A triggered ability with a cost the seat cannot pay must skip the effect without touching the pool or the board.
   (Task 6 test `test_an_unpaid_trigger_cost_skips_the_effect`.)
4. An impulse card that expires must leave the hand at the end step and never be counted as discarded or stuck.
   (Task 7 test `test_an_unplayed_impulse_card_leaves_at_end_step`.)
5. The review log must never grow on a repeated compile of the same card (dedupe), and must never be written when
   `data/user` is unwritable in tests (patch the path). (Task 4 test `test_the_review_log_dedupes`.)

---

### Task 1: The checkout, the pin and the index

**Files:**
- Create: `scripts/fetch_forge.py`, `data/forge_pin.json`
- Create: `pcb/forgeread.py` (the index part only; Task 2 adds the parser)
- Test: `tests/test_fetch_forge.py`

**Interfaces:**
- Produces: `forgeread.ROOT` (`data/raw/forge/repo`), `forgeread.PIN_PATH` (`data/forge_pin.json`),
  `forgeread.CARDS_DIR = "forge-gui/res/cardsfolder"`, `forgeread.TOKENS_DIR = "forge-gui/res/tokenscripts"`,
  `forgeread.available() -> bool`, `forgeread.build_index(root) -> {"cards": {name_lower: relpath}, "tokens":
  {stem: relpath}}`, `forgeread.index(reload=False) -> dict` (cached at `data/cache/forge_index.json` with the pin's
  `commit`; rebuilt when the commit differs), `forgeread.read_script(relpath) -> str | None` (refuses a path that
  resolves outside ROOT), `forgeread.script_for(card) -> str | None` (by name, then by the front face before " // "),
  `forgeread.token_script(stem) -> str | None`.
- `fetch_forge.py`: `main(argv)`, `--refresh` (moves the pin to the remote's `master` head), `--remote`, `--root`;
  the pin `{"remote", "commit", "fetched", "paths"}`.

- [x] **Step 1: Write the failing tests** in `tests/test_fetch_forge.py`: `test_the_pin_has_the_four_keys` (reads
  `data/forge_pin.json`: `remote` ends with `Card-Forge/forge.git`, `commit` is 40 hex chars, `paths` == the two
  res dirs); `test_build_index_reads_name_lines` (a temp tree with `cardsfolder/a/x.txt` holding `Name:Foo // Bar`
  and `tokenscripts/c_a_food_sac.txt`; `build_index(tmp)["cards"]["foo // bar"]` and `["tokens"]["c_a_food_sac"]`);
  `test_read_script_refuses_paths_outside_the_root` (`read_script("../../etc/passwd")` is None with ROOT patched to
  the temp tree); `test_script_for_falls_back_to_the_front_face` (index patched: `{"murderous rider": "m/x.txt"}`,
  `script_for({"name": "Murderous Rider // Swift End"})` reads the file).
- [x] **Step 2: Run** `.venv/bin/python -m unittest tests.test_fetch_forge -v`; expected: ImportError / AttributeError.
- [x] **Step 3: Implement** `pcb/forgeread.py` index functions and `scripts/fetch_forge.py` (subprocess git: clone
  `--depth 1 --filter=blob:none --sparse`, `sparse-checkout set`, `fetch --depth 1 origin <commit>` then `checkout`;
  `--refresh` runs `git ls-remote <remote> refs/heads/master` and rewrites the pin). Write `data/forge_pin.json` with
  commit `7ba2ebbc29d545500534131f2fe74d9936036a31`, fetched `2026-10-21`.
- [x] **Step 4: Run** the tests; expected PASS. Run `.venv/bin/python scripts/fetch_forge.py`; expected: the two dirs
  under `data/raw/forge/repo`, `git -C data/raw/forge/repo rev-parse HEAD` == the pin; `forgeread.index()` has
  34,092 cards and 857 tokens (print the counts).
- [x] **Step 5: Commit** `scripts/fetch_forge.py pcb/forgeread.py data/forge_pin.json tests/test_fetch_forge.py`.

### Task 2: Parsing a script; selectors, costs, amounts, conditions

**Files:**
- Modify: `pcb/forgeread.py`
- Test: `tests/test_forgeread.py`

**Interfaces:**
- Produces: `Script = namedtuple("Script", "name types pt keywords roots svars")` with `roots: [(kind, params)]`,
  kind in `"T" "A" "S" "R"`, `params: dict` from `params(line)` (`"AB$ Draw | Cost$ T"` -> `{"AB": "Draw", "Cost":
  "T"}`); `parse(text) -> Script`.
- `Sel = namedtuple("Sel", "subject whose other self_ incl_self heads unmapped ignorable")`;
  `selector(cdb, text, keep=()) -> Sel` per spec 7.6 (`whose` in `"mine" "theirs" "any"`; `unmapped` the restriction
  words it could not read; `ignorable` holds `attacking`).
- `cost(text, ci) -> dict` per spec 7.7: the schema's keys plus `sac_what`, `ctr`, `energy`, `life`, `discard`.
- `amount(cdb, script, text, x_ok) -> (amount, exact)` per spec 7.9; `text` is a param value (`"3"`, `"X"`,
  `"Count$Valid Goblin.YouCtrl"`); an SVar name resolves through `script.svars`.
- `condition(cdb, script, params, prefix) -> (cond, evaluable, text)` per spec 7.8; `prefix` in `""`, `"Condition"`
  (reads `CheckSVar`/`SVarCompare`, `IsPresent`/`PresentCompare`, `Condition`, `ActivatorThisTurnCast`); `cond` a
  tuple or None.
- `CMP = {"EQ": operator.eq, ...}`; `KW_BITS = {"Flying": FLYING, "Haste": HASTE, ...}` (Forge's spellings).

- [x] **Step 1: Write the failing tests** (`tests/test_forgeread.py`, class `Parse`, `Selectors`, `Costs`,
  `Amounts`, `Conditions`): `parse` of a 6-line synthetic script yields 2 roots and 2 svars; `selector("Creature.Pirate+Other+YouCtrl")`
  -> subject `{"pirate"}`, mine, other; `"Card.Self,Dinosaur.YouCtrl+Other"` -> incl_self, subject `{"dinosaur"}`;
  `"Mutant.YouCtrl,Ninja.YouCtrl"` -> `{"mutant", "ninja"}`; `"Card.nonCreature+cmcGE3"` -> subject `{"noncreature"}`,
  unmapped `("cmcGE3",)`; `"Creature.attacking+YouCtrl+token"` -> `{"token"}`, ignorable `("attacking",)`;
  `cost("2 T Sac<1/Creature.Other/another creature>", "RG")` -> generic 2, tap, `sac_what == (1, frozenset())`,
  `sac` False; `cost("T PayEnergy<3>")["energy"] == 3`; `cost("SubCounter<3/LOYALTY>")["other"]`;
  `cost("AddCounter<1/LOYALTY>")["loyalty"] == 1`; `cost("1 T Sac<1/Land>")["sac_what"] == (1, frozenset({"land"}))`;
  `amount("4")` -> `(4, True)`; `amount("X")` with `SVar:X:Count$Valid Goblin.YouCtrl` -> `(("count", frozenset({"goblin"})), True)`;
  `Count$xPaid` -> `("x", True)`; `TriggerCount$DamageAmount` -> `(("damage",), True)`; `Count$CardPower` ->
  `(("stat", "power", "self"), True)`; `Count$CardCounters.TIME` -> `(("ctr", "time"), True)`; `Sacrificed$CardPower`
  -> `(1, False)`; `condition` on `CheckSVar$ X | SVarCompare$ GE6` with `X: Count$Valid Human.YouCtrl` ->
  `(("count", frozenset({"human"}), "GE", 6), True, ...)`; `Condition$ PlayerTurn` -> `("my_turn",)`;
  `ActivatorThisTurnCast$ EQ2` -> `("cast", frozenset(), "EQ", 2)`; `Delirium$ True` -> `(None, False, "Delirium")`.
- [x] **Step 2: Run** `.venv/bin/python -m unittest tests.test_forgeread -v`; expected: failures (names missing).
- [x] **Step 3: Implement** the functions in `pcb/forgeread.py`. Selector heads map through `simcards._type_forms`
  and `engine._GROUPS`; card words through `simcards._CARD_WORDS`.
- [x] **Step 4: Run** the tests; expected PASS.
- [x] **Step 5: Commit** `pcb/forgeread.py tests/test_forgeread.py`.

### Task 3: Units: triggers, statics, ApiTypes, descriptions

**Files:**
- Modify: `pcb/forgeread.py`
- Test: `tests/test_forgeread.py`

**Interfaces:**
- Produces: `Unit = namedtuple("Unit", "abilities noops complete description kind notes")` (`abilities`: a list of
  `simcards.Ability` with `extra["by"] = "forge"`; `noops`: words; `kind`: `"T" "A" "S"`; `notes`: why incomplete);
  `translate(cdb, card, text, info) -> [Unit]` (spec 7.1-7.5; `text` the script; `info` for the identity and the
  commander); `normalize(desc) -> str`; `attach(units, lines) -> ({line_index: [Unit]}, [Unit])` (spec 7.2; `lines`
  are `web._text` lines); the equipment bonus as `Ability("static", frozenset(), "equip_bonus", 0, {"p", "t", "kw",
  "aura"})`, which Task 4 folds into the card's one `equip` ability.
- Consumes: Task 2's `parse`, `selector`, `cost`, `amount`, `condition`; Task 1's `token_script`.

- [x] **Step 1: Write the failing tests** (class `Triggers`, `Effects`, `Statics`, `Attach`), each on a synthetic
  script in Forge's format written in the test: an `etb` Mill 4 Defined You -> `Ability("etb", ∅, "mill", 4, {"who":
  "self"})`; `Phase BeginCombat ValidPlayer You` + `Token c_a_food_sac` (token script via a patched `token_script`
  returning `"Name:Food Token\nTypes:Artifact Food\n..."`) -> `("begin_combat", ∅, "food", 1)`; `AttackersDeclared
  AttackingPlayer You` + Draw + Discard chain -> `("attack", ∅, "draw", 1, {"batch": True, "min": 1, "discard": 1})`;
  `DamageDoneOnce ValidSource Rogue.YouCtrl` + `Mill NumCards X` with `X: TriggerCount$DamageAmount` ->
  `("hit", {"rogue"}, "mill", ("damage",), {"batch": True, "who": "one"})`; `SpellCast ValidCard Card.nonCreature+cmcGE3`
  + DamageAll Opponent 2 -> `("cast", {"noncreature"}, "drain", 2, {"who": "each", "cond": True, "cond_text":
  "cmcGE3"})` and `complete is False`; `ChangesZone Faerie.Other+YouCtrl Battlefield->Graveyard` + Draw + LoseLife
  You 1 -> `("dies", {"faerie"}, "draw", 1)` and `("dies", {"faerie"}, "lose", 1)`; a `Continuous Affected
  Creature.Faerie+Other+YouCtrl AddPower 1 AddToughness 1` -> `("static", ∅, "anthem", 1, {"t": 1, "scope":
  {"faerie"}, "other": True})`; `ReduceCost ValidCard Food.YouCtrl Type Ability Amount 1` -> `("static", ∅,
  "reduce", 1, {"kind": "ability", "scope": {"food"}})`; `AB$ GainLife Cost 2 T Sac<1/Creature.Other/...> LifeAmount X`
  (X unknown) -> an `act` gain with `approx` and `complete False`; a `DB$ Scry` in a chain -> noops `["scry 2"]`,
  complete True; `WinsGame` -> no abilities, complete False, notes name the ApiType; `Dig DigNum 1 ChangeNum All
  DestinationZone Exile` + `Effect StaticAbilities STPlay (MayPlay, Duration UntilTheEndOfYourNextTurn)` ->
  `("act", ∅, "draw", 1, {"impulse": True, "until": "next_turn", "cost": {...tap}})`; a trigger whose chain root is
  `AB$ Draw | Cost$ Sac<1/Land>` -> the draw with `extra["cost"]["sac_what"] == (1, {"land"})`;
  `test_a_description_attaches_to_one_line` (two T: lines, one Secondary, description "whenever cardname enters or
  attacks, create a treasure token." against the Oracle lines `["flying", "whenever cardname enters or attacks,
  create a treasure token."]` -> both units on line 1, none unmatched); an unmatched unit (description with no
  overlapping line) lands in the second return value; a Charm root with two choices attaches the choices to the two
  bullet lines with `modal == "one"`.
- [x] **Step 2: Run** the tests; expected: failures.
- [x] **Step 3: Implement** `translate`, `normalize`, `attach` with the spec's tables as module dicts
  (`TRIGGERS`, `EFFECTS`, `NOOPS`, `STATICS`), one function per ApiType family (`_draw`, `_token`, `_damage`,
  `_zone`, `_counter`, `_pump`, ...), the chain walked by `SubAbility$` / `Execute$` with a depth cap of 12 and a
  visited set.
- [x] **Step 4: Run** the tests; expected PASS. Smoke: with the checkout present, `translate` on Sam, Loyal Attendant
  yields the Food unit (print it).
- [x] **Step 5: Commit** `pcb/forgeread.py tests/test_forgeread.py`.

### Task 4: Schema growth, reader order, review log, describe

**Files:**
- Modify: `pcb/simcards.py` (constants, `Sim.__slots__`, `_blank`, `_compile`, `describe`, `_ability_words`,
  `_amount_words`), `pcb/forgeread.py` (`review(card, line, forge, regex, kind)`), `app.py:228-237` only if the
  describe dict's new keys need passing (they are passed through as is).
- Test: `tests/test_simcards.py` (new class `Readers`; the module's `sim()` helper gains `readers=("regex",)`
  so every existing class keeps documenting the regex), `tests/test_forgeread.py` (class `Review`).

**Interfaces:**
- Produces: `simcards.WHENS += ("sac",)`; `simcards.EFFECTS += ("food", "blood", "energy", "lose", "discard",
  "tap")`; `Sim.reader`, `Sim.noops`; `compile_card(cdb, card, info, trig=None, readers=None)` with
  `simcards.READERS = tuple(os.environ.get("PCB_READERS", "forge,regex").split(","))`; the cache key includes
  `readers`; `describe(sim)` gains `"reader"` and appends `"not modelled: <noop>"` lines to `"reads"`;
  `forgeread.REVIEW_PATH = data/user/reader_review.jsonl`, `forgeread.review(...)` appends deduped JSON lines;
  `forgeread.words(ability) -> str` (the comparison form: `when effect amount who/scope/dmg`).
- Consumes: Task 3's `translate`, `attach`, `equip_bonus`.

- [x] **Step 1: Write the failing tests**: `test_forge_reads_sam_food` (skip without `available()`:
  `sim("Sam, Loyal Attendant", info_for("Sam, Loyal Attendant", "Frodo, Adventurous Hobbit"))` has a
  `begin_combat food 1` ability, `reader == "forge"`, quality `"parsed"`); `test_regex_only_is_todays_reading`
  (`compile_card(..., readers=("regex",))` of Sol Ring, Blood Artist, Anowon equals the abilities the current tests
  assert; `reader == "regex"`); `test_a_card_forge_cannot_read_is_the_regex_reading` (a card whose script has only
  unread ApiTypes, e.g. Stolen Identity: same quality and abilities as `readers=("regex",)`, `reader == "regex"`);
  `test_both_readers_on_one_line_keep_forge_and_log` (Ms. Bumbleflower: the Forge draw has `who: "opponent"`;
  `forgeread.REVIEW_PATH` patched to a temp file holds one line with `"kept": "forge"`);
  `test_the_review_log_dedupes` (compile twice: one line); `test_describe_renders_the_new_forms` (words for
  `("sac", ∅, "draw", 1)`, `food`, an `if` condition `("count", {"human"}, "GE", 6)` -> "if you control 6 or more
  humans", a noop line, "(forge)").
- [x] **Step 2: Run** `.venv/bin/python -m unittest tests.test_simcards.Readers -v`; expected: failures.
- [x] **Step 3: Implement**: in `_compile`, before the line loop, `units = forgeread.translate(...)` when
  `"forge" in readers and forgeread.available()` and the script exists; `attached, unmatched = forgeread.attach(units,
  lines)`; in the loop, a line with attached units takes their abilities (+ `equip_bonus` into `equip`), runs
  `_line_effects` only to compare (`forgeread.review` on a difference), and is listed unread unless every unit is
  complete; `reader` set from which readers contributed; `noops` collected; unmatched units reviewed with kind
  `"unmatched"`. The `K:` lines are never Forge's: the keyword path stays first in the loop.
- [x] **Step 4: Run** the whole gate; expected PASS (existing tests keep passing because every assertion they make
  is on a card Forge reads the same way, or they pin the regex-only mode; where one differs, update the assertion to
  the Forge reading and note why in the test).
- [x] **Step 5: Commit** `pcb/simcards.py pcb/forgeread.py tests/test_simcards.py tests/test_forgeread.py`.

### Task 5: Engine: other counters, energy, the condition evaluator, per-turn state

**Files:**
- Modify: `pcb/playtest.py` (`_Body`, `_Perm`, `_Seat.__init__`, `_new_round`, `_run`, `_amt`, `_boost`, `_fresh`,
  `_cast`, `_enter_body`, `_enter_perm`, `_gain`, `hurt`, `_cost` / `_reduction` for `if` on reducers), `data/playtest.json`
  (no new number here).
- Test: `tests/test_playtest.py` (new class `Conditions`, `OtherCounters`).

**Interfaces:**
- Produces: `_Body.ctrs: dict`, `_Body.frozen: bool`, `_Perm.ctrs: dict`; seat `energy`, `cast_turn` (plans),
  `entered_turn` (entities), `gained_turn`, `lost_turn` (ints); `_Seat._holds(cond, src, body) -> bool` for the
  spec 7.8 tuples; `_amt(amount, dmg=0, xval=0, src=None, body=None)` reading `("stat", ...)` and `("ctr", kind)`;
  `_run` returns without applying when `extra["if"]` is present and `_holds` is False (`cond` keeps the cond_p
  roll); `_fresh` skips an anthem / grant / reducer whose `if` fails.
- Consumes: Task 4's schema.

- [x] **Step 1: Write the failing tests**: `test_a_count_condition_gates_a_trigger` (a hand-built
  `Ability("begin_combat", ∅, "draw", 1, {"if": ("count", frozenset({"human"}), "GE", 2)})` on a `_Perm` plan via a
  tiny Sim built in the test: with one Human on the table no draw, with two a draw); `test_my_turn_gates_a_static`;
  `test_cast_this_turn_counts_spells` (`put` two cards, `("cast", ∅, "EQ", 2)` holds); `test_charge_counters_live_on_the_permanent`
  (`counters` with `kind: "charge"` on a perm: `ctrs["charge"] == 2`; a `("ctr", "charge")` amount reads 2);
  `test_energy_is_a_pool` (`energy 2` -> `g.energy == 2`); `test_stat_amounts_read_the_body` (`("stat", "power",
  "self")` on a 4/4 -> 4).
- [x] **Step 2: Run**; expected: failures.
- [x] **Step 3: Implement** in `pcb/playtest.py`: the slots, the per-turn lists reset in `_new_round`, `_holds`,
  `_amt`'s new forms, `_boost` kinds, the `if` checks in `_run`, `_fresh` and `_reduction`.
- [x] **Step 4: Run** `tests.test_playtest`; expected PASS.
- [x] **Step 5: Commit** `pcb/playtest.py tests/test_playtest.py`.

### Task 6: Engine: Food, Blood, sacrifice and other costs, the `sac` trigger, who draws / mills / discards / loses, tap

**Files:**
- Modify: `pcb/playtest.py` (`_build` no longer skips payable costs, `_activate_one` -> `_pay_cost(cost, src)`,
  `_run` pays `extra["cost"]`, `_apply` new branches, `_sinks` Food / Blood, `_count` token kinds, `units()` skips
  frozen, `_my_turn` clears frozen), `data/playtest.json` (H5 `food_life_below` 30, H6 `blood_land_floor` 7, H7
  `sac_land_keep` 7, H8 `pay_life_floor` 20, H9 `discard_cost_hand_min` 4, each with a `_name` note).
- Test: `tests/test_playtest.py` (class `Costs`, `Tokens2`), `tests/test_simcards.py::Params`.

**Interfaces:**
- Produces: seat `food`, `blood`; `_Seat._pay_cost(cost, src) -> bool` (mana from the pool while `in_main`, from
  `open` on another seat's turn, never at my upkeep; `sac_what` by the spec's order, `ctr`, `energy`, `life`,
  `discard`; all-or-nothing: checks first, then commits); `_Seat._sac(kind_or_entity)`
  fires `"sac"` triggers (subject matched against the entity, or a pseudo entity with `ctypes {"artifact",
  "token", kind}` for counted tokens); `_apply` for `food`, `blood`, `energy`, `lose`, `discard`, `tap`, `draw who
  opponent`, `mill who self / all`.
- Consumes: Task 5's state.

- [x] **Step 1: Write the failing tests**: `test_food_is_cracked_when_low` (`g.food = 1`, life 25, pool 2 ->
  `_sinks` leaves food 0 and life 28; at life 35 food stays); `test_sam_reduces_food_to_one_mana` (a `reduce kind
  ability scope {food}` static on a perm: food costs 1); `test_blood_needs_a_dead_land` (hand with a land, 7 lands
  out, pool 1 -> drew 1 and discarded the land; with 4 lands out nothing); `test_a_sacrifice_cost_takes_a_token_first`
  (an act with `sac_what (1, ∅)`: a 1/1 token stack of 2 and a 3/3 card: the token goes, `nb` drops by one, the card
  stays); `test_a_sacrifice_cost_never_takes_a_card` (no tokens: not paid); `test_a_land_sacrifice_keeps_seven`
  (8 lands pays, 7 does not); `test_an_unpaid_trigger_cost_skips_the_effect` (a trigger with `cost {"generic": 2}`
  and an empty pool: no draw, pool unchanged); `test_sac_triggers_fire_on_a_cracked_food` (`("sac", {"artifact"},
  "drain", 1)` fires once when a Food is used); `test_the_opponent_draws` (`draw who opponent`: the target's hand
  grows, mine doesn't); `test_self_mill_thins_my_library`; `test_lose_life_can_kill_me` (`lose 5` at 5 life ->
  `out`); `test_tap_freezes_a_blocker` (the target's one 5/5 is frozen: `units()` is empty this turn, back next
  round); `test_the_new_hypotheses_are_in_the_file` (the five keys and their notes exist).
- [x] **Step 2: Run**; expected: failures.
- [x] **Step 3: Implement**, with `_build` keeping acts whose cost has only payable parts (`other` still skips).
- [x] **Step 4: Run** `tests.test_playtest tests.test_simcards`; expected PASS.
- [x] **Step 5: Commit** `pcb/playtest.py data/playtest.json tests/test_playtest.py tests/test_simcards.py`.

### Task 7: Engine: exile with "may play" (impulse with `until`)

**Files:**
- Modify: `pcb/playtest.py` (`_apply` draw impulse, `_cast_one` sort key, `_land_drop`, `_my_turn` end step,
  `_discard` never discards an impulse card first? no: the existing order stands; expiry only).
- Test: `tests/test_playtest.py` (class `Impulse`).

**Interfaces:**
- Produces: seat `impulse: {id(plan): expiry_turn}`; a `draw` with `impulse` and `until` draws into the hand and
  records the expiry (`"turn"` -> this turn, `"next_turn"` -> `t + 1`, `"ever"` -> none); `_cast_one` orders a card
  expiring this turn first within its class; the end step removes expired cards from the hand (not counted in
  `discarded` or `stuck`); a `draw` with `impulse` and no `until` stays today's plain draw.

- [x] **Step 1: Write the failing tests**: `test_an_unplayed_impulse_card_leaves_at_end_step`;
  `test_an_impulse_card_is_cast_before_a_cheaper_card_of_its_class`; `test_a_next_turn_impulse_survives_one_end_step`;
  `test_an_impulse_land_is_a_land_drop`.
- [x] **Step 2: Run**; failures. **Step 3: Implement.** **Step 4: Run**; PASS.
- [x] **Step 5: Commit** `pcb/playtest.py tests/test_playtest.py`.

### Task 8: Per-card fixtures for every WotC commander the translator reads

**Files:**
- Create: `tests/test_simcards_cards.py`

**Interfaces:**
- Consumes: `tests/test_playtest.table / put / stack / compiled / info_for`; `forgeread.available()` (skip).
- Consumes: `tests/fixtures/forge_tiers_2026-10-21.json` (`{"rows": [[deck, commander, regex_label, tier], ...]}`,
  copied from the research session's scratch, names and labels only).
- Produces: `FIXTURES`: one entry per commander `(name, partner, setup(g), event(g), check(self, g))`, and a
  generated test per entry (`type(...)` or a loop with `subTest`), plus `test_every_read_commander_has_a_fixture`:
  for the 79 WotC commanders (`wotcdecks.load`), every one whose Sim has `reader` in `("forge", "both")` is in
  `FIXTURES` (the list is the spec's coverage claim).

- [x] **Step 1: Write the fixtures** for the 17 "today" commanders first (Sam: begin_combat -> `food == 1`; Davros:
  an opponent lost 3 this turn -> a 3/3 Dalek at end; Tegwyll: a Faerie dies -> hand +1, life -1; Temmet: attack ->
  draw and discard, hand unchanged; Anikthea's static: enchantment creatures have menace; Dogmeat: enters -> library
  -5; Captain America: another Hero enters -> counters on both; Teval: attacks -> library -3; Omo: counters of kind
  everything; Heroes in a Half Shell: a Turtle hits -> counter and a card; Zhulodok: static read as unread (vanilla
  stays vanilla: the fixture asserts quality); Kasla: cast a convoke spell -> draw (cond); Y'shtola: a noncreature
  spell -> 2 drain each with cond; Olivia: an outlaw hits -> treasure 1; Eshki: cast a creature -> counter;
  Morska: upkeep -> clue 1; Ms. Bumbleflower: cast -> the opponent draws), then every "step 1" commander Task 5-7
  made readable (Dina: sac a creature -> draw once a turn; Felothar: sac another creature -> draw X approx; Cloud:
  attack -> draw X approx; Caesar: attack -> sac a token -> two soldiers attacking; Yuma: enters -> sac a land when
  8 lands -> draw; Terra: hit -> pay {2}; Invisible Woman: begin_combat with a noncreature cast -> a Wall; Rose
  Tyler: time counters; Dr. Madison Li: energy on artifact cast and the {T} PayEnergy draw; Satya: energy; Zimone,
  Infinite Analyst: counters on the first X spell; Hearthhull: unread (station) stays partial; ...). Each check is a
  count after one event.
- [x] **Step 2: Run** `.venv/bin/python -m unittest tests.test_simcards_cards -v`; fix the translator or the engine
  where a fixture fails for a mapping reason (never loosen a fixture to pass).
- [x] **Step 3: Commit** `tests/test_simcards_cards.py` (and any translator fix with its unit test).

### Task 9: The report and the unread list

**Files:**
- Create: `scripts/reader_report.py`, `docs/research/2026-10-21-forge-reader-report.md`
- Test: `tests/test_reader_report.py` (the aggregation on two hand-built Sims; the script's `--decks 2` smoke, skipped without the checkout).

**Interfaces:**
- Produces: `reader_report.measure(cdb, decks) -> {"pool": {...}, "decks": [...], "commanders": [...], "unread": [...]}`
  comparing `readers=("regex",)` with `("forge", "regex")`: quality counts under each; lines read by forge / regex /
  both / neither; `changed`: cards whose ability multiset (noops excluded, `by` stripped) differs; `main()` writes
  the markdown and `data/user/reader_unread.json` (`{"count", "cards": [{"name", "quality", "unread": [...]}]}`).

- [x] **Step 1: Write the test** on two Sims; **Step 2: Run**; fail. **Step 3: Implement.** **Step 4: Run** the
  script on the 75 decks; read the numbers against the 2026-10-20 measurement and the addendum's 17 / 26 / 36;
  write the report (numbers only, no Forge text).
- [x] **Step 5: Commit** `scripts/reader_report.py docs/research/2026-10-21-forge-reader-report.md tests/test_reader_report.py`.

### Task 10: Version bump, calibration, CLAUDE.md

**Files:**
- Modify: `pcb/simcards.py` (`PARSER_VERSION = 3`), `tests/helpers.py:314` (`parser_version` 3 where it is pinned),
  `CLAUDE.md` (Playtest section: a few lines on the Forge reader, the checkout rule, the hypotheses, the report),
  `data/playtest_model.json` (from the calibration), `README.md` if it lists the parser.

- [x] **Step 1:** bump, run the gate (the `CommittedModel` test fails until the model is re-run: run the calibration
  first, in the background: `.venv/bin/python scripts/calibrate_playtest.py > <scratchpad>/calibrate.log 2>&1`,
  20-35 min).
- [x] **Step 2:** while it runs, write the CLAUDE.md lines and the memory note.
- [x] **Step 3:** when it ends, read `certified` from the new model next to the old (screw only): per hole `ok`,
  `moved`, `named`, `false_alarm`; `checks` (decks kept, seed stability, kappa band, too fast); `excluded` decks.
- [x] **Step 4:** run the gate; expected PASS.
- [x] **Step 5: Commit** `pcb/simcards.py tests/helpers.py data/playtest_model.json CLAUDE.md` with the numbers in
  the message.
