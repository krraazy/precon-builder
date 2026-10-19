"""pcb.rules: plain rule checks on a finished deck, fixed in code before the player sees it. Offline."""
import copy
import unittest

from pcb import builder, rules
from tests import helpers

ANOWON = "Anowon, the Ruin Thief"


def base():
    r = helpers.precon(ANOWON)
    return r["info"], copy.deepcopy(r["deck"]), r["pool"]


def prim(e):
    return rules.primary(helpers.cdb(), e["card"])


def entry(card, slot="synergy", score=0.1):
    return {"name": card["name"], "qty": 1, "slot": slot, "card": card, "score": score, "why": "test"}


def unused(deck, pool, role, n, **kw):
    """n pool cards with this primary role that aren't in the deck."""
    used = {e["name"] for e in deck}
    out = [e for e in pool if e["name"] not in used and prim(e) == role and not e["card"].get("game_changer")
           and not rules.is_tutor(helpers.cdb(), e["card"])]
    return out[:n]


def enforce(info, deck, pool, **kw):
    return rules.enforce(helpers.cdb(), helpers.model(), info, deck, pool, kw.pop("bracket", 2), **kw)[:3]


def count(deck, role):
    return rules.counts(helpers.cdb(), deck)[role]


class Ranges(unittest.TestCase):
    def test_ranges_are_wotc_modern_p25_p75(self):
        r = rules.ranges(helpers.model())
        self.assertEqual(r["lands"][:2], (37, 38))
        self.assertEqual(r["ramp"][:2], (11, 16))
        self.assertEqual(r["draw"][:2], (10, 14))
        self.assertEqual(r["removal"][:2], (7, 12))
        self.assertEqual(r["wipe"][:2], (3, 4))


class Check(unittest.TestCase):
    def test_a_clean_precon_passes(self):
        info, deck, pool = base()
        self.assertEqual(rules.check(helpers.cdb(), helpers.model(), info, deck, 2), [])

    def test_counts_match_validate(self):
        info, deck, _ = base()
        rows = {r["metric"]: r["value"] for r in builder.validate(helpers.cdb(), helpers.model(), info,
                                                                    helpers.precon(ANOWON)["skeleton"], deck)["comparison"]}
        c = rules.counts(helpers.cdb(), deck)
        self.assertEqual((c["lands"], c["ramp"], c["draw"], c["removal"], c["wipe"]),
                         (rows["Lands"], rows["Ramp"], rows["Card draw"], rows["Removal"], rows["Board wipes"]))

    def test_each_rule_is_named(self):
        info, deck, pool = base()
        cdb = helpers.cdb()
        deck.append(dict(deck[0]))  # duplicate (and 101 cards)
        deck[1] = entry(helpers.card("Lightning Bolt"))  # off color for Anowon (U/B)
        found = {w["rule"] for w in rules.check(cdb, helpers.model(), info, deck, 2)}
        self.assertTrue({"100 cards", "singleton", "color identity"} <= found, found)


class EnforceRoles(unittest.TestCase):
    def test_a_clean_deck_is_unchanged(self):
        info, deck, pool = base()
        out, fixes, warnings = enforce(info, deck, pool)
        self.assertEqual([e["name"] for e in out], [e["name"] for e in deck])
        self.assertEqual((fixes, warnings), ([], []))

    def test_too_much_ramp_trims_plain_role_cards_first(self):
        info, deck, pool = base()
        theme_ramp = unused(deck, pool, "ramp", 6)
        victims = [i for i, e in enumerate(deck) if e["slot"] == "synergy" and prim(e) == "synergy"][:6]
        for i, e in zip(victims, theme_ramp):
            deck[i] = entry(e["card"], "synergy", 2.0)  # theme cards that also ramp
        lo, hi, _ = rules.ranges(helpers.model())["ramp"]
        self.assertGreater(count(deck, "ramp"), hi)
        out, fixes, warnings = enforce(info, deck, pool)
        self.assertTrue(lo <= count(out, "ramp") <= hi)
        cut = {f["cut"] for f in fixes}
        self.assertTrue(cut, fixes)
        self.assertTrue(all(next(e for e in deck if e["name"] == n)["slot"] in builder.ROLE_SLOTS for n in cut), fixes)
        self.assertTrue({e["name"] for e in theme_ramp} <= {e["name"] for e in out})  # theme ramp stays
        self.assertEqual(sum(e["qty"] for e in out), sum(e["qty"] for e in deck))
        self.assertEqual(warnings, [])

    def test_too_little_draw_adds_draw_over_the_weakest_theme_card(self):
        info, deck, pool = base()
        filler = [e for e in pool if prim(e) == "synergy" and e["name"] not in {d["name"] for d in deck}]
        draws = [i for i, e in enumerate(deck) if prim(e) == "draw"]
        lo, hi, _ = rules.ranges(helpers.model())["draw"]
        for i, e in zip(draws[:len(draws) - lo + 3], filler):
            deck[i] = entry(e["card"], "synergy", 5.0)  # strong theme cards, so they aren't the ones cut
        self.assertLess(count(deck, "draw"), lo)
        before = {k: count(deck, k) for k in ("ramp", "removal", "wipe", "lands")}
        out, fixes, warnings = enforce(info, deck, pool)
        self.assertTrue(lo <= count(out, "draw") <= hi)
        self.assertEqual({k: count(out, k) for k in before}, before)  # the fix moves no other count
        self.assertTrue(all(f["add"] and prim({"card": helpers.card(f["add"])}) == "draw" for f in fixes), fixes)
        self.assertEqual(warnings, [])

    def test_candidates_are_tried_in_the_order_given(self):
        """Design mode lists Claude-scored, gate-passing cards first: a rule fix adds one of those, not the
        candidate with the highest EDHREC-driven score."""
        info, deck, pool = base()
        theme_ramp = unused(deck, pool, "ramp", 6)
        victims = [i for i, e in enumerate(deck) if e["slot"] == "synergy" and prim(e) == "synergy"][:6]
        for i, e in zip(victims, theme_ramp):
            deck[i] = entry(e["card"], "synergy", 2.0)
        used = {e["name"] for e in deck}
        weakest = [e for e in pool if prim(e) == "synergy" and e["name"] not in used][-1]
        scored = dict(weakest, score=0.1, total=31, jobs=["mill_payoffs"], purpose="thematic")
        out, fixes, _ = enforce(info, deck, [scored] + pool)
        self.assertEqual(fixes[0]["add"], weakest["name"])
        added = next(e for e in out if e["name"] == weakest["name"])
        self.assertEqual((added["total"], added["tag"]), (31, "design"))

    def ramp_heavy(self):
        info, deck, pool = base()
        theme_ramp = unused(deck, pool, "ramp", 6)
        victims = [i for i, e in enumerate(deck) if e["slot"] == "synergy" and prim(e) == "synergy"][:6]
        for i, e in zip(victims, theme_ramp):
            deck[i] = entry(e["card"], "synergy", 2.0)
        return info, deck, pool

    def test_a_card_a_rule_fix_adds_is_checked_for_combos_too(self):
        info, deck, pool = self.ramp_heavy()
        anchor = next(e["name"] for e in deck if e["slot"] == "synergy")

        def spellbook(d):  # any card the ramp trim added makes an infinite with the anchor
            added = [e["name"] for e in d if e.get("rule_fix") == "ramp"]
            return [{"cards": [added[0], anchor], "produces": ["Infinite mana"], "size": 2, "infinite": True}] \
                if added else []
        out, fixes, warnings, combos = rules.enforce(helpers.cdb(), helpers.model(), info, deck, pool, 2,
                                                     combos=[], recheck=spellbook)
        self.assertEqual(warnings, [])
        self.assertEqual(combos, [])
        self.assertIn("2-card combo", {f["rule"] for f in fixes})
        self.assertIn(anchor, {e["name"] for e in out})

    def test_the_players_own_swaps_are_never_trimmed(self):
        info, deck, pool = self.ramp_heavy()
        plain = [e for e in deck if e["slot"] == "ramp" and not e.get("jobs")]
        for e in plain:
            e["tag"] = "pick"  # swapped in by hand
        out, fixes, _ = enforce(info, deck, pool)
        self.assertFalse({f["cut"] for f in fixes} & {e["name"] for e in plain})

    def test_pets_are_never_cut(self):
        info, deck, pool = base()
        filler = [e for e in pool if prim(e) == "synergy" and e["name"] not in {d["name"] for d in deck}]
        draws = [i for i, e in enumerate(deck) if prim(e) == "draw"]
        for i, e in zip(draws[:4], filler):
            deck[i] = dict(entry(e["card"], "synergy", 0.0), pet=True)  # weakest of all, but pets
        out, fixes, _ = enforce(info, deck, pool)
        self.assertFalse({f["cut"] for f in fixes} & {e["name"] for e in deck if e.get("pet")})

    def test_lands_out_of_range_move_basics(self):
        info, deck, pool = base()
        lo, hi, _ = rules.ranges(helpers.model())["lands"]
        basic = next(e for e in deck if "Basic" in e["card"]["type_line"] and e["qty"] > 3)
        weak = min((i for i, e in enumerate(deck) if e["slot"] == "synergy"), key=lambda i: deck[i]["score"])
        deck.pop(weak)
        basic["qty"] += hi - count(deck, "lands") + 2  # two lands over the top, 100 cards
        self.assertGreater(count(deck, "lands"), hi)
        out, fixes, warnings = enforce(info, deck, pool)
        self.assertTrue(lo <= count(out, "lands") <= hi)
        self.assertEqual(rules.total(info, out), 100)
        self.assertEqual(warnings, [])

    def test_unfixable_stays_a_warning(self):
        info, deck, pool = base()
        out, fixes, warnings = enforce(info, deck, [])  # nothing to swap in
        self.assertEqual(warnings, [])
        draws = [i for i, e in enumerate(deck) if prim(e) == "draw"]
        filler = [e for e in pool if prim(e) == "synergy" and e["name"] not in {d["name"] for d in deck}]
        for i, e in zip(draws, filler):
            deck[i] = entry(e["card"], "synergy")
        for e in deck:
            if e["slot"] == "synergy":
                e["pet"] = True  # nothing left that a fix may cut
        out, fixes, warnings = enforce(info, deck, [])
        self.assertIn("draw", {w["rule"] for w in warnings})


class EnforceLegality(unittest.TestCase):
    def test_duplicates_off_color_game_changers_and_extra_tutors_are_swapped(self):
        info, deck, pool = base()
        cdb = helpers.cdb()
        synergy = [i for i, e in enumerate(deck) if e["slot"] == "synergy" and prim(e) == "synergy"]
        deck[synergy[0]] = dict(deck[synergy[1]])  # a duplicate
        deck[synergy[2]] = entry(helpers.card("Lightning Bolt"))  # off color
        deck[synergy[3]] = entry(helpers.card("Rhystic Study"), "synergy", 9)  # a Game Changer at bracket 2
        tutors = [c for c in ("Demonic Tutor", "Diabolic Intent", "Grim Tutor", "Beseech the Mirror")
                  if not cdb.find(c)["game_changer"]]
        for i, t in zip(synergy[4:], tutors[:2]):
            deck[i] = entry(helpers.card(t))
        out, fixes, warnings = enforce(info, deck, pool)
        self.assertEqual(warnings, [], warnings)
        names = [e["name"] for e in out if "Basic" not in e["card"]["type_line"]]
        self.assertEqual(len(names), len(set(names)))
        self.assertNotIn("Lightning Bolt", names)
        self.assertNotIn("Rhystic Study", names)
        self.assertLessEqual(sum(1 for e in out if e["slot"] != "land" and rules.is_tutor(cdb, e["card"])), 1)
        self.assertEqual(rules.total(info, out), 100)

    def test_a_two_card_combo_loses_its_non_pet_piece(self):
        info, deck, pool = base()
        a, b = [e for e in deck if e["slot"] == "synergy"][:2]
        b["pet"] = True
        combos = [{"cards": [a["name"], b["name"]], "produces": ["Infinite mana"], "size": 2, "infinite": True}]
        out, fixes, warnings = enforce(info, deck, pool, combos=combos, recheck=lambda d: [])
        names = {e["name"] for e in out}
        self.assertNotIn(a["name"], names)
        self.assertIn(b["name"], names)
        self.assertEqual(warnings, [])

    def test_a_legality_fix_without_a_same_role_card_keeps_the_range(self):
        """Two tutors whose main role is card draw, and no other draw card to swap in: the extra one still goes, for a
        card that changes no count, as long as card draw stays in range."""
        info, deck, pool = base()
        synergy = [i for i, e in enumerate(deck) if e["slot"] == "synergy" and prim(e) == "synergy"]
        for i, n in zip(synergy, ("Distant Memories", "Mental Journey")):
            deck[i] = entry(helpers.card(n), "synergy", 0.5)
        lo = rules.ranges(helpers.model())["draw"][0]
        self.assertGreater(count(deck, "draw") - 1, lo - 1)
        no_draw = [e for e in pool if prim(e) != "draw"]
        out, fixes, warnings = enforce(info, deck, no_draw)
        self.assertNotIn("tutors", {w["rule"] for w in warnings}, warnings)
        self.assertEqual(sum(1 for e in out if e["slot"] != "land" and rules.is_tutor(helpers.cdb(), e["card"])), 1)
        self.assertEqual(warnings, [])
        added = next(e for e in out if e["name"] == next(f["add"] for f in fixes if f["rule"] == "tutors"))
        self.assertEqual(added["slot"], "synergy")  # not a draw slot: it doesn't draw

    def test_a_card_a_legality_fix_adds_is_checked_for_combos(self):
        info, deck, pool = base()
        synergy = [i for i, e in enumerate(deck) if e["slot"] == "synergy" and prim(e) == "synergy"]
        for i, n in zip(synergy, ("Diabolic Intent", "Grim Tutor")):
            deck[i] = entry(helpers.card(n), "synergy", 0.1)
        anchor = deck[synergy[5]]["name"]

        def spellbook(d):
            added = [e["name"] for e in d if e.get("rule_fix") == "tutors"]
            return [{"cards": [added[0], anchor], "produces": ["Infinite"], "size": 2, "infinite": True}] if added else []
        out, fixes, warnings, combos = rules.enforce(helpers.cdb(), helpers.model(), info, deck, pool, 2,
                                                     combos=[], recheck=spellbook)
        self.assertEqual((warnings, combos), ([], []))
        self.assertIn("2-card combo", {f["rule"] for f in fixes})

    def test_a_stale_combo_list_is_asked_again_first(self):
        info, deck, pool = base()
        a, b = [e for e in deck if e["slot"] == "synergy"][:2]
        b["pet"] = True  # forced in after the last Spellbook answer
        combo = {"cards": [a["name"], b["name"]], "produces": ["Infinite"], "size": 2, "infinite": True}
        live = lambda d: [combo] if {a["name"], b["name"]} <= {e["name"] for e in d} else []  # noqa: E731
        out, fixes, warnings, combos = rules.enforce(helpers.cdb(), helpers.model(), info, deck, pool, 2,
                                                     combos=[], recheck=live, stale=True)
        self.assertNotIn(a["name"], {e["name"] for e in out})
        self.assertEqual(warnings, [])

    def test_a_card_the_player_cut_by_hand_never_comes_back(self):
        info, deck, pool = base()
        wipes = [i for i, e in enumerate(deck) if rules.kind(helpers.cdb(), e) == "wipe"]
        lo = rules.ranges(helpers.model())["wipe"][0]
        used = {e["name"] for e in deck}
        spare = [e for e in pool if prim(e) == "synergy" and e["name"] not in used]
        cut = []
        for i, e in zip(wipes[:len(wipes) - lo + 1], spare):
            cut.append(deck[i]["name"])
            deck[i] = dict(entry(e["card"]), tag="pick", replaced=deck[i]["name"])  # swapped by hand
        self.assertLess(count(deck, "wipe"), lo)
        out, fixes, warnings = enforce(info, deck, pool)
        self.assertFalse(set(cut) & {f["add"] for f in fixes}, fixes)
        self.assertEqual(warnings, [])

    def test_a_role_the_pool_lacks_comes_from_the_card_database(self):
        info, deck, pool = base()
        used = {e["name"] for e in deck}
        spare = [e for e in pool if prim(e) == "synergy" and e["name"] not in used]
        for i, e in zip([i for i, e in enumerate(deck) if rules.kind(helpers.cdb(), e) == "wipe"], spare):
            deck[i] = entry(e["card"])
        no_wipes = [e for e in pool if prim(e) != "wipe"]
        out, fixes, warnings = enforce(info, deck, no_wipes)
        self.assertNotIn("wipe", {w["rule"] for w in warnings})
        added = [next(e for e in out if e["name"] == f["add"]) for f in fixes if f["rule"] == "wipe"]
        self.assertTrue(added)
        self.assertTrue(all("card database" in e["why"] for e in added), [e["why"] for e in added])
        self.assertTrue(all(set(e["card"]["color_identity"] or "") <= set(info["color_identity"]) for e in added))

    def test_spellbook_down_on_the_stale_check_says_so(self):
        info, deck, pool = base()
        out, fixes, warnings, combos = rules.enforce(helpers.cdb(), helpers.model(), info, deck, pool, 2,
                                                     combos=[], recheck=lambda d: None, stale=True)
        self.assertIn(builder.COMBO_CHECK_SKIPPED, combos)

    def test_every_card_cut_by_hand_stays_cut_after_two_swaps(self):
        info, deck, pool = base()
        wipes = [i for i, e in enumerate(deck) if rules.kind(helpers.cdb(), e) == "wipe"]
        first = deck[wipes[0]]["name"]
        spare = [e for e in pool if prim(e) == "synergy" and e["name"] not in {d["name"] for d in deck}]
        lo = rules.ranges(helpers.model())["wipe"][0]
        for i, e in zip(wipes[1:len(wipes) - lo + 1], spare[2:]):
            deck[i] = entry(e["card"])  # wipes under the range
        # swapped twice by hand: wipe -> spare[0] -> spare[1]
        deck[wipes[0]] = dict(entry(spare[1]["card"]), tag="pick", replaced=spare[0]["name"],
                              cut_by_hand=[first, spare[0]["name"]])
        out, fixes, warnings = enforce(info, deck, pool)
        self.assertFalse({first, spare[0]["name"]} & {f["add"] for f in fixes}, fixes)

    def test_a_combo_between_a_pick_and_a_concept_card_cuts_the_concept_card(self):
        info, deck, pool = base()
        a, b = [e for e in deck if e["slot"] == "synergy"][:2]
        a["pet"] = True  # a design-brief pick
        combo = {"cards": [a["name"], b["name"]], "produces": ["Infinite"], "size": 2, "infinite": True}
        live = lambda d: [combo] if {a["name"], b["name"]} <= {e["name"] for e in d} else []  # noqa: E731
        out, fixes, warnings, _ = rules.enforce(helpers.cdb(), helpers.model(), info, deck, pool, 2,
                                                keep={b["name"]}, combos=[combo], recheck=live)
        names = {e["name"] for e in out}
        self.assertIn(a["name"], names)
        self.assertNotIn(b["name"], names)  # the code's concept protection gives way; the player's pick doesn't
        self.assertEqual(warnings, [])

    def test_a_combo_of_two_pets_is_a_warning(self):
        info, deck, pool = base()
        a, b = [e for e in deck if e["slot"] == "synergy"][:2]
        a["pet"] = b["pet"] = True
        combos = [{"cards": [a["name"], b["name"]], "produces": ["Infinite mana"], "size": 2, "infinite": True}]
        out, fixes, warnings = enforce(info, deck, pool, combos=combos, recheck=lambda d: combos)
        self.assertIn("2-card combo", {w["rule"] for w in warnings})


class ComboTags(unittest.TestCase):
    """Commander Spellbook tags every combo: E Exhibition, C Core, O Oddball, P Powerful, S Spicy, R Ruthless,
    B banned card. WotC: brackets 1-2 allow no 2-card infinite; bracket 3 none that wins early (Ruthless)."""
    def combo(self, tag, size=2, infinite=True):
        return {"cards": ["A", "B"][:size], "produces": ["x"], "size": size, "infinite": infinite, "bracket_tag": tag}

    def test_banned_by_bracket_and_tag(self):
        self.assertTrue(builder.banned_combo(self.combo("C"), 2))
        self.assertTrue(builder.banned_combo(self.combo("E"), 1))
        self.assertFalse(builder.banned_combo(self.combo("S"), 3))
        self.assertFalse(builder.banned_combo(self.combo("P"), 3))
        self.assertTrue(builder.banned_combo(self.combo("R"), 3))
        self.assertTrue(builder.banned_combo(self.combo(None), 3))  # untagged (an old answer): treated as fast
        self.assertFalse(builder.banned_combo(self.combo("R"), 4))
        self.assertFalse(builder.banned_combo(self.combo("C", size=3), 2))
        self.assertFalse(builder.banned_combo(self.combo("C", infinite=False), 2))
        self.assertFalse(builder.banned_combo(builder.COMBO_CHECK_SKIPPED, 2))

    def test_the_rule_checks_follow_the_tag(self):
        info, deck, _ = base()
        a, b = [e["name"] for e in deck if e["slot"] == "synergy"][:2]
        slow = {"cards": [a, b], "produces": ["x"], "size": 2, "infinite": True, "bracket_tag": "S"}
        self.assertNotIn("2-card combo", {w["rule"] for w in rules.check(helpers.cdb(), helpers.model(), info, deck, 3,
                                                                         [slow])})
        self.assertIn("2-card combo", {w["rule"] for w in rules.check(helpers.cdb(), helpers.model(), info, deck, 2,
                                                                      [slow])})


class Bodies(unittest.TestCase):
    def test_bodies_are_creatures_and_cards_that_make_creature_tokens_for_you(self):
        yes = ["Dragon Fodder", "Hordeling Outburst", "Secure the Wastes", "Batterskull", "Kaldra Compleat",
               "Unclaimed Battle Axe", "Mirran Bardiche", "Bladehold Cleaver", "Monk's Fist", "Red Mage's Rapier",
               "Krenko, Mob Boss"]
        no = ["Beast Within", "Bovine Intervention", "Rapid Hybridization", "Lightning Bolt", "Sol Ring"]
        self.assertEqual([n for n in yes if not rules.is_body(helpers.card(n))], [])
        self.assertEqual([n for n in no if rules.is_body(helpers.card(n))], [])

    def test_the_floor_is_wotcs_p25_for_commanders_that_need_bodies(self):
        self.assertEqual(rules.body_floor_n(helpers.cdb()), 29)

    def test_wotc_ran_fewer_for_the_doctor_and_invisible_woman(self):
        self.assertEqual(min(rules.wotc_bodies(helpers.cdb(), ["The Tenth Doctor"])), 24)
        self.assertEqual(min(rules.wotc_bodies(helpers.cdb(), ["Invisible Woman"])), 21)
        self.assertEqual(rules.wotc_bodies(helpers.cdb(), ["Anowon, the Ruin Thief"]), [34])  # Sneak Attack, 2020
        self.assertEqual(rules.wotc_bodies(helpers.cdb(), ["Not A Commander"]), [])

    def thin(self, info, deck, pool):
        """Swap creatures out for noncreature theme cards until the deck is under the floor."""
        spare = [e for e in pool if not rules.is_body(e["card"]) and prim(e) == "synergy"
                 and e["name"] not in {d["name"] for d in deck}]
        while rules.bodies(deck) >= 26:
            i = next(i for i, e in enumerate(deck) if e["slot"] == "synergy" and rules.is_body(e["card"])
                     and prim(e) == "synergy")
            deck[i] = entry(spare.pop(0)["card"], "synergy", 5.0)
        return deck

    def test_a_commander_that_needs_bodies_gets_topped_up_to_the_floor(self):
        info, deck, pool = base()
        floor = rules.body_floor(helpers.cdb(), info)
        self.assertEqual((floor["n"], floor["warn_only"]), (29, False))
        deck = self.thin(info, deck, pool)
        self.assertIn("bodies", {w["rule"] for w in rules.check(helpers.cdb(), helpers.model(), info, deck)})
        out, fixes, warnings = enforce(info, deck, pool)
        self.assertGreaterEqual(rules.bodies(out), 29)
        self.assertEqual(warnings, [])
        self.assertTrue(all(rules.is_body(helpers.card(f["add"])) for f in fixes if f["rule"] == "bodies"))
        self.assertIn("29", next(f for f in fixes if f["rule"] == "bodies")["detail"])

    def test_where_wotc_ran_fewer_it_is_only_a_warning(self):
        info, deck, pool = base()
        doctor = dict(info, card=helpers.card("The Tenth Doctor"), names=["The Tenth Doctor"], mechanics=[])
        floor = rules.body_floor(helpers.cdb(), doctor)
        self.assertEqual((floor["n"], floor["warn_only"], floor["wotc"]), (29, True, 24))
        deck = self.thin(info, deck, pool)
        out, fixes, warnings = enforce(doctor, deck, pool)
        self.assertNotIn("bodies", {f["rule"] for f in fixes})
        w = next(w for w in warnings if w["rule"] == "bodies")
        self.assertIn("29", w["detail"])
        self.assertIn("24", w["detail"])

    def test_the_number_is_shown(self):
        info, deck, _ = base()
        line = rules.body_line(helpers.cdb(), info, deck)
        self.assertTrue(line.startswith("Bodies %d; floor 29" % rules.bodies(deck)), line)

    def test_no_floor_when_the_commander_doesnt_count_creatures(self):
        info, deck, pool = base()
        lone = dict(info, card=helpers.card("Lightning Bolt"), names=["x"], mechanics=[])
        self.assertIsNone(rules.body_floor(helpers.cdb(), lone))


if __name__ == "__main__":
    unittest.main()
