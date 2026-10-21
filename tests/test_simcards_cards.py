"""Per-card fixtures for the Forge reader (spec docs/superpowers/specs/2026-10-21-forge-reader-design.md s.11): for
every WotC commander the translator reads, a board, an event and the expected count, played by the engine itself.
Skipped without the checkout (scripts/fetch_forge.py). Offline otherwise."""
import json
import os
import unittest

from pcb import db, forgeread, playtest, simcards, wotcdecks
from pcb.simcards import DOUBLE_STRIKE, FLYING, HASTE, MENACE, TRAMPLE, VIGILANCE
from tests import helpers
from tests.test_playtest import P0, compiled, put, stack, table

TIERS = os.path.join(helpers.FIXTURES, "forge_tiers_2026-10-21.json")


def available():
    return forgeread.available() and forgeread.script_for(helpers.card("Sol Ring")) is not None


def seat(cmdr, partner=None, spells=(), cond_p=None, blockers=None, lands=(("Forest", 40),)):
    """A goldfish seat on turn 1 (40 Forests and the spells in its library, nothing in hand) with the commander cast
    for free and ready: (seat, the commander's body or permanent). The library's top is its last plan: the spells."""
    P = dict(P0)
    if cond_p is not None:
        P["engine"] = dict(P["engine"], cond_p=cond_p)
    if blockers is not None:
        P["blockers"] = blockers
    lib, cmdrs = compiled(list(lands), [(n, 1) for n in spells], *(c for c in (cmdr, partner) if c))
    g = table(lib, cmdrs, P)
    g.lib = list(g.plans)
    g.mine = g.in_main = True
    g._cast(g.cplans[0], 0, 0)
    g._fresh()
    g.cast_turn, g.entered_turn = [], []  # the board is set; the turn's story starts here
    ent = next(x for x in g.bodies + g.perms if x.cmdr == 0)
    if isinstance(ent, playtest._Body):
        ent.sick = False
    return g, ent


def ready(g):
    for b in g.bodies:
        b.sick = b.tapped = False


def attack(g):
    ready(g)
    g._combat()


def act(g, ent, effect):
    a = next(a for a in ent.plan.acts if a.effect == effect)
    return g._activate_one(ent, a)


def mana(g, n, color="G"):
    g.pool = [(frozenset(color), None)] * n


def ctr_total(g, kind=None):
    return sum((b.ctr if kind is None else b.ctrs.get(kind, 0)) * b.n for b in g.bodies)


@unittest.skipUnless(available(), "data/raw/forge is not checked out")
class Cards(unittest.TestCase):
    """One method per commander (see FIXTURES at the bottom)."""

    # ---------------------------------------------------------------- "today" tier
    def fx_sam(self):
        g, _ = seat("Sam, Loyal Attendant", "Frodo, Adventurous Hobbit")
        g._fire_simple("begin_combat")
        self.assertEqual(g.food, 1)
        self.assertEqual(g._ability_discount({"food"}), 1)  # Foods' abilities cost {1} less

    def fx_tegwyll(self):
        g, _ = seat("Tegwyll, Duke of Splendor")
        fae = stack(g, 1, "Faerie", 1, 1)
        self.assertEqual(fae.p, 2)  # the anthem
        g._kill(fae)
        self.assertEqual((len(g.hand), g.life), (1, 39))

    def fx_heroes(self):
        g, heroes = seat("Heroes in a Half Shell")
        stack(g, 1, "Turtle", 2, 2)
        attack(g)
        self.assertEqual((len(g.hand), ctr_total(g)), (1, 1))

    def fx_captain_america(self):
        g, cap = seat("Captain America, Team Leader")
        hero = stack(g, 1, "Hero", 2, 2)
        self.assertEqual((hero.ctr, cap.ctr), (1, 1))
        self.assertTrue(hero.eot_kw & VIGILANCE and hero.eot_kw & HASTE)

    def fx_morska(self):
        g, morska = seat("Morska, Undersea Sleuth")
        g._fire_simple("upkeep")
        self.assertEqual(g.clues, 1)
        g._draw(2, None)
        self.assertEqual(morska.ctr, 2)  # the second card drawn

    def fx_olivia(self):
        g, olivia = seat("Olivia, Opulent Outlaw")
        stack(g, 1, "Pirate", 2, 2)
        attack(g)
        self.assertEqual(g.treasure, 1)
        g.treasure = 2
        mana(g, 3)
        self.assertTrue(act(g, olivia, "counters"))
        self.assertEqual((g.treasure, ctr_total(g)), (0, 4))  # two counters on each of two creatures

    def fx_temmet(self):
        g, _ = seat("Temmet, Naktamun's Will")
        g.hand = [g.plans[0]]
        attack(g)
        self.assertEqual(len(g.hand), 1)  # drew one, discarded one

    def fx_eshki(self):
        g, eshki = seat("Eshki, Temur's Roar", spells=("Grizzly Bears", "Craw Wurm"))
        put(g, "Grizzly Bears")
        self.assertEqual((eshki.ctr, len(g.hand)), (1, 0))
        put(g, "Craw Wurm")  # power 6: a counter, a card, and Eshki's power to each opponent
        self.assertEqual((eshki.ctr, len(g.hand)), (2, 1))
        self.assertEqual(g.opps[0].life, 40 - 4)

    def fx_eowyn(self):
        g, _ = seat("Éowyn, Shieldmaiden")
        g._fire_simple("begin_combat")
        self.assertEqual(g.nb, 1)
        stack(g, 1, "Human", 2, 2)
        g._fire_simple("begin_combat")
        self.assertEqual(g.nb, 4)  # two 2/2 Knights
        self.assertEqual(len(g.hand), 0)  # fewer than six Humans

    def fx_yasmin(self):
        g, yas = seat("Yasmin Khan")
        self.assertTrue(act(g, yas, "draw"))
        self.assertEqual((len(g.hand), len(g.impulse)), (1, 1))

    def fx_neyali(self):
        g, _ = seat("Neyali, Suns' Vanguard")
        tok = stack(g, 1, "Rebel", 1, 1)
        self.assertTrue(tok.kw & DOUBLE_STRIKE)
        attack(g)
        self.assertEqual(len(g.hand), 1)

    def fx_commodore_guff(self):
        g, _ = seat("Commodore Guff")
        g._activate()
        self.assertEqual(g.nb, 1)  # the Wizard token from the plus line

    def fx_dogmeat(self):
        g, _ = seat("Dogmeat, Ever Loyal", spells=("Bonesplitter",))  # the Equipment is on top: milled, then returned
        self.assertEqual((len(g.lib), [p.name for p in g.hand], len(g.grave)), (len(g.plans) - 5, ["Bonesplitter"], 4))

    def fx_dr_madison_li(self):
        g, li = seat("Dr. Madison Li", spells=("Sol Ring",))
        put(g, "Sol Ring")
        self.assertEqual(g.energy, 1)
        g.energy = 3
        self.assertTrue(act(g, li, "draw"))
        self.assertEqual((g.energy, len(g.hand)), (0, 1))

    def fx_ellivere(self):
        g, _ = seat("Ellivere of the Wild Court", cond_p=1.0)
        attack(g)
        self.assertEqual(len(g.hand), 1)

    def fx_omo(self):
        g, omo = seat("Omo, Queen of Vesuva")
        self.assertGreaterEqual(ctr_total(g, "everything"), 1)

    def fx_quintorius(self):
        g, q = seat("Quintorius, History Chaser", spells=("Grizzly Bears",))
        n = len(g.lib)
        g._activate()
        self.assertEqual((len(g.hand), len(g.lib)), (2, n - 3))
        g.grave = [next(p for p in g.plans if p.name == "Grizzly Bears")]
        g._run(simcards.Ability("spell", frozenset(), "return", 1, {"what": frozenset(), "to": "hand"}), q)
        self.assertEqual(g.nb, 1)  # a card left the graveyard: a 3/2 Spirit

    def fx_rose_tyler(self):
        g, rose = seat("Rose Tyler")
        attack(g)
        self.assertEqual((rose.ctrs.get("time"), rose.p), (1, 3))

    def fx_tchalla(self):
        g, t = seat("T'Challa, the Black Panther", spells=("Sol Ring",), cond_p=1.0)
        put(g, "Sol Ring")
        self.assertEqual(t.ctr, 2)

    def fx_teval(self):
        g, _ = seat("Teval, the Balanced Scale")
        g.lib = [g.plans[0]] * 5  # Forests on top
        attack(g)  # mill three, return a land tapped; a card left the graveyard: a 2/2 Zombie
        self.assertEqual((len(g.lib), len(g.lands), g.lands[0][1], len(g.grave), g.nb), (2, 1, True, 2, 2))

    def fx_yuma(self):
        g, _ = seat("Yuma, Proud Protector", lands=(("Forest", 35), ("Desert", 5)))
        desert = next(p for p in g.plans if p.name == "Desert")
        g.lib = [desert]
        g.mill(1, g.k)  # a Desert card into my graveyard from anywhere: a 4/2 Plant
        self.assertEqual(g.nb, 2)
        g.lib = [g.plans[0]] * 5
        forest = g.plans[0]
        for _ in range(8):
            g.lands.append([forest, False])
        attack(g)  # sacrifice a land (eight on the table), draw a card
        self.assertEqual((len(g.lands), len(g.hand)), (7, 1))
        attack(g)  # seven left: not paid
        self.assertEqual((len(g.lands), len(g.hand)), (7, 1))

    def fx_zinnia(self):
        g, z = seat("Zinnia, Valley's Voice")
        self.assertEqual(z.p, 2)  # +X/+0, X read as a floor of 1

    # ---------------------------------------------------------------- "step 1" tier
    def fx_admiral_brass(self):
        g, _ = seat("Admiral Brass, Unsinkable", spells=("Kitesail Freebooter",))
        self.assertEqual(len(g.lib), len(g.plans) - 4)  # milled four (the Freebooter among them)
        g._fire_simple("begin_combat")  # the Pirate comes back with haste
        g._fresh()
        pirate = next((b for b in g.bodies if "pirate" in b.types and b.cmdr < 0), None)
        self.assertIsNotNone(pirate)
        self.assertTrue(pirate.kw & HASTE)

    def fx_aminatou(self):
        s = simcards.compile_card(helpers.cdb(), helpers.card("Aminatou, Veil Piercer"),
                                  {"card": helpers.card("Aminatou, Veil Piercer"), "partner": None, "color_identity": "WUB"})
        self.assertEqual((s.noops, s.quality), (("surveil 2",), "partial"))

    def fx_dina(self):
        g, dina = seat("Dina, Essence Brewer")
        tok = stack(g, 2, "Saproling", 1, 1)
        g._sacrifice(tok)
        self.assertEqual(len(g.hand), 1)
        g._sacrifice(tok)
        self.assertEqual(len(g.hand), 1)  # once each turn

    def fx_gimbal(self):
        g, _ = seat("Gimbal, Gremlin Prodigy")
        g._fire_simple("end")
        g._fresh()
        grem = next(b for b in g.bodies if b.token)
        self.assertEqual((g.nb, grem.p), (2, 1))

    def fx_hakbal(self):
        g, _ = seat("Hakbal of the Surging Soul")
        g.hand = [g.plans[0]]  # a Forest
        attack(g)
        self.assertEqual((len(g.lands), len(g.hand)), (1, 0))

    def fx_jace(self):
        g, _ = seat("Jace, Multiverse Architect")
        g._activate()
        self.assertEqual(len(g.hand), 2)

    def fx_kasla(self):
        g, _ = seat("Kasla, the Broken Halo", spells=("Sol Ring",), cond_p=1.0)
        put(g, "Sol Ring")
        self.assertEqual(len(g.hand), 1)
        self.assertIn("scry 2", simcards.describe(g.cplans[0].sim)["reads"][-1])

    def fx_ms_bumbleflower(self):
        g, bee = seat("Ms. Bumbleflower", spells=("Sol Ring",))
        put(g, "Sol Ring")
        self.assertEqual(len(g.hand), 0)  # the opponent draws, not me (the regex read "I draw")
        self.assertEqual(ctr_total(g), 1)

    def fx_rootha(self):
        g, _ = seat("Rootha, Mastering the Moment", spells=("Lightning Bolt",))
        g._fire_simple("begin_combat")
        self.assertEqual(g.nb, 1)
        put(g, "Lightning Bolt")
        g._fire_simple("begin_combat")
        self.assertEqual(g.nb, 2)

    def fx_sarah_jane(self):
        g, _ = seat("Sarah Jane Smith", spells=("Sol Ring", "Mind Stone"), cond_p=1.0)
        put(g, "Sol Ring")
        put(g, "Mind Stone")
        self.assertEqual(g.clues, 1)  # once each turn

    def fx_sidar_jabari(self):
        g, _ = seat("Sidar Jabari of Zhalfir", spells=("Silverblade Paladin",), cond_p=1.0)
        g.hand = [g.plans[0]]
        g.grave = [next(p for p in g.plans if p.name == "Silverblade Paladin")]
        stack(g, 1, "Knight", 2, 2)
        attack(g)
        self.assertEqual(len(g.hand), 1)  # loot: one in, one out
        self.assertIn("Silverblade Paladin", [b.name for b in g.bodies])  # Sidar connected: a Knight came back

    def fx_fourth_doctor(self):
        g, _ = seat("The Fourth Doctor", spells=("Sol Ring",), cond_p=1.0)
        put(g, "Sol Ring")
        self.assertEqual(g.food, 1)
        g._land_in(g.plans[0], False)
        self.assertEqual(g.food, 2)

    def fx_winter(self):
        g, _ = seat("Winter, Cynical Opportunist")
        n = len(g.lib)
        attack(g)
        self.assertEqual(len(g.lib), n - 3)

    def fx_yshtola(self):
        g, _ = seat("Y'shtola, Night's Blessed", spells=("Sol Ring",), cond_p=1.0)
        put(g, "Sol Ring")
        self.assertEqual(([o.life for o in g.opps], g.life), ([38, 38, 38], 42))
        g._fire_simple("end")
        self.assertEqual(len(g.hand), 0)
        g.opps[0].hurt(2, 1, g.k)
        g._fire_simple("end")
        self.assertEqual(len(g.hand), 1)  # an opponent lost 4 this turn

    def fx_zimone_infinite(self):
        g, z = seat("Zimone, Infinite Analyst", spells=("Sol Ring",), cond_p=1.0)
        put(g, "Sol Ring")
        self.assertEqual(z.ctr, 2)

    # ---------------------------------------------------------------- "beyond" tier, the readable part
    def fx_disa(self):
        g, _ = seat("Disa the Restless", spells=("Tarmogoyf",))
        goyf = next(p for p in g.plans if p.name == "Tarmogoyf")
        g.lib = [goyf]
        g.mill(1, g.k)  # a Lhurgoyf card into my graveyard from the library: it comes to the battlefield
        self.assertIn("Tarmogoyf", [b.name for b in g.bodies])
        self.assertEqual(g.grave, [])

    def fx_anikthea(self):
        g, _ = seat("Anikthea, Hand of Erebos")
        b = playtest._Body(None, "Shrine", 1, 2, 2, 0, frozenset({"spirit"}), frozenset({"creature", "enchantment"}), True)
        g._enter_body(b)
        g._fresh()
        self.assertTrue(b.kw & MENACE)

    def fx_cloud(self):
        g, _ = seat("Cloud, Ex-SOLDIER")
        attack(g)
        self.assertEqual((len(g.hand), g.treasure), (1, 0))  # power 4: no Treasure

    def fx_davros(self):
        g, _ = seat("Davros, Dalek Creator")
        g._fire_simple("end")
        self.assertEqual(g.nb, 1)
        g.opps[0].hurt(3, 1, g.k)
        g._fire_simple("end")
        self.assertEqual(g.nb, 2)

    def fx_doctor_doom(self):
        g, doom = seat("Doctor Doom, King of Latveria")
        g._fire_simple("begin_combat")
        g._fresh()
        self.assertTrue(doom.kw & MENACE)

    def fx_felothar(self):
        g, fel = seat("Felothar the Steadfast")
        g.hand = [g.plans[0]]
        stack(g, 1, "Soldier", 1, 1)
        mana(g, 3)
        self.assertTrue(act(g, fel, "draw"))
        self.assertEqual((len(g.hand), g.nb), (1, 1))  # drew one (a floor), discarded one; the token went

    def fx_frodo(self):
        g, _ = seat("Frodo, Adventurous Hobbit", "Sam, Loyal Attendant", cond_p=1.0)
        attack(g)
        self.assertEqual(len(g.hand), 0)
        g._gain(3)
        attack(g)
        self.assertEqual(len(g.hand), 1)

    def fx_hazel(self):
        g, hazel = seat("Hazel of the Rootbloom")
        sim = hazel.plan.sim
        self.assertTrue(any(a.effect == "mana" and a.extra["cost"]["other"] for a in sim.abilities))
        self.assertEqual(hazel.plan.acts, ())  # a cost the pilot can't pay: never used

    def fx_invisible_woman(self):
        g, _ = seat("Invisible Woman", spells=("Sol Ring",))
        g._fire_simple("begin_combat")
        self.assertEqual(g.nb, 1)
        put(g, "Sol Ring")
        g._fire_simple("begin_combat")
        self.assertEqual(g.nb, 2)  # a 0/3 Wall

    def fx_kaust(self):
        g, _ = seat("Kaust, Eyes of the Glade", cond_p=1.0)
        attack(g)
        self.assertEqual(len(g.hand), 1)

    def fx_killian(self):
        g, _ = seat("Killian, Decisive Mentor", spells=("Sylvan Library",), blockers=[[3, 3, 0, 3]])
        for o in g.opps:
            o.board.append([3, 3, 0, 3, None])
        put(g, "Sylvan Library")
        self.assertEqual(sum(len(o.frozen) for o in g.opps), 1)

    def fx_saheeli(self):
        g, _ = seat("Saheeli, Radiant Creator", spells=("Sol Ring",))
        put(g, "Sol Ring")
        self.assertEqual(g.energy, 1)

    def fx_satya(self):
        g, _ = seat("Satya, Aetherflux Genius")
        attack(g)
        self.assertEqual(g.energy, 2)

    def fx_sauron(self):
        g, _ = seat("Sauron, Lord of the Rings")
        army = next((b for b in g.bodies if "army" in b.types), None)
        self.assertIsNotNone(army)
        self.assertEqual((army.p, len(g.lib)), (5, len(g.plans) - 5))

    def fx_shiko(self):
        g, _ = seat("Shiko and Narset, Unified", spells=("Sol Ring", "Mind Stone"), cond_p=1.0)
        put(g, "Sol Ring")
        self.assertEqual(len(g.hand), 0)
        put(g, "Mind Stone")
        self.assertEqual(len(g.hand), 1)

    def fx_stella_lee(self):
        g, _ = seat("Stella Lee, Wild Card", spells=("Sol Ring", "Mind Stone"))
        put(g, "Sol Ring")
        put(g, "Mind Stone")
        self.assertEqual((len(g.hand), len(g.impulse)), (1, 1))

    def fx_terra(self):
        g, terra = seat("Terra, Herald of Hope")
        n = len(g.lib)
        g._fire_simple("begin_combat")
        g._fresh()
        self.assertEqual((len(g.lib), bool(terra.kw & FLYING)), (n - 2, True))

    def fx_thirteenth_doctor(self):
        g, _ = seat("The Thirteenth Doctor", spells=("Sol Ring",), cond_p=1.0)
        put(g, "Sol Ring")
        self.assertEqual(ctr_total(g), 1)

    def fx_tidus(self):
        g, _ = seat("Tidus, Yuna's Guardian", cond_p=1.0)
        attack(g)
        self.assertEqual(len(g.hand), 1)

    def test_every_commander_forge_reads_has_a_fixture(self):
        cdb = helpers.cdb()
        with db.connect() as con:
            decks = wotcdecks.load(cdb, con)
        read = set()
        for d in decks:
            for c in (d["info"]["card"], d["info"].get("partner")):
                if c and simcards.compile_card(cdb, c, d["info"]).reader in ("forge", "both"):
                    read.add(c["name"])
        self.assertEqual(sorted(read - set(FIXTURES)), [])
        self.assertEqual(sorted(set(FIXTURES) - read), [])

    def test_the_tier_list_is_the_researchs(self):
        with open(TIERS) as f:
            rows = json.load(f)["rows"]
        self.assertEqual(len(rows), 79)
        self.assertEqual({r[3] for r in rows}, {"today", "step1", "beyond"})


FIXTURES = {
    "Sam, Loyal Attendant": Cards.fx_sam, "Tegwyll, Duke of Splendor": Cards.fx_tegwyll,
    "Heroes in a Half Shell": Cards.fx_heroes, "Captain America, Team Leader": Cards.fx_captain_america,
    "Morska, Undersea Sleuth": Cards.fx_morska, "Olivia, Opulent Outlaw": Cards.fx_olivia,
    "Temmet, Naktamun's Will": Cards.fx_temmet, "Eshki, Temur's Roar": Cards.fx_eshki,
    "Éowyn, Shieldmaiden": Cards.fx_eowyn, "Yasmin Khan": Cards.fx_yasmin, "Neyali, Suns' Vanguard": Cards.fx_neyali,
    "Commodore Guff": Cards.fx_commodore_guff, "Dogmeat, Ever Loyal": Cards.fx_dogmeat,
    "Dr. Madison Li": Cards.fx_dr_madison_li, "Ellivere of the Wild Court": Cards.fx_ellivere,
    "Omo, Queen of Vesuva": Cards.fx_omo, "Quintorius, History Chaser": Cards.fx_quintorius,
    "Rose Tyler": Cards.fx_rose_tyler, "T'Challa, the Black Panther": Cards.fx_tchalla,
    "Teval, the Balanced Scale": Cards.fx_teval, "Yuma, Proud Protector": Cards.fx_yuma,
    "Zinnia, Valley's Voice": Cards.fx_zinnia,
    "Admiral Brass, Unsinkable": Cards.fx_admiral_brass, "Aminatou, Veil Piercer": Cards.fx_aminatou,
    "Dina, Essence Brewer": Cards.fx_dina, "Gimbal, Gremlin Prodigy": Cards.fx_gimbal,
    "Hakbal of the Surging Soul": Cards.fx_hakbal, "Jace, Multiverse Architect": Cards.fx_jace,
    "Kasla, the Broken Halo": Cards.fx_kasla, "Ms. Bumbleflower": Cards.fx_ms_bumbleflower,
    "Rootha, Mastering the Moment": Cards.fx_rootha, "Sarah Jane Smith": Cards.fx_sarah_jane,
    "Sidar Jabari of Zhalfir": Cards.fx_sidar_jabari, "The Fourth Doctor": Cards.fx_fourth_doctor,
    "Winter, Cynical Opportunist": Cards.fx_winter, "Y'shtola, Night's Blessed": Cards.fx_yshtola,
    "Zimone, Infinite Analyst": Cards.fx_zimone_infinite,
    "Anikthea, Hand of Erebos": Cards.fx_anikthea, "Disa the Restless": Cards.fx_disa, "Cloud, Ex-SOLDIER": Cards.fx_cloud,
    "Davros, Dalek Creator": Cards.fx_davros, "Doctor Doom, King of Latveria": Cards.fx_doctor_doom,
    "Felothar the Steadfast": Cards.fx_felothar, "Frodo, Adventurous Hobbit": Cards.fx_frodo,
    "Hazel of the Rootbloom": Cards.fx_hazel, "Invisible Woman": Cards.fx_invisible_woman,
    "Kaust, Eyes of the Glade": Cards.fx_kaust, "Killian, Decisive Mentor": Cards.fx_killian,
    "Saheeli, Radiant Creator": Cards.fx_saheeli, "Satya, Aetherflux Genius": Cards.fx_satya,
    "Sauron, Lord of the Rings": Cards.fx_sauron, "Shiko and Narset, Unified": Cards.fx_shiko,
    "Stella Lee, Wild Card": Cards.fx_stella_lee, "Terra, Herald of Hope": Cards.fx_terra,
    "The Thirteenth Doctor": Cards.fx_thirteenth_doctor, "Tidus, Yuna's Guardian": Cards.fx_tidus,
    "Caesar, Legion's Emperor": None,
}


def fx_caesar(self):
    g, _ = seat("Caesar, Legion's Emperor")
    stack(g, 1, "Soldier", 1, 1)
    attack(g)  # sacrifice the token; two Soldiers tapped and attacking, or a card, or damage: the engine picks
    self.assertTrue(g.nb >= 2 or len(g.hand) >= 1 or any(o.life < 40 for o in g.opps))


FIXTURES["Caesar, Legion's Emperor"] = fx_caesar
for _name, _fn in FIXTURES.items():
    setattr(Cards, "test_" + "".join(ch if ch.isalnum() else "_" for ch in _name.lower()), _fn)


if __name__ == "__main__":
    unittest.main()
