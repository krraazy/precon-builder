"""The whole audit (pcb.audit.run), its plain-text report, and precon.py --audit."""
import contextlib
import io
import os
import re
import tempfile
import unittest
from unittest import mock

import precon
from pcb import audit, pool, net
from pcb.audit import report, tags
from tests import helpers

LIST = """Commander
1 Teysa Karlov

Deck
1 Barrow-Downs (LTC) 358
1 Sol Ring
1 Saw in Half
1 Viscera Seer
1 Blood Artist
1 Skullclamp
1 Pitiless Plunderer
1 Bitterblossom
18 Swamp
17 Plains
"""


def run(text=LIST, combos=(), **k):
    k = dict(dict(bracket=3, role="accelerator", module="aristocrats"), **k)
    return audit.run(helpers.cdb(), text, find_combos=lambda info, deck: None if combos is None else list(combos), **k)


class Report(unittest.TestCase):
    def test_reads_top_down(self):
        a = run()
        text = report.render(a)
        marks = [a.result.verdict.capitalize(), "What to look at", "Mana curve", "How it should play out", "Lands",
                 "Ramp", "Card advantage", "Removal", "Table-wide effects", "The plan", "Cards to confirm",
                 "Not measured"]
        at = [re.search(r"^%s" % re.escape(m), text, re.M | re.I).start() for m in marks]
        self.assertEqual(at, sorted(at))
        self.assertIn("Primer v3.1", text)

    def test_every_count_shows_its_cards_and_mana_values(self):
        text = report.render(run())
        self.assertIn("Viscera Seer", text)
        self.assertIn("Bojuka Bog (written as Barrow-Downs)", text)
        self.assertRegex(text, r"Fast ramp: 1, aim for 8 or more \(too few\)")
        self.assertIn("All at one or two mana", text)
        self.assertRegex(text, r"Cards that win the game.*\n(.*\n)*?.*No mana value target")

    def test_words_stay_plain(self):
        self.assertNotRegex(report.render(run()), r"\b(LOW|HIGH|ON|MV|WD|P1|B3|dial|leak|tagger|up_shift|accelerator)\b")

    def test_findings_read_on_their_own(self):
        text = report.render(run())
        top = text[text.index("What to look at"):text.index("Mana curve")]
        self.assertIn("Card advantage that works on its own: you have 0", re.sub(r"\s+", " ", top))
        self.assertNotIn("Two mana is your tallest bar: you have", top)

    def test_no_empty_claims(self):
        text = report.render(run())
        self.assertNotIn("no target (on target)", text)
        removal = text[text.index("\nRemoval\n"):text.index("\nTable-wide effects\n")]
        self.assertNotIn("No mana value target", removal)  # those lines are about cost or speed already

    def test_the_risk_fits_the_finding(self):
        text = re.sub(r"\s+", " ", report.render(run(LIST + "5 Wasteland\n1 Temple of Silence\n1 Scoured Barrens\n"
                                                     "1 Orzhov Basilica\n1 Path of Ancestry\n")))
        self.assertIn("Lands that enter tapped: you have 5, aim for up to 4. You'll often play a turn behind.", text)

    def test_violations_name_the_cards(self):
        text = report.render(run(LIST + "1 Counterspell\n1 Black Lotus\n"))
        self.assertIn("Cards outside your colors: Counterspell.", text)
        self.assertIn("Cards that aren't legal: Black Lotus.", text)
        self.assertIn("Your deck has 46 cards. It needs exactly 100.", text)

    def test_unread_card_is_shown_first_class(self):
        text = report.render(run(LIST + "1 Viscera Sear\n"))
        self.assertIn("Did you mean Viscera Seer", text)

    def test_unreachable_combo_check_is_said(self):
        self.assertIn("two-card combos weren't checked", report.render(run(combos=None)))

    def test_unchecked_combos_never_read_as_none(self):
        self.assertIn("Two-card combos: not checked", report.render(run(combos=None, bracket=4)))

    def test_combo_lookup_keeps_the_extra_requirement(self):
        answer = {"results": {"included": [{"uses": [{"card": {"name": "A"}}, {"card": {"name": "B"}}], "produces": [],
                                            "requires": [{"template": {"name": "Creature with Persist"}}]}]}}
        with mock.patch.object(net, "post_json", return_value=answer):
            got = pool.find_combos({"card": helpers.card("Teysa Karlov"), "partner": None}, [])
        self.assertEqual(got[0]["requires"], ["Creature with Persist"])

    def test_combo_lookup_reads_every_wording_of_a_game_ending_combo(self):
        def got(*produces):
            answer = {"results": {"included": [{"uses": [{"card": {"name": "A"}}, {"card": {"name": "B"}}],
                                                "produces": [{"feature": {"name": p}} for p in produces]}]}}
            with mock.patch.object(net, "post_json", return_value=answer):
                return pool.find_combos({"card": helpers.card("Teysa Karlov"), "partner": None}, [])[0]["infinite"]
        # Blitzwing, Cruel Tormentor + Scytheclaw, as Commander Spellbook words it: once read as no combo at all
        self.assertTrue(got("Near-infinite lifeloss for target opponent", "Target opponent loses the game"))
        for one in ("Infinite mana", "Near-infinite lifeloss", "Target opponent loses the game", "Each opponent loses the game",
                    "Win the game", "You win the game", "Lose the game"):
            self.assertTrue(got(one), one)
        self.assertFalse(got("Lifegain", "Card draw"))
        self.assertFalse(got())

    def test_keyword_and_face_names_are_not_tribes(self):
        cdb = helpers.cdb()
        for name, tribes in (("Blitzwing, Cruel Tormentor", []),  # "More Than Meets the Eye" is no Eye tribe
                             ("The Tenth Doctor", []),            # "Time travel" is no Time tribe
                             ("Norman Osborn", []),               # its other face is named Green Goblin
                             ("Krenko, Mob Boss", ["Goblin"]), ("Edgar Markov", ["Vampire"])):
            self.assertEqual(pool.text_tribes(cdb, pool.tribe_text(helpers.card(name))), tribes, name)

    def test_combo_check_gets_the_commander_and_every_card(self):
        seen = {}

        def spy(info, deck):
            seen.update(card=info["card"]["name"], partner=info["partner"], deck={e["name"] for e in deck})
            return []
        audit.run(helpers.cdb(), LIST, bracket=3, role="accelerator", find_combos=spy)
        self.assertEqual((seen["card"], seen["partner"]), ("Teysa Karlov", None))
        self.assertIn("Bojuka Bog", seen["deck"])

    def test_keeping_a_finding_uses_the_number_seen(self):
        a = run(accepted={"targeted": "flavor"})
        f = next(f for f in a.result.findings if f.metric and f.metric.key == "targeted")
        self.assertEqual(f.kind, "accepted")
        with self.assertRaises(ValueError):
            run(accepted={"nonsense": "x"})

    def test_the_audit_never_fetches_anything(self):
        with mock.patch.object(net, "get_json", side_effect=AssertionError("network")):
            run()


class Cli(unittest.TestCase):
    def cli(self, *args, text=LIST, name="deck.txt"):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, name)
            if text is not None:
                with open(path, "w") as f:
                    f.write(text)
            out, err = io.StringIO(), io.StringIO()
            over = os.path.join(d, "card_tags.json")
            with mock.patch("sys.argv", ["precon.py", "--audit", path, *args]), contextlib.redirect_stdout(out), \
                    contextlib.redirect_stderr(err), mock.patch.object(pool, "find_combos", return_value=[]), \
                    mock.patch.object(tags, "OVERRIDES_PATH", over), \
                    mock.patch.object(net, "get_json", side_effect=AssertionError("network")):
                code = 0
                try:
                    precon.main()
                except SystemExit as e:
                    code = e.code
            return code, out.getvalue(), err.getvalue()

    def test_prints_the_audit(self):
        code, out, _ = self.cli("--bracket", "3", "--role", "accelerator", "--module", "aristocrats")
        self.assertEqual(code, 0)
        self.assertIn("Mana curve", out)

    def test_problems_are_one_line(self):
        for args, text, want in ((("--role", "accelerator"), None, "find"),
                                 (("--role", "accelerator"), "1 Sol Ring", "commander"),
                                 (("--role", "accelerator", "--bracket", "5"), LIST, "Bracket 5"),
                                 (("--yes",), LIST, "--role")):
            code, _, _ = self.cli(*args, text=text)
            self.assertIsInstance(code, str, args)
            self.assertNotIn("\n", code)
            self.assertIn(want, code)

    def test_does_not_mix_with_building(self):
        for flag in (["--design"], ["--tune", "3"]):
            code, _, err = self.cli("--role", "accelerator", *flag)
            self.assertEqual(code, 2)
            self.assertIn("--audit", err)

    def test_confirming_a_card_changes_the_count_and_is_remembered(self):
        _, before, _ = self.cli("--role", "accelerator")
        _, after, _ = self.cli("--role", "accelerator", "--confirm", "Saw in Half:targeted=no")
        self.assertIn("Removal: 2, aim", before)
        self.assertIn("Removal: 1, aim", after)

    def test_bad_confirm_and_accept_are_one_line(self):
        for flag in (("--confirm", "Saw in Half"), ("--confirm", "Nope Nope:targeted=no"),
                     ("--confirm", "Sol Ring:rampp=yes"), ("--accept", "nonsense=x"), ("--accept", "size=x"),
                     ("--bracket", "0"), ("--profile", "aggro")):
            code, _, _ = self.cli("--role", "accelerator", *flag)
            self.assertIsInstance(code, str, flag)

    def test_settling_an_archetype_job(self):
        args = ("--role", "accelerator", "--module", "aristocrats")
        self.assertIn("Ways to sacrifice them: 1,", self.cli(*args)[1])
        self.assertIn("Ways to sacrifice them: 0,", self.cli(*args, "--confirm", "Viscera Seer:bucket:outlets=no")[1])

    def test_the_report_says_how_to_settle_a_card(self):
        self.assertIn('--confirm "Saw in Half:targeted=no"', self.cli("--role", "accelerator")[1])

    def test_accept(self):
        _, out, _ = self.cli("--role", "accelerator", "--accept", "targeted=I love these cards")
        self.assertIn("Kept on purpose: I love these cards.", out)


if __name__ == "__main__":
    unittest.main()
