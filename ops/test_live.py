"""Checks for ops/live.py (the 24/7 run). Run: py -m unittest discover -s ops -t .

Each test makes a throwaway repo with a bare "origin" in a temp folder and runs Mortimer on the rule brain,
so no model, key, network or real GitHub is used.
"""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from ops import live as L

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sh(cwd, *args):
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


class LiveTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.origin = os.path.join(self.tmp, "origin.git")
        self.root = os.path.join(self.tmp, "Moleman")
        sh(self.tmp, "git", "init", "-q", "--bare", "-b", "main", self.origin)
        sh(self.tmp, "git", "clone", "-q", self.origin, self.root)
        for k, v in (("user.name", "t"), ("user.email", "t@example.com")):
            sh(self.root, "git", "config", k, v)
        sh(self.root, "git", "checkout", "-q", "-b", "main")
        for d in ("engine", "brain", "ops", "web"):
            shutil.copytree(os.path.join(REPO, d), os.path.join(self.root, d),
                            ignore=shutil.ignore_patterns("__pycache__", "published", "vendor", "fonts", "demo"))
        os.makedirs(os.path.join(self.root, ".github", "workflows"))
        open(os.path.join(self.root, ".github", "workflows", "x.yml"), "w").close()
        with open(os.path.join(self.root, ".gitignore"), "w") as f:
            f.write("runs/\n__pycache__/\n")
        sh(self.root, "git", "add", ".")
        sh(self.root, "git", "commit", "-q", "-m", "init")
        sh(self.root, "git", "push", "-q", "-u", "origin", "main")
        self.main_sha = sh(self.root, "git", "rev-parse", "HEAD")
        self.saved = L.ROOT
        L.ROOT = self.root
        os.environ["RUNNER_TEMP"] = self.tmp
        os.environ.pop("GITHUB_STEP_SUMMARY", None)
        os.environ.pop("LETTER", None)

    def tearDown(self):
        L.ROOT = self.saved
        os.environ.pop("RUNNER_TEMP", None)
        os.environ.pop("LETTER", None)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def burst(self, ticks=3):
        L.load()
        L.run(ticks, 10, "heuristic", None)
        L.save()

    def test_two_hours_keep_one_commit_and_never_touch_main(self):
        self.burst(3)
        self.assertEqual(L.health(), 0)
        self.burst(3)
        self.assertEqual(L.health(), 0)
        L.load()
        self.assertEqual(L.current_tick(), 6)
        self.assertEqual(sh(self.origin, "git", "rev-list", "--count", L.BRANCH), "1")   # no history
        self.assertEqual(sh(self.origin, "git", "rev-parse", "main"), self.main_sha)      # main untouched
        self.assertEqual(sh(self.root, "git", "status", "--porcelain"), "")             # checkout untouched
        files = sh(self.origin, "git", "ls-tree", "-r", "--name-only", L.BRANCH).splitlines()
        self.assertIn("state.json", files)
        self.assertIn("ledger.jsonl", files)
        self.assertIn("day 1, tick 6", sh(self.origin, "git", "log", "-1", "--format=%s", L.BRANCH))

    def test_site_publishes_only_what_the_page_needs(self):
        for rel, yes in (("index.html", True), (".nojekyll", True), ("web/index.html", True), ("web/js/main.js", True),
                         ("design/sprites/mortimer.png", True), ("design/ui/tokens.css", True), ("design/sprites/mortimer.json", True),
                         ("docs/STATUS.md", False), ("reviews/x.md", False), ("CONTRACTS.md", False), ("engine/world.py", False),
                         ("brain/hostile_letters.json", False), ("design/tools/make_ui_kit.py", False), ("design/style-board/README.md", False),
                         (".github/workflows/mortimer.yml", False), ("postbox/worker.js", False), ("ops/live.py", False)):
            self.assertEqual(L.publishable(rel), yes, rel)

    def test_site_letters_json_replaces_the_committed_default(self):
        for k in ("LETTERS", "LETTERS_URL"):
            os.environ.pop(k, None)
        os.makedirs(os.path.join(self.root, "web"), exist_ok=True)
        with open(os.path.join(self.root, "web", "letters.json"), "w") as f:
            f.write('{"open": false, "url": ""}')
        sh(self.root, "git", "add", "-A")
        sh(self.root, "git", "commit", "-q", "-m", "letters")
        dest = os.path.join(self.tmp, "_site")
        L.site(dest)
        self.assertEqual(json.load(open(os.path.join(dest, "web", "letters.json"))), {"open": False, "url": ""})
        self.assertFalse(os.path.exists(os.path.join(dest, "docs")))
        os.environ.update(LETTERS="on", LETTERS_URL="https://post.example/")
        try:
            L.site(dest)       # no secret needed for the site build
            self.assertEqual(json.load(open(os.path.join(dest, "web", "letters.json"))), {"open": True, "url": "https://post.example"})
        finally:
            os.environ.pop("LETTERS", None)
            os.environ.pop("LETTERS_URL", None)

    def test_a_letter_can_be_removed_on_request(self):
        L.load()
        d = L.run_dir()
        text = "Have you ever seen a train in the dark?"
        line = {"tick": 3, "thought": "Trains, hm.", "post_visit": [{"code": "abc234", "user": "Grub42", "text": text},
                                                                      {"code": "zzz999", "user": "Moss", "text": "another long letter here"}]}
        reply = {"tick": 5, "post_replies": [{"code": "abc234", "reply": "I have, once, in a dream about trains."}]}
        with open(os.path.join(d, "ledger.jsonl"), "w") as f:
            f.write(json.dumps(line) + "\n" + json.dumps(reply) + "\n")
        with open(os.path.join(d, "state.json"), "w") as f:
            json.dump({"tick": 3, "news": [{"kind": "visitor", "code": "abc234", "body": text, "text": f'From "Grub42": "{text}"'}],
                       "postbox": {"kept": [{"code": "abc234", "user": "Grub42", "text": text}, {"code": "zzz999", "user": "Moss", "text": "x"}],
                                   "recent": [{"code": "abc234", "user": "Grub42", "text": text, "tick": 3, "until": 291}],
                                   "asks": [{"code": "abc234", "user": "Grub42", "topic": "train", "since": 3, "tries": 0}]}}, f)
        with open(os.path.join(d, "diary.md"), "w") as f:
            f.write(f"- Letter: {text}\n")
        with self.assertRaises(SystemExit):
            L.redact("bad")
        L.redact("abc234")
        led, rep = [json.loads(x) for x in open(os.path.join(d, "ledger.jsonl")).read().splitlines()]
        self.assertEqual(rep["post_replies"][0]["reply"], L.REMOVED)
        kept = json.load(open(os.path.join(d, "state.json")))["postbox"]["kept"]
        self.assertEqual([k["code"] for k in kept], ["zzz999"])        # keepsake copy gone, others stay
        self.assertEqual(json.load(open(os.path.join(d, "state.json")))["postbox"]["recent"], [])
        self.assertEqual(json.load(open(os.path.join(d, "state.json")))["postbox"]["asks"], [])
        self.assertEqual(led["post_visit"][0], {"code": "abc234", "user": "removed", "text": L.REMOVED})
        self.assertEqual(led["post_visit"][1]["user"], "Moss")          # other letters untouched
        for name in ("state.json", "diary.md"):
            self.assertNotIn(text, open(os.path.join(d, name)).read())
        self.assertIn(L.REMOVED, open(os.path.join(d, "diary.md")).read())
        json.load(open(os.path.join(d, "state.json")))                   # still valid JSON

    def test_steps_only_passed_when_engine_has_it(self):
        L.load()
        L.run(2, 10, "heuristic", None, steps=2)   # this engine copy may or may not know --steps; either way he moves
        self.assertEqual(L.current_tick(), 2)
        self.assertEqual(L.engine_has("--max-calls"), True)
        self.assertEqual(L.engine_has("--no-such-flag"), False)

    def test_due_spacing_keeps_one_chain(self):
        L.load()                                   # no data branch yet: always his turn
        self.assertTrue(L.due(15))
        self.burst(1)
        L.load()                                   # just saved: a second chain stands down
        self.assertFalse(L.due(15))
        import time
        self.assertTrue(L.due(15, now=time.time() + 16 * 60))   # 16 minutes later it is his turn again
        out = os.path.join(self.tmp, "gh_out")
        os.environ["GITHUB_OUTPUT"] = out
        try:
            L.due(15)
        finally:
            os.environ.pop("GITHUB_OUTPUT")
        self.assertEqual(open(out).read(), "due=false\n")

    def test_letter_reaches_him(self):
        os.environ["LETTER"] = "Have you ever seen a train?"
        self.burst(1)
        st = json.load(open(os.path.join(L.run_dir(), "state.json")))
        self.assertEqual(st["inbox"][-1]["text"], "Have you ever seen a train?")

    def test_site_has_live_run_but_no_inbox_or_workflows(self):
        os.environ["LETTER"] = "hello"
        self.burst(2)
        dest = os.path.join(self.tmp, "_site")
        L.site(dest)
        pub = os.path.join(dest, "ops", "published")
        self.assertTrue(os.path.isfile(os.path.join(pub, "live", "ledger.jsonl")))
        self.assertTrue(os.path.isfile(os.path.join(pub, "live", "state.json")))
        self.assertFalse(os.path.exists(os.path.join(pub, "live", "inbox.txt")))
        self.assertFalse(os.path.exists(os.path.join(dest, ".github")))
        self.assertFalse(os.path.exists(os.path.join(dest, "engine")))      # code and notes stay in the repo
        self.assertTrue(os.path.isfile(os.path.join(dest, "web", "index.html")))
        self.assertTrue(os.path.isfile(os.path.join(pub, "live", "ledger-all.jsonl")))
        self.assertEqual(json.load(open(os.path.join(pub, "live", "totals.json")))["ticks"], 2)
        idx = json.load(open(os.path.join(pub, "index.json")))
        self.assertEqual(idx["latest"], "live")

    def test_health_fails_when_no_tick(self):
        L.load()
        with open(L.health_file(), "w") as f:
            json.dump({"lines": 0, "exit": 1, "brain": "claude"}, f)
        self.assertEqual(L.health(), 1)
        self.assertIn("exit code 1", open(os.path.join(self.tmp, "mortimer-issue.md")).read())

    def test_health_fails_when_model_is_down(self):
        self.burst(2)
        path = os.path.join(L.run_dir(), "ledger.jsonl")
        lines = [json.loads(l) for l in open(path)]
        with open(path, "w") as f:
            for l in lines:
                l["brain"] = "fallback"
                f.write(json.dumps(l) + "\n")
        with open(L.health_file(), "w") as f:
            json.dump({"lines": 0, "exit": 0, "brain": "claude"}, f)
        self.assertEqual(L.health(), 1)

    def test_save_refuses_key_shaped_text(self):
        self.burst(1)
        with open(os.path.join(L.run_dir(), "diary.md"), "a") as f:
            f.write("sk-ant-" + "a" * 30 + "\n")
        with self.assertRaises(SystemExit):
            L.save()


if __name__ == "__main__":
    unittest.main()
