"""Viewer checks. Run from the repo root:  py web/test_web.py

1. Every file the page loads exists (scripts, styles, fonts, sprites, Art's UI kit).
2. Every sprite frame and animation the viewer names exists in design/sprites.
3. The demo run matches CONTRACTS.md v1 on every field the viewer reads.
4. The platformer level is playable (node): see test_platform.mjs and test_physics_reach.mjs.
   The market screen reads prices right: test_market.mjs. Rare goods logbook notes: test_curio.mjs. Moments: test_moments.mjs. His life (the book): test_life.mjs.
5. Run text never reaches the page as HTML (no innerHTML in the viewer code).
"""
import json
import os
import re
import shutil
import subprocess
import unittest

WEB = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(WEB)
SPR = os.path.join(ROOT, "design", "sprites")


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return f.read()


class Files(unittest.TestCase):
    def test_index_refs_exist(self):
        html = read(WEB, "index.html")
        for ref in re.findall(r'(?:src|href)="([^"#:]+)"', html):
            self.assertTrue(os.path.exists(os.path.normpath(os.path.join(WEB, ref))), ref)

    def test_parallax_layers_exist(self):
        base = os.path.join(ROOT, "design", "world", "parallax")
        meta = json.loads(read(base, "parallax.json"))
        for f in [meta["street"]] + [layer["image"] for layer in meta["layers"]]:
            self.assertTrue(os.path.exists(os.path.join(base, f)), f)

    def test_deep_places(self):
        # the Fossil Dig and the Deep Stream (design/tools/make_deep.py): every picture is there and the right size
        base = os.path.join(ROOT, "design", "deep")
        meta = json.loads(read(base, "deep.json"))

        def size(name):
            with open(os.path.join(base, f"{name}.png"), "rb") as f:
                head = f.read(24)
            return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
        for name, frames in [("dig", 31), ("fall", meta["fall"]["frames"]), ("surface", meta["surface"]["frames"]), ("glow", 2), ("bottle", 2),
                             ("kept", len(meta["kept"]["at"]))]:
            (w, h), (fw, fh) = size(name), meta[name]["frame"]
            self.assertEqual((w % fw, h % fh), (0, 0), name)
            self.assertGreaterEqual((w // fw) * (h // fh), frames, name)
            self.assertLessEqual(max(w, h), 2048, f"{name}: too big for an old phone")
        self.assertEqual(len(meta["dig"]["bones"]), 30)
        for name in ["cave", "spring"]:
            self.assertGreater(size(name)[0], 0)

    def test_upper_places(self):
        # the upper two layers (design/tools/make_upper.py) and the street (make_street.py)
        base = os.path.join(ROOT, "design", "upper")
        meta = json.loads(read(base, "upper.json"))

        def size(path):
            with open(path, "rb") as f:
                head = f.read(24)
            return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
        for name in ["walls", "trim"]:
            self.assertEqual((size(os.path.join(base, f"{name}.png"))[0], meta[name]["x"], meta[name]["y"]), (960, 0, 66), name)
        for name in ["glow", "eyes"]:
            (w, h), (fw, fh) = size(os.path.join(base, f"{name}.png")), meta[name]["frame"]
            self.assertEqual((w % fw, h % fh, (w // fw) * (h // fh)), (0, 0, 2), name)
        # his curios are drawn at shelf size: one picture pixel per world pixel, or they flicker as the camera moves
        self.assertEqual(size(os.path.join(base, "curios.png")), (10 * len(meta["curios"]["names"]), 10))
        self.assertNotRegex(read(WEB, "js", "world.js"), r"setScale\(0\.\d+\)")
        # every quiet colour has a name the viewer knows, and no two share a colour
        art = read(WEB, "js", "levelart.js")
        for name, colour in meta["soft"].items():
            self.assertRegex(colour, r"^#[0-9a-f]{6}$")
            self.assertRegex(art, rf"\b{name}\b")
        self.assertEqual(len(set(meta["soft"].values())), len(meta["soft"]))
        for name in ["street", "counters", "lights"]:
            self.assertEqual(size(os.path.join(ROOT, "design", "world", "parallax", f"{name}.png")), (960, 68), name)

    def test_scripts_parse(self):
        # Regression (22 Dec): a name declared twice in main.js left the whole site blank.
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        for f in sorted(os.listdir(os.path.join(WEB, "js"))):
            if f.endswith(".js"):
                run = subprocess.run([node, "--check", "--input-type=module"], input=read(WEB, "js", f),
                                     capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(run.returncode, 0, f"{f}: {run.stderr}")

    def test_how_page_and_front_door(self):
        html = read(WEB, "how.html")
        for ref in re.findall(r'(?:src|href)="([^"#:]+)"', html):
            self.assertTrue(os.path.exists(os.path.normpath(os.path.join(WEB, ref))) or ref.startswith("../ops/published/"), ref)
        for sheet in re.findall(r'data-sheet="([a-z]+)" data-f="([a-z_0-9]+)"', html):
            self.assertIn(sheet[1], json.loads(read(SPR, f"{sheet[0]}.json"))["frames"], sheet)
        front = read(ROOT, "index.html")
        self.assertIn('url=web/', front)
        self.assertNotIn('/Moleman/web/"', front.split("og:image")[0], "the front door is relative, for a custom domain")
        for f in ["share.png", "favicon.png"]:
            self.assertTrue(os.path.exists(os.path.join(WEB, f)), f)

    def test_post_office_is_resolved_before_use(self):
        # Regression (13 Dec): the visit counter stored the post office PROMISE in `office`, so office.open was
        # undefined and the letter window always said "closed". It must be awaited through one shared promise.
        main = read(WEB, "js", "main.js")
        self.assertNotIn("office = office ||", main)
        self.assertIn("office = await getOffice();", main)

    def test_small_print(self):
        # The small print stays true: its links exist, it is linked from the page and the How page,
        # it says the words are AI-generated and the coins fake, and it names every key the viewer stores.
        html = read(WEB, "legal.html")
        for ref in re.findall(r'(?:src|href)="([^"#:]+)"', html):
            self.assertTrue(os.path.exists(os.path.normpath(os.path.join(WEB, ref))), ref)
        self.assertIn("AI-generated", html)
        self.assertIn("fake", html)
        self.assertIn('href="legal.html"', read(WEB, "index.html"))
        self.assertIn('href="legal.html"', read(WEB, "how.html"))
        js = "".join(read(WEB, "js", f) for f in os.listdir(os.path.join(WEB, "js")) if f.endswith(".js"))
        self.assertNotIn("document.cookie", js)
        # the letters section (visitor letters): retention, the IP fingerprint, the processors, age, rights, contact
        self.assertIn('id="letters"', html)
        letters = html.split('id="letters"')[1].split("</section>")[0]
        for must in ["200 characters", "7 days", "1 day after reading", "fingerprint", "Cloudflare", "Anthropic",
                     "GitHub", "Wikipedia", "Under 16", "hello@mortimerthemole.com", "Report this letter"]:
            self.assertIn(must, letters, "small print letters section must say: " + must)
        self.assertIn('href="legal.html#letters"', read(WEB, "index.html"))
        # the visit counter: cookieless tally, no identifiers, honest about what it keeps
        self.assertIn('id="counter"', html)
        counter = html.split('id="counter"')[1].split("</section>")[0]
        for must in ["No IP address", "no cookie", "90 days", "Do Not Track", "Cloudflare", "legitimate interest"]:
            self.assertIn(must, counter, "small print counter section must say: " + must)
        self.assertNotIn("localStorage", read(WEB, "js", "visits.js"))
        self.assertNotIn("sessionStorage", read(WEB, "js", "visits.js"))
        keys = set(re.findall(r"'(moleman\.[a-z]+)'", js))
        self.assertTrue(keys)
        for k in keys:
            self.assertIn(k, html, "small print must list stored key " + k)

    def test_css_refs_exist(self):
        css = read(WEB, "viewer.css")
        for ref in re.findall(r"url\('([^']+)'\)", css):
            self.assertTrue(os.path.exists(os.path.normpath(os.path.join(WEB, ref))), ref)
        tokens = os.path.join(ROOT, "design", "ui", "tokens.css")
        for ref in re.findall(r"url\('([^']+)'\)", read(tokens)):
            self.assertTrue(os.path.exists(os.path.join(ROOT, "design", "ui", ref)), ref)

    def test_assets(self):
        for f in ["vendor/phaser.min.js", "demo/ledger.jsonl", "demo/state.json"]:
            self.assertTrue(os.path.exists(os.path.join(WEB, f)), f)


class Sprites(unittest.TestCase):
    def sheet(self, name):
        return json.loads(read(SPR, f"{name}.json"))

    def test_mortimer_anims(self):
        anims = self.sheet("mortimer")["animations"]
        for a in ["idle", "walk", "dig", "carry", "sleep", "write", "draw", "build", "celebrate", "sulk", "eat", "eat_root"]:
            self.assertIn(a, anims)

    def test_feelings_and_ui(self):
        fe = self.sheet("feelings")
        ui = self.sheet("ui")
        for f in ["joy", "calm", "wonder", "rattled", "flat", "hungry"]:
            self.assertIn(f, fe["animations"])
            self.assertIn(f"{f}_portrait", fe["frames"])
        for s in ["energy", "fullness", "joy", "calm", "wonder"]:
            self.assertIn(f"icon_{s}", ui["frames"])
            self.assertIn(f"fill_{s}", ui["frames"])
            self.assertIn(s, ui["meta"]["stats"])
        self.assertIn("bar_frame", ui["frames"])

    def test_world_sheets(self):
        tr = self.sheet("traders")["animations"]
        for t in ["pip", "bram", "vole"]:
            self.assertIn(f"{t}_idle", tr)
            self.assertIn(f"{t}_talk", tr)
        goods = self.sheet("goods")["frames"]
        for g in ["worm", "root", "pebble", "crystal", "fossil", "trinket", "jewel"]:
            self.assertIn(g, goods)
        self.assertIn("crack", self.sheet("tiles")["frames"])

    def test_town_and_visitor(self):
        town = json.loads(read(ROOT, "design", "town", "town.json"))
        self.assertTrue(os.path.exists(os.path.join(ROOT, "design", "town", town["image"])))
        self.assertIn("home_x", town)
        for p in town["places"]:
            self.assertTrue({"x", "caption"} <= set(p))
        anims = self.sheet("visitor")["animations"]
        self.assertIn("visitor_idle", anims)
        self.assertIn("visitor_walk", anims)

    def test_scene_background(self):
        board = os.path.join(ROOT, "design", "style-board")
        meta = json.loads(read(board, "scene-bg.json"))
        self.assertTrue(os.path.exists(os.path.join(board, meta["background"])))
        for k in [f"gallery-{i}" for i in (1, 2, 3)] + [f"book-{i}" for i in range(1, 6)]:
            self.assertIn(k, meta["overlays"])
            self.assertTrue(os.path.exists(os.path.join(board, f"{k}.png")), k)


class Contract(unittest.TestCase):
    FIELDS = ["v", "tick", "day", "action", "thought", "accepted", "event", "result", "kind", "project",
              "letters", "coins", "debt", "energy", "fullness", "feelings", "mood", "deltas", "net_worth", "world"]

    def test_demo_ledger_v1(self):
        lines = read(WEB, "demo", "ledger.jsonl").splitlines()
        self.assertGreater(len(lines), 24)
        for i, line in enumerate(lines):
            d = json.loads(line)
            self.assertEqual(d["v"], 1)
            for f in self.FIELDS:
                self.assertIn(f, d, f"line {i + 1}: {f}")
            self.assertEqual(set(d["feelings"]), {"joy", "calm", "wonder"})
            if d["project"]:
                for f in ["id", "kind", "title", "steps"]:
                    self.assertIn(f, d["project"])
        self.assertTrue(any(json.loads(x)["letters"] for x in lines), "demo has a creator letter")

    def test_demo_has_workshop_data(self):
        """Section 4: drawings come as strokes and pages as blocks (once Engine PR 12 is in)."""
        lines = [json.loads(x) for x in read(WEB, "demo", "ledger.jsonl").splitlines()]
        strokes = [s for d in lines if d["project"] for s in (d["project"].get("strokes") or [])]
        blocks = [d["project"]["block"] for d in lines if d["project"] and d["project"].get("block")]
        self.assertTrue(strokes, "demo has drawing strokes")
        self.assertTrue(blocks, "demo has page blocks")
        colours = {"ink", "soil", "clay", "cream", "moss", "sky", "gold", "rose"}
        for s in strokes:
            self.assertIn(s.get("color", "ink"), colours)
        for b in blocks:
            self.assertIn(b["type"], {"heading", "text", "list", "quote", "marquee"})
        workshop = read(WEB, "js", "workshop.js")
        for c in colours:
            self.assertIn(f"{c}:", workshop.replace(" ", ""), f"colour {c} mapped")

    def test_demo_state_v1(self):
        st = json.loads(read(WEB, "demo", "state.json"))
        self.assertEqual(st["v"], 1)


class Platformer(unittest.TestCase):
    """The underground level and your rabbit's physics (needs node): every secret and dig face can
    be reached, you can get back to the street from everywhere, Mortimer can walk to all his places."""
    def node(self, script):
        import shutil
        import subprocess
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        out = subprocess.run([node, os.path.join(WEB, script)], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr + out.stdout)

    def test_live_pacing(self):
        self.node("test_pace.mjs")

    def test_market(self):
        self.node("test_life.mjs")
        self.node("test_market.mjs")
        self.node("test_curio.mjs")
        self.node("test_neighbours.mjs")
        self.node("test_letters.mjs")
        self.node("test_shop.mjs")
        self.node("test_deep.mjs")
        self.node("test_indoor.mjs")
        self.node("test_habits.mjs")
        self.node("test_talk.mjs")
        self.node("test_errand.mjs")

    def test_one_day_count(self):
        self.node("test_days.mjs")

    def test_moments(self):
        self.node("test_moments.mjs")

    def test_sliding_window(self):
        self.node("test_window.mjs")

    def test_level_and_routes(self):
        self.node("test_platform.mjs")

    def test_played_with_real_physics(self):
        self.node("test_physics_reach.mjs")


class Safety(unittest.TestCase):
    def test_no_html_injection(self):
        for f in os.listdir(os.path.join(WEB, "js")):
            src = read(WEB, "js", f)
            self.assertNotIn("innerHTML", src, f)
            self.assertNotIn("insertAdjacentHTML", src, f)


if __name__ == "__main__":
    unittest.main(verbosity=1)
