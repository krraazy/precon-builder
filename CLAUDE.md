# One Shot — context for Claude

Commander deck app: decks built by hand (a Moxfield-style builder) and an audit of any decklist against the user's
primer. The repo is still called precon-builder. See README.md.

## Run
- `python3 app.py` → the API on http://localhost:8000 (stdlib only). Screens: `cd frontend && npm install && npm run dev`
  (Vite proxies `/api` and `/img` to port 8000), or `npm run build` there and app.py serves `frontend/dist`.
- CLI: `python3 precon.py --audit FILE [--bracket 3] ...` (audit only).
- `data/precon.db` (cards, Scryfall tagger roles, 199 MTGJSON precons) and `data/precon_model.json` are committed.
  `data/raw/`, `data/cache/`, `data/live/` and `data/user/` are gitignored.
- Rebuild data: `scripts/fetch_cards.py`, `scripts/fetch_precons.py`, `scripts/analyze_precons.py`,
  `scripts/fetch_names.py`, `scripts/fetch_arts.py` (`data/arts.db`, gitignored: the audit's flavor notes use it).

## The AI building suite is retired (2026-12-18, the user's decision)
- Everything that built or changed decks by itself is kept, unused, in `ideas/precon-suite/`: Precon mode, the
  creative layer, the Claude designer, Design mode, revisions and memory, rule checks, the card web, Tuned mode, the
  automated playtest simulator, the Forge reader and cheat sheets, the old `web/` page (Build and Audit), their
  tests, scripts, data models, specs and research. "We will build it later." `ideas/precon-suite/README.md` says what
  each part is and how to bring it back; `ideas/precon-suite/NOTES.md` is this file as it was, with every decision
  and number. Nothing in the app imports from `ideas/`, and its tests are not part of the gate.
- The goal now (the user's words): "a Moxfield hyper experience in building a deck", plus a hands-on game tester
  (solo or up to four decks all played by the user, with an event log) that another thread is building in
  `frontend/`. No AI builds, suggests or scores cards in the builder.
- What the audit shares with the old builder lives in `pcb/pool.py` (card DB, commander read, bracket rules, the
  EDHREC candidate pool for swap ideas, the Commander Spellbook combo check), `pcb/roles.py`, `pcb/edhrec.py`,
  `pcb/net.py`, `pcb/db.py`; `pcb/audit/flavor.py` is the audit's own flavor note (first printed in the commander's
  world, or its name / flavor text names the commander).
- The old Audit page went with `web/` (it shared one page and script with Build). The new frontend's audit screen is
  the only audit UI, with all four tabs (Overview, Curve, Cards, Checks) since 2026-12-21.

## User preferences
- Tags in the builder are the player's own. Only an audit tags cards with the Core Engine.
- The audit by code is free (the user, 2026-12-21: "Audit is free against the codebase constitution"; "free core audits
  using constitution but more in depth audits when you use AI"). What will cost money is Claude's help, which isn't built.
- No AI scoring, judging or grading of decks (the user's rule, 2026-10-15). The user judges deck quality.
- Never ask the user to paste a key into chat.

## Audit mode, phase 1 (built 2026-12-16, spec docs/superpowers/specs/2026-12-16-audit-mode-design.md, section 6 wins)
- `precon.py --audit FILE [--bracket 3] [--role accelerator|payoff|core_engine] [--module aristocrats]` checks any
  decklist against the user's primer. **Code only: no AI, and nothing is fetched except the Commander Spellbook combo
  check.** Learning loops (phase 3) aren't built.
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
  October (53 of 59) and bracket 3's combo rule in `pool.banned_combo` is the old one (the parked builder used both).
- An independent review (2026-12-16) found misreads that were patterns, not single cards ("untap target" read as removal,
  "Landfall — Whenever" unseen as repeating). After changing a tag rule, compare the 5,000 most-played cards with the
  Tagger tags and read the disagreements. `pool.find_combos` returns `requires`: a pair that needs a third card
  isn't a two-card combo in the audit.
- Confirmed card calls: `data/user/card_tags.json` (gitignored), set with `--confirm "Saw in Half:targeted=no"`.
- Not proven against the user's corrected four-player audits yet: the review and its four lists aren't in the repo.

## Card data stays current (built 2026-12-16, `pcb/cardfeed.py`, spec section 7)
- `data/live/cards.db` (gitignored): the audit's own copy, updated daily in the background while the app runs, from
  Scryfall's `oracle_cards` and `oracle_tags` bulk files (one listing request plus two downloads; never page through
  searches, Scryfall blocks apps that do). A failed or short file changes nothing. `python3 -m pcb.cardfeed` runs it now.
- The audit and hand-built decks read it (`app.audit_cards()`, `precon.py --audit`); `data/precon.db` (October) is
  the fallback when there is no live copy, and what the parked suite's numbers were tuned on.
- Live cards carry `card["live"]`: their own legality and Game Changer flag count (`primer.legal`, `hard_limits`), and
  the page says when they disagree with the primer's lists. The primer is still only patched on the user's word.
- `data/card_names.json` (reskin names) isn't refreshed daily: a new reskin shows as unread, never miscounted.
- Scryfall's image change (its blog, 2026-10-14): after 2027-01-01 the JPEG small / large / border_crop / art_crop are
  gone (WebP thumb / display / crop / art replace them), `normal` stays as the only JPEG under the key `jpeg`, PNG can't
  be hotlinked, and scripted image downloads need the app's own User-Agent. The app reads `normal` or `jpeg`
  (`net.card_image`); the art alone is the `art` WebP beside the card image (`net.art_image`, `artImage` in
  `frontend/src/lib/card-image.ts`); `/img` answers each image's own type (`net.image_type`). Every card carries its
  `artist` (a column only the daily copy and `scripts/fetch_cards.py` write: `data/precon.db` has none and is never
  altered; a chosen printing keeps its own in `printings.json`), and every art crop shows `artCredit()`: Scryfall's
  rule is the artist and the copyright beside an art crop. How other apps gather and serve images, and what One Shot
  should do as it goes online: the Claude Doc "How card apps handle card images and data" in the project.

## Before going online (built 2026-12-17, from a pasted code review; tests/test_online.py)
- `app.Handler`: a POST body over `MAX_BODY` (2 MB) gets 413, a bad `Content-Length` (negative, not a number,
  chunked) 400, a body that isn't a JSON object 400, each without reading it; `timeout = 60` frees a silent socket.
  Static files (`frontend/dist`) go through `app.inside()` (commonpath, so `dist_backup/` isn't `dist/`).
- `net.cached_image`: https and `cards.scryfall.io` only (no port, no user@), redirects never followed, at most
  `IMG_MAX` (8 MB), must answer `image/*`. `net.write_atomic` (temp file + rename) writes the JSON cache and images; a
  damaged cache file is fetched again. `net._throttle` books slots under a lock.
- `app._audit_pool`: the 20 most recent pools under `AUDIT_POOLS_LOCK` (the lock is never held while a pool is built).
  `Store.delete` takes the deck's lock and then forgets it.
- `pyproject.toml`: no dependencies.
- Not done, waiting on the user: a
  `create_app()` factory instead of loading at import, splitting the big files, moving `precon.db` out of git, CI.

## Frontend (started 2026-12-18, rules in DESIGN.md)
- `frontend/`: Vite + React + TypeScript, Tailwind 4, shadcn/ui (Radix base, Nova preset). The Python app serves
  `/api` and `/img` (Vite proxies both to port 8000). Run: `cd frontend && npm install && npm run dev`. How it was set
  up: `docs/frontend/setup.md`.
- The user's phases: 1 rules and setup, 2 the shell, 3 one screen at a time (static with mock data, then wired),
  4 polish. **Stop for approval after each; never style and wire data in the same step.** Still empty frames: the
  other tabs of both sections, Card Search & Recs, Game Logs' By deck and By pod.
- Pattern: `src/api/` (`client.ts`, `audit.ts`, `deck.ts`) names the payloads and calls; each screen has a `view.ts`
  (payload -> the shapes the screen draws; nothing is counted in the frontend) and a context (`audit-context.tsx`,
  `deck-context.tsx`) holding one audit / one deck: every change is sent to the app, which saves it and answers with
  the whole payload again. Until something is audited or a deck is started, and when the app can't be reached (the
  hosted preview), the sample from `src/mocks/` shows with a banner and its actions are off. The open audit and deck
  ids are kept in localStorage.
- Audit screen: paste a list, See fixes (swap ideas in a Sheet), Keep it with a reason, Yes/No card answers, stress
  tests, Undo, Settings, Share (copies the report).
- My Decks (2026-12-21, the user's report "when i upload a deck it just replaces the one existing", after their
  EDHPlay screenshot; `src/screens/my-decks/`, `#decks`, the sidebar's first section): every deck the player has as a
  tile (the commander's art from `decks.summary` with its artist credit, under a flat veil; name, commander, color letters, card count,
  last change), search by commander and by deck name, New deck, and a menu per tile (Open, Rename, Delete with a
  confirm). Every New deck and every Import (the header's Import now imports a deck; audits start from Audit a Deck)
  is a new file, never a change to another deck. `src/mocks/decks.ts` shows when the app can't be reached. Not built
  from the screenshot: folders, favorites, a format filter, brackets (the builder has none).
- The open deck (`#deck`) = the builder by hand (2026-12-18, `src/screens/deck-builder/`, backend `pcb/decks.py`, routes
  `/api/decks` and `/api/deck/new|open|add|qty|tags|rename|commander|import|line|delete`, saved in
  `data/user/decks/<id>.json`, tests `tests/test_decks.py`): New deck / Import a deck (start empty, around a
  commander or from a pasted list / Archidekt link), add any card by name (`/api/cardsearch`), Add a list, copies + / -,
  remove, make a card the commander, the player's own tags (saved with the deck now), filter, Text / Compact /
  Images, group by card type / mana value / my tags, Export (copies the list; the Considering pile isn't in it), Audit this deck (opens the audit
  dialog with the list in it). The app counts cards, curve, types, color symbols and sources, price, and says what
  breaks the format's rules (100 cards, one copy, the commander's colors, legal, unread lines); these are said, never
  blocked. No targets, suggestions or scores on this screen. `src/mocks/deck.ts` is a real `decks.page` export.
  The old builder-driven screen code is in `ideas/precon-suite/frontend/`.
- The art the player picked (2026-12-21, the user's ask): a list's printing (`1 Sol Ring (C21) 263` from Moxfield or
  Archidekt text, the set code and collector number columns of their CSVs, an Archidekt link's edition and
  collector number) is kept per card (`deck["printings"]` by name, an audit's `printings` by oracle id; the first one
  listed wins, so basics with several arts show one) and is the art the deck, the audit and the playtest table show.
  Export and the audit's list write it back. `pcb/printings.py` looks each printing up once with Scryfall's
  `/cards/collection` (75 a request, 2 a second) and keeps it in `data/cache/printings.json`; a printing Scryfall
  doesn't know, or another card's, keeps the usual art. Cards added by hand show the usual art until the player picks one (Change the art).
- Tinkering in the builder (2026-12-21, the user's ask "get the core Audit and Deck building and tinkering experience
  nailed down"; tests in `tests/test_decks.py`, `tests/test_odds.py`):
  - **Considering** (`deck["maybe"]`, `decks.BOARDS`): a pile beside the deck, the last group of the list. It is never
    counted, checked, exported, seated on the playtest table or audited. A card is in one pile (`decks.move`,
    `/api/deck/move`; `/api/deck/add` takes `board`); adding a considered card to the deck moves it in. A pasted list's
    Sideboard / Maybeboard / Considering section lands there (`names.Deck.beside`, `names.BESIDE`); the audit's reader
    still leaves those sections out.
  - **Undo / Redo** (`decks.snapshot / remember / undo / redo`, `/api/deck/undo`, Cmd/Ctrl+Z and Shift): the last
    `MAX_STEPS` (20) changes, kept in the deck's file (`past`, `future`), so they survive a reload. A refused change
    and a change that changed nothing leave no step.
  - **Change the art** (`art-dialog.tsx`, `/api/deck/printings`, `/api/deck/printing`, `printings.of`): every printing of
    one card from one Scryfall search (first page only, kept 30 days), the pick kept in `deck["printings"]` like a
    list's own printing, so it shows in the deck and on the playtest table and is written by Export.
  - **Curve & Stats tab** (`deck-stats.tsx`): the curve split by card type, card types, color symbols against sources,
    and land odds. `pcb/odds.py` is plain counting (hypergeometric; a library is the deck without its commanders, 7 + N
    cards seen by turn N): facts only, no target. The audit's Curve tab shows the same odds from its land count
    (`page._curve`), and they never touch the verdict.
  - The deck tabs are only the built ones (`DECK_TABS`: Decklist, Curve & Stats). Overview and Combos have no screen;
    Cuts & Swaps would be suggestions, which belong to the audit.
- The audit's tabs (`audit-overview.tsx` `AuditScreen`, the verdict on top of each): Overview (setup, category tiles,
  cards to confirm, the six categories), Curve (the curve, every nonland card at its mana value, land odds), Cards
  (`audit-cards.tsx`: every card with what the audit counts it as; a row opens the card, where the player can say a
  call is wrong or name a job the audit missed, saved like any card answer) and Checks (rules and bracket, cards to
  confirm, stress tests). "Save as a deck" makes a new deck in My Decks from the audited list as it stands, swaps
  included. The sample audit is a real payload (`src/mocks/audit-payload.ts`) run through `view.ts`;
  `mocks/audit.ts` and `mocks/audit-detail.ts` only name shapes now. A link inside a screen opens a tab through
  `components/tab-context.ts`.
- `#decks` / `#audit` on the address open a section; `#deck` opens the open deck in the builder.
- Playtest (`src/screens/playtest/`, playable since 2026-12-20): its own sidebar section (`#playtest`), a full-window
  table drawn like a playmat. A sandbox: **no rules engine, no AI opponents**; the player makes every move.
  `store.ts` (Zustand) holds the game and every action; each one copies the game, writes a log line and can be
  undone (`past` / `future`, 200 steps). The game and settings are kept in localStorage (`one-shot-playtest`); after a
  reload a kept game asks first (`ContinueGame` in `setup.tsx`: Continue, or New game with the same decks seated; the
  user's ask, 2026-12-21).
  `drag.ts`: pointer dragging, the copy follows the pointer without redrawing, drop targets are `data-drop`
  elements, anywhere else is the battlefield (positions in card widths). `playtest.tsx`: top bar, piles, one
  right-click menu for the whole table (the card under it is found by `data-card`), keys (D S F U M Space/Enter,
  Cmd/Ctrl+Z, V, Esc; on the card under the pointer or the highlighted group T B H G E L Shift+L). Dragging on
  the bare mat draws a box that highlights cards (Shift/Cmd-click adds one); keys, the menu and a drag then act
  on the whole group as one undo step (`move` and `tap` take a list, `shift` slides a group). Cards light up
  (2026-12-21, the user's ask "premium and kinda glassy" after MTG Arena: `CardGlass` in `card-tile.tsx`,
  `.card-glass` in `index.css`): the same full light on the card under the pointer (the user: "it needs to highlight
  when the mouse hovers"), the pointed hand card, highlighted cards and the dragged copy, on the border only (no sheen
  or glint over the card's face). The box lights a card live once it covers half of it, not on first touch (after
  EDHPlay, edhplay.com, the user's reference; a tapped card is measured by its turned shape, `[data-card]`'s first
  child), the large preview hides while it is drawn, and a right-clicked card stays lit while its menu is open.
  `dialogs.tsx`: the number asked before a draw or a move, tokens, restart, log. The library (2026-12-21, after
  Moxfield's): a click draws, a right-click or its name opens `library-menu.tsx` (Draw card, Draw X, Move Top X to
  graveyard / exile / exile face down, View top / bottom / top X (P) / bottom X (Shift+P) / all (V), Shuffle, Select
  Random Card, Reveal top card, Reveal library, Play with top revealed, Move All To). Every view of a pile or the hand
  opens `viewer.tsx`: a panel on the right that leaves the table in use, with the pointed card large, filters by
  type, mana value (`mv` on the card) and name, the names in the pile's own order with a move menu each, Close and
  Close and Shuffle. `stats.tsx`: a creature on the battlefield carries a badge at its bottom right with its power and
  toughness (printed `pt` from the deck or audit payload, or the player's own), moved by +1/+1 and -1/-1 counters
  (drawn inside the card's turning frame, `CardTile` children, so a tapped card's numbers, counters and Copy label turn
  with it: the user's ask, 2026-12-21);
  clicking it steps power, toughness and damage, and damage wears off at Next turn. `counters.tsx` (2026-12-21,
  after Moxfield's): each kind of counter is a mark beside the card's top right corner (click one more, right-click
  one fewer, name on hover); the card menu's Counters rows and keys (J the Custom Counters dialog, Shift+J a new
  name, + and - for +1/+1 and -1/-1, Ctrl+1 / 3 / 2 one more / one fewer / twice as many of each, Reset); the
  dialog edits a list and only Apply Changes puts it on (`setCounters`); all of it works on a highlighted group. A draw is shown (`flight.tsx`, the user's pick
  2026-12-21): a copy lifts off the library, turns face up in flight and lands in the hand, whose cards ease apart; the
  new card glows once (`.hand-arriving` in `index.css`; nothing moves under prefers-reduced-motion). The hand is a fan after MTG Arena's (`hand.tsx`, the
  user's pick 2026-12-21): cards on an arc, evenly spaced, each shadowing the one before; the pointed card stands
  upright, rises and grows (`.hand-slot` keeps its place so the pointer never falls off, `.hand-card` moves). While a card is dragged the hand
  comes up, with its drop outline, only once the dragged card is within a quarter card of it (the user's ask, 2026-12-21). A new
  game, a restart and a new seat start on the opening hand (`opening.tsx`, `seat.opening`): seven cards fanned large
  with Mulligan and Keep; with the Commander mulligan the first one is free, with London none is, and each one owed
  puts a clicked card on the bottom (`keep`). The playmat is `overflow-clip`, never `hidden`: a focused hand card must
  not scroll the table. A new game starts on the setup (`GameSetup` in `setup.tsx`, after EDHPlay's Solo Game, the
  user's ask 2026-12-21): Player 1 and up to three opponents, a deck for each (saved decks, the audited deck, the
  sample, or the decks of the game on the table), starting life and mulligan kept in the settings and on the game
  (`game.rules`), Start game deals them all (`deal.table`); the user plays every seat ("play against yourself"), and
  the deck's name in the top bar switches seats or adds one. "Test Deck" on the Decks screen and the audit opens the
  setup with that deck in Player 1; Restart offers Pick new decks. Sizes come from `--card-w` in `index.css` (rem-based so
  browser zoom scales it). Not built yet: pasted lists as seats, phases and mana pool, multi-select, double-faced
  cards, tokens with art, trigger reminders, phone layout. No test file: checked by
  driving it in Chromium.
- The user's product rule (2026-12-18): in the builder, tags are the player's own (any names, added and removed by
  hand). The Core Engine and primer tag cards only when an audit runs. Never show primer
  tags on a builder screen.
- The look (the user's corrections, 2026-12-18): monochrome Slash-style dark surfaces, Inter only, no accent color
  (two exceptions, the user's word 2026-12-21, both on the playtest table only: the Next turn button is blue, `--turn`
  in `index.css`, and cards light up with a glassy rim and a soft glow after MTG Arena's, `.card-glass`; DESIGN.md),
  muted status tints only, no pills, every click target 40px+. Audit targets are glass meter bars.

## Accounts, saved game logs, the Claude waitlist (built 2026-12-21: phases 0 and 1 of the money plan)
- The plan is the Claude Doc "One Shot monetization plan" in the project. Built from it: free for everyone, accounts,
  logs saved per account, a waitlist button. **Not built, and not to be built before its gate is met:** any Claude
  call, billing, Patreon, Stripe, affiliate links, ads. How to put it online: `docs/online.md` (not hosted yet).
- **Nobody needs an account** (Wizards' Fan Content Policy: no sign-up as the door). `pcb/accounts.py`
  (`data/user/accounts.db`, SQLite, stdlib): users (a guest has no email), sessions and sign-in links (SHA-256 only),
  game logs, the waitlist, counted clicks. `python3 -m pcb.accounts` prints the numbers the plan's gates watch.
- `app.PUBLIC` (`--public`, `ONESHOT_PUBLIC`, or any `--host` but this machine): everything saved belongs to an
  account or a guest (`app.me()`); a visitor gets a guest id in the `one_shot` cookie (HttpOnly, SameSite=Lax, Secure)
  on the first save. Not public (the player's own machine): the owner is "local", as before, with no cookie.
  `app._mine` checks the owner on every load of a deck or audit (somebody else's reads as deleted); `_list` and
  `_new` (300 each on a public server) do the rest. Never call `AUDITS.load` / `DECKS.load` / `.list()` from a route.
- Sign in = an email link (`/#signin=<token>`, a fragment so mail scanners can't use it up; once, 15 minutes; 3 per
  address per 15 minutes). Mail: `ONESHOT_SMTP_HOST|PORT|USER|PASSWORD`, `ONESHOT_MAIL_FROM`; the link's address is
  `ONESHOT_URL`, never the request's Host. Without mail on the player's own machine the link comes straight back.
  Signing in moves the guest's decks, audits, logs and card answers into the account (`Store.reown`,
  `app._move_answers`); on the player's own machine also everything "local". Account dialog: Sign out, Delete account.
- Card answers are per person now: `tags.overrides_path(owner)` (`data/user/card_tags/<owner>.json`; "local" keeps
  `card_tags.json`). `session.check(known=)` takes them.
- A POST with an Origin that isn't the app's own gets 403 on a public server; on the player's own machine any page of
  that machine may post (Vite sends the app's Host, so the screens on port 5173 looked like another site: fixed
  2026-12-21, the user's "fix the email service"). Too many tries get 429 (`accounts.TooMany`).
- `app.load_env`: `ONESHOT_*` lines of a gitignored `.env` beside app.py (the mail service's sign-in goes there;
  `docs/online.md` "Sign-in emails"). **After any change to app.Handler, drive the screens through Vite too.**
- Game logs ("the game log can never fail", the user): `frontend/src/screens/game-logs/sync.ts` writes each change to
  localStorage first (`one-shot-game-logs`), then `/api/games/save`; what couldn't be sent goes again on the next
  change, when back online and on the next visit. A game is saved from turn 2 on, under its own id (`Game.id`; a
  Restart is a new game). Only the log is kept (seats, decks, life, lines), no hands or piles. Game Logs > All games
  lists them and shows one; `src/mocks/games.ts` shows when the app can't be reached.
- What the logs show (built 2026-12-21, phase 1 of the Claude Doc "How the audit gets smarter: plan"; the user's
  rule: "I want no code to play the game and gold fish", so nothing simulates: the player plays, code counts).
  The table writes a note on each log line that can be counted (`LogEvent.ev`, `LogNote` in `playtest/types.ts`:
  turn, play, cast, mulligan, keep, draw; `relocate` and `act` in `store.ts`; a face-down card keeps its name out).
  `accounts._events` keeps the known kinds only. `pcb/gamefacts.py` reads them: `read(game)` is one game per seat
  (opening hand, land drops in the first four turns, the first card besides a land, the commander's turns, a row per
  turn), `by_deck(games)` is how often each flag came up in a deck's last ten games ("3 of the last 4 games"; a game
  that never reached the turn a flag watches isn't counted for it). Facts only: no grade, no target, no advice
  (`tests/test_gamefacts.py` checks the words). A log saved before the notes reads `counted: False`, never a guess
  from the words. Screens: "What the log shows" on a saved game (`game-logs/facts.tsx`, from `/api/games/open`) and
  Game Logs > By deck (`by-deck.tsx`, `/api/games/decks`). The mock's facts are the app's own counting, pasted.
  No Claude call anywhere.
- Game Review, first part (built 2026-12-21, the user's design for the plan's decision 22: "Log Evidence ->
  Constitution Rule", "Pull, Don't Push"; `tests/test_game_review.py`). By deck shows, under each counter, the lines
  of **the audit the player ran on that deck** that speak to it (`gamefacts.PAIRS`: mulligans and missed land drops
  -> Lands; a slow start -> early plays, cards at two mana or less, fast ramp; `audit_page.lines`). The audit is
  found by the deck's name or its commander (`app._reviewed`, at most `MAX_REVIEWED` audits worked out per page);
  without one nothing is paired and the page says to audit the deck: Game Logs never audits by itself. **Pin to
  builder** (`/api/games/pin`) sends one counter, with its audit lines, to the deck of that name in My Decks as a
  note (`decks.pin`, `deck["pins"]`, at most 12; the words are made by the app from the counts, never taken from the
  request). The builder shows them in "Pinned from your games" (`pins-panel.tsx`) above its numbers, each with a
  button to take it off (`/api/deck/unpin`). A pin changes no card, isn't an undo step, and is the only way an
  audit's number reaches a builder screen: the player's own click. A saved game is a split view (`game-logs.tsx`,
  `facts.tsx` `Review`): the log on the left with each turn's `moments` marked in it (`gamefacts._seat`: the turns a
  flag shows), and on the right what that game showed as the same counter blocks (`counter.tsx`; `seat.review` from
  `app.api_game_open`: only the flags this game raised, with the deck's count across games, its audit lines and the
  pin), then the plain facts. **Play checks** fold under it (`seat.checks`: more than one land from hand in a turn, a
  new seven after the hand was kept, the commander from the command zone twice in a turn): how the game was played,
  never counted against the deck, and each may be right because the table knows no rules. Code can't see a missed
  trigger and says so. **Request swaps** (2026-12-21, the user's answer: "Card swaps should come
  from the knowledge the system has ... it brings up edhrec, scryfall, user and system data for the best cards for
  those colors in the deck"; `/api/games/swaps`, `swaps-sheet.tsx`): a button on a counter that has audit lines; on
  the player's click the app gives, for each paired line that is off in their audit (a line in its range gets
  none), the same ideas as the audit's See fixes (`fixes.Bench.for_finding` through `app._bench`), `SWAPS_A_LINE`
  each. Every idea now says where it comes from (`Bench.sources`, `idea["why"]`, shown in the audit's sheet too through
  `components/swap-idea.tsx`): played in the commander's decks on EDHREC (`fixes.Pool.loved`) or its EDHREC rank,
  what the audit counts it as for that number and how it knows (its text, Scryfall's community tags, the player's
  own answer), and Scryfall's tags. Facts, no grade; no Claude call. Nothing changes from Game Logs: "Open this audit
  to make a swap" opens the audit, where the player makes it. Not built from the design: highlighting the column a
  pin is about, By pod.
- "Talk this game through with Claude" on a saved game opens a dialog that says it isn't built and takes an email
  for the waitlist; opening it is the click the plan counts (`/api/claude/button`).
- `components/notices.tsx`: the Fan Content Policy notice and Scryfall's credit under every page.
- Not done: hosting itself, backups, a privacy page, the "download everything" button, decks and audits in the
  database (they are files read on every list: fine for hundreds of players, not for thousands).

## Gate
- `python3 -m unittest discover -s tests -t .` (stdlib only; EDHREC pages are frozen in
  `tests/fixtures/edhrec_pages.json.gz`, see `tests/pins.py`). Frontend: `cd frontend && npm run build && npm run lint`.

