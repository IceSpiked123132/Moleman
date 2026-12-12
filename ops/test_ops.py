"""Checks for ops/publish.py. Run: py -m unittest discover -s ops -t .

Each test builds a throwaway repo (with a bare "origin") in a temp folder, so nothing here touches
your real clone or GitHub.
"""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from ops import publish as P


def sh(cwd, *args):
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


class PublishTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.origin = os.path.join(self.tmp, "origin.git")
        self.root = os.path.join(self.tmp, "Moleman")
        sh(self.tmp, "git", "init", "-q", "--bare", "-b", "main", self.origin)
        sh(self.tmp, "git", "clone", "-q", self.origin, self.root)
        for k, v in (("user.name", "t"), ("user.email", "t@example.com")):
            sh(self.root, "git", "config", k, v)
        sh(self.root, "git", "checkout", "-q", "-b", "main")
        with open(os.path.join(self.root, ".gitignore"), "w") as f:
            f.write("runs/\n")
        sh(self.root, "git", "add", ".")
        sh(self.root, "git", "commit", "-q", "-m", "init")
        sh(self.root, "git", "push", "-q", "-u", "origin", "main")
        run = os.path.join(self.root, "runs", "first")
        os.makedirs(os.path.join(run, "projects"))
        self.write(run, "ledger.jsonl", '{"v": 1, "tick": 1, "thought": "Worms are a currency of the heart."}\n')
        self.write(run, "state.json", json.dumps({"v": 1, "tick": 50, "coins": 120}))
        self.write(run, "diary.md", "Day 3. Pip looked at me funny.\n")
        self.write(run, "inbox.txt", "a letter he has not read yet\n")
        self.write(run, "projects/001.json", '{"v": 1, "id": 1}')
        self.run_dir = run
        self.saved = (P.ROOT, P.RUNS, P.OUT)
        P.ROOT, P.RUNS, P.OUT = self.root, os.path.join(self.root, "runs"), os.path.join(self.root, "ops", "published")

    def tearDown(self):
        P.ROOT, P.RUNS, P.OUT = self.saved
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, base, rel, text):
        with open(os.path.join(base, rel), "w", encoding="utf8") as f:
            f.write(text)

    def test_publish_commits_and_pushes_only_public_files(self):
        self.assertEqual(P.main(["first"]), 0)
        pushed = sh(self.origin, "git", "ls-tree", "-r", "--name-only", "main").splitlines()
        self.assertIn("ops/published/first/ledger.jsonl", pushed)
        self.assertIn("ops/published/first/state.json", pushed)
        self.assertIn("ops/published/first/diary.md", pushed)
        self.assertIn("ops/published/first/projects/001.json", pushed)
        self.assertIn("ops/published/index.json", pushed)
        self.assertFalse(any("inbox" in p or p.startswith("runs/") for p in pushed))
        msg = sh(self.origin, "git", "log", "-1", "--format=%s", "main")
        self.assertEqual(msg, "OPS: publish run first (day 3, tick 50)")
        idx = json.load(open(os.path.join(P.OUT, "index.json")))
        self.assertEqual(idx["latest"], "first")
        self.assertEqual(idx["runs"][0]["src"], "ops/published/first/")

    def test_second_publish_with_no_change_makes_no_commit(self):
        P.main(["first"])
        n = sh(self.root, "git", "rev-list", "--count", "HEAD")
        P.main(["first"])
        self.assertEqual(sh(self.root, "git", "rev-list", "--count", "HEAD"), n)

    def test_new_ticks_reach_origin(self):
        P.main(["first"])
        with open(os.path.join(self.run_dir, "ledger.jsonl"), "a") as f:
            f.write('{"v": 1, "tick": 2}\n')
        P.main(["first"])
        text = sh(self.origin, "git", "show", "main:ops/published/first/ledger.jsonl")
        self.assertEqual(len(text.splitlines()), 2)

    def test_refuses_anything_that_looks_like_a_key(self):
        self.write(self.run_dir, "diary.md", "oops GEMINI key AIza" + "x" * 35 + "\n")
        self.assertEqual(P.main(["first"]), 1)
        self.assertFalse(os.path.exists(os.path.join(P.OUT, "first")))

    def test_refuses_off_main(self):
        sh(self.root, "git", "checkout", "-q", "-b", "other")
        self.assertEqual(P.main(["first"]), 1)
        self.assertFalse(os.path.exists(os.path.join(P.OUT, "first")))

    def test_missing_run_and_bad_name(self):
        self.assertEqual(P.main(["nope"]), 1)
        self.assertEqual(P.main(["../etc"]), 2)

    def test_check_mode_touches_no_git(self):
        self.assertEqual(P.main(["first", "--check"]), 0)
        self.assertTrue(os.path.isfile(os.path.join(P.OUT, "first", "ledger.jsonl")))
        self.assertEqual(sh(self.root, "git", "rev-list", "--count", "HEAD"), "1")

    def test_published_ledger_keeps_last_days_plus_totals(self):
        lines = []
        for tick in range(24 * 5):          # five game days
            day = tick // 24 + 1
            dig = tick % 6 == 0
            lines.append({"v": 1, "tick": tick, "day": day, "accepted": True, "kind": "market" if dig else "workshop",
                          "event": "found" if dig else "project_step",
                          "action": {"action": "dig", "layer": 2} if dig else {"action": "write"},
                          "result": "Dug layer 2 (-12 energy), found 2 worm, 1 crystal." if dig else "Write.",
                          "deltas": {"coins": 0}})
        self.write(self.run_dir, "ledger.jsonl", "".join(json.dumps(l) + "\n" for l in lines))
        self.assertEqual(P.main(["first", "--check"]), 0)
        out = os.path.join(P.OUT, "first")
        short = [json.loads(l) for l in open(os.path.join(out, "ledger.jsonl"))]
        self.assertEqual({l["day"] for l in short}, {3, 4, 5})
        self.assertEqual(short[0]["tick"], 48)
        self.assertEqual(len(open(os.path.join(out, "ledger-all.jsonl")).readlines()), 120)
        t = json.load(open(os.path.join(out, "totals.json")))
        self.assertEqual(t["digs"], {"1": 0, "2": 20, "3": 0})
        self.assertEqual(t["finds"], {"worm": 40, "crystal": 20})
        self.assertEqual((t["ticks"], t["ledger_from_tick"], t["ledger_from_day"]), (120, 48, 3))

    def test_site_url(self):
        sh(self.root, "git", "remote", "set-url", "origin", "https://github.com/IceSpiked123132/Moleman.git")
        self.assertEqual(P.site_url("first"),
                         "https://icespiked123132.github.io/Moleman/web/?src=../ops/published/first/")


if __name__ == "__main__":
    unittest.main()
