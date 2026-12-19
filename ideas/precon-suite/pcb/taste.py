"""The player's taste, learned from what they do: every swap (cut X, chose Y), every 👍/👎 on a pick, every art pick.

Stored append-only at data/user/taste.jsonl (gitignored, stays on this machine). Used two ways:
  affinity(name, commander)  nudges engine/spice ranking toward cards the player keeps choosing for that commander
                             and away from ones they cut (scoped(commander) gives the per-deck view)
  summary()       a few plain lines for the Claude designer's prompt
  art_picks()     the art the player last chose for each card, reused when that card shows up in another deck
"""
import collections
import json
import os
import threading
import time

from . import net

PATH = os.path.join(net.DATA, "user", "taste.jsonl")
VOTE_WEIGHT = 1.5  # a deliberate vote says more than a swap


class Taste:
    def __init__(self, path=PATH):
        self.path = path
        self.lock = threading.Lock()
        self.events = []
        self._scores = {}  # card_scores() per commander ("" = all), dropped on every new event
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                for line in f:
                    try:
                        self.events.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue  # a torn last line from a crash shouldn't lose the rest

    def _append(self, event):
        event["ts"] = round(time.time())
        with self.lock:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps(event) + "\n")
            self.events.append(event)
            self._scores = {}

    def record_swap(self, commander, cut, cut_tag, add, add_tag, mode=None):
        event = {"type": "swap", "commander": commander, "cut": cut, "cut_tag": cut_tag or "proven",
                 "add": add, "add_tag": add_tag or "proven"}
        if mode:
            event["mode"] = mode
        self._append(event)

    def record_vote(self, commander, card, vote, tag=None, mode=None):
        event = {"type": "vote", "commander": commander, "card": card, "vote": 1 if vote > 0 else -1, "tag": tag}
        if mode:
            event["mode"] = mode
        self._append(event)

    def record_art(self, commander, card, printing):
        self._append({"type": "art", "commander": commander, "card": card,
                      "illustration_id": printing["illustration_id"], "set": printing.get("set_code"),
                      "artist": printing.get("artist")})

    def art_picks(self):
        """{card name: illustration_id} of the player's latest art pick for each card, across all decks."""
        return {e["card"]: e["illustration_id"] for e in self.events if e["type"] == "art"}

    def artist_counts(self):
        return collections.Counter(e["artist"] for e in self.events if e["type"] == "art" and e.get("artist"))

    def card_scores(self, commander=None):
        key = commander or ""
        if key in self._scores:
            return self._scores[key]
        s = collections.Counter()
        for e in self.events:
            if commander and e.get("commander") != commander:
                continue
            if e["type"] == "swap":
                s[e["add"]] += 1
                s[e["cut"]] -= 1
            elif e["type"] == "vote":
                s[e["card"]] += VOTE_WEIGHT * e["vote"]
        self._scores[key] = s
        return s

    def affinity(self, name, commander=None):
        """In (-1, 1): saturates, so one swap is a nudge and a pattern is a push."""
        s = self.card_scores(commander).get(name, 0)
        return s / (abs(s) + 2)

    def scoped(self, commander):
        """A view whose affinity() only counts this commander's swaps and votes: one deck's picks don't leak."""
        return _Scoped(self, commander)

    def tag_tally(self):
        """How the player treats each kind of pick: kept/chosen (+) vs cut/voted down (-)."""
        t = collections.Counter()
        for e in self.events:
            if e["type"] == "swap":
                t[e["add_tag"]] += 1
                t[e["cut_tag"]] -= 1
            elif e["type"] == "vote" and e.get("tag"):
                t[e["tag"]] += e["vote"]
        return t

    def summary(self, limit=10):
        if not self.events:
            return ""
        s = self.card_scores()
        liked = [n for n, v in s.most_common() if v > 0][:limit]
        disliked = [n for n, v in sorted(s.items(), key=lambda kv: kv[1]) if v < 0][:limit]
        lines = []
        if liked:
            lines.append("Cards they chose or upvoted: " + ", ".join(liked) + ".")
        if disliked:
            lines.append("Cards they cut or downvoted: " + ", ".join(disliked) + ".")
        t = self.tag_tally()
        lean = [("%s picks" % k, v) for k, v in t.items() if k in ("proven", "engine", "spice") and v]
        if lean:
            lines.append("Net preference by kind (chosen minus cut): "
                         + ", ".join("%s %+d" % kv for kv in sorted(lean, key=lambda kv: -kv[1])) + ".")
        return "\n".join(lines)


class _Scoped:
    def __init__(self, taste, commander):
        self.taste, self.commander = taste, commander

    def affinity(self, name):
        return self.taste.affinity(name, self.commander)
