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
        self.assertEqual(sorted(os.listdir(out)), [".nojekyll", "003-mortimer", "index.html", "pages.json"])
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
        self.assertEqual(sorted(os.listdir(out)), [".git", ".nojekyll", "index.html", "pages.json"])
        self.assertIn("still digging", open(os.path.join(out, "index.html")).read())

    def test_slug_is_safe(self):
        self.assertEqual(pages.slug("../../Etc/Passwd.html", 7), "007-etc-passwd")
        self.assertEqual(pages.slug("???", 12), "012-site")


class LookTest(PagesTest):
    def test_sites_differ_and_look_applies(self):
        mk = lambda i, bl: {"id": i, "kind": "build_page", "title": "mortimer.html", "last_tick": i,
                            "pages": [{"n": 1, "blocks": bl}], "blocks": []}
        run, out = self.make([
            mk(1, [{"type": "text", "text": "mine one", "style": "plain"}]),
            mk(2, [{"type": "look", "text": "font=mono palette=night layout=sidebar deco=stars <b>x=1</b>", "style": "plain"},
                   {"type": "callout", "text": "mine two", "style": "glow"}]),
            mk(3, [{"type": "text", "text": "mine three", "style": "plain"}])])
        pages.render(run, out)
        docs = {}
        for d in os.listdir(out):
            if os.path.isdir(os.path.join(out, d)):
                with open(os.path.join(out, d, "index.html"), encoding="utf8") as f:
                    docs[d] = f.read()
        self.assertEqual(len(docs), 3)
        css = [re.search(r"<style>(.*?)</style>", x, re.S).group(1) for x in docs.values()]
        self.assertEqual(len(set(css)), 3)                     # three sites, three different stylesheets
        two = next(x for k, x in docs.items() if k.startswith("002"))
        self.assertIn("--bg:#1c1b3a", two)
        self.assertNotIn("Welcome to", two)
        self.assertNotIn("palette=night", two)                  # the look block is never printed
        self.assertNotIn(".html</h1>", two)

    def test_canned_lines_are_not_published(self):
        run, out = self.make([
            {"id": 7, "kind": "build_page", "title": "grudges.html", "last_tick": 1,
             "pages": [{"n": 1, "blocks": [{"type": "text", "text": "Madame Vole, if you are reading: I saw that.", "style": "plain"}]},
                       {"n": 2, "blocks": [{"type": "text", "text": "Madame Vole, if you are reading: I saw that.", "style": "plain"},
                                           {"type": "text", "text": "a real thought", "style": "plain"}]}], "blocks": []}])
        self.assertEqual(pages.render(run, out), 1)
        with open(os.path.join(out, "007-grudges", "index.html"), encoding="utf8") as f:
            doc = f.read()
        self.assertIn("a real thought", doc)
        self.assertNotIn("I saw that", doc)

    def test_lists_only_what_is_published(self):
        run, out = self.make([
            {"id": 8, "kind": "build_page", "title": "mortimer.html", "last_tick": 1,
             "pages": [{"n": 1, "blocks": [{"type": "text", "text": "Madame Vole, if you are reading: I saw that.", "style": "plain"}]},
                       {"n": 2, "blocks": [{"type": "text", "text": "a real thought", "style": "plain"}]}], "blocks": []},
            {"id": 9, "kind": "build_page", "title": "empty.html", "pages": [], "blocks": []}])
        pages.render(run, out)
        with open(os.path.join(out, "pages.json"), encoding="utf8") as f:
            listed = json.load(f)["sites"]
        self.assertEqual(listed, {"8": {"title": "mortimer.html", "dir": "008-mortimer", "pages": [2]}})
        self.assertTrue(os.path.exists(os.path.join(out, "008-mortimer", "page-2.html")))

    def test_option_lists_match_brain(self):
        from brain import workshop
        self.assertEqual({k: tuple(v) for k, v in pages.OPTIONS.items()}, workshop.LOOK_OPTIONS)


if __name__ == "__main__":
    unittest.main()
