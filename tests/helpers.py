"""Shared fixtures: the card DB and model load once per test run (~1s)."""
import functools
import os

from pcb import builder

FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")


@functools.lru_cache(maxsize=None)
def cdb():
    return builder.CardDB()


@functools.lru_cache(maxsize=None)
def model():
    return builder.load_model()


def card(name):
    c = cdb().find(name)
    assert c, name
    return c
