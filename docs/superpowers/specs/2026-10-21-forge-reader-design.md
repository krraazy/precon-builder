# The playtest plays the deck's own cards, slice 1: Forge's card scripts as the primary reader (2026-10-21)

Status: spec for the first slice of "the bots actually play the cards" (docs/research/PLAYTEST_BOTS.md, section "(d)
Reading the cards", "Recommended path" steps 3-4 and the 2026-10-21 addendum). Written by the build session before any
code, because the schema growth and the translator's mapping tables are design decisions Colt should see. Section 12
lists the calls I made. The plan is docs/superpowers/plans/2026-10-21-forge-reader.md.

## 1. Intent

The playtest (pcb/playtest.py) plays seeded four-player games with cards compiled by pcb/simcards.py into Ability
records. The regex reader fully reads about a quarter of the 3,111 WotC pool cards and plays 34 of the 79 WotC
commanders as vanilla bodies (Sam, Loyal Attendant makes no Food; both Doctors of Timey-Wimey are plain bodies). Forge
(github.com/Card-Forge/forge) ships a hand-written script for 3,109 of those 3,111 cards in a flat `Key:value` text
format whose common fields (trigger modes, ApiTypes, selectors, Count$ amounts) say what a line does and when. This
slice reads those fields into the simulator's own vocabulary, deterministic and free, and keeps the regex as the
second reader. Measured on 2026-10-21 against the simulator's words, 17 of the 79 commanders are expressible today and
26 more need only the engine moves below; the rest need concepts the engine lacks and stay unread, exactly as now.

Why Forge first and Claude later: a human-written script exists within days of every release, costs nothing at run
time, and is deterministic; the Claude cheat-sheet pass (a later slice) then covers only the tail both readers leave.

## 2. Goals

1. `scripts/fetch_forge.py`: a shallow, sparse checkout of Forge's `forge-gui/res/cardsfolder` and
   `forge-gui/res/tokenscripts` into `data/raw/forge/` (gitignored), pinned to one commit, refreshable.
2. `pcb/forgeread.py`: a translator from one card's Forge script into Ability records in the simulator's schema,
   reading only what maps cleanly; anything else stays unread with the Oracle line kept, as the regex does.
3. Engine moves for the "step 1" tier, each a labelled hypothesis where a number is involved: Food, Clue and Blood
   tokens with their sacrifice abilities; sacrifice as a cost; counters other than +1/+1 (charge, oil, time, energy as
   a pool); a small evaluator for the conditions the translator can read; exile with "may play" for the impulse
   templates.
4. Reader order in `simcards.compile_card`: Forge first, the regex second, Oracle line by Oracle line; disagreements
   logged to `data/user/reader_review.jsonl`, Forge's reading kept. Provenance on every Sim and ability.
5. Validation: per-card fixture tests for every WotC commander the translator reads; translator tests on small
   synthetic scripts in Forge's format written by us; `describe()` renders every translated ability in plain words.
6. A report, kept separate: lines read vs cards whose play actually changed, per deck, against the 2026-10-20
   measurement (parsed 25.3 / partial 35.6 / vanilla 26.2 / unmodelled 12.9 over the 3,111 pool cards; 14 commanders
   fully parsed), and the list of cards both readers leave unread, with its size (the input of the later Claude pass).
7. `PARSER_VERSION` 3, `FORGE_VERSION` 1, the calibration re-run and the certified holes reported honestly.

## 3. Non-goals

- The Claude cheat-sheet generator (later slice). This slice only writes its input list.
- The alternate-win state check (the top session's own proposal, task ffa34413).
- A stack, instant-speed play, copies, theft, recursion from the graveyard, tutors, loyalty, goad, the Ring, votes,
  proliferate, delayed triggers, control change, modal choices beyond what Charm maps to today's modal records. Forge
  lines using them stay unread.
- Interpreting Forge: nothing executes a script. The translator maps fields to records; the engine stays the project's.
- Changing the pilots' play rules (attack, block, removal timing). One existing limitation is recorded, not changed:
  attackers tap but tapped bodies still block on other seats' turns (`_Seat.units` ignores `tapped`); a tap effect
  therefore uses its own flag (section 7.6).

## 4. Anti-goals

- Any value, grade or priority number on a card record: a record says what a card does and how it is played, never
  how good it is (Colt's rule, 2026-10-15).
- Any Forge file, or a table derived from one, committed to the repository. The checkout and everything read from it
  live under `data/raw/` and `data/cache/` (gitignored). Tests use synthetic scripts in Forge's format written here.
- Executing anything from the checkout. The files are untrusted data: opened read-only, parsed as text, paths checked
  to stay inside the checkout.
- Lifting the parsed share by marking lines read that change no game. Noops (scry, surveil, shuffle) are rendered as
  "not modelled" and counted separately from lines whose play changed.
- Any Claude call. This slice is code only.

## 5. Constraints

- Python stdlib only (no new dependency without asking). Offline except `fetch_forge.py`.
- Determinism: compile_card stays pure and cached per (card, commanders); no clock, no hash() in play.
- The gate stays green at every commit: `.venv/bin/python -m unittest discover -s tests -t .`; fixture tests skip
  cleanly when `data/raw/forge` is absent.
- Work on main, explicit paths, never `data/raw` or `data/cache`, nothing pushed, commits end with the Claude
  co-author line.
- `test_regression` pins Level 0 to the old builder; the playtest's seeded games change with the reader (that is the
  point), so the playtest tests must not pin game outcomes that depend on card reads beyond their own fixtures.

## 6. The checkout (`scripts/fetch_forge.py`)

- `git clone --depth 1 --filter=blob:none --sparse <remote> data/raw/forge/repo`, then
  `git sparse-checkout set forge-gui/res/cardsfolder forge-gui/res/tokenscripts`, then `git checkout <sha>` (fetched
  with `--depth 1` when the pin is not the remote's head). Remote `https://github.com/Card-Forge/forge.git`.
- The pin lives in `data/forge_pin.json` (committed; a sha is a reference, not Forge content):
  `{"remote", "commit", "fetched" (date), "paths": [...]}`. `--refresh` moves the pin to the remote's master head and
  rewrites the file; a plain run fetches the pinned commit. The first pin is the head measured on 2026-10-21
  (`7ba2ebbc29d545500534131f2fe74d9936036a31`, 34,092 card scripts, 857 token scripts).
- `pcb/forgeread.py` finds a card's script through an index `{name lower: relative path}` built from the `Name:` line
  of every script (34k files, a few seconds), cached at `data/cache/forge_index.json` keyed by the pin's commit. Split,
  adventure and room cards are found by their front-face name. Token scripts are indexed by file stem
  (`TokenScript$ c_a_food_sac` -> `tokenscripts/c_a_food_sac.txt`).
- Safety: every path is resolved and must stay under `data/raw/forge/repo`; files open read-only with
  `encoding="utf-8", errors="replace"`; nothing is imported or executed; the `Oracle:` and `Deck*` / `AI` lines are
  ignored.

## 7. The translator (`pcb/forgeread.py`)

### 7.1 Unit of translation

A Forge script is a list of lines: `Name:`, `ManaCost:`, `Types:`, `PT:`, `K:` keywords, `A:` abilities, `T:`
triggers, `S:` statics, `R:` replacements, `SVar:` named sub-abilities and amounts. The translator works per **unit**:
one root line (`T:`, `A:`, `S:`) with its `Execute$` / `SubAbility$` chain (SVar lookups), plus the SVars its amounts
and conditions name. `K:` lines are left to the regex (its keyword path already reads them); `R:` lines are unread.

A unit translates to `(abilities, noops, complete, description)`:
- `abilities`: Ability records in the schema (section 8), each with `extra["by"] = "forge"`.
- `noops`: words for effects that are read but change nothing in the model (section 7.5), for describe().
- `complete`: every ApiType in the chain mapped (or a noop), every amount exact, every selector restriction mapped or
  ignorable, every condition evaluable or absent. An incomplete unit still contributes the abilities it could read and
  its Oracle line goes on the unread list (the regex's "approx" rule: an ability with a floor is listed).
- `description`: the root's `TriggerDescription$` / `SpellDescription$` / `Description$` (a chain's descriptions
  joined), normalized like `web._text`: CARDNAME and NICKNAME -> "cardname", lowercase, reminder text in parentheses
  dropped, punctuation and spacing collapsed.

### 7.2 Attaching units to Oracle lines

compile_card reads the card one Oracle line at a time (the front face, `web._text`). A unit is attached to the Oracle
line whose normalized text equals its description, else the line that contains it (Forge often splits a paragraph into
root + sub-ability descriptions), else the line with the best word overlap at Jaccard >= 0.5. `Secondary$ True`
triggers ("enters or attacks" is two `T:` lines with one description) attach to the same line. A `Charm` root attaches
to the "choose one" header line and each choice to its bullet line. A unit whose description matches no line is not
used and is logged (section 9) as `unmatched`.

Per Oracle line: Forge's abilities are the union of its attached units; the line is read when any unit gave an
ability or a noop; exact when every attached unit is complete. The regex runs on the same line only when Forge read
it, for comparison (section 9), or alone when Forge read nothing on it.

### 7.3 Trigger modes -> `when`, `subject`, extras

Selectors (`ValidCard`, `ValidSource`, `ValidAttackers`, `ValidPlayer`) are read with section 7.6. "mine" / "theirs" /
"any" come from `YouCtrl` / `YouOwn` vs `OppCtrl` / `YouDontCtrl` / `OppOwn` vs neither; `Other` / `StrictlyOther` set
`other`; a selector list `Card.Self,Dinosaur.YouCtrl+Other` sets `incl_self`.

| Forge | when | notes |
|---|---|---|
| `ChangesZone` Destination Battlefield, ValidCard `Card.Self` | `etb` | Origin Any or absent |
| `ChangesZone` Destination Battlefield, ValidCard `Land(.YouCtrl)` | `landfall` | |
| `ChangesZone` Destination Battlefield, ValidCard `<X>(.YouCtrl)` | `enters` | subject from X; whose; other |
| `ChangesZone` Origin Battlefield, Destination Graveyard, ValidCard `Card.Self` | `self_dies` | |
| same, ValidCard `Card.EquippedBy` / `Card.EnchantedBy` | `eq_dies` | |
| same, ValidCard `<X>` | `dies` | whose; other; `Card.Self,Creature.Other` -> incl_self |
| `ChangesZone` any other origin/destination | unread | graveyard from elsewhere, leaves, exile |
| `Phase` Upkeep, ValidPlayer You | `upkeep` | each False |
| `Phase` Upkeep, ValidPlayer absent or Player | `upkeep` | each True |
| `Phase` Main1 | `upkeep` | as the regex reads "precombat main phase" |
| `Phase` End of Turn (any spelling), ValidPlayer You / absent | `end` | each by ValidPlayer |
| `Phase` BeginCombat, ValidPlayer You | `begin_combat` | |
| `Phase` with ValidPlayer Opponent, or other phases | unread | |
| `Attacks` ValidCard `Card.Self` | `self_attack` | |
| `Attacks` ValidCard `Card.EquippedBy` / `EnchantedBy` | `eq_attack` | |
| `Attacks` ValidCard `<X>` | `attack` | whose; other |
| `AttackersDeclared` / `AttackersDeclaredOneTarget`, AttackingPlayer You | `attack` | batch, min 1; subject from ValidAttackers |
| `DamageDone` ValidSource `Card.Self`, ValidTarget Player/Opponent | `self_hit` | `CombatDamage$ True` or absent (the engine only deals combat damage) |
| `DamageDone` ValidSource `Card.EquippedBy` | `eq_hit` | |
| `DamageDone` ValidSource `<X>.YouCtrl`, ValidTarget Player | `hit` | |
| `DamageDoneOnce` ValidSource `<X>.YouCtrl`, ValidTarget Player | `hit` | batch |
| `DamageDone*` with ValidTarget Creature | unread | |
| `SpellCast` ValidActivatingPlayer You, ValidCard `<X>` | `cast` | subject keeps "creature" (the regex's rule) |
| `Drawn` ValidCard `Card.YouOwn` / `YouCtrl` | `on_draw` | `Number$ 2` -> nth 2 |
| `LifeGained` ValidPlayer You | `on_gain` | |
| `Sacrificed` ValidPlayer You, ValidCard `<X>` | `sac` (new) | subject from X |
| `LandPlayed` ValidCard Land | `landfall` | approximation: the engine fires it when the land enters |
| anything else (ChangesZoneAll, TurnFaceUp, Taps, Surveil, Explores, CounterAdded*, Blocks, Discarded, LifeLost, MilledAll, Always, ...) | unread | |

Trigger-level fields: `TriggerZones$ Battlefield` or absent: fine; any other zone (Command, Graveyard, Exile): unread.
`ActivationLimit$ 1`, `ResolvedLimit$ 1`, `FirstTime$ True`: the ONCE marker. `OptionalDecider$`, `Optional$ True`:
"may", always taken. `Static$ True`, `Secondary$ True`: ignored. `CheckSVar$ X | SVarCompare$ GE3`,
`IsPresent$ ... | PresentCompare$`, `Condition$ PlayerTurn`, `Delirium$ True`, `Threshold$ True` and the like go
through the condition reader (7.8). An unmappable restriction in a selector (`cmcGE3`, `hasXCost`,
`!wasCastFromYourHand`, `Historic`, `withFlying`, `powerGE7`, ...) is an unevaluable condition: the ability keeps the
mappable part of the selector, gets `extra["cond"] = True` with `extra["cond_text"]` naming the restriction (so it
fires with cond_p, the existing fallback), and the unit is incomplete (the line is listed). The regex reads the same
lines broadly and exactly; the two then disagree and the review list (section 9) shows it.

### 7.4 ApiTypes -> `effect`, `amount`, extras

`Defined$` and `ValidTgts$` say who is affected: `You` (default) = me; `Opponent`, `Player.Opponent`,
`ValidTgts$ Opponent|Player`, `TargetedController`, `TriggeredCardController`, `TriggeredTarget` = an opponent (one or
each); `Player` = every player; `Self` = this card; `TriggeredCardLKICopy`, `TriggeredCard`, `TriggeredNewCardLKICopy`,
`Remembered` right after a `Token`, `Targeted` after a targeted parent = "it" (the body the trigger is about or the
chain's target); `ValidTgts$ Creature...` = a target.

| ApiType | effect | amount | extras / rules |
|---|---|---|---|
| `Draw` | `draw` | `NumCards` (1) | Defined You; an opponent target -> `who: "opponent"` (new: the victim draws) |
| `Discard` after `Draw` in one chain, Defined You | folded into the draw's `discard` | `NumCards` | |
| `Discard` alone | `discard` (new) | `NumCards` | `who`: self / one / each |
| `Mill` | `mill` | `NumCards` | `who`: self (Defined You, new) / one / each / all (`Player`) |
| `DealDamage` ValidTgts Any, or DividedAsYouChoose | `burn` | `NumDmg` | `creature: True` |
| `DealDamage` Defined/ValidTgts a player | `drain` | `NumDmg` | who one / each |
| `DealDamage` ValidTgts Creature (or Creature,Planeswalker) | `removal` | 1 | `dmg: NumDmg` |
| `DamageAll` ValidPlayers Opponent | `drain` | `NumDmg` | who each |
| `DamageAll` ValidCards Creature... | `wipe` | 1 | `dmg`; `one_sided` when OppCtrl / YouDontCtrl |
| `LoseLife` to opponents | `drain` | `LifeAmount` | who one / each |
| `LoseLife` Defined You | `lose` (new) | `LifeAmount` | I lose life |
| `GainLife` Defined You | `gain` | `LifeAmount` | |
| `GainLife` to another player | noop | | an opponent's life gain isn't modelled (the regex ignores it too) |
| `Token` | by the token script's `Types:` | `TokenAmount` (1) | Creature -> `tokens` {p, t, kw, types, tapped: TokenTapped, attacking: TokenAttacking; `TokenPower$`/`TokenToughness$` override}; Treasure or Gold -> `treasure`; Food -> `food` (new); Clue -> `draw` {clue}; Blood -> `blood` (new); Role, Junk, Map, Powerstone, Incubator, Vibranium, other artifacts, `AttachedTo$` -> unread. Token abilities are never inherited (spec s.7) |
| `Investigate` | `draw` | `Amount` (1) | `clue: True` |
| `Amass` | `tokens` | 1 | `amass: True`, p = t = `Num`, types {army} |
| `Mana` | `mana` | `Amount` (1) | `colors` from `Produced$` (`Any` / `Combo Any` = the identity, `C` colorless); `RestrictValid$` -> unread |
| `PutCounter` P1P1 | `counters` | `CounterNum` (1) | scope self / it / target / team; `Defined$ A & B` -> two abilities |
| `PutCounter` ENERGY, Defined You | `energy` (new) | `CounterNum` | |
| `PutCounter` other kinds (CHARGE, TIME, OIL, LOYALTY on another permanent, FINALITY, EVERYTHING, ...) | `counters` | `CounterNum` | `kind: "charge"` etc. (new); scope as above |
| `PutCounter` M1M1 on a target creature | `removal` | 1 | `dmg: CounterNum` (the regex's shrink) |
| `PutCounterAll` P1P1, ValidCards `<X>.YouCtrl` | `counters` | `CounterNum` | scope team, subject X |
| `Pump` NumAtt/NumDef >= 0 | `pump` | NumAtt | `t: NumDef`; scope self / it / target; `KW$` adds a `grant` (eot) |
| `Pump` negative on a target creature (or `IsCurse`) | `removal` | 1 | `dmg: -NumDef` |
| `PumpAll` ValidCards `<X>.YouCtrl` | `pump` / `grant` | | scope subject X, eot |
| `PumpAll` negative on opponents' creatures | `wipe` | 1 | `dmg`, one_sided |
| `Destroy` ValidTgts Creature / Permanent / lists holding one | `removal` | 1 | `any` when Permanent or a noncreature type is in the list; `NoRegen` ignored |
| `Destroy` ValidTgts only noncreature types, or own permanents, or Defined Self | unread | | as the regex |
| `DestroyAll` ValidCards Creature... | `wipe` | 1 | one_sided by OppCtrl / YouDontCtrl; artifact-only -> unread |
| `ChangeZone` Origin Battlefield, Destination Exile / Library, ValidTgts Creature / Permanent | `removal` | 1 | `any` as Destroy |
| `ChangeZone` Origin Battlefield, Destination Hand, ValidTgts Creature / Permanent | `removal` | 1 | `bounce: True` |
| `ChangeZone` Origin Library, Destination Battlefield, ChangeType Land(.Basic) | `land` | `ChangeNum` (1) | `hand`: the count of a following Library -> Hand land step; a Library -> Library search step is bookkeeping (noop) |
| `ChangeZone` Origin Library, Destination Hand, ChangeType Land | `land` | 1 | `hand: 1`, amount 0 onto the battlefield: as the regex reads "into your hand" |
| `ChangeZone` Origin Hand, Destination Battlefield, ChangeType Land | `land` | 1 | `from_hand: True` |
| `ChangeZone` from Graveyard / Exile, tutors for nonlands, Defined Self | unread | | |
| `ChangeZoneAll` Origin Battlefield, ChangeType Creature / Permanent.nonLand, Destination Exile / Hand / Library | `wipe` | 1 | one_sided by OppCtrl |
| `Sacrifice` SacValid Creature, Defined an opponent / ValidTgts Player | `removal` | 1 | `edict: True` |
| `Sacrifice` Defined You | unread | | a cost-like effect on me |
| `Counter` TargetType Spell | `counter` | 1 | `only`: "creature" / "noncreature" when ValidTgts says so |
| `Dig` DestinationZone Hand (default), SourceZone Library, Defined You | `draw` | `ChangeNum` (All / Any -> DigNum) | `impulse: True` (the regex's word for it) |
| `Dig` DestinationZone Exile + `Effect` with a `MayPlay` static (the impulse template) | `draw` | `ChangeNum` | `impulse: True`, `until`: "turn" (default duration) / "next_turn" (`UntilTheEndOfYourNextTurn`, `UntilYourNextEndStep`, `UntilYourNextTurn`) / "ever" (`Permanent`) |
| `Dig` on another player's library (Defined Opponent / TriggeredTarget) or into the graveyard | unread / noop | | graveyard-only digs change nothing: noop |
| `Effect` with `StaticAbilities$` whose mode is `Continuous | Affected$ You | AdjustLandPlays$ N` | `land` | N | `extra_drop: True` |
| `Effect` with a `CantBlockBy ValidAttacker$ Card.IsRemembered` static after a targeted Pump | `grant` | UNBLOCKABLE | scope target, eot |
| `Effect` otherwise | unread | | |
| `Charm` | modal | | `CharmNum` < number of choices -> each choice `modal: "one"`, else "any" |
| `BecomeMonarch` | `draw` | 1 | `monarch: True`, when `end` (the regex's rule) |
| `Poison` | `poison` | `Num` | |
| `Tap` ValidTgts Creature | `tap` (new) | 1 (TargetMax) | taps an opposing blocker for the turn |
| `Fight` | `removal` | 1 | `fight: True` |
| `Scry`, `Surveil`, `Shuffle`, `Reveal`, `Cleanup`, `StoreSVar`, `ChooseType`, `ChooseColor`, `ChooseGeneric`, `RearrangeTopOfLibrary`, Library -> Library `ChangeZone` search steps | noop | | read, no model effect |
| `ImmediateTrigger` with `Cost$` | the executed chain | | the cost goes on the trigger (section 7.7) |
| `WinsGame`, `Play`, `CopyPermanent`, `Clone`, `CopySpellAbility`, `Animate`, `Attach`, `GainControl`, `Goad`, `Proliferate`, `Explore`, `Incubate`, `Radiation`, `Vote`, `RepeatEach`, `Repeat`, `Branch`, `DelayedTrigger`, `GenericChoice`, `ChooseCard`, `DigUntil`, `Untap`, `UntapAll`, `Regenerate`, `MultiplyCounter`, `MoveCounter`, `RemoveCounter`, `SetState`, `Manifest*`, `TimeTravel`, `Connive`, `VillainousChoice`, `Discover`, `AlterAttribute`, `RingTemptsYou`, and every other ApiType | unread | | |

A `Mana` ability with `Cost$ T` becomes the `{T}: Add` record the engine already merges (`_merge_tap_mana`).

### 7.5 Statics (`S:`)

| Forge | result |
|---|---|
| `Continuous | Affected$ <X>.YouCtrl(+Other) | AddPower$ P | AddToughness$ T` | `anthem` (amount P, `t`, scope subject X, `other`) |
| `Continuous | AffectedDefined$ Self` (or `Affected$ Card.Self`) `| AddPower$ X` | `anthem` scope self; X through 7.9 (Zinnia: a count; Rose Tyler: counters of a kind) |
| `Continuous | Affected$ <X>.YouCtrl | AddKeyword$ A & B` | `grant` (bits; an unknown keyword makes the unit incomplete) |
| `Continuous | AffectedDefined$ Equipped|Enchanted | AddPower / AddToughness / AddKeyword` | the card's equipment bonus (`equip`: p, t, kw; aura when Enchanted), merged with the regex's `K:Equip` cost read |
| `Continuous | Affected$ You | AdjustLandPlays$ N` | `land` static, `extra_drop` |
| `Continuous | Affected$ You | SetMaxHandSize$ ...`, `MayLookAt` | noop |
| `Continuous` with `AffectedZone$` other than Battlefield, `SetPower`, `AddType`, `AddTrigger`, `AddAbility`, `AddStaticAbility`, `MayPlay` | unread |
| `Condition$ PlayerTurn` on a static | the condition `("my_turn",)` (7.8) |
| `ReduceCost | ValidCard$ <X> | Type$ Spell | Amount$ N` | `reduce` (subject X: `Creature` -> {"creature"}, a type word, ...); `Card.Self` -> noop (its own cost break, the regex's NOISE); an unmappable ValidCard (`Card.YouDontOwn`) -> unread |
| `ReduceCost | ValidCard$ <X>.YouCtrl | Type$ Ability | Amount$ N` | `reduce` with `kind: "ability"` (Sam: Food abilities cost {1} less) |
| `CantBlock | ValidCard$ Card.Self` | the CANT_BLOCK bit |
| `CantBlockBy` with a blocker restriction, `CantAttack`, `Panharmonicon`, `CastWithFlash`, `AlternativeCost`, `RaiseCost`, `MustAttack`, `IgnoreLegendRule`, `CombatDamageToughness`, `CanAttackDefender`, ... | unread |

An `attacking` restriction on an anthem's or grant's `Affected$` is ignorable (recorded in `extra["ignored"]`): the
engine's statics matter in combat, where my bodies are attackers.

### 7.6 Selectors -> subjects

`<Head>.<r1>+<r2>...`, alternatives separated by commas. Head: `Card` (nothing), `Creature` (nothing, or "creature" in
a `cast` subject), `Permanent` (nothing: the engine's subject matcher treats it as any creature), `Artifact`,
`Enchantment`, `Land`, `Planeswalker`, `Equipment`, `Aura`, `Instant`, `Sorcery`, `Treasure`, `Food`, `Clue`, a
creature type (lower case, known to `simcards._type_forms` or a `_GROUPS` word such as `Outlaw`), else unmappable.
Restrictions: `YouCtrl` / `YouOwn` (mine), `OppCtrl` / `YouDontCtrl` / `OppOwn` (theirs), `Other` / `StrictlyOther`,
`Self` / `StrictlySelf`, `token`, `!token` / `nonToken` (NONTOKEN), `nonCreature`, `nonLand`, `Legendary`,
`Colorless`, `Multicolor`, a color word, a card-type word, a creature type, `ChosenType` (CHOSEN). Alternatives whose
restrictions agree except for the head union their heads (Mutant / Ninja / Turtle). Anything else is unmappable:
in a trigger's selector it becomes an unevaluable condition (7.3), in a count a floor (7.9), in a static the unit is
unread.

### 7.7 Costs (`Cost$`)

Parts separated by spaces, into the schema's cost dict `{tap, generic, pips, x, sac, other, loyalty}` plus new keys:

| part | result |
|---|---|
| `T` | tap |
| mana shards `2 G`, `WB` (hybrid -> the first identity color), `X`, `C` | generic / pips / x |
| `Sac<1/CARDNAME>` | `sac: True` (unchanged: skipped by the engine) |
| `Sac<n/<selector>>` | `sac_what: (n, subject)` (new) |
| `AddCounter<n/LOYALTY>` | loyalty n (a plus line) |
| `SubCounter<n/LOYALTY>` | `other` (a minus line: unread, as now) |
| `SubCounter<n/KIND>` | `ctr: (n, kind)` (new) |
| `PayEnergy<n>` | `energy: n` (new) |
| `PayLife<n>` | `life: n` (new) |
| `Discard<n/Card>` | `discard: n` (new); `Discard<0/Hand>` -> other |
| `Exile*`, `Return`, `tapXType`, `Exert`, `RemoveAnyCounter`, `Mill`, `Draw`, `Q`, anything else | `other: True` (the activation is read and skipped, as now) |

A triggered unit whose chain starts with an `AB$` (a cost inside a trigger: "you may pay {2} / sacrifice a land. When
you do, ...") carries the cost in `extra["cost"]`; the engine pays it at fire time or skips the effect (section 8.3).
`Planeswalker$ True` with `AddCounter` is a plus line; `SorcerySpeed$ True` is ignored (the engine activates in its
main phases).

### 7.8 Conditions the engine evaluates (`extra["if"]`)

A closed grammar, read from `CheckSVar$` / `SVarCompare$`, `ConditionCheckSVar$` / `ConditionSVarCompare$`,
`IsPresent$` / `PresentCompare$`, `ConditionPresent$` / `ConditionCompare$` (with `ConditionDefined$ Self`),
`Condition$ PlayerTurn`, `ActivatorThisTurnCast$`, and `Count$` heads. Comparators `EQ GE GT LE LT NE` with an int.

| condition | reads | engine |
|---|---|---|
| `("count", subject, cmp, n)` | `Count$Valid <sel>` with a mappable selector; `IsPresent$ <sel>` | `_count(subject)` |
| `("hand", cmp, n)` | `Count$ValidHand Card.YouOwn`, `Count$InYourHand` | cards in hand |
| `("life", cmp, n)` | `Count$YourLifeTotal` | my life |
| `("lands", cmp, n)` | `Count$Valid Land.YouCtrl` | lands |
| `("cast", subject, cmp, n)` | `Count$ThisTurnCast_<sel>`, `ActivatorThisTurnCast$ EQn` | spells I cast this turn (a new per-turn list of plans) |
| `("entered", subject, cmp, n)` | `Count$ThisTurnEntered_Battlefield_<sel>` | permanents that entered under my control this turn (new per-turn list) |
| `("my_turn",)` | `Condition$ PlayerTurn` | the static holds on my turn |
| `("ctr", kind, cmp, n)` | `Card.counters_GEn_KIND` on Self, `Count$CardCounters.KIND` | this card's counters of that kind |
| `("power", cmp, n)` | `ConditionDefined$ Self | ConditionPresent$ Creature.powerGEn` | this body's power |
| `("opp_lost", cmp, n)` | `PlayerCountRegisteredOpponents$HighestLifeLostThisTurn`, `PlayerCountDefinedRegistered$HighestLifeLostThisTurn`, `Count$LifeOppsLostThisTurn` | the most life any opponent lost this turn (new per-turn counter) |
| `("gained", cmp, n)` | `Count$LifeYouGainedThisTurn` | life I gained this turn (new per-turn counter) |

Anything else (`Delirium`, `Threshold`, graveyard counts, `ResolvedThisTurn`, remembered objects, `Sacrificed$`,
`TriggeredSpellAbility$`, ...) is unevaluable: `extra["cond"] = True`, `cond_text` set, the unit incomplete. The
engine evaluates `if` at fire time (triggers, activations) or at every `_fresh` (statics); `cond` keeps today's cond_p
/ cond_static_from hypotheses.

### 7.9 Amounts (`Count$` and friends)

| Forge | amount |
|---|---|
| an integer | int |
| `Count$xPaid` (with `X` in the cost), `Number$X` | `"x"` |
| `Count$Valid <sel>` with a mappable selector (`YouCtrl` required) | `("count", subject)` |
| `Count$ValidHand Card.YouOwn`, `Count$InYourHand` | `("count", {"hand"})` |
| `PlayerCountOpponents$Amount`, `Count$OppsAlive` | `("count", {"opponent"})` |
| `Count$Valid Land.YouCtrl` | `("count", {"land"})` (the engine counts lands) |
| `TriggerCount$DamageAmount` | `("damage",)` |
| `Count$CardPower`, `Count$CardToughness` | `("stat", "power" / "toughness", "self")` (new: this card's) |
| `TriggeredCard$CardPower`, `TriggeredCard$CardToughness` | `("stat", ..., "it")` (new: the body the trigger is about) |
| `Count$CardCounters.KIND` | `("ctr", kind)` (new: this card's counters of that kind; P1P1 included) |
| `.../Plus.N`, `/Twice`, `/HalfUp`, `/Minus.N` and every other head (`Sacrificed$`, `Remembered$`, `Targeted$`, `Count$Compare`, `GreatestCardManaCost`, ...) | a floor: the amount 1 (or the integer the expression names) with `approx: True`, the unit incomplete |

## 8. Schema growth (pcb/simcards.py)

- `WHENS` + `"sac"`: whenever I sacrifice a permanent of the subject (fired by every sacrifice the engine makes:
  costs, Food / Clue / Blood / Treasure use, edicts I suffer).
- `EFFECTS` + `"food"`, `"blood"` (artifact tokens by count, like treasure), `"energy"` (a pool), `"lose"` (I lose
  life), `"discard"` (standalone), `"tap"` (tap an opposing blocker). Clue stays `draw` + `clue` (compatibility).
- Amount forms + `("stat", "power"|"toughness", "self"|"it")`, `("ctr", kind)`.
- Extras: `counters` `kind` (default "p1p1"); `draw` `who: "opponent"`; `mill` `who` gains "self" and "all";
  `draw` `impulse` gains `until` ("turn" / "next_turn" / "ever"; absent = the regex's plain draw, unchanged);
  `reduce` `kind: "ability"`; `if` (7.8), `cond_text`, `ignored`; `by: "forge"`; a triggered ability's `cost` (7.7).
- Cost dict + `sac_what`, `ctr`, `energy`, `life`, `discard`.
- `Sim` + `reader` ("forge" / "regex" / "both" / "none": which readers gave abilities), `noops` (words).
- `PARSER_VERSION = 3`; `FORGE_VERSION = 1` in forgeread (bump when the mapping tables change; the calibration
  records both).
- `describe()` renders every new form: "whenever you sacrifice a creature: draws 1 (forge)", "at the beginning of
  combat: makes 1 Food (forge)", "if you control 6 or more Humans", "not modelled: scry 2". The web app's card-read
  list shows them unchanged.

## 9. Reader order, review list, unread list

- `compile_card(cdb, card, info, trig=None, readers=None)`; `readers` defaults to `PCB_READERS` (env, default
  `"forge,regex"`); the cache key includes it. With Forge off the output is byte-identical to today's except for the
  regex-side additions in section 8 (none change a regex reading).
- Per Oracle line: Forge units first (7.2). Where Forge read the line and the regex also reads it, both readings are
  compared as sorted tuples of `(when, effect, amount, who/scope/dmg)`; a difference appends one JSON line to
  `data/user/reader_review.jsonl`: `{"date", "card", "line", "forge": [words], "regex": [words], "kept": "forge"}`,
  deduplicated by (card, line, forge words, regex words) within a process and against the file. Unmatched units
  (7.2) are logged the same way with `"kind": "unmatched"`. Nothing reads the file back; it is Colt's review list.
- `scripts/reader_report.py` (section 11) writes `data/user/reader_unread.json`: the cards of the 75 decks left
  unread by both readers (quality unmodelled, or vanilla with unread lines, or partial), with their unread lines and
  the count; the later Claude pass reads it.

## 10. Engine moves (pcb/playtest.py), each a labelled hypothesis in data/playtest.json "engine"

1. **Food, Clue, Blood as counts** per seat (`food`, `clues`, `blood`), like Treasure: they count as artifacts and
   tokens for `_count` and for `sac_what` costs; using one fires `sac`. Policies: Clue in main 2 at {2} each
   (unchanged). Food: `{2}` in main 2 while `life <= food_life_below` (H5, 30). Blood: `{1}` and a discard in main 2
   when the hand holds a land and `lands >= blood_land_floor` (H6, 7), else never. A `reduce` with `kind: "ability"`
   on the token's type lowers the mana part (Sam: Food at {1}).
2. **Sacrifice as a cost** (`sac_what`): paid from creature tokens matching the subject (the smallest stack first),
   then Treasure / Food / Clue / Blood for artifact or token subjects, then a land only while `lands > sac_land_keep`
   (H7, 7). Never a nontoken creature, never the commander (rule, not a number). `Sac<1/CARDNAME>` stays skipped.
3. **Costs on triggers** (`extra["cost"]` on a triggered ability): paid at fire time by the activation's payer
   (mana from the pool, `sac_what`, `energy`, `life`, `discard`); unpaid, the effect is skipped. Mana exists only
   while my main phases run (begin_combat, attack and hit triggers fire inside them), so on another seat's turn a mana
   part is paid from `open`, the mana left up at the end of my turn (what `_answer` spends on held counters), and at
   my upkeep, before the pool is built, a mana part is never paid (the effect is skipped; no such cost is on a WotC
   commander's upkeep line). Life is paid only
   while `life - n >= pay_life_floor` (H8, 20); a discard cost only when the hand holds a land beyond the lands kept
   or `len(hand) >= discard_cost_hand_min` (H9, 4), discarding by the existing order.
4. **Counters other than +1/+1**: `_Body.ctrs` / `_Perm.ctrs` (`kind -> n`), `seat.energy`; `counters` with a kind
   goes there; `("ctr", kind)` reads them; `ctr` and `energy` costs pay from them; `("ctr", ...)` conditions read
   them. Nothing else uses them (loyalty stays unmodelled).
5. **Condition evaluator** (7.8): `_holds(cond, src, body)`; per-turn state added to the seat: `cast_turn` (plans
   cast this turn), `entered_turn` (entities), `gained_turn`, and per-seat `lost_turn` (life lost this turn, for
   `opp_lost`), cleared each round.
6. **Exile with "may play"** (`impulse` with `until`): the drawn card enters the hand with an expiry turn
   (`seat.impulse: {id(plan) -> turn}`); "turn" expires at my end step, "next_turn" at my next end step, "ever"
   never. Expiring cards cast first within their class (the sort key puts a card expiring this turn ahead); an
   unplayed expiring card leaves the hand at the end step. A land with "may play" is a land drop.
7. **Who draws / mills / discards / loses**: `draw` with `who: "opponent"` makes the victim draw; `mill` with
   `"self"` / `"all"`; `discard` on the victims; `lose` lowers my life and may kill me (`hurt` from myself, cause
   "drain").
8. **Tap**: `_Body.frozen` (set by a tap effect on the target's best blocker, cleared at its owner's untap);
   `units()` skips frozen bodies. The existing attack-tap limitation (attackers block on others' turns) is left as is
   and noted in the spec's non-goals; changing it is a pilot hypothesis for another slice.

Every number above is a hypothesis in `data/playtest.json` with a `_name` note (H5-H9), the file's convention.

## 11. Validation and report

- `tests/test_forgeread.py`: the translator on synthetic scripts written here in Forge's format (one per table row
  family: each trigger mode, each ApiType family, selectors, costs, conditions, amounts, description matching, an
  incomplete unit, an unmatched unit, a token script lookup through a temp `tokenscripts` dir). No Forge file is
  copied; the scripts are ours.
- `tests/test_simcards_cards.py`: one fixture per WotC commander the translator reads (the 17 "today" ones and every
  "step 1" one the engine moves allow): compile the commander, build a small table (`tests/test_playtest.table`,
  `put`, `stack`), run the event (`_fire_simple("begin_combat")`, `_combat()`, `_cast`, `_enter_body`, ...), assert
  the count (Sam: `g.food == 1`; Tegwyll: a Faerie dies -> hand +1, life -1; Davros: an opponent lost 3 -> a Dalek).
  Skips cleanly without `data/raw/forge`.
- `tests/test_fetch_forge.py`: the pin file's shape, the index builder on a temp tree, path safety (a path outside the
  root is refused). No network.
- `scripts/reader_report.py`: compiles the 75 decks twice (`readers="regex"` and `"forge,regex"`) and writes
  `docs/research/2026-10-21-forge-reader-report.md`: per deck and pooled, the quality labels under each, lines read
  (Forge / regex / both / neither), cards whose play changed (the ability multiset differs between the two compiles,
  noops excluded), the 79 commanders' labels before and after against the addendum's 17 / 26 / 36 tiers, and the
  unread list's size. Numbers only: no Forge text in the report.
- Calibration: `PARSER_VERSION = 3`, `scripts/calibrate_playtest.py` in the background (20-35 min of CPU), the
  model committed, the certified list reported next to the 2026-10-20 one (screw only) with each hole's moved /
  named / false-alarm numbers.

## 12. Calls I made (check these)

1. The pin is committed at `data/forge_pin.json`; the checkout is not. A sha is a reference, not Forge content.
2. A unit attaches to an Oracle line by its description (equality, containment, then Jaccard >= 0.5). Unmatched units
   are dropped and logged, never added blind, so a line is never read twice.
3. An unmappable restriction on a trigger's selector fires the broad trigger with `cond` (half the time) and lists the
   line, rather than reading it broadly and exactly as the regex does. The review list shows every such disagreement.
4. Noops (scry, surveil, an opponent's life gain, a library search step) count as read lines with "not modelled"
   wording and never as play changed. They live in `Sim.noops`, not in `abilities`, so a creature with only a scry
   line keeps no "abilities" threat bonus.
5. Forge's reading wins every disagreement (the task's rule). Where Forge reads nothing on a line, the regex reads it
   alone, so no card reads worse than today unless Forge reads the line with cond (call 3).
6. Tokens stay vanilla; the named artifact tokens Treasure, Gold, Food, Clue, Blood are counts; every other token
   script is unread.
7. The tap effect uses its own `frozen` flag so the attack-tap limitation is neither fixed nor worsened here.
8. The five new numbers (H5-H9) are a priori guesses, written as such; the calibration measures their effect only
   through the certified holes.
9. `K:` keyword lines stay with the regex (it reads them; Forge's `Equip:1` cost joins the Forge equipment bonus).
10. Trigger costs ("you may pay {2}. When you do, ...") are modelled as a cost on the trigger; the pilot pays when
    it can under the cost rules, so "may" is "yes when affordable".
11. (Builder check, 2026-10-21) A noop line (scry, surveil, an opponent's life gain) is a read line: it is not in
    `Sim.unparsed`, so a creature whose only other line is "scry 2" is `parsed`, the reslot loop may cut it (the sim
    does know what it is), and the Claude pass never receives it (Claude cannot model library order either). The
    report shows the parsed share with and without noop-only lines counted, so the headline is honest.
12. (Builder check) If the recalibration under `PARSER_VERSION` 3 comes out uncalibrated or de-certifies mana screw,
    that model is committed as is and reported: the loop goes report-only in the app until a later slice earns it
    back. Leaving `PARSER_VERSION` at 2 with the Forge reader live would be a silently stale model that no test
    catches. No second calibration pass is budgeted for this slice.
13. (Builder check) `tests/test_simcards.py`'s existing classes document the regex reader: their `sim()` helper
    compiles with `readers=("regex",)`. The Forge path is tested by `tests/test_forgeread.py` (synthetic scripts),
    the `Readers` class and `tests/test_simcards_cards.py` (real cards, skipped without the checkout).
    `tests/test_playtest.py`'s real-card game tests run the default readers; a reading that changes an assertion
    there is updated to the Forge reading with a note.
14. (Builder check) The research session's per-commander tier list (deck, commander, the regex label on 2026-10-20,
    today / step1 / beyond) is copied to `tests/fixtures/forge_tiers_2026-10-21.json` (names and labels only, no
    Forge text) before that scratch directory is cleaned; the report and the fixture coverage test read it. "The
    translator reads a commander" means at least one ability of its came from Forge (`reader` in forge / both), not
    a complete script.
15. (Build, 2026-10-21) A Forge unit's activated ability with several effects ("+1: draw two cards, then mill a
    card"; Dina's gain and counters) is one activation: the effects become one `multi` ability whose `parts` the
    engine applies after paying once (`simcards._one_activation`, `playtest._apply`); `simcards.flat()` lists the
    parts for anyone asking what a card does. The regex's activations stay one ability per effect, each paying, as
    its tests document; its double payment on a two-effect activation is a pre-existing limitation left alone.
16. (Build) A selector whose alternatives mix a creature type with a card type ("Artificer or artifact spell") can't
    be said in the schema (its subject words AND together): the type alternative is dropped and named in
    `extra["ignored"]`, so the ability fires on the card type alone, deterministically, rather than half the time.
17. (Build) Pools of mana exist only during my turn, so a trigger's mana cost is paid from the pool while it is my
    turn and the pool is built, from `open` on another seat's turn, and never at my upkeep; "may" is "yes when
    affordable" (call 10). `_pay_cost` checks every part first and pays all or nothing.

## 13. Left to the builder

- Exact normalization of descriptions and the Jaccard tokenizer; the index cache's format.
- The order of the cost payer's fallbacks within a kind (which token stack first) beyond "smallest first".
- The report's table layout.
- The describe() wording for each new form, as long as it is plain words and names the reader.
