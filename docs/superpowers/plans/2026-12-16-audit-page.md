# Audit Page Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.
> Steps use checkbox (`- [ ]`) syntax for tracking. Work on `main` (the owner's standing rule), no worktree.

**Goal:** Paste a decklist in the web app, see the audit in plain words, fix it by clicking, and watch every number update.

**Architecture:** `pcb/audit/page.py` turns an `Audit` into the JSON the page draws. `pcb/audit/fixes.py` finds swaps by
running the same audit on the changed deck, so a suggestion can't claim something the audit won't show.
`pcb/audit/store.py` keeps each audit on disk. `app.py` gets thin routes; the page is `web/audit.js` + `web/audit.css`.

**Tech Stack:** Python stdlib, unittest, plain JS/CSS. No new dependency, no AI call.

**Spec:** `docs/superpowers/specs/2026-12-16-audit-mode-design.md` (section 6 wins).

## Global Constraints
- Code only: no AI. Network: Commander Spellbook (combos), and EDHREC's cached commander page for swap ideas.
- No primer or AI jargon on screen: no "dial", "P1", "LOW", "HIGH", "leak", "up-shift", "tagger", "confidence".
- Every category and subcategory shows its mana value spread and the primer's mana value target. Where the primer has
  none the page says so; the app never invents one (spec 6.5).
- The player can keep any finding except an illegal deck or an unread card. A kept number stays visible (spec 6.1).
- Precon and Design modes don't change, apart from one "Audit this deck" button.
- Suggested cards cost up to $25, the app's default; a card the player types in has no price limit.

## Review Focus
1. EDHREC or Spellbook is unreachable: the audit and swap ideas still work from the card database, and the page says
   combos weren't checked.
2. A deck that isn't 100 cards: ideas are to add or to cut, not to swap.
3. Card names with quotes, commas, `//` or accents, in clicks, attributes and the exported list.
4. Two quick clicks: the second change applies to the deck the first one made; nothing is lost.
5. A pasted list with a script tag or 5,000 lines: text is escaped, and the size is capped with a plain message.

## Tasks

### Task 1: `audit.check` and the page data (`pcb/audit/__init__.py`, `pcb/audit/page.py`, `tests/test_audit_page.py`)
**Produces:** `audit.check(cdb, deck, dials, module, overrides, accepted, combos, tagged=None) -> Audit` (run() = read +
check); `page.payload(audit) -> dict` with `verdict, findings, curve, turns, archetype, categories, rules, unmeasured,
confirm, cards`.
- [ ] Tests: every metric key appears on the page (a row, a mana value zone, the curve or the rules); each category row has
  six mana value counts and a target or "no target"; zones for fast ramp (1-2), card advantage (up to 3, 4 and up),
  removal (1-2), resets (up to 4), protection (up to 3); the piles hold every nonland card once and match
  `primer.curve`; no jargon; kept findings are grouped apart; unread cards can't be kept.
- [ ] Implement, run, commit.

### Task 2: swap ideas (`pcb/audit/fixes.py`, `tests/test_audit_fixes.py`)
**Produces:** `Bench(cdb, audit, pool)`, `.for_finding(key, n=6)`, `.for_card(name, key=None, n=8)`, each a list of
`{cut, add, effects, curve, clean, flavor, price}`; `apply(deck, cut, add) -> Deck`.
- [ ] Tests: each idea moves its finding toward the target; a clean idea makes no other line worse (checked by a fresh
  audit); short and long decks; basics change by one; combos break; never a card outside the colors or a second copy.
- [ ] Implement, run, commit.

### Task 3: saved audits and routes (`pcb/audit/store.py`, `app.py`, `tests/test_app_audit.py`)
**Produces:** `Store(root)`: `new, load, save, list, delete`; routes `POST /api/audit/{start,open,ideas,swap,undo,keep,tag,
line,settings,delete,report}` and `GET /api/audit/list`. Every change returns the whole page payload.
- [ ] Tests for each route, undo, keep lapsing when the number gets worse, tag answers reused, bad ids refused, size cap.
- [ ] Implement, run, commit.

### Task 4: the page (`web/index.html`, `web/audit.js`, `web/audit.css`, small hook in `web/app.js`)
Order from spec 6.4. The main picture is the deck laid out in piles by mana value, as players do on a table, each card
a strip of its own art, with the ideal height marked on every pile. Choosing a category lights up its cards in the piles.
Everything else stays quiet, in the app's existing colors and type.
- [ ] Build, then check in the browser with Teysa, Brudiclad and Anowon: desktop, phone width, keyboard, reduced motion.
- [ ] Commit.

### Task 5: independent review, fixes, full suite, CLAUDE.md and README.
