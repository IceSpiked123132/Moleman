"""Mortimer's feelings (faces) and the stat bars for the side panel.

Usage:  python design/tools/make_feelings_ui.py [--out design/sprites]
Follows docs proposal "core needs and feelings" (approved 7 Dec 2026):
core needs energy and fullness, feelings joy, calm and wonder, mood = their average.

Writes:
  feelings.png / .json   32x32 full-body frames (2 per feeling, loop) + 16x16 portraits for the panel
  ui.png / .json         stat icons 9x9, bar frame 60x9, one fill strip per stat
  feelings-preview.png   faces and the panel bars at a few levels (x6 / x4)
"""
import argparse
import json
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
from make_style_board import C, HEX, font  # noqa: E402
from make_mortimer_sprites import FH, FW, flat, mole, over, prop, rect  # noqa: E402

# ------------------------------------------------------------------ feelings, as faces and posture
# Each feeling has a high face and, where the spec gives the low end a meaning, a low face.
# Mood is never colour alone: ears, brows, eyes, mouth, whiskers and a small bubble carry it.


def whiskers(twitch, hy=0):
    """Whiskers off the snout. Twitchy (rattled) alternates them between frames."""
    a = [(29, 20 + hy), (30, 19 + hy), (29, 23 + hy), (30, 24 + hy)]
    b = [(29, 19 + hy), (30, 18 + hy), (29, 22 + hy), (30, 22 + hy)]
    return flat({"fur light": b if twitch else a})


def bubble(content, i=0):
    """Emote bubble above and right of his head: paper, ink outline, a two-pixel tail."""
    y = 2 - (i % 2)
    g = prop({"paper": rect(19, y, 30, y + 8) + [(21, y + 8), (20, y + 9)]})
    return over(g, flat({c: [(x, yy + y) for x, yy in pts] for c, pts in content.items()}))


HEART = {"brick": [(22, 2), (23, 2), (26, 2), (27, 2), (21, 3), (22, 3), (23, 3), (24, 3), (25, 3), (26, 3), (27, 3), (28, 3),
                   (22, 4), (23, 4), (24, 4), (25, 4), (26, 4), (27, 4), (23, 5), (24, 5), (25, 5), (26, 5), (24, 6), (25, 6)],
         "nose pink": [(22, 3)]}
STAR = {"ice": [(24, 1), (24, 2), (21, 4), (22, 4), (23, 4), (25, 4), (26, 4), (27, 4), (23, 3), (25, 3), (23, 5), (25, 5),
                (22, 6), (26, 6)], "paper": [(24, 3), (24, 4), (24, 5)], "sky": [(24, 6)]}
BANG = {"brick": [(23, 1), (23, 2), (23, 3), (23, 4), (23, 6), (26, 1), (26, 2), (26, 3), (26, 4), (26, 6)]}
WORM = {"nose pink": [(21, 4), (22, 3), (23, 4), (24, 5), (25, 4), (26, 3)], "berry": [(27, 3), (24, 6)]}


def joy(i):
    # smug and pleased: chin up, half-lidded, big smile, rosy cheek, a heart
    claws = [(24, 24 - i), (25, 24 - i), (26, 24 - i), (25, 23 - i)]
    g = mole(head=(0, -1), body_ry=7.4, ear="perk", eye="half", brow="smug", mouth="smile", claws=claws)
    g = over(g, flat({"nose pink": [(20, 21), (21, 22)]}))
    return over(g, bubble(HEART, i))


def calm(i):
    # eyes closed, soft smile, slow breathing, a cup of tea with a steam curl
    g = mole(body_ry=7.0 + 0.4 * i, head=(0, 1), ear="up", eye="closed", brow="flat", mouth="smile",
             claws=[(23, 27), (24, 27), (25, 27)])
    cup = prop({"paper": rect(24, 24, 28, 28), "fog": [(27, 25), (27, 26), (27, 27)], "sky": [(24, 24), (25, 24), (26, 24)]})
    steam = flat({"fog": [(25 + i, 21), (26 - i, 20), (25 + i, 19), (26 - i, 18)]})
    return over(over(g, cup), steam)


def wonder(i):
    # wide eyes, ears perked, mouth an "o", head lifted toward a star
    g = mole(head=(0, -1 - i), ear="perk", eye="wide", brow="up", mouth="o")
    return over(g, bubble(STAR, i))


def rattled(i):
    # low calm: twitchy whiskers, worried brow, sweat drop, ears flat, "!!"
    g = mole(body=(-i, 0), head=(-i, 0), ear="flat", eye="wide", brow="sad", mouth="flat")
    g = over(g, whiskers(i, 0))
    g = over(g, prop({"ice": [(16, 15), (16, 16), (15, 16)], "paper": [(16, 15)]}))
    return over(g, bubble(BANG, i))


def flat_mood(i):
    # low wonder ("flat"): slumped, half eyes, flat mouth, a small grey cloud
    g = mole(body=(0, 1), body_ry=6.4, head=(0, 3), ear="flat", eye="half", brow="flat", mouth="flat")
    cloud = prop({"fog": rect(22 + i, 5, 29 + i, 8) + rect(23 + i, 4, 27 + i, 5), "stone": rect(22 + i, 7, 29 + i, 8)})
    drops = flat({"sky": [(23 + i, 10), (26 + i, 11)]})
    return over(over(g, cloud), drops)


def hungry(i):
    # low fullness: frown, eyes up at the worm he's dreaming of, belly rumble lines
    g = mole(head=(0, 1), ear="flat", eye="open", brow="sad", mouth="frown" if i else "o")
    rumble = flat({"stone": [(4, 23 + i), (3, 24 + i), (4, 25 + i), (2, 22 - i), (2, 26 + i)]})
    return over(over(g, rumble), bubble(WORM, i))


FEELINGS = [  # name, frames fn, fps, when to show
    ("joy", joy, 2, "joy >= 60"),
    ("calm", calm, 1, "calm >= 60"),
    ("wonder", wonder, 3, "wonder >= 60"),
    ("rattled", rattled, 6, "calm < 30"),
    ("flat", flat_mood, 1, "wonder < 20"),
    ("hungry", hungry, 2, "fullness < 30"),
]

# ------------------------------------------------------------------ stat icons (9x9) and bars
STATS = [  # name, fill colour, dark colour, label, icon
    ("energy", "gold", "topsoil", "Energy"),
    ("fullness", "nose pink", "berry", "Fullness"),
    ("joy", "brick", "berry", "Joy"),
    ("calm", "leaf", "moss", "Calm"),
    ("wonder", "ice", "sky", "Wonder"),
]


def icon(name):
    pts = {
        "energy": {"gold": [(5, 0), (4, 1), (5, 1), (3, 2), (4, 2), (2, 3), (3, 3), (4, 3), (5, 3), (6, 3),
                            (4, 4), (5, 4), (3, 5), (4, 5), (3, 6), (2, 7)], "lamp": [(4, 1), (3, 2)]},
        "fullness": {"nose pink": [(1, 4), (2, 3), (3, 3), (4, 4), (5, 5), (6, 5), (7, 4)], "berry": [(7, 3)],
                     "loam": rect(1, 6, 8, 8), "topsoil": rect(1, 6, 8, 7)},  # a worm in a bowl
        "joy": {"gold": rect(2, 2, 7, 7), "lamp": [(2, 2), (3, 2), (2, 3)],
                "brick": [(4, 0), (4, 8), (0, 4), (8, 4), (1, 1), (7, 1), (1, 7), (7, 7)]},  # a little sun
        "calm": {"leaf": [(2, 6), (3, 5), (4, 4), (5, 3), (6, 2), (3, 4), (4, 3), (5, 2), (2, 5), (4, 5), (5, 4)],
                 "lime": [(3, 4), (4, 3)], "moss": [(1, 7), (2, 7)]},  # a leaf
        "wonder": {"ice": [(4, 0), (4, 1), (4, 2), (4, 6), (4, 7), (4, 8), (0, 4), (1, 4), (2, 4), (6, 4), (7, 4), (8, 4),
                           (3, 3), (5, 3), (3, 5), (5, 5)], "paper": [(4, 3), (3, 4), (4, 4), (5, 4), (4, 5)]},  # a sparkle
    }[name]
    g = [[None] * 9 for _ in range(9)]
    for c, ps in pts.items():
        for x, y in ps:
            g[y][x] = c
    return g


BAR_W, BAR_H = 60, 9  # frame; the fill area inside is 56 x 5 at (2, 2)


def bar_frame():
    g = [[None] * BAR_W for _ in range(BAR_H)]
    for y in range(BAR_H):
        for x in range(BAR_W):
            edge = x in (0, BAR_W - 1) or y in (0, BAR_H - 1)
            inner_edge = x in (1, BAR_W - 2) or y in (1, BAR_H - 2)
            if edge and not ((x in (0, BAR_W - 1)) and (y in (0, BAR_H - 1))):
                g[y][x] = "ink"
            elif inner_edge:
                g[y][x] = "sand" if (x == 1 or y == 1) else "loam"  # lit top-left bevel
            elif not edge:
                g[y][x] = "night"
    for x in range(2 + 14, BAR_W - 2, 14):  # quarter ticks, so the level reads without colour
        for y in (2, BAR_H - 3):
            g[y][x] = "deep slate"
    return g


def bar_fill(fill, dark):
    """Full-width fill strip (56x5). The Viewer crops it to the level: width = round(56 * value / 100)."""
    g = [[fill] * 56 for _ in range(5)]
    for x in range(56):
        g[0][x] = "paper" if x % 2 == 0 else fill  # lit top edge
        g[4][x] = dark
    return g


def compose_bar(stat, value):
    name, fill, dark, _ = next(s for s in STATS if s[0] == stat)
    g = bar_frame()
    w = round(56 * value / 100)
    f = bar_fill(fill, dark)
    for y in range(5):
        for x in range(w):
            g[2 + y][2 + x] = f[y][x]
    return g


# ------------------------------------------------------------------ export
def to_rgba(g):
    h, w = len(g), len(g[0])
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    img.putdata([(*C[c], 255) if c else (0, 0, 0, 0) for row in g for c in row])
    return img


def frame_entry(x, y, w, h):
    return {"frame": {"x": x, "y": y, "w": w, "h": h}, "rotated": False, "trimmed": False,
            "spriteSourceSize": {"x": 0, "y": 0, "w": w, "h": h}, "sourceSize": {"w": w, "h": h}}


def portrait(g):
    """16x16 head crop for the side panel."""
    return [row[14:30] for row in g[13:29]]


def check_grid(key, g, w, h):
    assert len(g) == h and all(len(r) == w for r in g), key
    used = {c for r in g for c in r if c}
    assert used and used <= set(HEX), (key, used - set(HEX))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "sprites"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    # feelings sheet: row per feeling: frame 0, frame 1 (32x32), then portrait (16x16) in the third cell
    feel = [(n, [fn(0), fn(1)], fps, when) for n, fn, fps, when in FEELINGS]
    sheet = Image.new("RGBA", (3 * FW, len(feel) * FH), (0, 0, 0, 0))
    atlas = {"frames": {}, "animations": {}, "meta": {"image": "feelings.png", "size": {"w": sheet.width, "h": sheet.height},
                                                      "scale": "1", "format": "RGBA8888", "facing": "right",
                                                      "show_when": {}}}
    for r, (n, frames, fps, when) in enumerate(feel):
        for c, g in enumerate(frames):
            check_grid(f"{n}_{c}", g, FW, FH)
            sheet.paste(to_rgba(g), (c * FW, r * FH))
            atlas["frames"][f"{n}_{c}"] = frame_entry(c * FW, r * FH, FW, FH)
        p = portrait(frames[0])
        check_grid(f"{n}_portrait", p, 16, 16)
        sheet.paste(to_rgba(p), (2 * FW, r * FH))
        atlas["frames"][f"{n}_portrait"] = frame_entry(2 * FW, r * FH, 16, 16)
        atlas["animations"][n] = {"frames": [f"{n}_0", f"{n}_1"], "frameRate": fps, "repeat": -1}
        atlas["meta"]["show_when"][n] = when
    sheet.save(os.path.join(a.out, "feelings.png"))
    with open(os.path.join(a.out, "feelings.json"), "w") as f:
        json.dump(atlas, f, indent=2)
        f.write("\n")

    # ui sheet: icons row, frame, fills
    ui = Image.new("RGBA", (BAR_W, 9 + BAR_H + 5 * len(STATS)), (0, 0, 0, 0))
    uatlas = {"frames": {}, "meta": {"image": "ui.png", "size": {"w": ui.width, "h": ui.height}, "scale": "1",
                                     "format": "RGBA8888",
                                     "bar": {"fill_x": 2, "fill_y": 2, "fill_w": 56, "fill_h": 5,
                                             "fill_width_rule": "round(56 * value / 100)"},
                                     "stats": {n: {"label": lbl, "fill": HEX[fc]} for n, fc, _, lbl in STATS},
                                     "mood": "average of joy, calm and wonder (no bar of its own; shown by the face)"}}
    for i, (n, fc, dk, _) in enumerate(STATS):
        g = icon(n)
        check_grid(f"icon_{n}", g, 9, 9)
        ui.paste(to_rgba(g), (i * 10, 0))
        uatlas["frames"][f"icon_{n}"] = frame_entry(i * 10, 0, 9, 9)
    bf = bar_frame()
    check_grid("bar_frame", bf, BAR_W, BAR_H)
    ui.paste(to_rgba(bf), (0, 9))
    uatlas["frames"]["bar_frame"] = frame_entry(0, 9, BAR_W, BAR_H)
    for i, (n, fc, dk, _) in enumerate(STATS):
        g = bar_fill(fc, dk)
        ui.paste(to_rgba(g), (0, 9 + BAR_H + i * 5))
        uatlas["frames"][f"fill_{n}"] = frame_entry(0, 9 + BAR_H + i * 5, 56, 5)
    ui.save(os.path.join(a.out, "ui.png"))
    with open(os.path.join(a.out, "ui.json"), "w") as f:
        json.dump(uatlas, f, indent=2)
        f.write("\n")

    # preview: faces (x6) on the left, a mock side panel (x4) on the right
    s = 6
    pw = 3 * (FW * s + 14) + 20
    panel_w = 560
    prev = Image.new("RGB", (pw + panel_w, 70 + len(feel) * (FH * s + 14)), C["paper"])
    d = ImageDraw.Draw(prev)
    d.text((14, 16), "Feelings v0.1 · 32×32 frames + 16×16 portraits · stat bars", font=font(24, True), fill=C["ink"])
    for r, (n, frames, fps, when) in enumerate(feel):
        y = 64 + r * (FH * s + 14)
        for c, g in enumerate(frames + [portrait(frames[0])]):
            im = to_rgba(g)
            sc = s if c < 2 else s * 2 // 1 if False else s
            im = im.resize((im.width * sc, im.height * sc), Image.NEAREST)
            x = 14 + c * (FW * s + 14)
            d.rectangle([x - 1, y - 1, x + im.width, y + im.height], outline=C["fog"])
            prev.paste(im, (x, y), im)
        d.text((14 + 2 * (FW * s + 14), y + 16 * s + 8), f"{n}", font=font(20, True), fill=C["ink"])
        d.text((14 + 2 * (FW * s + 14), y + 16 * s + 34), f"when {when}", font=font(15), fill=C["stone"])
    # mock panel
    px0 = pw
    d.rectangle([px0, 64, px0 + panel_w - 20, 64 + 640], fill=C["night"], outline=C["ink"], width=3)
    d.text((px0 + 20, 80), "Side panel mock (×4)", font=font(20, True), fill=C["paper"])
    levels = {"energy": 72, "fullness": 24, "joy": 81, "calm": 35, "wonder": 58}
    for i, (n, fc, dk, lbl) in enumerate(STATS):
        y = 130 + i * 70
        ic = to_rgba(icon(n)).resize((36, 36), Image.NEAREST)
        prev.paste(ic, (px0 + 20, y), ic)
        bar = to_rgba(compose_bar(n, levels[n])).resize((BAR_W * 4, BAR_H * 4), Image.NEAREST)
        prev.paste(bar, (px0 + 70, y), bar)
        d.text((px0 + 70 + BAR_W * 4 + 14, y + 6), f"{lbl} {levels[n]}", font=font(18, True), fill=C["paper"])
    d.text((px0 + 20, 130 + 5 * 70), "Fullness 24 → hungry face; mood = avg(joy, calm, wonder)", font=font(15), fill=C["fog"])
    face = to_rgba(portrait(hungry(0))).resize((16 * 8, 16 * 8), Image.NEAREST)
    prev.paste(face, (px0 + 20, 130 + 5 * 70 + 34), face)
    prev.save(os.path.join(a.out, "feelings-preview.png"))
    print(f"OK: {len(feel)} feelings ({2 * len(feel)} frames + {len(feel)} portraits), {len(STATS)} stat icons and bars, all on palette.")


if __name__ == "__main__":
    main()
