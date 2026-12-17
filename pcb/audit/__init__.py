"""Audit mode: check any decklist against the primer (docs/primer/). Code only, no AI.

run() follows the primer's order: read the cards, tag them, set the targets, measure, sign off."""
import dataclasses

from .. import builder
from . import measure, names, primer, signoff, tags


@dataclasses.dataclass
class Audit:
    deck: names.Deck
    dials: primer.Dials
    tagged: dict
    metrics: list
    result: signoff.Result
    primer_version: str
    kept: dict = dataclasses.field(default_factory=dict)

    def metric(self, key):
        return next(m for m in self.metrics if m.key == key)


def run(cdb, text, bracket, profile=None, role=None, module=None, ladder="A", overlap=None, commanders=(),
        overrides=None, accepted=None, find_combos=None):
    """accepted: {metric key: signoff.Accepted, or a reason to keep it at today's number}. overrides: tags.Overrides.
    Raises ValueError (names.NoCommander included) with a message fit for the player."""
    mod = primer.load_module(module) if module else None
    role = role or (mod or {}).get("dependence")
    if not role:
        raise ValueError("Does the deck still win if the commander dies 2-3 times? Say which role it plays.")
    deck = names.read(cdb, text, commanders)
    dials = primer.Dials(int(max(c["cmc"] or 0 for c in deck.commanders)),
                         any("G" in c["color_identity"] for c in deck.commanders), bracket,
                         profile or (mod or {}).get("profile", "P1"), role, module, ladder, dict(overlap or {}))
    info = {"card": deck.commanders[0], "partner": deck.commanders[1] if len(deck.commanders) > 1 else None}
    combos = (find_combos or builder.find_combos)(info, [{"name": e.card["name"], "card": e.card} for e in deck.entries])
    return check(cdb, deck, dials, overrides, accepted, combos)


def check(cdb, deck, dials, overrides=None, accepted=None, combos=None, tagged=None):
    """The audit of a deck that's already read. combos: builder.find_combos' answer. tagged: {name: tags} to reuse."""
    mod = primer.load_module(dials.module) if dials.module else None
    known, tagged = overrides or tags.Overrides(), {} if tagged is None else tagged
    for c in deck.commanders + [e.card for e in deck.entries]:
        if c["name"] not in tagged:
            tagged[c["name"]] = tags.tag(cdb, c, mod, known.get(c["oracle_id"]), dials.profile)
    targets = primer.targets(dials, *measure.stats(deck, tagged))
    metrics = measure.measure(deck, tagged, targets, dials)
    metrics += measure.hard_limits(deck, tagged, dials.bracket, combos)
    kept = {}
    by_key = {m.key: m for m in metrics}
    for key, a in (accepted or {}).items():
        if not isinstance(a, str):  # saved earlier; a line this audit no longer has is simply not there
            kept.update({key: a} if key in by_key else {})
            continue
        if key in signoff.MUST_FIX:
            raise ValueError("%s: that has to be fixed, so it can't be kept." % by_key[key].label)
        if key not in by_key or by_key[key].value is None:
            raise ValueError("There's nothing called %r to keep. Try one of: %s."
                             % (key, ", ".join(m.key for m in metrics if m.status in ("LOW", "HIGH", "VIOLATION"))))
        kept[key] = signoff.Accepted(by_key[key].value, a)
    return Audit(deck, dials, tagged, metrics, signoff.sign_off(deck, metrics, dials, kept), primer.load()["version"],
                 kept)
