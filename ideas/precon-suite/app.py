#!/usr/bin/env python3
"""Precon Builder web app.

    python3 app.py            # then open http://localhost:8000
    python3 app.py --port 9000

Standard library only. Serves the single-page UI from web/ and a small JSON API over pcb.builder.
"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
# The Claude designer needs the anthropic SDK, which lives in .venv. Re-run under it so `python3 app.py` keeps working.
_VENV = os.path.join(ROOT, ".venv")
_VENV_PY = os.path.join(_VENV, "Scripts", "python.exe") if os.name == "nt" else os.path.join(_VENV, "bin", "python")
if (os.path.exists(_VENV_PY) and os.path.realpath(sys.prefix) != os.path.realpath(_VENV)
        and not os.environ.get("PCB_NO_VENV")):
    os.environ["PCB_NO_VENV"] = "1"  # re-exec once: a broken .venv must not loop
    if os.name == "nt":  # execv on Windows detaches from the console; run the venv as a child instead
        import subprocess
        try:
            sys.exit(subprocess.call([_VENV_PY] + sys.orig_argv[1:]))
        except KeyboardInterrupt:  # Ctrl-C reaches the child too; it has already stopped
            sys.exit(130)
    os.execv(_VENV_PY, [_VENV_PY] + sys.orig_argv[1:])

import argparse  # noqa: E402
import collections  # noqa: E402
import concurrent.futures  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import threading  # noqa: E402
import traceback  # noqa: E402
import uuid  # noqa: E402
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer  # noqa: E402
from urllib.parse import parse_qs, urlparse  # noqa: E402

from pcb import (art, builder, cardfeed, claude, creative, deckbrief, designer, designmode, discover, engine,  # noqa: E402
                 impact, net, packages, playtest, preferences, reopen, reslot, review, revise, revisions, roles,
                 rules, salt, simcards, taste, tune, web, wotcdecks)
from pcb.audit import fixes, imports, names, page as audit_page, report, session, store, tags  # noqa: E402

designer.load_env(os.path.join(ROOT, ".env"))  # ANTHROPIC_API_KEY for the Claude designer; never logged

WEB = os.path.join(ROOT, "web")
MIME = {".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "application/javascript",
        ".svg": "image/svg+xml", ".png": "image/png", ".ico": "image/x-icon"}

print("Loading card database...")
MODEL = builder.load_model()
CDB = builder.CardDB()
COMMANDERS = sorted((c for c in CDB.by_id.values() if c["can_be_commander"] and c["legal_commander"]),
                    key=lambda c: c["edhrec_rank"] or 999999)
TASTE = taste.Taste()  # data/user/taste.jsonl: swaps, votes and art picks, learned into future builds
REVS = revisions.Store()  # data/user/builds + revisions: saved decks for the My decks menu
PREFS = preferences.Memory()  # data/user/memory.json: deck reasons and craft lessons
ARTS = art.ArtIndex()  # data/arts.db from scripts/fetch_arts.py; without it the art picker asks Scryfall live
FEED = cardfeed.Feed()  # data/live: the audit's daily copy of the cards
AUDIT_CDB = None  # that copy, loaded by main(); None = the shipped cards
AUDITS = store.Store()  # data/user/audits: decks being audited
AUDIT_POOLS = collections.OrderedDict()  # (commanders, bracket) -> (cards to suggest, flavor notes), newest last
AUDIT_POOLS_LOCK = threading.Lock()
MAX_AUDIT_POOLS = 20
MAX_BODY = 2 * 1024 * 1024  # bytes of one POST body; a pasted decklist is a few KB
BUILDS = collections.OrderedDict()  # build_id -> state needed for swaps (pool, skeleton, ...)
BUILDS_LOCK = threading.Lock()
MAX_BUILDS = 30
PROGRESS = collections.OrderedDict()  # build_id -> {"stage", "message", "error"} for Design-mode jobs
PLANS = collections.OrderedDict()  # build_id -> (designmode plan, request) waiting for the player's design brief
FLAVOR = discover.FlavorIndex()  # flavor text + set families from data/arts.db, for Design mode's flavor pipeline
CARD_NAMES = sorted({c["name"] for c in CDB.by_id.values() if c.get("legal_commander")})  # pet/never suggestions
print("Ready: %d cards, %d possible commanders." % (len(CDB.by_id), len(COMMANDERS)))


# ------------------------------------------------------------------------------------------ image cache
# Scryfall's image CDN can take seconds per card on a cold fetch; cache every image on disk and warm the
# cache in the background as soon as a deck is built, so hover previews and swap dialogs are instant.
PREFETCH = concurrent.futures.ThreadPoolExecutor(max_workers=8)
cached_image = net.cached_image


def prefetch_images(urls):
    for u in urls:
        if u:
            PREFETCH.submit(lambda x=u: _quiet(cached_image, x))


def _quiet(fn, *args):
    try:
        fn(*args)
    except Exception:
        pass


# ------------------------------------------------------------------------------------------ serializers
def card_summary(c):
    return {"name": c["name"], "mana_cost": c.get("mana_cost") or "", "type_line": c.get("type_line") or "",
            "ci": c.get("color_identity") or "", "image": c.get("image"), "cmc": c.get("cmc") or 0,
            "oracle_text": c.get("oracle_text") or "", "scryfall_uri": c.get("scryfall_uri"), **card_face(c)}


def card_face(c):
    """What the new frontend prints on a card row beside its name: price and power/toughness."""
    pt = "%s/%s" % (c["power"], c["toughness"]) if c.get("power") not in (None, "") else None
    return {"price": c.get("price_usd"), "pt": pt}


def image_for(entry):
    img = entry["card"].get("image")
    if not img:
        img = (CDB.by_name.get(entry["name"].lower()) or {}).get("image")
    return img


def art_summary(p, mine):
    return {"set": p["set_code"], "set_name": p.get("set_name"), "number": p.get("collector_number"),
            "artist": p.get("artist"), "by": "you" if mine else "auto", "reasons": (p.get("reasons") or [])[:2]}


def deck_entry(e, arts=None, mine=()):
    c, p = e["card"], (arts or {}).get(e["name"])
    return {"name": e["name"], "qty": e["qty"], "slot": e["slot"], "mv": int(c.get("cmc") or 0),
            "type": roles.primary_type(c) if c.get("type_line") else "Land", "mana_cost": c.get("mana_cost") or "",
            "image": p["image"] if p else image_for(e), "art": art_summary(p, e["name"] in mine) if p else None,
            "why": e["why"], "score": e["score"],
            "game_changer": bool(c.get("game_changer")), "tag": e.get("tag", "proven"),
            "label": e.get("label") or creative.label_for(e), "lever": e.get("lever"), "replaced": e.get("replaced"),
            "vote": e.get("vote", 0),
            "jobs": e.get("jobs") or [],
            "scores": {k: e[k] for k in ("M", "T", "E", "R", "D") if k in e} or None, "purpose": e.get("purpose"),
            "self_scored": bool(e.get("self_scored")), "purpose_ok": e.get("purpose_ok"),
            "total": e.get("total"), "found_by": list(dict.fromkeys(p["name"] for p in e.get("pipelines") or [])),
            "verified": ["%s: %s" % (v["channel"].replace("_", " "), v["match"]) for v in e.get("verified") or []],
            "baggage": [b["term"] for b in e.get("baggage") or []], "world": e.get("world"), "impact": e.get("impact") or [],
            "type_line": c.get("type_line") or "", "oracle_text": c.get("oracle_text") or "", **card_face(c)}


def theme_options(info):
    opts = [{"slug": t["slug"], "label": t["name"], "detail": "%d EDHREC decks" % t["decks"], "source": "edhrec"}
            for t in info["themes"][:8]]
    norm = lambda x: re.sub(r"[^a-z0-9]", "", x.lower()).rstrip("s")  # noqa: E731
    seen = {norm(o["label"]) for o in opts}
    for m in info["mechanics"]:
        key = norm(m.split(":", 1)[1] if m.startswith("tribal:") else m)
        if key in seen or any(o["slug"] == m for o in opts):
            continue  # already offered as an EDHREC theme (e.g. "Vampires" vs "tribal:Vampire")
        seen.add(key)
        label = "%s typal" % m.split(":", 1)[1] if m.startswith("tribal:") else m.title()
        opts.append({"slug": m, "label": label, "detail": "from the commander's rules text", "source": "text"})
    return opts


def info_payload(info, arts=None, mine=()):
    main = info["edhrec_main"] or {}
    shown = {}
    for name, c in art.commanders(info):
        shown[name] = card_summary(c)
        p = (arts or {}).get(name)
        if p:
            shown[name].update(image=p["image"], art=art_summary(p, name in mine), deck_name=name)
        else:
            shown[name].update(art=None, deck_name=name)
    names = list(shown)
    return {"commander": shown[names[0]], "partner": shown[names[1]] if len(names) > 1 else None,
            "names": info["names"], "color_identity": info["color_identity"], "num_decks": info["num_decks"],
            "bracket_counts": main.get("bracket_counts") or {}, "mechanics": info["mechanics"],
            "themes": theme_options(info), "edhrec_url": "https://edhrec.com/commanders/" + info["slug"]}


def report_payload(state):
    info, skel, deck, bracket = state["info"], state["skel"], state["deck"], state["bracket"]
    prof = rules.state_profile(state)
    rep = builder.validate(CDB, MODEL, info, skel, deck, bracket, prof)
    combos = state.get("combos") or []
    if not builder.BRACKET_RULES[bracket]["two_card_combos"]:
        rep["issues"] += ["2-card combo in deck: " + " + ".join(c["cards"])
                          for c in combos if builder.banned_combo(c, bracket)]
    rep["combos"] = combos
    rep["profile"] = {k: prof[k] for k in ("label", "source", "ranges", "avg_mv")} if prof else None
    rep["rules"] = {"fixed": (state.get("rules") or {}).get("fixed", []),
                    "warnings": rules.check(CDB, MODEL, info, deck, bracket, combos, prof),
                    "bodies": rules.body_line(CDB, info, deck)}
    rep["trigger"] = engine.trigger_summary(info, deck)
    rep["web"] = web.summary(CDB, deck, info)
    rep["salt"] = salt.line(deck)
    rep["curve"] = impact.curve(skel, deck)
    rec = state.get("playtest")
    rep["playtest_line"] = (review.playtest_line(rec, stale=playtest.signature(deck) != rec.get("signature"))
                            if rec else None)
    weakest = sorted((e for e in deck if e["slot"] == "synergy" and e.get("tag", "proven") == "proven"),
                     key=lambda e: e["score"])[:10]
    rep["new_card_slots"] = [{"name": e["name"], "mv": int(e["card"].get("cmc") or 0),
                              "brief": builder.design_brief(e, info, state["theme"])} for e in weakest]
    return rep


def design_keep(state):
    """Design mode's concept cards, which Tune and the playtest never cut (pcb/reslot.design_keep)."""
    return reslot.design_keep(state)


def playtest_public(state):
    """The stored playtest record for the payload, with "stale": the deck changed since (a hand swap, a comment
    revision, Tune), so the numbers are the old deck's."""
    rec = state.get("playtest")
    if not rec:
        return None
    return dict(rec, stale=playtest.signature(state["deck"]) != rec.get("signature"))


_PLAYTEST = {}


def playtest_params():
    """simcards.params() with WotC's precons as the opponents, loaded once (about a second the first time)."""
    P = simcards.params()
    if "pods" not in _PLAYTEST:
        _PLAYTEST["pods"] = wotcdecks.pods(CDB)
    P["pod_source"] = _PLAYTEST["pods"]
    return P


def playtest_comment(rec):
    n = len(rec["swaps"])
    return "Playtested: %.0f%% -> %.0f%% of games on pace (target %.0f%%), %d swap%s" % (
        100 * rec["before"]["pass_share"], 100 * rec["after"]["pass_share"], 100 * rec["target"], n,
        "" if n == 1 else "s")


def api_playtest_replay(build_id, seed, game=None):
    """One simulated game of the deck as it is now, turn by turn (pcb/playtest.play): the same seed is the same
    game; game N (1-based) is game N of the report set C. The player can check what the sim did."""
    state = _state(build_id)
    P = playtest_params()
    try:
        seed = P["seeds"]["C"][0] + int(game) - 1 if game not in (None, "") else int(seed or 0)
    except ValueError:
        raise ValueError("The seed and the game number are whole numbers.")
    pace = playtest.pace_for(state, P)
    P.update(pace_key=pace["key"], bracket=(state.get("tuned") or {}).get("bracket") or state.get("bracket") or 2)
    lib, cmdrs = simcards.compile_deck(CDB, state["deck"], state["info"])
    g = playtest.play(lib, cmdrs, P, seed, (state.get("deck_brief") or {}).get("style") or "")
    g.pop("cards", None)
    g["opponents_modelled"] = "decks" if P.get("pod_source") else "rates"
    g["pace"] = pace
    return g


def api_playtest_cards(build_id):
    """What the simulator understood each card of the deck to do (simcards.describe), unread cards flagged."""
    state = _state(build_id)
    lib, cmdrs = simcards.compile_deck(CDB, state["deck"], state["info"])
    seen = {}
    for s in cmdrs:
        seen[s.name] = dict(simcards.describe(s), commander=True)
    for s in lib:
        if s.name not in seen:
            seen[s.name] = dict(simcards.describe(s), commander=False)
    return {"cards": list(seen.values()), "coverage": simcards.coverage(lib)}


def api_playtest(body):
    """Playtest the deck in the background (pcb/reslot.run: simulated games, holes, flavor-first swaps unless fix is
    false or the model says report only); the UI polls /api/progress. With swaps the result is a revision
    ("Playtested: ..."); without, the record is stored on the current revision (spec s.16)."""
    build_id = body["build_id"]
    state = _state(build_id)
    target = body.get("target")
    target = float(target) if target not in (None, "") else None
    if target is not None and not 0 <= target <= 1:
        raise ValueError("The target is a share of games, between 0 and 1.")
    fix = body.get("fix", True)
    fix = fix if isinstance(fix, bool) else str(fix).lower() not in ("false", "0", "no", "off")
    with state["lock"]:
        if _busy(state):
            raise ValueError("The deck is still being worked on (Claude or the playtest); try again when it's done.")
        state["playtesting"] = True
    prog = {"stage": "playtest-baseline", "message": "Playing the deck's games (simulated)", "error": None}
    with BUILDS_LOCK:
        PROGRESS[build_id] = prog

    def work():
        try:
            rec = reslot.run(CDB, MODEL, state, target=target, fix=fix, keep=design_keep(state),
                             recheck=lambda d: builder.find_combos(state["info"], d),
                             progress=lambda stage, msg: prog.update(stage=stage, message=msg), P=playtest_params())
            deck = rec.pop("deck")
            changed = bool(rec["swaps"]) and not rec["reverted"]
            with state["lock"]:
                state["playtest"] = rec
                if changed:
                    state["deck"] = deck
                    state["combos"] = builder.find_combos(state["info"], deck) or []
                    _save_rev(build_id, state, "revised", comment=playtest_comment(rec))
                    state["unsaved"] = False
                    refresh_arts(state)
                else:
                    rev = state.get("revision")
                    if rev and not state.get("unsaved"):  # the record rides on the revision the deck is
                        _save_rev(build_id, state, rev["source"], rev_id=rev["rev_id"])
            if changed:
                prefetch_images(shown_images(state))
            prog.update(stage="done", message="Done")
        finally:
            state["playtesting"] = False
    _design_job(prog, work)
    return {"build_id": build_id, "pending": True}


def design_checks(state):
    """The Design panel's code checks, recomputed against the deck as it is now: swaps and comment revisions change it
    after the build. Claude's own words (relationships, closing paths, essential statuses) are re-checked, never
    rewritten; the stored design_mode keeps the build-time record. Old builds without these checks pass through."""
    dm = state.get("design_mode")
    if state.get("mode") != "design" or not dm or "closing_paths" not in dm:
        return dm
    deck, brief, info = state["deck"], dm["identity"], state["info"]
    cmdrs = [c for c in (info.get("card"), info.get("partner")) if c]
    rels, _ = packages.verify_relationships(CDB, deck, dm.get("relationships") or [], brief, cmdrs)
    view = packages.evaluate(deck, state["pool"], brief, rels, cmdrs)
    return dict(dm, relationships=rels, packages=view["packages"], isolated=view["isolated"], on_type=view["on_type"],
                closing_paths=packages.closing_check(CDB, deck, brief, dm["closing_paths"], cmdrs),
                essentials=packages.essentials_status(deck, brief, dm.get("creative_brief") or {},
                                                      dm.get("essentials") or [], cmdrs),
                rechecked=True)


def build_payload(build_id, state):
    skel = {k: v for k, v in state["skel"].items() if k != "curve"}
    arts, mine, undo = state.get("arts") or {}, state.get("art_mine") or set(), _undoable(state)
    return {"build_id": build_id, "info": info_payload(state["info"], arts, mine), "theme": state["theme"],
            "bracket": state["bracket"], "bracket_name": builder.BRACKET_NAMES[state["bracket"]],
            "skeleton": skel, "deck": [dict(deck_entry(e, arts, mine), can_undo=e["name"] in undo)
                                       for e in state["deck"]],
            "report": report_payload(state), "pool_size": len(state["pool"]),
            "engine": state["engine"], "creativity": state["creativity"], "design": state.get("design"),
            "creativity_name": "Design mode" if state.get("mode") == "design"
            else creative.LEVELS[state["creativity"]][0],
            "mode": state.get("mode", "precon"), "design_mode": design_checks(state),
            "revision": _rev_public(state), "max_price": state.get("max_price"),
            "deck_brief": state.get("deck_brief") or deckbrief.normalize(None),
            "revise": state.get("revise"), "revising": bool(state.get("revising")), "tuned": state.get("tuned"),
            "playtest": playtest_public(state), "playtesting": bool(state.get("playtesting")),
            "decklist": builder.to_text({"info": state["info"], "deck": state["deck"]}, arts),
            "review": {k: _rel(v) for k, v in (state.get("review") or {}).items()}}


def _rel(path):
    """Path relative to the project, or as is when it can't be (Windows: another drive)."""
    try:
        return os.path.relpath(path, ROOT)
    except ValueError:
        return path


# ------------------------------------------------------------------------------------------ API
def api_search(q):
    q = (q or "").strip().lower()
    if len(q) < 2:
        return {"results": []}
    starts, contains = [], []
    for c in COMMANDERS:
        n = (c["front_name"] or c["name"]).lower()
        if n.startswith(q):
            starts.append(c)
        elif q in n:
            contains.append(c)
        if len(starts) >= 12:
            break
    return {"results": [card_summary(c) for c in (starts + contains)[:12]]}


def api_analyze(body):
    info = builder.analyze_commander(CDB, body["commander"], body.get("partner") or None)
    return info_payload(info)


def api_build(body):
    if body.get("mode") == "design":
        return start_design(body)
    bracket = int(body.get("bracket") or 2)
    theme = body.get("theme") or None
    max_price = float(body.get("max_price") or 0) or None
    brief = deckbrief.normalize(body.get("deck_brief"))
    info = builder.analyze_commander(CDB, body["commander"], body.get("partner") or None)
    builder.resolve_theme(CDB, info, theme)
    skel = builder.make_skeleton(MODEL, info, theme)
    pool = builder.candidate_pool(CDB, MODEL, info, theme, bracket, max_price)
    never, notes = deckbrief.never_names(CDB, brief)
    pool = [e for e in pool if e["name"] not in never]
    level = creative.parse_level(body.get("creativity"))
    deck = builder.fill_deck(CDB, MODEL, info, skel, pool, bracket)
    deck, combos = builder.enforce_combos(CDB, MODEL, info, skel, deck, pool, bracket)
    deck, eng, combos = builder.add_creativity(CDB, info, deck, pool, bracket, level, combos,
                                               TASTE.scoped(" + ".join(info["names"])))
    deck, pet_notes = deckbrief.force_pets(CDB, info, deck, pool, brief, bracket, max_price)
    skel["notes"] = skel["notes"] + notes + pet_notes
    deck, fixes, _, combos = rules.enforce(CDB, MODEL, info, deck, pool, bracket, max_price, never, combos=combos,
                                           recheck=lambda d: builder.find_combos(info, d),
                                           stale=any(d.get("pet") for d in deck))  # pets went in after Spellbook
    state = {"info": info, "skel": skel, "pool": pool, "deck": deck, "bracket": bracket, "theme": theme,
             "combos": combos, "engine": eng, "creativity": level, "max_price": max_price, "lock": threading.Lock(),
             "arts": {}, "art_mine": set(), "deck_brief": brief, "rules": {"fixed": fixes}}
    refresh_arts(state)
    build_id = uuid.uuid4().hex[:12]
    prefetch_images(shown_images(state))
    _store(build_id, state)
    _save_original(build_id, state, body.get("source"))
    return build_payload(build_id, state)


def _store(build_id, state):
    with BUILDS_LOCK:
        BUILDS[build_id] = state
        while len(BUILDS) > MAX_BUILDS:
            BUILDS.popitem(last=False)


def _design_job(prog, fn):
    """Run fn in a thread; a failure becomes the progress entry's error, shown in the UI."""
    def work():
        try:
            fn()
        except (claude.ClaudeError, ValueError) as e:
            prog.update(stage="error", error=str(e))
        except Exception as e:  # keep the server alive; show the error in the UI
            traceback.print_exc()
            prog.update(stage="error", error="%s: %s" % (type(e).__name__, re.sub(r"\s+", " ", str(e))[:300]))
    threading.Thread(target=work, daemon=True).start()


def brief_payload(plan, design_brief=None, error=None):
    """What the player reads before any card is picked: the design brief (the drafted one, or their last edit after a
    failed build, with the error), the direction it came from and the never-play names the editor warns about."""
    cb = plan["cbrief"]
    return {"design_brief": design_brief or plan["design_brief"], "direction": cb["direction"],
            "summary": cb["summary"], "promise": cb["promise"], "commander": plan["info"]["names"],
            "limitations": plan["limitations"], "error": error,
            "never": deckbrief.normalize(plan.get("deck_brief"))["never"]}


def start_design(body):
    """Design mode takes minutes, so it runs in threads and the UI polls /api/progress. It stops once at stage
    "brief" (call 1 is done, no card is picked yet); /api/design/continue goes on with the player's edits."""
    ok, why = designer.available()
    if not ok:
        raise ValueError("Design mode needs Claude. " + why)
    bracket = int(body.get("bracket") or 2)
    max_price = float(body.get("max_price") or 0) or None
    build_id = uuid.uuid4().hex[:12]
    prog = {"stage": "identity", "message": "Reading the commander", "error": None}
    with BUILDS_LOCK:
        PROGRESS[build_id] = prog
        while len(PROGRESS) > MAX_BUILDS:
            PROGRESS.popitem(last=False)

    def work():
        plan = designmode.prepare(CDB, MODEL, body["commander"], body.get("partner") or None, bracket, max_price,
                                  signal=body.get("signal"),
                                  memory=PREFS.prompt_block(build_id, body.get("deck_brief"), design=True),
                                  craft=PREFS.craft_block(design=True, brief=body.get("deck_brief")),
                                  deck_brief=body.get("deck_brief"), flavor=FLAVOR,
                                  progress=lambda stage, message: prog.update(stage=stage, message=message))
        with BUILDS_LOCK:
            PLANS[build_id] = (plan, body)
            while len(PLANS) > MAX_BUILDS:
                PLANS.popitem(last=False)
        prog.update(stage="brief", message="Your design brief is ready", brief=brief_payload(plan))

    _design_job(prog, work)
    return {"build_id": build_id, "pending": True}


def api_design_continue(body):
    """Build from the design brief: the player's edit (design_brief), or the drafted one when it's left out. The plan
    stays until the deck is built, so a failed build hands the edited brief back (stage "error" with "brief") and the
    player can try again without retyping."""
    build_id = body.get("build_id")
    with BUILDS_LOCK:
        got = PLANS.get(build_id)
        prog = PROGRESS.get(build_id)
        if not got or prog is None:
            raise ValueError("That design brief is unknown or expired. Please build again.")
        if prog["stage"] not in ("brief", "error"):
            raise ValueError("This deck is already being built from its brief.")
        prog.pop("brief", None)
        prog.update(stage="discovery", message="Finding candidates", error=None)
    plan, start = got
    edited = body.get("design_brief")

    def work():
        try:
            st = designmode.finish(CDB, MODEL, plan, edited, flavor=FLAVOR,
                                   progress=lambda stage, message: prog.update(stage=stage, message=message))
        except Exception as e:
            prog["brief"] = brief_payload(plan, edited, str(e))
            raise
        with BUILDS_LOCK:
            PLANS.pop(build_id, None)
        st.update(lock=threading.Lock(), arts={}, art_mine=set())
        refresh_arts(st)
        prefetch_images(shown_images(st))
        _store(build_id, st)
        _save_original(build_id, st, start.get("source"))
        prog.update(stage="done", message="Done")

    _design_job(prog, work)
    return {"build_id": build_id, "pending": True}


def api_progress(build_id):
    with BUILDS_LOCK:
        prog = PROGRESS.get(build_id)
        state = BUILDS.get(build_id)
    if prog is None:
        raise ValueError("That build is unknown or expired. Please build again.")
    if prog["stage"] == "done" and state:
        return {"stage": "done", "message": prog["message"], "build": build_payload(build_id, state)}
    return dict(prog)


def _state(build_id):
    with BUILDS_LOCK:
        state = BUILDS.get(build_id)
    if not state:
        raise ValueError("That build expired — please build again.")
    return state


def _busy(state):
    """Claude (the designer pass, a comment revision) or the playtest is working on the deck: swaps, saves, Tune,
    revisions and the designer pass wait."""
    return bool(state.get("designing") or state.get("revising") or state.get("playtesting"))


def commander_key(state):
    return " + ".join(state["info"]["names"])


def _rev_public(state):
    rev = state.get("revision")
    return dict(rev, unsaved=bool(state.get("unsaved"))) if rev else None


def _save_rev(build_id, state, source, **kw):
    """Save a revision, then (re)write its review file; the feedback form next to it is written once."""
    state["revision"] = REVS.save_revision(build_id, state, source, **kw)
    state["review"] = review.write(CDB, MODEL, state, state["revision"]["rev_id"], root=REVS.reviews)


def _save_original(build_id, state, source):
    _save_rev(build_id, state, source if source in revisions.ORIGINALS else "original")
    state["unsaved"] = False


def _stats(state, deck):
    return impact.stats(CDB, MODEL, state["info"], state["skel"], deck, state["bracket"], rules.state_profile(state))


def _alt_impact(state, old, cards):
    """{name: impact notes} for each candidate card taking `old`'s slot."""
    i = state["deck"].index(old)
    before = _stats(state, state["deck"])
    out = {}
    for c in cards:
        trial = {"name": c["name"], "qty": 1, "slot": old["slot"], "card": c, "score": 0}
        out[c["name"]] = impact.notes(before, _stats(state, state["deck"][:i] + [trial] + state["deck"][i + 1:]),
                                      state["bracket"])
    return out


def api_status():
    ok, why = designer.available()
    return {"designer": {"available": ok, "reason": why, "model": designer.MODEL, "backend": claude.backend()},
            "arts": {"indexed": ARTS.available(), "count": ARTS.count()}}


def api_design(body):
    """Second pass: Claude designs the built deck. Every change is validated; a banned combo reverts its pick."""
    state = _state(body["build_id"])
    if state.get("mode") == "design":
        raise ValueError("Design-mode decks are already designed by Claude.")
    ok, why = designer.available()
    if not ok:
        raise ValueError(why)
    with state["lock"]:
        if state.get("design"):
            return build_payload(body["build_id"], state)
        if _busy(state):
            raise ValueError("Claude is still working on this deck; try again when it's done.")
        state["designing"] = True
        try:
            out = designer.design(CDB, state, PREFS.prompt_block(body["build_id"], state.get("deck_brief")))
        except designer.DesignerError as e:
            raise ValueError(str(e))
        finally:
            state["designing"] = False
        deck = out["deck"]
        combos = builder.find_combos(state["info"], deck)
        if combos is not None and not builder.BRACKET_RULES[state["bracket"]]["two_card_combos"]:
            added = {a["add"] for a in out["applied"]}
            bad = {n for c in combos if builder.banned_combo(c, state["bracket"]) for n in c["cards"] if n in added}
            if bad:
                deck = creative.revert(deck, bad, state["pool"])
                out["rejected"] += [{"add": n, "cut": "", "reason": "completes a 2-card infinite combo"} for n in bad]
                out["applied"] = [a for a in out["applied"] if a["add"] not in bad]
                combos = builder.find_combos(state["info"], deck) or combos
        never = designer.never_set(CDB, state)  # the card-database fallback must skip them too
        prof = rules.state_profile(state)  # a tuned deck keeps its tuned counts
        if combos is not None:
            deck, fixes, _, combos = rules.enforce(CDB, MODEL, state["info"], deck, state["pool"], state["bracket"],
                                                   state.get("max_price"), never, combos=combos,
                                                   recheck=lambda d: builder.find_combos(state["info"], d), profile=prof)
        else:
            deck, fixes, _, _ = rules.enforce(CDB, MODEL, state["info"], deck, state["pool"], state["bracket"],
                                              state.get("max_price"), never, profile=prof)
        state["rules"] = {"fixed": (state.get("rules") or {}).get("fixed", []) + fixes}
        votes = {e["name"]: e["vote"] for e in state["deck"] if e.get("vote")}  # cast while Claude was working
        for e in deck:
            if e["name"] in votes:
                e["vote"] = votes[e["name"]]
        state["deck"] = deck
        if combos is None:
            state["combos"] = [c for c in state.get("combos") or [] if c["cards"]] + [builder.COMBO_CHECK_SKIPPED]
        else:
            state["combos"] = combos
        state["design"] = {k: out[k] for k in ("concept", "engine", "applied", "rejected", "usage", "cost_usd",
                                                "seconds", "cached", "model", "billing")}
        refresh_arts(state)
        rev = state.get("revision")
        if rev and rev["source"] in revisions.ORIGINALS and not state.get("unsaved"):
            # the designer pass is part of the build: the original takes its result in place
            _save_rev(body["build_id"], state, rev["source"], rev_id=rev["rev_id"])
        else:  # a retry after later revisions never rewrites them: the result is new, unsaved work
            state["unsaved"] = True
        prefetch_images(shown_images(state))
    return build_payload(body["build_id"], state)


def _design_alternatives(state, old, used):
    """Unplayed scored candidates that share the card's theme job (a role slot must keep its role), best first."""
    jobs = set(old.get("jobs") or [])

    def fits(e):
        if e["name"] in used or "total" not in e:
            return False
        if old["slot"] != "synergy" and old["slot"] not in e["roles"]:
            return False
        return bool(jobs & set(e["jobs"])) if jobs else True
    return sorted(filter(fits, state["pool"]), key=lambda e: -e["total"])[:10]


def _protected(state):
    """Names a suggested cut never touches: pets, the player's picks, forced cards and Design mode's concept cards."""
    return ({e["name"] for e in state["deck"] if e.get("pet") or e.get("forced") or e.get("tag") == "pick"}
            | set(design_keep(state)))


def _weakest(state, slot, n=3):
    """The lowest-scored cards in a slot that a swap may cut (basic lands last: they hold the colors together)."""
    safe = _protected(state)
    rows = [e for e in state["deck"] if e["slot"] == slot and e["name"] not in safe]
    return sorted(rows, key=lambda e: ("Basic" in (e["card"].get("type_line") or ""), e.get("total", e["score"])))[:n]


def _slot_for(card):
    """Where a card the player adds is counted: lands as lands, role cards by their main job, the rest as theme."""
    return "land" if roles.is_land(card) else roles.primary_role(CDB.roles(card))


def _trial_notes(state, old, card, slot):
    """Impact notes for `card` taking `old`'s place, counted in `slot`."""
    i = state["deck"].index(old)
    trial = {"name": card["name"], "qty": 1, "slot": slot, "card": card, "score": 0}
    return impact.notes(_stats(state, state["deck"]), _stats(state, state["deck"][:i] + [trial] + state["deck"][i + 1:]),
                        state["bracket"])


def _role_alternatives(state, role):
    """Cards for a job the deck is short of. Each one would take the place of the weakest theme card."""
    if role not in roles.PRIMARY_ORDER or role == "synergy":
        raise ValueError("No such job.")
    cut = next(iter(_weakest(state, "synergy", 1)), None)
    if not cut:
        raise ValueError("Every theme card is one you picked or the deck is built around, so there is nothing to cut.")
    used = {e["name"] for e in state["deck"]}
    if state.get("mode") == "design":
        fits = sorted((e for e in state["pool"] if e["name"] not in used and "total" in e and role in e["roles"]),
                      key=lambda e: -e["total"])
    else:
        fits = [e for e in state["pool"] if e["name"] not in used and e["primary"] == role]
    fits = fits[:8]
    prefetch_images([e["card"].get("image") for e in fits])
    design = state.get("mode") == "design"
    return {"for": None, "slot": role, "cut": cut["name"],
            "alternatives": [dict(card_summary(e["card"]), tag="design" if design else "proven",
                                  why=e.get("reason") if design else _alt_reason(e, "proven", state["info"]),
                                  score=e.get("total", round(e["score"], 2)),
                                  impact=_trial_notes(state, cut, e["card"], role)) for e in fits]}


def api_alternatives(body):
    state = _state(body["build_id"])
    if body.get("role"):
        return _role_alternatives(state, body["role"])
    old = next((e for e in state["deck"] if e["name"] == body["name"]), None)
    if not old:
        raise ValueError("Card not in deck.")
    used = {e["name"] for e in state["deck"]}
    want_land = old["slot"] == "land"
    if state.get("mode") == "design" and not want_land:
        alts = _design_alternatives(state, old, used)
        prefetch_images([e["card"].get("image") for e in alts])
        notes = _alt_impact(state, old, [e["card"] for e in alts])
        return {"for": old["name"], "slot": old["slot"],
                "alternatives": [dict(card_summary(e["card"]), why=e["reason"], tag="design", score=e["total"],
                                      impact=notes[e["name"]]) for e in alts]}
    fits = [e for e in state["pool"] if e["name"] not in used and (e["primary"] == "land") == want_land
            and (old["slot"] in ("synergy", "land") or e["primary"] == old["slot"])]
    alts = [(e, "proven") for e in fits[:8]]
    if old["slot"] == "synergy":  # mix in the best rules-text fits and hidden gems the score ranks low
        shown = {e["name"] for e, _ in alts}
        info = state["info"]
        eng_alts = sorted((e for e in fits if e["name"] not in shown and creative.engine_score(e) is not None),
                          key=lambda e: -creative.engine_score(e))[:3]
        shown |= {e["name"] for e in eng_alts}
        spice_alts = sorted((e for e in fits if e["name"] not in shown and creative.spice_score(e, info) is not None),
                            key=lambda e: -creative.spice_score(e, info))[:3]
        alts += [(e, "engine") for e in eng_alts] + [(e, "spice") for e in spice_alts]
    prefetch_images([e["card"].get("image") for e, _ in alts])
    notes = _alt_impact(state, old, [e["card"] for e, _ in alts])
    return {"for": old["name"], "slot": old["slot"],
            "alternatives": [dict(card_summary(e["card"]), why=_alt_reason(e, tag, state["info"]), tag=tag,
                                  score=round(e["score"], 2), impact=notes[e["name"]]) for e, tag in alts]}


def _alt_reason(e, tag, info):
    if tag == "spice":
        return creative.spice_reason(e, info)
    stats = "; ".join(e["why"])
    if e.get("levers"):
        return e["levers"][0]["reason"] + (". " + stats[0].upper() + stats[1:] if stats else "")
    return stats


def api_swap(body):
    state = _state(body["build_id"])
    if _busy(state):
        raise ValueError("The deck is still being worked on (Claude or the playtest); swap once it's done.")
    with state["lock"]:
        return _swap(body, state)


def _swap(body, state):
    idx = next((i for i, e in enumerate(state["deck"]) if e["name"] == body["old"]), None)
    new = next((e for e in state["pool"] if e["name"] == body["new"]), None)
    if idx is not None and new is None and body.get("reslot"):  # a card the player found by name
        new = _outside(state, body["new"])
    if idx is None or new is None:
        raise ValueError("Swap failed: card not found.")
    old = state["deck"][idx]
    if new["name"] in {e["name"] for e in state["deck"]}:
        raise ValueError("%s is already in the deck." % new["name"])
    lever = (new.get("levers") or [{}])[0]
    slot = _slot_for(new["card"]) if body.get("reslot") else old["slot"]  # reslot: count it by its own job
    entry = {"name": new["name"], "qty": 1, "slot": slot, "card": new["card"], "score": round(new["score"], 2),
             "why": (new.get("reason") if state.get("mode") == "design"
                     else _alt_reason(new, "proven", state["info"])) or "your pick", "tag": "pick",
             "lever": lever.get("lever"), "replaced": old["name"],
             "cut_by_hand": list(old.get("cut_by_hand") or []) + [old["name"]]}  # every cut on this slot stays cut
    entry["label"] = creative.label_for(dict(entry, tag="engine") if entry["lever"] else entry)
    entry.update({k: new[k] for k in ("jobs", "M", "T", "E", "R", "D", "total", "purpose", "pipelines", "reason") if k in new})
    before, combos_before = _stats(state, state["deck"]), state.get("combos") or []
    state["undo"] = (state.get("undo") or [])[-49:] + [
        {"add": entry["name"], "entry": old, "combos": state.get("combos"), "unsaved": bool(state.get("unsaved")),
         "rev": (state.get("revision") or {}).get("rev_id"), "tags": (old.get("tag"), body.get("tag"))}]
    state["deck"][idx] = entry
    TASTE.record_swap(" + ".join(state["info"]["names"]), old["name"], old.get("tag"), new["name"], body.get("tag"),
                      mode=state.get("mode"))
    state["combos"] = builder.find_combos(state["info"], state["deck"]) or []
    entry["impact"] = (impact.notes(before, _stats(state, state["deck"]), state["bracket"])
                       + impact.combo_notes(combos_before, state["combos"], state["bracket"]))
    state["unsaved"] = True
    refresh_arts(state)
    out = build_payload(body["build_id"], state)
    out["why"] = {"cut": old["name"], "add": new["name"], "chips": preferences.chips_for(CDB, old["card"], new["card"])}
    return out


def _why_not(state, card):
    """Why a card the player named can't go in this deck, in plain words; None when it can."""
    info, limits, cap = state["info"], builder.BRACKET_RULES[state["bracket"]], state.get("max_price")
    tags = CDB.tags.get(card["oracle_id"], set())
    if card["oracle_id"] in builder.commander_ids(info):
        return "it is your commander"
    if card["name"] in {e["name"] for e in state["deck"]}:
        return "it is already in the deck"
    if card["name"] in designer.never_set(CDB, state):
        return "it is on your never-play list"
    if not card["legal_commander"]:
        return "it isn't legal in Commander"
    if "Basic Land" in (card["type_line"] or ""):
        return "basic lands aren't added this way"
    if not set(card["color_identity"] or "") <= set(info["color_identity"]):
        return "it is outside your commander's colors"
    if card.get("reserved"):
        return "it is on the Reserved List, which this builder leaves out"
    if card["game_changer"] and limits["max_gc"] == 0:
        return "it is a Game Changer, and bracket %d allows none" % state["bracket"]
    if "mass-land-denial" in tags and not limits["mld"]:
        return "bracket %d doesn't allow mass land destruction" % state["bracket"]
    if "extra-turn" in tags and not limits["extra_turns"]:
        return "bracket %d doesn't allow extra turns" % state["bracket"]
    if cap and (card["price_usd"] or 0) > cap:
        return "it costs more than your $%g price cap" % cap
    return None if builder.card_allowed(CDB, card, info, state["bracket"], cap) else "it isn't allowed in this deck"


def _outside(state, name):
    """A pool-style entry for a card the player named that the builder never scored."""
    card = designer._lookup(CDB, name)
    if card is None:
        raise ValueError("I don't know a card called “%s”." % name)
    why = _why_not(state, card)
    if why:
        raise ValueError("%s can't go in: %s." % (card["name"], why))
    return {"name": card["name"], "card": card, "score": 0.0, "why": [], "primary": _slot_for(card)}


def api_card_search(q):
    """Any card by name, for adding one to the deck."""
    return {"results": [card_summary(CDB.by_name[n.lower()]) for n in _card_names(q, CDB)["names"][:8]
                        if n.lower() in CDB.by_name]}


def api_add_options(body):
    """A card the player wants in the deck: can it go in, where it counts, and the cards it could replace."""
    state = _state(body["build_id"])
    card = designer._lookup(CDB, body.get("name"))
    if card is None:
        raise ValueError("I don't know a card called “%s”." % body.get("name"))
    why = _why_not(state, card)
    if why:
        return {"card": card_summary(card), "refused": why, "slot": None, "cuts": []}
    slot = _slot_for(card)
    rows = _weakest(state, slot, 5 if slot in ("synergy", "land") else 3)
    if slot not in ("synergy", "land"):
        rows += _weakest(state, "synergy", 3)
    prefetch_images([image_for(e) for e in rows])
    return {"card": card_summary(card), "refused": None, "slot": slot,
            "cuts": [{"name": e["name"], "slot": e["slot"], "image": image_for(e), "why": e["why"],
                      "impact": _trial_notes(state, e, card, slot)} for e in rows]}


def _undoable(state):
    """Names in the deck whose swap can still be taken back: the card is still the player's pick for that slot and
    the card it replaced hasn't come back another way."""
    names = {e["name"]: e for e in state["deck"]}
    return {r["add"] for r in state.get("undo") or []
            if names.get(r["add"], {}).get("replaced") == r["entry"]["name"] and r["entry"]["name"] not in names}


def api_swap_undo(body):
    """Take one swap back: the card that was cut returns as it was (same slot, same reason, not marked as a pick)."""
    state = _state(body["build_id"])
    if _busy(state):
        raise ValueError("The deck is still being worked on (Claude or the playtest); undo once it's done.")
    with state["lock"]:
        if body.get("name") not in _undoable(state):
            raise ValueError("That swap can't be undone any more.")
        stack = state["undo"]
        rec = next(r for r in reversed(stack) if r["add"] == body["name"])
        idx = next(i for i, e in enumerate(state["deck"]) if e["name"] == rec["add"])
        last = rec is stack[-1]
        state["deck"][idx] = rec["entry"]
        stack.remove(rec)
        cut_tag, add_tag = rec["tags"]
        TASTE.record_swap(commander_key(state), rec["add"], add_tag, rec["entry"]["name"], cut_tag,
                          mode=state.get("mode"))  # the reverse swap: the two cancel out in the taste log
        state["combos"] = builder.find_combos(state["info"], state["deck"]) or []
        same_rev = rec["rev"] == (state.get("revision") or {}).get("rev_id")
        state["unsaved"] = rec["unsaved"] if last and same_rev and state.get("unsaved") else True
        refresh_arts(state)
        out = build_payload(body["build_id"], state)
        out["undone"] = {"cut": rec["add"], "back": rec["entry"]["name"]}
        return out


def api_vote(body):
    state = _state(body["build_id"])
    entry = next((e for e in state["deck"] if e["name"] == body["name"]), None)
    if not entry:
        raise ValueError("Card not in deck.")
    vote = 1 if int(body.get("vote") or 0) > 0 else -1
    if entry.get("vote") == vote:
        return {"name": entry["name"], "vote": vote}  # repeat click: already counted
    entry["vote"] = vote
    TASTE.record_vote(" + ".join(state["info"]["names"]), entry["name"], vote, entry.get("tag"), mode=state.get("mode"))
    return {"name": entry["name"], "vote": vote}


# ------------------------------------------------------------------------------------------ revisions
def api_revisions():
    return {"groups": REVS.list_groups()}


def api_tune(body):
    """Tuned mode: tune the deck to bracket 3 or 4 by ordered swaps (pcb/tune.py) and save it as a revision."""
    state = _state(body["build_id"])
    bracket = int(body.get("bracket") or 3)
    if bracket not in (3, 4):
        raise ValueError("Tuned mode targets bracket 3 or 4.")
    if _busy(state):
        raise ValueError("Claude is still working on this deck; tune it once it's done.")
    with state["lock"]:
        info = state["info"]
        never = designer.never_set(CDB, state)
        pool = [e for e in builder.candidate_pool(CDB, MODEL, info, state.get("theme"), bracket, state.get("max_price"))
                if e["name"] not in never]
        deck, swaps, _ = tune.tune(CDB, MODEL, info, state["deck"], bracket, state.get("max_price"), state.get("theme"),
                                   pool=pool, never=never, combos=state.get("combos"),
                                   recheck=lambda d: builder.find_combos(info, d), keep=design_keep(state))
        names = {e["name"] for e in state["pool"]}
        new = creative.annotate_pool([e for e in pool if e["name"] not in names], state["engine"])  # for alternatives
        prof = rules.profile("b%d" % bracket)
        state.update(deck=deck, bracket=bracket, pool=state["pool"] + new,
                     combos=builder.find_combos(info, deck) or [], unsaved=False,
                     tuned={"bracket": bracket, "label": prof["label"], "source": prof["source"], "swaps": swaps})
        _save_rev(body["build_id"], state, "revised", comment="Tuned to bracket %d (%s)" % (bracket, prof["label"]))
        refresh_arts(state)
        prefetch_images(shown_images(state))
        return build_payload(body["build_id"], state)


def api_revisions_save(body):
    state = _state(body["build_id"])
    if _busy(state):
        raise ValueError("The deck is still being worked on (Claude or the playtest); save once it's done.")
    with state["lock"]:
        _save_rev(body["build_id"], state, "manual")
        state["unsaved"] = False
        return build_payload(body["build_id"], state)


def api_revisions_open(body):
    st = REVS.load_revision(CDB, body.get("rev_id"))
    with BUILDS_LOCK:
        live = BUILDS.get(st["revision"]["build_id"])
    if live and _busy(live):  # replacing the state now would orphan Claude's running pass
        raise ValueError("Claude is still working on this deck; open it once it's done.")
    st.update(lock=threading.Lock(), arts={}, art_mine=set(), unsaved=False, revising=False)
    build_id = st["revision"]["build_id"]
    st["review"] = review.find(REVS.reviews, st["revision"]["rev_id"]) or \
        review.write(CDB, MODEL, st, st["revision"]["rev_id"], root=REVS.reviews)  # revisions from before reviews
    refresh_arts(st)
    prefetch_images(shown_images(st))
    _store(build_id, st)
    return build_payload(build_id, st)


def api_revisions_delete(body):
    doomed = REVS.delete_revision(body.get("rev_id"), bool(body.get("confirm")))
    with BUILDS_LOCK:
        states = list(BUILDS.values())
    for st in states:  # an open deck whose revision is gone is now unsaved work
        if (st.get("revision") or {}).get("rev_id") in doomed:
            st["revision"], st["unsaved"] = None, True
    return {"deleted": doomed}


def api_revisions_star(body):
    return {"starred": REVS.star(body.get("rev_id"))}


# ------------------------------------------------------------------------------------------ memory
def api_why(body):
    """The reason the player gave for a swap they just made."""
    state = _state(body["build_id"])
    if body.get("add") not in {e["name"] for e in state["deck"]}:
        raise ValueError("Card not in deck.")
    before = {l["key"] for l in PREFS.craft_lessons()}
    saved = PREFS.add_why(commander_key(state), body["build_id"], body.get("cut") or "", body["add"],
                          chip=body.get("chip"), text=body.get("text"))
    # a lesson that just crossed the bar is only suggested: it does nothing until the player confirms it
    return {"saved": bool(saved), "suggested": [l["text"] for l in PREFS.craft_lessons()
                                                if l["key"] not in before and l["status"] == "suggested"]}


def api_memory(build_id):
    with BUILDS_LOCK:
        state = BUILDS.get(build_id) if build_id else None
    return {"craft": PREFS.craft_lessons(), "dismissed": PREFS.dismissed_lessons(),
            "deck": PREFS.deck_reasons(build_id) if build_id else [],
            "brief": deckbrief.lines((state or {}).get("deck_brief"), with_draws=True)}


def api_memory_delete(body):
    if body.get("craft_key"):
        PREFS.dismiss(body["craft_key"])
    elif not PREFS.delete_reason(body.get("reason_id")):
        raise ValueError("That memory is already gone.")
    return {"ok": True}


def api_memory_confirm(body):
    if not PREFS.confirm(body.get("craft_key")):
        raise ValueError("Only a suggested lesson can be accepted.")
    return {"ok": True}


def api_memory_restore(body):
    PREFS.restore(body.get("craft_key"))
    return {"ok": True}


def _card_names(q, cdb):
    """Names to offer while the player types: the ones that start that way first."""
    q = (q or "").strip().lower()
    if len(q) < 3:
        return {"names": []}
    known = CARD_NAMES if cdb is CDB else sorted({c["name"] for c in cdb.by_id.values() if c["legal_commander"]})
    starts = [n for n in known if n.lower().startswith(q)]
    contains = [n for n in known if q in n.lower() and not n.lower().startswith(q)] if len(starts) < 12 else []
    return {"names": (starts + contains)[:12]}


def api_cards(q):
    return _card_names(q, CDB)


# ------------------------------------------------------------------------------------------ comment revisions
def api_revise(body):
    """Revise the deck from a comment in the background (one Claude call); the UI polls /api/progress."""
    build_id = body["build_id"]
    state = _state(build_id)
    comment = " ".join((body.get("comment") or "").split())
    if not comment:
        raise ValueError("Write a comment first: what would you change?")
    ok, why = designer.available()
    if not ok:
        raise ValueError("Revising needs Claude. " + why)
    with state["lock"]:
        if _busy(state):
            raise ValueError("The deck is still being worked on (Claude or the playtest); try again when it's done.")
        state["revising"] = True
    prog = {"stage": "revising", "message": "Revising the deck for your comment", "error": None}
    with BUILDS_LOCK:
        PROGRESS[build_id] = prog

    def work():
        try:
            memory = PREFS.prompt_block(build_id, state.get("deck_brief"), design=state.get("mode") == "design")
            earlier = (state.get("revision") or {}).get("comments") or []
            out = revise.revise(CDB, MODEL, state, comment, memory, earlier)
            with state["lock"]:
                state["deck"], state["combos"] = out["deck"], out["combos"]
                state["revise"] = {"comment": comment, "reply": out["reply"], "applied": out["applied"],
                                   "rejected": out["rejected"], "self_scored": out["self_scored"],
                                   "cached": out["call"]["cached"], "call": out["call"]}
                PREFS.add_learned(CDB, commander_key(state), build_id, out["learned"])
                _save_rev(build_id, state, "revised", comment=comment)
                state["unsaved"] = False
                refresh_arts(state)
            prefetch_images(shown_images(state))
            state["revising"] = False
            prog.update(stage="done", message="Done")
        except (claude.ClaudeError, ValueError) as e:
            state["revising"] = False
            prog.update(stage="error", error=str(e))
        except Exception as e:  # keep the server alive; show the error in the UI
            traceback.print_exc()
            state["revising"] = False
            prog.update(stage="error", error="%s: %s" % (type(e).__name__, re.sub(r"\s+", " ", str(e))[:300]))

    threading.Thread(target=work, daemon=True).start()
    return {"build_id": build_id, "pending": True}


# ------------------------------------------------------------------------------------------ card art
def refresh_arts(state, repick=False):
    """Give every card in the deck an art. Kept: the player's picks, and (unless repick) earlier auto-picks."""
    names = set(state["info"]["names"]) | {e["name"] for e in state["deck"]}
    keep = {n: p for n, p in state["arts"].items() if n in names and (not repick or n in state["art_mine"])}
    state["arts"] = art.pick_deck(ARTS, state["info"], [(e["name"], e["card"].get("oracle_id")) for e in state["deck"]],
                                  keep, TASTE)
    state["art_mine"] &= set(state["arts"])


def shown_images(state):
    arts = state["arts"]
    imgs = [arts[n]["image"] if n in arts else c.get("image") for n, c in art.commanders(state["info"])]
    return imgs + [arts[e["name"]]["image"] if e["name"] in arts else image_for(e) for e in state["deck"]]


def _oracle_for(state, name):
    for n, c in art.commanders(state["info"]):
        if n == name:
            return c["oracle_id"]
    e = next((e for e in state["deck"] if e["name"] == name), None)
    if not e:
        raise ValueError("Card not in deck.")
    return e["card"].get("oracle_id")


def _printings(oid):
    """(printings, source): the local index, else Scryfall live (cached)."""
    found = ARTS.printings(oid)
    if found:
        return found, "index"
    try:
        return art.live_printings(oid), "scryfall"
    except Exception as e:
        raise ValueError("Couldn't load this card's printings from Scryfall (%s). Run scripts/fetch_arts.py to "
                         "work offline." % re.sub(r"\s+", " ", str(e))[:120])


def api_arts(body):
    """Every artwork of one card in the deck, best fit for this deck first."""
    state, name = _state(body["build_id"]), body["name"]
    oid = _oracle_for(state, name)
    found, source = _printings(oid)
    info = state["info"]
    precon, home = ARTS.precon_arts(set(info["names"]) | {c["name"] for _, c in art.commanders(info)})
    anchor = None if name in info["names"] else state["arts"].get(info["names"][0])
    ctx = art.make_context(info, anchor, precon, home, TASTE.art_picks(), TASTE.artist_counts())
    ranked = art.rank(found, ctx, oid, name)
    cur = state["arts"].get(name)
    return {"name": name, "source": source, "indexed": ARTS.available(), "mine": name in state["art_mine"],
            "printings": [art.public(p, ranked[0]["scryfall_id"] if ranked else None,
                                     cur["scryfall_id"] if cur else None) for p in ranked]}


def api_art(body):
    """Set one card's art ({id}: a Scryfall printing id) or hand it back to the auto-pick ({reset: true})."""
    state, name = _state(body["build_id"]), body["name"]
    info = state["info"]
    with state["lock"]:
        oid = _oracle_for(state, name)
        is_face = name == info["names"][0]  # the face commander's art anchors every other auto-pick
        if body.get("reset"):
            state["art_mine"].discard(name)
            state["arts"].pop(name, None)
        else:
            p = next((x for x in _printings(oid)[0] if x["scryfall_id"] == body.get("id")), None)
            if not p:
                raise ValueError("That printing isn't one of %s's." % name)
            state["arts"][name] = p
            state["art_mine"].add(name)
            TASTE.record_art(" + ".join(info["names"]), name, p)
        refresh_arts(state, repick=is_face)
        prefetch_images(shown_images(state))
        return build_payload(body["build_id"], state)


# ------------------------------------------------------------------------------------------ audit mode
# Code only (pcb/audit). Every change answers with the whole page, worked out again from the cards.
# It reads its own daily copy of the cards (pcb/cardfeed.py); the rest of the app keeps the cards it was tuned on.
def audit_cards():
    return AUDIT_CDB or CDB


def load_fresh_cards():
    """Switch the audit to the newest cards on disk. Runs at start and after every update."""
    global AUDIT_CDB
    fresh = FEED.open()
    AUDIT_CDB = fresh if fresh.live else None
    AUDIT_POOLS.clear()


def card_data():
    s = FEED.status()
    live = audit_cards().live
    return {"from": (s["cards_from"] or "")[:10] if live else cardfeed.SHIPPED, "error": s["error"],
            "differs": cardfeed.differs(audit_cards().by_id.values()) if live else None}


def api_audit_cards(q):
    return _card_names(q, audit_cards())


def _audit_page(state, audit=None):
    audit = audit or session.check(audit_cards(), state)
    known = tags.Overrides(tags.OVERRIDES_PATH)
    out = audit_page.payload(audit, state.get("tests"))
    for c in audit.deck.commanders + [e.card for e in audit.deck.entries]:
        out["cards"][c["name"]]["answers"] = known.get(c["oracle_id"])
    prefetch_images([c["image"] for c in out["cards"].values()] +
                    [(c["image"] or "").replace("/normal/", "/art_crop/") for c in out["cards"].values()])
    return dict(out, id=state["id"], name=state["name"], can_undo=bool(state["history"]), updated=state["updated"],
                card_data=card_data(), changes=[h["change"] for h in state["history"]], decklist=session.decklist(audit_cards(), state))


def _audit_combos(state):
    d = session.deck(audit_cards(), state)
    info = {"card": d.commanders[0], "partner": d.commanders[1] if len(d.commanders) > 1 else None}
    state["combos"] = builder.find_combos(info, [{"name": e.card["name"], "card": e.card} for e in d.entries], retries=1)


def _audit_change(body, fn, combos=False):
    """Load, change, check, save: one at a time per deck. Nothing is saved when fn or the audit refuses."""
    audit_id = body.get("id")
    state = AUDITS.load(audit_id)
    with AUDITS.lock(audit_id):
        state = AUDITS.load(audit_id)
        fn(state)
        if combos:
            _audit_combos(state)
        audit = session.check(audit_cards(), state)
        AUDITS.save(state)
    return _audit_page(state, audit)


def api_audit_start(body):
    chosen = session.settings(body)
    name, text = imports.read(body.get("text"))
    state = session.start(audit_cards(), text, (body.get("commander") or "").strip() or None, chosen, name)
    _audit_combos(state)
    audit = session.check(audit_cards(), state)
    return _audit_page(AUDITS.new(state), audit)


def api_audit_open(body):
    state = AUDITS.load(body.get("id"))
    if state["combos"] is None:  # Spellbook didn't answer last time
        return _audit_change(body, lambda s: None, combos=True)
    return _audit_page(state)


def api_audits():
    out = []
    for s in AUDITS.list():
        lead = [audit_cards().by_id.get(i) for i in s["commanders"]]
        if all(lead):
            out.append({"id": s["id"], "name": s["name"], "commander": " and ".join(c["name"] for c in lead),
                        "image": lead[0].get("image"), "bracket": s["settings"]["bracket"], "updated": s["updated"],
                        "changes": len(s["history"])})
    return {"audits": out}


def api_audit_delete(body):
    AUDITS.delete(body.get("id"))
    return api_audits()


def api_audit_swap(body):
    return _audit_change(body, lambda s: session.change(audit_cards(), s, body.get("cut"), body.get("add")), combos=True)


def api_audit_undo(body):
    return _audit_change(body, session.undo, combos=True)


def api_audit_line(body):
    return _audit_change(body, lambda s: session.settle_line(audit_cards(), s, body.get("line"), body.get("name")), combos=True)


def api_audit_settings(body):
    return _audit_change(body, lambda s: s.update(settings=session.settings(body)))


def api_audit_keep(body):
    key, reason = body.get("key"), (body.get("reason") or "")[:200]

    def fn(state):
        state["accepted"].pop(key, None)
        if body.get("keep", True):
            kept = session.check(audit_cards(), state, {key: reason}).kept[key]
            state["accepted"][key] = {"value": kept.value, "reason": kept.reason}
    return _audit_change(body, fn)


def api_audit_tag(body):
    """The player's answer about one card: yes, no, or take the answer back. Kept for every deck."""
    card = names.lookup(audit_cards(), body.get("card") or "")
    if not card:
        raise ValueError("I don't know that card.")
    AUDITS.load(body.get("id"))  # an answer from a page whose audit is gone isn't saved
    with AUDITS.lock("card answers"):
        tags.Overrides(tags.OVERRIDES_PATH).set(card, body.get("key"), body.get("value"))
    return _audit_change(body, lambda s: None)


def _audit_pool(where, deck):
    """The cards to suggest for these commanders at this bracket: built once, the 20 most recent kept. Two requests
    for a new commander may both build it (the lock is never held while building); the result is the same."""
    with AUDIT_POOLS_LOCK:
        hit = AUDIT_POOLS.get(where)
        if hit:
            AUDIT_POOLS.move_to_end(where)
            return hit
    made = (fixes.commander_pool(audit_cards(), MODEL, deck, where[1]), fixes.flavor_notes(audit_cards(), deck))
    with AUDIT_POOLS_LOCK:
        AUDIT_POOLS[where] = made
        AUDIT_POOLS.move_to_end(where)
        while len(AUDIT_POOLS) > MAX_AUDIT_POOLS:
            AUDIT_POOLS.popitem(last=False)
    return made


def api_audit_test(body):
    return _audit_change(body, lambda s: session.note_test(s, body.get("key"), body.get("result"), body.get("note")))


def api_audit_ideas(body):
    """Swap ideas for a finding (key) or a card, or what one typed card (add) would do."""
    state = AUDITS.load(body.get("id"))
    audit = session.check(audit_cards(), state)
    d = audit.deck
    where = (tuple(state["commanders"]), state["settings"]["bracket"])
    pool, flavor = _audit_pool(where, d)
    bench = fixes.Bench(audit_cards(), audit, pool, state["combos"], tags.Overrides(tags.OVERRIDES_PATH), flavor,
                        find_combos=lambda info, deck: builder.find_combos(info, deck, retries=1))
    if body.get("add"):
        card = names.lookup(audit_cards(), body["add"])
        if not card:
            close = names.suggest(audit_cards(), body["add"])
            raise ValueError("I don't know a card called %s.%s"
                             % (body["add"], " Did you mean %s?" % " or ".join(close) if close else ""))
        ideas = [bench.change(body.get("card"), card)]
    elif body.get("card"):
        ideas = bench.for_card(body["card"])
    else:
        if body.get("key") not in {m.key for m in audit.metrics}:
            raise ValueError("That number isn't part of this audit.")
        ideas = bench.for_finding(body["key"])
    for i in ideas:
        i["add_card"] = card_summary(audit_cards().by_name[i["add"].lower()]) if i["add"] else None
    prefetch_images([i["add_card"]["image"] for i in ideas if i["add_card"]])
    return {"ideas": ideas}


def api_audit_report(body):
    return {"text": report.render(session.check(audit_cards(), AUDITS.load(body.get("id"))))}


ROUTES_POST = {"/api/analyze": api_analyze, "/api/build": api_build, "/api/design": api_design,
               "/api/design/continue": api_design_continue, "/api/tune": api_tune,
               "/api/alternatives": api_alternatives, "/api/swap": api_swap, "/api/vote": api_vote,
               "/api/swap/undo": api_swap_undo, "/api/add/options": api_add_options,
               "/api/arts": api_arts, "/api/art": api_art,
               "/api/revisions/save": api_revisions_save, "/api/revisions/open": api_revisions_open,
               "/api/revisions/delete": api_revisions_delete, "/api/revisions/star": api_revisions_star,
               "/api/why": api_why, "/api/memory/delete": api_memory_delete, "/api/revise": api_revise,
               "/api/playtest": api_playtest,
               "/api/memory/confirm": api_memory_confirm, "/api/memory/restore": api_memory_restore,
               "/api/audit/start": api_audit_start, "/api/audit/open": api_audit_open, "/api/audit/swap": api_audit_swap,
               "/api/audit/undo": api_audit_undo, "/api/audit/line": api_audit_line, "/api/audit/keep": api_audit_keep,
               "/api/audit/settings": api_audit_settings, "/api/audit/tag": api_audit_tag, "/api/audit/test": api_audit_test,
               "/api/audit/ideas": api_audit_ideas, "/api/audit/report": api_audit_report,
               "/api/audit/delete": api_audit_delete}


def inside(root, path):
    """True when path is root or under it. A prefix test would let web_backup/ pass for web/."""
    try:
        return os.path.commonpath([root, path]) == root
    except ValueError:  # another drive on Windows
        return False


class Handler(BaseHTTPRequestHandler):
    timeout = 60  # seconds a client may sit silent on the socket before its thread is freed

    def log_message(self, fmt, *args):
        if "/api/" in str(args[0] if args else ""):  # error logs pass an HTTPStatus here, not the request line
            print("  " + fmt % args)

    def _send(self, code, payload, ctype="application/json", cache="no-store"):
        data = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        try:
            self._get()
        except ValueError as e:
            self._send(400, {"error": str(e)})
        except Exception as e:  # keep the server alive, show the error in the UI
            traceback.print_exc()
            self._send(500, {"error": "%s: %s" % (type(e).__name__, re.sub(r"\s+", " ", str(e))[:300])})

    def _get(self):
        url = urlparse(self.path)
        if url.path == "/api/status":
            return self._send(200, api_status())
        if url.path == "/api/revisions":
            return self._send(200, api_revisions())
        if url.path == "/api/audit/cards":
            return self._send(200, api_audit_cards(parse_qs(url.query).get("q", [""])[0]))
        if url.path == "/api/audits":
            return self._send(200, api_audits())
        if url.path == "/api/memory":
            return self._send(200, api_memory(parse_qs(url.query).get("build_id", [""])[0]))
        if url.path == "/api/cards":
            return self._send(200, api_cards(parse_qs(url.query).get("q", [""])[0]))
        if url.path == "/api/cardsearch":
            return self._send(200, api_card_search(parse_qs(url.query).get("q", [""])[0]))
        if url.path == "/api/search":
            return self._send(200, api_search(parse_qs(url.query).get("q", [""])[0]))
        if url.path == "/api/progress":
            try:
                return self._send(200, api_progress(parse_qs(url.query).get("build_id", [""])[0]))
            except ValueError as e:
                return self._send(400, {"error": str(e)})
        if url.path == "/api/playtest/replay":
            q = parse_qs(url.query)
            return self._send(200, api_playtest_replay(q.get("build_id", [""])[0], q.get("seed", ["0"])[0],
                                                       q.get("game", [None])[0]))
        if url.path == "/api/playtest/cards":
            return self._send(200, api_playtest_cards(parse_qs(url.query).get("build_id", [""])[0]))
        if url.path == "/img":
            try:
                data = cached_image(parse_qs(url.query).get("u", [""])[0])
            except Exception as e:
                return self._send(404, {"error": str(e)})
            return self._send(200, data, "image/jpeg", cache="public, max-age=604800, immutable")
        path = "index.html" if url.path in ("/", "") else url.path.lstrip("/")
        full = os.path.normpath(os.path.join(WEB, path))
        if not inside(WEB, full) or not os.path.isfile(full):
            return self._send(404, {"error": "not found"})
        with open(full, "rb") as f:
            self._send(200, f.read(), MIME.get(os.path.splitext(full)[1], "application/octet-stream"))

    def _body(self):
        """The POST body as JSON, or None after answering 400 / 413 (the connection is closed: the rest of an
        oversized or unmeasured body is never read)."""
        raw = self.headers.get("Content-Length")
        try:
            size = int(raw) if raw not in (None, "") else 0
        except ValueError:
            size = -1
        if size < 0 or self.headers.get("Transfer-Encoding"):
            self.close_connection = True
            self._send(400, {"error": "The request needs a valid Content-Length."})
            return None
        if size > MAX_BODY:
            self.close_connection = True
            self._send(413, {"error": "That's too much to send at once (the limit is %d MB)." % (MAX_BODY >> 20)})
            return None
        try:
            body = json.loads(self.rfile.read(size) or b"{}")
        except ValueError:  # bad JSON or bad UTF-8
            self._send(400, {"error": "The request isn't valid JSON."})
            return None
        if not isinstance(body, dict):
            self._send(400, {"error": "The request must be a JSON object."})
            return None
        return body

    def do_POST(self):
        fn = ROUTES_POST.get(urlparse(self.path).path)
        if not fn:
            self.close_connection = True  # the body is left unread
            return self._send(404, {"error": "not found"})
        body = self._body()
        if body is None:
            return
        try:
            self._send(200, fn(body))
        except ValueError as e:
            self._send(400, {"error": str(e)})
        except Exception as e:  # keep the server alive, show the error in the UI
            traceback.print_exc()
            self._send(500, {"error": "%s: %s" % (type(e).__name__, re.sub(r"\s+", " ", str(e))[:300])})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8000)))
    ap.add_argument("--host", default="127.0.0.1")
    a = ap.parse_args()
    try:
        srv = ThreadingHTTPServer((a.host, a.port), Handler)
    except OSError as e:
        if e.errno in (48, 98):  # EADDRINUSE on macOS / Linux
            raise SystemExit("Port %d is already in use, so Precon Builder is probably already running at "
                             "http://localhost:%d\nStop that copy (Ctrl-C in its terminal) or run another one "
                             "with: python3 app.py --port %d" % (a.port, a.port, a.port + 1))
        raise
    load_fresh_cards()
    FEED.watch(load_fresh_cards)
    print("Precon Builder running at http://%s:%d" % ("localhost" if a.host == "127.0.0.1" else a.host, a.port))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
