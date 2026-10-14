"""Code-verified grounding for Design mode's flavor (requirements F1-F3 in docs/research/FLAVOR_FIRST_AGENT_SPEC.md).

  build_concept     the identity brief's concept words + the commander's home set -> a pcb.flavor_eval concept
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


def build_concept(info, brief, flavor=None):
    c = brief.get("concept") or {}
    set_code = (info["card"].get("set_code") or "").upper()
    family = (flavor.family_of_set.get(set_code) if flavor else None)
    return flavor_eval.make_concept(info["card"]["name"], sets=[set_code] if set_code else [],
                                    families=[family] if family else [], terms=c.get("terms") or [],
                                    types=c.get("types") or [], excluded=c.get("excluded") or [],
                                    characters=c.get("characters") or [])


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


def attach_resonance(candidates, concept, printings=None):
    printings = printings or flavor_eval.Printings()
    out = []
    for e in candidates:
        r = flavor_eval.resonance(e["card"], concept, printings=printings)
        out.append(dict(e, verified=r["channels"], baggage=r["baggage"]))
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
    out["reasons"] = [r for r in out["reasons"] if "baggage" not in r]  # the report lists baggage per card
    out["key_cards"] = keys
    return out
