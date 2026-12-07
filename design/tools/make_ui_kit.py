"""UI kit (web-ready) and the desktop / phone mockups the Viewer builds from.

Usage:  python design/tools/make_ui_kit.py [--out design/ui]
Writes:
  design/ui/*.png          9-slice pieces at 1x (scale with CSS, image-rendering: pixelated)
  design/ui/tokens.css     colours, fonts, spacing, border-image rules for every piece
  design/ui/tokens.json    the same values for scripts
  design/ui/kit-preview.png, mockup-desktop.png (1920x1080), mockup-phone.png (1170x2532, 3x of 390x844)
"""
import argparse
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
from make_style_board import C, HEX, PALETTE, bayer, build_scene, font  # noqa: E402
from make_feelings_ui import STATS, compose_bar, icon, portrait  # noqa: E402
from make_feelings_ui import joy as joy_face  # noqa: E402

PIECE = 24   # every 9-slice piece is 24x24 with an 8 px slice
SLICE = 8


def grid(w, h, fill=None):
    return [[fill] * w for _ in range(h)]


def to_rgba(g):
    h, w = len(g), len(g[0])
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    img.putdata([(*C[c], 255) if c else (0, 0, 0, 0) for row in g for c in row])
    return img


def frame(outer, lit, shade, inner, w=PIECE, h=PIECE, border=3, round_corners=True):
    """Bevelled frame lit from the upper left: outer ink line, lit top/left, shaded bottom/right."""
    g = grid(w, h)
    for y in range(h):
        for x in range(w):
            if round_corners and (x, y) in {(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)}:
                continue
            if x == 0 or y == 0 or x == w - 1 or y == h - 1:
                g[y][x] = outer
            elif x < border or y < border:
                g[y][x] = lit if (x < border and y >= x) or (y < border and x >= y) else lit
                if x >= w - border or y >= h - border:
                    g[y][x] = shade
            elif x >= w - border or y >= h - border:
                g[y][x] = shade
            else:
                g[y][x] = inner
    return g


def chalkboard():
    g = frame("ink", "topsoil", "clay", "night", border=4)
    g[1][1] = "sand"; g[1][2] = "sand"; g[2][1] = "sand"  # lit corner
    return g


def notebook():
    """Diary notebook page: paper with a berry margin and pale rules every 6 px, a loam cover edge."""
    g = frame("ink", "loam", "clay", "paper", border=2)
    for y in range(2, PIECE - 2):  # the margin line lives in the left border slice, so it never stretches
        g[y][6] = "nose pink"
    return g


def chalk_dust():
    """Repeatable 8x8 chalk haze for the chalkboard interior (CSS background)."""
    g = grid(8, 8, "night")
    for y in range(8):
        for x in range(8):
            if bayer(x, y) < 0.07:
                g[y][x] = "deep slate"
    return g


def notebook_rule():
    """Repeatable 8x8 tile for long pages (CSS background): one pale rule per 8 px line of text."""
    g = grid(8, 8, "paper")
    for x in range(8):
        g[7][x] = "ice"
    return g


def panel():
    g = frame("ink", "stone", "night", "deep slate", border=2)
    return g


def button(state):
    lit, inner, shade = {"normal": ("lamp", "sand", "topsoil"), "hover": ("lamp", "gold", "topsoil"),
                         "pressed": ("topsoil", "sand", "lamp")}[state]
    g = frame("ink", lit, shade, inner, border=2)
    if state == "pressed":  # pressed: light flips to the inside edge, 1 px lower
        g = [grid(PIECE, 1)[0]] + g[:-1]
        for x in range(1, PIECE - 1):
            g[-1][x] = "ink"
    return g


def tag(colour):
    """Small chip for ledger kinds: market / workshop / care."""
    return frame("ink", colour, colour, colour, w=PIECE, h=PIECE, border=1)


PIECES = {
    "panel": panel(),
    "chalkboard": chalkboard(),
    "notebook": notebook(),
    "button": button("normal"),
    "button-hover": button("hover"),
    "button-pressed": button("pressed"),
    "tag-market": tag("gold"),
    "tag-workshop": tag("sky"),
    "tag-care": tag("leaf"),
}

KIND_COLOUR = {"market": "gold", "workshop": "sky", "care": "leaf"}

TOKENS = {
    "pixel": "World renders at 320x180 and scales by whole numbers; UI pieces scale by the same factor (min 2).",
    "fonts": {"pixel": "'Pixelify Sans', 'Silkscreen', monospace",
              "text": "'Atkinson Hyperlegible', system-ui, -apple-system, 'Segoe UI', sans-serif",
              "chalk": "'Pixelify Sans', monospace"},
    "font_sizes_px": {"body": 17, "small": 15, "title": 22, "chalk": 16},
    "space_px": [4, 8, 12, 16, 24, 32],
    "radius_px": 0,
    "colours": {n.replace(" ", "-"): h for n, h, _ in PALETTE},
    "roles": {"bg": "night", "panel": "deep-slate", "text-on-dark": "paper", "text-on-paper": "ink",
              "muted-on-dark": "fog", "muted-on-paper": "stone", "accent": "gold", "danger": "brick",
              "chalk": "paper", "chalk-red": "brick", "link": "sky"},
    "kinds": KIND_COLOUR,
    "stats": {n: HEX[fc] for n, fc, _, _ in STATS},
    "breakpoints_px": {"phone_max": 760},
    "motion": "Each effect under 1 s. Respect prefers-reduced-motion: no shake, no coin pops, frames hold on 0.",
}


def write_css(out):
    lines = ["/* Mortimer UI tokens v0.1, generated by design/tools/make_ui_kit.py. Do not edit by hand. */", ":root {"]
    for n, h, _ in PALETTE:
        lines.append(f"  --c-{n.replace(' ', '-')}: {h};")
    for role, name in TOKENS["roles"].items():
        lines.append(f"  --{role}: var(--c-{name});")
    for k, c in KIND_COLOUR.items():
        lines.append(f"  --kind-{k}: var(--c-{c.replace(' ', '-')});")
    for n, fc, _, _ in STATS:
        lines.append(f"  --stat-{n}: var(--c-{fc.replace(' ', '-')});")
    for k, v in TOKENS["fonts"].items():
        lines.append(f"  --font-{k}: {v};")
    for k, v in TOKENS["font_sizes_px"].items():
        lines.append(f"  --fs-{k}: {v}px;")
    for i, v in enumerate(TOKENS["space_px"]):
        lines.append(f"  --sp-{i + 1}: {v}px;")
    lines.append("  --ui-scale: 3; /* 2 on phones, 3 to 4 on desktop; keep whole numbers */")
    lines.append("}")
    lines.append("")
    lines.append("img.pixel, canvas.pixel, .pixel { image-rendering: pixelated; image-rendering: crisp-edges; }")
    for name in PIECES:
        lines.append(f".ui-{name} {{\n  border-style: solid;\n  border-width: calc({SLICE}px * var(--ui-scale));\n"
                     f"  border-image: url('{name}.png') {SLICE} fill / calc({SLICE}px * var(--ui-scale)) stretch;\n"
                     f"  image-rendering: pixelated;\n}}")
    lines.append(".ui-notebook { background: url('notebook-rule.png') repeat; background-size: calc(8px * var(--ui-scale)) calc(8px * var(--ui-scale)); line-height: calc(8px * var(--ui-scale)); color: var(--text-on-paper); font-family: var(--font-text); }")
    lines.append(".ui-chalkboard { background: url('chalk-dust.png') repeat; background-size: calc(8px * var(--ui-scale)) calc(8px * var(--ui-scale)); color: var(--chalk); font-family: var(--font-chalk); }")
    lines.append(".ui-panel { color: var(--text-on-dark); font-family: var(--font-text); }")
    lines.append(".ui-button:hover { border-image-source: url('button-hover.png'); }")
    lines.append(".ui-button:active { border-image-source: url('button-pressed.png'); }")
    lines.append("@media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }")
    with open(os.path.join(out, "tokens.css"), "w") as f:
        f.write("\n".join(lines) + "\n")
    with open(os.path.join(out, "tokens.json"), "w") as f:
        json.dump(TOKENS, f, indent=2)
        f.write("\n")


# ------------------------------------------------------------------ rendering helpers for mockups
def tile_inside(img, tile, x, y, w, h, scale):
    """Repeat a texture tile inside a box, like a CSS repeating background."""
    t = to_rgba(tile).resize((len(tile[0]) * scale, len(tile) * scale), Image.NEAREST)
    region = Image.new("RGBA", (w, h))
    for yy in range(0, h, t.height):
        for xx in range(0, w, t.width):
            region.paste(t, (xx, yy))
    img.paste(region, (x, y))


def nine(img_piece, w, h, scale):
    """Draw a 9-slice piece at whole-number scale into a w x h box (like CSS border-image)."""
    p = img_piece.resize((PIECE * scale, PIECE * scale), Image.NEAREST)
    s = SLICE * scale
    out = Image.new("RGBA", (w, h))
    mid = PIECE * scale - 2 * s
    cx = p.crop((s, s, s + mid, s + mid)).resize((max(1, w - 2 * s), max(1, h - 2 * s)), Image.NEAREST)
    out.paste(cx, (s, s))
    for (sx, sy, dx, dy, dw, dh) in [
        (0, 0, 0, 0, s, s), (s + mid, 0, w - s, 0, s, s), (0, s + mid, 0, h - s, s, s), (s + mid, s + mid, w - s, h - s, s, s),
        (s, 0, s, 0, w - 2 * s, s), (s, s + mid, s, h - s, w - 2 * s, s), (0, s, 0, s, s, h - 2 * s), (s + mid, s, w - s, s, s, h - 2 * s)]:
        piece = p.crop((sx, sy, sx + (s if sx in (0, s + mid) else mid), sy + (s if sy in (0, s + mid) else mid)))
        out.paste(piece.resize((max(1, dw), max(1, dh)), Image.NEAREST), (dx, dy))
    return out


def mono(size, bold=False):
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
    return ImageFont.truetype(p, size) if os.path.exists(p) else font(size, bold)


def wrap(d, text, fnt, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=fnt) <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


DIARY = [
    ("Day 10, tick 240", "Pip offered me 2 coins for a worm I dug up with my own paws. I will remember this, Pip."),
    ("Day 10, tick 239", "Wrote chapter 34 of my memoirs, in which I am proved right about Pip. It is a short chapter."),
    ("Day 10, tick 238", "Ate a root. Roots are food now. Nobody consulted me, but I approve."),
    ("Day 10, tick 236", "Bram said NO REFUNDS before I had even said hello. A pre-emptive no. Bold."),
]
LEDGER = [
    ("240", "market", "Sold 3 worms to Pip", "+7c", "rent is a tyrant"),
    ("239", "workshop", "Memoirs, step 34", "", "a chapter about Pip"),
    ("238", "care", "Ate a root", "", "hungry and noble"),
    ("237", "market", "Dug layer 2: 2 pebbles", "", "Bram wants pebbles"),
    ("236", "market", "Haggle refused by Bram", "", "he said no first"),
]
LEVELS = {"energy": 72, "fullness": 24, "joy": 81, "calm": 35, "wonder": 58}


def draw_bars(img, d, x, y, scale, width_label, gap, text_c, fnt):
    for i, (n, fc, dk, lbl) in enumerate(STATS):
        yy = y + i * gap
        ic = to_rgba(icon(n)).resize((9 * scale, 9 * scale), Image.NEAREST)
        img.paste(ic, (x, yy), ic)
        bar = to_rgba(compose_bar(n, LEVELS[n])).resize((60 * scale, 9 * scale), Image.NEAREST)
        img.paste(bar, (x + 12 * scale, yy), bar)
        d.text((x + 12 * scale + 60 * scale + 14, yy + 9 * scale // 2), f"{lbl}  {LEVELS[n]}", font=fnt, fill=C[text_c], anchor="lm")


def draw_ledger(img, d, x, y, w, h, scale, rows, fnt, fnt_small):
    board = nine(to_rgba(PIECES["chalkboard"]), w, h, scale)
    img.paste(board, (x, y), board)
    b = 4 * scale
    tile_inside(img, chalk_dust(), x + b, y + b, w - 2 * b, h - 2 * b, scale)
    pad = SLICE * scale + 6
    d.text((x + pad, y + pad - 4), "LEDGER", font=mono(int(fnt.size * 1.1), True), fill=C["paper"])
    d.text((x + w - pad, y + pad - 4), "coins 684  ·  rent due in 4", font=fnt_small, fill=C["gold"], anchor="ra")
    ly = y + pad + int(fnt.size * 1.9)
    for t, kind, what, delta, why in rows:
        if ly > y + h - pad - fnt.size:
            break
        chip = nine(to_rgba(PIECES[f"tag-{kind}"]), 10 * 2, 10 * 2, 1) if False else None
        d.rectangle([x + pad, ly + 3, x + pad + 10, ly + 13], fill=C[KIND_COLOUR[kind]], outline=C["ink"])
        d.text((x + pad + 18, ly), f"{t}", font=fnt_small, fill=C["fog"])
        d.text((x + pad + 70, ly), what, font=fnt, fill=C["paper"])
        if delta:
            d.text((x + pad + 70 + d.textlength(what, font=fnt) + 10, ly), delta, font=fnt, fill=C["gold"])
        d.text((x + w - pad, ly), f"“{why}”", font=fnt_small, fill=C["fog"], anchor="ra")
        ly += int(fnt.size * 1.6)


def draw_diary(img, d, x, y, w, h, scale, fnt, fnt_small, fnt_title):
    nb = nine(to_rgba(PIECES["notebook"]), w, h, scale)
    img.paste(nb, (x, y), nb)
    top = y + 2 * scale
    tile_inside(img, notebook_rule(), x + 7 * scale, top, w - 9 * scale, h - 4 * scale, scale)
    step = 8 * scale                      # one text line per rule, like a real notebook
    tx = x + 9 * scale
    rule = lambda k: top + k * step + 7 * scale  # noqa: E731
    d.text((tx, rule(1) - 4), "Mortimer's diary", font=fnt_title, fill=C["ink"], anchor="ls")
    k = 3
    last = (h - 4 * scale) // step - 1
    for when, line in DIARY:
        if k >= last:
            break
        d.text((tx, rule(k) - 4), when, font=fnt_small, fill=C["stone"], anchor="ls")
        k += 1
        for ln in wrap(d, line, fnt, w - 13 * scale):
            if k >= last:
                break
            d.text((tx, rule(k) - 4), ln, font=fnt, fill=C["ink"], anchor="ls")
            k += 1
        k += 1


def scene_img(scale):
    return build_scene().to_image(scale)


def desktop(out):
    W, H = 1920, 1080
    img = Image.new("RGBA", (W, H), C["night"])
    d = ImageDraw.Draw(img)
    world = scene_img(4)           # 1280 x 720
    img.paste(world, (24, 24))
    d.rectangle([22, 22, 24 + 1280 + 1, 24 + 720 + 1], outline=C["ink"], width=2)
    # tiny top-left chip over the world: day and time, in-world style
    d.rectangle([40, 40, 360, 82], fill=C["night"], outline=C["ink"], width=2)
    d.text((54, 61), "DAY 10 · 14:00 · LIVE", font=mono(20, True), fill=C["paper"], anchor="lm")
    d.ellipse([330, 54, 344, 68], fill=C["brick"])
    # ledger under the world
    draw_ledger(img, d, 24, 24 + 720 + 16, 1280, H - 720 - 24 - 16 - 24, 3, LEDGER, mono(19), mono(16))
    # side panel
    px, pw = 24 + 1280 + 24, W - (24 + 1280 + 24) - 24
    pn = nine(to_rgba(PIECES["panel"]), pw, H - 48, 3)
    img.paste(pn, (px, 24), pn)
    face = to_rgba(portrait(joy_face(0))).resize((16 * 6, 16 * 6), Image.NEAREST)
    d.rectangle([px + 30, 50, px + 30 + 96 + 8, 50 + 96 + 8], fill=C["night"], outline=C["ink"], width=2)
    img.paste(face, (px + 34, 54), face)
    d.text((px + 150, 58), "Mortimer", font=font(30, True), fill=C["paper"])
    d.text((px + 150, 98), "feeling smug · mood 58", font=font(18), fill=C["fog"])
    d.text((px + 150, 124), "684 coins · writing his memoirs", font=font(18), fill=C["gold"])
    draw_bars(img, d, px + 30, 180, 3, 0, 42, "paper", font(18, True))
    draw_diary(img, d, px + 18, 400, pw - 36, H - 400 - 120, 3, font(18), font(15), font(22, True))
    # buttons
    for i, lbl in enumerate(["Gallery", "Write to him", "Raw data"]):
        bw = (pw - 36 - 2 * 12) // 3
        bx = px + 18 + i * (bw + 12)
        b = nine(to_rgba(PIECES["button" if i else "button-hover"]), bw, 56, 3)
        img.paste(b, (bx, H - 24 - 18 - 56), b)
        d.text((bx + bw // 2, H - 24 - 18 - 28), lbl, font=font(18, True), fill=C["ink"], anchor="mm")
    img.convert("RGB").save(os.path.join(out, "mockup-desktop.png"))


def phone(out):
    S = 3                      # device pixel ratio; logical 390 x 844
    W, H = 390 * S, 844 * S
    img = Image.new("RGBA", (W, H), C["night"])
    d = ImageDraw.Draw(img)
    # status bar area
    d.text((24 * S, 18 * S), "9:41", font=font(15 * S, True), fill=C["paper"])
    # world: 320x180 at 3 device px = 960 px wide (logical 320); centred, framed
    world = scene_img(3)
    wx = (W - world.width) // 2
    wy = 52 * S
    img.paste(world, (wx, wy))
    d.rectangle([wx - 3, wy - 3, wx + world.width + 2, wy + world.height + 2], outline=C["ink"], width=3)
    d.rectangle([wx + 8 * S, wy + 8 * S, wx + 104 * S, wy + 26 * S], fill=C["night"], outline=C["ink"], width=2)
    d.text((wx + 14 * S, wy + 17 * S), "DAY 10 · LIVE", font=mono(11 * S, True), fill=C["paper"], anchor="lm")
    # bottom sheet
    sy = wy + world.height + 16 * S
    sheet = nine(to_rgba(PIECES["panel"]), W - 16 * S, H - sy - 8 * S, 2 * S // 2 * 2)
    img.paste(sheet, (8 * S, sy), sheet)
    d.rounded_rectangle([W // 2 - 20 * S, sy + 8 * S, W // 2 + 20 * S, sy + 11 * S], radius=3, fill=C["stone"])
    face = to_rgba(portrait(joy_face(0))).resize((16 * 4 * S // 1 // 2 * 1, 16 * 4 * S // 2), Image.NEAREST)
    face = to_rgba(portrait(joy_face(0))).resize((16 * 18, 16 * 18), Image.NEAREST)
    fx, fy = 24 * S, sy + 24 * S
    d.rectangle([fx - 4, fy - 4, fx + face.width + 4, fy + face.height + 4], fill=C["night"], outline=C["ink"], width=3)
    img.paste(face, (fx, fy), face)
    d.text((fx + face.width + 16 * S, fy + 2 * S), "Mortimer", font=font(22 * S, True), fill=C["paper"])
    d.text((fx + face.width + 16 * S, fy + 32 * S), "smug · 684 coins", font=font(15 * S), fill=C["fog"])
    # bars, 2 per row is too cramped: one column, scale 2 logical (6 device)
    by = fy + face.height + 18 * S
    draw_bars(img, d, 24 * S, by, 2 * S, 0, 24 * S, "paper", font(14 * S, True))
    # tabs
    ty = by + 5 * 24 * S + 10 * S
    tabs = ["Diary", "Ledger", "Gallery"]
    tw = (W - 48 * S - 2 * 8 * S) // 3
    for i, lbl in enumerate(tabs):
        b = nine(to_rgba(PIECES["button-hover" if i == 0 else "button"]), tw, 40 * S, 2 * S // 2 * 2)
        img.paste(b, (24 * S + i * (tw + 8 * S), ty), b)
        d.text((24 * S + i * (tw + 8 * S) + tw // 2, ty + 20 * S), lbl, font=font(15 * S, True), fill=C["ink"], anchor="mm")
    dy = ty + 52 * S
    draw_diary(img, d, 16 * S, dy, W - 32 * S, H - dy - 24 * S, 2 * S // 2 * 2, font(14 * S), font(12 * S), font(17 * S, True))
    img.convert("RGB").save(os.path.join(out, "mockup-phone.png"))


def kit_preview(out):
    s = 6
    names = list(PIECES)
    cw = PIECE * s + 40
    img = Image.new("RGB", (len(names) * cw + 40, PIECE * s + 140), C["paper"])
    d = ImageDraw.Draw(img)
    d.text((20, 16), "UI kit v0.1 · 24×24 9-slice pieces (8 px slice), shown ×6", font=font(24, True), fill=C["ink"])
    for i, n in enumerate(names):
        im = to_rgba(PIECES[n]).resize((PIECE * s, PIECE * s), Image.NEAREST)
        x = 20 + i * cw
        img.paste(im, (x, 64), im)
        for k in (SLICE, PIECE - SLICE):
            d.line([x + k * s, 64, x + k * s, 64 + PIECE * s], fill=C["fog"])
            d.line([x, 64 + k * s, x + PIECE * s, 64 + k * s], fill=C["fog"])
        d.text((x, 72 + PIECE * s), n, font=font(16, True), fill=C["ink"])
    img.save(os.path.join(out, "kit-preview.png"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "ui"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for n, g in PIECES.items():
        assert len(g) == PIECE and all(len(r) == PIECE for r in g), n
        assert {c for r in g for c in r if c} <= set(HEX), n
        to_rgba(g).save(os.path.join(a.out, f"{n}.png"))
    to_rgba(notebook_rule()).save(os.path.join(a.out, "notebook-rule.png"))
    to_rgba(chalk_dust()).save(os.path.join(a.out, "chalk-dust.png"))
    write_css(a.out)
    kit_preview(a.out)
    desktop(a.out)
    phone(a.out)
    print(f"OK: {len(PIECES)} UI pieces + notebook rule, tokens.css/json, desktop and phone mockups.")


if __name__ == "__main__":
    main()
