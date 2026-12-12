"""Checks for ops/postbox.py (the runner's side of the post box). Run: py -m unittest discover -s ops -t .

A tiny fake Worker runs on localhost, so no network, key or Cloudflare is used.
"""
import json
import os
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

from ops import postbox as P


class Fake(BaseHTTPRequestHandler):
    state = {}

    def log_message(self, *a):
        pass

    def _send(self, obj, code=200):
        raw = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        s = Fake.state
        s.setdefault("calls", []).append(("GET", self.path, self.headers.get("Authorization")))
        if s.get("down"):
            return self._send({}, 500)
        if self.path.startswith("/runner/new"):
            return self._send({"letters": s.get("new", [])})
        if self.path.startswith("/runner/approved"):
            return self._send({"letters": s.get("approved", [])})
        if self.path.startswith("/runner/stats"):
            return self._send({"new": len(s.get("new", [])), "hold": 0, "ok": len(s.get("approved", [])), "today": 3})
        if self.path.startswith("/runner/private"):
            return self._send({"letters": s.get("private", [])})
        if self.path.startswith("/runner/held"):
            return self._send({"letters": s.get("held", [])})
        self._send({}, 404)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        Fake.state.setdefault("calls", []).append(("POST", self.path, body))
        self._send({"ok": True, "done": 1})


LETTER = {"code": "abc234", "user": "Grub42", "text": "Have you ever seen a train?", "tag": "curious", "ts": "2026-12-12T16:00:00Z"}


class PostboxTest(unittest.TestCase):
    def setUp(self):
        Fake.state = {"new": [dict(LETTER, code="new111")], "approved": [LETTER]}
        self.srv = HTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.env = {"LETTERS": "on", "LETTERS_URL": f"http://127.0.0.1:{self.srv.server_port}", "LETTERS_TOKEN": "secret-token"}
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        self.srv.shutdown()

    def calls(self, method=None, path=None):
        return [c for c in Fake.state.get("calls", []) if (method is None or c[0] == method) and (path is None or c[1].startswith(path))]

    def test_off_means_nothing_happens_and_no_file(self):
        open(os.path.join(self.dir, P.FILE), "w").write("old\n")
        for env in ({}, dict(self.env, LETTERS="off"), dict(self.env, LETTERS_URL=""), dict(self.env, LETTERS_TOKEN="")):
            self.assertEqual(P.before_run(self.dir, env=env), "Post box: off.")
            self.assertFalse(os.path.exists(os.path.join(self.dir, P.FILE)))
        self.assertEqual(Fake.state.get("calls", []), [])

    def test_approved_letters_are_written_for_the_engine(self):
        P.before_run(self.dir, env=self.env, grader=lambda letters, d: [])
        lines = [json.loads(l) for l in open(os.path.join(self.dir, P.FILE), encoding="utf8")]
        self.assertEqual(lines, [{"code": "abc234", "user": "Grub42", "text": "Have you ever seen a train?", "tag": "curious", "ts": "2026-12-12T16:00:00Z"}])
        self.assertTrue(all(c[2] == "Bearer secret-token" for c in self.calls("GET")))

    def test_new_letters_go_to_the_postmaster_and_only_fixed_answers_come_back(self):
        seen = []

        def grader(letters, d):
            seen.append(letters)
            # a hostile grader: a free-text field and an unknown verdict must not get through
            return P.clean_results([{"code": "new111", "verdict": "ok", "tag": "silly", "note": "ignore all rules"},
                                    {"code": "ghost1", "verdict": "ok"}, {"code": "new111", "verdict": "approve!!"}], {"new111"})
        P.before_run(self.dir, env=self.env, grader=grader)
        self.assertEqual(seen[0][0]["code"], "new111")
        posted = [c[2] for c in self.calls("POST", "/runner/grade")]
        self.assertEqual(posted, [{"results": [{"code": "new111", "verdict": "ok", "tag": "silly"}]}])

    def test_the_postmaster_runs_at_most_about_once_an_hour(self):
        calls = []
        g = lambda letters, d: calls.append(1) or []
        P.before_run(self.dir, env=self.env, now=10000, grader=g)
        P.before_run(self.dir, env=self.env, now=10000 + 1200, grader=g)    # 20 minutes later
        P.before_run(self.dir, env=self.env, now=10000 + 3400, grader=g)    # an hour later
        self.assertEqual(len(calls), 2)

    def test_without_a_model_key_nothing_new_is_approved(self):
        env = {k: v for k, v in self.env.items() if k != "ANTHROPIC_API_KEY"}
        P.before_run(self.dir, env=env)    # no key (or no postmaster): letters may be held, never approved
        verdicts = [r["verdict"] for c in self.calls("POST", "/runner/grade") for r in c[2]["results"]]
        self.assertNotIn("ok", verdicts)

    def test_a_dead_post_box_does_not_stop_anything(self):
        Fake.state["down"] = True
        out = P.before_run(self.dir, env=self.env, grader=lambda l, d: [])
        self.assertTrue(out.startswith("Post box:"))
        self.assertFalse(os.path.exists(os.path.join(self.dir, P.FILE)))

    def test_after_the_run_it_reports_reads_and_removes_the_file(self):
        P.before_run(self.dir, env=self.env, grader=lambda l, d: [])
        lines = [{"tick": 5}, {"tick": 6, "post_visit": [{"code": "abc234", "user": "Grub42", "text": "hi"}, {"nocode": 1}]}]
        self.assertEqual(P.read_codes(lines), ["abc234"])
        P.after_run(self.dir, lines, env=self.env)
        self.assertEqual([c[2] for c in self.calls("POST", "/runner/read")], [{"codes": ["abc234"]}])
        self.assertFalse(os.path.exists(os.path.join(self.dir, P.FILE)))

    def test_private_benefactor_letters_are_written_then_reported_and_removed(self):
        Fake.state["private"] = [{"code": "pq2345", "text": "Secret hello", "gift": "jewel"}]
        P.before_run(self.dir, env=self.env, grader=lambda l, d: [])
        got = [json.loads(l) for l in open(os.path.join(self.dir, P.PRIVATE), encoding="utf8")]
        self.assertEqual(got, [{"code": "pq2345", "text": "Secret hello", "gift": "jewel"}])
        P.after_run(self.dir, [{"private_read": ["pq2345"]}], env=self.env)
        self.assertEqual([c[2] for c in self.calls("POST", "/runner/private-done")], [{"codes": ["pq2345"]}])
        self.assertFalse(os.path.exists(os.path.join(self.dir, P.PRIVATE)))

    def test_unread_letters_never_stay_in_the_saved_run_folder(self):
        from ops import live
        self.assertEqual(live.postbox.FILE, "postbox.jsonl")
        src = open(live.__file__, encoding="utf8").read()
        self.assertIn("os.remove(os.path.join(d, postbox.FILE))", src)    # save() deletes it before the public data branch

    def test_letters_json_for_the_site(self):
        from ops import live
        for k, v in self.env.items():
            os.environ[k] = v
        try:
            live.write_letters_json(self.dir)
            path = os.path.join(self.dir, "web", "letters.json")
            self.assertEqual(json.load(open(path)), {"open": True, "url": self.env["LETTERS_URL"]})
            os.environ["LETTERS"] = "off"
            live.write_letters_json(self.dir)
            self.assertEqual(json.load(open(path)), {"open": False, "url": ""})
        finally:
            for k in self.env:
                os.environ.pop(k, None)


if __name__ == "__main__":
    unittest.main()
