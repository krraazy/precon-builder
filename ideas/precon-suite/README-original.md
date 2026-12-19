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

To check a finished decklist against the deckbuilding primer (`docs/primer/`), paste it into a file and run:
```bash
python3 precon.py --audit mydeck.txt --bracket 3
```

In the web app, press **Audit a deck**: paste a list, choose a file, or give an Archidekt link. You get the verdict, your
mana curve against the ideal, every category with its mana value target, and swaps that show what each one changes. Decks
you audit are saved on this Mac in `data/user/audits/`. The audit downloads Scryfall's new card data by itself once a day.

The builder needs only the Python 3.9+ standard library. The optional Claude designer needs the `anthropic` SDK
and an API key (see [Creativity and the Claude designer](#creativity-and-the-claude-designer)). The data comes from Scryfall, MTGJSON, EDHREC and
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

## Rule checks

Every build, in both modes, ends with plain code checks: 100 cards, singleton, color identity, no Game Changers and
at most 1 tutor at bracket 2, no 2-card infinite combo, and lands, ramp, card draw, removal and board wipes inside the
middle half (25th-75th percentile) of WotC's modern precons. Anything outside is fixed before you see the deck: too
many of a role cuts the plain role cards first (a generic rock before a theme card that also ramps), too few swaps the
best card of that role in for the weakest theme card. Your pet cards are never cut. The sidebar lists each fix and
any rule a later swap breaks; your own swaps are never undone. There is no AI scoring: you judge the deck.

## The card web and Tuned mode

Every card is tagged with what it produces and what it uses (bodies, deaths, Treasure, the graveyard, +1/+1
counters, spells, card draw, life, landfall, mana, combat), so the builder can tell when cards feed each other and
not only the commander. In WotC's own precons about 60% of the cards are linked to two or more others (44–76% for
the middle half); the builder's decks land inside that range, and the sidebar and review file show your deck's web
next to WotC's.

**Tune to bracket 3 or 4** on the deck page (or `--tune 3` in the terminal) upgrades a built deck the way people
upgrade precons: the mana first, then card draw and interaction, then the engine, then any Game Changers the bracket
allows, each swap listed with its reason. Cards you cut by hand stay out, and once a deck is tuned the sidebar and
review compare it with the tuned target instead of WotC's precons. Bracket 3 and 4 target numbers are estimates from
community data; your playtests are what calibrates them (the feedback form has a playtest log).

## Playtest: simulated games against WotC precons

After a build (a checkbox on the build step; **Playtest…** on the deck page re-runs it) a code model plays the deck in
1,000 seeded four-player games: your seat against three of WotC's own modern precons, drawn per game and piloted by the
same code (they attack, block, remove and wipe with their own cards; you can die). It then asks the user's questions
of the games that missed the pace (stuck on lands? drawing too much? too few creatures? the commander's trigger not
firing? walled?) and, when the model is calibrated, swaps flavor-first to fill the holes it found, re-tests, and saves
the result as a revision you can undo. The pace rule is yours: one opponent out by turn 8, or the game over on turns
10–15; the target is to be as good as 3 in 4 WotC precons under the same model. The panel opens with the honesty line,
every number says "(simulated)", and you can replay any game turn by turn and read what the simulator understood each
card to do (unread cards are flagged and never cut).

Where it stands (2026-10-20, end of day): the model is calibrated by its stability checks, and the loop is allowed to
fix exactly the holes it has proven it can see when they are planted in WotC's own decks: today that is mana screw
alone. The other holes are reported, not acted on, until the diagnosis names them reliably. The pilots learned to
attack the open seat, to swing when the damage pays for the board it costs, and to concede a decided board, so a pod
of WotC precons in this model plays to a median of 10 rounds (real games, all brackets: 9; it was 13 this morning) and
ends by combat 96% of the time (real: 63%; a conceded game is recorded by the board that won it); those two
comparisons are shown as context. Under your pace rule, read literally (a game over on turns 10-15 is on pace whoever
won it), WotC's own precons are on pace in 68% of games at the median, and the died share sits next to the pass share
so a deck that only dies inside the window stands out. Your own games are the real test; log them on the feedback form.

## Your review and notes

Each saved deck also gets a readable file in `data/user/reviews/`: the brief at the top, the decklist grouped as
lands, ramp, draw, removal, wipes, theme, twist, big moments and flavor anchors, the counts next to WotC's range, and
any rule warnings. Next to it is a blank feedback form (what's wrong, cards WotC would never print, missing cards) for
your own notes. Nothing reads your notes on its own; ask Claude when you want it to look across them for patterns.

## Creativity and the Claude designer

Popularity alone buries the best cards for a commander. On Anowon, the Ruin Thief, Blackblade Reforged (it equips
to a legendary for 3 and adds +1/+1 per land, so Anowon mills ten-plus cards a hit) is in only 12% of decks. So the
99 is split three ways:

| Tag | What it is | Where it comes from |
|---|---|---|
| Proven | the tuned builder's picks | EDHREC + WotC reprint habits (everything above) |
| **Engine** | cards whose rules text pushes the commander's engine | `pcb/engine.py`: trigger → scaling number → payoff, then five levers: enable the trigger, grow the number, cash in the payoff, a second way to win, legendary bonuses |
| **Spice** | hidden gems and flavor | EDHREC *lift* (much likelier with this commander, yet rarely played), same set as the commander, shared creature types |

The **Creativity** control picks how many theme slots change: Safe precon (none, identical to the plain builder),
Tuned (6), Creative (12, default) or Wild brew (18). Only the weakest theme slots are replaced; lands, ramp, draw,
removal, wipes and protection never move.

**Claude as designer** (optional) runs after the build: it names the deck, writes a primer (how to play, key
interactions, upgrade path), makes its own engine and spice swaps within the same budget, and writes a reason for
every card. Code checks every swap before it touches the deck (real card, legal, color identity, bracket rules,
price cap, singleton) and shows anything it rejected. First real run (Anowon, Creative, 2026-10-13): 112 s and $0.30 (13.1k
tokens in, 12.4k out including thinking), 10 swaps, none rejected. The app shows the real time, tokens and cost after
each run. Identical requests are cached.

Setup:
```bash
python3 -m venv .venv && .venv/bin/pip install anthropic
echo "ANTHROPIC_API_KEY=sk-ant-..." > .env   # gitignored; use your own key
python3 app.py                                # re-runs itself under .venv
```

**It learns your taste.** Every swap and every 👍/👎 on an engine or spice pick is logged to
`data/user/taste.jsonl` (stays on your machine). Cards you keep choosing rise in future picks, and Claude gets a
short summary of what you like and cut.

Tests: `.venv/bin/python -m unittest discover -s tests -t .`

## Design mode: from the commander outward

Precon mode starts from what players already run and then adds creative swaps. **Design mode** starts from the
commander. Claude reads its rules text, its art and its story into an identity brief, and labels every claim as
printed on the card, recalled from memory (unverified), or interpretation. It weighs three directions (proven engine,
thematic, hybrid) and names the theme jobs the deck has to fill. Code then gathers candidates through six pipelines
(EDHREC inclusion, lift and theme pages, plus Claude's rules-text, role and flavor searches over the local card DB),
and a seventh when the deck is built around one type (artifacts, enchantments or the commander's creature type): cards
that protect that type and wipes that spare it, so the deck's own wipes can turn one-sided.
Claude scores each candidate 0–5 on mechanics, theme, experience and role, and names its purpose (mechanical,
thematic, experiential or role). A theme card needs a defensible purpose: a generic staple or a weak look-alike doesn't
qualify. EDHREC numbers count as evidence, never as points. Code builds the deck on the proven precon skeleton (lands, ramp, draw, removal, curve), and Claude
curates it: per-job comparisons, swaps that code checks (a ramp slot stays ramp), signature picks and alternatives. A
confidence report says what was verified and what wasn't. Curation also names the packages and the relationships
between cards and the deck's primary and backup ways to win, and code checks them (membership and quotes, not whether
the deck actually wins). It's theorycraft, not playtesting.

Code also checks Claude's flavor claims: before scoring it counts how many legal cards each theme job can draw on
(a job that's too thin gets a lighter target instead of forced filler), it hands the scorer evidence it verified on
the card itself (first printed in the commander's world, a concept word in the name or flavor text, a story character
quoted), and it flags cards that clash with the concept, such as a Phyrexian card in a deck set before Phyrexia.

**You edit the design brief first.** After the first Claude call, and before any card is picked, the build stops and
shows you the brief: the main plan in one sentence, a twist (an alternate win tied to the commander's story that
reuses main-plan pieces; none is fine), 2–3 big-moment cards and flavor-anchor cards with their lore reason. Change
anything, then build. The cards you name go in the deck and stay. In the terminal: `--brief-only` saves the brief as
JSON, `--brief FILE` builds from your edited copy.

One build is three Claude calls (about 8 minutes on Opus), cached by prompt. When a code check fails (win path,
package, isolated cards, essentials), a fourth call reopens the deck once: code validates the repair, protects what must survive, and
reports whatever still fails. In the web app, pick **Design from the commander**
on step 2.

**Which Claude account pays.** By default every Claude call (Design mode and the Precon designer) goes through the
`claude` CLI you're logged into (Claude Code), so it runs on your Claude subscription and counts toward its usage
limits. No API key needed. To use the API instead, put `PCB_CLAUDE_BACKEND=api` and `ANTHROPIC_API_KEY=...` in
`.env`; then a Design build costs about $1 and the app shows the exact cost.
```bash
.venv/bin/python precon.py "Ygra, Eater of All" --design --signal art   # terminal
.venv/bin/python precon.py "Ygra, Eater of All" --design --brief-only   # stop at the brief, edit the JSON
.venv/bin/python precon.py "Ygra, Eater of All" --design --brief data/user/briefs/ygra-eater-of-all.json
```

## Revisions and memory

Every build saves its original to **☰ My decks**. Swap cards freely, press **Save revision** to keep a version, open
any revision to keep swapping from it, star the best one, delete the rest. When you swap, the dialog shows what each
alternative does to the precon numbers ("Removal 8 → 7, below the range") before you pick; this is plain code, free and
always the same.

The app remembers why you change things, in three layers:

- **The foundation never moves.** The skeleton from 75 real precons, the bracket rules and the scoring are fixed.
- **Deck memory starts fresh every build.** Step 2's optional questionnaire (what draws you, play style, how you like to
  interact, mechanics to chase or avoid, pet cards, never-cards) plus the reasons you give after a swap. Pet cards go
  in if they're legal; never-cards stay out. None of it leaks into another deck.
- **Craft memory is for every build, but only with your OK.** A reason like "prefer removal over counterspells"
  given in decks for three different commanders (partner order doesn't count twice) is *suggested* under ☰ My decks →
  What I've learned; it's used only after you press Accept, and a dismissed lesson can be restored. Contrary reasons
  hold a lesson back ("bigger" argues against "cheaper"), and "takes raw power" never reaches Design mode unless that
  deck's questionnaire asks for big threats or combo. Lessons never name a card, creature type, mechanic, color, card
  type, keyword or set, so an equipment deck never pushes a tokens deck toward equipment.

**Revise from a comment.** Under the deck, write what you'd change ("fewer counterspells, more theft") and press
Revise: one Claude call makes at most 8 swaps, each checked by the same rules as the rest of the app, and saves the
result as a new revision. The same comment on the same revision comes back from cache, so it stays consistent and
costs nothing the second time. **Start over** runs a full rebuild with your comment added to the questionnaire.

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
   - Rebuilds real precons *without* the commander's own EDHREC data, and with each test deck held out of the
     precon-derived features.
   - Scores how many of WotC's actual reprints we picked.
   - Random-searches the scoring `WEIGHTS` on a train split and reports results on a held-out split.

**Current accuracy (corrected 2026-10-14, audit P3).** The cold backtest on 71 precons from 2023–26 measures how
many of WotC's reprinted cards our deck also picked. That is *imitation of WotC*, not deck quality. It hides each
commander's own EDHREC page, and since the audit each test deck is also held out of the features built from precons
(it no longer counts toward "has appeared in a precon" or the staple rates). Before that fix the numbers were
inflated.

| Tuned weights | All 71 precons | Held-out third (24 decks) | Staples-only floor |
|---|---|---|---|
| Before the leak fix | 43.7% | 47.3% | — |
| **Leak-free** | **42.1%** | **45.5% ± 3.7** (95% interval) | **25.6%** |

The staples-only floor is a "deck" of nothing but WotC's usual staples, so tuning adds about 16–20 points on top of
it. The weights were tuned before the leak fix and haven't been re-tuned, and the held-out third is a single split.
Treat these as comparisons between settings, not an absolute grade.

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
python3 scripts/fetch_cards.py        # Scryfall bulk + tagger roles (two downloads)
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
