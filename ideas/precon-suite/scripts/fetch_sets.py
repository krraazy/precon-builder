#!/usr/bin/env python3
"""Set names from Scryfall -> data/set_names.json (committed, about 20 KB): one request, paper sets only.

pcb/preferences.py reads it so a craft lesson can't name a set ("Likes cards from Bloomburrow") even on a fresh
clone, where data/arts.db (gitignored, the other source of set names) doesn't exist yet. Run again when new sets
come out:  python3 scripts/fetch_sets.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pcb import net  # noqa: E402

OUT = os.path.join(net.DATA, "set_names.json")
SKIP = {"token", "memorabilia", "minigame", "alchemy", "treasure_chest"}


def main():
    page = net.get_json("https://api.scryfall.com/sets", cache_days=0)
    if not page or not page.get("data"):
        raise SystemExit("Scryfall returned no sets; data/set_names.json was left as it is.")
    names = sorted({s["name"] for s in page["data"] if not s.get("digital") and s.get("set_type") not in SKIP})
    net.write_atomic(OUT, json.dumps({"source": "https://api.scryfall.com/sets", "names": names},
                                     ensure_ascii=False, indent=0))
    print("%d set names -> %s" % (len(names), OUT))


if __name__ == "__main__":
    main()
