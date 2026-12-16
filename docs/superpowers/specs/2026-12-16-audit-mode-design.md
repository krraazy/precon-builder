# Audit mode — design (2026-12-16)

A third mode beside Precon and Design: paste any Commander decklist, get an audit against Krazy's primer
(Core_Engine v3.0 + archetype modules), walk through fixes with click-to-swap, and re-audit live. Precon and
Design builds can be audited too.

Sections 0-4 are Krazy's design. Section 5 was added while planning, from checking it against the repo and the primer.

## 0. Why it's built this way

Two AI runs of the same primer on the same Teysa list (2026-12-16) gave different verdicts. Every disagreement
was a counting or reading error, never a wrong rule:
- a reskinned name went unread (Barrow-Downs is Bojuka Bog), so graveyard hate came out 0 instead of 1;
- explicit double-count rules were missed (Teferi's Protection is mass disruption and protection; Silence effects
  are protection);
- a role word with two meanings was misread (commander "Payoff" vs plan "payoff");
- counts were given as ranges ("~11–12") with no card lists, so nothing could be checked;
- the sign-off table had a gap (a LOW above its floor), and each run filled it differently.

So: **code counts, the AI explains.** This follows the repo's rule from 2026-10-15 (no AI judging or grading).
Every number is a function with a test, and every count lists its cards. The AI only turns findings into plain
words and proposes swaps, and code validates each swap like `designer.apply_design` does today.

## 1. Decisions (Krazy, 2026-12-16)

| Question | Decision |
| :--- | :--- |
| Where it lives | New Audit mode in this app |
| Online use | Local first. Hosting, accounts and API billing are a later phase; CLAUDE.md's "personal use on this Mac" stays true until then |
| LOW below target but above its floor | **Blocks sign-off.** Any LOW leak blocks unless a dial, module or the Role Overlap Rule names it as intentional (Core A5 step 1). Patch Core_Engine A5 to match |
| Who settles a card's tags | Krazy confirms. Code tags from card text; uncertain cards are flagged; a confirmed tag is saved and reused for every deck |

## 2. Pieces

### 2.1 The primer as data (`data/primer/`, committed)
- `core.json`: Dial A ladders and caps, role bases, Role Overlap floors; Dial B profile table (A2); Dial C
  bracket table (A3: Game Changer caps, combo rule, power dial, shifts); the floors table (new, see 2.5); the A5
  verdict rules. Each number carries its source tag ([T2], [K1], (h), WD) exactly as in Core_Engine.md.
- `modules/<archetype>.json`: deltas only, same shape as `Archetype_Module_Template.md`. First one: Aristocrats,
  with the commander's **dependence** filled in (the example only gave the job, which caused the Payoff misread).
- `version` field; an audit records the primer version it ran against.
- Core_Engine.md stays the human document. A test checks that every number in `core.json` appears in it, so the
  two can't drift.
- Replaces the "inferred, not measured" `b3`/`b4` ranges in `profiles.json` for Audit mode only. Precon mode keeps
  its WotC p25–p75 ranges.

### 2.2 Name resolution (`pcb/audit/names.py`)
Before any counting: decklist line → oracle card.
- Exact name, front face, and **printed/flavor names** (Secret Lair and Universes Beyond reskins: Barrow-Downs →
  Bojuka Bog, Croft Manor → Command Tower). Needs a printed-name table: add it to `scripts/fetch_cards.py` from
  Scryfall's bulk data (`printed_name`, `flavor_name`), stored in a new `card_names` table.
- Anything unresolved is **UNVERIFIED**: shown first, counted nowhere, blocks sign-off until fixed.

### 2.3 Tagging (`pcb/audit/tags.py`)
Part B rules as code, building on `roles.py` (Tagger tags first, oracle text second), plus the primer's own tags:
- Ramp tiers by effective MV (early 1–2, scaling 3+), activations included (Wayfarer's Bauble = 2); explosive ramp
  by the strict WD (one-shot burst, or output that grows with the board).
- Card advantage buckets (engine / board-independent / rebuild); tutors, cantrips and looting never count (B4).
- Targeted vs mass disruption (B5), Silence effects as protection, recursion sharing protection slots only when it's
  insurance (Krazy's term).
- Plan buckets per module (bodies / outlets / payoffs for Aristocrats), finishers, ways to close, team-wide.
- Double-dips from A4 as an explicit table (Teferi's Protection, counterspells, MDFCs, land + removal).
- Each tag carries **why** (the rule and the text it matched) and a **confidence**: rule-matched, Tagger-only, or
  uncertain.
- `data/user/card_tags.json` (gitignored): Krazy's confirmed overrides, keyed by oracle id, applied last.
  Uncertain cards go to a review queue in the UI ("Is Saw in Half removal in this deck?").

### 2.4 Measure and sign off (`pcb/audit/measure.py`, `signoff.py`)
- Run order from Core_Engine: dials → target sheet → tag → measure → sign off.
- Dials come from the commander and the list: cost and color, profile by win plan (default P1), bracket from the
  player, archetype module by detection or choice. Role (Accelerator / Payoff / Core Engine) is asked once with the
  primer's test: "Does the 99 still win if the commander dies 2–3 times?"
- **Every metric in the cheat sheet gets a status**, from a fixed checklist. None are skipped.
- Each metric: value, target, status (ON / LOW / HIGH / VIOLATION), the cards behind it, and the odds from B9
  where the primer gives them.
- Hard limits reuse the repo: `rules.check` legality, Game Changers from `cards.game_changer`, combos through
  `builder.find_combos` (Commander Spellbook) with `banned_combo` using the primer's Clash rule (no two-card combos).
- A5 verdicts:
  - **NOT SIGNED OFF**: any VIOLATION, any up-shift (a power number over its bracket dial, e.g. explosive ramp
    5 > 3–4), any unresolved card, or any LOW leak (decision in section 1).
  - **SIGNED OFF WITH WATCH ITEMS**: only intentional deviations with their failure modes, and HIGH leaks.
  - **SIGNED OFF**: no leaks, no violations.

### 2.5 Floors table (new in the primer)
One list of every floor and minimum, so no run guesses: effective lands 36.5 (P1), early ramp 8, CA 12, targeted
minimums (artifact/enchantment ≥4, graveyard hate 1–2), finishers 2, protection never below 2, module bucket
floors. With LOW leaks now blocking, floors still matter: they're where Core_Engine says no dial may go.

### 2.6 Fix flow
- Findings are ordered: blockers first (violations, unresolved cards, up-shifts, LOWs), then watch items.
- Each finding suggests swaps from code: same-job candidates from the card DB and EDHREC pool, flavor-first via
  `flavorfit.py`, never cutting pets or picks. One tap swaps it, and the audit re-runs instantly (code only, no
  AI call).
- Optional AI layer (one cached call, subscription backend): a plain-words summary, and "fun" alternatives that code
  then validates against the same metric before showing them.

### 2.7 What the user sees ("easy to read")
1. **Verdict card**: one line (e.g. "Not signed off: explosive ramp is over Bracket 3's limit"), plus the top
   three fixes.
2. **Dashboard**: one gauge per category (lands, ramp, card advantage, removal, mass, protection, closing, curve,
   plan buckets). Green ON, amber HIGH, red LOW or VIOLATION, each with its target.
3. **Drill-down**: tap a gauge to see its cards and why each counts, then edit a tag or swap a card.
4. **Export**: the plain-text audit (same layout as the project's audit documents) and the decklist.

Plain words in the UI; primer terms get a one-line tooltip (B11's two-meanings table is the source).

### 2.8 Learning loops (phase 3; Krazy approves every change)
1. **Tags**: confirmed overrides are reused; a pattern across confirmations (a card type tagged wrong three times)
   proposes a tagging-rule fix.
2. **Logs**: import edhplay logs (parser from the 2026-12-16 review: seat mapping, undo handling, life and
   damage by source, commander turn, land drops, mana value cast). Per-deck history beside the audit, and a
   rules-check pass (Silence effects, missed enters/dies triggers, mill replacement effects).
3. **Primer patches**: when a finding repeats across logged games, the app drafts a patch to `core.json` or a module
   with the evidence. It's applied only when Krazy accepts, and the primer version bumps.

## 3. Phases

1. **Audit engine, code only**: primer data, names, tags, measure, sign-off, CLI (`precon.py --audit FILE`).
   Golden tests: the four lists from the 2026-12-16 four-player game must reproduce the corrected audits in
   `claude/four-player-test-game-1-review.md` (Anowon violation; Teysa up-shift; Brudiclad floors + up-shift;
   Tidus minimums).
2. **Audit mode in the web app**: paste box, verdict card, dashboard, drill-down, tag review queue, swap +
   live re-audit, save as a revision, review file.
3. **Learning loops**: log import, tag-pattern proposals, primer patch proposals.
4. **Online (later)**: hosting, accounts, API billing instead of the subscription CLI, a production server in
   place of the stdlib one.

## 4. Open items
- Patch Core_Engine.md A5 to the "any LOW leak blocks" rule and add the floors table (project doc), then mirror it
  in `core.json`.
- Archetype detection: start with the player choosing; detect later from plan buckets.
- Which modules come after Aristocrats: Krazy's decks suggest Typal/Rogue mill (Anowon), Artifact tokens
  (Brudiclad), +1/+1 counters (Tidus).

## 5. Planning notes (Claude, 2026-12-16)

### 5.1 Corrections to the design, from the repo
- **Reskin names aren't in the file `fetch_cards.py` downloads.** Its `oracle-cards` bulk has one printing per card.
  The `unique-artwork` bulk that `fetch_arts.py` already downloads has them: `arts.db` resolves both Barrow-Downs and
  Croft Manor, and none of its 548 flavor names collides with a real card name. The table becomes a small committed
  `data/card_names.json` (arts.db is gitignored; a table in the 33 MB precon.db would re-commit that binary).
- **`cards.game_changer` is stale.** precon.db dates from 2026-10-13: 53 Game Changers against 59 now, and Griselbrand
  and Sylvan Primordial still banned. It also can't tell Permanent Fast Mana apart, which B3 and B4 need. So `core.json`
  carries the 59 names by category (WotC, 2026-12-14) and the two legality changes; Audit mode reads those.
  precon.db isn't refreshed here: that would move Precon mode's pools and scores.
- **`rules.check` and `banned_combo` can't be reused whole.** `rules.check` mixes legality with WotC's role ranges and
  the bodies floor, and `banned_combo` still lets slow two-card combos into bracket 3. Audit mode has its own legality
  check and combo rule over `builder.find_combos`; Precon mode's rules don't change.
- **`CardDB.find` guesses** through Scryfall's fuzzy search. The audit resolver only accepts exact names and lists
  near matches as suggestions.

### 5.2 Gaps in the primer, with the default the plan uses
| Gap | Default until Krazy says otherwise |
| :--- | :--- |
| Which numbers are "power" for the up-shift check? A3 labels only explosive ramp | Explosive ramp and tutors. Every other HIGH is a watch item |
| A5 calls only HIGH leaks "in smoothness categories" watch items; section 2.4 says HIGH leaks | Section 2.4 |
| "≈N" has no width | N ± 1 |
| Color sources: must every card meet Karsten's table? Few real decks do | The commander's cost sets the status; other shortfalls are listed, not scored |
| Aristocrats' dependence: 2.1 says it's filled in, not with what | Accelerator as the module default (its mulligan note wants hands that work without the commander); the per-deck answer wins |
| The Turn 7 goldfish and the five stress tests need play or judgment | Listed as NOT MEASURED, never silently skipped, never blocking |
| A count that rests on uncertain tags | Counted at the best guess; the metric names the cards its status depends on, and the verdict says "provisional" |

### 5.3 Missing input
`claude/four-player-test-game-1-review.md` and its four decklists aren't on this Mac. The golden tests need both.
