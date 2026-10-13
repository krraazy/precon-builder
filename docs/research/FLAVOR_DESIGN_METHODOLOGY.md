# Flavor-first Commander design: the method

This turns the evidence in `PRECON_RESEARCH.md` (cited as **R§n**) into a repeatable process for the deck builder.
Where a step comes straight from a documented Wizards practice it says so. Where it adapts a practice to a builder
that can only use existing cards, it says that too. Weights and thresholds are **proposals to calibrate**, not
research findings.

The builder starts from a **commander the player picked**, often for its mechanics, its art or the character, not
from a universe brief. So Wizards' "product brief" step becomes "read the commander as the brief".

---

## 1. Principles (each with its evidence)

1. **Constraint first, then a slice, then a mechanic.** Every documented deck started from a brief that limited it,
   then picked a slice of the source it could hold, then a mechanic for that slice (R§5 Q1-Q2: TMNT, FINAL FANTASY,
   Marvel, Reality Fracture). For us, the constraints are the commander's color identity, the bracket and the budget.
   The slice is the aspect of the commander the deck is about.
2. **One throughline that is a metaphor, plus a few literal tropes.** Counters became leveling up, power 7 became FF
   VII, polymorph became Jace rewriting reality, and the graveyard trigger became studying the past (R§5 Q4). The
   throughline must be shareable by many existing cards. That's why TMNT rejected typal and ninjutsu (R§4).
3. **Grade mechanical interpretations explicitly before building** (R§5 Q5). Wizards' documented grounds for rejecting
   a mechanic:
   - ambiguity
   - a thin card pool
   - it fits only one character
   - learning difficulty
   - wordiness or rules overhead
   - thresholds too easy to reach
   - the wrong story reading
   - inside-baseball
   - a catch-all shape
4. **The commander's main ability should be the story's main act** (R§7: Jace's polymorph, Lathliss's brood). For a
   commander-first builder that's usually given. The job is to see it and build the creature suite and support so the
   act happens every game, even at a cost (Multiverse Reforged's 6+ creatures, R§4).
5. **Rules do the story's job; words and art reinforce it** (R§7). A card that represents the concept through what it
   does outranks one that only names or quotes it.
6. **Five channels for existing cards** (R§5 Q6). A card can carry the concept through:
   - (a) rules that mirror a story moment;
   - (b) a type line that already fits;
   - (c) the home setting or plane it was printed in;
   - (d) a name that already fits;
   - (e) a recaption: the builder's own one-line framing of an off-theme name, as Secret Lair does with new flavor
     text (R§4).
7. **Check for baggage.** Reprints bring their own story with them: Atarka in a deck about rebelling against Atarka;
   Phyrexian Mites in a world without Phyrexia (R§7). Flag a reprint whose setting or flavor contradicts the concept,
   and prefer an on-concept card that does the same job.
8. **Coverage target about 60%, commander verb first.** Holt targets about 60% of cards feeling like the setting for
   decks set in Magic's own worlds (R§1). Multiverse Reforged shows a deck can be excellent with less when the verb is
   the fantasy (R§6). Use 60% as a starting target and never as the only score.
9. **When a mechanic can't carry the idea, keep its name and verb.** The fantasy moves into naming rather than
   disappearing (R§5 Q10). For us: if the ideal mechanic has too few cards, keep the concept in the deck's name, a few
   signature cards and the per-card reasons, and build on the best available throughline.
10. **Label intent as inference.** A finished card can look like a deliberate callback and not be one (Oft-Nabbed
    Goat, R§4). Any lore or intent claim the builder makes must be marked *verified* (card text, set data, cited lore)
    or *interpretation*.
11. **Avoid both extremes** (from the commander-first brief). Some commanders want focused mechanical synergy, others a
    thematic reading. The method offers both and recommends one, rather than forcing a narrative onto every legend.

---

## 2. Two operating modes

| | Existing-card mode (default) | Custom-card concept mode |
|---|---|---|
| Output | A legal 100-card deck of real cards | The same deck, plus labelled playtest-card ideas for gaps |
| When | Always | When a load-bearing part of the fantasy has no real card (coverage check at CP5 fails) |
| Rule | Never invent cards, text, art or lore | Each idea is clearly marked **CUSTOM (not a real card)**, takes no slot in the legal list, and has its gap stated |
| Precedent | Every reprint channel in R§5 Q6 | Wizards fills gaps with new cards: 10-12 per deck in Magic's own worlds, many more in licensed decks (R§5 Q11) |

The app's existing "Where WotC would print new cards" panel becomes the custom-card output.

---

## 3. The workflow, with checkpoints

Each checkpoint (CP) gates the next. **The builder may not produce a card list before CP4 passes.** That's the
guard against jumping from a theme straight to cards.

### CP0. Read the commander (the brief)
- **Inputs:** commander and partner, oracle text, type line, color identity, set and set name, artist, flavor text;
  EDHREC themes and deck count; the player's optional preference (*mechanics / art / lore / identity*, default
  *balanced*).
- **Outputs:** a **commander dossier**.
  - **Mechanical thesis:** the trigger, the number it scales with, the payoff, and what resources it uses
    (`pcb/engine.py`).
  - **Identity facts:** creature types, plane or set, named relationships in its text, its art subject. Each fact is
    labelled *verified* (card data) or *interpretation*.
  - **Proven strategies:** EDHREC themes, as evidence only.
- **Passes when:** the thesis can be stated in one sentence. If not (a vanilla or very open commander), mark it as
  **open** and let concept generation lean on identity facts.

### CP1. Inventory the thematic material
- **Outputs:** a short list of the commander's *signature actions* (verbs from its text), *iconic objects and
  places*, *relationships* (named characters or types it cares about), *tone*, and the *home setting*.
- **Rule:** facts from card data are verified. Anything from model knowledge is marked *interpretation* unless backed
  by a cited source.

### CP2. Generate 3-4 distinct concepts
- **Required set:** one **mechanics-first** concept (the strongest expression of the thesis), one **flavor-first**
  concept (the character, setting or story), one **hybrid**, and optionally one **discovery** (an unusual but coherent
  reading).
- **Each concept has:**
  - a one-sentence central fantasy;
  - what the player feels they are doing;
  - 3-6 gameplay verbs;
  - how those verbs relate to the commander or source;
  - 1-3 candidate throughline mechanics.
- **Distinctness check:** the concepts must differ in throughline or slice, not just in name. Reject a set where two
  concepts would pick mostly the same cards.

### CP3. Grade the mechanical interpretations (per concept)
- **Inputs:** each concept's candidate throughlines, and for each a set of **retrieval queries** in Scryfall syntax,
  limited to the color identity.
- **The code runs the queries** and reports real pool depth: how many legal, in-budget, in-bracket cards exist.
- **Grading criteria** (R§5 Q5), each scored 0-2 with a reason:
  1. **Metaphor fit:** do the rules perform the fantasy?
  2. **Pool depth:** are there enough real cards? Fewer than about 25 is a warning, as with TMNT typal.
  3. **Commander synergy:** does the commander's own text pay it off?
  4. **Play clarity:** not too hard to learn, as with ninjutsu.
  5. **Distinctiveness:** not the generic EDHREC build.
  6. **Baggage risk:** does the pool drag in contradicting stories?
- **Passes when:** at least one throughline per concept scores at least 7 of 12 with pool depth at least 1. Otherwise
  revise the concept, or keep its fantasy in naming only (principle 9).

### CP4. Choose the direction and write the creative brief
- **Outputs:**
  - the chosen concept, its throughline and a one-paragraph brief;
  - **signature slots:** 5-10 cards or card kinds that must appear;
  - a **coverage target:** default 60%, adjusted by the player's preference;
  - **trade-off notes:** what the deck gives up for the fantasy.
- **Who decides:** the player picks from the graded concepts. If they don't, the builder recommends one and says why.
- **Revise or reject:** if the chosen concept's best throughline failed CP3, go back to CP2.

### CP5. Retrieve and rank cards on two separate axes
- **Mechanical contribution:** the tuned builder's score (EDHREC, WotC reprint habits), engine levers, and role in the
  skeleton.
- **Thematic resonance:** which of the five channels apply. Weights are in §4.
- **The two axes are never summed in secret.** Each candidate keeps both scores, and selection says which axis decided
  it.
- **Audit trail:** every pick keeps the 2-3 alternatives it beat for its slot, and why.

### CP6. Assemble within the skeleton
- The proven skeleton (lands, ramp, draw, removal, wipes, protection, curve) is a hard constraint, as it is today.
- Among cards that fill a role equally well, pick the more resonant one ("deliberate selection among comparable
  options"), unless the mechanical cost is unacceptable. "Unacceptable" means it drops the role below its minimum, or
  costs more than about 0.5 of the mechanical score: a proposal to calibrate.
- Theme slots go to signature cards first, then throughline cards, then discovery cards.

### CP7. Audit the deck
- **Hard checks (must pass):** 100 cards, singleton, color identity, bracket, budget, no banned 2-card combos.
- **Flavor audit:** the rubric in §5, plus the baggage list and the coverage measurement.
- **Consistency:** in sampled opening hands and first draws, how often does a signature or throughline card appear?
  (A proposal: about 1,000 simulated draws.)

### CP8. Revise
- If the rubric's *fantasy clarity* or *mechanics embody fantasy* score is under 3, or coverage is more than 15 points
  below target, swap the weakest-resonance theme slots and re-audit, at most twice. Then report what's still missing
  as custom-card gaps.

---

## 4. Thematic resonance weights (initial, to calibrate)

| Channel (R§5 Q6) | Example | Initial weight | Why this weight |
|---|---|---|---|
| Rules mirror a concept action (mechanical metaphor) | Clever Concealment phases out = disguise | 3 | R§7: rules doing the story's job is what separates deep from decorative |
| Directly names or depicts the commander, its relations or its home objects (verified) | Carnelian Orb of Dragonkind's flavor names Lathliss | 3 | Direct and verifiable |
| Type line already fits the concept | Steelbane Hydra (Turtle) in a Turtle deck | 2 | TMNT precedent; cheap and legible |
| Printed in the commander's home setting / set family | Kaladesh reprints in Living Energy | 2 | R§5 Q6: home-plane density explains the Living Energy vs Temur Roar gap |
| Art shows a concept subject (Scryfall art tag, community-curated) | `art:pizza` in a TMNT deck | 1.5 | Real but indirect; tags are community data |
| Name fits (wordplay or shared noun) | "Voice" cards for Miku | 1 | Secret Lair precedent; weakest that still reads |
| Recaption (the builder's framing only) | the builder's reason for an off-theme staple | 0.5 | It's our text, not the card's |
| **Baggage** (setting or flavor contradicts the concept) | Phyrexian Mites in a no-Phyrexia deck | **-2** | R§7 failure mode |

**Calibration plan.** Run the resonance scorer over the 11 hand-audited official decks and fit the weights so that
per-card scores rank like the researchers' strong / moderate / weak labels (Spearman's rank correlation, held-out
decks). Recalibrate with the player's swap and vote log (`taste.jsonl`).

**Calibration result (2026-10-13, `CALIBRATION.md`).** Over 833 hand-audited cards, the proposed weights give a
rank correlation of 0.61. Refitting on 8 decks raises the 3 held-out decks from 0.62 to 0.69. The fit moved three
weights:
- **Home setting 2 → 4.** It's the strongest code-checkable signal.
- **Type line 2 → 0.5.** A shared creature type alone is weak evidence, which matches the Temur Roar finding.
- **Rules-keyword 3 → 1.** A keyword in the rules text is only a stand-in for a real mechanical metaphor, so
  metaphors still need the scorer's judgment (Design mode's T score).

At deck level, the **share** of on-concept cards does not track the research ratings (correlation 0.10), which
confirms §1 principle 8: coverage is reported, never the score. `pcb/flavor_eval.py` uses the fitted weights and
keeps the proposals as `PROPOSED_WEIGHTS`.

---

## 5. Evaluation rubric (deck level, 1-5 each)

| Dimension | Question | Initial weight | Evidence |
|---|---|---|---|
| Fantasy clarity | Can a player state the fantasy after reading the commander plus five cards? | 0.20 | Rosewater's legibility test (R§4 Reality Fracture) |
| Mechanics embody fantasy | Does the throughline's rules text perform the fantasy? | 0.25 | R§7, the strongest separator |
| Card connection | Share and strength of on-concept cards (the coverage target) | 0.15 | Holt's ~60% |
| Consistency across games | How often signature or throughline cards appear in draws | 0.15 | Multiverse Reforged: the verb must land every game |
| Coherence | No baggage; characters and places agree; no other franchise's voice | 0.10 | Shared-print leakage, Atarka (R§7) |
| Distinct from generic archetype | Differs from the average EDHREC list in a way tied to the concept | 0.15 | "Avoid both extremes"; Temur Roar as the failure case |

**Reported separately (not folded into the score):**
- **Custom-card dependence:** how many load-bearing ideas needed custom cards.
- **Playability:** the precon comparison table, already in the app.

**Why these weights.** The research points to rules-embodiment and clarity as what separates Wizards' best decks, so
they carry the most. Coverage counts, but Multiverse Reforged shows it can mislead, so it stays modest. These are
starting values.

**Calibration plan.** The rubric must score the official decks in the same order as the research ratings:
Wakanda, Turtle Power! and Multiverse Reforged at the top; Temur Roar and Reign of Dragons at the bottom (R§6). Adjust
the weights until it does, then check against the player's own ratings.

---

## 6. Examples

**Worked well (copy the move).**
- **Turtle Power!:** brainstorm tropes, grade four themes, pick the one every card can share, give tropes rules
  shapes, solve the tone problem with a character.
- **Wakanda Forever:** make the resource (Vibranium) and the throne (monarch) the fiction.
- **Multiverse Reforged:** the commander's verb is the story, and the creature suite is bent so it always lands.
- **Lorehold Spirit:** the faction's discipline becomes a trigger, not a creature type.
- **Secret Lair decks:** the premise is the rules filter, and off-theme names are recaptioned.

**Didn't (avoid the move).**
- **Temur Roar:** type-line typal fill from other settings ("dragons first, Temur second").
- **Doom Prevails:** a catch-all roster that dilutes the main character, with no Doombots.
- **Shared lands:** a single printing quoting another franchise inside a deck.
- **Lorehold and Blight Curse:** falling back on the last block that pushed the mechanic, with clashing quotes.
- **Reign of Dragons:** intro-level flavor, which is fine for its audience but is the floor, not the model.

**Commander-first examples (what the builder should produce).**
- **Anowon, the Ruin Thief.**
  - *Mechanics-first:* evasive Rogues mill on hit.
  - *Flavor-first:* a vampire grave-robber looting Zendikar's ruins. Relics, Expeditions and graveyard theft as
    archaeology.
  - *Hybrid:* mill as the plunder, with Blackblade Reforged and Quietus Spike as stolen relics and a second clock.
- **Lathliss, Dragon Queen.**
  - *Mechanics-first:* nontoken Dragon density.
  - *Flavor-first:* the queen and her court, with kobold and goblin servants, a hoard, Sarkhan as a convert.
  - *Discovery:* Dragon eggs and broods, a nursery.
