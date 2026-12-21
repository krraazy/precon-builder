"""What a saved game log shows, by counting. No rules engine, no simulation, no AI, and no judgment: the player played
the game (the user's rule, 2026-12-21: "I want no code to play the game"), the playtest table wrote a short note on
each line that can be counted (`ev`: a turn began, a card was played, a mulligan), and this reads those notes.

Nothing here says what a good number is and nothing is graded. A fact about one game ("no land played on turn 3") is
kept apart from how often it came up across a deck's games ("3 of the last 4 games"), because one unlucky game is not
a pattern (the user's Game Review design, 2026-12-21). Logs saved before the table wrote notes can't be counted: they
read as `counted: False`, never as a guess from the words.
"""
EARLY_LANDS = 4   # "the first four turns": the land drops the counters watch
EARLY_PLAY = 3    # "by turn 3": the first card besides a land
RECENT = 10       # the counters look at a deck's last ten games

FLAGS = (("mulligan", "Took a mulligan"),
         ("missed_land", "Missed a land drop in the first four turns"),
         ("slow_start", "No card played besides lands by turn 3"))


# The audit's lines that speak to each thing the logs count (the user's Game Review design, 2026-12-21: "factual
# pairings of Log Evidence -> Constitution Rule"). The pairing is fixed here; the numbers come from an audit the player
# ran on that deck (pcb/audit), never from this file.
PAIRS = {"mulligan": ("lands",),
         "missed_land": ("lands",),
         "slow_start": ("proactive", "share_0_2", "ramp_early")}


def _plural(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


def _turns(nums):
    nums = sorted(nums)
    if len(nums) == 1:
        return "turn %d" % nums[0]
    return "turns %s and %d" % (", ".join(str(n) for n in nums[:-1]), nums[-1])


def _seat(game, seat, first):
    """One seat's game: its turns, what it played on each, and the flags the counters add up."""
    rounds = {1} if first else set()
    lands, plays, commander = {}, {}, []
    mulligans, kept, bottom, later = 0, None, 0, []
    for line in game.get("log") or []:
        if line.get("seat") != seat["id"]:
            continue
        turn = line.get("turn") or 0
        for ev in line.get("ev") or []:
            kind = ev.get("k")
            if kind == "turn":
                rounds.add(turn)
            elif kind == "mulligan" and ev.get("opening"):
                mulligans += 1
            elif kind == "mulligan":
                later.append(turn)
            elif kind == "keep":
                kept, bottom = ev.get("n"), ev.get("bottom") or 0
            elif kind == "play" and ev.get("land"):
                if ev.get("from") == "hand":
                    lands.setdefault(turn, []).append(ev.get("card") or "A land")
            elif kind in ("play", "cast"):
                plays.setdefault(turn, []).append(ev.get("card") or "A face-down card")
                if ev.get("cmd") and ev.get("from") == "command":
                    commander.append(turn)
    had = sorted(t for t in rounds if t >= 1)
    missed = [t for t in had if t <= EARLY_LANDS and not lands.get(t)]
    first_play = min(plays) if plays else None
    flags = {"mulligan": mulligans > 0}
    # A counter only counts games that got far enough to show it either way.
    if had and max(had) >= EARLY_LANDS:
        flags["missed_land"] = bool(missed)
    if had and max(had) >= EARLY_PLAY:
        flags["slow_start"] = first_play is None or first_play > EARLY_PLAY

    said = []
    if kept is not None:
        opening = "Kept %s" % _plural(int(kept), "card")
        if mulligans:
            opening += " after %s" % _plural(mulligans, "mulligan")
        if bottom:
            opening += ", %s on the bottom" % _plural(int(bottom), "card")
        said.append({"label": "Opening hand", "value": opening})
    elif mulligans:
        said.append({"label": "Opening hand", "value": _plural(mulligans, "mulligan")})
    if had:
        early = [t for t in had if t <= EARLY_LANDS]
        if missed:
            value = "None played on %s" % _turns(missed)
        elif len(early) == 1:
            value = "One played on turn %d" % early[0]
        else:
            value = "One played on each of turns %d to %d" % (early[0], early[-1])
        said.append({"label": "Land drops, first four turns", "value": value})
        said.append({"label": "Lands played from hand", "value": "%d over %s" % (sum(len(v) for v in lands.values()), _plural(len(had), "turn"))})
    said.append({"label": "First card besides a land",
                 "value": "Turn %d: %s" % (first_play, plays[first_play][0]) if first_play is not None else "None played"})
    if seat.get("commander"):
        said.append({"label": "Commander", "value": "From the command zone on %s" % _turns(commander) if commander else "Never left the command zone"})
    # Where in the log each flag shows, for the review beside it.
    moments = [{"turn": 1, "key": "mulligan", "text": "Took %s" % _plural(mulligans, "mulligan")}] if mulligans else []
    moments += [{"turn": t, "key": "missed_land", "text": "No land played from hand"} for t in missed]
    if flags.get("slow_start"):
        moments.append({"turn": EARLY_PLAY, "key": "slow_start", "text": "No card besides lands yet"})
    # How the game was played, kept apart from what it says about the deck (the user's design: "so pilot errors don't
    # pollute deck-design feedback"). The table knows no rules, so each of these may be right: a card can allow it.
    # A missed trigger can't be seen by counting at all.
    checks = [{"turn": t, "text": "%s played from hand: %s" % (_plural(len(v), "land"), ", ".join(v))} for t, v in sorted(lands.items()) if len(v) > 1]
    checks += [{"turn": t, "text": "A new seven was drawn after the opening hand was kept"} for t in later]
    checks += [{"turn": t, "text": "The commander came from the command zone %d times" % commander.count(t)}
               for t in sorted(set(commander)) if commander.count(t) > 1]
    return {"id": seat["id"], "deck": seat.get("deck") or seat.get("commander") or "A deck", "mulligans": mulligans,
            "commander": commander, "flags": flags, "facts": said, "moments": sorted(moments, key=lambda m: m["turn"]),
            "checks": sorted(checks, key=lambda c: c["turn"]),
            "turns": [{"turn": t, "lands": lands.get(t, []), "plays": plays.get(t, [])} for t in had]}


def read(game):
    """One game: `counted` says whether the table wrote notes that can be counted, `seats` what each seat's show."""
    counted = any(line.get("ev") for line in game.get("log") or [])
    if not counted:
        return {"counted": False, "seats": []}
    return {"counted": True, "seats": [_seat(game, s, i == 0) for i, s in enumerate(game.get("seats") or [])]}


def by_deck(games):
    """Every deck in the given games (newest first): how often each thing came up in its last ten counted games."""
    decks = {}
    for game in games:
        for seat in read(game)["seats"]:
            mine = decks.setdefault(seat["deck"], [])
            if len(mine) < RECENT:
                mine.append((game, seat))
    out = []
    for deck, played in decks.items():
        counters = []
        for key, label in FLAGS:
            shown = [seat["flags"][key] for _, seat in played if key in seat["flags"]]
            if shown:
                counters.append({"key": key, "label": label, "n": sum(shown), "of": len(shown)})
        came = [min(seat["commander"]) for _, seat in played if seat["commander"]]
        out.append({"deck": deck, "games": len(played), "counters": counters,
                    "leader": next((s.get("commander") or "" for g, seat in played for s in g.get("seats") or [] if s.get("id") == seat["id"]), ""),
                    "commander": {"turns": came, "of": len(played)} if came else None,
                    "last": [{"id": game.get("id"), "started": game.get("started"),
                              "flags": [label for key, label in FLAGS if seat["flags"].get(key)]} for game, seat in played]})
    return sorted(out, key=lambda d: (-d["games"], d["deck"].lower()))


def pin_text(counter, check=None):
    """One counter as a note for the builder's side panel: what the logs showed, and the audit's numbers if there are any."""
    said = "%s in %d of %s." % (counter["label"], counter["n"], _plural(counter["of"], "game"))
    for row in check or []:
        said += " %s: %s, the audit aims for %s." % (row["label"], row["value"], row["aim"])
    return said
