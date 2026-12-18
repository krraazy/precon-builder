"""Saved audits: data/user/audits/<id>.json, one file per deck, rewritten on every change. `owner` is always "local"
until the app has accounts."""
import json
import os
import re
import threading
import time
import uuid

from ..net import DATA

ROOT = os.path.join(DATA, "user", "audits")
REQUIRED = ("id", "cards", "commanders", "settings", "updated")
ID_RX = re.compile(r"^[0-9a-f]{12}$")  # checked before any file access


def new_id():
    return uuid.uuid4().hex[:12]


class Store:
    def __init__(self, root=ROOT, required=REQUIRED, noun="audit"):
        self.root, self.required, self.noun = root, required, noun
        self._locks, self._guard = {}, threading.Lock()

    def lock(self, audit_id):
        """One change at a time per deck."""
        with self._guard:
            return self._locks.setdefault(audit_id, threading.Lock())

    def _path(self, audit_id):
        if not isinstance(audit_id, str) or not ID_RX.match(audit_id):
            raise ValueError("That saved %s isn't valid." % self.noun)
        return os.path.join(self.root, audit_id + ".json")

    def new(self, state):
        state = dict(state, id=new_id(), owner="local", created=time.time())
        return self.save(state)

    def save(self, state):
        state["updated"] = time.time()
        path = self._path(state["id"])
        os.makedirs(self.root, exist_ok=True)
        tmp = "%s.%d.tmp" % (path, threading.get_ident())
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False)
        os.replace(tmp, path)
        return state

    def load(self, audit_id):
        try:
            with open(self._path(audit_id), encoding="utf-8") as f:
                state = json.load(f)
        except FileNotFoundError:
            raise ValueError("That %s was deleted." % self.noun)
        except json.JSONDecodeError:
            raise ValueError("That %s's file is damaged and can't be opened." % self.noun)
        if not isinstance(state, dict) or any(k not in state for k in self.required):
            raise ValueError("That %s's file is damaged and can't be opened." % self.noun)
        return state

    def list(self):
        out = []
        for fn in os.listdir(self.root) if os.path.isdir(self.root) else []:
            if fn.endswith(".json"):
                try:
                    out.append(self.load(fn[:-5]))
                except ValueError:
                    print("  skipping unreadable %s %s" % (self.noun, fn))
        return sorted(out, key=lambda s: -s["updated"])

    def delete(self, audit_id):
        """Waits for a change in flight, so a save can't bring the deck back; then forgets the deck's lock. A change
        that was waiting behind the delete finds the file gone and says so."""
        path = self._path(audit_id)
        with self.lock(audit_id):
            try:
                os.remove(path)
            except FileNotFoundError:
                pass
            with self._guard:
                self._locks.pop(audit_id, None)
