"""Design mode: build a deck from the commander outward (docs/superpowers/specs/2026-10-13-design-mode-design.md).

  1 identity.interpret      Claude reads the commander: brief, directions, theme jobs, concept words, queries
    grounding.grade_directions  code grades all three directions in one pool pass and takes the first feasible one
                            in Claude's ranking; thin optional jobs lighten it, thin essential ones are conflicts
  2 discover.discover       six candidate pipelines; EDHREC is evidence, never a score
    grounding.attach_resonance  code-verified flavor evidence and baggage on every candidate
  3 curate.score_candidates Claude scores M/T/E/R and a purpose; code computes the total
  4 curate.assemble         the precon skeleton filled by design score, then job balancing
  5 curate.curate           Claude compares and swaps; code validates and writes the confidence report
    deckbrief.force_pets    the player's pet cards go in last; never-cards left the pool after discovery

If step 5 fails the code-built draft is returned with a limitation; if step 1 or 3 fails there is no deck to show,
so the ClaudeError propagates.
"""
import os

from . import (builder, claude, curate, deckbrief, directions, discover, engine, flavor_eval, grounding, identity,
               net, packages)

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


def run(cdb, model, commander, partner=None, bracket=2, max_price=25.0, signal=None, memory="", craft="",
        deck_brief=None, client=None, flavor=None, art_loader=net.cached_image, progress=None, check_combos=True,
        cache_dir=None, fetch_theme=None, printings=None):
    say = progress or (lambda stage, message: None)
    cache_dir = cache_dir or CACHE_DIR
    flavor = flavor if flavor is not None else discover.FlavorIndex()
    printings = printings if printings is not None else flavor_eval.Printings()
    info = builder.analyze_commander(cdb, commander, partner)
    builder.resolve_theme(cdb, info, None)
    skel = builder.make_skeleton(model, info, None)
    calls = {}

    say("identity", "Reading the commander: rules text, art and story")
    ident = identity.interpret(info, bracket, max_price, signal, _art(info, art_loader),
                               flavor.flavor_text(info["card"]["oracle_id"]), client, cache_dir, brief=deck_brief,
                               craft=craft)
    calls["identity"] = ident["call"]
    brief, limitations = ident["identity"], list(ident["limitations"])
    brief, lims = identity.drop_unknown_cards(cdb, brief)
    limitations += lims

    say("discovery", "Grading the three directions against the card pool, then finding candidates")
    fconcept = grounding.build_concept(info, brief, flavor)  # what flavor_eval checks cards against
    brief, depth, grades, lims = grounding.grade_directions(cdb, info, brief, bracket, max_price, fconcept, printings)
    brief = dict(brief, depth=depth)
    limitations += lims
    cbrief = directions.creative_brief(brief)  # frozen: what the checks and the report hold the deck to
    found = discover.discover(cdb, model, info, brief, bracket, max_price, flavor, fetch_theme=fetch_theme)
    limitations += found["limitations"]
    never, notes = deckbrief.never_names(cdb, deck_brief)
    limitations += notes
    if never:
        found["candidates"] = [c for c in found["candidates"] if c["name"] not in never]
        found["base_pool"] = [e for e in found["base_pool"] if e["name"] not in never]
    candidates = grounding.attach_resonance(found["candidates"], fconcept, printings, flavor)

    say("scoring", "Scoring %d candidates on mechanics, theme, experience and role" % len(found["candidates"]))
    scored = curate.score_candidates(brief, candidates, memory, client, cache_dir)
    calls["scoring"] = scored["call"]
    limitations += scored["limitations"]

    say("assembly", "Assembling the draft on the precon skeleton")
    deck, pool, combos, moves = curate.assemble(cdb, model, info, skel, scored["scored"], found["base_pool"],
                                                brief["jobs"], bracket, max_price, check_combos)

    cmdrs = [c for c in (info["card"], info.get("partner")) if c]  # the commander counts as a deck card
    say("curation", "Comparing cards for each job and writing the reasons")
    applied, rejected, result, curated = [], [], {}, True
    try:
        cur = curate.curate(cdb, info, brief, skel, deck, pool, bracket, max_price, memory, client, cache_dir,
                            view=packages.evaluate(deck, pool, brief, [], cmdrs))
        calls["curation"], result = cur["call"], cur["result"]
        deck, applied, rejected = curate.apply_changes(cdb, info, deck, pool, result, brief["jobs"], bracket,
                                                       max_price, never)
        deck = curate.apply_notes(cdb, deck, result)
    except claude.ClaudeError as e:
        curated = False
        limitations.append("Curation didn't run (%s), so this is the code-built draft." % e)
    deck, notes = deckbrief.force_pets(cdb, info, deck, pool, deck_brief, bracket, max_price)
    limitations += notes
    if check_combos:  # job balancing and curation both add cards after enforce_combos ran
        deck, combos, reverted = curate.revert_combos(info, deck, bracket, combos)
        rejected += reverted
        applied = [a for a in applied if a["add"] not in {r["add"] for r in reverted}]

    rels, dropped_rels = packages.verify_relationships(cdb, deck, result.get("relationships") or [], brief, cmdrs)
    if dropped_rels:
        limitations.append("Relationships that named cards outside the final deck were dropped: %s."
                           % ", ".join(dropped_rels))
    view = packages.evaluate(deck, pool, brief, rels, cmdrs)
    closing = packages.closing_check(cdb, deck, brief, result.get("closing_paths") or {}, cmdrs)
    essentials = packages.essentials_status(deck, brief, cbrief, result.get("essentials") or [], cmdrs)
    signature, dropped = curate.keep_signature(cdb, deck, result.get("signature") or [])
    limitations += ["Signature pick %s was dropped: it's not in the final deck." % n for n in dropped]
    concept, selections = curate.flag_rejected(deck, rejected, result.get("identity"), result.get("selections") or [])
    misses = curate.purpose_misses(deck)
    if misses:
        limitations.append("%d theme cards have no defensible purpose: too few candidates passed the purpose gate, so "
                           "the best of the rest fill those slots (%s)." % (len(misses), ", ".join(misses)))
    rep = curate.report(cdb, model, info, skel, deck, bracket, brief, combos, rejected, limitations, calls,
                        kept=result.get("kept_despite_baggage"))
    rep["audit"] = grounding.audit(deck, fconcept, [s["name"] for s in signature], found["base_pool"], printings)
    return {"info": info, "skel": skel, "pool": pool, "deck": deck, "bracket": bracket, "theme": None,
            "combos": combos or [], "engine": engine.read_engine(info), "creativity": 0, "max_price": max_price,
            "mode": "design", "deck_brief": deckbrief.normalize(deck_brief),
            "design_mode": {"identity": brief, "creative_brief": cbrief, "grades": grades,
                            "purpose_misses": misses, "self_scored": sum(1 for d in deck if d.get("self_scored")),
                            "relationships": rels, "packages": view["packages"], "isolated": view["isolated"],
                            "on_type": view["on_type"], "closing_paths": closing, "essentials": essentials,
                            "discovery": found["counts"], "moves": moves, "curated": curated,
                            "applied": applied, "rejected": rejected, "concept": concept,
                            "selections": selections, "signature": signature,
                            "alternatives": result.get("alternatives") or [],
                            "creative_check": result.get("creative_check") or [], "report": rep,
                            "signal": signal or "none", "depth": depth, "excluded": fconcept["excluded"],
                            "custom_gaps": curate.custom_gaps(result, brief["jobs"])}}
