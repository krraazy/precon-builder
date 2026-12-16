# Audit Engine (Audit mode, Phase 1) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `precon.py --audit FILE` audits any decklist against Krazy's primer with code-only counts, each listing its cards, and prints an A5 verdict.

**Architecture:** A new package `pcb/audit/` runs the primer's order: resolve names, build the target sheet from dials, tag cards, measure, sign off. Primer numbers live in `data/primer/*.json`, each quoting the line of `docs/primer/Core_Engine.md` it comes from. Precon and Design modes aren't touched.

**Tech Stack:** Python stdlib, `unittest`, the existing `pcb.builder.CardDB`, Commander Spellbook through `builder.find_combos`.

**Spec:** `docs/superpowers/specs/2026-12-16-audit-mode-design.md` (read section 5, which corrects 2.2 and 2.4, and section 6, which wins over the rest)

## Global Constraints

- No AI call anywhere in Phase 1. No new dependencies. No network in tests.
- Don't change `pcb/rules.py`, `pcb/builder.py`, `pcb/roles.py`, `data/profiles.json` or `data/precon.db`.
- Every count lists its cards; every tag carries `why` and a confidence.
- Any LOW leak blocks sign-off unless a dial, the module or the Role Overlap Rule names it, or the player accepts it (spec 6.1). An unresolved card blocks.
- Printed text uses plain words (spec 6.3). Internal keys may keep primer terms; `Target.label` may not: `ramp_early` is "Fast ramp", `ramp_scaling` "Scaling ramp", `ramp_explosive` "Burst ramp".
- Work on `main`; stage explicit paths; one commit per task; don't push.
- Gate: `.venv/bin/python -m unittest discover -s tests -t .`
- Commit messages end with the session's `Co-Authored-By` line.

## Review Focus

1. A pasted list with Sideboard/Maybeboard sections: those cards are ignored, not counted toward 100. (Task 2)
2. No marked commander, or two partners: no marker and no `--commander` is a clear error; two commanders give 98 + 2. (Tasks 2, 6)
3. Commander Spellbook unreachable: combos read NOT MEASURED and the verdict can't be a clean SIGNED OFF. (Task 6)
4. A typo'd card name: UNVERIFIED with near matches, never silently swapped for another card. (Task 2)
5. A double-faced or split card written `A / B`, `A // B` or just `A`: all three resolve to the same card. (Task 2)

## Files

| File | Responsibility |
| :--- | :--- |
| `docs/primer/Core_Engine.md`, `Archetype_Module_Template.md` | Human primer, patched to v3.1 |
| `data/primer/core.json`, `data/primer/modules/aristocrats.json` | Primer numbers as data |
| `data/card_names.json`, `scripts/fetch_names.py` | Reskin name -> oracle id |
| `pcb/audit/names.py` | Decklist text -> cards |
| `pcb/audit/primer.py` | Load the data; dials -> target sheet; B9 odds |
| `pcb/audit/tags.py` | Card -> tags; confirmed overrides |
| `pcb/audit/measure.py` | Tags + targets -> metrics; hard limits |
| `pcb/audit/signoff.py` | Metrics -> findings and verdict |
| `pcb/audit/report.py` | Plain-text audit |
| `pcb/audit/__init__.py` | `run()`: the whole pipeline |

---

### Task 1: The primer as data

**Files:**
- Create: `docs/primer/Core_Engine.md`, `docs/primer/Archetype_Module_Template.md` (copied from `~/Downloads`), `data/primer/core.json`, `data/primer/modules/aristocrats.json`, `pcb/audit/__init__.py` (empty for now), `pcb/audit/primer.py`
- Test: `tests/test_audit_primer.py`

**Interfaces:**
- Produces: `primer.load() -> dict`; `primer.load_module(key: str) -> dict`; `primer.modules() -> list[str]`; `primer.odds(k: int, n: int, deck: int = 99) -> float`

- [ ] **Step 1: Copy both documents and patch the copy to v3.1.** In `Core_Engine.md`: title `v3.1`; in A5's verdict table, NOT SIGNED OFF becomes `Any LOW leak, any up-shift, any unresolved card, or any hard-limit violation`, and the watch-items row's "HIGH leaks in smoothness categories" becomes "HIGH leaks". Add `## A6. Floors and minimums` with: the A2 land floors and early-ramp floors per profile; the 99's Role Overlap floors (card advantage 10, ramp 8, targeted 9); card advantage 12; artifact/enchantment answers per profile; graveyard hate 1; land destruction 1; finishers 2; protection 2; real resets 2 (1 for P2, P6, P7); module bucket floors "from the module". Leave the files in Downloads alone.

- [ ] **Step 2: Write the failing tests**

```python
class Primer(unittest.TestCase):
    def test_every_number_is_quoted_from_the_document(self):
        doc = open("docs/primer/Core_Engine.md", encoding="utf-8").read()
        for path, node in walk_sourced(primer.load()):      # every dict holding a "src" key
            self.assertIn(node["src"], doc, path)
            for n in numbers_in(node):                      # every number in the node's other keys
                self.assertIn(n, numbers_in_text(node["src"]), path)

    def test_no_number_without_a_source(self):
        self.assertEqual(unsourced_numbers(primer.load()), [])

    def test_game_changers_match_wotc(self):
        gc = primer.load()["game_changers"]
        self.assertEqual({k: len(v) for k, v in gc.items()},
                         {"fast_mana": 12, "disruption": 17, "tutors": 15, "resource": 11, "combo": 4})
        self.assertEqual(len({n for v in gc.values() for n in v}), 59)

    def test_odds_reproduce_b9(self):
        for k, n, pct in ((8, 9, 54.7), (12, 11, 77.8), (10, 7, 53.7), (8, 18, 81.2), (4, 25, 69.4)):
            self.assertAlmostEqual(primer.odds(k, n) * 100, pct, delta=0.06)

    def test_aristocrats_buckets(self):
        b = primer.load_module("aristocrats")["buckets"]
        self.assertEqual([(b[k]["floor"], b[k]["target"]) for k in ("bodies", "outlets", "payoffs")],
                         [(12, 15), (8, 10), (6, 7)])
```

The helpers live in the test file. Percentages are stored as whole numbers (43, not 0.43) so they match the text.

- [ ] **Step 3: Run `.venv/bin/python -m unittest tests.test_audit_primer -v`.** Expected: ERROR, no module `pcb.audit`.

- [ ] **Step 4: Transcribe the data and write `primer.py`.** Table rows hold one `src` quote (the whole Markdown row) with per-profile or per-bracket values beside it:

```json
{"version": "3.1",
 "profiles": {"ramp": {"P1": [10, 12], "P2": [6, 8], "src": "| Ramp, normal | 10–12 | 6–8 | 12–15 | ..."}},
 "brackets": {"explosive": {"B1": [0, 1], "B2": [2, 2], "B3": [3, 4], "B4": [4, 6], "src": "..."}},
 "commander": {"ladders": [], "roles": {}, "overlap_floors": {}},
 "floors": {}, "color_sources": {}, "skeleton": {},
 "game_changers": {"fast_mana": []},
 "legality_changes": {"Griselbrand": true, "Sylvan Primordial": true}}
```

`[lo, hi]` with `null` for an open end; "≈N" is stored as `{"about": N}`. Include every row of A1's two tables, A2, A3, the new A6, B1's plan sub-rows, B2's color-source table and effective-land weights. `game_changers` is exempt from the source test; its names are WotC's 2026-12-14 list:
  - fast_mana: Ancient Tomb; Chrome Mox; Gaea's Cradle; Gemstone Caverns; Grim Monolith; Lion's Eye Diamond; Mana Vault; Mishra's Workshop; Mox Amber; Mox Diamond; Mox Opal; Serra's Sanctum
  - disruption: Aura Shards; Braids, Cabal Minion; Cyclonic Rift; Drannith Magistrate; Farewell; Fierce Guardianship; Force of Will; Glacial Chasm; Grand Arbiter Augustin IV; Humility; Narset, Parter of Veils; Notion Thief; Opposition Agent; Orcish Bowmasters; Teferi's Protection; Tergrid, God of Fright; The Tabernacle at Pendrell Vale
  - tutors: Crop Rotation; Demonic Consultation; Demonic Tutor; Enlightened Tutor; Entomb; Gamble; Gifts Ungiven; Imperial Seal; Intuition; Mystical Tutor; Natural Order; Survival of the Fittest; Tainted Pact; Vampiric Tutor; Worldly Tutor
  - resource: Bolas's Citadel; Field of the Dead; Griselbrand; Jeska's Will; Mana Drain; Necropotence; Rhystic Study; Seedborn Muse; Smothering Tithe; Sylvan Primordial; The One Ring
  - combo: Ad Nauseam; Displacer Kitten; Thassa's Oracle; Underworld Breach

  `aristocrats.json` carries `profile: "P1"`, `job: "enhancer"`, `dependence: "accelerator"`, the section 2-4 overrides, `traps` and `failure_modes`, sourced against the template document.

- [ ] **Step 5: Run the tests again.** Expected: PASS.
- [ ] **Step 6: Commit** `Audit: the primer as data (v3.1: any LOW leak blocks, floors table)`.

### Task 2: Decklist to cards

**Files:**
- Create: `scripts/fetch_names.py`, `data/card_names.json`, `pcb/audit/names.py`
- Test: `tests/test_audit_names.py`

**Interfaces:**
- Produces: `names.Entry(card: dict, qty: int, written: str)`; `names.Unresolved(line: str, qty: int, suggestions: list[str])`; `names.Deck(commanders: list[dict], entries: list[Entry], unresolved: list[Unresolved])` (dataclasses; `entries` excludes commanders); `names.read(cdb, text: str, commanders: list[str] = ()) -> Deck`; `names.NoCommander(ValueError)`

- [ ] **Step 1: Write the failing tests**

```python
def read(text, **k): return names.read(helpers.cdb(), text, **k)
HEAD = "Commander\n1 Teysa Karlov\n\nDeck\n"

class Names(unittest.TestCase):
    def test_reskins(self):
        d = read(HEAD + "1 Barrow-Downs (LTC) 358\n1 Croft Manor")
        self.assertEqual([e.card["name"] for e in d.entries], ["Bojuka Bog", "Command Tower"])
        self.assertEqual(d.entries[0].written, "Barrow-Downs")

    def test_line_formats(self):
        for line in ("1 Sol Ring", "1x Sol Ring", "Sol Ring", "1 Sol Ring (FIC) 359 *F*", "1x Sol Ring [Ramp]",
                     "1 Sol Ring #ramp", "1 sol ring"):
            self.assertEqual([(e.card["name"], e.qty) for e in read(HEAD + line).entries], [("Sol Ring", 1)], line)

    def test_double_faced_spellings(self):
        full = "Witch Enchanter // Witch-Blessed Meadow"
        for s in (full, full.replace("//", "/"), "Witch Enchanter"):
            self.assertEqual(read(HEAD + "1 " + s).entries[0].card["name"], full, s)

    def test_sideboard_and_maybeboard_are_ignored(self):
        d = read(HEAD + "1 Sol Ring\n\nSideboard\n1 Opt\n\nMaybeboard\n1 Ponder\nSB: 1 Duress")
        self.assertEqual([e.card["name"] for e in d.entries], ["Sol Ring"])

    def test_typo_is_unresolved_with_suggestions(self):
        d = read(HEAD + "1 Viscera Sear")
        self.assertEqual(d.entries, [])
        self.assertIn("Viscera Seer", d.unresolved[0].suggestions)

    def test_commander_marker_argument_and_absence(self):
        self.assertEqual(read("1 Teysa Karlov *CMDR*\n1 Sol Ring").commanders[0]["name"], "Teysa Karlov")
        d = read("1 Teysa Karlov\n1 Sol Ring", commanders=["Teysa Karlov"])
        self.assertEqual((len(d.commanders), len(d.entries)), (1, 1))
        with self.assertRaises(names.NoCommander):
            read("1 Sol Ring")

    def test_partners(self):
        self.assertEqual(len(read("Commander\n1 Thrasios, Triton Hero\n1 Tymna the Weaver\n\nDeck\n1 Sol Ring").commanders), 2)
```

Also test that resolving never calls `pcb.net` (patch `net.get_json` to raise).

- [ ] **Step 2: Run `.venv/bin/python -m unittest tests.test_audit_names -v`.** Expected: ERROR.
- [ ] **Step 3: Write `scripts/fetch_names.py`.** It reads the newest `data/raw/unique-artwork-*.jsonl.gz` (downloading the current one as `fetch_arts.load_arts` does if none exists) and writes `{lowercased name: oracle_id}`, sorted, one per line, from `flavor_name` (card and faces) and English `printed_name`. Skip a name that equals the card's own name ignoring case, that matches any real card name, or that maps to two oracle ids (print those). Run it and commit the JSON.
- [ ] **Step 4: Write `names.py`.** Look up `cdb.by_name` then the JSON, never `cdb.find`; suggestions come from `difflib.get_close_matches(n=3)` over both.
- [ ] **Step 5: Run the tests again.** Expected: PASS.
- [ ] **Step 6: Commit** `Audit: read a decklist, reskinned names included`.

### Task 3: Dials to target sheet

**Files:**
- Modify: `pcb/audit/primer.py`
- Test: `tests/test_audit_targets.py`

**Interfaces:**
- Consumes: `primer.load`, `primer.load_module`
- Produces: `primer.Dials(commander_mv: int, green: bool, bracket: int, profile: str = "P1", role: str = "accelerator", module: str | None = None, ladder: str = "A", overlap: dict = {})` (role: `accelerator|payoff|core_engine`; overlap e.g. `{"card_advantage": 1}`); `primer.Target(key, label, group, lo, hi, floor, power: bool, why: list[str], mv: str)` (`None` = open end; `mv` = the plain-words mana value target, "" when the primer has none); `primer.targets(d: Dials, avg_mv: float, cheap: int) -> dict[str, Target]`; `primer.CHECKLIST: list[str]`; `primer.curve(d: Dials) -> dict[int, int]` (ideal spells at MV 1..6, 6 = 6+); `primer.turn_plan(d: Dials) -> list[tuple[str, str]]` (turn, plain sentence, from A1's ladder)

`CHECKLIST` keys, in report order, grouped:
- lands: `lands`, `real_lands_for_mdfcs`, `taplands`, `colorless_lands`, `color_sources`
- ramp: `ramp`, `ramp_early`, `ramp_scaling`, `ramp_explosive`
- cards: `card_advantage`, `ca_engine`, `ca_independent`, `ca_rebuild`, `ca_cheap`, `ca_big`
- targeted: `targeted`, `targeted_instant`, `targeted_cheap`, `targeted_artench`, `targeted_land`, `targeted_graveyard`, `targeted_catchall`
- mass: `mass`, `resets`, `creature_wipes`, `resets_cheap`
- plan: `plan`, `protection`, `protection_cheap`, `recursion`, `mana_sinks`, `finishers`, `closers`, `closers_team`, `two_job`, `setup_cheap` (share of the module's setup cards at 1-3 mana), plus `bucket:<name>` per module bucket
- curve: `avg_mv`, `share_0_2`, `mv_3_4`, `cap_4`, `cap_5`, `cap_6`, `commander_mv_cap`, `two_mv_peak`, `crowded`, `proactive`
- limits: `tutors`
- unmeasured: `goldfish_t7`, `stress_1` … `stress_5`

- [ ] **Step 1: Write the failing tests**

```python
def sheet(avg=3.0, cheap=10, **k):
    return primer.targets(primer.Dials(**dict(dict(commander_mv=4, green=False, bracket=3), **k)), avg, cheap)
def span(t): return (t.lo, t.hi)

class Targets(unittest.TestCase):
    def test_default_is_the_base_skeleton(self):
        s = sheet()
        want = {"ramp": (10, 12), "ramp_early": (8, None), "ramp_scaling": (2, 4), "ramp_explosive": (3, 4),
                "card_advantage": (12, None), "targeted": (10, 12), "mass": (6, 6), "resets": (2, 4),
                "protection": (4, 6), "closers": (7, 8), "tutors": (1, 3), "share_0_2": (43, 49),
                "cap_5": (None, 7), "commander_mv_cap": (None, 7), "ca_cheap": (7, 9)}
        self.assertEqual({k: span(s[k]) for k in want}, want)
        self.assertEqual(set(primer.CHECKLIST) - set(s), set())

    def test_lands_drop_only_with_cheap_spells(self):
        self.assertEqual([sheet(cheap=c)["lands"].lo for c in (10, 13, 14, 15, 20)], [38, 38, 37, 36.5, 36.5])

    def test_bracket_shifts_add_to_the_profile(self):
        self.assertEqual(span(sheet(bracket=4)["targeted"]), (13, 15))
        self.assertEqual(span(sheet(bracket=2)["protection"]), (3, 5))
        self.assertEqual(span(sheet(bracket=1, profile="P2")["protection"]), (2, 3))   # 4-6, -2, -1, never below 2
        self.assertEqual(span(sheet(bracket=1)["resets"]), (2, 4))                     # resets don't scale
        self.assertEqual(span(sheet(bracket=2, profile="P3")["ramp_explosive"]), (3, 4))

    def test_role_and_overlap(self):
        self.assertEqual(span(sheet(role="core_engine")["protection"]), (10, 12))
        s = sheet(overlap={"card_advantage": 2})
        self.assertEqual((s["card_advantage"].lo, span(s["protection"])), (10, (6, 8)))

    def test_cheap_nongreen_commander_skips_two_mana_rocks(self):
        s = sheet(commander_mv=3)
        self.assertEqual((s["ramp"].lo, s["ramp_early"].lo, s["lands"].lo), (None, None, 38.5))
        self.assertEqual(span(sheet(commander_mv=3, ladder="B")["ramp"]), (8, 10))

    def test_aristocrats(self):
        s = sheet(module="aristocrats")
        self.assertEqual(span(s["ca_engine"]), (6, 7))
        self.assertEqual((s["bucket:bodies"].lo, s["bucket:bodies"].floor), (15, 12))

    def test_only_explosive_ramp_and_tutors_are_power(self):
        self.assertEqual({k for k, t in sheet().items() if t.power}, {"ramp_explosive", "tutors"})

    def test_curve_follows_the_commander(self):     # TCZ baseline; the commander's own cost uses its cap
        d = lambda mv: primer.Dials(commander_mv=mv, green=False, bracket=3)
        self.assertEqual(primer.curve(d(4)), {1: 9, 2: 18, 3: 15, 4: 7, 5: 5, 6: 5})
        self.assertEqual(primer.curve(d(5))[5], 3)

    def test_turn_plan_for_a_four_drop(self):
        turns = [t for t, _ in primer.turn_plan(primer.Dials(commander_mv=4, green=False, bracket=3))]
        self.assertEqual(turns, ["Turn 2", "Turn 3"])

    def test_labels_are_plain(self):
        for t in sheet().values():
            self.assertNotRegex(t.label, r"(?i)\b(MV|CA|P[1-7]|B[1-4]|dial|explosive|leak)\b")

    def test_mana_value_target_per_category(self):
        s = sheet(module="aristocrats")
        for k in ("ramp", "ramp_early", "ramp_scaling", "card_advantage", "targeted", "mass", "resets", "protection",
                  "bucket:bodies", "bucket:outlets"):
            self.assertTrue(s[k].mv, k)
        self.assertEqual(s["finishers"].mv, "")
        self.assertEqual(span(s["setup_cheap"]), (75, None))

    def test_why_names_each_dial(self):
        self.assertTrue(any("B4" in w for w in sheet(bracket=4)["targeted"].why))
```

- [ ] **Step 2: Run `.venv/bin/python -m unittest tests.test_audit_targets -v`.** Expected: FAIL.
- [ ] **Step 3: Implement.** Order: B1, A2, A3 shifts, A1, module, then clamp to A6. P1 lands: 38; 37 with ≥14 cheap spells; 36.5 with ≥15. Other profiles use their A2 number, with the floor as `lo` when it's lower and ≥15 cheap spells are present. Commander MV ≤3, non-green, ladder A: no ramp minimum; lands from Karsten's formula rounded down to a half (3.0 average, 10 cheap gives 38.0, so clamp to B1's "≈38.5–39": lo 38.5). Explosive in a non-P1 profile = the bracket's range plus (profile range − P1 range) from A2's B3 column. `about` values become N ± 1. Bracket 5 raises `ValueError("Bracket 5 has no limits to audit")`.
- [ ] **Step 4: Run the tests again.** Expected: PASS.
- [ ] **Step 5: Commit** `Audit: the dials set the target sheet`.

### Task 4: Tagging cards

**Files:**
- Create: `pcb/audit/tags.py`, `tests/fixtures/primer_rulings.json`
- Test: `tests/test_audit_tags.py`

**Interfaces:**
- Produces: `tags.Tag(key: str, why: str, confidence: str, weight: float = 1.0)` (confidence: `confirmed|rule|tagger|uncertain`); `tags.tag(cdb, card: dict, module: dict | None = None, overrides: dict | None = None) -> dict[str, Tag]`; `tags.effective_mv(card) -> float`; `tags.Overrides(path=data/user/card_tags.json)` with `.get(oracle_id) -> dict[str, bool]`, `.set(card, key, value: bool)`

Tag keys: `land` (weight 1.0 / 0.75 / 0.40), `tapland`, `colorless_land`, `ramp_early`, `ramp_scaling`, `ramp_explosive`, `ca_engine`, `ca_independent`, `ca_rebuild`, `targeted`, `targeted_instant`, `targeted_artench`, `targeted_land`, `targeted_graveyard`, `targeted_catchall`, `mass`, `reset`, `creature_wipe`, `protection`, `mana_sink`, `recursion`, `finisher`, `closer`, `closer_team`, `proactive`, `tutor`, `extra_turn`, `land_denial`, `cheap_draw_ramp`, `plan`, `bucket:<name>`.

- [ ] **Step 1: Write the fixture from the primer's own rulings**, `{card: {"has": [...], "not": [...], "rule": "B4"}}`. These at least:

| Card | Has | Not |
| :--- | :--- | :--- |
| Wayfarer's Bauble | ramp_early | tutor, ca_* |
| Gilded Lotus; Crowded Crypt | ramp_scaling | ramp_explosive, mana_sink |
| Incubation Druid | ramp_early | ramp_explosive |
| Pitiless Plunderer; Smothering Tithe; Gyre Sage; Kami of Whispered Hopes; Ashnod's Altar | ramp_explosive | ramp_early, ramp_scaling |
| Cabal Coffers; Gaea's Cradle | land, ramp_explosive | ramp_early |
| Ponder; Mind Stone; Faithless Looting; Teferi's Ageless Insight; Demonic Tutor; Viscera Seer | | ca_* |
| Skullclamp | ca_engine | |
| Regrowth | plan | ca_rebuild |
| Bojuka Bog | land, tapland, targeted, targeted_graveyard | targeted_instant, mass, colorless_land |
| Demolition Field; Wasteland | land, targeted, targeted_land, targeted_instant | |
| Soul-Guide Lantern; Disrupt Decorum; Propaganda; Collector Ouphe; Grasp of Fate | mass | reset, targeted |
| Teferi's Protection | mass, protection | reset |
| Grand Abolisher; Silence; Kutzil, Malamet Exemplar | protection | mass |
| Heroic Intervention; Snakeskin Veil | protection, plan | mass, targeted |
| Counterspell | targeted, targeted_instant, protection | proactive |
| Cyclonic Rift; Vandalblast | one of targeted or mass, never both | |
| Grave Pact | mass | reset, targeted |
| Toxic Deluge; Sunfall | mass, reset, creature_wipe | targeted |
| Sink into Stupor | land (0.75), targeted | |
| Witch Enchanter | land (0.75), targeted, targeted_artench | |
| Troll of Khazad-dûm | cheap_draw_ramp | land |
| Blood Artist (aristocrats) | bucket:payoffs, closer | targeted |
| Viscera Seer; Ashnod's Altar (aristocrats) | bucket:outlets | |

- [ ] **Step 2: Write the failing tests**

```python
class Tags(unittest.TestCase):
    def test_primer_rulings(self):          # subTest per card: "has" present, "not" absent ("ca_*" = any ca_ key)
        ...
    def test_effective_mv(self):
        for name, mv in (("Wayfarer's Bauble", 2), ("Mind Stone", 2), ("Crowded Crypt", 3), ("Gilded Lotus", 5)):
            self.assertEqual(tags.effective_mv(helpers.card(name)), mv, name)
    def test_every_tag_says_why(self):      # every fixture card: why is non-empty, confidence is one of the four
        ...
    def test_tagger_only_hit_is_not_called_rule_matched(self):
        c = dict(helpers.card("Sol Ring"), oracle_text="")
        self.assertEqual(tags.tag(helpers.cdb(), c)["ramp_early"].confidence, "tagger")
    def test_saw_in_half_goes_to_review(self):
        self.assertEqual(tags.tag(helpers.cdb(), helpers.card("Saw in Half"))["targeted"].confidence, "uncertain")
    def test_confirmed_override_wins_both_ways_and_persists(self):
        with tempfile.TemporaryDirectory() as d:
            p, c = os.path.join(d, "t.json"), helpers.card("Saw in Half")
            o = tags.Overrides(p); o.set(c, "targeted", False); o.set(c, "protection", True)
            got = tags.tag(helpers.cdb(), c, overrides=tags.Overrides(p).get(c["oracle_id"]))
            self.assertNotIn("targeted", got)
            self.assertEqual(got["protection"].confidence, "confirmed")
```

Fill in the two elided bodies exactly as their comments say.

- [ ] **Step 3: Run `.venv/bin/python -m unittest tests.test_audit_tags -v`.** Expected: ERROR.
- [ ] **Step 4: Implement.** One small function per family (`_land`, `_ramp`, `_cards`, `_disruption`, `_protection`, `_closing`, `_buckets`), each returning tags; strip reminder text first. Confidence: the text rule matched = `rule`; only a Tagger tag = `tagger`; text and Tagger disagree, or a modal card could go either way = `uncertain`. Cards that text rules can't settle and the primer rules on by name go in a `RULINGS` dict citing the section; keep it to cards the primer names. `plan` = any plan-side tag (explosive, protection, sink, finisher, closer, bucket), or a nonland card with no ramp, card-advantage or disruption tag. `finisher` is always `uncertain` unless confirmed or the text wins the game or hits each opponent for a scaling amount.
- [ ] **Step 5: Run the tests again.** Expected: PASS.
- [ ] **Step 6: Commit** `Audit: tag cards by the primer's counting rules`.

### Task 5: Measure

**Files:**
- Create: `pcb/audit/measure.py`
- Test: `tests/test_audit_measure.py`

**Interfaces:**
- Consumes: `names.Deck`, `primer.Target`, `primer.CHECKLIST`, `primer.odds`, `tags.tag`
- Produces: `measure.Metric(key, label, group, value, target: Target, status, cards: list[tuple[str, str]], depends_on: list[str], odds: str | None, note: str, by_mv: dict[int, int])` (`by_mv`: the counted nonland cards per cost 1..6, 0 counted in 1, 6 = 6+); `measure.stats(deck, tagged) -> tuple[float, int]` (average nonland MV, cheap draw/ramp count, for `primer.targets`); `measure.measure(deck, tagged: dict[str, dict[str, Tag]], targets) -> list[Metric]` (`tagged` is keyed by card name)

- [ ] **Step 1: Write the failing tests.** Hand-built decks of real cards, with `tagged` given directly so this task doesn't depend on tagging rules:

```python
class Measure(unittest.TestCase):
    def test_every_checklist_key_gets_a_metric(self): ...      # keys of measure() == keys of targets, in order
    def test_count_lists_its_cards(self): ...                  # value 2 -> two (name, why) pairs
    def test_status_edges(self): ...                           # lo 10, hi 12: 9 LOW, 10 ON, 12 ON, 13 HIGH; None is open
    def test_effective_lands(self): ...                        # 36 lands + bolt MDFC = 36.75; + tapped MDFC = 36.4
    def test_basics_count_by_quantity(self): ...               # "20 Swamp" adds 20
    def test_uncertain_cards_that_decide_the_status(self): ... # 10 with 1 uncertain, lo 10 -> ON, depends_on names it
                                                               # 11 with 1 uncertain, lo 10 -> depends_on == []
    def test_percentages_use_their_own_base(self): ...         # targeted_instant = instant / targeted, not / deck
    def test_empty_category_is_low_not_a_crash(self): ...      # 0 targeted cards: share metrics read 0
    def test_spread_per_category(self): ...                    # ramp at 1, 2, 2, 7 -> {1: 1, 2: 2, 3: 0, 4: 0, 5: 0, 6: 1}
    def test_unmeasured(self): ...                             # goldfish_t7, stress_1..5 -> "NOT MEASURED"
    def test_color_sources_judge_the_commander_only(self): ... # Teysa {2}{W}{B}: needs 16 W and 16 B; a WW two-drop
                                                               # short of 30 sources appears in note, status stays ON
    def test_odds_for_targeted(self): ...                      # 12 targeted at B3 -> "80.8% to hold one by T5"
```

Write each body to assert exactly what its comment states.

- [ ] **Step 2: Run `.venv/bin/python -m unittest tests.test_audit_measure -v`.** Expected: ERROR.
- [ ] **Step 3: Implement.** Commanders are never counted in the 99's metrics. `two_job` = counted categories summed over lands, ramp, card advantage, targeted, mass and plan, minus 99 (the cards in the list). `depends_on` lists the uncertain cards only when removing all of them changes the status. `color_sources` counts lands, rocks and dorks from `produced_mana`; the pip row for the commander's cost comes from `core.json`. `crowded` lists each cost, the commander's excepted, running 3+ cards over `primer.curve`; its target is none. `recursion` has no primer number of its own (it shares protection's slots), so it's a count with an open target.
- [ ] **Step 4: Run the tests again.** Expected: PASS.
- [ ] **Step 5: Commit** `Audit: measure every checklist number, with its cards`.

### Task 6: Hard limits and sign-off

**Files:**
- Modify: `pcb/audit/measure.py`
- Create: `pcb/audit/signoff.py`
- Test: `tests/test_audit_signoff.py`

**Interfaces:**
- Consumes: `measure.Metric`, `names.Deck`, `primer.load`
- Produces: `measure.hard_limits(deck, tagged, bracket: int, combos: list | None) -> list[Metric]` (group `limits`, status `ON|VIOLATION|NOT MEASURED`; keys `size`, `singleton`, `color_identity`, `legality`, `game_changers`, `fast_mana`, `two_card_combos`, `extra_turns`, `land_denial`); `signoff.Finding(kind, metric: Metric | None, text, failure_mode)` (kind: `violation|unresolved|up_shift|low|watch|intentional|accepted`); `signoff.Accepted(value: float, reason: str)`; `signoff.sign_off(deck, metrics, dials, accepted: dict[str, Accepted] = {}) -> Result(verdict, provisional: list[str], findings: list[Finding])` (`accepted` is keyed by metric key)

- [ ] **Step 1: Write the failing tests.** Limits: 99 cards; two Sol Rings; two basics of one name are fine; "any number of copies" cards (Relentless Rats) are fine; two partners with 98 cards make 100; Griselbrand legal despite the DB flag; Mana Vault at B3 is a `fast_mana` violation even as the only Game Changer; 4 Game Changers at B3; 3 fast mana at B4 pass and 4 fail; any infinite two-card combo at B3 is a violation, including one Spellbook doesn't tag `R`; a three-card combo isn't; a combo with the commander in it counts; one extra-turn card passes at B3 and two are a violation; mass land denial at B4 is a violation; `combos=None` gives NOT MEASURED. Sign-off:

```python
class SignOff(unittest.TestCase):
    def test_clean(self): ...                  # all ON -> "SIGNED OFF"
    def test_low_above_its_floor_blocks(self): ...   # lands 37, lo 38, floor 36.5 -> "NOT SIGNED OFF"
    def test_explosive_over_the_dial_is_an_up_shift(self): ...  # 5 against 3-4 at B3 -> NOT SIGNED OFF, kind up_shift
    def test_no_up_shift_at_b4(self): ...      # same HIGH at B4 -> watch item
    def test_other_high_is_a_watch_item(self): ...   # targeted 14 -> "SIGNED OFF WITH WATCH ITEMS"
    def test_unresolved_blocks_and_comes_first_after_violations(self): ...
    def test_module_deviation_is_intentional(self): ...  # a LOW named by the module's failure_modes -> watch verdict
    def test_unchecked_combos_cannot_sign_off_clean(self): ...  # all ON, combos NOT MEASURED -> WATCH ITEMS
    def test_goldfish_and_stress_tests_do_not_change_the_verdict(self): ...
    def test_provisional_names_the_cards(self): ...   # a metric's depends_on reaches Result.provisional
    def test_accepted_low_signs_off(self): ... # the only LOW accepted -> "SIGNED OFF BY YOU"; metric.status stays LOW
    def test_acceptance_lapses_when_worse(self): ...   # accepted at 8, now 7 -> blocks again; now 9 -> still accepted
    def test_bracket_rule_accepted_as_house_rule(self): ...  # 4 Game Changers accepted -> text says to tell the table
    def test_legality_and_unread_names_cannot_be_accepted(self): ...  # size, singleton, color_identity, legality
    def test_one_open_blocker_still_blocks(self): ...  # one LOW accepted, another not -> NOT SIGNED OFF
    def test_order(self): ...                  # violation, unresolved, up_shift, low, watch, intentional, accepted
```

Write each body to assert exactly what its comment states.

- [ ] **Step 2: Run `.venv/bin/python -m unittest tests.test_audit_signoff -v`.** Expected: ERROR.
- [ ] **Step 3: Implement.** Game Changers and legality come from `core.json`, then the DB. Every LOW and HIGH finding carries a failure mode: the module's text when it has one, otherwise a fixed sentence per group tied to a B10 stress test. A module `failure_modes` entry is intentional only when its machine-readable `when` holds (Aristocrats: no exile/bounce protection, colors exactly `B`; outlets below 8, never).
- [ ] **Step 4: Run the tests again.** Expected: PASS.
- [ ] **Step 5: Commit** `Audit: hard limits and the A5 verdict`.

### Task 7: Report and CLI

**Files:**
- Create: `pcb/audit/report.py`
- Modify: `pcb/audit/__init__.py`, `precon.py` (`main`), `CLAUDE.md` (a section like the others), `README.md` (one usage line)
- Test: `tests/test_audit_cli.py`

**Interfaces:**
- Consumes: everything above
- Produces: `audit.run(cdb, text, bracket, profile="P1", role=None, module=None, ladder="A", overlap=None, commanders=(), overrides=None, accepted=None, find_combos=builder.find_combos) -> Audit(deck, dials, metrics, result, primer_version)`; `report.render(audit) -> str`

- [ ] **Step 1: Write the failing tests**: a rendered report starts with the verdict line; then findings in order; then the curve (deck beside ideal, one row per cost) and the turn plan; then one section per group where each metric shows value, target, status and its cards; then "To confirm" (uncertain cards) and "Not measured"; `Primer v3.1` appears; a reskin prints as `Bojuka Bog (written as Barrow-Downs)`. CLI: `--audit FILE --bracket 3 --role accelerator` prints the report and exits 0 without touching EDHREC; a missing file, no commander, bracket 5, and `--yes` without `--role` each exit with a one-line message and no traceback; `--audit` with `--design` or `--tune` is an argument error. Patch `builder.find_combos` in all of them.
- [ ] **Step 2: Run `.venv/bin/python -m unittest tests.test_audit_cli -v`.** Expected: FAIL.
- [ ] **Step 3: Implement.** New flags: `--audit FILE` (`-` reads stdin), `--profile P1..P7`, `--role`, `--module`, `--ladder A|B`, `--overlap card_advantage=1`, `--confirm "Saw in Half:targeted=no"` (repeatable; saves to `card_tags.json`, then audits), `--accept "targeted=flavor"` (repeatable; accepts that metric at its current value for this run; saving per deck comes with Phase 2). Without `--role`, use the module's `dependence` as the suggested answer and ask: "Does the 99 still win if the commander dies 2-3 times?" `find_combos` needs `info["card"]` and `info["partner"]` and entries shaped `{"name", "card"}`: build those here, without `analyze_commander` (it fetches EDHREC).
- [ ] **Step 4: Run the tests, then the whole gate.** Expected: PASS.
- [ ] **Step 5: Run one real audit** of an exported Teysa build and read it top to bottom for wrong tags. Fix rules that misread a card and add that card to `primer_rulings.json`.
- [ ] **Step 6: Commit** `Audit: precon.py --audit prints the sign-off`.

### Task 8: Golden tests (needs Krazy's files)

**Files:**
- Create: `tests/fixtures/audit/{anowon,teysa,brudiclad,tidus}.txt`, `tests/fixtures/audit/expected.json`
- Test: `tests/test_audit_golden.py`

**Blocked until** the four decklists and `four-player-test-game-1-review.md` are in the repo. Tasks 1-7 don't need them.

- [ ] **Step 1: Transcribe the review's corrected audits** into `expected.json`: per deck the dials, verdict, finding kinds, and every metric value the review states. Don't run the engine first.
- [ ] **Step 2: Write the test**: for each deck, `audit.run` with those dials and a stubbed combo answer matches every expected field. Also assert what the spec states: Anowon has a `violation`; Teysa has `ramp_explosive` 5 as an `up_shift` and `targeted_graveyard` 1 through Barrow-Downs; Brudiclad has `low` findings under their floors and an `up_shift`; Tidus has `low` findings on minimums.
- [ ] **Step 3: Run it and settle each mismatch by reading the card.** A wrong rule gets fixed in `tags.py` with a `primer_rulings.json` entry. If the review looks wrong, stop and ask Krazy. Never edit `expected.json` to make the test pass.
- [ ] **Step 4: Run the whole gate.** Expected: PASS.
- [ ] **Step 5: Commit** `Audit: golden tests from the four-player game`.
