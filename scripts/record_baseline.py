#!/usr/bin/env python3
"""Re-record the level-0 baseline decks AND the EDHREC pages they were built from.

tests/test_regression.py builds from the frozen pages (tests/fixtures/edhrec_pages.json), so EDHREC's numbers moving
week to week can't fail it: only a change to the builder can. Run this only when you MEAN to move the baseline (a
builder change you checked, or a card database refresh), and read the diff it prints before committing:

    python3 scripts/record_baseline.py

Pages are slimmed to the fields pcb/edhrec.py reads. Fetches live EDHREC (one page per commander and theme).
"""
import collections
import json
import os
import sys
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pcb import builder, net  # noqa: E402

FIXTURES = os.path.join(ROOT, "tests", "fixtures")
PAGES = os.path.join(FIXTURES, "edhrec_pages.json")
DECKS = os.path.join(FIXTURES, "baseline_decks.json")
VIEW = ("name", "synergy", "lift", "num_decks", "potential_decks")
TOP = ("header", "redirect", "tag_counts", "bracket_counts", "similar", "creature", "instant", "sorcery", "artifact",
       "enchantment", "planeswalker", "battle", "land", "basic", "nonbasic")


def slim(page):
    """Only what pcb.edhrec._parse reads."""
    if not isinstance(page, dict):
        return page
    out = {k: page[k] for k in TOP if k in page}
    jd = (page.get("container") or {}).get("json_dict") or {}
    out["container"] = {"json_dict": {
        "card": {"num_decks": (jd.get("card") or {}).get("num_decks")},
        "cardlists": [{"tag": cl.get("tag"), "header": cl.get("header"),
                       "cardviews": [{k: v[k] for k in VIEW if k in v} for v in cl.get("cardviews", [])]}
                      for cl in jd.get("cardlists", [])]}}
    return out


def frozen(pages):
    """A stand-in for net.get_json that answers from `pages` and refuses everything else."""
    def get_json(url, params=None, **kw):
        if params or url not in pages:
            raise AssertionError("not in tests/fixtures/edhrec_pages.json: %s (run scripts/record_baseline.py)" % url)
        return json.loads(json.dumps(pages[url]))  # a copy: the builder may not change the fixture
    return get_json


def build(cdb, model, commander, theme):
    with mock.patch.dict(builder.WEIGHTS, {"web": 0.0}):
        return builder.build(cdb, model, commander, theme=theme, check_combos=False)


def before_fixes(result):
    """The deck as the old builder made it: the rule checks' fixes undone."""
    deck = collections.Counter()
    for e in result["deck"]:
        deck[e["name"]] += e["qty"]
    for f in result["report"]["rules"]["fixed"]:
        if f["add"]:
            deck[f["add"]] -= 1
        if f["cut"]:
            deck[f["cut"]] += 1
    return +deck


def main():
    with open(DECKS, encoding="utf-8") as f:
        old = json.load(f)
    cdb, model = builder.CardDB(), builder.load_model()
    pages, real = {}, net.get_json

    def record(url, params=None, **kw):
        if params:
            raise SystemExit("A baseline build asked for %s with parameters; the fixture can't hold that." % url)
        pages[url] = slim(real(url, cache_days=0))
        return json.loads(json.dumps(pages[url]))
    new = {}
    for commander, want in old.items():
        with mock.patch.object(net, "get_json", record):
            build(cdb, model, commander, want["theme"])
        r = None
        with mock.patch.object(net, "get_json", frozen(pages)):  # the slimmed pages must be enough on their own
            r = build(cdb, model, commander, want["theme"])
        deck = before_fixes(r)
        was = collections.Counter()
        for line in want["deck"]:
            qty, name = line.split(" ", 1)
            was[name] += int(qty)
        print("%s: %d rule fixes, %d warnings" % (commander, len(r["report"]["rules"]["fixed"]),
                                                  len(r["report"]["rules"]["warnings"])))
        for name in sorted(deck - was):
            print("   + " + name)
        for name in sorted(was - deck):
            print("   - " + name)
        new[commander] = {"theme": want["theme"], "deck": ["%d %s" % (deck[n], n) for n in sorted(deck)]}
    with open(PAGES, "w", encoding="utf-8") as f:
        json.dump({"recorded": __import__("time").strftime("%Y-%m-%d"), "pages": pages}, f, ensure_ascii=False,
                  separators=(",", ":"), sort_keys=True)
    with open(DECKS, "w", encoding="utf-8") as f:
        json.dump(new, f, ensure_ascii=False, indent=1)
    print("%d pages -> %s (%d KB)" % (len(pages), PAGES, os.path.getsize(PAGES) // 1024))


if __name__ == "__main__":
    main()
