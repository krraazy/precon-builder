"""The shape of identity call 1's directions, old and new.

Builds saved before 2026-10-14 hold directions {A, B, C, chosen: "C" | "C-light", why} with packages as strings.
Newer ones also carry a ranking, a creative brief per direction and packages as {id, name, loop, essential} (builds
from 2026-10-14 to 10-15 also carry a twist flag, an off-type package, retired for the design brief's twist),
and chosen can be any letter with an optional "-light". Readers go through these helpers instead of assuming C.
"""
LETTERS = ("A", "B", "C")


def chosen_letter(directions):
    """The chosen direction's letter: from chosen ("B-light" -> "B"), else the top of the ranking, else C."""
    d = directions or {}
    c = (d.get("chosen") or "")[:1]
    if c in LETTERS:
        return c
    ranked = [x for x in d.get("ranking") or [] if x in LETTERS]
    return ranked[0] if ranked else "C"


def chosen(directions):
    """The chosen direction's dict, empty if it's missing."""
    return (directions or {}).get(chosen_letter(directions)) or {}


def package_names(direction):
    """Package names, whether packages are strings (old builds) or {id, name, ...} dicts."""
    return [p if isinstance(p, str) else (p.get("name") or p.get("id") or "")
            for p in (direction or {}).get("packages") or []]


def creative_brief(brief):
    """The chosen direction's promise, metaphor, distinction, essentials, intended interactions, packages and win
    path: frozen after grading as what the reopen and the report check against."""
    d = brief.get("directions") or {}
    c = chosen(d)
    return {"direction": d.get("chosen") or chosen_letter(d), "summary": c.get("summary") or "",
            "promise": c.get("promise") or "", "metaphor": c.get("metaphor") or "",
            "distinction": c.get("distinction") or "",
            "essentials": [dict(e) for e in c.get("essentials") or []],
            "interactions": [dict(i, cards=list(i.get("cards") or [])) for i in c.get("interactions") or []],
            "packages": [dict(p) for p in c.get("packages") or [] if isinstance(p, dict)],
            "win_path": {"how": (c.get("win_path") or {}).get("how") or "",
                         "needs": list((c.get("win_path") or {}).get("needs") or [])}}
