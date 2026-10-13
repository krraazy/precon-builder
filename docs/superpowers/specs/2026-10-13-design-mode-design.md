# Design mode: commander-first, flavor-aware decks

Status: design approved in parts 1–2 (shape, identity, discovery). Parts 3–5 (scoring, assembly/curation,
UI, testing) are written here for the first time and need review.
Source: the "Commander-First, Flavor-Aware Deckbuilding" spec v1.0 pasted 2026-10-13 (cut off in section 15).

## Goal

From one commander, build a complete, legal 100-card deck that works, expresses the commander's identity, and
contains choices the player wouldn't have found alone. EDHREC finds candidates; it never scores them. Every
important card choice has a recorded reason, and every flavor claim says whether it is verified, recalled or
interpreted.

## Decisions

| Decision | Choice | Why |
|---|---|---|
| Product shape | Two modes. **Precon** (today's Level 0–3 path) is unchanged; **Design** is new. | Keeps the WotC-precon backtest valid while Design follows the new spec. |
| Claude budget | ~$1 and 3–4 min per Design build, three staged calls, cached by prompt hash. | Enough to score ~200 candidates and compare per job. A free-roaming agent was ruled out: unpredictable cost, untestable. |
| Discovery | Claude writes card-pool queries in call 1; code runs them on the local DB. | Agent-like discovery (spec pipelines D–F) at a fixed cost. |
| Lands | Rule-based, from the precon builder. | Proven mana; the spec doesn't ask for flavor lands. |
| Lore | No web lookups in v1. Claims are labelled `card-data`, `model-recall` or `interpretation`. | Honest about what's verified. Add a lore fetch later only if recall proves thin. |
| Success | Fixed panel of 8 commanders, blind Claude judge vs Precon Level 2, plus the user's ratings. | Section 15 of the source spec was cut off; this replaces it. |

## Untouched

`WEIGHTS`, `score_pool`, `candidate_pool` scoring, `fill_deck`, `creative.py`, the Level 0–3 path,
`tests/test_regression.py`, `scripts/backtest.py`. Design mode only *calls* these.

## Architecture

```
commander ─► 1 Identity    Claude: brief, 3 directions (chooses C), theme jobs, pool queries
             2 Discovery   code: 6 pipelines → ≤220 candidate records with provenance
             3 Scoring     Claude: M/T/R/D 0–5 + jobs + evidence per candidate; code computes total
             4 Assembly    code: skeleton (lands, roles, curve) filled by design score, then job balancing
             5 Curation    Claude: per-job comparisons, swaps, signature picks, alternatives, notes
                           code: functional validation → deck + brief + records + confidence report
```

| File | Job (source-spec module) |
|---|---|
| `pcb/claude.py` (new) | Client, structured-output call, server-side fallback parsing, disk cache, cost. Moved out of `designer.py` so four callers share it; `designer.py` keeps its behaviour and tests. |
| `pcb/identity.py` (new) | Step 1 (Identity Interpreter). |
| `pcb/discover.py` (new) | Step 2 (Candidate Researcher). Pure code. |
| `pcb/curate.py` (new) | Steps 3–5 (Mechanics/Flavor Evaluator, Card Curator, Explanation Generator) and the Design-mode validator. |
| `pcb/designmode.py` (new) | Runs steps 1–5 in order, reports progress, keeps the draft when curation fails. |
| `pcb/builder.py` | Reused: `analyze_commander` (Resolver), `card_allowed`, `make_skeleton`, `candidate_pool`, `fill_deck`, `find_combos`, `validate`. No changes. |
| `pcb/designer.py` | Reused: `why_not` per-card checks. Imports the shared call code from `pcb/claude.py`. |
| `pcb/taste.py` | Reused (Feedback Evaluator): swaps/votes in Design builds are logged with `mode: "design"`; `summary()` goes into calls 2 and 3. |
| `app.py`, `web/` | Mode switch, background job + progress, Design panels. |
| `precon.py` | `--design` flag (prints the deck and the brief). |
| `scripts/judge.py` (new) | Blind panel judge. |

All Claude calls: `claude-opus-5-5`, adaptive thinking, effort high, JSON-schema output, `fallbacks: "default"`,
the existing error → `DesignerError` mapping. Each stage's output is plain JSON stored on the build state; no stage
reads another stage's free text except through those fields.

## Step 1: Identity (`pcb/identity.py`, Claude call 1)

**Input:** commander (and partner) Oracle text, mana cost, type line, set, flavor text; `engine.read_engine()`
trigger/scaling/payoff; EDHREC theme names with deck counts; the commander's art crop as an image (from the existing
image cache; if it can't be fetched, the call runs without it and the limitation is recorded); bracket and price cap;
optional **draw signal**: `ability | art | lore | theme:<text> | none` (default none). The signal shifts emphasis as in
source-spec section 11 and is never asked for.

**Output schema:**
- `brief`: `mechanical_thesis`, `verbs[]`, `enablers[]`, `payoffs[]`, `resource_loop`, `secondary_themes[]`,
  `tone[]`, `lore[]`, `interpretation`, `risks[]`. `tone`, `lore` and `interpretation` items are
  `{claim, label}` with label ∈ `card-data | model-recall | interpretation`.
- `directions`: `A`, `B`, `C`, each `{summary, packages[], checks}` where `checks` answers the six questions of
  source-spec section 5 (`uses_abilities, pool_support, distinctive, gameplay_expression, restrictions, consistency`),
  each `{ok: bool, note}`. `chosen` ∈ `C | C-light` with `why`.
- `jobs`: 4–8 theme jobs `{id, name, description, min, max}` (e.g. `food_makers`, 8–11). Jobs sit on top of the
  skeleton's role slots (ramp, draw, removal, wipe, protection, tutor), which stay with code.
- `queries`: ≤12 `{job, pipeline: interaction|alternative|flavor, why, filter}`; `filter` =
  `{oracle?, type?, name?, flavor?: regex, cmc_max?: int}`, at least one regex.

## Step 2: Discovery (`pcb/discover.py`, code)

Base: `builder.candidate_pool()` (already has EDHREC inclusion, lift, roles, staple rate for every EDHREC card).
Extra cards found by queries get the same entry shape with zeroed EDHREC fields.

| Pipeline | Source | Quota |
|---|---|---|
| A Proven | top by `incl_best` | 50 |
| B Association | top by trust-shrunk `lift`, minus A | 40 |
| C Themes | EDHREC theme subpages for themes named in direction C that match `info["themes"]` (≤2 pages, cached) | 30 |
| D Interaction | `interaction` queries on the local card DB | ≤15 per query |
| E Alternatives | role cards whose text also matches any theme query (role compressors) first, then best in-color role cards by `edhrec_rank` | 12 ramp, 12 draw, 12 removal, 6 protection, 6 wipe |
| F Flavor | `flavor` queries over name, type line and flavor text (`arts.db` when present); cards from the commander's set family | 30 |

- Every card passes `card_allowed` (color identity, bracket, price, Reserved List) and is not a land.
- Records merge by card and keep `pipelines[]` (each with the matching query). Cap 220, filled round-robin by rank
  across pipelines (A1, B1, C1, D1, E1, F1, A2, …) so every pipeline gets a fair share and none can take the pool.
- Within a query's matches, `edhrec_rank` only decides which make the quota; it is not passed on as a score.
- **Failures** are skipped and logged to `limitations[]`: regex that fails to compile or is over 200 chars, missing
  `arts.db` (F drops flavor text), an EDHREC page that fails to load.

## Step 3: Scoring (`pcb/curate.py`, Claude call 2)

**Input:** the brief, chosen direction, jobs; every candidate as `name | cost | type | oracle | roles | found by |
EDHREC incl % / lift or "no data"`; taste summary. The prompt states that EDHREC numbers are evidence of how
established a card is, never a reason by themselves, and that a shared creature type alone is not a thematic link.

**Output:** per candidate `{name, M, T, R, D (0–5 ints), jobs[], evidence[], reason}`; `evidence` ⊆
`rules | gameplay | name | flavor_text | art | lore | set` (art only for the commander's own art, the only art the model
sees). Rubrics: source-spec section 7, verbatim in the system prompt.

**Code:** `total = 8 × (0.40M + 0.35T + 0.15R + 0.10D)` (0–40). There is **no popularity term**; a unit test proves
that changing a candidate's inclusion or lift does not change its total. Candidates Claude omits get no score and
are not playable in Design mode (except staples, below). Unknown names in the answer are dropped and logged.

## Step 4: Assembly (`pcb/curate.py`, code)

1. Design pool = scored candidates with `score = total / 10` (0–4, the scale `fill_deck`'s curve and creature
   penalties expect) + the precon pool's lands and its staples (`staple_rate ≥ 0.5`, e.g. Sol Ring, Command Tower),
   which keep their precon scores.
2. `fill_deck(cdb, model, info, skel, design_pool, bracket)` → lands, role slots and theme slots, curve- and
   creature-aware. Then `enforce_combos` as in Precon mode.
3. **Job balancing:** while a job is below its `min`, swap in its best unplayed candidate for the lowest-total theme
   card that holds no job under its own `min`. Stop when nothing can move. Jobs over `max` are reported, not forced.

The result is the **draft**. Cards keep `jobs`, `M/T/R/D`, `total`, `pipelines`.

## Step 5: Curation (`pcb/curate.py`, Claude call 3) and validation

**Input:** brief, chosen direction, jobs with current counts; the draft (role | jobs | card | M/T/R/D); per job the
top 6 unplayed candidates with scores; skeleton role counts; bracket rules and price cap; taste summary.

**Output:**
- `changes` (≤15): `{cut, add, job, why}`. Any nonland, non-staple card may be cut.
- `selections`: per job and for each contested role `{job, function, strongest, most_thematic, balanced, chosen,
  why, tradeoff}` (source-spec section 8).
- `signature` (8–12): `{name, role, concept_link, over}`. `concept_link` may be "mechanical only" for staples; no
  invented flavor (section 12D).
- `alternatives` (3–6): `{name, kind: stronger|more_flavorful|balanced, instead_of, tradeoff}`.
- `identity` (deck name, design identity, core loop: section 12A–B) and `creative_check` (section 13 pass 2 answers).
- `notes`: `{name, label, why}` for every nonland card.

**Validation (code) on every change**, reusing `designer.why_not` (real card, legal, color identity, Game Changers,
tutor limit, price, singleton) plus:
- the add is not a land or a board wipe;
- **role floor:** if the cut's primary role is a skeleton role, the add must carry that role (a theme card that also
  ramps may replace a ramp card; a vanilla theme card may not);
- the cut is in the draft.
Rejected changes are kept with a reason. After changes: `find_combos` reverts any add that completes a banned 2-card
infinite; `builder.validate` runs; the deck must total exactly 100 with the commander.

**Confidence report** (section 12F): legality, count, combo check result, role counts vs skeleton, job counts vs
targets, rejected changes, `limitations[]`, how many lore/tone claims are `model-recall`, EDHREC cache dates, cost
and time per stage, and the sentence "Theorycrafted; not playtested or simulated."

**Failure handling:** call 1 fails → the build fails with the `DesignerError` message (nothing to show). Call 2 fails
→ fail (no scores, no deck). Call 3 fails → return the draft with code reasons and say curation didn't run.
Per-stage cache means a retry after a call 3 failure re-pays only call 3.

## UI and API

- Step 2 of the builder gets a mode switch: **Precon** (today's levels) | **Design from the commander**. Design
  shows an optional "What draws you to it?" row (Ability / Art / Lore / a theme / nothing). Design needs the
  designer to be available; otherwise the option is disabled with the existing reason.
- `POST /api/build` with `mode: "design"` starts a background thread and returns `build_id` at once.
  `GET /api/progress?build_id=` returns `{stage: identity|discovery|scoring|assembly|curation|done|error, message}`.
  The UI polls every 2 s and shows the real stage. The finished payload has the same deck shape as Precon, so
  swaps, votes, art picks and export keep working.
- Design panels: Identity brief (with label chips), Directions considered (chosen marked), Core loop, Signature
  choices, Selections by job (collapsed), Alternatives, Validation & confidence. Each card row shows M/T/R/D,
  jobs and "found by" pipelines.
- Swap alternatives in Design builds: unplayed candidates sharing the card's job, ordered by total.

## Testing

**Gate:** `.venv/bin/python -m unittest discover -s tests -t .` (54 tests green at baseline). New tests use fake
Claude results; no key, no cost.
- `test_identity.py`: prompt contains Oracle text and the draw signal; schema answer parses; missing art recorded as a limitation.
- `test_discover.py`: quotas and provenance; bad and over-long regexes skipped and logged; off-color, banned, over-price cards excluded; works without `arts.db`.
- `test_curate.py`: total formula; inclusion/lift don't change totals; assembly gives exactly 100 cards, singleton,
  role counts = skeleton; job balancing fills a short job; curation rejects off-color, land, wipe, role-floor
  violation, unknown card; combo add reverted; call-3 failure returns the draft.
- `test_claude.py`: the moved call/cache/fallback code (the existing designer tests keep passing unchanged).
- `test_regression.py` untouched and green.

**Live smoke (costs money, run only with the user's OK):** one Design build for Ygra, Eater of All; report cost, time,
count, validation result.

**Judge (`scripts/judge.py`, run only with the user's OK, `--max-usd` cap, default $15):** panel of 8 commanders:
Ygra, Eater of All; Anowon, the Ruin Thief; Krenko, Mob Boss (narrow engine); Kenrith, the Returned King (many
strategies); Gyome, Master Chef (strong character); Tifa Lockhart (licensed universe); Hashaton, Scarab's Fist
(unusual engine); The Wise Mothman (strong art/vibe). For each: build Design and Precon Level 2 (with the designer),
strip explanations, shuffle, and ask a separate Claude call to score both lists 1–5 on function, synergy, flavor,
surprise, coherence. Results go to `data/judge/` (gitignored) with a summary table.
**Success bar:** Design wins or ties on flavor, surprise and coherence for at least 6 of 8 commanders, and its mean
function score is no more than 0.5 below Precon's. Known bias: the judge is the same model family as the designer;
the user's ratings are the tiebreaker.

## Out of scope (v1)

Web lore lookups; looking at candidates' art; flavor-scored lands; gameplay simulation; collection/owned-card input;
changing Precon mode in any way.

## Cost check

Estimated per Design build: call 1 ~6k in / 4k out, call 2 ~25k in / 12k out, call 3 ~20k in / 15k out, plus
thinking: about $0.80–1.20 at current Opus 5.5 prices. Each stage reports its real cost; the judge enforces its cap.
