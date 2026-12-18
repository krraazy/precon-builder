# Precon Builder — context for Claude

Web app that builds a WotC-style Commander precon for any legendary creature. See README.md for architecture.

## Run
- `python3 app.py` → http://localhost:8000 (stdlib server + `web/` single-page UI; the optional Claude designer
  needs `.venv` with `anthropic`). CLI: `python3 precon.py` (`--creativity 0-3`, default 0).
- `data/precon.db` (cards, Scryfall tagger roles, 199 MTGJSON precons) and `data/precon_model.json` are committed.
  `data/raw/` and `data/cache/` (EDHREC JSON, card images) are gitignored and refill on demand.
- Rebuild data: `scripts/fetch_cards.py`, `scripts/fetch_precons.py`, `scripts/analyze_precons.py`.
- Tune/check accuracy: `scripts/backtest.py --cold [--tune N]` (leak-free; trust only `--cold` numbers).

## Decisions so far
- Skeleton = medians of 75 modern (2023+) precons. Bracket 2 default: 0 Game Changers, no MLD/extra turns,
  no 2-card infinites (Commander Spellbook check), ≤1 non-land tutor, no Reserved List cards.
- Scoring weights in `pcb/builder.py` `WEIGHTS` were tuned by the cold backtest (holdout 38% → 47% reprint recall,
  measured with a leak; leak-free since the 2026-10-14 audit: 42.1% all 71, 45.5% ± 3.7 holdout, staples-only floor
  25.6%; not re-tuned since).
- Role priority: wipe > removal > ramp > draw (Path to Exile etc. are tagged ramp too).
- Card images are proxied/cached via `/img?u=` in app.py (Scryfall CDN is slow cold).

## User preferences
- Loves the click-to-swap mechanic. Wants decks that are effective AND creative/flavorful — EDHREC data must not
  dominate. Example: Anowon, the Ruin Thief → Blackblade Reforged (legendary, equips for 3, huge damage = huge
  mill) and Quietus Spike (life loss isn't damage, but adds a second clock). Wants better per-card reasoning.

## Creative layer (built 2026-10-13, plan in docs/superpowers/plans/2026-10-13-claude-designer.md)
- `pcb/engine.py`: rules-text read of the commander (trigger -> scaling number -> payoff) and `card_levers()`
  (enable / grow / cash_in / second_axis / legendary) with plain-words reasons. No popularity input.
- `pcb/creative.py`: Proven / Engine / Spice. Levels 0 Safe precon, 1 Tuned (4+2), 2 Creative (7+5, UI default),
  3 Wild brew (10+8). Swaps only the weakest proven *synergy* slots for cards whose primary role is synergy, so lands
  and role counts never move. Engine picks take the best card per lever first. Spice = EDHREC lift with low inclusion,
  same set as the commander, shared creature type. Level 0 = the old builder exactly (`tests/test_regression.py`).
- `WEIGHTS` / `score_pool` / `fill_deck` are untouched, so the backtest numbers still hold. `lift` is kept on pool
  entries for the creative layer only.
- `pcb/designer.py`: one Claude call per build (`claude-opus-5-5`, adaptive thinking, effort high, JSON-schema output,
  `fallbacks: "default"`). Returns concept/primer, engine breakdown, up to the level's swap budget, and a note per
  card. `apply_design()` validates every swap (real card, legal, color identity, Game Changers, tutor limit, price,
  singleton, no lands or wipes, cut must be a theme slot). Claude may add theme cards that also draw/ramp/interact;
  the rule-based pass may not. Results cached on disk by prompt hash (`data/cache/designer/`).
- `pcb/taste.py`: `data/user/taste.jsonl` (gitignored) logs swaps and votes; affinity (x2.5) feeds engine/spice
  ranking; `summary()` goes into the designer prompt.
- Claude backend (`pcb/claude.py`): **subscription by default** — the logged-in `claude` CLI in print mode
  (`--json-schema`, stream-json in/out so the art image goes through), billed to the user's Claude plan, with
  `ANTHROPIC_API_KEY` stripped from its env (otherwise the CLI bills the API). `PCB_CLAUDE_BACKEND=api` switches to the
  SDK + `.env` key (`ANTHROPIC_API_KEY=...`, gitignored). Never ask the user to paste a key into chat. Both backends
  share the prompt-hash cache. Personal use on this Mac only: don't deploy the app on the user's login.
- `app.py` re-executes itself under `.venv/bin/python` when `.venv` exists (the SDK lives there; Homebrew Python is
  externally managed). Set `PCB_NO_VENV=1` to skip that.
- Windows (2026-11-07): the venv is `.venv\Scripts\python.exe` (app.py runs it as a child process; execv detaches the
  console there). Every text file is opened with `encoding="utf-8"` (the cp1252 default broke the review files).
  `app.build_payload` keeps a review path absolute when it sits on another drive than the repo (tests put temp files
  on C:, the repo may live on D:). `precon.quote` leaves plain paths bare so printed follow-up commands stay copyable.

## Card art (built 2026-10-13)
- `scripts/fetch_arts.py` -> `data/arts.db` (gitignored): every artwork (Scryfall unique-artwork bulk, English paper only)
  plus the exact art WotC used in each precon (MTGJSON). Without it the picker loads one card at a time from Scryfall.
- `pcb/art.py` ranks a card's arts by checkable facts only: player's earlier pick > WotC's precon art for this commander >
  commander's set > same universe (set family) > same artist > flavor text naming the commander/tribe > frame > newest.
  Grab-bag sets (Secret Lair, promos) get no same-set credit. It never claims to know what an image shows.
- Web app: 🎨 on any row or the commander image opens the picker; picks are logged to taste (`art` events) and reused.
  Changing the face commander's art re-matches the other auto-picks. Decklists export as `1 Sol Ring (FIC) 359`.

## Design mode (built 2026-10-13, spec docs/superpowers/specs/2026-10-13-design-mode-design.md)
- Second mode beside Precon, which is unchanged. `pcb/designmode.py` runs: `identity.py` (Claude call 1: brief with
  labelled claims card-data / model-recall / interpretation, directions A/B/C, theme jobs, pool queries) ->
  `discover.py` (6 pipelines, round-robin cap 220, provenance; a 7th, resilience, on top of the cap for decks built
  around one type: >= 1/3 artifacts, >= 1/4 enchantments, or the commander's tribe. It finds cards that protect that
  type and wipes that spare it, spec docs/superpowers/specs/2026-10-15-resilience-pipeline-proposal.md) ->
  `curate.py` (call 2: M/T/E/R scores and a purpose,
  total = 8 x (.35M+.30T+.20E+.15R), no popularity term; assembly on the precon skeleton + job balancing; call 3: per-job
  comparisons and swaps, validated with role floor; confidence report). Functions are protected, cards aren't
  (audit P1, docs/audits/2026-10-14-design-audit.md): role slots (ramp/draw/removal/wipe/protection/tutor) start from
  the Precon builder's picks (`curate.precon_roles`), then `upgrade_roles` replaces any card whose own rules text
  doesn't do the job (`curate.performs`: tag AND text, reminder text stripped; the Precon builder itself puts cost
  reducers and Treasure-on-hit creatures in ramp slots) and lets a scored card that does the same job, with M >= the
  slot card's M and higher T, take the slot. Curation and revise use the same per-slot rule (`role_floor`): no blanket
  cap; a wipe may replace a wipe. Lands are still rule-based (audit: phase 2). `pcb/claude.py` is the shared call/cache.
- Grounding (F1-F3 of docs/research/FLAVOR_FIRST_AGENT_SPEC.md, `pcb/grounding.py`, wraps the other session's
  `pcb/flavor_eval.py`, which we don't edit): call 1 also returns concept words + `excluded` terms. Before scoring,
  code grades all three directions in one pass (`grounding.grade_directions`, see below). Every candidate gets
  code-found flavor evidence and baggage flags into call 2 (audit P2: shown as "string match:" + a separate "world: first printed in X"; world = the card's first printing in an
  expansion or an expansion's Commander set, `discover.FlavorIndex.origin`, never the card DB's default printing;
  world, creature type and `rules_keyword` alone never count as a theme link or toward coverage);
  curation swaps baggage or keeps it with a reason (`kept_despite_baggage`); the report lists depth and baggage.
  F4/F6/F7 (report only, `grounding.audit`): flavor density (descriptive, never a failure), odds a signature card is
  in the first 10 cards, share outside EDHREC's top 60. F8: curation's `custom_gaps` (max 3, labelled CUSTOM, never a slot).
  F10: a lightened (`<letter>-light`) deck keeps its original concept in the name and 2-3 signature picks.
- Cache: `data/cache/design/` by prompt hash. About 8 min per new build: three Opus calls (four when the reopen fires) on the Claude plan (or ~$1 on the API). Web: background job +
  `GET /api/progress`. CLI: `.venv/bin/python precon.py "<commander>" --design [--signal art] [--brief-only |
  --brief FILE]`.
- Judge: retired 2026-10-15. The user is the only judge of deck quality and tests decks on the server.
  `scripts/judge.py` stays in the repo, unused: no build, gate or acceptance step runs it or reads its results. Its
  tests were removed from the gate. Live builds use the plan's Opus limits (or API money): ask first.
- Creature floor: a forced 33 floor was tried and reverted 2026-10-15 (no measurable effect). Its experiment results
  were deleted with the judge's retirement. Replaced the same day by the rules' bodies floor (below).

## Hybrid design: graded concepts, purposes, packages, closing paths, reopen (built 2026-10-14, spec docs/superpowers/specs/2026-10-14-concepts-packages-design.md)
- Governing idea (spec section 0, the user's): every card earns its place by mechanical, thematic or experiential
  contribution; every inclusion needs a defensible purpose; cohesion beats density; EDHREC is evidence, not authority.
- Call 1 writes, per direction, a creative brief (promise, metaphor, distinction from the predictable deck, packages
  with an essential flag, essentials, intended interactions, a win path) and a design brief (below), and ranks A/B/C.
  The old twist package (an off-type package every direction had to have) was retired 2026-10-15. Jobs list their directions, package
  and part; `essential` comes from the package (a package an essential names is essential). `pcb/directions.py`
  reads old builds (string packages, chosen C/C-light) and new ones: never assume direction C.
- `grounding.grade_directions` grades all three in one pool pass and takes the first feasible one in Claude's ranking
  (no thin essential or win-path job, a checkable win path). Thin optional jobs lighten it to `<letter>-light`; thin
  essential ones keep their target and are conflicts.
- Design brief (2026-10-15, `pcb/designbrief.py`): main plan (one sentence; WotC's common shape: the commander's
  engine makes a resource, 1-3 converters, 2-4 amplifiers), 0-2 twists (an alternate win tied to the story that
  reuses main-plan pieces; zero is fine, ~23% of WotC precons have none), 2-3 big moments, flavor anchors (card + lore
  reason, labelled). `designmode.prepare()` runs call 1 + grading and stops at the chosen direction's brief;
  `finish(plan, design_brief)` goes on with the player's edit (cleaned in code: real cards only, caps; comma names
  rejoined). Its cards go in right after assembly via `deckbrief.force_cards(lands_and_wipes=True)`, marked `pet`
  (curation sees `[keep]`, nothing later cuts them, `revert_combos` skips them): a wipe may go in (the rules trim a
  plain wipe), a land takes a basic's place, never-play cards and illegal ones are refused into
  `design_mode["brief_refused"]` (shown in the panel and the review). Every later prompt reads `designbrief.lines`.
  Web: stage "brief" in `/api/progress`, an editor dialog (warns about never-play cards), then
  `POST /api/design/continue`; the plan stays in `app.PLANS` until the deck is built, so a failed build returns
  stage "error" with the edited brief and the player can try again. CLI: `--brief-only` saves the brief to `data/user/briefs/<commander>.json` (or
  `--out`), `--brief FILE` builds from an edited one. `data/research/WotC precon breakdown 2020-2026.xlsx` (the
  user's reference for the shape) isn't in the repo yet.
- Scoring is M/T/E/R + purpose (E = experiential contribution; it replaced D, which tracked obscurity) plus up to 3
  name-only scorer links. The purpose gate (`curate.defensible`): M >= 2, and one of M/T/E >= 4 or two >= 3; generic
  filler (T <= 1, E <= 2) only at M 5. Gate-failing cards fill theme slots only when too few pass (`GATE_PENALTY`,
  marked `purpose_ok: false`). Adds are judged by `curate.add_scores`: the scorer's scores when it rated the card,
  else Claude's own claim (`self_scored`). Curation, the reopen and Design-mode comment revisions all go through
  `role_floor(gate=True)`; Precon revisions aren't gated.
- Curation adds relationships (rules quotes checked word for word: quoted / inferred / thematic), primary and backup
  closing paths (membership and coverage only), essential statuses and stated purposes (the five-dimension
  self-check was removed 2026-10-15: no AI grading).
  `pcb/packages.py` checks them; the commander counts as a deck card. Cohesion = relationships and packages; density
  and `on_type` (cards sharing the commander's creature types) are descriptive only, never a trigger or a goal.
- `pcb/reopen.py`: if a check fails (win path, package, isolated > 25%, essentials; never an AI grade or a proxy
  metric), ONE repair call: up to 8 swaps from scored candidates that pass the gate, plus optional-package edits.
  Code protects essentials, signature cards (quoted relationships, signature picks, intended-interaction cards),
  essential and win-path targets and role slots; refusals that protected the concept turn still-failing checks into
  conflicts, shown first in the UI. Never a second reopen.
- The numbers (caps, gate thresholds, the penalty, 25%, 1/3, 3 links, 8 swaps) are hypotheses, tuned only by the
  user's own testing of decks (no AI judge). Call 1's six per-direction self-checks were removed 2026-10-15.
- After a swap or comment revise, `app.design_checks` re-runs the code checks (relationships, packages, isolated,
  closing-path membership, essentials) against the current deck for the payload; the stored design_mode stays the
  build-time record. Pets don't count toward the isolated trigger. A Design revise shortlist leaves out gate-failing
  cards. A chip ending in * is self-scored.

## Revisions and memory (built 2026-10-14, spec docs/superpowers/specs/2026-10-13-revisions-memory-design.md)
- `pcb/revisions.py`: `data/user/builds/<id>.json` (full state, written once, ~0.75 MB) + `revisions/<id>.json` (deck
  entries, source original/revised/manual/started_over, comment lineage). Every build auto-saves its original; ☰ My
  decks opens, stars and deletes. Ids are 12 hex chars, checked before any file access.
- Memory, three layers: the fixed skeleton (never learned); deck memory = the Step 2 questionnaire (`pcb/deckbrief.py`:
  pets forced in, nevers out of the pool) + why-chip reasons for that build only; craft memory (`pcb/preferences.py`,
  `data/user/memory.json`) = craft reasons seen for 3+ distinct commanders (partner order normalized, contrary
  chips subtract) are only SUGGESTED; `confirm()` by the player makes them used (audit P4); dismiss is undoable
  (`restore`); "stronger" is withheld from Design-mode prompts unless the deck's style is big/combo. Lint also blocks
  colors, card types, keywords, set names and card names at any position.
  Card affinity in `taste.py` is per commander. `taste.summary()` no longer goes to Claude (it broke the cache on
  every swap); `PREFS.prompt_block()` does, and is empty with no memory, so prompts stay byte-identical.
- `pcb/impact.py`: code-only notes when a swap pushes a precon number out of range / to its edge / past a bracket rule;
  shown per alternative and on swapped rows.
- `pcb/revise.py`: a comment revises the current deck in one cached Opus call (≤8 swaps, validated like curation,
  lands/pets/staples stay). The prompt holds the comment lineage, not comment-derived lessons, so the same comment on
  the same revision is a cache hit. "Start over" is a confirmed full rebuild. Live revises use the plan: ask first.

## Rule checks (built 2026-10-15; no AI judging anywhere, the user judges deck quality)
- `pcb/rules.py`: `check()` = 100 cards, singleton, color identity, Game Changers and tutors per bracket (bracket 2:
  0 GC, <= 1 tutor), 2-card infinites (when Spellbook answered), and lands/ramp/draw/removal/wipes inside WotC's
  modern p25-p75 (37-38, 11-16, 10-14, 7-12, 3-4), both ways, counted like `builder.validate` (lands by slot, the rest
  by primary role). `enforce()` fixes them in code at the end of every build, both modes (`builder.build`,
  `app.api_build`, the Precon designer pass, `precon.py`, `designmode.run` after the reopen): legality fixes swap for
  the same primary role (or a count-neutral card when that role has room); too many of a role cuts plain role cards
  first (role slot, no theme job, no text match, doesn't fire the trigger), too few replaces the weakest theme card
  whose own role isn't counted. Candidates are tried in the caller's order (Design: Claude-scored, gate-passing
  first); a role the pool lacks comes from the whole card DB (allowed here, most WotC precon appearances, then EDHREC
  rank). Pets, picks (tag "pick", incl. the player's hand swaps), Design concept cards (`keep`: signature picks and
  relationships, interaction cards, the primary path; they give way only to break a 2-card infinite with a player's
  card) and the commander are never cut; a card the player cut by hand never comes back (`cut_by_hand` keeps every
  cut in a chain of swaps on one slot); never-play cards are skipped everywhere, the DB fallback included; WotC
  staples go last. Every card a fix adds goes through Spellbook (`recheck`; `stale=True` asks
  first when pets went in after the last answer). What can't be fixed stays a warning. Manual swaps and comment
  revises are only warned about (live in the sidebar), never undone. Fixed entries carry `rule_fix` + `replaced`;
  `state["rules"]["fixed"]` is saved with the build and with each revision.
- Bodies floor (both modes): for a commander whose text grows with creatures (`engine.needs_bodies`: attack, enters,
  count), bodies (creatures + nonland cards that make a creature token FOR YOU: `create`, not `creates`, so Beast
  Within doesn't count; living weapon / For Mirrodin! / Job select by keyword since their token is reminder text)
  must reach `rules.body_floor_n` = 29, the p25 of the 11 flagged modern WotC precons, computed from the DB. Below it
  the best body replaces the weakest non-body theme card, unless one of the commander's own WotC precons ran fewer
  (The Tenth Doctor 24, Invisible Woman 21): then only a warning. `rules.body_line` shows the number.
- Regression: Level 0 = the old builder plus the recorded rule fixes (Lathliss/dragons: 5 wipes, 17 ramp).
- Theme by trigger (`engine.read_trigger` / `fires` / `credit_jobs`): the commander's first trigger about the
  player's own cards (combat damage, attacks, "whenever you attack [with ...]", enters, dies / put into a graveyard,
  "for each / the number of X you control", "if one or more X would be created", "each other X becomes a copy").
  Skipped: the commander itself (every word of every face's name, pronouns), "your commander", opponents and
  players. Subjects: creature types (also ones text_tribes skips, Human/Hero) and groups (outlaw), creature, token,
  land types (lands of that type; for "land", cards that put lands into play), card types (artifact, Food,
  permanent...). A card fires it if it is that type on a creature face (Kindred spells don't), a changeling, makes
  that token for you (`create`, not `creates`), amasses (Army) or grants the type (Ygra: other creatures are Food).
  An offline sweep of all 3,472 commanders (2026-10-15) found no subject that no card fires. Design mode credits cards that fire it with the jobs named for the subject
  or the payoff words in the trigger's sentence (Anowon: Rogues and changelings count for `mill_payoffs` and
  `rogue_bodies`), after scoring, after assembly and at the end. A card that fires it is never "plain" for the rules'
  trims. The sidebar and CLI show "Theme by trigger: N cards fire ...".

## Card web (built 2026-10-19, from the research in the user's compass_artifact note)
- `pcb/web.py`: each card's produces / consumes / hates over 13 resources (bodies, artifact tokens, deaths, enter
  triggers, graveyard, +1/+1 counters, spells cast, cards drawn, life gained, lands entering, mana, combat,
  team_combat) from its own text (reminder stripped, `create` not `creates`, a nonlegendary card's first word isn't a
  nickname) plus Tagger tags. Only creature deaths are deaths (sac-outlet / board-wipe tags are checked against the
  text: Harrow, Sunfall, Evacuation make none). A creature's own attack trigger consumes team_combat, which only
  team-wide evasion, pumps and extra combats make, so one flyer doesn't feed another; `gain()` = edges to the cards
  already picked,
  diminishing per resource (DECAY 0.6), +0.5 per loop (max 3), -1 per anti-synergy (Rest in Peace vs recursion).
  Code only, no popularity, no AI. `metrics()`: connected share (nonland cards linked to 2+ others), loops, hub share,
  packages (resources with 2+ producers and 2+ consumers).
- `scripts/analyze_web.py` -> `data/web_model.json` (committed): WotC's 75 modern precons, median 60% connected
  (p25-p75 44-76%), 3 loops, 4 packages (re-measured 2026-10-19 after the tag fixes).
- Enabler/payoff balance (2026-10-19, from the fun & flavor research, `docs/research/FUN_FLAVOR_CHECK.md`): each
  package's producers per consumer next to WotC's p25-p75 for THAT resource (`web_model.json` "ratios"; graveyard
  0.32-0.57, combat 2.5-5, tokens 0.94-2.55), only where WotC built 10+ such packages (`web.RATIO_MIN_PACKAGES`).
  Report only (sidebar info line, review rows, CLI): 42% of WotC's own packages and 62 of 75 decks fall outside.

## Fun & flavor checks (built 2026-10-19, from `docs/research/FUN_FLAVOR_CHECK.md`; all report only, no fixes)
- Theme by trigger shows the odds one firing card is in the opening 7 (`engine.opening_odds`, hypergeometric over 99)
  and warns under 7 cards (`engine.THEME_FLOOR`, the 7x9 rule of thumb; WotC's 16 readable triggers run 11-43).
- Salt (`pcb/salt.py`): cards EDHREC players rate 2+ of 4 to play against, from EDHREC's top-100 salt page (cached 30
  days, stale copy offline). Sidebar, review brief, CLI. A mood survey, never a block; brackets 1-3 already exclude
  most of the list (mass land denial, Game Changers).
- Faction watermarks: `arts.db` stores Scryfall's watermark (last column; rebuild with `scripts/fetch_arts.py`).
  `FlavorIndex.factions` keeps story groups (guilds, clans, colleges, families, nations, Phyrexian/Mirran), not event
  or mechanic marks. Design mode's scorer sees "faction: Orzhov watermark, as on the commander" like world: it
  confirms a set or lore claim, never a theme link alone. The scorer's system prompt was left as is (cache).
- `profiles.json` `_second_source`: the Command Zone 2025 template next to the b3 inferences; no code reads it.
- `fill_deck(web_weight=)`, default `WEIGHTS["web"] = 0.03`: best reprint recall in the cold backtest (42.2%, holdout
  45.6%; 0 gives 42.1%), cold builds' median connected share 0.58 -> 0.64, inside WotC's range; 0.1 costs 1.4 points
  of recall and over-connects (6 packages), 0.3 costs 5.1. App-path builds (own EDHREC page, the 71 test commanders):
  level 0 median 0.56 -> 0.59, level 2 (UI default) 0.64 either way, since the creative layer already adds linked
  cards. Applies to role and theme picks, both modes (Design assembles with fill_deck). Sidebar, review file and CLI
  show the web next to WotC's range. `test_regression` pins it to 0. `backtest.evaluate` builds with `weights["web"]`.

## Tuned mode and combo tags (built 2026-10-19, same research note)
- `data/profiles.json`: the target profiles the WotC / Tuned toggle swaps. `wotc` = the measured precon ranges;
  `b3` / `b4` ranges, avg MV, web weight (0.06 / 0.1) and per-stage swap caps are the research note's INFERENCES,
  labelled so in the file and the UI: calibrate with playtests. `rules.ranges/check/enforce(profile=)` use them.
- `pcb/tune.py` `tune()`: from a built deck, ordered swaps toward bracket 3 or 4, scored by the candidate pool at that
  bracket (EDHREC's upgraded/optimized pages, one fetch per commander, cached), never an AI grade: 1 mana (lands that
  always enter tapped -> better untapped lands), 2 card draw and interaction (same role, weakest by score + web cut
  first, instants favoured for removal), 3 engine (uncounted theme cards only, never thinning the web), 4 Game Changers
  up to the bracket's limit; then `rules.enforce` to the tuned profile, keeping every stage's adds and cuts. Pets,
  picks, the player's hand cuts (never re-added), Design mode's concept cards (`app.design_keep`) and the commander
  stay; the mana stage keeps the deck's colors (`tune.land_fits`: no colorless land for a dual, no Command Tower in a
  mono or colorless deck). A tuned deck is compared with its target everywhere (`rules.state_profile`,
  `builder.validate(profile=)`: sidebar, impact notes, revise prompt, review, designer pass), avg MV included.
  Web: "Tune to bracket 3/4…" on the deck page (`POST /api/tune`), the Tuned panel lists swaps by stage, saved as a
  revision with its bracket and swaps (revisions now store `bracket` and `tuned`). CLI: `--tune 3|4`. Direct bracket
  3/4 builds are unchanged.
- `builder.banned_combo(c, bracket)` is the one combo rule: brackets 1-2 ban every 2-card infinite, bracket 3 only
  Commander Spellbook's R (Ruthless) / B tags or untagged ones, 4-5 none. `find_combos` keeps `bracket_tag` and
  `salt` (checked against the live API 2026-10-19).
- The feedback form has a playtest log (turn it ended vs WotC's 9/8/6/4 turns, how it ended, interactions, fun 1-5).

## Review and feedback files (built 2026-10-15)
- `pcb/review.py`: every saved revision (the build's original, manual saves, comment revises, the designer pass) writes
  `data/user/reviews/<date>-<commander>-<rev_id>.md`: the brief on top (Design: the design brief; Precon: engine read
  and theme), counts next to WotC's p25-p75 (rules counting, plus creatures, avg MV and the bodies floor), rule
  warnings and fixes, then the decklist grouped lands / ramp / draw / removal / wipes / theme / twist / big moments /
  flavor anchors. Next to it, `...-feedback.md`: a blank form (date, commander, what's wrong, "WotC would never"
  cards, missing cards), written once and never overwritten. The CLI writes both too (id = random 12 hex).
- **No code reads the feedback files.** Don't act on the user's notes automatically: look across them for patterns
  only when the user asks. Reviews live in `Store.reviews` (gitignored data/user) and survive revision deletes.

## Gate
- `.venv/bin/python -m unittest discover -s tests -t .` (EDHREC pages are frozen in
  `tests/fixtures/edhrec_pages.json.gz`, see `tests/pins.py`: the live ones refresh every two weeks and used to move the
  baseline decks. A test that needs a new page says how to freeze it).
  Designer tests use fake results: no key, no cost.

## Playtest (built 2026-10-20, spec docs/superpowers/specs/2026-10-19-playtest-design.md, plan docs/superpowers/plans/2026-10-19-playtest.md)
- Code only, no AI, no network: `pcb/simcards.py` compiles each card into a Sim (cost, body, abilities with timing
  and amounts, a quality label: parsed / partial / vanilla / unmodelled; `describe()` says it in words; PARSER_VERSION 2);
  `pcb/playtest.py` plays seeded four-player games: my deck in one seat, three of WotC's 75 modern precons drawn per
  game from the seed (`wotcdecks.pods`, never the deck's own commander) piloted by the same code (attack the seat
  closest to dying by the damage that connects under its blocks, swing with the rest when the damage pays for the
  board it costs, greedy blocks, held removal and wipes cast on Playgroup.gg's measured timing curves, aimed at the
  biggest threat; the table concedes to a seat three swings from clearing it when nobody can race and no wipe is
  held; kappa weighs my seat as a removal target, fixed at 1.0 = like any other, not fitted); I can die. Without a pod
  source the old rate model is the fallback and the report says so. `end` = the turn the game ended for me: the table
  cleared, or the turn I died (`pace.wotc.death_in_window_counts` true, the user's literal reading, 2026-10-20: a
  game over on turns 10-15 is on pace whoever won it; known limitation: a deck of blank lands can pass by dying inside
  the window, so the died share stays next to the pass share). The quality measures never reward dying:
  `playtest.clear_turn` counts a game the deck didn't win at the cap for mean end, the paired comparisons, the loop's
  acceptance and the certification.
- Pace (the user's rule, fixed): on pace = a KO by turn 8, or the game over on turns 10-15 (turn 9 counts). Target =
  WotC's p25 deck's pass share (`default_target: "wotc_p25"`, resolved by `playtest.target`), a player's number wins.
- `pcb/diagnose.py`: 13 holes in the user's categories (mana, cards, board, strategy, closing); a hole fires when the
  deck is below target and its number is worse than 3 in 4 WotC precons; findings are counts from games.
  `pcb/flavorfit.py`: flavor first for swaps (strong: the commander's world, its name on the shown printing, Design
  concept words; kin: fires the trigger, shares a type, theme, legendary, WotC's own precon, tribe flavor, job);
  `pcb/reslot.py`: the loop (spec s.14; victims, flavor tiers T1/T2/T3, select on seed set A, confirm on B, net check
  on D, report on C; caps 8 swaps / 8 rounds / 45 s; pets, picks, tuned and playtest adds, Design concept cards, liked
  interaction and unread cards never cut; `rules.enforce` at the end). Report only when uncalibrated, bracket 3-4,
  tuned or `fix: false`; pace and closing holes (walled, no reach) never drive a swap until a Forge cross-check exists.
- Calibration: `scripts/calibrate_playtest.py` -> `data/playtest_model.json` (committed), about 20 minutes of CPU.
  2026-10-20, final run of the day, honest and untuned: **calibrated** by the gating checks (66 decks kept, kappa
  symmetric, seed stability 0.89, kappa band 0.99, too fast 3%), so **the loop acts on the certified holes: mana
  screw only** (2026-10-21: under PARSER_VERSION 3, the Forge reader, screw and few bodies certified; under
  PARSER_VERSION 4, slice 2, the same two since the false alarm counts the top 2, 2026-10-22: see the Forge reader
  and Slice 2 sections) (hurt 96% of WotC's decks when planted, named in 98%, false alarms 6%). The diagnosis's naming was
  reworked the same evening (spec s.18 items 17-18; each failing hole's reason sits in the model's "certified"
  notes, `calibrate_playtest.CERT_NOTES`): the lift rule went (under the literal pace rule lost games are early
  deaths and stalls, and it dropped the planted board, strategy and closing holes); flood, clunky and out of gas got
  symptoms WotC's decks actually show (2+ lands stuck in hand on 2+ of turns 6-10, the round log's `hand_lands`; 3+
  spells the mana doesn't pay for, colors aside; topdecking: at most 1 spell and under 2 lands in hand), the old ones
  showed in under 1% of WotC's games; the closing holes ask for a board at WotC's p25 (was p50) and no KO by turn 15
  (was 10, true in 90% of games); the strategy change keeps the bodies (typed triggers only, 3 decks); stranded
  counts combat deaths (`deaths` in the round log). Named in the top 2, before -> after (hurt / false alarms after):
  flood 0 -> 58 (hurt 9: six extra basics don't hurt a mana-bound pilot), out_of_gas 8 -> 47 (97 / 9), too_much_draw
  33 -> 48 (89 / 11; the engine reads cantrips as few bodies), clunky 53 -> 56 (92 / 6), small_board 65 -> 70 (46 of
  66, the bar is 70), few_bodies 89 -> 74 (100 / 11: the rule's own base rate, a WotC deck in the bottom quarter on
  both pass share and bodies fires it), no_reach 9 -> 18, walled 2 -> 6 (the defender blocks only to kill and
  survive, so evasion is worth 12% of combat damage), stranded 0 -> 12 (the biggest resource's payoffs feed
  themselves), colors 35 -> 37 (hurt 28: WotC's dual-land-rich bases make the change mild; a one-colour base hurts
  94%). Rate holes measure their distance on the arcsine-root scale since 2026-10-20 (asin(sqrt(p)): the same
  sampling noise at every rate, floor 1/(2 sqrt n); median holes keep their units; spec s.18 item 19), installed on
  the user's yes after a scratch preview promised few_bodies 76 -> 80 and the model re-certified under it (1153 s
  CPU): hurt and false alarms identical for every hole (the scale is monotonic), named in the top 2 before -> after
  few_bodies 74 -> 76 (49 -> 50 of 66), trigger_idle 0 -> 33 (1 of 3), too_much_draw 48 -> 47, out_of_gas 47 -> 42
  (31 -> 28), every other hole unchanged, small_board still 46 of 66 against the 70% bar, screw still the only
  certified hole. A wash: too much draw (WotC line p75 1.6% of games) still ranks above a planted few bodies on 29 of
  66 decks, and the scale favours the median holes over every rate hole (few bodies now outranks a planted out of
  gas on 14 decks). Whether it stays is the user's call; `git revert` of the two 2026-10-20 arcsine commits undoes
  it. Context (recorded, not gates): WotC pods play to a median of 10 rounds, 3.7% over by round 6 (Playgroup, all brackets: 9,
  13%); combat is 96% of finishes (Playgroup 63%; a conceded game is recorded by the board that won it). WotC's
  precons are on pace in 68% of games at the median under the literal pace reading (p25 65% = the target, p75 71%),
  die in 74%, mean end (unwon games at the cap) p50 18.4. kappa is NOT fitted: it weighs only my seat as a removal
  target, so the whole-table histogram could identify it only through my seat's immunity (with concessions the fit
  picked 0.00); 1.0 by symmetry, `--histogram` runs the fit as a diagnostic. `data/playtest.json` holds every
  hypothesis and Playgroup's numbers with sources.
- The pilots' open work (2026-10-20): four labelled hypotheses in `data/playtest.json` (engine section and top level),
  each with a test in `tests/test_playtest.py`, each measured on 66 WotC precons x 40 whole games and then by the full
  calibration. H4 every seat draws on its first turn (CR 103.8c; the build used the two-player rule; no measurable
  effect). H1 attack: the target is the seat closest to dying by the damage that connects under its own blocks
  (`target_by_through`), and the attackers the per-body rule leaves home join when the damage they add is at least
  the power the attack loses (`attack_exchange` 1.0, the even exchange; `_forecast` reads the defender's
  deterministic blocks): stalls 19% -> 11%, median 13 -> 12. H3 a life KO is labelled by its finishing blow
  (`ko_cause` "blow", what Playgroup's winning table records) and X burn is cast with a real X (was 0, so never). H2
  the table concedes (`concede_turns` 3, the user's mandate; 2 was the first guess, 1 changes nothing) to a seat whose
  attackers would kill every other seat within three swings when the others together cannot kill it as fast and
  none holds a wipe: median 12 -> 10. What remains is not a pilot rule: precon pods never end by round 6 under any
  rule tried (Playgroup's 13% is the all-bracket mix, combo and alt-win games included), and WotC's precons drain too
  little for 24% noncombat finishes; those comparisons are context, not gates (spec s.11.4 as revised).
- Surfaces: `POST /api/playtest {build_id, target?, fix?}` (a background job, progress stages `playtest-*`; busy flag
  `playtesting`; swaps save a "Playtested: ..." revision, else the record rides on the current one; stale once the
  deck changes), `GET /api/playtest/replay?build_id&game=N` (one game turn by turn) and `/api/playtest/cards`
  (what the sim read each card to do), the Playtest panel beside the Tuned panel with the honesty line first, a
  "Playtest after building" checkbox (localStorage), the sidebar line, `## Playtest` in the review file, CLI
  `--no-playtest` / `--target`. Tune never cuts `playtest` adds.
- Gate note: tests use shrunk seed sets and patch the acceptance helpers (`improves`, `confirmed`, `net_ok`); the
  committed model must match PARSER_VERSION (`tests/test_calibrate.CommittedModel`).

## Forge reader (built 2026-10-21, spec docs/superpowers/specs/2026-10-21-forge-reader-design.md, plan docs/superpowers/plans/2026-10-21-forge-reader.md)
- Slice 1 of "the playtest plays the deck's own cards" (docs/research/PLAYTEST_BOTS.md step 3-4 and the 2026-10-21
  addendum). `scripts/fetch_forge.py` makes a sparse, shallow checkout of Forge's `cardsfolder` and `tokenscripts`
  under `data/raw/forge/repo` (gitignored) at the commit in `data/forge_pin.json` (committed: a sha only; `--refresh`
  moves it). **Licence rule (Forge is GPL-3.0): the checkout and anything derived from it live under data/raw and
  data/cache and are never committed; tests use synthetic scripts in Forge's format written here, never copies.**
  The files are untrusted data: read as text, never executed, paths checked to stay inside the checkout.
- `pcb/forgeread.py` translates a card's script into `simcards.Ability` records unit by unit (a `T:`/`A:`/`S:` root
  with its SubAbility chain): the mapping tables for trigger modes, ApiTypes, statics, selectors, costs, `Count$`
  amounts and the conditions the engine evaluates are the spec's sections 7.3-7.9. A unit attaches to its Oracle
  line by description (the text after an activation's cost too). Anything it can't map stays unread with the line
  kept, as the regex does; an unmappable selector restriction fires the broad trigger with `cond` and lists the line.
  `FORGE_VERSION` sits next to `PARSER_VERSION`.
- Reader order (`simcards.compile_card(..., readers=)`, default `READERS` = `PCB_READERS` env or "forge,regex"):
  Forge first, the regex second, line by line; where both read a line and differ, a JSON line goes to
  `data/user/reader_review.jsonl` (Colt's review list; nothing reads it back) and Forge's reading is kept. `Sim.reader`
  (forge / regex / both / none) and `extra["by"]` carry provenance; `Sim.noops` holds lines read as "not modelled"
  (scry, surveil, an opponent's life gain); `describe()` shows all of it. A Forge unit's activation with several
  effects is one `multi` ability (`simcards.flat()` lists the parts); the regex's activations are unchanged.
  tests/test_simcards.py's existing classes pin `readers=("regex",)`; Forge is tested in tests/test_forgeread.py
  (synthetic scripts), tests/test_simcards.Readers and tests/test_simcards_cards.py (one fixture per commander Forge
  reads; skipped without the checkout). tests/__init__.py points the review log at a temp file for the gate.
- Schema growth: when `sac` (whenever you sacrifice); effects `food`, `blood` (counts like Treasure), `energy` (a pool),
  `lose` (life I lose), `discard`, `tap`; amounts `("stat", power|toughness, self|it)` and `("ctr", kind)`; counters
  carry `kind`; `draw` `who: opponent`, `mill` `who: self|all`, `impulse` with `until` (turn / next_turn / ever);
  `extra["if"]` is a condition the engine evaluates (count, cast / entered this turn, my_turn, hand, life, lands, its
  own counters or power, the spell's power, an opponent's life lost this turn, life gained), `cond` stays the half-the-time
  fallback; costs gain `sac_what`, `ctr`, `energy`, `life`, `discard`; a triggered ability may carry a `cost` ("you
  may pay {2}. When you do"), paid from the pool on my turn, from `open` off-turn, never at my upkeep.
- Engine hypotheses H5-H9 in data/playtest.json (a priori, labelled): Food cracked while life <= 30, Blood with a dead
  land and 7+ lands, sacrifice costs from tokens then lands above 7 (never a nontoken creature or the commander),
  life costs above 20, discard costs from 4+ cards. `_Body.frozen` is a tap effect's flag (attackers tapping but
  still blocking on other seats' turns is an older limitation, left as is).
- Measured (`scripts/reader_report.py` -> docs/research/2026-10-21-forge-reader-report.md, numbers only): over the
  3,111 pool cards unmodelled 402 -> 265, vanilla 815 -> 564, partial 1,104 -> 1,480, parsed 790 -> 802 (eight
  commanders lost "parsed" honestly: Forge marks a clause the regex skipped); read 87.1% -> 91.5%; 968 cards (31%)
  play differently; Forge reads a line on 56 of the 79 commanders and changes play for 48. The unread list for the
  later Claude pass: `data/user/reader_unread.json` (2,309 cards with an unread line, rewritten by the report script).
  The review list held 856 lines after the first full run. Built decks draw from the whole pool, so the report also
  compiles every Commander-legal nonland card (30,986, against a five-color identity): read 82.7% -> 89.0%,
  unmodelled 17.3% -> 11.0%, 9,194 cards (29.7%) play differently, 37 have no Forge script; the whole-pool unread list
  (21,143 cards) is `data/user/reader_unread_all.json`. Under FORGE_VERSION 2 (the graveyard, slice 2, same day):
  precon pool parsed 862, partial 1,500, vanilla 519, unmodelled 230 (read 92.6%), 1,069 cards (34%) play
  differently, unread list 2,249; whole pool parsed 33.8%, unmodelled 10.0%, 9,972 cards (32%) play differently,
  unread list 20,512. FORGE_VERSION 3 (the pilot's two translator fixes: `Investigate` reads `Num$` too, a `Draw`
  with `Defined$ TargetedAndYou` or `You & X` draws for both players) moves two cards: 1,067 play differently,
  whole-pool unread list 20,515.
- Calibration under PARSER_VERSION 3 (2026-10-21, 1,397 s CPU, `scripts/calibrate_playtest.py`, honest and untuned):
  **calibrated**; 74 of 75 decks kept (the better-read decks pass the 80% filter; only Masters of Evil stays out),
  seed stability 0.885, kappa band 0.985, too fast 2.6%; WotC pass share p25 / p50 / p75 0.633 / 0.663 / 0.712 (was
  0.648 / 0.679 / 0.712, so the default target is now 63%), mean end p50 18.8, died p50 0.77. Certified holes:
  **mana screw** (hurt 95%, named 99%, false alarms 5%) and, new, **few bodies** (hurt 100%, named 74%, false alarms
  8%, under the 10% bar it missed before at 10.6%), so the reslot loop now acts on both. Still uncertified, before ->
  after (named / false alarms): colors 37% / 7%, flood 69% / 3% (hurt 12%), clunky 61% / 4%, too much draw 47% / 12%,
  out of gas 43% / 10%, small board 64% / 5%, trigger idle 50% / 0% (3 decks), stranded 16% / 8%, walled 16% / 0%,
  no reach 14% / 1%. Context (not gates): games over by round 6 2.1%, median 10 rounds, KO causes combat +34
  points over Playgroup, noncombat -23.

## Slice 2: graveyard, attackers tap, cheat sheets (built 2026-10-21, spec docs/superpowers/specs/2026-10-21-graveyard-pilot-cheatsheets-design.md)
- **Graveyard** (`_Seat.grave`, plans in arrival order; rate seats have none): a nontoken card goes there when it dies
  or is destroyed, when an aura falls off, when an instant / sorcery / held answer resolves, when milled, discarded
  (Blood too) or a land is sacrificed; the commander goes home, tokens vanish, impulse cards expire into nowhere.
  Whens `to_grave` (extra `from` any / not_battlefield, `whose`; an opponent's card from anywhere but the battlefield
  reaches "any" triggers through `others_event`) and `leaves_grave` (once per return). Effect `return` (`what`, `to`
  battlefield / hand, `tapped`, `any_grave`, `max_power`, `max_cmc`): the biggest creature by power then mana value,
  else the dearest permanent, for the battlefield; the dearest nonland card (or a land when named) for hand; a land
  comes in through `_land_in` without using the drop. A return spell waits for a target (`_Plan.needs_grave`); a
  returned card is "it" for the rest of the trigger (`scope: "returned"`, Admiral Brass's haste). Amount `("grave",
  subject)`, conditions `("grave", subject, cmp, n)` (threshold) and `("grave_types", cmp, n)` (delirium). Land Sims
  now carry their subtypes (a Desert matches `desert`). FORGE_VERSION 2 maps the Forge lines (spec s.5). Fixtures:
  Disa, Admiral Brass, Teval, Quintorius, Dogmeat, Sidar Jabari, Yuma.
- **H10 attackers tap** (rule): `units()` leaves out tapped bodies, so an attacker can't block on the next seats'
  turns; the concession rule reads the literal tapped state at round start. **H10b `reserve_when_lethal`**
  (hypothesis, true): when an opponent's whole board could deal my life or more next turn, the biggest-toughness
  ready bodies stay home, each absorbing the largest attacker, until the unblocked power is under my life; vigilance
  bodies attack and still block; a target the whole attack would kill is left out of the check.
- **Cheat sheets** (`pcb/cheatsheet.py`): per-card scripts written by Claude in the simulator's own schema, through
  the Batch API with the API key only (`designer.load_env`, never the CLI), a JSON-schema answer (abilities with a
  line index, extras as key/value pairs; noops; unread lines), validated in code (`validate`: unknown whens, effects,
  amounts, subject words and line indexes dropped and listed; the rest tagged `by: "claude"`), cached by hash(Oracle
  text, SCHEMA_VERSION = PARSER_VERSION, model, PROMPT_VERSION). The `claude` reader sits between Forge and the regex
  (`READERS` default "forge,claude,regex") and reads only `data/cache/cheatsheets/live/`, which stays empty until
  Colt promotes a model's sheets; a pilot's sheets live under `data/cache/cheatsheets/pilot/<model>/`
  (`scripts/cheatsheet_pilot.py`: 100 cards Forge reads completely + 100 unread cards with the keyword-only ones left
  out, effort medium, the system prompt under a cache breakpoint; `--dry-run` builds the requests without the
  network; `--report` rewrites docs/research/2026-10-21-cheatsheet-pilot.md). tests/__init__.py points the live
  directory at a temp folder for the gate. No sheet carries a value, grade or priority.
- **Pilot results** (docs/research/2026-10-21-cheatsheet-pilot.md, numbers only; every run scores the same 200 cards,
  kept in `pilot/<model>/requests_v<N>.json`; `--remeasure [--prompt-version N]` re-scores saved sheets after a
  harness fix without the network; loose = exact once `cond` and the ignorable extras are dropped): of the 129 lines
  Forge read on the 100 known cards, Haiku 5.5 prompt v1 exact 54% / loose 60% / effect-only 78%, 47 cards fully
  exact, $0.027; prompt v2 (modal bullets, monarch, the +1/+1 counter name, a trigger's payment as a cost, keyword
  lists by comma) 60% / 65% / 78%, 52 cards, $0.028. Sonnet 5.5 v1 67% / 76% / 83%, 62 cards, $0.258; v2 66% / 75% /
  83%, 59 cards, $0.259: no change. On the 100 unread cards: 91-95 schema-valid sheets, a reading for 63-68 cards
  (84-98 lines). What still differs is convention, not error: Forge reads "look at the top N, you may put one in
  hand" as an impulse draw and "gains indestructible" as protect where Claude leaves the line or writes a grant;
  `each` against `all`; -1/-1 counters as removal. Invalid sheets fail on amounts the schema lacks (`count:defender`,
  `x*2`) and keywords it lacks (ward). Nothing is live: promoting a model's sheets is Colt's call.
- **Calibration under PARSER_VERSION 4** (2026-10-21/22, honest and untuned): **calibrated** (74 decks kept, seed
  stability 0.886, kappa band 0.990, too fast 3.0%; WotC pass share p25 / p50 / p75 0.621 / 0.655 / 0.708, so the
  default target is 62%; mean end p50 18.6, died p50 0.76). The first run (1,365 s CPU, FORGE_VERSION 2) certified
  **no hole**: mana screw hurt 96%, named 96%, but fired somewhere in the list on 8 of 74 unchanged decks (10.8%
  against the 10% bar; 5.4% under PARSER_VERSION 3), few bodies on 14.9%. A scratch re-run showed 20 of 74 decks
  below the target, screw firing on 8 of them and in the top 2 on 4: the naming check counted the top 2 while the
  alarm counted any firing. Colt's decision (2026-10-22, spec s.11.6 and s.18 item 20): a false alarm is the hole in
  the top 2 of the unchanged deck, as naming counts it; the bar stays 10%, hurt and named are untouched, nothing
  else was tuned. Recalibrated under that count (1,934 s CPU, FORGE_VERSION 3, so the model matches the committed
  translator): certified **mana screw** (hurt 96%, named 96%, false alarms 5.4%) and **few bodies** (100% / 78% /
  5.4%), so the reslot loop acts on both again. The rest, named / false alarms: colors 37% / 1% (hurt 33%), flood
  68% / 3% (hurt 10%), clunky 58% / 8%, too much draw 45% / 12%, out of gas 45% / 4%, small board 65% / 3%, trigger
  idle 25% / 0% (4 decks), stranded 14% / 2%, walled 8% / 1%, no reach 23% / 1%. Hurt and named drifted a point or
  two between the runs because the two FORGE_VERSION 3 cards changed games they sit in. Context, not gates: games
  over by round 6 2.9%, median 10 rounds, KO causes combat +33 points over Playgroup, noncombat -22.

## Audit mode, phase 1 (built 2026-12-16, spec docs/superpowers/specs/2026-12-16-audit-mode-design.md, section 6 wins)
- `precon.py --audit FILE [--bracket 3] [--role accelerator|payoff|core_engine] [--module aristocrats]` checks any
  decklist against the user's primer. **Code only: no AI, and nothing is fetched except the Commander Spellbook combo
  check.** Precon and Design modes don't use any of it. The web page is the next section; learning loops (phase 3) aren't built.
- The primer: `docs/primer/Core_Engine.md` (v3.1) is the human document, `data/primer/core.json` and
  `data/primer/modules/*.json` the same numbers as data. Every number quotes its line (`src`) and
  `tests/test_audit_primer.py` fails when the two drift: **change both together and bump the version.** The user
  approves every primer patch; the AI only proposes. A patch to the deck builders must also pass the cold backtest.
- `pcb/audit/`: `names.py` (exact names, reskins through `data/card_names.json` from `scripts/fetch_names.py`; never
  guesses, an unread card blocks) -> `tags.py` (what each card counts as, with why and confidence; the primer's own
  rulings plus every misread found since are `tests/fixtures/primer_rulings.json`: add a card there before fixing a
  rule) -> `primer.targets` (dials to ranges, `curve`, `turn_plan`) -> `measure.py` (each line with its cards, mana
  value spread and the cards it depends on; `hard_limits`) -> `signoff.py` -> `report.py`.
- Verdict: any shortage, a power number over its bracket (burst ramp only: A3's POWER row), a broken rule or an unread
  card blocks. The player can keep anything but legality and unread cards (`--accept "targeted=flavor"`); it lapses
  when the number gets worse. Since 2026-12-17 every shortage blocks, as v3.1 says (`primer.LOW_IS_FINE` is empty: a
  cheap average, few tutors and few two-job cards block too), and too many tutors is a watch item, not an up-shift
  (the primer's bracket notes say tutors aren't limited). Both were the AI's reading of the primer: the user can overrule.
- Core check, 2026-12-17 (every primer rule against the code; the report is a Claude Doc in the project, not in the
  repo). Fixed then: protection is counted with recursion (B1, B6; the share at three mana or less stays the shields'
  own); "Two-mana rocks" is a line with a limit of none beside a commander of three or less, green or Option A (A1);
  phasing out a target counts as removal and protection, both to confirm (B5: March of Swirling Mist); wipes limited
  by mana value or toughness go to confirm as resets; the P1 land steps (38 / 37 / 36.5) are for an average of 3.0 and
  shift with the deck's own average by Karsten's formula, the other profiles follow the formula down to their floor;
  P7's 32-land floor is Bracket 4 only (below it the lowest other floor, 34, stands in: the primer gives none); the
  Role Overlap Rule moves only the slots it really cut and takes 1 or 2; `tags.tag(profile=)` applies A4's
  double-dips (P2 burn at any target is a way to close, P3 land ramp is a plan card, P4 cantrips are early plays,
  P5 pillowfort and tax pieces protect, P7 tutors close).
- Still not built from the primer: the stress tests and the goldfish (listed, never run, can't change the verdict), the
  straddle rule, the engine in your own hands share, blind spots and protection layers, the hit-rate and mana value
  gates, effective mana value beyond ramp activations, the 115 -> 100 cutting workflow, the mulligan guide, the
  three-act plan, odds for buckets and lands.
- Words the player sees are plain (fast / scaling / burst ramp, never "dial", "P1", "leak", LOW/HIGH): tests check it.
- Game Changers, fast mana and the 2026-12-14 unbans come from `core.json`: precon.db's `game_changer` flags are from
  October (53 of 59) and bracket 3's combo rule in `builder.banned_combo` is the old one. Precon mode still uses both.
- An independent review (2026-12-16) found misreads that were patterns, not single cards ("untap target" read as removal,
  "Landfall — Whenever" unseen as repeating). After changing a tag rule, compare the 5,000 most-played cards with the
  Tagger tags and read the disagreements. `builder.find_combos` now returns `requires`: a pair that needs a third card
  isn't a two-card combo in the audit; Precon mode ignores the field.
- Confirmed card calls: `data/user/card_tags.json` (gitignored), set with `--confirm "Saw in Half:targeted=no"`.
- Not proven against the user's corrected four-player audits yet: the review and its four lists aren't in the repo.

## Audit page, phase 2 (built 2026-12-16, plan docs/superpowers/plans/2026-12-16-audit-page.md, spec sections 6-7)
- Redesigned 2026-12-17 (the user picked it from a clickable prototype): white, black, mist, sea teal and one yellow.
  **Yellow always means "look here" and nothing else.** Hanken Grotesk. The light colors hang on
  `body:has(#audit:not([hidden]))`, which also recolors the shared top bar, dialogs and messages.
- Overview redrawn 2026-12-18 from the user's design canvas (board C): one sentence with the count of fixes, a chip per
  category, then every category in turn: its number, a bar with the target and a marker, "Where they sit on your curve",
  and its cards as Text / Text compact / Image grid / Image stacks (`showAs`, kept in localStorage). A yellow banner per
  finding opens a fix in place (`inline`, its own state: the side panel's `ideas` are reset whenever a panel opens).
  Curve, Cards and Checks are still tabs, in a row under the verdict; Share and Settings sit at its end.
- `web/audit.js` + `web/audit.css`, address `#audit/<id>` plus `/curve`, `/cards`, `/checks` (Back works between tabs).
  `audit.js` draws one payload and counts nothing. Details open in a side panel
  (`stack`: list, metric, card, settings, share, test, line), one swap idea at a time. Short names are `NAMES` in audit.js.
  `app.css` loads on this page too: prefix every class with `au-` (bare `.bar` and `.curve` broke the first version).
  Every category still says its mana value spread and target, or that there is none, under "Where they sit on your curve".
- The payload's rows carry `gap` (how far off) and `why` (where the target comes from, in plain words); categories carry
  `also` (numbers that only lived inside a mana value spread, so every finding has a row to open); `brackets` compares
  brackets 1-4; `tests` are the primer's stress tests with the player's own answers (`POST /api/audit/test`, saved with the
  audit, never change the verdict).
- `pcb/audit/page.py` audit -> JSON in plain words · `fixes.py` swap ideas (`Bench`): each one is proved by auditing the
  deck it would make, so the page can't promise what the audit won't show; never off color, never a new broken rule ·
  `session.py` one saved deck and its changes · `store.py` `data/user/audits/<id>.json` (`owner` is "local" until there
  are accounts) · `imports.py` pasted text, CSV exports, Archidekt links (Moxfield links are refused on purpose).
- `audit.run` = read the list + `audit.check(cdb, deck, dials, ...)`; changes go through `check` with the saved cards.
- Every change runs Spellbook again and saves at once; undo keeps 50 steps. Kept findings lapse when the number worsens.
- Swap ideas ask Spellbook once about every card on the list, so a "Nothing else gets worse" idea never completes a
  banned two-card combo; with no answer the page says it wasn't checked.
- Not built, waiting on the user: accounts by email (spec section 7).

## One look for the web app (built 2026-12-18, from the user's design canvas, boards C and D)
- The app is called One Shot in the top bar. One bar for both modes: Build, Audit, My decks (the drawer).
  Build is dark navy with Instrument Sans and Instrument Serif; Audit is light (above). The old gold and Cinzel are gone:
  `--gold` / `--gold2` in `app.css` are now the accent and the heading color. Yellow (`--look`) means "look here" here too.
- Deck page (`renderStep3` in `web/app.js`, board D): name and actions, View (Text / Image grid / Image stacks) and
  Group by (Job / Card type / Mana value), then three columns: the picked card with its swaps (`#pick`, replaces the
  swap dialog; art, votes and the why-chips live there), the deck, and the numbers next to a Wizards precon.
  `looks()` = comparison rows outside their range plus rule warnings; it drives the badge, yellow pile titles, yellow
  rows and the panel's list. The Claude, Tuned and Playtest panels sit under the deck (CSS `order`), on top while busy.
- Hand edits on the deck page (same day, `app.py`): `POST /api/swap/undo {name}` puts the cut card back exactly as it
  was (`state["undo"]`, in memory only: gone once the build is reopened; the taste log gets the reverse swap so the two
  cancel). The top search adds any card by name (`GET /api/cardsearch`, `POST /api/add/options` = can it go in, with the
  reason when not, and the weakest cards it could replace; clicking a deck card cuts that one instead). A yellow "room
  for one more" row lists pool cards for that job (`/api/alternatives {role}`), each replacing the weakest theme card.
  Both send `/api/swap {reslot: true}`: the new card is counted by its own job, and may come from outside the pool.
  Suggested cuts never touch pets, picks or Design mode's concept cards (`_protected`). Still warned, never blocked.

## New frontend (started 2026-12-18, rules in DESIGN.md)
- `frontend/`: Vite + React + TypeScript, Tailwind 4, shadcn/ui (Radix base, Nova preset), beside the Python app,
  which keeps serving `/api` and `/img` (Vite proxies both to port 8000). `web/` is untouched until each screen is
  replaced. Run: `cd frontend && npm install && npm run dev`. How it was set up: `docs/frontend/setup.md`.
- The user's phases: 1 rules and setup (done), 2 the empty shell (done), 3 one static screen at a time with mock
  data, then wiring (the deck builder and the audit overview are built, approved and, since 2026-12-18, wired to
  `/api`), 4 polish. **Stop for approval after each; never style and wire data in the same step.** Still empty
  frames: the other tabs, Card Search & Recs, Game Logs.
- Wiring (2026-12-18): `src/api/` (`client.ts`, `audit.ts`, `deck.ts`) names the payloads and calls; each screen has
  a `view.ts` that turns the payload into the shapes the screen draws (nothing is counted in the frontend) and a
  context (`audit-context.tsx`, `deck-context.tsx`) that holds one audit / one deck: every change is sent to the app,
  which answers with the whole payload again. Until something is audited or built, and when the app can't be reached
  (the hosted preview), the sample from `src/mocks/` shows with a banner and its actions are off. The last audit id
  and deck revision id are kept in localStorage; a reload reopens them (a deck as last saved). Audit: paste a list,
  See fixes (swap ideas in a Sheet), Keep it with a reason, Yes/No card answers, stress tests, Undo, Settings, Share
  (copies the report). Builder: Build a deck (commander search, bracket, creativity), the builder's alternatives per
  card, swap, put back, Save, Export (copies the list). The player's tags stay in localStorage per build
  (`one-shot-tags:<build_id>`): the builder never sees them. Not wired: Design mode, Claude revise, tune, playtest,
  art picker, add-by-name, votes. `app.deck_entry` and `card_summary` now also send `type_line`, `oracle_text`,
  `price` and `pt` (`card_face`), which the new deck page prints; `web/` ignores them.
- `#decks` / `#audit` on the address open a section.
- The user's product rule (2026-12-18): in the builder, tags are the player's own (any names, added and removed by
  hand; the builder only suggests a starting set). The Core Engine and primer tag cards only when an audit runs:
  that is the paid service. Never show primer tags on a builder screen.
- The look (the user's corrections, 2026-12-18): monochrome Slash-style dark surfaces, Inter only, no accent color
  (the old yellow "look here" rule doesn't apply here), muted status tints only, no pills, every click target 40px+.

## Card data stays current (built 2026-12-16, `pcb/cardfeed.py`, spec section 7)
- `data/live/cards.db` (gitignored): the audit's own copy, updated daily in the background while the app runs, from
  Scryfall's `oracle_cards` and `oracle_tags` bulk files (one listing request plus two downloads; never page through
  searches, Scryfall blocks apps that do). A failed or short file changes nothing. `python3 -m pcb.cardfeed` runs it now.
- **Only the audit reads it** (`app.audit_cards()`, `precon.py --audit`). Precon, Design and the playtest keep
  `data/precon.db` (October), which their numbers were tuned on; moving them needs the cold backtest and a recalibration.
- Live cards carry `card["live"]`: their own legality and Game Changer flag count (`primer.legal`, `hard_limits`), and
  the page says when they disagree with the primer's lists. The primer is still only patched on the user's word.
- `data/card_names.json` (reskin names) isn't refreshed daily: a new reskin shows as unread, never miscounted.

## Before going online (built 2026-12-17, from a pasted code review; tests/test_online.py)
- `app.Handler`: a POST body over `MAX_BODY` (2 MB) gets 413, a bad `Content-Length` (negative, not a number,
  chunked) 400, a body that isn't a JSON object 400, each without reading it; `timeout = 60` frees a silent socket.
  Static files go through `app.inside()` (commonpath, so `web_backup/` isn't `web/`).
- `net.cached_image`: https and `cards.scryfall.io` only (no port, no user@), redirects never followed, at most
  `IMG_MAX` (8 MB), must answer `image/*`. `net.write_atomic` (temp file + rename) writes the JSON cache and images; a
  damaged cache file is fetched again. `net._throttle` books slots under a lock.
- `app._audit_pool`: the 20 most recent pools under `AUDIT_POOLS_LOCK` (the lock is never held while a pool is built).
  `Store.delete` takes the deck's lock and then forgets it.
- `pyproject.toml`: no dependencies; `pip install -e ".[design]"` adds the SDK. Without it every test still runs
  (`claude.call` only needs the SDK when no client is passed in), nothing is skipped.
- `data/set_names.json` (committed, `scripts/fetch_sets.py`, one Scryfall request): the craft-lesson lint blocks set
  names without `data/arts.db`.
- Not done, waiting on the user: per-user card answers (`tags.OVERRIDES_PATH` is one file for everyone), a
  `create_app()` factory instead of loading at import, splitting the big files, moving `precon.db` out of git, CI.

## Next ideas (not built)
- Measure fun as well as accuracy: how often we find WotC's low-EDHREC reprints; the user's own ratings (the
  feedback files). No AI scoring, judging or grading (the user's rule, 2026-10-15).
