"""Flavor first for the reslot loop (2026-10-20, spec docs/superpowers/specs/2026-10-19-playtest-design.md section
15): what a card has to do with this commander, from code facts only, and what the questionnaire asks for.

context() reads the deck once: the commander's world (discover.FlavorIndex.origin: the set family of its first
printing; nothing without data/arts.db, and the note says so), its trigger (engine.read_trigger) and engine read, the
theme pattern (builder.theme_pattern), Design mode's concept (grounding.build_concept) and brief labels
(designbrief.picks), the printings the deck shows (state["arts"], so Sol Ring never matches a word through a printing
the player won't see), the cards WotC put in this commander's own precon (data/precon.db) and the questionnaire
(deckbrief.normalize): want and avoid words, the play style, the liked interaction, what draws the player.

fit() scores one card. Strong signals (any one makes a flavor carrier): the commander's world; its name or shown
flavor text names the commander; Design: a concept word in the name or flavor text (flavor_eval.resonance, the
shown printing pinned). Kin signals only rank: it fires the commander's trigger; shares a non-Human creature type;
matches the theme pattern; the legendary lever; WotC put it in this commander's own precon (only cards in at most
wotc_precon_max precons: staples say nothing); its flavor text names the tribe; Design: holds a theme job; drawn by
art: a shown printing from the commander's set or world. Baggage: Design's excluded terms. Weights are hypotheses in
data/playtest.json ("flavor"); draws lore or art multiply the strong weights by 1.5. No popularity, no AI.

context(cdb, state, flavor=None, printings=None)   -> ctx (keys in the code; "note" when arts.db is missing)
fit(cdb, card, ctx, entry=None)   -> {"score", "strong", "signals" (strong ones), "kin", "reasons" (plain words),
                                      "baggage", "want", "avoid"}
carries(entry, ctx)               a deck card that carries flavor: strong, a brief label (flavor anchor, twist, big
                                  moment), or a spice pick sharing a type
words(text), matches(card, ws)    the questionnaire's want / avoid words (4+ letters, stopwords and plurals out)
                                  and whether a card's name, type line or rules text has one, on word boundaries
liked(cdb, card, brief)           the card is interaction the questionnaire likes (politics = goad)
style_key(sim, style)             the add ranking inside a job for the questionnaire's style (lower first)
why(fit)                          the reasons as one line ("first printed in Zendikar Rising like Anowon; ...")
"""
import json
import os
import re
import sqlite3

from . import art, builder, db, deckbrief, designbrief, discover, engine, flavor_eval, grounding, packages, preferences
from . import simcards
from .simcards import TRAMPLE

STOP = frozenset({"the", "and", "some", "please", "with", "that", "this", "from", "have", "want", "like", "cards",
                  "card", "deck", "decks", "play", "lots", "also", "into", "than", "then", "them", "they", "your",
                  "just", "really", "very", "more", "less", "many", "much", "would", "could", "should", "about",
                  "something", "things", "thing", "stuff", "kind", "sort", "maybe", "love", "hate", "dont", "don't",
                  "avoid", "without", "make", "makes", "need", "needs", "keep", "give", "gives", "every", "each",
                  "when", "what", "which", "where", "while", "there", "their", "these", "those", "only", "most",
                  "good", "nice", "fun", "being", "been", "will", "won't", "can't", "cant", "does", "doesn't"})
LIKED = {"removal": "removal", "counters": "counterspells", "wipes": "board wipes"}
_WOTC = {}


def _world_name(family):
    """A set family's name ("Zendikar Rising") from data/arts.db's earliest expansion of it, else the code."""
    if not family or not os.path.exists(discover.ARTS_DB):
        return family
    con = sqlite3.connect("file:%s?mode=ro" % discover.ARTS_DB, uri=True)
    try:
        row = con.execute("SELECT set_name FROM arts WHERE upper(set_family)=? AND set_type='expansion' "
                          "ORDER BY released_at LIMIT 1", (family.upper(),)).fetchone()
    finally:
        con.close()
    return row[0] if row and row[0] else family


def own_precon_ids(names):
    """The oracle ids WotC put in the precons led by one of these commanders (data/precon.db), cached."""
    key = tuple(sorted(names))
    if key not in _WOTC:
        con = db.connect()
        try:
            ids = [r[0] for r in con.execute("SELECT deck_id, commanders FROM precons")
                   if set(json.loads(r[1] or "[]")) & set(key)]
            oids = set()
            for deck_id in ids:
                oids |= {r[0] for r in con.execute("SELECT oracle_id FROM precon_cards WHERE deck_id=? AND "
                                                  "board='main'", (deck_id,))}
        finally:
            con.close()
        _WOTC[key] = frozenset(oids)
    return _WOTC[key]


def context(cdb, state, flavor=None, printings=None):
    """What fit() reads about the deck, once (see the module docstring)."""
    flavor = flavor if flavor is not None else discover.FlavorIndex()
    printings = printings or flavor_eval.Printings()
    info = state["info"]
    cmdrs = [c for c in (info.get("card"), info.get("partner")) if c]
    names = [c["name"] for c in cmdrs]
    me = engine.short_name(info["card"])
    brief = deckbrief.normalize(state.get("deck_brief"))
    dm = state.get("design_mode") if state.get("mode") == "design" else None
    concept = grounding.build_concept(info, dm["identity"], flavor) if dm and dm.get("identity") else None
    shown = state.get("arts") or {}
    world = flavor.origin(info["card"]["oracle_id"]) if flavor.available else None
    jobs = {}
    for e in list(state.get("deck") or []) + list(state.get("pool") or []):
        if e.get("jobs"):
            jobs.setdefault(e["name"], list(e["jobs"]))
    short = {engine.short_name(c) for c in cmdrs}
    return {"cdb": cdb, "info": info, "cmdrs": cmdrs, "names": names, "me": me, "flavor": flavor,
            "printings": printings, "flavor_data": bool(flavor.available),
            "note": None if flavor.available else
            "flavor checked on creature type, trigger and theme only (data/arts.db missing)",
            "trig": engine.read_trigger(info), "eng": state.get("engine") or engine.read_engine(info),
            "world": world, "world_name": _world_name(world) if world else None,
            "theme_rx": builder.theme_pattern(info, state.get("theme")), "concept": concept, "shown": shown,
            "home": {p.get("set_code") for n, p in shown.items() if n in names and p.get("set_code")},
            "tribe_words": [w for w in art.flavor_words(info) if w not in short],
            "wotc": own_precon_ids(names), "labels": {p["name"]: p["label"] for p in
                                                      designbrief.picks((dm or {}).get("design_brief") or {})},
            "jobs": jobs, "brief": brief, "want": words(brief["want"]), "avoid": words(brief["avoid"]),
            "draws": brief["draws"], "style": brief["style"], "weights": simcards.params()["flavor"]}


def _texts(card, ctx):
    """The flavor text that counts for a card: the shown printing's when the deck shows one, else every printing's
    (as Design mode's own scoring reads candidates)."""
    pin = ctx["shown"].get(card["name"])
    if pin is not None:
        return pin, ([pin["flavor_text"]] if pin.get("flavor_text") else [])
    return None, list(ctx["printings"].flavor_texts(card.get("oracle_id")) or [])


def _word_in(word, text):
    return bool(word) and re.search(r"\b%s\b" % re.escape(word), text, re.I) is not None


def fit(cdb, card, ctx, entry=None):
    """One card's flavor fit (the module docstring). entry: the deck or pool entry when there is one (its stored
    theme jobs); the card's name is looked up in ctx["jobs"] otherwise."""
    W = ctx["weights"]
    me, name, oid = ctx["me"], card["name"], card.get("oracle_id")
    signals, kin, reasons, baggage = [], [], [], []
    # strong
    if ctx["world"] and ctx["flavor"].origin(oid) == ctx["world"]:
        signals.append("world")
        reasons.append("first printed in %s like %s" % (ctx["world_name"], me))
    pin, texts = _texts(card, ctx)
    if name not in ctx["names"] and (_word_in(me, name) or any(_word_in(me, t) for t in texts)):
        signals.append("names_commander")
        reasons.append("its %s names %s" % ("name" if _word_in(me, name) else "flavor text", me))
    if ctx["concept"] is not None:
        r = flavor_eval.resonance(card, ctx["concept"], printing=pin, printings=ctx["printings"])
        ch = {c["channel"]: c["match"] for c in r["channels"]}
        if "name" in ch or "direct" in ch:
            signals.append("concept_name")
            reasons.append("its name says \"%s\", a concept word" % (ch.get("name") or ch.get("direct")))
        if "flavor_text" in ch or "speaker" in ch:
            signals.append("concept_flavor")
            reasons.append("its flavor text says \"%s\", a concept word" % (ch.get("flavor_text") or ch.get("speaker")))
        baggage = [b["term"] for b in r["baggage"]]
    # kin
    ok, how = engine.fires(card, ctx["trig"])
    if ok:
        kin.append("fires")
        reasons.append("%s, so it fires %s" % (how[3:] if how.startswith("is ") else how, me))
    if packages.on_type(card, ctx["cmdrs"]):
        kin.append("shares_type")
        reasons.append("shares a creature type with %s" % me)
    land = "Land" in (card.get("type_line") or "").split("//")[0]
    if ctx["theme_rx"] is not None and not land and ctx["theme_rx"].search(
            (card.get("oracle_text") or "") + " " + (card.get("type_line") or "")):
        kin.append("theme")
        reasons.append("its text matches %s's mechanics" % me)
    if ctx["eng"]:
        lever = next((l for l in engine.card_levers(card, ctx["eng"]) if l["lever"] == "legendary"), None)
        if lever:
            kin.append("legendary")
            reasons.append(lever["reason"])
    if oid in ctx["wotc"] and cdb.precon_appearances.get(oid, 0) <= W.get("wotc_precon_max", 3):
        kin.append("wotc_precon")
        reasons.append("WotC put it in %s's own precon" % me)
    hit = next((w for w in ctx["tribe_words"] if any(_word_in(w, t) for t in texts)), None)
    if hit:
        kin.append("tribe_flavor")
        reasons.append("its flavor text names %s" % hit)
    jobs = (entry or {}).get("jobs") or ctx["jobs"].get(name)
    if jobs:
        kin.append("job")
        reasons.append("holds the theme job%s %s" % ("s" if len(jobs) > 1 else "", ", ".join(jobs)))
    if ctx["draws"] == "art" and pin is not None and (pin.get("set_code") in ctx["home"]
                                                      or (ctx["world"] and pin.get("set_family") == ctx["world"])):
        kin.append("printing")
        reasons.append("its shown printing comes from %s's set" % me)
    mult = W["lore_art_multiplier"] if ctx["draws"] in ("lore", "art") else 1.0
    score = (sum(W["strong"][s] for s in signals) * mult + sum(W["kin"][k] for k in kin)
             + W["baggage"] * len(baggage))
    return {"score": round(score, 2), "strong": bool(signals), "signals": signals, "kin": kin, "reasons": reasons,
            "baggage": baggage, "want": bool(ctx["want"]) and matches(card, ctx["want"]),
            "avoid": bool(ctx["avoid"]) and matches(card, ctx["avoid"])}


def carries(entry, ctx):
    """A deck card that carries flavor (spec s.15): strong, a brief label (flavor anchor, twist, big moment), or a
    spice pick that shares a creature type with the commander."""
    if entry["name"] in ctx["labels"]:
        return True
    if fit(ctx["cdb"], entry["card"], ctx, entry)["strong"]:
        return True
    return entry.get("tag") == "spice" and packages.on_type(entry["card"], ctx["cmdrs"])


def words(text):
    """The questionnaire's words: 4+ letters, stopwords dropped, a plural's trailing s dropped."""
    out = set()
    for w in re.findall(r"[a-z']+", (text or "").lower()):
        if len(w) < 4 or w in STOP:
            continue
        if w.endswith("s") and len(w) > 4:
            w = w[:-1]
        out.add(w)
    return frozenset(out)


def matches(card, ws):
    """One of the words is in the card's name, type line or reminder-stripped rules text, on word boundaries (a
    plural counts)."""
    if not ws:
        return False
    text = " ".join((card.get("name") or "", card.get("type_line") or "",
                     packages.clean_text(card.get("oracle_text") or "")))
    return any(re.search(r"\b%s(?:s|es)?\b" % re.escape(w), text, re.I) for w in ws)


def liked(cdb, card, brief):
    """Interaction the questionnaire likes: a removal, counterspell or wipe by preferences.card_kind, or a card that
    goads for politics. Never cut by the loop, tried first when a fix needs interaction."""
    inter = deckbrief.normalize(brief)["interaction"]
    if not inter:
        return False
    kind = preferences.card_kind(cdb, card)
    if kind and kind in {LIKED[k] for k in inter if k in LIKED}:
        return True
    return "politics" in inter and "goad" in (card.get("oracle_text") or "").lower()


def _effects(sim, when_not=()):
    return {a.effect for a in sim.abilities if a.when not in when_not}


def style_key(sim, style):
    """Where a compiled card (simcards.Sim) ranks among the adds for a job under the questionnaire's style (lower
    first): wide puts token makers, anthems and team pumps first; big, power 4+, equipment and trample; grind,
    repeatable draw, recursion and drain; combo, cards that fire the trigger, tutors and protection; blank style
    compares bodies by power. Then power, then the cheaper card."""
    effs = _effects(sim)
    repeat = _effects(sim, when_not=("spell", "etb"))
    power = sim.power if sim.creature else 0
    if style == "wide":
        match = "tokens" in effs or "anthem" in effs or any(
            a.effect == "pump" and isinstance(a.extra.get("scope"), frozenset) for a in sim.abilities)
    elif style == "big":
        match = power >= 4 or "equipment" in sim.ctypes or bool(sim.kw & TRAMPLE)
    elif style == "grind":
        match = "draw" in repeat or "drain" in repeat
    elif style == "combo":
        match = sim.fires or sim.role == "tutor" or "protect" in effs
    else:
        match = True
    return (0 if match else 1, -power, sim.cmc, sim.name)


def why(f):
    """The reasons as one line; "" when there are none."""
    return "; ".join(f.get("reasons") or [])
