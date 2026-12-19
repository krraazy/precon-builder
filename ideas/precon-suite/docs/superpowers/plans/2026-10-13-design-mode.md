# Design Mode Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a Design mode that builds a Commander deck from the commander outward: Claude reads the commander, code
gathers candidates through six pipelines, Claude scores them on mechanics/theme/role/distinctiveness, code assembles
them on the precon skeleton, and Claude curates with recorded comparisons. All of this sits next to the unchanged
Precon mode.

**Architecture:** Three new stage modules (`pcb/identity.py`, `pcb/discover.py`, `pcb/curate.py`), a small
orchestrator (`pcb/designmode.py`), and a shared Claude call module (`pcb/claude.py`) moved out of `pcb/designer.py`.
The web app runs Design builds in a background thread with a progress endpoint. A judge script compares Design
against Precon Level 2 blind.

**Tech Stack:** Python 3 stdlib + `anthropic` SDK (in `.venv`), SQLite, vanilla JS single-page UI, `unittest`.

**Spec:** `docs/superpowers/specs/2026-10-13-design-mode-design.md`

## Global Constraints

- Work on `main`, commit after every task, stage explicit paths only (never `git add -A` / `.` / `commit -a`). Commit
  messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Do not push.
- Gate: `.venv/bin/python -m unittest discover -s tests -t .` must pass after every task (54 tests at baseline).
- Do not change `WEIGHTS`, `score_pool`, `candidate_pool`, `fill_deck`, `creative.py`, the Level 0–3 path,
  `tests/test_regression.py` or `scripts/backtest.py`. Design mode only calls them.
- All Claude calls: model `claude-opus-5-5`, adaptive thinking, effort high, JSON-schema output, `fallbacks: "default"`
  with beta `server-side-fallback-2026-07-01`. This is exactly what `designer.call_claude` sends today.
- Tests never touch the network or the API: fake clients, `mock.patch.object(builder, "find_combos", return_value=[])`,
  fake theme fetchers, temp cache dirs. The only network a test may do is the first EDHREC fetch for Anowon, which
  is already cached by the existing designer tests.
- Never print or edit `.env`. Spending money (the live smoke in Task 9, the judge in Task 11) needs the user's
  explicit OK in chat first.
- Total formula: `total = 8 × (0.40M + 0.35T + 0.15R + 0.10D)`, range 0–40, with no popularity term.
- Flavor claim labels are exactly `card-data`, `model-recall`, `interpretation`.
- Candidate cap 220, round-robin across pipelines A–F. Quotas: A 50, B 40, C 30, D 15 per query, E per role
  (ramp 12, draw 12, removal 12, protection 6, wipe 6), F 30.
- The confidence report always contains the sentence `Theorycrafted; not playtested or simulated.`

## Review Focus

These come from the spec, and no task tests them unless the test is added in the task named.
1. **A commander with no EDHREC page** (brand new, or thin data) still gets a legal 100-card Design deck from
   pipelines D/E/F and local text matches. Test in Task 5 (`test_cold_commander_still_gets_100`).
2. **Partner / Background pairs:** 98 cards plus 2 commanders = 100, and both commanders' color identity counts. Test in
   Task 5 (`test_partner_pair_totals_100`).
3. **A tiny price cap ($1) or Bracket 1 (no tutors)** shrinks the pool, and the deck still totals 100 by padding basics
   instead of failing. Test in Task 5 (`test_tiny_price_cap_still_100`).
4. **Claude names a double-faced card by its front face** ("Delver of Secrets" for "Delver of Secrets // Insectile
   Aberration"). It must still match the candidate. Test in Task 4 (`test_front_face_name_matches`).
5. **Polling an expired or unknown build id** returns a clear 400 error the UI can show, not a 500 or a hang. Test in
   Task 8 (`test_unknown_build_progress_is_a_clear_error`).

---

### Task 1: Shared Claude call module and image cache

Move the call/cache/fallback/cost code out of `pcb/designer.py` into `pcb/claude.py` so Design mode's three calls and
the designer share it. Move `cached_image` from `app.py` into `pcb/net.py` so the CLI and judge can load commander art.
Add `net.cache_file` / `net.cached_at` for the report's EDHREC date. Existing designer tests must pass **unchanged**,
and existing `data/cache/designer/` entries must stay valid (same cache key formula for string prompts).

**Files:**
- Create: `pcb/claude.py`
- Modify: `pcb/designer.py` (top of file and the `_cache_path` / `cost_usd` / `call_claude` / `parse_result` section, lines ~13–30 and ~224–310)
- Modify: `pcb/net.py` (add `threading` import, `cache_file`, `cached_at`, `IMG_CACHE`, `IMG_HOST`, `cached_image`; use `cache_file` in `get_json`)
- Modify: `app.py:57-77` (delete local `IMG_CACHE`, `IMG_HOST`, `cached_image`; use `net.cached_image`)
- Modify: `tests/helpers.py` (add `block`, `FakeClient`, `SequenceClient`)
- Test: `tests/test_claude.py`

**Interfaces:**
- Produces:
  - `claude.MODEL`, `claude.EFFORT`, `claude.PRICE_PER_MTOK`, `class claude.ClaudeError(Exception)`
  - `claude.cache_path(cache_dir: str, system: str, schema: dict, content: str | list) -> str`
  - `claude.cost_usd(usage: dict) -> float`, `claude.parse_result(content_blocks) -> dict | None`
  - `claude.call(system, schema, content, cache_dir, client=None, refusal_hint="", cutoff_hint="") -> {"result", "usage", "cost_usd", "seconds", "cached", "model"}`
  - `claude.call_meta(out: dict) -> {"usage", "cost_usd", "seconds", "cached", "model"}`
  - `net.cache_file(url: str) -> str`, `net.cached_at(url: str) -> "YYYY-MM-DD" | None`, `net.cached_image(url: str) -> bytes`
  - `designer.DesignerError is claude.ClaudeError` (alias), `designer.call_claude(prompt, client=None)` unchanged signature
  - tests: `helpers.block(type_, text="")`, `helpers.FakeClient(content, stop_reason="end_turn")`, `helpers.SequenceClient(replies)`

- [ ] **Step 1: Add the fake clients to `tests/helpers.py`**

Append to `tests/helpers.py` (keep the existing content; add `import json`, `import types` at the top):

```python
def block(type_, text=""):
    return types.SimpleNamespace(type=type_, text=text)


def _message(content, stop_reason="end_turn"):
    return types.SimpleNamespace(content=content, stop_reason=stop_reason, model="claude-opus-5-5",
                                 usage=types.SimpleNamespace(input_tokens=8000, output_tokens=6000,
                                                             cache_read_input_tokens=0,
                                                             cache_creation_input_tokens=0))


class _Stream:
    def __init__(self, msg):
        self.msg = msg

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def get_final_message(self):
        return self.msg


class FakeClient:
    """Stands in for anthropic.Anthropic(): records the request, returns one canned message."""

    def __init__(self, content, stop_reason="end_turn"):
        self.calls = []
        msg = _message(content, stop_reason)

        def stream(**kw):
            self.calls.append(kw)
            return _Stream(msg)

        self.beta = types.SimpleNamespace(messages=types.SimpleNamespace(stream=stream))


class SequenceClient:
    """Fake client answering successive calls from a list. Each reply is a dict (sent as JSON text), a
    callable(request_kwargs) -> dict, or the string "refusal"."""

    def __init__(self, replies):
        self.replies, self.calls = list(replies), []

        def stream(**kw):
            self.calls.append(kw)
            reply = self.replies.pop(0)
            if reply == "refusal":
                return _Stream(_message([block("text", "{}")], "refusal"))
            data = reply(kw) if callable(reply) else reply
            return _Stream(_message([block("text", json.dumps(data))]))

        self.beta = types.SimpleNamespace(messages=types.SimpleNamespace(stream=stream))
```

- [ ] **Step 2: Write the failing tests**

Create `tests/test_claude.py`:

```python
"""pcb.claude (the shared structured-output call) and the net helpers it needs. Fake client: no network, no key."""
import hashlib
import json
import os
import tempfile
import unittest
from unittest import mock

from pcb import claude, designer, net
from tests.helpers import FakeClient, block

SCHEMA = {"type": "object"}


class Call(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def test_image_content_is_sent_and_cached_separately_from_text(self):
        content = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": "AAAA"}},
                   {"type": "text", "text": "hi"}]
        c1 = FakeClient([block("text", '{"a": 1}')])
        out = claude.call("sys", SCHEMA, content, self.dir.name, c1)
        self.assertEqual(c1.calls[0]["messages"][0]["content"], content)
        self.assertEqual((out["result"], out["cached"]), ({"a": 1}, False))
        self.assertTrue(claude.call("sys", SCHEMA, content, self.dir.name, FakeClient([]))["cached"])
        out2 = claude.call("sys", SCHEMA, "hi", self.dir.name, FakeClient([block("text", '{"a": 2}')]))
        self.assertEqual(out2["result"], {"a": 2})

    def test_system_and_schema_change_the_cache_key(self):
        p = claude.cache_path(self.dir.name, "s1", SCHEMA, "x")
        self.assertNotEqual(p, claude.cache_path(self.dir.name, "s2", SCHEMA, "x"))
        self.assertNotEqual(p, claude.cache_path(self.dir.name, "s1", {"type": "array"}, "x"))

    def test_hints_are_added_to_errors(self):
        with self.assertRaises(claude.ClaudeError) as cm:
            claude.call("sys", SCHEMA, "cut", self.dir.name, FakeClient([block("text", "{")], "max_tokens"),
                        cutoff_hint="Try a smaller deck.")
        self.assertIn("cut off (too long). Try a smaller deck.", str(cm.exception))

    def test_call_meta_drops_the_result(self):
        out = claude.call("sys", SCHEMA, "m", self.dir.name, FakeClient([block("text", '{"a": 1}')]))
        self.assertEqual(set(claude.call_meta(out)), {"usage", "cost_usd", "seconds", "cached", "model"})

    def test_designer_cache_key_is_unchanged(self):
        # data/cache/designer entries written before the move must still be hits.
        old = hashlib.sha256((designer.MODEL + designer.EFFORT + designer.SYSTEM
                              + json.dumps(designer.SCHEMA, sort_keys=True) + "p").encode()).hexdigest()
        self.assertEqual(os.path.basename(designer._cache_path("p")), old[:32] + ".json")
        self.assertIs(designer.DesignerError, claude.ClaudeError)


class Net(unittest.TestCase):
    def test_cached_image_only_proxies_scryfall(self):
        with self.assertRaises(ValueError):
            net.cached_image("https://example.com/x.jpg")

    def test_cached_at_reports_the_fetch_date(self):
        url = "https://json.edhrec.com/pages/commanders/x.json"
        with tempfile.TemporaryDirectory() as d, mock.patch.object(net, "CACHE", d):
            self.assertIsNone(net.cached_at(url))
            path = net.cache_file(url)
            os.makedirs(os.path.dirname(path))
            with open(path, "w") as f:
                f.write("{}")
            self.assertRegex(net.cached_at(url), r"^\d{4}-\d{2}-\d{2}$")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 3: Run it and confirm it fails**

Run: `.venv/bin/python -m unittest tests.test_claude -v`
Expected: ERROR, `ImportError: cannot import name 'claude' from 'pcb'`.

- [ ] **Step 4: Create `pcb/claude.py`**

Move the bodies of `designer.cost_usd`, `designer.parse_result` and `designer.call_claude` here, generalized:

```python
"""One structured-output Claude call with an on-disk cache, shared by the designer and Design mode.

call() sends a system prompt and user content (a string, or a list of content blocks such as an image plus text) to
Opus with adaptive thinking and a JSON schema. It survives a server-side model fallback, caches the answer under a
hash of everything that shapes it, and reports usage and cost. Failures raise ClaudeError with a message that is safe
to show in the UI.
"""
import hashlib
import json
import os
import time

MODEL = "claude-opus-5-5"
EFFORT = "high"
PRICE_PER_MTOK = {"input": 4.00, "output": 20.00, "cache_read": 0.20, "cache_write": 5.00}


class ClaudeError(Exception):
    """A Claude failure with a message that is safe and useful to show in the UI."""


def cache_path(cache_dir, system, schema, content):
    """String prompts hash exactly as the designer always did, so its existing cache entries stay valid."""
    body = content if isinstance(content, str) else json.dumps(content, sort_keys=True)
    key = hashlib.sha256((MODEL + EFFORT + system + json.dumps(schema, sort_keys=True) + body).encode()).hexdigest()
    return os.path.join(cache_dir, key[:32] + ".json")


def cost_usd(usage):
    return round((usage.get("input_tokens", 0) * PRICE_PER_MTOK["input"]
                  + usage.get("output_tokens", 0) * PRICE_PER_MTOK["output"]
                  + usage.get("cache_read_input_tokens", 0) * PRICE_PER_MTOK["cache_read"]
                  + usage.get("cache_creation_input_tokens", 0) * PRICE_PER_MTOK["cache_write"]) / 1e6, 4)


def call_meta(out):
    """The bookkeeping part of a call() result, for reports."""
    return {k: out.get(k) for k in ("usage", "cost_usd", "seconds", "cached", "model")}


def call(system, schema, content, cache_dir, client=None, refusal_hint="", cutoff_hint=""):
    """One structured-output call. Returns {"result", "usage", "cost_usd", "seconds", "cached", "model"}."""
    path = cache_path(cache_dir, system, schema, content)
    if os.path.exists(path):
        try:
            with open(path) as f:
                out = json.load(f)
            out["cached"] = True
            return out
        except (OSError, ValueError):
            pass  # unreadable cache entry: treat as a miss and overwrite it
    import anthropic
    client = client or anthropic.Anthropic(max_retries=2)
    t0 = time.time()
    try:
        with client.beta.messages.stream(
                model=MODEL,
                max_tokens=64000,
                system=system,
                messages=[{"role": "user", "content": content}],
                thinking={"type": "adaptive"},
                output_config={"effort": EFFORT, "format": {"type": "json_schema", "schema": schema}},
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
        ) as stream:
            msg = stream.get_final_message()
    except anthropic.AuthenticationError:
        raise ClaudeError("Anthropic rejected the API key. Check ANTHROPIC_API_KEY in .env and restart the app.")
    except anthropic.PermissionDeniedError as e:
        raise ClaudeError("This API key can't use %s: %s" % (MODEL, e.message))
    except anthropic.RateLimitError:
        raise ClaudeError("Rate limited by the Anthropic API. Try again in a minute.")
    except anthropic.APIStatusError as e:
        raise ClaudeError("Anthropic API error %s: %s" % (e.status_code, e.message))
    except anthropic.APIConnectionError:
        raise ClaudeError("Couldn't reach the Anthropic API. Check the internet connection.")
    if msg.stop_reason == "refusal":
        raise ClaudeError(("Claude declined this request. " + refusal_hint).strip())
    if msg.stop_reason == "max_tokens":
        raise ClaudeError(("Claude's answer was cut off (too long). " + cutoff_hint).strip())
    result = parse_result(msg.content)
    if result is None:
        raise ClaudeError("Claude's answer wasn't valid JSON; try again.")
    u = msg.usage
    usage = {k: getattr(u, k, 0) or 0 for k in ("input_tokens", "output_tokens", "cache_read_input_tokens",
                                                 "cache_creation_input_tokens")}
    out = {"result": result, "usage": usage, "cost_usd": cost_usd(usage), "seconds": round(time.time() - t0, 1),
           "model": msg.model}
    os.makedirs(cache_dir, exist_ok=True)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w") as f:
        json.dump(out, f)
    os.replace(tmp, path)  # atomic: a crash never leaves a half-written cache entry
    out["cached"] = False
    return out


def parse_result(content):
    """The JSON answer from a response's content blocks.

    After a server-side fallback the content holds the first model's partial text, a `fallback` block, then the
    fallback model's text: either a fresh answer or a continuation of the partial one. Try the text after the last
    fallback first, then everything joined."""
    blocks = list(content)
    last_fb = max((i for i, b in enumerate(blocks) if b.type == "fallback"), default=-1)
    after = "".join(b.text for b in blocks[last_fb + 1:] if b.type == "text")
    joined = "".join(b.text for b in blocks if b.type == "text")
    for text in (after, joined):
        try:
            return json.loads(text)
        except ValueError:
            continue
    return None
```

- [ ] **Step 5: Make `pcb/designer.py` delegate**

In `pcb/designer.py`:
- Replace `import hashlib`, `import time` and the constants block (`MODEL`, `EFFORT`, `PRICE_PER_MTOK`) and the `class DesignerError` with:

```python
import json
import os

from . import builder, claude, creative, net, roles

MODEL, EFFORT, PRICE_PER_MTOK = claude.MODEL, claude.EFFORT, claude.PRICE_PER_MTOK
CACHE_DIR = os.path.join(net.CACHE, "designer")
LEVERS = ["enable", "grow", "cash_in", "second_axis", "legendary", "flavor"]
DesignerError = claude.ClaudeError  # kept: app.py and tests catch designer.DesignerError
cost_usd = claude.cost_usd
parse_result = claude.parse_result
```

  (Keep `json` only if something else in designer.py still uses it after the move: `grep -n "json\." pcb/designer.py`.
  `build_prompt` doesn't. If nothing does, drop the import.)
- Replace the bodies of `_cache_path`, `cost_usd`, `call_claude`, `parse_result` (the whole "calling Claude" section)
  with:

```python
# ------------------------------------------------------------------------------------------ calling Claude
def _cache_path(prompt):
    return claude.cache_path(CACHE_DIR, SYSTEM, SCHEMA, prompt)


def call_claude(prompt, client=None):
    """One structured-output call. Returns {"result", "usage", "cost_usd", "seconds", "cached", "model"}."""
    return claude.call(SYSTEM, SCHEMA, prompt, CACHE_DIR, client,
                       refusal_hint="The deck stays as the builder made it.",
                       cutoff_hint="Try again with a lower creativity level.")
```

`CACHE_DIR` is read at call time, so `mock.patch.object(designer, "CACHE_DIR", ...)` in `tests/test_designer.py`
keeps working.

- [ ] **Step 6: Add the helpers to `pcb/net.py`**

Add `import threading` to the imports. Add below `DB_PATH`:

```python
IMG_CACHE = os.path.join(CACHE, "img")
IMG_HOST = "cards.scryfall.io"
```

Add above `get_json`:

```python
def cache_file(url):
    """Where get_json caches a URL (query string included)."""
    key = hashlib.sha1(url.encode()).hexdigest()
    return os.path.join(CACHE, key[:2], key + ".json")


def cached_at(url):
    """Date (YYYY-MM-DD) the cached copy of a get_json URL was fetched, or None if it isn't cached."""
    path = cache_file(url)
    if not os.path.exists(path):
        return None
    return time.strftime("%Y-%m-%d", time.localtime(os.path.getmtime(path)))
```

In `get_json`, replace the two lines `key = hashlib.sha1(url.encode()).hexdigest()` /
`path = os.path.join(CACHE, key[:2], key + ".json")` with `path = cache_file(url)`.

Add at the end of the file (moved verbatim from `app.py`, using the module's own names):

```python
def cached_image(url):
    """Bytes of a Scryfall card image, cached on disk (the CDN can take seconds per card when cold)."""
    if urllib.parse.urlparse(url).netloc != IMG_HOST:
        raise ValueError("images are only proxied from " + IMG_HOST)
    path = os.path.join(IMG_CACHE, hashlib.sha1(url.encode()).hexdigest() + ".jpg")
    if os.path.exists(path):
        with open(path, "rb") as f:
            return f.read()
    req = urllib.request.Request(url, headers={"User-Agent": HEADERS["User-Agent"]})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
    os.makedirs(IMG_CACHE, exist_ok=True)
    tmp = path + ".%d.tmp" % threading.get_ident()
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)
    return data
```

- [ ] **Step 7: Point `app.py` at the moved function**

In `app.py`, delete the `IMG_CACHE = ...`, `IMG_HOST = ...` lines and the whole `def cached_image(url): ...`
function. Right after `PREFETCH = concurrent.futures.ThreadPoolExecutor(max_workers=8)` add:

```python
cached_image = net.cached_image
```

Then run `grep -n "hashlib\|urllib.request" app.py`. If nothing else uses `hashlib` or `urllib.request`, remove those
imports.

- [ ] **Step 8: Run the new tests and the full gate**

Run: `.venv/bin/python -m unittest tests.test_claude -v`
Expected: all 7 tests PASS.
Run: `.venv/bin/python -m unittest discover -s tests -t .`
Expected: OK (61 tests). `tests/test_designer.py` passes unchanged.

- [ ] **Step 9: Commit**

```bash
git add pcb/claude.py pcb/designer.py pcb/net.py app.py tests/helpers.py tests/test_claude.py
git commit -m "Share one Claude call module; move the image cache into pcb.net

Design mode needs three structured-output calls with the same caching, fallback
and error handling as the designer, plus commander art outside the web app.
The designer's cache key is unchanged, so existing cached designs still hit.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: Identity stage (`pcb/identity.py`)

Claude call 1. Builds the prompt (commander text, engine read, EDHREC themes, art image, draw signal), defines the
schema, and normalizes the answer (job ids, counts, query limits).

**Files:**
- Create: `pcb/identity.py`
- Modify: `tests/helpers.py` (add `FAKE_IDENTITY`)
- Test: `tests/test_identity.py`

**Interfaces:**
- Consumes: `claude.call`, `claude.call_meta` (Task 1); `engine.read_engine(info)["summary"]` → `{"trigger", "scaling", "payoff"}` (values may be None); `builder.BRACKET_NAMES`.
- Produces:
  - `identity.SCHEMA`, `identity.SYSTEM`, `identity.CACHE_DIR = net.CACHE/design`, `identity.LABELS`, `identity.MAX_QUERIES = 12`, `identity.MAX_JOBS = 8`
  - `identity.parse_signal(signal: str | None) -> (kind, theme)` with kind in `ability|art|lore|theme|none`
  - `identity.build_content(info, bracket=2, max_price=25.0, signal=None, art=None, flavor_text="") -> list[content block]`
  - `identity.normalize(result: dict) -> dict` (same shape; `jobs` cleaned: `{"id","name","description","min","max"}`; `queries` ≤12, each `{"job","pipeline","why","filter"}`, unknown job → `""`)
  - `identity.interpret(info, bracket=2, max_price=25.0, signal=None, art=None, flavor_text="", client=None, cache_dir=None) -> {"identity": dict, "call": call_meta, "limitations": [str]}`
  - Identity dict shape (used by every later task): `{"brief": {"mechanical_thesis", "verbs", "enablers", "payoffs", "resource_loop", "secondary_themes", "tone": [claim], "lore": [claim], "interpretation": claim, "risks"}, "directions": {"A", "B", "C": {"summary", "packages", "checks"}, "chosen": "C"|"C-light", "why"}, "jobs": [...], "queries": [...]}` where `claim = {"claim", "label"}`.

- [ ] **Step 1: Add the fixture to `tests/helpers.py`**

```python
def _direction(summary, packages):
    checks = {k: {"ok": True, "note": "fine"} for k in ("uses_abilities", "pool_support", "distinctive",
                                                        "gameplay_expression", "restrictions", "consistency")}
    return {"summary": summary, "packages": packages, "checks": checks}


FAKE_IDENTITY = {
    "brief": {
        "mechanical_thesis": "Rogues that connect mill a card per damage and draw when a creature is milled.",
        "verbs": ["attack", "connect", "mill"], "enablers": ["evasive Rogues"], "payoffs": ["mill per damage"],
        "resource_loop": "Damage becomes mill, milled creatures become cards.",
        "secondary_themes": ["ninjutsu", "equipment"],
        "tone": [{"claim": "A vampire thief looting ruins.", "label": "interpretation"}],
        "lore": [{"claim": "Anowon is a Zendikari vampire scholar.", "label": "model-recall"}],
        "interpretation": {"claim": "A heist crew that robs the opponent's library.", "label": "interpretation"},
        "risks": ["Ground blockers stop unevasive Rogues."],
    },
    "directions": {"A": _direction("Evasive Rogues and mill payoffs.", ["evasion", "mill"]),
                   "B": _direction("A thieves' guild stealing from libraries.", ["Rogues", "theft"]),
                   "C": _direction("Evasive Rogues that steal while they mill.", ["Rogues", "evasion", "theft"]),
                   "chosen": "C", "why": "Keeps the engine, adds theft."},
    "jobs": [{"id": "rogue_bodies", "name": "Rogue bodies", "description": "Rogues to carry the trigger",
              "min": 10, "max": 16},
             {"id": "evasion", "name": "Evasion", "description": "ways to connect", "min": 4, "max": 8},
             {"id": "mill_payoffs", "name": "Mill payoffs", "description": "cards that use milling", "min": 3,
              "max": 6}],
    "queries": [{"job": "evasion", "pipeline": "interaction", "why": "unblockable Rogues",
                 "filter": {"oracle": "can't be blocked", "type": "Rogue"}},
                {"job": "rogue_bodies", "pipeline": "alternative", "why": "Rogues that draw",
                 "filter": {"oracle": "draw a card", "type": "Rogue"}},
                {"job": "", "pipeline": "flavor", "why": "thieves", "filter": {"name": "thief|burglar|ruin"}}],
}
```

- [ ] **Step 2: Write the failing tests**

Create `tests/test_identity.py`:

```python
"""Identity stage: prompt, schema answer and normalization. Fake client: no network, no key, no cost."""
import copy
import json
import tempfile
import unittest
from unittest import mock

from pcb import builder, identity
from tests import helpers
from tests.helpers import FakeClient, block


class Prompt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info = builder.analyze_commander(helpers.cdb(), "Anowon, the Ruin Thief")

    def test_content_has_art_rules_text_flavor_and_signal(self):
        content = identity.build_content(self.info, 2, 25.0, signal="art", art=b"\xff\xd8jpeg",
                                         flavor_text="Ruins whisper.")
        self.assertEqual([b["type"] for b in content], ["image", "text"])
        self.assertEqual(content[0]["source"]["media_type"], "image/jpeg")
        text = content[1]["text"]
        self.assertIn("Rogues you control deal combat damage", text)
        self.assertIn("Ruins whisper.", text)
        self.assertIn(identity.SIGNAL_TEXT["art"], text)
        self.assertIn("Bracket 2", text)

    def test_no_art_means_text_only(self):
        content = identity.build_content(self.info)
        self.assertEqual([b["type"] for b in content], ["text"])
        self.assertIn("art isn't available", content[0]["text"])

    def test_parse_signal(self):
        cases = {"art": ("art", ""), "theme:Dragons": ("theme", "Dragons"), "theme:": ("none", ""),
                 "bogus": ("none", ""), None: ("none", "")}
        for raw, want in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(identity.parse_signal(raw), want)


class Normalize(unittest.TestCase):
    def test_jobs_and_queries_are_cleaned(self):
        raw = copy.deepcopy(helpers.FAKE_IDENTITY)
        raw["jobs"] = ([{"id": "Food Makers!", "name": "Food makers", "description": "d", "min": 12, "max": 8},
                        {"id": "food_makers", "name": "dupe", "description": "d", "min": 1, "max": 2}]
                       + [{"id": "j%d" % i, "name": "J", "description": "d", "min": 1, "max": 99} for i in range(10)])
        raw["queries"] = [{"job": "Food Makers!", "pipeline": "flavor", "why": "w", "filter": {"name": "x"}}] * 14
        out = identity.normalize(raw)
        self.assertEqual(out["jobs"][0], {"id": "food_makers", "name": "Food makers", "description": "d",
                                          "min": 12, "max": 12})
        self.assertEqual(len(out["jobs"]), identity.MAX_JOBS)
        self.assertEqual(out["jobs"][1]["max"], 30)
        self.assertEqual(len(out["queries"]), identity.MAX_QUERIES)
        self.assertEqual(out["queries"][0]["job"], "food_makers")

    def test_query_with_unknown_job_keeps_running(self):
        out = identity.normalize(helpers.FAKE_IDENTITY)
        self.assertEqual(out["queries"][2]["job"], "")
        self.assertEqual(len(out["queries"]), 3)


class Interpret(unittest.TestCase):
    def test_call_shape_and_missing_art_limitation(self):
        info = builder.analyze_commander(helpers.cdb(), "Anowon, the Ruin Thief")
        client = FakeClient([block("text", json.dumps(helpers.FAKE_IDENTITY))])
        with tempfile.TemporaryDirectory() as d:
            out = identity.interpret(info, 2, 25.0, client=client, cache_dir=d)
        self.assertEqual(out["identity"]["directions"]["chosen"], "C")
        self.assertEqual(client.calls[0]["output_config"]["format"]["schema"], identity.SCHEMA)
        self.assertEqual(client.calls[0]["system"], identity.SYSTEM)
        self.assertTrue(any("art" in x for x in out["limitations"]))
        self.assertFalse(out["call"]["cached"])

    def test_with_art_no_limitation(self):
        info = builder.analyze_commander(helpers.cdb(), "Anowon, the Ruin Thief")
        client = FakeClient([block("text", json.dumps(helpers.FAKE_IDENTITY))])
        with tempfile.TemporaryDirectory() as d:
            out = identity.interpret(info, art=b"jpeg", client=client, cache_dir=d)
        self.assertEqual(out["limitations"], [])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 3: Run and confirm failure**

Run: `.venv/bin/python -m unittest tests.test_identity -v`
Expected: ERROR, `ImportError: cannot import name 'identity'`.

- [ ] **Step 4: Implement `pcb/identity.py`**

```python
"""Step 1 of Design mode: read the commander as a designer would, before looking at any card.

One Claude call returns the Commander Identity Brief (mechanics, tone, lore, risks), three design directions (proven
engine / thematic / hybrid, the hybrid chosen unless its theme lacks support), the theme jobs the deck must staff, and
card-pool queries that pcb.discover runs on the local database. Every tone/lore claim carries a label: card-data
(printed on the card or in data we gave), model-recall (Claude's memory, unverified) or interpretation.
"""
import base64
import os
import re

from . import builder, claude, engine, net

CACHE_DIR = os.path.join(net.CACHE, "design")
LABELS = ["card-data", "model-recall", "interpretation"]
PIPELINES = ["interaction", "alternative", "flavor"]
CHECK_KEYS = ["uses_abilities", "pool_support", "distinctive", "gameplay_expression", "restrictions", "consistency"]
MAX_JOBS = 8
MAX_QUERIES = 12
MAX_COUNT = 30

SIGNAL_TEXT = {
    "ability": "The player is drawn to its ability.",
    "art": "The player is drawn to its art and overall vibe.",
    "lore": "The player is drawn to its character and lore.",
    "theme": "The player wants this theme: %s",
    "none": "The player gave no preference: choose a balanced direction.",
}

SYSTEM = """You are the creative lead on a Commander deck. Before anyone looks for cards, you read the commander \
and decide what the deck is about. A scorer and a curator will work from your jobs and your queries.

Work in this order.
1. Brief. What the commander rewards and enables (mechanical thesis), the verbs a player repeats, what starts the \
engine (enablers), what rewards it (payoffs), how resources circulate, natural secondary themes, and risks \
(dependencies, rules traps, play patterns that undermine it). Then identity: tone (the first impression from name, art \
and presentation), lore, and one creative interpretation of how card choices could express this commander.
Label every tone, lore and interpretation claim: "card-data" = printed on the card or in the data given to you (rules \
text, type line, set, flavor text); "model-recall" = from your own memory of Magic's story (it may be wrong; say only \
what you're confident of); "interpretation" = your reading. When you see the commander's art, describe only what is \
visibly there and label readings of mood as interpretation. Not every commander needs a story theme; some identities \
are mainly mechanical.
2. Three directions. A: the proven, well-supported way to make the ability productive. B: a distinctive experience \
suggested by the abilities, look or character. C: the hybrid that keeps A's engine and adds a selected group of cards \
that carry B. Answer the six checks for each. Choose "C"; choose "C-light" when B lacks card support, so the theme is \
lighter instead of forced.
3. Theme jobs: 4-8 jobs the deck's theme cards must do, each with a target count range; together roughly 25-35 cards \
(a card can do two jobs). Name jobs by function ("Food makers", "sacrifice outlets", "payoffs for counters"), not by \
card names. Ramp, card draw, removal, board wipes and protection are handled separately: no jobs for them.
4. Card-pool queries: up to 12 searches a program runs on every legal card. filter fields are case-insensitive \
Python regexes: oracle (rules text), type (type line), name, flavor (flavor text), plus cmc_max. pipeline \
"interaction" = cards whose exact wording interacts unusually well with this commander's wording; "alternative" = \
cards that do a skeleton role (ramp, draw, removal, protection) while also serving the theme; "flavor" = cards that \
express the identity through name, type, flavor text or behaviour. Keep each regex under 200 characters and specific \
enough to match tens of cards, not thousands.

When the player says what draws them to this commander, shift emphasis: ability -> mechanical interactions and \
unusual readings of the text; art -> visual and tonal identity and mechanically expressive cards; lore -> story \
connections (labelled honestly); a theme -> a creative constraint that still keeps the commander's engine.

Plain, specific language. No hype."""

_STR_LIST = {"type": "array", "items": {"type": "string"}}
_CLAIM = {"type": "object", "properties": {"claim": {"type": "string"}, "label": {"type": "string", "enum": LABELS}},
          "required": ["claim", "label"], "additionalProperties": False}
_CHECK = {"type": "object", "properties": {"ok": {"type": "boolean"}, "note": {"type": "string"}},
          "required": ["ok", "note"], "additionalProperties": False}
_DIRECTION = {"type": "object", "properties": {
    "summary": {"type": "string"}, "packages": _STR_LIST,
    "checks": {"type": "object", "properties": {k: _CHECK for k in CHECK_KEYS}, "required": CHECK_KEYS,
               "additionalProperties": False}},
    "required": ["summary", "packages", "checks"], "additionalProperties": False}
_BRIEF_KEYS = ["mechanical_thesis", "verbs", "enablers", "payoffs", "resource_loop", "secondary_themes", "tone", "lore",
               "interpretation", "risks"]
SCHEMA = {
    "type": "object",
    "properties": {
        "brief": {"type": "object", "properties": {
            "mechanical_thesis": {"type": "string"}, "verbs": _STR_LIST, "enablers": _STR_LIST, "payoffs": _STR_LIST,
            "resource_loop": {"type": "string"}, "secondary_themes": _STR_LIST,
            "tone": {"type": "array", "items": _CLAIM}, "lore": {"type": "array", "items": _CLAIM},
            "interpretation": _CLAIM, "risks": _STR_LIST},
            "required": _BRIEF_KEYS, "additionalProperties": False},
        "directions": {"type": "object", "properties": {
            "A": _DIRECTION, "B": _DIRECTION, "C": _DIRECTION,
            "chosen": {"type": "string", "enum": ["C", "C-light"]}, "why": {"type": "string"}},
            "required": ["A", "B", "C", "chosen", "why"], "additionalProperties": False},
        "jobs": {"type": "array", "items": {"type": "object", "properties": {
            "id": {"type": "string"}, "name": {"type": "string"}, "description": {"type": "string"},
            "min": {"type": "integer"}, "max": {"type": "integer"}},
            "required": ["id", "name", "description", "min", "max"], "additionalProperties": False}},
        "queries": {"type": "array", "items": {"type": "object", "properties": {
            "job": {"type": "string"}, "pipeline": {"type": "string", "enum": PIPELINES}, "why": {"type": "string"},
            "filter": {"type": "object", "properties": {
                "oracle": {"type": "string"}, "type": {"type": "string"}, "name": {"type": "string"},
                "flavor": {"type": "string"}, "cmc_max": {"type": "integer"}},
                "additionalProperties": False}},
            "required": ["job", "pipeline", "why", "filter"], "additionalProperties": False}},
    },
    "required": ["brief", "directions", "jobs", "queries"],
    "additionalProperties": False,
}


def parse_signal(signal):
    """'art' -> ('art', ''); 'theme:Dragons' -> ('theme', 'Dragons'); anything else -> ('none', '')."""
    s = (signal or "").strip()
    if s.startswith("theme:"):
        theme = s.split(":", 1)[1].strip()
        return ("theme", theme) if theme else ("none", "")
    return (s, "") if s in ("ability", "art", "lore") else ("none", "")


def build_content(info, bracket=2, max_price=25.0, signal=None, art=None, flavor_text=""):
    kind, theme = parse_signal(signal)
    eng = engine.read_engine(info)["summary"]
    lines = ["# Commander"]
    for c in (info["card"], info.get("partner")):
        if c:
            lines.append("%s %s | %s | %s" % (c["name"], c.get("mana_cost") or "", c.get("type_line") or "",
                                              " ".join((c.get("oracle_text") or "").split())))
            lines.append("Set: %s. Released %s." % (c.get("set_code"), c.get("released_at")))
    if flavor_text:
        lines.append("Flavor text: " + flavor_text)
    lines.append("Color identity: %s." % (info["color_identity"] or "colorless"))
    lines.append("\n# A rules-based read of the engine (improve on it)")
    lines.append("Trigger: %s. Scales with: %s. Payoff: %s." % (eng.get("trigger") or "?", eng.get("scaling") or "?",
                                                                eng.get("payoff") or "?"))
    themes = info.get("themes") or []
    lines.append("\n# EDHREC themes players build (decks)")
    lines.append(", ".join("%s (%d)" % (t["name"], t["decks"]) for t in themes) if themes
                 else "No EDHREC data for this commander.")
    lines.append("\n# Constraints\nBracket %d (%s). Price cap: %s per card." % (
        bracket, builder.BRACKET_NAMES[bracket], "$%.0f" % max_price if max_price else "none"))
    lines.append("\n# The player\n" + (SIGNAL_TEXT["theme"] % theme if kind == "theme" else SIGNAL_TEXT[kind]))
    lines.append("\n" + ("The image above is the commander's art." if art else "The commander's art isn't available."))
    lines.append("Write the brief, the three directions, the theme jobs and the queries.")
    content = []
    if art:
        content.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                                    "data": base64.b64encode(art).decode()}})
    content.append({"type": "text", "text": "\n".join(lines)})
    return content


def _slug(s):
    return re.sub(r"[^a-z0-9]+", "_", (s or "").lower()).strip("_")[:40] or "job"


def _count(v):
    try:
        return max(0, min(MAX_COUNT, int(v)))
    except (TypeError, ValueError):
        return 0


def normalize(result):
    """Clean job ids and counts, cap jobs and queries. Queries naming an unknown job still run (job "")."""
    out = dict(result)
    jobs, seen = [], set()
    for j in result.get("jobs") or []:
        jid = _slug(j.get("id") or j.get("name"))
        if jid in seen:
            continue
        seen.add(jid)
        lo = _count(j.get("min"))
        jobs.append({"id": jid, "name": j.get("name") or jid, "description": j.get("description") or "",
                     "min": lo, "max": max(lo, _count(j.get("max")))})
        if len(jobs) == MAX_JOBS:
            break
    known = {j["id"] for j in jobs}
    out["jobs"] = jobs
    out["queries"] = [dict(q, job=_slug(q.get("job")) if _slug(q.get("job")) in known else "",
                           filter=q.get("filter") or {})
                      for q in (result.get("queries") or [])[:MAX_QUERIES]]
    return out


def interpret(info, bracket=2, max_price=25.0, signal=None, art=None, flavor_text="", client=None, cache_dir=None):
    content = build_content(info, bracket, max_price, signal, art, flavor_text)
    call = claude.call(SYSTEM, SCHEMA, content, cache_dir or CACHE_DIR, client, cutoff_hint="Try again.")
    limitations = [] if art else ["The commander's art couldn't be loaded, so tone claims rest on its name and text."]
    return {"identity": normalize(call["result"]), "call": claude.call_meta(call), "limitations": limitations}
```

Note: `_slug("")` returns `"job"`; in `normalize` an empty query job slugs to `"job"`, which is not a known id unless
a job is literally named "job". That case is harmless (the query still runs).

- [ ] **Step 5: Run the tests**

Run: `.venv/bin/python -m unittest tests.test_identity -v`
Expected: all PASS. If `"Rogues you control deal combat damage"` isn't in the text, print
`helpers.card("Anowon, the Ruin Thief")["oracle_text"]` and use a phrase that is actually on the card.

- [ ] **Step 6: Gate and commit**

Run: `.venv/bin/python -m unittest discover -s tests -t .` → OK.

```bash
git add pcb/identity.py tests/helpers.py tests/test_identity.py
git commit -m "Add Design mode's identity stage

One Claude call reads the commander (rules text, art, EDHREC themes, the
player's draw) into an identity brief with labelled claims, three directions,
theme jobs and card-pool queries.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 3: Discovery stage (`pcb/discover.py`)

Pure code. Six pipelines, provenance, quotas, round-robin cap, failures logged as limitations.

**Files:**
- Create: `pcb/discover.py`
- Test: `tests/test_discover.py`

**Interfaces:**
- Consumes: `builder.candidate_pool`, `builder.card_allowed`, `cdb.roles`, `edhrec.commander_page(slug, variant)`, identity dict from Task 2.
- Produces:
  - `discover.FlavorIndex(path=ARTS_DB)` with `.available: bool`, `.flavor_text(oracle_id) -> str`, `.family_members(set_code) -> set[oracle_id]`
  - `discover.compile_filter(f: dict) -> (filt | None, error | None)`, `discover.matches(card, filt, flavor) -> bool`
  - `discover.new_entry(cdb, card) -> entry` (same keys as `candidate_pool` entries, EDHREC fields zero, `score` 0.0)
  - `discover.merge(lists: {pipeline: [(entry, detail)]}, cap=CAP) -> [entry + "pipelines"]`
  - `discover.discover(cdb, model, info, brief, bracket=2, max_price=25.0, flavor=None, base_pool=None, fetch_theme=None) -> {"candidates": [entry], "limitations": [str], "base_pool": [entry], "counts": {pipeline: int}}`
  - Each candidate entry has `pipelines: [{"pipeline": "A".."F", "name": "proven"|..., "detail": str}]`.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_discover.py`:

```python
"""Discovery stage: six pipelines, provenance, quotas, eligibility, logged failures. Offline."""
import copy
import unittest

from pcb import builder, discover, roles
from tests import helpers

NO_ARTS = "/nonexistent/arts.db"


def no_theme(slug, variant):
    return None


class Discover(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cdb, model = helpers.cdb(), helpers.model()
        cls.info = builder.analyze_commander(cdb, "Anowon, the Ruin Thief")
        cls.base = builder.candidate_pool(cdb, model, cls.info, None, 2, 25.0)
        cls.flavor = discover.FlavorIndex(NO_ARTS)
        cls.out = cls.run_with(helpers.FAKE_IDENTITY)

    @classmethod
    def run_with(cls, brief, **kw):
        kw.setdefault("fetch_theme", no_theme)
        return discover.discover(helpers.cdb(), helpers.model(), cls.info, brief, 2, 25.0, cls.flavor,
                                 base_pool=cls.base, **kw)

    def test_candidates_are_eligible_unique_nonland_with_provenance(self):
        cands = self.out["candidates"]
        self.assertLessEqual(len(cands), discover.CAP)
        self.assertEqual(len({e["name"] for e in cands}), len(cands))
        for e in cands:
            with self.subTest(card=e["name"]):
                self.assertTrue(builder.card_allowed(helpers.cdb(), e["card"], self.info, 2, 25.0))
                self.assertFalse(roles.is_land(e["card"]))
                self.assertTrue(e["pipelines"])
                self.assertTrue(set(e["card"]["color_identity"] or "") <= set("UB"))

    def test_every_pipeline_with_input_contributes(self):
        found = {p["pipeline"] for e in self.out["candidates"] for p in e["pipelines"]}
        self.assertTrue({"A", "B", "D", "E", "F"} <= found, found)

    def test_interaction_query_hits_match_the_query(self):
        d = [e for e in self.out["candidates"] if any(p["pipeline"] == "D" for p in e["pipelines"])]
        self.assertTrue(d)
        for e in d:
            self.assertRegex(e["card"]["oracle_text"], "(?i)can't be blocked")
            self.assertRegex(e["card"]["type_line"], "(?i)Rogue")

    def test_role_alternatives_cover_each_role(self):
        e_cards = [e for e in self.out["candidates"] if any(p["pipeline"] == "E" for p in e["pipelines"])]
        for role in ("ramp", "draw", "removal"):
            self.assertTrue(any(role in e["roles"] for e in e_cards), role)

    def test_bad_regexes_are_skipped_and_logged(self):
        brief = copy.deepcopy(helpers.FAKE_IDENTITY)
        brief["queries"] = [{"job": "", "pipeline": "interaction", "why": "broken", "filter": {"oracle": "("}},
                            {"job": "", "pipeline": "interaction", "why": "long", "filter": {"oracle": "a" * 201}},
                            {"job": "", "pipeline": "interaction", "why": "empty", "filter": {}}]
        out = self.run_with(brief)
        text = " ".join(out["limitations"])
        self.assertIn("doesn't compile", text)
        self.assertIn("over 200", text)
        self.assertIn("no regex", text)

    def test_broad_query_is_capped_per_query(self):
        brief = copy.deepcopy(helpers.FAKE_IDENTITY)
        brief["queries"] = [{"job": "", "pipeline": "interaction", "why": "everything", "filter": {"oracle": "."}}]
        out = self.run_with(brief)
        self.assertLessEqual(out["counts"]["D"], discover.PER_QUERY)

    def test_flavor_query_without_arts_db_is_logged(self):
        brief = copy.deepcopy(helpers.FAKE_IDENTITY)
        brief["queries"] = [{"job": "", "pipeline": "flavor", "why": "quotes", "filter": {"flavor": "ruin"}}]
        out = self.run_with(brief)
        self.assertTrue(any("arts.db" in x for x in out["limitations"]))

    def test_theme_pages_feed_pipeline_c_and_respect_color(self):
        info = dict(self.info, themes=[{"slug": "rogues", "name": "Rogues", "decks": 100}])
        page = {"cards": {"Lightning Bolt": {"name": "Lightning Bolt", "inclusion": 0.9},
                          "Thieves' Guild Enforcer": {"name": "Thieves' Guild Enforcer", "inclusion": 0.5}}}
        out = discover.discover(helpers.cdb(), helpers.model(), info, helpers.FAKE_IDENTITY, 2, 25.0, self.flavor,
                                base_pool=self.base, fetch_theme=lambda slug, t: page)
        c = {e["name"] for e in out["candidates"] if any(p["pipeline"] == "C" for p in e["pipelines"])}
        self.assertIn("Thieves' Guild Enforcer", c)
        self.assertNotIn("Lightning Bolt", c)

    def test_failed_theme_page_is_logged(self):
        info = dict(self.info, themes=[{"slug": "rogues", "name": "Rogues", "decks": 100}])
        out = discover.discover(helpers.cdb(), helpers.model(), info, helpers.FAKE_IDENTITY, 2, 25.0, self.flavor,
                                base_pool=self.base, fetch_theme=no_theme)
        self.assertTrue(any("didn't load" in x for x in out["limitations"]))


class Merge(unittest.TestCase):
    def test_round_robin_gives_every_pipeline_a_share(self):
        lists = {"A": [({"name": "a%d" % i}, "") for i in range(100)],
                 "D": [({"name": "d%d" % i}, "") for i in range(300)],
                 "F": [({"name": "f%d" % i}, "") for i in range(5)]}
        out = discover.merge(lists, cap=60)
        names = [e["name"] for e in out]
        self.assertEqual(len(names), 60)
        self.assertEqual(sum(n.startswith("f") for n in names), 5)
        self.assertGreaterEqual(sum(n.startswith("a") for n in names), 27)
        self.assertGreaterEqual(sum(n.startswith("d") for n in names), 27)

    def test_provenance_keeps_every_pipeline(self):
        card = {"name": "X"}
        out = discover.merge({"A": [(card, "in 40% of decks")], "F": [(card, "flavor")]})
        self.assertEqual([p["pipeline"] for p in out[0]["pipelines"]], ["A", "F"])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run and confirm failure**

Run: `.venv/bin/python -m unittest tests.test_discover -v`
Expected: ERROR, `ImportError: cannot import name 'discover'`.

- [ ] **Step 3: Implement `pcb/discover.py`**

```python
"""Step 2 of Design mode: gather candidates through six independent pipelines so no single source writes the deck.

  A Proven      EDHREC inclusion          D Interaction  Claude's rules-text queries on every legal card
  B Association EDHREC lift               E Alternatives role cards, theme-matching ones (role compressors) first
  C Themes      EDHREC theme subpages     F Flavor       Claude's flavor queries + the commander's set family

Each card remembers every pipeline that found it. EDHREC numbers ride along as evidence for the scorer (pcb.curate);
nothing here produces a score, and edhrec_rank only orders query matches so the most-played come first.
"""
import itertools
import os
import re
import sqlite3

from . import builder, edhrec, net, roles

ARTS_DB = os.path.join(net.DATA, "arts.db")
CAP = 220
PER_QUERY = 15
QUOTA = {"A": 50, "B": 40, "C": 30, "F": 30}
E_ROLES = {"ramp": 12, "draw": 12, "removal": 12, "protection": 6, "wipe": 6}
ORDER = ["A", "B", "C", "D", "E", "F"]
NAMES = {"A": "proven", "B": "association", "C": "theme", "D": "interaction", "E": "alternative", "F": "flavor"}
FIELDS = ("oracle", "type", "name", "flavor")
MAX_REGEX = 200


class FlavorIndex:
    """Flavor text and set families from data/arts.db (scripts/fetch_arts.py); empty but usable without it."""

    def __init__(self, path=ARTS_DB):
        self.available = os.path.exists(path)
        self.flavor, self.family_of_set, self.families = {}, {}, {}
        if not self.available:
            return
        con = sqlite3.connect(path)
        try:
            for oid, text, set_code, fam in con.execute("SELECT oracle_id, flavor_text, set_code, set_family FROM arts"):
                if text:
                    self.flavor.setdefault(oid, set()).add(text)
                if set_code and fam:
                    self.family_of_set[set_code.upper()] = fam.upper()
                    self.families.setdefault(fam.upper(), set()).add(oid)
        finally:
            con.close()

    def flavor_text(self, oid):
        return " / ".join(sorted(self.flavor.get(oid, ())))

    def family_members(self, set_code):
        fam = self.family_of_set.get((set_code or "").upper())
        return self.families.get(fam, set()) if fam else set()


def compile_filter(f):
    """{"oracle": regex, ...} -> (compiled filter, None) or (None, reason it was skipped)."""
    out = {}
    for k in FIELDS:
        pat = (f or {}).get(k)
        if not pat:
            continue
        if len(pat) > MAX_REGEX:
            return None, "%s regex is over %d characters" % (k, MAX_REGEX)
        try:
            out[k] = re.compile(pat, re.I)
        except re.error as e:
            return None, "%s regex doesn't compile (%s)" % (k, e)
    if not out:
        return None, "no regex given"
    cmc = (f or {}).get("cmc_max")
    out["cmc_max"] = cmc if isinstance(cmc, int) else None
    return out, None


def matches(card, filt, flavor):
    if filt.get("cmc_max") is not None and (card.get("cmc") or 0) > filt["cmc_max"]:
        return False
    fields = {"oracle": card.get("oracle_text") or "", "type": card.get("type_line") or "", "name": card["name"],
              "flavor": flavor.flavor_text(card["oracle_id"])}
    return all(rx.search(fields[k]) for k, rx in filt.items() if k in FIELDS)


def new_entry(cdb, card):
    """A pool entry for a card EDHREC never showed us, shaped like builder.candidate_pool's entries."""
    r = cdb.roles(card)
    return {"card": card, "name": card["name"], "bracket_incl": 0.0, "all_incl": 0.0, "theme_incl": 0.0,
            "synergy": 0.0, "theme_synergy": 0.0, "text_match": 0, "why": [], "lift": 0.0, "incl_best": 0.0,
            "roles": r, "primary": roles.primary_role(r), "staple_rate": 0.0, "low_data": False,
            "in_precons": 1 if cdb.precon_appearances.get(card["oracle_id"]) else 0, "score": 0.0}


def _interleave(lists):
    out, seen = [], set()
    for row in itertools.zip_longest(*lists):
        for item in row:
            if item and item[0]["name"] not in seen:
                seen.add(item[0]["name"])
                out.append(item)
    return out


def merge(lists, cap=CAP):
    """Round-robin by rank across pipelines (A1, B1, ... F1, A2, ...) up to the cap, so each gets a fair share.
    Every card keeps every pipeline that found it, even ones whose turn came after the card was taken."""
    prov = {}
    for k in ORDER:
        for e, detail in lists.get(k, []):
            prov.setdefault(e["name"], []).append({"pipeline": k, "name": NAMES[k], "detail": detail})
    out, seen = [], set()
    for row in itertools.zip_longest(*(lists.get(k, []) for k in ORDER)):
        for item in row:
            if item and item[0]["name"] not in seen and len(out) < cap:
                seen.add(item[0]["name"])
                out.append(dict(item[0], pipelines=prov[item[0]["name"]]))
    return out


def _theme_pipeline(info, brief, entry, eligible, fetch_theme, limitations):
    d = (brief.get("directions") or {}).get("C") or {}
    text = " ".join([d.get("summary") or ""] + (d.get("packages") or [])
                    + ((brief.get("brief") or {}).get("secondary_themes") or [])).lower()
    themes = info.get("themes") or []
    picks = [t for t in themes if t["name"].lower() in text or t["slug"].replace("-", " ") in text][:2]
    if not picks:
        if themes:
            limitations.append("No EDHREC theme matched the chosen direction, so the theme pipeline found nothing.")
        return []
    lists = []
    for t in picks:
        page = fetch_theme(info["slug"], t["slug"])
        if not page:
            limitations.append("EDHREC theme page %r didn't load." % t["name"])
            continue
        hits = []
        for v in sorted(page["cards"].values(), key=lambda v: -(v.get("inclusion") or 0)):
            c = eligible(v["name"])
            if c:
                hits.append((entry(c), "%d%% of %s decks" % (round(100 * (v.get("inclusion") or 0)), t["name"])))
        lists.append(hits)
    return _interleave(lists)[:QUOTA["C"]]


def discover(cdb, model, info, brief, bracket=2, max_price=25.0, flavor=None, base_pool=None, fetch_theme=None):
    flavor = flavor if flavor is not None else FlavorIndex()
    fetch_theme = fetch_theme or edhrec.commander_page
    limitations = []
    base = base_pool if base_pool is not None else builder.candidate_pool(cdb, model, info, None, bracket, max_price)
    by_name = {e["name"]: e for e in base}

    def entry(card):
        return by_name.get(card["name"]) or new_entry(cdb, card)

    def allowed(card):
        return card is not None and not roles.is_land(card) and builder.card_allowed(cdb, card, info, bracket,
                                                                                      max_price)

    def eligible(name):
        c = cdb.by_name.get((name or "").lower())
        return c if allowed(c) else None

    legal = sorted((c for c in cdb.by_id.values() if allowed(c)), key=lambda c: c.get("edhrec_rank") or 99999)

    compiled = {p: [] for p in ("interaction", "alternative", "flavor")}
    for q in brief.get("queries") or []:
        filt, err = compile_filter(q.get("filter"))
        if err:
            limitations.append("Skipped a %s query (%s): %s" % (q.get("pipeline"), q.get("why") or "no reason", err))
            continue
        if "flavor" in filt and not flavor.available:
            limitations.append("No data/arts.db, so a flavor-text query matched nothing (%s)." % (q.get("why") or ""))
        compiled.setdefault(q.get("pipeline"), []).append((q, filt))

    def run(q, filt, cards):
        hits = []
        for c in cards:
            if matches(c, filt, flavor):
                hits.append((entry(c), "query: %s" % (q.get("why") or q.get("job") or "")))
                if len(hits) == PER_QUERY:
                    break
        return hits

    nonland = [e for e in base if e["primary"] != "land"]
    lists = {"A": [(e, "in %d%% of decks" % round(100 * e["incl_best"]))
                   for e in sorted(nonland, key=lambda e: -e["incl_best"]) if e["incl_best"] > 0][:QUOTA["A"]]}
    in_a = {e["name"] for e, _ in lists["A"]}
    lists["B"] = [(e, "lift %.1f" % e["lift"]) for e in sorted(nonland, key=lambda e: -e["lift"])
                  if e["lift"] > 0 and e["name"] not in in_a][:QUOTA["B"]]
    lists["C"] = _theme_pipeline(info, brief, entry, eligible, fetch_theme, limitations)
    lists["D"] = _interleave([run(q, f, legal) for q, f in compiled["interaction"]])

    theme_filters = [f for _, f in compiled["interaction"] + compiled["alternative"]]
    per_role = []
    for role, n in E_ROLES.items():
        cards = [c for c in legal if role in cdb.roles(c)]
        comp = [c for c in cards if any(matches(c, f, flavor) for f in theme_filters)]
        comp_ids = {c["oracle_id"] for c in comp}
        picked = (comp + [c for c in cards if c["oracle_id"] not in comp_ids])[:n]
        per_role.append([(entry(c), "%s that also fits the theme" % role if c["oracle_id"] in comp_ids
                          else "%s option" % role) for c in picked])
    lists["E"] = _interleave(per_role)

    set_code = (info["card"].get("set_code") or "").upper()
    fam = flavor.family_members(set_code) or None
    family = [c for c in legal if (c["oracle_id"] in fam if fam else (c.get("set_code") or "").upper() == set_code)]
    lists["F"] = _interleave([run(q, f, legal) for q, f in compiled["flavor"]]
                             + [[(entry(c), "from the commander's world (%s)" % set_code)
                                 for c in family[:QUOTA["F"]]]])[:QUOTA["F"]]

    return {"candidates": merge(lists), "limitations": limitations, "base_pool": base,
            "counts": {k: len(lists.get(k, [])) for k in ORDER}}
```

- [ ] **Step 4: Run the tests**

Run: `.venv/bin/python -m unittest tests.test_discover -v`
Expected: all PASS. The whole file should take only a few seconds. If a test fails, fix the code. Don't loosen the
test. One exception: if `Thieves' Guild Enforcer` isn't in the DB (check `helpers.cdb().by_name.get("thieves' guild enforcer")`),
swap in another black or blue card that is.

- [ ] **Step 5: Update the spec's E quota line**

In `docs/superpowers/specs/2026-10-13-design-mode-design.md`, change the E row's quota cell from `30` to
`12 ramp, 12 draw, 12 removal, 6 protection, 6 wipe`. The reason: the assembler needs enough role cards to meet the
skeleton's counts.

- [ ] **Step 6: Gate and commit**

Run: `.venv/bin/python -m unittest discover -s tests -t .` → OK.

```bash
git add pcb/discover.py tests/test_discover.py docs/superpowers/specs/2026-10-13-design-mode-design.md
git commit -m "Add Design mode's six-pipeline candidate discovery

EDHREC inclusion, lift and theme pages sit beside Claude's rules-text, role and
flavor queries on the local card DB. Every card keeps its provenance, a
round-robin cap stops any one source taking the pool, and failures are logged.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 4: Scoring stage (`pcb/curate.py`, part 1)

Claude call 2. M/T/R/D per candidate. Code computes the total. EDHREC numbers are evidence only.

**Files:**
- Create: `pcb/curate.py`
- Modify: `tests/helpers.py` (add `JOB_RX`, `fake_scores`)
- Test: `tests/test_curate.py`

**Interfaces:**
- Consumes: `claude.call`, `claude.call_meta`; discovery candidates (Task 3); identity dict (Task 2); `designer._card_line(card) -> str`.
- Produces:
  - `curate.CACHE_DIR`, `curate.SCORE_SYSTEM`, `curate.SCORE_SCHEMA`, `curate.EVIDENCE`
  - `curate.total(m, t, r, d) -> float` (0–40, 2 decimals)
  - `curate.score_prompt(brief, candidates, taste_summary="") -> str`
  - `curate.score_candidates(brief, candidates, taste_summary="", client=None, cache_dir=None) -> {"scored": [entry + {"M","T","R","D","total","jobs","evidence","reason"}], "call": call_meta, "limitations": [str]}`
  - tests: `helpers.fake_scores(candidates) -> {"scores": [...]}`

- [ ] **Step 1: Add the fake scorer to `tests/helpers.py`**

Add `import re` at the top, then:

```python
JOB_RX = {"rogue_bodies": r"\bRogue\b", "evasion": r"can't be blocked|flying|menace|shadow|unblockable",
          "mill_payoffs": r"\bmill"}


def fake_scores(candidates):
    """A deterministic scoring answer for every candidate; jobs come from simple regexes."""
    out = []
    for i, e in enumerate(candidates):
        text = (e["card"].get("oracle_text") or "") + " " + (e["card"].get("type_line") or "")
        jobs = [j for j, rx in JOB_RX.items() if re.search(rx, text, re.I)]
        out.append({"name": e["name"], "M": 2 + min(len(jobs), 3), "T": 1 + i % 4,
                    "R": 3 if e["primary"] != "synergy" else 2, "D": i % 3, "jobs": jobs, "evidence": ["rules"],
                    "reason": "fake reason for %s" % e["name"]})
    return {"scores": out}
```

- [ ] **Step 2: Write the failing tests**

Create `tests/test_curate.py`:

```python
"""Design mode's scoring, assembly and curation. Fake clients and no combo lookups: offline, no key, no cost."""
import copy
import json
import tempfile
import unittest
from unittest import mock

from pcb import builder, curate, discover
from tests import helpers
from tests.helpers import FakeClient, block


def anowon_discovery():
    cdb, model = helpers.cdb(), helpers.model()
    info = builder.analyze_commander(cdb, "Anowon, the Ruin Thief")
    builder.resolve_theme(cdb, info, None)
    out = discover.discover(cdb, model, info, helpers.FAKE_IDENTITY, 2, 25.0, discover.FlavorIndex("/nonexistent"),
                            fetch_theme=lambda s, t: None)
    return info, out


class Scoring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info, cls.found = anowon_discovery()
        cls.cands = cls.found["candidates"]

    def score(self, answer, cands=None):
        with tempfile.TemporaryDirectory() as d:
            return curate.score_candidates(helpers.FAKE_IDENTITY, cands or self.cands, "",
                                           FakeClient([block("text", json.dumps(answer))]), d)

    def test_total_formula(self):
        self.assertEqual(curate.total(5, 5, 5, 5), 40.0)
        self.assertEqual(curate.total(0, 0, 0, 0), 0.0)
        self.assertEqual(curate.total(4, 3, 2, 1), 24.4)

    def test_popularity_never_changes_a_total(self):
        a, b = copy.deepcopy(self.cands[0]), copy.deepcopy(self.cands[1])
        a.update(incl_best=0.95, lift=9.0, all_incl=0.9)
        b.update(incl_best=0.0, lift=0.0, all_incl=0.0)
        same = {"M": 3, "T": 4, "R": 2, "D": 1, "jobs": [], "evidence": ["rules"], "reason": "r"}
        out = self.score({"scores": [dict(same, name=a["name"]), dict(same, name=b["name"])]}, [a, b])
        self.assertEqual(out["scored"][0]["total"], out["scored"][1]["total"])

    def test_clamps_drops_unknown_and_logs_missing(self):
        answer = {"scores": [
            {"name": self.cands[0]["name"], "M": 7, "T": -1, "R": "x", "D": 2, "jobs": ["evasion", "bogus"],
             "evidence": ["rules", "vibes"], "reason": "r"},
            {"name": "Not A Candidate", "M": 5, "T": 5, "R": 5, "D": 5, "jobs": [], "evidence": [], "reason": "r"},
            {"name": self.cands[0]["name"], "M": 1, "T": 1, "R": 1, "D": 1, "jobs": [], "evidence": [], "reason": "dupe"}]}
        out = self.score(answer)
        self.assertEqual(len(out["scored"]), 1)
        s = out["scored"][0]
        self.assertEqual((s["M"], s["T"], s["R"], s["D"]), (5, 0, 0, 2))
        self.assertEqual((s["jobs"], s["evidence"]), (["evasion"], ["rules"]))
        text = " ".join(out["limitations"])
        self.assertIn("Not A Candidate", text)
        self.assertIn("got no score", text)

    def test_front_face_name_matches(self):
        dfc = next(c for c in helpers.cdb().by_id.values() if " // " in c["name"] and c.get("front_name"))
        entry = discover.new_entry(helpers.cdb(), dfc)
        answer = {"scores": [{"name": dfc["front_name"], "M": 3, "T": 3, "R": 3, "D": 3, "jobs": [],
                              "evidence": ["rules"], "reason": "r"}]}
        out = self.score(answer, [entry])
        self.assertEqual(out["scored"][0]["name"], dfc["name"])

    def test_prompt_shows_evidence_without_making_it_a_score(self):
        p = curate.score_prompt(helpers.FAKE_IDENTITY, self.cands)
        self.assertIn("found by", p)
        self.assertIn("EDHREC: in", p)
        self.assertIn("never as a reason by themselves", curate.SCORE_SYSTEM)
        self.assertIn("rogue_bodies", p)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 3: Run and confirm failure**

Run: `.venv/bin/python -m unittest tests.test_curate -v`
Expected: ERROR, `ImportError: cannot import name 'curate'`.

- [ ] **Step 4: Implement the scoring part of `pcb/curate.py`**

```python
"""Steps 3-5 of Design mode: score candidates, assemble the draft, curate it.

  score_candidates  Claude scores every candidate 0-5 on Mechanics, Theme, Role, Distinctiveness; code computes
                    total = 8 x (0.40M + 0.35T + 0.15R + 0.10D). No popularity term: EDHREC figures are evidence.
  assemble          the precon skeleton (lands, role counts, curve) filled by design score, then job balancing
  curate            Claude compares cards per job, proposes swaps and writes the reasons; code validates every
                    swap (legality, bracket, role floor) and writes the confidence report
"""
import collections
import os

from . import builder, claude, designer, edhrec, net, roles

CACHE_DIR = os.path.join(net.CACHE, "design")
WEIGHTS = {"M": 0.40, "T": 0.35, "R": 0.15, "D": 0.10}
EVIDENCE = ["rules", "gameplay", "name", "flavor_text", "art", "lore", "set"]
_card_line = designer._card_line

SCORE_SYSTEM = """You score candidate cards for one Commander deck. You get the deck's identity, its chosen \
direction and its theme jobs. Score every candidate on four 0-5 integer scales as part of THIS deck's concept, not as \
a universal ranking.

M Mechanical contribution: 5 essential, or an exceptional interaction with the commander; 4 strong support with good \
synergy or redundancy; 3 useful, does a needed job; 2 marginal, or a clearly better alternative exists; 1 contributes \
little to the plan; 0 can't do its job here.
T Thematic resonance: 5 defining, makes the fantasy recognizable or creates a signature interaction; 4 clearly \
reinforces it through behaviour, imagery, name or lore; 3 fits the mood; 2 a weak link that needs explaining; \
1 generic; 0 undermines the identity. A mechanical interaction can be an excellent thematic expression. A shared \
creature type, color or broad archetype alone is not a thematic link: score it 1-2 unless something else connects.
R Role and consistency: fills a needed theme job or skeleton role (ramp, card draw, removal, protection), helps the \
curve, adds useful redundancy. Don't reward a role that is already oversupplied.
D Distinctiveness: an interesting or less obvious expression of the concept. Never reward obscurity by itself; an \
unusual card must still do something worthwhile.

EDHREC figures show how established a card is with this commander. Use them to support or question a synergy claim, \
never as a reason by themselves; a low-inclusion card is not worse for being rare.

jobs: the theme job ids this card performs (none is fine). evidence: what the thematic link rests on: rules (its rules \
text), gameplay (how it plays in this deck), name, flavor_text, art (only the commander's art, which was seen in an \
earlier step; you have not seen these cards' art), lore (story knowledge: say so in the reason), set. reason: one \
short sentence on what the card does for this deck. Score every candidate exactly once, by its exact name."""

SCORE_SCHEMA = {
    "type": "object",
    "properties": {"scores": {"type": "array", "items": {"type": "object", "properties": {
        "name": {"type": "string"}, "M": {"type": "integer"}, "T": {"type": "integer"}, "R": {"type": "integer"},
        "D": {"type": "integer"}, "jobs": {"type": "array", "items": {"type": "string"}},
        "evidence": {"type": "array", "items": {"type": "string", "enum": EVIDENCE}}, "reason": {"type": "string"}},
        "required": ["name", "M", "T", "R", "D", "jobs", "evidence", "reason"], "additionalProperties": False}}},
    "required": ["scores"],
    "additionalProperties": False,
}


def total(m, t, r, d):
    return round(8 * (WEIGHTS["M"] * m + WEIGHTS["T"] * t + WEIGHTS["R"] * r + WEIGHTS["D"] * d), 2)


def _clamp(v):
    try:
        return max(0, min(5, int(v)))
    except (TypeError, ValueError):
        return 0


def _edhrec(e):
    if e.get("incl_best") or e.get("lift"):
        return "EDHREC: in %d%% of decks, lift %.1f" % (round(100 * e["incl_best"]), e["lift"])
    return "EDHREC: no data"


def _identity_lines(brief):
    b, d = brief["brief"], brief["directions"]
    return ["Mechanical thesis: " + b["mechanical_thesis"],
            "Interpretation: %s [%s]" % (b["interpretation"]["claim"], b["interpretation"]["label"]),
            "Chosen direction (%s): %s Packages: %s." % (d["chosen"], d["C"]["summary"], "; ".join(d["C"]["packages"])),
            "Tone: " + "; ".join(c["claim"] for c in b.get("tone") or [])]


def score_prompt(brief, candidates, taste_summary=""):
    lines = ["# Deck identity"] + _identity_lines(brief)
    lines.append("\n# Theme jobs (id: name, target count: what it means)")
    lines += ["%s: %s, %d-%d: %s" % (j["id"], j["name"], j["min"], j["max"], j["description"]) for j in brief["jobs"]]
    lines.append("Skeleton roles are filled separately: ramp, card draw, removal, board wipes, protection.")
    lines.append("\n# Candidates (card | roles | found by | EDHREC evidence)")
    for e in candidates:
        found = ", ".join(dict.fromkeys(p["name"] for p in e.get("pipelines") or [])) or "-"
        lines.append("%s | roles %s | found by %s | %s" % (_card_line(e["card"]), ",".join(sorted(e["roles"])),
                                                           found, _edhrec(e)))
    if taste_summary:
        lines.append("\n# This player's taste (from their past swaps and votes)\n" + taste_summary)
    lines.append("\nScore every candidate.")
    return "\n".join(lines)


def score_candidates(brief, candidates, taste_summary="", client=None, cache_dir=None):
    prompt = score_prompt(brief, candidates, taste_summary)
    call = claude.call(SCORE_SYSTEM, SCORE_SCHEMA, prompt, cache_dir or CACHE_DIR, client, cutoff_hint="Try again.")
    by_name = {}
    for e in candidates:
        by_name.setdefault(e["name"].lower(), e)
        by_name.setdefault((e["card"].get("front_name") or e["name"]).lower(), e)
    job_ids = {j["id"] for j in brief["jobs"]}
    scored, seen, unknown = [], set(), []
    for s in call["result"].get("scores") or []:
        e = by_name.get((s.get("name") or "").strip().lower())
        if e is None:
            unknown.append(s.get("name") or "?")
            continue
        if e["name"] in seen:
            continue
        seen.add(e["name"])
        m, t, r, d = (_clamp(s.get(k)) for k in ("M", "T", "R", "D"))
        scored.append(dict(e, M=m, T=t, R=r, D=d, total=total(m, t, r, d),
                           jobs=[j for j in s.get("jobs") or [] if j in job_ids],
                           evidence=[x for x in s.get("evidence") or [] if x in EVIDENCE],
                           reason=s.get("reason") or ""))
    limitations = []
    if unknown:
        limitations.append("The scorer named %d cards that weren't candidates (ignored): %s."
                           % (len(unknown), ", ".join(unknown[:5])))
    missing = len(candidates) - len(scored)
    if missing:
        limitations.append("%d candidates got no score, so Design mode can't play them." % missing)
    return {"scored": scored, "call": claude.call_meta(call), "limitations": limitations}
```

(The `collections`, `edhrec` and `roles` imports are used in Tasks 5–6. Add them then if your linter complains now.)

- [ ] **Step 5: Run the tests**

Run: `.venv/bin/python -m unittest tests.test_curate -v`
Expected: all PASS.

- [ ] **Step 6: Gate and commit**

Run: `.venv/bin/python -m unittest discover -s tests -t .` → OK.

```bash
git add pcb/curate.py tests/helpers.py tests/test_curate.py
git commit -m "Add Design mode's scoring stage

Claude scores each candidate 0-5 on mechanics, theme, role and distinctiveness
for this deck's concept; code computes the weighted total with no popularity
term. Unknown, duplicate and missing names are handled and logged.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 5: Assembly and job balancing (`pcb/curate.py`, part 2)

**Files:**
- Modify: `pcb/curate.py` (append)
- Test: `tests/test_curate.py` (append a class)

**Interfaces:**
- Consumes: `builder.fill_deck`, `builder.enforce_combos`, `designer.why_not(cdb, card, info, bracket, max_price, deck) -> str | None`, scored entries (Task 4), `discover` output `base_pool`.
- Produces:
  - `curate.STAPLE = 0.5`, `curate.DESIGN_KEYS`
  - `curate.design_pool(scored, base_pool) -> [entry]` (scored entries with `score = total / 10`, plus base lands and staples)
  - `curate.job_counts(deck, jobs) -> {job_id: int}`
  - `curate.balance_jobs(cdb, info, deck, pool, jobs, bracket, max_price) -> (deck, moves)` with `moves = [{"job","add","cut"}]`
  - `curate.assemble(cdb, model, info, skel, scored, base_pool, jobs, bracket=2, max_price=25.0, check_combos=True) -> (deck, pool, combos | None, moves)`
  - Deck entries of scored cards carry `tag: "design"`, `jobs`, `M`, `T`, `R`, `D`, `total`, `pipelines`, `reason`; others carry `tag: "proven"`.

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_curate.py`:

```python
def scored_for(found, info):
    with tempfile.TemporaryDirectory() as d:
        return curate.score_candidates(helpers.FAKE_IDENTITY, found["candidates"], "",
                                       FakeClient([block("text", json.dumps(helpers.fake_scores(found["candidates"])))]),
                                       d)["scored"]


@mock.patch.object(builder, "find_combos", return_value=[])
class Assembly(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info, cls.found = anowon_discovery()
        cls.skel = builder.make_skeleton(helpers.model(), cls.info, None)
        cls.scored = scored_for(cls.found, cls.info)

    def build(self, jobs=None, info=None, skel=None, scored=None, base=None, max_price=25.0, bracket=2):
        return curate.assemble(helpers.cdb(), helpers.model(), info or self.info, skel or self.skel,
                               self.scored if scored is None else scored,
                               self.found["base_pool"] if base is None else base,
                               helpers.FAKE_IDENTITY["jobs"] if jobs is None else jobs, bracket, max_price)

    def test_draft_is_legal_and_totals_100(self, _):
        deck, pool, combos, moves = self.build()
        rep = builder.validate(helpers.cdb(), helpers.model(), self.info, self.skel, deck, 2)
        self.assertEqual(rep["total"], 100)
        self.assertEqual(rep["issues"], [])

    def test_role_counts_match_the_skeleton(self, _):
        deck, *_ = self.build()
        slots = collections.Counter(d["slot"] for d in deck)
        for r in ("ramp", "draw", "removal"):
            self.assertEqual(slots[r], self.skel[r], r)

    def test_only_scored_cards_staples_and_lands_are_played(self, _):
        deck, pool, *_ = self.build()
        staples = {e["name"] for e in self.found["base_pool"] if e["staple_rate"] >= curate.STAPLE}
        for d in deck:
            if d["slot"] != "land" and d["name"] not in staples:
                self.assertIn("total", d, d["name"])
                self.assertEqual(d["tag"], "design")

    def test_balancing_fills_a_short_job_without_breaking_others(self, _):
        loose = [dict(j, min=0) for j in helpers.FAKE_IDENTITY["jobs"]]
        tight = [dict(j, min=18) if j["id"] == "rogue_bodies" else dict(j, min=0) for j in helpers.FAKE_IDENTITY["jobs"]]
        before = curate.job_counts(self.build(loose)[0], loose)["rogue_bodies"]
        deck, pool, combos, moves = self.build(tight)
        after = curate.job_counts(deck, tight)["rogue_bodies"]
        self.assertGreater(after, before)
        self.assertTrue(moves)
        self.assertTrue(all(m["job"] == "rogue_bodies" for m in moves))
        self.assertEqual(sum(d["qty"] for d in deck), self.skel["slots"])

    def test_cold_commander_still_gets_100(self, _):
        cold = [dict(e, incl_best=0.0, lift=0.0, bracket_incl=0.0, all_incl=0.0) for e in self.found["base_pool"]]
        found = discover.discover(helpers.cdb(), helpers.model(), dict(self.info, themes=[]), helpers.FAKE_IDENTITY,
                                  2, 25.0, discover.FlavorIndex("/nonexistent"), base_pool=cold,
                                  fetch_theme=lambda s, t: None)
        deck, *_ = self.build(scored=scored_for(found, self.info), base=found["base_pool"])
        self.assertEqual(sum(d["qty"] for d in deck), self.skel["slots"])

    def test_tiny_price_cap_still_100(self, _):
        cdb, model = helpers.cdb(), helpers.model()
        base = builder.candidate_pool(cdb, model, self.info, None, 1, 1.0)
        found = discover.discover(cdb, model, self.info, helpers.FAKE_IDENTITY, 1, 1.0,
                                  discover.FlavorIndex("/nonexistent"), base_pool=base, fetch_theme=lambda s, t: None)
        deck, *_ = self.build(scored=scored_for(found, self.info), base=base, max_price=1.0, bracket=1)
        self.assertEqual(sum(d["qty"] for d in deck), self.skel["slots"])
        self.assertTrue(all((d["card"].get("price_usd") or 0) <= 1.0 for d in deck
                            if "Basic" not in (d["card"].get("type_line") or "")))

    @mock.patch("pcb.edhrec.commander_page", return_value=None)
    @mock.patch.object(builder, "proxy_pages", return_value=[])
    def test_partner_pair_totals_100(self, _proxy, _page, _combo):
        cdb, model = helpers.cdb(), helpers.model()
        info = builder.analyze_commander(cdb, "Halana, Kessig Ranger", "Alena, Kessig Trapper")
        builder.resolve_theme(cdb, info, None)
        skel = builder.make_skeleton(model, info, None)
        found = discover.discover(cdb, model, info, helpers.FAKE_IDENTITY, 2, 25.0,
                                  discover.FlavorIndex("/nonexistent"), fetch_theme=lambda s, t: None)
        deck, *_ = self.build(info=info, skel=skel, scored=scored_for(found, info), base=found["base_pool"])
        rep = builder.validate(cdb, model, info, skel, deck, 2)
        self.assertEqual(rep["total"], 100)
        self.assertEqual(rep["issues"], [])
```

Add `import collections` to the top of `tests/test_curate.py`. Before relying on the partner test, confirm both cards
exist and can partner: `helpers.card("Halana, Kessig Ranger")` and `helpers.card("Alena, Kessig Trapper")`. If not,
use any pair whose oracle text says "Partner with" the other.

- [ ] **Step 2: Run and confirm failure**

Run: `.venv/bin/python -m unittest tests.test_curate.Assembly -v`
Expected: ERROR, `AttributeError: module 'pcb.curate' has no attribute 'assemble'`.

- [ ] **Step 3: Implement assembly**

Append to `pcb/curate.py`:

```python
# ------------------------------------------------------------------------------------------ assembly
STAPLE = 0.5  # same bar as fill_deck's WotC auto-includes (Sol Ring, Arcane Signet, Command Tower)
DESIGN_KEYS = ("jobs", "M", "T", "R", "D", "total", "pipelines", "reason")


def design_pool(scored, base_pool):
    """Scored cards at total/10 (0-4, the scale fill_deck's curve and creature nudges expect) + the precon pool's
    lands and staples, which keep their precon scores. Unscored nonland cards are left out on purpose."""
    pool = [dict(e, score=e["total"] / 10) for e in scored]
    have = {e["name"] for e in pool}
    pool += [e for e in base_pool if e["name"] not in have and (e["primary"] == "land" or e["staple_rate"] >= STAPLE)]
    return sorted(pool, key=lambda e: -e["score"])


def _carry(d, by_name):
    e = by_name.get(d["name"])
    if not e or "total" not in e:
        return dict(d, tag="proven")
    return dict(d, tag="design", why=e["reason"] or d["why"], **{k: e[k] for k in DESIGN_KEYS})


def job_counts(deck, jobs):
    counts = {j["id"]: 0 for j in jobs}
    for d in deck:
        for j in d.get("jobs") or []:
            if j in counts:
                counts[j] += 1
    return counts


def balance_jobs(cdb, info, deck, pool, jobs, bracket=2, max_price=25.0):
    """While a job is under its minimum, swap its best unplayed candidate in for the lowest-total theme card that
    holds no job at or under its own minimum. Each move raises a short job and lowers none below its minimum."""
    deck = [dict(d) for d in deck]
    ranked = sorted((e for e in pool if "total" in e and e["primary"] != "land"), key=lambda e: -e["total"])
    moves = []
    for _ in range(60):
        counts = job_counts(deck, jobs)
        protected = {j["id"] for j in jobs if counts[j["id"]] <= j["min"]}
        moved = False
        for j in (j for j in jobs if counts[j["id"]] < j["min"]):
            victims = [i for i, d in enumerate(deck) if d["slot"] == "synergy" and "total" in d
                       and not set(d.get("jobs") or []) & protected]
            if not victims:
                continue
            i = min(victims, key=lambda i: deck[i]["total"])
            rest = deck[:i] + deck[i + 1:]
            used = {d["name"] for d in deck}
            cand = next((e for e in ranked if j["id"] in e["jobs"] and e["name"] not in used
                         and designer.why_not(cdb, e["card"], info, bracket, max_price, rest) is None), None)
            if not cand:
                continue
            old = deck[i]
            deck[i] = dict(_carry({"name": cand["name"], "qty": 1, "slot": "synergy", "card": cand["card"],
                                   "score": round(cand["score"], 2), "why": cand["reason"]},
                                  {cand["name"]: cand}), replaced=old["name"])
            moves.append({"job": j["id"], "add": cand["name"], "cut": old["name"]})
            moved = True
            break
        if not moved:
            break
    return deck, moves


def assemble(cdb, model, info, skel, scored, base_pool, jobs, bracket=2, max_price=25.0, check_combos=True):
    pool = design_pool(scored, base_pool)
    deck = builder.fill_deck(cdb, model, info, skel, pool, bracket)
    combos = None
    if check_combos:
        deck, combos = builder.enforce_combos(cdb, model, info, skel, deck, pool, bracket)
    by_name = {e["name"]: e for e in pool}
    deck = [_carry(d, by_name) for d in deck]
    deck, moves = balance_jobs(cdb, info, deck, pool, jobs, bracket, max_price)
    return deck, pool, combos, moves
```

`balance_jobs` only takes victims from `slot == "synergy"`, so the role counts `fill_deck` set never change. Because
`why_not` rejects wipes and lands, a balancing add can't break the skeleton either.

- [ ] **Step 4: Run the tests**

Run: `.venv/bin/python -m unittest tests.test_curate -v`
Expected: all PASS. If `test_role_counts_match_the_skeleton` fails because the design pool lacks enough role cards,
raise the matching `discover.E_ROLES` count (record it in the spec as in Task 3, Step 5). Don't relax the test.

- [ ] **Step 5: Gate and commit**

Run: `.venv/bin/python -m unittest discover -s tests -t .` → OK.

```bash
git add pcb/curate.py tests/test_curate.py
git commit -m "Assemble Design-mode drafts on the precon skeleton by design score

fill_deck places lands, role slots and curve from scored candidates (plus WotC
staples and lands); job balancing then swaps theme slots until each theme job
reaches its minimum without dropping another below its own.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 6: Curation, validation and the confidence report (`pcb/curate.py`, part 3)

**Files:**
- Modify: `pcb/curate.py` (append)
- Test: `tests/test_curate.py` (append a class)

**Interfaces:**
- Consumes: Tasks 4–5; `designer._lookup(cdb, name)`, `designer.why_not`; `builder.find_combos`, `builder.validate`, `builder.COMBO_CHECK_SKIPPED`, `builder.ROLE_SLOTS`, `net.cached_at`.
- Produces:
  - `curate.MAX_CHANGES = 15`, `curate.PER_JOB = 6`, `curate.CURATE_SYSTEM`, `curate.CURATE_SCHEMA`
  - `curate.curate_prompt(cdb, info, brief, skel, deck, pool, bracket, max_price, taste_summary="") -> str`
  - `curate.curate(cdb, info, brief, skel, deck, pool, bracket, max_price, taste_summary="", client=None, cache_dir=None) -> {"result": dict, "call": call_meta}`
  - `curate.role_floor(cdb, old_entry, card) -> str | None`
  - `curate.apply_changes(cdb, info, deck, pool, result, jobs, bracket, max_price) -> (deck, applied, rejected)`; new entries keep the replaced entry under `"_was"`
  - `curate.apply_notes(cdb, deck, result) -> deck`
  - `curate.revert_combos(info, deck, bracket, combos) -> (deck, combos, rejected)`
  - `curate.report(cdb, model, info, skel, deck, bracket, brief, combos, rejected, limitations, calls) -> dict` with keys `total, issues, legal, roles, jobs, combo_check, rejected, limitations, claims, recall_claims, edhrec_date, calls, cost_usd, note`
  - Curation result shape: `{"identity": {"name","design_identity","core_loop","win_plan"}, "changes": [{"cut","add","job","why"}], "selections": [{"job","function","strongest","most_thematic","balanced","chosen","why","tradeoff"}], "signature": [{"name","role","concept_link","over"}], "alternatives": [{"name","kind","instead_of","tradeoff"}], "creative_check": [{"question","answer","ok"}], "notes": [{"name","label","why"}]}`

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_curate.py`:

```python
def change(cut, add, job="evasion"):
    return {"cut": cut, "add": add, "job": job, "why": "because"}


def first_not_in(deck, names):
    used = {d["name"] for d in deck}
    return next(n for n in names if n not in used and helpers.cdb().by_name.get(n.lower()))


@mock.patch.object(builder, "find_combos", return_value=[])
class Curation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info, cls.found = anowon_discovery()
        cls.skel = builder.make_skeleton(helpers.model(), cls.info, None)
        with mock.patch.object(builder, "find_combos", return_value=[]):
            cls.deck, cls.pool, _, _ = curate.assemble(helpers.cdb(), helpers.model(), cls.info, cls.skel,
                                                       scored_for(cls.found, cls.info), cls.found["base_pool"],
                                                       helpers.FAKE_IDENTITY["jobs"])
        staples = {e["name"] for e in cls.pool if e.get("staple_rate", 0) >= curate.STAPLE}
        cls.theme = next(d["name"] for d in cls.deck if d["slot"] == "synergy" and d["name"] not in staples)
        cls.ramp = next(d["name"] for d in cls.deck if d["slot"] == "ramp" and d["name"] not in staples)
        cls.staple = next((d["name"] for d in cls.deck if d["name"] in staples and d["slot"] != "land"), None)

    def apply(self, changes):
        return curate.apply_changes(helpers.cdb(), self.info, self.deck, self.pool, {"changes": changes},
                                    helpers.FAKE_IDENTITY["jobs"], 2, 25.0)

    def test_valid_theme_swap_applies(self, _):
        add = first_not_in(self.deck, ["Thieves' Guild Enforcer", "Fallen Shinobi", "Ninja of the Deep Hours",
                                       "Dimir Infiltrator"])
        deck, applied, rejected = self.apply([change(self.theme, add)])
        self.assertEqual(rejected, [])
        new = next(d for d in deck if d["name"] == add)
        self.assertEqual((new["replaced"], new["_was"]["name"]), (self.theme, self.theme))
        self.assertIn("evasion", new["jobs"])
        self.assertEqual(sum(d["qty"] for d in deck), sum(d["qty"] for d in self.deck))

    def test_role_floor_allows_a_role_card_and_blocks_a_vanilla_one(self, _):
        ramp_add = first_not_in(self.deck, ["Dimir Signet", "Talisman of Dominance", "Mind Stone", "Fellwar Stone",
                                            "Thought Vessel"])
        _, applied, rejected = self.apply([change(self.ramp, ramp_add)])
        self.assertEqual((len(applied), rejected), (1, []))
        vanilla = first_not_in(self.deck, ["Thieves' Guild Enforcer", "Dimir Infiltrator", "Fallen Shinobi"])
        _, applied, rejected = self.apply([change(self.ramp, vanilla)])
        self.assertEqual(applied, [])
        self.assertIn("ramp slot", rejected[0]["reason"])

    def test_bad_changes_are_rejected_with_reasons(self, _):
        land = next(d["name"] for d in self.deck if d["slot"] == "land" and "Basic" not in d["card"]["type_line"])
        cases = [(change(self.theme, "Lightning Bolt"), "outside the color identity"),
                 (change(self.theme, "Not A Real Card Name"), "not a real card name"),
                 (change(self.theme, "Watery Grave"), "lands stay"),
                 (change(self.theme, "Damnation"), "board wipe"),
                 (change(land, "Fallen Shinobi"), "lands stay"),
                 (change("Not In Deck", "Fallen Shinobi"), "isn't in the deck")]
        if self.staple:
            cases.append((change(self.staple, "Fallen Shinobi"), "auto-include"))
        for ch, why in cases:
            with self.subTest(add=ch["add"], cut=ch["cut"]):
                deck, applied, rejected = self.apply([ch])
                self.assertEqual(applied, [])
                self.assertIn(why, rejected[0]["reason"])
                self.assertEqual([d["name"] for d in deck], [d["name"] for d in self.deck])

    def test_change_limit(self, _):
        theme = [d["name"] for d in self.deck if d["slot"] == "synergy" and "total" in d]
        adds = [e["name"] for e in self.pool if "total" in e and e["primary"] == "synergy"
                and e["name"] not in {d["name"] for d in self.deck}]
        changes = [change(c, a) for c, a in zip(theme, adds)][:curate.MAX_CHANGES + 3]
        _, applied, rejected = self.apply(changes)
        self.assertLessEqual(len(applied), curate.MAX_CHANGES)
        if len(applied) == curate.MAX_CHANGES and len(changes) > curate.MAX_CHANGES:
            self.assertTrue(any("limit" in r["reason"] for r in rejected))

    def test_combo_add_is_reverted(self, combo_mock):
        add = first_not_in(self.deck, ["Fallen Shinobi", "Thieves' Guild Enforcer", "Dimir Infiltrator"])
        deck, applied, _ = self.apply([change(self.theme, add)])
        combo_mock.return_value = [{"cards": [add, "Sol Ring"], "size": 2, "infinite": True, "produces": ["x"]}]
        deck, combos, rejected = curate.revert_combos(self.info, deck, 2, [])
        self.assertIn(self.theme, {d["name"] for d in deck})
        self.assertNotIn(add, {d["name"] for d in deck})
        self.assertIn("2-card infinite", rejected[0]["reason"])

    def test_notes_apply_but_not_to_basics(self, _):
        basic = next(d["name"] for d in self.deck if "Basic" in (d["card"].get("type_line") or ""))
        notes = [{"name": self.theme, "label": "Enabler", "why": "new reason"}, {"name": basic, "label": "x", "why": "no"}]
        deck = curate.apply_notes(helpers.cdb(), self.deck, {"notes": notes})
        d = next(d for d in deck if d["name"] == self.theme)
        self.assertEqual((d["why"], d["label"]), ("new reason", "enabler"))
        self.assertNotEqual(next(d for d in deck if d["name"] == basic)["why"], "no")

    def test_report(self, _):
        call = {"usage": {}, "cost_usd": 0.4, "seconds": 3.0, "cached": False, "model": "m"}
        rep = curate.report(helpers.cdb(), helpers.model(), self.info, self.skel, self.deck, 2,
                            helpers.FAKE_IDENTITY, [], [], ["a limitation"], {"identity": call, "scoring": call})
        self.assertEqual((rep["total"], rep["legal"]), (100, True))
        self.assertEqual(rep["note"], "Theorycrafted; not playtested or simulated.")
        self.assertEqual((rep["claims"], rep["recall_claims"]), (3, 1))
        self.assertEqual(rep["limitations"], ["a limitation"])
        self.assertEqual(rep["cost_usd"], 0.8)
        self.assertEqual({j["id"] for j in rep["jobs"]}, {"rogue_bodies", "evasion", "mill_payoffs"})
        self.assertEqual(curate.report(helpers.cdb(), helpers.model(), self.info, self.skel, self.deck, 2,
                                       helpers.FAKE_IDENTITY, None, [], [], {})["combo_check"], "not run")

    def test_prompt_marks_staples_and_lists_runners_up(self, _):
        p = curate.curate_prompt(helpers.cdb(), self.info, helpers.FAKE_IDENTITY, self.skel, self.deck, self.pool,
                                 2, 25.0)
        if self.staple:
            self.assertIn("[staple]", p)
        self.assertIn("## rogue_bodies", p)
        self.assertIn("Skeleton roles", p)
```

- [ ] **Step 2: Run and confirm failure**

Run: `.venv/bin/python -m unittest tests.test_curate.Curation -v`
Expected: ERROR, `AttributeError: module 'pcb.curate' has no attribute 'apply_changes'`.

- [ ] **Step 3: Implement curation**

Append to `pcb/curate.py`:

```python
# ------------------------------------------------------------------------------------------ curation
MAX_CHANGES = 15
PER_JOB = 6
NOTE = "Theorycrafted; not playtested or simulated."

CURATE_SYSTEM = """You are the lead designer finishing a Commander deck. Earlier steps read the commander, chose a \
direction, found and scored candidates, and assembled a draft on a proven skeleton (lands, ramp, card draw, removal, \
wipes, protection). Your job: make the card choices thoughtful and the deck recognizably itself, without weakening it.

How to choose. For each theme job and each contested role, compare the mechanically strongest candidate, the most \
thematically resonant one and the best balanced one. Prefer the more resonant card when its functional cost is \
acceptable. Keep the strongest when the thematic card would compromise a critical function or the deck already has \
enough thematic expression. Pick an unusual card only when its distinctive contribution is worth its real cost, never \
just because it is unusual. EDHREC popularity is not a reason by itself.

Rules for changes (each one is checked by code; illegal ones are rejected):
- Cut any nonland card except those marked [staple]. If the cut card fills a skeleton role (its slot is ramp, draw, \
removal, protection, tutor or wipe), the added card must perform that same role: a theme card that also ramps may \
replace a ramp card; a card that doesn't ramp may not.
- Every added card must be a real Magic card spelled exactly as its English Oracle name, legal in Commander, inside \
the color identity, within the bracket rules and price cap, and not already in the deck. No lands and no board wipes \
as adds. No 2-card infinite combos at brackets 1-3. At most 15 changes; fewer is fine.

Writing (plain, specific, no hype; don't quote EDHREC percentages):
- identity: a deck name like a real precon, the design identity (how the interpretation connects to the commander), \
the core gameplay loop, and how the plan wins.
- selections: one per theme job and per contested role: the function to preserve, strongest, most_thematic, \
balanced, chosen, why, and the tradeoff in cost, reliability, interaction or power.
- signature: 8-12 of the most important inclusions in the FINAL deck: role, concept_link, and over (the plausible \
alternative it beat, or ""). For ordinary staples write concept_link "mechanical only" and explain the mechanical \
purpose honestly; never invent flavor for a staple.
- alternatives: 3-6 meaningful substitutions, each marked stronger, more_flavorful or balanced, with instead_of and \
an honest tradeoff.
- creative_check: answer these about the final deck: Does it express the chosen interpretation? Do the signature \
choices support the intended play experience? Did popularity displace better-fitting cards? Are there enough \
distinctive choices? Is any weak flavor pick unjustified? Is the identity recognizable across games, even without the \
marquee card?
- notes: one for every nonland card in the final deck: a one-or-two-word label (enabler, payoff, ramp, interaction, \
protection, finisher, value engine, flavor...) and one or two sentences on what it does for THIS deck."""

_STR = {"type": "string"}
CURATE_SCHEMA = {
    "type": "object",
    "properties": {
        "identity": {"type": "object", "properties": {"name": _STR, "design_identity": _STR, "core_loop": _STR,
                                                      "win_plan": _STR},
                     "required": ["name", "design_identity", "core_loop", "win_plan"], "additionalProperties": False},
        "changes": {"type": "array", "items": {"type": "object", "properties": {
            "cut": _STR, "add": _STR, "job": _STR, "why": _STR},
            "required": ["cut", "add", "job", "why"], "additionalProperties": False}},
        "selections": {"type": "array", "items": {"type": "object", "properties": {
            k: _STR for k in ("job", "function", "strongest", "most_thematic", "balanced", "chosen", "why", "tradeoff")},
            "required": ["job", "function", "strongest", "most_thematic", "balanced", "chosen", "why", "tradeoff"],
            "additionalProperties": False}},
        "signature": {"type": "array", "items": {"type": "object", "properties": {
            "name": _STR, "role": _STR, "concept_link": _STR, "over": _STR},
            "required": ["name", "role", "concept_link", "over"], "additionalProperties": False}},
        "alternatives": {"type": "array", "items": {"type": "object", "properties": {
            "name": _STR, "kind": {"type": "string", "enum": ["stronger", "more_flavorful", "balanced"]},
            "instead_of": _STR, "tradeoff": _STR},
            "required": ["name", "kind", "instead_of", "tradeoff"], "additionalProperties": False}},
        "creative_check": {"type": "array", "items": {"type": "object", "properties": {
            "question": _STR, "answer": _STR, "ok": {"type": "boolean"}},
            "required": ["question", "answer", "ok"], "additionalProperties": False}},
        "notes": {"type": "array", "items": {"type": "object", "properties": {"name": _STR, "label": _STR, "why": _STR},
                                             "required": ["name", "label", "why"], "additionalProperties": False}},
    },
    "required": ["identity", "changes", "selections", "signature", "alternatives", "creative_check", "notes"],
    "additionalProperties": False,
}


def _scores(e):
    return "%d/%d/%d/%d %.0f" % (e["M"], e["T"], e["R"], e["D"], e["total"]) if "total" in e else "unscored"


def curate_prompt(cdb, info, brief, skel, deck, pool, bracket, max_price, taste_summary=""):
    rules = builder.BRACKET_RULES[bracket]
    by_name = {e["name"]: e for e in pool}
    counts = job_counts(deck, brief["jobs"])
    slots = collections.Counter(d["slot"] for d in deck)
    lines = ["# Commander"]
    for c in (info["card"], info.get("partner")):
        if c:
            lines.append(_card_line(c))
    lines.append("Color identity: %s. Bracket %d (%s): Game Changers %s, tutors up to %s, 2-card infinite combos %s. "
                 "Price cap: %s per card." % (
                     info["color_identity"] or "colorless", bracket, builder.BRACKET_NAMES[bracket],
                     rules["max_gc"] if rules["max_gc"] < 99 else "any",
                     rules["max_tutors"] if rules["max_tutors"] < 99 else "any",
                     "allowed" if rules["two_card_combos"] else "banned",
                     "$%.0f" % max_price if max_price else "none"))
    lines.append("\n# Identity (from step 1)")
    lines += _identity_lines(brief)
    if brief["brief"].get("risks"):
        lines.append("Risks: " + "; ".join(brief["brief"]["risks"]))
    lines.append("\n# Theme jobs (id | name | have | target | what it means)")
    lines += ["%s | %s | %d | %d-%d | %s" % (j["id"], j["name"], counts[j["id"]], j["min"], j["max"], j["description"])
              for j in brief["jobs"]]
    lines.append("\n# Skeleton roles (have/target): " + ", ".join("%s %d/%d" % (r, slots[r], skel[r])
                                                                  for r in builder.ROLE_SLOTS))
    lines.append("\n# Draft deck (slot | jobs | M/T/R/D total | card). [staple] = WotC auto-include: keep it")
    for d in sorted(deck, key=lambda d: (d["slot"] == "land", d["slot"], d["card"].get("cmc") or 0, d["name"])):
        if "Basic" in (d["card"].get("type_line") or ""):
            lines.append("land | %dx %s" % (d["qty"], d["name"]))
            continue
        staple = " [staple]" if by_name.get(d["name"], {}).get("staple_rate", 0) >= STAPLE else ""
        lines.append("%s | %s | %s | %s%s" % (d["slot"], ",".join(d.get("jobs") or []) or "-", _scores(d),
                                              _card_line(d["card"]), staple))
    used = {d["name"] for d in deck}
    unplayed = sorted((e for e in pool if e["name"] not in used and "total" in e), key=lambda e: -e["total"])
    lines.append("\n# Best unplayed candidates by job (card | M/T/R/D total | scorer's reason)")
    for j in brief["jobs"]:
        cands = [e for e in unplayed if j["id"] in e["jobs"]][:PER_JOB]
        if cands:
            lines.append("## " + j["id"])
            lines += ["%s | %s | %s" % (_card_line(e["card"]), _scores(e), e["reason"]) for e in cands]
    comp = [e for e in unplayed if e["jobs"] and set(e["roles"]) & set(builder.ROLE_SLOTS)][:8]
    if comp:
        lines.append("\n# Role compressors: unplayed cards that do a theme job AND a skeleton role")
        lines += ["%s | roles %s | jobs %s | total %.0f" % (
            _card_line(e["card"]), ",".join(sorted(set(e["roles"]) & set(builder.ROLE_SLOTS))), ",".join(e["jobs"]),
            e["total"]) for e in comp]
    if taste_summary:
        lines.append("\n# This player's taste (from their past swaps and votes)\n" + taste_summary)
    lines.append("\nCurate the deck. Return identity, changes, selections, signature, alternatives, creative_check "
                 "and a note for every nonland card in the final deck.")
    return "\n".join(lines)


def curate(cdb, info, brief, skel, deck, pool, bracket, max_price, taste_summary="", client=None, cache_dir=None):
    prompt = curate_prompt(cdb, info, brief, skel, deck, pool, bracket, max_price, taste_summary)
    call = claude.call(CURATE_SYSTEM, CURATE_SCHEMA, prompt, cache_dir or CACHE_DIR, client,
                       refusal_hint="The draft stays as code built it.", cutoff_hint="Try again.")
    return {"result": call["result"], "call": claude.call_meta(call)}


def role_floor(cdb, old, card):
    """A skeleton role slot keeps its role: the add must perform it."""
    if old["slot"] in builder.ROLE_SLOTS and old["slot"] not in cdb.roles(card):
        return "the deck needs this %s slot, and %s doesn't fill that role" % (old["slot"], card["name"])
    return None


def apply_changes(cdb, info, deck, pool, result, jobs, bracket, max_price):
    deck = [dict(d) for d in deck]
    by_pool = {e["name"]: e for e in pool}
    job_ids = {j["id"] for j in jobs}
    applied, rejected = [], []
    for ch in result.get("changes") or []:
        if len(applied) >= MAX_CHANGES:
            rejected.append(dict(ch, reason="over the %d-change limit" % MAX_CHANGES))
            continue
        cut = designer._lookup(cdb, ch.get("cut"))
        cut_name = cut["name"] if cut else ch.get("cut")
        i = next((k for k, d in enumerate(deck) if d["name"] == cut_name), None)
        if i is None:
            rejected.append(dict(ch, reason="%s isn't in the deck" % cut_name))
            continue
        old = deck[i]
        if old["slot"] == "land":
            rejected.append(dict(ch, reason="lands stay with the mana base"))
            continue
        if by_pool.get(old["name"], {}).get("staple_rate", 0) >= STAPLE:
            rejected.append(dict(ch, reason="%s is a WotC auto-include and stays" % old["name"]))
            continue
        card = designer._lookup(cdb, ch.get("add"))
        reason = designer.why_not(cdb, card, info, bracket, max_price, deck[:i] + deck[i + 1:])
        reason = reason or role_floor(cdb, old, card)
        if reason:
            rejected.append(dict(ch, reason=reason))
            continue
        e = by_pool.get(card["name"]) or {}
        new = {"name": card["name"], "qty": 1, "slot": old["slot"], "card": card,
               "score": round(e.get("score", 0.0), 2), "why": ch.get("why") or "designer pick", "tag": "design",
               "replaced": old["name"], "designer": True, "_was": old}
        new.update({k: e[k] for k in DESIGN_KEYS if k in e})
        if ch.get("job") in job_ids:
            new["jobs"] = sorted(set(new.get("jobs") or []) | {ch["job"]})
        deck[i] = new
        applied.append({"cut": old["name"], "add": card["name"], "job": ch.get("job") or "", "why": new["why"]})
    return deck, applied, rejected


def apply_notes(cdb, deck, result):
    notes = {}
    for n in result.get("notes") or []:
        c = designer._lookup(cdb, n.get("name"))
        notes[c["name"] if c else n.get("name")] = n
    out = []
    for d in deck:
        n = notes.get(d["name"])
        if n and "Basic" not in (d["card"].get("type_line") or ""):
            d = dict(d, why=n.get("why") or d["why"], label=(n.get("label") or d.get("label") or "").lower()[:24],
                     designer=True)
        out.append(d)
    return out


def revert_combos(info, deck, bracket, combos):
    """Undo curation adds that complete a 2-card infinite the bracket bans. Returns (deck, combos, rejected)."""
    if builder.BRACKET_RULES[bracket]["two_card_combos"]:
        return deck, combos, []
    found = builder.find_combos(info, deck)
    if found is None:
        return deck, [c for c in combos or [] if c["cards"]] + [builder.COMBO_CHECK_SKIPPED], []
    added = {d["name"]: d for d in deck if d.get("_was")}
    bad = {n for c in found if c["size"] <= 2 and c["infinite"] for n in c["cards"] if n in added}
    if not bad:
        return deck, found, []
    rejected = [{"add": n, "cut": added[n]["_was"]["name"], "reason": "completes a 2-card infinite combo"}
                for n in sorted(bad)]
    deck = [d["_was"] if d["name"] in bad else d for d in deck]
    return deck, builder.find_combos(info, deck) or found, rejected


def report(cdb, model, info, skel, deck, bracket, brief, combos, rejected, limitations, calls):
    rep = builder.validate(cdb, model, info, skel, deck, bracket)
    issues = list(rep["issues"])
    if combos and not builder.BRACKET_RULES[bracket]["two_card_combos"]:
        issues += ["2-card combo in deck: " + " + ".join(c["cards"])
                   for c in combos if c["cards"] and c["size"] <= 2 and c["infinite"]]
    slots = collections.Counter(d["slot"] for d in deck)
    counts = job_counts(deck, brief["jobs"])
    b = brief["brief"]
    claims = [c for c in (b.get("tone") or []) + (b.get("lore") or []) + [b.get("interpretation") or {}]
              if c.get("claim")]
    if combos is None:
        combo_check = "not run"
    elif any(not c["cards"] for c in combos):
        combo_check = "skipped (Commander Spellbook unreachable)"
    else:
        combo_check = "checked with Commander Spellbook"
    return {"total": rep["total"], "issues": issues, "legal": not issues,
            "roles": [{"role": r, "have": slots[r], "target": skel[r]} for r in builder.ROLE_SLOTS],
            "jobs": [{"id": j["id"], "name": j["name"], "have": counts[j["id"]], "min": j["min"], "max": j["max"]}
                     for j in brief["jobs"]],
            "combo_check": combo_check, "rejected": rejected, "limitations": limitations,
            "claims": len(claims), "recall_claims": sum(1 for c in claims if c.get("label") == "model-recall"),
            "edhrec_date": net.cached_at(edhrec.BASE + "commanders/%s.json" % info["slug"]),
            "calls": {k: {"cost_usd": v["cost_usd"], "seconds": v.get("seconds"), "cached": v["cached"]}
                      for k, v in calls.items()},
            "cost_usd": round(sum(v["cost_usd"] for v in calls.values() if not v["cached"]), 4),
            "note": NOTE}
```

The `roles` import from Task 4 can go if nothing uses it (`grep -n "roles\." pcb/curate.py`).

- [ ] **Step 4: Run the tests**

Run: `.venv/bin/python -m unittest tests.test_curate -v`
Expected: all PASS.

- [ ] **Step 5: Gate and commit**

Run: `.venv/bin/python -m unittest discover -s tests -t .` → OK.

```bash
git add pcb/curate.py tests/test_curate.py
git commit -m "Add Design mode's curation pass, validation and confidence report

Claude compares strongest / most thematic / balanced picks per job and proposes
swaps; code rejects illegal adds, protects WotC staples and lands, keeps each
skeleton role filled by its role, reverts banned combos, and reports legality,
role and job counts, unverified claims, limitations and cost.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 7: Orchestrator, taste mode and the CLI flag

**Files:**
- Create: `pcb/designmode.py`
- Modify: `pcb/taste.py` (`record_swap`, `record_vote` gain `mode=None`)
- Modify: `precon.py` (`--design`, `--signal`, `design_cli`)
- Modify: `tests/helpers.py` (add `FAKE_CURATION`, `run_fake_design`, `design_state`)
- Test: `tests/test_designmode.py`, `tests/test_taste.py` (append one test)

**Interfaces:**
- Consumes: Tasks 2–6; `net.cached_image`; `engine.read_engine`.
- Produces:
  - `designmode.STAGES = ("identity", "discovery", "scoring", "assembly", "curation")`, `designmode.CACHE_DIR`
  - `designmode.run(cdb, model, commander, partner=None, bracket=2, max_price=25.0, signal=None, taste_summary="", client=None, flavor=None, art_loader=net.cached_image, progress=None, check_combos=True, cache_dir=None, fetch_theme=None) -> state`
  - State keys: `info, skel, pool, deck, bracket, theme (None), combos, engine, creativity (0), max_price, mode ("design"), design_mode`. `design_mode` = `{identity, discovery, moves, curated, applied, rejected, concept, selections, signature, alternatives, creative_check, report, signal}`.
  - `taste.Taste.record_swap(commander, cut, cut_tag, add, add_tag, mode=None)`, `record_vote(commander, card, vote, tag=None, mode=None)`; a non-empty mode is stored as `"mode"` on the event.
  - tests: `helpers.run_fake_design(name="Anowon, the Ruin Thief", identity_reply=None, curation_reply=None, art=b"jpeg", progress=None) -> state`, `helpers.design_state() -> state` (cached; deep-copy before mutating).

- [ ] **Step 1: Add the orchestrator fixtures to `tests/helpers.py`**

Add `import tempfile` and `from unittest import mock` at the top, then:

```python
FAKE_CURATION = {
    "identity": {"name": "Library Heist", "design_identity": "A heist crew.", "core_loop": "Connect, mill, draw.",
                 "win_plan": "Mill out or beat down."},
    "changes": [], "selections": [], "signature": [], "alternatives": [],
    "creative_check": [{"question": "Recognizable?", "answer": "Yes", "ok": True}], "notes": [],
}


def run_fake_design(name="Anowon, the Ruin Thief", identity_reply=None, curation_reply=None, art=b"jpeg",
                    progress=None):
    """designmode.run end to end with fake Claude replies, no combo lookups, no theme pages, no arts.db.
    The scoring reply is fake_scores over the real candidates (captured from discovery). Pass "refusal" as a reply
    to make that call fail."""
    from pcb import designmode, discover
    captured = {}
    real = discover.discover

    def spy(*a, **k):
        captured.update(real(*a, **k))
        return captured

    replies = [identity_reply or FAKE_IDENTITY, lambda kw: fake_scores(captured["candidates"]),
               curation_reply or FAKE_CURATION]
    with tempfile.TemporaryDirectory() as d, mock.patch.object(builder, "find_combos", return_value=[]), \
            mock.patch.object(discover, "discover", spy):
        return designmode.run(cdb(), model(), name, client=SequenceClient(replies),
                              flavor=discover.FlavorIndex("/nonexistent"), art_loader=lambda url: art,
                              progress=progress, cache_dir=d, fetch_theme=lambda s, t: None)


@functools.lru_cache(maxsize=None)
def design_state():
    return run_fake_design()
```

- [ ] **Step 2: Write the failing tests**

Create `tests/test_designmode.py`:

```python
"""Design mode end to end with fake Claude replies: stage order, draft fallback, failures. Offline."""
import unittest

from pcb import claude, designmode
from tests import helpers


class Run(unittest.TestCase):
    def test_full_run_reports_stages_in_order_and_totals_100(self):
        stages = []
        st = helpers.run_fake_design(progress=lambda s, m: stages.append(s))
        self.assertEqual(stages, list(designmode.STAGES))
        self.assertEqual(st["mode"], "design")
        self.assertEqual(1 + sum(d["qty"] for d in st["deck"]), 100)
        dm = st["design_mode"]
        self.assertTrue(dm["curated"])
        self.assertEqual(dm["concept"]["name"], "Library Heist")
        self.assertEqual(dm["report"]["total"], 100)
        self.assertEqual(set(dm["report"]["calls"]), {"identity", "scoring", "curation"})
        self.assertIn("A", dm["discovery"])

    def test_curation_failure_keeps_the_draft(self):
        st = helpers.run_fake_design(curation_reply="refusal")
        dm = st["design_mode"]
        self.assertFalse(dm["curated"])
        self.assertTrue(any("Curation didn't run" in x for x in dm["report"]["limitations"]))
        self.assertEqual(dm["report"]["total"], 100)

    def test_identity_failure_raises(self):
        with self.assertRaises(claude.ClaudeError):
            helpers.run_fake_design(identity_reply="refusal")

    def test_missing_art_is_a_limitation(self):
        st = helpers.run_fake_design(art=None)
        self.assertTrue(any("art" in x for x in st["design_mode"]["report"]["limitations"]))


if __name__ == "__main__":
    unittest.main()
```

Append to `tests/test_taste.py` (inside its existing test class; adjust the class name to the one that's there, and
reuse that file's temp-path pattern for creating a `Taste`):

```python
    def test_mode_is_recorded_when_given(self):
        with tempfile.TemporaryDirectory() as d:
            t = taste.Taste(os.path.join(d, "taste.jsonl"))
            t.record_swap("Ygra", "A", "proven", "B", "design", mode="design")
            t.record_vote("Ygra", "B", 1, "design", mode="design")
            t.record_swap("Ygra", "C", "proven", "D", "proven")
            self.assertEqual([e.get("mode") for e in t.events], ["design", "design", None])
```

(Add `import os, tempfile` and `from pcb import taste` to that file if they aren't there yet.)

- [ ] **Step 3: Run and confirm failure**

Run: `.venv/bin/python -m unittest tests.test_designmode tests.test_taste -v`
Expected: ERROR, `ModuleNotFoundError: No module named 'pcb.designmode'`, and a `TypeError` for `mode`.

- [ ] **Step 4: Add `mode` to taste events**

In `pcb/taste.py`:

```python
    def record_swap(self, commander, cut, cut_tag, add, add_tag, mode=None):
        event = {"type": "swap", "commander": commander, "cut": cut, "cut_tag": cut_tag or "proven",
                 "add": add, "add_tag": add_tag or "proven"}
        if mode:
            event["mode"] = mode
        self._append(event)

    def record_vote(self, commander, card, vote, tag=None, mode=None):
        event = {"type": "vote", "commander": commander, "card": card, "vote": 1 if vote > 0 else -1, "tag": tag}
        if mode:
            event["mode"] = mode
        self._append(event)
```

- [ ] **Step 5: Implement `pcb/designmode.py`**

```python
"""Design mode: build a deck from the commander outward (docs/superpowers/specs/2026-10-13-design-mode-design.md).

  1 identity.interpret      Claude reads the commander: brief, directions, theme jobs, card-pool queries
  2 discover.discover       six candidate pipelines; EDHREC is evidence, never a score
  3 curate.score_candidates Claude scores M/T/R/D; code computes the total
  4 curate.assemble         the precon skeleton filled by design score, then job balancing
  5 curate.curate           Claude compares and swaps; code validates and writes the confidence report

If step 5 fails the code-built draft is returned with a limitation; if step 1 or 3 fails there is no deck to show,
so the ClaudeError propagates.
"""
import os

from . import builder, claude, curate, discover, engine, identity, net

CACHE_DIR = os.path.join(net.CACHE, "design")
STAGES = ("identity", "discovery", "scoring", "assembly", "curation")


def _art(info, loader):
    url = (info["card"].get("image") or "").replace("/normal/", "/art_crop/")
    if not url:
        return None
    try:
        return loader(url)
    except Exception:
        return None


def run(cdb, model, commander, partner=None, bracket=2, max_price=25.0, signal=None, taste_summary="", client=None,
        flavor=None, art_loader=net.cached_image, progress=None, check_combos=True, cache_dir=None, fetch_theme=None):
    say = progress or (lambda stage, message: None)
    cache_dir = cache_dir or CACHE_DIR
    flavor = flavor if flavor is not None else discover.FlavorIndex()
    info = builder.analyze_commander(cdb, commander, partner)
    builder.resolve_theme(cdb, info, None)
    skel = builder.make_skeleton(model, info, None)
    calls = {}

    say("identity", "Reading the commander: rules text, art and story")
    ident = identity.interpret(info, bracket, max_price, signal, _art(info, art_loader),
                               flavor.flavor_text(info["card"]["oracle_id"]), client, cache_dir)
    calls["identity"] = ident["call"]
    brief, limitations = ident["identity"], list(ident["limitations"])

    say("discovery", "Finding candidates through six pipelines")
    found = discover.discover(cdb, model, info, brief, bracket, max_price, flavor, fetch_theme=fetch_theme)
    limitations += found["limitations"]

    say("scoring", "Scoring %d candidates on mechanics, theme, role and distinctiveness" % len(found["candidates"]))
    scored = curate.score_candidates(brief, found["candidates"], taste_summary, client, cache_dir)
    calls["scoring"] = scored["call"]
    limitations += scored["limitations"]

    say("assembly", "Assembling the draft on the precon skeleton")
    deck, pool, combos, moves = curate.assemble(cdb, model, info, skel, scored["scored"], found["base_pool"],
                                                brief["jobs"], bracket, max_price, check_combos)

    say("curation", "Comparing cards for each job and writing the reasons")
    applied, rejected, result, curated = [], [], {}, True
    try:
        cur = curate.curate(cdb, info, brief, skel, deck, pool, bracket, max_price, taste_summary, client, cache_dir)
        calls["curation"], result = cur["call"], cur["result"]
        deck, applied, rejected = curate.apply_changes(cdb, info, deck, pool, result, brief["jobs"], bracket,
                                                       max_price)
        deck = curate.apply_notes(cdb, deck, result)
        if check_combos:
            deck, combos, reverted = curate.revert_combos(info, deck, bracket, combos)
            rejected += reverted
            applied = [a for a in applied if a["add"] not in {r["add"] for r in reverted}]
    except claude.ClaudeError as e:
        curated = False
        limitations.append("Curation didn't run (%s), so this is the code-built draft." % e)

    rep = curate.report(cdb, model, info, skel, deck, bracket, brief, combos, rejected, limitations, calls)
    return {"info": info, "skel": skel, "pool": pool, "deck": deck, "bracket": bracket, "theme": None,
            "combos": combos or [], "engine": engine.read_engine(info), "creativity": 0, "max_price": max_price,
            "mode": "design",
            "design_mode": {"identity": brief, "discovery": found["counts"], "moves": moves, "curated": curated,
                            "applied": applied, "rejected": rejected, "concept": result.get("identity"),
                            "selections": result.get("selections") or [], "signature": result.get("signature") or [],
                            "alternatives": result.get("alternatives") or [],
                            "creative_check": result.get("creative_check") or [], "report": rep,
                            "signal": signal or "none"}}
```

- [ ] **Step 6: Add the CLI flag to `precon.py`**

In `main()`, after the `--out` argument add:

```python
    ap.add_argument("--design", action="store_true",
                    help="Design mode: Claude designs the deck from the commander outward (~$1, 3-4 min, cached)")
    ap.add_argument("--signal", default="none",
                    help="Design mode: what draws you to the commander: ability, art, lore or theme:<text>")
```

Right after `cdb = builder.CardDB()` add:

```python
    if a.design:
        return design_cli(cdb, model, a)
```

Add this function above `main()`:

```python
def design_cli(cdb, model, a):
    from pcb import designer, designmode, taste
    designer.load_env(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
    ok, why = designer.available()
    if not ok:
        sys.exit(why + " (run with .venv/bin/python)")
    name = a.commander or ask("Commander name", None, False)
    if not name:
        sys.exit("No commander given.")
    st = designmode.run(cdb, model, name, a.partner, a.bracket or 2, a.max_price or None, signal=a.signal,
                        taste_summary=taste.Taste().summary(), progress=lambda s, m: print("  [%s] %s" % (s, m)))
    dm, br = st["design_mode"], st["design_mode"]["identity"]["brief"]
    c = dm["concept"] or {}
    print("\n" + BAR + "\n" + (c.get("name") or st["info"]["names"][0]) + "\n" + BAR)
    print("  " + (c.get("design_identity") or br["interpretation"]["claim"]))
    print("  Core loop: " + (c.get("core_loop") or br["resource_loop"]))
    print("  Direction %s: %s" % (dm["identity"]["directions"]["chosen"], dm["identity"]["directions"]["why"]))
    result = {"info": st["info"], "skeleton": st["skel"], "deck": st["deck"], "theme": None, "bracket": st["bracket"],
              "engine": st["engine"], "creativity": 0}
    show_deck(result)
    if dm["signature"]:
        print("\n  Signature choices:")
        for s in dm["signature"]:
            print("    * %s (%s): %s" % (s["name"], s["role"], s["concept_link"]))
    rep = dm["report"]
    print("\n  %d cards. Roles: %s. Jobs: %s." % (
        rep["total"], ", ".join("%s %d/%d" % (r["role"], r["have"], r["target"]) for r in rep["roles"]),
        ", ".join("%s %d (%d-%d)" % (j["id"], j["have"], j["min"], j["max"]) for j in rep["jobs"])))
    for line in rep["issues"] + rep["limitations"] + ["rejected %s: %s" % (r.get("add"), r["reason"])
                                                      for r in rep["rejected"]]:
        print("  ! " + line)
    print("  Cost: $%.2f. %s" % (rep["cost_usd"], rep["note"]))
    print("\n" + builder.to_text(result))
```

- [ ] **Step 7: Run the tests**

Run: `.venv/bin/python -m unittest tests.test_designmode tests.test_taste -v`
Expected: all PASS.
Run: `.venv/bin/python precon.py --help | grep -A1 design`
Expected: shows `--design` and `--signal`.

- [ ] **Step 8: Gate and commit**

Run: `.venv/bin/python -m unittest discover -s tests -t .` → OK.

```bash
git add pcb/designmode.py pcb/taste.py precon.py tests/helpers.py tests/test_designmode.py tests/test_taste.py
git commit -m "Run Design mode end to end, with a CLI flag and mode-tagged taste events

designmode.run chains identity, discovery, scoring, assembly and curation,
reports each stage, and returns the code-built draft with a limitation if the
curation call fails. precon.py --design runs it from the terminal.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 8: Web API (`app.py`)

**Files:**
- Modify: `app.py` (imports, startup globals, `deck_entry`, `build_payload`, `api_build`, new `start_design` / `api_progress` / `_design_alternatives`, `api_alternatives`, `_swap`, `api_vote`, `api_design`, `do_GET`)
- Test: `tests/test_app_design.py`

**Interfaces:**
- Consumes: `designmode.run` (Task 7), `discover.FlavorIndex`, `claude.ClaudeError`.
- Produces (HTTP):
  - `POST /api/build {mode: "design", commander, partner, bracket, max_price, signal}` → `{"build_id", "pending": true}` (400 if the designer isn't available)
  - `GET /api/progress?build_id=` → `{"stage", "message", "error"}`, or `{"stage": "done", "message", "build": <build payload>}`. Unknown id → 400 `{"error"}`.
  - Build payload gains `mode` (`"precon"`|`"design"`) and `design_mode` (the state's `design_mode`). Deck entries gain `jobs`, `mtrd` (`[M,T,R,D]` or null), `total`, `found_by` (pipeline names).
  - `POST /api/alternatives` on a Design build returns unplayed candidates sharing the card's job (role slots: must carry the role), ordered by total, `tag: "design"`.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_app_design.py`:

```python
"""Design mode through the web API: background job, progress, payload, alternatives, swaps. Offline."""
import copy
import os
import tempfile
import time
import unittest
from unittest import mock

os.environ.setdefault("PCB_NO_VENV", "1")
import app  # noqa: E402  (loads the card DB once, ~1s)
from pcb import claude, taste  # noqa: E402
from tests import helpers  # noqa: E402


def wait(build_id):
    for _ in range(200):
        p = app.api_progress(build_id)
        if p["stage"] in ("done", "error"):
            return p
        time.sleep(0.05)
    raise AssertionError("design job never finished")


class DesignApi(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        for p in (mock.patch.object(app, "prefetch_images", lambda urls: None),
                  mock.patch.object(app, "TASTE", taste.Taste(os.path.join(self.tmp.name, "t.jsonl"))),
                  mock.patch.object(app.designer, "available", lambda: (True, None)),
                  mock.patch.object(app.builder, "find_combos", return_value=[])):
            p.start()
            self.addCleanup(p.stop)

    def start(self, run=None):
        run = run or (lambda *a, **k: copy.deepcopy(helpers.design_state()))
        with mock.patch.object(app.designmode, "run", run):
            out = app.api_build({"mode": "design", "commander": "Anowon, the Ruin Thief", "bracket": 2,
                                 "max_price": 25, "signal": "art"})
            self.assertTrue(out["pending"])
            return out["build_id"], wait(out["build_id"])

    def test_design_build_finishes_with_design_payload(self):
        build_id, p = self.start()
        self.assertEqual(p["stage"], "done")
        b = p["build"]
        self.assertEqual((b["mode"], b["creativity_name"]), ("design", "Design mode"))
        self.assertEqual(b["design_mode"]["concept"]["name"], "Library Heist")
        scored = [e for e in b["deck"] if e["total"] is not None]
        self.assertTrue(scored)
        self.assertEqual(len(scored[0]["mtrd"]), 4)
        self.assertTrue(scored[0]["found_by"])

    def test_signal_and_options_reach_the_run(self):
        seen = {}

        def run(*a, **k):
            seen.update(k, args=a)
            return copy.deepcopy(helpers.design_state())
        self.start(run)
        self.assertEqual(seen["signal"], "art")
        self.assertEqual(seen["args"][2:5], ("Anowon, the Ruin Thief", None, 2))

    def test_run_failure_becomes_an_error_stage(self):
        def boom(*a, **k):
            raise claude.ClaudeError("Rate limited by the Anthropic API.")
        _, p = self.start(boom)
        self.assertEqual(p["stage"], "error")
        self.assertIn("Rate limited", p["error"])

    def test_unknown_build_progress_is_a_clear_error(self):
        with self.assertRaises(ValueError) as cm:
            app.api_progress("nope")
        self.assertIn("build again", str(cm.exception))

    def test_unavailable_designer_refuses_design_mode(self):
        with mock.patch.object(app.designer, "available", lambda: (False, "No API key")):
            with self.assertRaises(ValueError):
                app.api_build({"mode": "design", "commander": "Anowon, the Ruin Thief"})

    def test_alternatives_share_the_job_and_swap_logs_design_mode(self):
        build_id, p = self.start()
        card = next(e for e in p["build"]["deck"] if e["slot"] == "synergy" and e["jobs"])
        alts = app.api_alternatives({"build_id": build_id, "name": card["name"]})["alternatives"]
        self.assertTrue(alts)
        state = app._state(build_id)
        pool = {e["name"]: e for e in state["pool"]}
        for a in alts:
            self.assertTrue(set(pool[a["name"]]["jobs"]) & set(card["jobs"]), a["name"])
        self.assertEqual(alts, sorted(alts, key=lambda a: -a["score"]))
        app.api_swap({"build_id": build_id, "old": card["name"], "new": alts[0]["name"], "tag": "design"})
        self.assertEqual(app.TASTE.events[-1]["mode"], "design")
        new = next(e for e in state["deck"] if e["name"] == alts[0]["name"])
        self.assertEqual(new["jobs"], pool[alts[0]["name"]]["jobs"])

    def test_claude_designer_pass_is_refused_on_design_builds(self):
        build_id, _ = self.start()
        with self.assertRaises(ValueError):
            app.api_design({"build_id": build_id})


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run and confirm failure**

Run: `.venv/bin/python -m unittest tests.test_app_design -v`
Expected: FAIL/ERROR. `api_build` ignores `mode`, and `api_progress` doesn't exist.

- [ ] **Step 3: Implement the API**

In `app.py`:

1. Imports: `from pcb import art, builder, claude, creative, designer, designmode, discover, net, roles, taste  # noqa: E402`
2. After `MAX_BUILDS = 30`:

```python
PROGRESS = collections.OrderedDict()  # build_id -> {"stage", "message", "error"} for Design-mode jobs
FLAVOR = discover.FlavorIndex()  # flavor text + set families from data/arts.db, for Design mode's flavor pipeline
```

3. In `deck_entry`, add to the returned dict:

```python
            "jobs": e.get("jobs") or [], "mtrd": [e[k] for k in ("M", "T", "R", "D")] if "M" in e else None,
            "total": e.get("total"), "found_by": list(dict.fromkeys(p["name"] for p in e.get("pipelines") or [])),
```

4. In `build_payload`, replace `"creativity_name": creative.LEVELS[state["creativity"]][0],` with:

```python
            "creativity_name": "Design mode" if state.get("mode") == "design"
            else creative.LEVELS[state["creativity"]][0],
            "mode": state.get("mode", "precon"), "design_mode": state.get("design_mode"),
```

5. Add below `api_build` (and make `api_build` start with `if body.get("mode") == "design": return start_design(body)`):

```python
def _store(build_id, state):
    with BUILDS_LOCK:
        BUILDS[build_id] = state
        while len(BUILDS) > MAX_BUILDS:
            BUILDS.popitem(last=False)


def start_design(body):
    """Design mode takes minutes, so it runs in a thread; the UI polls /api/progress."""
    ok, why = designer.available()
    if not ok:
        raise ValueError("Design mode needs Claude. " + why)
    bracket = int(body.get("bracket") or 2)
    max_price = float(body.get("max_price") or 0) or None
    build_id = uuid.uuid4().hex[:12]
    prog = {"stage": "identity", "message": "Reading the commander", "error": None}
    with BUILDS_LOCK:
        PROGRESS[build_id] = prog
        while len(PROGRESS) > MAX_BUILDS:
            PROGRESS.popitem(last=False)

    def work():
        try:
            st = designmode.run(CDB, MODEL, body["commander"], body.get("partner") or None, bracket, max_price,
                                signal=body.get("signal"), taste_summary=TASTE.summary(), flavor=FLAVOR,
                                progress=lambda stage, message: prog.update(stage=stage, message=message))
            st.update(lock=threading.Lock(), arts={}, art_mine=set())
            refresh_arts(st)
            prefetch_images(shown_images(st))
            _store(build_id, st)
            prog.update(stage="done", message="Done")
        except (claude.ClaudeError, ValueError) as e:
            prog.update(stage="error", error=str(e))
        except Exception as e:  # keep the server alive; show the error in the UI
            traceback.print_exc()
            prog.update(stage="error", error="%s: %s" % (type(e).__name__, re.sub(r"\s+", " ", str(e))[:300]))

    threading.Thread(target=work, daemon=True).start()
    return {"build_id": build_id, "pending": True}


def api_progress(build_id):
    with BUILDS_LOCK:
        prog = PROGRESS.get(build_id)
        state = BUILDS.get(build_id)
    if prog is None:
        raise ValueError("That build is unknown or expired. Please build again.")
    if prog["stage"] == "done" and state:
        return {"stage": "done", "message": prog["message"], "build": build_payload(build_id, state)}
    return dict(prog)
```

   Also change the end of the existing `api_build` to use `_store(build_id, state)` instead of its inline
   `with BUILDS_LOCK:` block.

6. Alternatives and swaps. Add:

```python
def _design_alternatives(state, old, used):
    """Unplayed scored candidates that share the card's theme job (a role slot must keep its role), best first."""
    jobs = set(old.get("jobs") or [])

    def fits(e):
        if e["name"] in used or "total" not in e:
            return False
        if old["slot"] != "synergy" and old["slot"] not in e["roles"]:
            return False
        return bool(jobs & set(e["jobs"])) if jobs else True
    return sorted(filter(fits, state["pool"]), key=lambda e: -e["total"])[:10]
```

   In `api_alternatives`, right after `want_land = old["slot"] == "land"`:

```python
    if state.get("mode") == "design" and not want_land:
        alts = _design_alternatives(state, old, used)
        prefetch_images([e["card"].get("image") for e in alts])
        return {"for": old["name"], "slot": old["slot"],
                "alternatives": [dict(card_summary(e["card"]), why=e["reason"], tag="design", score=e["total"])
                                 for e in alts]}
```

   In `_swap`, replace the `entry = {...}` assignment's `"why": _alt_reason(new, "proven", state["info"]) or "your pick",` with
   `"why": (new.get("reason") if state.get("mode") == "design" else _alt_reason(new, "proven", state["info"])) or "your pick",`.
   After the `entry["label"] = ...` line add:

```python
    entry.update({k: new[k] for k in ("jobs", "M", "T", "R", "D", "total", "pipelines", "reason") if k in new})
```

   Change the `TASTE.record_swap(...)` call to pass `mode=state.get("mode")`. In `api_vote`, change
   `TASTE.record_vote(... entry.get("tag"))` to `TASTE.record_vote(..., entry.get("tag"), mode=state.get("mode"))`.

7. In `api_design`, right after `state = _state(body["build_id"])`:

```python
    if state.get("mode") == "design":
        raise ValueError("Design-mode decks are already designed by Claude.")
```

8. In `Handler.do_GET`, after the `/api/search` branch:

```python
        if url.path == "/api/progress":
            try:
                return self._send(200, api_progress(parse_qs(url.query).get("build_id", [""])[0]))
            except ValueError as e:
                return self._send(400, {"error": str(e)})
```

- [ ] **Step 4: Run the tests**

Run: `.venv/bin/python -m unittest tests.test_app_design -v`
Expected: all PASS.

- [ ] **Step 5: Gate and commit**

Run: `.venv/bin/python -m unittest discover -s tests -t .` → OK.

```bash
git add app.py tests/test_app_design.py
git commit -m "Serve Design mode from the web API as a background job

POST /api/build with mode=design starts the run in a thread; GET /api/progress
reports the real stage and returns the build when done. Payloads carry the
design report and per-card scores, alternatives share the card's theme job,
and swaps and votes are tagged with the mode in the taste log.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 9: Live smoke test (needs the user's OK, about $1)

**Files:** none changed unless the run exposes a bug (then fix it with a test, in its own commit).

- [ ] **Step 1: Ask the user**

Say: "Ready for one live Design build of Ygra, Eater of All from the terminal. It's three Claude calls, about $1 and
3–4 minutes, and the results are cached so the browser check afterwards is free. OK to run?" Wait for a clear yes.

- [ ] **Step 2: Run it**

Run (timeout 600000 ms): `.venv/bin/python precon.py "Ygra, Eater of All" --design --yes`
Expected: six `[stage]` lines in order, the deck, signature choices, a line with `100 cards`, role counts equal to
targets, job counts, `Cost: $…`, and `Theorycrafted; not playtested or simulated.`

- [ ] **Step 3: Check the result**

Check:
- 100 cards, no `!` issues lines (limitations are fine; read them).
- Every signature choice is in the decklist.
- The run used the art (no "art couldn't be loaded" limitation) and the scorer covered the pool (no large
  "got no score" count).
- Report to the user: cost, time, deck name, 3 signature picks, any limitations or rejected changes.

If a stage errors (for example a schema the API rejects), fix it in the owning module, add a regression test with the
fake client, rerun the gate, commit, and rerun the smoke test. Ask the user again only if the rerun costs more than the
cached stages.

---

### Task 10: Web UI

**Files:**
- Modify: `web/index.html` (step 2: mode switch, draw-signal row, wrappers)
- Modify: `web/app.js` (state, step 2 rendering, Design build + polling, Design panel, row chips)
- Modify: `web/app.css` (a few classes)
- Create: `.claude/launch.json` (if missing)

**Interfaces:**
- Consumes: the API from Task 8.

- [ ] **Step 1: `web/index.html`**

In step 2:
- Wrap the Theme block (`<h3>Theme</h3>`, its hint `<p>`, and `<div class="themes" id="themes"></div>`) in
  `<div id="themeOpts"> … </div>`.
- Wrap the Creativity block (from `<h3>Creativity</h3>` through `<p class="hint" id="designerOff" hidden></p>`) in
  `<div id="preconOpts"> … </div>`.
- Directly above `<div id="preconOpts">` insert:

```html
          <h3>Mode</h3>
          <div class="levels modes" id="modes"></div>
          <p class="hint" id="modeHint"></p>
          <div id="designOpts" hidden>
            <h3>What draws you to this commander? <small class="hint">(optional)</small></h3>
            <div class="levels" id="signals"></div>
            <input id="signalTheme" type="text" placeholder="e.g. a hungry cat eating the whole world" hidden>
          </div>
```

- [ ] **Step 2: `web/app.js`, constants and state**

Below `const LEVELS = [...]` add:

```js
const MODES = [
  { id: "precon", name: "Precon", small: "instant", desc: "Build it the way Wizards would ship it: EDHREC staples and reprint habits, then optional creative swaps." },
  { id: "design", name: "Design from the commander", small: "Claude · 3–4 min", desc: "Claude reads the commander first (rules text, art, story), then finds, scores and compares cards for its identity on a proven skeleton. Roughly $1 a deck (the exact cost is shown); rebuilding the same deck is free." },
];
const SIGNALS = [
  { id: "none", name: "Nothing in particular" }, { id: "ability", name: "Its ability" },
  { id: "art", name: "Its art or vibe" }, { id: "lore", name: "Its character or lore" }, { id: "theme", name: "A theme…" },
];
const DESIGN_STAGES = [
  ["identity", "Reading the commander: rules text, art and story"],
  ["discovery", "Finding candidates through six pipelines"],
  ["scoring", "Scoring candidates on mechanics, theme, role and distinctiveness"],
  ["assembly", "Assembling the draft on the precon skeleton"],
  ["curation", "Comparing cards for each job and writing the reasons"],
];
const CLAIM_LABELS = { "card-data": "on the card", "model-recall": "from memory, unverified", interpretation: "interpretation" };
```

In `const state = {...}` add `mode: "precon", signal: "none", signalTheme: "",`.

- [ ] **Step 3: `web/app.js`, step 2 rendering**

At the end of `renderStep2()`, just before `renderPrice();`, add:

```js
  if (!state.designer.available) state.mode = "precon";
  $("#modes").innerHTML = MODES.map((m) => `
    <button type="button" class="level ${m.id === state.mode ? "sel" : ""}" data-id="${m.id}" ${m.id === "design" && !state.designer.available ? "disabled" : ""}>
      <b>${esc(m.name)}</b><small>${esc(m.small)}</small>
    </button>`).join("");
  $("#modes").querySelectorAll(".level").forEach((b) => (b.onclick = () => { state.mode = b.dataset.id; renderStep2(); }));
  const design = state.mode === "design";
  $("#modeHint").textContent = MODES.find((m) => m.id === state.mode).desc +
    (state.designer.available ? "" : " Design mode is off: " + (state.designer.reason || "Claude isn't set up."));
  $("#designOpts").hidden = !design;
  $("#preconOpts").hidden = design;
  $("#themeOpts").hidden = design;
  $("#signals").innerHTML = SIGNALS.map((s) => `
    <button type="button" class="level ${s.id === state.signal ? "sel" : ""}" data-id="${s.id}"><b>${esc(s.name)}</b></button>`).join("");
  $("#signals").querySelectorAll(".level").forEach((b) => (b.onclick = () => { state.signal = b.dataset.id; renderStep2(); }));
  $("#signalTheme").hidden = state.signal !== "theme";
  $("#signalTheme").value = state.signalTheme;
  $("#buildBtn").textContent = design ? "Design my deck" : "Build my precon";
```

Next to the existing `$("#useDesigner").onchange = ...` line add:

```js
$("#signalTheme").oninput = (e) => (state.signalTheme = e.target.value);
```

- [ ] **Step 4: `web/app.js`, Design build and polling**

At the very top of `async function build() {` add `if (state.mode === "design") return buildDesign();`. Below
`runDesigner` add:

```js
async function buildDesign() {
  const theme = state.signalTheme.trim();
  const signal = state.signal === "theme" ? (theme ? "theme:" + theme : "none") : state.signal;
  showStages(DESIGN_STAGES.map(([, label]) => label));
  try {
    const start = await api("/api/build", { mode: "design", commander: state.commander, partner: state.partner,
      bracket: state.bracket, max_price: state.maxPrice, signal });
    const res = await pollDesign(start.build_id);
    state.build = res;
    state.swapped = new Set();
    state.designing = false;
    state.designError = null;
    renderStep3();
    goto(3);
    const r = res.design_mode.report;
    toast(`Designed “${(res.design_mode.concept || {}).name || res.info.names[0]}” · ${r.cost_usd ? "$" + r.cost_usd.toFixed(2) : "from cache, no charge"}`);
  } catch (e) {
    toast(e.message, true);
  } finally { hideLoading(); }
}

async function pollDesign(buildId) {
  for (;;) {
    await new Promise((r) => setTimeout(r, 2000));
    const p = await api("/api/progress?build_id=" + encodeURIComponent(buildId));
    if (p.stage === "done") return p.build;
    if (p.stage === "error") throw new Error(p.error || "Design failed");
    markStage(DESIGN_STAGES.findIndex(([id]) => id === p.stage), p.message);
  }
}
```

Next to `showLoading` add:

```js
function showStages(steps) {
  clearTimeout(showLoading._t);
  $("#loadSteps").innerHTML = steps.map((s) => `<li>${esc(s)}</li>`).join("");
  $("#loading").hidden = false;
  markStage(0);
}
function markStage(i, message) {
  const lis = [...$("#loadSteps").children];
  lis.forEach((li, j) => { li.className = j < i ? "done" : j === i ? "on" : ""; });
  if (message && lis[i]) lis[i].textContent = message;
}
```

- [ ] **Step 5: `web/app.js`, Design panel and row chips**

In `renderConcept()`, right after `clearInterval(renderConcept._t);` add:

```js
  if (state.build && state.build.mode === "design") return renderDesignPanel();
```

Add these functions below `renderConcept`:

```js
const claimLi = (c) => c && c.claim ? `<li>${esc(c.claim)} <span class="claim ${esc(c.label)}">${esc(CLAIM_LABELS[c.label] || c.label)}</span></li>` : "";

function renderDesignPanel() {
  const el = $("#concept"), b = state.build, dm = b.design_mode, id = dm.identity, br = id.brief, c = dm.concept || {}, rep = dm.report;
  el.hidden = false;
  el.className = "concept design";
  const dirName = { A: "A · Proven engine", B: "B · Thematic", C: "C · Hybrid" };
  const dir = (k) => `<div class="${k === "C" ? "chosen" : ""}"><h4>${dirName[k]}${k === "C" ? ` <small>(${esc(id.directions.chosen)})</small>` : ""}</h4><p>${esc(id.directions[k].summary)}</p></div>`;
  el.innerHTML = `
    <p class="eyebrow">Design mode · built from the commander outward</p>
    <h3>${esc(c.name || b.info.names[0])}</h3>
    ${dm.curated ? "" : `<p class="warn">Curation didn't run, so this is the code-built draft with the scorer's reasons.</p>`}
    <p class="pitch">${esc(c.design_identity || br.interpretation.claim)}</p>
    <div class="concept-grid">
      <div><h4>Core loop</h4><p>${esc(c.core_loop || br.resource_loop)}</p>${c.win_plan ? `<p>${esc(c.win_plan)}</p>` : ""}</div>
      <div><h4>Identity</h4><p>${esc(br.mechanical_thesis)}</p><ul>${br.tone.map(claimLi).join("")}${br.lore.map(claimLi).join("")}${claimLi(br.interpretation)}</ul></div>
      <div><h4>Risks</h4><ul>${br.risks.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>
    </div>
    <details><summary>Directions considered (chose ${esc(id.directions.chosen)})</summary>
      <div class="concept-grid">${["A", "B", "C"].map(dir).join("")}</div><p>${esc(id.directions.why)}</p></details>
    ${dm.signature.length ? `<details open><summary>Signature choices (${dm.signature.length})</summary><ul>${dm.signature.map((s) =>
      `<li><b>${esc(s.name)}</b> · ${esc(s.role)}: ${esc(s.concept_link)}${s.over ? ` <i>Chosen over ${esc(s.over)}.</i>` : ""}</li>`).join("")}</ul></details>` : ""}
    ${dm.selections.length ? `<details><summary>Choices by job (${dm.selections.length})</summary><table class="compare sel">
      <tr><th>Job</th><th>Strongest</th><th>Most thematic</th><th>Balanced</th><th>Chosen</th></tr>
      ${dm.selections.map((s) => `<tr><td>${esc(s.job)}<br><small>${esc(s.function)}</small></td><td>${esc(s.strongest)}</td><td>${esc(s.most_thematic)}</td><td>${esc(s.balanced)}</td>
        <td><b>${esc(s.chosen)}</b><br><small>${esc(s.why)} ${esc(s.tradeoff)}</small></td></tr>`).join("")}</table></details>` : ""}
    ${dm.alternatives.length ? `<details><summary>Alternatives worth considering</summary><ul>${dm.alternatives.map((a) =>
      `<li><b>${esc(a.name)}</b> <span class="claim">${esc(a.kind.replace("_", " "))}</span> instead of ${esc(a.instead_of)}: ${esc(a.tradeoff)}</li>`).join("")}</ul></details>` : ""}
    <details><summary>Validation &amp; confidence</summary><ul>
      <li>${rep.total} cards${rep.issues.length ? ": " + esc(rep.issues.join("; ")) : `, legal at bracket ${b.bracket}`}</li>
      <li>Roles: ${rep.roles.map((r) => `${esc(r.role)} ${r.have}/${r.target}`).join(" · ")}</li>
      <li>Jobs: ${rep.jobs.map((j) => `${esc(j.name)} ${j.have} (target ${j.min}–${j.max})`).join(" · ")}</li>
      <li>Combo check: ${esc(rep.combo_check)}</li>
      <li>${rep.recall_claims} of ${rep.claims} identity claims come from Claude's memory and aren't verified.</li>
      ${rep.edhrec_date ? `<li>EDHREC data fetched ${esc(rep.edhrec_date)}.</li>` : ""}
      ${rep.limitations.map((l) => `<li class="rej">${esc(l)}</li>`).join("")}
      ${dm.rejected.map((r) => `<li class="rej">Rejected ${esc(r.add || "")}${r.cut ? ` for ${esc(r.cut)}` : ""}: ${esc(r.reason)}</li>`).join("")}
      <li><i>${esc(rep.note)}</i></li></ul></details>
    <p class="meta">${Object.entries(rep.calls).map(([k, v]) => `${esc(k)} ${v.cached ? "cached" : `$${v.cost_usd.toFixed(2)} · ${v.seconds}s`}`).join(" · ")}</p>`;
}

function designChip(e) {
  const [m, t, r, d] = e.mtrd || [];
  const tip = `Mechanics ${m}/5 · Theme ${t}/5 · Role ${r}/5 · Distinctive ${d}/5` +
    (e.jobs.length ? `\nJobs: ${e.jobs.join(", ")}` : "") + (e.found_by.length ? `\nFound by: ${e.found_by.join(", ")}` : "");
  return `<span class="mtrd" title="${esc(tip)}">${Math.round(e.total)}</span>`;
}
```

In the deck row template in `renderStep3`:
- After `${tagChip(e.tag)}` insert `${e.total != null ? designChip(e) : ""}`.
- Change `${["engine", "spice"].includes(e.tag) ? voteButtons(e) : ""}` to
  `${["engine", "spice", "design"].includes(e.tag) ? voteButtons(e) : ""}`.

In `openSwap`, change the hint line to be mode-aware:

```js
          <p class="hint">${state.build.mode === "design" ? "Unplayed candidates that do the same job, best design score first." : "WotC leads iterate on lists. Pick a replacement below, ranked by the same scoring the builder uses."}</p>
```

- [ ] **Step 6: `web/app.css`**

Append:

```css
.levels.modes { grid-template-columns: repeat(2, 1fr); }
#signals { grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); }
.level:disabled { opacity: .45; cursor: not-allowed; }
#signalTheme { margin-top: 8px; width: 100%; }
.mtrd { display: inline-block; margin-left: 6px; padding: 0 5px; border: 1px solid var(--gold); border-radius: 4px; font-size: 10px; color: var(--gold); }
.claim { display: inline-block; margin-left: 4px; padding: 0 5px; border: 1px solid var(--muted); border-radius: 4px; font-size: 10px; color: var(--muted); }
.claim.card-data { border-color: var(--engine); color: var(--engine); }
.claim.model-recall { border-color: var(--spice); color: var(--spice); }
.concept .warn { color: var(--spice); }
.concept .chosen h4 { color: var(--gold); }
@media (max-width: 640px) { .levels.modes { grid-template-columns: 1fr; } }
```

Check that `--gold`, `--muted`, `--engine` and `--spice` are defined in `app.css` (`grep -n "\-\-engine:" web/app.css`).
If one has a different name, use the existing one.

- [ ] **Step 7: Verify in the browser**

If `.claude/launch.json` doesn't exist, create it:

```json
{
  "version": "0.0.1",
  "configurations": [
    { "name": "precon", "runtimeExecutable": "python3", "runtimeArgs": ["app.py"], "port": 8000 }
  ]
}
```

Start it with `preview_start {name: "precon"}`. Then:
1. Step 1: search "Ygra", pick it. Step 2: the Mode row shows two buttons; Design is enabled.
2. Click Design: Theme and Creativity hide, the signal row shows; "A theme…" reveals the text box; the button reads
   "Design my deck".
3. Leave signal "Nothing in particular", bracket 2, budget 25, and click Design my deck. This should be served from
   the Task 9 cache (no charge). Confirm the overlay steps advance and step 3 renders.
4. `read_page`: the Design panel shows the name, identity with claim chips, Directions, Signature choices,
   Validation & confidence with "Theorycrafted; not playtested or simulated."; rows show score chips.
5. Open a theme card's swap dialog: alternatives appear with the Design hint; swap one; the row updates.
6. Switch back to Precon and build: the old flow still works (Claude designer pass included if enabled).
7. `read_console_messages` with `onlyErrors: true`: no errors. `resize_window` mobile: no horizontal scroll in step 2.
8. Screenshot step 3 for the user.

If the Ygra build isn't served from cache (for example the taste log changed since Task 9), stop and ask the user
before spending again.

- [ ] **Step 8: Gate and commit**

Run: `.venv/bin/python -m unittest discover -s tests -t .` → OK.

```bash
git add web/index.html web/app.js web/app.css .claude/launch.json
git commit -m "Add Design mode to the web UI

A mode switch and optional 'what draws you' row on step 2; Design builds poll
the real stage; step 3 shows the identity with labelled claims, directions,
signature choices, per-job comparisons, alternatives and the confidence
report, plus a score chip on every scored card.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

(Leave `.claude/launch.json` out of `git add` if it already existed and you didn't change it.)

---

### Task 11: Blind panel judge (`scripts/judge.py`)

**Files:**
- Create: `scripts/judge.py`
- Modify: `.gitignore` (add `data/judge/`)
- Test: `tests/test_judge.py`

**Interfaces:**
- Consumes: `designmode.run`, `builder.build`, `designer.design`, `claude.call`.
- Produces: `judge.PANEL`, `judge.DIMS`, `judge.decklist(info, deck) -> str`, `judge.blind_pair(design_text, precon_text, seed) -> (body, key)`, `judge.unblind(result, key) -> {"design": scores, "precon": scores}`, `judge.verdict(rows) -> {"commanders", "creative_wins", "needed", "function_gap", "pass"}`.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_judge.py`:

```python
"""scripts/judge.py: the blinding and the success bar (the paid calls are not exercised here)."""
import importlib.util
import os
import unittest

from tests import helpers

_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "judge.py")
_spec = importlib.util.spec_from_file_location("judge", _path)
judge = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(judge)


def scores(**kw):
    base = {d: 3 for d in judge.DIMS}
    base.update(kw)
    return base


class Judge(unittest.TestCase):
    def test_blind_pair_is_repeatable_and_shuffles(self):
        a = judge.blind_pair("DESIGN", "PRECON", "Ygra")
        self.assertEqual(a, judge.blind_pair("DESIGN", "PRECON", "Ygra"))
        orders = {judge.blind_pair("DESIGN", "PRECON", s)[1]["1"] for s in ("a", "b", "c", "d", "e", "f", "g", "h")}
        self.assertEqual(orders, {"design", "precon"})
        body, key = a
        self.assertIn("# Deck 1", body)
        self.assertEqual(set(key.values()), {"design", "precon"})

    def test_unblind_maps_back(self):
        key = {"1": "precon", "2": "design"}
        result = {"decks": [dict(scores(flavor=5), deck="2", notes="n"), dict(scores(), deck="1", notes="m")]}
        out = judge.unblind(result, key)
        self.assertEqual(out["design"]["flavor"], 5)
        self.assertEqual(out["precon"]["flavor"], 3)

    def test_verdict(self):
        win = {"scores": {"design": scores(flavor=4, surprise=4), "precon": scores()}}
        lose = {"scores": {"design": scores(flavor=2), "precon": scores()}}
        self.assertTrue(judge.verdict([win] * 6 + [lose] * 2)["pass"])
        self.assertFalse(judge.verdict([win] * 5 + [lose] * 3)["pass"])
        weak = {"scores": {"design": scores(flavor=4, function=2), "precon": scores(function=3)}}
        v = judge.verdict([weak] * 8)
        self.assertEqual((v["creative_wins"], v["function_gap"], v["pass"]), (8, -1.0, False))

    def test_decklist_hides_reasons_and_scores(self):
        st = helpers.design_state()
        text = judge.decklist(st["info"], st["deck"])
        self.assertTrue(text.startswith("Commander: Anowon, the Ruin Thief"))
        self.assertNotIn("fake reason", text)
        self.assertNotIn("proven", text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run and confirm failure**

Run: `.venv/bin/python -m unittest tests.test_judge -v`
Expected: ERROR, `FileNotFoundError` for `scripts/judge.py`.

- [ ] **Step 3: Implement `scripts/judge.py`**

```python
#!/usr/bin/env python3
"""Blind panel judge for Design mode (docs/superpowers/specs/2026-10-13-design-mode-design.md, Testing).

For each panel commander: build a Design-mode deck and a Precon Level-2 deck with the Claude designer, strip every
explanation, shuffle the pair, and ask a separate Claude call to score both 1-5 on function, synergy, flavor, surprise
and coherence. It costs money: it prints an estimate and needs --yes. Results go to data/judge/<timestamp>.json.

    .venv/bin/python scripts/judge.py --yes [--max-usd 15] [--only "Ygra, Eater of All"]

Known bias: the judge is the same model family as the designer. The user's own ratings break ties.
"""
import argparse
import json
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pcb import builder, claude, designer, designmode, net, roles  # noqa: E402

PANEL = ["Ygra, Eater of All", "Anowon, the Ruin Thief", "Krenko, Mob Boss", "Kenrith, the Returned King",
         "Gyome, Master Chef", "Tifa Lockhart", "Hashaton, Scarab's Fist", "The Wise Mothman"]
DIMS = ["function", "synergy", "flavor", "surprise", "coherence"]
CREATIVE = ["flavor", "surprise", "coherence"]
EST_PER_COMMANDER = 1.8
OUT_DIR = os.path.join(net.DATA, "judge")
CACHE_DIR = os.path.join(net.CACHE, "judge")

SYSTEM = """You judge two Commander decklists built for the same commander at the same power level (Bracket 2). \
Score each deck 1-5 on: function (mana, curve, interaction, card flow: can it execute its plan and win), synergy \
(cards work with the commander and with each other), flavor (the deck expresses the commander's identity and \
character in how it plays, not only in names), surprise (interesting choices a player wouldn't find alone that still \
do something), coherence (one clear plan; few cards that feel random). You see only the lists. Be strict and use the \
whole scale; a typical retail precon is a 3."""

SCHEMA = {"type": "object", "properties": {"decks": {"type": "array", "items": {"type": "object", "properties": dict(
    {"deck": {"type": "string", "enum": ["1", "2"]}, "notes": {"type": "string"}},
    **{d: {"type": "integer"} for d in DIMS}), "required": ["deck"] + DIMS + ["notes"], "additionalProperties": False}}},
    "required": ["decks"], "additionalProperties": False}


def decklist(info, deck):
    """Plain list grouped by card type: no slots, tags, scores or reasons."""
    groups = {}
    for e in deck:
        tl = e["card"].get("type_line") or ""
        t = "Land" if "Basic" in tl or not tl else roles.primary_type(e["card"])
        groups.setdefault(t, []).append((e["name"], e["qty"]))
    lines = ["Commander: " + " + ".join(info["names"])]
    for t in sorted(groups):
        lines.append("\n%s (%d)" % (t, sum(q for _, q in groups[t])))
        lines += ["%d %s" % (q, n) for n, q in sorted(groups[t])]
    return "\n".join(lines)


def blind_pair(design_text, precon_text, seed):
    """(prompt body, {"1": "design"|"precon", "2": ...}); order is random but repeatable per seed."""
    order = ["design", "precon"]
    random.Random(seed).shuffle(order)
    texts = {"design": design_text, "precon": precon_text}
    body = "\n\n".join("# Deck %d\n%s" % (i + 1, texts[k]) for i, k in enumerate(order))
    return body, {str(i + 1): k for i, k in enumerate(order)}


def unblind(result, key):
    out = {}
    for d in result.get("decks") or []:
        if d.get("deck") in key:
            out[key[d["deck"]]] = dict({k: d[k] for k in DIMS}, notes=d.get("notes", ""))
    return out


def verdict(rows):
    """Pass = Design >= Precon on flavor, surprise and coherence for >= 6/8 of the panel, and mean function no more
    than 0.5 below Precon's."""
    scored = [r for r in rows if "design" in r["scores"] and "precon" in r["scores"]]
    wins = sum(1 for r in scored if all(r["scores"]["design"][d] >= r["scores"]["precon"][d] for d in CREATIVE))
    need = -(-6 * len(scored) // 8)  # ceil(6/8 of the panel)

    def mean(k):
        return sum(r["scores"][k]["function"] for r in scored) / max(1, len(scored))
    gap = round(mean("design") - mean("precon"), 2) if scored else 0.0
    return {"commanders": len(scored), "creative_wins": wins, "needed": need, "function_gap": gap,
            "pass": bool(scored) and wins >= need and gap >= -0.5}


def precon_deck(cdb, model, name):
    res = builder.build(cdb, model, name, bracket=2, max_price=25.0, creativity=2)
    out = designer.design(cdb, dict(res, max_price=25.0), "")
    return res["info"], out["deck"], 0.0 if out["cached"] else out["cost_usd"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--yes", action="store_true", help="actually spend money")
    ap.add_argument("--max-usd", type=float, default=15.0)
    ap.add_argument("--only", action="append", help="judge just this commander (repeatable)")
    a = ap.parse_args()
    panel = a.only or PANEL
    print("Panel: %d commanders, estimated $%.0f (cap $%.0f)." % (len(panel), EST_PER_COMMANDER * len(panel),
                                                                 a.max_usd))
    if not a.yes:
        raise SystemExit("Re-run with --yes to spend that.")
    designer.load_env(os.path.join(net.ROOT, ".env"))
    ok, why = designer.available()
    if not ok:
        raise SystemExit(why)
    cdb, model = builder.CardDB(), builder.load_model()
    spent, rows = 0.0, []
    for name in panel:
        if spent + EST_PER_COMMANDER > a.max_usd:
            print("Stopping: the next commander could pass the $%.0f cap." % a.max_usd)
            break
        print("== " + name)
        st = designmode.run(cdb, model, name, bracket=2, max_price=25.0, progress=lambda s, m: print("   " + m))
        spent += st["design_mode"]["report"]["cost_usd"]
        pinfo, pdeck, pcost = precon_deck(cdb, model, name)
        spent += pcost
        body, key = blind_pair(decklist(st["info"], st["deck"]), decklist(pinfo, pdeck), seed=name)
        call = claude.call(SYSTEM, SCHEMA, body, CACHE_DIR)
        spent += 0.0 if call["cached"] else call["cost_usd"]
        row = {"commander": name, "key": key, "scores": unblind(call["result"], key)}
        rows.append(row)
        s = row["scores"]
        if "design" in s and "precon" in s:
            print("   design  " + " ".join("%s %d" % (d, s["design"][d]) for d in DIMS))
            print("   precon  " + " ".join("%s %d" % (d, s["precon"][d]) for d in DIMS))
        print("   spent so far: $%.2f" % spent)
    v = verdict(rows)
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, time.strftime("%Y%m%d-%H%M%S") + ".json")
    with open(path, "w") as f:
        json.dump({"rows": rows, "verdict": v, "spent_usd": round(spent, 2)}, f, indent=2)
    print("\nCreative wins %d/%d (need %d), function gap %+.2f: %s. Spent $%.2f. Saved %s"
          % (v["creative_wins"], v["commanders"], v["needed"], v["function_gap"], "PASS" if v["pass"] else "FAIL",
             spent, path))


if __name__ == "__main__":
    main()
```

Add the line `data/judge/` to `.gitignore`.

- [ ] **Step 4: Run the tests**

Run: `.venv/bin/python -m unittest tests.test_judge -v`
Expected: all PASS.
Run: `.venv/bin/python scripts/judge.py`
Expected: prints the estimate and exits with "Re-run with --yes to spend that." (no spend).

- [ ] **Step 5: Gate and commit**

Run: `.venv/bin/python -m unittest discover -s tests -t .` → OK.

```bash
git add scripts/judge.py tests/test_judge.py .gitignore
git commit -m "Add the blind panel judge for Design mode

Builds Design and Precon Level 2 decks for eight commanders, strips the
explanations, shuffles each pair and has a separate Claude call score both on
function, synergy, flavor, surprise and coherence, with a spending cap and
the spec's pass bar.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

Do **not** run `--yes` without the user's OK. Offer it: "The judge is ready: about $14 for the full panel, capped at
$15. Want me to run it?"

---

### Task 12: Docs and final review

**Files:**
- Modify: `README.md` (a Design mode section: what it does, cost, `precon.py --design`, `scripts/judge.py`)
- Modify: `CLAUDE.md` (a "Design mode (built 2026-10-13)" section under the creative layer: the files, the three calls, the cache dir `data/cache/design/`, no popularity term, judge command, the rule that live runs and the judge need the user's OK)

- [ ] **Step 1: Write the docs**

Add to `CLAUDE.md`, after the "Card art" section:

```markdown
## Design mode (built 2026-10-13, spec docs/superpowers/specs/2026-10-13-design-mode-design.md)
- Second mode beside Precon, which is unchanged. `pcb/designmode.py` runs: `identity.py` (Claude call 1: brief with
  labelled claims card-data / model-recall / interpretation, directions A/B/C, theme jobs, pool queries) ->
  `discover.py` (6 pipelines, round-robin cap 220, provenance) -> `curate.py` (call 2: M/T/R/D scores, total =
  8 x (.40M+.35T+.15R+.10D), no popularity term; assembly on the precon skeleton + job balancing; call 3: per-job
  comparisons and swaps, validated with role floor; confidence report). `pcb/claude.py` is the shared call/cache.
- Cache: `data/cache/design/` by prompt hash. About $1 and 3-4 min per new build. Web: background job +
  `GET /api/progress`. CLI: `.venv/bin/python precon.py "<commander>" --design [--signal art]`.
- Judge: `.venv/bin/python scripts/judge.py --yes` (8-commander blind panel vs Precon Level 2, cap $15, results in
  `data/judge/`). Live builds and the judge cost money: ask first.
```

Add a matching short section to `README.md` near its architecture overview. Keep it to two paragraphs plus the two
commands.

- [ ] **Step 2: Final gate**

Run: `.venv/bin/python -m unittest discover -s tests -t .`
Expected: OK. Report the test count.

- [ ] **Step 3: Commit**

```bash
git add README.md CLAUDE.md
git commit -m "Document Design mode

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

- [ ] **Step 4: Fresh-eyes review**

Dispatch the `rogue-studio:reviewer` agent on the unpushed commits. Fix real findings (each with a test, in its own
commit), rerun the gate, and report to the user. Do not push.
