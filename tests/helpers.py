"""Shared fixtures: the card DB and model load once per test run (~1s)."""
import copy
import functools
import json
import os
import re
import tempfile
import types
from unittest import mock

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


def _direction(summary, packages, essentials=(), interactions=()):
    checks = {k: {"ok": True, "note": "fine"} for k in ("uses_abilities", "pool_support", "distinctive",
                                                        "gameplay_expression", "restrictions", "consistency")}
    return {"summary": summary, "promise": "A heist: " + summary.lower(), "metaphor": "robbing the library",
            "distinction": "Not the Rogue pile EDHREC's average builds: it steals from libraries.",
            "packages": [dict(p) for p in packages], "essentials": list(essentials),
            "interactions": list(interactions),
            "win_path": {"how": "Rogues connect until the library runs out.", "needs": ["commander"]},
            "checks": checks}


def _pkg(pid, name, essential=False, twist=False):
    return {"id": pid, "name": name, "loop": "%s feed the engine." % name, "essential": essential, "twist": twist}


FAKE_IDENTITY = {
    "brief": {
        "mechanical_thesis": "Rogues that connect mill a card per damage and draw when a creature is milled.",
        "verbs": ["attack", "connect", "mill"], "enablers": ["evasive Rogues"], "payoffs": ["mill per damage"],
        "resource_loop": "Damage becomes mill, milled creatures become cards.",
        "secondary_themes": ["ninjutsu", "equipment"],
        "tone": [{"claim": "A vampire thief looting ruins.", "label": "interpretation"}],
        "lore": [{"claim": "Anowon is a Zendikari vampire scholar.", "label": "model-recall"}],
        "interpretation": {"claim": "A heist crew that robs the opponent's library.", "label": "interpretation"},
        "risks": ["Ground blockers stop unevasive Rogues."],
    },
    "directions": {"A": _direction("Evasive Rogues and mill payoffs.",
                                   [_pkg("rogues", "Rogues", True), _pkg("evasion", "evasion"),
                                    _pkg("mill", "mill", twist=True)]),
                   "B": _direction("A thieves' guild stealing from libraries.",
                                   [_pkg("rogues", "Rogues", True), _pkg("mill", "theft", twist=True)]),
                   "C": _direction("Evasive Rogues that steal while they mill.",
                                   [_pkg("rogues", "Rogues", True), _pkg("evasion", "evasion"),
                                    _pkg("mill", "theft", twist=True)],
                                   essentials=[{"id": "heist", "what": "Rogues robbing the library", "kind": "package",
                                                "package": "rogues"},
                                               {"id": "mood", "what": "a vampire scholar's heist", "kind": "tone",
                                                "package": ""}],
                                   interactions=[{"how": "Rogues that enter make each opponent mill.",
                                                  "cards": ["Thieves' Guild Enforcer"]}]),
                   "ranking": ["C", "A", "B"], "why": "Keeps the engine, adds theft."},
    "jobs": [{"id": "rogue_bodies", "name": "Rogue bodies", "description": "Rogues to carry the trigger",
              "min": 10, "max": 16, "directions": ["A", "B", "C"], "package": "rogues", "part": "enabler"},
             {"id": "evasion", "name": "Evasion", "description": "ways to connect", "min": 4, "max": 8,
              "directions": ["A", "C"], "package": "evasion", "part": "enabler"},
             {"id": "mill_payoffs", "name": "Mill payoffs", "description": "cards that use milling", "min": 3,
              "max": 6, "directions": ["A", "B", "C"], "package": "mill", "part": "payoff"}],
    "concept": {"terms": [{"term": "thief", "kind": "character"}, {"term": "ruin", "kind": "place"}],
                "types": ["Rogue", "Vampire"], "characters": ["Nissa"],
                "excluded": [{"term": "Phyrexian", "why": "Zendikar's story here has no Phyrexians"}]},
    "queries": [{"job": "evasion", "pipeline": "interaction", "why": "unblockable Rogues",
                 "filter": {"oracle": "can't be blocked", "type": "Rogue"}},
                {"job": "rogue_bodies", "pipeline": "alternative", "why": "Rogues that draw",
                 "filter": {"oracle": "draw a card", "type": "Rogue"}},
                {"job": "", "pipeline": "flavor", "why": "thieves", "filter": {"name": "thief|burglar|ruin"}}],
}


JOB_RX = {"rogue_bodies": r"\bRogue\b", "evasion": r"can't be blocked|flying|menace|shadow|unblockable",
          "mill_payoffs": r"\bmill"}


def fake_scores(candidates):
    """A deterministic scoring answer for every candidate; jobs come from simple regexes."""
    out = []
    for i, e in enumerate(candidates):
        text = (e["card"].get("oracle_text") or "") + " " + (e["card"].get("type_line") or "")
        jobs = [j for j, rx in JOB_RX.items() if re.search(rx, text, re.I)]
        out.append({"name": e["name"], "M": 2 + min(len(jobs), 3), "T": 1 + i % 4, "E": 2 + i % 3,
                    "R": 3 if e["primary"] != "synergy" else 2, "purpose": "mechanical" if jobs else "thematic",
                    "jobs": jobs, "evidence": ["rules"], "reason": "fake reason for %s" % e["name"]})
    return {"scores": out}


FAKE_CURATION = {
    "identity": {"name": "Library Heist", "design_identity": "A heist crew.", "core_loop": "Connect, mill, draw.",
                 "win_plan": "Mill out or beat down."},
    "changes": [], "selections": [], "signature": [], "alternatives": [],
    "creative_check": [{"question": "Recognizable?", "answer": "Yes", "ok": True}], "notes": [],
    "kept_despite_baggage": [], "custom_gaps": [],
}


def run_fake_design(name="Anowon, the Ruin Thief", identity_reply=None, curation_reply=None, art=b"jpeg",
                    progress=None):
    """designmode.run end to end with fake Claude replies, no combo lookups, no theme pages, no arts.db.
    The scoring reply is fake_scores over the real candidates (captured from discovery). Pass "refusal" as a reply
    to make that call fail."""
    from pcb import designmode, discover, flavor_eval
    captured = {}
    real = discover.discover

    def spy(*a, **k):
        captured.update(real(*a, **k))
        return captured

    replies = [identity_reply or FAKE_IDENTITY, lambda kw: fake_scores(captured["candidates"]),
               curation_reply or FAKE_CURATION]
    with tempfile.TemporaryDirectory() as d, mock.patch.object(builder, "find_combos", return_value=[]), \
            mock.patch.object(discover, "discover", spy):
        return designmode.run(cdb(), model(), name, client=SequenceClient(replies),
                              flavor=discover.FlavorIndex("/nonexistent"), art_loader=lambda url: art,
                              printings=flavor_eval.Printings("/nonexistent"),
                              progress=progress, cache_dir=d, fetch_theme=lambda s, t: None)


@functools.lru_cache(maxsize=None)
def design_state():
    return run_fake_design()


@functools.lru_cache(maxsize=None)
def precon(name="Anowon, the Ruin Thief"):
    """A Level 0 precon build, no combo lookups. Cached: copy before mutating (precon_state does)."""
    return builder.build(cdb(), model(), name, check_combos=False)


def precon_state(name="Anowon, the Ruin Thief"):
    """A fresh copy of a precon build, shaped like app.BUILDS state."""
    r = precon(name)
    return copy.deepcopy({"info": r["info"], "skel": r["skeleton"], "pool": r["pool"], "deck": r["deck"],
                          "bracket": 2, "theme": None, "combos": [], "engine": r["engine"], "creativity": 0,
                          "max_price": 25.0, "mode": "precon"})


def run_fake_design_with(**run_kw):
    """run_fake_design with extra designmode.run keyword arguments (deck_brief, memory, craft)."""
    from pcb import designmode
    real = designmode.run
    with mock.patch.object(designmode, "run", lambda *a, **k: real(*a, **dict(k, **run_kw))):
        return run_fake_design()
