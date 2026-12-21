"""Draw odds: plain counting (the hypergeometric distribution), no simulation and no judgment.

A Commander library is the deck without its commanders. Everyone draws on their first turn, so by turn N a player has
seen 7 + N cards. Nothing here says what a good number is: the builder shows these as facts, and the audit's own
targets come from the primer.
"""
import math

HAND = 7
TURNS = (2, 3, 4, 5, 6)


def exactly(k, hits, seen, library):
    """Chance that exactly k of the `hits` cards are among the first `seen` of a `library`."""
    if not 0 <= k <= min(hits, seen) or seen - k > library - hits:
        return 0.0
    return math.comb(hits, k) * math.comb(library - hits, seen - k) / math.comb(library, seen)


def at_least(k, hits, seen, library):
    return sum(exactly(i, hits, seen, library) for i in range(k, min(hits, seen) + 1))


def lands(count, library):
    """The land odds a deck's numbers show: the opening hand, land by land, and making every land drop.
    None when the library is smaller than an opening hand."""
    count, library = int(count), int(library)
    if library < HAND + max(TURNS) or not 0 <= count <= library:
        return None
    pct = lambda x: round(100 * x, 1)
    hand = [pct(exactly(k, count, HAND, library)) for k in range(HAND + 1)]
    return {
        "lands": count, "library": library,
        "hand": [{"lands": k, "pct": p} for k, p in enumerate(hand)],
        "keepable": pct(sum(exactly(k, count, HAND, library) for k in (2, 3, 4))),
        "average": round(HAND * count / library, 2),
        "drops": [{"turn": t, "pct": pct(at_least(t, count, HAND + t, library))} for t in TURNS],
    }
