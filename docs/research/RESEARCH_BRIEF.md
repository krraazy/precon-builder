# Research brief: how WotC designs flavor-first Commander precons (2024-10-13 to 2026-10-13)

Shared instructions for every researcher. The goal is evidence for a repeatable *creative* method: how a story,
universe, character or fantasy becomes a cohesive Commander deck. Deck-building basics (land counts, ramp, curve,
legality) are constraints, not the subject.

## Ground rules
- **Evidence labels on every claim.** `[VERIFIED: <url>]` = a primary or card-data source says it. `[INFERRED]` =
  your reasoning from the finished product. `[UNRESOLVED]` = we can't tell. Never present an inferred internal WotC
  process as fact.
- **Primary sources first:** magic.wizards.com decklist / card-image-gallery articles, articles by the deck designers,
  Making Magic, Card Preview/feature articles, official lore and character pages, designer interviews. EDHREC and
  community sources only as supporting evidence, labeled as such.
- **Exact product printing.** Use `python3 scripts/research_decklist.py <deck_id>` (run from the repo root,
  `/Users/colt/Projects/precon-builder`). It lists every card with rules text, functional tags, whether the card was
  NEW in the product, and the printing MTGJSON lists for the product (set, number, artist, flavor name, flavor text,
  image URL). `--list` shows all deck ids in the window; `--json` gives JSON. Official decklist pages can show newer
  printings: trust the product printing.
- **Artwork.** Don't claim what an artwork shows unless an official source describes it or you looked at the image.
  To look: `curl -s -o <scratch>/x.jpg "<image url>"` then read the file as an image. Do this only for cards that
  define a deck's identity. Put downloads in `/private/tmp/claude-501/-Users-colt-Developer/9bac4529-d33d-4193-8deb-2388d3b8fa66/scratchpad/images/`, never in the repo.
- **Copyright.** Paraphrase. Quote at most a short phrase (under 15 words) from an article, with attribution. No
  long excerpts, no reproduced card galleries.
- **Don't fabricate** cards, text, art, lore or quotes. If a page won't load, say so and move on.
- **Write only your own files** under `docs/research/raw/` (named in your task). Don't edit other repo files, don't
  commit, don't run the app.

## Research questions (answer the ones your sources speak to)
1. What comes first: character, story, mechanical archetype, color identity, or the product's creative brief?
2. How do designers go from a broad universe to a specific deck concept?
3. How do they pick which characters, scenes, objects, abilities, relationships, jokes and story moments get a card?
4. How do they decide which of those become gameplay mechanics?
5. How are alternative mechanical interpretations considered and rejected?
6. How are existing cards/reprints chosen to represent moments, characters, objects, themes?
7. When is a weaker or less obvious card the better creative choice?
8. How do they keep a deck from being a generic tribal/equipment/graveyard/artifact/counters deck with thin flavor?
9. What constraints kill ideas (card availability, rules complexity, color identity, support, wordiness, play patterns)?
10. How is the central fantasy preserved when a mechanic changes in development?
11. How do new cards, commissioned art, treatments, tokens, card names / flavor names make it feel purpose-built?
12. How do process and product differ: original Magic setting vs licensed franchise vs faction world vs intro product?
13. What can be inferred from finished decklists alone, and what needs a designer account?

## Output 1: `docs/research/raw/<key>.md`
1. **Sources**: table of url, title, author/role, date, what it covers, loaded OK?
2. **Inventory check**: the decks in your product line(s) per official Wizards pages vs `--list`; any omissions,
   extra products, or naming differences.
3. **Case-study notes** per designer article: concept origin, how characters/moments were chosen, mechanics tried and
   rejected, reprint selection, what changed in testing, creative-team collaboration. Paraphrased, labeled, cited.
4. **Answers** to the research questions your evidence covers, each claim labeled.
5. **Deck analysis** for every deck in your line(s): central fantasy in one sentence; what the player does (verbs);
   how the gameplay expresses the fantasy; the 5-10 cards that make it recognizable; where flavor is thin; a
   1-5 judgement of flavor integration with reasons (label it `[INFERRED]`).
6. **Patterns**: what separates deep flavor integration from decoration in your line(s), with card examples.

## Output 2: `docs/research/raw/<key>_audit.json`
A JSON array, one object per card, for the decks your task marks **deep**: every nonland card plus any land with a
flavor name, new art or story reference. Fields (use null when unknown; don't guess):

```json
{
  "product": "Teenage Mutant Ninja Turtles", "set_code": "TMC", "deck": "Turtle Power!", "deck_id": "TurtlePower_TMC",
  "card": "Acidic Slime", "commander": false, "new_in_product": false,
  "printing": {"set": "TMC", "number": "48", "artist": "Michele Giorgi", "flavor_name": "Marauding Mutagen",
               "flavor_text_present": true, "art_checked": false},
  "type_line": "Creature — Ooze", "mechanical_role": "removal",
  "reference": {"kind": "object", "subject": "mutagen ooze", "source": "flavor name + flavor text (Donatello quote)"},
  "connection_via": ["flavor_name", "flavor_text"],
  "labels": ["flavorful_reprint", "functional_filler"],
  "strength": "moderate", "confidence": "verified",
  "why_useful": "artifact/enchantment removal on a body",
  "better_alternative": null,
  "notes": "UB flavor name re-skins a generic removal creature",
  "sources": ["https://scryfall.com/card/tmc/48"]
}
```

- `reference.kind`: character | relationship | location | event | object | ability | worldbuilding | joke | tone | none
- `connection_via` (any): name, flavor_name, artwork, flavor_text, rules_text, gameplay, type_line, set_or_frame
- `labels` (any, overlapping): `top_down`, `story_character`, `mechanical_metaphor`, `flavorful_reprint`,
  `thematic_glue`, `functional_filler`, `potential_mismatch`
- `strength`: strong | moderate | weak | none. `confidence`: verified | inferred | speculative
- Don't punish a card for doing a needed job; use `better_alternative` to name a more on-theme card that does a
  comparable job, if you know one (a real card; say why).

## Finish
Reply with: files written, decks covered deep vs light, the 5 most important findings (with labels), and any
source you couldn't load.
