"""The precon build engine.

Pipeline (each step is a function so the CLI can walk the user through it):
  1. analyze_commander()  - who is this commander, what does it want, what does EDHREC say
  2. make_skeleton()      - slot targets distilled from every modern WotC precon
  3. candidate_pool()     - EDHREC (bracket-filtered + theme) cards + text-synergy cards, scored
  4. fill_deck()          - auto-include WotC staples, fill role slots, then theme slots, then mana base
  5. validate()           - 100 cards, singleton, color identity, bracket rules, vs-precon comparison
"""
import collections
import json
import os
import re

from . import db, edhrec, net, roles, web

MODEL_PATH = os.path.join(net.DATA, "precon_model.json")
WUBRG = "WUBRG"
BASICS = {"W": "Plains", "U": "Island", "B": "Swamp", "R": "Mountain", "G": "Forest", "C": "Wastes"}
ROLE_SLOTS = ["ramp", "removal", "wipe", "draw", "protection", "tutor"]
SECTION_TITLES = {"commander": "Commander", "ramp": "Ramp", "draw": "Card Draw", "removal": "Removal & Interaction",
                  "wipe": "Board Wipes", "protection": "Protection", "tutor": "Tutors", "synergy": "Theme & Synergy",
                  "land": "Lands"}

# Commander-text mechanics -> (pattern on commander text, pattern on candidate cards)
MECHANICS = {
    "tokens": (r"create[^.]*token", r"create[^.]*token|tokens? you control|populate"),
    "+1/+1 counters": (r"\+1/\+1 counter", r"\+1/\+1 counter|proliferate"),
    "sacrifice": (r"sacrifice|dies", r"sacrifice (a|another)|whenever [^.]* dies"),
    "graveyard": (r"graveyard", r"from your graveyard|into your graveyard|cards? in your graveyard|\bmills?\b|"
                                r"surveil|dredge|unearth|flashback|escape"),
    "spellslinger": (r"instant or sorcery|noncreature spell|cast your second spell",
                     r"instant or sorcery|noncreature spell|copy target"),
    "artifacts": (r"\bartifacts?\b", r"\bartifacts?\b|treasure"),
    "enchantments": (r"\benchantments?\b|\bauras?\b", r"\benchantments?\b|\bauras?\b|constellation"),
    "lifegain": (r"gains? life|lifelink", r"gains? life|lifelink|whenever you gain life"),
    "voltron": (r"equipped|equipment|enchanted creature|attached", r"equip|equipped|aura|attach"),
    "landfall": (r"landfall|lands? (you control )?enters?|play an additional land",
                 r"landfall|additional land|lands? you control|search your library for [^.]*land"),
    "combat": (r"whenever [^.]* attacks|combat damage", r"attacks|combat damage|haste|double strike|additional combat"),
    "card draw": (r"whenever you draw|draws? your second card", r"draw (a|two|three) cards?|whenever you draw"),
    "drain": (r"loses? (\w+ )?life", r"each opponent loses|loses \w+ life"),
    "treasure": (r"treasure", r"treasure"),
    "blink": (r"exile[^.]*return[^.]*battlefield|whenever (another|a) (nontoken )?creature you control enters",
              r"exile[^.]*return[^.]*to the battlefield|flicker"),
    "legends": (r"legendary|historic", r"legendary|historic"),
    "flying": (r"flying", r"flying"),
    "discard": (r"discard", r"discard|madness"),
    "mill": (r"\bmills?\b", r"\bmills?\b"),
}


def load_model():
    with open(MODEL_PATH, encoding="utf-8") as f:
        return json.load(f)


class CardDB:
    """In-memory view of the card DB (35k rows, loads in ~1s)."""
    live = False  # True for the audit's daily copy (pcb/cardfeed.py)

    def __init__(self, con=None):
        con = con or db.connect()
        self.by_id, self.by_name = {}, {}
        for r in con.execute("SELECT * FROM cards"):
            c = db.row_to_card(r)
            self.by_id[c["oracle_id"]] = c
            self.by_name[c["name"].lower()] = c
            self.by_name.setdefault((c["front_name"] or c["name"]).lower(), c)
        self.tags = collections.defaultdict(set)
        for oid, tag in con.execute("SELECT oracle_id, tag FROM card_tags"):
            self.tags[oid].add(tag)
        self.precon_appearances = collections.Counter()
        for oid, n in con.execute(
                "SELECT oracle_id, COUNT(DISTINCT deck_id) FROM precon_cards JOIN precons USING(deck_id) "
                "WHERE precons.set_code NOT IN ('TD0','CMA','CM2') AND precons.name NOT LIKE '%Collector%' GROUP BY oracle_id"):
            self.precon_appearances[oid] = n
        self.creature_types = collections.Counter()  # subtype -> number of creature cards
        for c in self.by_id.values():
            tl = (c["type_line"] or "").split("//")[0]
            if "Creature" in tl and "—" in tl:
                self.creature_types.update(tl.split("—")[1].split())

    def find(self, name):
        c = self.by_name.get(name.strip().lower())
        if c:
            return c
        hit = net.get_json("https://api.scryfall.com/cards/named", {"fuzzy": name}, cache_days=30)
        if hit and hit.get("oracle_id"):
            return self.by_id.get(hit["oracle_id"]) or self.by_name.get(hit["name"].lower())
        if hit and hit.get("card_faces"):
            return self.by_name.get(hit["name"].lower())
        return None

    def roles(self, card):
        return roles.roles_for(card, self.tags.get(card["oracle_id"], set()))


# ---------------------------------------------------------------------------------------------- step 1
def analyze_commander(cdb, name, partner=None):
    card = cdb.find(name)
    if not card:
        raise ValueError("Couldn't find a card named %r" % name)
    if not card["can_be_commander"]:
        raise ValueError("%s can't be a commander (not a legendary creature)." % card["name"])
    pcard = cdb.find(partner) if partner else None
    ci = set(card["color_identity"]) | set(pcard["color_identity"] if pcard else "")
    ci = "".join(c for c in WUBRG if c in ci)
    names = [card["front_name"] or card["name"]] + ([pcard["front_name"] or pcard["name"]] if pcard else [])
    slug = edhrec.commander_slug(*names)
    main = edhrec.commander_page(slug)
    if main:
        slug = main["slug"]  # canonical slug after redirects (partner order etc.)
    core = edhrec.commander_page(slug, "core") if main else None
    text = " ".join([card["oracle_text"] or "", (pcard or {}).get("oracle_text") or ""])
    mechanics = [m for m, (pat, _) in MECHANICS.items() if re.search(pat, text, re.I)]
    tribes = text_tribes(cdb, text.replace(card["name"], ""))
    for t in tribes:
        mechanics.insert(0, "tribal:" + t)
    return {
        "card": card, "partner": pcard, "names": names, "color_identity": ci, "slug": slug,
        "edhrec_main": main, "edhrec_core": core, "num_decks": (main or {}).get("num_decks") or 0,
        "themes": [t for t in (main or {}).get("themes", []) if t["decks"] >= 3][:10], "mechanics": mechanics,
        "commander_cmc": max(card["cmc"] or 0, (pcard or {}).get("cmc") or 0),
    }


def text_tribes(cdb, text):
    """Creature types named in rules text (types with 5+ creature cards; Human and Equipment don't count)."""
    tribes = []
    for w in re.findall(r"\b([A-Z][a-z]+)\b", text):
        for form in (w, w[:-3] + "f" if w.endswith("ves") else w, w[:-1] if w.endswith("s") else w):
            if cdb.creature_types.get(form, 0) >= 5 and form not in ("Human", "Equipment"):
                tribes.append(form)
                break
    return list(dict.fromkeys(tribes))


# ---------------------------------------------------------------------------------------------- step 2
def make_skeleton(model, info, theme=None):
    era = model["by_era"]["modern_2023_plus"]
    ncol = str(max(1, len(info["color_identity"])))
    by_colors = model["by_colors_modern"].get(ncol) or {}
    if (by_colors.get("lands") or {}).get("n", 0) < 4:  # too few modern decks with this color count
        by_colors = model["by_colors_all"].get(ncol) or {}

    def med(metric, src=era):
        return int(round((src.get(metric) or era[metric])["median"]))

    notes = []
    t = {
        "lands": med("lands", by_colors), "basics": med("land_basic", by_colors),
        "ramp": med("primary_ramp", by_colors), "draw": med("primary_draw"), "removal": med("primary_removal"),
        "wipe": med("primary_wipe"), "protection": med("primary_protection"), "tutor": med("primary_tutor"),
        "creatures": med("type_Creature"),
        "curve": {k: era["curve_%d" % k]["median"] for k in range(8)},
        "avg_mv": era["avg_mv"]["median"],
    }
    notes.append("Base: medians of %d modern (2023+) WotC precons; lands/basics/ramp from %d-color decks."
                 % (era["lands"]["n"], max(1, len(info["color_identity"]))))
    if info["commander_cmc"] >= 6:
        t["ramp"] += 1
        notes.append("Commander costs %d: +1 ramp so it lands on curve." % info["commander_cmc"])
    th = (theme or "").lower()
    if any(k in th for k in ("landfall", "lands")):
        t["lands"] += 2
        t["ramp"] += 1
        notes.append("Lands theme: +2 lands, +1 land-ramp.")
    if any(k in th for k in ("spellslinger", "instants", "sorceries", "wizards")):
        t["creatures"] = min(t["creatures"], 20)
        notes.append("Spells theme: creature target lowered to 20 (WotC spells decks run 17-25).")
    if info.get("tribe"):
        t["creatures"] = max(t["creatures"], 33)
        notes.append("Typal (%s) theme: creature target raised to 33 (WotC typal decks run 30-45)." % info["tribe"])
    if any(k in th for k in ("voltron", "equipment", "auras")):
        t["protection"] += 2
        notes.append("Voltron: +2 protection pieces.")
    t["slots"] = 100 - len(info["names"])  # 99, or 98 with a partner
    t["synergy"] = t["slots"] - t["lands"] - sum(t[r] for r in ROLE_SLOTS)
    t["notes"] = notes
    return t


def resolve_theme(cdb, info, theme):
    """Record which creature type (if any) the chosen theme is about, e.g. 'dragons' or 'tribal:Dragon'."""
    info["tribe"] = None
    if not theme:
        return
    word = (theme.split(":", 1)[1] if theme.startswith("tribal:") else theme).replace("-", " ").strip()
    w = word.lower()
    cands = [w[:-3] + "f" if w.endswith("ves") else None, w[:-3] + "y" if w.endswith("ies") else None,
             w[:-2] if w.endswith(("ches", "shes", "xes")) else None, w[:-1] if w.endswith("s") else None, w]
    for cand in cands:
        if cand and cdb.creature_types.get(cand.title(), 0) >= 5:
            info["tribe"] = cand.title()
            return


def tribe_regex(tribe):
    forms = {tribe, tribe + "s"}
    if tribe.endswith("f"):
        forms.add(tribe[:-1] + "ves")
    if tribe.endswith("y"):
        forms.add(tribe[:-1] + "ies")
    if tribe.endswith(("ch", "sh", "x")):
        forms.add(tribe + "es")
    return r"\b(?:%s)\b" % "|".join(sorted(map(re.escape, forms)))


# ---------------------------------------------------------------------------------------------- step 3
BRACKET_NAMES = {1: "Exhibition", 2: "Core", 3: "Upgraded", 4: "Optimized", 5: "cEDH"}
# max_tutors is a precon-style limit, not a bracket rule: post-2025 precons ship ~0 generic tutors.
BRACKET_RULES = {
    1: {"max_gc": 0, "mld": False, "extra_turns": False, "max_tutors": 0, "two_card_combos": False},
    2: {"max_gc": 0, "mld": False, "extra_turns": False, "max_tutors": 1, "two_card_combos": False},
    3: {"max_gc": 3, "mld": False, "extra_turns": True, "max_tutors": 3, "two_card_combos": False},
    4: {"max_gc": 99, "mld": True, "extra_turns": True, "max_tutors": 99, "two_card_combos": True},
    5: {"max_gc": 99, "mld": True, "extra_turns": True, "max_tutors": 99, "two_card_combos": True},
}


def theme_pattern(info, theme):
    """Regex for 'on-theme' cards, from commander mechanics and the chosen theme."""
    pats = []
    for m in info["mechanics"]:
        if m.startswith("tribal:"):
            pats.append(tribe_regex(m.split(":", 1)[1]))
        else:
            pats.append(MECHANICS[m][1])
    if theme:
        key = theme.lower().replace("-", " ")
        for m, (_, cand) in MECHANICS.items():
            if m in key or key in m:
                pats.append(cand)
    if info.get("tribe"):
        pats.append(tribe_regex(info["tribe"]))
    return re.compile("|".join("(?:%s)" % p for p in pats), re.I) if pats else None


SHRINK_DECKS = 25  # pseudo-decks added to every EDHREC sample (empirical-Bayes-style shrinkage)

# Candidate scoring weights. Values marked (tuned) come from `scripts/backtest.py --cold --tune 60`
# (holdout reprint recall 38.3% -> 47.3% on 2023-26 precons); the rest are hand-set because the
# leak-free backtest can't measure them (they only exist when the commander has its own EDHREC page).
WEIGHTS = {
    "bracket_incl": 3.8,       # (tuned) share of bracket-filtered EDHREC decks running the card
    "all_incl": 0.6,           # share of all EDHREC decks for this commander
    "synergy": 0.9,            # (tuned) EDHREC synergy (commander-specific lift over the card's base rate)
    "theme_incl": 1.4,         # share of decks on the chosen theme page
    "theme_synergy": 1.6,
    "text_match": 0.18,        # oracle text matches the commander's mechanics (0-3), x popularity
    "text_match_lowdata": 0.2,  # (tuned)
    "staple_rate": 4.5,        # (tuned) how often WotC reprints it in modern precons of these colors
    "popularity": 0.15,        # (tuned) global EDHREC rank
    "precon_history": 0.43,    # (tuned) has appeared in any precon before
    "price_base": 0.21,        # (tuned) penalty once a card costs > $10
    "price_per_dollar": 0.032,  # (tuned)
    "web": 0.03,               # (tuned) card-to-card web (pcb/web.py) in fill_deck's picks: best cold-backtest recall;
                               # cold builds' median connected share 58% -> 64%, inside WotC's 44-76% (2026-10-19)
}


def find_similar(cdb, info, n=6):
    """Commanders like this one (same colors, shared mechanics/tribe) - for commanders EDHREC barely knows."""
    pat = theme_pattern(info, None)
    ci = info["color_identity"]
    me = {info["card"]["oracle_id"]}
    scored = []
    for c in cdb.by_id.values():
        if not c["can_be_commander"] or c["oracle_id"] in me or (c["color_identity"] or "") != ci:
            continue
        text = (c["oracle_text"] or "") + " " + (c["type_line"] or "")
        hits = len(set(m.lower() for m in pat.findall(text))) if pat else 0
        if info.get("tribe") and info["tribe"] in (c["type_line"] or ""):
            hits += 2
        if hits:
            scored.append((hits, -(c["edhrec_rank"] or 99999), c["front_name"] or c["name"]))
    return [name for _, _, name in sorted(scored, reverse=True)[:n]]


def proxy_pages(cdb, info, bracket=2, exclude=(), n=4):
    names = list((info["edhrec_main"] or {}).get("similar") or []) + find_similar(cdb, info)
    out = []
    for name in dict.fromkeys(names):
        if name in exclude or name in info["names"]:
            continue
        card = cdb.find(name)
        if not card or set(card["color_identity"] or "") - set(info["color_identity"]):
            continue  # a proxy outside our colors would mostly suggest illegal cards
        slug = edhrec.commander_slug(name)
        page = edhrec.commander_page(slug, edhrec.BRACKET_SLUGS[min(bracket, 4)]) or edhrec.commander_page(slug)
        if page and page["cards"]:
            out.append((name, page))
        if len(out) >= n:
            break
    return out


def commander_ids(info):
    return {info["card"]["oracle_id"]} | ({info["partner"]["oracle_id"]} if info["partner"] else set())


def card_allowed(cdb, card, info, bracket=2, max_price=25.0):
    """Can this card go in the deck at all? Legality, color identity, bracket rules and the price cap."""
    rules = BRACKET_RULES[bracket]
    if not card or not card["legal_commander"] or card["oracle_id"] in commander_ids(info):
        return False
    if "Basic Land" in (card["type_line"] or ""):
        return False
    if not set(card["color_identity"] or "") <= set(info["color_identity"]):
        return False
    if card.get("reserved"):  # WotC can't reprint these, so no precon will ever have one
        return False
    if card["game_changer"] and rules["max_gc"] == 0:
        return False
    tags = cdb.tags.get(card["oracle_id"], set())
    if "mass-land-denial" in tags and not rules["mld"]:
        return False
    if "extra-turn" in tags and not rules["extra_turns"]:
        return False
    if max_price and (card["price_usd"] or 0) > max_price and "Basic" not in (card["type_line"] or ""):
        return False
    return True


def candidate_pool(cdb, model, info, theme=None, bracket=2, max_price=25.0, cold=False, exclude=()):
    staple_rate = {s["name"]: s["rate"] for s in model["staples"]["modern_2023_plus"]}

    sources = []
    thin = info["num_decks"] < 60
    if cold or thin:
        # Cold start: no (trustworthy) data for this commander, so borrow from similar commanders.
        proxies = proxy_pages(cdb, info, bracket, exclude=exclude)
        info["proxies"] = [name for name, _ in proxies]
        sources += [("proxy", page) for _, page in proxies]
    if info["edhrec_main"] and not cold:
        bracket_page = info["edhrec_core"] if bracket <= 2 else None
        if bracket >= 3:
            bracket_page = edhrec.commander_page(info["slug"], edhrec.BRACKET_SLUGS[bracket])
        if bracket_page:
            sources.append(("bracket", bracket_page))
        sources.append(("all", info["edhrec_main"]))
        if theme and any(t["slug"] == theme for t in info["themes"]):
            theme_page = edhrec.commander_page(info["slug"], theme)
            if theme_page:
                sources.append(("theme", theme_page))
    n_proxy = sum(1 for k, _ in sources if k == "proxy") or 1

    pat = theme_pattern(info, theme)
    low_data = cold or info["num_decks"] < 60
    pool = {}

    def add(card):
        if card["oracle_id"] in pool:
            return pool[card["oracle_id"]]
        e = {"card": card, "name": card["name"], "bracket_incl": 0.0, "all_incl": 0.0, "theme_incl": 0.0,
             "synergy": 0.0, "theme_synergy": 0.0, "text_match": 0, "why": [],
             "lift": 0.0, "incl_best": 0.0}  # lift/incl_best feed the creative layer only, never score_pool
        pool[card["oracle_id"]] = e
        return e

    def allowed(card):
        return card_allowed(cdb, card, info, bracket, max_price)

    for kind, page in sources:
        for name, v in page["cards"].items():
            card = cdb.by_name.get(name.lower())
            if not allowed(card):
                continue
            e = add(card)
            # Shrink small samples toward 0: 1-of-1 decks is weak evidence, 400-of-500 is strong.
            trust = v["potential"] / (v["potential"] + SHRINK_DECKS)
            incl, syn = v["num_decks"] / (v["potential"] + SHRINK_DECKS), v["synergy"] * trust
            # lift = how much likelier the card is in these decks than in decks that could run it: the hidden gems.
            e["lift"] = max(e["lift"], (v.get("lift") or 0.0) * trust)
            e["incl_best"] = max(e["incl_best"], incl)
            if kind == "proxy":
                e["bracket_incl"] += incl / n_proxy
                e["synergy"] += max(syn, 0) / n_proxy
            elif kind == "bracket":
                e["bracket_incl"] = max(e["bracket_incl"], incl) if thin else incl
            elif kind == "all":
                e["all_incl"] = incl
                e["synergy"] = max(e["synergy"], syn) if thin else syn
            else:
                e["theme_incl"], e["theme_synergy"] = incl, syn

    # Text-synergy + staple candidates from the local DB (essential when EDHREC data is thin or missing).
    for card in cdb.by_id.values():
        if not allowed(card) or "Basic" in (card["type_line"] or ""):
            continue
        text = (card["oracle_text"] or "") + " " + (card["type_line"] or "")
        matches = len(pat.findall(text)) if pat and not roles.is_land(card) else 0
        in_staples = card["name"] in staple_rate
        popular = (card["edhrec_rank"] or 99999) < (6000 if low_data else 2500)
        if card["oracle_id"] in pool or in_staples or (matches and popular):
            e = add(card)
            e["text_match"] = min(matches, 3)

    for e in pool.values():
        c = e["card"]
        e["roles"] = cdb.roles(c)
        e["primary"] = roles.primary_role(e["roles"])
        e["staple_rate"] = staple_rate.get(c["name"], 0.0)
        e["low_data"] = low_data
        e["in_precons"] = 1 if cdb.precon_appearances.get(c["oracle_id"]) else 0
        why = []
        if e["bracket_incl"]:
            why.append("in %d%% of Bracket-%d decks" % (100 * e["bracket_incl"], bracket))
        if e["synergy"] > 0.1:
            why.append("EDHREC synergy +%.2f" % e["synergy"])
        if e["theme_incl"]:
            why.append("%d%% of %s-theme decks" % (100 * e["theme_incl"], theme))
        if e["text_match"]:
            why.append("text matches commander's mechanics")
        if e["staple_rate"] >= 0.25:
            why.append("WotC staple: in %d%% of modern precons" % (100 * e["staple_rate"]))
        e["why"] = why
    return score_pool(list(pool.values()))


def score_pool(pool, weights=None):
    """(Re)score candidates in place from their features. Split out so the backtester can tune weights."""
    w = weights or WEIGHTS
    for e in pool:
        c = e["card"]
        pop = max(0.0, 1 - (c["edhrec_rank"] or 30000) / 30000)
        s = (w["bracket_incl"] * e["bracket_incl"] + w["all_incl"] * e["all_incl"]
             + w["synergy"] * max(e["synergy"], 0)
             + w["theme_incl"] * e["theme_incl"] + w["theme_synergy"] * max(e["theme_synergy"], 0)
             + (w["text_match_lowdata"] if e["low_data"] else w["text_match"]) * e["text_match"] * (0.3 + 0.7 * pop)
             + w["staple_rate"] * e["staple_rate"] + w["popularity"] * pop
             + w["precon_history"] * e["in_precons"])
        price = c["price_usd"] or 0
        if price > 10:
            s -= w["price_base"] + w["price_per_dollar"] * (price - 10)
        e["score"] = s
    pool.sort(key=lambda e: -e["score"])
    return pool


# ---------------------------------------------------------------------------------------------- step 4
def fill_deck(cdb, model, info, skel, pool, bracket=2, web_weight=None):
    """web_weight: how much a pick's edges to the cards already taken count (pcb/web.gain); None = WEIGHTS["web"].
    The commander is in the web from the start."""
    rules = BRACKET_RULES[bracket]
    web_weight = WEIGHTS.get("web", 0.0) if web_weight is None else web_weight
    woven = collections.Counter(web.signature(web.tags(cdb, c)) for c in (info["card"], info.get("partner"))
                                if c and web_weight)
    deck, used = [], set()
    counts = collections.Counter()
    by_primary = collections.Counter()
    curve = collections.Counter()
    mono = len(info["color_identity"]) <= 1
    nonland_target = skel["slots"] - skel["lands"]
    curve_target = _scale_curve(skel["curve"], nonland_target)
    gc_count = 0

    def take(e, slot, reason=None):
        nonlocal gc_count
        deck.append({"name": e["name"], "qty": 1, "slot": slot, "card": e["card"], "score": round(e["score"], 2),
                     "why": reason or "; ".join(e["why"]) or "fills the %s slot" % slot})
        used.add(e["name"])
        counts[slot] += 1
        by_primary[e["primary"]] += 1
        if web_weight and slot != "land":
            woven[web.signature(web.tags(cdb, e["card"]))] += 1
        if slot != "land":
            curve[min(int(e["card"]["cmc"] or 0), 7)] += 1
            if "Creature" in (e["card"]["type_line"] or "").split("//")[0]:
                counts["creatures"] += 1
        if e["card"]["game_changer"]:
            gc_count += 1

    def fit(e):
        """Score adjusted for the curve, creature count and role budgets we already have."""
        mv = min(int(e["card"]["cmc"] or 0), 7)
        s = e["score"]
        over = curve[mv] - curve_target.get(mv, 0)
        if over >= 0:
            s -= 0.2 * (over + 1)
        if e["primary"] in ROLE_SLOTS and by_primary[e["primary"]] >= skel[e["primary"]] + 1:
            s -= 0.35 * (by_primary[e["primary"]] - skel[e["primary"]])
        is_creature = "Creature" in (e["card"]["type_line"] or "").split("//")[0]
        filled = sum(counts[r] for r in ROLE_SLOTS + ["synergy"])
        remaining = max(1, nonland_target - filled)
        deficit = skel["creatures"] - counts["creatures"]
        if deficit > 0 and is_creature:
            s += 0.5 * min(1.0, deficit / remaining)
        if deficit <= 0 and is_creature:
            s -= 0.2
        if web_weight and e["primary"] != "land":
            s += web_weight * web.gain(web.tags(cdb, e["card"]), woven)
        return s

    def ok(e):
        if e["name"] in used:
            return False
        if e["card"]["game_changer"] and gc_count >= rules["max_gc"]:
            return False
        if e["primary"] == "tutor" and counts["tutor"] >= rules["max_tutors"]:
            return False
        return True

    # 4a. WotC auto-includes: cards that show up in most modern precons that could run them.
    for e in pool:
        if mono and e["primary"] == "land" and _is_fixer(e["card"]):
            continue  # WotC's mono-color decks skip Command Tower & friends
        if e["staple_rate"] >= 0.5 and ok(e):
            slot = e["primary"] if e["primary"] != "land" else "land"
            take(e, slot, "WotC auto-include: in %d%% of modern precons in these colors" % (100 * e["staple_rate"]))

    # 4b. Functional role slots.
    for role in ROLE_SLOTS:
        need = skel[role] - counts[role]
        cands = [e for e in pool if e["primary"] == role]
        while need > 0:
            cands = [e for e in cands if ok(e)]
            if not cands:
                break
            best = max(cands, key=fit)
            take(best, role)
            need -= 1

    # 4c. Theme / synergy slots: best remaining nonland cards, curve- and creature-aware.
    nonland = [e for e in pool if e["primary"] != "land"]
    while sum(counts[r] for r in ROLE_SLOTS + ["synergy"]) < nonland_target:
        cands = [e for e in nonland if ok(e)]
        if not cands:
            break
        best = max(cands, key=fit)
        slot = best["primary"] if best["primary"] in ROLE_SLOTS and counts[best["primary"]] < skel[best["primary"]] \
            else "synergy"
        take(best, slot)

    # 4d. Mana base: nonbasics that make our colors (or are strong utility lands), then basics by pips.
    ci = info["color_identity"] or "C"
    have_lands = counts["land"]
    nonbasic_target = max(0, skel["lands"] - skel["basics"])
    utility = 0
    for e in sorted((e for e in pool if e["primary"] == "land" and ok(e)), key=lambda e: -e["score"]):
        if have_lands >= nonbasic_target:
            break
        if mono and _is_fixer(e["card"]):
            continue
        produced = set(e["card"]["produced_mana"] or [])
        kind = roles.land_kind(e["card"])
        colors_made = len(produced & set(ci))
        if len(ci) >= 2 and colors_made < 2 and kind != "utility" and "fetch" not in (e["card"]["oracle_text"] or ""):
            if not (e["bracket_incl"] > 0.4 or e["staple_rate"] >= 0.3):
                continue
        if kind == "utility" or colors_made == 0:
            if utility >= 3 or e["score"] < 0.6:
                continue
            utility += 1
        take(e, "land")
        have_lands += 1
    deck += _basics(deck, ci, skel["slots"] - len(deck), info)
    return deck


def _is_fixer(card):
    """Lands whose only job is fixing colors: useless in a mono-color deck."""
    text = card.get("oracle_text") or ""
    return (len(set(card.get("produced_mana") or []) - {"C"}) >= 2 or "any color" in text
            or re.search(r"search your library for a basic land", text, re.I) is not None)


def _scale_curve(curve, total):
    s = sum(curve.values()) or 1
    return {k: v * total / s for k, v in curve.items()}


def _basics(deck, ci, n, info):
    if n <= 0:
        return []
    pips = collections.Counter()
    for e in deck + [{"card": info["card"]}] * 3:
        for sym in re.findall(r"\{([WUBRG])", e["card"].get("mana_cost") or ""):
            pips[sym] += 1
    colors = [c for c in ci if c in WUBRG] or ["C"]
    total = sum(pips[c] for c in colors) or len(colors)
    alloc = {c: max(1, int(n * (pips[c] or 1) / total)) for c in colors}
    while sum(alloc.values()) > n:
        alloc[max(alloc, key=alloc.get)] -= 1
    while sum(alloc.values()) < n:
        alloc[max(colors, key=lambda c: pips[c] / max(alloc[c], 1))] += 1
    return [{"name": BASICS[c], "qty": q, "slot": "land", "card": {"name": BASICS[c], "type_line": "Basic Land",
                                                                    "cmc": 0, "game_changer": 0},
             "score": 0, "why": "basic land, split by color requirements"} for c, q in alloc.items() if q > 0]


# ---------------------------------------------------------------------------------------------- step 5
TUNED_ROWS = {"Lands": "lands", "Ramp": "ramp", "Card draw": "draw", "Removal": "removal", "Board wipes": "wipe"}


def validate(cdb, model, info, skel, deck, bracket=2, profile=None):
    """profile: a tuned target (rules.profile): its ranges and avg mana value replace WotC's in the comparison, and
    those rows say "tuned": True. Creatures keep WotC's range (no tuned profile has one)."""
    era = model["by_era"]["modern_2023_plus"]
    issues = []
    total = 1 + (1 if info["partner"] else 0) + sum(e["qty"] for e in deck)
    if total != 100:
        issues.append("Deck has %d cards, not 100." % total)
    names = [e["name"] for e in deck if "Basic" not in (e["card"].get("type_line") or "")]
    dupes = [n for n, k in collections.Counter(names).items() if k > 1]
    if dupes:
        issues.append("Duplicates: " + ", ".join(dupes))
    ci = set(info["color_identity"])
    off = [e["name"] for e in deck if not set(e["card"].get("color_identity") or "") <= ci]
    if off:
        issues.append("Outside color identity: " + ", ".join(off))
    gcs = [e["name"] for e in deck if e["card"].get("game_changer")]
    if len(gcs) > BRACKET_RULES[bracket]["max_gc"]:
        issues.append("Too many Game Changers for bracket %d: %s" % (bracket, ", ".join(gcs)))

    nonland = [e for e in deck if e["slot"] != "land"]
    mvs = [e["card"]["cmc"] or 0 for e in nonland]
    lands = sum(e["qty"] for e in deck if e["slot"] == "land")
    creatures = sum(1 for e in nonland if "Creature" in (e["card"]["type_line"] or "").split("//")[0])
    by_slot = collections.Counter(roles.primary_role(cdb.roles(e["card"])) for e in nonland)
    new_cards = 0
    rows = [("Lands", lands, era["lands"]), ("Creatures", creatures, era["type_Creature"]),
            ("Ramp", by_slot["ramp"], era["primary_ramp"]), ("Card draw", by_slot["draw"], era["primary_draw"]),
            ("Removal", by_slot["removal"], era["primary_removal"]), ("Board wipes", by_slot["wipe"], era["primary_wipe"]),
            ("Avg mana value", round(sum(mvs) / max(1, len(mvs)), 2), era["avg_mv"])]
    comparison = []
    tuned = dict((profile or {}).get("ranges") or {}, avg_mv=(profile or {}).get("avg_mv"))
    for label, val, s in rows:
        target = tuned.get(TUNED_ROWS.get(label, "avg_mv" if label == "Avg mana value" else ""))
        if target:
            s = {"p25": target[0], "p75": target[1], "median": round((target[0] + target[1]) / 2, 2)}
        flag = "ok" if s["p25"] - 0.01 <= val <= s["p75"] + 0.01 else ("low" if val < s["p25"] else "high")
        comparison.append(dict({"metric": label, "value": val, "precon_median": s["median"],
                                "precon_range": [s["p25"], s["p75"]], "flag": flag}, **({"tuned": True} if target else {})))
    # Land-fetching (Cultivate, Evolving Wilds...) is tagged "tutor" too, but no bracket restricts it.
    tutors = sum(1 for e in nonland if {"tutor"} <= cdb.tags.get(e["card"].get("oracle_id"), set())
                 and "land-ramp" not in cdb.tags.get(e["card"].get("oracle_id"), set()))
    return {"issues": issues, "comparison": comparison, "game_changers": gcs, "tutors": tutors,
            "total": total, "new_card_slots": new_cards}


SPELLBOOK = "https://backend.commanderspellbook.com/find-my-combos"
COMBO_CHECK_SKIPPED = {"cards": [], "produces": ["(Commander Spellbook unreachable — combo check skipped)"], "size": 0,
                       "infinite": False}


def banned_combo(c, bracket):
    """Does the bracket ban this combo? Brackets 1-2: every 2-card infinite. Bracket 3: only fast ones, WotC's "no
    two-card combos that win before turn six" read as Commander Spellbook's R (Ruthless) tag, or B (a banned card);
    an untagged answer counts as fast. Brackets 4-5: none."""
    if BRACKET_RULES[bracket]["two_card_combos"] or not c.get("cards"):
        return False
    if not (c.get("size", 0) <= 2 and c.get("infinite")):
        return False
    return bracket <= 2 or c.get("bracket_tag") in ("R", "B", None)


COMBO_RULE = {1: "banned", 2: "banned", 3: "only slow ones (not Commander Spellbook's Ruthless tag)", 4: "allowed",
              5: "allowed"}


def find_combos(info, deck, retries=3):
    """Complete combos in the deck, via Commander Spellbook. Returns [{cards, produces, size}]."""
    payload = {"commanders": [{"card": c["name"]} for c in [info["card"], info["partner"]] if c],
               "main": [{"card": e["name"]} for e in deck if "Basic" not in (e["card"].get("type_line") or "")]}
    res = net.post_json(SPELLBOOK, payload, retries=retries)
    if not res:
        return None
    out = []
    for v in (res.get("results") or {}).get("included", []):
        produces = [p["feature"]["name"] for p in v.get("produces", [])]
        out.append({"cards": [u["card"]["name"] for u in v["uses"]], "produces": produces,
                    "requires": [(r.get("template") or {}).get("name", "another card") for r in v.get("requires") or []],
                    "size": len(v["uses"]), "bracket_tag": v.get("bracketTag"), "salt": v.get("salt"),
                    "infinite": any("Infinite" in p or "Win the game" in p or "Lose the game" in p for p in produces)})
    return out


def enforce_combos(cdb, model, info, skel, deck, pool, bracket, max_rounds=4):
    """Brackets 1-3 forbid (early) 2-card infinites (banned_combo): cut the non-commander piece, refill, repeat."""
    if BRACKET_RULES[bracket]["two_card_combos"]:
        return deck, find_combos(info, deck) or []
    cmd_names = set(info["names"]) | {info["card"]["name"]} | ({info["partner"]["name"]} if info["partner"] else set())
    banned = set()
    combos = []
    for _ in range(max_rounds):
        combos = find_combos(info, deck)
        if combos is None:
            return deck, [COMBO_CHECK_SKIPPED]
        bad = [c for c in combos if banned_combo(c, bracket)]
        if not bad:
            return deck, combos
        for c in bad:
            pieces = [e for e in deck if e["name"] in c["cards"] and e["name"] not in cmd_names]
            if pieces:
                banned.add(min(pieces, key=lambda e: e["score"])["name"])
        deck = fill_deck(cdb, model, info, skel, [e for e in pool if e["name"] not in banned], bracket)
    return deck, combos


def design_brief(entry, info, theme):
    """A one-line 'new card' brief for a weak slot, in the spirit of WotC filling gaps with new designs."""
    c = entry["card"]
    kind = roles.primary_type(c).lower()
    focus = info.get("tribe") or (theme or "").replace("-", " ") or \
        (info["mechanics"][0] if info["mechanics"] else "the commander's plan")
    job = "an on-theme body that rewards %s" % focus if kind == "creature" else "a payoff or enabler for %s" % focus
    return "new %d-mana %s: %s" % (c.get("cmc") or 0, kind, job)


def add_creativity(cdb, info, deck, pool, bracket, level, combos, taste=None):
    """Proven deck -> deck with engine/spice picks (pcb.creative). Drops any pick that completes a 2-card infinite
    the bracket forbids, restoring the card it replaced. Returns (deck, engine read, combos)."""
    from . import creative, engine
    eng = engine.read_engine(info)
    deck = creative.apply_creativity(info, deck, pool, eng, level, taste, BRACKET_RULES[bracket]["max_gc"])
    if level and combos is not None and not BRACKET_RULES[bracket]["two_card_combos"]:
        found = find_combos(info, deck)
        if found is None:
            combos = [c for c in combos if c["cards"]] + [COMBO_CHECK_SKIPPED]
        else:
            picks = {d["name"] for d in deck if d["tag"] != "proven"}
            bad = {n for c in found if banned_combo(c, bracket) for n in c["cards"] if n in picks}
            if bad:
                deck = creative.revert(deck, bad, pool)
                found = find_combos(info, deck) or found
            combos = found
    return deck, eng, combos


def build(cdb, model, commander, partner=None, theme=None, bracket=2, max_price=25.0, check_combos=True,
          creativity=0):
    info = analyze_commander(cdb, commander, partner)
    resolve_theme(cdb, info, theme)
    skel = make_skeleton(model, info, theme)
    pool = candidate_pool(cdb, model, info, theme, bracket, max_price)
    deck = fill_deck(cdb, model, info, skel, pool, bracket)
    combos = []
    if check_combos:
        deck, combos = enforce_combos(cdb, model, info, skel, deck, pool, bracket)
    deck, eng, combos = add_creativity(cdb, info, deck, pool, bracket, creativity, combos if check_combos else None)
    from . import rules  # rules imports this module
    deck, fixes, warnings, combos = rules.enforce(cdb, model, info, deck, pool, bracket, max_price, combos=combos,
                                                  recheck=(lambda d: find_combos(info, d)) if check_combos else None)
    report = validate(cdb, model, info, skel, deck, bracket)
    report["combos"] = combos or []
    report["rules"] = {"fixed": fixes, "warnings": warnings}
    return {"info": info, "skeleton": skel, "deck": deck, "report": report, "theme": theme, "bracket": bracket,
            "pool": pool, "engine": eng, "creativity": creativity}


def to_text(result, arts=None):
    """Moxfield/Archidekt import format. With arts ({name: printing}), each line pins the printing:
    "1 Sol Ring (FIC) 359", so the chosen art survives the import."""
    arts = arts or {}

    def line(qty, name):
        p = arts.get(name)
        return "%d %s (%s) %s" % (qty, name, p["set_code"], p["collector_number"]) if p else "%d %s" % (qty, name)
    lines = [line(1, n) for n in result["info"]["names"]]
    lines += [line(e["qty"], e["name"]) for e in result["deck"]]
    return "\n".join(lines)


def to_json(result):
    info = result["info"]
    return {
        "commander": info["names"], "color_identity": info["color_identity"], "theme": result["theme"],
        "bracket": result["bracket"],
        "skeleton": {k: v for k, v in result["skeleton"].items()},
        "deck": [{"name": e["name"], "qty": e["qty"], "slot": e["slot"], "mv": e["card"].get("cmc"),
                  "type": e["card"].get("type_line"), "score": e["score"], "why": e["why"],
                  "tag": e.get("tag", "proven"), "label": e.get("label")} for e in result["deck"]],
        "creativity": result.get("creativity", 0), "engine": result.get("engine"),
        "report": result.get("report"), "tuned": result.get("tuned"),
    }
