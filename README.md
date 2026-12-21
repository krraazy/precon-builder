# One Shot

A Commander deck app: build decks by hand and audit any decklist against the Core Engine primer.

## Run

```
python3 app.py                      # the API, http://localhost:8000 (Python 3.9+, nothing to install)
cd frontend && npm install && npm run dev   # the screens, on the address Vite prints
```

`npm run build` in `frontend/` makes `frontend/dist`, which `app.py` then serves itself.

Audit from the command line: `python3 precon.py --audit decklist.txt --bracket 3`.

## What is where

| Folder | What |
| --- | --- |
| `app.py` | The server: decks built by hand, the audit, card search, card images. |
| `pcb/audit/` | The audit: reads a list, counts what each card does, compares with the primer, proposes swaps. |
| `pcb/pool.py`, `roles.py`, `edhrec.py`, `cardfeed.py` | Card database, card roles, candidate cards for swap ideas, the daily card update. |
| `docs/primer/`, `data/primer/` | The Core Engine primer, as a document and as data. |
| `frontend/` | The React app (rules in `DESIGN.md`, setup in `docs/frontend/setup.md`). |
| `ideas/precon-suite/` | The AI deck-building suite and the automated playtest simulator, parked for later. Its README says what is there and how to bring it back. |

## Accounts and going online

Nobody needs an account: building, auditing and playtesting are free. On your own machine everything is saved as
before. Served to other people (`python3 app.py --host 0.0.0.0`), each visitor's decks, audits and game logs are
their own, and signing in by email link keeps them on any device. `docs/online.md` lists what a server needs.

## Tests

```
python3 -m unittest discover -s tests -t .
cd frontend && npm run build && npm run lint
```
