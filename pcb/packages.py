"""Code checks on a finished Design deck: relationships, cohesion (connectivity and package status), closing paths,
essentials and the on_type diagnostic (docs/superpowers/specs/2026-10-14-concepts-packages-design.md, C, D, H, K).

Nothing here proves an interaction or a win. A relationship is "quoted" when every one of its cards has a quote and
code finds every quoted phrase in that card's rules text (reminder text stripped), "thematic" when it's a story or
tone link, and "inferred" otherwise. A closing path is checked for membership and coverage only. The commander (and
partner) counts as a deck card in every membership check. on_type is descriptive: never a trigger or a goal.
"""
import collections

from . import curate, designer, directions

TYPES = ("rules", "synergy", "theme")
WEAK_RELATIONSHIPS = 2  # hypothesis: a package with fewer relationships among its cards is weakly connected
WEAK_ISOLATED_SHARE = 1 / 3  # hypothesis: ...or with more than this share of its theme-slot cards isolated
PATH_NOTE = "Membership and coverage checked by code; whether the path actually wins is untested."
TYPE_FACES = ("Creature", "Kindred", "Tribal")  # faces whose subtypes are creature types


def clean_text(s):
    """Rules text as quotes are matched: reminder text out, whitespace collapsed, lower case."""
    return " ".join(curate.REMINDER_RX.sub("", s or "").split()).lower()


def creature_types(card):
    """The creature types on every face of a card: a creature back face and a Kindred spell count. A Changeling is
    every type ({"*"})."""
    if "Changeling" in (card.get("keywords") or []):
        return {"*"}
    out = set()
    for face in (card.get("type_line") or "").split("//"):
        main, _, sub = face.partition("—")
        if any(t in main for t in TYPE_FACES):
            out |= set(sub.split())
    return out


def on_type(card, commanders):
    """Shares a creature type with the commander. Human alone doesn't count, as in creative._flavor."""
    mine = set().union(*(creature_types(c) for c in commanders or () if c)) - {"Human", "*"}
    theirs = creature_types(card)
    return bool(mine) and ("*" in theirs or bool(theirs & mine))


def _packages(brief):
    return [p for p in directions.chosen(brief["directions"]).get("packages") or [] if isinstance(p, dict)]


def verify_relationships(cdb, deck, relationships, brief, commanders=()):
    """Claude's relationships, checked. Every card must resolve offline and be in the deck (the commanders count),
    with 2-3 distinct cards, or the entry is dropped (its missing names are returned). The package must be one of the
    chosen direction's, by id or by name, else "". The type defaults to synergy. Returns (relationships, dropped)."""
    in_deck = {d["name"]: d for d in deck}
    in_deck.update({c["name"]: {"name": c["name"], "card": c} for c in commanders or () if c})
    ref = {}
    for p in _packages(brief):
        ref.setdefault((p.get("name") or "").lower(), p["id"])
    ref.update({p["id"]: p["id"] for p in _packages(brief)})  # ids win over names
    out, dropped = [], []
    for r in relationships or []:
        raw = [str(n) for n in r.get("cards") or []]
        names = list(dict.fromkeys((designer._lookup(cdb, n) or {}).get("name") or n for n in raw))
        missing = [n for n in names if n not in in_deck]
        if missing or not 2 <= len(names) <= 3:
            dropped += missing
            continue
        rtype = r.get("type") if r.get("type") in TYPES else "synergy"
        quotes = []
        for q in r.get("quotes") or []:
            name = (designer._lookup(cdb, q.get("card")) or {}).get("name") or str(q.get("card") or "")
            text = clean_text(q.get("text"))
            found = bool(text) and name in names and text in clean_text(in_deck[name]["card"].get("oracle_text"))
            quotes.append({"card": name, "text": q.get("text") or "", "found": found})
        quoted = (rtype == "rules" and bool(quotes) and all(q["found"] for q in quotes)
                  and {q["card"] for q in quotes} >= set(names))
        pkg = str(r.get("package") or "")
        out.append({"cards": names, "package": ref.get(pkg, ref.get(pkg.lower(), "")), "type": rtype,
                    "how": r.get("how") or "", "quotes": quotes,
                    "evidence": "thematic" if rtype == "theme" else "quoted" if quoted else "inferred"})
    return out, list(dict.fromkeys(dropped))


def links_graph(pool):
    """Undirected graph of the scorer's links (name -> set of names): a link either card claims counts both ways.
    Links are name-only and inferred: code never checks them."""
    g = collections.defaultdict(set)
    for e in pool:
        for n in e.get("links") or []:
            g[e["name"]].add(n)
            g[n].add(e["name"])
    return g


def evaluate(deck, pool, brief, relationships, commanders=()):
    """Cohesion for the chosen direction: package status and connectivity.

    live: True/False when the package has jobs (every one at its minimum); None when it has none (not code-checked).
    isolated: a theme-slot card (slot "synergy") with no relationship and no scorer link to another deck card (spec
    C); the commanders count as deck cards. weak: fewer than WEAK_RELATIONSHIPS relationships among the package's
    cards, or more than WEAK_ISOLATED_SHARE of its theme-slot cards isolated. on_type (spec H): cards sharing a
    creature type with the commander, per package and across the theme slots; descriptive only."""
    counts = curate.job_counts(deck, brief["jobs"])
    jobs_of = collections.defaultdict(list)
    for j in brief["jobs"]:
        jobs_of[j.get("package") or ""].append(j)
    names = {d["name"] for d in deck} | {c["name"] for c in commanders or () if c}
    graph = links_graph(pool)
    partners = collections.defaultdict(set)
    for r in relationships:
        for n in r["cards"]:
            partners[n] |= set(r["cards"]) - {n}
    for n in names:
        partners[n] |= (graph.get(n, set()) & names) - {n}
    isolated = [d["name"] for d in deck if d["slot"] == "synergy" and not partners[d["name"]]]
    typed = {d["name"] for d in deck if on_type(d["card"], commanders)}
    out = []
    for p in _packages(brief):
        mine = jobs_of[p["id"]]
        ids = {j["id"] for j in mine}
        cards = [d["name"] for d in deck if set(d.get("jobs") or []) & ids]
        rels = [r for r in relationships if r["package"] == p["id"] or set(r["cards"]) <= set(cards)]
        theme = [d["name"] for d in deck if d["slot"] == "synergy" and d["name"] in cards]
        alone = [n for n in theme if n in isolated]
        out.append({"id": p["id"], "name": p.get("name") or p["id"], "loop": p.get("loop") or "",
                    "essential": bool(p.get("essential")), "twist": bool(p.get("twist")),
                    "live": all(counts[j["id"]] >= j["min"] for j in mine) if mine else None,
                    "weak": len(rels) < WEAK_RELATIONSHIPS or (bool(theme) and len(alone) / len(theme)
                                                              > WEAK_ISOLATED_SHARE),
                    "jobs": [{"id": j["id"], "part": j.get("part") or "support", "have": counts[j["id"]],
                              "min": j["min"]} for j in mine],
                    "cards": cards, "relationships": rels, "on_type": sum(1 for n in cards if n in typed)})
    theme_slots = [d["name"] for d in deck if d["slot"] == "synergy"]
    return {"packages": out, "isolated": isolated,
            "on_type": {"cards": sum(1 for n in theme_slots if n in typed), "theme_slots": len(theme_slots)}}


def closing_check(cdb, deck, brief, paths, commanders=()):
    """Curation's primary and backup closing paths, checked for membership and coverage only. Returns {primary,
    backup, short (win-path jobs under their minimum), no_backup, note}; each path carries missing (named cards not
    in the deck; the commanders count)."""
    names = {d["name"] for d in deck} | {c["name"] for c in commanders or () if c}
    counts = curate.job_counts(deck, brief["jobs"])
    by_id = {j["id"]: j for j in brief["jobs"]}

    def path(p):
        p = p or {}
        cards = [(designer._lookup(cdb, n) or {}).get("name") or str(n) for n in p.get("cards") or []]
        return {"how": p.get("how") or "", "cards": cards, "depends_on": [str(x) for x in p.get("depends_on") or []],
                "vulnerable_to": [str(x) for x in p.get("vulnerable_to") or []],
                "missing": [n for n in cards if n not in names]}
    primary, backup = path((paths or {}).get("primary")), path((paths or {}).get("backup"))
    needs = (directions.chosen(brief["directions"]).get("win_path") or {}).get("needs") or []
    short = [by_id[n]["name"] for n in needs if n in by_id and counts[n] < by_id[n]["min"]]
    return {"primary": primary, "backup": backup, "short": short,
            "no_backup": not (backup["how"] or backup["cards"]), "note": PATH_NOTE}


def essentials_status(deck, brief, cbrief, claimed=(), commanders=()):
    """Each essential of the frozen creative brief with expressed: True/False when code can check it, None when it
    can't. A package essential: some deck card holds a job of its package. An interaction essential with no package:
    one of the brief's intended interactions' named cards (not the commander) is in the deck; a membership check, not
    proof the interaction works. A tone, or nothing to check against: None. claimed: curation's or the repair's
    statuses [{id, status, why}], attached as status and why."""
    held = {j for d in deck for j in d.get("jobs") or []}
    names = {d["name"] for d in deck}
    named = {n for i in cbrief.get("interactions") or [] for n in i.get("cards") or []} - \
        {c["name"] for c in commanders or () if c}
    pkg_jobs = collections.defaultdict(set)
    for j in brief["jobs"]:
        pkg_jobs[j.get("package") or ""].add(j["id"])
    said = {c.get("id"): c for c in claimed or []}
    out = []
    for e in cbrief.get("essentials") or []:
        jobs = pkg_jobs[e.get("package")] if e.get("package") else set()
        if jobs:
            expressed = bool(jobs & held)
        elif e.get("kind") == "interaction" and named:
            expressed = bool(named & names)
        else:
            expressed = None
        c = said.get(e["id"]) or {}
        out.append(dict(e, expressed=expressed, status=c.get("status") or "", why=c.get("why") or ""))
    return out
