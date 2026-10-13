# Precon Builder — context for Claude

Web app that builds a WotC-style Commander precon for any legendary creature. See README.md for architecture.

## Run
- `python3 app.py` → http://localhost:8000 (stdlib-only server + `web/` single-page UI). CLI: `python3 precon.py`.
- `data/precon.db` (cards, Scryfall tagger roles, 199 MTGJSON precons) and `data/precon_model.json` are committed.
  `data/raw/` and `data/cache/` (EDHREC JSON, card images) are gitignored and refill on demand.
- Rebuild data: `scripts/fetch_cards.py`, `scripts/fetch_precons.py`, `scripts/analyze_precons.py`.
- Tune/check accuracy: `scripts/backtest.py --cold [--tune N]` (leak-free; trust only `--cold` numbers).

## Decisions so far
- Skeleton = medians of 75 modern (2023+) precons. Bracket 2 default: 0 Game Changers, no MLD/extra turns,
  no 2-card infinites (Commander Spellbook check), ≤1 non-land tutor, no Reserved List cards.
- Scoring weights in `pcb/builder.py` `WEIGHTS` were tuned by the cold backtest (holdout 38% → 47% reprint recall).
- Role priority: wipe > removal > ramp > draw (Path to Exile etc. are tagged ramp too).
- Card images are proxied/cached via `/img?u=` in app.py (Scryfall CDN is slow cold).

## User preferences
- Loves the click-to-swap mechanic. Wants decks that are effective AND creative/flavorful — EDHREC data must not
  dominate. Example: Anowon, the Ruin Thief → Blackblade Reforged (legendary, equips for 3, huge damage = huge
  mill) and Quietus Spike (life loss isn't damage, but adds a second clock). Wants better per-card reasoning.

## In progress: "Claude as designer" layer (agreed, not started)
1. Engine breakdown per commander: trigger → scaling variable → payoff → levers (enable trigger, grow the number,
   cash in output, second axis).
2. Proven / Engine / Spice slot split with a Creativity slider in the UI (e.g. 0/6/12/18 spice slots).
3. Claude call (official `anthropic` Python SDK, model `claude-opus-5-5`, adaptive thinking, structured output):
   deck concept + name + primer, spice/engine picks that replace the weakest synergy slots, designer-voice "why"
   for every card. Code validates every pick (exists, legal, color identity, bracket, price, singleton).
   Ground it with a shortlist of high-lift / rules-text-fit cards from the pool, but allow its own ideas.
4. Later: log swaps to learn the user's taste; use EDHREC `lift` (already downloaded, unused).
- API key: user has one. Put it in `.env` at the repo root as `ANTHROPIC_API_KEY=...` (gitignored) or export it.
  Never ask the user to paste the key into chat.
- The `anthropic` SDK 1.x needs Python ≥ 3.10. The iMac only had system Python 3.9 — set up a venv with a newer
  Python (`python3 -m venv .venv && .venv/bin/pip install anthropic`) before building this.
