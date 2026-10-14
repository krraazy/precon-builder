"""Code-verified grounding for Design mode's flavor (requirements F1-F3 in docs/research/FLAVOR_FIRST_AGENT_SPEC.md).

  build_concept     the identity brief's concept words + the commander's world -> a pcb.flavor_eval concept
  check_depth       F1: how many legal, in-budget cards each theme job's queries reach across the whole card pool.
                    A job thinner than its own minimum lightens the direction to C-light and lowers that minimum to
                    what exists, so job balancing never chases cards that aren't there.
  attach_resonance  F2/F3: per candidate, the channels code can verify (home setting, name, type, flavor text,
                    quoted speaker) and baggage (an excluded term on the card).
  audit             F4/F6/F7, report only: flavor coverage vs a 60% target, the odds a key card is in the first 10
                    cards, and the share of the deck outside EDHREC's top 60. Never fed back into scoring.

pcb.flavor_eval (another session's module) does the checking; this file only wires it in.
"""
import copy

from . import discover, flavor_eval


THEME = {"name", "flavor_text", "speaker", "direct"}  # a concept word or story character printed on the card
WEAK = {"type", "rules_keyword", "art_tag"}  # real string matches, but not a theme link on their own


def build_concept(info, brief, flavor=None):
    """The world is the commander's first real printing's family (discover.FlavorIndex.origin), not the card DB's
    default printing, which is often a reprint product (Rashmi's would be Duskmourn). flavor_eval's own home_setting
    stays off (empty setting): world is reported separately by attach_resonance, never as theme evidence."""
    c = brief.get("concept") or {}
    concept = flavor_eval.make_concept(info["card"]["name"], terms=c.get("terms") or [], types=c.get("types") or [],
                                       excluded=c.get("excluded") or [], characters=c.get("characters") or [])
    concept["world"] = flavor.origin(info["card"]["oracle_id"]) if flavor and flavor.available else None
    return concept


def on_concept(channels, t=None):
    """A card counts toward flavor coverage only with real theme evidence or the scorer's T >= 3. World, creature
    type and a keyword in rules text alone don't count."""
    return bool(set(channels) & THEME) or (t is not None and t >= 3)


def check_depth(cdb, info, brief, bracket, max_price, concept, printings=None, grade=None):
    """Returns (brief, depth report, limitations). The brief is a copy, changed only when a job is too thin."""
    grade = grade or flavor_eval.grade_direction
    job_ids = {j["id"] for j in brief["jobs"]}
    # Only queries that pass discover's checks (incl. the nested-repetition guard that prevents hangs) get graded.
    safe = [q for q in brief.get("queries") or [] if q.get("job") in job_ids and
            discover.compile_filter(q.get("filter"))[1] is None]
    g = grade(cdb, info, safe, bracket, max_price, concept=concept, printings=printings)
    depth = {j: g["jobs"].get(j, {}).get("depth", 0) for j in {q["job"] for q in safe}}
    # distinct_share is left out: it needs the EDHREC top list (F7), and without one every card counts as distinct.
    report = {"jobs": depth, "pool_depth": g.get("pool_depth", 0), "baggage_share": g.get("baggage_share", 0.0)}
    limitations = list(g.get("limitations") or [])
    thin = [j for j in brief["jobs"] if j["id"] in depth and depth[j["id"]] < j["min"]]
    if not thin:
        return brief, report, limitations
    out = copy.deepcopy(brief)
    for j in out["jobs"]:
        if j["id"] in depth and depth[j["id"]] < j["min"]:
            limitations.append("Only %d legal cards in the whole pool do the %s job (target %d), so the direction "
                               "was lightened to C-light and the target lowered to %d."
                               % (depth[j["id"]], j["name"], j["min"], depth[j["id"]]))
            j["min"] = depth[j["id"]]
            j["max"] = max(j["max"], j["min"])
    out["directions"]["chosen"] = "C-light"
    out["directions"]["why"] = (out["directions"].get("why") or "") + \
        " Code lightened it: %s had too few legal cards." % ", ".join(j["name"] for j in thin)
    return out, report, limitations


def attach_resonance(candidates, concept, printings=None, flavor=None):
    """verified = string matches code found on the card (rules hits renamed rules_keyword: a word in rules text is
    not a mechanical metaphor); world = the card's world when it is the commander's, else None; baggage = excluded
    terms on the card."""
    printings = printings or flavor_eval.Printings()
    world = concept.get("world")
    out = []
    for e in candidates:
        r = flavor_eval.resonance(e["card"], concept, printings=printings)
        verified = [dict(c, channel="rules_keyword") if c["channel"] == "rules" else c for c in r["channels"]
                    if c["channel"] != "home_setting"]
        mine = flavor.origin(e["card"]["oracle_id"]) if flavor and world else None
        out.append(dict(e, verified=verified, baggage=r["baggage"], world=world if mine and mine == world else None))
    return out


EDHREC_TOP = 60


def audit(deck, concept, key_names, base_pool, printings=None, coverage_target=0.6):
    """Deck-level flavor metrics. key_names = the signature picks, or the five best-themed scored cards without them."""
    t = {d["name"]: d["T"] for d in deck if "T" in d}
    keys = list(key_names) or [d["name"] for d in sorted((d for d in deck if "T" in d), key=lambda d: -d["T"])[:5]]
    top = [e["name"] for e in sorted((e for e in base_pool if e.get("primary") != "land" and e.get("incl_best")),
                                     key=lambda e: -e["incl_best"])[:EDHREC_TOP]]
    a = flavor_eval.audit_deck(deck, concept, keys, edhrec_top=top, coverage_target=coverage_target, t_scores=t,
                               printings=printings or flavor_eval.Printings())
    out = {k: a[k] for k in ("coverage", "coverage_target", "consistency", "distinct_share", "pass", "reasons")}
    rows = a.get("cards") or []  # coverage recounted: only real theme evidence or T >= 3 (on_concept)
    out["coverage"] = round(sum(on_concept([c if c != "rules" else "rules_keyword" for c in r["channels"]], r["t"])
                                for r in rows) / (len(rows) or 1), 3)
    out["reasons"] = [r for r in out["reasons"] if "baggage" not in r and not r.startswith("coverage")]
    if out["coverage"] < coverage_target - 0.15:
        out["reasons"].insert(0, "coverage %.0f%% is more than 15 points under the %.0f%% target"
                              % (100 * out["coverage"], 100 * coverage_target))
    out["pass"] = not out["reasons"]
    out["key_cards"] = keys
    return out
