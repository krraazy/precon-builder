# The AI deck-building suite (parked)

Moved here on 2026-12-18, whole and unchanged, when the app turned to decks built by hand and the audit. Nothing in
the app imports from this folder and its tests are not part of the gate. It is here to be picked up again later.

## What is here

| Part | Files | What it did |
| --- | --- | --- |
| Precon mode | `pcb/builder.py`, `engine.py`, `rules.py`, `web.py`, `creative.py`, `taste.py`, `impact.py`, `salt.py` | Built a Wizards-style precon for any commander from EDHREC data and the measured precon skeleton, with creativity levels, rule checks and the card web. |
| Claude designer | `pcb/designer.py`, `claude.py` | One Claude call per build: concept, swaps and a note per card. |
| Design mode | `pcb/designmode.py`, `identity.py`, `discover.py`, `curate.py`, `grounding.py`, `flavor_eval.py`, `flavorfit.py`, `packages.py`, `reopen.py`, `directions.py`, `designbrief.py`, `deckbrief.py` | Commander-first decks from a design brief, in three or four Claude calls. |
| Revisions and memory | `pcb/revisions.py`, `revise.py`, `preferences.py`, `review.py` | Saved builds, revising by comment, craft memory, review and feedback files. |
| Tuned mode | `pcb/tune.py`, `data/profiles.json` | Ordered swaps toward bracket 3 or 4. |
| Playtest simulator | `pcb/playtest.py`, `simcards.py`, `diagnose.py`, `reslot.py`, `wotcdecks.py`, `data/playtest.json`, `data/playtest_model.json` | Seeded four-player games against Wizards precons, a diagnosis and a fixing loop. |
| Forge reader and cheat sheets | `pcb/forgeread.py`, `cheatsheet.py`, `scripts/fetch_forge.py`, `data/forge_pin.json` | Read cards from Forge scripts and Claude-written sheets for the simulator. The Forge checkout itself was never committed (GPL-3.0). |
| The old web page | `web/` | The single page with Build and Audit, and its styles. |
| The server and CLI as they were | `app.py`, `precon.py` | Copies from just before the move, with every builder route and option. |
| The builder-driven Decks screen | `frontend/` | The React Decks screen as it was when it showed the AI builder's decks: Build a deck dialog, why-it's-here reasons, swap suggestions, the sample deck. |
| Tests | `tests/` | The suite's tests, with the helpers and frozen EDHREC pages loader they used. |
| Scripts | `scripts/` | Backtest, calibration, the web model, research helpers. |
| Notes | `NOTES.md`, `README-original.md`, `docs/` | The project notes and README as they were (every decision and number), specs, plans, audits and research. |
| Sample output | `decks/`, `reports/` | Decks and reports the builder wrote. |

## How to bring it back

The files were moved with `git mv`, so their history follows them (`git log --follow`).

- To run the suite exactly as it was: check out commit `3982311`, the last one before the move
  (`git worktree add ../precon-suite 3982311`, then `python3 app.py` there). All 1,290 tests passed at that point.
- To restore it into the current app: move the folders back to where they came from (`pcb/*` to `pcb/`, `tests/*` to
  `tests/`, and so on). Three things changed after the move and need merging by hand: `app.py` and `precon.py` (use
  the copies here as the starting point and add the hand-built deck routes from the current ones), and `pcb/pool.py`,
  which now holds the card database, the candidate pool and the combo check that used to be in `pcb/builder.py`
  (the copy of `builder.py` here still has its own; either keep both or make `builder.py` import them from `pool`).
- The suite can't be run from inside this folder as it is: its code imports `pcb`, which is the app's package.
