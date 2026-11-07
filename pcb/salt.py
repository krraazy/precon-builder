"""EDHREC's salt scores: a yearly player survey of how unpleasant a card is to play against, 0-4.

A report only, in every mode: EDHREC calls it "not a ban list", and it measures mood, not power or bracket. Brackets
1-3 already keep most of the saltiest cards out (mass land denial, Game Changers); the line catches the rest (Grave
Pact, Sheoldred, Smokestack...). Source: EDHREC's top-100 salt page, one fetch, cached 30 days, so a card outside the
top 100 has no score here.
"""
import functools
import json
import os

from . import net

URL = "https://json.edhrec.com/pages/top/salt.json"
THRESHOLD = 2.0  # the cut-off EDHREC's own "saltiest" articles use


def _cached():
    path = net.cache_file(URL)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@functools.lru_cache(maxsize=1)
def scores():
    """{card name: salt} from EDHREC's top-salt page; a stale cached copy when offline; {} without either."""
    try:
        page = net.get_json(URL, cache_days=30)
    except (RuntimeError, OSError, ValueError):
        page = _cached()
    out = {}
    for cl in (((page or {}).get("container") or {}).get("json_dict") or {}).get("cardlists") or []:
        for v in cl.get("cardviews") or []:
            if v.get("name") and v.get("salt") is not None:
                out[v["name"]] = v["salt"]
    return out


def salty(deck):
    """The deck's cards (not the commander) EDHREC players rate THRESHOLD or more, saltiest first."""
    s = scores()
    out = []
    for e in deck:
        front = (e["card"].get("front_name") or e["name"].split(" // ")[0]) if e.get("card") else e["name"]
        v = s.get(e["name"], s.get(front))
        if v is not None and v >= THRESHOLD:
            out.append({"name": e["name"], "salt": round(v, 2)})
    return sorted(out, key=lambda c: -c["salt"])


def line(deck):
    """One line for the sidebar, the review and the CLI, or None when there is no salt data."""
    if not scores():
        return None
    hits = salty(deck)
    what = "EDHREC players rate %g+ of 4 to play against" % THRESHOLD
    if not hits:
        return "Salt: no card %s (top-100 survey)" % what
    return "Salt: %d card%s %s: %s (a survey of how it feels to face a card, not a ban list)" % (
        len(hits), "" if len(hits) == 1 else "s", what, ", ".join("%s %.1f" % (c["name"], c["salt"]) for c in hits))
