# Precon Builder

Give it any legendary creature and it builds a 100-card Commander deck that looks like one Wizards of the
Coast would ship: the same skeleton, the same power level (Bracket 2 "Core"), the same kind of mana base
and staple reprints. Along the way it explains every step.

```bash
python3 app.py          # web app → open http://localhost:8000
```

The web app walks you through three steps:
1. **Commander:** search with autocomplete, or add a partner.
2. **Theme & power:** pick a theme, a bracket and a budget.
3. **Your precon:** the deck with reasons for every card, a comparison with real precons, the mana curve, rules and combo checks, slots where WotC would print new cards, click-to-swap, and export.

A terminal version still exists:
```bash
python3 precon.py "Rhys the Exiled" --theme elves --yes --out decks/rhys.txt
```

Only the Python 3.9+ standard library is needed. The data comes from Scryfall, MTGJSON, EDHREC and
Commander Spellbook.

## How it works

```
 Scryfall bulk + Tagger ─┐
 MTGJSON precon lists ───┼─► data/precon.db ─► analyze_precons.py ─► data/precon_model.json ─┐
                         │                    ("study the precons")    (the WotC template)  │
 EDHREC JSON (live, cached) ─────────────────────────────────────────────────────────────────┼─► builder ─► deck
 Commander Spellbook (live) ─────────────────────────────────────────────────────────────────┘
```

| Step | What happens | Where |
|---|---|---|
| 1. Commander | Look up the card, its color identity and the mechanics in its text. Pull the EDHREC page, the Bracket-2 page and the commander's themes. | `builder.analyze_commander` |
| 2. Theme | Pick **one** clear archetype, either from EDHREC themes or from mechanics in the commander's text. A typal theme raises the creature count. | `resolve_theme` |
| 3. Bracket | Default is B2: 0 Game Changers, no mass land denial, no extra turns, no 2-card infinite combos, at most 1 tutor. | `BRACKET_RULES` |
| 4. Skeleton | Slot counts are the medians of 75 modern precons, adjusted for color count, commander cost and theme. | `make_skeleton` |
| 5. Fill | (a) WotC auto-includes: cards in at least 50% of modern precons that could play them. (b) Role slots: ramp, removal, wipes, draw, protection. (c) Theme slots, keeping the curve and creature count on target. (d) Nonbasic lands, then basics split by color pips. | `candidate_pool`, `fill_deck` |
| 6. Check | Ask Commander Spellbook for combos, cut 2-card infinites and refill. Check 100 cards, singleton, color identity and Game Changers. Compare with the precon interquartile range (IQR). | `enforce_combos`, `validate` |
| 7. New-card slots | Flag the weakest theme slots as where WotC would print its ~10 new cards, each with a design brief. | `design_brief` |

### Cold start (any legendary, even ones EDHREC barely knows)
If a commander has no EDHREC page, or fewer than 60 decks, the builder leans on **similar commanders**.
These come from EDHREC's "similar" list plus our own match on color identity, mechanics and creature type.
It also leans on oracle-text synergy against the commander's mechanics.

## "Training": how the software learns from data

The engine has no black-box model. It learns in three layers, each refreshable with one script:

1. **Template learning** (`scripts/analyze_precons.py`)
   - Turns every official precon into numbers: skeleton, curve, land types and staple reprint rates.
   - Breaks them down by era and by color count.
   - Roles come from Scryfall Tagger's hand-curated oracle tags, not regex.
   - Re-run it after each new precon release and the template updates itself.
2. **Candidate evidence**
   - EDHREC inclusion rate, synergy, theme pages and Bracket-2 filtering.
   - Plus how often WotC reprints the card.
   - Plus whether the card's text matches the commander's mechanics.
3. **Weight tuning** (`scripts/backtest.py --cold --tune N`)
   - Rebuilds real precons *without* the commander's own EDHREC data, so the answer can't leak in.
   - Scores how many of WotC's actual reprints we picked.
   - Random-searches the scoring `WEIGHTS` on a train split and reports results on a held-out split.

**Current accuracy.** These numbers come from the leak-free cold backtest on 71 precons from 2023–26. It measures the share of WotC's
reprinted cards our deck also picked, with no data about the commander itself.

| Weights | All 71 precons | Held-out third |
|---|---|---|
| Hand-set | 35.8% | 38.3% |
| Tuned | **43.7%** | **47.3%** |

The skeleton error is ~4.4 cards per category. What the tuning learned:
- WotC's own reprint habits are the strongest signal: staple-rate weight went ×5.
- Cards from past precons get reprinted again.
- What Bracket-2 players run matters.
- Raw text matching is weak evidence.

Reports (in `reports/`):
- `precon_study.md`: what precons look like, by the numbers.
- `wotc_design_research.md`: how WotC designs precons, with sources.
- `backtest*.md`: accuracy against real decks.

## Refreshing data
```bash
python3 scripts/fetch_cards.py        # Scryfall bulk + tagger roles (~20 min for tags first time)
python3 scripts/fetch_precons.py      # MTGJSON precon lists
python3 scripts/analyze_precons.py    # rebuild the template
python3 scripts/backtest.py --cold    # check accuracy
```
EDHREC responses are cached for 14 days in `data/cache/`.

## Known limits / next steps
- **New cards.** WotC designs ~10 new cards per deck. We point at the slots and give a brief; generating actual
  card designs (e.g., with an LLM, constrained by the brief and the color pie) is a natural next layer.
- **Learned role model.** The tagger misses brand-new cards; there's a regex fallback. A classifier trained on
  tagger labels (oracle text → role) would cover new sets on day one.
- **Leakage.** For precon commanders, EDHREC's own page is mostly people playing the stock list. Trust only the
  `--cold` backtest numbers.
- **Cycle generation.** Building a 4–5 deck product with balanced colors and power is not implemented yet.
  The rules are in the research doc.
- **UI.** The current UI is a CLI walkthrough. A web front end could reuse `pcb.builder` unchanged.
