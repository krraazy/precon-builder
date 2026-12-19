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


def _direction(summary, packages, essentials=(), interactions=(), **design_brief):
    return {"summary": summary, "promise": "A heist: " + summary.lower(), "metaphor": "robbing the library",
            "distinction": "Not the Rogue pile EDHREC's average builds: it steals from libraries.",
            "packages": [dict(p) for p in packages], "essentials": list(essentials),
            "interactions": list(interactions),
            "win_path": {"how": "Rogues connect until the library runs out.", "needs": ["commander"]},
            "main_plan": design_brief.get("main_plan") or "Rogues connect and every hit mills.",
            "twists": design_brief.get("twists") or [], "big_moments": design_brief.get("big_moments") or [],
            "anchors": design_brief.get("anchors") or []}


def _pkg(pid, name, essential=False):
    return {"id": pid, "name": name, "loop": "%s feed the engine." % name, "essential": essential}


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
                                    _pkg("mill", "mill")]),
                   "B": _direction("A thieves' guild stealing from libraries.",
                                   [_pkg("rogues", "Rogues", True), _pkg("mill", "theft")]),
                   "C": _direction("Evasive Rogues that steal while they mill.",
                                   [_pkg("rogues", "Rogues", True), _pkg("evasion", "evasion"),
                                    _pkg("mill", "theft")],
                                   essentials=[{"id": "heist", "what": "Rogues robbing the library", "kind": "package",
                                                "package": "rogues"},
                                               {"id": "mood", "what": "a vampire scholar's heist", "kind": "tone",
                                                "package": ""}],
                                   interactions=[{"how": "Rogues that enter make each opponent mill.",
                                                  "cards": ["Thieves' Guild Enforcer"]}],
                                   main_plan="Rogues connect, every hit mills, and milled creatures refill the hand.",
                                   twists=[{"how": "One huge mill turn empties a library.",
                                            "story": {"claim": "Anowon raids ruins for lost knowledge.",
                                                      "label": "model-recall"},
                                            "reuses": ["rogues", "mill"], "cards": ["Maddening Cacophony"]}],
                                   big_moments=[{"card": "Thieves' Guild Enforcer",
                                                 "why": "deathtouch once a library is low"}],
                                   anchors=[{"card": "Guul Draz Assassin",
                                             "lore": {"claim": "Zendikar's vampire killers.",
                                                      "label": "model-recall"}}]),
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
    "notes": [],
    "kept_despite_baggage": [], "custom_gaps": [],
}


def _pairs(names):
    """Overlapping consecutive pairs: n >= 3 cards give n - 1 >= 2 relationships, so no live package (every fake job
    has min >= 3) falls under packages.WEAK_RELATIONSHIPS, and every card gets a partner when there are 2 or more."""
    return [names[i:i + 2] for i in range(len(names) - 1)]


def fake_curation(deck, ident=None):
    """A curation answer that passes every deck check for this draft: relationships chaining each package's cards,
    and the jobless theme cards, in overlapping pairs; a primary and a backup path that name no cards; every essential
    kept; five ok answers."""
    from pcb import directions, identity
    brief = identity.normalize(ident or FAKE_IDENTITY)
    letter = directions.chosen_letter(brief["directions"])
    groups = {}
    for j in brief["jobs"]:
        if letter in j["directions"]:
            groups.setdefault(j["package"], set()).add(j["id"])
    rels = []
    for pid, ids in groups.items():
        names = [d["name"] for d in deck if set(d.get("jobs") or []) & ids]
        rels += [{"cards": p, "package": pid, "type": "synergy", "how": "fake", "quotes": []} for p in _pairs(names)]
    loose = [d["name"] for d in deck if d["slot"] == "synergy" and not d.get("jobs")]
    rels += [{"cards": p, "package": "", "type": "synergy", "how": "fake", "quotes": []} for p in _pairs(loose)]
    path = {"how": "Rogues connect and mill.", "cards": [], "depends_on": ["Rogues connect"],
            "vulnerable_to": ["blockers"]}
    return dict(FAKE_CURATION, relationships=rels,
                closing_paths={"primary": path, "backup": dict(path, how="Beat down with evasive Rogues.")},
                essentials=[{"id": e["id"], "status": "kept", "why": "fake"}
                            for e in directions.chosen(brief["directions"])["essentials"]])


FAKE_REOPEN = {"changes": [], "package_edits": [], "relationships": [],
               "closing_paths": {"primary": {"how": "", "cards": [], "depends_on": [], "vulnerable_to": []},
                                 "backup": {"how": "", "cards": [], "depends_on": [], "vulnerable_to": []}},
               "essentials": [], "notes": [], "checks": []}


def run_fake_design(name="Anowon, the Ruin Thief", identity_reply=None, curation_reply=None, art=b"jpeg",
                    progress=None, reopen_reply=None, calls_out=None, design_brief=None):
    """designmode.run end to end with fake Claude replies, no combo lookups, no theme pages, no arts.db.
    The scoring reply is fake_scores over the real candidates (captured from discovery). curation_reply: None for
    fake_curation over the assembled draft (it passes every deck check), a dict of overrides on top of that,
    "refusal" to make that call fail, or a callable(request) -> dict.
    reopen_reply: the fourth reply, used only when a check fails (default FAKE_REOPEN, which changes nothing).
    calls_out: a list that receives every request the fake client saw."""
    from pcb import curate, designmode, discover, flavor_eval
    captured = {}
    real, real_assemble = discover.discover, curate.assemble

    def spy(*a, **k):
        captured.update(real(*a, **k))
        return captured

    def spy_assemble(*a, **k):
        out = real_assemble(*a, **k)
        captured["draft"] = out[0]
        return out

    def curation(kw):
        base = fake_curation(captured["draft"], identity_reply if isinstance(identity_reply, dict) else None)
        return dict(base, **curation_reply) if isinstance(curation_reply, dict) else base

    cur = curation_reply if curation_reply == "refusal" or callable(curation_reply) else curation
    replies = [identity_reply or FAKE_IDENTITY, lambda kw: fake_scores(captured["candidates"]), cur,
               FAKE_REOPEN if reopen_reply is None else reopen_reply]
    client = SequenceClient(replies)
    with tempfile.TemporaryDirectory() as d, mock.patch.object(builder, "find_combos", return_value=[]), \
            mock.patch.object(discover, "discover", spy), mock.patch.object(curate, "assemble", spy_assemble):
        st = designmode.run(cdb(), model(), name, client=client,
                            flavor=discover.FlavorIndex("/nonexistent"), art_loader=lambda url: art,
                            printings=flavor_eval.Printings("/nonexistent"),
                            progress=progress, cache_dir=d, fetch_theme=lambda s, t: None, design_brief=design_brief)
    if calls_out is not None:
        calls_out.extend(client.calls)
    return st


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


def fake_playtest(state, swap=True, target=0.6):
    """A playtest record shaped like pcb/reslot.run's, for the app, review and CLI tests (the loop itself is tested in
    tests/test_reslot.py): one theme card swapped for a pool card tagged "playtest" when swap is True. Returns the
    record, whose "deck" is the new deck."""
    from pcb import playtest
    deck = [dict(e) for e in state["deck"]]
    swaps = []
    if swap:
        used = {e["name"] for e in deck}
        i = next(k for k, e in enumerate(deck) if e["slot"] == "synergy" and not e.get("pet")
                 and e.get("tag") not in ("pick", "tuned", "playtest"))
        new = next(e for e in state["pool"] if e["name"] not in used and e["primary"] == "synergy")
        finding = ("In 20 of the 30 simulated games that missed the pace, 3 or fewer creatures on turn 8 (games on "
                   "pace: 2 of 70). Across all 100 games it happened in 22% of games; WotC precons: 10% (3 in 4 do "
                   "better). Cut " + deck[i]["name"] + " (the weakest theme card that isn't a body) for " + new["name"]
                   + " (a 2/2). a Rogue, so it fires Anowon. Same games again: 52% -> 58% on pace.")
        swaps.append({"round": 1, "hole": "few_bodies", "category": "board", "cut": deck[i]["name"],
                      "add": new["name"], "finding": finding, "flavor_note": "a Rogue, so it fires Anowon",
                      "why": "a 2/2; a Rogue, so it fires Anowon", "tier": 2, "tried": [new["name"]]})
        deck[i] = {"name": new["name"], "qty": 1, "slot": "synergy", "card": new["card"], "score": 5.0,
                   "why": "Playtest (Not enough creatures?): " + finding, "tag": "playtest",
                   "replaced": deck[i]["name"], "playtest_round": 1, "finding": finding,
                   "flavor_note": "a Rogue, so it fires Anowon", "impact": []}
    before = {"games": 1000, "pass_share": 0.52, "interval": [0.489, 0.551], "ko1_median": 9.0, "end_median": 12.0,
              "mean_end": 12.4, "ko_by8_share": 0.3, "end_window_share": 0.4, "never_share": 0.05,
              "too_fast_share": 0.01, "died_share": 0.6, "died_median": 11.0,
              "received_per_game": {"removal": 1.1, "wipes": 0.8}, "causes": {"combat": 300}}
    after = dict(before, pass_share=0.58, interval=[0.549, 0.61]) if swap else before
    return {"target": target, "version": 1, "parser_version": 2, "signature": playtest.signature(deck),
            "pace": {"ko_by": 8, "end": [10, 15], "key": "wotc"}, "before": before, "after": after,
            "wotc": {"p25": 0.21, "p50": 0.3, "p75": 0.4, "percentile": 80}, "band": {"low": 0.6, "high": 0.56},
            "holes": [{"key": "few_bodies", "category": "board", "question": "Not enough creatures?",
                       "finding": "In 20 of the 30 simulated games that missed the pace, 3 or fewer creatures on "
                                  "turn 8 (games on pace: 2 of 70).", "certified": True, "acted_on": True,
                       "distance": 1.2, "rate": 0.22, "wotc_line": 0.1}],
            "swaps": swaps, "unfilled": [{"key": "no_reach", "question": "A board but no kill?",
                                         "reason": "pace and closing holes wait for the Forge cross-check (spec s.20)",
                                         "tried": []}],
            "stopped": "passed" if swap else "no hole past WotC's line", "reverted": False,
            "coverage": {"read": 54, "total": 61, "share": 0.885, "unread": ["Stolen Identity"]},
            "low_confidence": False,
            "honesty": ["A code model of your deck against three average opponents. Your own games are the real "
                        "test; log them on the feedback form.", "Read 54 of 61 spells; unread: Stolen Identity."],
            "seconds": 12.5, "opponents": "decks", "deck": deck}
