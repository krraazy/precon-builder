"""Saved decks: the build state written once, plus small revision files that point at it.

  data/user/builds/<build_id>.json     everything a swap needs: info, skeleton, pool, Design-mode brief, original deck
  data/user/revisions/<rev_id>.json    one deck state: entries without card dicts, where it came from, its comments
Deleting the last revision of a build deletes the build file too. Ids are 12 lowercase hex characters; anything else
is refused before it touches the disk.
"""
import json
import os
import re
import threading
import time
import uuid

from . import designer, net

ROOT = os.path.join(net.DATA, "user")
ID_RX = re.compile(r"^[0-9a-f]{12}$")
SOURCES = ("original", "revised", "manual", "started_over")
ORIGINALS = ("original", "started_over")
BUILD_KEYS = ("info", "skel", "pool", "bracket", "theme", "creativity", "max_price", "mode", "engine", "design_mode",
              "deck_brief", "rules")
HEAVY = ("deck", "combos", "design", "revise", "rules", "tuned", "playtest")  # in the revision file, not listings
REQUIRED = ("rev_id", "build_id", "commander", "source", "created", "deck", "diff")


def _well_formed(r):
    """A revision dict this code wrote: hand edits that drop keys or change types are skipped, not crashed on."""
    return (isinstance(r, dict) and all(k in r for k in REQUIRED) and isinstance(r["rev_id"], str)
            and ID_RX.match(r["rev_id"]) is not None and isinstance(r["build_id"], str)
            and ID_RX.match(r["build_id"]) is not None and isinstance(r["created"], (int, float))
            and isinstance(r["deck"], list))


def new_id():
    return uuid.uuid4().hex[:12]


def _check(i):
    if not isinstance(i, str) or not ID_RX.match(i):
        raise ValueError("That saved deck id isn't valid.")
    return i


def _jsonable(o):
    if isinstance(o, (set, frozenset, tuple)):
        return sorted(o, key=str)
    raise TypeError("can't save %s" % type(o).__name__)


def _write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, default=_jsonable)
    os.replace(tmp, path)  # atomic: a crash never leaves a half-written file


def _names(deck):
    """Card names that count for a diff: everything but basic lands (they only change in number)."""
    return {e["name"] for e in deck if "Basic" not in ((e.get("card") or {}).get("type_line") or "")}


def deck_name(state):
    """The design concept's name when Claude named the deck, else 'Commander · theme'."""
    for key in ("design", "design_mode"):
        name = ((state.get(key) or {}).get("concept") or {}).get("name")
        if name:
            return name
    first = state["info"]["names"][0]
    return first + (" · " + state["theme"] if state.get("theme") else "")


class Store:
    def __init__(self, root=ROOT):
        self.builds = os.path.join(root, "builds")
        self.revs = os.path.join(root, "revisions")
        self.reviews = os.path.join(root, "reviews")  # pcb/review.py: kept when a revision is deleted
        self.lock = threading.Lock()

    # ------------------------------------------------------------------ files
    def _build_path(self, build_id):
        return os.path.join(self.builds, _check(build_id) + ".json")

    def _rev_path(self, rev_id):
        return os.path.join(self.revs, _check(rev_id) + ".json")

    def _read_rev(self, rev_id):
        try:
            with open(self._rev_path(rev_id), encoding="utf-8") as f:
                r = json.load(f)
            if not _well_formed(r):
                raise ValueError("damaged")
            return r
        except FileNotFoundError:
            raise ValueError("That revision was deleted.")
        except ValueError as e:
            if "isn't valid" in str(e):
                raise
            raise ValueError("That revision's file is damaged and can't be opened.")

    def _all(self):
        out = []
        if not os.path.isdir(self.revs):
            return out
        for fn in os.listdir(self.revs):
            if not fn.endswith(".json"):
                continue
            try:
                with open(os.path.join(self.revs, fn), encoding="utf-8") as f:
                    r = json.load(f)
                if _well_formed(r):
                    out.append(r)
                else:
                    print("  skipping malformed revision file %s" % fn)
            except (OSError, ValueError, AttributeError):
                print("  skipping unreadable revision file %s" % fn)
        return out

    def _save_build(self, build_id, state):
        path = self._build_path(build_id)
        if os.path.exists(path):
            return
        data = {k: state.get(k) for k in BUILD_KEYS}
        data["original"] = sorted(_names(state["deck"]))
        _write(path, data)

    def load_build(self, build_id):
        try:
            with open(self._build_path(build_id), encoding="utf-8") as f:
                st = json.load(f)
        except FileNotFoundError:
            raise ValueError("This deck's saved build is gone, so the revision can't be opened.")
        st["skel"]["curve"] = {int(k): v for k, v in st["skel"]["curve"].items()}  # JSON made the keys strings
        for e in st["pool"]:
            if "roles" in e:
                e["roles"] = set(e["roles"])
        return st

    # ------------------------------------------------------------------ revisions
    def save_revision(self, build_id, state, source, comment=None, rev_id=None):
        if source not in SOURCES:
            raise ValueError("Unknown revision source %r." % source)
        with self.lock:
            self._save_build(build_id, state)
            now = _names(state["deck"])
            if rev_id:
                meta = {k: v for k, v in self._read_rev(rev_id).items() if k not in HEAVY}
                if meta["source"] in ORIGINALS:  # the original changed in place (designer pass): it's the new baseline
                    with open(self._build_path(build_id), encoding="utf-8") as f:
                        build = json.load(f)
                    build["original"] = sorted(now)
                    _write(self._build_path(build_id), build)
            else:
                parent = state.get("revision") or {}
                meta = {"rev_id": new_id(), "build_id": build_id, "source": source, "comment": comment,
                        "comments": list(parent.get("comments") or []) + ([comment] if comment else []),
                        "created": time.time(), "starred": False}
            with open(self._build_path(build_id), encoding="utf-8") as f:
                original = set(json.load(f).get("original") or [])
            meta.update(commander=" + ".join(state["info"]["names"]), image=state["info"]["card"].get("image"),
                        name=deck_name(state), diff={"added": sorted(now - original), "cut": sorted(original - now)})
            data = dict(meta, deck=[{k: v for k, v in e.items() if k not in ("card", "_was")} for e in state["deck"]],
                        combos=state.get("combos") or [], design=state.get("design"), revise=state.get("revise"),
                        rules=state.get("rules"),  # the designer pass adds rule fixes after the build file is written
                        tuned=state.get("tuned"), bracket=state.get("bracket"),  # tuning changes the bracket
                        playtest=state.get("playtest"))
            _write(self._rev_path(meta["rev_id"]), data)
            return meta

    def load_revision(self, cdb, rev_id):
        rev = self._read_rev(rev_id)
        st = self.load_build(rev["build_id"])
        deck = []
        for e in rev["deck"]:
            card = designer._lookup(cdb, e["name"])
            if card is None:
                raise ValueError("%s is no longer in the card database, so this revision can't be opened."
                                 % e["name"])
            deck.append(dict(e, card=card))
        st.update(deck=deck, combos=rev.get("combos") or [], design=rev.get("design"), revise=rev.get("revise"),
                  revision={k: v for k, v in rev.items() if k not in HEAVY})
        if rev.get("rules") is not None:  # older revisions keep the build file's list
            st["rules"] = rev["rules"]
        if rev.get("bracket"):
            st["bracket"] = rev["bracket"]
        st["tuned"] = rev.get("tuned")
        st["playtest"] = rev.get("playtest")
        return st

    def list_groups(self):
        metas = sorted(({k: v for k, v in r.items() if k not in HEAVY} for r in self._all()),
                       key=lambda r: -r["created"])
        groups = {}
        for m in metas:
            g = groups.setdefault(m["commander"], {"commander": m["commander"], "image": m.get("image"),
                                                   "revisions": []})
            g["revisions"].append(m)
        return list(groups.values())  # dicts keep insertion order: newest group first

    def delete_revision(self, rev_id, confirm=False):
        with self.lock:
            meta = self._read_rev(rev_id)
            siblings = [r["rev_id"] for r in self._all() if r["build_id"] == meta["build_id"] and r["rev_id"] != rev_id]
            doomed = [rev_id]
            if meta["source"] in ORIGINALS and siblings:
                if not confirm:
                    raise ValueError("Deleting the original also deletes its %d other revision%s. Confirm to go ahead."
                                     % (len(siblings), "" if len(siblings) == 1 else "s"))
                doomed += siblings
            for r in doomed:
                os.remove(self._rev_path(r))
            if not [r for r in self._all() if r["build_id"] == meta["build_id"]]:
                try:
                    os.remove(self._build_path(meta["build_id"]))
                except FileNotFoundError:
                    pass
            return doomed

    def star(self, rev_id):
        with self.lock:
            data = self._read_rev(rev_id)
            data["starred"] = not data.get("starred")
            _write(self._rev_path(rev_id), data)
            return data["starred"]
