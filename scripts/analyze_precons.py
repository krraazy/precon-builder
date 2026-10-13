"""Study every official precon and distill a statistical "WotC template".

Outputs:
  data/precon_model.json   - the numbers the builder targets (per era, per color count)
  data/precon_features.csv - one row per deck, for ad-hoc digging
  reports/precon_study.md  - human-readable findings

Usage: python3 scripts/analyze_precons.py
"""
import collections
import csv
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pcb import db, net, roles  # noqa: E402

ROOT = os.path.dirname(net.DATA)


def category(p):
    name, code = p["name"], p["set_code"]
    if code == "TD0" or "MTGO" in name:
        return "mtgo"
    if "Collector" in name:
        return "collector_dup"
    if code in ("CMA", "CM2"):
        return "anthology_reprint"
    if code in ("SCD", "FDC"):  # beginner reprint lines: mono-color, ~32 basics, 0 new cards
        return "starter"
    if code == "SLD":
        return "secret_lair"
    return "standard"


def era(date):
    y = int(date[:4])
    if y <= 2019:
        return "classic_2011_2019"
    if y <= 2022:
        return "expansion_2020_2022"
    return "modern_2023_plus"


def load_tags(con):
    tags = collections.defaultdict(set)
    for r in con.execute("SELECT oracle_id, tag FROM card_tags"):
        tags[r[0]].add(r[1])
    return tags


def deck_features(con, p, tags, gc_ids):
    rows = con.execute(
        "SELECT pc.qty, pc.board, pc.is_reprint, c.* FROM precon_cards pc JOIN cards c USING(oracle_id) "
        "WHERE pc.deck_id=?", (p["deck_id"],)).fetchall()
    f = collections.Counter()
    curve = collections.Counter()
    subtypes = collections.Counter()
    mvs = []
    cards = []
    for r in rows:
        c = db.row_to_card(r)
        q = c["qty"]
        if c["board"] == "commander":
            f["commander_cmc"] = max(f["commander_cmc"], c["cmc"] or 0)
            continue
        cards.append(c["name"])
        rl = roles.roles_for(c, tags.get(c["oracle_id"], set()))
        prim = roles.primary_role(rl)
        f["primary_" + prim] += q
        for x in rl:
            f["role_" + x] += q
        f["type_" + roles.primary_type(c)] += q
        if c["oracle_id"] in gc_ids:
            f["game_changers"] += 1
        if not c["is_reprint"]:
            f["new_cards"] += 1
        if prim == "land":
            f["land_" + roles.land_kind(c)] += q
            continue
        mv = int(c["cmc"] or 0)
        mvs += [mv] * q
        curve[min(mv, 7)] += q
        if "Creature" in (c["type_line"] or ""):
            for st in (c["type_line"].split("—")[1] if "—" in c["type_line"] else "").split("//")[0].split():
                subtypes[st] += q
    # commanders count toward "new cards" too
    f["new_cards"] += sum(1 for r in rows if r["board"] == "commander" and not r["is_reprint"])
    f["lands"] = f["primary_land"]
    f["avg_mv"] = round(statistics.mean(mvs), 3) if mvs else 0
    for k in range(8):
        f["curve_%d" % k] = curve[k]
    top_tribe = subtypes.most_common(1)
    f["top_tribe"] = top_tribe[0][0] if top_tribe else ""
    f["top_tribe_count"] = top_tribe[0][1] if top_tribe else 0
    f["colors"] = len(p["color_identity"])
    return f, cards


def summarize(values):
    values = sorted(values)
    if not values:
        return None
    q = statistics.quantiles(values, n=4) if len(values) > 1 else [values[0]] * 3
    r = lambda x: round(x, 2) if isinstance(x, float) else x  # noqa: E731
    return {"median": r(statistics.median(values)), "mean": round(statistics.mean(values), 2),
            "p25": r(q[0]), "p75": r(q[2]), "min": values[0], "max": values[-1], "n": len(values)}


METRICS = (["lands", "land_basic", "land_tapped", "land_conditional", "land_untapped", "land_utility",
            "primary_ramp", "primary_draw", "primary_removal", "primary_wipe", "primary_protection",
            "primary_tutor", "primary_synergy",
            "role_ramp", "role_draw", "role_removal", "role_wipe", "role_protection", "role_tutor",
            "type_Creature", "type_Instant", "type_Sorcery", "type_Artifact", "type_Enchantment",
            "type_Planeswalker", "avg_mv", "new_cards", "game_changers", "top_tribe_count", "commander_cmc"]
           + ["curve_%d" % k for k in range(8)])


def main():
    con = db.connect()
    tags = load_tags(con)
    gc_ids = {r[0] for r in con.execute("SELECT oracle_id FROM cards WHERE game_changer=1")}
    precons = [dict(r) for r in con.execute("SELECT * FROM precons ORDER BY release_date")]
    feats = []
    deck_cards = {}
    for p in precons:
        p["category"] = category(p)
        p["era"] = era(p["release_date"])
        f, cards = deck_features(con, p, tags, gc_ids)
        deck_cards[p["deck_id"]] = cards
        feats.append((p, f))

    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    with open(os.path.join(net.DATA, "precon_features.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["deck_id", "name", "set", "date", "category", "era", "ci", "commanders", "top_tribe"] + METRICS)
        for p, f in feats:
            w.writerow([p["deck_id"], p["name"], p["set_code"], p["release_date"], p["category"], p["era"],
                        p["color_identity"], " / ".join(json.loads(p["display_commanders"])), f["top_tribe"]]
                       + [f[m] for m in METRICS])

    std = [(p, f) for p, f in feats if p["category"] == "standard"]
    model = {"generated_from": len(std), "by_era": {}, "by_colors_modern": {}, "by_colors_all": {}, "by_year": {},
             "staples": {}}
    for e in ("classic_2011_2019", "expansion_2020_2022", "modern_2023_plus"):
        group = [f for p, f in std if p["era"] == e]
        model["by_era"][e] = {m: summarize([f[m] for f in group]) for m in METRICS}
    for n in range(1, 6):
        group = [f for p, f in std if p["era"] == "modern_2023_plus" and f["colors"] == n]
        if group:
            model["by_colors_modern"][str(n)] = {m: summarize([f[m] for f in group]) for m in
                                                 ("lands", "land_basic", "primary_ramp", "role_ramp", "avg_mv")}
    for n in range(1, 6):
        group = [f for p, f in std if f["colors"] == n]
        if group:
            model["by_colors_all"][str(n)] = {m: summarize([f[m] for f in group]) for m in
                                              ("lands", "land_basic", "primary_ramp", "role_ramp", "avg_mv")}
    for y in sorted({p["release_date"][:4] for p, _ in std}):
        group = [f for p, f in std if p["release_date"][:4] == y]
        model["by_year"][y] = {m: summarize([f[m] for f in group])["median"] for m in
                               ("lands", "primary_ramp", "primary_draw", "primary_removal", "primary_wipe",
                                "new_cards", "avg_mv", "type_Creature", "game_changers")}
        model["by_year"][y]["decks"] = len(group)

    # Staples: how often a card appears among the decks whose colors could play it.
    ci_of = {r["name"]: (r["color_identity"] or "") for r in con.execute(
        "SELECT name, color_identity FROM cards WHERE oracle_id IN (SELECT oracle_id FROM precon_cards)")}
    for e in ("modern_2023_plus", "all"):
        decks = [p for p, _ in std if e == "all" or p["era"] == e]
        counts = collections.Counter()
        for p in decks:
            counts.update(set(deck_cards[p["deck_id"]]))
        out = []
        for name, n in counts.items():
            ci = set(ci_of.get(name, ""))
            eligible = sum(1 for p in decks if ci <= set(p["color_identity"]))
            if eligible >= 8 and n / eligible >= 0.12 and name not in ("Plains", "Island", "Swamp", "Mountain", "Forest"):
                out.append({"name": name, "decks": n, "eligible": eligible, "rate": round(n / eligible, 3),
                            "ci": "".join(sorted(ci))})
        model["staples"][e] = sorted(out, key=lambda x: -x["rate"])[:150]

    with open(os.path.join(net.DATA, "precon_model.json"), "w") as fh:
        json.dump(model, fh, indent=1)
    write_report(model, std)
    print("standard decks analysed:", len(std))


def fmt(s):
    return "%s (%s–%s)" % (s["median"], s["p25"], s["p75"]) if s else "–"


def write_report(model, std):
    L = ["# What a WotC Commander precon looks like — by the numbers", "",
         "Source: %d standard Commander precons from MTGJSON (MTGO, Collector's Edition duplicates, Anthology "
         "reprints, Starter decks and Secret Lair decks excluded). Roles from Scryfall Tagger. "
         "Values are median (25th–75th percentile)." % len(std), "",
         "## Deck skeleton by era", "",
         "| Metric | 2011–2019 | 2020–2022 | 2023+ |", "|---|---|---|---|"]
    labels = {"lands": "Lands", "land_basic": "  basic lands", "land_tapped": "  always-tapped lands",
              "land_conditional": "  conditional-tapped lands", "land_untapped": "  untapped duals/fixers",
              "land_utility": "  utility/colorless lands",
              "primary_ramp": "Ramp (primary role)", "primary_draw": "Card draw (primary)",
              "primary_removal": "Spot removal/counters (primary)", "primary_wipe": "Board wipes",
              "primary_protection": "Protection", "primary_tutor": "Tutors", "primary_synergy": "Pure theme/synergy",
              "role_ramp": "Any ramp (multi-label)", "role_draw": "Any draw (multi-label)",
              "role_removal": "Any removal (multi-label)",
              "type_Creature": "Creatures", "type_Instant": "Instants", "type_Sorcery": "Sorceries",
              "type_Artifact": "Artifacts (noncreature)", "type_Enchantment": "Enchantments (noncreature)",
              "type_Planeswalker": "Planeswalkers", "avg_mv": "Avg mana value (nonland)",
              "new_cards": "New cards (incl. commander)", "game_changers": "Game Changers",
              "commander_cmc": "Face commander MV"}
    for m, lab in labels.items():
        row = [model["by_era"][e].get(m) for e in ("classic_2011_2019", "expansion_2020_2022", "modern_2023_plus")]
        L.append("| %s | %s |" % (lab, " | ".join(fmt(s) for s in row)))
    L += ["", "## Mana curve (modern era, nonland cards, median count per MV)", "",
          "| MV | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7+ |", "|---|---|---|---|---|---|---|---|---|",
          "| cards | " + " | ".join(str(model["by_era"]["modern_2023_plus"]["curve_%d" % k]["median"])
                                    for k in range(8)) + " |", "",
          "## Lands & ramp by number of colors (2023+)", "",
          "| Colors | Decks | Lands | Basics | Ramp (primary) | Avg MV |", "|---|---|---|---|---|---|"]
    for n, s in model["by_colors_modern"].items():
        L.append("| %s | %d | %s | %s | %s | %s |" % (n, s["lands"]["n"], fmt(s["lands"]), fmt(s["land_basic"]),
                                                    fmt(s["primary_ramp"]), s["avg_mv"]["median"]))
    L += ["", "## Year by year (medians)", "",
          "| Year | Decks | Lands | Ramp | Draw | Removal | Wipes | Creatures | Avg MV | New cards | GCs |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for y, s in model["by_year"].items():
        L.append("| %s | %d | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            y, s["decks"], s["lands"], s["primary_ramp"], s["primary_draw"], s["primary_removal"],
            s["primary_wipe"], s["type_Creature"], s["avg_mv"], s["new_cards"], s["game_changers"]))
    L += ["", "## Most-reprinted staples (2023+, share of decks whose colors allow the card)", "",
          "| Card | CI | Rate | Decks |", "|---|---|---|---|"]
    for s in model["staples"]["modern_2023_plus"][:60]:
        L.append("| %s | %s | %.0f%% | %d/%d |" % (s["name"], s["ci"] or "C", 100 * s["rate"], s["decks"], s["eligible"]))
    with open(os.path.join(ROOT, "reports", "precon_study.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
