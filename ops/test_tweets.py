import datetime as dt
import io
import json
import os
import tempfile
import unittest
import urllib.error
from unittest import mock

from ops import tweets as T

NOW = dt.datetime(2026, 12, 20, 13, 10, tzinfo=T.ZONE)
GOOD = "Pip charges five for a root, which is robbery in a waistcoat, and I resent the waistcoat most."
ON = {"X_POSTING": "on", **{k: "k" for k in T.KEYS}}


def line(tick, thought, hours=2, **more):
    ts = (NOW - dt.timedelta(hours=hours)).astimezone(dt.timezone.utc)
    return {"tick": tick, "thought": thought, "brain": "claude", "accepted": True, "ts": f"{ts:%Y-%m-%dT%H:%M:%SZ}", **more}


class GuardTest(unittest.TestCase):
    def reason(self, l, *others):
        return T.Guard([l, *others]).blocked(l)

    def test_a_plain_thought_may_go(self):
        self.assertIsNone(self.reason(line(500, GOOD)))

    def test_letters_stay_home(self):
        visit = line(400, "Quiet.", post_visit=[{"code": "abcdef", "user": "Bingus Smith", "text": "what is your favourite part of the house"}])
        self.assertEqual(self.reason(line(448, GOOD), visit), "near a letter")
        self.assertIsNone(self.reason(line(449, GOOD), visit))
        self.assertEqual(self.reason(line(900, "I suspect bingus of taste."), visit), "a visitor's name")
        self.assertEqual(self.reason(line(900, "The favourite part of the house is the floor."), visit), "a letter's words")
        for t in ("The Benefactor has taste.", "A stranger's letter, which is flattery.", "It came with a wax seal."):
            self.assertEqual(self.reason(line(900, t)), "about a letter", t)

    def test_sealed_letters_keep_him_quiet_longer(self):
        sealed = line(400, "Quiet.", private_read=["abc"])
        self.assertEqual(self.reason(line(640, GOOD), sealed), "near a letter")
        self.assertIsNone(self.reason(line(641, GOOD), sealed))

    def test_the_whole_thought_is_checked_not_only_the_cut(self):
        l = line(900, GOOD + " The Benefactor would agree.")
        self.assertEqual(T.Guard([l]).blocked(l, GOOD), "about a letter")

    def test_names_links_handles_and_the_backup_brain(self):
        self.assertEqual(self.reason(line(1, "I resent Andy Dalton on principle.")), "an unknown name")
        self.assertEqual(self.reason(line(1, "Dalton has opinions about soil.")), "an unknown name")
        for t in ("My page is mortimer.html today.", "Ask @pip about it.", "See https://x.com now.", "A #mole of taste."):
            self.assertEqual(self.reason(line(1, t)), "odd characters", t)
        self.assertEqual(self.reason(line(1, GOOD, brain="fallback")), "not his own words")
        self.assertEqual(self.reason(line(1, "I could murder that shrew.")), "a grim word")


class PickTest(unittest.TestCase):
    def test_cuts_are_whole_sentences_that_stand_alone(self):
        got = list(T.cuts("Energy is high. " + GOOD + " It was a good root and I would do it all over again tomorrow."))
        self.assertIn(GOOD, got)
        self.assertFalse(any(g.startswith("It was") for g in got))
        self.assertTrue(all(T.MIN_LEN <= len(g) <= T.MAX_LEN for g in got))

    def test_fresh_and_never_twice(self):
        ls = [line(500, GOOD), line(501, GOOD, plan=True)]
        first = T.pick(ls, [], NOW)
        self.assertEqual((first["tick"], first["text"]), (500, GOOD))
        self.assertIsNone(T.pick(ls, [first], NOW))                       # same words on the next tick
        self.assertIsNone(T.pick([line(500, GOOD, hours=30)], [], NOW))   # stale
        self.assertIsNone(T.pick([line(500, "Energy is high, so I shall dig the next layer and then rest.")], [], NOW))

    def test_slots(self):
        at = lambda h: T.slot(NOW.replace(hour=h))
        self.assertEqual([at(8), at(9), at(11), at(12), at(13), at(23)],
                         [None, "2026-12-20 09", "2026-12-20 09", None, "2026-12-20 13", "2026-12-20 21"])


class PostTest(unittest.TestCase):
    def setUp(self):
        self.run_dir = tempfile.mkdtemp()
        with open(os.path.join(self.run_dir, "ledger.jsonl"), "w") as f:
            for l in (line(500, GOOD), line(510, "A nap is a tactical withdrawal, and the soil has never once complained about it.")):
                f.write(json.dumps(l) + "\n")
        self.sent = []

    def go(self, env=ON, now=NOW, answer=("99", None)):
        def sender(text, keys):
            self.assertEqual(T.load_posts(self.run_dir)[-1]["text"], text)     # written down before it is sent
            self.sent.append(text)
            return answer
        return T.post(self.run_dir, env, now, sender)

    def test_off_by_default(self):
        for env in ({}, {**ON, "X_POSTING": ""}, {**ON, "X_POSTING": "preview"}):
            self.assertIn("off", self.go(env))
        self.assertIn("X_API_SECRET", self.go({**ON, "X_API_SECRET": ""}))
        self.assertEqual(self.sent, [])
        self.assertFalse(os.path.exists(os.path.join(self.run_dir, T.FILE)))

    def test_one_per_slot(self):
        self.go()
        self.go()
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(T.load_posts(self.run_dir)[0]["id"], "99")
        self.go(now=NOW + dt.timedelta(hours=4))
        self.assertEqual(len(set(self.sent)), 2)

    def test_a_failure_is_never_retried(self):
        self.assertIn("::warning::", self.go(answer=(None, "no clear answer")))
        self.go()
        self.assertEqual(len(self.sent), 1)

    def test_a_broken_memory_keeps_him_quiet(self):
        with open(os.path.join(self.run_dir, T.FILE), "w") as f:
            f.write("{oops")
        with self.assertRaises(ValueError):
            self.go()
        self.assertEqual(self.sent, [])


class SendTest(unittest.TestCase):
    def test_signature_against_an_independent_reference(self):
        # the expected value was made with openssl, not with this code
        keys = {"X_API_KEY": "ck", "X_API_SECRET": "cs&", "X_ACCESS_TOKEN": "at", "X_ACCESS_SECRET": "as+"}
        self.assertIn('oauth_signature="aW6ISZkbEBuPBKnegeRDsAI7sLM%3D"', T.auth_header(keys, nonce="n0", stamp=1700000000))

    def test_request_and_answers(self):
        keys = {k: "secret-value" for k in T.KEYS}
        with mock.patch("urllib.request.urlopen", return_value=io.BytesIO(b'{"data":{"id":"7","text":"hi"}}')) as u:
            self.assertEqual(T.send(GOOD, keys), ("7", None))
            req = u.call_args[0][0]
            self.assertEqual((req.full_url, req.method, json.loads(req.data)), (T.URL, "POST", {"text": GOOD}))
        for code, word in ((401, "keys"), (402, "credit"), (403, "Read and write"), (500, "said no")):
            err = urllib.error.HTTPError(T.URL, code, "x", {}, io.BytesIO(b""))
            with mock.patch("urllib.request.urlopen", side_effect=err):
                pid, why = T.send(GOOD, keys)
            self.assertIsNone(pid)
            self.assertIn(word, why)
            self.assertNotIn("secret-value", why)
        with mock.patch("urllib.request.urlopen", side_effect=TimeoutError):
            self.assertIn("no clear answer", T.send(GOOD, keys)[1])


if __name__ == "__main__":
    unittest.main()
