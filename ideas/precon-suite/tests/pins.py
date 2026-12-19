"""EDHREC pages frozen for the tests. The live ones are fetched again every two weeks and the decks move with them, which
broke the baseline decks (2026-12-17) with no change to the code. tests/__init__.py turns this on for every test.

A test that needs a new page says so. Freeze it with: .venv/bin/python -m tests.pins <url> [<url> ...]
Never refresh the pages already here: baseline_decks.json was built from them."""
import copy
import functools
import gzip
import json
import os
import sys

from pcb import net

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "edhrec_pages.json.gz")
HOST = "https://json.edhrec.com/"
CARD = ("name", "synergy", "lift", "num_decks", "potential_decks")
PAGE = ("header", "tag_counts", "bracket_counts", "similar", "redirect", "creature", "instant", "sorcery", "artifact",
        "enchantment", "planeswalker", "battle", "land", "basic", "nonbasic")  # what pcb/edhrec.py reads
_fetch = getattr(net.get_json, "live", net.get_json)  # run as a script, this module loads twice: keep the real one


@functools.lru_cache(maxsize=None)
def pages():
    with gzip.open(PATH, "rt", encoding="utf-8") as f:
        return json.load(f)


def get_json(url, params=None, cache_days=7, retries=3):
    if not url.startswith(HOST):
        return _fetch(url, params, cache_days, retries)
    if url not in pages():
        raise AssertionError("This test reads an EDHREC page that isn't frozen. Run: .venv/bin/python -m tests.pins " + url)
    return copy.deepcopy(pages()[url])


get_json.live = _fetch


def trim(url, page):
    if not page or "/commanders/" not in url:
        return page
    d = page.get("container", {}).get("json_dict", {})
    lists = [{"tag": c.get("tag"), "header": c.get("header"), "cardviews": [{k: v[k] for k in CARD if k in v} for v in c.get("cardviews", [])]}
             for c in d.get("cardlists", [])]
    card = {"num_decks": (d.get("card") or {}).get("num_decks")}
    return dict({k: page[k] for k in PAGE if k in page}, container={"json_dict": {"card": card, "cardlists": lists}})


def freeze(urls):
    have = pages() if os.path.exists(PATH) else {}
    new = {u: trim(u, _fetch(u, cache_days=14)) for u in urls if u not in have}
    with open(PATH, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as f:
        f.write(json.dumps(dict(have, **new), sort_keys=True, ensure_ascii=False).encode("utf-8"))
    print("Froze %d new pages; %d in all." % (len(new), len(have) + len(new)))


if __name__ == "__main__":
    freeze(sys.argv[1:])
