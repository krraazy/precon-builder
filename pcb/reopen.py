"""Step 6 of Design mode: one protected reopen (docs/superpowers/specs/2026-10-14-concepts-packages-design.md, E).

checks()  code triggers on the finished deck: win path, package, isolated, essentials, and curation's own
          five-dimension self-check. No proxy metric (density, EDHREC share, world, keyword hits, on_type) is a
          trigger.
repair()  at most one Claude call: swaps from already-scored candidates and edits to optional packages. The
          direction and the creative brief are fixed.
apply()   validates the repair in code. curate.apply_changes covers legality, the role floor, the purpose gate,
          staples, pets, never-cards and lands, capped at MAX_CHANGES. Adds come only from scored candidates.
          Signature cards and essentials are protected, and essential and win-path targets never drop. designmode
          re-runs the checks once afterwards; whatever still fails is reported. There is never a second reopen.
"""
import copy
import os

from . import claude, curate, designer, directions, identity, net, packages

CACHE_DIR = os.path.join(net.CACHE, "design")
MAX_CHANGES = 8
ISOLATED_SHARE = 0.25  # hypothesis: a bigger share of isolated theme cards fails the check
PROTECT = "protected: "  # rejections that kept the concept intact
ESSENTIAL_CHECKS = ["essentials", "package"]  # the checks a refusal that protected an essential may have blocked
ACTIONS = ["drop", "merge", "move_job", "set_target"]

SYSTEM = """You are the lead designer fixing a finished Commander deck after code checked it. The direction and its \
creative brief are fixed. Fix what the failing checks name with the smallest set of changes, and keep the deck \
recognizably itself.

You may:
- swap up to 8 cards, adding only cards from the candidate lists below (already scored for this deck). A card in a \
skeleton role slot (ramp, draw, removal, wipe, protection, tutor) may only be replaced by a card that does the same \
role. Lands, [staple] cards and [keep] cards stay.
- edit optional packages: drop one that isn't essential and holds no essential, merge it into another optional \
package, move an optional job from a package that holds no essential into an optional package, or set an optional \
job's target.

You may not:
- change the direction or its concept, drop or merge an essential package, or change the target of an essential or \
win-path job;
- cut a card marked [sig] unless you name the relationship that replaces it, with all its cards in the deck afterwards;
- fix a check by cutting the twist package's cards (marked twist under Packages): the twist is what keeps the list \
from being the predictable one;
- trade a distinctive interaction for a generic staple just to pass a check.

If a check can't be fixed without breaking the concept or the deck's function, say so: status "conflict" with why. \
Don't weaken either standard quietly.

Writing: changes with a one-sentence why each, plus M, T, E, R and the purpose of each card you add; package_edits \
(action, package, into, job, min, why; leave unused fields "" or 0); relationships and closing_paths for the deck \
after your changes (same rules as curation: the commander counts as a deck card; quote rules text word for word, code \
checks it; curation's relationships stay unless their cards leave the deck, so return only new or changed ones; \
return no closing paths to keep curation's); essentials: kept, changed or lost with why; notes for the cards you add, \
with their purpose; checks: one status per failing check (fixed, not fixed, conflict) and why. Plain, specific \
language."""
SYSTEM += "\n\nThe scoring rubric (code uses the scorer's own scores for these candidates):\n" + curate.SCORE_RUBRIC

_S = {"type": "string"}
_CURATED = curate.CURATE_SCHEMA["properties"]
SCHEMA = {
    "type": "object",
    "properties": {
        "changes": _CURATED["changes"],
        "package_edits": {"type": "array", "items": {"type": "object", "properties": {
            "action": {"type": "string", "enum": ACTIONS}, "package": _S, "into": _S, "job": _S,
            "min": {"type": "integer"}, "why": _S},
            "required": ["action", "package", "into", "job", "min", "why"], "additionalProperties": False}},
        "relationships": _CURATED["relationships"],
        "closing_paths": _CURATED["closing_paths"],
        "essentials": _CURATED["essentials"],
        "notes": _CURATED["notes"],
        "checks": {"type": "array", "items": {"type": "object", "properties": {
            "check": _S, "status": {"type": "string", "enum": ["fixed", "not fixed", "conflict"]}, "why": _S},
            "required": ["check", "status", "why"], "additionalProperties": False}},
    },
    "required": ["changes", "package_edits", "relationships", "closing_paths", "essentials", "notes", "checks"],
    "additionalProperties": False,
}


def checks(deck, view, closing, essentials, creative_check=()):
    """The failing checks, as [{"check", "key", "detail"}]. key names the exact failure, so the runs before and after
    the repair can be compared. A package without jobs (live None) isn't checked for liveness."""
    out = []
    if closing["primary"]["missing"]:
        out.append({"check": "win path", "key": "win path:missing",
                    "detail": "the primary path names cards that aren't in the deck: %s"
                                                   % ", ".join(closing["primary"]["missing"])})
    if closing["short"]:
        out.append({"check": "win path", "key": "win path:short",
                    "detail": "win-path jobs under their target: %s" % ", ".join(closing["short"])})
    if closing["no_backup"]:
        out.append({"check": "win path", "key": "win path:no_backup", "detail": "there's no backup path"})
    for p in view["packages"]:
        bad = [x for x, b in (("not live (a job is under its target)", p["live"] is False),
                              ("weakly connected (few relationships among its cards)", p["weak"])) if b]
        if bad:
            out.append({"check": "package", "key": "package:" + (p.get("id") or p["name"]),
                        "detail": "%s is %s" % (p["name"], " and ".join(bad))})
    theme = [d["name"] for d in deck if d["slot"] == "synergy" and not d.get("pet")]  # the reopen can't cut a pet
    alone = [n for n in view["isolated"] if n in theme]
    if theme and len(alone) / len(theme) > ISOLATED_SHARE:
        out.append({"check": "isolated", "key": "isolated", "detail": "%d of %d theme cards are isolated: %s"
                                                   % (len(alone), len(theme), ", ".join(alone))})
    for e in essentials:
        if e.get("expressed") is False:
            out.append({"check": "essentials", "key": "essentials:" + e["id"],
                        "detail": "essential %s (%s) has no card in the deck" % (e["id"], e["what"])})
    for c in creative_check or []:
        if c.get("ok") is False:
            dim = c.get("dimension") or c.get("question") or "?"
            out.append({"check": "self-check", "key": "self-check:" + dim,
                        "detail": "%s: %s" % (dim, c.get("answer") or "")})
    return out


def signature_cards(rels, signature=(), cbrief=None):
    """Cards the reopen protects (plan decision 8): every card of a relationship whose quotes code found (evidence
    "quoted") or that includes one of curation's signature picks, plus the cards the creative brief's intended
    interactions name."""
    sig = set(signature)
    out = {n for r in rels if r["evidence"] == "quoted" or set(r["cards"]) & sig for n in r["cards"]}
    return out | {n for i in (cbrief or {}).get("interactions") or [] for n in i.get("cards") or []}


def _held(cbrief):
    """Packages an essential lives in: protected like essential packages, even if call 1 didn't flag them."""
    return {e.get("package") for e in cbrief.get("essentials") or [] if e.get("package")}


def prompt(info, brief, cbrief, deck, pool, rels, signature, failing, bracket, max_price):
    by_pool = {e["name"]: e for e in pool}
    protected = signature_cards(rels, signature, cbrief)
    held = _held(cbrief)
    graph = packages.links_graph(pool)
    names = {d["name"] for d in deck}
    lines = ["# Commander"] + [designer._card_line(c) for c in (info["card"], info.get("partner")) if c]
    lines.append("Bracket %d. Price cap: %s per card." % (bracket, "$%.0f" % max_price if max_price else "none"))
    lines.append("\n# Failing checks")
    lines += ["- %s: %s" % (f["check"], f["detail"]) for f in failing]
    lines.append("\n# Creative brief (fixed)")
    lines.append("Direction %s: %s" % (cbrief["direction"], cbrief["summary"]))
    lines.append("Promise: %s Metaphor: %s Not the predictable list: %s" % (cbrief["promise"], cbrief["metaphor"],
                                                                           cbrief["distinction"]))
    lines += ["Essential %s (%s%s): %s" % (e["id"], e["kind"], ", package " + e["package"] if e["package"] else "",
                                           e["what"]) for e in cbrief["essentials"]]
    lines += ["Intended interaction: %s%s" % (i["how"], " (%s)" % ", ".join(i["cards"]) if i["cards"] else "")
              for i in cbrief.get("interactions") or []]
    lines.append("Signature picks: %s" % (", ".join(signature) or "-"))
    tone = [c["claim"] for c in (brief.get("brief") or {}).get("tone") or []]
    if tone:
        lines.append("Tone: " + "; ".join(tone))
    win = cbrief["win_path"].get("needs") or []
    lines.append("Win path: %s Needs: %s." % (cbrief["win_path"].get("how") or "-", ", ".join(win) or "-"))
    counts = curate.job_counts(deck, brief["jobs"])
    lines.append("\n# Jobs (job | package | part | have | target | protected or optional)")
    lines += ["%s | %s | %s | %d | %d | %s" % (
        j["id"], j.get("package") or "-", j.get("part") or "support", counts[j["id"]], j["min"],
        "protected" if j.get("essential") or j["id"] in win or (j.get("package") or "") in held else "optional")
        for j in brief["jobs"]]
    lines.append("\n# Packages (id | name | essential or optional, twist | loop)")
    lines += ["%s | %s | %s%s | %s" % (p["id"], p.get("name") or p["id"],
                                       "essential" if p.get("essential") or p["id"] in held else "optional",
                                       ", twist" if p.get("twist") else "", p.get("loop") or "-")
              for p in directions.chosen(brief["directions"]).get("packages") or [] if isinstance(p, dict)]
    floor = curate.body_floor(info)
    if floor:
        lines.append("\n" + curate.body_line(floor, deck))
    lines.append("\n# Deck (slot | jobs | card). [staple] stays, [keep] = pet card, [sig] = signature card")
    for d in sorted((d for d in deck if d["slot"] != "land"), key=lambda d: (d["slot"], d["name"])):
        tags = "".join((" [staple]" if by_pool.get(d["name"], {}).get("staple_rate", 0) >= curate.STAPLE else "",
                        " [keep]" if d.get("pet") else "", " [sig]" if d["name"] in protected else "",
                        curate.body_tag(floor, d["card"])))
        lines.append("%s | %s | %s%s" % (d["slot"], ",".join(d.get("jobs") or []) or "-",
                                         designer._card_line(d["card"]), tags))
    lines.append("\n# Signature relationships")
    lines += ["- %s (%s, %s): %s" % (" + ".join(r["cards"]), r["package"] or "-", r["evidence"], r["how"])
              for r in rels if set(r["cards"]) & protected] or ["- none"]
    lines.append("\n# Candidates you may add, by job (card | M/T/E/R total | scorer's links to deck cards: name-only, "
                 "inferred, unverified | scorer's reason)")
    unplayed = sorted((e for e in pool if e["name"] not in names and "total" in e and curate.defensible(e) is not False),
                      key=lambda e: -e["total"])
    for j in brief["jobs"]:
        cands = [e for e in unplayed if j["id"] in e["jobs"]][:curate.PER_JOB]
        if cands:
            lines.append("## " + j["id"])
            lines += ["%s | %s | %s | %s" % (designer._card_line(e["card"]), curate._scores(e),
                                             ", ".join(sorted(graph.get(e["name"], set()) & names)) or "-", e["reason"])
                      for e in cands]
    lines.append("\nFix the failing checks. Return changes, package_edits, relationships, closing_paths, essentials, "
                 "notes for the cards you add, and a status for each failing check.")
    return "\n".join(lines)


def repair(info, brief, cbrief, deck, pool, rels, signature, failing, bracket, max_price, client=None, cache_dir=None):
    body = prompt(info, brief, cbrief, deck, pool, rels, signature, failing, bracket, max_price)
    call = claude.call(SYSTEM, SCHEMA, body, cache_dir or CACHE_DIR, client,
                       refusal_hint="The deck stays as curation left it.", cutoff_hint="Try again.")
    return {"result": call["result"], "call": claude.call_meta(call)}


def edit_packages(brief, cbrief, edits):
    """Apply the repair's package edits to brief in place (chosen direction only). Allowed: drop or merge a package
    that is not essential, holds no essential and holds no win-path job; move a job out of a package that holds no
    essential; retarget a job that is neither essential, nor on the win path, nor in a package holding an essential.
    drop removes the package's jobs; merge moves them. Returns (applied, rejected)."""
    pkgs = directions.chosen(brief["directions"]).setdefault("packages", [])
    by_id = {p["id"]: p for p in pkgs if isinstance(p, dict)}
    win = set(cbrief["win_path"].get("needs") or [])
    held = _held(cbrief)
    applied, rejected = [], []
    for e in edits:
        act, pid, into, jid = e.get("action"), e.get("package") or "", e.get("into") or "", e.get("job") or ""
        jobs = {j["id"]: j for j in brief["jobs"]}
        members = [j for j in brief["jobs"] if (j.get("package") or "") == pid]
        reason, blocks = None, []
        if act in ("drop", "merge"):
            if pid not in by_id:
                reason = "there's no package %s" % pid
            elif by_id[pid].get("essential") or pid in held:
                reason, blocks = PROTECT + "%s is an essential package or holds an essential" % pid, ESSENTIAL_CHECKS
            elif any(j["id"] in win for j in members):
                reason, blocks = PROTECT + "%s holds a win-path job" % pid, ["win path"]
            elif act == "merge" and (into not in by_id or into == pid):
                reason = "can't merge %s into %s" % (pid, into or "nothing")
            elif act == "merge" and (by_id[into].get("essential") or into in held):
                reason, blocks = (PROTECT + "%s is an essential package or holds an essential: merging into it would "
                                  "count other cards as its expression" % into), ESSENTIAL_CHECKS
        elif act in ("move_job", "set_target"):
            if jid not in jobs:
                reason = "there's no job %s" % jid
            elif jobs[jid].get("essential") or jid in win or (jobs[jid].get("package") or "") in held:
                reason = PROTECT + "%s is an essential or win-path job" % jid
                blocks = (["win path"] if jid in win else []) + \
                    (ESSENTIAL_CHECKS if jobs[jid].get("essential") or (jobs[jid].get("package") or "") in held
                     else [])
            elif act == "move_job" and into not in by_id:
                reason = "there's no package %s" % into
            elif act == "move_job" and (by_id[into].get("essential") or into in held):
                reason, blocks = (PROTECT + "%s is an essential package or holds an essential: moving a job into it "
                                  "would count other cards as its expression" % into), ESSENTIAL_CHECKS
        else:
            reason = "unknown edit %s" % act
        if reason:
            rejected.append(dict(e, reason=reason, **({"blocks": blocks} if reason.startswith(PROTECT) else {})))
            continue
        if act == "drop":
            brief["jobs"] = [j for j in brief["jobs"] if (j.get("package") or "") != pid]
        elif act == "merge":
            for j in members:
                j.update(package=into, essential=bool(by_id[into].get("essential")))
        elif act == "move_job":
            jobs[jid].update(package=into, essential=bool(by_id[into].get("essential")))
        else:
            lo = max(0, min(identity.MAX_COUNT, int(e.get("min") or 0)))
            jobs[jid].update(min=lo, max=max(jobs[jid]["max"], lo))
        if act in ("drop", "merge"):
            pkgs[:] = [p for p in pkgs if not (isinstance(p, dict) and p["id"] == pid)]
            del by_id[pid]
        applied.append(dict(e))
    return applied, rejected


def _protect(cdb, info, new, old, brief, cbrief, rels, signature, new_rels, applied):
    """Undo applied swaps that cut a signature card (signature_cards) with no replacement relationship naming the add,
    or that leave an essential (expressed before) with no card in the deck. The commanders count as deck cards.
    Returns (deck, undone rows)."""
    cmdrs = [c for c in (info["card"], info.get("partner")) if c]
    protected = signature_cards(rels, signature, cbrief)
    after = {d["name"] for d in new} | {c["name"] for c in cmdrs}
    covered = set()
    for r in new_rels:
        cards = [(designer._lookup(cdb, n) or {}).get("name") or str(n) for n in r.get("cards") or []]
        if len(cards) >= 2 and all(n in after for n in cards):
            covered |= set(cards)
    index = {d["name"]: i for i, d in enumerate(new)}
    undone = []

    def undo(a, why, blocks=()):
        i = index.pop(a["add"], None)
        if i is not None:
            new[i] = new[i]["_was"]
            undone.append(dict(a, reason=PROTECT + why, blocks=list(blocks)))

    for a in applied:
        if a["cut"] in protected and a["add"] not in covered:
            undo(a, "%s is a signature card and no replacement relationship names %s" % (a["cut"], a["add"]))
    named = {n for i in cbrief.get("interactions") or [] for n in i.get("cards") or []}
    before = {e["id"]: e["expressed"] for e in packages.essentials_status(old, brief, cbrief, (), cmdrs)}
    for e in packages.essentials_status(new, brief, cbrief, (), cmdrs):
        if before.get(e["id"]) and e["expressed"] is False:
            jobs = {j["id"] for j in brief["jobs"] if e["package"] and (j.get("package") or "") == e["package"]}
            for a in applied:
                i = index.get(a["add"])
                if i is not None and ((set(new[i]["_was"].get("jobs") or []) & jobs)
                                      or (not jobs and a["cut"] in named)):
                    undo(a, "it would leave essential %s with no card in the deck" % e["id"], ESSENTIAL_CHECKS)
    return new, undone


def apply(cdb, info, deck, pool, brief, cbrief, rels, signature, result, bracket, max_price, never=()):
    """Validate and apply one repair. Returns (deck, brief, applied, rejected, package edits applied). Rejection
    reasons that start with PROTECT kept an essential, a signature card or a win-path target intact."""
    brief = copy.deepcopy(brief)
    edits, rejected = edit_packages(brief, cbrief, result.get("package_edits") or [])
    by_pool = {e["name"]: e for e in pool}
    changes = []
    for ch in result.get("changes") or []:
        card = designer._lookup(cdb, ch.get("add"))
        if card is not None and "total" not in by_pool.get(card["name"], {}):
            rejected.append(dict(ch, reason="%s isn't one of the scored candidates" % card["name"]))
        else:  # every add is scored, so the scorer's jobs stand: a claimed job can't make a code check pass
            changes.append(dict(ch, job=""))
    new, applied, refused = curate.apply_changes(cdb, info, deck, pool, {"changes": changes}, brief["jobs"], bracket,
                                                 max_price, never, max_changes=MAX_CHANGES)
    new, undone = _protect(cdb, info, new, deck, brief, cbrief, rels, signature, result.get("relationships") or [],
                           applied)
    gone = {u["add"] for u in undone}
    return new, brief, [a for a in applied if a["add"] not in gone], rejected + refused + undone, edits


def conflicts(statuses, still, rejected):
    """Conflicts, for the top of the report (spec E): checks that still fail and that the repair declared a conflict,
    plus checks that still fail because a change was refused to protect an essential or a win-path target (a refusal's
    blocks name the checks it could have fixed). Neither standard is weakened quietly; an unrelated refusal blames
    nothing."""
    failing = {f["check"] for f in still}
    out = [{"check": s.get("check") or "", "why": s.get("why") or ""} for s in statuses or []
           if s.get("status") == "conflict" and any(str(s.get("check") or "").startswith(c) for c in failing)]
    seen = {c for c in failing for x in out if x["check"].startswith(c)}
    refused = [r for r in rejected if str(r.get("reason") or "").startswith(PROTECT)]
    for f in still:
        hit = next((r for r in refused if f["check"] in (r.get("blocks") or ())), None)
        if hit and f["check"] not in seen:
            seen.add(f["check"])
            out.append({"check": f["check"], "why": "%s; the fix was refused: %s" % (f["detail"],
                                                                                  hit["reason"][len(PROTECT):])})
    return out


def signature_status(before, after, signature, cbrief, applied):
    """What the repair did to each signature element: curation's signature picks and the brief's intended
    interactions. kept, cut, or changed (an interaction lost some of its cards), with the swap's why. An interaction
    whose named cards were never in the deck is "not code-checked"."""
    was, now = {d["name"] for d in before}, {d["name"] for d in after}
    why = {a["cut"]: "swapped for %s: %s" % (a["add"], a.get("why") or "") for a in applied}
    out = [{"kind": "pick", "what": n, "cards": [n], "status": "kept" if n in now else "cut",
            "why": "" if n in now else why.get(n, "not in the deck after the repair")} for n in signature]
    for i in cbrief.get("interactions") or []:
        held = [n for n in i.get("cards") or [] if n in was]
        gone = [n for n in held if n not in now]
        out.append({"kind": "interaction", "what": i.get("how") or "", "cards": list(i.get("cards") or []),
                    "status": "not code-checked" if not held else "changed" if gone else "kept",
                    "why": "; ".join("%s %s" % (n, why.get(n, "left the deck")) for n in gone)})
    return out
