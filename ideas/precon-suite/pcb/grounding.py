"""Code-verified grounding for Design mode's flavor (requirements F1-F3 in docs/research/FLAVOR_FIRST_AGENT_SPEC.md).

  build_concept     the identity brief's concept words + the commander's world -> a pcb.flavor_eval concept
  grade_directions  F1, for all three directions in one pass: how many legal, in-budget cards each theme job's
                    queries reach across the whole card pool, then the first feasible direction in Claude's ranking.
                    Thin optional jobs lighten the chosen direction (their minimum drops to what exists); thin
                    essential or win-path jobs keep their minimum and are reported as conflicts.
  attach_resonance  F2/F3: per candidate, the channels code can verify (home setting, name, type, flavor text,
                    quoted speaker) and baggage (an excluded term on the card).
  audit             F4/F6/F7, report only: flavor density (coverage; descriptive only, never a failure reason:
                    spec K), the odds a key card is in the first 10 cards, and the share of the deck outside EDHREC's
                    top 60. Never fed back into scoring.

pcb.flavor_eval (another session's module) does the checking; this file only wires it in.
"""
import copy

from . import directions, discover, flavor_eval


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
    cmdrs = [c for c in (info.get("card"), info.get("partner")) if c]
    concept["factions"] = sorted(set().union(*(flavor.factions(c["oracle_id"]) for c in cmdrs))) if flavor else []
    return concept


def on_concept(channels, t=None):
    """A card counts toward flavor coverage only with real theme evidence or the scorer's T >= 3. World, creature
    type and a keyword in rules text alone don't count."""
    return bool(set(channels) & THEME) or (t is not None and t >= 3)


def _essential_packages(d):
    return {p["id"] for p in d.get("packages") or [] if isinstance(p, dict) and p.get("essential")}


def _grade(letter, d, jobs, depth):
    """One direction against the pool depth: fill, thin jobs, hard jobs (thin and essential or on the win path),
    whether its win path is checkable and covered, and the jobs no query measured (never thin)."""
    mine = [j for j in jobs if letter in (j.get("directions") or directions.LETTERS)]
    ids = {j["id"] for j in mine}
    graded = [j for j in mine if j["id"] in depth]
    thin = [j for j in graded if depth[j["id"]] < j["min"]]
    needs = (d.get("win_path") or {}).get("needs") or []
    win_jobs = {n for n in needs if n != "commander"}
    ess = _essential_packages(d)
    hard = [j["id"] for j in thin if (j.get("package") or "") in ess or j["id"] in win_jobs]
    checkable = bool(needs) and win_jobs <= ids  # names the commander or this direction's own jobs
    win_ok = checkable and not win_jobs & {j["id"] for j in thin}
    fill = (round(sum(min(1.0, depth[j["id"]] / j["min"]) if j["min"] else 1.0 for j in graded) / len(graded), 2)
            if graded else None)
    return {"summary": d.get("summary") or "", "fill": fill, "feasible": not hard and win_ok,
            "thin": [j["name"] for j in thin], "hard": hard, "win_ok": win_ok, "checkable": checkable,
            "ungraded": [j["name"] for j in mine if j["id"] not in depth]}


def grade_directions(cdb, info, brief, bracket, max_price, concept, printings=None, grade=None):
    """Grade the three directions against the card pool in ONE pass, then pick. Returns (brief, depth report, grades,
    limitations). The brief is a copy narrowed to the chosen direction's jobs (essential recomputed for it) and
    queries; queries with no job (pure flavor searches) stay.

    Feasible = no thin essential or win-path job, and a checkable win path (it names the commander or this
    direction's own jobs). Code takes the first feasible direction in Claude's ranking, else the top-ranked one. A
    job with no safe query has no depth and is never thin."""
    grade = grade or flavor_eval.grade_direction
    job_ids = {j["id"] for j in brief["jobs"]}
    # Only queries that pass discover's checks (incl. the nested-repetition guard that prevents hangs) get graded.
    safe = [q for q in brief.get("queries") or [] if q.get("job") in job_ids and
            discover.compile_filter(q.get("filter"))[1] is None]
    g = grade(cdb, info, safe, bracket, max_price, concept=concept, printings=printings)
    depth = {j: g["jobs"].get(j, {}).get("depth", 0) for j in {q["job"] for q in safe}}
    limitations = list(g.get("limitations") or [])
    dirs = brief["directions"]
    ranking = [k for k in dirs.get("ranking") or [] if k in directions.LETTERS] or ["C", "B", "A"]
    grades = {k: _grade(k, dirs.get(k) or {}, brief["jobs"], depth) for k in directions.LETTERS}
    letter = next((k for k in ranking if grades[k]["feasible"]), ranking[0])
    out = copy.deepcopy(brief)
    ess = _essential_packages(out["directions"].get(letter) or {})
    out["jobs"] = [dict(j, essential=(j.get("package") or "") in ess) for j in out["jobs"]
                   if letter in (j.get("directions") or directions.LETTERS)]
    keep = {j["id"] for j in out["jobs"]}
    out["queries"] = [q for q in out.get("queries") or [] if q.get("job") in keep or not q.get("job")]
    hard, lowered, conflicts = set(grades[letter]["hard"]), [], []
    for j in out["jobs"]:
        if j["id"] not in depth or depth[j["id"]] >= j["min"]:
            continue
        if j["id"] in hard:
            conflicts.append({"what": j["name"], "why": "only %d legal cards in the whole pool do it (target %d), and "
                              "it's an essential or win-path job, so its target stays" % (depth[j["id"]], j["min"])})
            limitations.append("Conflict: only %d legal cards in the whole pool do the %s job (target %d), an "
                               "essential or win-path job, so its target stays." % (depth[j["id"]], j["name"], j["min"]))
            continue
        limitations.append("Only %d legal cards in the whole pool do the %s job (target %d), so the direction "
                           "was lightened to %s-light and the target lowered to %d."
                           % (depth[j["id"]], j["name"], j["min"], letter, depth[j["id"]]))
        j["min"] = depth[j["id"]]
        j["max"] = max(j["max"], j["min"])
        lowered.append(j["name"])
    if not grades[letter]["checkable"]:  # a thin win-path job is already a conflict above
        conflicts.append({"what": "win path", "why": "it names nothing code can check (the commander or this "
                                                     "direction's own jobs)"})
        limitations.append("Conflict: direction %s's win path names nothing code can check." % letter)
    d = out["directions"]
    d["chosen"] = letter + ("-light" if lowered else "")
    why = d.get("why") or ""
    names = {j["id"]: j["name"] for j in brief["jobs"]}

    def skipped(k):  # a direction fails only on a hard (thin essential or win-path) job or an uncheckable win path
        r = (["too few legal cards for %s" % ", ".join(names.get(i, i) for i in grades[k]["hard"])]
             if grades[k]["hard"] else [])
        r += [] if grades[k]["checkable"] else ["its win path names nothing code can check"]
        return "%s ranked higher, but %s" % (k, " and ".join(r))
    passed = ranking[:ranking.index(letter)]
    if passed:
        why += " Code chose %s: %s." % (letter, "; ".join(skipped(k) for k in passed))
    if lowered:
        why += " Code lightened it: %s had too few legal cards." % ", ".join(lowered)
    d["why"] = why.strip()
    report = {"jobs": {j: n for j, n in depth.items() if j in keep}, "pool_depth": g.get("pool_depth", 0),
              "baggage_share": g.get("baggage_share", 0.0)}
    return out, report, dict(grades, ranking=ranking, chosen=d["chosen"], conflicts=conflicts), limitations


def attach_resonance(candidates, concept, printings=None, flavor=None):
    """verified = string matches code found on the card (rules hits renamed rules_keyword: a word in rules text is
    not a mechanical metaphor); world = the card's world when it is the commander's, else None; faction = the faction
    watermarks it shares with the commander (Orzhov, Abzan...), else None; baggage = excluded terms on the card.
    World and faction are evidence for the scorer, never a theme link on their own (on_concept)."""
    printings = printings or flavor_eval.Printings()
    world, factions = concept.get("world"), concept.get("factions") or []
    out = []
    for e in candidates:
        r = flavor_eval.resonance(e["card"], concept, printings=printings)
        verified = [dict(c, channel="rules_keyword") if c["channel"] == "rules" else c for c in r["channels"]
                    if c["channel"] != "home_setting"]
        mine = flavor.origin(e["card"]["oracle_id"]) if flavor and world else None
        shared = sorted(set(factions) & flavor.factions(e["card"]["oracle_id"])) if flavor and factions else []
        out.append(dict(e, verified=verified, baggage=r["baggage"], world=world if mine and mine == world else None,
                        faction=shared or None))
    return out


EDHREC_TOP = 60


def audit(deck, concept, key_names, base_pool, printings=None, coverage_target=0.6):
    """Deck-level flavor metrics. key_names = the signature picks, or the five best-themed scored cards without them.
    Coverage is flavor density: reported, never a reason the audit fails (spec K: cohesion over density)."""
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
    out["pass"] = not out["reasons"]
    out["key_cards"] = keys
    return out
