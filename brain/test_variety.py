"""Tests for the 22 Dec personality changes: sentence shapes, worn skeletons, step angles, soul flip-flops."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "engine"))
sys.path.insert(1, ROOT)
import world as W  # noqa: E402
from brain import checks, plan, prompt, soul, voice, workshop  # noqa: E402
from brain.test_brain import view_of  # noqa: E402


class Shapes(unittest.TestCase):
    def test_hint_is_deterministic_and_varies(self):
        self.assertEqual(voice.shape_hint(10), voice.shape_hint(10))
        self.assertGreater(len({voice.shape_hint(t).split(",")[0] for t in range(60)}), 8)

    def test_skeleton_and_worn_chains(self):
        self.assertEqual(voice.skeleton("The lamp has been sulking at me."), "det-noun-aux")
        self.assertIsNone(voice.skeleton("Rain on the tiles. Typical."))
        self.assertIsNone(voice.worn_chain("The soil waits. I plan to win."))
        self.assertEqual(voice.worn_chain("Late, and I intend to nap."), "and i intend to")

    def test_heavy_opener_only_when_it_matters(self):
        st = W.new_state(1)
        self.assertEqual(voice.heavy_opener("Rent is paid and the purse sulks.", st), "rent is")
        st["fullness"] = 10
        self.assertIsNone(voice.heavy_opener("My stomach has filed a complaint.", st))

    def test_check_flags_repeated_skeleton_and_message_carries_shape(self):
        st = W.new_state(1)
        st["thoughts"] = ["The lamp has been quiet.", "The chair has been rude.", "The roof has been dull."]
        view = view_of(st)
        probs = checks.problems({"thought": "The window has been sulking at the sill again.", "choice": view["options"][0]["id"]}, view)
        self.assertTrue(any("began" in p for p in probs))
        self.assertIn("Shape of this thought", prompt.user_message(view))

    def test_town_news_reaches_the_prompt(self):
        st = W.new_state(1)
        st["tick"] = 5
        st["news"] = [{"tick": 5, "kind": "event", "text": "Cold snap: worms are scarce."}]
        self.assertIn("Cold snap", prompt.user_message(view_of(st)))


class TraderQuote(unittest.TestCase):
    def test_quote_offered_every_fourth_tick_only(self):
        st = {"tick": 8, "last": ['Sold 3 worm to Pip for 9 coins. Pip says: "Quick, look at these buttons!"']}
        self.assertEqual(voice.trader_quote(st), ("Pip", "Quick, look at these buttons!"))
        self.assertIn("buttons", voice.quote_hint(st))
        st["tick"] = 9
        self.assertIsNone(voice.quote_hint(st))
        self.assertIsNone(voice.quote_hint({"tick": 8, "last": ["Dug layer 1."]}))


class StepAngles(unittest.TestCase):
    def test_hint_shows_last_lines_and_an_angle(self):
        st = {"projects": [{"id": 3, "title": "The Chair", "steps": 5, "lines": ["a leg", "another leg"]}]}
        out = workshop.step_hints(st)
        self.assertEqual(len(out), 1)
        self.assertIn("another leg", out[0])
        self.assertEqual(workshop.step_hints({"projects": [{"id": 1, "title": "x", "steps": 1, "lines": []}]}), [])


class SoulFlips(unittest.TestCase):
    def test_counts_falls(self):
        arc = [{"stage": s} for s in (2, 3, 2, 3, 2, 3, 2)]
        self.assertEqual(soul.flip_flops({"arc": arc}), 3)
        self.assertEqual(soul.flip_flops({"arc": [{"stage": 1}, {"stage": 2}]}), 0)

    def test_third_fall_lets_it_go(self):
        s = soul.new_soul()
        arc = [{"day": d, "stage": st, "text": "t"} for d, st in enumerate((2, 3, 2, 3, 2, 3, 2))]
        s["entries"].append({"id": "m1", "stage": 2, "text": "t", "key": "pip", "word": "Pip", "born": 1, "since": 5,
                             "last": 6, "acted": 0, "score": 0, "acts": 5, "arc": arc})
        st = {"soul": s}
        plan = soul.prepare(st, [], 9)
        self.assertEqual(plan["soul"]["entries"], [])
        self.assertEqual(plan["changes"][0]["to"], 0)


if __name__ == "__main__":
    unittest.main()


class Habits29Dec(unittest.TestCase):
    def test_no_sample_sentences_to_copy(self):
        hints = " ".join(voice.shape_hint(t) for t in range(200))
        self.assertNotIn('for example "', hints)
        self.assertNotIn("general", hints + prompt.system_prompt())

    def test_status_openers_and_which_tail_are_flagged(self):
        self.assertEqual(voice.state_opener("Energy is full and the soil waits."), "energy is")
        self.assertEqual(voice.state_opener("Peckish, and the lamp can wait."), "peckish")
        self.assertIsNone(voice.state_opener("The lamp can wait."))
        st = W.new_state(1)
        st["thoughts"] = ["Pip sells string, which is a crime."]
        view = view_of(st)
        probs = checks.problems({"thought": "Bram naps on his bench, which is no surprise.",
                                 "choice": view["options"][0]["id"]}, view)
        self.assertTrue(any(", which" in p for p in probs))

    def test_planned_rest_is_dropped_when_he_is_fresh(self):
        reply = {"choice": "d1", "then": [{"choice": "r1"}, {"choice": "d2"}]}
        self.assertEqual(plan.tidy(dict(reply), 3, 96)["then"], [{"choice": "d2"}])
        self.assertEqual(len(plan.tidy(dict(reply), 3, 30)["then"]), 2)
