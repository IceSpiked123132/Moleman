import json
import os
import re
import tempfile
import unittest

from ops import pages


class PagesTest(unittest.TestCase):
    def make(self, projects):
        run = tempfile.mkdtemp()
        os.makedirs(os.path.join(run, "projects"))
        for p in projects:
            with open(os.path.join(run, "projects", f"{p['id']:03d}.json"), "w") as f:
                json.dump(p, f)
        return run, tempfile.mkdtemp()

    def test_renders_pages_and_escapes_everything(self):
        evil = '<script>alert(1)</script><img src=x onerror=alert(1)> "q"'
        run, out = self.make([
            {"id": 3, "kind": "build_page", "title": "mortimer.html", "last_tick": 9,
             "pages": [{"n": 1, "blocks": [{"type": "heading", "text": evil, "style": "rainbow"},
                                           {"type": "list", "text": "a | <b>b</b>", "style": "border"},
                                           {"type": "marquee", "text": "hi", "style": "nope"}]}],
             "blocks": [{"type": "text", "text": "wip", "style": "blink"}]},
            {"id": 4, "kind": "write", "title": "book"},                      # not a page: ignored
            {"id": 5, "kind": "build_page", "title": "../../etc", "pages": [], "blocks": []},   # nothing yet: skipped
        ])
        self.assertEqual(pages.render(run, out), 2)
        self.assertEqual(sorted(os.listdir(out)), [".nojekyll", "003-mortimer", "index.html"])
        d = os.path.join(out, "003-mortimer")
        self.assertEqual(sorted(os.listdir(d)), ["index.html", "page-1.html", "page-2.html"])
        first = open(os.path.join(d, "page-1.html"), encoding="utf8").read()
        newest = open(os.path.join(d, "index.html"), encoding="utf8").read()
        self.assertIn("UNDER CONSTRUCTION", newest)
        self.assertNotIn("UNDER CONSTRUCTION", first)
        for doc in (first, newest, open(os.path.join(out, "index.html"), encoding="utf8").read()):
            self.assertNotRegex(doc, r"<script|<img|<iframe|<form|<object|<embed|<[a-z]+ [^>]*\bon[a-z]+=")
            self.assertIn("Content-Security-Policy", doc)
        self.assertIn("&lt;script&gt;", first)
        self.assertIn("&lt;b&gt;b&lt;/b&gt;", first)
        self.assertIn('class="marquee"', first)          # an unknown style falls back to plain

    def test_front_door_when_empty_and_old_files_go(self):
        run, out = self.make([])
        open(os.path.join(out, "stale.html"), "w").close()
        os.makedirs(os.path.join(out, ".git"))
        self.assertEqual(pages.render(run, out), 0)
        self.assertEqual(sorted(os.listdir(out)), [".git", ".nojekyll", "index.html"])
        self.assertIn("still digging", open(os.path.join(out, "index.html")).read())

    def test_slug_is_safe(self):
        self.assertEqual(pages.slug("../../Etc/Passwd.html", 7), "007-etc-passwd")
        self.assertEqual(pages.slug("???", 12), "012-site")


if __name__ == "__main__":
    unittest.main()
