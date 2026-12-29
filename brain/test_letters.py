"""Letters stay with him (brain/letters.py, engine postbox.recent). No network. py -m unittest discover -s brain -t . -v"""
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "engine"))
sys.path.insert(1, ROOT)
import mole  # noqa: E402
import world as W  # noqa: E402
from brain import letters, prompt  # noqa: E402
from brain.providers import HTTPBrain  # noqa: E402
from brain.test_brain import view_of  # noqa: E402

MAIL = [{"code": "aa1111", "user": "Mr Crow", "text": "What do you dream about when taking a nap?", "gift": "candle", "ts": "1"},
        {"code": "bb2222", "user": "Bingus", "text": "What is your favourite part of the house?", "ts": "2"}]
SILENT = "Under the desk the paper becomes a ceiling, which suits my dignity."
ANSWERS = [{"code": "aa1111", "text": "Of a chair, Mr Crow. It never lets me sit."}, {"code": "bb2222", "text": "The exit."}]


def just_read():
    st = W.new_state(1)
    st["tick"] = 100
    W.set_postbox(st, MAIL)
    W.execute(st, None, {"choice": "po"})
    st["tick"] += 1
    return st


def claude(*answers):
    """A brain with canned answers; .sent collects the messages it was shown."""
    left, sent = list(answers), []

    def transport(url, headers, body):
        sent.append(body["messages"][0]["content"])
        return {"content": [{"type": "text", "text": json.dumps(left.pop(0))}]}
    b = HTTPBrain("claude", None, 10, 0, None, transport=transport)
    b.sent = sent
    return b


class Asked(unittest.TestCase):
    def test_unanswered_letters_get_their_own_place(self):
        msg = prompt.user_message(view_of(just_read()))
        self.assertIn('(letter aa1111) Mr Crow wrote: "What do you dream about', msg)
        self.assertIn("never orders", msg)

    def test_answered_letters_are_not_asked_again(self):
        st = just_read()
        r = W.execute(st, None, {"choice": "r1", "replies": ANSWERS})
        self.assertEqual(len(r["post_replies"]), 2)
        self.assertEqual(letters.pending_lines(st), [])

    def test_silence_is_sent_back_once_and_a_reason_is_enough(self):
        st = just_read()
        self.assertIn("Bingus", letters.problem({"thought": SILENT}, st))
        self.assertIsNone(letters.problem({"thought": "Mr Crow and Bingus may wait forever."}, st))
        self.assertIsNone(letters.problem({"thought": SILENT, "replies": ANSWERS}, st))
        st["tick"] += 10
        self.assertIsNone(letters.problem({"thought": SILENT}, st))

    def test_retry_brings_the_answers(self):
        b = claude({"thought": SILENT, "choice": "r1"}, {"thought": SILENT, "choice": "r1", "replies": ANSWERS})
        a = b.decide(view_of(just_read()))
        self.assertEqual(b.calls, 2)
        self.assertIn("passed over it in silence", b.sent[1])
        self.assertEqual({r["code"] for r in a["replies"]}, {"aa1111", "bb2222"})

    def test_a_retry_for_another_reason_keeps_his_answers(self):
        b = claude({"thought": "Maybe the soil will apologise to me today.", "choice": "r1", "replies": ANSWERS},
                   {"thought": SILENT, "choice": "r1"})
        self.assertEqual(len(b.decide(view_of(just_read()))["replies"]), 2)

    def test_no_letters_no_change(self):
        st = W.new_state(1)
        self.assertEqual(letters.block(st), [])
        self.assertIsNone(letters.problem({"thought": SILENT}, st))


class Stays(unittest.TestCase):
    def test_a_letter_comes_back_to_mind_then_fades(self):
        st = just_read()
        W.execute(st, None, {"choice": "r1", "replies": ANSWERS})
        start, early, late = st["tick"], 0, 0
        for t in range(start, start + W.RECALL_TICKS):
            st["tick"] = t
            if letters.on_mind(st):
                early, late = early + (t - start < 48), late + (t - start >= 48)
        self.assertTrue(5 <= early <= 20, early)
        self.assertTrue(4 <= late <= 30, late)
        st["tick"] = start + W.RECALL_TICKS
        self.assertEqual(letters._live(st), [])

    def test_answer_counts_long_after_reading_and_feels_good(self):
        st = just_read()
        st["tick"] += 100
        st["news"] = []
        joy = st["feelings"]["joy"]
        r = W.execute(st, None, {"choice": "r1", "replies": ANSWERS[:1], "keep": ["bb2222"]})
        self.assertEqual(r["post_replies"][0]["code"], "aa1111")
        self.assertEqual(r["post_kept"], ["bb2222"])
        self.assertIn("wrote back to a stranger", [c["cause"] for c in r["mood_causes"]])
        self.assertGreater(st["feelings"]["joy"], joy)

    def test_joy_from_letters_keeps_the_daily_cap(self):
        st = just_read()
        st["postbox"]["day_lift"]["joy"] = W.POST_DAY_CAP["joy"]
        r = W.execute(st, None, {"choice": "r1", "replies": ANSWERS})
        self.assertNotIn("wrote back to a stranger", [c["cause"] for c in r["mood_causes"]])

    def test_old_unanswered_letters_come_back_once(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "ledger.jsonl"), "w") as f:
                for t, m in ((5, MAIL[0]), (9, MAIL[1]), (12, {"code": "cc3333", "user": "removed", "text": "x"})):
                    f.write(json.dumps({"tick": t, "post_visit": [m]}) + "\n")
            st = W.new_state(1)
            st["tick"] = 900
            st["postbox"] = {"read": ["aa1111", "bb2222"], "replied": ["bb2222"]}
            mole.Runner(st, None, "x", d)
            self.assertEqual([e["code"] for e in st["postbox"]["recent"]], ["aa1111"])
            self.assertIn("long ago", "\n".join(letters.pending_lines(st)))
            st["postbox"]["recent"] = []
            mole.Runner(st, None, "x", d)
            self.assertEqual(st["postbox"]["recent"], [])

    def test_unread_letters_stay_out_of_the_saved_state(self):
        st = W.new_state(1)
        W.set_postbox(st, MAIL)
        self.assertNotIn("dream", json.dumps(W.saveable(st)))


if __name__ == "__main__":
    unittest.main()
