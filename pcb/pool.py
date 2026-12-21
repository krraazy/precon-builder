"""The pieces the audit shares with the retired deck builder (ideas/precon-suite): the card database in memory, the
read of a commander, the candidate pool its swap ideas come from (EDHREC's pages plus cards whose text fits, scored as
the builder scored them), and the Commander Spellbook combo check. Split out of pcb/builder.py on 2026-12-18; nothing
here builds a deck.

  CardDB(con)                         every card, by id and name, with Tagger roles and precon appearances
  analyze_commander(cdb, name, ...)   who the commander is, what its text wants, what EDHREC says
  candidate_pool(cdb, model, info, ...)  the scored cards for this commander at a bracket
  find_combos(info, deck)             complete combos in a list, from Commander Spellbook
"""
import collections
import json
import os
import re

from . import db, edhrec, net, roles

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
    tribes = text_tribes(cdb, " ".join(tribe_text(c) for c in (card, pcard) if c))
    for t in tribes:
        mechanics.insert(0, "tribal:" + t)
    return {
        "card": card, "partner": pcard, "names": names, "color_identity": ci, "slug": slug,
        "edhrec_main": main, "edhrec_core": core, "num_decks": (main or {}).get("num_decks") or 0,
        "themes": [t for t in (main or {}).get("themes", []) if t["decks"] >= 3][:10], "mechanics": mechanics,
        "commander_cmc": max(card["cmc"] or 0, (pcard or {}).get("cmc") or 0),
    }


def tribe_text(card):
    """A commander's rules text without the names that only look like a creature type: its own name (each face's) and
    its keywords of several words ("More Than Meets the Eye" is no Eye tribe, "Time travel" no Time tribe)."""
    text = card["oracle_text"] or ""
    names = [card["name"]] + card["name"].split(" // ") + [k for k in card.get("keywords") or [] if " " in k]
    for name in sorted(names, key=len, reverse=True):
        text = re.sub(re.escape(name), "", text, flags=re.I)
    return text


def text_tribes(cdb, text):
    """Creature types named in rules text (types with 5+ creature cards; Human and Equipment don't count)."""
    tribes = []
    for w in re.findall(r"\b([A-Z][a-z]+)\b", text):
        for form in (w, w[:-3] + "f" if w.endswith("ves") else w, w[:-1] if w.endswith("s") else w):
            if cdb.creature_types.get(form, 0) >= 5 and form not in ("Human", "Equipment"):
                tribes.append(form)
                break
    return list(dict.fromkeys(tribes))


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
                e["bracket_decks"] = (v["num_decks"], v["potential"])  # as counted, before the shrinkage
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
        if e.get("bracket_decks"):  # the count, not the shrunk share: "in 9%" of 21 decks is two decks
            why.append("in %d of %d Bracket-%d decks" % (e["bracket_decks"] + (bracket,)))
        elif e["bracket_incl"]:  # from commanders like this one
            why.append("in about %d%% of Bracket-%d decks of similar commanders" % (100 * e["bracket_incl"], bracket))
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


# ---------------------------------------------------------------------------------------------- step 5


SPELLBOOK = "https://backend.commanderspellbook.com/find-my-combos"
COMBO_CHECK_SKIPPED = {"cards": [], "produces": ["(Commander Spellbook unreachable — combo check skipped)"], "size": 0,
                       "infinite": False}


# What Commander Spellbook says a combo makes when it never stops or ends the game for someone: "Infinite mana",
# "Near-infinite lifeloss for target opponent", "Target opponent loses the game", "Win the game". Any case, any tense.
GAME_ENDING = re.compile(r"infinite|\bwins? the game|\bloses? the game", re.I)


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
                    "infinite": any(GAME_ENDING.search(p) for p in produces)})
    return out
