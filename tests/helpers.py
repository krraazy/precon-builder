"""Shared fixtures: the card DB and model load once per test run (~1s)."""
import functools
import json
import os
import types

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


def block(type_, text=""):
    return types.SimpleNamespace(type=type_, text=text)


def _message(content, stop_reason="end_turn"):
    return types.SimpleNamespace(content=content, stop_reason=stop_reason, model="claude-opus-5-5",
                                 usage=types.SimpleNamespace(input_tokens=8000, output_tokens=6000,
                                                             cache_read_input_tokens=0,
                                                             cache_creation_input_tokens=0))


class _Stream:
    def __init__(self, msg):
        self.msg = msg

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def get_final_message(self):
        return self.msg


class FakeClient:
    """Stands in for anthropic.Anthropic(): records the request, returns one canned message."""

    def __init__(self, content, stop_reason="end_turn"):
        self.calls = []
        msg = _message(content, stop_reason)

        def stream(**kw):
            self.calls.append(kw)
            return _Stream(msg)

        self.beta = types.SimpleNamespace(messages=types.SimpleNamespace(stream=stream))


class SequenceClient:
    """Fake client answering successive calls from a list. Each reply is a dict (sent as JSON text), a
    callable(request_kwargs) -> dict, or the string "refusal"."""

    def __init__(self, replies):
        self.replies, self.calls = list(replies), []

        def stream(**kw):
            self.calls.append(kw)
            reply = self.replies.pop(0)
            if reply == "refusal":
                return _Stream(_message([block("text", "{}")], "refusal"))
            data = reply(kw) if callable(reply) else reply
            return _Stream(_message([block("text", json.dumps(data))]))

        self.beta = types.SimpleNamespace(messages=types.SimpleNamespace(stream=stream))
