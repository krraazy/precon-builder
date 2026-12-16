"""The primer as data: data/primer/core.json plus one module per archetype. The human document is docs/primer/;
tests/test_audit_primer.py keeps the two in step (every number quotes its line)."""
import functools
import json
import math
import os

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data", "primer")


def _read(*path):
    with open(os.path.join(DATA, *path), encoding="utf-8") as f:
        return json.load(f)


@functools.lru_cache(maxsize=None)
def load():
    return _read("core.json")


def modules():
    return sorted(f[:-5] for f in os.listdir(os.path.join(DATA, "modules")) if f.endswith(".json"))


@functools.lru_cache(maxsize=None)
def load_module(key):
    if key not in modules():
        raise ValueError("No archetype called %r yet. Available: %s." % (key, ", ".join(modules())))
    return _read("modules", key + ".json")


def odds(k, n, deck=99):
    """Chance that at least one of k cards is among the first n seen (Core B9)."""
    return 1 - math.comb(deck - k, n) / math.comb(deck, n)
