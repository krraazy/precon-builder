"""Client for EDHREC's (unofficial) JSON pages.

Page variants for a commander:
  /pages/commanders/<slug>.json            all decks
  /pages/commanders/<slug>/<bracket>.json  exhibition|core|upgraded|optimized|cedh  (brackets 1..5)
  /pages/commanders/<slug>/<theme>.json    e.g. dragons, tokens, +1/+1-counters
  /pages/commanders/<slug>/budget.json
  /pages/average-decks/<slug>[/<bracket>].json
Bracket+theme combos are not served (403).
"""
import re
import unicodedata

from . import net

BASE = "https://json.edhrec.com/pages/"
BRACKET_SLUGS = {1: "exhibition", 2: "core", 3: "upgraded", 4: "optimized", 5: "cedh"}


def slugify(name):
    name = name.split(" // ")[0]
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    name = name.lower().replace("'", "").replace(",", "")
    return re.sub(r"[^a-z0-9]+", "-", name).strip("-")


def commander_slug(*names):
    return "-".join(slugify(n) for n in names if n)


def _parse(page):
    if not page:
        return None
    jd = page.get("container", {}).get("json_dict", {})
    cards = {}
    for cl in jd.get("cardlists", []):
        for v in cl.get("cardviews", []):
            pot = v.get("potential_decks") or 0
            entry = cards.setdefault(v["name"], {
                "name": v["name"],
                "synergy": v.get("synergy") or 0.0,
                "lift": v.get("lift") or 0.0,
                "inclusion": (v.get("num_decks") or 0) / pot if pot else 0.0,
                "num_decks": v.get("num_decks") or 0,
                "potential": pot,
                "lists": [],
            })
            entry["lists"].append(cl.get("tag") or cl.get("header"))
    return {
        "header": page.get("header"),
        "num_decks": (jd.get("card") or {}).get("num_decks"),
        "themes": [{"slug": t["slug"], "name": t["value"], "decks": t["count"]} for t in page.get("tag_counts", [])],
        "bracket_counts": page.get("bracket_counts", {}),
        "type_avgs": {k: page.get(k) for k in ("creature", "instant", "sorcery", "artifact", "enchantment",
                                               "planeswalker", "battle", "land", "basic", "nonbasic")},
        "similar": page.get("similar", []),
        "cards": cards,
    }


def _get(path):
    """Fetch a page, following EDHREC's {"redirect": "/commanders/<slug>"} stubs (e.g. partner order)."""
    for _ in range(3):
        page = net.get_json(BASE + path + ".json", cache_days=14)
        if not page or "redirect" not in page:
            return page, path
        path = page["redirect"].strip("/")
    return None, path


def commander_page(slug, variant=None):
    page, path = _get("commanders/%s%s" % (slug, "/" + variant if variant else ""))
    parsed = _parse(page)
    if parsed:
        parsed["slug"] = path.split("/")[1]
    return parsed


def average_deck(slug, bracket=None):
    page, _ = _get("average-decks/%s%s" % (slug, "/" + BRACKET_SLUGS[bracket] if bracket else ""))
    if not page:
        return None
    deck = page.get("deck") or {}
    return {name: qty for group in (deck.get("cards") or {}).values() for name, qty in group}
