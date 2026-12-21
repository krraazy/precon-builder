#!/usr/bin/env python3
"""One Shot: the app server.

    python3 app.py            # the API on http://localhost:8000
    python3 app.py --port 9000

Standard library only. Serves the JSON API for the audit and for decks built by hand, card images through /img, and
the built frontend from frontend/dist when it exists (in development the frontend runs on Vite, which proxies /api
and /img here). The AI deck-building suite that used to live here is kept in ideas/precon-suite/.
"""
import argparse
import collections
import concurrent.futures
import json
import os
import re
import smtplib
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from pcb import accounts, cardfeed, decks, gamefacts, net, pool, printings
from pcb.audit import fixes, imports, names, page as audit_page, report, session, store, tags

ROOT = os.path.dirname(os.path.abspath(__file__))


def load_env(path=os.path.join(ROOT, ".env")):
    """Settings from a `.env` file beside app.py (gitignored): ONESHOT_NAME=value lines, such as the mail service's
    sign-in. What the environment already sets wins."""
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        return
    for line in lines:
        name, eq, value = line.partition("=")
        name, value = name.strip().removeprefix("export ").strip(), value.strip()
        if eq and name.startswith("ONESHOT_") and not line.lstrip().startswith("#"):
            if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            os.environ.setdefault(name, value)


load_env()
WEB = os.path.join(ROOT, "frontend", "dist")  # made by `npm run build` in frontend/
MIME = {".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "application/javascript",
        ".svg": "image/svg+xml", ".png": "image/png", ".ico": "image/x-icon", ".woff2": "font/woff2",
        ".jpg": "image/jpeg", ".json": "application/json"}

NO_FRONTEND = ("<!doctype html><meta charset=utf-8><title>One Shot</title><body style='font:16px system-ui;margin:3em'>"
               "<h1>One Shot is running</h1><p>This is the app server. For the screens, run <code>npm install</code> and "
               "<code>npm run dev</code> in <code>frontend/</code> and open the address it prints, or run "
               "<code>npm run build</code> there and reload this page.</p>")

print("Loading card database...")
MODEL = pool.load_model()
CDB = pool.CardDB()
COMMANDERS = sorted((c for c in CDB.by_id.values() if c["can_be_commander"] and c["legal_commander"]),
                    key=lambda c: c["edhrec_rank"] or 999999)
FEED = cardfeed.Feed()  # data/live: the daily copy of the cards
AUDIT_CDB = None  # that copy, loaded by main(); None = the shipped cards
AUDITS = store.Store()  # data/user/audits: decks being audited
DECKS = decks.Store()  # data/user/decks: decks built by hand
AUDIT_POOLS = collections.OrderedDict()  # (commanders, bracket) -> (cards to suggest, flavor notes), newest last
AUDIT_POOLS_LOCK = threading.Lock()
MAX_AUDIT_POOLS = 20
MAX_BODY = 2 * 1024 * 1024  # bytes of one POST body; a pasted decklist is a few KB
CARD_NAMES = sorted({c["name"] for c in CDB.by_id.values() if c.get("legal_commander")})
print("Ready: %d cards, %d possible commanders." % (len(CDB.by_id), len(COMMANDERS)))

# ------------------------------------------------------------------------------------------ who is asking
ACCOUNTS = accounts.Accounts()  # data/user/accounts.db: accounts, guests, game logs, the waitlist
MAIL = accounts.Mail()  # sends the sign-in link (set up with ONESHOT_SMTP_* in the environment)
PUBLIC = False  # True once main() serves other people: then everything saved belongs to an account or a guest
SITE = os.environ.get("ONESHOT_URL", "").rstrip("/")  # the app's own address, for the link in the sign-in email
COOKIE = "one_shot"
SWAPS_A_LINE = 4  # swap ideas shown for one audit line on Game Logs
MAX_REVIEWED = 8  # audits worked out again for one Game Logs > By deck page
MAX_SAVED = 300  # decks, and audits, one person can keep on a public server
REQ = threading.local()  # the request this thread is answering: user, secret, place, origin, cookie (to set)


def me(make=False):
    """Whose things this request reads and writes: the signed-in account, the guest, or "local" on a one-person
    machine. A visitor to a public server who has saved nothing yet is nobody (None) until `make` gives them a guest
    id, kept in a cookie."""
    user = getattr(REQ, "user", None)
    if user:
        return user["id"]
    if not PUBLIC:
        return accounts.LOCAL
    if make and getattr(REQ, "place", None):
        uid, REQ.cookie = ACCOUNTS.guest(REQ.place)
        REQ.user = {"id": uid, "email": None}
        return uid
    if make:
        raise ValueError("That can't be saved from here.")
    return None


def _mine(store_, item_id):
    """Loads a saved deck or audit for its owner. Somebody else's reads as gone: ids aren't secrets."""
    state = store_.load(item_id)
    if state.get("owner", accounts.LOCAL) != me():
        raise ValueError("That %s was deleted." % store_.noun)
    return state


def _list(store_):
    owner = me()
    return store_.list(owner) if owner else []


def _new(store_, state):
    owner = me(make=True)
    if PUBLIC and len(store_.list(owner)) >= MAX_SAVED:
        raise ValueError("You have %d saved %ss, which is the most One Shot keeps. Delete one you no longer need."
                         % (MAX_SAVED, store_.noun))
    return store_.new(state, owner)


def _known(owner=None):
    """The card answers of one person (their own file; the old shared file on a one-person machine)."""
    return tags.Overrides(tags.overrides_path(owner or me() or accounts.LOCAL))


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



def api_status():
    return {"cards": card_data()}


def api_card_search(q):
    """Any card by name, for adding one to a deck."""
    cdb = audit_cards()
    return {"results": [card_summary(cdb.by_name[n.lower()]) for n in _card_names(q, cdb)["names"][:12]
                        if n.lower() in cdb.by_name]}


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



# ------------------------------------------------------------------------------------------ audit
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
    known = _known(state.get("owner"))
    audit = audit or session.check(audit_cards(), state, known=known)
    out = audit_page.payload(audit, state.get("tests"))
    cards = audit.deck.commanders + [e.card for e in audit.deck.entries]
    art = printings.picked([(c, session.printing(state, c)) for c in cards])  # the printings the pasted list named
    for c in cards:
        out["cards"][c["name"]]["answers"] = known.get(c["oracle_id"])
        if c["name"] in art:
            out["cards"][c["name"]].update(art[c["name"]])
    prefetch_images([c["image"] for c in out["cards"].values()] +
                    [net.art_image(c["image"]) for c in out["cards"].values()])
    return dict(out, id=state["id"], name=state["name"], can_undo=bool(state["history"]), updated=state["updated"],
                card_data=card_data(), changes=[h["change"] for h in state["history"]], decklist=session.decklist(audit_cards(), state))


def _audit_combos(state):
    d = session.deck(audit_cards(), state)
    info = {"card": d.commanders[0], "partner": d.commanders[1] if len(d.commanders) > 1 else None}
    state["combos"] = pool.find_combos(info, [{"name": e.card["name"], "card": e.card} for e in d.entries], retries=1)


def _audit_change(body, fn, combos=False):
    """Load, change, check, save: one at a time per deck. Nothing is saved when fn or the audit refuses."""
    audit_id = body.get("id")
    state = _mine(AUDITS, audit_id)
    with AUDITS.lock(audit_id):
        state = _mine(AUDITS, audit_id)
        fn(state)
        if combos:
            _audit_combos(state)
        audit = session.check(audit_cards(), state, known=_known(state.get("owner")))
        AUDITS.save(state)
    return _audit_page(state, audit)


def api_audit_start(body):
    chosen = session.settings(body)
    name, text = imports.read(body.get("text"))
    state = session.start(audit_cards(), text, (body.get("commander") or "").strip() or None, chosen, name)
    _audit_combos(state)
    audit = session.check(audit_cards(), state, known=_known(me(make=True)))
    return _audit_page(_new(AUDITS, state), audit)


def api_audit_open(body):
    state = _mine(AUDITS, body.get("id"))
    if state["combos"] is None:  # Spellbook didn't answer last time
        return _audit_change(body, lambda s: None, combos=True)
    return _audit_page(state)


def api_audits():
    out = []
    for s in _list(AUDITS):
        lead = [audit_cards().by_id.get(i) for i in s["commanders"]]
        if all(lead):
            art = printings.images([(lead[0], session.printing(s, lead[0]))], fetch=False)
            out.append({"id": s["id"], "name": s["name"], "commander": " and ".join(c["name"] for c in lead),
                        "image": art.get(lead[0]["name"]) or lead[0].get("image"), "bracket": s["settings"]["bracket"],
                        "updated": s["updated"], "changes": len(s["history"])})
    return {"audits": out}


def api_audit_delete(body):
    _mine(AUDITS, body.get("id"))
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
            kept = session.check(audit_cards(), state, {key: reason}, known=_known(state.get("owner"))).kept[key]
            state["accepted"][key] = {"value": kept.value, "reason": kept.reason}
    return _audit_change(body, fn)


def api_audit_tag(body):
    """The player's answer about one card: yes, no, or take the answer back. Kept for every deck of theirs."""
    card = names.lookup(audit_cards(), body.get("card") or "")
    if not card:
        raise ValueError("I don't know that card.")
    owner = _mine(AUDITS, body.get("id")).get("owner")  # an answer from a page whose audit is gone isn't saved
    with AUDITS.lock("card answers"):
        _known(owner).set(card, body.get("key"), body.get("value"))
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


def _bench(state):
    """One audit worked out again, and the bench that tries swaps on it: ideas come from the commander's EDHREC pages
    and the most played cards in its colors, counted by the audit's own reading of each card (its text, Scryfall's
    community tags, the player's answers). No AI picks or ranks a card."""
    known = _known(state.get("owner"))
    audit = session.check(audit_cards(), state, known=known)
    where = (tuple(state["commanders"]), state["settings"]["bracket"])
    cards, flavor = _audit_pool(where, audit.deck)
    return audit, fixes.Bench(audit_cards(), audit, cards, state["combos"], known, flavor,
                              find_combos=lambda info, deck: pool.find_combos(info, deck, retries=1))


def _shown(ideas):
    for i in ideas:
        i["add_card"] = card_summary(audit_cards().by_name[i["add"].lower()]) if i["add"] else None
    prefetch_images([i["add_card"]["image"] for i in ideas if i["add_card"]])
    return ideas


def api_audit_ideas(body):
    """Swap ideas for a finding (key) or a card, or what one typed card (add) would do."""
    audit, bench = _bench(_mine(AUDITS, body.get("id")))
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
    return {"ideas": _shown(ideas)}


def api_audit_report(body):
    state = _mine(AUDITS, body.get("id"))
    return {"text": report.render(session.check(audit_cards(), state, known=_known(state.get("owner"))))}


# ------------------------------------------------------------------------------------------ decks built by hand
def _deck_page(state):
    out = decks.page(audit_cards(), state, printings.picked(decks.chosen(audit_cards(), state)))
    prefetch_images([c["image"] for c in out["cards"] + out["commanders"]])
    return out


def _deck_change(body, fn, undoable=True):
    """Load, change, save: one at a time per deck. Nothing is saved when fn refuses."""
    deck_id = body.get("id")
    _mine(DECKS, deck_id)  # a bad, deleted or somebody else's id is refused before a lock is made for it
    with DECKS.lock(deck_id):
        state = _mine(DECKS, deck_id)
        before = decks.snapshot(state)
        fn(state)
        if undoable:
            decks.remember(state, before)
        return _deck_page(DECKS.save(state))


def api_decks():
    cdb = audit_cards()
    return {"decks": [decks.summary(cdb, s, printings.picked(decks.chosen(cdb, s, lead_only=True), fetch=False))
                      for s in _list(DECKS)]}


def api_deck_new(body):
    lead = [n for n in (body.get("commander"), body.get("partner")) if n]
    return _deck_page(_new(DECKS, decks.new(audit_cards(), body.get("name"), lead, body.get("text"))))


def api_deck_open(body):
    return _deck_page(_mine(DECKS, body.get("id")))


def api_deck_add(body):
    return _deck_change(body, lambda s: decks.add(audit_cards(), s, body.get("name"), body.get("qty", 1), body.get("tags"),
                                                  body.get("board") or "deck"))


def api_deck_move(body):
    return _deck_change(body, lambda s: decks.move(s, body.get("name"), body.get("to")))


def api_deck_undo(body):
    return _deck_change(body, decks.undo if not body.get("redo") else decks.redo, undoable=False)


def api_deck_printing(body):
    """The art the player picked for one card: {set, number}, or nothing for the usual art."""
    chosen = {"set": body.get("set"), "number": body.get("number")} if body.get("set") else None
    return _deck_change(body, lambda s: decks.set_printing(audit_cards(), s, body.get("name"), chosen))


def api_deck_printings(body):
    """Every printing of one card, newest first, for the art picker. One request to Scryfall, kept 30 days."""
    _mine(DECKS, body.get("id"))
    card = names.lookup(audit_cards(), body.get("name") or "")
    if not card:
        raise ValueError("I don't know that card.")
    found = printings.of(card)
    prefetch_images([p["image"] for p in found[:24]])
    return {"name": card["name"], "printings": found}


def api_deck_qty(body):
    return _deck_change(body, lambda s: decks.set_qty(s, body.get("name"), body.get("qty")))


def api_deck_tags(body):
    return _deck_change(body, lambda s: decks.set_tags(s, body.get("name"), body.get("tags")))


def api_deck_rename(body):
    return _deck_change(body, lambda s: decks.rename(s, body.get("name")))


def api_deck_commander(body):
    return _deck_change(body, lambda s: decks.set_commanders(audit_cards(), s, body.get("names")))


def api_deck_import(body):
    """Add a pasted list to a deck that exists."""
    def fn(state):
        _, read = decks.read(audit_cards(), body.get("text"), lead=False)
        decks.merge(audit_cards(), state, read)
    return _deck_change(body, fn)


def api_deck_line(body):
    return _deck_change(body, lambda s: decks.settle(audit_cards(), s, body.get("line"), body.get("name")))


def api_deck_delete(body):
    _mine(DECKS, body.get("id"))
    DECKS.delete(body.get("id"))
    return api_decks()


# ------------------------------------------------------------------------------------------ accounts
def api_me():
    """Who the page is talking to. `mail` is whether a sign-in link can be had here at all."""
    user = getattr(REQ, "user", None)
    return {"account": {"email": user["email"]} if user and user["email"] else None,
            "guest": bool(user and not user["email"]), "public": PUBLIC,
            "mail": MAIL.ready and bool(_site()) or not PUBLIC, "waiting": ACCOUNTS.waiting(user["id"]) if user else None}


def _site():
    """The address the sign-in link points at. A public server must be told its own (ONESHOT_URL): what the request
    claims can't be trusted there."""
    if SITE or PUBLIC:
        return SITE
    return getattr(REQ, "origin", None) or "http://localhost:8000"


def api_auth_link(body):
    """Emails a sign-in link. On a one-person machine with no mail set up, the link is handed straight back."""
    email, site = accounts.clean_email(body.get("email")), _site()
    if PUBLIC and not (MAIL.ready and site):
        raise ValueError("Signing in isn't set up on this server yet. Everything still works without an account.")
    url = "%s/#signin=%s" % (site, ACCOUNTS.link(email, getattr(REQ, "place", None)))
    if not MAIL.ready:
        print("  Sign-in link for %s: %s" % (email, url))
        return {"sent": False, "link": url}
    try:
        MAIL.send(email, url)
    except (smtplib.SMTPException, OSError) as e:
        print("  The sign-in email failed: %s: %s" % (type(e).__name__, e))
        raise ValueError("The sign-in email couldn't be sent. Try again in a minute.")
    return {"sent": True}


def _move_answers(old, new):
    """The card answers given before signing in join the account's. Where both answered, the account's stands."""
    src = tags.overrides_path(old)
    if not os.path.exists(src):
        return
    with AUDITS.lock("card answers"):
        theirs, mine = tags.Overrides(src), tags.Overrides(tags.overrides_path(new))
        for oracle_id, entry in theirs.data.items():
            kept = mine.data.setdefault(oracle_id, {"name": entry.get("name"), "tags": {}})
            kept["tags"] = dict(entry.get("tags") or {}, **kept["tags"])
        os.makedirs(os.path.dirname(mine.path), exist_ok=True)
        net.write_atomic(mine.path, json.dumps(mine.data, indent=1, ensure_ascii=False).encode())
        if old != accounts.LOCAL:
            os.remove(src)


def api_auth_verify(body):
    """The sign-in link was opened. What this browser saved as a guest moves into the account; on a one-person
    machine, so does everything saved there before anyone signed in."""
    was = getattr(REQ, "user", None)
    user, REQ.cookie, moved = ACCOUNTS.redeem(body.get("token"), was["id"] if was else None)
    for old in [moved] + ([] if PUBLIC else [accounts.LOCAL]):
        if old:
            AUDITS.reown(old, user)
            DECKS.reown(old, user)
            _move_answers(old, user)
    if not PUBLIC:
        ACCOUNTS.adopt(user)
    REQ.user = ACCOUNTS.user(REQ.cookie)
    return api_me()


def api_auth_signout(body):
    ACCOUNTS.sign_out(getattr(REQ, "secret", None))
    REQ.user, REQ.cookie = None, ""
    return api_me()


def api_auth_delete(body):
    """Deletes the account and everything saved under it. The player types their email to mean it."""
    user = getattr(REQ, "user", None)
    if not user or not user["email"]:
        raise ValueError("Sign in first: there is no account to delete.")
    if (body.get("confirm") or "").strip().lower() != user["email"]:
        raise ValueError("Type your email address exactly to delete the account.")
    for store_ in (AUDITS, DECKS):
        for state in store_.list(user["id"]):
            store_.delete(state["id"])
    try:
        os.remove(tags.overrides_path(user["id"]))
    except FileNotFoundError:
        pass
    ACCOUNTS.delete(user["id"])
    REQ.user, REQ.cookie = None, ""
    return api_me()


# ------------------------------------------------------------------------------------------ game logs
def api_games():
    return {"games": ACCOUNTS.games(me())}


def api_game_save(body):
    """The playtest table sends a game's log again and again as it grows: the newest copy is the one kept."""
    return {"game": ACCOUNTS.save_game(me(make=True), body.get("game"))}


def api_game_open(body):
    """One saved game with what the app counted from it, and for each seat the review: what this game showed, how
    often the same came up in that deck's last games, and the lines of the player's own audit beside it."""
    game = ACCOUNTS.game(me(), body.get("id"))
    facts = gamefacts.read(game)
    decks_ = {d["deck"]: d for d in _reviewed()} if facts["counted"] else {}
    for seat in facts["seats"]:
        deck = decks_.get(seat["deck"])
        seat["review"] = [dict(c, shown=True) for c in deck["counters"] if seat["flags"].get(c["key"])] if deck else []
        seat["audit"], seat["saved"] = (deck["audit"], deck["saved"]) if deck else (None, None)
    return {"game": dict(game, facts=facts)}


def _same(a, b):
    return bool(a) and a.strip().casefold() == (b or "").strip().casefold()


def _reviewed():
    """Game Logs > By deck: what the player's logs show for each deck, counted (pcb/gamefacts.py), each counter beside
    the lines of the audit the player last ran on that deck. A deck is known by its name, or by its commander. Nothing
    is graded and nothing here audits a deck the player didn't audit: only an audit tags cards."""
    cdb, found = audit_cards(), gamefacts.by_deck(ACCOUNTS.all_games(me()))
    audits_, saved = (_list(AUDITS), _list(DECKS)) if found else ([], [])
    checked = {}
    for deck in found:
        leader = lambda ids: " + ".join(c["name"] for c in (cdb.by_id.get(i) for i in ids) if c)
        state = next((s for s in audits_ if _same(s["name"], deck["deck"]) or _same(leader(s["commanders"]), deck["leader"])), None)
        mine = next((s for s in saved if _same(s["name"], deck["deck"])), None)
        deck["saved"] = {"id": mine["id"], "name": mine["name"]} if mine else None
        deck["audit"], rows = None, []
        if state and len(checked) < MAX_REVIEWED:
            try:
                keys = sorted({k for c in deck["counters"] for k in gamefacts.PAIRS[c["key"]]})
                if state["id"] not in checked:
                    checked[state["id"]] = audit_page.lines(session.check(cdb, state, known=_known(state.get("owner"))), tuple(gamefacts.PAIRS["slow_start"]) + ("lands",))
                rows = [r for r in checked[state["id"]] if r["key"] in keys]
                deck["audit"] = {"id": state["id"], "name": state["name"], "bracket": state["settings"]["bracket"]}
            except ValueError:
                pass  # an audit that can't be read again pairs nothing
        for c in deck["counters"]:
            c["check"] = [r for r in rows if r["key"] in gamefacts.PAIRS[c["key"]]]
    return found


def api_games_decks():
    return {"decks": _reviewed()}


def api_games_pin(body):
    """Pin to builder: the player sends one counter to that deck's side panel in the builder, as a note to act on by
    hand. The words are made here from the counts, never taken from the request."""
    deck = next((d for d in _reviewed() if d["deck"] == body.get("deck")), None)
    counter = next((c for c in deck["counters"] if c["key"] == body.get("key")), None) if deck else None
    if not counter:
        raise ValueError("That count is gone: the games behind it were deleted.")
    if not deck["saved"]:
        raise ValueError("There is no deck called %s in My Decks to pin this to." % deck["deck"])
    _deck_change({"id": deck["saved"]["id"]}, lambda s: decks.pin(s, gamefacts.pin_text(counter, counter["check"])), undoable=False)
    return {"pinned": deck["saved"]}


def api_games_swaps(body):
    """Request swaps: for one counter of a deck's games, swap ideas for the lines of the player's own audit that are
    off (a line in its range gets none). The same ideas the audit's See fixes gives, each proved by auditing the deck
    it would make, each saying where it comes from. Nothing is changed: a swap is made in the audit, by the player."""
    deck = next((d for d in _reviewed() if d["deck"] == body.get("deck")), None)
    counter = next((c for c in deck["counters"] if c["key"] == body.get("key")), None) if deck else None
    if not counter:
        raise ValueError("That count is gone: the games behind it were deleted.")
    if not deck["audit"]:
        raise ValueError("Audit %s first: swap ideas come from your own audit's numbers." % deck["deck"])
    audit, bench = _bench(_mine(AUDITS, deck["audit"]["id"]))
    off = fixes.gaps(audit.metrics)
    lines = [dict(row, off=row["key"] in off, ideas=_shown(bench.for_finding(row["key"], SWAPS_A_LINE)) if row["key"] in off else [])
             for row in counter["check"]]
    return {"deck": deck["deck"], "counter": counter["label"], "audit": deck["audit"], "lines": lines}


def api_deck_unpin(body):
    return _deck_change(body, lambda s: decks.unpin(s, body.get("pin")), undoable=False)


def api_game_delete(body):
    ACCOUNTS.delete_game(me(), body.get("id"))
    return api_games()


# ------------------------------------------------------------------------------------------ the Claude waitlist
def api_claude_button(body):
    """"Talk this game through with Claude" isn't built: the button only counts who wanted it, and offers the list."""
    ACCOUNTS.note(me(make=True), "claude_button")
    return {"waiting": ACCOUNTS.waiting(me())}


def api_waitlist_join(body):
    user = getattr(REQ, "user", None)
    email = body.get("email") or (user or {}).get("email")
    return {"waiting": ACCOUNTS.join(me(make=True), email, body.get("game"))}


def api_waitlist_leave(body):
    if me():
        ACCOUNTS.leave(me())
    return {"waiting": None}


ROUTES_POST = {"/api/deck/new": api_deck_new, "/api/deck/open": api_deck_open, "/api/deck/add": api_deck_add,
               "/api/deck/qty": api_deck_qty, "/api/deck/tags": api_deck_tags, "/api/deck/rename": api_deck_rename,
               "/api/deck/commander": api_deck_commander, "/api/deck/import": api_deck_import,
               "/api/deck/line": api_deck_line, "/api/deck/delete": api_deck_delete,
               "/api/deck/move": api_deck_move, "/api/deck/undo": api_deck_undo,
               "/api/deck/printing": api_deck_printing, "/api/deck/printings": api_deck_printings,
               "/api/audit/start": api_audit_start, "/api/audit/open": api_audit_open, "/api/audit/swap": api_audit_swap,
               "/api/audit/undo": api_audit_undo, "/api/audit/line": api_audit_line, "/api/audit/keep": api_audit_keep,
               "/api/audit/settings": api_audit_settings, "/api/audit/tag": api_audit_tag, "/api/audit/test": api_audit_test,
               "/api/audit/ideas": api_audit_ideas, "/api/audit/report": api_audit_report,
               "/api/audit/delete": api_audit_delete,
               "/api/auth/link": api_auth_link, "/api/auth/verify": api_auth_verify,
               "/api/auth/signout": api_auth_signout, "/api/auth/delete": api_auth_delete,
               "/api/games/save": api_game_save, "/api/games/open": api_game_open, "/api/games/delete": api_game_delete,
               "/api/games/pin": api_games_pin, "/api/games/swaps": api_games_swaps, "/api/deck/unpin": api_deck_unpin,
               "/api/claude/button": api_claude_button, "/api/waitlist/join": api_waitlist_join,
               "/api/waitlist/leave": api_waitlist_leave}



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
        secret = getattr(REQ, "cookie", None)
        if secret is not None:  # a guest was made, somebody signed in, or ("") signed out
            REQ.cookie = None
            self.send_header("Set-Cookie", "%s=%s; Path=/; HttpOnly; SameSite=Lax; Max-Age=%d%s"
                             % (COOKIE, secret, accounts.SESSION_LIFE if secret else 0, "; Secure" if PUBLIC else ""))
        self.end_headers()
        self.wfile.write(data)

    def _who(self, path):
        """Notes who is asking before an API call is answered: the cookie's account or guest, and where from."""
        REQ.user = REQ.secret = REQ.cookie = REQ.place = REQ.origin = None
        if not path.startswith("/api/"):
            return
        place = self.client_address[0]
        if os.environ.get("ONESHOT_BEHIND_PROXY"):  # the host's own proxy adds the visitor's address last
            place = (self.headers.get("X-Forwarded-For") or place).split(",")[-1].strip() or place
        host = self.headers.get("Host") or ""
        REQ.place, REQ.origin = place, self.headers.get("Origin") or ("http://" + host if host else None)
        for part in (self.headers.get("Cookie") or "").split(";"):
            name, _, value = part.strip().partition("=")
            if name == COOKIE and value:
                REQ.secret, REQ.user = value, ACCOUNTS.user(value)

    def _foreign(self):
        """True for a POST another site's page made this browser send: its cookie must not count. On a one-person
        machine any page of this machine may ask (the screens run on Vite's own port while they are worked on)."""
        origin, host = self.headers.get("Origin"), self.headers.get("Host") or ""
        if not origin or origin in (SITE, "http://" + host, "https://" + host):
            return False
        return PUBLIC or urlparse(origin).hostname not in ("localhost", "127.0.0.1", "::1")

    def do_GET(self):
        try:
            self._who(urlparse(self.path).path)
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
        if url.path == "/api/me":
            return self._send(200, api_me())
        if url.path == "/api/games":
            return self._send(200, api_games())
        if url.path == "/api/games/decks":
            return self._send(200, api_games_decks())
        if url.path == "/api/audit/cards":
            return self._send(200, api_audit_cards(parse_qs(url.query).get("q", [""])[0]))
        if url.path == "/api/decks":
            return self._send(200, api_decks())
        if url.path == "/api/audits":
            return self._send(200, api_audits())
        if url.path == "/api/cards":
            return self._send(200, api_cards(parse_qs(url.query).get("q", [""])[0]))
        if url.path == "/api/cardsearch":
            return self._send(200, api_card_search(parse_qs(url.query).get("q", [""])[0]))
        if url.path == "/api/search":
            return self._send(200, api_search(parse_qs(url.query).get("q", [""])[0]))
        if url.path == "/img":
            try:
                data = cached_image(parse_qs(url.query).get("u", [""])[0])
            except Exception as e:
                return self._send(404, {"error": str(e)})
            return self._send(200, data, net.image_type(data), cache="public, max-age=604800, immutable")
        path = "index.html" if url.path in ("/", "") else url.path.lstrip("/")
        full = os.path.normpath(os.path.join(WEB, path))
        if path == "index.html" and not os.path.isfile(full):  # the frontend hasn't been built on this machine
            return self._send(200, NO_FRONTEND.encode(), MIME[".html"])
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
        REQ.cookie = None
        if not fn:
            self.close_connection = True  # the body is left unread
            return self._send(404, {"error": "not found"})
        if self._foreign():
            self.close_connection = True
            return self._send(403, {"error": "That request came from another site."})
        body = self._body()
        if body is None:
            return
        try:
            self._who(urlparse(self.path).path)
            self._send(200, fn(body))
        except accounts.TooMany as e:
            self._send(429, {"error": str(e)})
        except ValueError as e:
            self._send(400, {"error": str(e)})
        except Exception as e:  # keep the server alive, show the error in the UI
            traceback.print_exc()
            self._send(500, {"error": "%s: %s" % (type(e).__name__, re.sub(r"\s+", " ", str(e))[:300])})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8000)))
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--public", action="store_true", default=bool(os.environ.get("ONESHOT_PUBLIC")),
                    help="serve other people: what each visitor saves is theirs alone (on by itself with another --host)")
    a = ap.parse_args()
    global PUBLIC
    PUBLIC = a.public or a.host not in ("127.0.0.1", "localhost", "::1")
    try:
        srv = ThreadingHTTPServer((a.host, a.port), Handler)
    except OSError as e:
        if e.errno in (48, 98):  # EADDRINUSE on macOS / Linux
            raise SystemExit("Port %d is already in use, so One Shot is probably already running at "
                             "http://localhost:%d\nStop that copy (Ctrl-C in its terminal) or run another one "
                             "with: python3 app.py --port %d" % (a.port, a.port, a.port + 1))
        raise
    load_fresh_cards()
    FEED.watch(load_fresh_cards)
    print("One Shot running at http://%s:%d" % ("localhost" if a.host == "127.0.0.1" else a.host, a.port))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()