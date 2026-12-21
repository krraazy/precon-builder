"""Shared fixtures: the card DB and model load once per test run (~1s)."""
import functools
import os

from pcb import pool

FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")


@functools.lru_cache(maxsize=None)
def cdb():
    return pool.CardDB()


@functools.lru_cache(maxsize=None)
def model():
    return pool.load_model()


@functools.lru_cache(maxsize=None)
def app():
    """The app, set up once for the whole test run with the cards the other tests already loaded. No `.env` is
    read: a developer's own settings must not change what the tests see."""
    import app as module
    module.create_app(cards=cdb(), model=model(), env=None, quiet=True)
    return module


def card(name):
    c = cdb().find(name)
    assert c, name
    return c
