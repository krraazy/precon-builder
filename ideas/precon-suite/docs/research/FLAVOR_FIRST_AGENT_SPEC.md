# Flavor-first agent: spec

Status: written 2026-10-13. **Design mode** (`docs/superpowers/specs/2026-10-13-design-mode-design.md`, built in a
parallel session) is the agent's pipeline and UI. This spec doesn't replace it. It does three things:
1. Maps the research method (`FLAVOR_DESIGN_METHODOLOGY.md`, cited as **M§n**) onto Design mode's steps.
2. Lists the **research-backed requirements** Design mode should meet, each traced to evidence (`PRECON_RESEARCH.md`,
   cited as **R§n**).
3. Defines the module this session builds, `pcb/flavor_eval.py`. Design mode calls it; it doesn't edit Design mode's
   files.

Split agreed with the user: Design mode owns `pcb/claude.py`, `identity.py`, `discover.py`, `curate.py`,
`designmode.py`, `app.py` and `web/`. This work owns `pcb/flavor_eval.py`, `scripts/calibrate_flavor.py`,
`tests/test_flavor_eval.py`, `tests/fixtures/official_concepts.json` and the `docs/research/` files.

---

## 1. Agent responsibilities, by checkpoint

| Method checkpoint (M§3) | Design mode step | Covered? | Addition |
|---|---|---|---|
| CP0 Read the commander | Step 1 brief (thesis, verbs, enablers, payoffs) | Yes | none |
| CP1 Inventory thematic material | Step 1 `tone[]`, `lore[]`, `interpretation`, labelled card-data / model-recall / interpretation | Yes | Add **`setting`** (home set codes / set family) and **`excluded[]`** (entities the concept contradicts): requirement F3 |
| CP2 3-4 distinct concepts | Step 1 directions A, B, C | Yes | A = mechanics, B = flavor, C = hybrid; a distinctness check: F1 |
| CP3 Grade interpretations with real pool depth | Step 1 `checks.pool_support` is the model's own opinion | **Partly** | Code measures pool depth per direction **before** choosing: F1, `flavor_eval.grade_direction` |
| CP4 Creative brief, signature slots, coverage target | Step 1 `chosen` + Step 5 `signature` | Yes | Add `coverage_target` (default 0.6): F6 |
| CP5 Two-axis ranking with an audit trail | Step 3 M/T/R/D, Step 5 `selections` / `alternatives` | Yes | Feed **code-verified resonance evidence** into call 2: F2 |
| CP6 Assemble in the skeleton | Step 4 `fill_deck` + job balancing | Yes | none |
| CP7 Audit | Step 5 validation + confidence report | Partly | Add the flavor audit: coverage, consistency, baggage, distinctness (F4-F7) via `flavor_eval.audit_deck` |
| CP8 Revise | Step 5 one curation pass | Partly | If the audit fails thresholds, one more curation round, or report gaps as custom-card ideas: F8 |

---

## 2. Research-backed requirements for Design mode

Each item gives the requirement, the evidence and the concrete change.

**F1. Grade directions on measured pool depth before choosing.**
- Evidence: TMNT dropped typal because the reprint pool was thin, and ninjutsu because it needed too many cards
  (R§4). Holt passed on power 4/5 thresholds (R§4).
- Change: after call 1, run `flavor_eval.grade_direction()` on each direction's queries.
  - It returns legal, in-budget **pool depth** for each job, a **baggage share** and a **distinctness** estimate (how
    much the direction's pool overlaps the EDHREC top 60).
  - Pass the grades back as evidence. Either add a short "re-choose" turn, or let code override `chosen` when the
    chosen direction's depth for any job is below that job's `min`. Then record the override in `limitations[]`.

**F2. Give the scorer code-verified resonance evidence, not only the model's reading.**
- Evidence: R§5 Q6 and M§4 list five channels: rules mirroring a moment, a type line that fits, the home setting, a
  name that fits, a recaption. Art is a real channel too (TMNT's new art on every reprint), and Scryfall art tags
  give checkable art facts (community-curated).
- Change: for each candidate, `flavor_eval.resonance()` returns `channels[]` with the matching text (home set family,
  name hit, type hit, flavor-text hit or speaker, art-tag hit), plus `baggage[]`. Add these to call 2's candidate line
  ("evidence: set=ZNR, art_tag=ruins"). Keep the model's `evidence[]` labels, but mark which ones code confirmed.

**F3. Add a baggage check.**
- Evidence: R§7. Atarka in Eshki's deck; Phyrexian Mites and Bolas's Dreadhorde in a world without them; Elesh Norn
  quotes in Shadowmoor; other franchises' quotes on shared lands. Design mode has no rule against this today.
- Change: call 1 adds `excluded[]`, a list of `{term, why}` naming entities, settings or tones the concept
  contradicts. `flavor_eval` flags any candidate whose name, type line, flavor text or flavor-text speaker matches
  one.
  - Scoring sees the flag.
  - Curation must either swap a flagged card for an equivalent, or keep it with a stated reason
    (`kept_despite_baggage`).
  - The confidence report lists the flags.

**F4. Check that the commander's verb lands.**
- Evidence: Multiverse Reforged runs no creature under mana value 6 so that polymorph always lands (R§4). The method
  rates consistency across games (M§5).
- Change: `flavor_eval.consistency(deck, key_names)` returns the hypergeometric probability that at least one
  signature or throughline card is in the opening 7 cards plus the first 3 draws (10 cards seen, before mulligans).
  Report it. If it's under 0.6 (a proposal), curation should add density. This is probability over a list, not
  gameplay simulation, so it stays inside Design mode's "no simulation" scope.

**F5. Keep the two axes visible.** Design mode already does: M and T are separate, `total` is shown, and there's no
popularity term. No change.

**F6. Report a coverage target.**
- Evidence: Holt's ~60% on-setting target for decks set in Magic's own worlds (R§1, verified). The Multiverse
  Reforged caveat (R§6) means coverage is reported, not maximized.
- Change: `audit_deck` reports the share of nonland cards whose T is at least 3 or that have at least one code-verified
  channel, against `coverage_target`.

**F7. Distinct from the generic archetype.**
- Evidence: "avoid both extremes" in the commander-first brief; Temur Roar's type-line fill (R§7).
- Change: `audit_deck` reports overlap with the commander's EDHREC top cards (the share of the 99 also in the top 60
  by inclusion), alongside the judge's "surprise" score.

**F8. Custom-card gaps, clearly labelled.**
- Evidence: Wizards fills fantasy gaps with new cards (R§5 Q11). A builder that uses existing cards must say where it
  couldn't (M§2).
- Change: when a job ends below `min` after balancing, or audit thresholds fail after curation, curation outputs
  `custom_gaps[]`: `{job, what's missing, a playtest-card idea}`. The UI marks each one **CUSTOM (not a real card)**.
  None of them take a deck slot.

**F9. Recaption rule.** Notes on off-theme staples may frame the card for the concept, as Secret Lair recaptions do
(R§4), but must be labelled builder framing, never presented as the card's own flavor. Design mode's labels already
cover this; keep `interpretation` for framings.

**F10. Keep a failed mechanic's fantasy.**
- Evidence: Character Select, limit breaks (R§5 Q10).
- Change: if F1 rejects the ideal throughline for lack of cards, curation keeps the concept in the deck name and in 2-3
  signature picks, and says so in `identity`.

---

## 3. `pcb/flavor_eval.py`: interface

Pure code, no network by default and no Claude calls. It works on the shapes Design mode already uses: card dicts from
`CardDB`, pool entries, and the deck entries `fill_deck` makes.

```python
Concept = {                                   # Design mode's brief/direction can be turned into this
    "commander": str,
    "setting": {"sets": [str], "families": [str]},   # e.g. ZNR/ZNC + family ZNR
    "terms": [{"term": str, "kind": "object|character|place|action|tone"}],
    "types": [str],                           # creature types that belong (not a link on their own)
    "excluded": [{"term": str, "why": str}],  # baggage
    "art_tags": [str],                        # Scryfall art tags to check (optional, network)
}

resonance(card, concept, printing=None, art_hits=None) -> {
    "channels": [{"channel": "home_setting|name|type|flavor_text|speaker|art_tag|rules", "match": str}],
    "baggage": [{"term": str, "where": "name|type|flavor_text|speaker", "why": str}],
    "score": float,                           # weighted per M§4 (WEIGHTS below); never mixed with mechanics
}

grade_direction(cdb, info, queries, bracket, max_price, concept=None, edhrec_top=None) -> {
    "jobs": {job: {"depth": int, "sample": [names]}},
    "pool_depth": int, "baggage_share": float, "distinct_share": float, "limitations": [str],
}   # queries use Design mode's filter shape: {oracle?, type?, name?, flavor?: regex, cmc_max?}

consistency(deck, key_names, seen=10) -> float   # P(at least one key card in the first `seen` cards)

audit_deck(deck, concept, key_names, edhrec_top=None, coverage_target=0.6, t_scores=None) -> {
    "coverage": float, "coverage_target": float, "consistency": float,
    "baggage": [{card, term, where}], "distinct_share": float,
    "rubric_inputs": {...},                   # deterministic inputs for the judge
    "pass": bool, "reasons": [str],
}

art_tag_hits(tag, color_identity, cache_days=30) -> set[str]   # optional, Scryfall `art:` search, cached
```

Resonance weights are the initial values from M§4: rules 3, direct 3, type 2, home setting 2, art 1.5, name 1,
baggage -2. Calibrate them with `scripts/calibrate_flavor.py` (§5).

---

## 4. Evaluation model

Two layers, kept apart.

1. **Deterministic metrics** (`audit_deck`): coverage against target, consistency, baggage count, distinctness against
   the EDHREC top 60, job fill against min/max, and the legality and skeleton checks Design mode already runs. These
   are reproducible and cost nothing.
2. **Judge** (Design mode's `scripts/judge.py`, Claude, paid, run only with the user's OK). Add the method's six
   rubric dimensions (M§5) next to its function / synergy / flavor / surprise / coherence:
   - fantasy clarity
   - mechanics embody the fantasy
   - card connection
   - consistency
   - coherence
   - distinctness

   Feed it the deterministic metrics, so its scores are anchored.

Weights stay separate and reported, with no hidden blend. Custom-card dependence and playability are reported, not
scored (M§5).

---

## 5. Calibration (`scripts/calibrate_flavor.py`)

- **Per-card resonance against the hand audit.**
  - `tests/fixtures/official_concepts.json` describes the 11 hand-audited official decks as `Concept`s, written from
    the research reports: setting sets, key terms and known baggage terms.
  - The script scores every audited card with `resonance()` and reports how well that matches the researchers'
    strong / moderate / weak / none labels, measured as Spearman's rank correlation, per deck and pooled.
  - Optionally it grid-searches the channel weights on 8 decks and reports the other 3 as held out.
  - **Free, offline** (art tags only with `--art-tags`, which uses Scryfall).
- **Deck-level ordering.** `audit_deck` on each official deck should rank Wakanda, Turtle Power! and Limit Break above
  Temur Roar and Reign of Dragons (R§6). The script prints the ranking and flags inversions.
- **Caveat.** The researchers' labels weren't calibrated against each other (R§2). Treat any correlation as a sanity
  check, not ground truth.

---

## 6. Audit trail (what every Design build should be able to show)

For every important card:
- what it does mechanically (role, M);
- which part of the concept it expresses (T, plus the code-confirmed channels);
- whether it's a conventional pick, a flavorful alternative or a discovery (pipelines plus the `selections` choice);
- what it beat for its slot (`selections` and `alternatives`);
- any baggage flag and why it stayed.

Design mode's records hold almost all of this. Adding `channels[]` and `baggage[]` from `flavor_eval` completes it.

---

## 7. Limitations

- No lore lookups: Design mode v1 records model-recall claims as such. Lore stays unverified unless it's on the card.
- Art tags are community-curated and need network on first use. Without them, the art channel is empty and the
  limitation is reported.
- Our "new in product" flag and single-commander data differ from Wizards' counts (R§3). This only affects the
  research tools, not the builder.
- Only existing cards go in decks. Custom ideas are text only.
