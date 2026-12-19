#!/usr/bin/env python3
"""Precon Builder — build a WotC-style Commander precon for any legendary creature.

Interactive walkthrough:   python3 precon.py
One-shot:                  python3 precon.py "Lathliss, Dragon Queen" --theme dragons --bracket 2 --yes
"""
import argparse
import collections
import json
import os
import re
import shlex
import sys
import uuid

from pcb import art, builder, creative, engine, reslot, review, rules, salt, tune, web

BAR = "─" * 72
VENV_PY = r".venv\Scripts\python.exe" if os.name == "nt" else ".venv/bin/python"


def quote(s):
    """shlex.quote, except a plain path stays bare (Windows paths hold backslashes, which shlex would quote)."""
    return s if re.fullmatch(r"[\w@%+=:,./\\-]+", s) else shlex.quote(s)


STEP_INTRO = {
    1: ("Pick the face commander",
        "WotC starts every precon from a theme and a face commander. The commander's text tells us what the "
        "deck rewards; EDHREC tells us what thousands of players actually build around it."),
    2: ("Choose ONE clear theme",
        "Precons commit to a single, easy-to-grasp archetype that the commander pays off. Pick from what EDHREC "
        "players build most, or what the commander's text points at."),
    3: ("Set the power target (Commander Bracket)",
        "Modern precons land in Bracket 2 'Core': zero Game Changers, no mass land denial, no extra turns, "
        "no 2-card infinite combos. Since April 2025, no precon has shipped a Game Changer."),
    4: ("Lay out the skeleton",
        "The slot counts come from the medians of every modern WotC precon. Designers build the functional "
        "core first (lands, ramp, draw, interaction) and spend the rest on the theme."),
    5: ("Fill the slots",
        "Auto-includes go in first (Sol Ring, Arcane Signet, Command Tower…), then each role slot gets the best "
        "on-theme option, then theme payoffs, keeping the curve and creature count on target."),
    6: ("Check it like a WotC lead would",
        "Is it 100 cards, legal, inside the bracket, and does it look like a real precon on paper?"),
}


def header(n):
    title, why = STEP_INTRO[n]
    print("\n" + BAR + "\nSTEP %d · %s\n%s\n" % (n, title, BAR) + why + "\n")


def ask(prompt, default=None, auto=False):
    if auto:
        return default
    try:
        v = input("%s%s: " % (prompt, " [%s]" % default if default not in (None, "") else "")).strip()
    except EOFError:
        v = ""
    return v or default


def show_commander(info):
    c = info["card"]
    print("  %s  %s  (%s)" % (c["name"], c["mana_cost"] or "", info["color_identity"] or "colorless"))
    print("  " + (c["type_line"] or ""))
    for line in (c["oracle_text"] or "").splitlines():
        print("    " + line)
    if info["partner"]:
        print("  + partner: %s" % info["partner"]["name"])
    if info["num_decks"]:
        print("\n  EDHREC: %d decks." % info["num_decks"], end=" ")
        bc = (info["edhrec_main"] or {}).get("bracket_counts") or {}
        tot = sum(bc.values()) or 1
        print("Bracket mix: " + ", ".join("B%s %d%%" % (k, 100 * v / tot) for k, v in sorted(bc.items())))
    else:
        print("\n  EDHREC has no page for this commander — falling back to text-based synergy + precon staples.")
    if info["mechanics"]:
        print("  Mechanics detected in the commander's text: " + ", ".join(info["mechanics"]))


def choose_theme(info, auto, preset):
    options = []
    for t in info["themes"][:8]:
        options.append((t["slug"], "%s — %d EDHREC decks" % (t["name"], t["decks"])))
    for m in info["mechanics"]:
        slug = m if m.startswith("tribal:") else m
        if not any(o[0] == slug for o in options):
            options.append((slug, "%s — from the commander's rules text" % m))
    if preset:
        return preset
    if not options:
        return None
    for i, (slug, label) in enumerate(options, 1):
        print("  %d) %s" % (i, label))
    print("  0) no specific theme (generic 'goodstuff' around the commander)")
    pick = ask("Theme number or slug", "1", auto)
    if pick in ("0", "none"):
        return None
    if pick.isdigit() and 1 <= int(pick) <= len(options):
        return options[int(pick) - 1][0]
    return pick


def show_skeleton(skel):
    order = [("lands", "Lands"), ("basics", "  of which basics"), ("ramp", "Ramp"), ("draw", "Card draw"),
             ("removal", "Removal/interaction"), ("wipe", "Board wipes"), ("protection", "Protection"),
             ("tutor", "Tutors"), ("synergy", "Theme & synergy"), ("creatures", "Creature target (overlaps)")]
    for k, label in order:
        print("  %-28s %3d" % (label, skel[k]))
    print("  Target curve (nonland): " + "  ".join("%s:%s" % ("7+" if k == 7 else k, v)
                                                  for k, v in sorted(skel["curve"].items())))
    for n in skel["notes"]:
        print("  · " + n)


def show_deck(result, verbose=True):
    sections = collections.OrderedDict((k, []) for k in builder.SECTION_TITLES if k != "commander")
    for e in result["deck"]:
        sections.setdefault(e["slot"], []).append(e)
    print("  COMMANDER: " + " + ".join(result["info"]["names"]))
    for slot, entries in sections.items():
        if not entries:
            continue
        n = sum(e["qty"] for e in entries)
        print("\n  %s (%d)" % (builder.SECTION_TITLES.get(slot, slot).upper(), n))
        for e in sorted(entries, key=lambda e: (e["card"].get("cmc") or 0, e["name"])):
            tag = {"engine": "[E] ", "spice": "[S] "}.get(e.get("tag"), "")
            line = "    %s%-34s" % ("%d " % e["qty"] if e["qty"] > 1 else "", tag + e["name"])
            if verbose and e["slot"] != "land" or (verbose and e["qty"] == 1 and e["why"]):
                line += "  %s" % e["why"][:70]
            print(line)


def show_report(rep, bracket):
    print("  %-18s %8s %14s %10s" % ("", "this deck", "precon median", "precon IQR"))
    for r in rep["comparison"]:
        mark = {"ok": "✓", "low": "↓ low", "high": "↑ high"}[r["flag"]]
        print("  %-18s %8s %14s %10s  %s" % (r["metric"], r["value"], r["precon_median"],
                                             "%s–%s" % tuple(r["precon_range"]), mark))
    print("\n  Total cards: %d   Game Changers: %d   Tutors: %d   Target bracket: %d"
          % (rep["total"], len(rep["game_changers"]), rep["tutors"], bracket))
    for c in rep.get("combos") or []:
        print("  Combo in deck (%d cards): %s → %s" % (c["size"], " + ".join(c["cards"]), ", ".join(c["produces"][:2])))
    for i in rep["issues"]:
        print("  ⚠ " + i)
    if not rep["issues"]:
        print("  No legality or bracket issues found.")


def review_loop(cdb, model, info, skel, deck, pool, bracket):
    """Let the user cut cards; offer the best unused replacements for the same slot."""
    while True:
        name = ask("\n  Swap a card? Type its name (blank = done)", "")
        if not name:
            return deck
        idx = next((i for i, e in enumerate(deck) if e["name"].lower() == name.lower()), None)
        if idx is None:
            hits = [e["name"] for e in deck if name.lower() in e["name"].lower()]
            print("  Not in the deck." + (" Did you mean: " + ", ".join(hits[:5]) if hits else ""))
            continue
        old = deck[idx]
        used = {e["name"] for e in deck}
        want_land = old["slot"] == "land"
        alts = [e for e in pool if e["name"] not in used and (e["primary"] == "land") == want_land
                and (old["slot"] in ("synergy", "land") or e["primary"] == old["slot"])][:5]
        if not alts:
            print("  No alternatives left in the pool for that slot.")
            continue
        for i, e in enumerate(alts, 1):
            print("  %d) %-32s MV %d  %s" % (i, e["name"], e["card"]["cmc"] or 0, "; ".join(e["why"])[:60]))
        pick = ask("  Replace %s with" % old["name"], "1")
        if pick and pick.isdigit() and 1 <= int(pick) <= len(alts):
            new = alts[int(pick) - 1]
            deck[idx] = {"name": new["name"], "qty": 1, "slot": old["slot"], "card": new["card"],
                         "score": round(new["score"], 2), "why": "; ".join(new["why"]) or "your pick", "tag": "pick",
                         "replaced": old["name"],  # the player's pick: rule fixes and --tune keep it and its cuts
                         "cut_by_hand": list(old.get("cut_by_hand") or []) + [old["name"]]}
            print("  ✓ %s → %s" % (old["name"], new["name"]))


def design_cli(cdb, model, a):
    from pcb import designbrief, designer, designmode, preferences, revisions
    out = a.out  # read now: `a` is rebound to the audit dict further down
    designer.load_env(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
    ok, why = designer.available()
    if not ok:
        sys.exit(why + " (run with %s)" % VENV_PY)
    name = a.commander or ask("Commander name", None, False)
    if not name:
        sys.exit("No commander given.")
    craft = preferences.Memory().craft_block()
    progress = lambda s, m: print("  [%s] %s" % (s, m))  # noqa: E731
    if a.brief_only:
        plan = designmode.prepare(cdb, model, name, a.partner, a.bracket or 2, a.max_price or None, signal=a.signal,
                                  memory=craft, craft=craft, progress=progress)
        path = out or os.path.join(revisions.ROOT, "briefs", re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
                                   + ".json")
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(plan["design_brief"], f, indent=1)
        print("\n" + "\n".join("  " + x for x in designbrief.lines(plan["design_brief"])))
        opts = [name] + (["--partner", a.partner] if a.partner else []) + ["--design"] + \
            (["--bracket", str(a.bracket)] if a.bracket else []) + \
            (["--max-price", "%g" % a.max_price] if a.max_price is not None else []) + \
            (["--signal", a.signal] if a.signal and a.signal != "none" else [])
        print("\n  Saved the design brief to %s. Edit it, then build with the same options:\n"
              "  %s precon.py %s --brief %s" % (path, VENV_PY, " ".join(quote(x) for x in opts), quote(path)))
        return
    edited = None
    if a.brief:
        with open(a.brief, encoding="utf-8") as f:
            edited = json.load(f)
    st = designmode.run(cdb, model, name, a.partner, a.bracket or 2, a.max_price or None, signal=a.signal,
                        memory=craft, craft=craft, progress=progress, design_brief=edited)
    dm, br = st["design_mode"], st["design_mode"]["identity"]["brief"]
    c = dm["concept"] or {}
    print("\n" + BAR + "\n" + (c.get("name") or st["info"]["names"][0]) + "\n" + BAR)
    print("  " + (c.get("design_identity") or br["interpretation"]["claim"]))
    print("  Core loop: " + (c.get("core_loop") or br["resource_loop"]))
    print("  Direction %s: %s" % (dm["identity"]["directions"]["chosen"], dm["identity"]["directions"]["why"]))
    result = {"info": st["info"], "skeleton": st["skel"], "deck": st["deck"], "theme": None, "bracket": st["bracket"],
              "engine": st["engine"], "creativity": 0}
    show_deck(result)
    if dm["signature"]:
        print("\n  Signature choices:")
        for s in dm["signature"]:
            print("    * %s (%s): %s" % (s["name"], s["role"], s["concept_link"]))
    rep = dm["report"]
    print("\n  %d cards. Roles: %s. Jobs: %s." % (
        rep["total"], ", ".join("%s %d/%d" % (r["role"], r["have"], r["target"]) for r in rep["roles"]),
        ", ".join("%s %d (%d-%d)" % (j["id"], j["have"], j["min"], j["max"]) for j in rep["jobs"])))
    a = rep.get("audit")
    if a:
        print("  Flavor density %d%% (descriptive, not a goal), a key card in the first 10 cards in %d%% of games%s."
              % (100 * a["coverage"], 100 * a["consistency"],
                 ", %d%% outside EDHREC's top 60" % (100 * a["distinct_share"]) if a["distinct_share"] is not None
                 else ""))
    for g in dm.get("custom_gaps") or []:
        print("  CUSTOM (not a real card) %s: %s -> %s" % (g["job"] or "-", g["missing"], g["idea"]))
    if rules.body_line(cdb, st["info"], st["deck"]):
        print("  " + rules.body_line(cdb, st["info"], st["deck"]))
    trig = engine.trigger_summary(st["info"], st["deck"])
    if trig:
        print("  " + trig["line"])
    w = web.summary(cdb, st["deck"], st["info"])
    print("  " + w["line"] + "\n  " + w["balance_line"])
    if salt.line(st["deck"]):
        print("  " + salt.line(st["deck"]))
    paths = review.write(cdb, model, st, uuid.uuid4().hex[:12])
    print("  Review: %s\n  Your notes: %s" % (paths["review"], paths["feedback"]))
    for f in (st.get("rules") or {}).get("fixed") or []:
        print("  Rule fix (%s): %s%s%s" % (f["detail"], f["cut"] or "", " -> " if f["cut"] and f["add"] else "",
                                          f["add"] or ""))
    warned = [w["detail"] for w in rules.check(cdb, model, st["info"], st["deck"], st["bracket"], st["combos"])
              if w["rule"] not in rules.IN_VALIDATE]
    for line in (rep["issues"] + warned + rep["limitations"] + (a["reasons"] if a else [])
                 + ["%s mentions %s (%s)%s" % (b["name"], b["term"], b["where"],
                                               ": kept, " + b["kept_why"] if b["kept_why"] else "")
                    for b in rep.get("baggage") or []]
                 + ["rejected %s: %s" % (r.get("add"), r["reason"]) for r in rep["rejected"]]):
        print("  ! " + line)
    paid = "Billed to your Claude plan" if rep.get("billing") == "subscription" else "Cost: $%.2f" % rep["cost_usd"]
    print("  %s. %s" % (paid, rep["note"]))
    print("\n" + builder.to_text(result))
    if out:  # a decklist file plus the design record
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            f.write(builder.to_text(result) + "\n")
        side = os.path.splitext(out)[0] + ".design.json"
        with open(side, "w", encoding="utf-8") as f:
            json.dump({"design_mode": dm,
                       "comparison": builder.validate(cdb, model, st["info"], st["skel"], st["deck"],
                                                      st["bracket"])["comparison"],
                       "deck": [{k: v for k, v in e.items() if k not in ("card", "_was")} for e in st["deck"]]},
                      f, indent=1)
        print("  Saved %s and %s" % (out, side))


ROLES = {"1": "accelerator", "2": "payoff", "3": "core_engine"}


def audit_cli(a):
    """precon.py --audit FILE: the primer's checks on any decklist, as plain text."""
    from pcb import audit, cardfeed
    from pcb.audit import names, primer, report, tags
    try:
        if a.audit == "-":
            text = sys.stdin.read()
        else:
            with open(a.audit, encoding="utf-8-sig") as f:
                text = f.read()
    except (OSError, UnicodeDecodeError):
        sys.exit("I can't find or read %s." % a.audit)
    cdb = cardfeed.Feed().open()  # the daily copy when there is one
    try:
        known = tags.Overrides(tags.OVERRIDES_PATH)
        for c in a.confirm:
            m = re.match(r"(.+?):((?:bucket:)?\w+)=(yes|no)$", c.strip(), re.I)
            if not m:
                raise ValueError('--confirm looks like "Saw in Half:targeted=no".')
            card, job, yes = m.groups()
            found = names.lookup(cdb, card)
            if not found:
                raise ValueError("I don't know a card called %r." % card)
            known.set(found, job, yes.lower() == "yes")
        overlap = {}
        for o in a.overlap:
            job, _, n = o.partition("=")
            if not n.isdigit():
                raise ValueError('--overlap looks like "card_advantage=1".')
            overlap[job] = int(n)
        role = a.role
        usual = primer.load_module(a.module).get("dependence") if a.module else None
        if not role and a.yes and not usual:
            raise ValueError("Add --role: accelerator, payoff or core_engine.")
        if not role and not a.yes:
            print("Does the deck still win if the commander dies 2-3 times?\n"
                  "  1. Yes, it only speeds the deck up.\n  2. I cast it last, to win.\n  3. No, the deck needs it in play.")
            role = ROLES.get(ask("Pick 1, 2 or 3", {v: k for k, v in ROLES.items()}.get(usual, "1"), False))
            if not role:
                raise ValueError("Pick 1, 2 or 3.")
        kept = {k: reason for k, _, reason in (x.partition("=") for x in a.accept)}
        done = audit.run(cdb, text, 3 if a.bracket is None else a.bracket, a.profile, role, a.module, a.ladder, overlap,
                         [c for c in (a.commander, a.partner) if c], known, kept)
    except ValueError as e:
        sys.exit(str(e))
    print(report.render(done))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("commander", nargs="?")
    ap.add_argument("--partner")
    ap.add_argument("--theme")
    ap.add_argument("--bracket", type=int)
    ap.add_argument("--max-price", type=float, default=25.0, help="skip cards above this USD price (0 = no cap)")
    ap.add_argument("--creativity", type=int, default=0, choices=sorted(creative.LEVELS),
                    help="0 safe precon (default), 1 tuned, 2 creative, 3 wild brew: engine/spice picks")
    ap.add_argument("--yes", action="store_true", help="accept defaults, no prompts")
    ap.add_argument("--out", help="write decklist .txt (and .json alongside)")
    ap.add_argument("--design", action="store_true",
                    help="Design mode: Claude designs the deck from the commander outward (about 8 min, cached)")
    ap.add_argument("--signal", default="none",
                    help="Design mode: what draws you to the commander: ability, art, lore or theme:<text>")
    ap.add_argument("--brief-only", action="store_true",
                    help="Design mode: stop at the design brief (one Claude call) and save it as JSON to edit "
                         "(--out FILE, default data/user/briefs/<commander>.json)")
    ap.add_argument("--brief", metavar="FILE", help="Design mode: build from this (edited) design brief JSON")
    ap.add_argument("--no-playtest", action="store_true", help="skip the playtest (simulated games) after the build")
    ap.add_argument("--target", type=float, default=None,
                    help="the playtest's target share of games on pace (default: WotC's p25 deck's)")
    ap.add_argument("--tune", type=int, choices=[3, 4],
                    help="Tuned mode: after the build, tune the deck to bracket 3 or 4 by ordered swaps")
    ap.add_argument("--audit", metavar="FILE",
                    help="Audit mode: check a decklist against the primer (- reads it from the terminal)")
    ap.add_argument("--role", choices=["accelerator", "payoff", "core_engine"],
                    help="Audit: the deck still wins without the commander (accelerator), casts it last to win (payoff), "
                         "or needs it in play (core_engine)")
    ap.add_argument("--module", help="Audit: the deck's archetype, e.g. aristocrats")
    ap.add_argument("--profile", help="Audit: how the deck wins: P1 value over time (default), P2 fast attacks or burn, P3 big mana, P4 spells, "
                         "P5 control, P6 one big attacker, P7 combo")
    ap.add_argument("--ladder", choices=["A", "B"], default="A",
                    help="Audit: B plays two-mana rocks with a commander that costs three or less")
    ap.add_argument("--overlap", action="append", default=[], metavar="JOB=N",
                    help="Audit: a job the commander does every turn, e.g. card_advantage=1")
    ap.add_argument("--confirm", action="append", default=[], metavar="CARD:JOB=yes|no",
                    help="Audit: settle what a card counts as, for every deck from now on")
    ap.add_argument("--accept", action="append", default=[], metavar="LINE=REASON",
                    help="Audit: keep a finding on purpose, e.g. targeted=flavor")
    a = ap.parse_args()
    if a.audit:
        if a.design or a.tune or a.brief or a.brief_only:
            ap.error("--audit checks a finished list; it doesn't run with --design, --brief or --tune")
        return audit_cli(a)
    if a.design and a.tune:
        ap.error("--tune tunes a Precon build; it doesn't run with --design")
    auto = a.yes

    model = builder.load_model()
    cdb = builder.CardDB()
    if a.design:
        return design_cli(cdb, model, a)

    header(1)
    name = a.commander or ask("Commander name", None, False)
    if not name:
        sys.exit("No commander given.")
    info = builder.analyze_commander(cdb, name, a.partner)
    show_commander(info)

    header(2)
    theme = choose_theme(info, auto, a.theme)
    builder.resolve_theme(cdb, info, theme)
    print("  → Theme: %s%s" % (theme or "none", " (typal: %s)" % info["tribe"] if info.get("tribe") else ""))

    header(3)
    bracket = a.bracket or int(ask("Bracket 1-5 (2 = real precon power)", "2", auto))
    print("  → Bracket %d (%s)" % (bracket, builder.BRACKET_NAMES[bracket]))

    header(4)
    skel = builder.make_skeleton(model, info, theme)
    show_skeleton(skel)

    header(5)
    pool = builder.candidate_pool(cdb, model, info, theme, bracket, a.max_price or None)
    print("  Scored %d candidate cards.\n" % len(pool))
    deck = builder.fill_deck(cdb, model, info, skel, pool, bracket)
    print("  Checking Commander Spellbook for 2-card infinite combos...")
    deck, combos = builder.enforce_combos(cdb, model, info, skel, deck, pool, bracket)
    deck, eng, combos = builder.add_creativity(cdb, info, deck, pool, bracket, a.creativity, combos)
    deck, fixes, _, combos = rules.enforce(cdb, model, info, deck, pool, bracket, a.max_price or None, combos=combos,
                                           recheck=lambda d: builder.find_combos(info, d))
    for f in fixes:
        print("  Rule fix (%s): %s%s%s" % (f["detail"], f["cut"] or "", " -> " if f["cut"] and f["add"] else "",
                                          f["add"] or ""))
    if a.creativity:
        s = eng["summary"]
        print("  Engine: %s -> %s -> %s" % (s["trigger"] or "?", s["scaling"] or "?", s["payoff"] or "?"))
        print("  Creativity %d (%s): [E] = engine pick, [S] = spice pick\n"
              % (a.creativity, creative.LEVELS[a.creativity][0]))
    result = {"info": info, "skeleton": skel, "deck": deck, "theme": theme, "bracket": bracket,
              "engine": eng, "creativity": a.creativity}
    show_deck(result)

    if not auto:
        print("\n  Review time: WotC leads iterate on lists. Cut anything you don't like.")
        deck = review_loop(cdb, model, info, skel, deck, pool, bracket)
        result["deck"] = deck

    tuned = None
    if a.tune:
        print("\n  Tuning to bracket %d: mana, then card draw and interaction, then the engine, then Game Changers."
              % a.tune)
        tpool = builder.candidate_pool(cdb, model, info, theme, a.tune, a.max_price or None)
        deck, tswaps, _ = tune.tune(cdb, model, info, deck, a.tune, a.max_price or None, theme, pool=tpool, combos=combos,
                                    recheck=lambda d: builder.find_combos(info, d))
        for s in tswaps:
            print("    %s: %s%s%s  (%s)" % (s["stage_name"], s["cut"] or "", " -> " if s["cut"] and s["add"] else "",
                                          s["add"] or "", s["why"]))
        prof = rules.profile("b%d" % a.tune)
        tuned = {"bracket": a.tune, "label": prof["label"], "source": prof["source"], "swaps": tswaps}
        bracket = a.tune
        combos = builder.find_combos(info, deck) or []
        result.update(deck=deck, bracket=bracket, tuned=tuned)

    played = None
    if not a.no_playtest:
        print("\n  Playtest: simulated games against WotC precons, then flavor-first swaps for the holes found.")
        st = {"info": info, "skel": skel, "deck": deck, "pool": pool, "bracket": bracket, "theme": theme,
              "mode": "precon", "engine": eng, "combos": combos, "tuned": tuned, "max_price": a.max_price or 25.0,
              "creativity": a.creativity}
        played = reslot.run(cdb, model, st, target=a.target, recheck=lambda d: builder.find_combos(info, d),
                            progress=lambda stage, msg: print("    %s" % msg))
        deck = played.pop("deck")
        combos = builder.find_combos(info, deck) or []
        result.update(deck=deck, playtest=played)
        for line in review.playtest_lines(played):
            print("  " + line)

    header(6)
    prof = rules.profile("b%d" % a.tune) if a.tune else None
    rep = builder.validate(cdb, model, info, skel, deck, bracket, prof)
    rep["combos"] = combos
    if not builder.BRACKET_RULES[bracket]["two_card_combos"]:
        rep["issues"] += ["2-card combo left in deck: " + " + ".join(c["cards"])
                          for c in combos if builder.banned_combo(c, bracket)]
    rep["issues"] += [w["detail"] for w in rules.check(cdb, model, info, deck, bracket, None, prof)
                      if w["rule"] not in rules.IN_VALIDATE]
    if rules.body_line(cdb, info, deck):
        print("  " + rules.body_line(cdb, info, deck))
    trig = engine.trigger_summary(info, deck)
    if trig:
        print("  " + trig["line"])
    w = web.summary(cdb, deck, info)
    print("  " + w["line"] + "\n  " + w["balance_line"])
    if salt.line(deck):
        print("  " + salt.line(deck))
    show_report(rep, bracket)
    result["report"] = rep
    paths = review.write(cdb, model, {"info": info, "skel": skel, "deck": deck, "bracket": bracket, "theme": theme,
                                      "mode": "precon", "creativity": a.creativity, "engine": eng, "combos": combos,
                                      "rules": {"fixed": fixes}, "tuned": tuned, "playtest": played},
                         uuid.uuid4().hex[:12])
    print("\n  Review: %s\n  Your notes: %s" % (paths["review"], paths["feedback"]))

    print("\n" + BAR + "\nWHERE WotC WOULD PRINT NEW CARDS\n" + BAR)
    print("  A real precon replaces ~10 of these slots with brand-new cards. The weakest-scoring theme slots\n"
          "  below are where a designer would put them:")
    weakest = sorted((e for e in deck if e["slot"] == "synergy" and e.get("tag", "proven") == "proven"),
                     key=lambda e: e["score"])[:10]
    for e in weakest:
        print("    - %s (MV %d) — %s" % (e["name"], e["card"]["cmc"] or 0, builder.design_brief(e, info, theme)))

    # Pin each card's best-fit art (data/arts.db from scripts/fetch_arts.py) so imports keep it; plain names without it.
    arts = art.pick_deck(art.ArtIndex(), info, [(e["name"], e["card"].get("oracle_id")) for e in result["deck"]])
    out = a.out or ask("\nSave decklist to file (blank = skip)", "", auto)
    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write(builder.to_text(result, arts) + "\n")
        with open(os.path.splitext(out)[0] + ".json", "w", encoding="utf-8") as f:
            rec = builder.to_json(result)
            if played is not None:
                rec["playtest"] = played
            json.dump(rec, f, indent=1)
        print("  Saved %s (Moxfield/Archidekt import format) + .json" % out)
    else:
        print("\n" + builder.to_text(result, arts))


if __name__ == "__main__":
    main()
