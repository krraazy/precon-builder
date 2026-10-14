# Revisions, memory, swap impact and comment revisions

Status: design approved in chat 2026-10-13 (sections 1–3). Written spec awaiting review.

## Goal

Let the player tinker with a deck without losing work or wasting tokens, and let the app learn from that tinkering
without drifting away from WotC-quality precons.

1. **Revisions.** Save deck states to a list in a menu; open one with a click (fully swappable); delete what you don't like.
2. **Memory.** Learn *why* the player makes choices, in three layers, so one deck never steers another deck's
   mechanics or flavor.
3. **Swap impact.** When a swap moves a stat (curve, roles, combos) out of the precon range, say so, before and after.
4. **Comment revisions.** A comment revises the current deck in one small Claude call instead of a full rebuild.
5. **Consistency.** Comments steer the answer; they don't change the algorithm. The same deck + comment + memory
   gives the same answer (a cache hit), never a fresh random deck.

## Decisions

| Decision | Choice | Why |
|---|---|---|
| What a comment does | One Claude call revises the current deck: ≤8 validated swaps. Full rebuild is a separate, confirmed "Start over". | ~1/10 the tokens of a Design build; small, cacheable, consistent. |
| How preferences are learned | Ask "why?" after every swap (inline chips, one click to skip). | The player follows the role numbers already; the useful signal is the reason, not card types. |
| Memory scope | Three layers: fixed foundation, per-deck memory (fresh each build), software-wide craft memory. | An equipment deck must not push a tokens deck toward equipment. |
| Craft promotion | Automatic when the same craft reason appears for 2 different commanders. | One deck's habit stays local; a repeated habit becomes a rule. |
| Card affinity | Per commander (was global). | A 👍 on Blackblade in Anowon must not nudge Blackblade into every deck. |
| Swap impact | Pure code, shown per alternative in the swap dialog and kept on the swapped row. | Free, instant, deterministic; Claude can't invent stats. |
| Storage | JSON files under `data/user/` (gitignored). | Matches `taste.jsonl`; no new dependency; a few dozen decks. |
| Saving | Original build and every comment revision save automatically; manual edits save on **Save revision**. | You'll want to compare revisions; hand edits save when you choose. |

## Untouched

`WEIGHTS`, `score_pool`, `candidate_pool`, `fill_deck`, Level 0 output (`tests/test_regression.py`),
`scripts/backtest.py`, Design mode's pipeline order and scoring formula, `pcb/flavor_eval.py`.
With an empty questionnaire and empty craft memory, every Claude prompt is byte-identical to today's, so existing
cache entries stay valid.

## 1. Memory: three layers

### 1a. Foundation (fixed, never learned)

The WotC skeleton (role targets from 75 precons), bracket rules, scoring weights, validation. Memory never edits it.
Craft memory refines judgement *inside* it.

### 1b. Deck memory (fresh for every build)

- **Questionnaire (`deck_brief`)**, all optional, blank every time:
  - `draws`: ability / art / lore (replaces today's `signal` chips; `signal` stays accepted by the API and CLI)
  - `style`: go wide / big threats / grind / combo-ish
  - `interaction`: removal / counters / wipes / politics (multi-select)
  - `want`: free text, mechanics or flavor wanted
  - `avoid`: free text, mechanics or flavor to avoid
  - `pets`: card names to include
  - `never`: card names to exclude
- **Why-answers and comment preferences** made while tinkering this deck.
- Stored with the build (see section 2). Never read by another build.

### 1c. Craft memory (software-wide)

Lessons about building a good precon, never about which mechanics or flavors to pick. Examples:
"prefers flexible removal over counterspells", "cuts 6+ drops that don't win the game",
"values instant-speed interaction", "wants a clear second way to win".

- **Lint (code), for free-text and comment-derived lessons:** a craft lesson may not contain a card name (exact match against the card DB), a creature type,
  or a keyword/mechanic word from a fixed list (`pcb/preferences.py` `MECHANIC_WORDS`: keyword abilities and
  common archetype words such as tokens, equipment, aura, "+1/+1 counters", lifegain, mill, graveyard, sacrifice,
  artifacts, enchantments, spells, tribal). A lesson that fails the lint stays deck-only.
- **Promotion:** every craft-labelled reason is stored with its commander. When the same reason (same chip id, or
  the same normalized text: lowercased, punctuation and stop words stripped) exists for 2 different commanders, it
  becomes an active craft lesson.
- **Use:** active lessons go into every Claude prompt (Design calls 1–3, Precon designer pass, revise call) as a
  "# Craft lessons from this player" block, after the fixed rules.
- **Deletion:** deleting a lesson removes it from future prompts and stops it re-promoting from the same reasons
  (it's stored as `dismissed`).

### 1d. Taste log changes (`pcb/taste.py`)

- Swaps, votes and art picks keep being logged as today.
- Why-answers are stored only in `memory.json` (section 2), not in `taste.jsonl`: one source, and deletable.
- `card_scores(commander)` / `affinity(name, commander)` count only events for that commander. Callers in
  `creative.py` and `designer.shortlist` pass the commander. Art picks stay global (they're about printings).
- `summary()` is no longer sent to Claude. Its replacement is `preferences.prompt_block(build)`, built from the deck
  memory and active craft lessons only, which changes only when memory changes, not on every swap or vote. This
  fixes today's cache leak, where any swap invalidated Design mode's scoring and curation calls.

## 2. Storage

All under `data/user/` (gitignored).

- `builds/<build_id>.json`: the full build state written once, at first save: `info`, `skel`, `pool`, `bracket`,
  `theme`, `creativity`, `max_price`, `mode`, `engine`, `design`/`design_mode`, `deck_brief`, `combos`. No lock, no
  art cache. Loading it re-creates the in-memory state so swaps work.
- `revisions/<rev_id>.json`: `{rev_id, build_id, commander, name, source: original|revised|manual|started_over,
  comment, created, deck: [{name, slot, tag, why, label, replaced, impact, vote, jobs/scores...}], diff: {added,
  cut}, starred}`. Small: deck entries without the card dicts (those reload from the pool / card DB).
- `memory.json`: `{reasons: [...why/comment preferences with commander, build_id, scope, chip, text, created],
  dismissed: [...normalized texts]}`. Active craft lessons are computed from this, not stored.
- Deleting a revision removes its file. Deleting the last revision of a build removes the build file.
  Deleting the original asks first because the other revisions of that build go with it.

Module `pcb/revisions.py`: `save_build`, `load_build`, `save_revision`, `list_revisions`, `load_revision`,
`delete_revision`, `star`. Module `pcb/preferences.py`: `add_reason`, `delete_reason`, `deck_memory(build_id)`,
`craft_lessons()`, `dismiss`, `lint_craft`, `prompt_block`.

## 3. Questionnaire → deck brief

- **Code (free, both modes):** `pets` are forced in if legal (identity, bracket, price, singleton), replacing the
  weakest theme slot; `never` cards are removed from the pool before scoring/filling. Unknown or illegal names are
  reported in the deck's notes, not silently dropped.
- **Claude (soft parts):** the brief is rendered as a "# The player, for this deck" block. In Design mode it
  replaces the single `SIGNAL_TEXT` line in call 1 (an empty brief renders exactly today's `none` text, a `draws`
  only brief renders exactly today's signal text) and is appended to calls 2 and 3. In Precon mode it goes to the
  optional designer pass.
- Precon without Claude uses only pets/nevers. A blank questionnaire leaves Level 0 identical.
- Changing answers is a new build (new prompts, so a cache miss): expected.

## 4. Comment revisions (`pcb/revise.py`)

One structured-output call through `claude.call()` (same backends, same cache, cache dir `data/cache/revise/`).

**Prompt content (all deterministic, sorted, no timestamps):**
- Commander lines and the engine summary (`engine.read_engine`).
- The current deck: per card `name | slot | role | tag | short oracle` (nonland), lands as one count line.
- Stat table vs precon targets (from `builder` report: curve, lands, ramp, draw, removal, wipes, creatures, avg MV,
  Game Changers, tutors, combos).
- `prompt_block`: deck brief, this deck's reasons and earlier comments, active craft lessons.
- Shortlist: ≤60 unplayed pool cards, ranked by the pool's own score (`total` in Design mode, `score` + engine/spice
  in Precon), top per theme job / role so every job has options.
- The comment.

**Schema output:** `reply` (one paragraph answering the comment), `changes` ≤8 `{cut, add, why}`,
`learned` `[{text, scope: craft|deck}]`.

**Validation (code):** reuse `designer.why_not` / `curate.apply_changes` rules: real card, Commander-legal, color
identity, bracket (Game Changers, tutors, MLD, extra turns), price cap, singleton, role floor (a cut role card must be
replaced by one with the same role), lands stay with the mana base (as in the designer and curation), pet cards and WotC staples stay, no 2-card
infinites at brackets 1–3.
Cards outside the shortlist are allowed and checked the same way. More than 8 changes: the first 8 are used.
Rejected changes are listed with the reason.

**Impact:** each applied change gets `impact.notes()` (section 5); notes are written by code, not by Claude.

**Learned preferences:** `deck` scope items go to deck memory (shown in the drawer); `craft` items run through
`lint_craft` and become craft reasons (deck-only if the lint fails). Comment-derived reasons are *not* put back into
the revise prompt: the comments themselves are, as the revision's lineage (`comments`: the comments that led to this
revision, oldest first). That keeps "same comment on the same revision" a cache hit: the first run's learned items
don't change the second run's prompt.

**Result:** saved automatically as a `revised` revision. The same comment on the same revision with the same memory
hits the cache and is labelled "(same as before)".

**Cost:** ~10–15k input + ~3k output tokens; 1–2 minutes. Runs as a background job with `/api/progress` like Design
mode.

**Start over:** full rebuild (Design: 3 calls; Precon: build + optional designer) with the questionnaire, the
comment appended to `want`. Behind a confirm dialog that states it's a full build. Saved as `started_over` under a
new build.

## 5. Swap impact (`pcb/impact.py`, pure code)

- `stats(cdb, model, info, skel, deck)` → the numbers the report already computes (reuse, don't duplicate).
- `notes(before, after, skel)` → a list of short strings, only when a stat leaves the precon range or moves to its
  edge, and for combos/Game Changers/tutors crossing the bracket's rule. Examples:
  "Removal 8 → 7 (precons 8–10)", "2-drops 10 → 9; the curve now leans to 4+",
  "Completes a 2-card combo; bracket 2 doesn't allow it."
- `/api/alternatives` adds `impact` (list) per alternative; `/api/swap` stores it on the new row.
- No notes for neutral swaps.

## 6. API

| Endpoint | Does |
|---|---|
| `POST /api/revisions/save` `{build_id, name?}` | save current deck as `manual` (saves build file first time) |
| `GET /api/revisions` | list, grouped by commander |
| `POST /api/revisions/open` `{rev_id}` | load build + revision into `BUILDS`, return the build payload |
| `POST /api/revisions/delete` `{rev_id, confirm?}` | delete; original needs `confirm` |
| `POST /api/revisions/star` `{rev_id}` | toggle ⭐ |
| `POST /api/why` `{build_id, cut, add, chip?, text?}` | record a reason; `chip: "testing"` records nothing |
| `GET /api/memory?build_id=` | deck memory + active craft lessons |
| `POST /api/memory/delete` `{id}` | delete a reason or dismiss a craft lesson |
| `POST /api/revise` `{build_id, comment}` | start a revise job → `{build_id, pending}`; poll `/api/progress` |
| `POST /api/build` | gains `deck_brief`; auto-saves the `original` revision |

Precon builds and Design builds both auto-save their original. The payload gains `revision` (current rev id, name,
source) and per-row `impact`.

## 7. UI

**Header:** ☰ "My decks" opens a right-side drawer with two tabs.

- *Revisions:* grouped by commander, newest first. Row: commander thumbnail, deck name, source label
  (Original / Revised: "<comment excerpt>" / Manual edit / Started over), "+n / −n vs original", date, ⭐, 🗑.
  Click opens it on Step 3. Current revision highlighted. Delete confirms once.
- *What I've learned:* craft lessons (with "from <commanders>" and 🗑), then this deck's brief (read-only, "Edit &
  start over" link) and its reasons (🗑 each).

**Step 2:** a collapsible "Tell me what you like (optional)" block in both modes with the questionnaire fields
(chips for draws/style/interaction, two text fields, card-name fields with suggestions from `GET /api/cards`
for pets/nevers; unknown names are reported in the deck's notes), and a line
"Craft memory in use: n lessons".

**Step 3:**
- Header: **Save revision** ("Saved ✓" until the next change), **Start over…** (replaces ↻ Rebuild; confirm
  dialog), current revision name by the title.
- Comment box under the concept panel: "What would you change?" + **Revise**. Shows progress, then the reply,
  applied swaps with reasons and impact notes, rejected swaps folded, "Saved as revision …".
- Swap dialog: impact lines under each alternative (amber for a stat leaving the range or a bracket rule, grey for
  "at the edge" and allowed combos). An alternative that moves nothing important shows no line.
- Why chips: inline under the row just swapped. 4–5 chips chosen by code from the change (role shift → e.g.
  "Prefer removal over counters"; MV drop → "Cheaper"; MV rise → "Want a bigger threat"; always "Stronger",
  "Better flavor", "Fits the theme better", "Just testing") + "Something else…" + ✕. Each chip carries its scope
  and a fixed lesson text written in role vocabulary, so chips skip the lint:
  role shift → "Prefers <new role> over <old role>" (e.g. "Prefers removal over counterspells");
  cheaper → "Prefers the cheaper card when the job is the same"; bigger threat → "Wants fewer, bigger threats";
  stronger → "Takes raw power over a weaker on-theme card" (all craft); better flavor / fits the theme (deck).
  "Just testing" and ✕ save nothing. "Something else…" text is deck scope.
- Swapped rows keep their impact note in amber.

## 8. Testing

Unit (no Claude, no network):
- `revisions`: save/list/open/delete, build-file cleanup, original-delete needs confirm, open restores a swappable
  state.
- `preferences`: deck scoping (one build's reasons never appear in another build's `prompt_block`), promotion at 2
  commanders, not at 1, lint rejects card names/types/mechanic words, dismiss stops re-promotion.
- `taste`: affinity is per commander.
- `impact`: each stat crossing a range edge; neutral swap → no notes; combo crossing.
- `revise`: fake result → validation (illegal, off-identity, GC, role floor, >8), learned routing, cache hit on
  identical input, prompt byte-stable.
- Guard: empty questionnaire + empty craft memory → Design call 1–3 and designer prompts byte-identical to today's.
- `tests/test_regression.py` unchanged and passing.
- App endpoints in `tests/test_app_design.py` style.

Manual: browser check of the drawer, questionnaire, why chips, impact lines, Save/Open/Delete. A live revise call
uses the Claude plan: ask first.

Gate: `.venv/bin/python -m unittest discover -s tests -t .`
